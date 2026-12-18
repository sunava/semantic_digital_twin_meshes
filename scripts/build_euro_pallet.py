"""Build #186 Euro Pallet, Empty, headless.

Run from the repository root:  python scripts/build_euro_pallet.py   (needs the `bpy` package, Blender 4.0+)
Writes into objects/articulated/material-handling/186-euro_pallet/: model.blend, assets/euro_pallet_body.glb, model.urdf and renders/rest.webp, renders/open.webp.

Every dimension below comes from the published 800 x 1200 x 144 mm flat wooden pallet build
(EN 13698-1 / UIC 435-2 layout): 11 boards, 22 mm thick, 100 or 145 mm wide; 9 blocks, 78 mm high.
Frame: metres, Z up, front toward -Y. The 800 mm side faces the front, like #163.
"""
import math
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "material-handling" / "186-euro_pallet"
SLUG = "euro_pallet"
BODY = f"{SLUG}_body"

# ---- Reference dimensions (metres) -------------------------------------------------------
W, L, H = 0.800, 1.200, 0.144      # overall: X (front side), Y (depth), Z
T = 0.022                          # board thickness
BLOCK_H = 0.078                    # block height
WIDE, NARROW = 0.145, 0.100        # the two board widths

Z_BOTTOM = T / 2                               # bottom boards
Z_BLOCK = T + BLOCK_H / 2                      # blocks
Z_STRINGER = T + BLOCK_H + T / 2               # stringer (cross) boards
Z_TOP = T + BLOCK_H + T + T / 2                # top deck boards
assert abs((T + BLOCK_H + T + T) - H) < 1e-9

# Block columns (X) sit under the bottom boards; block rows (Y) sit under the stringer boards.
X_OUTER = W / 2 - NARROW / 2                   # 0.350: outer columns, 100 mm wide
COLUMNS = [(-X_OUTER, NARROW), (0.0, WIDE), (X_OUTER, NARROW)]
Y_OUTER = L / 2 - WIDE / 2                     # 0.5275: end rows
ROWS = [-Y_OUTER, 0.0, Y_OUTER]

# Top deck: three 145 mm boards (both edges and centre) and two 100 mm boards between them.
X_TOP_OUTER = W / 2 - WIDE / 2                 # 0.3275
X_TOP_MID = (WIDE / 2 + (X_TOP_OUTER - WIDE / 2)) / 2   # centred in the gap: 0.16375
TOP_BOARDS = [(-X_TOP_OUTER, WIDE), (-X_TOP_MID, NARROW), (0.0, WIDE),
              (X_TOP_MID, NARROW), (X_TOP_OUTER, WIDE)]

PARTS = []  # (name, centre xyz, size xyz, material)
for i, (x, w) in enumerate(TOP_BOARDS):
    PARTS.append((f"top_board_{i + 1}", (x, 0, Z_TOP), (w, L, T), "wood"))
for i, y in enumerate(ROWS):
    PARTS.append((f"stringer_board_{i + 1}", (0, y, Z_STRINGER), (W, WIDE, T), "wood"))
for i, (x, w) in enumerate(COLUMNS):
    PARTS.append((f"bottom_board_{i + 1}", (x, 0, Z_BOTTOM), (w, L, T), "wood"))
for c, (x, w) in enumerate(COLUMNS):
    for r, y in enumerate(ROWS):
        PARTS.append((f"block_{c + 1}{r + 1}", (x, y, Z_BLOCK), (w, WIDE, BLOCK_H), "block"))
assert sum(p[0].endswith("board") or "board_" in p[0] for p in PARTS) == 11
assert sum(p[0].startswith("block") for p in PARTS) == 9

# Fork openings, derived from the parts above (for README and frames).
FRONT_OPENING = (X_OUTER - NARROW / 2) - WIDE / 2      # 0.2275 wide, between block columns
FRONT_OPENING_H = T + BLOCK_H                         # 0.100 high, floor to stringer underside
SIDE_OPENING = (Y_OUTER - WIDE / 2) - WIDE / 2        # 0.3825 wide, between block rows
SIDE_OPENING_H = BLOCK_H                              # 0.078 high, above the bottom boards

# Interaction frames: (name, xyz, purpose)
FRAMES = [
    (f"{SLUG}_top_surface", (0, 0, H), "place_surface"),
    (f"{SLUG}_front_fork_entry", (0, -L / 2, FRONT_OPENING_H / 2), "grasp"),
    (f"{SLUG}_back_fork_entry", (0, L / 2, FRONT_OPENING_H / 2), "grasp"),
    (f"{SLUG}_left_fork_entry", (-W / 2, 0, T + SIDE_OPENING_H / 2), "grasp"),
    (f"{SLUG}_right_fork_entry", (W / 2, 0, T + SIDE_OPENING_H / 2), "grasp"),
]
# The fork-entry frames point their X axis along the fork direction (into the pallet).
FRAME_YAW = {"front": math.pi / 2, "back": -math.pi / 2, "left": 0.0, "right": math.pi}

# Mass: the reference pallet weighs about 25 kg; spread over the part volumes.
MASS = 25.0
PALETTE = {  # linear RGB, roughness; the collection's shared accent, as on #163's pallet
    "wood": ((0.302, 0.086, 0.043, 1.0), 0.42),
    "block": ((0.302, 0.086, 0.043, 1.0), 0.42),
}


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def box_mesh(name, centre, size, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    bevel = obj.modifiers.new("bevel", "BEVEL")
    bevel.width = 0.0015
    bevel.segments = 1
    bpy.ops.object.modifier_apply(modifier="bevel")
    obj.data.materials.append(mat)
    return obj


def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 120

    body = bpy.data.objects.new(BODY, None)
    scene.collection.objects.link(body)

    mats = {k: material(k) for k in PALETTE}
    pieces = {k: [] for k in PALETTE}
    for name, centre, size, mat in PARTS:
        pieces[mat].append(box_mesh(f"{SLUG}_{name}", centre, size, mats[mat]))
    # One mesh object per material, parented to the body, as in the rest of the collection.
    for mat, objs in pieces.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        joined = bpy.context.active_object
        joined.name = f"{BODY}_{mat}"
        joined.parent = body

    for name, xyz, _purpose in FRAMES:
        empty = bpy.data.objects.new(name, None)
        empty.empty_display_type = "ARROWS"
        empty.empty_display_size = 0.08
        empty.location = xyz
        side = name.split("_")[-3] if name.endswith("fork_entry") else None
        if side:
            empty.rotation_euler = (0, 0, FRAME_YAW[side])
        empty.parent = body
        scene.collection.objects.link(empty)

    # No moving parts: keyframe the body so frames 1 / 60 / 120 exist like every other model.
    for frame in (1, 60, 120):
        body.keyframe_insert("location", frame=frame)
    return body


def export_glb(body):
    bpy.ops.object.select_all(action="DESELECT")
    for child in body.children:
        if child.type == "MESH":
            child.select_set(True)
    (HERE / "assets").mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(HERE / "assets" / f"{BODY}.glb"), export_format="GLB",
                              use_selection=True, export_yup=True, export_apply=True,
                              export_animations=False)


def inertia_box(m, x, y, z):
    return (m * (y * y + z * z) / 12, m * (x * x + z * z) / 12, m * (x * x + y * y) / 12)


def write_urdf():
    vols = [s[0] * s[1] * s[2] for _, _, s, _ in PARTS]
    density = MASS / sum(vols)
    # Combined centre of mass and inertia about it (parallel-axis theorem).
    cz = sum(v * c[2] for v, (_, c, _, _) in zip(vols, PARTS)) / sum(vols)
    ixx = iyy = izz = 0.0
    for v, (_, c, s, _) in zip(vols, PARTS):
        m = v * density
        a, b, d = inertia_box(m, *s)
        dx, dy, dz = c[0], c[1], c[2] - cz
        ixx += a + m * (dy * dy + dz * dz)
        iyy += b + m * (dx * dx + dz * dz)
        izz += d + m * (dx * dx + dy * dy)

    lines = ['<?xml version="1.0"?>', f'<robot name="{SLUG}">', f'  <link name="{BODY}">',
             "    <inertial>", f'      <origin xyz="0 0 {cz:.4f}" rpy="0 0 0" />',
             f'      <mass value="{MASS:g}" />',
             f'      <inertia ixx="{ixx:.4f}" ixy="0" ixz="0" iyy="{iyy:.4f}" iyz="0" izz="{izz:.4f}" />',
             "    </inertial>", "    <visual>", '      <origin xyz="0 0 0" rpy="1.5707963 0 0" />',
             "      <geometry>", f'        <mesh filename="assets/{BODY}.glb" />', "      </geometry>",
             "    </visual>"]
    # One collision box per board and block, so every fork opening stays open.
    for name, c, s, _ in PARTS:
        lines += [f"    <collision name=\"{SLUG}_{name}\">",
                  f'      <origin xyz="{c[0]:.5f} {c[1]:.5f} {c[2]:.4f}" rpy="0 0 0" />',
                  f'      <geometry><box size="{s[0]:.3f} {s[1]:.3f} {s[2]:.3f}" /></geometry>',
                  "    </collision>"]
    lines.append("  </link>")
    for name, xyz, _purpose in FRAMES:
        side = name.split("_")[-3] if name.endswith("fork_entry") else None
        yaw = FRAME_YAW[side] if side else 0.0
        lines += [f'  <link name="{name}" />', f'  <joint name="{name}_fixed" type="fixed">',
                  f'    <parent link="{BODY}" />', f'    <child link="{name}" />',
                  f'    <origin xyz="{xyz[0]:.5f} {xyz[1]:.5f} {xyz[2]:.4f}" rpy="0 0 {yaw:.7f}" />',
                  "  </joint>"]
    lines.append("</robot>")
    (HERE / "model.urdf").write_text("\n".join(lines) + "\n", encoding="utf-8")


def render(body):
    """Three-quarter front view on a soft grey backdrop, 1200 x 960, like the other renders."""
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
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Backdrop"
    floor.data.materials.append(grey)

    bpy.ops.object.light_add(type="AREA", location=(-2.0, -2.5, 3.0))
    key = bpy.context.active_object
    key.data.energy, key.data.size = 450, 3.0
    key.rotation_euler = (math.radians(45), 0, math.radians(-38))
    bpy.ops.object.light_add(type="AREA", location=(2.5, -1.0, 2.0))
    fill = bpy.context.active_object
    fill.data.energy, fill.data.size = 150, 3.0
    fill.rotation_euler = (math.radians(55), 0, math.radians(65))

    bpy.ops.object.camera_add(location=(1.55, -1.95, 1.25))
    cam = bpy.context.active_object
    cam.data.lens = 58
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0, 0, 0.05)
    scene.collection.objects.link(target)
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    scene.camera = cam

    (HERE / "renders").mkdir(exist_ok=True)
    for still, frame in (("rest", 1), ("open", 60)):
        scene.frame_set(frame)
        scene.render.filepath = str(HERE / "renders" / f"{still}.webp")
        bpy.ops.render.render(write_still=True)
    # Studio objects are for the renders only; the saved model holds the object alone.
    for obj in (floor, key, fill, cam, target):
        bpy.data.objects.remove(obj, do_unlink=True)


if __name__ == "__main__":
    body = build_scene()
    export_glb(body)
    write_urdf()
    render(body)
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0  # no model.blend1 backup
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)
    print("built", SLUG, "front opening", FRONT_OPENING, FRONT_OPENING_H,
          "side opening", SIDE_OPENING, SIDE_OPENING_H)
