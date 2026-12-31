"""Generate metric oak boards in Blender with embedded glTF surface maps."""
import bmesh
import bpy
import numpy as np
from mathutils import Matrix

import surface_maps

# Width across the grain and length along it, in metres.
BOARD = (.512, 1.024)
END = (.320, .320)


def field(random, x, y, width, length):
    """Sample smoothly varying noise with a period of one texture."""
    nx, ny = width, length
    values = random.standard_normal((ny, nx))
    u, v = x * nx, y * ny
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u-i, v-j
    a, b = a*a*(3-2*a), b*b*(3-2*b)
    return ((1-b)*((1-a)*values[j % ny, i % nx] + a*values[j % ny, (i+1) % nx])
            + b*((1-a)*values[(j+1) % ny, i % nx] + a*values[(j+1) % ny, (i+1) % nx]))


def long_grain(x, y, random):
    # The side reference gives a recurring peak at 10 pixels, about 3 mm,
    # and a luminance deviation around 9% over a clear 100 mm wide patch.
    warp = (x + .019*field(random, x, y, 7, 5)
            + .0035*field(random, x, y, 14, 12) + .0004*field(random, x, y, 32, 54))
    # Cut through a few growth rings obliquely to form tapered arches.
    cut = field(random, warp, y, 8, 3)
    phase = 162*warp + 1.45*field(random, warp, y, 28, 4) + 5.2*cut
    earlywood = np.exp(-5*(1-np.cos(2*np.pi*phase))) - .18
    fibres = field(random, warp, y, 780, 67)
    pores = np.maximum(0, field(random, warp, y, 880, 232)-.58)
    tint = .056*field(random, warp, y, 15, 3) + .022*field(random, warp, y, 124, 9)
    light = tint + .153*earlywood + .04*fibres - .083*pores
    relief = .027*earlywood + .014*fibres - .052*pores
    return np.array([.765, .542, .297]) + light[..., None], relief


def end_grain(x, y, random):
    # Off-centre pith and gently varying ring width on the cross-cut face.
    dx, dy = (x-.39)*320, (y-.17)*320
    distance = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    r = (distance * (1 + .027*np.sin(3*angle) + .016*np.cos(5*angle))
         + 1.52*field(random, x, y, 8, 8) + .37*field(random, x, y, 31, 31)
         + .11*field(random, x, y, 143, 143))
    phase = r/3.27 + .65*np.sin(r/6) + .2*np.cos(r/2.9)
    rings = np.exp(-3.8*(1-np.cos(2*np.pi*phase))) - .22
    rays = np.maximum(0, field(random, angle/(2*np.pi), r/320, 1680, 15)-.94)
    pores = np.maximum(0, field(random, x, y, 910, 910)-.58)
    light = .195*rings + .121*rays - .08*pores + .031*field(random, x, y, 11, 11)
    relief = .026*rings + .011*rays - .04*pores
    # Two drying checks widen towards the bark. Keep the contact plane flat.
    split = np.zeros_like(r)
    for slope, width in ((.42, 1.15), (.75, .68)):
        wiggle = .23*field(random, x, y, 21, 143)
        gap = np.abs(dx - slope*dy + wiggle)
        split = np.maximum(split, np.clip((.19 - width*dy/54 - gap)*4, 0, 1)*(dy < 0))
    colour = np.array([.762, .535, .246]) + light[..., None]
    return colour * (1-.89*split[..., None]), relief - .185*split


def finish(end):
    name = 'Oak end grain' if end else 'Oak longitudinal grain'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    n = 1024
    x, y = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n)
    rgb, height = (end_grain if end else long_grain)(x, y, np.random.default_rng(16))
    roughness = np.clip(.46 - 1.7*height, .32, .68)
    return mapped_finish(name, rgb, height, roughness, END if end else BOARD)


def mapped_finish(name, rgb, height, roughness, span):
    """Embed a periodic relief map in mm, roughness and colour. Span is in m."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')

    slopes = [(np.roll(height, 1, axis)-np.roll(height, -1, axis))*height.shape[axis]/(2000*length)
              for axis, length in zip((1, 0), span)]
    normal = np.stack([*slopes, np.ones_like(height)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    surface_maps.base_colour(tree, shader, name+' colour', rgb.clip(0, 1))
    surface_maps.finish_map(tree, shader, name+' roughness', roughness[..., None])
    surface_maps.normal_map(tree, shader, name+' normal', normal*.5+.5)
    return material


def board(name, center, size, grain_axis, *, radius=.001, offset=(0, 0), crosscut=False,
          material=None, span=BOARD):
    """Make one board. All distances including UV offset are in metres.

    grain_axis (0/1/2 for X/Y/Z) runs along the fibres. Use crosscut for exposed
    solid timber ends. A veneered edge carries long grain by default.
    """
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(material or finish(False))
    if crosscut:
        mesh.materials.append(finish(True))
    uv = mesh.uv_layers.new().data
    for face in mesh.polygons:
        axis = max(range(3), key=lambda k: abs(face.normal[k]))
        end = axis == grain_axis and crosscut
        face.material_index = int(end)
        width, length = END if end else span
        if axis == grain_axis:
            u, v = (grain_axis+1) % 3, (grain_axis+2) % 3
        else:
            u, v = 3-axis-grain_axis, grain_axis
        for loop in face.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv[loop].uv = (.5 + (p[u]+offset[0])/width, .5 + (p[v]+offset[1])/length)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    bpy.context.collection.objects.link(obj)
    if radius:
        if hasattr(mesh, 'use_auto_smooth'):
            mesh.use_auto_smooth = True
        bevel = obj.modifiers.new('Roundover', 'BEVEL')
        bevel.width = min(radius, min(size)*.46)
        bevel.segments = 4
        bevel.harden_normals = True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj
