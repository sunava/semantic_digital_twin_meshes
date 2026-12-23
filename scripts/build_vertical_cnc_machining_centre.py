"""Build #194 Vertical CNC Machining Centre.

Typology reference:
https://www.haascnc.com/content/dam/haascnc/pdp_feed/mld/VF-2-2SS-2TR_MLD_11_2021.pdf

Run from the repository root:
    python scripts/build_vertical_cnc_machining_centre.py [--no-render]
or: blender -b --python scripts/build_vertical_cnc_machining_centre.py

Writes model.blend, model.urdf, assets/<link>.glb and renders/{rest,open}.webp into
objects/articulated/robot-cell-equipment/194-vertical_cnc_machining_centre/.
"""
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent.parent / "objects" / "articulated" / "robot-cell-equipment" / "194-vertical_cnc_machining_centre"
SLUG = "vertical_cnc_machining_centre"

BASE_Z = 0.090
HALF_W = 1.200
WALL = 0.030
FRONT_Y, FRONT_INNER_Y = -0.930, -0.900
BACK_WALL_Y = 0.200
ROOF_Z = 1.900
PLINTH_TOP = 0.130

DOOR_OPENING_W, DOOR_SILL_Z, DOOR_OPENING_TOP = 1.130, 0.840, 1.800
DOOR_LEAF_W, DOOR_T = 0.585, 0.035
DOOR_BACK_Y = -0.935
DOOR_TRAVEL = DOOR_OPENING_W / 2

TRAVEL_X, TRAVEL_Y, TRAVEL_Z = 0.762, 0.406, 0.508
TABLE_W, TABLE_D, TABLE_T, TABLE_TOP = 1.000, 0.400, 0.085, 0.862
SLOT_W, SLOT_PITCH = 0.016, 0.125
SLOT_LIP, SLOT_CHANNEL_H, SLOT_CHANNEL_W = 0.016, 0.011, 0.027
SADDLE_Z0 = 0.690
SPINDLE_Y = -0.250
NOSE_HOME_Z = TABLE_TOP + 0.102 + TRAVEL_Z
SPINDLE_R, SPINDLE_NOSE_L = 0.060, 0.120

COLUMN_HALF_W, COLUMN_Y0, COLUMN_Y1, COLUMN_TOP = 0.320, 0.250, 0.750, 2.450
HEAD_HALF_W, HEAD_Y0, HEAD_Y1, HEAD_H = 0.200, -0.430, 0.165, 0.720

ARM_AXIS_X, ARM_REACH, ARM_Z = -0.270, 0.270, 1.452
MAGAZINE_CENTRE = (-0.640, SPINDLE_Y, 2.000)
MAGAZINE_R, MAGAZINE_POCKETS = 0.270, 16

DRAWER_HALF_W, DRAWER_Z0, DRAWER_Z1, DRAWER_D = 0.400, 0.160, 0.440, 0.560
CABINET_HALF_W, CABINET_Y0, CABINET_Y1 = 0.450, 0.780, 1.150
CABINET_Z0, CABINET_Z1 = 0.400, 1.900

PENDANT_PIVOT = (1.100, -0.990, 1.880)
PENDANT_FACE_Y = -0.190
PENDANT_CX = -0.210

RHO_PANEL = 650
RHO_COLUMN = 1800
RHO_BED = 3000
RHO_HEAD = 2200
RHO_MOTOR = 3500
RHO_DRUM = 1500
ALONG_X = (0, math.pi / 2, 0)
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
    "glass": ((0.92, 0.96, 0.94, 1.0), 0.02, 0.0, 1200),
    "darkglass": ((0.012, 0.014, 0.014, 1.0), 0.06, 0.0, 2500),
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


def build_enclosure():
    panel = dict(rho=RHO_PANEL, bevel=0.003)
    half_open = DOOR_OPENING_W / 2
    shapes = [span(-HALF_W, HALF_W, FRONT_Y, 0.230, BASE_Z, PLINTH_TOP, "graphite", rho=2000)]
    for x in (-HALF_W + 0.10, 0.0, HALF_W - 0.10):
        for y in (FRONT_Y + 0.10, 0.150):
            shapes.append(Cylinder((x, y, BASE_Z / 2), 0.045, BASE_Z, "rubber"))
    for x in (-0.28, 0.28):
        shapes.append(Cylinder((x, 0.690, BASE_Z / 2), 0.045, BASE_Z, "rubber"))
    shapes += panel_with_opening("front", FRONT_Y, FRONT_INNER_Y,
                                 (-HALF_W, HALF_W, PLINTH_TOP, DOOR_SILL_Z - 0.040),
                                 (-DRAWER_HALF_W, DRAWER_HALF_W, DRAWER_Z0, DRAWER_Z1), "graphite", **panel)
    shapes += panel_with_opening("front", FRONT_Y, FRONT_INNER_Y,
                                 (-HALF_W, HALF_W, DOOR_SILL_Z - 0.040, ROOF_Z),
                                 (-half_open, half_open, DOOR_SILL_Z, DOOR_OPENING_TOP), "front", **panel)
    for s in (-1, 1):
        t0, t1 = sorted((s * (HALF_W - WALL), s * HALF_W))
        window = (-0.700, -0.100, 0.950, 1.600)
        shapes += panel_with_opening("side", t0, t1, (FRONT_INNER_Y, BACK_WALL_Y, PLINTH_TOP, ROOF_Z), window,
                                     "front", **panel)
        x = s * (HALF_W - WALL / 2)
        shapes.append(span(x - 0.004, x + 0.004, *window, "glass"))
        shapes.append(span(*sorted((s * COLUMN_HALF_W, s * HALF_W)), BACK_WALL_Y, BACK_WALL_Y + WALL,
                           PLINTH_TOP, ROOF_Z, "front", **panel))
    roof_hole = (-0.820, 0.300)
    inner = HALF_W - WALL
    shapes += [
        span(-inner, roof_hole[0], FRONT_INNER_Y, BACK_WALL_Y, ROOF_Z - WALL, ROOF_Z, "front", **panel),
        span(roof_hole[1], inner, FRONT_INNER_Y, BACK_WALL_Y, ROOF_Z - WALL, ROOF_Z, "front", **panel),
        span(*roof_hole, FRONT_INNER_Y, -0.640, ROOF_Z - WALL, ROOF_Z, "front", **panel),
    ]
    for z in (DOOR_SILL_Z - 0.030, DOOR_OPENING_TOP + 0.022):
        shapes.append(span(-HALF_W + 0.020, HALF_W - 0.020, DOOR_BACK_Y - DOOR_T, FRONT_Y, z - 0.008, z + 0.008,
                           "graphite"))
    shapes += [
        Cylinder((1.050, -0.700, ROOF_Z + 0.060), 0.015, 0.120, "graphite"),
        Cylinder((1.050, -0.700, ROOF_Z + 0.160), 0.032, 0.080, "stone"),
        Cylinder((1.050, -0.700, ROOF_Z + 0.240), 0.032, 0.080, "front", rho=1050),
        Cylinder((1.050, -0.700, ROOF_Z + 0.290), 0.034, 0.020, "graphite"),
        span(1.040, 1.160, FRONT_Y - 0.110, FRONT_Y + 0.060, ROOF_Z, ROOF_Z + 0.045, "graphite", rho=2700),
    ]
    return shapes


def build_bed_and_column():
    shapes = [
        span(-0.450, 0.450, -0.660, BACK_WALL_Y, 0.480, 0.640, "graphite", rho=RHO_BED),
        span(-0.450, 0.450, -0.280, BACK_WALL_Y, PLINTH_TOP, 0.480, "graphite", rho=RHO_BED),
        span(-0.400, 0.400, BACK_WALL_Y + 0.030, 0.780, BASE_Z, PLINTH_TOP, "graphite", rho=RHO_BED),
        span(-COLUMN_HALF_W, COLUMN_HALF_W, COLUMN_Y0, COLUMN_Y1, PLINTH_TOP, COLUMN_TOP, "graphite", rho=RHO_COLUMN),
        span(-COLUMN_HALF_W + 0.001, COLUMN_HALF_W - 0.001, 0.205, COLUMN_Y0, 0.640, ROOF_Z, "steel", rho=400),
    ]
    for s in (-1, 1):
        shapes.append(span(s * 0.250 - 0.025, s * 0.250 + 0.025, -0.640, 0.170, 0.640, SADDLE_Z0, "steel"))
        shapes.append(span(s * 0.140 - 0.022, s * 0.140 + 0.022, HEAD_Y1, COLUMN_Y0, 1.050, COLUMN_TOP - 0.020, "steel"))
        rise, run = 0.160, HALF_W - WALL - 0.450
        shapes.append(Box((s * (0.450 + run / 2), -0.350, 0.640), (math.hypot(rise, run), 1.080, 0.004), "steel",
                          rpy=(0, -s * math.atan2(rise, run), 0)))
    for i in range(9):
        z = 0.760 + 0.125 * i
        shapes.append(span(-COLUMN_HALF_W + 0.004, COLUMN_HALF_W - 0.004, 0.201, 0.205, z, z + 0.006, "graphite",
                           collide=False))
    shapes += [
        Cylinder((ARM_AXIS_X, SPINDLE_Y, 1.720), 0.030, 0.460, "steel"),
        span(ARM_AXIS_X - 0.050, ARM_AXIS_X + 0.050, SPINDLE_Y - 0.060, COLUMN_Y0, 1.950, 2.050, "graphite", rho=2000),
        span(MAGAZINE_CENTRE[0] - 0.140, MAGAZINE_CENTRE[0] - 0.080, SPINDLE_Y - 0.050, 0.350, 1.960, 2.040,
             "graphite", rho=2000),
        span(MAGAZINE_CENTRE[0] - 0.140, -COLUMN_HALF_W, 0.290, 0.350, 1.960, 2.040, "graphite", rho=2000),
    ]
    return shapes


def build_rear_cabinet_shell():
    hw, t = CABINET_HALF_W, 0.004
    shell = dict(rho=3000)
    shapes = [
        span(-hw, hw, CABINET_Y0, CABINET_Y0 + t, CABINET_Z0, CABINET_Z1, "front", **shell),
        span(-hw, hw, CABINET_Y0, CABINET_Y1, CABINET_Z0, CABINET_Z0 + t, "front", **shell),
        span(-hw, hw, CABINET_Y0, CABINET_Y1, CABINET_Z1 - t, CABINET_Z1, "front", **shell),
        span(-hw, -hw + t, CABINET_Y0, CABINET_Y1, CABINET_Z0, CABINET_Z1, "front", **shell),
        span(hw - t, hw, CABINET_Y0, CABINET_Y1, CABINET_Z0, CABINET_Z1, "front", **shell),
        span(-hw + 0.040, hw - 0.040, CABINET_Y0 + 0.030, CABINET_Y0 + 0.034, 0.460, 1.840, "steel"),
        span(-0.280, 0.280, COLUMN_Y1, CABINET_Y0, 0.600, 1.700, "graphite", rho=800),
    ]
    for row, z in enumerate((0.560, 0.950, 1.340)):
        for column in range(3 - row % 2):
            x = -0.270 + 0.270 * column
            shapes.append(span(x - 0.090, x + 0.090, CABINET_Y0 + 0.034, CABINET_Y0 + 0.200, z, z + 0.300, "stone"))
    return shapes


def build_body():
    frames = [
        Frame("work_area_volume", (0, SPINDLE_Y, 1.200), "container_volume"),
        Frame("floor_anchor", (HALF_W - 0.10, FRONT_Y + 0.10, 0), "wall_mount"),
    ]
    return Link("body", build_enclosure() + build_bed_and_column() + build_rear_cabinet_shell(), None, frames)


def build_saddle():
    top = TABLE_TOP - TABLE_T
    shapes = [span(-0.340, 0.340, -0.190, 0.190, 0, top - SADDLE_Z0 - 0.022, "graphite", rho=RHO_BED)]
    for s in (-1, 1):
        shapes.append(span(-0.340, 0.340, s * 0.120 - 0.020, s * 0.120 + 0.020, top - SADDLE_Z0 - 0.022,
                           top - SADDLE_Z0, "steel"))
    return Link("saddle", shapes,
                Joint("prismatic", (0, SPINDLE_Y, SADDLE_Z0), (0, 1, 0), -TRAVEL_Y / 2, TRAVEL_Y / 2, -0.160))


def build_table():
    shapes = []

    def layer(z1, height, slot_w):
        edges = [-TABLE_D / 2]
        for k in (-1, 0, 1):
            edges += [k * SLOT_PITCH - slot_w / 2, k * SLOT_PITCH + slot_w / 2]
        edges.append(TABLE_D / 2)
        for y0, y1 in zip(edges[::2], edges[1::2]):
            shapes.append(span(-TABLE_W / 2, TABLE_W / 2, y0, y1, z1 - height, z1, "steel", bevel=0.0, rho=5500))

    layer(TABLE_T, SLOT_LIP, SLOT_W)
    layer(TABLE_T - SLOT_LIP, SLOT_CHANNEL_H, SLOT_CHANNEL_W)
    shapes.append(span(-TABLE_W / 2, TABLE_W / 2, -TABLE_D / 2, TABLE_D / 2, 0, TABLE_T - SLOT_LIP - SLOT_CHANNEL_H,
                       "steel", bevel=0.0, rho=5500))
    return Link("table", shapes,
                Joint("prismatic", (0, 0, TABLE_TOP - TABLE_T - SADDLE_Z0), (1, 0, 0), -TRAVEL_X / 2, TRAVEL_X / 2,
                      -0.250, parent="saddle"),
                [Frame("table_surface", (0, 0, TABLE_T), "place_surface"),
                 Frame("table_vice_position", (-0.250, 0, TABLE_T), "tool_attachment")])


def build_spindle_head():
    bottom = SPINDLE_NOSE_L
    top = bottom + HEAD_H
    y0, y1 = HEAD_Y0 - SPINDLE_Y, HEAD_Y1 - SPINDLE_Y
    shapes = [
        Plate(-HEAD_HALF_W, HEAD_HALF_W, y0, y1, bottom, top, 0.040, "front", rho=RHO_HEAD),
        Cylinder((0, 0, bottom - 0.020), 0.095, 0.040, "graphite", vertices=48),
        Cylinder((0, 0, top + 0.210), 0.120, 0.420, "stone", vertices=48, rho=RHO_MOTOR),
        Cylinder((0, 0, top + 0.440), 0.128, 0.040, "graphite", vertices=48),
        span(0.120, 0.180, -0.060, 0.060, top + 0.100, top + 0.240, "graphite", rho=1500),
    ]
    for i in range(6):
        a = math.pi / 3 * i
        shapes.append(Cylinder((0.080 * math.cos(a), 0.080 * math.sin(a), bottom - 0.052), 0.007, 0.030, "steel",
                               vertices=12, collide=False))
    return Link("spindle_head", shapes,
                Joint("prismatic", (0, SPINDLE_Y, NOSE_HOME_Z), (0, 0, -1), 0.0, TRAVEL_Z, 0.250))


def build_spindle():
    shapes = [
        Cylinder((0, 0, 0.042), SPINDLE_R, 0.076, "steel", vertices=48),
        Cylinder((0, 0, 0.002), 0.045, 0.004, "graphite", vertices=48),
    ]
    for s in (-1, 1):
        shapes.append(span(s * 0.050 - 0.008, s * 0.050 + 0.008, -0.008, 0.008, 0, 0.006, "steel"))
    return Link("spindle", shapes,
                Joint("continuous", (0, 0, 0), (0, 0, 1), None, None, 0.90, parent="spindle_head"),
                [Frame("spindle_nose", (0, 0, 0), "tool_attachment", (math.pi, 0, 0))])


def build_tool_magazine():
    shapes = [
        Cylinder((0, 0, 0), MAGAZINE_R - 0.020, 0.050, "steel", rpy=ALONG_X, vertices=48, rho=RHO_DRUM),
        Cylinder((-0.040, 0, 0), 0.060, 0.080, "graphite", rpy=ALONG_X),
    ]
    for i in range(MAGAZINE_POCKETS):
        a = 2 * math.pi * i / MAGAZINE_POCKETS
        y, z = MAGAZINE_R * math.cos(a), MAGAZINE_R * math.sin(a)
        shapes.append(Cylinder((0, y, z), 0.036, 0.070, "graphite", rpy=ALONG_X, vertices=20, rho=RHO_DRUM))
        shapes.append(Cylinder((0.055, y, z), 0.024, 0.040, "steel", rpy=ALONG_X, vertices=20))
        shapes.append(Cylinder((0.100, y, z), 0.009, 0.050, "steel", rpy=ALONG_X, vertices=12))
    return Link("tool_magazine", shapes,
                Joint("continuous", MAGAZINE_CENTRE, (1, 0, 0), None, None, round(3 * math.pi / MAGAZINE_POCKETS, 3)))


def build_tool_arm():
    shapes = [
        Cylinder((0, 0, 0.012), 0.050, 0.060, "graphite", vertices=32),
        span(-0.022, 0.022, -ARM_REACH + 0.045, ARM_REACH - 0.045, -0.010, 0.010, "steel"),
    ]
    for s in (-1, 1):
        for x in (-0.034, 0.034):
            shapes.append(span(x - 0.007, x + 0.007, *sorted((s * (ARM_REACH - 0.050), s * (ARM_REACH + 0.020))),
                               -0.010, 0.010, "steel"))
        shapes.append(span(-0.041, 0.041, *sorted((s * (ARM_REACH - 0.060), s * (ARM_REACH - 0.045))),
                           -0.010, 0.010, "steel"))
    return Link("tool_arm", shapes,
                Joint("revolute", (ARM_AXIS_X, SPINDLE_Y, ARM_Z), (0, 0, 1), 0.0, 3.14, 3.14))


def build_sliding_door(side):
    s = -1 if side == "left" else 1
    height = DOOR_OPENING_TOP - DOOR_SILL_Z + 0.010
    y0, y1 = -DOOR_T, 0.0
    outer = tuple(sorted((s * 0.001, s * DOOR_LEAF_W))) + (0.0, height)
    hole = tuple(sorted((s * 0.090, s * (DOOR_LEAF_W - 0.070)))) + (0.120, height - 0.090)
    shapes = panel_with_opening("front", y0, y1, outer, hole, "graphite", rho=RHO_PANEL, bevel=0.003)
    shapes.append(span(hole[0], hole[1], (y0 + y1) / 2 - 0.004, (y0 + y1) / 2 + 0.004, hole[2], hole[3], "glass"))
    handle_x, handle_y, handle_z = s * 0.045, -DOOR_T - 0.040, 0.420
    shapes.append(Cylinder((handle_x, handle_y, handle_z), 0.012, 0.420, "accent"))
    for dz in (-0.180, 0.180):
        shapes.append(Cylinder((handle_x, -DOOR_T - 0.018, handle_z + dz), 0.009, 0.044, "accent", rpy=FRONT_FACE))
    return Link(f"{side}_door", shapes,
                Joint("prismatic", (0, DOOR_BACK_Y, DOOR_SILL_Z - 0.005), (s, 0, 0), 0.0, DOOR_TRAVEL, DOOR_TRAVEL),
                [Frame(f"{side}_door_grip", (handle_x, handle_y, handle_z), "grasp", UPRIGHT_GRIP)])


def build_chip_drawer():
    w, t, h = DRAWER_HALF_W - 0.012, 0.004, 0.230
    z0 = 0.010
    height = DRAWER_Z1 - DRAWER_Z0
    shapes = [
        span(-DRAWER_HALF_W + 0.004, DRAWER_HALF_W - 0.004, 0, 0.026, 0.004, height - 0.004, "stone", rho=RHO_PANEL),
        span(-w, w, 0.026, DRAWER_D, z0, z0 + t, "steel"),
        span(-w, -w + t, 0.026, DRAWER_D, z0, z0 + h, "steel"),
        span(w - t, w, 0.026, DRAWER_D, z0, z0 + h, "steel"),
        span(-w + t, w - t, DRAWER_D - t, DRAWER_D, z0, z0 + h, "steel"),
    ]
    grip_z = height / 2 + 0.040
    shapes.append(Cylinder((0, -0.036, grip_z), 0.010, 0.300, "accent", rpy=ALONG_X))
    for x in (-0.130, 0.130):
        shapes.append(Cylinder((x, -0.017, grip_z), 0.008, 0.038, "accent", rpy=FRONT_FACE))
    inner_depth = DRAWER_D - 0.026 - t
    return Link("chip_drawer", shapes,
                Joint("prismatic", (0, FRONT_Y, DRAWER_Z0), (0, -1, 0), 0.0, round(0.75 * inner_depth, 4),
                      round(0.6 * inner_depth, 4)),
                [Frame("chip_drawer_grip", (0, -0.036, grip_z), "grasp"),
                 Frame("chip_drawer_volume", (0, (0.026 + DRAWER_D) / 2, z0 + h / 2), "container_volume")])


def build_cabinet_door():
    width, height = 2 * CABINET_HALF_W, CABINET_Z1 - CABINET_Z0
    shapes = [span(0, width, 0, 0.025, 0, height, "front", rho=RHO_PANEL, bevel=0.003)]
    x, z = width - 0.060, height / 2
    shapes.append(Cylinder((x, 0.040, z), 0.009, 0.160, "accent"))
    for dz in (-0.060, 0.060):
        shapes.append(Cylinder((x, 0.032, z + dz), 0.007, 0.018, "accent", rpy=FRONT_FACE))
    return Link("cabinet_door", shapes,
                Joint("revolute", (-CABINET_HALF_W, CABINET_Y1, CABINET_Z0), (0, 0, 1), 0.0, 1.92, 1.40),
                [Frame("cabinet_door_grip", (x, 0.040, z), "grasp", UPRIGHT_GRIP)])


def build_pendant():
    face, cx = PENDANT_FACE_Y, PENDANT_CX
    shapes = [
        Cylinder((0, 0, 0.005), 0.026, 0.060, "graphite"),
        span(-0.025, 0.025, face + 0.060, 0.020, -0.050, -0.020, "graphite", rho=2700),
        span(cx - 0.030, 0.025, face + 0.030, face + 0.080, -0.050, -0.020, "graphite", rho=2700),
        span(cx - 0.030, cx + 0.030, face + 0.030, face + 0.080, -0.110, -0.050, "graphite", rho=2700),
        span(cx - 0.210, cx + 0.210, face, face + 0.100, -0.760, -0.110, "front", rho=400, bevel=0.006),
        span(cx - 0.150, cx + 0.150, face - 0.003, face, -0.370, -0.140, "darkglass", collide=False),
        span(cx - 0.190, cx + 0.190, face - 0.003, face, -0.740, -0.400, "stone", collide=False),
        span(cx - 0.210, cx + 0.210, face - 0.060, face + 0.040, -0.790, -0.764, "graphite", rho=1200),
    ]
    for row in range(5):
        for column in range(8):
            x, z = cx - 0.010 + 0.024 * column, -0.560 - 0.034 * row
            shapes.append(span(x - 0.009, x + 0.009, face - 0.007, face - 0.003, z - 0.012, z + 0.012, "graphite",
                               collide=False, bevel=0.0))
    grip_x = cx - 0.245
    shapes.append(Cylinder((grip_x, face + 0.050, -0.440), 0.011, 0.260, "accent"))
    for z in (-0.550, -0.330):
        shapes.append(Cylinder((grip_x + 0.018, face + 0.050, z), 0.008, 0.040, "accent", rpy=ALONG_X))
    return Link("pendant", shapes, Joint("revolute", PENDANT_PIVOT, (0, 0, 1), 0.0, 1.57, 0.90),
                [Frame("pendant_grip", (grip_x, face + 0.050, -0.440), "grasp", UPRIGHT_GRIP)])


def build_pendant_button(part, dx, z, radius, stroke):
    if part == "emergency_stop_button":
        height = 0.030
        shapes = [Cylinder((0, -0.008, 0), radius * 0.55, 0.016, "graphite", rpy=FRONT_FACE),
                  Cylinder((0, -0.023, 0), radius, 0.014, "accent", rpy=FRONT_FACE, radius_top=radius - 0.005)]
    else:
        height = 0.012
        shapes = [Cylinder((0, -height / 2, 0), radius, height, "accent", rpy=FRONT_FACE)]
    return Link(part, shapes,
                Joint("prismatic", (PENDANT_CX + dx, PENDANT_FACE_Y - 0.001 - stroke, z), (0, 1, 0), 0.0, stroke, stroke,
                      parent="pendant"),
                [Frame(f"{part}_contact", (0, -height, 0), "control", FRONT_FACE)])


def build_jog_wheel():
    shapes = [
        Cylinder((0, -0.010, 0), 0.036, 0.020, "accent", rpy=FRONT_FACE, vertices=48),
        Cylinder((0.022, -0.028, 0), 0.007, 0.018, "accent", rpy=FRONT_FACE, vertices=16),
    ]
    return Link("jog_wheel", shapes,
                Joint("continuous", (PENDANT_CX - 0.120, PENDANT_FACE_Y - 0.003, -0.670), (0, 1, 0), None, None, 1.57,
                      parent="pendant"),
                [Frame("jog_wheel_knob", (0.022, -0.028, 0), "control", FRONT_FACE)])


def build_links():
    return [build_body(), build_saddle(), build_table(), build_spindle_head(), build_spindle(), build_tool_magazine(),
            build_tool_arm(), build_sliding_door("left"), build_sliding_door("right"), build_chip_drawer(),
            build_cabinet_door(), build_pendant(),
            build_pendant_button("emergency_stop_button", -0.120, -0.460, 0.026, 0.006),
            build_pendant_button("cycle_start_button", 0.020, -0.460, 0.015, 0.004),
            build_pendant_button("feed_hold_button", 0.090, -0.460, 0.015, 0.004),
            build_jog_wheel()]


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

    bpy.ops.object.camera_add(location=(3.7, -6.3, 2.9))
    cam = bpy.context.active_object
    cam.data.lens = 50
    target = bpy.data.objects.new("CameraTarget", None)
    target.location = (0.0, -0.15, 1.28)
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
