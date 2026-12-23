"""Build #187 Workbench with Drawers and Cupboard, headless.

Run from the repository root, with the `bpy` package (Blender 4.0+) installed:
    python scripts/build_workbench_drawers_cupboard.py
or with the Blender app:
    blender -b --python scripts/build_workbench_drawers_cupboard.py

Writes into objects/articulated/tables-desks/187-workbench_drawers_cupboard/: model.blend, assets/<link>.glb (one per link), model.urdf, renders/rest.webp and
renders/open.webp. Add --no-render to skip the two renders (about 2 minutes) while you work.

The file has four parts:
  1. Reference dimensions  - every size, with the reference it comes from.
  2. Building blocks       - Box, Frame, Joint, Link: how a part is described.
  3. The parts             - one function per part: body (frame + carcass), cupboard, drawers.
  4. Output                - turns the Links into Blender objects, GLBs, URDF and renders.
Parts 2 and 4 are shared machinery; a new part only needs a function in part 3.

Frame: metres, Z up, front toward -Y. Origin at floor level, centre of the footprint.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "tables-desks" / "187-workbench_drawers_cupboard"
SLUG = "workbench_drawers_cupboard"

# =========================================================================================
# 1. Reference dimensions (metres)
# Reference: kaiserkraft workbench, 1500 mm wide, 2 drawers + 1 door
#   https://www.export.kaiserkraft.com/workbenches-workstations/workbenches/workbench-modular-system/2-drawers-1-door/p/M11715096/
#   1500 x 750 x 840 mm, 40 mm beech worktop, 2 drawers 100 mm high and 650 mm wide,
#   1 door 500 mm high, 750 kg distributed load.
#   Frame: U-profile uprights 80 x 35 mm (same range, standard model, Ref. 479362).
# Not in the reference, chosen by us (generic sheet-steel workbench practice):
#   sheet thickness 1.5 mm, gaps between fronts 3 mm, front thickness 20 mm,
#   leg inset 30 mm, cabinet depth 600 mm, no front rail (knee space).
# =========================================================================================
W, D, H = 1.500, 0.750, 0.840          # overall: X, Y, Z
TOP_T = 0.040                          # worktop thickness
TOP_UNDER = H - TOP_T                  # underside of the worktop: 0.800

LEG_X, LEG_Y = 0.035, 0.080            # upright section (U-profile 80 x 35)
LEG_INSET = 0.030                      # from the worktop edges
RAIL = 0.040                           # square rail section under the top and near the floor
FOOT_RAIL_Z = 0.100                    # centre height of the side foot rails

SHEET = 0.0015                         # cabinet sheet steel
SUPPORT_T = 0.006                      # collision thickness of sheets that carry items
GAP = 0.003                            # gap around every front
FRONT_T = 0.020                        # drawer fronts and door thickness
CAB_W = 0.650                          # cabinet outer width = drawer width in the reference
CAB_D = 0.600                          # cabinet outer depth
DRAWER_FRONT_H = 0.100                 # reference: drawer height
DOOR_H = 0.500                         # reference: door height

# Leg centres
LEG_CX = W / 2 - LEG_INSET - LEG_X / 2                 # 0.7025
LEG_CY = D / 2 - LEG_INSET - LEG_Y / 2                 # 0.305

# Cabinet: hung under the top, its right side against the inner face of the right legs.
CAB_X1 = LEG_CX - LEG_X / 2                            # right outer face: 0.685
CAB_X0 = CAB_X1 - CAB_W                                # left outer face: 0.035
CAB_CX = (CAB_X0 + CAB_X1) / 2
CAB_Y0 = -D / 2 + 0.025                                # front face of the carcass: -0.350
CAB_Y1 = CAB_Y0 + CAB_D                                # back face: 0.250 (clear of back legs)
CAB_Z1 = TOP_UNDER                                     # carcass top touches the worktop

# Fronts, top down: drawer 1, drawer 2, door. Each slot is (z_bottom, z_top) of its front.
_z = CAB_Z1 - SHEET - GAP
DRAWER_SLOTS = []
for _ in range(2):
    DRAWER_SLOTS.append((_z - DRAWER_FRONT_H, _z))
    _z -= DRAWER_FRONT_H + GAP
DOOR_SLOT = (_z - DOOR_H, _z)
CAB_Z0 = DOOR_SLOT[0] - GAP - SHEET                    # carcass bottom (about 84 mm above floor)
DIVIDER_Z = DOOR_SLOT[1] + GAP / 2                     # shelf between drawer zone and cupboard
FRONT_W = CAB_W - 2 * GAP                              # width of every front

# Inside of the carcass, available to drawers and the cupboard.
INNER_X0, INNER_X1 = CAB_X0 + SHEET, CAB_X1 - SHEET    # inner width 0.647
INNER_Y0, INNER_Y1 = CAB_Y0, CAB_Y1 - SHEET            # inner depth 0.5985 (front is open)

# =========================================================================================
# 2. Building blocks
# A Link is one rigid part. Its boxes and frames are given in the link's own frame, whose
# origin is the joint origin. The body link has no joint; its frame is the model frame.
# =========================================================================================
@dataclass
class Box:
    centre: tuple            # (x, y, z) in the link frame
    size: tuple              # (x, y, z) full lengths
    material: str            # key of PALETTE
    supports: bool = False   # items rest on it: collide SUPPORT_T thick below the same top


@dataclass
class Frame:
    name: str                # short name, e.g. "door_grip" -> workbench_..._door_grip
    xyz: tuple               # in the link frame
    purpose: str             # grasp, control, place_surface, container_volume, ...
    rpy: tuple = (0.0, 0.0, 0.0)


@dataclass
class Joint:
    type: str                # "revolute" or "prismatic"
    origin: tuple            # joint origin in the BODY frame
    axis: tuple              # unit vector along X, Y or Z, e.g. (0, -1, 0)
    lower: float
    upper: float
    inspect: float           # position shown in the open render (frame 60)


@dataclass
class Link:
    part: str                # e.g. "door" -> link workbench_..._door, joint ..._door_joint
    boxes: list
    joint: Joint = None      # None only for the body
    frames: list = field(default_factory=list)


# Materials: linear RGB, roughness, density (kg/m3) for the mass estimate.
# Graphite, steel and accent are the collection's shared palette (see #163, #167).
PALETTE = {
    "graphite": ((0.035, 0.039, 0.039, 1.0), 0.42, 7850),   # frame
    "steel": ((0.62, 0.631, 0.62, 1.0), 0.33, 7850),        # cabinet and fronts
    "accent": ((0.302, 0.086, 0.043, 1.0), 0.42, 7850),     # handles
    "beech": ((0.42, 0.27, 0.13, 1.0), 0.60, 700),          # worktop
}
FRONT_DENSITY_FACTOR = 0.15   # fronts are hollow double-walled sheet, not solid steel


# =========================================================================================
# 3. The parts
# =========================================================================================
def build_body():
    """Worktop, frame and cabinet carcass: everything that does not move."""
    boxes, frames = [], []
    # Worktop
    boxes.append(Box((0, 0, H - TOP_T / 2), (W, D, TOP_T), "beech"))
    # Four uprights
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxes.append(Box((sx * LEG_CX, sy * LEG_CY, TOP_UNDER / 2),
                             (LEG_X, LEG_Y, TOP_UNDER), "graphite"))
    # Rails under the top: two sides and the back. No front rail, so the knee space stays open.
    side_len = 2 * LEG_CY - LEG_Y
    for sx in (-1, 1):
        boxes.append(Box((sx * LEG_CX, 0, TOP_UNDER - RAIL / 2), (LEG_X, side_len, RAIL), "graphite"))
        boxes.append(Box((sx * LEG_CX, 0, FOOT_RAIL_Z), (LEG_X, side_len, RAIL), "graphite"))
    back_len = 2 * LEG_CX - LEG_X
    boxes.append(Box((0, LEG_CY, TOP_UNDER - RAIL / 2), (back_len, LEG_X, RAIL), "graphite"))

    # Cabinet carcass: two sides, top, bottom, back and the divider above the cupboard.
    cab_h = CAB_Z1 - CAB_Z0
    cy, cz = (CAB_Y0 + CAB_Y1) / 2, (CAB_Z0 + CAB_Z1) / 2
    for x in (CAB_X0 + SHEET / 2, CAB_X1 - SHEET / 2):
        boxes.append(Box((x, cy, cz), (SHEET, CAB_D, cab_h), "steel"))
    inner_w = CAB_W - 2 * SHEET
    for z in (CAB_Z1 - SHEET / 2, CAB_Z0 + SHEET / 2, DIVIDER_Z):
        boxes.append(Box((CAB_CX, cy, z), (inner_w, CAB_D, SHEET), "steel", supports=z < DIVIDER_Z))
    boxes.append(Box((CAB_CX, CAB_Y1 - SHEET / 2, cz), (inner_w, SHEET, cab_h - 2 * SHEET), "steel"))

    frames.append(Frame("worktop_surface", (-0.2, 0, H), "place_surface"))
    frames.append(Frame("wall_anchor", (0, D / 2, TOP_UNDER), "wall_mount"))
    return Link("body", boxes, None, frames)


def build_cupboard():
    """Cupboard under the drawers: a shelf in the carcass (body) and a hinged door (moving).

    Worked example for the drawers. The door hinges on its front-right corner so it swings
    out to the right, away from the knee space; positive rotation about +Z opens it.
    """
    z0, z1 = DOOR_SLOT
    door_h = z1 - z0
    hinge = (CAB_X0 + GAP, CAB_Y0 - FRONT_T, z0)           # joint origin, body frame
    # In the door's link frame the hinge is at (0, 0, 0); the door extends to -X and +Y.
    boxes = [Box((FRONT_W / 2, FRONT_T / 2, door_h / 2), (FRONT_W, FRONT_T, door_h), "steel")]
    # Vertical bar handle near the free (left) edge, 25 mm in front of the door.
    handle_x, handle_len = FRONT_W - 0.045, 0.160
    handle_z = door_h - 0.120
    boxes.append(Box((handle_x, -0.0215, handle_z), (0.012, 0.012, handle_len), "accent"))
    for dz in (-handle_len / 2 + 0.006, handle_len / 2 - 0.006):
        boxes.append(Box((handle_x, -0.0085, handle_z + dz), (0.012, 0.017, 0.012), "accent"))
    door = Link(
        "door", boxes,
        Joint("revolute", hinge, (0, 0, -1), 0.0, 1.92, 1.40),
        [Frame("door_grip", (handle_x, -0.0215, handle_z), "grasp", (0, -math.pi / 2, 0))],
    )

    # The shelf belongs to the body: it does not move. Returned as extra body boxes.
    shelf_z = (CAB_Z0 + SHEET + DIVIDER_Z) / 2
    shelf = Box((CAB_CX, (CAB_Y0 + CAB_Y1) / 2 + 0.02, shelf_z),
                (INNER_X1 - INNER_X0 - 0.004, CAB_D - 0.06, SHEET), "steel", supports=True)
    body_frames = [
        Frame("cupboard_shelf_surface", (CAB_CX, (CAB_Y0 + CAB_Y1) / 2, shelf_z + SHEET / 2), "place_surface"),
        Frame("cupboard_volume", (CAB_CX, (CAB_Y0 + CAB_Y1) / 2, (CAB_Z0 + DIVIDER_Z) / 2), "container_volume"),
    ]
    return door, [shelf], body_frames


def build_drawers():
    """The two drawers, each on a slide rail. Returns a list of Links, one per drawer.

    Built from:
      DRAWER_SLOTS  - [(z_bottom, z_top), ...] of each drawer FRONT, top drawer first
      FRONT_W, FRONT_T, GAP, SHEET, CAB_X0, CAB_X1, CAB_CX, CAB_Y0
      INNER_X0, INNER_X1, INNER_Y0, INNER_Y1  - the space inside the carcass
    """
    drawers = []
    # Drawer box sizes, the same for both drawers (our choices; the reference gives only
    # the 100 mm front height and 650 mm width).
    side_clear = 0.0125                                  # runner space on each side
    box_w = INNER_X1 - INNER_X0 - 2 * side_clear         # 0.622
    box_d = 0.5                                      # box depth, clear of the carcass back
    box_h = 0.080                                        # side height, below the 100 mm front
    bz = 0.010                                           # box bottom 10 mm above the front's edge
    inner_dept = box_d - SHEET                           # usable depth: sets the joint limits

    for i, (z_bottom, z_top) in enumerate(DRAWER_SLOTS):
        front_h = z_top - z_bottom
        part = f"drawer_{i + 1}"
        # Link frame: origin at the front's bottom-centre on its outer face; +Y goes into the cabinet.
        slide_joint = (CAB_CX, CAB_Y0 - FRONT_T, z_bottom)

        # Front panel
        boxes = [Box((0, FRONT_T / 2, front_h / 2), (FRONT_W, FRONT_T, front_h), "steel")]
        # Open-top box behind the front: bottom, two sides, back
        y0 = FRONT_T
        boxes.append(Box((0, y0 + box_d / 2, bz + SHEET / 2), (box_w, box_d, SHEET), "steel", supports=True))
        for sx in (-1, 1):
            boxes.append(Box((sx * (box_w / 2 - SHEET / 2), y0 + box_d / 2, bz + box_h / 2),
                             (SHEET, box_d, box_h), "steel"))
        # Slide rail, drawer strip: on the outside of each side panel, in the runner gap.
        # The cabinet strip is hidden behind the carcass sides and not modelled.
        rail_t, rail_h = 0.006, 0.035                    # thickness (X) and height (Z)
        for sx in (-1, 1):
            boxes.append(Box((sx * (box_w / 2 + rail_t / 2), y0 + box_d / 2, bz + box_h / 2),
                             (rail_t, box_d, rail_h), "graphite"))
        boxes.append(Box((0, y0 + box_d - SHEET / 2, bz + box_h / 2),
                         (box_w - 2 * SHEET, SHEET, box_h), "steel"))
        # Horizontal bar handle, 25 mm in front of the panel, on two stand-offs
        handle_len, handle_z = 0.200, front_h / 2
        boxes.append(Box((0, -0.0215, handle_z), (handle_len, 0.012, 0.012), "accent"))
        for dx in (-handle_len / 2 + 0.006, handle_len / 2 - 0.006):
            boxes.append(Box((dx, -0.0085, handle_z), (0.012, 0.017, 0.012), "accent"))

        drawers.append(Link(
            part, boxes,
            # PROMPT.md: drawer = prismatic along -Y, 0..0.75 x inner depth, inspect 0.6 x inner depth
            Joint("prismatic", slide_joint, (0, -1, 0),
                  0.0, round(0.75 * inner_dept, 4), round(0.6 * inner_dept, 4)),
            [Frame(f"{part}_grip", (0, -0.0215, handle_z), "grasp"),
             Frame(f"{part}_volume", (0, y0 + box_d / 2, bz + box_h / 2), "container_volume")],
        ))
    return drawers


# =========================================================================================
# 4. Output: Blender scene, GLB per link, URDF, renders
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
    """One mesh object per material, built in the link frame and parented to `parent`."""
    objects = []
    for mat_name in sorted({b.material for b in link.boxes}):
        pieces = []
        for b in (b for b in link.boxes if b.material == mat_name):
            bpy.ops.mesh.primitive_cube_add(size=1, location=b.centre)
            obj = bpy.context.active_object
            obj.scale = b.size
            bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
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
        objects.append(joined)
    return objects


def build_scene(links):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 120
    empties = {}
    for link in links:
        empty = bpy.data.objects.new(f"{SLUG}_{link.part}", None)
        empty.empty_display_size = 0.05
        scene.collection.objects.link(empty)
        if link.part != "body":
            empty.parent = empties["body"]
        empties[link.part] = empty
        mesh_for_link(link, empty)
        for f in link.frames:
            fe = bpy.data.objects.new(f"{SLUG}_{f.name}", None)
            fe.empty_display_type = "ARROWS"
            fe.empty_display_size = 0.06
            fe.location, fe.rotation_euler = f.xyz, f.rpy
            fe.parent = empty
            scene.collection.objects.link(fe)
    return empties


def export_glbs(links, empties):
    """Export each link while every link empty sits at the origin, so each GLB is in its link frame."""
    (HERE / "assets").mkdir(exist_ok=True)
    for link in links:
        bpy.ops.object.select_all(action="DESELECT")
        for child in empties[link.part].children:
            if child.type == "MESH":
                child.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(HERE / "assets" / f"{SLUG}_{link.part}.glb"),
                                  export_format="GLB", use_selection=True, export_yup=True,
                                  export_apply=True, export_animations=False)


def axis_index(axis):
    return next(i for i, a in enumerate(axis) if a != 0)


def animate(links, empties):
    """Place each moving link at its joint origin and key rest (1), inspection (60), rest (120)."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for link in links:
        if link.joint is None:
            continue
        e, j = empties[link.part], link.joint
        e.location = j.origin
        i, sign = axis_index(j.axis), j.axis[axis_index(j.axis)]
        for frame, value in ((1, 0.0), (60, j.inspect), (120, 0.0)):
            if j.type == "revolute":
                e.rotation_euler[i] = sign * value
                e.keyframe_insert("rotation_euler", index=i, frame=frame)
            else:
                e.location[i] = j.origin[i] + sign * value
                e.keyframe_insert("location", index=i, frame=frame)


def inertial(link):
    """Mass, centre of mass and inertia from the boxes (parallel-axis theorem)."""
    parts = []
    for b in link.boxes:
        density = PALETTE[b.material][2]
        if link.part != "body" and b.material == "steel":
            density *= FRONT_DENSITY_FACTOR
        parts.append((b.size[0] * b.size[1] * b.size[2] * density, b))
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
    """Short, exact-enough numbers for the URDF: 0.35, -0.0215, 0."""
    return " ".join(f"{round(x, 6) + 0.0:g}" for x in v)


def write_urdf(links):
    out = ['<?xml version="1.0"?>', f'<robot name="{SLUG}">']
    for link in links:
        name = f"{SLUG}_{link.part}"
        m, c, (ixx, iyy, izz) = inertial(link)
        out += [f'  <link name="{name}">',
                f'    <inertial><origin xyz="{f3(c)}" rpy="0 0 0"/><mass value="{m:.3f}"/>'
                f'<inertia ixx="{ixx:.5f}" ixy="0" ixz="0" iyy="{iyy:.5f}" iyz="0" izz="{izz:.5f}"/></inertial>',
                f'    <visual><origin xyz="0 0 0" rpy="1.5707963 0 0"/>'
                f'<geometry><mesh filename="assets/{name}.glb"/></geometry></visual>']
        # One collision box per part, so the cabinet and drawers stay open inside.
        for b in link.boxes:
            (x, y, z), (w, d, h) = b.centre, b.size
            if b.supports:
                z, h = z + (h - SUPPORT_T) / 2, SUPPORT_T
            out.append(f'    <collision><origin xyz="{f3((x, y, z))}" rpy="0 0 0"/>'
                       f'<geometry><box size="{f3((w, d, h))}"/></geometry></collision>')
        out.append("  </link>")
    for link in links:
        j = link.joint
        if j is None:
            continue
        name = f"{SLUG}_{link.part}"
        effort, velocity = (200, 0.1) if j.type == "prismatic" else (50, 1.0)
        out += [f'  <joint name="{name}_joint" type="{j.type}">',
                f'    <parent link="{SLUG}_body"/><child link="{name}"/>',
                f'    <origin xyz="{f3(j.origin)}" rpy="0 0 0"/><axis xyz="{f3(j.axis)}"/>',
                f'    <limit lower="{j.lower:g}" upper="{j.upper:g}" effort="{effort}" velocity="{velocity}"/>',
                "  </joint>"]
    for link in links:
        for f in link.frames:
            fname = f"{SLUG}_{f.name}"
            out += [f'  <link name="{fname}"/>',
                    f'  <joint name="{fname}_joint" type="fixed"><parent link="{SLUG}_{link.part}"/>'
                    f'<child link="{fname}"/><origin xyz="{f3(f.xyz)}" rpy="{f3(f.rpy)}"/></joint>']
    out.append("</robot>")
    (HERE / "model.urdf").write_text("\n".join(out) + "\n", encoding="utf-8")


def render():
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
    floor.data.materials.append(grey)

    bpy.ops.object.light_add(type="AREA", location=(-2.5, -3.0, 3.5))
    key = bpy.context.active_object
    key.data.energy, key.data.size = 900, 4.0
    key.rotation_euler = (math.radians(45), 0, math.radians(-38))
    bpy.ops.object.light_add(type="AREA", location=(3.0, -1.5, 2.5))
    fill = bpy.context.active_object
    fill.data.energy, fill.data.size = 300, 4.0
    fill.rotation_euler = (math.radians(55), 0, math.radians(65))

    bpy.ops.object.camera_add(location=(2.3, -3.3, 2.05))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.05, -0.05, 0.42)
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
    body = build_body()
    door, shelf_boxes, cupboard_frames = build_cupboard()
    body.boxes += shelf_boxes
    body.frames += cupboard_frames
    links = [body, door] + build_drawers()

    empties = build_scene(links)
    export_glbs(links, empties)
    write_urdf(links)
    animate(links, empties)
    if "--no-render" not in sys.argv:
        render()
    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0  # no model.blend1 backup
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)

    joints = [l for l in links if l.joint]
    print(f"built {SLUG}: {len(links)} links, {len(joints)} moving joints, "
          f"{sum(len(l.frames) for l in links)} interaction frames")
    for l in joints:
        print(f"  {SLUG}_{l.part}_joint  {l.joint.type}  0..{l.joint.upper:g}  inspect {l.joint.inspect:g}")


if __name__ == "__main__":
    main()
