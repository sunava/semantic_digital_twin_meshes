"""Sweep the imported visual triangles inside either standalone cabinet."""
from sofa_assets import load_model
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


class Part:
    def __init__(self, obj):
        self.obj = obj
        self.corners = np.array(obj.bound_box)
        self.vertices = [v.co.copy() for v in obj.data.vertices]
        self.triangles = [t.vertices[:] for t in obj.data.loop_triangles]
        assert self.triangles, obj.name
        self.update()

    def update(self):
        self.matrix = self.obj.matrix_world.copy()
        self.tree = None
        a = np.array(self.matrix)
        world = self.corners @ a[:3, :3].T + a[:3, 3]
        self.low = world.min(axis=0)
        self.high = world.max(axis=0)

    def geometry(self):
        if self.tree is None:
            self.tree = BVHTree.FromPolygons([self.matrix @ v for v in self.vertices],
                                             self.triangles, all_triangles=True)
        return self.tree


def check(parts, obstacles, target, step):
    # Cull on transformed boxes, but reject only actual triangle intersections.
    low = np.array([p.low for p in obstacles])
    high = np.array([p.high for p in obstacles])
    for part in parts:
        hits = ((part.low < high) & (part.high > low)).all(axis=1)
        for i in np.flatnonzero(hits):
            other = obstacles[i]
            if part.geometry().overlap(other.geometry()):
                raise AssertionError((target, step, part.obj.name, other.obj.name))


def verify(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    load_model(folder)
    manager = bpy.context.window_manager
    robot = ET.parse(folder / 'model.urdf')
    visuals = set(bpy.data.collections['Visual Meshes'].objects)
    groups = {}
    steps = {}
    for joint in robot.iter('joint'):
        name = joint.get('name')
        control = bpy.data.objects[name]
        meshes = visuals.intersection(control.children_recursive)
        groups[name] = [Part(o) for o in meshes if o.type == 'MESH']
        assert groups[name] and control['Open'] == 0, name
        steps[name] = 32 if joint.get('type') == 'prismatic' else 90
        visuals -= meshes
    fixed = [Part(o) for o in visuals if o.type == 'MESH']
    assert fixed

    for target, count in [*steps.items(), ('ALL', max(steps.values()))]:
        manager.aicor_sofa_room_pose_target = target
        selected = groups if target == 'ALL' else {target: groups[target]}
        static = fixed + [obj for name in groups if name not in selected for obj in groups[name]]
        for step in range(count+1):
            manager.aicor_sofa_room_opening = step/count
            for name in groups:
                expected = step/count if name in selected else 0
                assert abs(bpy.data.objects[name]['Open'] - expected) < 1e-6, name
            obstacles = static.copy()
            for parts in selected.values():
                for part in parts:
                    part.update()
                check(parts, obstacles, target, step)
                obstacles.extend(parts)
        manager.aicor_sofa_room_opening = 0.
        for parts in selected.values():
            for part in parts:
                part.update()
        print(target, count+1, 'poses clear of other links', flush=True)


if __name__ == '__main__':
    verify(Path.cwd())
