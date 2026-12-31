import json
import unittest
import xml.etree.ElementTree as ET

from sofa_assets import OBJECTS


CHAIR_FOLDER = OBJECTS / 'chair'


def xyz(element, key):
    return tuple(map(float, element.attrib[key].split()))


class ChairTests(unittest.TestCase):
    def setUp(self):
        self.metadata = json.loads((CHAIR_FOLDER / "semantics.json").read_text(encoding="utf-8"))
        self.chair = self.metadata["chair"]
        self.robot = ET.parse(CHAIR_FOLDER / "model.urdf").getroot()
        self.link = self.robot.find("link")

    def test_chair_is_one_independent_body(self):
        self.assertEqual(len(self.robot.findall("link")), 1)
        self.assertIsNone(self.robot.find("joint"))
        self.assertEqual(self.link.get("name"), self.chair["body"])
        mesh = self.link.find("visual/geometry/mesh")
        self.assertEqual(mesh.get("filename"), "assets/chair.glb")
        mass = float(self.link.find("inertial/mass").get("value"))
        self.assertGreater(mass, 0)
        self.assertAlmostEqual(mass, self.metadata["physics"]["massKilograms"])

    def test_all_four_glides_reach_ground_level(self):
        feet = set()
        for shape in self.link.findall("collision"):
            cylinder = shape.find("geometry/cylinder")
            if cylinder is not None:
                x, y, z = xyz(shape.find("origin"), "xyz")
                feet.add((x, y))
                self.assertAlmostEqual(z - float(cylinder.get("length")) / 2, 0.0)
        self.assertEqual(len(feet), 4)

    def test_seat_surface_and_open_frame(self):
        seat = self.chair["seat"]
        surface = seat["surface"]
        collision = self.link.find(f"collision[@name='{seat['collision']}']")
        x, y, z = xyz(collision.find("origin"), "xyz")
        w, d, h = xyz(collision.find("geometry/box"), "size")
        self.assertEqual(surface["bounds"], [x - w / 2, x + w / 2, y - d / 2, y + d / 2])
        self.assertAlmostEqual(z + h / 2, surface["height"])
        self.assertAlmostEqual(surface["height"], self.chair["dimensions"][2])
        # A 30 cm cube should fit between the uprights at mid-height.
        for shape in self.link.findall("collision"):
            box = shape.find("geometry/box")
            if box is None:
                continue
            center = xyz(shape.find("origin"), "xyz")
            sizes = xyz(box, "size")
            gaps = [abs(c - p) - s / 2 for c, p, s in zip(center, (0, 0, 0.25), sizes)]
            self.assertGreaterEqual(max(gaps), 0.15, shape.get("name"))
