"""Build #199 Eyewash Station.

Typology reference:
https://www.justrite.com/media/mageplaza/product_attachments/attachment_file/8/5/85gew-reva.pdf

Run from the repository root:
    python scripts/build_eyewash_station.py [--no-render]
or: blender -b --python scripts/build_eyewash_station.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/safety-equipment/199-eyewash_station/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "safety-equipment" / "199-eyewash_station"
SLUG = "eyewash_station"

BOWL_CENTRE_Y = -0.245
BOWL_Z0, BOWL_Z1 = 0.180, 0.240
BOWL_R0, BOWL_R1, BOWL_WALL = 0.070, 0.140, 0.002
ARM_Z0, ARM_Z1, ARM_FRONT_Y = 0.095, 0.125, -0.300
DRAIN_Z, SUPPLY_Z = 0.030, 0.150
VALVE_X = 0.164
TAP_ARM_Z, TAP_ARM_X, TAP_ARM_R, TAP_BEND_R = 0.204, 0.050, 0.0065, 0.016
HEAD_TILT, HEAD_H, HEAD_R = 0.2, 0.027, 0.017
HEAD_BASE = (TAP_ARM_X + TAP_BEND_R * math.cos(HEAD_TILT), TAP_ARM_Z + TAP_BEND_R * (1 + math.sin(HEAD_TILT)))
CAP_R, CAP_H, CAP_SKIRT, CAP_HINGE_Y, CAP_HINGE_Z = 0.0195, 0.007, 0.004, 0.0235, 0.0285
WATER_JET_H, WATER_POOL_Z, GRAVITY = 0.085, 0.190, 9.81
PLATE_X = 0.190
ALONG_X = (0, math.pi / 2, 0)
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
class Bowl:
    """Open conical bowl with a flat bottom; collides as a disc and a ring of tilted boxes."""
    centre_xy: tuple
    radius_bottom: float
    radius_top: float
    z0: float
    z1: float
    wall: float
    material: str
    staves: int = 24
    collide: bool = True
    visible: bool = True
    rho: float = None

    def boxes(self):
        cx, cy = self.centre_xy
        rise, run = self.z1 - self.z0, self.radius_top - self.radius_bottom
        tilt, radius = math.atan2(run, rise), (self.radius_top + self.radius_bottom) / 2 - self.wall / 2
        size = (self.wall, 2 * radius * math.tan(math.pi / self.staves), math.hypot(rise, run))
        ring = [Box((cx + radius * math.cos(a), cy + radius * math.sin(a), (self.z0 + self.z1) / 2), size,
                    self.material, rpy=(0, tilt, a), rho=self.rho)
                for a in (2 * math.pi * i / self.staves for i in range(self.staves))]
        return [Cylinder((cx, cy, self.z0 + self.wall / 2), self.radius_bottom, self.wall, self.material,
                         rho=self.rho)] + ring


@dataclass
class Turned:
    """Solid of revolution about local Z from an (r, z) profile; collides as one cylinder."""
    centre: tuple
    profile: tuple
    material: str
    rpy: tuple = (0.0, 0.0, 0.0)
    collide_z: tuple = None
    collide: bool = True
    visible: bool = True
    rho: float = None

    def boxes(self):
        z0, z1 = self.collide_z or (min(z for _, z in self.profile), max(z for _, z in self.profile))
        offset = Euler(self.rpy, "XYZ").to_matrix() @ Vector((0, 0, (z0 + z1) / 2))
        return [Cylinder(tuple(Vector(self.centre) + offset), max(r for r, _ in self.profile), z1 - z0, self.material,
                         rpy=self.rpy, rho=self.rho)]


@dataclass
class Tube:
    """Round tube swept along a path that never runs parallel to Y; collides as short cylinders."""
    path: tuple
    radii: tuple
    material: str
    collide: bool = True
    visible: bool = True
    rho: float = None

    def boxes(self):
        out = []
        for a, b, radius in zip(self.path, self.path[1:], self.radii):
            along = Vector(b) - Vector(a)
            pitch = math.atan2(math.hypot(along.x, along.y), along.z)
            out.append(Cylinder(tuple((Vector(a) + Vector(b)) / 2), radius, along.length, self.material,
                                rpy=(0, pitch, math.atan2(along.y, along.x)), rho=self.rho))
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
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
    "water": ((0.90, 0.95, 0.96, 1.0), 0.03, 0.0, 1000),
}


def span(x0, x1, y0, y1, z0, z1, material, **options):
    return Box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), material, **options)


def on_head(sign, x, y, z):
    base = Vector((sign * HEAD_BASE[0], BOWL_CENTRE_Y, HEAD_BASE[1]))
    return tuple(base + Euler((0, -sign * HEAD_TILT, 0)).to_matrix() @ Vector((x, y, z)))


def spray_holes():
    return [(0.0, 0.0)] + [(0.008 * math.cos(math.pi * i / 3), 0.008 * math.sin(math.pi * i / 3)) for i in range(6)]


def build_tap(sign):
    tilt = (0, -sign * HEAD_TILT, 0)
    y = BOWL_CENTRE_Y
    path = [(sign * 0.008, y, TAP_ARM_Z)]
    for i in range(11):
        a = -math.pi / 2 + (math.pi / 2 + HEAD_TILT) * i / 10
        path.append((sign * (TAP_ARM_X + TAP_BEND_R * math.cos(a)), y, TAP_ARM_Z + TAP_BEND_R * (1 + math.sin(a))))
    head = ((0.008, 0.006), (0.008, 0.009), (0.0125, 0.013), (0.0155, 0.016), (0.0155, 0.018), (HEAD_R, 0.019),
            (HEAD_R, 0.026), (0.0162, HEAD_H), (0.0145, HEAD_H), (0.0140, 0.0255), (0.0005, 0.0255))
    shapes = [
        Tube(tuple(path), (TAP_ARM_R,) * len(path), "steel", rho=4000),
        Cylinder((sign * 0.020, y, TAP_ARM_Z), 0.0095, 0.006, "graphite", rpy=ALONG_X, vertices=6, rho=2500),
        Cylinder(on_head(sign, 0, 0, 0.003), 0.011, 0.007, "graphite", rpy=tilt, vertices=6, rho=2500),
        Turned(on_head(sign, 0, 0, 0), head, "steel", rpy=tilt, rho=5000),
        Box(on_head(sign, 0, 0.0195, 0.022), (0.008, 0.007, 0.008), "steel", rpy=tilt),
    ]
    for hx, hy in spray_holes():
        shapes.append(Cylinder(on_head(sign, hx, hy, 0.0256), 0.0021, 0.0006, "graphite", rpy=tilt, collide=False,
                               vertices=16))
    return shapes


def build_body():
    y = BOWL_CENTRE_Y
    shapes = [
        span(-0.080, 0.080, -0.006, 0, 0.060, 0.170, "graphite"),
        span(-0.045, 0.045, ARM_FRONT_Y, -0.006, ARM_Z0, ARM_Z1, "graphite", rho=2500),
        Cylinder((0, y, (ARM_Z1 + BOWL_Z0) / 2), 0.025, BOWL_Z0 - ARM_Z1, "steel", rho=2500),
        Bowl((0, y), BOWL_R0, BOWL_R1, BOWL_Z0, BOWL_Z1, BOWL_WALL, "steel"),
        Cylinder((0, y, 0.0675), 0.020, 0.055, "stone", rho=500),
        Cylinder((0, y, 0.020), 0.030, 0.040, "stone", rho=500),
        Cylinder((0, y / 2 + 0.014, DRAIN_Z), 0.016, -y - 0.028, "stone", rpy=FRONT_FACE, rho=500),
        Cylinder((0, y, 0.185), 0.016, 0.006, "graphite", vertices=6, rho=2500),
        Turned((0, y, 0.188), ((0.010, 0), (0.010, 0.007), (0.012, 0.009), (0.012, 0.023), (0.010, 0.027),
                               (0.005, 0.029), (0.0005, 0.0295)), "steel", rho=5000),
        Cylinder(((0.025 + VALVE_X - 0.014) / 2, y, SUPPLY_Z), 0.009, VALVE_X - 0.039, "steel", rpy=ALONG_X, rho=3500),
        Cylinder((VALVE_X, y, SUPPLY_Z), 0.018, 0.028, "steel", rpy=ALONG_X, rho=5000),
        Cylinder((VALVE_X, (y + 0.018) / 2, SUPPLY_Z), 0.011, -y - 0.018, "steel", rpy=FRONT_FACE, rho=3500),
    ]
    for s in (-1, 1):
        shapes += build_tap(s)
    return Link("body", shapes, frames=[
        Frame("wall_anchor", (0, 0, 0.115), "wall_mount"),
        Frame("water_inlet", (VALVE_X, 0, SUPPLY_Z), "tool_attachment"),
        Frame("drain_outlet", (0, 0, DRAIN_Z), "tool_attachment"),
        Frame("bowl_volume", (0, y, (BOWL_Z0 + BOWL_Z1) / 2), "container_volume")])


def build_push_plate():
    shapes = [
        Cylinder((0, 0, 0), 0.014, 0.020, "accent", rpy=ALONG_X),
        span(-0.008, 0.008, -0.003, 0.003, 0.010, 0.050, "accent"),
        span(-0.040, 0.060, -0.0025, 0.0025, 0.045, 0.150, "accent"),
    ]
    return Link("push_plate", shapes,
                Joint("revolute", (PLATE_X, BOWL_CENTRE_Y, SUPPLY_Z), (-1, 0, 0), 0, 0.9, 0.8, effort=30),
                [Frame("push_plate_contact", (0.010, -0.0025, 0.100), "control")])


def build_nozzle_cover(side, sign):
    y = -CAP_HINGE_Y
    dome = ((0.0005, 0), (CAP_R - 0.0015, 0), (CAP_R - 0.0015, -CAP_SKIRT), (CAP_R, -CAP_SKIRT), (CAP_R, 0.0015),
            (CAP_R - 0.001, 0.003), (0.0155, 0.005), (0.0085, 0.0065), (0.0005, CAP_H))
    shapes = [
        Turned((0, y, 0), dome, "stone", collide_z=(0, CAP_H)),
        Cylinder((0, 0, 0), 0.0022, 0.012, "graphite", rpy=ALONG_X, collide=False, vertices=20),
        span(-0.005, 0.005, -0.006, 0.001, -0.0015, 0.0015, "stone", collide=False),
        span(-0.006, 0.006, y - CAP_R - 0.009, y - CAP_R + 0.001, -0.001, 0.002, "accent"),
    ]
    return Link(f"{side}_nozzle_cover", shapes,
                Joint("revolute", on_head(sign, 0, CAP_HINGE_Y, CAP_HINGE_Z), (-1, 0, 0), 0, 2.0, 1.9,
                      rpy=(0, -sign * HEAD_TILT, 0), effort=1),
                [Frame(f"{side}_cover_grip", (0, y - CAP_R - 0.005, 0.0005), "grasp")])


def build_water_jet(sign):
    """Ballistic strands from one spray head, relative to the head's outlet."""
    outlet = Vector(on_head(sign, 0, 0, 0.022))
    rise_speed = math.sqrt(2 * GRAVITY * WATER_JET_H)
    strands = []
    for hx, hy in spray_holes():
        start = Vector(on_head(sign, hx, hy, 0.022)) - outlet
        vx = -sign * rise_speed * math.tan(HEAD_TILT) + 3.0 * hx
        vy = 3.0 * hy
        vz = rise_speed * (1.0 - 6.0 * math.hypot(hx, hy))
        height = outlet.z + start.z - WATER_POOL_Z
        flight = (vz + math.sqrt(vz * vz + 2 * GRAVITY * height)) / GRAVITY
        path, radii = [], []
        for i in range(33):
            time = flight * i / 32
            path.append(tuple(start + Vector((vx * time, vy * time, vz * time - GRAVITY * time * time / 2))))
            radii.append(0.0021 + 0.0004 * math.sin(7 * math.pi * i / 32 + 40 * hx + 90 * hy))
        strands.append(Tube(tuple(path), tuple(radii), "water"))
    return tuple(outlet), strands


def build_water():
    """Water shown only on the Blender timeline; it is not part of the URDF."""
    slope = (BOWL_R1 - BOWL_R0) / (BOWL_Z1 - BOWL_Z0)
    floor = BOWL_Z0 + BOWL_WALL + 0.0005
    radii = [BOWL_R0 + slope * (z - BOWL_Z0) - 2 * BOWL_WALL for z in (floor, WATER_POOL_Z)]
    depth = WATER_POOL_Z - floor
    pool = Cylinder((0, 0, depth / 2), radii[0], depth, "water", radius_top=radii[1], vertices=72)
    return {"left_jet": build_water_jet(-1), "right_jet": build_water_jet(1),
            "pool": ((0, BOWL_CENTRE_Y, floor), [pool])}


def build_links():
    return [build_body(), build_push_plate(), build_nozzle_cover("left", -1), build_nozzle_cover("right", 1)]


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, metal, _density = PALETTE[name]
    bsdf.inputs["Base Color"].default_value = colour
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if name == "water":
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["IOR"].default_value = 1.33
    return mat


def bowl_mesh(bowl):
    n, t = 72, bowl.wall
    cx, cy = bowl.centre_xy
    profile = [(bowl.radius_bottom, bowl.z0), (bowl.radius_top, bowl.z1), (bowl.radius_top + 0.003, bowl.z1 + 0.001),
               (bowl.radius_top + 0.003, bowl.z1 + 0.004), (bowl.radius_top - 0.003, bowl.z1 + 0.004),
               (bowl.radius_top - 1.5 * t, bowl.z1), (bowl.radius_bottom - 0.5 * t, bowl.z0 + t)]
    vertices = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z)
                for r, z in profile for i in range(n)]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
             for k in range(len(profile) - 1) for i in range(n)]
    last = (len(profile) - 1) * n
    faces += [tuple(reversed(range(n))), tuple(range(last, last + n))]
    mesh = bpy.data.meshes.new("bowl")
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new("bowl", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return obj


def ring_mesh(name, rings):
    n = len(rings[0])
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
             for k in range(len(rings) - 1) for i in range(n)]
    last = (len(rings) - 1) * n
    faces += [tuple(reversed(range(n))), tuple(range(last, last + n))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for ring in rings for v in ring], [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    return obj


def turned_mesh(turned, sides=40):
    turn = Euler(turned.rpy, "XYZ").to_matrix()
    angles = [2 * math.pi * i / sides for i in range(sides)]
    return ring_mesh("turned", [[Vector(turned.centre) + turn @ Vector((r * math.cos(a), r * math.sin(a), z))
                                 for a in angles] for r, z in turned.profile])


def tube_mesh(tube, sides=14):
    points = [Vector(p) for p in tube.path]
    rings = []
    for k, (point, radius) in enumerate(zip(points, tube.radii)):
        along = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        side = along.cross(Vector((0, 1, 0))).normalized()
        other = along.cross(side)
        rings.append([point + radius * (math.cos(a) * side + math.sin(a) * other)
                      for a in (2 * math.pi * i / sides for i in range(sides))])
    return ring_mesh("tube", rings)


def add_shape(sh):
    if isinstance(sh, Bowl):
        return bowl_mesh(sh)
    if isinstance(sh, Turned):
        return turned_mesh(sh)
    if isinstance(sh, Tube):
        return tube_mesh(sh)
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


def animate_water():
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    for name, (origin, shapes) in build_water().items():
        pieces = [add_shape(s) for s in shapes]
        bpy.ops.object.select_all(action="DESELECT")
        for piece in pieces:
            piece.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        if len(pieces) > 1:
            bpy.ops.object.join()
        water = bpy.context.active_object
        water.name = f"{SLUG}_water_{name}"
        water.data.materials.append(material("water"))
        water.location = origin
        for frame, scale in ((1, 0.001), (60, 1.0), (120, 0.001)):
            water.scale = (scale,) * 3
            water.keyframe_insert("scale", frame=frame)


def primitives(shape):
    return shape.boxes() if isinstance(shape, (Bowl, Turned, Tube)) else [shape]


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

    bpy.ops.object.camera_add(location=(0.54, -0.96, 0.72))
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.data.clip_start = 0.01
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.05, -0.2, 0.14)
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
    animate_water()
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
