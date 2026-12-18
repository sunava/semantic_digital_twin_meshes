"""Build #189 Hand Pallet Truck, Loaded: #144 carrying one #163, headless.

Run from the repository root, with the `bpy` package (Blender 4.0+) installed:
    python scripts/build_hand_pallet_truck_loaded.py
Add --no-render to skip the two renders.

Nothing is modelled here. The two existing models are composed:
  - URDF: #144's URDF + #163's links, glued by one fixed joint to the FORKS link.
  - Blender: #144's model.blend + #163's GLB, parented to the forks object, so the load
    lifts with the fork joint's existing keyframes.
"""
import re
import shutil
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "material-handling" / "189-hand_pallet_truck_loaded"
TRUCK = HERE.parent / "144-hand_pallet_truck"
LOAD = HERE.parent / "163-palletised_carton_load"
SLUG = "hand_pallet_truck_loaded"
TRUCK_OLD, LOAD_OLD = "hand_pallet_truck_", "palletised_carton_load_"
LOAD_NEW = f"{SLUG}_load_"

# Load origin in the forks link frame. x: centred; y: centred on #144's fork_surface frame;
# z: 0 so the pallet stands on the floor at rest (lowered forks are 15 mm below its deck).
LOAD_XYZ = (0.0, 0.155, 0.0)


def copy_assets():
    """Copy every GLB of both models into ./assets under its new name."""
    (HERE / "assets").mkdir(exist_ok=True)
    for src in TRUCK.glob("assets/*.glb"):
        shutil.copy(src, HERE / "assets" / src.name.replace(TRUCK_OLD, f"{SLUG}_"))
    for src in LOAD.glob("assets/*.glb"):
        shutil.copy(src, HERE / "assets" / src.name.replace(LOAD_OLD, LOAD_NEW))


def write_urdf():
    truck = (TRUCK / "model.urdf").read_text(encoding="utf-8")
    load = (LOAD / "model.urdf").read_text(encoding="utf-8")
    # Rename to the new slug, robot name included.
    truck = truck.replace(TRUCK_OLD, f"{SLUG}_").replace('robot name="hand_pallet_truck"', f'robot name="{SLUG}"')
    load = load.replace(LOAD_OLD, LOAD_NEW)
    # Everything between <robot ...> and </robot> of the load: its body link and frame joints.
    load_inner = re.search(r"<robot[^>]*>(.*)</robot>", load, re.S).group(1)
    # The fixed joint that glues the load to the FORKS link, so it rides the fork lift.
    xyz = " ".join(f"{v:g}" for v in LOAD_XYZ)
    attach = (f'  <joint name="{SLUG}_load_joint" type="fixed">\n'
              f'    <parent link="{SLUG}_forks"/>\n'
              f'    <child link="{LOAD_NEW}body"/>\n'
              f'    <origin xyz="{xyz}" rpy="0 0 0"/>\n'
              f'  </joint>\n')
    end = truck.rindex("</robot>")
    truck = truck[:end] + "  <!-- #163 Palletised Carton Load, carried on the forks -->\n" \
        + load_inner.strip("\n") + "\n" + attach + truck[end:]
    (HERE / "model.urdf").write_text(truck, encoding="utf-8")


def build_blend():
    bpy.ops.wm.open_mainfile(filepath=str(TRUCK / "model.blend"))   # keeps camera, lights, animation
    # Rename to the new slug. Loop over a copy: renaming re-sorts bpy.data.objects mid-loop.
    for o in list(bpy.data.objects):
        if o.name.startswith(TRUCK_OLD):
            o.name = f"{SLUG}_" + o.name[len(TRUCK_OLD):]
    forks = bpy.data.objects[f"{SLUG}_forks"]

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LOAD / "assets" / "palletised_carton_load_body.glb"))
    imported = [o for o in bpy.data.objects if o not in before]
    anchor = bpy.data.objects.new(f"{LOAD_NEW}body", None)            # the load link, as an empty
    bpy.context.scene.collection.objects.link(anchor)
    for o in imported:
        if o.parent is None:
            o.parent = anchor
    # Parent to the forks (not the body) and place it in the forks frame.
    anchor.parent = forks
    anchor.location = LOAD_XYZ

    if "--no-render" not in sys.argv:
        scene = bpy.context.scene
        cam = scene.camera
        cam.location = cam.location * 1.25          # #144's camera framed a lower object
        scene.render.image_settings.file_format = "WEBP"   # #144's file renders PNG
        scene.render.image_settings.quality = 90
        (HERE / "renders").mkdir(exist_ok=True)
        for still, frame in (("rest", 1), ("open", 60)):
            scene.frame_set(frame)
            scene.render.filepath = str(HERE / "renders" / f"{still}.webp")
            bpy.ops.render.render(write_still=True)

    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0             # no model.blend1 backup
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)


if __name__ == "__main__":
    copy_assets()
    write_urdf()
    build_blend()
