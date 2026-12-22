"""Build object #176, the 100-1000 ul air-cushion pipette, in objects/laboratory/adjustable_pipette/.

    blender --background --factory-startup --python scripts/build_adjustable_pipette.py

See laboratory_model.py for the outputs and options. The shape follows the Eppendorf Research plus (order number
3123000063): outlines from its design patent USD625429S1 and section drawing US8297134B2, scaled to the 242 mm of the
data sheet and checked against photos. Tables are in millimetres, with x to the side, y forward from the axis and z up
from the lower edge of the handle. The model is in metres, front toward -Y; its origin is the outlet of the fitted tip.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import (TIP_L, Model, box, curve, cut, cyl, finish, front_text, lathe, loft, on_cylinder, patch,  # noqa: E402
                              pipette_tip, pipette_tip_collisions, ring, run, skin, smooth, text)

MM = 0.001
STROKE, BLOW_OUT = 14.7, 2.0             # button travel for 1000 ul to the first stop, and on to the second
UL_PER_TURN = 108                        # volume ring, from the manufacturer's factory adjustment table
RING_RANGE = round(900 / UL_PER_TURN * 2 * math.pi, 3)      # 1000 ul down to 100 ul
RING_SHOWN = round(-500 / UL_PER_TURN * 2 * math.pi, 3)     # 500 ul
UNITS_RATIO = UL_PER_TURN / 20           # turns of the last number drum (20 ul each) per turn of the ring
DIGIT = 2 * math.pi / 10
EJECT = 8.0

CONE_END, SLEEVE_END = -95.9, -81.4
TIP_DEPTH = 13.6                         # length of the cone inside the tip
FOOT = TIP_L / MM - TIP_DEPTH - CONE_END # the lower edge of the handle above the tip outlet
RING_BOTTOM, RING_TOP = 115.7, 125.8
BUTTON_TOP = 146.0                       # at 1000 ul
YOKE_R = 11.35                           # grey frame around the volume ring
DRUM_Y, DRUM_R, DRUM_PITCH, DRUM_TOP = 12.9, 4.4, 4.7, 87.7
GAP = 0.15                               # joint between two parts of the housing,
WALL = 2.4                               # and their thickness
X, Z = Vector((1, 0, 0)), Vector((0, 0, 1))


def at(x, y, z):
    """Table point as a model point."""
    return Vector((x * MM, -y * MM, (FOOT + z) * MM))


def turned(profile, material="white", y=0.0, seg=64, z=FOOT):
    """Turned part from (r, z) table points, about the vertical axis at y; z is the height of the table's zero."""
    return (material, lathe([(r * MM, h * MM) for r, h in profile], Matrix.Translation((0, -y * MM, z * MM)), seg=seg), True)


# ---------------------------------------------------------------------------------------- outline of the handle
HALF_WIDTH = curve([(0, 12.1), (9.4, 12.05), (12, 11.8), (15, 11.55), (20, 11.25), (27, 11.05), (40, 10.9), (50, 10.85)])
BACK = curve([(0, 12.2), (9.4, 12.15), (12, 11.8), (14.5, 11.3), (17, 10.85), (20, 10.5), (23.5, 10.25), (27.5, 10.15), (31, 10.3), (35, 10.6), (40, 11.0), (50, 11.3),
              (62, 11.45), (100, 11.5), (104, 11.55), (106, 11.9), (108, 12.9), (109.5, 14.2), (110.6, 15.8), (111.2, 17.0)])       # flares out below the hook
FRONT_PLAN = [(0, 19.8), (2, 19.6), (3.9, 18.95), (4.9, 18.4), (6.1, 17.6), (6.9, 16.6), (7.8, 14.9), (8.65, 12.9), (9.35, 10.9), (9.95, 7.9), (10.5, 4.5), (10.8, 2), (10.85, 0)]
FRONT = [(math.atan2(x, y), math.hypot(x, y)) for x, y in FRONT_PLAN]
FRONT = curve([(-a, r) for a, r in FRONT[2:0:-1]] + FRONT)
STRIP_REAR = curve([(10.5, 6.1), (20, 6.55), (30, 7.3), (45, 7.7), (90, 8.2)])            # the grey strip between the white shells
STRIP_FRONT = curve([(0, 8.15), (10, 8.6), (20, 9.4), (30, 10.1), (45, 10.55), (96, 11.1)])


def outline(th, z):
    """Point (x, y) on the handle; th runs around the axis from the back (0) over the +X side to the front (pi)."""
    th = th % (2 * math.pi)
    side = 1 if th <= math.pi else -1
    th = min(th, 2 * math.pi - th)
    a = HALF_WIDTH(z)
    if th <= math.pi / 2:
        r = 1 / math.hypot(math.sin(th) / a, math.cos(th) / BACK(z))
    else:
        r, k = FRONT(math.pi - th), 0.4 * min(1.0, (th - math.pi / 2) / 0.35) + 1e-6
        r = max(r, a) + max(k - abs(r - a), 0.0) ** 2 / (4 * k)
    return side * r * math.sin(th), -r * math.cos(th)


def angle(y, z):
    """Angle at which the outline reaches y on the +X side."""
    lo, hi = math.pi / 2, math.pi
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if outline(mid, z)[1] < y else (lo, mid)
    return lo


def front_y(x, z):
    """Depth of the front face at x."""
    lo, hi = math.pi / 2, math.pi
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if outline(mid, z)[0] > abs(x) else (lo, mid)
    return outline(lo, z)[1]


def panel(th0, th1, z0, z1, thick, columns, rows, inset=0.0, bevel=0.3, relief=None):
    """Closed piece of the housing that follows the outline, with bevelled edges. th0 and th1 are functions of z,
    z0 and z1 functions of the depth y; relief(x, y, z) raises the outer face."""
    def steps(n, edge):
        return [0.0, *(edge + (1 - 2 * edge) * i / n for i in range(n + 1)), 1.0]

    def bounds(u, z):
        th = th0(z) + u * (th1(z) - th0(z))
        y = outline(th, z)[1]
        return th, z0(y), z1(y)

    mid = (z0(0.0) + z1(0.0)) / 2
    us = steps(columns, bevel / (12.0 * abs(th1(mid) - th0(mid))))
    ss = steps(rows, bevel / (z1(0.0) - z0(0.0)))
    outer, inner = [], []
    for j, s in enumerate(ss):
        outer.append([])
        inner.append([])
        for i, u in enumerate(us):
            z = mid
            for _ in range(5):
                th, lo, hi = bounds(u, z)
                z = lo + s * (hi - lo)
            th = bounds(u, z)[0]
            (x, y), (xa, ya), (xb, yb) = outline(th, z), outline(th - 0.004, z), outline(th + 0.004, z)
            length = math.hypot(xb - xa, yb - ya)
            nx, ny = (yb - ya) / length, -(xb - xa) / length
            edge = j in (0, len(ss) - 1) or i in (0, len(us) - 1)
            out = -inset - (bevel if edge else 0.0) + (relief(x, y, z) if relief and not edge else 0.0)
            outer[-1].append(at(x + nx * out, y + ny * out, z))
            inner[-1].append(at(x - nx * (inset + thick), y - ny * (inset + thick), z))
    bm = bmesh.new()
    grids = [[[bm.verts.new(p) for p in row] for row in grid] for grid in (outer, inner)]
    for grid in grids:
        for a, b in zip(grid, grid[1:]):
            for i in range(len(a) - 1):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    rims = [[*g[0], *(row[-1] for row in g[1:]), *g[-1][-2::-1], *(row[0] for row in g[-2:0:-1])] for g in grids]
    for i, a in enumerate(rims[0]):
        j = (i + 1) % len(rims[0])
        bm.faces.new((a, rims[0][j], rims[1][j], rims[1][i]))
    return finish(bm)


def grip_waves(x, y, z):
    """Sixteen shallow waves across the back of the handle; their crests tilt from the top to the bottom."""
    q = (y + 11.5) / 11.2
    k = (97.9 - 2.85 * q - z) / (3.41 - 0.263 * q)
    fade = max(0.0, min(1.0, (k + 0.5) / 0.5, (15.5 - k) / 0.5)) * max(0.0, min(1.0, (1.05 - q) / 0.35))
    return 0.16 * fade * math.cos(2 * math.pi * k)


def prism(points, x0, x1):
    """Solid between two x values from (y, z) table points."""
    return skin([[at(x, y, z) for y, z in points] for x in (x0, x1)])


def window_height(y):
    """Half height of the side window: straight toward the front, round toward the back."""
    return 3.55 * math.sqrt(max(0.0, 1 - max(0.0, (-1.65 - y) / 3.55) ** 2))


def housing():
    """White shells, grey frame and the dark core behind their joints."""
    def rear(z):
        return angle(STRIP_REAR(z), z)

    def front(z):
        return angle(STRIP_FRONT(z), z)

    def gap(z):
        return GAP / 12.5

    def rise(y):
        return max(0.0, y / 6) ** 2 if y < 6.1 else 1.0

    window = [(y, 38.45 + s * window_height(y)) for s in (1, -1) for y in ([6.0, 5.99] + [-1.65 - 3.55 * math.sin(math.pi / 2 * i / 10) for i in range(11)])[::s]]
    window = [p for i, p in enumerate(window) if i == 0 or p != window[i - 1]]
    back = panel(lambda z: -rear(z) + gap(z), lambda z: rear(z) - gap(z), lambda y: 10.0 + rise(y), lambda y: 111.0 - 7.3 * min(1.0, max(0.0, (y - 3.0) / 1.2)), WALL, 44, 112, relief=grip_waves)
    out = [("white", cut(back, prism(window, -15, -6)), True)]
    for s in (1, -1):
        out.append(("grey", panel(lambda z: s * (rear(z) + gap(z)), lambda z: s * (front(z) - gap(z)), lambda y: 9.8, lambda y: 103.4, WALL, 4, 40, inset=0.1, bevel=0.15), True))
    out.append(("grey", panel(lambda z: -front(z) + gap(z), lambda z: front(z) - gap(z), lambda y: 0.0, lambda y: 9.4 + rise(y), 1.15, 56, 6, inset=0.1), True))

    def shell(z0, z1, rows, bevel):
        return panel(lambda z: front(z) + gap(z), lambda z: 2 * math.pi - front(z) - gap(z), z0, z1, WALL, 60, rows, bevel=bevel)

    def sill(y):
        return 0.2 + 2.6 * max(0.0, (y - 9) / 9) ** 2

    lower = shell(sill, lambda y: 65.1, 48, 0.2)
    lower = cut(lower, prism([(18.3, 38.9), (20.2, 41.4), (26, 41.4), (26, -4), (17.95, -4)], -14, 14))                      # flat label area
    lower = cut(lower, lathe([(0, 0.01875), (0.0041, 0.01875), (0.0041, 0.0260), (0, 0.0260)], Matrix.Translation(at(0, 0, 45.9)) @ Matrix.Rotation(math.pi / 2, 4, "X")))
    display = [[at(sx * x, y, 81.2 + sz * 9.2) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for x, y in ((4.3, 22), (4.3, 18.9), (3.65, 17.8), (3.65, 14))]
    upper = cut(shell(lambda y: 70.45, lambda y: 103.4, 20, 0.2), skin(display))
    floor = []
    for y in (8.2, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 17.9):
        x = outline(angle(y, 1.0), 1.0)[0] - 0.9
        floor.append([at(sx * x, y, sill(y) + h) for sx, h in ((1, 0.12), (-1, 0.12), (-1, 1.8), (1, 1.8))])
    out.append(("white", cut(skin(floor), turned([(0, -5), (10.8, -5), (10.8, 11.6), (0, 11.6)])[1]), True))
    out += [("white", lower, True), ("blue", shell(lambda y: 65.2, lambda y: 70.35, 3, 0.08), True), ("white", upper, True)]

    core = skin([[at(*(v * (1 - (WALL + 0.2) / math.hypot(*outline(2 * math.pi * i / 90, z))) for v in outline(2 * math.pi * i / 90, z)), z) for i in range(90)]
                 for z in (3.2, 6, 9, 11, 14, 17, 20, 24, 28, 34, 40, 50, 65, 85, 102)])
    core = cut(core, turned([(0, -5), (10.8, -5), (10.8, 11.6), (0, 11.6)])[1])                    # room for the ejector sleeve
    core = cut(core, turned([(0, 83), (7.1, 83), (7.1, 120), (0, 120)])[1])                        # and for the button
    core = cut(core, box(at(0, 14.6, 81.2), (0.0092, 0.0124, 0.0210)))                             # number drums
    core = cut(core, prism(window, -15, -7.6))
    out.append(("mechanism", core, True))                    # stands for the whole inside: the pipette weighs 80 g
    return out


# y and z of the centre line, half width, thickness, direction of the thickness (y, z)
HOOK = [(-34.3, 103.3, 1.8, 1.0, -0.75, 0.66), (-33.95, 103.9, 3.6, 2.1, -0.66, 0.75), (-33.2, 105.0, 5.4, 2.9, -0.55, 0.83), (-32.0, 106.5, 7.0, 3.4, -0.52, 0.85),
        (-30.5, 108.0, 8.1, 3.75, -0.50, 0.87), (-27.1, 110.8, 9.4, 4.2, -0.42, 0.91), (-23.4, 112.75, 9.95, 4.5, -0.25, 0.97), (-19.7, 113.85, 10.2, 5.0, -0.10, 0.995),
        (-16, 114.25, 10.4, 5.8, 0, 1), (-12, 113.75, 10.65, 6.7, 0, 1), (-8, 112.8, 10.95, 7.45, 0, 1), (-4, 111.8, 11.2, 8.2, 0, 1), (0, 110.75, YOKE_R, 8.9, 0, 1),
        (3, 109.75, 10.95, 9.2, 0, 1)] + [(YOKE_R * math.sin(a), 109.6, YOKE_R * math.cos(a), 9.4, 0, 1) for a in (0.45, 0.65, 0.85, 1.05, 1.22, 1.37, 1.48, 1.55)]


def hook(grow=0.0):
    """Grey yoke around the volume ring that runs out into the finger hook."""
    return loft([(at(0, y, z), X, Vector((0, -ny, nz)).normalized(), w * MM, (t / 2 + grow) * MM, 4.0 + 10.0 * min(1.0, max(0.0, (y + 16) / 14))) for y, z, w, t, ny, nz in smooth(HOOK, 3)], seg=72)


def frame():
    yoke = cut(hook(), turned([(0, 90), (7.3, 90), (7.3, 113.6), (10.35, 113.6), (10.35, 130), (0, 130)])[1])
    inlay = [(7.4, 17.4), (7.45, 18.9), (7.3, 20.1), (6.5, 20.9), (5.3, 21.15), (2.7, 21.3), (0, 21.4)]
    inlay += [(-x, y) for x, y in inlay[-2::-1]] + [(-6.3, 16.35), (-5.0, 16.05), (-2.6, 15.75), (0, 15.7), (2.6, 15.75), (5.0, 16.05), (6.3, 16.35)]
    plate = cut(hook(0.06), skin([[at(x, -y, z) for x, y in inlay] for z in (114.6, 125)]), "INTERSECT")
    return [("grey", yoke, True), ("white", plate, False), turned([(7.3, 113.4), (10.3, 113.4), (10.3, 115.1), (10.0, 115.4), (7.3, 115.4)], "grey")]


def fittings():
    """Display, adjustment seal, side window and prints of the handle."""
    out = [("glass", box(at(0, 17.7, 81.2), (0.0036, 0.0003, 0.0182)), False)]
    for s in (1, -1):
        bar = box((0, 0, 0), (0.0019, 0.0009, 0.0183), 0.0002)
        bar.transform(Matrix.Translation(at(s * 2.70, 17.65, 81.2)) @ Matrix.Rotation(s * 0.12, 4, "Z"))
        out.append(("black", bar, True))
    out.append(("grey", lathe([(0, 0.0180), (0.0040, 0.0180), (0.0040, 0.01885), (0.0038, 0.0190), (0, 0.0190)], Matrix.Translation(at(0, 0, 45.9)) @ Matrix.Rotation(math.pi / 2, 4, "X")), True))
    out.append(("white", front_text("ADJ", at(0, 19.02, 45.9), 0.0026), False))
    out.append(("grey", front_text("100 - 1000 µL", at(0, front_y(0, 63.4) + 0.05, 63.4), 0.0026,
                                   lambda x: (front_y(0, 63.4) - front_y(x / MM, 63.4)) * MM), False))

    def side(y, z=38.45):
        return -angle(y, z) if y > 0 else -math.pi / 2 - y / HALF_WIDTH(z)

    lens = panel(lambda z: side(5.85), lambda z: side(-5.05), lambda y: 38.45 - 0.97 * window_height(y), lambda y: 38.45 + 0.97 * window_height(y) + 1e-6, 0.8, 24, 8, inset=0.1, bevel=0.1)
    out += [("glass", lens, False), ("black", patch(9.45 * MM, math.radians(-122), math.radians(-54), (FOOT + 34.0) * MM, (FOOT + 42.8) * MM), False)]
    r = 9.47 * MM
    for i in range(-4, 5):                                   # adjustment scale around zero
        phi = math.radians(-88 + 7 * i)
        out.append(("white", patch(r, phi - 0.012, phi + 0.012, (FOOT + 35.9) * MM, (FOOT + (37.6 if i % 4 else 38.3)) * MM), False))
    out.append(("white", text("0", r, math.radians(-88), (FOOT + 40.2) * MM, 0.0034), False))
    out.append(("white", patch(r + 0.00002, math.radians(-89.5), math.radians(-86.5), (FOOT + 34.6) * MM, (FOOT + 36.6) * MM), False))
    return out


def cone():
    """Lower part inside the ejector sleeve: cylinder, tube and the spring-loaded tip cone."""
    outer = [(7.6, 6.0), (7.6, -27.5), (3.95, -31.5), (3.75, -80.0), (3.70, -87.2), (3.64, -87.3), (3.68, -87.4), (3.60, -91.8), (3.54, -91.9), (3.58, -92.0), (3.52, -95.2), (3.2, -95.75), (2.9, CONE_END)]
    return turned([(2.4, CONE_END), (1.6, -94.5), (1.6, 6.0), *outer], "grey", seg=56)


def button():
    zero = FOOT + RING_TOP                                   # link frame: rim of the volume ring
    up = BUTTON_TOP - RING_TOP
    return [turned([(0, -21.5), (6.3, -21.5), (6.6, -21.2), (6.6, up - 8.0), (6.45, up - 7.85), (0, up - 7.85)], z=0),
            turned([(0, up - 7.8), (6.45, up - 7.8), (6.45, up - 3.35), (6.7, up - 3.3), (7.6, up - 2.3), (7.8, up - 1.75), (7.72, up - 1.3), (7.3, up - 0.95), (5.5, up - 0.5),
                    (3.0, up - 0.13), (0, up)], "blue", z=0)], (0, 0, zero * MM)


def volume_ring():
    """Ring with a plain lower band and twenty raised drops."""
    side = [(9.85, 0.0), (9.95, 0.15), (9.9, 2.15), (9.75, 2.3), (9.88, 2.45), (9.45, 5.6), (9.02, 7.9), (8.75, 8.8), (8.3, 9.55), (7.75, 9.95), (7.35, 10.1)]
    out = [turned([(6.95, 0.0), *side, (7.2, 9.9), (7.1, 7.0), (6.95, 6.8)], z=0, seg=80)]
    path = [(9.86, 2.7, 0.05, 0.02), (9.70, 3.8, 0.28, 0.14), (9.44, 5.6, 0.60, 0.32), (9.16, 7.2, 0.88, 0.45), (8.93, 8.3, 1.02, 0.50), (8.62, 9.15, 0.98, 0.45), (8.32, 9.55, 0.78, 0.34), (8.0, 9.82, 0.35, 0.16)]
    for i in range(20):
        turn = Matrix.Rotation(2 * math.pi * (i + 0.5) / 20, 3, "Z")
        sections = []
        for k, (r, z, w, h) in enumerate(path):
            (r0, z0, *_), (r1, z1, *_) = path[max(k - 1, 0)], path[min(k + 1, len(path) - 1)]
            length = math.hypot(r1 - r0, z1 - z0)
            n = Vector(((z1 - z0) / length, 0, -(r1 - r0) / length))
            sections.append((turn @ (Vector((r, 0, z)) - 0.25 * n) * MM, turn @ Vector((0, 1, 0)), turn @ n, w * MM, (h + 0.25) * MM, 2.2))
        out.append(("white", loft(sections, seg=16), True))
    return out


THUMB_PLAN = [(11.75, 2.75), (12.2, 3.1), (12.45, 4.0), (12.5, 5.0), (12.25, 8.0), (11.95, 11.0), (11.45, 13.8), (10.8, 16.0), (9.8, 17.8), (8.8, 19.0), (6.9, 20.6), (4.9, 21.7), (2.9, 22.35), (0, 22.8)]


def thumb_piece():
    """Grey cap in front of the volume ring: a rounded shell, open at the back and cut off at a slope below."""
    polar = [(math.atan2(x, y - 5.0), math.hypot(x, y - 5.0)) for x, y in reversed(THUMB_PLAN)]
    reach, last = curve([(-a, r) for a, r in polar[2:0:-1]] + polar), polar[-1][0]
    angles = [last * (1 - i / 36) for i in range(73)]        # from the right end over the front to the left end
    arc = math.acos(2.75 / (YOKE_R + 0.3))

    def contour(inset, height, cutout=YOKE_R + 0.3):
        points = []
        for a in angles:                                     # the slim ends beside the ring keep their width
            r = reach(abs(a)) - (inset if cutout < YOKE_R else inset * min(1.0, (last - abs(a)) / 0.4))
            x, y = r * math.sin(a), 5.0 + r * math.cos(a)
            points.append(at(x, y, height(y)))
        for i in range(41):
            a = -arc + 2 * arc * i / 40
            x, y = cutout * math.sin(a), cutout * math.cos(a)
            points.append(at(x, y, height(y)))
        return points

    def top(y):
        return 114.5 - 0.066 * (y - 3.0)

    below = curve([(2.75, 107.0), (3.0, 105.7), (4.0, 104.4), (6.0, 103.2), (8.0, 102.35), (11.0, 101.1), (14.0, 99.55), (18.0, 97.45), (20.5, 96.2), (22.8, 95.6)])
    foot = [(0.7 * (1 - math.sin(a)), 0.7 * (1 - math.cos(a))) for a in (math.pi / 2 * i / 4 for i in range(5))]
    head = [(1.4 * (1 - math.cos(a)) + 0.15, 1.4 * (1 - math.sin(a))) for a in (math.pi / 2 * i / 6 for i in range(7))]
    cap = skin([contour(d, lambda y, h=h: below(y) + h) for d, h in foot] + [contour(d, lambda y, h=h: top(y) - h) for d, h in head])
    inside = skin([contour(1.35, lambda y: 80.0, 5.0), contour(1.35, lambda y: top(y) - 2.2, 5.0), contour(2.1, lambda y: top(y) - 1.5, 5.0)])
    return ("grey", cut(cap, inside), True)


def ejector():
    """Thumb piece and the complete outer sleeve move down together; the rod between them is hidden in the handle."""
    sleeve = turned([(4.15, SLEEVE_END), (4.6, SLEEVE_END), (4.95, SLEEVE_END + 0.3), (5.05, SLEEVE_END + 0.9), (5.65, -33.0), (6.05, -32.6), (7.75, -31.6), (8.25, -31.2), (8.6, -30.4),
                     (8.6, -18.2), (8.5, -18.0), (8.7, -17.8), (10.15, -14.5), (10.45, -13.7), (10.45, 9.4), (9.0, 9.4), (9.0, -13.0), (7.95, -18.0), (7.95, -29.5), (4.35, -32.5)], seg=80)
    out = [thumb_piece(), sleeve]
    for phi in (15, -128):
        out.append(("black", text("1000", 10.47 * MM, math.radians(phi), (FOOT - 8.0) * MM, 0.0036), False))
    return out


def drum(labels):
    """Number drum in its own frame; label i comes to the front when the drum has turned by i tenths."""
    out = [turned([(0, -2.2), (DRUM_R - 0.5, -2.2), (DRUM_R - 0.5, -1.7), (DRUM_R, -1.6), (DRUM_R, 2.0), (DRUM_R - 0.2, 2.2), (0, 2.2)], "dark", z=0, seg=40)]
    return out + [("white", text(label, (DRUM_R + 0.02) * MM, -i * DIGIT, 0.0002, 0.0039, 1.25), False) for i, label in enumerate(labels) if label != " "]


# the last drum carries the even numbers twice; an odd volume stands between two of them
DRUMS = {"thousands_drum": "1        0", "hundreds_drum": "0123456789", "tens_drum": "0123456789", "units_drum": "0246802468"}


def parts():
    """{link: [(material, bmesh, has_mass)]}, each in its link frame."""
    out = {"body": housing() + frame() + fittings() + [cone()], "button": button()[0], "volume_ring": volume_ring(), "ejector": ejector()}
    for name, labels in DRUMS.items():
        out[name] = drum(labels)
    return out | {"tip": pipette_tip()}


def height(z):
    return round((FOOT + z) * MM, 5)


# child: parent, type, origin, axis, lower, upper, inspection position
JOINTS = {
    "button": ("body", "prismatic", (0, 0, height(RING_TOP)), (0, 0, -1), 0.0, round((STROKE + BLOW_OUT) * MM, 5), round(STROKE * MM, 5)),
    "volume_ring": ("body", "revolute", (0, 0, height(RING_BOTTOM)), (0, 0, 1), -RING_RANGE, 0.0, RING_SHOWN),
    "ejector": ("body", "prismatic", (0, 0, 0), (0, 0, -1), 0.0, EJECT * MM, EJECT * MM),
    "thousands_drum": ("body", "revolute", (0, -DRUM_Y * MM, height(DRUM_TOP)), (0, 0, 1), -0.628, 0.0, -0.628),
    "hundreds_drum": ("body", "continuous", (0, -DRUM_Y * MM, height(DRUM_TOP - DRUM_PITCH)), (0, 0, 1), None, None, round(5 * DIGIT, 3)),
    "tens_drum": ("body", "continuous", (0, -DRUM_Y * MM, height(DRUM_TOP - 2 * DRUM_PITCH)), (0, 0, 1), None, None, 0.0),
    "units_drum": ("body", "continuous", (0, -DRUM_Y * MM, height(DRUM_TOP - 3 * DRUM_PITCH)), (0, 0, 1), None, None, 0.0),
    "tip": ("body", "floating", (0, 0, 0), None, None, None, (0.0, 0.0, -0.030)),
}
MIMIC = {"units_drum": ("volume_ring", UNITS_RATIO)}
# name, link, origin, rpy, purpose
FRAMES = [
    ("handle_grip", "body", (0, 0, height(60.0)), (0, -math.pi / 2, 0), "grasp"),
    ("finger_hook", "body", (0, 0.0190, height(111.3)), (0, 0, 0), "wall_mount"),
    ("tip_cone", "body", (0, 0, height(CONE_END)), (math.pi, 0, 0), "tool_attachment"),
    ("button_top", "button", (0, 0, round((BUTTON_TOP - RING_TOP) * MM, 5)), (0, 0, 0), "control"),
    ("volume_ring_grip", "volume_ring", (0, 0, 0.0065), (0, 0, 0), "control"),
    ("ejector_pad", "ejector", (0, -0.0165, height(113.6)), (0, 0, 0), "control"),
    ("tip_volume", "tip", (0, 0, 0.0400), (0, 0, 0), "container_volume"),
    ("tip_outlet", "tip", (0, 0, 0), (math.pi, 0, 0), "dispense_outlet"),
]


def collisions():
    """Rings of boxes keep the tip, ejector sleeve and volume ring hollow."""
    def block(y0, y1, z0, z1, width):
        return ("box", (0, -(y0 + y1) / 2 * MM, height((z0 + z1) / 2)), (0, 0, 0), (width * MM, (y1 - y0) * MM, (z1 - z0) * MM))

    up = (BUTTON_TOP - RING_TOP) * MM
    return {
        "body": [cyl((0, 0, height(56.5)), 0.0112, 0.0890), block(6.0, 19.0, 3.0, 95.0, 17.0), cyl((0, 0, height(109.8)), YOKE_R * MM, 0.0088), block(-19.0, -8.0, 110.6, 116.8, 20.0),
                 ("box", (0, 0.0232, height(112.4)), (0.28, 0, 0), (0.0195, 0.0100, 0.0042)), ("box", (0, 0.0307, height(107.6)), (0.95, 0, 0), (0.0140, 0.0085, 0.0034)),
                 cyl((0, 0, height((CONE_END - 82.0) / 2)), 0.0036, 0.0139)],
        "button": [cyl((0, 0, (up - 0.0215) / 2), 0.0066, up + 0.0205), cyl((0, 0, up - 0.0018), 0.0078, 0.0030)],
        "volume_ring": ring(0.0099, 0.0028, 0.0, 0.0101),
        "ejector": (ring(0.0053, 0.0011, height(SLEEVE_END), height(-32.5), 8) + ring(0.0086, 0.0010, height(-32.0), height(-18.0), 10) + ring(0.01045, 0.0012, height(-15.0), height(-0.5), 12)
                    + [block(12.0, 22.6, 111.6, 113.9, 21.0), block(21.2, 22.7, 97.0, 112.0, 12.0)]
                    + [("box", (s * 0.0109, -0.0125, height(106.8)), (0, 0, s * 0.12), (0.0014, 0.0145, 0.0120)) for s in (1, -1)]),
        **{name: [] for name in DRUMS},
        "tip": pipette_tip_collisions(),
    }


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sweeps = [dict(button=b * MM, volume_ring=v, hundreds_drum=-2 * v, ejector=e * MM, tip=(0, 0, -t * MM)) for b in (0, 5, STROKE, STROKE + BLOW_OUT) for v in (0, 0.1, 0.2)
              for e, t in ((0, 0), (4, 3.2), (EJECT, 7.2), (0, 30))]               # the sleeve pushes the tip ahead of it
    run(Model("adjustable_pipette", parts(), JOINTS, FRAMES, collisions(), sweeps, mimic=MIMIC))


if __name__ == "__main__":
    main()
