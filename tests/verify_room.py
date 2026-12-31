"""Exercise the published Blender controls from a standalone copy."""
import json
from sofa_assets import load_model
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


def bounds(parts):
    corners = [obj.matrix_world @ Vector(vertex) for obj in parts for vertex in obj.bound_box]
    return tuple((min(axis), max(axis)) for axis in zip(*corners))


def check_clear(obj, box, obstacles):
    for other, fixed in obstacles.items():
        if all(min(b, d) - max(a, c) > .00001 for (a, b), (c, d) in zip(box, fixed)):
            raise AssertionError(f'{obj.name} overlaps {other.name}: {box}, {fixed}')


def verify_placements(items, collisions):
    boxes = {p: bounds([p]) for p in collisions}
    for root in items:
        parts = set(root.children_recursive)
        extent = bounds(parts & collisions)
        for (lo, hi), limit in zip(extent, (8, 4.95, 3)):
            assert -.00001 <= lo < hi <= limit + .00001, (root.name, extent)
        support = .6 if root.name == 'place_tv_screen' else 0
        assert abs(extent[2][0] - support) < .00001, (root.name, extent)
        outside = {p: box for p, box in boxes.items() if p not in parts}
        for part in parts & collisions:
            check_clear(part, boxes[part], outside)
    print('No overlapping furniture, fixtures or room boundaries at rest')


def verify_shared_visuals(placements, items, visuals):
    masters = {}
    groups = {}
    for placement, root in zip(placements, items):
        kind = placement['type']
        groups.setdefault(kind, []).append(root)
        parts = set(root.children_recursive) & visuals
        data = Counter((obj.data, tuple(slot.material for slot in obj.material_slots))
                       for obj in parts if obj.type == 'MESH')
        reference = masters.setdefault(kind, data)
        assert data and data == reference, root.name

    large = {mesh for mesh, _ in masters['large_sofa']}
    assert large.isdisjoint(mesh for mesh, _ in masters['small_sofa'])

    # Demonstrate a viewport material edit on the temporary room.
    def colors(root):
        return {slot.material: tuple(slot.material.diffuse_color)
                for obj in root.children_recursive if obj in visuals
                for slot in obj.material_slots if slot.material}

    before = {root: colors(root) for root in items}

    for kind, copies in groups.items():
        if len(copies) < 2:
            continue
        finishes = before[copies[0]]
        assert finishes, kind
        for material, original in finishes.items():
            try:
                material.diffuse_color[0] = 0. if original[0] > .5 else 1.
                for root in items:
                    changed = colors(root) != before[root]
                    assert changed == (root in copies), (kind, material.name, root.name)
            finally:
                material.diffuse_color = original
    print('Repeated placements share meshes and materials with distinct sofa geometry')


def verify_mobility(items, visuals, collisions, wires):
    poses = {p: p.matrix_world.copy() for p in bpy.context.scene.objects}
    for root in items:
        parts = set(root.children_recursive)
        visual_box = bounds(parts & visuals)
        assert abs(visual_box[2][0]) < .0001, root.name
        for layer in (collisions, wires):
            collision_box = bounds(parts & layer)
            assert all(abs(a-c) < .001 and abs(b-d) < .001
                       for (a, b), (c, d) in zip(visual_box, collision_box)), (root.name, visual_box, collision_box)
        parts.add(root)
        old = root.location.copy()
        for delta in (Vector((.1, -.2, .3)), Vector((0, 0, 0))):
            root.location = old + delta
            bpy.context.view_layer.update()
            motion = Matrix.Translation(delta)
            for obj, start in poses.items():
                target = motion @ start if obj in parts else start
                error = obj.matrix_world - target
                assert max(row.length for row in error) < .0001, (root.name, obj.name)
    print('Each of the 12 poses moves only its own visuals and colliders')


def verify_joints(robot, controls, collisions, screen):
    # Test each moving link against the rest of the room. Clearances within
    # a storage unit are checked separately on its standalone model.
    initial = {c: c.matrix_local.copy() for c in controls}
    screen_pose = screen.matrix_world.copy()
    boxes = {p: bounds([p]) for p in collisions}
    for control in controls:
        assert control['Open'] == 0, control.name
        own = set(control.parent.children_recursive) - set(screen.children_recursive)
        obstacles = {p: box for p, box in boxes.items() if p not in own}
        moving = set(control.children_recursive) & collisions
        closed = {p: p.matrix_world.copy() for p in control.children_recursive}
        stays = [p for p in closed if 'stay_outlet' in p]
        if control.name.endswith('_flap_joint'):
            assert len(stays) == 2, control.name
        start = control.matrix_world.inverted()
        joint = robot.find(f"joint[@name='{control.name}']")
        axis = Vector(tuple(map(float, joint.find('axis').get('xyz').split())))
        travel = float(joint.find('limit').get('upper'))
        slide = joint.get('type') == 'prismatic'
        steps = 32 if slide else 90
        for step in range(steps + 1):
            fraction = step/steps
            control['Open'] = fraction
            control.update_tag()
            bpy.context.view_layer.update()
            amount = travel * fraction
            motion = Matrix.Translation(axis * amount) if slide else Matrix.Rotation(amount, 4, axis)
            error = control.matrix_local - (initial[control] @ motion)
            assert max(row.length for row in error) < 1e-5, (control.name, fraction, error)
            for other in controls:
                if other != control:
                    assert other.matrix_local == initial[other], (control.name, other.name)
            for part in moving:
                check_clear(part, bounds([part]), obstacles)
            assert screen.matrix_world == screen_pose, (control.name, fraction)
            transform = control.matrix_world @ start
            # The door eye follows the flap while wire pays out from
            # the fixed spring cassette. Check both ends in world space.
            for stay in stays:
                tip = max(v.co.y for v in stay.data.vertices)
                end = stay.matrix_world @ Vector((0, tip, 0))
                outlet = control.parent.matrix_world @ Vector(stay['stay_outlet'])
                eye = transform @ closed[stay].translation
                assert (end-outlet).length < 1e-5, (stay.name, fraction, end, outlet)
                assert (stay.matrix_world.translation-eye).length < 1e-5, (stay.name, fraction)
            if step == steps:
                for part, pose in closed.items():
                    if part in stays:
                        continue
                    error = part.matrix_world - (transform @ pose)
                    assert max(row.length for row in error) < 1e-5, (control.name, part.name)
        control['Open'] = 0.
        control.update_tag()
        bpy.context.view_layer.update()
        print(control.name, 'clear through full travel', flush=True)


def verify_pose_presets(robot, controls, overlays):
    manager = bpy.context.window_manager
    initial = {control: control.matrix_local.copy() for control in controls}
    manager.aicor_sofa_room_pose_target = 'ALL'
    for preset, fraction in (('OPEN', 1.), ('HALF_OPEN', .5), ('CLOSED', 0.), ('INITIAL', 0.)):
        assert bpy.ops.aicor_sofa_room.set_pose_preset(preset=preset) == {'FINISHED'}
        for control in controls:
            assert control['Open'] == fraction, control.name
            joint = robot.find(f"joint[@name='{control.name}']")
            axis = Vector(tuple(map(float, joint.find('axis').get('xyz').split())))
            amount = fraction * float(joint.find('limit').get('upper'))
            motion = (Matrix.Translation(axis * amount) if joint.get('type') == 'prismatic'
                      else Matrix.Rotation(amount, 4, axis))
            error = control.matrix_local - (initial[control] @ motion)
            assert max(row.length for row in error) < 1e-5, (control.name, preset)
        assert manager.aicor_sofa_room_opening == fraction
        for solid, wireframe in overlays:
            error = solid.matrix_world - wireframe.matrix_world
            assert max(row.length for row in error) < 1e-5, (solid.name, preset)

    manager.aicor_sofa_room_opening = .25
    assert all(control['Open'] == .25 for control in controls)
    selected = controls[0]
    manager.aicor_sofa_room_pose_target = selected.name
    assert bpy.ops.aicor_sofa_room.set_pose_preset(preset='OPEN') == {'FINISHED'}
    assert selected['Open'] == 1.
    manager.aicor_sofa_room_opening = .75
    assert selected['Open'] == .75
    assert all(control['Open'] == .25 for control in controls if control != selected)
    manager.aicor_sofa_room_pose_target = 'ALL'
    assert bpy.ops.aicor_sofa_room.set_pose_preset(preset='INITIAL') == {'FINISHED'}
    assert all(control['Open'] == 0. for control in controls)
    print('All and individual pose presets and opening slider verified', flush=True)


def verify(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout = json.loads((folder / 'scene.json').read_text())
    load_model(folder)
    view_layer = bpy.context.view_layer
    collision_layer = view_layer.layer_collection.children['URDF Collisions']
    solid_layer = collision_layer.children['Solid Colliders']
    wireframe_layer = collision_layer.children['Wireframe Colliders']
    visual_layer = view_layer.layer_collection.children['Visual Meshes']
    assert collision_layer.hide_viewport and wireframe_layer.hide_viewport
    assert not solid_layer.hide_viewport and collision_layer.collection.hide_render
    collision_layer.hide_viewport = False
    visuals = set(bpy.data.collections['Visual Meshes'].objects)
    collisions = set(solid_layer.collection.objects)
    wireframes = {obj.data: obj for obj in wireframe_layer.collection.objects}
    assert all(not obj.name.startswith('ceiling') for obj in visuals | collisions | set(wireframes.values()))
    assert len(collisions) == len(wireframes) == len(wireframe_layer.collection.objects)
    overlays = [(obj, wireframes[obj.data]) for obj in collisions]
    for solid, wireframe in overlays:
        assert solid.display_type == 'SOLID' and wireframe.display_type == 'WIRE'
        assert wireframe.show_in_front and solid.parent == wireframe.parent
    visual_layer.hide_viewport = True
    view_layer.update()
    assert all(not obj.visible_get() for obj in visuals | set(wireframes.values()))
    assert all(obj.visible_get() for obj in collisions)
    visual_layer.hide_viewport = False
    solid_layer.hide_viewport = True
    wireframe_layer.hide_viewport = False
    view_layer.update()
    assert all(not obj.visible_get() for obj in collisions)
    assert all(obj.visible_get() for obj in wireframes.values())
    solid_layer.hide_viewport = False
    view_layer.update()
    print('Independent solid and wireframe collision visibility verified', flush=True)
    items = [bpy.data.objects[obj['id']] for obj in layout['objects']]
    trajectory = json.loads((folder / layout['trajectory']).read_text())
    initial = trajectory['objects'][0]
    assert set(initial) == {root.name for root in items}
    for root in items:
        x, y, z, qx, qy, qz, qw = initial[root.name]
        rotation = Quaternion((qw, qx, qy, qz)).to_matrix().to_4x4()
        expected = Matrix.Translation((x, y, z)) @ rotation
        assert max(row.length for row in root.matrix_world - expected) < 1e-5, root.name
    controls = [obj for obj in bpy.data.objects if 'Open' in obj]
    assert len(items) == 12 and len(controls) == 16
    for root in items + controls:
        parts = set(root.children_recursive)
        assert parts & visuals and parts & collisions, root.name
    print(f'Loaded {len(visuals)} visuals and {len(collisions)} colliders from {folder}')
    fixed = [bpy.data.objects['place_' + name] for name in ('shelving_divider', 'tv_console', 'tv_screen')]
    verify_placements(items + fixed, collisions)
    verify_shared_visuals(layout['objects'], items, visuals)
    verify_mobility(items, visuals, collisions, set(wireframes.values()))
    robot = ET.parse(folder / layout['models'][0]['urdf'])
    verify_pose_presets(robot, controls, overlays)
    wireframe_layer.hide_viewport = True
    view_layer.update()
    verify_joints(robot, controls, collisions, fixed[-1])


if __name__ == '__main__':
    verify(Path.cwd())
