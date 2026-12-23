"""Build #198 Emergency Stop Station.

Typology reference:
https://www.farnell.com/datasheets/2342864.pdf

Run from the repository root:
    python scripts/build_emergency_stop_station.py [--no-render]
or: blender -b --python scripts/build_emergency_stop_station.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/safety-equipment/198-emergency_stop_station/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "safety-equipment" / "198-emergency_stop_station"
SLUG = "emergency_stop_station"

HALF_W, HEIGHT, CORNER_R = 0.0375, 0.075, 0.008
BACK_BOX_Y, SEAM_Y, LID_Y, RING_Y = -0.029, -0.030, -0.053, -0.0555
CENTRE_Z = HEIGHT / 2
STROKE, TWIST = 0.006, 0.785
MUSHROOM_BACK, MUSHROOM_EDGE, MUSHROOM_FRONT = -0.0130, -0.0190, -0.0225
MUSHROOM_R, RIB_R, RIB_COUNT = 0.020, 0.003, 8
FRONT_FACE = (math.pi / 2, 0, 0)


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
class Plate:
    """Rounded rectangle in X/Z extruded from y0 to y1; hollow when wall is set."""
    x0: float
    x1: float
    z0: float
    z1: float
    y0: float
    y1: float
    corner_r: float
    material: str
    wall: float = None
    collide: bool = True
    visible: bool = True
    rho: float = None

    def outline(self, inset=0.0):
        r = self.corner_r - inset
        corners = ((self.x1, self.z1, 1, 1), (self.x0, self.z1, -1, 1),
                   (self.x0, self.z0, -1, -1), (self.x1, self.z0, 1, -1))
        points = []
        for quarter, (x, z, sx, sz) in enumerate(corners):
            cx, cz = x - sx * self.corner_r, z - sz * self.corner_r
            for step in range(9):
                a = (quarter + step / 8) * math.pi / 2
                points.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        return points

    def boxes(self):
        yc, t = (self.y0 + self.y1) / 2, self.y1 - self.y0
        cx, cz = (self.x0 + self.x1) / 2, (self.z0 + self.z1) / 2
        w, h, r = self.x1 - self.x0, self.z1 - self.z0, self.corner_r
        if self.wall is None:
            return [Box((cx, yc, cz), (w - 2 * r, t, h), self.material, rho=self.rho)] + [
                Box((cx + s * (w - r) / 2, yc, cz), (r, t, h - 2 * r), self.material, rho=self.rho) for s in (-1, 1)]
        mid = self.outline(self.wall / 2)
        out = []
        for (ax, az), (bx, bz) in zip(mid, mid[1:] + mid[:1]):
            out.append(Box(((ax + bx) / 2, yc, (az + bz) / 2), (math.hypot(bx - ax, bz - az), t, self.wall),
                           self.material, rpy=(0, -math.atan2(bz - az, bx - ax), 0), rho=self.rho))
        return out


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
    "front": ((0.86, 0.845, 0.80, 1.0), 0.38, 0.0, 1200),
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
}


def span(x0, x1, y0, y1, z0, z1, material, **options):
    return Box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), material, **options)


def build_body():
    shapes = [
        Plate(-HALF_W, HALF_W, 0, HEIGHT, BACK_BOX_Y, 0, CORNER_R, "stone", rho=500),
        Plate(-HALF_W + 0.001, HALF_W - 0.001, 0.001, HEIGHT - 0.001, SEAM_Y, BACK_BOX_Y, CORNER_R, "graphite"),
        Plate(-HALF_W, HALF_W, 0, HEIGHT, LID_Y, SEAM_Y, CORNER_R, "front", rho=500),
        Cylinder((0, (LID_Y + RING_Y) / 2, CENTRE_Z), 0.028, LID_Y - RING_Y, "graphite", rpy=FRONT_FACE, vertices=64),
        Cylinder((0, -0.015, HEIGHT + 0.003), 0.012, 0.006, "graphite", vertices=6),
        Cylinder((0, -0.015, HEIGHT + 0.009), 0.009, 0.006, "graphite"),
    ]
    for sx in (-1, 1):
        for sz in (-1, 1):
            shapes.append(Cylinder((sx * 0.030, LID_Y - 0.0005, CENTRE_Z + sz * 0.030), 0.003, 0.001, "steel",
                                   rpy=FRONT_FACE, collide=False, vertices=24))
    return Link("body", shapes, frames=[Frame("wall_anchor", (0, 0, CENTRE_Z), "wall_mount"),
                                        Frame("cable_entry", (0, -0.015, HEIGHT + 0.012), "tool_attachment")])


def build_plunger():
    stem_end = -STROKE - 0.0005
    shapes = [
        Cylinder((0, (MUSHROOM_BACK + stem_end) / 2, 0), 0.008, stem_end - MUSHROOM_BACK, "steel", rpy=FRONT_FACE),
        Cylinder((0, (stem_end + 0.002) / 2, 0), 0.008, 0.002 - stem_end, "steel", rpy=FRONT_FACE, collide=False),
    ]
    return Link("plunger", shapes, Joint("prismatic", (0, RING_Y, CENTRE_Z), (0, 1, 0), 0, STROKE, STROKE, effort=50))


def build_button():
    edge_t, dome_t = MUSHROOM_BACK - MUSHROOM_EDGE, MUSHROOM_EDGE - MUSHROOM_FRONT
    core_r = MUSHROOM_R - 0.0015
    shapes = [
        Cylinder((0, (MUSHROOM_BACK + MUSHROOM_EDGE) / 2, 0), core_r, edge_t, "accent", rpy=FRONT_FACE, vertices=64),
        Cylinder((0, (MUSHROOM_EDGE + MUSHROOM_FRONT) / 2, 0), core_r, dome_t, "accent", rpy=FRONT_FACE,
                 radius_top=0.014, vertices=64),
        span(-0.001, 0.001, MUSHROOM_FRONT - 0.0004, MUSHROOM_FRONT, 0.003, 0.012, "front", collide=False),
    ]
    for i in range(RIB_COUNT):
        a = 2 * math.pi * i / RIB_COUNT
        r = MUSHROOM_R - RIB_R
        shapes.append(Cylinder((r * math.sin(a), (MUSHROOM_BACK + MUSHROOM_EDGE) / 2 - 0.0005, r * math.cos(a)), RIB_R,
                               edge_t + 0.001, "accent", rpy=FRONT_FACE, vertices=24))
    return Link("button", shapes,
                Joint("revolute", (0, 0, 0), (0, 1, 0), 0, TWIST, TWIST, parent="plunger", effort=2),
                [Frame("button_press", (0, MUSHROOM_FRONT, 0), "control"),
                 Frame("button_twist", (0, (MUSHROOM_BACK + MUSHROOM_EDGE) / 2, 0), "grasp")])


def build_links():
    return [build_body(), build_plunger(), build_button()]


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, metal, _density = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return mat


def plate_mesh(plate):
    rings = [plate.outline()] + ([plate.outline(plate.wall)] if plate.wall else [])
    n = len(rings[0])
    vertices = [(x, y, z) for ring in rings for y in (plate.y0, plate.y1) for x, z in ring]
    faces = []
    for k in range(len(rings)):
        a, b = 2 * k * n, (2 * k + 1) * n
        faces += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
    if plate.wall is None:
        faces += [tuple(range(n)), tuple(range(n, 2 * n))]
    else:
        faces += [(s + i, s + (i + 1) % n, s + 2 * n + (i + 1) % n, s + 2 * n + i) for s in (0, n) for i in range(n)]
    mesh = bpy.data.meshes.new("plate")
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new("plate", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bevel = obj.modifiers.new("bevel", "BEVEL")
    bevel.width = min(0.001, 0.3 * (plate.y1 - plate.y0))
    bevel.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier="bevel")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return obj


def add_shape(sh):
    if isinstance(sh, Plate):
        return plate_mesh(sh)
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


def primitives(shape):
    return shape.boxes() if isinstance(shape, Plate) else [shape]


def inertial(link):
    """Mass, centre of mass and full inertia tensor from the primitives (parallel axis)."""
    parts = []
    for s in (p for shape in link.shapes if shape.visible for p in primitives(shape)):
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
        out += [collision_xml(p) for s in link.shapes if s.collide for p in primitives(s)]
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

    bpy.ops.object.camera_add(location=(0.165, -0.29, 0.195))
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.data.clip_start = 0.01
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0, -0.035, 0.042)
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
