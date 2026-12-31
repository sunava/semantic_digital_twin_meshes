"""Inspect the TV console through the portable GLBs and published loader."""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from sofa_assets import BLENDER, OBJECTS, ROOM, check_embedded_maps, inspect_copy, load_glb


CONSOLE = OBJECTS / 'tv_console'


class TVConsoleTests(unittest.TestCase):
    @unittest.skipUnless(BLENDER, 'set BLENDER to exercise the published loader')
    def test_drawer_interiors_and_retracting_door_stays_in_standalone_copy(self):
        inspect_copy(CONSOLE, __file__)

    @unittest.skipUnless(BLENDER, 'set BLENDER to exercise the room loader')
    def test_retracting_door_stays_in_assembled_room(self):
        inspect_copy(ROOM, __file__)

    @unittest.skipUnless(BLENDER, 'set BLENDER to check drawer and flap clearances')
    def test_drawer_and_flap_clearance_throughout_travel(self):
        inspect_copy(CONSOLE, Path(__file__).with_name('verify_storage.py'))

    def test_cabinet_and_each_front_embed_their_surface_finish(self):
        for link in ET.parse(CONSOLE / 'model.urdf').iter('link'):
            path = CONSOLE / link.find('visual/geometry/mesh').get('filename')
            gltf = load_glb(path)
            mapped = False
            for mesh in gltf['meshes']:
                for part in mesh['primitives']:
                    material = gltf['materials'][part['material']]
                    pbr = material['pbrMetallicRoughness']
                    if 'baseColorTexture' not in pbr:
                        continue
                    mapped = True
                    self.assertIn('TEXCOORD_0', part['attributes'])
                    check_embedded_maps(gltf, material)
            self.assertTrue(mapped, path.name)


def inspect_console():
    import bpy
    from sofa_assets import load_model

    bpy.ops.wm.read_factory_settings(use_empty=True)
    load_model(Path.cwd())
    manager = bpy.context.window_manager
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    if Path('scene.json').exists():
        inspect_stays(manager, scene, graph)
        return
    # The round black rail runs ahead of the inset top and over each drawer.
    for x in (-.8, 0, .8):
        hit, point, *_ = scene.ray_cast(graph, (x, -.2, .590), (0, 1, 0))
        assert hit and point.y < -.17, (x, point)
    for side, x in (('left', -.8), ('centre', 0), ('right', .8)):
        manager.aicor_sofa_room_pose_target = f'tv_console_{side}_drawer_joint'
        manager.aicor_sofa_room_opening = 1.
        # Probe both projecting slide profiles on the extended drawer.
        for sign in (-1, 1):
            hit, point, *_ = scene.ray_cast(graph, (x+sign*.40, -.3, .472), (-sign, 0, 0))
            assert hit and .3765 < abs(point.x-x) < .382, (side, point)
        # A visible row of through-holes near the top of the back wall.
        holes = 0
        was_solid = True
        for i in range(-300, 301):
            hit, *_ = scene.ray_cast(graph, (x+i/1000, -.16, .55), (0, 1, 0), distance=.03)
            holes += was_solid and not hit
            was_solid = hit
        assert holes >= 40, (side, holes)
        for dx in (-.36, 0., .36):
            for y in (-.478, -.313, -.148):
                hit, point, *_ = scene.ray_cast(graph, (x+dx, y, .49), (0, 0, -1))
                assert hit and abs(point.z-.435) < .001, (side, point)
        manager.aicor_sofa_room_opening = 0.
    inspect_stays(manager, scene, graph)


def inspect_stays(manager, scene, graph):
    from mathutils import Vector

    # Sight across both stays at several points between their attachments.
    # Check every degree, including the first few mm of pay-out.
    for side, x in (('left', -.8), ('right', .8)):
        name = f'tv_console_{side}_flap_joint'
        joint = scene.objects[name]
        base = joint.parent.matrix_world
        rotation = base.to_3x3()
        manager.aicor_sofa_room_pose_target = name
        for step in range(91):
            manager.aicor_sofa_room_opening = step/90
            for sign in (-1, 1):
                # The hinge barrel stays concentric with the pivot.
                hit, pos, *_ = scene.ray_cast(graph, base @ Vector((x+sign*.35, -.177, .045)),
                                             rotation @ Vector((0, 0, 1)))
                assert hit and abs((base.inverted() @ pos).z-.051) < .001, (side, sign, step, pos)
                eye = joint.matrix_world @ Vector((sign*.381, .0223, .132))
                outlet = base @ Vector((x+sign*.3814, -.131, .212))
                for t in (.15, .55, .86):
                    point = eye.lerp(outlet, t)
                    direction = rotation @ Vector((sign, 0, 0))
                    hit, pos, *_ = scene.ray_cast(graph, point-.012*direction, direction, distance=.012)
                    assert hit and (point-pos).length < .001, (side, sign, step, t, pos)
        manager.aicor_sofa_room_opening = 0.


if __name__ == '__main__':
    inspect_console()
