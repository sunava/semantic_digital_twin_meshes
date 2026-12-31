"""Public starting arrangement in the portable environment bundle."""
import json
import math
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

from sofa_assets import BLENDER, OBJECTS, ROOM, inspect_copy


def vector(element, key):
    return tuple(map(float, element.attrib[key].split()))


class SofaRoomTests(unittest.TestCase):
    @unittest.skipUnless(BLENDER, 'set BLENDER to exercise the room loader')
    def test_room_poses_mobility_and_collisions(self):
        inspect_copy(ROOM, Path(__file__).with_name('verify_room.py'))

    def setUp(self):
        self.scene = json.loads((ROOM / 'scene.json').read_text())
        self.model, = self.scene['models']
        self.robot = ET.parse(ROOM / self.model['urdf'])

    def test_room_envelope_with_open_side_and_window_wall(self):
        floor = self.robot.find("link/collision[@name='floor']")
        width, depth, thickness = vector(floor.find('geometry/box'), 'size')
        self.assertEqual((width, depth), (8, 4.95))
        self.assertEqual(vector(floor.find('origin'), 'xyz'), (4, 2.475, -thickness/2))
        self.assertIsNone(self.robot.find("link/collision[@name='ceiling']"))
        room = (ROOM / 'assets/room.glb').read_bytes()
        json_length, chunk_type = struct.unpack_from('<I4s', room, 12)
        self.assertEqual(chunk_type, b'JSON')
        gltf = json.loads(room[20:20 + json_length])
        for node in gltf['nodes'] + gltf['meshes']:
            self.assertFalse(node.get('name', '').startswith('ceiling'))
        for node in gltf['nodes']:
            self.assertGreaterEqual(node['translation'][1], depth/2 - 1e-5, node['name'])
        fixed = {joint.find('child').get('link'): vector(joint.find('origin'), 'xyz')
                 for joint in self.robot.findall("joint[@type='fixed']")}
        self.assertFalse(any(link.get('name').startswith('door_') for link in self.robot.findall('link')))
        self.assertFalse(any(name.startswith('door_') for name in fixed))
        self.assertFalse((ROOM / 'assets/door.glb').exists())
        self.assertEqual(self.model['links'], len(self.robot.findall('link')))
        windows = [pose for name, pose in fixed.items() if name.startswith('window_')]
        self.assertEqual(len(windows), 3)
        self.assertTrue(all(y == depth for x, y, z in windows))
        self.assertEqual(fixed['wall_screen'][0], 0)

    def test_wall_faces_meet_the_floor_edges(self):
        shell = self.robot.find("link[@name='room']")
        width, depth, _ = vector(shell.find("collision[@name='floor']/geometry/box"), 'size')
        walls = [shape for shape in shell.findall('collision') if shape.get('name').startswith('end_wall')]
        piers = [shape for shape in shell.findall('collision') if shape.get('name').startswith('pier')]
        self.assertEqual(len(walls), 2)
        self.assertEqual(len(piers), 4)
        self.assertEqual({vector(w.find('origin'), 'xyz')[0] for w in walls}, {-.05, width+.05})
        self.assertEqual({vector(p.find('origin'), 'xyz')[1] for p in piers}, {depth+.05})
        for shape in shell.findall('collision'):
            self.assertGreaterEqual(vector(shape.find('origin'), 'xyz')[1], depth/2, shape.get('name'))
        for wall in walls:
            self.assertEqual(vector(wall.find('geometry/box'), 'size'), (.1, depth, 3))
        for pier in piers:
            self.assertEqual(vector(pier.find('geometry/box'), 'size')[1:], (.1, 3))

    def test_twelve_independent_poses_arranged_around_the_stools_and_console(self):
        furniture = self.scene['objects']
        self.assertEqual(len(furniture), 12)
        self.assertEqual(len({obj['id'] for obj in furniture}), 12)
        poses = {}
        for obj in furniture:
            kind = obj['type']
            urdf = ROOM / obj['urdf']
            self.assertEqual(urdf, OBJECTS / kind / 'model.urdf')
            link, = ET.parse(urdf).findall('link')
            self.assertIsNone(self.robot.find(f"link[@name='{link.get('name')}']"))
            mesh = link.find('visual/geometry/mesh').get('filename')
            self.assertEqual(urdf.parent / mesh, ROOM / obj['mesh'])
            self.assertTrue((ROOM / obj['mesh']).is_file())
            x, y, z, qx, qy, qz, qw = obj['spawn']
            self.assertEqual((z, qx, qy), (0, 0, 0))
            self.assertAlmostEqual(math.hypot(qz, qw), 1)
            yaw = round(math.degrees(2*math.atan2(qz, qw)))
            poses.setdefault(kind, []).append((x, y, yaw))

        (large_x, large_y, facing), = poses['large_sofa']
        self.assertEqual(facing, 0)  # local front -Y, toward the open side
        self.assertGreater(large_y, 3.75)
        stools = poses['wooden_stool']
        self.assertEqual(len(stools), 4)
        self.assertTrue(all(abs(x-large_x) < 1 and 2.5 < y < large_y for x, y, _ in stools))
        small = poses['small_sofa']
        self.assertEqual(sum(turn == 180 and y < 2.5 for x, y, turn in small), 2)
        self.assertEqual(sum(turn == -90 and x > large_x+1 for x, y, turn in small), 1)
        west, east = sorted(poses['floor_lamp'])
        self.assertTrue(west[0] < 1 and east[0] > 7 and min(west[1], east[1]) > 4)
        self.assertEqual(len(poses['chair']), 2)
        self.assertTrue(all(x > 7 and y < 1.5 for x, y, _ in poses['chair']))

    def test_fixed_storage_preserves_all_sixteen_closed_joints(self):
        fixed = {joint.find('child').get('link'): joint
                 for joint in self.robot.findall("joint[@type='fixed']")}
        names = set()
        for kind, count in (('shelving_divider', 11), ('tv_console', 5)):
            self.assertEqual(fixed[kind].find('parent').get('link'), 'room')
            origin = fixed[kind].find('origin')
            self.assertAlmostEqual(vector(origin, 'rpy')[2], -math.pi/2)
            self.assertEqual(vector(origin, 'xyz')[2], 0)
            source = ET.parse(OBJECTS / kind / 'model.urdf')
            self.assertEqual(len(source.findall('joint')), count)
            for original in source.findall('joint'):
                name = original.get('name')
                names.add(name)
                joint = self.robot.find(f"joint[@name='{name}']")
                self.assertEqual(joint.get('type'), original.get('type'))
                for tag in ('origin', 'parent', 'child', 'axis', 'limit'):
                    self.assertEqual(joint.find(tag).attrib, original.find(tag).attrib)
        self.assertEqual(set(self.model['movableJoints']), names)
        self.assertEqual(len(self.robot.findall('joint')) - len(fixed), 16)
        trajectory = json.loads((ROOM / self.scene['trajectory']).read_text())
        self.assertEqual(trajectory['frames'][0], dict.fromkeys(names, 0))
        self.assertEqual(trajectory['objects'][0],
                         {obj['id']: obj['spawn'] for obj in self.scene['objects']})
        self.assertEqual(fixed['tv_screen'].find('parent').get('link'), 'tv_console')
        self.assertEqual(vector(fixed['tv_screen'].find('origin'), 'xyz')[2], .6)

    def test_portable_bundle_includes_model_documentation_and_local_links(self):
        folders = {Path(obj['semantics']).parent
                   for obj in self.scene['objects'] + self.scene['storage']}
        for folder in folders:
            self.assertTrue((ROOM / folder / 'README.md').is_file(), folder)

        for document in ROOM.rglob('*.md'):
            for link in re.findall(r'\]\(([^)]+)\)', document.read_text()):
                url = urlsplit(link)
                if url.scheme or not url.path:
                    continue
                target = (document.parent / unquote(url.path)).resolve()
                self.assertTrue(target.is_relative_to(ROOM) and target.is_file(),
                                f'{document.relative_to(ROOM)} links to {link}')

    def test_portable_bundle_carries_link_semantics(self):
        def local(path):
            path = path.resolve()
            self.assertTrue(path.is_relative_to(ROOM) and path.is_file(), path)
            return path.read_bytes()

        for obj in self.scene['objects'] + self.scene['storage']:
            semantics = ROOM / obj['semantics']
            self.assertEqual(semantics, OBJECTS / obj.get('type', obj.get('body')) / 'semantics.json')
            self.assertTrue(json.loads(local(semantics)))
        for mesh in self.robot.iter('mesh'):
            path = Path(mesh.get('filename'))
            data = local(ROOM / path)
            self.assertEqual(data[:4], b'glTF')
