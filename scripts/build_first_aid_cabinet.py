"""Build #197 First-Aid Cabinet.

Typology reference:
https://www.kaiserkraft.ie/staff-room-furniture/first-aid/first-aid-cupboard-din-13169/p/M75747/

Run from the repository root:
    python scripts/build_first_aid_cabinet.py [--no-render]
or: blender -b --python scripts/build_first_aid_cabinet.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/safety-equipment/197-first_aid_cabinet/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "safety-equipment" / "197-first_aid_cabinet"
SLUG = "first_aid_cabinet"

HALF_W, HEIGHT, CARCASS_Y = 0.210, 0.580, -0.155
SHEET = 0.0015
SUPPORT_T = 0.006
DOOR_BACK_Y, DOOR_FRONT_Y = -0.157, -0.175
DOOR_T = DOOR_BACK_Y - DOOR_FRONT_Y
DOOR_W = 2 * HALF_W
SHELF_FRONT_Y = -0.090
SHELF_Z = (0.180, 0.370)
FLAP_HALF_W, FLAP_H, FLAP_LIP = 0.160, 0.137, 0.015
FLAP_PIVOT = (0, -0.1495, 0.008)
TRAY_Z = (0.190, 0.315, 0.440)
TRAY_HALF_W, TRAY_DEPTH, TRAY_H = 0.170, 0.0735, 0.045
LATCH_X, LATCH_Z = -0.390, 0.300
PULL_Z = (0.170, 0.250)
FRONT_FACE = (math.pi / 2, 0, 0)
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
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
}


def span(x0, x1, y0, y1, z0, z1, material, **options):
    return Box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), material, **options)


def support_sheet(x0, x1, y0, y1, top, material):
    """Thin visible sheet whose collision box reaches SUPPORT_T below the same top surface."""
    return [span(x0, x1, y0, y1, top - SHEET, top, material, collide=False),
            span(x0, x1, y0, y1, top - SUPPORT_T, top, material, visible=False)]


def build_body():
    inner = HALF_W - SHEET
    shapes = [
        span(-HALF_W, -inner, CARCASS_Y, 0, 0, HEIGHT, "front"),
        span(inner, HALF_W, CARCASS_Y, 0, 0, HEIGHT, "front"),
        *support_sheet(-inner, inner, CARCASS_Y, 0, SHEET, "front"),
        *support_sheet(-inner, inner, CARCASS_Y, 0, HEIGHT, "front"),
        span(-inner, inner, -SHEET, 0, SHEET, HEIGHT - SHEET, "front"),
    ]
    for s in (-1, 1):
        shapes.append(span(*sorted((s * (FLAP_HALF_W + 0.001), s * inner)), -0.151, -0.1495, SHEET, 0.150, "front"))
    for z in SHELF_Z:
        shapes += support_sheet(-inner, inner, SHELF_FRONT_Y, -SHEET, z, "steel")
        shapes.append(span(-inner, inner, SHELF_FRONT_Y, SHELF_FRONT_Y + SHEET, z, z + 0.012, "steel"))
    for z in (0.080, 0.500):
        shapes.append(Cylinder((HALF_W, DOOR_BACK_Y, z), 0.004, 0.050, "graphite", collide=False))
    frames = [Frame("wall_anchor", (0, 0, 0.540), "wall_mount"),
              Frame("top_surface", (0, CARCASS_Y / 2, HEIGHT), "place_surface"),
              Frame("lower_compartment", (0, -0.075, 0.090), "container_volume")]
    for i, z in enumerate(SHELF_Z, 1):
        frames.append(Frame(f"shelf_{i}_surface", (0, SHELF_FRONT_Y / 2, z), "place_surface"))
    return Link("body", shapes, frames=frames)


def build_door():
    outer, back = -DOOR_T, 0
    cx = -DOOR_W / 2
    face = outer + SHEET
    shapes = [
        span(-DOOR_W, 0, outer, face, 0, HEIGHT, "front"),
        span(-DOOR_W, -DOOR_W + SHEET, face, back, 0, HEIGHT, "front"),
        span(-SHEET, 0, face, back, 0, HEIGHT, "front"),
        span(-DOOR_W + SHEET, -SHEET, face, back, 0, SHEET, "front"),
        span(-DOOR_W + SHEET, -SHEET, face, back, HEIGHT - SHEET, HEIGHT, "front"),
        span(cx - 0.055, cx + 0.055, outer - 0.001, outer, 0.403, 0.437, "stone", collide=False),
        span(cx - 0.017, cx + 0.017, outer - 0.001, outer, 0.365, 0.403, "stone", collide=False),
        span(cx - 0.017, cx + 0.017, outer - 0.001, outer, 0.437, 0.475, "stone", collide=False),
        Cylinder((LATCH_X, outer - 0.002, LATCH_Z), 0.016, 0.004, "graphite", rpy=FRONT_FACE, vertices=48),
        Cylinder((LATCH_X, outer - 0.022, sum(PULL_Z) / 2), 0.005, PULL_Z[1] - PULL_Z[0] + 0.020, "accent"),
    ]
    for z in PULL_Z:
        shapes.append(Cylinder((LATCH_X, outer - 0.011, z), 0.004, 0.022, "accent", rpy=FRONT_FACE))
    frames = [Frame("door_grip", (LATCH_X, outer - 0.022, sum(PULL_Z) / 2), "grasp", UPRIGHT_GRIP)]
    y0, y1 = face, face + TRAY_DEPTH
    for i, z in enumerate(TRAY_Z, 1):
        x0, x1 = cx - TRAY_HALF_W, cx + TRAY_HALF_W
        shapes += [
            *support_sheet(x0, x1, y0, y1, z + SHEET, "steel"),
            span(x0, x1, y1 - SHEET, y1, z + SHEET, z + TRAY_H, "steel"),
            span(x0, x0 + SHEET, y0, y1 - SHEET, z + SHEET, z + TRAY_H, "steel"),
            span(x1 - SHEET, x1, y0, y1 - SHEET, z + SHEET, z + TRAY_H, "steel"),
        ]
        frames.append(Frame(f"door_tray_{i}_volume", (cx, (y0 + y1) / 2, z + TRAY_H / 2), "container_volume"))
    return Link("door", shapes, Joint("revolute", (HALF_W, DOOR_BACK_Y, 0), (0, 0, 1), 0, 1.92, 1.4, effort=20), frames)


def build_latch():
    shapes = [
        Cylinder((0, -0.005, 0), 0.012, 0.010, "accent", rpy=FRONT_FACE),
        span(-0.004, 0.004, -0.022, -0.010, -0.017, 0.017, "accent"),
    ]
    return Link("latch", shapes,
                Joint("revolute", (LATCH_X, -DOOR_T - 0.004, LATCH_Z), (0, 1, 0), 0, 1.57, 1.57, parent="door", effort=5),
                [Frame("latch_control", (0, -0.016, 0), "control", UPRIGHT_GRIP)])


def build_folding_tray():
    shapes = [
        span(-FLAP_HALF_W, FLAP_HALF_W, -SHEET, 0, 0, FLAP_H, "steel", collide=False),
        span(-FLAP_HALF_W, FLAP_HALF_W, -SUPPORT_T, 0, 0, FLAP_H, "steel", visible=False),
        span(-FLAP_HALF_W, FLAP_HALF_W, 0, FLAP_LIP, FLAP_H - SHEET, FLAP_H, "steel"),
        span(-0.045, 0.045, -SHEET, 0.010, FLAP_H, FLAP_H + 0.012, "accent"),
    ]
    for s in (-1, 1):
        shapes.append(span(*sorted((s * (FLAP_HALF_W - SHEET), s * FLAP_HALF_W)), 0, FLAP_LIP, 0.016, FLAP_H - SHEET,
                           "steel"))
    return Link("folding_tray", shapes, Joint("revolute", FLAP_PIVOT, (1, 0, 0), 0, 1.57, 1.2, effort=20),
                [Frame("folding_tray_grip", (0, 0.004, FLAP_H + 0.006), "grasp"),
                 Frame("folding_tray_surface", (0, 0, FLAP_H / 2), "place_surface", (-math.pi / 2, 0, 0))])


def build_links():
    return [build_body(), build_door(), build_latch(), build_folding_tray()]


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

    bpy.ops.object.camera_add(location=(-0.85, -1.7, 1.1))
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.data.clip_start = 0.01
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.05, -0.22, 0.27)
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
