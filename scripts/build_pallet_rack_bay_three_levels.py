"""Build #188 Pallet Rack Bay, Three Levels, headless.

Run from the repository root, with the `bpy` package (Blender 4.0+) installed:
    python scripts/build_pallet_rack_bay_three_levels.py
or with the Blender app:
    blender -b --python scripts/build_pallet_rack_bay_three_levels.py

Writes into objects/articulated/storage-shelving/188-pallet_rack_bay_three_levels/: model.blend, assets/<link>.glb, model.urdf, renders/rest.webp and renders/open.webp.
Add --no-render to skip the two renders while you work.

The rack has no moving parts. Its 9 pallet positions are interaction frames, and that is
how other objects combine with it: the open render places one #163 Palletised Carton Load
on every pallet-position frame. The loads are only an example in the .blend and the open
render; model.urdf and assets/ hold the empty rack, so the rack still loads on its own.

The file has five parts:
  1. Reference dimensions  - every size, with where it comes from.
  2. Building blocks       - Box, Frame, Link (as in #187, plus a rotation for diagonal braces).
  3. The rack              - uprights, braces, beams and the pallet-position frames.
  4. Combining objects     - place #163 on the pallet-position frames (open pose only).
  5. Output                - Blender scene, GLB, URDF, renders.

Frame: metres, Z up, front toward -Y. Origin at floor level, centre of the footprint.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "storage-shelving" / "188-pallet_rack_bay_three_levels"
SLUG = "pallet_rack_bay_three_levels"

# =========================================================================================
# 1. Reference dimensions (metres)
# Reference: pallet rack catalogue, frame depth 1,100 mm table (URL in NOTICE.md):
#   frame height 3,600 mm, 3 storage levels (floor + 2 beam levels), lower compartment
#   height 1,500 mm, beam height 100 mm, support width 75 mm, clear bay width 2,700 mm,
#   max. pallet weight 800 kg. 800 x 1,200 pallets stored along the depth -> rack depth 1,100.
#   Beam CE 100/40 for 2,700 mm length (2,500 kg per pair). Hole pattern 50 mm.
#   Rule: compartment heights differ by at most 200 mm; end frames >= 500 mm above top beam.
# Not in the reference, chosen by us:
#   upright depth 70 mm, brace section 25 mm, brace pattern, foot plates 120 x 120 x 8 mm,
#   beam end connectors, 75 mm side gaps between pallets (common rule of thumb).
# =========================================================================================
CLEAR = 2.700                # clear bay width between the uprights
FRAME_D = 1.100              # frame (rack) depth
H = 3.600                    # frame height
UP_X, UP_Y = 0.075, 0.070    # upright: support width (catalogue) x profile depth (ours)
BEAM_H, BEAM_T = 0.100, 0.040            # CE 100/40 beam: height x width
BEAM_BOTTOMS = (1.500, 3.000)            # lower compartment 1,500; second 1,400 (diff 100 <= 200)
BRACE = 0.025
PLATE = (0.120, 0.120, 0.008)

PALLET_W, PALLET_D = 0.800, 1.200        # Euro pallet, 800 side to the front (#163, #186)
SIDE_GAP = (CLEAR - 3 * PALLET_W) / 4    # 0.075: three pallets per level, four equal gaps

UP_CX = CLEAR / 2 + UP_X / 2             # upright centre lines, x = +-1.3875
UP_CY = FRAME_D / 2 - UP_Y / 2           # y = +-0.515
W = CLEAR + 2 * UP_X                     # overall width 2.85

LOAD_163 = HERE.parent.parent / "material-handling" / "163-palletised_carton_load" / "assets" / \
    "palletised_carton_load_body.glb"


# =========================================================================================
# 2. Building blocks
# =========================================================================================
@dataclass
class Box:
    centre: tuple
    size: tuple
    material: str
    rx: float = 0.0          # rotation about X (radians), for the diagonal braces


@dataclass
class Frame:
    name: str
    xyz: tuple
    purpose: str
    rpy: tuple = (0.0, 0.0, 0.0)


@dataclass
class Link:
    part: str
    boxes: list
    frames: list = field(default_factory=list)


# Hollow cold-rolled profiles are modelled as solid boxes with an equivalent density
# (1,900 kg/m3, as in #134); foot plates are solid steel.
PALETTE = {
    "steel": ((0.62, 0.631, 0.62, 1.0), 0.33, 1900),      # galvanised uprights and braces
    "graphite": ((0.035, 0.039, 0.039, 1.0), 0.42, 1900),  # beams
    "plate": ((0.62, 0.631, 0.62, 1.0), 0.33, 7850),      # foot plates
}


# =========================================================================================
# 3. The rack
# =========================================================================================
def frame_side(x):
    """One upright frame at x: two uprights, foot plates, horizontal and diagonal braces."""
    boxes = []
    for y in (-UP_CY, UP_CY):
        boxes.append(Box((x, y, H / 2), (UP_X, UP_Y, H), "steel"))
        boxes.append(Box((x, y, PLATE[2] / 2), PLATE, "plate"))
    y0, y1 = -UP_CY + UP_Y / 2, UP_CY - UP_Y / 2           # inner faces of the uprights
    span = y1 - y0
    nodes = [0.15 + i * (H - 0.30) / 4 for i in range(5)]  # 4 zig-zag panels
    for z in (nodes[0], nodes[-1]):
        boxes.append(Box((x, 0, z), (BRACE, span, BRACE), "steel"))
    for i in range(4):
        ya, yb = (y0, y1) if i % 2 == 0 else (y1, y0)
        za, zb = nodes[i], nodes[i + 1]
        length = math.hypot(yb - ya, zb - za)
        boxes.append(Box((x, (ya + yb) / 2, (za + zb) / 2), (BRACE, length, BRACE), "steel",
                         math.atan2(zb - za, yb - ya)))
    return boxes


def build_rack():
    boxes, frames = [], []
    for sx in (-1, 1):
        boxes += frame_side(sx * UP_CX)

    beam_y = FRAME_D / 2 - BEAM_T / 2                      # beam outer face flush with uprights
    for zb in BEAM_BOTTOMS:
        zc = zb + BEAM_H / 2
        for sy in (-1, 1):
            boxes.append(Box((0, sy * beam_y, zc), (CLEAR, BEAM_T, BEAM_H), "graphite"))
            for sx in (-1, 1):                             # end connector hooked into the upright
                boxes.append(Box((sx * (CLEAR / 2 - 0.010), sy * beam_y, zc),
                                 (0.020, BEAM_T + 0.006, BEAM_H + 0.060), "graphite"))

    # Pallet positions: 3 per level on the floor and on each beam pair. Z up, at the surface
    # the pallet stands on, centred on the pallet footprint.
    levels = [0.0] + [zb + BEAM_H for zb in BEAM_BOTTOMS]
    for li, z in enumerate(levels, start=1):
        for pi, letter in enumerate("abc"):
            x = -CLEAR / 2 + SIDE_GAP + PALLET_W / 2 + pi * (PALLET_W + SIDE_GAP)
            frames.append(Frame(f"pallet_position_{li}{letter}", (x, 0.0, z), "place_surface"))
    frames.append(Frame("wall_anchor", (0, FRAME_D / 2, H - 0.10), "wall_mount"))
    return Link("body", boxes, frames)


# =========================================================================================
# 4. Combining objects: #163 on every pallet position (open pose only)
# This is the pattern for using two models together in a world: the rack publishes
# place_surface frames, and the other object's origin (floor level, centre of footprint)
# is put on a frame. No offsets are needed because both follow the same frame rules.
# =========================================================================================
def place_example_loads(rack):
    if not LOAD_163.is_file():
        print(f"#163 not found at {LOAD_163}; open pose stays empty")
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(LOAD_163))        # converts Y-up back to Z-up
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    for o in meshes:                                         # bake the import transform
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    coll = bpy.data.collections.new("example_loads_163")
    bpy.context.scene.collection.children.link(coll)
    for f in rack.frames:
        if f.purpose != "place_surface":
            continue
        anchor = bpy.data.objects.new(f"load_163_on_{f.name}", None)
        anchor.location = f.xyz
        coll.objects.link(anchor)
        for m in meshes:
            copy = m.copy()                                  # linked copy: shares the mesh data
            copy.parent = anchor
            coll.objects.link(copy)
            for frame, hidden in ((1, True), (60, False), (120, True)):
                copy.hide_render = copy.hide_viewport = hidden
                copy.keyframe_insert("hide_render", frame=frame)
                copy.keyframe_insert("hide_viewport", frame=frame)
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)


# =========================================================================================
# 5. Output
# =========================================================================================
def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, _density = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def mesh_for_link(link, parent):
    for mat_name in sorted({b.material for b in link.boxes}):
        pieces = []
        for b in (b for b in link.boxes if b.material == mat_name):
            bpy.ops.mesh.primitive_cube_add(size=1, location=b.centre, rotation=(b.rx, 0, 0))
            obj = bpy.context.active_object
            obj.scale = b.size
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bevel = obj.modifiers.new("bevel", "BEVEL")
            bevel.width = min(0.001, 0.3 * min(b.size))
            bevel.segments = 1
            bpy.ops.object.modifier_apply(modifier="bevel")
            pieces.append(obj)
        bpy.ops.object.select_all(action="DESELECT")
        for o in pieces:
            o.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        if len(pieces) > 1:
            bpy.ops.object.join()
        joined = bpy.context.active_object
        joined.name = f"{SLUG}_{link.part}_{mat_name}"
        joined.data.materials.append(material(mat_name))
        joined.parent = parent


def build_scene(link):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 120
    empty = bpy.data.objects.new(f"{SLUG}_{link.part}", None)
    empty.empty_display_size = 0.1
    scene.collection.objects.link(empty)
    mesh_for_link(link, empty)
    for f in link.frames:
        fe = bpy.data.objects.new(f"{SLUG}_{f.name}", None)
        fe.empty_display_type = "ARROWS"
        fe.empty_display_size = 0.15
        fe.location, fe.rotation_euler = f.xyz, f.rpy
        fe.parent = empty
        scene.collection.objects.link(fe)
    return empty


def export_glb(link, empty):
    (HERE / "assets").mkdir(exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for child in empty.children:
        if child.type == "MESH":
            child.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(HERE / "assets" / f"{SLUG}_{link.part}.glb"),
                              export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_animations=False)


def inertial(link):
    """Mass, centre of mass and inertia from the boxes (rotated braces approximated unrotated)."""
    parts = [(b.size[0] * b.size[1] * b.size[2] * PALETTE[b.material][2], b) for b in link.boxes]
    m = sum(p[0] for p in parts)
    c = [sum(pm * b.centre[k] for pm, b in parts) / m for k in range(3)]
    ixx = iyy = izz = 0.0
    for pm, b in parts:
        x, y, z = b.size
        dx, dy, dz = (b.centre[k] - c[k] for k in range(3))
        ixx += pm * (y * y + z * z) / 12 + pm * (dy * dy + dz * dz)
        iyy += pm * (x * x + z * z) / 12 + pm * (dx * dx + dz * dz)
        izz += pm * (x * x + y * y) / 12 + pm * (dx * dx + dy * dy)
    return m, c, (ixx, iyy, izz)


def f3(v):
    return " ".join(f"{round(x, 6) + 0.0:g}" for x in v)


def write_urdf(link):
    name = f"{SLUG}_{link.part}"
    m, c, (ixx, iyy, izz) = inertial(link)
    out = ['<?xml version="1.0"?>', f'<robot name="{SLUG}">',
           f'  <link name="{name}">',
           f'    <inertial><origin xyz="{f3(c)}" rpy="0 0 0"/><mass value="{m:.3f}"/>'
           f'<inertia ixx="{ixx:.5f}" ixy="0" ixz="0" iyy="{iyy:.5f}" iyz="0" izz="{izz:.5f}"/></inertial>',
           f'    <visual><origin xyz="0 0 0" rpy="1.5707963 0 0"/>'
           f'<geometry><mesh filename="assets/{name}.glb"/></geometry></visual>']
    # One collision box per upright, brace, beam and plate: every pallet position stays open.
    for b in link.boxes:
        out.append(f'    <collision><origin xyz="{f3(b.centre)}" rpy="{f3((b.rx, 0, 0))}"/>'
                   f'<geometry><box size="{f3(b.size)}"/></geometry></collision>')
    out.append("  </link>")
    for f in link.frames:
        fname = f"{SLUG}_{f.name}"
        out += [f'  <link name="{fname}"/>',
                f'  <joint name="{fname}_joint" type="fixed"><parent link="{name}"/>'
                f'<child link="{fname}"/><origin xyz="{f3(f.xyz)}" rpy="{f3(f.rpy)}"/></joint>']
    out.append("</robot>")
    (HERE / "model.urdf").write_text("\n".join(out) + "\n", encoding="utf-8")


def render():
    """Three-quarter front view on a soft grey backdrop, 1200 x 960, framed on the loaded rack."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 960
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.79, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45
    scene.world = world

    grey = bpy.data.materials.new("BackdropGrey")
    grey.use_nodes = True
    g = next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    g.inputs["Base Color"].default_value = (0.42, 0.42, 0.41, 1)
    g.inputs["Roughness"].default_value = 0.9
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(grey)

    bpy.ops.object.light_add(type="AREA", location=(-5.5, -6.5, 7.5))
    key = bpy.context.active_object
    key.data.energy, key.data.size = 2600, 8.0
    key.rotation_euler = (math.radians(45), 0, math.radians(-38))
    bpy.ops.object.light_add(type="AREA", location=(6.5, -3.5, 5.0))
    fill = bpy.context.active_object
    fill.data.energy, fill.data.size = 800, 8.0
    fill.rotation_euler = (math.radians(55), 0, math.radians(65))

    bpy.ops.object.camera_add(location=(5.6, -8.2, 6.4))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.0, 0.0, 1.95)
    scene.collection.objects.link(target)
    cam.constraints.new("TRACK_TO").target = target
    scene.camera = cam

    (HERE / "renders").mkdir(exist_ok=True)
    for still, frame in (("rest", 1), ("open", 60)):
        scene.frame_set(frame)
        scene.render.filepath = str(HERE / "renders" / f"{still}.webp")
        bpy.ops.render.render(write_still=True)
    for obj in (floor, key, fill, cam, target):
        bpy.data.objects.remove(obj, do_unlink=True)


def main():
    rack = build_rack()
    empty = build_scene(rack)
    export_glb(rack, empty)          # before the loads exist: the GLB is the empty rack
    write_urdf(rack)
    place_example_loads(rack)
    if "--no-render" not in sys.argv:
        render()
    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0  # no model.blend1 backup
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)
    m = inertial(rack)[0]
    print(f"built {SLUG}: 1 link, 0 moving joints, {len(rack.frames)} interaction frames, "
          f"{len(rack.boxes)} collision boxes, {m:.0f} kg, {W:.3f} x {FRAME_D:.3f} x {H:.3f} m")


if __name__ == "__main__":
    main()
