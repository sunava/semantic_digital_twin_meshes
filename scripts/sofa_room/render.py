"""Render the on-disk URDF bundles in Blender, after importing via the shared loader."""
import json
import sys
from math import pi
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from load_in_blender import load
from model import clear
from room_paths import OBJECTS
from studio import SHOTS


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def preview(folder):
    clear()
    info = json.loads((folder / 'semantics.json').read_text())
    w, d, h = info['dimensions']
    load(folder)
    scene = bpy.context.scene
    visuals = bpy.data.collections['Visual Meshes'].objects
    corners = [o.matrix_world @ Vector(v) for o in visuals if o.type == 'MESH' for v in o.bound_box]
    bounds = [(min(axis), max(axis)) for axis in zip(*corners)]
    print('BOUNDS', folder.name, bounds, flush=True)
    for actual, expected in zip(bounds, [(-w/2, w/2), (-d/2, d/2), (0, h)]):
        assert max(abs(a-b) for a,b in zip(actual, expected)) < .0001, (actual, expected)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    if folder.name == 'floor_lamp':
        # The collision cylinders leave a 36 mm gap. Check the actual
        # supports and that the gap stays open through the imported GLB.
        for z in (1.3, 1.57, 1.82):
            for x in (-.025, -.017, 0, .017, .025):
                hit, point, *_ = scene.ray_cast(depsgraph, (x, -.2, z), (0, 1, 0))
                assert hit == (abs(x) == .025), (x, z, hit)
                if hit:
                    assert abs(point.y+.007) < .001, (x, z, point)
    # A flat physics contact represents the shallow folds in a seat. Probe
    # the loaded GLB, including edges of each marked placement patch.
    surfaces = info['surfaces']
    seat_count = {'large_sofa': 3, 'small_sofa': 1}.get(folder.name)
    if seat_count is not None and len(surfaces) != seat_count:
        raise ValueError(f'{folder.name} seat count should be {seat_count}, found {len(surfaces)}')
    for surface in surfaces:
        x0, x1, y0, y1 = surface['bounds']
        if folder.name == 'tv_console':
            if surface['frame'] != folder.name:
                # The tray coordinates are local to the moving drawer.
                # Probe those after opening, below the shelf above.
                continue
            x0, x1 = x0+.002, x1-.002
            y0, y1 = y0+.002, y1-.002
        for i in range(11):
            for j in range(11):
                point = (x0 + (x1-x0)*i/10, y0 + (y1-y0)*j/10, h+.1)
                hit, pos, *_ = scene.ray_cast(depsgraph, point, (0, 0, -1))
                assert hit and abs(pos.z - surface['height']) < .003, (surface['name'], pos)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.0002))
    floor = bpy.data.materials.new('Studio floor')
    floor.diffuse_color = (.44, .44, .44, 1)
    floor.roughness = .85
    bpy.context.object.data.materials.append(floor)
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color = (.5, .52, .56)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640 if w > 2*h else 800
    if bpy.app.version >= (4, 0, 0):
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    else:
        scene.view_settings.view_transform = 'Filmic'
        scene.view_settings.look = 'Medium High Contrast'
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    scale = max(w, d, h)
    for position, power, size in [((-1.4,-1.7,2.4), 150, 2), ((-.87,1.5,1.25), 21, 1.6), ((1.8,-1,.8), 20, 1)]:
        bpy.ops.object.light_add(type='AREA', location=Vector(position)*scale)
        light = bpy.context.object
        light.data.energy = power*scale**2
        light.data.size = size*scale
        aim(light, (0, 0, h/2))

    center = Vector((0, 0, h*.49))
    span = max(w*1.17+d*.5, h*1.46+d*.5)
    camera.data.type = 'ORTHO'
    for name, shot in SHOTS[folder.name].items():
        target = shot.get('target', center)
        pose = shot.get('pose')
        if pose == 'open':
            bpy.ops.aicor_sofa_room.set_pose_preset(preset='OPEN')
        elif pose == 'side':
            # Lay the stool on one side to see the open underside and glides.
            root = bpy.data.objects[folder.name]
            root.rotation_euler.x = -pi/2
            root.location.z = d/2
            target = (0, h*.49, d/2)
        elif pose == 'drawers':
            check_drawers(folder, surfaces, scene, depsgraph)
        if 'resolution' in shot:
            scene.render.resolution_x, scene.render.resolution_y = shot['resolution']
        camera.data.ortho_scale = shot.get('span', span)
        camera.location = (center + Vector(shot['offset'])*scale if 'offset' in shot
                           else shot['location'])
        aim(camera, target)
        scene.render.filepath = str(folder / 'renders' / (name + '.png'))
        bpy.ops.render.render(write_still=True)


def check_drawers(folder, surfaces, scene, depsgraph):
    bpy.context.window_manager.aicor_sofa_room_opening = 1.
    for surface in surfaces:
        if surface['frame'] == folder.name:
            continue
        frame = bpy.data.objects[surface['frame']+'_joint'].matrix_world
        x0, x1, y0, y1 = surface['bounds']
        for x in (x0+.002, (x0+x1)/2, x1-.002):
            for y in (y0+.002, (y0+y1)/2, y1-.002):
                contact = frame @ Vector((x, y, surface['height']))
                start = contact + Vector((0, 0, .04))
                hit, pos, *_ = scene.ray_cast(depsgraph, start, (0, 0, -1))
                assert hit and (pos-contact).length < .001, (surface['name'], pos)


for name in sys.argv[sys.argv.index('--')+1:]:
    preview(OBJECTS / name)
