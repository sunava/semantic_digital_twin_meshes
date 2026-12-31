"""Rebuild the floor lamp visual from its URDF. Run in background Blender."""
import sys
import xml.etree.ElementTree as ET
from math import cos, pi, sin
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import clear
from room_paths import OBJECTS
import surface_maps


# Millimetres throughout construction. Convert to metres at the mesh boundary.
TILE = 96


def brushed(tree, shader, rgb, roughness, metallic):
    # Fine longitudinal abrasion with shorter, less directional flecks.
    n = 512
    rng = np.random.default_rng(18)
    grain = rng.standard_normal((n, n))
    for offset in (1, 2, 4, 8, 16, 32):
        grain += np.roll(grain, offset, axis=0)
    grain = np.tanh(grain / grain.std() + .36*rng.standard_normal((n, n)))

    surface_maps.base_colour(tree, shader, 'Satin silver', rgb*(1+.018*grain[:, :, None]))
    slopes = [.009*(np.roll(grain, 1, i) - np.roll(grain, -1, i)) for i in (1, 0)]
    normal = np.stack([*slopes, np.ones_like(grain)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    surface_maps.normal_map(tree, shader, 'Brushing', normal*.5+.5)
    finish = np.stack([np.ones_like(grain), roughness-.016*grain, metallic+.008*grain], axis=2)
    surface_maps.finish_map(tree, shader, 'Silver finish', finish)


def finish(name, colour, roughness, metallic=0, *, grain=False, light=0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    rgb = np.array(list(bytes.fromhex(colour))) / 255.
    material.diffuse_color = (*rgb**2.2, 1)
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metallic
    if light:
        # Keep the radiating surface on the mesh so moving either lamp
        # carries its light, even when both share one material.
        emission = 'Emission Color' if 'Emission Color' in shader.inputs else 'Emission'
        transmission = 'Transmission Weight' if 'Transmission Weight' in shader.inputs else 'Transmission'
        shader.inputs[emission].default_value = (1, .92, .78, 1)
        shader.inputs['Emission Strength'].default_value = light
        shader.inputs[transmission].default_value = .38
        shader.inputs['IOR'].default_value = 1.49
    if grain:
        brushed(material.node_tree, shader, rgb, roughness, metallic)
    return material


def part(name, material, vertices, faces, bevel, uvs=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(vertices)/1000, [], faces)
    mesh.update()
    mesh.materials.append(material)
    if uvs is not None:
        layer = mesh.uv_layers.new()
        for loop, uv in zip(layer.data, uvs):
            loop.uv = (uv[0]/TILE, uv[1]/TILE)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if bevel:
        if hasattr(mesh, 'use_auto_smooth'):
            mesh.use_auto_smooth = True
        radius = obj.modifiers.new('Rolled edge', 'BEVEL')
        radius.width = bevel/1000
        radius.segments = 4
        radius.harden_normals = True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def post(name, material, radius, bottom, top, bevel, *, x=0, depth=None):
    # Unwrap the elliptical wall by arc length. Project each flat end separately.
    n = 192 if radius >= 100 else 128 if radius >= 40 else 64
    ring = [(radius*cos(2*pi*i/n), (depth or radius)*sin(2*pi*i/n)) for i in range(n)]
    arc = np.cumsum([0] + [np.hypot(u-x0, v-y0)
                          for (u, v), (x0, y0) in zip(ring, ring[1:]+ring[:1])])
    vertices = [(x+u, v, z) for z in (bottom, top) for u, v in ring]
    faces = [list(reversed(range(n))), list(range(n, 2*n))]
    uvs = ring[::-1]+ring
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
        uvs.extend(((arc[i], bottom), (arc[i+1], bottom), (arc[i+1], top), (arc[i], top)))
    obj = part(name, material, vertices, faces, bevel, uvs)
    for face in list(obj.data.polygons)[2:]:
        face.use_smooth = True
    return obj


def box(name, material, center, size, bevel):
    vertices = [(center[0]+x*size[0]/2, center[1]+y*size[1]/2, center[2]+z*size[2]/2)
                for z in (-1, 1) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)]
    return part(name, material, vertices, faces, bevel)


def lenses(top):
    opal = finish('Opal uplight', 'edece7', .42, light=62)
    strip = finish('Opal downlight', 'eae9e6', .32, light=3.5)
    shell('Top diffuser', opal, (-290, 290), 153, top-4, top, panel=True)
    for y in (-69, 69):
        box('Recessed diffuser', strip, (0, y, top-46), (477, 21, 4), 1.25)


def shell(name, material, x_edges, depth, bottom, top, *, recess=False, panel=False):
    # The underside rises towards both long edges. The two wells in the
    # centre span are deep enough to hide the strips from a level camera.
    ys = sorted({i*depth/36 for i in range(-36, 37)} | {-88, -50, 50, 88})
    vertices, faces, uvs = {}, [], []

    def face(points, axes=(1, 0)):
        faces.append([vertices.setdefault(p, len(vertices)) for p in points])
        uvs.extend((p[axes[0]], p[axes[1]]) for p in points)

    def back(x, y):
        return x, y, top-18*(y/180)**2

    def front(x, y):
        return x, y, bottom-18*(y/180)**2 if panel else bottom+47*(y/depth)**2

    def well(x, y):
        return x, y, top-33.75

    for a, b in zip(x_edges, x_edges[1:]):
        for c, d in zip(ys, ys[1:]):
            surface = front
            if recess and a == -245 and 50 <= abs((c+d)/2) < 88:
                surface = well
                # Reflector side walls.
                face([front(a, c), front(a, d), well(a, d), well(a, c)], (1, 2))
                face([front(b, d), front(b, c), well(b, c), well(b, d)], (1, 2))
                if c in (-88, 50):
                    face([front(b, c), front(a, c), well(a, c), well(b, c)], (2, 0))
                if d in (-50, 88):
                    face([front(a, d), front(b, d), well(b, d), well(a, d)], (2, 0))
            face([surface(a, c), surface(a, d), surface(b, d), surface(b, c)])
            face([back(a, c), back(b, c), back(b, d), back(a, d)])
        face([front(a, -depth), front(b, -depth), back(b, -depth), back(a, -depth)], (2, 0))
        face([front(b, depth), front(a, depth), back(a, depth), back(b, depth)], (2, 0))

    left, right = x_edges[0], x_edges[-1]
    for c, d in zip(ys, ys[1:]):
        face([front(left, d), front(left, c), back(left, c), back(left, d)], (1, 2))
        face([front(right, c), front(right, d), back(right, d), back(right, c)], (1, 2))
    obj = part(name, material, list(vertices), faces, .48, uvs)
    for poly in obj.data.polygons:
        if abs(poly.normal.z) > .7:
            poly.use_smooth = True


def head(shape, silver, trim):
    center = float(shape.find('origin').get('xyz').split()[2])*1000
    width, depth, half = [float(v)*500 for v in shape.find('geometry/box').get('size').split()]
    top = center+half
    shell('Curved housing', silver, [-width+3, -245, 245, width-3],
          depth, center-half, top-4.25, recess=True)
    for edges in ((-width, -width+3), (width-3, width)):
        shell('End cap', silver, edges, depth, center-half, top-4.25)
    shell('Diffuser surround', trim, (-293, 293), 156.5, top-6, top-4, panel=True)
    mirror = finish('Specular reflector', 'd4d6d8', .115, .98)
    for y in (-69, 69):
        box('Reflector tray', mirror, (0, y, top-41), (489.9, 37.9, 6), .6)
        for offset in (-18, 18):
            # The lower edges follow the opening on the sloping underside.
            z = center-half+47*((y+offset)/depth)**2+1
            box('Reflector lip', mirror, (0, y+offset, (top-44+z)/2),
                (489, 1.8, top-44-z), .38)
        for x in (-117, 117):
            box('Louvre', mirror, (x, y, top-54), (.85, 34.2, 12), .17)
    lenses(top)


def supports(shapes, silver, trim, pad):
    polished = finish('Polished aluminium', 'bcbdbc', .185, .96)
    column = shapes['column']
    width, depth, half = [float(v)*500 for v in column.find('geometry/box').get('size').split()]
    center = float(column.find('origin').get('xyz').split()[2])*1000
    top = center+half
    post('Column', silver, width, center-half, top-4, .75, depth=depth)
    post('Gasket', pad, width-.35, top-4, top-3, .24, depth=depth-.35)
    post('Cap', polished, width, top-3, top, .75, depth=depth)
    for name in ('left_rod', 'right_rod'):
        rod = shapes[name]
        x, _, z = [float(v)*1000 for v in rod.find('origin').get('xyz').split()]
        cylinder = rod.find('geometry/cylinder')
        end = z+float(cylinder.get('length'))*500
        post(name, polished, float(cylinder.get('radius'))*1000, top, end+2, .5, x=x)
        post('Collar', trim, 9.5, top, top+3, .6, x=x)
        post('Seat', polished, 8, top+3, top+4, .25, x=x)
        post('Ferrule', trim, 8, end-33, end+1, .6, x=x)
        post('Ferrule rim', polished, 8.3, end-34, end-32, .35, x=x)

    black = finish('Black lacquer', '121316', .19)
    button = finish('Black plastic', '212225', .31)
    box('Switch plate', black, (0, -22, 160), (51, 11, 50), 3.9)
    for name, material, radius, length, bevel in [
            ('Switch bezel', black, 21, 1.8, .75), ('Recess', pad, 19.3, 2.1, .4),
            ('Switch', button, 18.5, 3.4, 1.55)]:
        obj = post(name, material, radius, 0, length, bevel)
        obj.rotation_euler.x = pi/2
        obj.location = (0, -.0275, .16)


def build():
    clear()
    folder = OBJECTS / 'floor_lamp'
    link = ET.parse(folder / 'model.urdf').find('link')
    shapes = {c.get('name'): c for c in link.findall('collision')}
    silver = finish('Brushed aluminium', '90908e', .235, .945, grain=True)
    pad = finish('Rubber', '18181b', .72)
    for key, material, bevel in [('foot_pad', pad, .9), ('weighted_disc', silver, 1.15)]:
        shape = shapes[key]
        z = float(shape.find('origin').get('xyz').split()[2])*1000
        cylinder = shape.find('geometry/cylinder')
        half = float(cylinder.get('length'))*500
        post(key, material, float(cylinder.get('radius'))*1000, z-half, z+half, bevel)

    trim = finish('Satin trim', '606162', .21, .92)
    supports(shapes, silver, trim, pad)
    head(shapes['uplight'], silver, trim)
    output = folder / link.find('visual/geometry/mesh').get('filename')
    output.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB', export_apply=True,
                              export_yup=False, export_animations=False)


if __name__ == '__main__':
    build()
