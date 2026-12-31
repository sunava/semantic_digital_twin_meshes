"""Appearance of both display links in the portable environment."""
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from sofa_assets import check_embedded_maps, load_glb


ROOM = Path(__file__).resolve().parents[1] / 'environments' / 'aicor_sofa_room'


def display(name):
    model, = json.loads((ROOM / 'scene.json').read_text())['models']
    robot = ET.parse(ROOM / model['urdf'])
    mesh = robot.find(f"link[@name='{name}']/visual/geometry/mesh")
    return load_glb(ROOM / mesh.get('filename'))


def surfaces(gltf):
    for mesh in gltf['meshes']:
        for part in mesh['primitives']:
            yield part['attributes'], gltf['materials'][part['material']]


class DisplayTests(unittest.TestCase):
    def test_full_size_glass_transmits_without_a_printed_reflection(self):
        for name in ('wall_screen', 'tv_screen'):
            with self.subTest(name=name):
                gltf = display(name)
                for attrs, material in surfaces(gltf):
                    glass = material.get('extensions', {}).get('KHR_materials_transmission', {})
                    if glass.get('transmissionFactor', 0) <= 0:
                        continue
                    points = gltf['accessors'][attrs['POSITION']]
                    width, depth, height = (b-a for a, b in zip(points['min'], points['max']))
                    if width > 1 and height > .6 and depth > 0:
                        self.assertNotIn('baseColorTexture', material['pbrMetallicRoughness'])
                        self.assertNotIn('emissiveTexture', material)
                        break
                else:
                    self.fail(f'No full-size transmissive cover on {name}')

    def test_frame_finishes_include_embedded_colour_normal_and_surface_maps(self):
        for name in ('wall_screen', 'tv_screen'):
            with self.subTest(name=name):
                gltf = display(name)
                textured = False
                for attrs, material in surfaces(gltf):
                    pbr = material['pbrMetallicRoughness']
                    if 'metallicRoughnessTexture' not in pbr:
                        continue
                    textured = True
                    self.assertIn('TEXCOORD_0', attrs)
                    check_embedded_maps(gltf, material)
                self.assertTrue(textured, f'No textured finish on {name}')
