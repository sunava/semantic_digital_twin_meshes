"""Rebuild the wooden stool GLB using its published URDF dimensions."""
import sys
import xml.etree.ElementTree as ET
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oak
from room_paths import OBJECTS


def coating(name, rgb, roughness, metallic=0.):
    if name not in bpy.data.materials:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        mat.diffuse_color = (*rgb, 1)
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = roughness
        shader.inputs['Metallic'].default_value = metallic
    return bpy.data.materials[name]


def part(name, sections, material, *, rounded_ends=False):
    """Join closed cross sections from one capped end to the other, in mm."""
    bm = bmesh.new()
    rings = [[bm.verts.new(Vector(p)*.001) for p in section] for section in sections]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            bm.faces.new([a[i-1], a[i], b[i], b[i-1]])
    caps = [bm.faces.new(r) for r in (rings[0], rings[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if rounded_ends:
        across = [e for cap in caps for e in cap.edges if e.calc_length() < .001]
        bmesh.ops.bevel(bm, geom=across, offset=.0018, segments=6, affect='EDGES')
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if rounded_ends:
        if hasattr(mesh, 'use_auto_smooth'):
            mesh.use_auto_smooth = True
        bevel = obj.modifiers.new('Coated rim', 'BEVEL')
        bevel.width = .00012
        bevel.segments = 3
        bevel.harden_normals = True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    else:
        for face in mesh.polygons:
            face.use_smooth = True


def turned(name, center, axis, profile, material):
    along = Vector(axis)
    u = along.orthogonal().normalized()
    v = along.cross(u)
    circle = [u*cos(i*pi/16) + v*sin(i*pi/16) for i in range(32)]
    part(name, [[Vector(center) + along*h + d*r for d in circle] for h, r in profile], material)


def band(x, y):
    # Bend a single strip around the 1 mm roundover on the panel corner.
    path = [(66, 158, 0, 1)]
    for i in range(13):
        a = i*pi/24
        path.append((158, 158, sin(a), cos(a)))
    path.append((158, 66, 1, 0))
    section = [(1, 320.5), (1.55, 320.5), (1.55, 351.5), (1, 351.5)]
    strip = [[(x*(u+du*r), y*(v+dv*r), z) for r, z in section] for u, v, du, dv in path]
    part('Corner band', strip, coating('Black oxide', (.007, .006, .005), .395, .56),
         rounded_ends=True)

    steel = coating('Blackened fastener', (.108, .081, .045), .34, .81)
    head = [(0, 2.45), (.13, 2.45), (.3, 2.17), (.42, 1.56), (.45, .68)]
    for u in (84, 137):
        turned('Rivet', (x*u, y*159.55, 336), (0, y, 0), head, steel)
        turned('Rivet', (x*159.55, y*u, 336), (x, 0, 0), head, steel)


def seat(center, size):
    # Allow 0.1 micrometre per edge for float32 round-trip error in the
    # loader's Z-up rotation. A corner ray otherwise skims outside the mesh.
    size = (size[0]+2e-7, size[1]+2e-7, size[2])
    obj = oak.board('Seat', center, size, 2, radius=0, crosscut=True)
    # The placement surface extends right to the four corners. Round only
    # the upper rim so a vertical ray still contacts the corner within 3 mm.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    top = max(bm.faces, key=lambda face: face.normal.z)
    bmesh.ops.bevel(bm, geom=list(top.edges), offset=.0016, profile=.5,
                    segments=6, affect='EDGES')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def panel(name, center, size, index):
    # Leave room for the four 1.8 mm domed glides inside the fixed envelope.
    center = (*center[:2], center[2]+.0009)
    size = (*size[:2], size[2]-.0018)
    obj = oak.board(name, center, size, 2, radius=.001, crosscut=True,
                    offset=(.067*index, .113*index))

    # Recess the internal rail into the wall. The opening must still admit
    # the full 278 mm square marked out by the underside storage annotation.
    normal = Vector((*center[:2], 0)).normalized()
    across = Vector((normal.y, normal.x, 0))
    width_axis = 0 if normal.y else 1
    midpoint = Vector((0, 0, .057))
    bpy.ops.mesh.primitive_cube_add(size=1, location=midpoint+.139*normal)
    cutter = bpy.context.object
    # Assign the recess faces explicitly. A cutter without a material can
    # leave an invalid slot index on the boolean output in Blender 3.6.
    cutter.data.materials.append(obj.data.materials[0])
    cutter.dimensions = (.276, .004, .038) if normal.y else (.004, .276, .038)
    bpy.context.view_layer.update()
    groove = obj.modifiers.new('Rail recess', 'BOOLEAN')
    groove.object = cutter
    groove.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    dimensions = (.2757, .00153, .0377) if normal.y else (.00153, .2757, .0377)
    oak.board('Inset rail', midpoint+.140235*normal, dimensions, width_axis,
              radius=.00034, offset=(.097*index, .152*index))

    brass = coating('Aged brass', (.32, .185, .052), .344, .86)
    for distance in (-104, 0, 104):
        position = 1000*midpoint + distance*across + 139.47*normal
        turned('Countersunk screw', position, -normal,
               [(0, 4.1), (.12, 4.1), (.32, 3.64), (.44, 2.98), (.41, 1.74), (.13, 1.58)],
               brass)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder = OBJECTS / 'wooden_stool'
    link = ET.parse(folder / 'model.urdf').find('link')
    for index, collision in enumerate(link.findall('collision')):
        name = collision.attrib['name']
        center = tuple(map(float, collision.find('origin').attrib['xyz'].split()))
        size = tuple(map(float, collision.find('geometry/box').attrib['size'].split()))
        if name == 'seat':
            seat(center, size)
        else:
            panel(name, center, size, index)
    for x in (-1, 1):
        for y in (-1, 1):
            band(x, y)
            turned('Glide', (x*149, y*149, 1.8), (0, 0, -1),
                   [(0, 8.3), (.72, 8.36), (1.42, 7.63), (1.8, 6.65),
                    (1.8, 5.17), (1.61, 4.26), (.56, 3.57)],
                   coating('Brown glide', (.164, .054, .033), .53))
    output = folder / link.find('visual/geometry/mesh').attrib['filename']
    output.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB', export_apply=True,
                              export_yup=False, export_animations=False)


if __name__ == '__main__':
    build()
