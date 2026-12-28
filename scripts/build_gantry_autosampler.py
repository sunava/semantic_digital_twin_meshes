"""Build object #185, the gantry autosampler, in objects/laboratory/gantry_autosampler/.

    blender --background --factory-startup --python scripts/build_gantry_autosampler.py

See laboratory_model.py for the outputs and options. The model follows a real instrument: its dimensions were measured in two
photos of it, with the cameras fitted to the known length of the beam and to points seen in both. All dimensions are metres.
Parts, collisions and frames are written in the coordinates of the assembled object and moved into their link frames at the
end (ORIGIN).

model.urdf is the instrument with an empty syringe adapter. with_syringe.urdf joins it with the URDF of the syringe, object
#183: the barrel sits in the adapter and the plunger follows the plunger holder. vial.urdf is one sample vial with a removable
cap. The coiled cable of the terminal is a lever on the table that follows the lift of the terminal (mimic joint), all other
cables do not move.
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_autosampler_syringe as syringe  # noqa: E402
from laboratory_model import (ALONG_NEG_Y, PALETTE, ROOT, Model, Pieces, bezier, box, build_scene, check_clearance, cut, cyl, export_glbs, extrude, finish,  # noqa: E402
                              grid_bars, inspection, lathe, lettering, path_shapes, ring, rounded_box, run, set_pose, skin, spline, studio, thread, top_text, tube, urdf,
                              world_points)

SLUG = "gantry_autosampler"
X, Z = (1, 0, 0), (0, 0, 1)
# gantry; the origin lies on the table below the centre of the beam, in line with the syringe in its home position
BEAM_X, BEAM_Y, BEAM_Z = 0.4140, (0.0394, 0.1242), (0.2378, 0.3221)
STRIPE, SLOT, RIB = (0.2580, 0.2724), (0.3001, 0.3166), 0.00305
LEGS, LEG_W, LEG_Y = (-0.3748, 0.1160), 0.0260, (0.0780, 0.1450)
FOOT_W, FOOT_Y, FOOT_TOP = 0.0296, (0.0335, 0.3450), 0.0099
ARM_Z, ARM_REAR = (0.3315, 0.3800), 0.2910
X_RANGE, Y_TRAVEL = 0.3400, 0.1800
# injection unit: centre, front and rear, underside, top
HX, HEAD_Y, HEAD_Z, TOP = -0.0024, (-0.0194, 0.0335), 0.2196, 0.6480
WINDOW, COVER_LIFT = (0.2325, 0.4330), 0.1900
# vertical slide: S is the height of the table on the slide when the needle guide is pushed up and touches the table
S = 0.2290
NEEDLE_Y, TIP = 0.0040, S - 0.0226                     # needle tip of the syringe in the home position
GUIDE_Z, GUIDE_STROKE, UPPER_RATIO = TIP - 0.0030, 0.0380, 0.63
Z_TRAVEL = 0.2030
# drawer stack with two 54-position trays in the top drawer
STACK_X, STACK_W, STACK_Y, STACK_Z = -0.1638, 0.1965, (0.0410, 0.2600), (0.0052, 0.2233)
DRAWERS = {"drawer_bottom": 0.0221, "drawer_middle": 0.0877, "drawer_top": 0.1532}     # underside of the front panel
PANEL_W, PANEL_H, PANEL_Y, DRAWER_TRAVEL = 0.1844, 0.0624, (0.0360, 0.0405), 0.2115
PLATE_Y = {"front": 0.0872, "rear": 0.1756}            # tray centres with the drawer closed
PITCH, HOLE_R, TRAY_SIZE, WELL_Z = (0.01403, 0.01338), 0.0062, (0.1278, 0.0855, 0.0225), 0.0035
TRAY_Z = DRAWERS["drawer_top"] + 0.0087
VIALS, VIAL_H = (1, 2, 10, 11), 0.0330
# injection valve: axis, needle port on top; wash station; solvent bottles
VALVE_X, VALVE_Z, PORT_Y, PORT_Z = -0.3246, 0.1570, -0.0305, 0.1790
WASH_X, WASH_TOP, WASH_Y = 0.1480, 0.1365, {"wash_port_1": -0.0595, "wash_port_2": -0.0840}
BOTTLES, SHELF_Z = ((0.1770, 0.2500), (0.1770, 0.3480)), 0.1326
TAP_D, TAP_H = Vector((math.cos(math.radians(-34)), math.sin(math.radians(-34)), 0)), 0.0080      # direction and height of the taps above the shelf
# terminal: front left corner, size, height of its top at the front and the rear
TERMINAL, T_SIZE, T_HEIGHT = (-0.2055, -0.3890), (0.1071, 0.1928), (0.0210, 0.0255)
SLOPE = math.atan2(T_HEIGHT[1] - T_HEIGHT[0], T_SIZE[1])
WHEEL, WHEEL_R, WHEEL_H = (0.0535, 0.0485), 0.0210, 0.0130

# coiled terminal cable: from the boot beside the terminal straight to a pivot on the table, in the direction COIL_D
COIL_D, COIL_L, TERMINAL_LIFT = Vector((-0.6, 0.8, 0)), 0.2800, 0.1000
BOOT = Vector((-0.2370, -0.3960, 0.0112))              # start of the boot, 35 mm long
COIL_P = Vector((*(BOOT + COIL_D * (0.0350 + COIL_L)).xy, 0.0106))
COIL_TILT = math.atan2(BOOT.z - COIL_P.z, COIL_L)
COIL_FACTOR = round((math.atan2(BOOT.z - COIL_P.z + TERMINAL_LIFT, COIL_L) - COIL_TILT) / TERMINAL_LIFT, 3)


def on_terminal(u, v, h=0.0):
    """Point on the sloping top of the terminal: u to the right and v up from its front left corner, h above the surface."""
    return Vector((TERMINAL[0] + u, TERMINAL[1] + v * math.cos(SLOPE) - h * math.sin(SLOPE), T_HEIGHT[0] + v * math.sin(SLOPE) + h * math.cos(SLOPE)))


TERMINAL_M = Matrix.Translation(on_terminal(0, 0)) @ Matrix.Rotation(SLOPE, 4, "X")
UP = tuple(TERMINAL_M.to_3x3() @ Vector(Z))
ORIGIN = {"base": (0, 0, 0), "x_carriage": (HX, 0.0850, 0.3245), "y_arm": (HX, HEAD_Y[1], sum(ARM_Z) / 2), "z_slide": (0, NEEDLE_Y, TIP), "needle_guide": (0, NEEDLE_Y, GUIDE_Z), "upper_guide": (0, NEEDLE_Y, GUIDE_Z + 0.0217),
          "plunger_holder": (0, NEEDLE_Y, S + 0.1174), "cover": (HX, -0.0159, WINDOW[0]), **{k: (STACK_X, PANEL_Y[0], z) for k, z in DRAWERS.items()}, **{f"tray_{k}": (STACK_X, y, TRAY_Z) for k, y in PLATE_Y.items()},
          "terminal": (TERMINAL[0] + T_SIZE[0] / 2, TERMINAL[1] + T_SIZE[1] / 2, 0), "terminal_cable": tuple(COIL_P), "jog_wheel": tuple(on_terminal(*WHEEL)), "select_button": tuple(on_terminal(*WHEEL))}


# ------------------------------------------------------------------------------------------ mesh helpers
def span(x, y, z, bevel=0.0):
    """Box from its limits along each axis."""
    return box(tuple((a + b) / 2 for a, b in (x, y, z)), tuple(b - a for a, b in (x, y, z)), bevel)


def slab(x, y, z):
    """Collision box from its limits along each axis."""
    return ("box", tuple((a + b) / 2 for a, b in (x, y, z)), (0, 0, 0), tuple(b - a for a, b in (x, y, z)))


def mirrored(s, a, b, centre=0.0):
    """Limits a..b on the right (s = 1) or mirrored to the left (s = -1) of a centre."""
    return tuple(sorted((centre + s * a, centre + s * b)))


def rod(x, y, r, z0, z1, edge=0.0003, seg=32):
    return lathe([(0, z0), (r - edge, z0), (r, z0 + edge), (r, z1 - edge), (r - edge, z1), (0, z1)], Matrix.Translation((x, y, 0)), seg=seg)


def along_y(x, z, r, y0, y1, edge=0.0003, seg=40):
    """Round part with its axis along Y, from y0 forward to y1 (y1 < y0)."""
    return lathe([(0, 0), (r - edge, 0), (r, edge), (r, y0 - y1 - edge), (r - edge, y0 - y1), (0, y0 - y1)], Matrix.Translation((x, y0, z)) @ ALONG_NEG_Y, seg=seg)


def along_x(y, z, r, x0, x1, edge=0.0002, seg=24):
    """Round part with its axis along X, from x0 to x1."""
    return lathe([(0, 0), (r - edge, 0), (r, edge), (r, abs(x1 - x0) - edge), (r - edge, abs(x1 - x0)), (0, abs(x1 - x0))], Matrix.Translation((x0, y, z)) @ Matrix.Rotation(math.copysign(math.pi / 2, x1 - x0), 4, "Y"), seg=seg)


def turned(profile, x, y0, z, seg=48):
    """Solid turned about an axis along Y: (radius, distance in front of y0) points."""
    return lathe(profile, Matrix.Translation((x, y0, z)) @ ALONG_NEG_Y, seg=seg)


def plate_y(x, y, z, r, edge=0.0):
    """Plate with rounded corners that faces the front, from its limits along each axis; edge breaks its front edges."""
    (cx, hx), (cz, hz) = (((a + b) / 2, (b - a) / 2) for a, b in (x, z))
    rows = [(hx - edge, hz - edge, r, y[0]), (hx, hz, r, y[0] + edge)] if edge else [(hx, hz, r, y[0])]
    bm = rounded_box([*rows, (hx, hz, r, y[1])], 6)
    return finish(bm, Matrix(((1, 0, 0, cx), (0, 0, 1, 0), (0, 1, 0, cz), (0, 0, 0, 1))))


def ribs(p, q, depth, pitch=RIB):
    """Outline points from p to q with fine grooves on the left of the way (on the right for a negative depth)."""
    p, q = Vector(p), Vector(q)
    length = (q - p).length
    u = (q - p) / length
    n, count = Vector((-u.y, u.x)) * depth, int(length / pitch)
    first = (length - count * pitch) / 2
    out = [p]
    for i in range(count):
        s = first + i * pitch
        out += [p + u * (s + 0.30 * pitch), p + u * (s + 0.50 * pitch) + n, p + u * (s + 0.70 * pitch) + n, p + u * (s + 0.90 * pitch)]
    return [tuple(v) for v in out] + [tuple(q)]


def rounded(corners, n=6):
    """Outline through (a, b, radius) corners that are right angles."""
    out = []
    for i, (a, b, r) in enumerate(corners):
        c = Vector((a, b))
        if not r:
            out.append((a, b))
            continue
        d1, d2 = ((Vector(corners[(i + k) % len(corners)][:2]) - c).normalized() for k in (-1, 1))
        out += [tuple(c + r * (d1 + d2) - r * (d2 * math.cos(math.pi / 2 * k / n) + d1 * math.sin(math.pi / 2 * k / n))) for k in range(n + 1)]
    return out


def merge(parts):
    out = bmesh.new()
    for bm in parts:
        me = bpy.data.meshes.new("merge")
        bm.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm.free()
    return out


def moved(plist, offset):
    for _, bm, _ in plist:
        bm.transform(Matrix.Translation(offset))
    return plist


FACING = {"rear": Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))), "front_up": Matrix(((0, -1, 0), (0, 0, -1), (1, 0, 0)))}      # text on the rear; text on the front that is read upward


def facing(name, x, y, z):
    return Matrix.Translation((x, y, z)) @ FACING[name].to_4x4()


# ------------------------------------------------------------------------------------------ base
def beam_profile():
    """(y, z) cross section of the beam: ribbed front with a plain band for the stripe, slot for the carriage in the rear."""
    (y0, y1), (z0, z1) = BEAM_Y, BEAM_Z
    front = ribs((y0, z0 + 0.0025), (y0, STRIPE[0] - 0.0010), -0.0007) + ribs((y0, STRIPE[1] + 0.0010), (y0, z1 - 0.0055), -0.0007)
    return [(y0 + 0.0020, z0), *front, (y0 + 0.0035, z1), (y1 - 0.0020, z1), (y1, z1 - 0.0020), (y1, SLOT[1]), (y1 - 0.0140, SLOT[1]), (y1 - 0.0140, SLOT[0]), (y1, SLOT[0]), (y1, z0 + 0.0020), (y1 - 0.0020, z0)]


def end_cap(s):
    """Cap on the left (s = -1) or right end of the beam."""
    (y0, y1), (z0, z1) = BEAM_Y, BEAM_Z
    e, x = 0.0004, s * (BEAM_X - 0.0150)

    def outline(d):
        return [(y0 - e + d, z0 - e + d), (y0 - e + d, z1 - 0.0050 - d / 2), (y0 + 0.0038 + d / 2, z1 + e - d), (y1 + e - d, z1 + e - d), (y1 + e - d, z0 - e + d)]
    return skin([[(px, y, z) for y, z in outline(d)] for px, d in ((x, 0.0), (s * (BEAM_X - 0.0014), 0.0), (s * BEAM_X, 0.0014))])


CONNECTORS = {"AUX 1": 0.2437, "AUX 2": 0.2000, "INTERFACE 1": -0.0808, "INTERFACE 2": -0.1316, "POWER": -0.2519, "BUS": -0.3124, "SER 3": -0.3350, "SER 2": -0.3568, "SER 1": -0.3830}
PORTS_Z = 0.2576


def rear_panels():
    """Connector panels on the rear of the beam."""
    y = BEAM_Y[1]
    out = []
    for x0, x1 in ((-0.3985, -0.1855), (-0.1845, 0.2900), (0.2910, 0.3985)):
        out.append(("ivory", span((x0, x1), (y - 0.0003, y + 0.0006), (0.2400, 0.2800)), True))
        out += [("steel", along_y(x, z, 0.0016, y + 0.0009, y + 0.0003, 0.0002, 16), False) for x in (x0 + 0.0060, x1 - 0.0060) for z in (0.2440, 0.2760)]
    for name, x in CONNECTORS.items():
        wide = {"AUX": 0.0120, "INT": 0.0150, "SER": 0.0075, "BUS": 0.0060}.get(name[:3], 0.0)
        if name == "POWER":
            out.append(("black", along_y(x, PORTS_Z, 0.0062, y + 0.0030, y, 0.0004), True))
        else:
            out += [("steel", span((x - wide - 0.0020, x + wide + 0.0020), (y, y + 0.0012), (PORTS_Z - 0.0062, PORTS_Z + 0.0062), 0.0003), True), ("black", span((x - wide, x + wide), (y, y + 0.0030), (PORTS_Z - 0.0042, PORTS_Z + 0.0042), 0.0008), True)]
        out.append(("black", lettering(name, 0.0032, facing("rear", x, y + 0.00066, 0.2690)), False))
    return out


def clamp(x, z, y=(0.0450, 0.0850)):
    """Clamp that holds a part in the grooves under the beam."""
    (x0, x1), c = x, sum(x) / 2
    return [("ivory", span((x0, x1), y, (z, BEAM_Z[0] + 0.0004), 0.0006), True), ("black", span((c - 0.0052, c + 0.0052), (y[0] - 0.0001, y[0] + 0.0010), (z + 0.0042, BEAM_Z[0] - 0.0004)), False),
            ("ivory", span((c - 0.0047, c + 0.0047), (y[0] - 0.0002, y[0] + 0.0010), (z + 0.0047, BEAM_Z[0] - 0.0004)), False)]


def base():
    y0 = BEAM_Y[0]
    out = [("cream", extrude(beam_profile(), -BEAM_X + 0.0150, BEAM_X - 0.0150, "X"), True), ("teal", span((-BEAM_X + 0.0150, BEAM_X - 0.0150), (y0 - 0.0002, y0 + 0.0010), STRIPE), True)]
    out += [("ivory", end_cap(s), True) for s in (-1, 1)] + rear_panels()
    for x in LEGS:
        x0, x1 = x - LEG_W / 2, x + LEG_W / 2
        front = ribs((x0 + 0.0008, LEG_Y[0]), (x1 - 0.0008, LEG_Y[0]), 0.0005)
        out += [("ivory", extrude([(x0, LEG_Y[0] + 0.0008), *front, (x1, LEG_Y[0] + 0.0008), (x1, LEG_Y[1]), (x0, LEG_Y[1])], FOOT_TOP - 0.0004, BEAM_Z[0] + 0.0004, "Z"), True),
                ("ivory", span((x - FOOT_W / 2, x + FOOT_W / 2), FOOT_Y, (0.0010, FOOT_TOP), 0.0007), True), ("black", span((x - 0.0110, x + 0.0110), (FOOT_Y[0] + 0.0030, FOOT_Y[1] - 0.0030), (0.0, 0.0012)), True)]
    return out + stack() + valve() + wash() + base_cables()


# name: material, radius, points; they end in plugs on the rear of the beam
CABLES = {
    "terminal": ("coil", 0.0025, "SER 3", [COIL_P, (-0.4360, -0.1160, 0.0075), (-0.4430, -0.0600, 0.0032), (-0.4440, 0.0400, 0.0030), (-0.4400, 0.1300, 0.0030), (-0.4240, 0.2000, 0.0080), (-0.3930, 0.2280, 0.0700), (-0.3570, 0.2130, 0.1950), (-0.3370, 0.1880, 0.2480), (-0.3350, 0.1680, 0.2576), (-0.3350, 0.1480, 0.2576)]),
    "valve": ("black", 0.0022, "AUX 1", [(-0.3257, 0.1560, 0.1490), (-0.3257, 0.1780, 0.1490), (-0.3220, 0.2020, 0.1700), (-0.3100, 0.2080, 0.2150), (-0.2850, 0.1960, 0.2440), (-0.2300, 0.1860, 0.2470), (-0.1500, 0.1820, 0.2430), (-0.0400, 0.1780, 0.2260), (0.1000, 0.1780, 0.2100), (0.2000, 0.1820, 0.2200), (0.2400, 0.1840, 0.2480), (0.2437, 0.1680, 0.2576), (0.2437, 0.1480, 0.2576)]),
    "power": ("black", 0.0022, "POWER", [(-0.0160, 0.2300, 0.0200), (-0.0330, 0.2320, 0.0240), (-0.0440, 0.2400, 0.0800), (-0.0500, 0.2360, 0.1900), (-0.0800, 0.2260, 0.2420), (-0.1500, 0.2160, 0.2500), (-0.2250, 0.2050, 0.2520), (-0.2500, 0.1880, 0.2570), (-0.2519, 0.1680, 0.2576), (-0.2519, 0.1480, 0.2576)]),
    "wash": ("grey", 0.0042, "INTERFACE 2", None),
    "mains": ("black", 0.0030, None, [(0.0180, 0.3360, 0.0200), (0.0190, 0.3520, 0.0190), (0.0300, 0.3720, 0.0080), (0.0500, 0.3860, 0.0034), (0.0720, 0.4060, 0.0050), (0.0760, 0.4300, 0.0150), (0.0800, 0.4420, 0.0180), (0.0940, 0.4460, 0.0180)]),
}


def wash_cable():
    """Points of the thick cable of the wash station: from its plug over the table to an upright coil and up behind the beam."""
    turns = [(i, 0.0480 - 0.0075 * i / 8) for i in range(19)]
    loops = [(0.3480 - r + r * math.cos(math.pi * i / 4), 0.2480 + 0.0095 * i / 8, 0.0535 + r * math.sin(math.pi * i / 4)) for i, r in turns]
    return [(0.1960, -0.0750, 0.0590), (0.2080, -0.0752, 0.0585), (0.2620, -0.0450, 0.0300), (0.3300, 0.0150, 0.0080), (0.3860, 0.0850, 0.0045), (0.4040, 0.1500, 0.0060), (0.3920, 0.2050, 0.0170), (0.3650, 0.2380, 0.0330), *loops,
            (0.2900, 0.2720, 0.1180), (0.2680, 0.2500, 0.1600), (0.2430, 0.2050, 0.1900), (0.2100, 0.1720, 0.2030), (0.1600, 0.1610, 0.2060), (0.0900, 0.1600, 0.1980), (-0.0200, 0.1600, 0.2060), (-0.1000, 0.1640, 0.2360), (-0.1300, 0.1780, 0.2540), (-0.1316, 0.1680, 0.2576), (-0.1316, 0.1480, 0.2576)]


CABLES["wash"] = (*CABLES["wash"][:3], wash_cable())


def cable_path(name):
    """Smooth path of a resting cable that never dips below the table."""
    _, r, _, points = CABLES[name]
    return [Vector((q.x, q.y, max(q.z, r + 0.0003))) for q in spline(points)]


def plug(x, y, z, r, length, mat="black"):
    """Round plug that points forward into a rear face at y, with its strain relief."""
    m = Matrix.Translation((x, y, z)) @ ALONG_NEG_Y.inverted()
    return [(mat, lathe([(0, 0), (r, 0), (r, length - 0.0050), (r * 0.8, length - 0.0040), (r * 0.8, length), (0, length)], m, seg=32), True), (mat, lathe([(0, length - 0.0005), (0.0050, length - 0.0005), (0.0044, length + 0.0080), (0, length + 0.0080)], m, seg=20), True)]


def base_cables():
    """Cables of the terminal, the valve drive and the wash station, and the power supply with its mains lead."""
    out = [(mat, tube(cable_path(name), r, 10), True) for name, (mat, r, _, _) in CABLES.items()]
    for _, _, port, _ in CABLES.values():
        if port:
            out += plug(CONNECTORS[port], BEAM_Y[1] + 0.0020, PORTS_Z, 0.0070, 0.0170)
    out += plug(-0.3257, 0.1390, 0.1490, 0.0070, 0.0150)
    out.append(("coil", lathe([(0.0036 * math.sin(math.pi * i / 12), 0.0036 * math.cos(math.pi * i / 12)) for i in range(13)], Matrix.Translation(COIL_P), seg=20), True))      # end of the resting cable
    # power supply
    out += [("ivory", span((-0.0170, 0.0530), (0.2000, 0.3400), (0.0015, 0.0420), 0.0030), True), ("black", span((0.0050, 0.0310), (0.3390, 0.3460), (0.0100, 0.0300), 0.0010), True)]
    out += [("black", rod(x, y, 0.0050, 0.0, 0.0020), True) for x in (-0.0060, 0.0420) for y in (0.2120, 0.3280)]
    m = Matrix.Translation((0.0900, 0.4460, 0.0180)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    out.append(("black", lathe([(0, 0), (0.0060, 0), (0.0080, 0.0100), (0.0165, 0.0180), (0.0178, 0.0200), (0.0178, 0.0340), (0.0170, 0.0348), (0, 0.0348)], m, seg=48), True))
    return out + [("steel", lathe([(0, 0.0340), (0.0024, 0.0340), (0.0024, 0.0525), (0.0016, 0.0538), (0, 0.0538)], m @ Matrix.Translation((0, s * 0.0095, 0)), seg=20), True) for s in (-1, 1)]


# The coil: distances along its axis from the pivot on the table (first turn, last turn, end inside the boot), radius and number of turns.
COIL_SPAN, COIL_END, COIL_R, COIL_PITCH = (0.0400, 0.2580), COIL_L + 0.0220, 0.0077, 0.0056
COIL_TURNS = round((COIL_SPAN[1] - COIL_SPAN[0]) / COIL_PITCH)


def coil_axis():
    """Direction of the coil from the pivot to the terminal."""
    return (-COIL_D * math.cos(COIL_TILT) + Vector((0, 0, math.sin(COIL_TILT)))).normalized()


def coil():
    """The part of the terminal cable that rises with the terminal: straight ends and a tight coil, from the pivot on."""
    u = coil_axis()
    v, r, (a, b), step = u.cross(Vector(Z)).normalized(), COIL_R, COIL_SPAN, 16
    w, n = u.cross(v), COIL_TURNS * step
    path = [COIL_P + u * (a * i / 4) for i in range(4)]
    for i in range(n + 1):
        ramp, q = min(1, i / step, (n - i) / step), 2 * math.pi * i / step
        path.append(COIL_P + u * (a + (b - a) * i / n) + (v * math.sin(q) + w * math.cos(q)) * r * ramp)
    end = COIL_END / math.cos(COIL_TILT)
    return [("coil", tube(path + [COIL_P + u * (b + (end - b) * i / 4) for i in range(1, 5)], 0.0025, 8), True)]


# Real values of the cables. The parts lists of the instrument state the lengths of the spiral cable of the terminal (700 mm, 8 wires,
# shielded), of the cable of the valve drive (760 mm), of the supply cable (2 m) and of the wash station (800 mm); the diameters were
# measured in photos. The weight is that of LiYCY 8 x 0.14 from its data sheet (5.8 mm, 56 g/m), scaled to the diameter. The stiffnesses
# are calculated from wires, insulation and sheath and hold to about a factor of 1.5.
TERMINAL_WIRE = dict(length=0.7, mass_per_length=0.042, bending_stiffness=6.8e-4)
CABLE_LENGTHS = {"valve": (0.76, 0.724), "wash": (0.8, 1.617), "power": (2.0, 0.471), "mains": (None, 0.151)}      # real and as drawn
COIL_WIRE = 1.928                                                                                                  # wire in the loose part
CABLE_ENDS = {"valve": "valve drive", "wash": "wash station", "power": "power supply", "mains": "power supply"}


def cable_values():
    """The cables of cables.json; only the coiled part of the terminal cable is loose."""
    listed = {"length": "parts list", "diameter": "photo"}
    loose = dict(anchor=f"{SLUG}_terminal_cable_anchor", outlet=f"{SLUG}_terminal_cable_outlet", length=round(COIL_END, 3),
                 coil=dict(start=COIL_SPAN[0], end=COIL_SPAN[1], turns=COIL_TURNS, radius=COIL_R, stretch_stiffness=4.4, bending_stiffness=6.6e-5),
                 color=[round(c, 3) for c in PALETTE["coil"]["color"]], replaces=[f"{SLUG}_terminal_cable"])
    out = [dict(name=f"{SLUG}_terminal_cable", connects=[f"{SLUG}_terminal", "SER 3"], diameter=2 * CABLES["terminal"][1], **TERMINAL_WIRE,
                sources=listed | {"mass_per_length": "similar cable", "bending_stiffness": "calculated"}, drawn_length=1.052, loose=loose)]
    for name, (length, drawn) in CABLE_LENGTHS.items():
        _, r, port, _ = CABLES[name]
        out.append(dict(name=f"{SLUG}_{name}_cable", connects=[CABLE_ENDS[name], port or "mains plug"], diameter=2 * r, length=length, sources=listed if length else {"diameter": "photo"}, drawn_length=drawn))
    return out


def terminal_lead():
    """The cable leaves the front of the terminal near its left end and turns back to the boot."""
    x, y = TERMINAL[0] + 0.0150, TERMINAL[1]
    return [(x, y + 0.0020, 0.0090), (x, y - 0.0100, 0.0092), (x - 0.0060, y - 0.0230, 0.0098), (x - 0.0190, y - 0.0290, 0.0106), (x - 0.0340, y - 0.0240, 0.0112), tuple(BOOT), tuple(BOOT + COIL_D * 0.0080)]


def stack():
    """Cabinet of the drawers, clamped to the underside of the beam; it does not touch the table."""
    x0, x1 = STACK_X - STACK_W / 2, STACK_X + STACK_W / 2
    (y0, y1), (z0, z1), half = STACK_Y, STACK_Z, 0.0680
    front = cut(plate_y((x0, x1), (y0, y0 + 0.0050), (z0, z1), 0.0030), merge([plate_y((STACK_X - half, STACK_X + half), (y0 - 0.0050, y0 + 0.0100), (p + 0.0015, p + 0.0613), 0.0040) for p in DRAWERS.values()]))
    out = [("white", front, True), ("white", span((x0 + 0.0020, x1 - 0.0010), (0.0440, 0.0560), (z1 - 0.0010, 0.2340), 0.0008), True), ("white", span((x0 + 0.0004, x1 - 0.0004), (y1 - 0.0020, y1), (z0 + 0.0004, z1 - 0.0004)), True)]
    out += [("white", span(mirrored(s, STACK_W / 2 - 0.0024, STACK_W / 2 - 0.0004, STACK_X), (y0 + 0.0045, y1 - 0.0015), (z0 + 0.0004, z1 - 0.0004)), True) for s in (-1, 1)]
    out += [("white", span((x0 + 0.0010, x1 - 0.0010), (y0 + 0.0045, y1 - 0.0015), z), True) for z in ((z0 + 0.0004, z0 + 0.0024), (z1 - 0.0024, z1 - 0.0004))]
    for p in DRAWERS.values():                         # steel tunnels
        out += [("mechanism", span((STACK_X - half - 0.0010, STACK_X + half + 0.0010), (y0 + 0.0045, y1 - 0.0030), z), True) for z in ((p + 0.0005, p + 0.0015), (p + 0.0613, p + 0.0623))]
        out += [("mechanism", span(mirrored(s, half, half + 0.0010, STACK_X), (y0 + 0.0045, y1 - 0.0030), (p + 0.0010, p + 0.0618)), True) for s in (-1, 1)]
        out.append(("mechanism", span((STACK_X - half, STACK_X + half), (y1 - 0.0040, y1 - 0.0030), (p + 0.0010, p + 0.0618)), True))
        out += [("mechanism", along_y(STACK_X + s * 0.0725, p + dz, 0.0032, y0 + 0.0010, y0 - 0.0001, 0.0001, 24), False) for s in (-1, 1) for dz in (0.0045, 0.0560)]
    return out + clamp((x0 - 0.0190, x0 + 0.0004), 0.2195, (0.0450, 0.0700)) + clamp((x1 - 0.0004, x1 + 0.0195), 0.2195, (0.0450, 0.0700))


# angle on the valve (clockwise from the needle port, seen from the front) of the ports with a fitting
FITTINGS = {"loop_start": 150, "line_2": 210, "line_1": 270, "loop_end": 330}


def fitting(angle):
    """Start and direction of the capillary that leaves a fitting of the valve."""
    a, tilt = math.radians(angle), math.radians(35)
    radial = Vector((math.sin(a), 0, math.cos(a)))
    d = radial * math.sin(tilt) + Vector((0, -1, 0)) * math.cos(tilt)
    return Vector((VALVE_X, -0.0350, VALVE_Z)) + radial * 0.0078, d


def fluted_ring(x, y0, z):
    """Black clamping ring of the valve with a scalloped edge."""
    n, per = 18, 8
    wave = [1 - 0.045 * max(0.0, math.cos(2 * math.pi * i / per)) for i in range(per)] * n
    rows = [(0.0160, 0.0410, 0), (0.0188, 0.0410, 1), (0.0194, 0.0416, 1), (0.0194, 0.0558, 1), (0.0184, 0.0570, 0), (0.0152, 0.0618, 0), (0.0140, 0.0618, 0)]
    place = lambda r, w, i: (r * (wave[i] if w else 1) * math.sin(2 * math.pi * i / (n * per)), r * (wave[i] if w else 1) * math.cos(2 * math.pi * i / (n * per)))
    return finish(skin([[(*place(r, w, i), d) for i in range(n * per)] for r, d, w in rows]), Matrix.Translation((x, y0, z)) @ ALONG_NEG_Y)


def valve():
    """Valve drive with a six-port injection valve; the needle port is on top."""
    x, z, y0 = VALVE_X, VALVE_Z, 0.0370
    box_x = (-0.3558, -0.2955)
    out = [("petrol", span(box_x, (y0, 0.1400), (0.1318, 0.2116), 0.0008), True), ("petrol", span(box_x, (y0, 0.1400), (0.2119, 0.2171), 0.0006), True)]
    out += clamp((-0.3325, -0.3095), 0.2168, (0.0560, 0.0980))
    out += [("steel", rod(sx, sy, 0.0032, 0.2165, 0.2177, 0.0003, 24), True) for sx in (-0.3475, -0.3035) for sy in (0.0460, 0.1310)] + [("steel", along_x(0.0460, 0.1980, 0.0030, -0.2957, -0.2943), True), ("black", along_y(-0.3008, 0.1395, 0.0020, y0 + 0.0002, y0 - 0.0001, 0.00005, 16), False)]
    # flange, shaft housing, clamping ring and steel valve head with four recessed screws
    out += [("steel", turned([(0, 0), (0.0217, 0), (0.0220, 0.0003), (0.0220, 0.0017), (0.0217, 0.0020), (0.0163, 0.0020), (0.0163, 0.0195), (0.0158, 0.0198), (0.0158, 0.0204), (0.0163, 0.0207), (0.0163, 0.0418), (0, 0.0418)], x, y0, z, 72), True), ("black", fluted_ring(x, y0, z), True)]
    head = turned([(0, 0.0610), (0.0135, 0.0610), (0.0135, 0.0642), (0.0131, 0.0644), (0.0131, 0.0650), (0.0135, 0.0652), (0.0135, 0.0712), (0.0130, 0.0717), (0.0046, 0.0775), (0, 0.0775)], x, y0, z, 72)
    screws = [(x + 0.0098 * math.sin(a), z + 0.0098 * math.cos(a)) for a in (math.pi / 4 + math.pi / 2 * i for i in range(4))]
    out.append(("steel", cut(head, merge([along_y(sx, sz, 0.0026, -0.0300, -0.0450, 0.0, 28) for sx, sz in screws])), True))
    out += [("black", cut(along_y(sx, sz, 0.0024, -0.0295, -0.0325, 0.0003, 28), turned([(0, 0), (0.0013, 0), (0.0013, 0.0020), (0, 0.0020)], sx, -0.0315, sz, 6)), True) for sx, sz in screws]
    for a in (90, *FITTINGS.values()):
        p, d = fitting(a)
        m = Matrix.Translation(p) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        if a == 90:                                    # open port
            out.append(("black", lathe([(0, 0.0010), (0.0013, 0.0010), (0.0013, 0.0021), (0, 0.0021)], m, seg=20), False))
            continue
        out += [("steel", lathe([(0, 0), (0.0021, 0), (0.0021, 0.0075), (0, 0.0075)], m, seg=20), True), ("steel", finish(thread(0.0021, 0.0024, 0.0018, 0.0008, 6.5, 0.0004, 24), m), True),
                ("steel", lathe([(0, 0.0070), (0.0039, 0.0070), (0.0042, 0.0073), (0.0042, 0.0117), (0.0039, 0.0120), (0, 0.0120)], m, seg=6), True)]
    # two guide pins with slotted ends
    for sx in (-0.3475, -0.3010):
        out += [("steel", along_y(sx, 0.1828, 0.0028, y0 + 0.0010, -0.0135, 0.0005, 24), True), ("black", span((sx - 0.0020, sx + 0.0020), (-0.01355, -0.0130), (0.1825, 0.1831)), False)]
    # needle port: a knurled dish with a narrow funnel on a stem
    m, top = Matrix.Translation((x, PORT_Y, 0)), PORT_Z
    out.append(("steel", lathe([(0.0005, z + 0.0080), (0.0023, z + 0.0080), (0.0023, top - 0.0095), (0.0019, top - 0.0090), (0.0019, top - 0.0062), (0.0030, top - 0.0045), (0.0070, top - 0.0036), (0.0072, top - 0.0033), (0.0072, top - 0.0003), (0.0069, top),
                                   (0.0060, top), (0.0056, top - 0.0008), (0.0026, top - 0.0010), (0.0024, top - 0.0006), (0.0016, top - 0.0006), (0.0005, top - 0.0026)], m, seg=48), True))
    out += [("steel", box((0.0072, 0, top - 0.0018), (0.0005, 0.0006, 0.0028), 0, m @ Matrix.Rotation(2 * math.pi * i / 40, 4, "Z")), True) for i in range(40)]
    return out + capillaries()


UNION = Vector((-0.2738, -0.0838, 0.0372))


def capillaries():
    """Sample loop between two ports, and two lines that end in a union, as they hang in the photos."""
    ends = {k: (p + d * 0.0117, d) for k, (p, d) in ((k, fitting(a)) for k, a in FITTINGS.items())}
    first = lambda k, by: [ends[k][0], ends[k][0] + ends[k][1] * by]
    turns = [(-0.3020 - 0.0125 * t / (2 * math.pi), -0.0665 - 0.0105 * math.sin(t), 0.1335 + 0.0050 * t / (2 * math.pi) - 0.0105 * math.cos(t)) for t in (math.pi * (0.25 + i / 8) for i in range(35))]
    paths = [[*first("loop_start", 0.0060), (-0.3125, -0.0560, 0.1300), (-0.3070, -0.0665, 0.1245), *turns, (-0.3352, -0.0750, 0.1590), (-0.3365, -0.0640, 0.1720), *first("loop_end", 0.0070)[::-1]],
             [*first("line_1", 0.0080), (-0.3600, -0.0500, 0.1440), (-0.3680, -0.0480, 0.1300), (-0.3630, -0.0465, 0.1190), (-0.3504, -0.0457, 0.1125), (-0.3332, -0.0420, 0.0990), (-0.3160, -0.0418, 0.0795), (-0.3040, -0.0520, 0.0697), (-0.2900, -0.0714, 0.0685), (-0.2802, -0.0827, 0.0600), (-0.2760, -0.0850, 0.0480), UNION + Vector((-0.0016, -0.0008, 0))],
             [*first("line_2", 0.0060), (-0.3345, -0.0530, 0.1290), (-0.3293, -0.0515, 0.1200), (-0.3197, -0.0470, 0.1035), (-0.3078, -0.0451, 0.0880), (-0.2957, -0.0475, 0.0750), (-0.2830, -0.0530, 0.0610), (-0.2745, -0.0660, 0.0520), (-0.2725, -0.0790, 0.0470), UNION + Vector((0.0016, 0.0010, 0))]]
    out = [("steel", tube(spline(p, 8), 0.0008, 8), True) for p in paths]
    # union with a capped stub and a loose fitting
    m = Matrix.Translation(UNION) @ Vector((0.25, -0.85, 0.45)).to_track_quat("Z", "Y").to_matrix().to_4x4()
    body = cut(lathe([(0, -0.0042), (0.0062, -0.0042), (0.0066, -0.0038), (0.0066, 0.0038), (0.0062, 0.0042), (0, 0.0042)], m, seg=40), merge([box((s * 0.0075, 0, 0), (0.0050, 0.0160, 0.0120), 0, m) for s in (-1, 1)]))
    out.append(("steel", body, True))
    tip, root, end = Vector((-0.2715, -0.0745, 0.0150)), Vector((-0.2851, -0.0818, 0.0160)), Vector((-0.2985, -0.0740, 0.0066))
    down = lambda p: Matrix.Translation(UNION) @ (p - UNION).to_track_quat("Z", "Y").to_matrix().to_4x4()
    out += [("steel", lathe([(0, 0.0020), (0.0023, 0.0020), (0.0023, 0.0090), (0.0010, 0.0125), (0.0006, 0.0128), (0.0006, (tip - UNION).length), (0, (tip - UNION).length)], down(tip), seg=20), True), ("steel", tube([UNION, root], 0.0008, 8), True)]
    m = Matrix.Translation(root) @ (end - root).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return out + [("steel", lathe([(0, -0.0030), (0.0039, -0.0030), (0.0042, -0.0027), (0.0042, 0.0022), (0.0039, 0.0025), (0, 0.0025)], m, seg=6), True), ("steel", lathe([(0, 0.0020), (0.0023, 0.0020), (0.0023, 0.0100), (0.0019, 0.0110), (0.0008, 0.0150), (0.0008, 0.0170), (0, 0.0170)], m, seg=20), True)]


def bottle(x, y, z):
    """500 ml solvent bottle with a tap at its foot that points forward to the right."""
    m = Matrix.Translation((x, y, z))
    outer = [(0, 0.0015), (0.0340, 0.0015), (0.0380, 0.0), (0.0412, 0.0010), (0.0427, 0.0038), (0.0430, 0.0065), *bezier((0.0430, 0.1080), (0.0430, 0.1350), (0.0210, 0.1290), (0.0205, 0.1500), 12), (0.0232, 0.1508), (0.0235, 0.1516), (0.0232, 0.1524), (0.0205, 0.1532), (0.0205, 0.1755)]
    inner = [(0.0175, 0.1755), *bezier((0.0175, 0.1500), (0.0180, 0.1270), (0.0405, 0.1330), (0.0405, 0.1075), 12), (0.0405, 0.0075), (0.0385, 0.0045), (0.0340, 0.0035), (0, 0.0035)]
    out = [("glass", lathe(outer + inner, m, seg=64), True), ("blue", lathe([(0, 0.1762), (0.0205, 0.1762), (0.0208, 0.1610), (0.0265, 0.1610), (0.0268, 0.1615), (0.0268, 0.1800), (0.0258, 0.1810), (0, 0.1810)], m, seg=64), True)]
    out += [("blue", box((0.0268, 0, 0.1712), (0.0010, 0.0014, 0.0180), 0.0003, m @ Matrix.Rotation(2 * math.pi * i / 48, 4, "Z")), True) for i in range(48)]
    turn = Matrix.Rotation(math.atan2(TAP_D.y, TAP_D.x), 4, "Z")
    tap = m @ Matrix.Translation((0, 0, TAP_H)) @ turn @ Matrix.Rotation(math.pi / 2, 4, "Y")
    out += [("glass", lathe([(0.0036, 0.0418), (0.0055, 0.0418), (0.0055, 0.0560), (0.0036, 0.0560)], tap, seg=32), True), ("natural", lathe([(0, 0.0500), (0.0068, 0.0500), (0.0073, 0.0506), (0.0073, 0.0655), (0.0068, 0.0660), (0, 0.0660)], tap, seg=10), True),
            ("white", lathe([(0, 0.0655), (0.0074, 0.0655), (0.0080, 0.0662), (0.0080, 0.0860), (0.0074, 0.0867), (0.0032, 0.0867), (0.0030, 0.0960), (0, 0.0960)], tap, seg=32), True), ("black", lathe([(0, 0.0925), (0.0036, 0.0925), (0.0036, 0.1100), (0, 0.1100)], tap, seg=24), True)]
    lever = m @ Matrix.Translation((0, 0, TAP_H)) @ turn @ Matrix.Translation((0.0762, 0, 0))
    return out + [("mechanism", lathe([(0, 0.0070), (0.0036, 0.0070), (0.0036, 0.0095), (0, 0.0095)], lever, seg=20), True), ("mechanism", box((0, 0, 0.0131), (0.0106, 0.0106, 0.0080), 0.0008, lever), True), ("mechanism", box((0, 0.0140, 0.0140), (0.0050, 0.0200, 0.0026), 0.0006, lever), True)]


HOSES = (((0.2900, 0.1500, 0.1170), (0.2820, 0.1100, 0.0854), (0.2542, 0.0600, 0.0600), (0.2030, 0.0100, 0.0420), (0.1600, -0.0250, 0.0400), (0.1300, -0.0420, 0.0450)),
         ((0.2950, 0.2300, 0.1360), (0.3086, 0.1700, 0.1099), (0.3040, 0.1200, 0.0715), (0.2785, 0.0700, 0.0430), (0.2307, 0.0200, 0.0300), (0.1750, -0.0150, 0.0270), (0.1300, -0.0300, 0.0360)))      # hoses of the front and the rear bottle
POSTS = [(x + s * 0.0487, y - 0.0185) for x, y in BOTTLES for s in (-1, 1)]


def tap_end(x, y):
    """End of the hose sleeve on the tap of a bottle."""
    return Vector((x, y, SHELF_Z + TAP_H)) + TAP_D * 0.1100


def wash():
    """Wash station with two ports, its solenoid valves, and the solvent bottles behind the beam."""
    x, top = WASH_X, WASH_TOP
    block = extrude([(-0.1310, 0.1039), (-0.1310, 0.1296), (-0.0262, 0.1296), (-0.0262, 0.1214), (0.0145, 0.1214), (0.0145, 0.1039)], x - 0.0140, x + 0.0140, "X")
    skirt = extrude([(x + a, b) for a, b in ((-0.0095, -0.1290), (0.0095, -0.1290), (0.0095, -0.1240), (0.0130, -0.1200), (0.0130, -0.0330), (0.0095, -0.0290), (0.0095, -0.0262), (-0.0095, -0.0262), (-0.0095, -0.0290), (-0.0130, -0.0330), (-0.0130, -0.1200), (-0.0095, -0.1240))], 0.1294, 0.1332, "Z")
    body = extrude([(x + a, b) for a, b in ((-0.0115, -0.1075), (0.0115, -0.1075), (0.0115, -0.0455), (-0.0115, -0.0455))], 0.1330, top, "Z")
    wells = lambda: merge([lathe([(0, 0.1080), (0.0030, 0.1080), (0.0030, top - 0.0040), (0.0045, top + 0.0010), (0, top + 0.0010)], Matrix.Translation((x, y, 0)), seg=32) for y in WASH_Y.values()])
    out = [("natural", cut(bm, wells()), True) for bm in (block, skirt, body)]
    out += [("natural", lathe([(0.0062, top - 0.0004), (0.0066, top - 0.0004), (0.0066, top + 0.0003), (0.0062, top + 0.0003)], Matrix.Translation((x, y, 0)), seg=40), False) for y in WASH_Y.values()]
    for y in (-0.1180, -0.0360):                       # thumb screws
        out += [("steel", rod(x, y, 0.0068, 0.1331, 0.1386, 0.0006, 40), True)] + [("steel", box((0.0068, 0, 0.1358), (0.0005, 0.0006, 0.0040), 0, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(2 * math.pi * i / 36, 4, "Z")), True) for i in range(36)]
    # holder: clamp, bar and shelves
    out += clamp((x - 0.0160, x + 0.0055), 0.2195) + [("ivory", span((x - 0.0043, x + 0.0037), (0.0620, 0.1080), (0.1290, 0.2200), 0.0004), True), ("ivory", span((x - 0.0145, x + 0.0140), (-0.0260, 0.2900), (0.1216, 0.1296), 0.0005), True),
                                                      ("ivory", span((0.1230, 0.2310), (0.1980, 0.3940), (0.1294, SHELF_Z), 0.0005), True)]
    for px, py in POSTS:                               # posts with rubber caps around the bottles
        out += [("grey", rod(px, py, 0.0033, SHELF_Z - 0.0002, 0.1800), True), ("black", lathe([(0, 0.1775), (0.0046, 0.1775), (0.0051, 0.1785), (0.0051, 0.1905), (0.0042, 0.1922), (0, 0.1925)], Matrix.Translation((px, py, 0)), seg=32), True)]
    # valves under the block
    out += [("steel", rod(x + sx * 0.0100, y, 0.0033, 0.0745, 0.1042, 0.0002, 20), True) for sx in (-1, 1) for y in (-0.0990, -0.0550)] + [("steel", span((x - 0.0150, x + 0.0150), (-0.1040, -0.0500), (0.0738, 0.0750), 0.0003), True)]
    for y in (-0.0920, -0.0680):
        out += [("white", rod(x, y, 0.0102, 0.0560, 0.0740, 0.0004, 40), True), ("black", lathe([(0, 0.0305), (0.0092, 0.0305), (0.0104, 0.0320), (0.0104, 0.0562), (0, 0.0562)], Matrix.Translation((x, y, 0)), seg=48), True),
                ("aqua", lathe([(0.0105, 0.0350), (0.01054, 0.0350), (0.01054, 0.0530), (0.0105, 0.0530)], Matrix.Translation((x, y, 0)), seg=48), False), ("print", lathe([(0.01052, 0.0385), (0.01058, 0.0385), (0.01058, 0.0485), (0.01052, 0.0485)], Matrix.Translation((x, y, 0)), seg=48), False)]
        out += [("clear_pp", lathe([(0.0030, 0.0750), (0.0045, 0.0750), (0.0045, 0.1041), (0.0030, 0.1041)], Matrix.Translation((x, y, 0)), seg=24), True), ("white", along_x(y, 0.0650, 0.0036, x - 0.0090, x - 0.0190), True), ("black", along_x(y, 0.0650, 0.0045, x - 0.0180, x - 0.0400, 0.0006), True)]
    # plug of the thick cable
    turn = Matrix.Translation((x + 0.0080, -0.0750, 0.0590)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    out.append(("black", lathe([(0, 0), (0.0075, 0), (0.0080, 0.0040), (0.0088, 0.0045), (0.0088, 0.0220), (0.0078, 0.0225), (0.0074, 0.0350), (0.0056, 0.0380), (0.0050, 0.0480), (0, 0.0480)], turn, seg=40), True))
    for b, y, path in zip(BOTTLES, (-0.0920, -0.0680), HOSES):
        out += bottle(*b, SHELF_Z)
        p = tap_end(*b)
        out.append(("clear_pp", tube(spline([p, p + TAP_D * 0.0120, *path, (0.1050, y + 0.0200, 0.0560), (0.0980, y + 0.0040, 0.0645), (x - 0.0390, y, 0.0650)]), 0.0024, 10), True))
    return out


# ------------------------------------------------------------------------------------------ gantry
def carriage():
    """Carriage: it runs in the slot on the rear of the beam and carries the arm above the beam."""
    return [("ivory", span((HX - 0.0255, HX + 0.0255), (0.1256, 0.1296), (0.3000, 0.3290), 0.0005), True), ("ivory", span((HX - 0.0330, HX + 0.0330), (0.0450, 0.1296), (0.3245, 0.3290), 0.0005), True),
            ("black", span((HX - 0.0250, HX + 0.0250), (0.1120, 0.1260), (0.3030, 0.3140), 0.0005), True), ("black", span((HX - 0.0200, HX + 0.0200), (0.0480, 0.1260), (0.3288, 0.3298), 0.0002), True)]


COVER = ((-0.0390, -0.0070), (-0.0390, -0.0087), (-0.0291, HEAD_Y[0]), (0.0291, HEAD_Y[0]), (0.0390, -0.0087), (0.0390, -0.0070))      # outside of the front cover, seen from above


def arm():
    """Horizontal arm with the housing of the injection unit on its front end."""
    z_top, wall = TOP - 0.0044, [(-0.0281, -0.0169), (0.0281, -0.0169)]
    outside = [COVER[0]] + [q for a, b in zip(COVER[1:], COVER[2:-1]) for q in ribs(a, b, 0.0003)[:-1]] + [COVER[-2], COVER[-1]]
    inside = [(0.0365, -0.0070), (0.0365, -0.0077), wall[1], wall[0], (-0.0365, -0.0077), (-0.0365, -0.0070)]
    shell = extrude([(HX + a, b) for a, b in outside + inside], HEAD_Z, z_top, "Z")
    corners = [extrude([(HX + s * a, HEAD_Z + b) for a, b in ((0.0291, -0.0010), (0.0291, 0.0), (0.0390, 0.0103), (0.0400, 0.01134), (0.0400, -0.0010))], -0.0300, 0.0, "Y") for s in (-1, 1)]
    shell = cut(shell, merge([plate_y((HX - 0.0225, HX + 0.0225), (-0.0300, -0.0100), WINDOW, 0.0085), *corners]))
    roof = [(HX + a, b) for a, b in ((-0.0390, HEAD_Y[1]), *COVER[1:-1], (0.0390, HEAD_Y[1]))]
    inset = lambda d: [(HX + math.copysign(abs(a - HX) - d, a - HX), b - math.copysign(d, b)) for a, b in roof]
    out = [("ivory", shell, True), ("black", extrude(inset(0.0008), z_top - 0.0002, z_top + 0.0006, "Z"), True), ("ivory", skin([[(a, b, z) for a, b in inset(d)] for z, d in ((z_top + 0.0005, 0.0), (TOP - 0.0006, 0.0), (TOP, 0.0006))]), True),
           ("ivory", span((HX - 0.0392, HX + 0.0392), (0.0322, HEAD_Y[1]), (0.2365, z_top)), True)]
    for s in (-1, 1):
        face = ribs((HX + s * 0.0426, -0.0030), (HX + s * 0.0426, 0.0330), s * 0.0003)
        side = cut(extrude([*face, (HX + s * 0.0388, 0.0330), (HX + s * 0.0388, -0.0030)], 0.2350, z_top, "Z"),
                   extrude(rounded([(-0.0030, 0.2365, 0.0085), (0.0330, 0.2365, 0), (0.0330, 0.6425, 0), (-0.0030, 0.6425, 0.0110)]), *mirrored(s, 0.0360, 0.0450, HX), "X"), "INTERSECT")
        out += [("ivory", side, True), ("teal", span(mirrored(s, 0.0422, 0.0428, HX), (0.0086, 0.0171), (0.2366, 0.6424)), True), ("black", span(mirrored(s, 0.0366, 0.0389, HX), (-0.0066, 0.0323), (0.2310, z_top)), True)]
    # arm
    (z0, z1), half = ARM_Z, 0.0375
    side = lambda s: ribs((HX + s * half, z0 + 0.0010), (HX + s * half, z1 - 0.0045), s * 0.0005)
    profile = [(HX - half + 0.0010, z0), (HX + half - 0.0010, z0), *side(1), (HX + half - 0.0045, z1), (HX - half + 0.0045, z1), *side(-1)[::-1]]
    out += [("cream", extrude(profile, HEAD_Y[1] - 0.0004, ARM_REAR - 0.0030, "Y"), True), ("ivory", span((HX - 0.0385, HX + 0.0385), (ARM_REAR - 0.0032, ARM_REAR), (0.3300, 0.3815), 0.0006), True)]
    return out + [("steel", along_y(HX + s * 0.0345, z, 0.0018, ARM_REAR + 0.0006, ARM_REAR - 0.0002, 0.0002, 16), False) for s in (-1, 1) for z in (0.3340, 0.3775)]


BARREL_AXIS = Matrix.Translation((0, NEEDLE_Y, 0))


def slide():
    """Vertical slide with the syringe adapter. The heights are those on the real slide, S is added."""
    z = lambda *h: tuple(S + a for a in h)
    rods = lambda r, z0, z1: merge([rod(x, 0.0215, r, z0, z1, 0.0001, 20) for x in (-0.0192, -0.0045, 0.0192)])
    drive = cut(span((-0.0110, 0.0110), (-0.0045, 0.0131), z(0.2270, 0.2950), 0.0008), lathe([(0, S + 0.2200), (0.0038, S + 0.2200), (0.0038, S + 0.3000), (0, S + 0.3000)], BARREL_AXIS, seg=32))
    body = cut(span((-0.0360, 0.0280), (0.0130, 0.0290), z(0.1205, 0.3050), 0.0006), span((-0.0066, 0.0046), (0.0110, 0.0155), z(0.1290, 0.3100)))
    out = [("black", body, True), ("black", span((-0.0255, 0.0245), (0.0130, 0.0168), z(0.0382, 0.1215), 0.0004), True), ("black", span((-0.0255, 0.0245), (0.0262, 0.0290), z(0.0382, 0.1215), 0.0004), True),
           ("black", cut(span((-0.0240, 0.0230), (0.0160, 0.0270), z(0.0384, 0.0430)), rods(0.0021, S + 0.0300, S + 0.0500)), True), ("black", drive, True),
           ("black", span((-0.0313, -0.0095), (-0.0080, 0.0131), z(0.1470, 0.1712), 0.0012), True)]
    out += [("steel", along_y(sx, S + sz, 0.0013, 0.0131, 0.0122, 0.0002, 16), True) for sx, sz in ((-0.0141, 0.1750), (-0.0254, 0.1440), (-0.0178, 0.1440))]
    out += [("black", span(x, (0.0160, 0.0270), z(0.0410, 0.1215)), True) for x in ((-0.0255, -0.0232), (0.0222, 0.0245))]
    # elastic cord that carries the weight of the slide, and its block
    out += [("black", tube([(-0.0264, 0.0105, S + 0.0540), (-0.0343, 0.0105, S + 0.3000)], 0.0011, 12), True), ("black", span((-0.0292, -0.0196), (0.0085, 0.0131), z(0.0398, 0.0550), 0.0006), True), ("black", span((-0.0292, -0.0250), (0.0125, 0.0240), z(0.0398, 0.0550), 0.0006), True)]
    out += [("steel", along_x(y, S + h, 0.0024, x, x + d, 0.0003, 20), True) for y, h, x, d in ((0.0100, 0.1960, -0.0358, -0.0006), (0.0205, 0.1390, -0.0358, -0.0006), (0.0210, 0.1900, 0.0278, 0.0007), (0.0210, 0.1580, 0.0278, 0.0007), (0.0210, 0.1460, 0.0278, 0.0007))]
    # adapter: plate with a cut-out for the plunger holder and ledges with a slot for the syringe, whose collar sits between the upper two
    plate = extrude([(-0.0193, S + 0.0393), (0.0193, S + 0.0393), (0.0193, S + 0.1280), (0.0087, S + 0.1280), (0.0087, S + 0.1143), (-0.0087, S + 0.1143), (-0.0087, S + 0.1280), (-0.0193, S + 0.1280)], 0.0080, 0.0129, "Y")
    slots = [lathe([(0, S + z0), (0.0046, S + z0), (0.0046, S + z1), (0, S + z1)], BARREL_AXIS, seg=40) for z0, z1 in ((0.1030, 0.1060), (0.1090, 0.1150), (0.0440, 0.0492))]
    for cutter in (lathe([(0, S + 0.1058), (0.0060, S + 0.1058), (0.0060, S + 0.1097), (0, S + 0.1097)], BARREL_AXIS, seg=40), *slots):
        plate = cut(plate, cutter)
    out.append(("adapter", plate, True))
    for z0, z1 in ((0.1097, 0.1143), (0.1030, 0.1058), (0.0440, 0.0492)):
        out += [("adapter", span(mirrored(s, 0.0046, 0.0193), (0.0035, 0.0082), z(z0, z1), 0.0003), True) for s in (-1, 1)]
    out += [("black", along_y(-0.0083, S + 0.0755, 0.0100, 0.0090, 0.0079, 0.0001, 48), True), ("black", span((-0.0128, -0.0041), (0.0027, 0.0085), z(0.0636, 0.0810), 0.0008), True)]
    out += [("steel", along_y(x, S + h, 0.0015, 0.0085, 0.0077, 0.0002, 16), False) for x, h in ((-0.0125, 0.1235), (0.0125, 0.1235), (-0.0112, 0.0418), (0.0112, 0.0418))]
    for body, x, h, size in (("Volume 100 µl", 0.0075, 0.0790, 0.0034), ("Scale 60 mm", 0.0112, 0.0790, 0.0030), ("ID 04", 0.0149, 0.0790, 0.0030)):
        out.append(("black", lettering(body, size, facing("front_up", x, 0.00793, S + h)), False))
    return out


def guide():
    """Lower needle guide: it rests on a vial and stays there while the needle goes down."""
    g, y = GUIDE_Z, 0.0215
    out = [("black", lathe([(0.0009, g), (0.0053, g), (0.0058, g + 0.0005), (0.0058, g + 0.0082), (0.0066, g + 0.0090), (0.0066, g + 0.0146), (0.0062, g + 0.0150), (0.0051, g + 0.0150), (0.0048, g + 0.0146), (0.0048, g + 0.0074), (0.0009, g + 0.0040)], BARREL_AXIS, seg=48), True)]
    angle, reach = math.atan2(y - NEEDLE_Y, 0.0192), math.hypot(0.0192, y - NEEDLE_Y)
    for s in (-1, 1):
        a = angle if s > 0 else math.pi - angle
        out += [("black", box(((0.0054 + reach) / 2, 0, g + 0.0120), (reach - 0.0054, 0.0058, 0.0058), 0.0008, BARREL_AXIS @ Matrix.Rotation(a, 4, "Z")), True), ("black", rod(s * 0.0192, y, 0.0039, g + 0.0096, g + 0.0197, 0.0004, 32), True), ("steel", rod(s * 0.0192, y, 0.0018, g + 0.0110, S + 0.0750, 0.0003, 20), True)]
    return out + [("mechanism", span((-0.0065, 0.0065), (0.0094, 0.0312), (g + 0.0085, g + 0.0100), 0.0002), True), ("mechanism", span((-0.0065, 0.0065), (0.0300, 0.0312), (g + 0.0085, g + 0.0290), 0.0002), True)]


def upper_guide():
    """Upper needle guide on the middle rod; the lower guide pushes it up from below."""
    g, x, y = GUIDE_Z + 0.0217, -0.0045, 0.0215
    d = Vector((x, y - NEEDLE_Y, 0))
    return [("steel", lathe([(0.0007, g), (0.0030, g), (0.0043, g + 0.0016), (0.0043, g + 0.0092), (0.0040, g + 0.0095), (0.0026, g + 0.0095), (0.0007, g + 0.0060)], BARREL_AXIS, seg=40), True), ("steel", rod(x, y, 0.0018, g + 0.0060, S + 0.0900, 0.0003, 20), True),
            ("black", box(((0.0037 + d.length) / 2, 0, g + 0.0095), (d.length - 0.0037, 0.0044, 0.0036), 0.0004, BARREL_AXIS @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")), True), ("black", rod(x, y, 0.0034, g + 0.0072, g + 0.0118, 0.0003, 24), True)]


def holder():
    """Plunger holder: the button of the syringe plunger hangs in the slot between the two lips at its lower end."""
    z = lambda *h: tuple(S + a for a in h)
    core = lathe([(0, S + 0.1213), (0.0060, S + 0.1213), (0.0060, S + 0.1610), (0.0057, S + 0.1616), (0, S + 0.1616)], BARREL_AXIS, seg=56)
    shell = [span((-0.0080, 0.0080), (-0.0047, 0.0122), z(0.1268, 0.1502), 0.0004), span((-0.0076, 0.0076), (0.0104, 0.0120), z(0.1163, 0.1272))]
    shell += [span(mirrored(s, 0.0064, 0.0077), (-0.0040, 0.0110), z(0.1163, 0.1272)) for s in (-1, 1)] + [span(mirrored(s, 0.0029, 0.0070), (-0.0040, 0.0110), z(0.1163, 0.1185)) for s in (-1, 1)]
    return [("maroon", core, True), *[("adapter", bm, True) for bm in shell], ("white", span((-0.0080, 0.0080), (-0.0047, 0.0122), z(0.1500, 0.1570), 0.0010), True),
            ("steel", lathe([(0, S + 0.1610), (0.0026, S + 0.1610), (0.0026, S + 0.1840), (0.0033, S + 0.1846), (0.0033, S + 0.2400), (0, S + 0.2400)], BARREL_AXIS, seg=32), True)]


def cover():
    lo, hi = WINDOW
    return [("smoke", plate_y((HX - 0.0245, HX + 0.0245), (-0.0166, -0.0152), (lo - 0.0035, hi + 0.0035), 0.0060), True), ("black", along_y(HX + 0.0030, 0.2368, 0.0036, -0.0160, -0.0212, 0.0006, 28), True)]


# ------------------------------------------------------------------------------------------ drawers and trays
def drawer(p):
    """Front panel and steel drawer for two plates of 128 x 86 mm; p is the underside of the panel."""
    x, (y0, y1), rear, half = STACK_X, PANEL_Y, 0.2525, 0.0670
    floor = cut(span((x - half, x + half), (y1 - 0.0005, rear), (p + 0.0070, p + 0.0085)), span((x - 0.0112, x + 0.0112), (0.2000, 0.2385), (p + 0.0040, p + 0.0120)))
    out = [("white", plate_y((x - PANEL_W / 2, x + PANEL_W / 2), (y0, y1), (p, p + PANEL_H), 0.0030, 0.0012), True), ("white", floor, True), ("white", span((x - half, x + half), (y1 - 0.0005, y1 + 0.0010), (p + 0.0070, p + 0.0270)), True)]
    out += [("white", span(mirrored(s, half - 0.0018, half, x), (y1 - 0.0005, rear), (p + 0.0070, p + 0.0270)), True) for s in (-1, 1)]
    for s in (-1, 1):
        bx, sx, z = x + s * 0.0822, x + s * 0.0613, p + 0.0177
        out += [("steel", turned([(0, 0), (0.0068, 0), (0.0071, 0.0003), (0.0071, 0.0026), (0.0062, 0.0032), (0.0042, 0.0032), (0.0038, 0.0024), (0, 0.0024)], bx, y0 + 0.0003, z, 40), True), ("black", turned([(0, 0.0025), (0.0020, 0.0025), (0.0020, 0.0026), (0, 0.0026)], bx, y0, z, 6), False),
                ("steel", along_y(sx, z, 0.0031, y0 + 0.0003, y0 - 0.0002, 0.0001, 24), False), ("black", span((sx - 0.0027, sx + 0.0027), (y0 - 0.00025, y0), (z - 0.0004, z + 0.0004)), False)]
        out += [("steel", span((x + s * 0.0500 - 0.0070, x + s * 0.0500 + 0.0070), y, (p + 0.0080, p + 0.0150)), True) for y in ((0.1307, 0.1321), (0.2190, 0.2204))]
    return out


def hole(number, where):
    """Centre of a tray position; 1 is at the rear left, rows of nine."""
    row, col = divmod(number - 1, 9)
    return STACK_X + (col - 4) * PITCH[0], PLATE_Y[where] + (2.5 - row) * PITCH[1]


def tray(where):
    y, z, (w, d, h) = PLATE_Y[where], TRAY_Z, TRAY_SIZE
    block = rounded_box([(w / 2 - 0.0010, d / 2 - 0.0010, 0.0080, z), (w / 2 - 0.0004, d / 2 - 0.0004, 0.0085, z + 0.0010), (w / 2, d / 2, 0.0088, z + h - 0.0008), (w / 2 - 0.0006, d / 2 - 0.0006, 0.0084, z + h)])
    block.transform(Matrix.Translation((STACK_X, y, 0)))
    wells = merge([lathe([(0, z + WELL_Z), (HOLE_R - 0.0006, z + WELL_Z), (HOLE_R, z + WELL_Z + 0.0012), (HOLE_R, z + h + 0.0020), (0, z + h + 0.0020)], Matrix.Translation((*hole(n, where), 0)), seg=36) for n in range(1, 55)])
    out = [("mint", cut(block, wells), True)]
    for n in range(1, 55):
        hx, hy = hole(n, where)
        out.append(("black", top_text(str(n), (hx - 0.0058, hy + 0.0066, z + h + 0.00006), 0.0031), False))
    return out


def vial_body():
    """2 ml screw vial, 11.6 mm across."""
    outer = [(0, 0.0), (0.0052, 0.0), (0.0058, 0.0006), (0.0058, 0.0215), (0.0054, 0.0232), (0.0040, 0.0248), (0.0040, 0.0318)]
    inner = [(0.0030, 0.0318), (0.0030, 0.0244), (0.0044, 0.0226), (0.0048, 0.0212), (0.0048, 0.0018), (0.0044, 0.0012), (0, 0.0012)]
    return [("amber", lathe(outer + inner, seg=40), True), ("amber", thread(0.0040, 0.0044, 0.0278, 0.0015, 1.6, 0.0009, 32), True)]


def vial_cap():
    """Dark blue screw cap with a white septum, in the coordinates of the closed vial."""
    cap = [("royal", lathe([(0.0046, 0.0262), (0.0053, 0.0262), (0.0056, 0.0265), (0.0056, 0.0326), (0.0053, VIAL_H), (0.0030, VIAL_H), (0.0030, 0.0323), (0.0046, 0.0323)], seg=40), True), ("white", lathe([(0, 0.0319), (0.0046, 0.0319), (0.0046, 0.0324), (0, 0.0324)], seg=40), True)]
    return cap + [("royal", box((0.0056, 0, 0.0293), (0.0003, 0.0004, 0.0052), 0, Matrix.Rotation(2 * math.pi * i / 30, 4, "Z")), True) for i in range(30)]


# ------------------------------------------------------------------------------------------ terminal
KEY_W = 0.0176
KEYS = {**{f"f{i + 1}_key": (0.0135 + 0.0206 * i, 0.0760, 0.0910) for i in range(4)}, "esc_key": (0.0098, 0.0505, 0.0655), "stop_key": (0.0787, 0.0513, 0.0663)}      # left end, lower and upper edge


def terminal():
    w, l = T_SIZE
    flat = lambda u, v, h=0.0002: finish(box(((u[0] + u[1]) / 2, (v[0] + v[1]) / 2, h / 2 - 0.0003), (u[1] - u[0], v[1] - v[0], h + 0.0006)), TERMINAL_M)
    x0, y0 = TERMINAL
    place = lambda pts: [(y0 + v, z) for v, z in pts]
    # housing between two side plates; five ribs run across the front
    front = ribs((0.0012, 0.0022), (0.0012, T_HEIGHT[0] - 0.0030), -0.0008, 0.0030)
    body = extrude(place([(0.0030, 0.0008), *front, (0.0040, T_HEIGHT[0] - 0.0006 + 0.0040 * SLOPE), (l - 0.0012, T_HEIGHT[1] - 0.0006), (l - 0.0012, 0.0008)]), x0 + 0.0030, x0 + w - 0.0030, "X")
    outline = place([(0.0010, 0.0006), (0.0, 0.0016), (0.0, T_HEIGHT[0] - 0.0050), (0.0015, T_HEIGHT[0] - 0.0015), (0.0050, T_HEIGHT[0] + 0.0050 * SLOPE), (l, T_HEIGHT[1]), (l, 0.0006)])
    out = [("white", body, True)] + [("white", extrude(outline, *sorted((x, x + s * 0.0033)), "X"), True) for x, s in ((x0, 1), (x0 + w, -1))]
    out += [("aqua", flat((0.0082, 0.0993), (0.0995, 0.1760)), False), ("lcd", flat((0.0199, 0.0877), (0.1022, 0.1712), 0.0004), False)]
    for name, (u, v0, v1) in KEYS.items():
        out += [("aqua", flat((u, u + KEY_W), (v0, v1)), False), ("black", lettering(name[:-4].upper(), 0.0056, TERMINAL_M @ Matrix.Translation((u + KEY_W / 2, v0 + 0.0044, 0.00024))), False)]
        bars = ((0.0098, 0.0119), (0.0126, 0.0150)) if name[0] == "f" else ((0.0086, 0.0104), (0.0110, 0.0127), (0.0133, 0.0150))
        out += [("teal", flat((u, u + KEY_W), (v0 + a, v0 + b), 0.00026), False) for a, b in bars]
    out += [("black", rod(x0 + a, y0 + b, 0.0040, 0.0, 0.0012), True) for a in (0.0120, w - 0.0120) for b in (0.0120, l - 0.0120)]
    boot = Matrix.Translation(BOOT) @ COIL_D.to_track_quat("Z", "Y").to_matrix().to_4x4()
    return out + [("coil", tube(spline(terminal_lead()), 0.0025, 10), True), ("coil", lathe([(0, 0.0040), (0.0040, 0.0040), (0.0058, 0.0070), (0.0062, 0.0340), (0.0056, 0.0350), (0, 0.0350)], boot, seg=28), True)]


def wheel():
    """Satin jog wheel around the select button, with a dimple for the finger."""
    m = TERMINAL_M @ Matrix.Translation((*WHEEL, 0))
    r, h = WHEEL_R, WHEEL_H
    body = lathe([(0.0087, 0.0003), (r - 0.0009, 0.0003), (r - 0.0004, 0.0008), (r - 0.0004, h - 0.0008), (r - 0.0012, h), (0.0090, h), (0.0087, h - 0.0003)], seg=80)
    dimple = lathe([(0.0066 * math.sin(math.pi * i / 12), -0.0066 * math.cos(math.pi * i / 12)) for i in range(13)], Matrix.Translation((0.0141, 0.0020, h + 0.0051)), seg=28)
    return [("steel", finish(cut(body, dimple), m), True)] + [("steel", box((r - 0.0004, 0, h / 2), (0.0008, 0.0010, h - 0.0020), 0, m @ Matrix.Rotation(2 * math.pi * i / 72, 4, "Z")), True) for i in range(72)]


def select_button():
    return [("steel", lathe([(0, 0.0020), (0.0081, 0.0020), (0.0083, 0.0022), (0.0083, WHEEL_H - 0.0005), (0.0078, WHEEL_H), (0, WHEEL_H)], TERMINAL_M @ Matrix.Translation((*WHEEL, 0)), seg=48), True)]


# ------------------------------------------------------------------------------------------ model
PRESS = 0.0015
DOWN = tuple(-a for a in UP)
JOINTS = {"x_carriage": ("base", "prismatic", X, -X_RANGE, X_RANGE, 0.0500), "y_arm": ("x_carriage", "prismatic", (0, -1, 0), 0.0, Y_TRAVEL, 0.1000), "z_slide": ("y_arm", "prismatic", (0, 0, -1), 0.0, Z_TRAVEL, 0.0900),
          "needle_guide": ("z_slide", "prismatic", Z, 0.0, GUIDE_STROKE, 0.0), "upper_guide": ("z_slide", "prismatic", Z, 0.0, round(UPPER_RATIO * GUIDE_STROKE, 5), None), "plunger_holder": ("z_slide", "prismatic", Z, 0.0, syringe.SCALE_L, 0.0300),
          "cover": ("y_arm", "prismatic", Z, 0.0, COVER_LIFT, COVER_LIFT), **{k: ("base", "prismatic", (0, -1, 0), 0.0, DRAWER_TRAVEL, DRAWER_TRAVEL if k == "drawer_top" else 0.0) for k in DRAWERS},
          **{f"tray_{k}": ("drawer_top", "floating", None, None, None, (0, 0, 0)) for k in PLATE_Y}, "terminal": ("base", "prismatic", Z, 0.0, TERMINAL_LIFT, 0.0),
          "terminal_cable": ("base", "revolute", (-0.8, -0.6, 0), 0.0, round(COIL_FACTOR * TERMINAL_LIFT, 4), None), "jog_wheel": ("terminal", "continuous", UP, None, None, 0.8000), "select_button": ("terminal", "prismatic", DOWN, 0.0, PRESS, 0.0)}


MIMIC = {"terminal_cable": ("terminal", COIL_FACTOR), "upper_guide": ("needle_guide", UPPER_RATIO)}
CONTACTS = {frozenset(("terminal_cable", "terminal")), frozenset(("terminal_cable", "base"))}      # cable ends inside the boot and at the pivot


def upright(direction):
    """Roll, pitch and yaw that turn the Z axis into a direction."""
    return tuple(direction.to_track_quat("Z", "Y").to_euler("XYZ"))


def frames():
    """(name, link, position in the assembled object, rpy, purpose)"""
    down, front = (math.pi, 0, 0), (math.pi / 2, 0, 0)
    out = [("syringe_seat", "z_slide", (0, NEEDLE_Y, TIP), (0, 0, 0), "tool_attachment"), ("syringe_adapter_grip", "z_slide", (-0.0085, 0.0027, S + 0.0723), front, "grasp"), ("needle_guide_face", "needle_guide", (0, NEEDLE_Y, GUIDE_Z), down, "tool_attachment"),
           ("plunger_socket", "plunger_holder", (0, NEEDLE_Y, S + 0.1174), (0, 0, 0), "tool_attachment"), ("cover_grip", "cover", (HX + 0.0030, -0.0212, 0.2368), front, "grasp"), ("injection_port", "base", (VALVE_X, PORT_Y, PORT_Z), (0, 0, 0), "tool_attachment")]
    out += [(f"solvent_bottle_{i + 1}", "base", (*b, SHELF_Z + 0.0035), (0, 0, 0), "container_volume") for i, b in enumerate(BOTTLES)] + [(k, "base", (WASH_X, y, WASH_TOP), (0, 0, 0), "tool_attachment") for k, y in WASH_Y.items()]
    for k, p in DRAWERS.items():
        out.append((f"{k}_grip", k, (STACK_X, PANEL_Y[0], p + PANEL_H / 2), front, "grasp"))
        out += [(f"{k}_{w}_plate", k, (STACK_X, y, p + 0.0085), (0, 0, 0), "place_surface") for w, y in PLATE_Y.items()]
    out += [(f"tray_{k}_grip", f"tray_{k}", (STACK_X, y, TRAY_Z + TRAY_SIZE[2] / 2), (0, 0, 0), "grasp") for k, y in PLATE_Y.items()]
    out += [(f"tray_{k}_position_1", f"tray_{k}", (*hole(1, k), TRAY_Z + WELL_Z), (0, 0, 0), "sample_holder") for k in PLATE_Y]
    slope = (SLOPE, 0, 0)
    out += [("terminal_grip", "terminal", (TERMINAL[0] + T_SIZE[0] / 2, TERMINAL[1] + T_SIZE[1] / 2, 0.0110), (0, 0, 0), "grasp")] + [(k, "terminal", tuple(on_terminal(u + KEY_W / 2, (v0 + v1) / 2, 0.0002)), slope, "control") for k, (u, v0, v1) in KEYS.items()]
    out += [("terminal_cable_anchor", "base", tuple(COIL_P), upright(coil_axis()), "cable_end"), ("terminal_cable_outlet", "terminal", tuple(BOOT + COIL_D * 0.0130), upright(COIL_D), "cable_end")]
    return out + [("jog_wheel_rim", "jog_wheel", tuple(on_terminal(*WHEEL, WHEEL_H / 2)), slope, "control"), ("select_button_top", "select_button", tuple(on_terminal(*WHEEL, WHEEL_H)), slope, "control")]


def shifted(shapes, d):
    return [(kind, tuple(a + b for a, b in zip(c, d)), rpy, dims) for kind, c, rpy, dims in shapes]


def tilted(shapes):
    """Shapes given on the top of the terminal (u, v, h), turned onto its slope; they must be round about h."""
    return [(kind, tuple(TERMINAL_M @ Vector(c)), (SLOPE, 0, 0), dims) for kind, c, _, dims in shapes]


def base_collisions():
    along, x0, x1 = (math.pi / 2, 0, 0), STACK_X - STACK_W / 2, STACK_X + STACK_W / 2
    b = [slab((-BEAM_X, BEAM_X), BEAM_Y, BEAM_Z)] + [s for x in LEGS for s in (slab((x - LEG_W / 2, x + LEG_W / 2), LEG_Y, (FOOT_TOP, BEAM_Z[0])), slab((x - FOOT_W / 2, x + FOOT_W / 2), FOOT_Y, (0.0, FOOT_TOP)))]
    # stack: walls beside the tunnels and slabs between them
    edges = [STACK_Z[0]] + [p + e for p in DRAWERS.values() for e in (0.0015, 0.0613)] + [STACK_Z[1]]
    b += [slab(mirrored(s, 0.0680, STACK_W / 2, STACK_X), STACK_Y, STACK_Z) for s in (-1, 1)] + [slab((STACK_X - 0.0680, STACK_X + 0.0680), STACK_Y, e) for e in zip(edges[::2], edges[1::2])]
    b += [slab((STACK_X - 0.0680, STACK_X + 0.0680), (STACK_Y[1] - 0.0040, STACK_Y[1]), STACK_Z), slab((x0 + 0.0020, x1 - 0.0010), (0.0440, 0.0560), (STACK_Z[1], 0.2340))]
    b += [slab((x0 - 0.0190, x0), (0.0450, 0.0700), (0.2195, BEAM_Z[0])), slab((x1, x1 + 0.0195), (0.0450, 0.0700), (0.2195, BEAM_Z[0]))]
    # valve
    x, z = VALVE_X, VALVE_Z
    b += [slab((-0.3558, -0.2955), (0.0370, 0.1400), (0.1318, 0.2171)), slab((-0.3325, -0.3095), (0.0560, 0.0980), (0.2171, BEAM_Z[0])), cyl((x, 0.0165, z), 0.0165, 0.0410, along), cyl((x, -0.0124, z), 0.0192, 0.0168, along), cyl((x, -0.0282, z), 0.0135, 0.0126, along), cyl((x, -0.0375, z), 0.0085, 0.0060, along)]
    b += [cyl((sx, 0.0118, 0.1828), 0.0028, 0.0506, along) for sx in (-0.3475, -0.3010)] + [cyl((x, PORT_Y, (z + PORT_Z - 0.0026) / 2), 0.0023, PORT_Z - 0.0026 - z)] + shifted(ring(0.0072, 0.0055, PORT_Z - 0.0036, PORT_Z, 8), (x, PORT_Y, 0)) + [cyl(tuple(UNION), 0.0066, 0.0084, (math.radians(60), 0, 0)), slab((-0.2985, -0.2700), (-0.0820, -0.0700), (0.0050, 0.0200))]
    # wash station: block with two wells
    x = WASH_X
    rows = sorted(WASH_Y.values())
    cuts = [-0.1310] + [y + s * 0.0033 for y in rows for s in (-1, 1)] + [-0.0262]
    b += [slab((x - 0.0140, x + 0.0140), c, (0.1080, 0.1296)) for c in zip(cuts[::2], cuts[1::2])] + [slab(mirrored(s, 0.0033, 0.0140, x), (y - 0.0033, y + 0.0033), (0.1080, 0.1296)) for y in rows for s in (-1, 1)]
    cuts = [-0.1075] + cuts[1:-1] + [-0.0455]
    b += [slab((x - 0.0120, x + 0.0120), c, (0.1296, WASH_TOP)) for c in zip(cuts[::2], cuts[1::2])] + [slab(mirrored(s, 0.0033, 0.0120, x), (y - 0.0033, y + 0.0033), (0.1296, WASH_TOP)) for y in rows for s in (-1, 1)]
    b += [slab((x - 0.0140, x + 0.0140), (-0.1310, 0.0145), (0.1039, 0.1080)), slab((x - 0.0140, x + 0.0140), (-0.0262, 0.0145), (0.1080, 0.1216)), slab((x - 0.0145, x + 0.0140), (-0.0260, 0.2900), (0.1216, 0.1296)), slab((x - 0.0043, x + 0.0037), (0.0620, 0.1080), (0.1296, 0.2195)), slab((x - 0.0160, x + 0.0055), (0.0450, 0.0850), (0.2195, BEAM_Z[0]))]
    b += [cyl((x, y, 0.1341), 0.0070, 0.0090) for y in (-0.1180, -0.0360)] + [cyl((x, y, 0.0522), 0.0104, 0.0434) for y in (-0.0920, -0.0680)] + [slab((x - 0.0150, x + 0.0150), (-0.1040, -0.0500), (0.0738, 0.0750)), slab((x - 0.0133, x + 0.0133), (-0.1023, -0.0517), (0.0750, 0.1039))]
    b += [cyl((x + 0.0300, -0.0750, 0.0590), 0.0088, 0.0360, (0, math.pi / 2, 0)), slab((0.1230, 0.2310), (0.1980, 0.3940), (0.1296, SHELF_Z))] + [cyl((*q, (SHELF_Z + 0.1925) / 2), 0.0042, 0.1925 - SHELF_Z) for q in POSTS]
    for bx, by in BOTTLES:
        tap, yaw = Vector((bx, by, SHELF_Z + TAP_H)), math.atan2(TAP_D.y, TAP_D.x)
        b += [cyl((bx, by, SHELF_Z + 0.0600), 0.0430, 0.1200), cyl((bx, by, SHELF_Z + 0.1505), 0.0270, 0.0610), cyl(tuple(tap + TAP_D * 0.0685), 0.0078, 0.0370, (0, math.pi / 2, yaw)), cyl(tuple(tap + TAP_D * 0.0985), 0.0036, 0.0230, (0, math.pi / 2, yaw)),
              ("box", tuple(tap + TAP_D * 0.0762 + Vector((0, 0, 0.0125))), (0, 0, yaw), (0.0106, 0.0106, 0.0092))]
    for name, (_, r, _, _) in CABLES.items():
        b += path_shapes(cable_path(name), r)
    b += [cyl((CONNECTORS[port], BEAM_Y[1] + 0.0105, PORTS_Z), 0.0070, 0.0210, along) for _, _, port, _ in CABLES.values() if port]
    return b + [slab((-0.0170, 0.0530), (0.2000, 0.3400), (0.0, 0.0420)), cyl((0.1160, 0.4460, 0.0180), 0.0170, 0.0180, (0, math.pi / 2, 0))]


def collisions():
    along, (lo, hi) = (math.pi / 2, 0, 0), WINDOW
    z = lambda *h: tuple(S + a for a in h)
    out = {"base": base_collisions()}
    out["x_carriage"] = [slab((HX - 0.0330, HX + 0.0330), (0.0450, 0.1296), (0.3245, 0.3298)), slab((HX - 0.0255, HX + 0.0255), (0.1256, 0.1296), (0.3000, 0.3245))]
    y_arm = [slab((HX - 0.0385, HX + 0.0385), (HEAD_Y[1], ARM_REAR), ARM_Z), slab((HX - 0.0390, HX + 0.0390), (0.0320, HEAD_Y[1]), (0.2365, TOP)), slab((HX - 0.0390, HX + 0.0390), (-0.0087, 0.0320), (TOP - 0.0044, TOP)), slab((HX - 0.0291, HX + 0.0291), (HEAD_Y[0], -0.0169), (hi, TOP)), slab((HX - 0.0291, HX + 0.0291), (HEAD_Y[0], -0.0169), (HEAD_Z, lo))]
    for s in (-1, 1):
        y_arm += [slab(mirrored(s, 0.0366, 0.0426, HX), (-0.0087, 0.0320), (0.2365, TOP - 0.0044)), slab(mirrored(s, 0.0225, 0.0291, HX), (HEAD_Y[0], -0.0169), (lo, hi)),
                  ("box", (HX + s * 0.0332, -0.0132, (HEAD_Z + 0.0100 + TOP) / 2), (0, 0, s * math.atan2(0.0107, 0.0099)), (0.0146, 0.0025, TOP - HEAD_Z - 0.0100))]
    out["y_arm"] = y_arm
    sl = [slab((-0.0360, 0.0280), (0.0130, 0.0290), z(0.1205, 0.3050)), slab((-0.0255, 0.0245), (0.0130, 0.0168), z(0.0382, 0.1205)), slab((-0.0255, 0.0245), (0.0262, 0.0290), z(0.0382, 0.1205)), slab((-0.0313, -0.0095), (-0.0080, 0.0130), z(0.1470, 0.1712)),
          slab((-0.0110, 0.0110), (0.0080, 0.0130), z(0.2270, 0.2950)), slab((-0.0292, -0.0196), (0.0085, 0.0130), z(0.0398, 0.0550)), slab((-0.0292, -0.0255), (0.0130, 0.0240), z(0.0398, 0.0550)), cyl((-0.0303, 0.0105, S + 0.1770), 0.0020, 0.2460, (0, -0.0321, 0)), slab((-0.0193, 0.0193), (0.0080, 0.0130), z(0.0393, 0.1140)), slab((-0.0128, -0.0041), (0.0027, 0.0080), z(0.0636, 0.0810))]
    for s in (-1, 1):
        sl += [slab(mirrored(s, 0.0087, 0.0193), (0.0080, 0.0130), z(0.1140, 0.1280)), slab(mirrored(s, 0.0038, 0.0110), (-0.0045, 0.0080), z(0.2270, 0.2950))] + [slab(mirrored(s, 0.0046, 0.0193), (0.0035, 0.0080), z(*e)) for e in ((0.1097, 0.1143), (0.1030, 0.1058), (0.0440, 0.0492))]
    out["z_slide"] = sl
    g, y = GUIDE_Z, 0.0215
    angle, reach = math.atan2(y - NEEDLE_Y, 0.0192), math.hypot(0.0192, y - NEEDLE_Y)
    guide_c = shifted(ring(0.0058, 0.0045, g, g + 0.0082, 8) + ring(0.0066, 0.0017, g + 0.0082, g + 0.0150, 8), (0, NEEDLE_Y, 0)) + [slab((-0.0065, 0.0065), (0.0106, 0.0312), (g + 0.0085, g + 0.0100)), slab((-0.0065, 0.0065), (0.0300, 0.0312), (g + 0.0100, g + 0.0290))]
    for s in (-1, 1):
        a = angle if s > 0 else math.pi - angle
        r = (0.0066 + reach) / 2
        guide_c += [("box", (r * math.cos(a), NEEDLE_Y + r * math.sin(a), g + 0.0120), (0, 0, a), (reach - 0.0066, 0.0058, 0.0058)), cyl((s * 0.0192, y, g + 0.01465), 0.0039, 0.0101), cyl((s * 0.0192, y, (g + S + 0.1000) / 2), 0.0018, S + 0.0500 - g)]
    out["needle_guide"] = guide_c
    u, d = g + 0.0217, Vector((-0.0045, y - NEEDLE_Y, 0))
    out["upper_guide"] = shifted(ring(0.0043, 0.0033, u, u + 0.0095, 8), (0, NEEDLE_Y, 0)) + [("box", (d.x * 0.6, NEEDLE_Y + d.y * 0.6, u + 0.0095), (0, 0, math.atan2(d.y, d.x)), (d.length * 0.75, 0.0044, 0.0036)), cyl((-0.0045, y, (u + S + 0.0980) / 2), 0.0018, S + 0.0820 - u)]
    hold = [slab((-0.0080, 0.0080), (-0.0047, 0.0122), z(0.1268, 0.1570)), cyl((0, NEEDLE_Y, S + 0.1593), 0.0060, 0.0046), cyl((0, NEEDLE_Y, S + 0.1725), 0.0026, 0.0230), cyl((0, NEEDLE_Y, S + 0.2120), 0.0033, 0.0560), slab((-0.0060, 0.0060), (-0.0010, 0.0090), z(0.1213, 0.1268)), slab((-0.0076, 0.0076), (0.0104, 0.0120), z(0.1163, 0.1268))]
    out["plunger_holder"] = hold + [slab(mirrored(s, a, b), (-0.0040, 0.0104), z(*e)) for s in (-1, 1) for a, b, e in ((0.0064, 0.0077, (0.1163, 0.1268)), (0.0029, 0.0070, (0.1163, 0.1185)))]
    out["cover"] = [slab((HX - 0.0245, HX + 0.0245), (-0.0166, -0.0152), (lo - 0.0035, hi + 0.0035)), cyl((HX + 0.0030, -0.0189, 0.2368), 0.0036, 0.0046, along)]
    for k, p in DRAWERS.items():
        out[k] = [slab((STACK_X - PANEL_W / 2, STACK_X + PANEL_W / 2), PANEL_Y, (p, p + PANEL_H)), slab((STACK_X - 0.0670, STACK_X + 0.0670), (0.0405, 0.2525), (p + 0.0070, p + 0.0085)), slab((STACK_X - 0.0670, STACK_X + 0.0670), (0.0405, 0.0415), (p + 0.0085, p + 0.0270))]
        for s in (-1, 1):
            out[k] += [slab(mirrored(s, 0.0652, 0.0670, STACK_X), (0.0405, 0.2525), (p + 0.0085, p + 0.0270)), cyl((STACK_X + s * 0.0822, 0.0347, p + 0.0177), 0.0071, 0.0032, along)] + [slab((STACK_X + s * 0.0500 - 0.0070, STACK_X + s * 0.0500 + 0.0070), e, (p + 0.0085, p + 0.0150)) for e in ((0.1307, 0.1321), (0.2190, 0.2204))]
    w, d, h = TRAY_SIZE
    for k, y in PLATE_Y.items():
        out[f"tray_{k}"] = [slab((STACK_X - w / 2 + 0.0004, STACK_X + w / 2 - 0.0004), (y - d / 2 + 0.0004, y + d / 2 - 0.0004), (TRAY_Z, TRAY_Z + WELL_Z))] + shifted(grid_bars(6, 9, PITCH, HOLE_R, w / 2 - 0.0002, d / 2 - 0.0002, TRAY_Z + WELL_Z, TRAY_Z + h), (STACK_X, y, 0))
    (w, l), (x0, y0) = T_SIZE, TERMINAL
    length = l / math.cos(SLOPE)
    middle = TERMINAL_M @ Vector((w / 2, length / 2, -0.0070))
    out["terminal"] = [("box", tuple(middle), (SLOPE, 0, 0), (w, length, 0.0140)), slab((x0, x0 + w), (y0, y0 + l), (0.0, 0.0140))] + path_shapes(spline(terminal_lead()), 0.0025) + [cyl(tuple(BOOT + COIL_D * 0.0190), 0.0062, 0.0320, (0, math.pi / 2, math.atan2(COIL_D.y, COIL_D.x)))]
    u = -COIL_D * math.cos(COIL_TILT) + Vector((0, 0, math.sin(COIL_TILT)))
    out["terminal_cable"] = path_shapes([COIL_P + u * 0.0400, COIL_P + u * 0.2580], 0.0102)
    wheel_ring = [(kind, TERMINAL_M @ (Vector((*WHEEL, 0)) + Vector(c)), rpy, dims) for kind, c, rpy, dims in ring(WHEEL_R, 0.0120, 0.0003, WHEEL_H, 16)]
    out["jog_wheel"] = [(kind, tuple(c), tuple((TERMINAL_M.to_3x3() @ Matrix.Rotation(rpy[2], 3, "Z")).to_euler()), dims) for kind, c, rpy, dims in wheel_ring]
    out["select_button"] = tilted([cyl((*WHEEL, WHEEL_H / 2 + 0.0010), 0.0083, WHEEL_H - 0.0020)])
    return out


def local(origin, shapes):
    return [(kind, tuple(a - b for a, b in zip(c, origin)), rpy, dims) for kind, c, rpy, dims in shapes]


def steps(lo, hi, n):
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


def needle_sweeps():
    """The needle at work: the guide on its target, the needle going on through it."""
    out = [dict(z_slide=q, plunger_holder=p) for q in steps(0, Z_TRAVEL, 8) for p in (0, syringe.SCALE_L)] + [dict(needle_guide=g, plunger_holder=0.02, z_slide=0.06) for g in steps(0, GUIDE_STROKE, 8)]
    down = GUIDE_Z - WASH_TOP - 0.0005
    for y in WASH_Y.values():
        out += [dict(x_carriage=WASH_X, y_arm=NEEDLE_Y - y, z_slide=down * f) for f in (0.5, 1)] + [dict(x_carriage=WASH_X, y_arm=NEEDLE_Y - y, z_slide=down + g, needle_guide=g) for g in steps(0, 0.028, 4)]
    out += [dict(x_carriage=VALVE_X, y_arm=NEEDLE_Y - PORT_Y, z_slide=(GUIDE_Z - PORT_Z - 0.0002) * f) for f in steps(0, 1, 4)]
    on_cap = GUIDE_Z - TRAY_Z - WELL_Z - VIAL_H - 0.0004
    for where in PLATE_Y:
        for n in (1, 9, 46, 54):
            x, y = hole(n, where)
            out.append(dict(x_carriage=x, y_arm=NEEDLE_Y - (y - DRAWER_TRAVEL), drawer_top=DRAWER_TRAVEL, z_slide=on_cap))
            out.append(dict(x_carriage=x, y_arm=NEEDLE_Y - (y - DRAWER_TRAVEL), drawer_bottom=DRAWER_TRAVEL, z_slide=on_cap + DRAWERS["drawer_top"] - DRAWERS["drawer_bottom"]))
    return out


def sweeps():
    out = [dict(x_carriage=x, y_arm=y) for y in (0, Y_TRAVEL) for x in steps(-X_RANGE, X_RANGE, 34)] + [dict(y_arm=y) for y in steps(0, Y_TRAVEL, 8)]
    out += [dict(x_carriage=x, drawer_top=DRAWER_TRAVEL, y_arm=y) for x in steps(-X_RANGE, 0, 10) for y in (0.0, 0.1620)] + [dict(cover=c) for c in steps(0, COVER_LIFT, 8)]      # over the open top drawer
    for k in DRAWERS:
        out += [{k: d} for d in steps(0, DRAWER_TRAVEL, 12)]
    out += [{"drawer_top": DRAWER_TRAVEL, f"tray_{k}": (0, 0, z), "x_carriage": 0.2} for k in PLATE_Y for z in steps(0, 0.09, 6)]
    out += needle_sweeps() + [dict(terminal=q) for q in steps(0, TERMINAL_LIFT, 10)]
    return out + [dict(terminal=TERMINAL_LIFT, jog_wheel=a, select_button=p) for a in steps(0, math.pi, 6) for p in (0, PRESS)]


def build(with_syringe=False):
    """The instrument, on request with the syringe in its adapter (only to check and to show it)."""
    parts = {"base": base(), "x_carriage": carriage(), "y_arm": arm(), "z_slide": slide(), "needle_guide": guide(), "upper_guide": upper_guide(), "plunger_holder": holder(), "cover": cover(), **{k: drawer(p) for k, p in DRAWERS.items()},
             **{f"tray_{k}": tray(k) for k in PLATE_Y}, "terminal": terminal(), "terminal_cable": coil(), "jog_wheel": wheel(), "select_button": select_button()}
    for link, plist in parts.items():
        moved(plist, tuple(-a for a in ORIGIN[link]))
    joints = {k: (j[0], j[1], tuple(a - b for a, b in zip(ORIGIN[k], ORIGIN[j[0]])), *j[2:]) for k, j in JOINTS.items()}
    mimic, poses = dict(MIMIC), sweeps()
    if with_syringe:
        parts |= {f"syringe_{k}": v for k, v in syringe.parts().items()}
        joints |= {"syringe_barrel": ("z_slide", "fixed", (0, 0, 0), None, None, None, None), "syringe_plunger": ("syringe_barrel", "prismatic", (0, 0, syringe.ZERO_Z), Z, 0.0, syringe.SCALE_L, None)}
        mimic["syringe_plunger"], poses = ("plunger_holder", 1.0), needle_sweeps()
    shapes = {k: local(ORIGIN[k], v) for k, v in collisions().items()}
    located = [(n, link, tuple(a - b for a, b in zip(p, ORIGIN[link])), rpy, purpose) for n, link, p, rpy, purpose in frames()]
    vials = Pieces("2 ml screw vial with cap", vial_body() + vial_cap(), [cyl((0, 0, 0.0116), 0.0058, 0.0232), cyl((0, 0, 0.0247), 0.0042, 0.0030), cyl((0, 0, 0.0296), 0.0056, 0.0068)],
                   [[*hole(n, "front"), TRAY_Z + WELL_Z + 0.0002, 0, 0, 0, 1] for n in VIALS], [f"front_{n}" for n in VIALS], carrier="tray_front")
    return Model(SLUG, parts, joints, located, shapes, poses, CONTACTS, vials, mimic, cable_values(), {"terminal_cable": TERMINAL_WIRE["mass_per_length"] * COIL_WIRE})


# ------------------------------------------------------------------------------------------ further files
def attach_syringe(folder):
    """with_syringe.urdf: the links, joints and frames of the syringe are appended to model.urdf. The seat on the slide carries the barrel."""
    source = ROOT / "objects" / "laboratory" / "autosampler_syringe"
    text = (source / "model.urdf").read_text(encoding="utf-8")
    inner = re.search(r"<robot [^>]*>\n(.*)</robot>", text, re.S).group(1)
    joint = "autosampler_syringe_plunger_joint"
    start = inner.index(f'<joint name="{joint}"')
    end = inner.index("</joint>", start)
    inner = f'{inner[:end].rstrip()}\n    <mimic joint="{SLUG}_plunger_holder_joint" multiplier="1" offset="0"/>\n  {inner[end:]}'
    seat = f'  <joint name="{SLUG}_syringe_mount" type="fixed"><parent link="{SLUG}_syringe_seat"/><child link="autosampler_syringe_barrel"/><origin xyz="0 0 0" rpy="0 0 0"/></joint>\n'
    whole = (folder / "model.urdf").read_text(encoding="utf-8").replace("</robot>", inner + seat + "</robot>").replace(f'<robot name="{SLUG}">', f'<robot name="{SLUG}_with_syringe">')
    (folder / "with_syringe.urdf").write_text(whole, encoding="utf-8")
    for link in ("barrel", "plunger"):
        shutil.copyfile(source / "assets" / f"autosampler_syringe_{link}.glb", folder / "assets" / f"autosampler_syringe_{link}.glb")


def check_syringe(folder, render):
    """Clearance of the attached syringe, and a close view of it below the open window of the injection unit."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = build(with_syringe=True)
    objs, _ = build_scene(model)
    poses, problems = check_clearance(model, objs)
    print(f"SYRINGE CLEARANCE {poses} poses, {len(problems)} intersections", *problems, sep="\n  ")
    if not render:
        return
    for ob in bpy.context.scene.objects:
        ob.animation_data_clear()
    set_pose(model, objs, inspection(model) | dict(drawer_top=0.0, x_carriage=0.0, y_arm=0.0, z_slide=0.1500, plunger_holder=0.0360))
    near = [p for p in world_points([objs[k] for k in ("z_slide", "needle_guide", "plunger_holder", "syringe_barrel")]) if p.z < 0.3400]
    studio(near)
    bpy.context.scene.render.filepath = str(folder / "renders" / "with_syringe.webp")
    bpy.ops.render.render(write_still=True)


def write_vial(folder):
    """vial.urdf: one vial whose cap turns and lifts off."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shift = 0.0262
    model = Model(f"{SLUG}_vial", {"body": vial_body(), "cap_lift": [("white", lathe([(0, 0.0315 - shift), (0.0012, 0.0315 - shift), (0.0012, 0.0317 - shift), (0, 0.0317 - shift)], seg=16), True)], "cap": moved(vial_cap(), (0, 0, -shift))},
                  {"cap_lift": ("body", "prismatic", (0, 0, shift), Z, 0.0, 0.0500, 0.0500), "cap": ("cap_lift", "continuous", (0, 0, 0), Z, None, None, 0.0)},
                  [("body_grip", "body", (0, 0, 0.0120), (0, 0, 0), "grasp"), ("cap_grip", "cap", (0, 0, 0.0030), (0, 0, 0), "grasp"), ("contents_volume", "body", (0, 0, 0.0115), (0, 0, 0), "container_volume")],
                  {"body": ring(0.0058, 0.0010, 0.0012, 0.0225, 12) + [cyl((0, 0, 0.0006), 0.0058, 0.0012)] + ring(0.0040, 0.0010, 0.0225, 0.0318, 8), "cap_lift": [], "cap": ring(0.0056, 0.0010, 0, 0.0061, 12) + [cyl((0, 0, 0.0065), 0.0056, 0.0006)]}, [])
    objs, masses = build_scene(model)
    export_glbs(objs, folder)
    (folder / "vial.urdf").write_text(urdf(model, masses), encoding="utf-8")
    print("VIAL", json.dumps({k: round(m[0], 5) for k, m in masses.items()}))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    run(build())
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "objects" / "laboratory" / SLUG
    attach_syringe(folder)
    write_vial(folder)
    check_syringe(folder, "--no-render" not in args)


if __name__ == "__main__":
    main()
