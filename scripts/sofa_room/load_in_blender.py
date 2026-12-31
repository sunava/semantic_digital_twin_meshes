"""Run in Blender's Text Editor in an empty scene. Use the Sofa Room sidebar to set joint poses."""
import json
import xml.etree.ElementTree as ET
from math import pi
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion


POSE_PRESETS = (
    ('INITIAL', 'Initial', 'Restore the recorded initial joint positions'),
    ('CLOSED', 'Closed', 'Move to the lower joint limits'),
    ('HALF_OPEN', 'Half-open', 'Move halfway between the joint limits'),
    ('OPEN', 'Open', 'Move to the upper joint limits'),
)
PRESET_FRACTIONS = {'INITIAL': None, 'CLOSED': 0., 'HALF_OPEN': .5, 'OPEN': 1.}
ALL_TARGET = (('ALL', 'All', 'Move all storage joints'),)
POSE_SESSIONS = 'aicor_sofa_room_pose_sessions'


def pose_session(scene):
    return bpy.app.driver_namespace.get(POSE_SESSIONS, {}).get(scene.as_pointer(), ({}, ALL_TARGET))


def target_items(self, context):
    if context is None or context.scene is None:
        return ALL_TARGET
    return pose_session(context.scene)[1]


def pose_targets(scene, target):
    controls, _ = pose_session(scene)
    names = controls if target == 'ALL' else (target,)
    targets = []
    for name in names:
        frame = scene.objects.get(name)
        if name in controls and frame is not None and 'Open' in frame:
            targets.append((frame, controls[name]))
    return targets


def apply_pose(context, targets, fraction):
    for frame, initial in targets:
        frame['Open'] = initial if fraction is None else fraction
        frame.update_tag()
    context.view_layer.update()
    if context.area and context.area.type == 'VIEW_3D':
        context.area.tag_redraw()


def get_opening(manager):
    targets = pose_targets(bpy.context.scene, manager.aicor_sofa_room_pose_target)
    return sum(frame['Open'] for frame, _ in targets) / len(targets) if targets else 0.


def set_opening(manager, fraction):
    context = bpy.context
    targets = pose_targets(context.scene, manager.aicor_sofa_room_pose_target)
    apply_pose(context, targets, fraction)


class AICORSOFA_OT_set_pose_preset(bpy.types.Operator):
    bl_idname = 'aicor_sofa_room.set_pose_preset'
    bl_label = 'Set Sofa Room Pose'
    bl_options = {'UNDO'}

    preset: bpy.props.EnumProperty(items=POSE_PRESETS)

    @classmethod
    def poll(cls, context):
        return bool(pose_targets(context.scene, 'ALL'))

    def execute(self, context):
        targets = pose_targets(context.scene, context.window_manager.aicor_sofa_room_pose_target)
        if not targets:
            self.report({'WARNING'}, 'The selected joint is unavailable')
            return {'CANCELLED'}
        apply_pose(context, targets, PRESET_FRACTIONS[self.preset])
        return {'FINISHED'}


class AICORSOFA_PT_pose_presets(bpy.types.Panel):
    bl_label = 'Pose Presets'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Sofa Room'

    @classmethod
    def poll(cls, context):
        return bool(pose_targets(context.scene, 'ALL'))

    def draw(self, context):
        manager = context.window_manager
        self.layout.prop(manager, 'aicor_sofa_room_pose_target')
        targets = pose_targets(context.scene, manager.aicor_sofa_room_pose_target)
        controls = self.layout.column(align=True)
        controls.enabled = bool(targets)
        fractions = {frame['Open'] for frame, _ in targets}
        label = 'Opening (mixed)' if len(fractions) > 1 else 'Opening'
        controls.prop(manager, 'aicor_sofa_room_opening', text=label, slider=True)
        for preset, label, _ in POSE_PRESETS:
            controls.operator(AICORSOFA_OT_set_pose_preset.bl_idname, text=label).preset = preset


def register_pose_controls(scene, controls):
    # Keep enum strings alive for Blender and bind the controls to the loaded scene.
    items = ALL_TARGET + tuple((name, name.removesuffix('_joint').replace('_', ' ').title(), name)
                               for name in controls)
    bpy.app.driver_namespace.setdefault(POSE_SESSIONS, {})[scene.as_pointer()] = (controls, items)
    if not hasattr(bpy.types.WindowManager, 'aicor_sofa_room_pose_target'):
        bpy.types.WindowManager.aicor_sofa_room_pose_target = bpy.props.EnumProperty(
            name='Target', items=target_items, options={'SKIP_SAVE'},
        )
        bpy.types.WindowManager.aicor_sofa_room_opening = bpy.props.FloatProperty(
            name='Opening', min=0., max=1., subtype='FACTOR',
            get=get_opening, set=set_opening, options={'SKIP_SAVE'},
        )
        bpy.utils.register_class(AICORSOFA_OT_set_pose_preset)
        bpy.utils.register_class(AICORSOFA_PT_pose_presets)
    bpy.context.window_manager.aicor_sofa_room_pose_target = 'ALL'


def vector(element, key):
    return tuple(map(float, element.get(key).split()))


def load(folder):
    scene = bpy.context.scene
    controls = {}
    visuals = bpy.data.collections.new('Visual Meshes')
    collisions = bpy.data.collections.new('URDF Collisions')
    for collection in (visuals, collisions):
        scene.collection.children.link(collection)
    collisions.hide_render = True
    solid = bpy.data.collections.new('Solid Colliders')
    wireframe = bpy.data.collections.new('Wireframe Colliders')
    collisions.children.link(solid)
    collisions.children.link(wireframe)
    for view_layer in scene.view_layers:
        collision_layer = view_layer.layer_collection.children[collisions.name]
        collision_layer.hide_viewport = True
        collision_layer.children[wireframe.name].hide_viewport = True

    material = bpy.data.materials.new('Collision Grey')
    material.diffuse_color = (.45, .45, .45, 1.)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = material.diffuse_color

    def empty(name, parent=None):
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        obj.parent = parent
        obj.empty_display_size = .08
        return obj

    masters = {}

    def add_visual(path, parent):
        if path in masters:
            # Copy the object hierarchy but keep its mesh and material data linked.
            copies = {obj: obj.copy() for obj in masters[path]}
            for source, obj in copies.items():
                visuals.objects.link(obj)
                obj.parent = copies.get(source.parent, parent)
            return

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        imported = set(bpy.data.objects) - before
        for obj in imported:
            visuals.objects.link(obj)
            for collection in list(obj.users_collection):
                if collection != visuals:
                    collection.objects.unlink(obj)
            if obj.parent not in imported:
                # Asset GLBs already use the Z-up URDF basis.
                matrix = Matrix.Rotation(-pi/2, 4, 'X') @ obj.matrix_world
                obj.parent = parent
                obj.matrix_local = matrix
                if 'stay_outlet' in obj:
                    # Each flap stay pays out from a fixed cassette. Its
                    # origin and local +Y tip are the two attachment points.
                    outlet = empty('Stay outlet', parent.parent)
                    outlet.location = obj['stay_outlet']
                    stretch = obj.constraints.new('STRETCH_TO')
                    stretch.target = outlet
                    stretch.volume = 'NO_VOLUME'
                    stretch.rest_length = obj.dimensions.y
        masters[path] = imported

    def add(path, name, pose, joint_values):
        root = empty(name)
        root.location = pose[:3]
        root.rotation_mode = 'QUATERNION'
        root.rotation_quaternion = Quaternion((pose[6], *pose[3:6]))
        robot = ET.parse(path)
        frames = {}
        # The generated trees contain fixed placements and one-axis storage joints.
        for joint in robot.findall('joint'):
            parent = frames.get(joint.find('parent').get('link'), root)
            frame = empty(joint.get('name'), parent)
            frames[joint.find('child').get('link')] = frame
            frame.location = vector(joint.find('origin'), 'xyz')
            frame.rotation_euler = vector(joint.find('origin'), 'rpy')
            if joint.get('type') == 'fixed':
                continue
            axis = vector(joint.find('axis'), 'xyz')
            i = next(i for i, a in enumerate(axis) if a)
            limit = joint.find('limit')
            lower = float(limit.get('lower', '0'))
            upper = float(limit.get('upper'))
            initial = joint_values.get(joint.get('name'), lower)
            fraction = (initial - lower) / (upper - lower) if upper > lower else 0.
            frame['Open'] = fraction
            controls[frame.name] = fraction
            frame.id_properties_ui('Open').update(min=0., max=1., description='Fraction of travel')
            slide = joint.get('type') == 'prismatic'
            base = frame.location[i] if slide else frame.rotation_euler[i]
            base += axis[i]*lower
            travel = axis[i]*(upper - lower)
            driver = frame.driver_add('location' if slide else 'rotation_euler', i).driver
            var = driver.variables.new()
            var.name = 'fraction'
            var.type = 'SINGLE_PROP'
            var.targets[0].id = frame
            var.targets[0].data_path = '["Open"]'
            driver.expression = f'{base} + ({travel}) * fraction'

        for link in robot.findall('link'):
            parent = frames.get(link.get('name'), root)
            for mesh in link.findall('visual/geometry/mesh'):
                add_visual(path.parent / mesh.attrib['filename'], parent)
            for shape in link.findall('collision'):
                bm = bmesh.new()
                geom = shape.find('geometry/*')
                if geom.tag == 'box':
                    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*vector(geom, 'size'), 1)))
                elif geom.tag == 'cylinder':
                    radius = float(geom.get('radius'))
                    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=radius,
                                          radius2=radius, depth=float(geom.get('length')))
                else:
                    raise ValueError(geom.tag)
                data = bpy.data.meshes.new(shape.get('name'))
                bm.to_mesh(data)
                bm.free()
                data.materials.append(material)
                obj = bpy.data.objects.new(shape.get('name'), data)
                solid.objects.link(obj)
                obj.display_type = 'SOLID'
                obj.parent = parent
                origin = shape.find('origin')
                obj.location = vector(origin, 'xyz')
                if origin.get('rpy'):
                    obj.rotation_euler = vector(origin, 'rpy')

                outline = obj.copy()
                outline.name = f'{obj.name} (wireframe)'
                outline.display_type = 'WIRE'
                outline.show_in_front = True
                wireframe.objects.link(outline)
        bpy.context.view_layer.update()

    identity = [0, 0, 0, 0, 0, 0, 1]
    if (folder / 'scene.json').exists():
        layout = json.loads((folder / 'scene.json').read_text())
        joint_values = {}
        if layout.get('trajectory'):
            trajectory = json.loads((folder / layout['trajectory']).read_text())
            joint_values = (trajectory.get('frames') or [{}])[0]
        add(folder / 'environment.urdf', layout['name'], identity, joint_values)
        for obj in layout['objects']:
            add(folder / obj['urdf'], obj['id'], obj['spawn'], {})
    else:
        add(folder / 'model.urdf', folder.name, identity, {})
    if controls:
        register_pose_controls(scene, controls)


if __name__ == '__main__':
    script = bpy.context.space_data.text.filepath if bpy.context.area and bpy.context.area.type == 'TEXT_EDITOR' else __file__
    root = Path(bpy.path.abspath(script)).resolve().parents[2]
    load(root / 'environments' / 'aicor_sofa_room')
