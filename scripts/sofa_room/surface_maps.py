"""Pack procedural colour, normal and surface maps into exportable materials."""
import bpy
import numpy as np


def texture(tree, name, values, *, colour=False):
    height, width, _ = values.shape
    image = bpy.data.images.new(name, width, height, alpha=False, is_data=not colour)
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[:, :, :3] = values
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    return node.outputs['Color']


def base_colour(tree, shader, name, values):
    tree.links.new(texture(tree, name, values, colour=True), shader.inputs['Base Color'])


def normal_map(tree, shader, name, values):
    bump = tree.nodes.new('ShaderNodeNormalMap')
    tree.links.new(texture(tree, name, values), bump.inputs['Color'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])


def finish_map(tree, shader, name, values):
    # glTF uses green for roughness and blue for metallic. A scalar
    # roughness map leaves the material's fixed metallic value in place.
    channels = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(texture(tree, name, values), channels.inputs[0])
    tree.links.new(channels.outputs[1], shader.inputs['Roughness'])
    if values.shape[2] == 3:
        tree.links.new(channels.outputs[2], shader.inputs['Metallic'])
