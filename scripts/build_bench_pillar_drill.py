"""Build #191 Bench Pillar Drill.

Typology reference:
https://www.jh-profishop.de/p/opti-drill-tischbohrmaschine-b-24-h-646888-300779/

Run from the repository root:
    python scripts/build_bench_pillar_drill.py [--no-render]
or: blender -b --python scripts/build_bench_pillar_drill.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/tools-workshop/191-bench_pillar_drill/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "tools-workshop" / "191-bench_pillar_drill"
SLUG = "bench_pillar_drill"

THROAT = 0.165
QUILL_STROKE = 0.085
COLUMN_R = 0.040
SLOT_W = 0.014

BASE_W, BASE_D = 0.300, 0.480
BASE_TOP = 0.060
COLUMN_Y = 0.140
SPINDLE_Y = COLUMN_Y - THROAT
COLUMN_TOP = 0.800

HEAD_Z0, HEAD_Z1 = 0.660, 0.860
HEAD_HALF_W = 0.085
HEAD_Y0, HEAD_Y1 = -0.105, 0.188
BORE_HALF = 0.035

TRAY_HALF_W = 0.120
TRAY_Y0, TRAY_Y1 = -0.130, 0.345
TRAY_Z0, TRAY_Z1 = HEAD_Z1, 0.915
TRAY_WALL = 0.003
TRAY_CORNER_R = 0.050
COVER_H = 0.135

MOTOR_Y, MOTOR_R = 0.268, 0.066
MOTOR_Z0, MOTOR_Z1 = 0.610, 0.857

TABLE_W, TABLE_D, TABLE_T = 0.320, 0.280, 0.035
TABLE_BACK_GAP = 0.065
TABLE_TOP_LOW = 0.200
TABLE_LIFT = 0.300
COLLAR_R, COLLAR_H = 0.062, 0.110
COLLAR_Z = TABLE_TOP_LOW - COLLAR_H / 2
SLOT_X = 0.080
SLOT_LIP, SLOT_CHANNEL_H, SLOT_CHANNEL_W = 0.012, 0.011, 0.024
TABLE_HOLE = 0.030

QUILL_R = 0.030
QUILL_NOSE = 0.025
QUILL_INSIDE = 0.110
CHUCK_R, CHUCK_H = 0.026, 0.075

FEED_Z = 0.740
FEED_ROD_LEN, FEED_ROD_TILT = 0.165, 0.30
FEED_TRAVEL = 3.14
GUARD_PIVOT = (-0.075, -0.030, 0.655)
GUARD_BOTTOM = -0.130

FRONT_FACE = (math.pi / 2, 0, 0)
ALONG_X = (0, math.pi / 2, 0)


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
    """Rounded rectangle in X/Y extruded from z0 to z1; hollow when wall is set."""
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float
    corner_r: float
    material: str
    wall: float = None
    collide: bool = True
    visible: bool = True
    rho: float = None

    def outline(self, inset=0.0):
        r = self.corner_r - inset
        corners = ((self.x1, self.y1, 1, 1), (self.x0, self.y1, -1, 1),
                   (self.x0, self.y0, -1, -1), (self.x1, self.y0, 1, -1))
        points = []
        for quarter, (x, y, sx, sy) in enumerate(corners):
            cx, cy = x - sx * self.corner_r, y - sy * self.corner_r
            for step in range(9):
                a = (quarter + step / 8) * math.pi / 2
                points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return points

    def boxes(self):
        zc, h = (self.z0 + self.z1) / 2, self.z1 - self.z0
        cx, cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        w, d, r = self.x1 - self.x0, self.y1 - self.y0, self.corner_r
        if self.wall is None:
            side_w = r
            return [Box((cx, cy, zc), (w - 2 * r, d, h), self.material, rho=self.rho)] + [
                Box((cx + s * (w - side_w) / 2, cy, zc), (side_w, d - 2 * r, h), self.material, rho=self.rho)
                for s in (-1, 1)]
        mid = self.outline(self.wall / 2)
        out = []
        for (ax, ay), (bx, by) in zip(mid, mid[1:] + mid[:1]):
            length = math.hypot(bx - ax, by - ay)
            out.append(Box(((ax + bx) / 2, (ay + by) / 2, zc), (length, self.wall, h), self.material,
                           rpy=(0, 0, math.atan2(by - ay, bx - ax)), rho=self.rho))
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


@dataclass
class Link:
    part: str
    shapes: list
    joint: Joint = None
    frames: list = field(default_factory=list)


PALETTE = {
    "graphite": ((0.035, 0.038, 0.038, 1.0), 0.42, 0.0, 7200),
    "steel": ((0.62, 0.63, 0.62, 1.0), 0.33, 1.0, 7850),
    "alu": ((0.462, 0.474, 0.462, 1.0), 0.42, 1.0, 2700),
    "front": ((0.86, 0.845, 0.80, 1.0), 0.38, 0.0, 7850),
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),
    "rubber": ((0.019, 0.022, 0.021, 1.0), 0.85, 0.0, 1200),
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
    "glass": ((0.92, 0.96, 0.94, 1.0), 0.02, 0.0, 1200),
}
RHO_RIBBED_BASE = 2600
RHO_RIBBED_TABLE = 4500
RHO_COLUMN_TUBE = 2800
RHO_HOLLOW_HEAD = 1200
RHO_MOTOR = 3000
RHO_HOLLOW_COLLAR = 3000


def build_base_and_column():
    shapes = [
        Plate(-BASE_W / 2, BASE_W / 2, -BASE_D / 2, BASE_D / 2, 0, BASE_TOP - 0.012, 0.030, "graphite",
              rho=RHO_RIBBED_BASE),
        Plate(-BASE_W / 2 + 0.012, BASE_W / 2 - 0.012, -BASE_D / 2 + 0.012, BASE_D / 2 - 0.012,
              BASE_TOP - 0.012, BASE_TOP, 0.022, "steel", rho=RHO_RIBBED_BASE),
        Cylinder((0, COLUMN_Y, (BASE_TOP + COLUMN_TOP) / 2), COLUMN_R, COLUMN_TOP - BASE_TOP, "steel",
                 vertices=48, rho=RHO_COLUMN_TUBE),
        Cylinder((0, COLUMN_Y, BASE_TOP + 0.011), 0.065, 0.022, "graphite", vertices=48),
    ]
    for x in (-SLOT_X, SLOT_X):
        shapes.append(Box((x, -0.110, BASE_TOP), (SLOT_W, 0.200, 0.0006), "rubber", collide=False))
    return shapes


def build_head_housing():
    rear_depth = HEAD_Y1 - (SPINDLE_Y + BORE_HALF)
    front_depth = SPINDLE_Y - BORE_HALF - HEAD_Y0
    zc, h = (HEAD_Z0 + HEAD_Z1) / 2, HEAD_Z1 - HEAD_Z0
    cheek_w = HEAD_HALF_W - BORE_HALF
    shapes = [
        Plate(-HEAD_HALF_W, HEAD_HALF_W, HEAD_Y0, HEAD_Y1, HEAD_Z0, HEAD_Z1, 0.020, "front",
              collide=False, rho=RHO_HOLLOW_HEAD),
        Box((0, HEAD_Y1 - rear_depth / 2, zc), (2 * HEAD_HALF_W, rear_depth, h), "front", visible=False),
        Box((0, HEAD_Y0 + front_depth / 2, zc), (2 * BORE_HALF, front_depth, h), "front", visible=False),
    ]
    for s in (-1, 1):
        shapes.append(Box((s * (BORE_HALF + cheek_w / 2), (HEAD_Y0 + SPINDLE_Y + BORE_HALF) / 2, zc),
                          (cheek_w, SPINDLE_Y + BORE_HALF - HEAD_Y0, h), "front", visible=False))
    shapes.append(Cylinder((HEAD_HALF_W + 0.004, SPINDLE_Y, FEED_Z), 0.036, 0.008, "graphite", rpy=ALONG_X))
    shapes.append(Box((0.022, HEAD_Y0 - 0.002, 0.775), (0.084, 0.004, 0.130), "graphite"))
    for z in (0.672, 0.828):
        shapes.append(Box((-0.045, HEAD_Y0 - 0.011, z), (0.016, 0.022, 0.008), "graphite"))
    shapes.append(Cylinder((-0.045, HEAD_Y0 - 0.014, 0.750), 0.004, 0.150, "steel", vertices=16))
    shapes.append(Cylinder((GUARD_PIVOT[0], GUARD_PIVOT[1], HEAD_Z0 + 0.0005), 0.009, 0.003, "graphite"))
    return shapes


def stepped_pulley(y, radii):
    return [Cylinder((0, y, 0.885 + 0.024 * i), r, 0.024, "alu", vertices=48, rho=1500)
            for i, r in enumerate(radii)]


def build_drive():
    shapes = [
        Plate(-TRAY_HALF_W, TRAY_HALF_W, TRAY_Y0, TRAY_Y1, TRAY_Z0, TRAY_Z0 + TRAY_WALL, TRAY_CORNER_R,
              "graphite"),
        Plate(-TRAY_HALF_W, TRAY_HALF_W, TRAY_Y0, TRAY_Y1, TRAY_Z0 + TRAY_WALL, TRAY_Z1, TRAY_CORNER_R,
              "graphite", wall=TRAY_WALL),
        Cylinder((0, MOTOR_Y, (MOTOR_Z0 + MOTOR_Z1) / 2), MOTOR_R, MOTOR_Z1 - MOTOR_Z0, "stone",
                 vertices=48, rho=RHO_MOTOR),
        Cylinder((0, MOTOR_Y, MOTOR_Z0 + 0.016), MOTOR_R + 0.005, 0.032, "graphite", vertices=48),
        Box((MOTOR_R + 0.012, MOTOR_Y, 0.760), (0.036, 0.080, 0.070), "graphite", rho=1500),
    ]
    for i in range(24):
        a = 2 * math.pi * i / 24
        shapes.append(Box((MOTOR_R * math.cos(a), MOTOR_Y + MOTOR_R * math.sin(a), 0.745),
                          (0.008, 0.003, 0.190), "stone", rpy=(0, 0, a), collide=False))
    shapes += stepped_pulley(SPINDLE_Y, (0.034, 0.048, 0.062))
    shapes += stepped_pulley(MOTOR_Y, (0.062, 0.048, 0.034))
    for x in (-0.048, 0.048):
        shapes.append(Box((x, (SPINDLE_Y + MOTOR_Y) / 2, 0.909), (0.008, MOTOR_Y - SPINDLE_Y, 0.012), "rubber"))
    return shapes


def build_body():
    frames = [
        Frame("base_surface", (0, -0.110, BASE_TOP), "place_surface"),
        Frame("rear_anchor", (0, BASE_D / 2, BASE_TOP / 2), "wall_mount"),
    ]
    return Link("body", build_base_and_column() + build_head_housing() + build_drive(), None, frames)


def build_table_rack():
    shapes = [
        Box((0.049, 0, 0.275), (0.012, 0.018, 0.540), "steel"),
        Cylinder((0, 0, 0.555), 0.056, 0.012, "graphite", vertices=48, collide=False, rho=3500),
    ]
    return Link("table_rack", shapes,
                Joint("continuous", (0, COLUMN_Y, BASE_TOP + 0.030), (0, 0, 1), None, None, 0.45))


def table_plate_shapes(y_front, y_back, z_top):
    hole_y = -THROAT
    half_hole = TABLE_HOLE / 2
    shapes = []

    def strip(x0, x1, y0, y1, z1, height):
        shapes.append(Box(((x0 + x1) / 2, (y0 + y1) / 2, z1 - height / 2), (x1 - x0, y1 - y0, height),
                          "steel", bevel=0.0, rho=RHO_RIBBED_TABLE))

    def layer(z1, height, slot_w):
        s = slot_w / 2
        for side in (-1, 1):
            inner, outer = SLOT_X + s, TABLE_W / 2
            strip(min(side * inner, side * outer), max(side * inner, side * outer), y_front, y_back, z1, height)
        half = SLOT_X - s
        strip(-half, half, y_front, hole_y - half_hole, z1, height)
        strip(-half, half, hole_y + half_hole, y_back, z1, height)
        strip(-half, -half_hole, hole_y - half_hole, hole_y + half_hole, z1, height)
        strip(half_hole, half, hole_y - half_hole, hole_y + half_hole, z1, height)

    layer(z_top, SLOT_LIP, SLOT_W)
    layer(z_top - SLOT_LIP, SLOT_CHANNEL_H, SLOT_CHANNEL_W)
    layer(z_top - SLOT_LIP - SLOT_CHANNEL_H, TABLE_T - SLOT_LIP - SLOT_CHANNEL_H, 0.0)
    return shapes


def build_table():
    y_back = -TABLE_BACK_GAP
    y_front = y_back - TABLE_D
    z_top = COLLAR_H / 2
    plate_bottom = z_top - TABLE_T
    shapes = table_plate_shapes(y_front, y_back, z_top)
    shapes.append(Cylinder((0, 0, 0), COLLAR_R, COLLAR_H, "graphite", vertices=48, collide=False,
                           rho=RHO_HOLLOW_COLLAR))
    wall = COLLAR_R - 0.042
    for s in (-1, 1):
        shapes.append(Box((0, s * (0.042 + wall / 2), 0), (0.084, wall, COLLAR_H), "graphite", visible=False))
    shapes.append(Box((-0.042 - wall / 2, 0, 0), (wall, 0.084, COLLAR_H), "graphite", visible=False))
    shapes.append(Box((0.071, 0, 0), (0.028, 0.050, 0.060), "graphite"))
    for s in (-1, 1):
        shapes.append(Box((s * 0.032, -0.155, plate_bottom - 0.022), (0.016, 0.220, 0.044), "graphite"))
    shapes.append(Box((-0.066, 0, 0), (0.016, 0.030, 0.030), "graphite"))
    return Link("table", shapes,
                Joint("prismatic", (0, 0, COLLAR_Z - BASE_TOP - 0.030), (0, 0, 1), 0.0, TABLE_LIFT, 0.220,
                      parent="table_rack"),
                [Frame("table_surface", (0, (y_front + y_back) / 2, z_top), "place_surface"),
                 Frame("table_vice_position", (0, -THROAT, z_top), "tool_attachment")])


def build_table_crank():
    arm = 0.055
    shapes = [
        Cylinder((0.008, 0, 0), 0.011, 0.016, "steel", rpy=ALONG_X),
        Box((0.012, 0, -arm / 2), (0.008, 0.014, arm + 0.010), "accent"),
        Cylinder((0.038, 0, -arm), 0.011, 0.044, "accent", rpy=ALONG_X),
    ]
    return Link("table_crank", shapes,
                Joint("continuous", (0.085, 0, 0), (1, 0, 0), None, None, 1.57, parent="table"),
                [Frame("table_crank_grip", (0.038, 0, -arm), "grasp")])


def build_table_clamp():
    shapes = [
        Cylinder((-0.007, 0, 0), 0.010, 0.014, "accent", rpy=ALONG_X),
        Cylinder((-0.009, 0, -0.030), 0.005, 0.060, "accent", vertices=16),
        Cylinder((-0.009, 0, -0.060), 0.008, 0.018, "accent"),
    ]
    return Link("table_clamp_lever", shapes,
                Joint("revolute", (-0.074, 0, 0), (1, 0, 0), 0.0, 1.20, 1.0, parent="table"),
                [Frame("table_clamp_grip", (-0.009, 0, -0.060), "grasp", ALONG_X)])


def build_quill():
    length = QUILL_NOSE + QUILL_INSIDE
    shapes = [Cylinder((0, 0, (QUILL_INSIDE - QUILL_NOSE) / 2), QUILL_R, length, "steel", vertices=48)]
    return Link("quill", shapes,
                Joint("prismatic", (0, SPINDLE_Y, HEAD_Z0), (0, 0, -1), 0.0, QUILL_STROKE, QUILL_STROKE))


def build_spindle():
    shapes = [
        Cylinder((0, 0, -0.006), 0.014, 0.012, "steel"),
        Cylinder((0, 0, -0.012 - 0.0225), CHUCK_R, 0.045, "graphite", vertices=48),
        Cylinder((0, 0, -0.057 - 0.009), 0.014, CHUCK_H - 0.057, "steel", radius_top=CHUCK_R - 0.002, vertices=48),
    ]
    for i in range(3):
        a = 2 * math.pi * i / 3
        shapes.append(Cylinder((CHUCK_R * math.cos(a), CHUCK_R * math.sin(a), -0.046), 0.004, 0.003, "steel",
                               rpy=(0, math.pi / 2, a), collide=False, vertices=12))
    return Link("spindle", shapes,
                Joint("continuous", (0, 0, -QUILL_NOSE), (0, 0, 1), None, None, 0.90, parent="quill"),
                [Frame("chuck_tip", (0, 0, -CHUCK_H), "tool_attachment", (math.pi, 0, 0))])


def build_feed_handle():
    shapes = [Cylinder((0.030, 0, 0), 0.024, 0.060, "steel", rpy=ALONG_X)]
    grip = None
    for i in range(3):
        a = math.radians(200 + 120 * i)
        d = (math.sin(FEED_ROD_TILT), math.cos(FEED_ROD_TILT) * math.cos(a), math.cos(FEED_ROD_TILT) * math.sin(a))
        rpy = tuple(Vector((0, 0, 1)).rotation_difference(Vector(d)).to_euler("XYZ"))
        start = (0.045, 0, 0)

        def along(t):
            return tuple(start[k] + d[k] * t for k in range(3))

        shapes.append(Cylinder(along(FEED_ROD_LEN / 2), 0.006, FEED_ROD_LEN, "accent", rpy=rpy, vertices=16, rho=7850))
        shapes.append(Cylinder(along(FEED_ROD_LEN), 0.014, 0.044, "accent", rpy=rpy, radius_top=0.017))
        if i == 0:
            grip = Frame("feed_handle_grip", along(FEED_ROD_LEN), "grasp")
    return Link("feed_handle", shapes,
                Joint("revolute", (HEAD_HALF_W + 0.008, SPINDLE_Y, FEED_Z), (1, 0, 0), 0.0, FEED_TRAVEL, FEED_TRAVEL),
                [grip])


def build_depth_stop():
    return Link("depth_stop", [Cylinder((0, 0, 0), 0.012, 0.016, "accent")],
                Joint("prismatic", (-0.045, HEAD_Y0 - 0.014, 0.688), (0, 0, 1), 0.0, QUILL_STROKE, 0.060),
                [Frame("depth_stop_grip", (0, 0, 0), "grasp")])


def build_chuck_guard():
    zc, h = (GUARD_BOTTOM - 0.020) / 2, -0.020 - GUARD_BOTTOM
    front_y, right_x, pane = -0.070, 0.133, 0.003
    shapes = [
        Cylinder((0, 0, -0.030), 0.007, 0.060, "graphite"),
        Box((0, front_y / 2, -0.030), (0.010, -front_y, 0.012), "graphite"),
        Box((right_x / 2, front_y, zc), (right_x + 0.010, pane, h), "glass"),
        Box((right_x + 0.0035, front_y / 2 + 0.010, zc), (pane, -front_y + 0.020, h), "glass"),
        Cylinder((right_x / 2, front_y - 0.010, GUARD_BOTTOM + 0.022), 0.009, 0.017, "accent", rpy=FRONT_FACE),
    ]
    return Link("chuck_guard", shapes,
                Joint("revolute", GUARD_PIVOT, (0, 0, -1), 0.0, 1.92, 1.40),
                [Frame("chuck_guard_grip", (right_x / 2, front_y - 0.010, GUARD_BOTTOM + 0.022), "grasp")])


def build_belt_cover():
    width, depth = 2 * TRAY_HALF_W, TRAY_Y1 - TRAY_Y0
    grip_y = -depth / 2 + 0.110
    shapes = [
        Plate(0, width, -depth / 2, depth / 2, 0, COVER_H - TRAY_WALL, TRAY_CORNER_R, "front", wall=TRAY_WALL, rho=2700),
        Plate(0, width, -depth / 2, depth / 2, COVER_H - TRAY_WALL, COVER_H, TRAY_CORNER_R, "front", rho=2700),
        Box((width + 0.010, grip_y, 0.045), (0.020, 0.090, 0.012), "accent"),
    ]
    return Link("belt_cover", shapes,
                Joint("revolute", (-TRAY_HALF_W, (TRAY_Y0 + TRAY_Y1) / 2, TRAY_Z1), (0, -1, 0), 0.0, 1.57, 1.20),
                [Frame("belt_cover_grip", (width + 0.010, grip_y, 0.045), "grasp", (0, 0, math.pi / 2))])


def build_belt_tension_lever():
    shapes = [
        Cylinder((-0.007, 0, 0), 0.012, 0.014, "accent", rpy=ALONG_X),
        Cylinder((-0.009, 0, -0.040), 0.005, 0.080, "accent", vertices=16),
        Cylinder((-0.009, 0, -0.080), 0.009, 0.024, "accent"),
    ]
    return Link("belt_tension_lever", shapes,
                Joint("revolute", (-HEAD_HALF_W, 0.100, 0.810), (1, 0, 0), 0.0, 0.70, 0.60),
                [Frame("belt_tension_lever_grip", (-0.009, 0, -0.080), "grasp", ALONG_X)])


def build_push_button(part, x, z, radius, height, stroke):
    shapes = [Cylinder((0, -height / 2, 0), radius, height, "accent", rpy=FRONT_FACE)]
    if part == "emergency_stop_button":
        shapes = [Cylinder((0, -0.007, 0), 0.010, 0.014, "graphite", rpy=FRONT_FACE),
                  Cylinder((0, -0.020, 0), radius, 0.012, "accent", rpy=FRONT_FACE, radius_top=radius - 0.005)]
    return Link(part, shapes,
                Joint("prismatic", (x, HEAD_Y0 - 0.004, z), (0, 1, 0), 0.0, stroke, stroke),
                [Frame(f"{part}_contact", (0, -height, 0), "control", FRONT_FACE)])


def build_buttons():
    return [
        build_push_button("start_button", 0.004, 0.815, 0.010, 0.007, 0.003),
        build_push_button("stop_button", 0.040, 0.815, 0.010, 0.007, 0.003),
        build_push_button("emergency_stop_button", 0.022, 0.755, 0.020, 0.026, 0.006),
    ]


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


def plate_mesh(plate):
    outer = plate.outline()
    n = len(outer)
    vertices = [(x, y, z) for z in (plate.z0, plate.z1) for x, y in outer]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if plate.wall is None:
        faces += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    else:
        vertices += [(x, y, z) for z in (plate.z0, plate.z1) for x, y in plate.outline(plate.wall)]
        for i in range(n):
            j = (i + 1) % n
            faces += [(2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i),
                      (j, i, 2 * n + i, 2 * n + j)]
    mesh = bpy.data.meshes.new("plate")
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new("plate", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if plate.wall is None:
        bevel = obj.modifiers.new("bevel", "BEVEL")
        bevel.width = min(0.001, 0.3 * (plate.z1 - plate.z0))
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
        effort, velocity = (200, 0.1) if j.type == "prismatic" else (50, 1.0)
        out += [f'  <joint name="{name}_joint" type="{j.type}">',
                f'    <parent link="{SLUG}_{j.parent}"/><child link="{name}"/>',
                f'    <origin xyz="{f3(j.origin)}" rpy="0 0 0"/><axis xyz="{f3(j.axis)}"/>']
        if j.type != "continuous":
            out.append(f'    <limit lower="{j.lower:g}" upper="{j.upper:g}" effort="{effort}" velocity="{velocity}"/>')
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

    bpy.ops.object.camera_add(location=(1.45, -2.05, 1.30))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (-0.02, 0.02, 0.60)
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
    links = [build_body(), build_table_rack(), build_table(), build_table_crank(), build_table_clamp(),
             build_quill(), build_spindle(), build_feed_handle(), build_depth_stop(), build_chuck_guard(),
             build_belt_cover(), build_belt_tension_lever()] + build_buttons()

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
        print(f"  {SLUG}_{l.part}_joint  {l.joint.type}  0..{l.joint.upper}  inspect {l.joint.inspect:g}")
    print(f"  total mass: {sum(inertial(l)[0] for l in links):.1f} kg")
    for l in links:
        print(f"  mass {SLUG}_{l.part}: {inertial(l)[0]:.2f} kg")


if __name__ == "__main__":
    main()
