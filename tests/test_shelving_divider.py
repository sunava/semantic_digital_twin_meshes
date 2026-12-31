"""Inspect the delivered divider through its URDF and portable GLBs."""
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from sofa_assets import BLENDER, OBJECTS, ROOM, check_embedded_maps, inspect_copy, load_glb


DIVIDER = OBJECTS / 'shelving_divider'


def finishes(link):
    mesh = link.find('visual/geometry/mesh')
    model = load_glb(DIVIDER / mesh.get('filename'))
    for item in model['meshes']:
        for part in item['primitives']:
            material = model['materials'][part['material']]
            pbr = material['pbrMetallicRoughness']
            if 'baseColorTexture' not in pbr:
                continue
            assert 'TEXCOORD_0' in part['attributes']
            check_embedded_maps(model, material)
            yield pbr['baseColorTexture']['index']


# Side openings observed through the window end, aisle end and mug bays.
OPEN_AT = {-1.516: (.199, .947), 1.1: (1.2745,), 1.516: (.573, 1.2745)}


def passages():
    for x, rows in OPEN_AT.items():
        for z in (.199, .573, .947, 1.2745):
            for depth in (-.33, -.181, -.033):
                for dz in (-.11, 0, .11):
                    yield (x-.04, depth, z+dz), (1, 0, 0), .08, z in rows

    # Above the oak panel there is a sightline from the lounge to the
    # bench and another down into the same recess from above.
    for x in (-1.225, -.90, -.525, -.15, .275):
        open_bay = -.925 < x < -.125
        for z in (1.16, 1.275, 1.39):
            yield (x, -.4, z), (0, 1, 0), .45, open_bay
        for depth in (-.33, -.181, -.033):
            yield (x, depth, 1.55), (0, 0, -1), .38, open_bay
            yield (x, depth, 1.16), (0, 0, -1), .05, False

    # Stop above the upright panels so they cannot mask a missing rail.
    for x in (-.925, -.125):
        for depth in (-.33, -.181, -.033):
            yield (x, depth, 1.45), (0, 0, -1), .03, False
            # The black frame stands proud of the two grey inserts.
            outside = x + (-.03 if x < -.525 else .03)
            yield (outside, depth, 1.45), (0, 0, -1), .03, True
    for depth in (-.358, -.004):
        yield (-.525, depth, 1.45), (0, 0, -1), .03, False


class DividerTests(unittest.TestCase):
    def test_openings_through_matching_colliders_in_divider_and_room(self):
        for path in (DIVIDER / 'model.urdf', ROOM / 'environment.urdf'):
            fixed = ET.parse(path).find("link[@name='shelving_divider']")
            boxes = []
            for shape in fixed.iter('collision'):
                center = map(float, shape.find('origin').get('xyz').split())
                size = map(float, shape.find('geometry/box').get('size').split())
                boxes.append([(a-s/2, a+s/2) for a, s in zip(center, size)])
            for p, direction, length, clear in passages():
                end = [a + d*length for a, d in zip(p, direction)]
                blocked = any(all(lo < max(a, b) and hi > min(a, b)
                                  for (lo, hi), a, b in zip(box, p, end)) for box in boxes)
                self.assertEqual(clear, not blocked, (path, p))

    def test_room_links_use_the_divider_meshes(self):
        robot = ET.parse(ROOM / 'environment.urdf')
        for link in ET.parse(DIVIDER / 'model.urdf').iter('link'):
            mesh = link.find('visual/geometry/mesh').get('filename')
            frame = robot.find(f"link[@name='{link.get('name')}']")
            assembled = ROOM / frame.find('visual/geometry/mesh').get('filename')
            self.assertEqual(DIVIDER / mesh, assembled)

    def test_every_leaf_has_an_embedded_surface_finish(self):
        robot = ET.parse(DIVIDER / 'model.urdf')
        self.assertEqual(len(robot.findall('joint')), 11)
        for joint in robot.findall('joint'):
            name = joint.find('child').get('link')
            self.assertTrue(set(finishes(robot.find(f"link[@name='{name}']"))), name)

    def test_fixed_cabinet_has_separate_oak_paint_and_fabric_maps(self):
        robot = ET.parse(DIVIDER / 'model.urdf')
        fixed = robot.find("link[@name='shelving_divider']")
        self.assertGreaterEqual(len(set(finishes(fixed))), 3)

    @unittest.skipUnless(BLENDER, 'set BLENDER to exercise the published loader')
    def test_loaded_supports_and_fittings_with_all_doors_open(self):
        inspect_copy(DIVIDER, __file__)

    @unittest.skipUnless(BLENDER, 'set BLENDER to check door clearances')
    def test_door_clearance_throughout_travel(self):
        inspect_copy(DIVIDER, Path(__file__).with_name('verify_storage.py'))


def inspect_divider():
    import bpy
    from sofa_assets import load_model
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    load_model(Path.cwd())
    scene = bpy.context.scene
    bpy.ops.aicor_sofa_room.set_pose_preset(preset='OPEN')
    graph = bpy.context.evaluated_depsgraph_get()
    info = json.loads(Path('semantics.json').read_text())
    for start, direction, length, clear in passages():
        hit, *_ = scene.ray_cast(graph, start, direction, distance=length)
        assert hit != clear, start
    for area in info['surfaces']:
        x0, x1, y0, y1 = area['bounds']
        for i in range(11):
            for j in range(11):
                start = (x0 + (x1-x0)*i/10, y0 + (y1-y0)*j/10, area['height']+.01)
                hit, point, *_ = scene.ray_cast(graph, start, (0, 0, -1))
                assert hit and abs(point.z-area['height']) < .003, (area['name'], start, point)
    # The roughly 370 mm deep cabinet has black cross rails at both ends
    # of each top bay. Sight down onto the exposed rail halfway along it.
    for x in (-1.516, -.925, -.125):
        hit, point, *_ = scene.ray_cast(graph, (x, -.181, 1.92), (0, 0, -1))
        assert hit and abs(point.z-1.81) < .001, (x, point)
    for volume in info['storage']:
        x, y, z = volume['center']
        w, d, h = volume['size']
        for u in (-.49, 0, .49):
            for v in (-.49, 0, .49):
                start = (x+u*w, y-.5*d+.0001, z+v*h)
                hit, *_ = scene.ray_cast(graph, start, (0, 1, 0), distance=d-.0002)
                assert not hit, (volume['name'], start)

    for name, joint in info['joints'].items():
        control = scene.objects[name]
        outward = Vector(joint['handle']['outward'])
        grip = Vector(joint['handle']['center'])

        direction = control.matrix_world.to_3x3() @ outward
        center = control.matrix_world @ grip
        hit, point, _, _, obj, _ = scene.ray_cast(graph, center+.02*direction, -direction)
        assert hit and obj in control.children_recursive, (name, obj)
        assert abs((point-center).length-.006) < .0001, name

        def depth(x, z):
            origin = control.matrix_world @ (Vector((x, 0, z)) - .032*outward)
            hit, point, _, _, obj, _ = scene.ray_cast(graph, origin, direction)
            assert hit and obj in control.children_recursive, (name, obj)
            return .032 - (point-origin).length

        # The inner face of the leaf is 18 mm from its front. Both pull
        # fasteners should be visible from inside an open cupboard.
        assert abs(depth(grip.x, 0)-.018) < .0001, name
        for sign in (-1, 1):
            head = depth(grip.x+.002, sign*.064)
            assert .0182 < head < .020, (name, head)
            # Locate a raised hinge plate in each half of the same leaf.
            x = .014 if grip.x > 0 else -.014
            assert any(depth(x, sign*z*.001) > .019
                       for z in range(75, 141, 5)), (name, sign)


if __name__ == '__main__':
    inspect_divider()
