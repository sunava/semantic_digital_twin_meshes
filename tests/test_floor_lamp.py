"""Appearance delivered through the floor lamp's portable URDF."""
import unittest
import xml.etree.ElementTree as ET

from sofa_assets import OBJECTS, check_embedded_maps, load_glb


LAMP = OBJECTS / 'floor_lamp'


class FloorLampAppearanceTests(unittest.TestCase):
    def setUp(self):
        mesh = ET.parse(LAMP / 'model.urdf').find('link/visual/geometry/mesh')
        self.gltf = load_glb(LAMP / mesh.get('filename'))

    def test_satin_metal_embeds_colour_normal_and_finish_maps(self):
        for mesh in self.gltf['meshes']:
            for part in mesh['primitives']:
                material = self.gltf['materials'][part['material']]
                pbr = material['pbrMetallicRoughness']
                if 'metallicRoughnessTexture' not in pbr or pbr.get('metallicFactor', 1) < .5:
                    continue
                self.assertIn('TEXCOORD_0', part['attributes'])
                check_embedded_maps(self.gltf, material)
                return
        self.fail('No metallic finish with embedded texture maps on the lamp')

    def test_diffuser_transmits_and_emits_light_on_the_portable_mesh(self):
        for mesh in self.gltf['meshes']:
            for part in mesh['primitives']:
                material = self.gltf['materials'][part['material']]
                properties = material.get('extensions', {})
                transmission = properties.get('KHR_materials_transmission', {})
                if transmission.get('transmissionFactor', 0) > 0:
                    self.assertGreater(min(material.get('emissiveFactor', [0])), 0)
                    return
        self.fail('No translucent diffuser on the lamp')
