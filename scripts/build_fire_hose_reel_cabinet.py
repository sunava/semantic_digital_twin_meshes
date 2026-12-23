"""Build #200 Fire Hose Reel Cabinet.

Typology reference:
https://cofem.com/wp-content/uploads/2025/07/B330_DATASHEET.pdf

Run from the repository root:
    python scripts/build_fire_hose_reel_cabinet.py [--no-render]
or: blender -b --python scripts/build_fire_hose_reel_cabinet.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/safety-equipment/200-fire_hose_reel_cabinet/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "safety-equipment" / "200-fire_hose_reel_cabinet"
SLUG = "fire_hose_reel_cabinet"

HALF_W, HEIGHT, CARCASS_Y = 0.320, 0.680, -0.230
SHEET = 0.0015
DOOR_BACK_Y, DOOR_T, DOOR_W = -0.232, 0.018, 0.640
WINDOW = (0.110, 0.530, 0.150, 0.620)
LATCH_X, LATCH_Z, PULL_Z = -0.585, 0.430, (0.300, 0.380)
ARM_PIVOT = (-0.285, -0.205, 0.390)
REEL_R, REEL_LOCAL = 0.250, (0.285, 0.083, 0)
DISC_Y, DISC_T = 0.075, 0.003
HOSE_TURNS, HOSE_D = 5, 0.028
VALVE = (0.220, -0.120, 0.150)
NOZZLE_REST = (0.080, -0.150, 0.065)
NOZZLE_TRAVEL = 0.150
FRONT_FACE = (math.pi / 2, 0, 0)
ALONG_X = (0, math.pi / 2, 0)
UPRIGHT_GRIP = (0, math.pi / 2, 0)


@dataclass
class Box:
    centre: tuple
    size: tuple
    material: str
    rpy: tuple = (0.0, 0.0, 0.0)
    collide: bool = True
    visible: bool = True
    rho: float = None
    bevel: float = 0.001


@dataclass
class Cylinder:
    centre: tuple
    radius: float
    length: float
    material: str
    rpy: tuple = (0.0, 0.0, 0.0)
    radius_top: float = None
    collide: bool = True
    visible: bool = True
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
    origin: tuple
    axis: tuple
    lower: float
    upper: float
    inspect: float
    parent: str = "body"
    rpy: tuple = (0.0, 0.0, 0.0)
    effort: float = 200
    velocity: float = 1.0


@dataclass
class Link:
    part: str
    shapes: list
    joint: Joint = None
    frames: list = field(default_factory=list)


PALETTE = {
    "graphite": ((0.035, 0.038, 0.038, 1.0), 0.42, 0.0, 1050),
    "steel": ((0.62, 0.63, 0.62, 1.0), 0.33, 1.0, 7850),
    "front": ((0.86, 0.845, 0.80, 1.0), 0.38, 0.0, 7850),
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),
    "clay": ((0.552, 0.136, 0.05, 1.0), 0.45, 0.0, 7850),
    "rubber": ((0.019, 0.022, 0.021, 1.0), 0.85, 0.0, 1200),
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
    "glass": ((0.92, 0.96, 0.94, 1.0), 0.02, 0.0, 1200),
}


def span(x0, x1, y0, y1, z0, z1, material, **options):
    return Box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), material, **options)


def panel_with_opening(plane, t0, t1, outer, hole, material, **options):
    u0, u1, z0, z1 = outer
    h0, h1, hz0, hz1 = hole
    pieces = [(u0, h0, z0, z1), (h1, u1, z0, z1), (h0, h1, z0, hz0), (h0, h1, hz1, z1)]
    return [span(a, b, t0, t1, c, d, material, **options) if plane == "front"
            else span(t0, t1, a, b, c, d, material, **options)
            for a, b, c, d in pieces if b - a > 1e-6 and d - c > 1e-6]


def build_body():
    inner = HALF_W - SHEET
    shapes = [
        span(-HALF_W, -inner, CARCASS_Y, 0, 0, HEIGHT, "clay"),
        span(inner, HALF_W, CARCASS_Y, 0, 0, HEIGHT, "clay"),
        span(-inner, inner, CARCASS_Y, 0, 0, SHEET, "clay"),
        span(-inner, inner, CARCASS_Y, 0, HEIGHT - SHEET, HEIGHT, "clay"),
        span(-inner, inner, -SHEET, 0, SHEET, HEIGHT - SHEET, "clay"),
    ]
    px, py, pz = ARM_PIVOT
    for z in (pz - 0.1485, pz + 0.1485):
        shapes.append(span(-inner, px + 0.012, py - 0.012, py + 0.012, z - 0.006, z + 0.006, "graphite", rho=7850))
    vx, vy, vz = VALVE
    shapes += [
        Cylinder(((vx - 0.020 + inner) / 2, vy, vz), 0.016, inner - vx + 0.020, "steel", rpy=ALONG_X, rho=4000),
        Cylinder((vx, vy - 0.020, vz), 0.010, 0.020, "steel", rpy=FRONT_FACE),
        Cylinder((0.275, vy, vz + 0.021), 0.006, 0.020, "steel"),
        Cylinder((0.275, vy, vz + 0.053), 0.026, 0.020, "graphite", rpy=FRONT_FACE, rho=2000),
        Cylinder((0.275, vy - 0.0105, vz + 0.053), 0.022, 0.001, "front", rpy=FRONT_FACE, collide=False, rho=1050),
        Box((0.269, vy - 0.0113, vz + 0.059), (0.002, 0.0006, 0.018), "graphite", rpy=(0, -math.pi / 4, 0), collide=False),
        span(-0.008, 0.008, -0.175, -0.125, SHEET, 0.0475, "graphite", rho=1050),
        span(-0.008, 0.008, -0.131, -0.125, 0.0475, 0.076, "graphite", rho=1050),
        span(0.132, 0.148, -0.175, -0.125, SHEET, 0.0505, "graphite", rho=1050),
        span(0.132, 0.148, -0.131, -0.125, 0.0505, 0.076, "graphite", rho=1050),
    ]
    for z in (0.100, 0.580):
        shapes.append(Cylinder((HALF_W, DOOR_BACK_Y, z), 0.004, 0.050, "graphite", collide=False))
    return Link("body", shapes, frames=[
        Frame("wall_anchor", (0, 0, 0.640), "wall_mount"),
        Frame("water_inlet", (HALF_W, vy, vz), "tool_attachment"),
        Frame("cabinet_volume", (0, CARCASS_Y / 2, HEIGHT / 2), "container_volume")])


def build_door():
    outer, face = -DOOR_T, -DOOR_T + SHEET
    wx0, wx1, wz0, wz1 = WINDOW
    window = (-wx1, -wx0, wz0, wz1)
    shapes = panel_with_opening("front", outer, face, (-DOOR_W, 0, 0, HEIGHT), window, "clay", bevel=0)
    shapes += [
        span(-DOOR_W, -DOOR_W + SHEET, face, 0, 0, HEIGHT, "clay"),
        span(-SHEET, 0, face, 0, 0, HEIGHT, "clay"),
        span(-DOOR_W + SHEET, -SHEET, face, 0, 0, SHEET, "clay"),
        span(-DOOR_W + SHEET, -SHEET, face, 0, HEIGHT - SHEET, HEIGHT, "clay"),
        span(-wx1 - 0.012, -wx0 + 0.012, face, face + 0.003, wz0 - 0.012, wz1 + 0.012, "glass"),
        Cylinder((LATCH_X, outer - 0.002, LATCH_Z), 0.018, 0.004, "graphite", rpy=FRONT_FACE, vertices=48),
        Cylinder((LATCH_X, outer - 0.026, sum(PULL_Z) / 2), 0.006, PULL_Z[1] - PULL_Z[0] + 0.024, "accent"),
    ]
    for z in PULL_Z:
        shapes.append(Cylinder((LATCH_X, outer - 0.013, z), 0.005, 0.026, "accent", rpy=FRONT_FACE))
    return Link("door", shapes, Joint("revolute", (HALF_W, DOOR_BACK_Y, 0), (0, 0, 1), 0, 1.92, 1.4, effort=20),
                [Frame("door_grip", (LATCH_X, outer - 0.026, sum(PULL_Z) / 2), "grasp", UPRIGHT_GRIP)])


def build_latch():
    shapes = [
        Cylinder((0, -0.005, 0), 0.014, 0.010, "accent", rpy=FRONT_FACE),
        span(-0.005, 0.005, -0.024, -0.010, -0.020, 0.020, "accent"),
    ]
    return Link("latch", shapes,
                Joint("revolute", (LATCH_X, -DOOR_T - 0.004, LATCH_Z), (0, 1, 0), 0, 1.57, 1.57, parent="door", effort=5),
                [Frame("latch_control", (0, -0.017, 0), "control", UPRIGHT_GRIP)])


def build_swing_arm():
    rx = REEL_LOCAL[0]
    shapes = [
        Cylinder((0, 0, 0), 0.010, 0.284, "graphite", rho=7850),
        span(-0.004, 0.004, 0.008, 0.185, -0.040, 0.040, "graphite", rho=7850),
        span(-0.004, rx + 0.040, 0.177, 0.185, -0.040, 0.040, "graphite", rho=7850),
        Cylinder((rx, 0.169, 0), 0.020, 0.016, "steel", rpy=FRONT_FACE),
    ]
    return Link("swing_arm", shapes, Joint("revolute", ARM_PIVOT, (0, 0, -1), 0, 1.57, 1.4, effort=100))


def build_reel():
    shapes = [
        Cylinder((0, s * DISC_Y, 0), REEL_R, DISC_T, "front", rpy=FRONT_FACE, vertices=96) for s in (-1, 1)]
    shapes += [
        Cylinder((0, 0, 0), 0.195, 2 * DISC_Y - DISC_T, "rubber", rpy=FRONT_FACE, vertices=64, rho=450),
        Cylinder((0, -DISC_Y - 0.006, 0), 0.050, 0.009, "graphite", rpy=FRONT_FACE, vertices=48, rho=2000),
        Cylinder((0, -DISC_Y - 0.012, 0.205), 0.012, 0.021, "accent", rpy=FRONT_FACE),
    ]
    pitch = (2 * DISC_Y - DISC_T) / HOSE_TURNS
    for i in range(HOSE_TURNS):
        y = (i - (HOSE_TURNS - 1) / 2) * pitch
        for sign in (-1, 1):
            shapes.append(Cylinder((0, y + sign * HOSE_D / 4, 0), 0.215 if sign > 0 else 0.205, HOSE_D / 2, "rubber",
                                   rpy=FRONT_FACE, radius_top=0.205 if sign > 0 else 0.215, vertices=64, rho=20))
    for i in range(5):
        a = 2 * math.pi * (i + 0.5) / 5
        shapes.append(Box((0.135 * math.sin(a), -DISC_Y - 0.0025, 0.135 * math.cos(a)), (0.016, 0.003, 0.150),
                          "stone", rpy=(0, a, 0), collide=False))
    return Link("reel", shapes,
                Joint("continuous", REEL_LOCAL, (0, 1, 0), None, None, 0, parent="swing_arm"),
                [Frame("reel_grip", (0, -DISC_Y - 0.014, 0.205), "grasp")])


def build_valve_lever():
    shapes = [
        Cylinder((0, -0.004, 0), 0.014, 0.008, "accent", rpy=FRONT_FACE),
        span(-0.008, 0.008, -0.008, -0.002, -0.090, 0, "accent"),
    ]
    return Link("valve_lever", shapes,
                Joint("revolute", (VALVE[0], VALVE[1] - 0.030, VALVE[2]), (0, 1, 0), 0, 1.57, 1.4, effort=20),
                [Frame("valve_lever_control", (0, -0.005, -0.070), "control", UPRIGHT_GRIP)])


def build_nozzle():
    shapes = [
        Cylinder((-0.115, 0, 0), 0.0165, 0.030, "rubber", rpy=ALONG_X),
        Cylinder((-0.060, 0, 0), 0.017, 0.080, "accent", rpy=ALONG_X),
        Cylinder((-0.0105, 0, 0), 0.015, 0.019, "graphite", rpy=ALONG_X),
        Cylinder((0.065, 0, 0), 0.014, 0.039, "graphite", rpy=ALONG_X, radius_top=0.010),
        Cylinder((0.0225, 0, 0), 0.010, 0.047, "graphite", rpy=ALONG_X, collide=False),
    ]
    return Link("nozzle", shapes,
                Joint("prismatic", NOZZLE_REST, (0, -1, 0), 0, NOZZLE_TRAVEL, 0.12, effort=20),
                [Frame("nozzle_grip", (-0.060, 0, 0), "grasp"),
                 Frame("nozzle_outlet", (0.0845, 0, 0), "tool_attachment", ALONG_X)])


def build_nozzle_collar():
    shapes = [Cylinder((0, 0, 0), 0.019, 0.044, "accent", rpy=ALONG_X)]
    for i in range(8):
        a = 2 * math.pi * i / 8
        shapes.append(Box((0, 0.0195 * math.cos(a), 0.0195 * math.sin(a)), (0.040, 0.003, 0.005), "accent",
                          rpy=(a, 0, 0)))
    return Link("nozzle_collar", shapes,
                Joint("revolute", (0.0225, 0, 0), (1, 0, 0), 0, 1.57, 1.57, parent="nozzle", effort=5),
                [Frame("nozzle_collar_control", (0, 0, 0), "control")])


def build_links():
    return [build_body(), build_door(), build_latch(), build_swing_arm(), build_reel(), build_valve_lever(),
            build_nozzle(), build_nozzle_collar()]


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, metal, _density = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if name == "glass":
        bsdf.inputs["Transmission Weight"].default_value = 1.0
    return mat


def add_shape(sh):
    if isinstance(sh, Box):
        bpy.ops.mesh.primitive_cube_add(size=1, location=sh.centre, rotation=sh.rpy)
        obj = bpy.context.active_object
        obj.scale = sh.size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if sh.bevel:
            bevel = obj.modifiers.new("bevel", "BEVEL")
            bevel.width = min(sh.bevel, 0.3 * min(sh.size))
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
    visible = [s for s in link.shapes if s.visible]
    for mat_name in sorted({s.material for s in visible}):
        pieces = [add_shape(s) for s in visible if s.material == mat_name]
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
        if link.joint:
            empty.parent = empties[link.joint.parent]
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
        e.delta_rotation_euler = j.rpy
        i, sign = axis_index(j.axis), j.axis[axis_index(j.axis)]
        for frame, value in ((1, 0.0), (60, j.inspect), (120, 0.0)):
            if j.type != "prismatic":
                e.rotation_euler[i] = sign * value
                e.keyframe_insert("rotation_euler", index=i, frame=frame)
            else:
                e.location[i] = j.origin[i] + sign * value
                e.keyframe_insert("location", index=i, frame=frame)


def inertial(link):
    """Mass, centre of mass and full inertia tensor from the primitives (parallel axis)."""
    parts = []
    for s in (s for s in link.shapes if s.visible):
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
        out += [f'  <joint name="{name}_joint" type="{j.type}">',
                f'    <parent link="{SLUG}_{j.parent}"/><child link="{name}"/>',
                f'    <origin xyz="{f3(j.origin)}" rpy="{f3(j.rpy)}"/><axis xyz="{f3(j.axis)}"/>']
        if j.type != "continuous":
            out.append(f'    <limit lower="{j.lower:g}" upper="{j.upper:g}" effort="{j.effort:g}" velocity="{j.velocity:g}"/>')
        out.append("  </joint>")
    for link in links:
        for f in link.frames:
            fname = f"{SLUG}_{f.name}"
            out += [f'  <link name="{fname}"/>',
                    f'  <joint name="{fname}_joint" type="fixed"><parent link="{SLUG}_{link.part}"/>'
                    f'<child link="{fname}"/><origin xyz="{f3(f.xyz)}" rpy="{f3(f.rpy)}"/></joint>']
    out.append("</robot>")
    (HERE / "model.urdf").write_text("\n".join(out) + "\n", encoding="utf-8")


def render():
    """Render the rest and inspection poses with one shared camera."""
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

    bpy.ops.object.camera_add(location=(-0.32, -2.45, 1.5))
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.data.clip_start = 0.01
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0, -0.38, 0.27)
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
    links = build_links()
    empties = build_scene(links)
    export_glbs(links, empties)
    write_urdf(links)
    animate(links, empties)
    report_bounds()
    if "--no-render" not in sys.argv:
        render()
    bpy.context.scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "model.blend"), compress=True)

    joints = [l for l in links if l.joint]
    print(f"built {SLUG}: {len(links)} links, {len(joints)} moving joints, "
          f"{sum(len(l.frames) for l in links)} interaction frames")
    for l in joints:
        print(f"  {SLUG}_{l.part}_joint  {l.joint.type}  {l.joint.lower}..{l.joint.upper}  inspect {l.joint.inspect:g}")
    print(f"  total mass: {sum(inertial(l)[0] for l in links):.3f} kg")
    for l in links:
        print(f"  mass {SLUG}_{l.part}: {inertial(l)[0]:.3f} kg")


if __name__ == "__main__":
    main()
