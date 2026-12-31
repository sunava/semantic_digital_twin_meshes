"""The fixed window wall as delivered in the portable environment."""
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from sofa_assets import check_embedded_maps, load_glb


ROOM = Path(__file__).resolve().parents[1] / 'environments' / 'aicor_sofa_room'


class WindowTests(unittest.TestCase):
    def setUp(self):
        model, = json.loads((ROOM / 'scene.json').read_text())['models']
        robot = ET.parse(ROOM / model['urdf'])
        windows = [link for link in robot.findall('link') if link.get('name').startswith('window_')]
        self.assertEqual(len(windows), 3)
        masters = {link.find('visual/geometry/mesh').get('filename') for link in windows}
        self.assertEqual(len(masters), 1)
        self.gltf = load_glb(ROOM / masters.pop())

    def test_both_lower_panes_and_transoms_transmit_light(self):
        openings = set()
        for node in self.gltf['nodes']:
            if 'mesh' not in node:
                continue
            for part in self.gltf['meshes'][node['mesh']]['primitives']:
                glass = self.gltf['materials'][part['material']]
                transmission = glass.get('extensions', {}).get('KHR_materials_transmission', {})
                if transmission.get('transmissionFactor', 0) < .9:
                    continue
                self.assertNotIn('baseColorTexture', glass['pbrMetallicRoughness'])
                self.assertNotIn('emissiveTexture', glass)
                points = self.gltf['accessors'][part['attributes']['POSITION']]
                x, _, z = node.get('translation', (0, 0, 0))
                width, depth, height = (b-a for a, b in zip(points['min'], points['max']))
                self.assertGreater(depth, 0)
                if width < .65:
                    continue
                side = 'right' if x+points['min'][0] > 0 else 'left'
                if z+points['min'][2] > 2.2 and height > .3:
                    openings.add(('upper', side))
                if z+points['max'][2] < 2.2 and height > 1.4:
                    openings.add(('lower', side))
        self.assertEqual(openings, {('upper', 'left'), ('upper', 'right'),
                                    ('lower', 'left'), ('lower', 'right')})

    def test_sill_has_embedded_colour_roughness_and_normal_maps(self):
        for mesh in self.gltf['meshes']:
            for part in mesh['primitives']:
                attrs = part['attributes']
                points = self.gltf['accessors'][attrs['POSITION']]
                width, depth, _ = (b-a for a, b in zip(points['min'], points['max']))
                if width > 1.99 and depth > .18:
                    material = self.gltf['materials'][part['material']]
                    pbr = material['pbrMetallicRoughness']
                    if 'baseColorTexture' not in pbr:
                        continue
                    self.assertIn('TEXCOORD_0', attrs)
                    check_embedded_maps(self.gltf, material)
                    return
        self.fail('No textured sill across the opening')
