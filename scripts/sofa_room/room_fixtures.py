"""Generate link-local, Z-up GLBs and corresponding fixed collision boxes."""
import xml.etree.ElementTree as ET
from math import pi

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

from model import clear, numbers, origin


# Clear interior dimensions in metres.
WIDTH, DEPTH, HEIGHT = 8, 4.95, 3
WALL_THICKNESS = .10
WINDOW_WIDTH = 2


def finish(name, rgb, rough=.6, metal=0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    color = np.array(list(bytes.fromhex(rgb))) / 255.
    material.diffuse_color = (*color**2.2, 1)
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal


def box(name, material, center, size, bevel=.002):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(bpy.data.materials[material])
    part = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(part)
    part.location = center
    if bevel:
        if hasattr(mesh, 'use_auto_smooth'):  # Blender 3.6
            mesh.use_auto_smooth = True
        edge = part.modifiers.new('Edge radius', 'BEVEL')
        edge.width, edge.segments = min(bevel, min(size)*.4), 3
        edge.harden_normals = True
        part.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return part


def unwrap(mesh):
    """Project the 32 mm coating tile onto the dominant plane of each face."""
    uv = mesh.uv_layers.new().data
    for face in mesh.polygons:
        principal = max(range(3), key=lambda k: abs(face.normal[k]))
        u, v = (k for k in range(3) if k != principal)
        for i in face.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            uv[i].uv = p[u]/.032, p[v]/.032


def cylinder(name, material, center, radius, depth, axis, sides, rim):
    """Create a bevelled fixture cylinder using dimensions in mm."""
    rotation = {'Y': (pi/2, 0, 0), 'Z': (0, 0, 0), 'X': (0, pi/2, 0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius/1000, depth=depth/1000,
                                       location=tuple(v/1000 for v in center), rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(bpy.data.materials[material])
    for face in obj.data.polygons:
        face.use_smooth = (len(face.vertices) == 4 and sides > 6)
    bevel = obj.modifiers.new('Machined rim', 'BEVEL')
    bevel.width, bevel.segments = rim/1000, 3


def collision(link, name, center, size):
    if link.find(f"collision[@name='{name}']") is not None:
        name += f"_{len(link.findall('collision'))}"
    shape = ET.SubElement(link, 'collision', name=name)
    origin(shape, center)
    ET.SubElement(ET.SubElement(shape, 'geometry'), 'box', size=numbers(size))


def export(folder, link, name, build, *args):
    clear()
    build(link, *args)
    path = f'assets/{name}.glb'
    bpy.ops.export_scene.gltf(filepath=str(folder / path), export_format='GLB', export_apply=True,
                              export_yup=False, export_animations=False)
    visual = ET.SubElement(link, 'visual')
    ET.SubElement(ET.SubElement(visual, 'geometry'), 'mesh', filename=path)
