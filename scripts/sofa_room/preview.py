"""Render public Cycles previews of the assembled portable environment."""
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from load_in_blender import load
from refresh import ROOT, ROOM, refresh_views

VIEWS = runpy.run_path(str(Path(__file__).with_name('cameras.py')))['PUBLIC']
LIGHT = dict(position=[3.6, .48, 3.2], target=[3.7, 3.6, .65], watts=235, size=3.5)


def aim(obj, pose):
    obj.location = pose['position']
    direction = Vector(pose['target']) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return direction.normalized()


def setup(scene, settings):
    scene.render.engine = 'CYCLES'
    scene.render.use_persistent_data = settings.get('persistent', False)
    scene.cycles.samples = settings['samples']
    scene.cycles.seed = settings['seed']
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = settings['transform']
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = settings['exposure']
    scene.view_settings.gamma = 1
    scene.world = bpy.data.worlds.new('Review')
    scene.world.color = settings['world']
    for light in settings['lights']:
        bpy.ops.object.light_add(type='AREA')
        obj = bpy.context.object
        obj.data.energy = light['watts']
        obj.data.size = light['size']
        aim(obj, light)
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.sensor_width = 36


def capture(folder, settings):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory() as temp:
        copy = shutil.copytree(ROOM, Path(temp) / 'standalone')
        load(copy)
        scene = bpy.context.scene
        setup(scene, settings)
        camera = scene.camera
        opened = False
        for name, pose in settings['views'].items():
            if opened != pose.get('opened', False):
                opened = pose.get('opened', False)
                bpy.context.window_manager.aicor_sofa_room_pose_target = 'ALL'
                bpy.ops.aicor_sofa_room.set_pose_preset(preset='OPEN' if opened else 'CLOSED')
            direction = aim(camera, pose)
            camera.data.lens = pose['lens_mm']
            camera.data.shift_y = pose['shift_y']
            camera.data.clip_start = pose['near_m']
            width, height = settings['resolution']
            if pose['portrait']:
                width, height = height, width
            scene.render.resolution_x, scene.render.resolution_y = width, height
            subject = pose['subject']
            if subject:
                graph = bpy.context.evaluated_depsgraph_get()
                hit, point, _, _, obj, _ = scene.ray_cast(graph, camera.location, direction)
                distance = (point - camera.location).length
                if not hit or not .1 <= distance <= .3:
                    raise ValueError(f'{name} missed at 10–30 cm: {obj}, {distance} m')
                # Blender adds numeric suffixes for repeated imported nodes.
                actual = f"{obj.parent.name}/{obj.name.split('.')[0]}" if obj.parent else obj.name
                if actual != subject:
                    raise ValueError(f'{name} expected {subject}, hit {actual}')
                print(f'{name}: {obj.name} at {distance:.4f} m', flush=True)
                pose['distance_m'] = round(distance, 5)
            scene.render.filepath = str(folder / f'{name}.png')
            bpy.ops.render.render(write_still=True)


def main():
    draft = '--draft' in sys.argv
    folder = ROOT / '.sofa-room-review/public' if draft else ROOM / 'renders'
    settings = dict(blender=bpy.app.version_string, transform='Filmic', exposure=0,
                    world=[.85, .96, 1.1], lights=[LIGHT], seed=13,
                    samples=1 if draft else 4, resolution=[320, 240] if draft else [960, 720],
                    views=VIEWS, persistent=True)
    refresh_views(folder, settings, capture,
                  sources=[Path(__file__).resolve(), Path(__file__).resolve().with_name('load_in_blender.py')])


if __name__ == '__main__':
    main()
