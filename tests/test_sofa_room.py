"""Check the portable sofa-room models without Blender or a simulator."""
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from sofa_assets import OBJECTS, check_embedded_maps, load_glb


def vector(element, key):
    return tuple(map(float, element.attrib[key].split()))


def collision_bounds(link):
    for shape in link.findall('collision'):
        center = vector(shape.find('origin'), 'xyz')
        geom, = shape.findall('geometry/*')
        if geom.tag == 'cylinder':
            diameter = 2 * float(geom.attrib['radius'])
            size = diameter, diameter, float(geom.attrib['length'])
        else:
            size = vector(geom, 'size')
        yield shape.get('name'), tuple((x-s/2, x+s/2) for x, s in zip(center, size))


class SofaChecks:
    def setUp(self):
        self.folder = OBJECTS / self.name
        self.robot = ET.parse(self.folder / 'model.urdf')
        self.link = self.robot.find('link')
        self.boxes = dict(collision_bounds(self.link))

    def test_portable_rigid_body_with_measured_dimensions(self):
        self.assertEqual(len(self.robot.findall('link')), 1)
        self.assertIsNone(self.robot.find('joint'))
        self.assertGreater(float(self.link.find('inertial/mass').get('value')), 0)
        inertia = self.link.find('inertial/inertia')
        for diagonal in ('ixx', 'iyy', 'izz'):
            self.assertGreater(float(inertia.get(diagonal)), 0)

        mesh = Path(self.link.find('visual/geometry/mesh').get('filename'))
        self.assertFalse(mesh.is_absolute())
        self.assertNotIn('..', mesh.parts)
        with (self.folder / mesh).open('rb') as file:
            self.assertEqual(file.read(4), b'glTF')

        expected = [(-self.width/2, self.width/2), (-.3937, .3937), (0, .7239)]
        for i, (low, high) in enumerate(expected):
            self.assertAlmostEqual(min(box[i][0] for box in self.boxes.values()), low)
            self.assertAlmostEqual(max(box[i][1] for box in self.boxes.values()), high)

    def test_upholstery_connected_to_four_feet_with_open_floor_below(self):
        feet = [box for box in self.boxes.values() if abs(box[2][0]) < 1e-7]
        self.assertEqual(len(feet), 4)
        for x, y, z in self.boxes.values():
            if z[0] < .12:
                self.assertGreater(min(map(abs, x)), self.minimum_foot_offset)
                self.assertLess(x[1] - x[0], .025)

        # A continuous path of touching parts must connect each arm and
        # cushion to the feet, even though all are represented as one link.
        pending = self.boxes.copy()
        connected = [feet[0]]
        while connected:
            current = connected.pop()
            for name, box in list(pending.items()):
                if all(min(b, d) >= max(a, c) - 1e-7
                       for (a, b), (c, d) in zip(current, box)):
                    connected.append(pending.pop(name))
        self.assertFalse(pending, list(pending))

    def test_usable_seat_surfaces_follow_the_sofa(self):
        info = json.loads((self.folder / 'semantics.json').read_text())
        self.assertEqual((info['units'], info['upAxis']), ('metres', 'Z'))
        self.assertEqual(info['dimensions'], [self.width, .7874, .7239])
        self.assertEqual(info['joints'], {})
        surfaces = info['surfaces']
        self.assertEqual(len(surfaces), self.seats)
        self.assertEqual(len({s['collision'] for s in surfaces}), self.seats)
        for surface in surfaces:
            self.assertEqual(surface['frame'], self.link.get('name'))
            self.assertEqual(surface['normal'], [0, 0, 1])
            x0, x1, y0, y1 = surface['bounds']
            z = surface['height']
            seat = self.boxes[surface['collision']]
            self.assertAlmostEqual(z, seat[2][1])
            self.assertTrue(seat[0][0] <= x0 < x1 <= seat[0][1])
            self.assertTrue(seat[1][0] <= y0 < y1 <= seat[1][1])
            self.assertGreater(x1-x0, .45)
            self.assertGreater(y1-y0, .45)
            for x, y, height in self.boxes.values():
                if height[1] > z + 1e-7:
                    self.assertTrue(x[1] <= x0 or x[0] >= x1 or y[1] <= y0 or y[0] >= y1)

    def test_movable_object_has_mass_in_its_link_frame(self):
        info = json.loads((self.folder / 'semantics.json').read_text())
        self.assertTrue(info['movable'])
        self.assertEqual(info['body'], self.link.get('name'))
        mass = float(self.link.find('inertial/mass').get('value'))
        self.assertAlmostEqual(info['physics']['massKilograms'], mass)
        x, y, z = vector(self.link.find('inertial/origin'), 'xyz')
        self.assertAlmostEqual(x, 0)
        self.assertTrue(-.3937 < y < .3937 and 0 < z < .7239)

    def test_upholstery_embeds_colour_grain_and_roughness(self):
        mesh = self.link.find('visual/geometry/mesh').get('filename')
        gltf = load_glb(self.folder / mesh)
        for item in gltf['meshes']:
            for primitive in item['primitives']:
                material = gltf['materials'][primitive['material']]
                pbr = material['pbrMetallicRoughness']
                if 'baseColorTexture' not in pbr:
                    continue
                self.assertIn('TEXCOORD_0', primitive['attributes'])
                self.assertIn('normalTexture', material)
                self.assertIn('metallicRoughnessTexture', pbr)
                check_embedded_maps(gltf, material)
                return
        self.fail('No upholstery texture on the sofa')


class LargeSofaTests(SofaChecks, unittest.TestCase):
    name = 'large_sofa'
    width = 2.04
    minimum_foot_offset = .75
    seats = 3


class SmallSofaTests(SofaChecks, unittest.TestCase):
    name = 'small_sofa'
    width = .9398
    minimum_foot_offset = .25
    seats = 1


class PortableObjectTestCase(unittest.TestCase):
    def assert_portable_body(self, folder: Path, dimensions: list[float]) -> ET.Element:
        robot = ET.parse(folder / 'model.urdf')
        link, = robot.findall('link')
        self.assertIsNone(robot.find('joint'))
        info = json.loads((folder / 'semantics.json').read_text())
        self.assertEqual((info['units'], info['upAxis']), ('metres', 'Z'))
        self.assertEqual(info['dimensions'], dimensions)
        self.assertEqual(info['joints'], {})
        self.assertTrue(info['movable'])
        self.assertEqual(info['body'], link.attrib['name'])

        mass, = link.findall('inertial/mass')
        self.assertGreater(float(mass.attrib['value']), 0)
        self.assertEqual(info['physics']['massKilograms'], float(mass.attrib['value']))
        self.assertTrue(info['physics']['massEstimated'])
        inertia, = link.findall('inertial/inertia')
        for diagonal in ('ixx', 'iyy', 'izz'):
            self.assertGreater(float(inertia.attrib[diagonal]), 0)

        visual, = link.findall('visual/geometry/mesh')
        mesh = Path(visual.attrib['filename'])
        self.assertFalse(mesh.is_absolute())
        self.assertNotIn('..', mesh.parts)
        self.assertTrue((folder / mesh).resolve().is_relative_to(folder))
        with (folder / mesh).open('rb') as file:
            self.assertEqual(file.read(4), b'glTF')
        bounds = dict(collision_bounds(link))
        w, d, h = dimensions
        for axis, (low, high) in enumerate(((-w/2, w/2), (-d/2, d/2), (0, h))):
            self.assertAlmostEqual(min(b[axis][0] for b in bounds.values()), low)
            self.assertAlmostEqual(max(b[axis][1] for b in bounds.values()), high)
        return link


class WoodenStoolTests(PortableObjectTestCase):
    def test_portable_stool_has_open_underside_and_movable_body(self):
        link = self.assert_portable_body(OBJECTS / 'wooden_stool', [.32, .32, .46])
        collision_boxes = dict(collision_bounds(link))

        # A 270 mm square volume must be accessible directly from below.
        for x, y, z in collision_boxes.values():
            self.assertTrue(x[1] <= -.135 or x[0] >= .135 or
                            y[1] <= -.135 or y[0] >= .135 or z[0] >= .43)


class FloorLampTests(PortableObjectTestCase):
    folder = OBJECTS / 'floor_lamp'

    def test_portable_lamp_moves_as_one_body(self) -> None:
        self.assert_portable_body(self.folder, [.62, .36, 1.94])

    def test_round_foot_and_two_separate_rods_support_the_uplight(self) -> None:
        robot = ET.parse(self.folder / 'model.urdf')
        link, = robot.findall('link')
        bounds = dict(collision_bounds(link))
        cylinders = {c.attrib['name'] for c in link.findall('collision')
                     if c.find('geometry/cylinder') is not None}
        self.assertIn('weighted_disc', cylinders)
        column = bounds['column']
        self.assertAlmostEqual(bounds['weighted_disc'][2][1], column[2][0])
        # Both rods should meet the curved head 72 mm below its top.
        head = bounds['uplight']
        self.assertAlmostEqual(head[2][0], 1.868)
        for rod in ('left_rod', 'right_rod'):
            self.assertIn(rod, cylinders)
            x, y, z = bounds[rod]
            self.assertAlmostEqual(z[0], column[2][1])
            self.assertAlmostEqual(z[1], head[2][0])
            self.assertTrue(column[0][0] <= x[0] < x[1] <= column[0][1])
            self.assertTrue(y[0] < 0 < y[1])
        self.assertLess(bounds['left_rod'][0][1], bounds['right_rod'][0][0])
