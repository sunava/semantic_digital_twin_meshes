"""Build #190 CO2 Fire Extinguisher, 5 kg, headless.

Run from the repository root, with the `bpy` package (Blender 4.0+) installed:
    python scripts/build_co2_fire_extinguisher_5kg.py
or with the Blender app:
    blender -b --python scripts/build_co2_fire_extinguisher_5kg.py
Add --no-render to skip the two renders while you work.

Writes into objects/articulated/safety-equipment/190-co2_fire_extinguisher_5kg/: model.blend, assets/<link>.glb (one per link), model.urdf, renders/rest.webp and
renders/open.webp. Same five parts as #187:
  1. Reference dimensions  - every size, with the reference it comes from.
  2. Building blocks       - Box, Cyl (new here: round parts), Frame, Joint, Link.
  3. The parts             - body (bottle + valve), squeeze lever, safety pin, swivel horn.
  4. Combining             - the wall_anchor frame, where a wall bracket's hook goes.
  5. Output                - Blender objects, GLBs, URDF, timeline, renders.

Frame: metres, Z up, front toward -Y. Origin at floor level, centre of the bottle.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "safety-equipment" / "190-co2_fire_extinguisher_5kg"
SLUG = "co2_fire_extinguisher_5kg"

# =========================================================================================
# 1. Reference dimensions (metres)
# Typology: portable 5 kg CO2 stored-pressure extinguisher with a hand lever, -30..+60 degC,
#   certified to DIN EN 3, sold with a wall bracket or a floor stand.
#   https://cws-fire-safety.com/en/products/fire-extinguishers/co2-fire-extinguishers?hsLang=en
#   That page gives no dimensions. Size class from three published 5 kg CO2 datasheets:
#   overall height 670 / 698 / 743 mm, bottle diameter 152 / 152 / 136 mm (see NOTICE.md).
# Our values are our own picks inside that class; details not in any reference are
# "chosen by us".
# =========================================================================================
BOTTLE_R = 0.070            # changed by us: Ø140, inside the Ø136-152 class
BOTTLE_Z0 = 0.010           # bottle starts 10 mm up, inside the foot ring
BOTTLE_Z1 = 0.520           # top of the straight part
SHOULDER_Z1 = 0.575         # top of the domed shoulder (modelled as a cone)
SHOULDER_R_TOP = 0.030
NECK_R, NECK_Z1 = 0.020, 0.600
VALVE_R, VALVE_Z1 = 0.020, 0.665
FOOT_R, FOOT_H = 0.072, 0.030       # chosen by us: rubber foot ring
BAND_Z = (0.440, 0.480)             # black CO2 identification band (EN 3 colour coding)

HANDLE_Z = 0.635                    # fixed carry handle, under the lever
HANDLE_LEN = 0.110                  # chosen by us
LEVER_PIVOT = (0.0, 0.010, 0.668)   # lever hinge at the back of the valve head
LEVER_LEN = 0.145                   # chosen by us
LEVER_TILT = 0.25                   # rad: rest angle above horizontal; squeezed = level
                                    # -> overall height about 0.70 m (changed by us, class 670-743)
PIN_ORIGIN = (0.016, -0.020, 0.655) # safety pin enters the valve block from +X
PIN_STROKE = 0.040                  # pulled clear of the 34 mm pin length
SWIVEL = (-0.120, 0.0, 0.620)       # horn swivel at the end of the side outlet pipe
HORN_TOP, HORN_BOTTOM = -0.070, -0.380   # horn cone, in the horn link frame (hangs down)
HORN_R_TOP, HORN_R_MOUTH = 0.012, 0.045  # chosen by us
LUG_Z = 0.590                       # hanging lug for the wall bracket hook

# =========================================================================================
# 2. Building blocks
# A Link is one rigid part. Its shapes and frames are given in the link's own frame, whose
# origin is the joint origin. The body link has no joint; its frame is the model frame.
# =========================================================================================
@dataclass
class Box:
    centre: tuple
    size: tuple
    material: str
    rpy: tuple = (0.0, 0.0, 0.0)
    collide: bool = True        # False for paint-thin details (labels, bands)
    rho: float = None           # density override (kg/m3); None = the material's


@dataclass
class Cyl:
    """Cylinder (or cone if radius_top is set) along its local Z; rpy turns it."""
    centre: tuple
    radius: float
    length: float
    material: str
    rpy: tuple = (0.0, 0.0, 0.0)
    radius_top: float = None
    collide: bool = True
    vertices: int = 32
    rho: float = None


@dataclass
class Frame:
    name: str
    xyz: tuple
    purpose: str
    rpy: tuple = (0.0, 0.0, 0.0)


@dataclass
class Joint:
    type: str
    origin: tuple            # in the BODY frame
    axis: tuple
    lower: float
    upper: float
    inspect: float


@dataclass
class Link:
    part: str
    shapes: list
    joint: Joint = None
    frames: list = field(default_factory=list)


# Linear RGB, roughness, metallic, density (kg/m3) for the mass estimate.
PALETTE = {
    "clay": ((0.552, 0.136, 0.05, 1.0), 0.45, 0.0, 1450),    # bottle (see EFFECTIVE note)
    "graphite": ((0.035, 0.038, 0.038, 1.0), 0.42, 0.0, 1150),  # band, handle, horn (moulded)
    "steel": ((0.62, 0.63, 0.62, 1.0), 0.33, 1.0, 7850),     # valve, neck, pipe, pin
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),  # label panel
    "rubber": ((0.019, 0.022, 0.021, 1.0), 0.85, 0.0, 1200),  # foot ring
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),  # lever, pin ring, horn grip
}
# EFFECTIVE: the bottle is drawn as a solid cylinder. 1450 kg/m3 over its volume gives about
# 12 kg = a steel shell (about 7 kg) plus 5 kg of liquid CO2. With the valve head the model
# weighs about 15.5 kg charged, inside the 12-20 kg range of the datasheets.


# =========================================================================================
# 3. The parts
# =========================================================================================
def build_body():
    """Bottle, valve head, carry handle, outlet pipe, horn clip and hanging lug: all fixed."""
    s = []
    s.append(Cyl((0, 0, FOOT_H / 2), FOOT_R, FOOT_H, "rubber", vertices=48))
    s.append(Cyl((0, 0, (BOTTLE_Z0 + BOTTLE_Z1) / 2), BOTTLE_R, BOTTLE_Z1 - BOTTLE_Z0, "clay", vertices=48))
    s.append(Cyl((0, 0, sum(BAND_Z) / 2), BOTTLE_R + 0.0008, BAND_Z[1] - BAND_Z[0], "graphite",
                 collide=False, vertices=48))
    s.append(Cyl((0, 0, (BOTTLE_Z1 + SHOULDER_Z1) / 2), BOTTLE_R, SHOULDER_Z1 - BOTTLE_Z1, "clay",
                 radius_top=SHOULDER_R_TOP, vertices=48))
    s.append(Cyl((0, 0, (SHOULDER_Z1 + NECK_Z1) / 2), NECK_R, NECK_Z1 - SHOULDER_Z1, "steel"))
    s.append(Cyl((0, 0, (NECK_Z1 + VALVE_Z1) / 2), VALVE_R, VALVE_Z1 - NECK_Z1, "steel"))
    # Label panel on the front (flat, narrow so it sits on the curve)
    s.append(Box((0, -BOTTLE_R + 0.0015, 0.300), (0.050, 0.004, 0.140), "stone", collide=False))
    # Valve block in front of the valve body: carries the pin bore and the carry handle
    s.append(Box((0, -0.012, 0.645), (0.032, 0.040, 0.040), "steel"))
    # Fixed carry handle, sticking out to the front, with a turned-down tip
    hy = -0.032 - HANDLE_LEN / 2
    s.append(Box((0, hy, HANDLE_Z), (0.030, HANDLE_LEN, 0.006), "graphite"))
    s.append(Box((0, -0.032 - HANDLE_LEN + 0.003, HANDLE_Z - 0.008), (0.030, 0.006, 0.016), "graphite"))
    # Lever pivot lugs on the back of the valve head
    s.append(Box((0, LEVER_PIVOT[1], LEVER_PIVOT[2] - 0.006), (0.036, 0.016, 0.022), "steel"))
    # Side outlet pipe toward -X, ending at the horn swivel
    x0, x1 = -0.018, SWIVEL[0] + 0.012
    s.append(Cyl(((x0 + x1) / 2, 0, SWIVEL[2]), 0.007, x0 - x1, "steel", rpy=(0, math.pi / 2, 0)))
    # Clip on the bottle's left side that holds the horn at rest
    s.append(Box((-0.080, 0, 0.340), (0.022, 0.030, 0.030), "graphite"))
    # Hanging lug at the back, above the shoulder: a wall bracket's hook goes through it
    s.append(Box((0, 0.0475, LUG_Z), (0.020, 0.055, 0.008), "graphite"))

    frames = [
        Frame("carry_handle_grip", (0, hy - 0.010, HANDLE_Z), "grasp", (0, 0, math.pi / 2)),
    ]
    return Link("body", s, None, frames)


def build_lever():
    """Squeeze lever above the carry handle. Revolute about +X at its back pivot.

    At rest it points forward and LEVER_TILT up; squeezing it toward the handle is a positive
    rotation about +X (the front end goes down), until it lies level.
    """
    d = (0.0, -math.cos(LEVER_TILT), math.sin(LEVER_TILT))   # direction along the lever
    c = tuple(v * LEVER_LEN / 2 for v in d)
    shapes = [Box(c, (0.030, LEVER_LEN, 0.006), "accent", rpy=(-LEVER_TILT, 0, 0), rho=7850)]  # painted steel
    press = tuple(v * 0.110 for v in d)
    return Link(
        "squeeze_lever", shapes,
        # PROMPT.md: lever = revolute, real range, inspect near full range
        Joint("revolute", LEVER_PIVOT, (1, 0, 0), 0.0, LEVER_TILT, LEVER_TILT),
        [Frame("squeeze_lever_press", (press[0], press[1], press[2] + 0.003), "control",
               (-LEVER_TILT, 0, 0))],
    )


def build_pin():
    """Safety pin through the valve block, pulled out sideways along +X (prismatic)."""
    rod_x0, rod_x1 = -0.030, 0.006
    shapes = [
        Cyl(((rod_x0 + rod_x1) / 2, 0, 0), 0.0025, rod_x1 - rod_x0, "steel", rpy=(0, math.pi / 2, 0), vertices=12),
        Cyl((0.018, 0, 0), 0.012, 0.004, "accent", rpy=(math.pi / 2, 0, 0)),   # pull tab, faces ±Y
    ]
    return Link(
        "safety_pin", shapes,
        # PROMPT.md: plunger/pin = prismatic along the pull direction, inspect = full stroke
        Joint("prismatic", PIN_ORIGIN, (1, 0, 0), 0.0, PIN_STROKE, PIN_STROKE),
        [Frame("safety_pin_ring", (0.022, 0, 0), "grasp")],
    )


def build_horn():
    """Discharge horn on a swivel. Hangs down in its clip at rest, swings forward to use.

    Rotation about -X: the bottom of the horn moves to -Y (forward). Inspect 1.40 rad leaves the
    horn pointing forward and slightly down, as it is aimed at the base of a fire.
    """
    length = HORN_TOP - HORN_BOTTOM
    shapes = [
        Cyl((0, 0, 0), 0.013, 0.026, "steel", rpy=(0, math.pi / 2, 0)),                # swivel hub
        Cyl((0, 0, -0.0375), 0.008, 0.065, "graphite"),                                 # drop tube
        Cyl((0, 0, (HORN_TOP + HORN_BOTTOM) / 2), HORN_R_MOUTH, length, "graphite",
            radius_top=HORN_R_TOP, rho=250),          # horn cone; rho: a ~3 mm hollow shell
        Cyl((0, 0, HORN_BOTTOM - 0.0005), HORN_R_MOUTH - 0.004, 0.002, "rubber",
            collide=False),                           # dark disc: reads as the open mouth
        Cyl((0, 0, -0.105), 0.022, 0.050, "accent"),                                    # grip sleeve
    ]
    return Link(
        "horn", shapes,
        # PROMPT.md: folding part = revolute, real range (0..90 deg), inspect unfolded
        Joint("revolute", SWIVEL, (-1, 0, 0), 0.0, 1.57, 1.40),
        [Frame("horn_grip", (0, 0, -0.105), "grasp", (0, math.pi / 2, 0))],
    )


# =========================================================================================
# 4. Combining
# A wall bracket's hook goes through the lug, so its hook point sits at this frame.
# Standing on the floor needs no frame: the model origin is the floor centre of the bottle.
# =========================================================================================
def combine_frames():
    return [Frame("wall_anchor", (0, 0.065, LUG_Z), "wall_mount")]


# =========================================================================================
# 5. Output
# =========================================================================================
def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, metal, _density = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def add_shape(sh):
    if isinstance(sh, Box):
        bpy.ops.mesh.primitive_cube_add(size=1, location=sh.centre, rotation=sh.rpy)
        obj = bpy.context.active_object
        obj.scale = sh.size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bevel = obj.modifiers.new("bevel", "BEVEL")
        bevel.width = min(0.001, 0.3 * min(sh.size))
        bevel.segments = 1
        bpy.ops.object.modifier_apply(modifier="bevel")
    else:
        if sh.radius_top is None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=sh.vertices, radius=sh.radius, depth=sh.length,
                                                location=sh.centre, rotation=sh.rpy)
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=sh.vertices, radius1=sh.radius, radius2=sh.radius_top,
                                            depth=sh.length, location=sh.centre, rotation=sh.rpy)
        obj = bpy.context.active_object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return obj


def mesh_for_link(link, parent):
    for mat_name in sorted({s.material for s in link.shapes}):
        pieces = [add_shape(s) for s in link.shapes if s.material == mat_name]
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


def build_scene(links):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 120
    empties = {}
    for link in links:
        empty = bpy.data.objects.new(f"{SLUG}_{link.part}", None)
        empty.empty_display_size = 0.03
        scene.collection.objects.link(empty)
        if link.part != "body":
            empty.parent = empties["body"]
        empties[link.part] = empty
        mesh_for_link(link, empty)
        for f in link.frames:
            fe = bpy.data.objects.new(f"{SLUG}_{f.name}", None)
            fe.empty_display_type = "ARROWS"
            fe.empty_display_size = 0.04
            fe.location, fe.rotation_euler = f.xyz, f.rpy
            fe.parent = empty
            scene.collection.objects.link(fe)
    return empties


def export_glbs(links, empties):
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
    """Mass, centre of mass and full inertia tensor from the primitives (parallel axis)."""
    parts = []
    for s in link.shapes:
        rho = s.rho or PALETTE[s.material][3]
        if isinstance(s, Box):
            x, y, z = s.size
            m = x * y * z * rho
            local = Matrix(((m * (y * y + z * z) / 12, 0, 0), (0, m * (x * x + z * z) / 12, 0),
                            (0, 0, m * (x * x + y * y) / 12)))
        else:
            r = s.radius if s.radius_top is None else (s.radius + s.radius_top) / 2
            h = s.length
            m = math.pi * r * r * h * rho
            ixx = m * (3 * r * r + h * h) / 12
            local = Matrix(((ixx, 0, 0), (0, ixx, 0), (0, 0, m * r * r / 2)))
        R = Euler(s.rpy, "XYZ").to_matrix()
        parts.append((m, s.centre, R @ local @ R.transposed()))
    mt = sum(p[0] for p in parts)
    c = [sum(m * ctr[k] for m, ctr, _ in parts) / mt for k in range(3)]
    I = Matrix(((0, 0, 0), (0, 0, 0), (0, 0, 0)))
    for m, ctr, Il in parts:
        d = [ctr[k] - c[k] for k in range(3)]
        dd = sum(v * v for v in d)
        for a in range(3):
            for b in range(3):
                I[a][b] += Il[a][b] + m * ((dd if a == b else 0) - d[a] * d[b])
    return mt, c, I


def f3(v):
    return " ".join(f"{round(x, 6) + 0.0:g}" for x in v)


def collision_xml(s):
    if isinstance(s, Box):
        geom = f'<box size="{f3(s.size)}"/>'
    else:
        # A cone collides as a cylinder of its larger radius: conservative, still convex.
        r = s.radius if s.radius_top is None else max(s.radius, s.radius_top)
        geom = f'<cylinder radius="{r:g}" length="{s.length:g}"/>'
    return f'    <collision><origin xyz="{f3(s.centre)}" rpy="{f3(s.rpy)}"/><geometry>{geom}</geometry></collision>'


def write_urdf(links):
    out = ['<?xml version="1.0"?>', f'<robot name="{SLUG}">']
    for link in links:
        name = f"{SLUG}_{link.part}"
        m, c, I = inertial(link)
        out += [f'  <link name="{name}">',
                f'    <inertial><origin xyz="{f3(c)}" rpy="0 0 0"/><mass value="{m:.5g}"/>'
                f'<inertia ixx="{I[0][0]:.6g}" ixy="{I[0][1]:.6g}" ixz="{I[0][2]:.6g}" '
                f'iyy="{I[1][1]:.6g}" iyz="{I[1][2]:.6g}" izz="{I[2][2]:.6g}"/></inertial>',
                f'    <visual><origin xyz="0 0 0" rpy="1.5707963 0 0"/>'
                f'<geometry><mesh filename="assets/{name}.glb"/></geometry></visual>']
        out += [collision_xml(s) for s in link.shapes if s.collide]
        out.append("  </link>")
    for link in links:
        j = link.joint
        if j is None:
            continue
        name = f"{SLUG}_{link.part}"
        effort, velocity = (20, 0.1) if j.type == "prismatic" else (10, 1.0)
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
    """Same studio as #187, camera moved in for a 0.7 m object."""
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

    bpy.ops.object.camera_add(location=(0.80, -1.20, 0.80))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (-0.025, -0.09, 0.36)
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


def report_bounds():
    """Print the overall size (rest pose) and triangle count, for README and collection.json."""
    bpy.context.scene.frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi, tris = [9] * 3, [-9] * 3, 0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        for v in me.vertices:
            p = o.matrix_world @ v.co
            for k in range(3):
                lo[k], hi[k] = min(lo[k], p[k]), max(hi[k], p[k])
    print(f"bounds x {lo[0]:.3f}..{hi[0]:.3f}  y {lo[1]:.3f}..{hi[1]:.3f}  z {lo[2]:.3f}..{hi[2]:.3f}")
    print(f"size W x D x H = {hi[0]-lo[0]:.3f} x {hi[1]-lo[1]:.3f} x {hi[2]-lo[2]:.3f} m, {tris} triangles")


def main():
    body = build_body()
    body.frames += combine_frames()
    links = [body, build_lever(), build_pin(), build_horn()]

    empties = build_scene(links)
    export_glbs(links, empties)
    write_urdf(links)
    animate(links, empties)
    report_bounds()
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
    for l in links:
        print(f"  mass {SLUG}_{l.part}: {inertial(l)[0]:.2f} kg")


if __name__ == "__main__":
    main()
