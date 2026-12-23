"""Build #193 Counterbalance Forklift, 2.5 t.

Typology reference:
https://www.linde-mh.com/media/Datasheets/EN_ds_e25_e35_ex_1252_25_en_c_0323_view.pdf

Run from the repository root:
    python scripts/build_counterbalance_forklift.py [--no-render]
or: blender -b --python scripts/build_counterbalance_forklift.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/material-handling/193-counterbalance_forklift/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "material-handling" / "193-counterbalance_forklift"
SLUG = "counterbalance_forklift"

LENGTH = 3.350
Y_REAR = LENGTH / 2
FORK_L, FORK_W, FORK_T = 1.150, 0.100, 0.045
FORK_X = 0.186
FORK_BOTTOM = 0.035
FORK_TOP = FORK_BOTTOM + FORK_T
FORK_TIP_L, FORK_TIP_T = 0.250, 0.028
FORK_FACE_Y = -LENGTH / 2 + FORK_L
FORK_SPREAD = 0.250
PALLET_LENGTH = 1.200
PALLET_DECK_UNDERSIDE = 0.100

FRONT_AXLE_Y = FORK_FACE_Y + 0.420
WHEELBASE = 1.550
REAR_AXLE_Y = FRONT_AXLE_Y + WHEELBASE
FRONT_R, FRONT_W, FRONT_X = 0.290, 0.220, 0.480
REAR_R, REAR_W, REAR_X = 0.225, 0.190, 0.450
STEER_LIMIT = 1.30

GROUND_CLEARANCE = 0.120
BODY_HALF_W = 0.550
HOOD_TOP = 0.950
FLOOR_Z = 0.600
SEAT_Z = 1.070
GUARD_TOP = 2.150
GUARD_TUBE_R = 0.028

MAST_PIVOT = (0, -0.335, 0.200)
TILT_FORWARD, TILT_BACK = math.radians(5), math.radians(8)
STAGE_LIFT = 1.500
OUTER_X, INNER_X = 0.325, 0.2525
CHANNEL_Y0, CHANNEL_Y1 = -0.400, -0.270
CARRIAGE_W = 1.100
CARRIAGE_Y = -0.460

STEERING_CENTRE = (0, 0.280, 1.200)
STEERING_TILT = -0.50
STEERING_R = 0.160

RHO_BATTERY_BODY = 2300
RHO_COUNTERWEIGHT = 4300
RHO_CHASSIS = 1500
RHO_MAST_CHANNEL = 4000
RHO_TUBE = 1600
RHO_TYRE = 1150
RHO_PAD = 120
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
    "graphite": ((0.035, 0.038, 0.038, 1.0), 0.42, 0.0, 7200),
    "steel": ((0.62, 0.63, 0.62, 1.0), 0.33, 1.0, 7850),
    "front": ((0.86, 0.845, 0.80, 1.0), 0.38, 0.0, 7850),
    "stone": ((0.397, 0.402, 0.371, 1.0), 0.55, 0.0, 1050),
    "rubber": ((0.019, 0.022, 0.021, 1.0), 0.85, 0.0, 1200),
    "accent": ((0.30, 0.085, 0.042, 1.0), 0.42, 0.0, 1050),
}


def bar(start, end, radius, material, vertices=20, **kwargs):
    a, b = Vector(start), Vector(end)
    rpy = tuple(Vector((0, 0, 1)).rotation_difference(b - a).to_euler("XYZ"))
    return Cylinder(tuple((a + b) / 2), radius, (b - a).length, material, rpy=rpy, vertices=vertices, **kwargs)


def build_chassis():
    hood_y0, hood_y1 = 0.380, 1.120
    shapes = [
        Box((0, 0.030, (GROUND_CLEARANCE + FLOOR_Z) / 2), (0.720, 0.340, FLOOR_Z - GROUND_CLEARANCE), "graphite",
            rho=RHO_CHASSIS, bevel=0.010),
        Box((0, 0.290, (0.420 + FLOOR_Z) / 2), (2 * BODY_HALF_W, 0.180, FLOOR_Z - 0.420), "graphite",
            rho=RHO_CHASSIS, bevel=0.010),
        Box((0, 0.290, 0.270), (0.720, 0.180, 0.300), "graphite", rho=RHO_CHASSIS),
        Plate(-BODY_HALF_W, BODY_HALF_W, hood_y0, hood_y1, GROUND_CLEARANCE, HOOD_TOP, 0.030, "front",
              rho=RHO_BATTERY_BODY),
        Box((0, 0.100, FLOOR_Z + 0.004), (0.700, 0.440, 0.008), "rubber"),
        Cylinder((0, FRONT_AXLE_Y, FRONT_R), 0.060, 2 * (FRONT_X - FRONT_W / 2 - 0.004), "graphite", rpy=ALONG_X, rho=4000),
        Plate(-0.270, 0.270, -0.120, 0.050, FLOOR_Z, HOOD_TOP, 0.030, "front", rho=400),
        bar((0, 0.040, 0.762), (0, 0.262, 1.166), 0.024, "graphite", rho=2000),
    ]
    for s in (-1, 1):
        shapes += [
            Box((s * 0.465, -0.060, 0.622), (0.170, 0.480, 0.030), "front", rho=1500, bevel=0.008),
            Box((s * 0.465, 0.195, 0.622), (0.170, 0.050, 0.030), "front", rho=1500, bevel=0.008),
            Box((s * 0.455, 0.290, 0.300), (0.190, 0.160, 0.030), "steel", rho=2000),
            Box((s * 0.368, 0.290, 0.300), (0.016, 0.160, 0.260), "graphite", rho=2000),
        ]
    return shapes


def build_counterweight():
    return [
        Plate(-BODY_HALF_W, BODY_HALF_W, 1.125, Y_REAR, 0.500, 1.100, 0.160, "graphite", rho=RHO_COUNTERWEIGHT),
        Box((0, (1.125 + Y_REAR) / 2, 0.325), (0.360, Y_REAR - 1.125 - 0.040, 0.350), "graphite", rho=RHO_COUNTERWEIGHT),
        Box((0, Y_REAR - 0.002, 0.600), (0.140, 0.004, 0.120), "steel"),
        Box((0, 1.200, 1.115), (0.700, 0.120, 0.030), "stone"),
    ]


def build_seat():
    shapes = [
        Box((0, 0.750, 0.975), (0.420, 0.420, 0.050), "graphite", rho=400),
        Box((0, 0.750, 1.035), (0.460, 0.460, 0.070), "rubber", rho=RHO_PAD, bevel=0.015),
        Box((0, 1.010, 1.300), (0.440, 0.080, 0.520), "rubber", rpy=(-0.12, 0, 0), rho=RHO_PAD, bevel=0.020),
        Box((0.340, 0.700, 1.080), (0.060, 0.060, 0.260), "graphite", rho=1500),
        Box((0.340, 0.690, 1.225), (0.110, 0.420, 0.040), "graphite", rho=1500, bevel=0.008),
    ]
    return shapes


def build_overhead_guard():
    roof_z = GUARD_TOP - 0.035
    front_y, back_y = 0.080, 1.130
    shapes = []
    for s in (-1, 1):
        shapes.append(bar((s * 0.500, -0.100, 0.635), (s * 0.460, front_y + 0.030, roof_z), GUARD_TUBE_R, "graphite", rho=RHO_TUBE))
        shapes.append(bar((s * 0.480, 1.300, 1.095), (s * 0.460, back_y - 0.030, roof_z), GUARD_TUBE_R, "graphite", rho=RHO_TUBE))
        shapes.append(Box((s * 0.465, (front_y + back_y) / 2, roof_z), (0.060, back_y - front_y, 0.070), "graphite",
                          rho=RHO_TUBE, bevel=0.008))
    for y in (front_y + 0.030, back_y - 0.030):
        shapes.append(Box((0, y, roof_z), (0.870, 0.060, 0.070), "graphite", rho=RHO_TUBE, bevel=0.008))
    for i in range(6):
        y = front_y + 0.060 + (i + 1) * (back_y - front_y - 0.120) / 7
        shapes.append(Box((0, y, roof_z + 0.010), (0.870, 0.030, 0.040), "graphite", rho=RHO_TUBE))
    return shapes


def build_body():
    shapes = build_chassis() + build_counterweight() + build_seat() + build_overhead_guard()
    grab = (-0.545, -0.020, 1.300)
    shapes.append(bar((grab[0], -0.040, 1.120), (grab[0], 0.000, 1.480), 0.013, "accent", vertices=16, rho=7850))
    for y, z in ((-0.038, 1.135), (-0.002, 1.465)):
        pillar_x = -0.500 + 0.040 * (z - 0.635) / (GUARD_TOP - 0.035 - 0.635)
        shapes.append(bar((grab[0], y, z), (pillar_x, y + 0.010, z), 0.010, "accent", vertices=12, rho=7850))
    shapes.append(Box((0.200, 0.058, 0.860), (0.070, 0.016, 0.070), "graphite"))
    frames = [
        Frame("seat_surface", (0, 0.750, SEAT_Z), "place_surface"),
        Frame("entry_grab_grip", grab, "grasp", (0, -math.pi / 2, 0)),
        Frame("tow_coupling", (0, Y_REAR, 0.600), "tool_attachment", (0, 0, math.pi / 2)),
        Frame("tether_anchor", (0, Y_REAR, 1.050), "wall_mount"),
    ]
    return Link("body", shapes, None, frames)


def in_mast(x, y, z):
    return (x - MAST_PIVOT[0], y - MAST_PIVOT[1], z - MAST_PIVOT[2])


def channel(x, z0, z1, web_side, depth_x):
    y0, y1 = CHANNEL_Y0, CHANNEL_Y1
    flange = 0.016
    zc, h = (z0 + z1) / 2, z1 - z0
    web_x = x + web_side * (depth_x - 0.014) / 2
    return [
        Box(in_mast(web_x, (y0 + y1) / 2, zc), (0.014, y1 - y0, h), "graphite", bevel=0.002),
        Box(in_mast(x, y0 + flange / 2, zc), (depth_x, flange, h), "graphite", bevel=0.002),
        Box(in_mast(x, y1 - flange / 2, zc), (depth_x, flange, h), "graphite", bevel=0.002),
    ]


def build_mast():
    shapes = []
    for s in (-1, 1):
        shapes += channel(s * OUTER_X, 0.120, 2.080, s, 0.070)
        shapes.append(Cylinder(in_mast(s * OUTER_X, -0.238, 0.900), 0.026, 1.500, "steel", rho=5000))
        shapes.append(Cylinder(in_mast(s * OUTER_X, -0.238, 0.140), 0.030, 0.040, "graphite"))
        shapes.append(Box(in_mast(s * OUTER_X, -0.254, 1.655), (0.060, 0.050, 0.030), "graphite"))
    for z in (0.170, 1.200, 2.040):
        shapes.append(Box(in_mast(0, -0.261, z), (0.720, 0.018, 0.080), "graphite", bevel=0.002))
    return Link("mast", shapes,
                Joint("revolute", MAST_PIVOT, (-1, 0, 0), -round(TILT_FORWARD, 4), round(TILT_BACK, 4), 0.10,
                      effort=60000, velocity=0.10))


def build_inner_mast():
    shapes = []
    for s in (-1, 1):
        shapes += channel(s * INNER_X, 0.130, 2.110, s, 0.065)
    for z in (0.170, 2.125):
        shapes.append(Box(in_mast(0, (CHANNEL_Y0 + CHANNEL_Y1) / 2 - 0.006, z), (0.570 if z > 1 else 0.440, 0.100, 0.050),
                          "graphite", bevel=0.002))
    return Link("inner_mast", shapes,
                Joint("prismatic", (0, 0, 0), (0, 0, 1), 0.0, STAGE_LIFT, 0.900, parent="mast", effort=60000, velocity=0.26))


def build_fork_carriage():
    shapes = [
        Box(in_mast(0, CARRIAGE_Y, 0.135), (CARRIAGE_W, 0.040, 0.080), "graphite", bevel=0.003),
        Box(in_mast(0, CARRIAGE_Y, 0.480), (CARRIAGE_W, 0.040, 0.080), "graphite", bevel=0.003),
    ]
    for s in (-1, 1):
        shapes.append(Box(in_mast(s * 0.190, -0.424, 0.320), (0.040, 0.032, 0.460), "graphite"))
        shapes.append(Box(in_mast(s * 0.530, CARRIAGE_Y, 0.860), (0.030, 0.030, 0.680), "graphite"))
        shapes.append(Box(in_mast(s * 0.530, CARRIAGE_Y, 0.3075), (0.030, 0.030, 0.265), "graphite"))
    shapes.append(Box(in_mast(0, CARRIAGE_Y, 1.215), (1.090, 0.030, 0.030), "graphite"))
    for i in range(7):
        x = (i - 3) * 0.150
        shapes.append(Box(in_mast(x, CARRIAGE_Y, 0.860), (0.016, 0.024, 0.680), "graphite"))
    pallet_y = FORK_FACE_Y - PALLET_LENGTH / 2
    fork_mid_y = FORK_FACE_Y - FORK_L / 2
    return Link("fork_carriage", shapes,
                Joint("prismatic", (0, 0, 0), (0, 0, 1), 0.0, STAGE_LIFT, 0.900, parent="inner_mast", effort=60000,
                      velocity=0.26),
                [Frame("fork_surface", in_mast(0, fork_mid_y, FORK_TOP), "place_surface"),
                 Frame("pallet_position", in_mast(0, pallet_y, FORK_TOP - PALLET_DECK_UNDERSIDE), "place_surface")])


def build_fork(side):
    s = -1 if side == "left" else 1
    blade_y0 = FORK_FACE_Y + FORK_T
    root_end = FORK_FACE_Y - FORK_L + FORK_TIP_L
    origin = in_mast(s * FORK_X, FORK_FACE_Y, FORK_BOTTOM)
    shapes = [
        Box((0, (root_end + blade_y0) / 2 - FORK_FACE_Y, FORK_T / 2), (FORK_W, blade_y0 - root_end, FORK_T), "steel",
            bevel=0.004),
        Box((0, root_end - FORK_TIP_L / 2 - FORK_FACE_Y, FORK_T - FORK_TIP_T / 2), (FORK_W, FORK_TIP_L, FORK_TIP_T), "steel",
            bevel=0.004),
        Box((0, FORK_T / 2 - 0.001, 0.270), (FORK_W, FORK_T - 0.002, 0.450), "steel", bevel=0.004),
        Cylinder((0, 0.018, 0.512), 0.011, 0.036, "accent", rho=7850),
        Cylinder((0, 0.018, 0.534), 0.018, 0.014, "accent", rho=7850),
    ]
    return Link(f"{side}_fork", shapes,
                Joint("prismatic", origin, (s, 0, 0), 0.0, FORK_SPREAD, 0.120, parent="fork_carriage", effort=500,
                      velocity=0.10),
                [Frame(f"{side}_fork_pin_grip", (0, 0.018, 0.534), "grasp")])


def wheel_shapes(radius, width, hub_r):
    edge = 0.025
    shapes = [
        Cylinder((0, 0, 0), radius, width - 2 * edge, "rubber", rpy=ALONG_X, vertices=64, rho=RHO_TYRE),
        Cylinder((width / 2 - edge / 2, 0, 0), radius, edge, "rubber", rpy=ALONG_X, radius_top=radius - 0.030, vertices=64,
                 rho=RHO_TYRE),
        Cylinder((-width / 2 + edge / 2, 0, 0), radius, edge, "rubber", rpy=(0, -math.pi / 2, 0), radius_top=radius - 0.030,
                 vertices=64, rho=RHO_TYRE),
        Cylinder((0, 0, 0), hub_r, width + 0.004, "stone", rpy=ALONG_X, vertices=48, rho=2000),
        Cylinder((0, 0, 0), hub_r * 0.45, width + 0.008, "graphite", rpy=ALONG_X, rho=2000),
    ]
    for i in range(6):
        a = i * math.pi / 3
        for s in (-1, 1):
            shapes.append(Cylinder((s * (width / 2 + 0.004), hub_r * 0.72 * math.cos(a), hub_r * 0.72 * math.sin(a)),
                                   0.011, 0.008, "steel", rpy=ALONG_X, vertices=6, collide=False))
    return shapes


def build_front_wheel(side):
    s = -1 if side == "left" else 1
    return Link(f"front_{side}_wheel", wheel_shapes(FRONT_R, FRONT_W, 0.155),
                Joint("continuous", (s * FRONT_X, FRONT_AXLE_Y, FRONT_R), (1, 0, 0), None, None, 0.0))


def build_rear_steer(side):
    s = -1 if side == "left" else 1
    top = 0.268
    shapes = [
        Cylinder((0, 0, top - 0.004), 0.040, 0.016, "steel"),
        Box((-s * 0.055, 0, top - 0.022), (0.130, 0.070, 0.024), "graphite"),
        Box((-s * 0.112, 0, (top - 0.034 - 0.040) / 2), (0.018, 0.070, top - 0.034 + 0.040), "graphite"),
    ]
    return Link(f"rear_{side}_steer", shapes,
                Joint("revolute", (s * REAR_X, REAR_AXLE_Y, REAR_R), (0, 0, 1), -STEER_LIMIT, STEER_LIMIT, 0.50,
                      effort=2000, velocity=1.0))


def build_rear_wheel(side):
    return Link(f"rear_{side}_wheel", wheel_shapes(REAR_R, REAR_W, 0.125),
                Joint("continuous", (0, 0, 0), (1, 0, 0), None, None, 0.0, parent=f"rear_{side}_steer"))


def build_steering_wheel():
    n = 24
    points = [(STEERING_R * math.cos(2 * math.pi * i / n), STEERING_R * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
    shapes = [bar(a, b, 0.012, "accent", vertices=12) for a, b in zip(points, points[1:] + points[:1])]
    shapes.append(Cylinder((0, 0, -0.006), 0.036, 0.030, "graphite"))
    for i in range(3):
        a = math.radians(90 + 120 * i)
        shapes.append(bar((0, 0, -0.004), (STEERING_R * math.cos(a), STEERING_R * math.sin(a), 0), 0.008, "graphite", vertices=12))
    knob = (-STEERING_R, 0, 0.030)
    shapes.append(Cylinder(knob, 0.017, 0.040, "accent"))
    return Link("steering_wheel", shapes,
                Joint("continuous", STEERING_CENTRE, (0, 0, 1), None, None, 0.80, rpy=(STEERING_TILT, 0, 0), effort=20),
                [Frame("steering_wheel_knob_grip", knob, "grasp")])


def build_hydraulic_lever(part, x):
    shapes = [
        Cylinder((0, 0, 0.040), 0.005, 0.080, "accent", vertices=16, rho=7850),
        Cylinder((0, 0, 0.090), 0.012, 0.034, "accent", radius_top=0.015),
    ]
    return Link(part, shapes,
                Joint("revolute", (x, 0.530, 1.243), (1, 0, 0), -0.30, 0.30, 0.25, effort=20),
                [Frame(f"{part}_grip", (0, 0, 0.090), "control")])


def build_pedal(part, x, width):
    tilt = 0.70
    centre = (0, 0.060 * math.cos(tilt), 0.060 * math.sin(tilt))
    shapes = [Box((0, -centre[1], centre[2]), (width, 0.120, 0.010), "accent", rpy=(-tilt, 0, 0), rho=2700)]
    return Link(part, shapes,
                Joint("revolute", (x, 0.180, FLOOR_Z + 0.018), (1, 0, 0), 0.0, 0.35, 0.30, effort=100),
                [Frame(f"{part}_contact", (0, -centre[1], centre[2] + 0.006), "control", (-tilt, 0, 0))])


def build_emergency_stop():
    y_panel = 0.066
    shapes = [Cylinder((0, 0.012, 0), 0.010, 0.012, "graphite", rpy=(-math.pi / 2, 0, 0)),
              Cylinder((0, 0.024, 0), 0.020, 0.012, "accent", rpy=(-math.pi / 2, 0, 0), radius_top=0.016)]
    return Link("emergency_stop_button", shapes,
                Joint("prismatic", (0.200, y_panel + 0.001, 0.860), (0, -1, 0), 0.0, 0.006, 0.006, effort=60),
                [Frame("emergency_stop_button_contact", (0, 0.030, 0), "control", (-math.pi / 2, 0, 0))])


def build_links():
    return [build_body(), build_mast(), build_inner_mast(), build_fork_carriage(), build_fork("left"), build_fork("right"),
            build_front_wheel("left"), build_front_wheel("right"), build_rear_steer("left"), build_rear_steer("right"),
            build_rear_wheel("left"), build_rear_wheel("right"), build_steering_wheel(),
            build_hydraulic_lever("lift_lever", 0.318), build_hydraulic_lever("tilt_lever", 0.362),
            build_pedal("accelerator_pedal", 0.170, 0.070), build_pedal("brake_pedal", 0.040, 0.100), build_emergency_stop()]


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
                f'    <inertial><origin xyz="{f3(c)}" rpy="0 0 0"/><mass value="{m:.3f}"/>'
                f'<inertia ixx="{I[0][0]:.6f}" ixy="{I[0][1]:.6f}" ixz="{I[0][2]:.6f}" '
                f'iyy="{I[1][1]:.6f}" iyz="{I[1][2]:.6f}" izz="{I[2][2]:.6f}"/></inertial>',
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

    bpy.ops.object.light_add(type="AREA", location=(-5.5, -6.6, 7.7))
    key = bpy.context.active_object
    key.data.energy, key.data.size = 2904, 8.8
    key.rotation_euler = (math.radians(45), 0, math.radians(-38))
    bpy.ops.object.light_add(type="AREA", location=(6.6, -3.3, 5.5))
    fill = bpy.context.active_object
    fill.data.energy, fill.data.size = 968, 8.8
    fill.rotation_euler = (math.radians(55), 0, math.radians(65))

    bpy.ops.object.camera_add(location=(5.0, -5.3, 2.9))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.0, -0.05, 1.42)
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
    print(f"  total mass: {sum(inertial(l)[0] for l in links):.1f} kg")
    for l in links:
        print(f"  mass {SLUG}_{l.part}: {inertial(l)[0]:.2f} kg")


if __name__ == "__main__":
    main()
