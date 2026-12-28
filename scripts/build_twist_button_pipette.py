"""Build object #179, the 20-200 ul pipette with a twist button, in objects/laboratory/twist_button_pipette/.

    blender --background --factory-startup --python scripts/build_twist_button_pipette.py

See laboratory_model.py for the outputs and options. The shape follows the Socorex Acura manual 825, 20-200 ul (order number
825.0200), measured in a photo of its catalogue and in two photos of a used one, front and side. Tables are in millimetres,
the model is in metres, front toward -Y; its origin is the outlet of the fitted tip.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import (Model, box, curve, cut, cyl, extrude, glyphs, lathe, patch, pipette_tip, ring, run, skin,  # noqa: E402
                              smooth, text, tip_volume)

MM = 0.001
UL_PER_TURN = 10                         # the last number drum turns with the button and has 50 marks of 0.2 ul
MM_PER_UL = 0.075                        # piston travel, for a spindle with a pitch of 0.75 mm
STROKE, BLOW_OUT = 200 * MM_PER_UL, 1.8  # button travel for 200 ul to the first stop, and on to the second
DIAL_RANGE = round(180 / UL_PER_TURN * 2 * math.pi, 3)       # 200 ul down to 20 ul
SHOWN = 172                              # ul in the inspection position
DIAL_SHOWN = round((SHOWN - 200) / UL_PER_TURN * 2 * math.pi, 3)
DIGIT = 2 * math.pi / 10
EJECT = 4.2
MM_PER_TURN = 2.0                        # ejector height screw, for a span of 4 mm
LOWEST, HIGHEST = -0.9, 3.1
SWITCH = 3.1                             # calibration lock, from LOCK down to CAL
FONT = "Inter.woff2"                     # a grotesque like the prints on the pipette, with a flag on the 1
H = 1.34                                 # Inter is smaller than the built-in font at the same size

SHOULDER, FLUTES, CAP = 253.4, 270.3, 278.05
COLUMN_R, BORE_R = 7.6, 7.75
SEAM = 246.2
DRUM_R, CAVITY_R = 10.4, 10.65
NOZZLE = 45.2                            # lower end of the tip cone
SLEEVE = 50.6                            # lower end of the ejector sleeve, 1 mm above the tip
SCREW = 118.6                            # lower edge of the fluted collar
LOCK_Z = 171.35
Z = (0, 0, 1)


def at(x, y, z):
    return Vector((x, y, z)) * MM


def turned(profile, material, zero=0.0, seg=64, groove=None):
    """Turned part from (r, z) table points; zero is the height of the link frame."""
    return material, lathe([(r * MM, (z - zero) * MM) for r, z in profile], seg=seg, groove=groove), True


# ---------------------------------------------------------------------------------------- outline of the handle
# half width, depth of the front and of the back, and the depth at which the handle is widest, by height
SIDE = curve([(148, 12.1), (155, 12.25), (163, 12.35), (171, 12.5), (177, 12.7), (185, 12.8), (196, 12.89), (205, 12.89), (215, 12.83), (222, 12.75), (228, 12.69), (235, 12.58), (240, 12.47), (SEAM, 12.3)])
FRONT = curve([(144, 11.05), (150, 11.17), (165, 11.32), (173, 11.5), (188, 11.56), (205, 11.58), (215, 11.63), (222, 11.69), (229, 11.73), (240, 11.75), (SEAM, 11.75)])
BACK = curve([(144, 16.39), (150, 16.87), (152, 17.27), (156.5, 18.24), (161, 18.62), (166, 18.81), (170.4, 19.06), (175, 19.25), (180, 19.59), (185, 19.79), (194, 19.9), (205, 19.96), (215, 20.02), (222, 20.07), (235, 20.13)])
WIDEST = curve([(236, 2.0), (SEAM, 0.0)])
SQUARE = curve([(144, 2.5), (152, 2.5), (170, 2.45), (188, 2.36), (213, 2.37), (225, 2.42), (231, 2.5), (237, 2.62), (241, 2.5), (244, 2.2), (SEAM, 2.0)])  # exponent of the front
EDGE = curve([(149, 10.25), (152, 10.2), (157, 10.05), (165, 9.8), (176, 9.45), (188, 9.14), (196, 9.13), (205, 9.18), (215, 9.29), (222, 9.46), (228, 9.65), (231, 9.8), (237, 10.2)])     # front edge of the back shell
BACK_N, STEP = 3.1, 0.5                  # the back shell stands out by a step
UNDERSIDE = curve([(-14, 144.6), (0, 144.6), (4.1, 144.65), (7.1, 145.0), (9.6, 145.43), (12.0, 146.15), (14.5, 147.1), (16.5, 148.2), (17.9, 149.25)])            # lower edge of the handle by depth,
UNDER_R = curve([(0, 0.4), (9, 2.3), (17, 2.6)])                                                                                                       # its rounding,
SHELL_END = curve([(-9, 152.2), (-7.6, 151.0), (-6.4, 149.9), (-4.5, 149.0), (-1.7, 148.5), (3.9, 148.87), (11.05, 150.1), (14.5, 151.06), (18.4, 152.4)])    # and the lower edge of the back shell
DOME = [(11.72, 246.4), (11.62, 246.7), (11.5, 247.6), (11.25, 248.8), (10.85, 250.0), (10.2, 251.1), (9.4, 252.05), (8.6, 252.8), (8.0, 253.25), (7.7, 253.4)]


def front_y(x, z, grow=0.0):
    """Depth of the front face at x."""
    c, n = WIDEST(z), SQUARE(z)
    return c - (FRONT(z) + grow + c) * max(0.0, 1 - min(1.0, abs(x) / (SIDE(z) - STEP + grow)) ** n) ** (1 / n)


def core_ring(z, grow=0.0, count=112):
    """Outline (x, y) of the handle without its back shell, from the front over the +X side."""
    c, out = WIDEST(z), []
    for i in range(count):
        t = 2 * math.pi * i / count
        s, k = math.sin(t), math.cos(t)
        n, depth = (SQUARE(z), FRONT(z) + c) if k > 0 else (BACK_N, BACK(z) - STEP - c)
        out.append((math.copysign(abs(s) ** (2 / n), s) * (SIDE(z) - STEP + grow), c - math.copysign(abs(k) ** (2 / n), k) * (depth + grow)))
    return out


def core():
    """Handle without the back shell: rounded lower end, a fine seam, and the domed shoulder with a facet behind the button."""
    rings = []
    for i in range(6):                                       # the lower edge rises toward the back
        a = math.pi / 2 * i / 5
        rings.append([])
        for x, y in core_ring(148):
            lift, inset = UNDER_R(y) * (1 - math.cos(a)), UNDER_R(y) * (1 - math.sin(a))
            r = math.hypot(x, y - 2)
            rings[-1].append(at(x * (1 - inset / r), 2 + (y - 2) * (1 - inset / r), UNDERSIDE(y) + lift))
    rings += [[at(x, y, z) for x, y in core_ring(z)] for z in (153.5, 157, 161, 165, 170, 175, 180, 185, 190, 195, 200, 205, 210, 215, 220, 225, 230, 234, 237, 239, 241, 242.5, 244, 245.2, 246.0)]
    rings += [[at(x, y, z) for x, y in core_ring(SEAM, -0.35)] for z in (246.02, 246.36)]
    circle = [(math.sin(2 * math.pi * i / 112), -math.cos(2 * math.pi * i / 112)) for i in range(112)]
    rings += [[at(x * r, y * r, z) for x, y in circle] for r, z in DOME]
    facet = [(0.8, 247.7), (0.8, 249.3), (1.2, 250.2), (2.6, 251.5), (4.6, 252.7), (6.2, 253.7), (17, 254), (17, 247.7)]
    return cut(skin(rings), extrude([(y * MM, z * MM) for y, z in facet], -0.0150, 0.0150, "X"))


# The back shell bends around the finger into the hook. Its cross sections turn about a horizontal line through PIVOT; phi is
# their angle in degrees, 0 for a level one, and rho the distance from that line.
PIVOT_Y, PIVOT_Z = 33.0, 235.0
# crest of the shell: depth, height, half width
CREST = [(-8.45, 235, 12.6), (-8.45, 239, 12.47), (-8.3, 241.5, 12.35), (-7.8, 244, 12.2), (-4.6, 246.25, 11.95), (-1.2, 247.45, 11.7), (1.2, 248.15, 11.6), (6.07, 248.9, 11.35), (11.64, 250.22, 11.05),
         (15.85, 251.11, 10.95), (20.55, 251.95, 10.8), (26.4, 252.02, 10.35), (31.15, 252.04, 9.3), (35.78, 251.88, 8.13), (39.35, 250.87, 7.77), (41.49, 249.33, 7.8), (42.96, 247.94, 7.8), (44.14, 246.68, 7.8),
         (44.81, 245.47, 7.8), (45.82, 243.4, 7.8)]
CREST = [(math.degrees(math.atan2(z - PIVOT_Z, PIVOT_Y - y)), math.hypot(z - PIVOT_Z, PIVOT_Y - y), w) for y, z, w in CREST]
LAST = CREST[-1][0]
OUTER, HALF = curve([(a, r) for a, r, _ in CREST]), curve([(a, w) for a, _, w in CREST])
INNER = curve([(0, 12.87), (18.4, 13.15), (35.8, 13.78), (49.7, 14.3), (63.4, 14.83), (76.4, 15.01), (90, 14.94), (105, 14.66), (118, 14.5), (128, 14.4), (136, 14.47), (LAST, 14.17)])   # underside
CREST_R = curve([(0, 0.25), (8, 0.3), (12, 0.45), (16, 0.8), (20, 1.4), (25, 2.0), (38, 2.2), (100, 1.9), (124, 1.6), (138, 1.0), (LAST, 0.4)])                  # rounding of the crest
LEAN = curve([(0, 2.4), (8, 1.75), (12, 1.3), (16, 0.6), (21, 0.0)])                                                                                            # the front edge is narrower
HOLLOW = curve([(16, 0.0), (30, 0.3), (50, 0.9), (100, 1.0), (124, 0.7), (LAST, 0.0)])                                                                          # dip of the upper face
WIDE_AT = curve([(0, 0.633), (14, 0.60), (22, 0.60), (36, 0.50), (LAST, 0.5)])                                                          # widest point between underside and crest
HOOK_N = curve([(0, BACK_N), (30, 2.7), (40, 2.6), (90, 2.6), (95, 2.4), (LAST, 2.4)])
TONGUE, TAPER = 34.3, 12.0             # the end of the hook narrows to a round tongue over these degrees and thins at its edge


def shell_ring(inner, wide, w, n, edge, outer, r, hollow):
    """Closed outline (x, rho) of a cross section of the back shell, from the middle of the back around over the +X side."""
    half = []
    for i in range(17):
        t = math.pi / 2 * i / 16
        half.append((w * math.sin(t) ** (2 / n), wide - (wide - inner) * math.cos(t) ** (2 / n)))
    for i in range(1, 11):
        s = i / 10
        half.append((w - (w - edge) * s ** 2.7, wide + (outer - r - wide) * s))
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        half.append((edge - r * (1 - math.cos(a)), outer - r * (1 - math.sin(a))))
    for i in range(1, 7):
        s = 1 - i / 6
        half.append(((edge - r) * s, outer - hollow * (1 - s * s)))
    return half + [(-x, rho) for x, rho in half[-2:0:-1]]


def back_shell():
    """Raised back of the handle, which runs out into the finger hook."""
    rings = []
    for z in (None, 154, 158, 162, 166, 170, 174, 178, 182, 186, 190, 195, 200, 205, 210, 215, 220, 225, 230, 235):
        h = z or 151.0
        edge = EDGE(h)
        outline = shell_ring(-BACK(h), -WIDEST(h), SIDE(h), BACK_N, edge, -front_y(edge - 0.25, h) + 0.42, 0.25, 0.0)
        rings.append([at(x, -rho, z or SHELL_END(-rho)) for x, rho in outline])
    for phi in [36 * i / 15 for i in range(1, 15)] + [36 + (LAST - 44) * i / 41 for i in range(42)] + [LAST - 8 * math.cos(math.pi / 2 * k / 11) for k in range(1, 12)]:
        inner, outer = INNER(phi), OUTER(phi)
        f = max(0.02, 1 - max(0.0, (phi - LAST + TONGUE) / TONGUE) ** 2.2) ** (1 / 2.2)
        g = max(0.15, math.sqrt(max(0.0, 1 - max(0.0, (phi - LAST + TAPER) / TAPER) ** 2)))
        mid = (inner + outer) / 2
        inner, outer, w = mid + (inner - mid) * g, mid + (outer - mid) * g, HALF(phi) * f
        r = min(CREST_R(phi), (outer - inner) * 0.4, w * 0.8)
        wide = inner + (outer - r - inner) * WIDE_AT(phi)
        outline = shell_ring(inner, wide, w, HOOK_N(phi), max(w - LEAN(phi), r + 0.01), outer, r, HOLLOW(phi) * f * g)
        c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        rings.append([at(x, PIVOT_Y - rho * c, PIVOT_Z + rho * s) for x, rho in outline])
    return skin(rings)


def rounded(x0, x1, z0, z1, r, steps=8, along=0):
    """Rounded rectangle as (x, z) points; along adds points on the straight sides."""
    corners = ((x1 - r, z1 - r), (x0 + r, z1 - r), (x0 + r, z0 + r), (x1 - r, z0 + r))
    out = []
    for k, (x, z) in enumerate(corners):
        out += [(x + r * math.cos(a), z + r * math.sin(a)) for a in (math.pi / 2 * (k + i / steps) for i in range(steps + 1))]
        (xa, za), xb, zb = out[-1], *(c + r * d for c, d in zip(corners[(k + 1) % 4], ((0, 1), (-1, 0), (0, -1), (1, 0))[k]))
        out += [(xa + (xb - xa) * i / (along + 1), za + (zb - za) * i / (along + 1)) for i in range(1, along + 1)]
    return [(x * MM, z * MM) for x, z in out]


def window():
    return extrude(rounded(-3.45, 3.45, 179.05, 203.95, 1.3), -0.0145, -0.0080, "Y")


def housing():
    """Handle in one piece, with room for the button, the ejector, the number drums, the display and the calibration lock."""
    bm = cut(core(), back_shell(), "UNION")
    bm = cut(bm, turned([(0, 233.6), (BORE_R, 233.6), (BORE_R, 260), (0, 260)], "bone")[1])
    for y0, y1, half in ((8.75, 10.6, 7.25), (7.0, 9.0, 1.15)):                              # plate and pin of the ejector
        bm = cut(bm, box(at(0, (y0 + y1) / 2, 250.3), (2 * half * MM, (y1 - y0) * MM, 0.0160)))
    bm = cut(bm, turned([(8.3, 178.6), (CAVITY_R, 178.6), (CAVITY_R, 204.5), (8.3, 204.5)], "bone")[1])
    bm = cut(bm, extrude(rounded(-5.38, 5.38, 174.04, 206.31, 2.25), -0.0150, -0.0106, "Y"))
    bm = cut(bm, window())
    bm = cut(bm, extrude(rounded(-1.36, 1.36, 166.88, 172.7, 1.355), -0.0150, (1.35 - FRONT(LOCK_Z)) * MM, "Y"))       # slot of the calibration lock
    return cut(bm, turned([(0, 100), (9.6, 100), (9.6, 152), (0, 152)], "bone")[1])          # the barrel starts here


def printed(body, size, x, z, stretch=1.0, upward=False, bold=0.0, lift=0.03):
    """Print on the front face, centred on (x, z); stretch widens the letters."""
    bm = glyphs(body, size * MM * H, bold / H, FONT)
    for _ in range(2):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > size * MM / 5], cuts=1)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for v in bm.verts:
        a, b = v.co.x / MM * stretch, v.co.y / MM
        px, pz = (x - b, z + a) if upward else (x + a, z + b)
        v.co = at(px, front_y(px, pz) - lift, pz)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    return bm


def dash(x0, x1, z0, z1, lift=0.03):
    """Printed bar on the front face."""
    bm = bmesh.new()
    rows = [[bm.verts.new(at(x, front_y(x, z) - lift, z)) for x in (x0, (x0 + x1) / 2, x1)] for z in (z0, z1)]
    for i in range(2):
        bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    return bm


def display():
    """Orange frame of the volume display with rounded edges, its pointer, and the mounting notches at its lower end."""
    def loop(half, z0, z1, r, depth):
        return [Vector((x, (front_y(x / MM, z / MM) + depth) * MM, z)) for x, z in rounded(-half, half, z0, z1, r, along=9)]

    outer = [(5.30, 174.12, 206.23, 2.2, 1.0), (5.30, 174.12, 206.23, 2.2, 0.62), (5.22, 174.2, 206.15, 2.12, 0.36), (4.98, 174.44, 205.91, 1.9, 0.18), (4.6, 174.8, 205.5, 1.7, 0.10)]
    inner = [(3.55, 178.95, 204.05, 1.4, 0.08), (3.46, 179.04, 203.96, 1.32, 0.16), (3.46, 179.04, 203.96, 1.32, 1.0)]
    out = [("apricot", skin([loop(*row) for row in outer + inner], closed=True), True)]
    out.append(("white", extrude([(-1.0 * MM, 0.20568), (1.0 * MM, 0.20568), (0.12 * MM, 0.20325), (-0.12 * MM, 0.20325)], -0.01198, -0.0110, "Y"), True))
    hole = bmesh.new()
    hole.faces.new([hole.verts.new(at(x, front_y(x, z) - 0.01, z)) for x, z in ((0.98 * math.cos(a), 174.06 + 0.92 * math.sin(a)) for a in (math.pi * i / 12 for i in range(13)))][::-1])
    out.append(("black", hole, False))
    for s in (1, -1):
        out.append(("black", dash(*sorted((s * 1.15, s * 3.25)), 174.74, 175.17, lift=-0.05), False))
        out.append(("white", dash(*sorted((s * 1.2, s * 3.1)), 174.57, 174.74, lift=-0.05), False))
    return out


def prints():
    out = [("dark", printed("autoclavable", 2.97, 0.0, 237.57, 0.86, bold=0.004), False), ("dark", printed("20-200 µl", 4.58, 0.05, 231.77, 0.81, bold=0.014), False)]
    out += [("dark", printed("LOCK", 1.85, -3.6, 169.05, 0.95 * 1.426 / H, True, 0.05), False), ("dark", printed("CAL", 1.85, 3.57, 169.35, 0.95 * 1.379 / H, True, 0.05), False)]
    out += [("dark", dash(-2.83, -1.62, 171.42, 171.83), False), ("dark", dash(1.55, 2.78, 167.3, 167.7), False)]
    for s in (1, -1):                                        # fine line along both sides
        bm = bmesh.new()
        rows = []
        for i in range(21):
            z = 190.3 + 40.4 * i / 20
            rows.append([bm.verts.new(at(s * (SIDE(z) + 0.03), y, z)) for y in (3.26, 3.52)])
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]) if s > 0 else (a[1], a[0], b[0], b[1]))
        out.append(("cobalt", bm, False))
    return out


def barrel():
    """White lower part: the cover, which holds the ejector, and the shaft that ends in the tip cone."""
    cover = [(2.0, 151.9), (9.55, 151.9), (9.55, 146), (10.66, 145.6), (10.66, 140.0), (10.62, 138.0), (10.52, 135.0), (10.35, 132.5), (10.1, 130.2), (9.75, 128.0), (9.3, 126.0), (9.0, 125.3), (8.6, 124.95), (8.1, 124.8)]
    inside = [(7.55, 124.8), (7.5, 125.0), (7.5, 136.0), (3.5, 136.0), (3.5, 117.0), (3.35, 62.0), (2.95, 53.0), (2.73, 50.0), (2.62, 46.0), (2.5, 45.5), (2.25, NOZZLE), (1.3, NOZZLE), (1.2, 45.5), (1.2, 60.0), (2.0, 62.0)]
    return [turned(cover + inside, "white", seg=96), ("dark", text("200 µl", 10.68 * MM, 0.0415, 136.7 * MM, 3.4 * MM * H, 1.008, bold=0.005, font=FONT), False)]


# ---------------------------------------------------------------------------------------- moving parts
def volume_dial():
    """Column of the button: it turns as a whole and is fluted at the top. The link frame lies in the shoulder."""
    def flute(r, z, a):
        fade = min(1.0, (z / MM - FLUTES + SHOULDER) / 0.6)
        return 0.5 * MM * (max(0.0, math.cos(32 * a) - 0.2) / 0.8) ** 0.7 * fade if fade > 0 and r > 7.0 * MM else 0.0

    top, edge = CAP - SHOULDER, FLUTES - SHOULDER
    side = [(COLUMN_R - 0.2, -2.4), (COLUMN_R, -2.2), (COLUMN_R, edge - 0.12), (COLUMN_R - 0.12, edge), (COLUMN_R - 0.13, edge + 0.15), (COLUMN_R - 0.13, edge + 0.65), (COLUMN_R - 0.13, top - 0.35), (COLUMN_R - 0.45, top)]
    return [turned([(6.1, top), (6.1, -2.4), *side], "bone", seg=256, groove=flute)]


def button_cap():
    """Loose colour cap; the link frame lies at its lower edge."""
    return [turned([(0, 0.05), (6.9, 0.05), (7.0, 0.35), (7.0, 0.6), (7.45, 0.8), (7.5, 1.3), (7.35, 1.85), (7.0, 2.15), (6.0, 2.42), (4.0, 2.78), (2.0, 2.97), (0, 3.02)], "apricot", seg=96)]


PAD = [(0, 9.28), (1.5, 9.16), (2.95, 8.8), (4.3, 8.21), (5.4, 7.53), (6.3, 6.87), (7.15, 6.29), (8.0, 5.9), (8.9, 5.81), (9.75, 6.1), (10.35, 6.81), (10.7, 7.88), (10.9, 9.66), (11.0, 11.99), (11.0, 14.8), (10.85, 18.54),
       (10.45, 22.0), (9.6, 25.36), (8.2, 27.89), (6.2, 29.48), (3.4, 30.41), (0, 30.69)]
PAD_TOP = curve([(4.5, 255.5), (6, 255.81), (8.5, 256.86), (11, 257.75), (15, 258.91), (20, 259.85), (25, 260.43), (30, 261.02), (32, 261.27)])
PAD_THICK = curve([(5.9, 2.2), (9.9, 2.6), (14.6, 2.8)])


def pad():
    """Ejector pad: a plate that embraces the button, with rounded rims and a slightly dished top."""
    half = smooth(PAD, 4)
    outline = half + [(-x, y) for x, y in half[-2:0:-1]]
    count, thick = len(outline), 2.8

    def inset(d):
        """Outline moved inward."""
        points = []
        for i in range(count):
            (x0, y0), (x1, y1), (x, y) = outline[i - 1], outline[(i + 1) % count], outline[i]
            length = math.hypot(x1 - x0, y1 - y0)
            points.append((x - (y1 - y0) / length * d, y + (x1 - x0) / length * d))
        return points

    def shrunk(k):
        """Beyond the rim the outline shrinks toward the middle."""
        return [(x * k, 15.9 + (y - 15.9) * k) for x, y in inset(1.6)]

    def layer(points, below, dish=0.0):
        return [at(x, y, PAD_TOP(y) - below * PAD_THICK(y) / thick - dish * max(0.0, 1 - (x / 9.5) ** 2)) for x, y in points]

    r, turn = 1.05, [math.pi / 2 * i / 5 for i in range(6)]
    rings = [layer(shrunk(k), thick) for k in (0.02, 0.5, 0.85, 1.0)]
    rings += [layer(inset(r * (1 - math.sin(a))), thick - r * (1 - math.cos(a))) for a in turn]
    rings += [layer(outline, 1.5)] + [layer(inset(r * (1 - math.cos(a))), r * (1 - math.sin(a))) for a in turn]
    rings += [layer(inset(d), below) for d, below in ((1.25, 0.02), (1.32, 0.2), (1.45, 0.2), (1.52, 0.03))]                 # fine groove around the soft top
    rings += [layer(shrunk(k), 0.03, 0.55 * (1 - k)) for k in (1.0, 0.92, 0.8, 0.62, 0.42, 0.2, 0.02)]
    return skin(rings)


def ejector():
    """Pad on a plate and a pin, which slide into the shoulder. The rod between them and the carrier of the height screw is hidden in the handle."""
    plate = [[at(sx * (7.0 + lift), y, z + (PAD_TOP(y) - 258.0) * k) for sx, y in ((-1, 9.0), (1, 9.0), (1, 10.35 + lift), (-1, 10.35 + lift))] for z, lift, k in ((247.2, 0, 0), (253.4, 0, 0), (255.0, 0.35, 0.5), (256.4, 0.9, 1.0))]
    pin = lathe([(0, 0.2470), (0.0009, 0.2470), (0.0009, 0.2562), (0, 0.2562)], Matrix.Translation((0, 0.00875, 0)), seg=24)
    return [("bone", pad(), True), ("bone", skin(plate), True), ("white", pin, True), turned([(5.2, 122.4), (6.8, 122.4), (6.8, 130.0), (5.2, 130.0)], "white", seg=48)]


def height_screw():
    """Fluted collar that sets the height of the ejector sleeve; the link frame lies at its lower edge."""
    def notch(r, z, a):
        h = z / MM                                           # pointed arches that open into the slope below
        if not -2.4 < h < 1.35 or r < 4.55 * MM:
            return 0.0
        reach = 0.62 * math.sqrt(min(1.0, (1.35 - h) / 1.6))
        off = abs((a * 16 / (2 * math.pi) + 0.5) % 1 - 0.5) * 2
        return 1.25 * MM * min(1.0, (1.35 - h) / 0.9, (h + 2.4) / 0.9) * math.sqrt(1 - (off / reach) ** 2) if off < reach else 0.0

    side = [(7.35, 11.0), (7.35, 1.9)] + [(7.35, 1.4 - 0.12 * i) for i in range(12)] + [(7.33 - 2.75 * i / 9, -0.05 - 2.55 * i / 9) for i in range(10)]
    collar = turned([(4.5, -2.6), (4.5, 0.6), (7.0, 3.3), (7.0, 11.0), *side], "white", seg=256, groove=notch)
    return [collar, ("white", box(at(-7.45, 0.2, 4.4), (0.0006, 0.0016, 0.0032), 0.0002), True)]


def ejector_sleeve():
    return [turned([(3.65, SLEEVE), (3.95, SLEEVE), (4.2, SLEEVE + 0.12), (4.28, SLEEVE + 0.45), (4.3, 80.0), (4.42, 115.0), (4.42, 119.6), (3.75, 119.6), (3.65, 60.0)], "white")]


def drum(labels, z, z0, z1, last):
    """Number drum around the axis of the pipette, digits read from below; label i comes to the front after i tenths of a turn. The link
    frame lies at the middle of the digits, at height z. The last drum has the fine marks, the others the cogs that carry a digit on."""
    out = [turned([(8.55, z0), (DRUM_R, z0), (DRUM_R, z1), (8.55, z1)], "dark", z, seg=100)]
    r = (DRUM_R + 0.02) * MM
    out += [("print", text(label, r, -i * DIGIT, 0.0, 4.75 * MM * H, 1.02 * 1.33 / H, True, 0.02 / H, FONT), False) for i, label in enumerate(labels) if label != " "]
    if last:
        for i in range(50):
            phi = 2 * math.pi * i / 50
            out.append(("print", patch(r, phi - 0.0175, phi + 0.0175, (201.7 - z if i % 5 else 199.65 - z) * MM, (204.1 - z) * MM), False))
        return out
    out.append(turned([(8.6, z1), (9.7, z1), (9.7, z1 + 1.25), (8.6, z1 + 1.25)], "black", z, seg=60))
    return out + [("dark", box(at(DRUM_R - 0.45, 0, z1 + 0.4 - z), (0.0008, 0.0019, 0.0010), 0.0001, Matrix.Rotation(2 * math.pi * (i + 0.5) / 20, 4, "Z")), False) for i in range(20)]


# labels, height of the digits, lower and upper end
DRUMS = {"hundreds_drum": ("2       01", 186.3, 178.8, 187.75), "tens_drum": ("0123456789", 192.0, 189.35, 193.6), "units_drum": ("0123456789", 197.6, 194.95, 204.3)}


def calibration_lock():
    """Round slide in the slot below the display; the link frame lies on the front face."""
    knob = [(0, -0.35), (0.78, -0.35), (0.82, -0.05), (1.18, -0.05), (1.24, -0.15), (1.24, -1.0), (0, -1.0)]
    return [("dark", lathe([(r * MM, h * MM) for r, h in knob], Matrix.Rotation(math.pi / 2, 4, "X"), seg=40), True)]


# 200 ul tip, (r, z) in metres from the outlet up
TIP_L = 0.0496
TIP_OUTER = [(0.00040, 0.0), (0.00075, 0.0050), (0.00105, 0.0100), (0.00137, 0.0150), (0.00173, 0.0200), (0.00210, 0.0250), (0.00246, 0.0300), (0.00279, 0.0350), (0.00305, 0.0400), (0.00320, 0.0431),
             (0.00352, 0.0437), (0.00358, 0.0442), (0.00368, 0.0493), (0.00360, TIP_L)]
TIP_INNER = [(0.00022, 0.0), (0.00045, 0.0050), (0.00070, 0.0100), (0.00099, 0.0150), (0.00132, 0.0200), (0.00168, 0.0250), (0.00203, 0.0300), (0.00236, 0.0350), (0.00260, 0.0400), (0.00272, 0.0440),
             (0.00284, 0.0470), (0.00296, TIP_L)]


def tip():
    ribs = [("yellow_pp", box((0.00372, 0, 0.0466), (0.0006, 0.0007, 0.0052), 0.0001, Matrix.Rotation(2 * math.pi * i / 16, 4, "Z")), True) for i in range(16)]
    return pipette_tip(48, 0, TIP_OUTER, TIP_INNER, plastic="yellow_pp") + ribs


def parts():
    """{link: [(material, bmesh, has_mass)]}, each in its link frame."""
    slot = ("black", box(at(0, 1.2 - FRONT(169.8), 169.8), (0.0030, 0.0002, 0.0062)), False)
    out = {"body": [("bone", housing(), True), *barrel(), *display(), *prints(), slot],
           "button": [turned([(0, -2.3), (5.9, -2.3), (5.9, CAP - SHOULDER - 0.1), (0, CAP - SHOULDER - 0.1)], "white", seg=48)],
           "volume_dial": volume_dial(), "button_cap": button_cap(), "ejector": ejector(), "height_screw": height_screw(), "ejector_sleeve": ejector_sleeve(), "calibration_lock": calibration_lock()}
    for name, (labels, z, z0, z1) in DRUMS.items():
        out[name] = drum(labels, z, z0, z1, name == "units_drum")
    return out | {"tip": tip()}


def height(z):
    return round(z * MM, 5)


def turns(mm):
    """Angle of the height screw, rounded toward zero so that the sleeve stays within its limits."""
    return math.trunc(mm / MM_PER_TURN * 2 * math.pi * 1000) / 1000


# child: parent, type, origin, axis, lower, upper, inspection position
JOINTS = {
    "button": ("body", "prismatic", (0, 0, height(SHOULDER)), (0, 0, -1), 0.0, height(STROKE + BLOW_OUT), height(SHOWN * MM_PER_UL)),
    "volume_dial": ("button", "revolute", (0, 0, 0), Z, -DIAL_RANGE, 0.0, DIAL_SHOWN),
    "button_cap": ("volume_dial", "continuous", (0, 0, height(CAP - SHOULDER)), Z, None, None, 0.8),
    "ejector": ("body", "prismatic", (0, 0, 0), (0, 0, -1), 0.0, height(EJECT), height(EJECT)),
    "height_screw": ("ejector", "revolute", (0, 0, height(SCREW)), Z, turns(LOWEST), turns(HIGHEST), 1.571),
    "ejector_sleeve": ("ejector", "prismatic", (0, 0, 0), Z, height(LOWEST), height(HIGHEST), 0.0),
    "calibration_lock": ("body", "prismatic", (0, height(front_y(0, LOCK_Z)), height(LOCK_Z)), (0, 0, -1), 0.0, height(SWITCH), 0.0),
    "hundreds_drum": ("body", "revolute", (0, 0, height(DRUMS["hundreds_drum"][1])), Z, round(-2 * DIGIT, 3), 0.0, round(-DIGIT, 3)),
    "tens_drum": ("body", "continuous", (0, 0, height(DRUMS["tens_drum"][1])), Z, None, None, round(-3 * DIGIT, 3)),
    "units_drum": ("body", "continuous", (0, 0, height(DRUMS["units_drum"][1])), Z, None, None, 0.0),
    "tip": ("body", "floating", (0, 0, 0), None, None, None, (0.0, 0.0, -0.022)),
}
MIMIC = {"units_drum": ("volume_dial", 1.0), "ejector_sleeve": ("height_screw", round(MM_PER_TURN * MM / (2 * math.pi), 9))}
# name, link, origin, rpy, purpose
FRAMES = [
    ("handle_grip", "body", (0, 0, 0.1900), (0, -math.pi / 2, 0), "grasp"),
    ("finger_hook", "body", (0, 0.0335, 0.2500), (0, 0, 0), "wall_mount"),
    ("tip_cone", "body", (0, 0, height(NOZZLE)), (math.pi, 0, 0), "tool_attachment"),
    ("volume_dial_grip", "volume_dial", (0, 0, height((FLUTES + CAP) / 2 - SHOULDER)), (0, 0, 0), "control"),
    ("button_top", "button_cap", (0, 0, 0.0030), (0, 0, 0), "control"),
    ("ejector_pad", "ejector", (0, 0.0190, 0.2597), (0, 0, 0), "control"),
    ("height_screw_grip", "height_screw", (0, 0, 0.0030), (0, 0, 0), "control"),
    ("calibration_lock_tip", "calibration_lock", (0, 0, 0), (math.pi / 2, 0, 0), "control"),
    ("tip_volume", "tip", (0, 0, 0.0300), (0, 0, 0), "container_volume"),
    ("tip_outlet", "tip", (0, 0, 0), (math.pi, 0, 0), "dispense_outlet"),
]


def collisions():
    """Rings of boxes keep the tip, the ejector parts and both ends of the handle hollow."""
    def block(y0, y1, z0, z1, width, tilt=0.0, x=0.0):
        return ("box", (x * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM), (tilt, 0, 0), (width * MM, (y1 - y0) * MM, (z1 - z0) * MM))

    top = (CAP - SHOULDER) * MM
    return {
        "body": [cyl((0, 0.0003, 0.1892), 0.0116, 0.0882), block(3.0, 19.6, 151.0, 233.0, 24.0), *ring(0.0118, 0.0038, 0.2333, 0.2520), block(11.4, 20.1, 233.0, 248.3, 22.0), block(19.0, 32.0, 249.4, 251.7, 20.4, 0.03),
                 block(31.0, 43.0, 249.0, 251.0, 15.0, -0.28), block(43.1, 45.3, 243.5, 248.5, 10.0, 0.56), *ring(0.0107, 0.0030, 0.1250, 0.1451), cyl((0, 0, 0.0505), 0.0025, 0.0104)],
        "button": [cyl((0, 0, top / 2 - 0.0012), 0.0058, top)],
        "volume_dial": [cyl((0, 0, top / 2 - 0.0012), COLUMN_R * MM, top + 0.0024)],
        "button_cap": [cyl((0, 0, 0.0016), 0.0074, 0.0029)],
        "ejector": [block(9.5, 14.5, 254.9, 257.6, 20.6, 0.30), block(14.0, 30.2, 257.35, 260.05, 20.0, 0.15), *(block(5.8, 10.2, 254.3, 256.6, 2.0, 0.25, x) for x in (-9.75, 9.75))],
        "height_screw": ring(0.0073, 0.0005, 0.0, 0.0108) + ring(0.0062, 0.0014, -0.0020, 0.0, 8),
        "ejector_sleeve": ring(0.0043, 0.0006, height(SLEEVE), 0.1190, 8),
        "calibration_lock": [("cylinder", (0, 0.0005, 0), (math.pi / 2, 0, 0), (0.0012, 0.0009))],
        **{name: [] for name in DRUMS},
        "tip": [cyl((0, 0, 0.0075), 0.0006, 0.0150)] + ring(0.0018, 0.0006, 0.0150, 0.0300, 8) + ring(0.0028, 0.0004, 0.0300, 0.0432, 8) + ring(0.0037, 0.0008, 0.0438, TIP_L, 8),
    }


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("TIP ul below the cone", round(tip_volume(NOZZLE * MM, TIP_INNER)))
    # the sleeve pushes the tip ahead of it
    sweeps = [dict(button=b * (STROKE + BLOW_OUT) * MM, volume_dial=-b, button_cap=b, tens_drum=2 * b, hundreds_drum=-b, ejector=e * MM, height_screw=turns(h), calibration_lock=b * SWITCH * MM, tip=(0, 0, -t * MM))
              for b in (0, 0.5, 1) for e in (0, 2.6, EJECT) for h in (LOWEST, 0, HIGHEST) for t in (0, 2.0, 4.5, 6.5, 22) if t >= e - h - 1.0 + 0.05]
    run(Model("twist_button_pipette", parts(), JOINTS, FRAMES, collisions(), sweeps, mimic=MIMIC))


if __name__ == "__main__":
    main()
