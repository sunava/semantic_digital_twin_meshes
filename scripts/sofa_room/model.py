"""Generate Z-up visual meshes and URDF primitives from the same link-local geometry."""
import json
import xml.etree.ElementTree as ET

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import leather
from panels import panel
from room_paths import OBJECTS

# sRGB, roughness, metallic and effective bulk density in kg/m³ (including voids).
FINISH = {
    'leather': (leather.COLOUR, leather.ROUGHNESS, 0, 85), 'piping': (leather.PIPING, .38, 0, 80),
    'chrome': ('d8dadd', .135, .97, 3200), 'rubber': ('bebdb5', .56, 0, 1000),
}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    color, roughness, metal, _ = FINISH[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    rgb = np.array(list(bytes.fromhex(color))) / 255.
    mat.diffuse_color = (*rgb**2.2, 1)
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metal
    if name == 'leather':
        leather.upholstery(mat.node_tree, shader, rgb, roughness)
    return mat


def numbers(values):
    return ' '.join(f'{v:.10g}' for v in values)


def origin(node, xyz):
    ET.SubElement(node, 'origin', xyz=numbers(xyz), rpy='0 0 0')


def dump(file, data):
    file.write_text(json.dumps(data, indent=2) + '\n')


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Model:
    def __init__(self, name, size, note):
        clear()
        self.name = name
        self.folder = OBJECTS / name
        (self.folder / 'assets').mkdir(parents=True, exist_ok=True)
        self.robot = ET.Element('robot', name=name)
        self.info = dict(units='metres', upAxis='Z', dimensions=size, notes=note,
                         surfaces=[], storage=[], joints={})
        self.link = ET.SubElement(self.robot, 'link', name=name)
        self.parts = []

    def surface(self, name, x, y, z, width, depth, *, collision):
        bounds = [x-width/2, x+width/2, y-depth/2, y+depth/2]
        self.info['surfaces'].append(dict(
            name=name, frame=self.name, height=z,
            bounds=[round(v, 7) for v in bounds], normal=[0, 0, 1], collision=collision,
        ))

    def cushion(self, name, kind, center, size):
        panel(name, kind, center, size, material('leather'), material('piping'),
              single=self.name == 'small_sofa')
        self.collision(name, 'leather', center, size)

    def part(self, name, finish, center, size, bevel=.002):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = Vector(a*b for a, b in zip(v.co, size))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        mesh.materials.append(material(finish))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = center
        if bevel:
            if hasattr(mesh, 'use_auto_smooth'):  # Blender 3.6 weighted normals
                mesh.use_auto_smooth = True
            edge = obj.modifiers.new('Edge radius', 'BEVEL')
            edge.width = min(bevel, min(size)*.46)
            edge.segments = 5
            edge.harden_normals = True
            obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
        self.collision(name, finish, center, size)

    def collision(self, name, finish, center, size):
        node = ET.SubElement(self.link, 'collision', name=name)
        origin(node, center)
        geometry = ET.SubElement(node, 'geometry')
        x, y, z = size
        mass = x*y*z*FINISH[finish][3]
        ET.SubElement(geometry, 'box', size=numbers(size))
        diag = [(y*y+z*z)/12, (x*x+z*z)/12, (x*x+y*y)/12]
        self.parts.append((mass, np.array(center), mass*np.diag(diag)))

    def inertia(self):
        total = sum(m for m, _, _ in self.parts)
        center = sum(m*p for m, p, _ in self.parts) / total
        tensor = np.zeros((3, 3))
        for mass, pos, local in self.parts:
            d = pos - center
            tensor += local + mass*(np.dot(d, d)*np.eye(3) - np.outer(d, d))
        center[np.abs(center) < 1e-12] = 0
        tensor[np.abs(tensor) < 1e-12] = 0
        inertial = ET.SubElement(self.link, 'inertial')
        origin(inertial, center)
        mass = f'{total:.9g}'
        ET.SubElement(inertial, 'mass', value=mass)
        self.info['physics'] = dict(massKilograms=float(mass), massEstimated=True)
        ET.SubElement(inertial, 'inertia', **{
            'i'+'xyz'[i]+'xyz'[j]: f'{tensor[i,j]:.9g}' for i in range(3) for j in range(i, 3)
        })

    def save(self):
        self.inertia()
        path = f'assets/{self.name}.glb'
        bpy.ops.export_scene.gltf(filepath=str(self.folder / path), export_format='GLB',
                                  export_apply=True, export_yup=False,
                                  export_cameras=False, export_lights=False)
        visual = ET.SubElement(self.link, 'visual')
        ET.SubElement(ET.SubElement(visual, 'geometry'), 'mesh', filename=path)
        ET.indent(self.robot, space='  ')
        ET.ElementTree(self.robot).write(self.folder / 'model.urdf',
                                         encoding='utf-8', xml_declaration=True)
        dump(self.folder / 'semantics.json', self.info)
