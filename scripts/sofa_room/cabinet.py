"""Common cabinet parts. Dimensions are millimetres in the URDF link frame."""
import xml.etree.ElementTree as ET

import bpy
import numpy as np
from mathutils import Vector

import oak
from room_paths import OBJECTS


LACQUER_TILE = (.192, .192)


def lacquer():
    """Fine orange peel in semi-matt graphite paint."""
    name = 'Graphite lacquer'
    if name not in bpy.data.materials:
        noise = np.random.default_rng(19).normal(size=(384, 384))
        grain = sum(np.roll(noise, s, axis) for s in (-1, 1) for axis in (0, 1))*.25
        colour = np.array([.303, .301, .312]) + (.004*grain+.002*noise)[..., None]
        oak.mapped_finish(name, colour, .009*grain+.003*noise,
                          .372+.025*grain+.012*noise, LACQUER_TILE)
    return bpy.data.materials[name]


def veneer():
    """Light clear-coated veneer. Keep the same growth pattern as the stool."""
    name = 'Pale oak veneer'
    if name not in bpy.data.materials:
        t = (np.arange(1024)+.5)/1024
        colour, height = oak.long_grain(*np.meshgrid(t, t), np.random.default_rng(16))
        oak.mapped_finish(name, colour + [.07, .107, .087], height,
                          np.clip(.41-1.42*height, .31, .56), oak.BOARD)
    return bpy.data.materials[name]


def panel(name, center, size, material=None, radius=1., *, grain=None, offset=(0, 0)):
    """Use grain=0/1/2 for oak along X/Y/Z, otherwise a solid or lacquer."""
    span = oak.BOARD if grain is not None else LACQUER_TILE
    if material is None:
        material = veneer() if grain is not None else lacquer()
    return oak.board(name, Vector(center)*.001, Vector(size)*.001,
                     2 if grain is None else grain, radius=radius*.001,
                     offset=offset, material=material, span=span)


def boxes(link):
    def mm(node, attribute):
        return tuple(round(float(v)*1000, 6) for v in node.get(attribute).split())

    return {box.get('name').removeprefix(link.get('name')+'_'):
            (mm(box.find('origin'), 'xyz'), mm(box.find('geometry/box'), 'size'))
            for box in link.findall('collision')}


def build(kind, author):
    """Build one GLB per link, retaining generated maps between exports."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder = OBJECTS / kind
    robot = ET.parse(folder / 'model.urdf')
    for link in robot.iter('link'):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for mesh in list(bpy.data.meshes):
            bpy.data.meshes.remove(mesh)
        author(link, robot)
        path = folder / link.find('visual/geometry/mesh').get('filename')
        path.parent.mkdir(exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_apply=True,
                                  export_yup=False, export_animations=False, export_extras=True)


def metal(name, rgb, roughness=.25, metallic=.82):
    if name not in bpy.data.materials:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (*rgb, 1)
        shader.inputs['Roughness'].default_value = roughness
        shader.inputs['Metallic'].default_value = metallic
    return bpy.data.materials[name]


def turned(name, center, normal, profile, material, *, socket=False, hollow=False):
    """Turn a radial profile of (depth, radius), optionally with a hex socket."""
    from math import cos, sin, pi

    along = Vector(normal)
    u = along.orthogonal().normalized()
    v = along.cross(u)
    angles = [i*pi/12 for i in range(24)]
    points = []
    faces = []
    for j, (depth, radius) in enumerate(profile):
        for i, a in enumerate(angles):
            r = radius
            if socket and j >= len(profile)-2:
                r *= cos(pi/6)/cos(a % (pi/3) - pi/6)
            points.append(.001*(depth*along+r*(u*cos(a)+v*sin(a))))
            if hollow or j > 0:
                k = 24*j+i
                l = 24*j+(i+1)%24
                faces.append(((k-24) % (24*len(profile)), (l-24) % (24*len(profile)), l, k))
    if not hollow:
        faces.extend((tuple(reversed(range(24))), tuple(range(len(points)-24, len(points)))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(material)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = (len(face.vertices) == 4 and
                           (not socket or face.index < (len(profile)-3)*24))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)*.001
    bpy.context.collection.objects.link(obj)
    return obj


def screw(center, normal, radius=3.5):
    turned('Socket screw', center, normal,
           [(0, radius), (.28, radius), (.67, .93*radius), (.95, .68*radius),
            (.95, .37*radius), (.11, .33*radius)],
           metal('Nickel', (.48, .47, .42), .235, .92), socket=True)


def pull(parts, *, screws=True):
    """Squared black pull at the handle annotation, including the inside screws."""
    black = metal('Black powder coat', (.012, .011, .013), .29, .46)
    center, size = parts['handle']
    panel('Grip', center, size, black, 2.1)
    for name in ('post_a', 'post_b'):
        post, dimensions = parts[name]
        outward = 1 if post[1] > 0 else -1
        panel('Pull base', (post[0], outward*.7, post[2]), (12, 1.4, 12), black, .61)
        panel('Pull post', (post[0], post[1]+outward*.7, post[2]),
              (dimensions[0], dimensions[1]-1.4, dimensions[2]), black, 1.)
        if screws:
            screw((post[0], -outward*18, post[2]), (0, -outward, 0))
