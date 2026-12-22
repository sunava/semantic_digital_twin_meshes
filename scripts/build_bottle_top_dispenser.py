"""Build object #174, the bottle-top dispenser, in objects/laboratory/bottle_top_dispenser/.

    blender --background --factory-startup --python scripts/build_bottle_top_dispenser.py

See laboratory_model.py for the outputs and options. The model follows the 100 ml version of the instrument on a one-litre
bottle. Its shape was measured in a photo; the camera was fitted to the bottle (101 mm wide) and to a bench meter next to it.
The branch with the nozzle points to -X. In the tables below, lengths are millimetres and heights count from the table.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import (ALONG_NEG_X, BOTTLE_RIM, Model, bottle, bottle_shapes, box, curve, cut, cyl, extrude, lathe,  # noqa: E402
                              patch, ring, run, skin, text)

MM = 0.001
Y, Z = (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------------------------------ scale and stroke
BORE_R = 0.01615                               # glass cylinder; 1 ml is 1.22 mm of stroke, as printed on the sleeve
PER_ML = 1e-6 / (math.pi * BORE_R ** 2)
V_MIN, V_MAX, V_SHOWN = 10, 100, 60            # ml: ends of the scale, volume shown in the open pose
STROKE = round(V_MAX * PER_ML, 4)
SLIDE = round((V_MAX - V_MIN) * PER_ML, 4)
ZERO_Z = 0.4817                                # height of the pointer at 0 ml
TAB = 0.0020                                   # the tab of the slider reaches this far above the pointer; there it meets the stop ring

# ------------------------------------------------------------------------------------------ heights of the parts
BLOCK_Z = 0.2643                               # top of the base ring, on which the valve block turns
SLEEVE_Z = 0.3410                              # lower end of the sleeve at rest
BRANCH_Z = 0.2989                              # axis of the branch and its nut
LOCK_Z = -0.0010                               # axis of the lock below the pointer of the slider
VALVE = Vector((-0.0463, 0, 0.3169))           # recirculation valve: axis and top of its seat
LEAN = 0.24                                    # the flat sides of the branch run together by this slope

# ------------------------------------------------------------------------------------------ nozzle: a notched strip bends the tube by 90 degrees
TUBE_R, TUBE_BORE = 3.75, 2.55
BEND_C, BEND_R = (139.0, 276.2), 23.3          # centre and radius of the bend: distance from the axis of the bottle, height
BENDS = 5                                      # joints of the strip, each in a notch
STEP = math.pi / 2 / BENDS
OUTLET_Z = 241.4
NOTCH = 1.6                                    # half the width of a notch, measured along the tube

# ------------------------------------------------------------------------------------------ closure cap on its strap
STRAP_START, STRAP_PIECE = (82.4, 289.3), 111.1 / 8
STRAP_ON = (-145.4, -72.4, -30.4, -14.8, -10.9, -9.7, -8.1, -5.2)         # degrees above the horizontal, for each piece, with the cap on the outlet
STRAP_TURN = (49.6, -49.0, -14.3, -6.3, -0.5, 1.6, 1.7, -0.6)             # turn of each joint until the strap hangs as in the photo; its end first moves straight down
STRAP_W, STRAP_T = 5.0, 1.8
CAP_REACH = 6.8                                # from the end of the strap to the middle of the cap
CAP_TILT = 38.8                                # tilt of the hanging cap in the photo


def mm(points):
    return [tuple(v * MM for v in p) for p in points]


def raised(points, z=0.0, seg=64, m=None, groove=None):
    """Turned part from (r, height) points in millimetres, in a frame at height z (metres)."""
    return lathe([(r * MM, h * MM - z) for r, h in points], m, seg, groove)


def flutes(n, depth, low, high, share=0.3):
    """Narrow grooves on the outside of a turned part, between two heights in its frame; share is their part of the circumference."""
    def groove(r, z, a):
        return depth * max(0.0, math.cos(n * a) - 1 + 2 * share) / (2 * share) if low < z < high else 0.0
    return groove


# ------------------------------------------------------------------------------------------ bottle, adapter and base ring
def adapter():
    """45 mm screw adapter, and the base ring that clamps the dispenser on it; frame on the rim of the bottle."""
    z = BOTTLE_RIM
    at = lambda height: height * MM - z
    side = lambda r, h, a: flutes(24, 0.0004, at(202.0), at(226.2), 0.12)(r, h, a) if r > 0.0252 else 0.0
    knurl = lambda r, h, a: 0.0005 * max(0.0, math.cos(72 * a)) if r > 0.0265 else 0.0
    grip = lambda r, h, a: flutes(24, 0.0003, at(232.0), at(259.0), 0.12)(r, h, a) if r > 0.0305 else 0.0
    return [("grey", raised([(22.9, 201.3), (25.0, 201.3), (25.5, 201.9), (25.5, 202.1), (25.5, 226.1), (25.5, 226.3), (24.8, 227.3), (14.6, 227.3), (14.6, 246.0), (9.0, 246.0),
                              (9.0, 225.3), (22.9, 225.3)], z, 240, groove=side), True),
            ("grey", raised([(14.7, 227.3), (26.6, 227.3), (27.2, 227.9), (27.2, 230.0), (26.6, 230.4), (14.7, 230.4)], z, 288, groove=knurl), True),
            ("print", text("45 mm", 0.02556, math.radians(38), at(215.0), 0.0048), False),
            ("orange", raised([(29.3, 230.6), (31.2, 230.6), (31.6, 231.2), (31.6, 231.9), (31.55, 232.1), (31.2, 246.0), (31.0, 254.0), (30.7, 257.5), (30.0, 260.6), (28.9, 262.9), (27.9, 263.9),
                                (27.2, 264.2), (21.0, 264.2), (21.0, 262.8), (27.0, 262.3), (28.6, 260.0), (29.2, 256.0), (29.3, 231.0)], z, 240, groove=grip), True),
            ("orange", raised([(15.0, 231.8), (18.6, 231.8), (18.6, 262.6), (15.0, 262.6)], z), True)]


# ------------------------------------------------------------------------------------------ valve block
# contours of the branch over the distance from the axis of the bottle: top and bottom in the middle, upper and lower edge of its flat sides
WEB_TOP = curve([(4, 329.5), (26.6, 329.5), (27.2, 326.8), (28.2, 323.3), (29.5, 320.8), (31.5, 318.3), (34, 316.6), (37, 315.5), (42, 314.3), (50, 313.6), (58, 313.0), (64, 312.2)])
WEB_HIGH = curve([(4, 329.5), (13, 329.3), (15.9, 325.6), (18, 318.6), (23.9, 313.6), (32, 311.4), (40.2, 309.0), (51.7, 307.2), (62.6, 306.1), (64, 306.0)])
WEB_LOW = curve([(6.3, 264.5), (7.4, 265.3), (9.1, 267.3), (12.4, 270.9), (15.8, 274.4), (19.1, 277.6), (22.4, 280.2), (25.7, 282.4), (29, 284.7), (32.3, 286.5), (35.6, 288.1), (38.9, 289.1),
                 (42.2, 290.0), (48.8, 291.2), (55.5, 291.9), (64, 291.9)])
WEB_FOOT = curve([(25.6, 264.5), (28, 267.6), (30.8, 271.1), (33.3, 273.4), (36.8, 276.7), (40.2, 280.0), (43.5, 282.8), (46.9, 284.6), (49.5, 285.3), (56, 285.6), (64, 286.3)])
CHANNEL_R, CHANNEL_Z = 9.2, 271.4              # the return channel under the branch: half width, height of its bottom


def web():
    """The branch grows out of the cylindrical block: flat sides with a rounded top, and hollowed flanks below a sharp edge."""
    body, flank = [], []
    for s in (64, 63.6, 62, 59, 56, 53, 50, 47, 44, 41, 38, 36, 34, 32, 30.5, 29.3, 28.4, 27.7, 27.2, 26.6, 25.6, 24, 22, 19.5, 17, 15, 12, 9, 7.4, 6.4):
        half, top, high, low = 27.97 - LEAN * s, WEB_TOP(s), WEB_HIGH(s), WEB_LOW(s)
        inner, foot = (CHANNEL_R, WEB_FOOT(s)) if s >= 25.6 else (math.sqrt(27.2 ** 2 - s * s), 264.5)          # the flank ends at the channel or at the block
        if s == 64:
            half, top, high, low, foot = half - 0.5, top - 0.5, high - 0.3, low + 0.3, foot + 0.5
        side = [(0.0, low)] + [(half, low + (high - low) * u) for u in (0.0, 0.2, 0.4, 0.6, 0.8)]                # from the bottom to the top, both in the middle
        side += [(half * math.cos(a), high + (top - high) * math.sin(a)) for a in (math.pi / 2 * i / 10 for i in range(11))]
        under = [(0.0, foot), (inner * 0.5, foot)] + [(inner + (half - inner) * u, foot + (low - foot) * u) for u in (i / 6 for i in range(7))] + [(half - 1.0, low + 0.5), (0.0, low + 0.5)]
        for rings, row in ((body, side), (flank, under)):
            rings.append([(-s * MM, -t * MM, z * MM - BLOCK_Z) for t, z in row] + [(-s * MM, t * MM, z * MM - BLOCK_Z) for t, z in row[-2:0:-1]])
    return [("board", skin(body), True), ("board", skin(flank), True)]


def channel():
    """Return channel from the recirculation valve into the block."""
    x, rows = -VALVE.x / MM, []
    for z, inset in ((CHANNEL_Z, 0.5), (CHANNEL_Z + 0.5, 0.0), (288.0, 0.0)):
        r = CHANNEL_R - inset
        plan = [(0.0, r)] + [(x + r * math.sin(a), r * math.cos(a)) for a in (math.pi * i / 24 for i in range(25))] + [(0.0, -r)]
        rows.append([(-s * MM, q * MM, z * MM - BLOCK_Z) for s, q in plan])
    return skin(rows)


def symbol(side):
    """Printed return arrow on one side of the branch (-1 front, 1 rear)."""
    hook = [(1.9, -2.5), (1.9, 1.3)] + [(1.9 * math.cos(a), 1.3 + 1.9 * math.sin(a)) for a in (math.pi * i / 12 for i in range(1, 12))] + [(-1.9, 1.3), (-1.9, -1.2)]
    slope = math.atan(LEAN)
    at = Vector((-44.5, side * (27.97 - LEAN * 44.5 + 0.04), 298.8 - BLOCK_Z / MM)) * MM
    m = Matrix.Translation(at) @ Matrix.Rotation(side * slope, 4, "Z") @ Matrix.Rotation(math.pi if side > 0 else 0.0, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    turn = 1 if side < 0 else -1                                    # the arrow points outward on both sides
    return [("black", ribbon([(turn * x, y) for x, y in hook], 0.95, m), False), ("black", flat([(turn * x, y) for x, y in ((-3.6, -0.9), (-0.2, -0.9), (-1.9, -3.5))], m), False)]


def ribbon(points, width, m):
    """Printed line of constant width through (x, y) points in millimetres, in the XY plane of a matrix."""
    rows = []
    for i, p in enumerate(points):
        a, b = Vector(points[max(i - 1, 0)]), Vector(points[min(i + 1, len(points) - 1)])
        n = Vector((a.y - b.y, b.x - a.x)).normalized() * width / 2
        rows.append((Vector(p) + n, Vector(p) - n))
    return flat([r[0] for r in rows] + [r[1] for r in rows[::-1]], m)


def flat(outline, m):
    """Thin printed area with an outline in millimetres in the XY plane of a matrix."""
    bm = extrude([(p[0] * MM, p[1] * MM) for p in outline], -0.00002, 0.00002, "Z")
    bm.transform(m)
    bm.normal_update()
    return bm


ARC = BEND_R * math.pi / 2                     # length of the bend; positions along the tube count from its beginning
STRIP = curve([(-8, 10.4), (0, 10.0), (4, 9.2), (8, 8.4), (15, 7.6), (22, 7.4), (30, 7.7), (37, 8.2), (60, 8.2)])      # from the axis of the tube to the inner side of the strip


def along(way):
    """Middle of the tube as (distance, height), and the direction away from the inside of the bend."""
    a = min(max(way / BEND_R, 0.0), math.pi / 2)
    out, rest = Vector((math.sin(a), math.cos(a))), way - a * BEND_R
    return Vector(BEND_C) + BEND_R * out + rest * Vector((out.y, -out.x)), out


def joint_ways():
    """Positions of the joints along the tube."""
    return [(i + 0.5) * STEP * BEND_R for i in range(BENDS)]


def nodes():
    """Joints of the bend as (distance, height)."""
    return [tuple(along(way)[0]) for way in joint_ways()]


def swept(section, start, end, origin, closed=False):
    """Solid along the tube; section(way) gives loops of (offset away from the inside of the bend, offset to the front)."""
    ways = [start] + [w for w in (ARC * i / 24 for i in range(25)) if start + 0.3 < w < end - 0.3] + [end]
    rows = [[], []]
    for way in ways:
        middle, out = along(way)
        for row, loop in zip(rows, section(way)):
            row.append([(-(middle.x + out.x * d) * MM - origin[0], -q * MM, (middle.y + out.y * d) * MM - origin[2]) for d, q in loop])
    return skin(rows[0] + rows[1][::-1], closed)


def hose(start, end, origin):
    """Piece of the clear tube."""
    circle = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * i / 32 for i in range(32))]
    return ("clear_pp", swept(lambda way: (circle(TUBE_R), circle(TUBE_BORE)), start, end, origin, True), True)


def strip(start, end, origin, notches=()):
    """Piece of the strip on the inside of the bend; notches are (from, to) along the tube, 1.7 mm deep."""
    slab = lambda a, b: lambda way: ([(-a(way), -4.9), (-a(way), 4.9), (-b(way), 4.9), (-b(way), -4.9)],)
    out = [("board", swept(slab(lambda w: 1.9, lambda w: STRIP(w) - 1.7), start, end, origin), True)]
    edges = [start, *(v for n in notches for v in n), end]
    return out + [("board", swept(slab(lambda w: STRIP(w) - 1.7, STRIP), a, b, origin), True) for a, b in zip(edges[::2], edges[1::2]) if b - a > 0.05]


def carrier():
    """Union nut, the bar that holds the tube, and the straight beginning of the ribbed strip."""
    at = Matrix.Translation((0, 0, BRANCH_Z - BLOCK_Z)) @ ALONG_NEG_X
    ribs = lambda r, s, a: 0.00012 * max(0.0, math.cos(30 * a)) if r > 0.0104 else 0.0
    out = [("orange", lathe(mm([(0, 63.8), (11.9, 63.8), (12.2, 64.2), (10.8, 78.3), (10.5, 78.8), (0, 78.8)]), at, 180, ribs), True)]
    rings = []
    for s, half, low, high, lean in ((74.0, 6.7, 291.2, 304.9, 0.0), (82.0, 6.7, 291.1, 304.8, 0.0), (100.0, 6.6, 291.0, 304.1, 0.0), (118.0, 6.4, 290.9, 303.3, 0.0), (123.6, 6.35, 290.9, 303.0, 0.35),
                                     (125.4, 6.3, 290.9, 302.7, 0.42), (126.0, 5.9, 291.3, 302.3, 0.42)):
        mid, r = (low + high) / 2, 1.6
        row = [(sx * (half - r) + r * math.cos(a), sz * ((high - low) / 2 - r) + r * math.sin(a))
               for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in (math.pi / 2 * (k + i / 5) for i in range(6))]
        rings.append([(-(s - lean * h) * MM, t * MM, (mid + h) * MM - BLOCK_Z) for t, h in row])
    out.append(("board", skin(rings), True))
    first = joint_ways()[0]
    out += [hose(-39.0, first, (0, 0, BLOCK_Z)), *strip(-19.0, first, (0, 0, BLOCK_Z), ((-4.9, -2.0), (first - NOTCH, first)))]
    out.append(("orange", box((-STRAP_START[0] * MM, 0, (STRAP_START[1] + 1.0) * MM - BLOCK_Z), (0.0046, 0.0050, 0.0022), 0.0005), True))
    return out


def valve_block():
    z = BLOCK_Z
    out = [("board", raised([(0, 264.5), (26.9, 264.5), (27.2, 264.8), (27.2, 329.5), (0, 329.5)], z, 96), True), *web()]
    seat = lambda points: raised(points, z, m=Matrix.Translation((VALVE.x, 0, 0)))
    out += [("board", seat([(0, 300.0), (11.8, 300.0), (11.8, 316.5), (11.4, 316.9), (0, 316.9)]), True), ("board", channel(), True)]
    rear = Matrix.Translation((0, 0, 0.2842 - z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    out.append(("board", lathe(mm([(0, 26.0), (6.2, 26.0), (6.2, 28.6), (5.5, 29.5), (4.0, 30.1), (0, 30.3)]), rear, 48), True))
    for phi in (0.0, math.pi):                                       # joint between the two halves of the housing
        out.append(("grey", patch(0.02723, phi + 0.0221, phi + 0.0369, 0.2652 - z, 0.3292 - z), False))
    out += [("orange", raised([(16.3, 329.5), (27.6, 329.5), (27.9, 329.8), (27.9, 340.2), (27.5, 340.6), (20.4, 340.6), (20.4, 334.0), (16.3, 334.0)], z, 96), True),
            ("glass", raised([(BORE_R / MM, 334.1), (20.0, 334.1), (20.0, 487.2), (19.6, 487.5), (16.6, 487.5), (BORE_R / MM, 487.1)], z, 96), True)]
    stop = (ZERO_Z + TAB) / MM + 0.05
    out.append(("grey", raised([(20.05, stop), (24.2, stop), (24.4, stop + 0.3), (24.4, stop + 3.0), (20.05, stop + 3.0)], z), True))
    # telescopic intake tube, set for this bottle
    out += [("ptfe", raised([(3.3, 264.4), (4.2, 264.4), (4.2, 130.0), (3.3, 130.0)], z, 32), True), ("ptfe", raised([(2.3, 150.0), (3.2, 150.0), (3.2, 12.0), (2.3, 12.0)], z, 32), True)]
    return out + carrier() + symbol(-1) + symbol(1)


def lever():
    """Lever of the recirculation valve, lying outward (dispensing); frame on the valve axis at the top of the seat."""
    out = [("orange", lathe(mm([(0, 0.15), (11.6, 0.15), (11.6, 2.0), (11.2, 2.4), (0, 2.4)])), True)]
    rings = []
    for p, half, low, high in ((-12.0, 2.6, 1.2, 9.0), (-11.6, 3.8, 0.7, 11.2), (-10.6, 4.9, 0.4, 13.0), (-9.0, 5.7, 0.3, 14.3), (-6.0, 6.2, 0.3, 15.2), (-3.0, 6.3, 0.4, 15.5), (0.0, 6.3, 1.4, 15.6), (3.0, 6.25, 2.5, 15.7),
                               (6.0, 6.1, 3.6, 15.7), (10.0, 5.8, 4.7, 15.6), (17.0, 5.2, 5.6, 15.2), (26.0, 4.1, 5.8, 14.2), (32.6, 3.2, 5.6, 13.1), (33.5, 2.9, 5.8, 12.8), (33.8, 2.4, 6.3, 12.3)):
        r = min(1.5, half / 2)
        row = [(sx * (half - r) + r * math.cos(a), (low + high) / 2 + sz * ((high - low) / 2 - r) + r * math.sin(a))
               for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in (math.pi / 2 * (k + i / 5) for i in range(6))]
        rings.append([(-p * MM, t * MM, h * MM) for t, h in row])
    out.append(("orange", skin(rings), True))
    # arrow along the lever; its top falls by 1 mm there
    m = Matrix.Translation((-0.0170, 0, 0.01523)) @ Matrix.Rotation(-math.atan(0.085), 4, "Y")
    return out + [("black", ribbon([(6.0, 0), (-4.0, 0)], 0.7, m), False), ("black", flat([(-3.6, 1.5), (-3.6, -1.5), (-6.4, 0)], m), False)]


# ------------------------------------------------------------------------------------------ piston and sleeve
def piston():
    """Piston, shaft and calibration nut, which hangs in the sleeve; frame at the lower end of the sleeve."""
    z = SLEEVE_Z
    return [("ptfe", raised([(0, 345.0), (15.4, 345.0), (16.05, 345.7), (16.05, 358.4), (15.4, 359.0), (0, 359.0)], z, 96), True),
            ("black", raised([(16.0, 351.0), (16.10, 351.3), (16.10, 352.7), (16.0, 353.0)], z, 96), False),
            ("black", raised([(0, 359.0), (9.0, 359.0), (9.0, 509.0), (24.2, 509.0), (24.6, 509.4), (24.6, 512.6), (24.2, 513.0), (0, 513.0)], z, 64), True)]


SLOT = (355.6, 491.4)
FLARE = curve([(495.4, 0.0), (499.8, 0.18), (505.5, 0.47), (512, 0.77), (518, 0.91), (524, 1.0)])      # widening of the sleeve towards the cap
RIM_LOW = curve([(-29, 516.4), (-25, 518.6), (-20, 521.2), (-12, 523.6), (0, 525.4), (8, 526.9), (18, 528.6), (31, 529.6)])      # lower edge of the cap from the front to the rear
RIM_HIGH = curve([(-29, 528.4), (-20, 531.6), (-10, 534.4), (0, 536.7), (8, 537.9), (18, 538.9), (31, 539.5)])                  # its upper edge
CAP_POINTS = 96


def outline(h):
    """Section of the sleeve at height h: a circle that becomes wider at the sides and at the rear. (x, y) in millimetres."""
    w, rows = FLARE(h), []
    for i in range(CAP_POINTS):
        phi = 2 * math.pi * (i + 0.5) / CAP_POINTS
        n = Vector((math.sin(phi), -math.cos(phi)))
        wide = max(28.6 * 1.0, *(c.dot(n) + 22.6 for c in (Vector((8.35, 7.0)), Vector((-8.35, 7.0)))))
        c, r = max(((Vector((0, 0)), 28.6), (Vector((8.35, 7.0)), 22.6), (Vector((-8.35, 7.0)), 22.6)), key=lambda q: q[0].dot(n) + q[1])
        assert abs(c.dot(n) + r - wide) < 1e-6
        rows.append((1 - w) * 28.6 * n + w * (c + r * n))
    return rows


def upper_sleeve():
    """Widening upper end of the sleeve, open inside, cut obliquely under the cap."""
    rings = []
    for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.92, 1.0):
        row = []
        for i in range(CAP_POINTS):
            h = 520.0
            for _ in range(12):                                        # height and outline depend on each other
                y = outline(h)[i].y if t else 0.0
                h = 500.35 + t * (RIM_LOW(y) - 0.1 - 500.35)
            p = outline(h)[i]
            row.append((p.x * MM, p.y * MM, h * MM - SLEEVE_Z))
        rings.append(row)
    phis = [2 * math.pi * (i + 0.5) / CAP_POINTS for i in range(CAP_POINTS)]
    inner = [[(0.0252 * math.sin(a), -0.0252 * math.cos(a), top[2]) for a, top in zip(phis, row)] for row in (rings[-1], rings[0])]
    return skin(rings + inner, closed=True)


def head_cap():
    """Concave cap on top of the sleeve."""
    base = outline(526.0)
    def level(f, inset, height):
        """Outline scaled by f and drawn in by inset; height(x, y) in millimetres."""
        out = []
        for p in base:
            q = (p - p.normalized() * inset) * f
            out.append((q.x * MM, q.y * MM, height(p, q) * MM - SLEEVE_Z))
        return out
    rings = [level(0.05, 0.0, lambda p, q: RIM_LOW(q.y)), level(0.5, 0.0, lambda p, q: RIM_LOW(q.y)), level(1.0, 0.0, lambda p, q: RIM_LOW(p.y))]
    round_h = lambda y: 5.6 + 2.6 * min(1.0, max(0.0, (y + 29) / 29))                                     # the edge is rounder at the sides than at the front
    rings.append(level(1.0, 0.0, lambda p, q: RIM_HIGH(p.y) - round_h(p.y)))
    for a in (math.pi / 2 * i / 7 for i in range(1, 8)):
        rings.append(level(1.0, 4.4 * (1 - math.cos(a)), lambda p, q: RIM_HIGH(p.y) - round_h(p.y) * (1 - math.sin(a))))
    for f in (0.93, 0.8, 0.6, 0.4, 0.2, 0.05):
        rings.append(level(f, 4.4, lambda p, q: RIM_HIGH(q.y) - 1.9 * (1 - f * f)))
    return skin(rings)


def sleeve():
    """Sleeve with the volume scale, which slides and turns on the cylinder; the slot faces the front."""
    z = SLEEVE_Z
    slot = lambda half: box((0, -0.0265, sum(SLOT) / 2 * MM - z), (2 * half * MM, 0.0080, (SLOT[1] - SLOT[0]) * MM))
    shell = raised([(25.2, 353.2), (27.7, 353.2), (28.0, 353.6), (28.0, 472.0), (28.2, 482.0), (28.6, 495.0), (25.2, 495.0)], z, 128)
    liner = raised([(24.95, 353.4), (25.15, 353.4), (25.15, 494.8), (24.95, 494.8)], z, 128)
    out = [("orange", raised([(20.6, 341.3), (27.0, 341.3), (27.6, 341.9), (27.6, 353.1), (25.2, 353.1), (25.2, 347.0), (20.6, 347.0)], z, 96), True), ("board", cut(shell, slot(2.6)), True), ("black", cut(liner, slot(1.15)), True)]
    for side in (-1, 1):                                               # dark lips close the slot beside the stem of the slider
        out.append(("black", box((side * 0.00183, -0.0263, sum(SLOT) / 2 * MM - z), (0.0015, 0.0020, (SLOT[1] - SLOT[0] - 0.1) * MM)), True))
    out += [("orange", raised([(25.2, 495.05), (28.65, 495.05), (28.75, 495.4), (29.05, 499.9), (28.95, 500.3), (25.2, 500.3)], z, 128), True), ("board", upper_sleeve(), True), ("orange", head_cap(), True)]
    r, right, half = 0.02804, math.radians(-18.1), 0.0002
    for ml in [0, *range(V_MIN, V_MAX + 1, 2)]:
        long = 0.0106 if ml % 20 == 0 else 0.0053 if ml % 10 == 0 else 0.0034
        h = ZERO_Z - ml * PER_ML - z
        radius = r + (0.0004 if ml == 0 else 0.0)                       # the sleeve is wider there
        out.append(("black", patch(radius, right - long / r, right, h - half, h + half), False))
        if ml % 20 == 0:
            out.append(("black", text(str(ml) if ml else "ml", radius, math.radians(-34.0 if ml else -26.0), h + 0.0037, 0.0062, 0.86), False))
    return out


# ------------------------------------------------------------------------------------------ slider with the lock
def slider():
    """Volume slider; frame on the sleeve at the height of its pointer."""
    around = lambda r: cyl_solid(r, 0.0280)
    plate = cut(box((0, -0.00155, -0.0002), (0.0143, 0.0051, 0.0139), 0.0008), around(0.02815))
    pointer = cut(extrude([(-0.0097, 0.0), (-0.0068, 0.0017), (-0.0068, -0.0017)], -0.0014, 0.0022, "Y"), around(0.0282))
    return [("orange", plate, True), ("orange", pointer, True), ("orange", box((0, 0.0032, 0), (0.0020, 0.0064, 0.0036)), True),
            ("orange", box((0, 0.0053, -0.0005), (0.0080, 0.0026, 2 * TAB + 0.001)), True), ("orange", box((0, -0.0040, LOCK_Z), (0.0060, 0.0008, 0.0060)), True)]


def cyl_solid(r, back):
    """Upright cylinder as a cutter; its axis is back behind the frame."""
    return lathe([(0, -0.02), (r, -0.02), (r, 0.02), (0, 0.02)], Matrix.Translation((0, back, 0)), 192)


def lock():
    """Knob that clamps the slider: pointing up it is locked, turned by 180 degrees it is loose. Frame on its axis, which points to the front."""
    round_r, tip_r, reach = 5.9, 2.35, 14.0
    base = math.acos((round_r - tip_r) / reach)                          # direction of the common tangents, from the direction of the tip
    arc = lambda c, r, a, b, n: [(c[0] + r * math.sin(a + (b - a) * i / n), c[1] + r * math.cos(a + (b - a) * i / n)) for i in range(n + 1)]
    shape = lambda inset: arc((0, reach), tip_r - inset, -base, base, 12) + arc((0, 0), round_r - inset, base, 2 * math.pi - base, 40)
    rings = [[(x * MM, y, z * MM) for x, z in shape(inset)] for y, inset in ((-0.0002, 0.35), (-0.0006, 0.0), (-0.0050, 0.05), (-0.0058, 0.35), (-0.0063, 1.0), (-0.0065, 1.9))]
    face = Matrix.Translation((0, -0.00653, 0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    around = lambda a, r=4.0: (-1.3 + r * math.cos(math.radians(a)), 0.3 + r * math.sin(math.radians(a)))
    out = [("orange", skin(rings), True), ("black", ribbon([around(112 + 134 * i / 16) for i in range(17)], 0.35, face), False)]
    for end, sign in ((112, -1), (246, 1)):                              # arrow at both ends of the arc
        out.append(("black", flat([around(end, 3.2), around(end, 4.8), around(end + sign * 14)], face), False))
    for x, z, shift in ((-1.1, 6.9, 0.0), (-0.9, -1.5, 0.6)):             # closed padlock above, open one below
        shackle = [(x + shift + 0.68 * math.cos(a), z + 0.55 + 0.85 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))]
        out += [("black", flat([(x - 1.1, z - 0.9), (x + 1.1, z - 0.9), (x + 1.1, z + 0.6), (x - 1.1, z + 0.6)], face), False), ("black", ribbon(shackle, 0.36, face), False)]
    return out


# ------------------------------------------------------------------------------------------ nozzle and closure cap
def neck(i):
    """Piece of the bent nozzle after joint i; the last one ends in the clip and the outlet."""
    at, ways = nodes()[i], joint_ways()
    origin = (-at[0] * MM, 0, at[1] * MM)
    if i < BENDS - 1:
        a, b = ways[i:i + 2]
        return [hose(a, b, origin), *strip(a, b, origin, ((a, a + NOTCH), (b - NOTCH, b)))]
    a, end, low = ways[i], ARC + BEND_C[1] - OUTLET_Z, ARC + BEND_C[1] - 266.0
    out = [hose(a, end, origin), *strip(a, low, origin, ((a, a + NOTCH), (ARC + 1.1, ARC + 3.6)))]
    clip = [(167.4, 268.6), (158.9, 271.2), (156.2, 271.2), (154.7, 268.6), (154.4, 257.6), (156.0, 251.3), (166.2, 254.4), (167.6, 256.8)]
    grow = lambda inset: [(-(161.0 + (s - 161.0) * (1 - inset / 6.5)) * MM - origin[0], (262.0 + (z - 262.0) * (1 - inset / 9.5)) * MM - origin[2]) for s, z in clip]
    rings = [[(px, q, pz) for px, pz in grow(inset)] for q, inset in ((-0.0061, 0.6), (-0.0055, 0.0), (0.0055, 0.0), (0.0061, 0.6))]
    return out + [("board", skin(rings), True)]


def strap_nodes():
    """Joints of the strap with the cap on the outlet, as (distance, height)."""
    out = [Vector(STRAP_START)]
    for a in STRAP_ON:
        out.append(out[-1] + STRAP_PIECE * Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))))
    return out


def strap(i):
    """Piece i of the flat strap, bent as in the middle between its two positions."""
    a, b = strap_nodes()[i:i + 2]
    before = [0.0] + [math.radians(STRAP_ON[k + 1] - STRAP_ON[k] + STRAP_TURN[k + 1] / 2) for k in range(len(STRAP_ON) - 1)] + [0.0]
    turned = lambda v, q: Vector((v.x * math.cos(q) - v.y * math.sin(q), v.x * math.sin(q) + v.y * math.cos(q)))
    d = b - a
    t0, t1, rings = turned(d, -before[i] / 2), turned(d, before[i + 1] / 2), []
    for u in (k / 10 for k in range(11)):
        p = (u ** 3 - 2 * u * u + u) * t0 + (3 * u * u - 2 * u ** 3) * d + (u ** 3 - u * u) * t1
        v = ((3 * u * u - 4 * u + 1) * t0 + (6 * u - 6 * u * u) * d + (3 * u * u - 2 * u) * t1).normalized()
        w, h, r = STRAP_W / 2, STRAP_T / 2, 0.5
        section = [(sw * (w - r) + r * math.cos(q), sh * (h - r) + r * math.sin(q)) for k, (sw, sh) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for q in (math.pi / 2 * (k + j / 3) for j in range(4))]
        rings.append([(-(p.x - v.y * n) * MM, y * MM, (p.y + v.x * n) * MM) for y, n in section])
    out = [("orange", skin(rings), True)]
    if i < len(STRAP_ON) - 1:                                           # round end, so that no gap opens at the joint
        r, w = (STRAP_T / 2 - 0.02) * MM, (STRAP_W / 2 - 0.1) * MM
        out.append(("orange", lathe([(0, -w), (r, -w), (r, w), (0, w)], Matrix.Translation((-d.x * MM, 0, d.y * MM)) @ Matrix.Rotation(math.pi / 2, 4, "X"), 24), False))
    return out


def closure_cap():
    """Cap at the end of the strap: a cup with a flange, open to the top; frame at the end of the strap."""
    return [("orange", lathe(mm([(0, -9.8), (4.6, -9.8), (5.0, -9.4), (5.05, -1.1), (6.8, -1.1), (7.2, -0.7), (7.2, 0.7), (6.8, 1.1), (4.5, 1.1), (4.15, 0.8), (3.85, -8.0), (3.85, -8.45), (0, -8.45)]),
                             Matrix.Translation((-CAP_REACH * MM, 0, 0)), 48), True)]


def parts():
    """{link: [(material, bmesh, has_mass)]}, each in its link frame."""
    out = {"body": bottle(), "adapter": adapter(), "valve_block": valve_block(), "piston_head": piston(), "sleeve": sleeve(), "volume_slider": slider(), "volume_lock": lock(), "recirculation_valve": lever()}
    out |= {name: neck(i) for i, name in enumerate(NECK)}
    return out | {name: strap(i) for i, name in enumerate(STRAP)} | {"nozzle_cap": closure_cap()}


# ------------------------------------------------------------------------------------------ joints, frames and collision shapes
NECK = [*(f"nozzle_bend_{i}" for i in range(1, BENDS)), "nozzle"]
STRAP = [f"cap_strap_{i + 1}" for i in range(len(STRAP_ON))]
PULL = round(math.radians(STRAP_TURN[0]), 4)                    # the first joint of the strap leads the others
MIMIC = {name: ("nozzle", 1.0) for name in NECK[:-1]} | {name: (STRAP[0], round(t / STRAP_TURN[0], 6)) for name, t in zip(STRAP[1:], STRAP_TURN[1:])}
HEAD_Z = SLEEVE_Z - BLOCK_Z


def joints():
    """child: parent, type, origin, axis, lower, upper, inspection position"""
    out = {
        "adapter": ("body", "floating", (0, 0, BOTTLE_RIM), None, None, None, (0.0, 0.0, 0.0)),
        "valve_block": ("adapter", "continuous", (0, 0, BLOCK_Z - BOTTLE_RIM), Z, None, None, 0.0),
        "piston_head": ("valve_block", "prismatic", (0, 0, HEAD_Z), Z, 0.0, STROKE, round(V_SHOWN * PER_ML, 4)),
        "sleeve": ("piston_head", "continuous", (0, 0, 0), Z, None, None, 0.0),
        "volume_slider": ("sleeve", "prismatic", (0, -0.0280, ZERO_Z - V_MIN * PER_ML - SLEEVE_Z), (0, 0, -1), 0.0, SLIDE, round((V_SHOWN - V_MIN) * PER_ML, 4)),
        "volume_lock": ("volume_slider", "revolute", (0, -0.0043, LOCK_Z), (0, -1, 0), 0.0, 3.1416, 0.0),
        "recirculation_valve": ("valve_block", "revolute", (VALVE.x, 0, VALVE.z - BLOCK_Z), Z, 0.0, 1.5708, 1.5708),
    }
    before = Vector((0, 0, BLOCK_Z))
    for name, parent, (x, h) in zip(NECK, ["valve_block", *NECK], nodes()):
        at = Vector((-x * MM, 0, h * MM))
        out[name] = (parent, "revolute", tuple(at - before), Y, -0.06, round(STEP, 4), 0.12)
        before = at
    before = Vector((0, 0, BLOCK_Z))
    for name, parent, p in zip(STRAP, ["valve_block", *STRAP], strap_nodes()):
        at, turn = Vector((-p.x * MM, 0, p.y * MM)), round(PULL * (MIMIC[name][1] if name in MIMIC else 1.0), 6)
        out[name] = (parent, "revolute", tuple(at - before), Y, *sorted((0.0, turn)), turn)
        before = at
    p = strap_nodes()[-1]
    out["nozzle_cap"] = (STRAP[-1], "revolute", tuple(Vector((-p.x * MM, 0, p.y * MM)) - before), Y, -0.9, 0.5, round(-math.radians(CAP_TILT + sum(STRAP_TURN)), 4))
    return out


CONTACTS = {frozenset(p) for p in (("valve_block", NECK[0]), *zip(NECK, NECK[1:]), ("valve_block", STRAP[0]), *zip(STRAP, STRAP[1:]), (STRAP[-1], "nozzle_cap"))}
# name, link, origin, rpy, purpose
FRAMES = [
    ("bottle_volume", "body", (0, 0, 0.0800), (0, 0, 0), "container_volume"),
    ("bottle_grip", "body", (0, 0, 0.0850), (0, -math.pi / 2, 0), "grasp"),
    ("neck_adapter", "adapter", (0, 0, 0), (0, 0, 0), "tool_attachment"),
    ("bottle_neck", "body", (0, 0, BOTTLE_RIM), (0, 0, 0), "tool_attachment"),
    ("head_grip", "sleeve", (0, 0, 0.5250 - SLEEVE_Z), (0, 0, 0), "grasp"),
    ("volume_slider_pad", "volume_slider", (0, -0.0042, 0), (0, 0, 0), "control"),
    ("volume_lock_tip", "volume_lock", (0, -0.0033, 0.0150), (0, 0, 0), "control"),
    ("recirculation_valve_tip", "recirculation_valve", (-0.0320, 0, 0.0093), (0, 0, 0), "control"),
    ("dispense_outlet", "nozzle", ((nodes()[-1][0] - BEND_C[0] - BEND_R) * MM, 0, (OUTLET_Z - nodes()[-1][1]) * MM), (math.pi, 0, 0), "dispense_outlet"),
    ("nozzle_cap_tab", "nozzle_cap", (-CAP_REACH * MM, 0, 0), (0, 0, 0), "grasp"),
]


def collisions():
    q, z = math.pi / 2, BLOCK_Z
    bar = lambda x, y, h, size, tilt=0.0: ("box", (x, y, h), (0, tilt, 0), size)
    out = {
        "body": bottle_shapes(),
        "adapter": ring(0.0256, 0.0040, 0.2013 - BOTTLE_RIM, 0.0002) + ring(0.0256, 0.0110, 0.0003, 0.0054) + ring(0.0315, 0.0040, 0.0056, 0.0330) + ring(0.0300, 0.0060, 0.0330, 0.0390),
        "valve_block": [cyl((0, 0, 0.2970 - z), 0.0272, 0.0650), cyl((0, 0, 0.3350 - z), 0.0279, 0.0110), cyl((VALVE.x, 0, 0.2790 - z), 0.0092, 0.0150), bar(-0.0340, 0, 0.2790 - z, (0.0240, 0.0184, 0.0150)), cyl((VALVE.x, 0, 0.3105 - z), 0.0118, 0.0128)]
        + [bar(-0.0290, 0, 0.2960 - z, (0.0120, 0.0400, 0.0330)), bar(-0.0420, 0, 0.2990 - z, (0.0160, 0.0340, 0.0250)), bar(-0.0570, 0, 0.2990 - z, (0.0140, 0.0270, 0.0240))]
        + ring(0.0200, 0.0036, 0.3406 - z, 0.4875 - z) + [cyl((-0.0713, 0, BRANCH_Z - z), 0.0115, 0.0150, (0, q, 0)), bar(-0.1025, 0, 0.2976 - z, (0.0480, 0.0130, 0.0130)),
                                                              bar(-0.1335, 0, 0.2960 - z, (0.0150, 0.0098, 0.0125)), cyl((0, 0, 0.1382 - z), 0.0042, 0.2520)],
        "piston_head": [cyl((0, 0, 0.3520 - SLEEVE_Z), 0.0159, 0.0140), cyl((0, 0, 0.4340 - SLEEVE_Z), 0.0090, 0.1500), cyl((0, 0, 0.5110 - SLEEVE_Z), 0.0246, 0.0040)],
        "sleeve": ring(0.0280, 0.0028, 0.3413 - SLEEVE_Z, 0.5000 - SLEEVE_Z) + ring(0.0300, 0.0040, 0.5000 - SLEEVE_Z, 0.5160 - SLEEVE_Z)
        + [("box", (0, 0.0015, 0.5270 - SLEEVE_Z), (math.radians(11), 0, 0), (0.0580, 0.0560, 0.0150))],
        "volume_slider": [bar(0, -0.0021, -0.0002, (0.0148, 0.0040, 0.0139)), bar(0, 0.0032, 0, (0.0022, 0.0064, 0.0036))],
        "volume_lock": [cyl((0, -0.0033, 0), 0.0059, 0.0062, (q, 0, 0)), bar(0, -0.0033, 0.0100, (0.0060, 0.0062, 0.0130))],
        "recirculation_valve": [cyl((0, 0, 0.0013), 0.0116, 0.0022), bar(0.0010, 0, 0.0085, (0.0220, 0.0120, 0.0135)), bar(-0.0220, 0, 0.0102, (0.0240, 0.0080, 0.0088), 0.0)],
    }
    at, ways = nodes(), joint_ways()
    for i, name in enumerate(NECK[:-1]):
        middle, away = along(sum(ways[i:i + 2]) / 2)
        depth = STRIP(ways[i])
        c = middle + away * (TUBE_R - depth) / 2 - Vector(at[i])
        out[name] = [bar(-c.x * MM, 0, c.y * MM, (6.2 * MM, 0.0098, (TUBE_R + depth) * MM), -(i + 1) * STEP)]
    x, h = at[-1]
    out["nozzle"] = [bar(-(161.0 - x) * MM, 0, (261.5 - h) * MM, (0.0130, 0.0120, 0.0190)), cyl((-(BEND_C[0] + BEND_R - x) * MM, 0, (246.5 - h) * MM), TUBE_R * MM, 0.0102)]
    knots = strap_nodes()
    for i, name in enumerate(STRAP):
        d = knots[i + 1] - knots[i]
        out[name] = [bar(-d.x / 2 * MM, 0, d.y / 2 * MM, ((STRAP_PIECE - 0.6) * MM, STRAP_W * MM, STRAP_T * MM), math.atan2(d.y, d.x))]
    out["nozzle_cap"] = [(k, (c[0] - CAP_REACH * MM, c[1], c[2]), r, s) for k, c, r, s in ring(0.0060, 0.0018, -0.0085, 0.0011, 8) + [cyl((0, 0, -0.0091), 0.0050, 0.0012)]]
    return out


def sweeps():
    """The slider limits the stroke; the cap comes off the outlet first, and only then the nozzle is bent."""
    ends, out = (0, 0.5, 1), [dict(adapter=(0.0, 0.0, h)) for h in (0.0005, 0.005, 0.015, 0.025, 0.030, 0.100, 0.200, 0.260)]          # the dispenser is lifted off
    for v in ends:
        for s in ends:
            for turn, clamp in ((0.0, 0.0), (2.3, 1.6), (4.4, 3.1416)):
                out.append(dict(piston_head=s * (V_MIN + v * (V_MAX - V_MIN)) * PER_ML, volume_slider=v * SLIDE, sleeve=turn, volume_lock=clamp, recirculation_valve=s * 1.5708, valve_block=turn))
    level = -math.radians(sum(STRAP_TURN))                      # the cap is kept level until it has left the outlet
    out += [{STRAP[0]: u * PULL, "nozzle_cap": u * level} for u in (0.02, 0.05, 0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1)]
    return out + [{"nozzle": b, STRAP[0]: PULL, "nozzle_cap": c, "recirculation_valve": r} for b in (-0.06, 0.1, 0.2, STEP) for c in (-0.9, 0, 0.5) for r in (0, 1.5708)]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    run(Model("bottle_top_dispenser", parts(), joints(), FRAMES, collisions(), sweeps(), CONTACTS, mimic=MIMIC))


if __name__ == "__main__":
    main()
