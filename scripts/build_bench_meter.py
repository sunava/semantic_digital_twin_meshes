"""Build object #184, the bench meter with electrode arm, in objects/laboratory/bench_meter/.

    blender --background --factory-startup --python scripts/build_bench_meter.py

See laboratory_model.py for the outputs and options. All dimensions are metres. The origin is the centre of the housing at the
support surface; the electrode arm stands on its right side and points to the front. The housing follows the drawings in the
manual, the arm was measured in photos of the real one.
Two parallelograms keep the probe holder level: the second bars, the brackets and the springs follow the two joints of the arm
(mimic joints). The probes are loose bodies in the open clips of the holder.
Where a cable crosses a pivot it runs on a circle about the axis, once on each of the two links; the arcs slide along each other,
so the cables stay connected in every pose. At the elbow and at the holder a third arc between them turns by half the angle.
With --no-cables the clearance check sees the bare mechanism.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import PALETTE, Model, ball, box, curve, cut, cyl, finish, glyphs, inertia, lathe, material, rounded_box, run, skin, spline, tube  # noqa: E402

X, NEG_X, Z = (1, 0, 0), (-1, 0, 0), (0, 0, 1)
ALONG_X = Matrix.Rotation(math.pi / 2, 4, "Y")         # local Z -> +X
WIDE = 0.1600

# ------------------------------------------------------------------------------------------ housing
FRONT, CREST = (-0.1155, 0.0308), (0.0931, 0.0940)     # (y, z) ends of the sloped face
SLOPE = math.atan2(CREST[1] - FRONT[1], CREST[0] - FRONT[0])
FACE = Matrix.Translation((0, *FRONT)) @ Matrix.Rotation(SLOPE, 4, "X")        # x across, y up the slope, z outward
FACE_L = 0.2182
BOTTOM, SEAM = 0.0034, 0.0132                          # underside above the table; depth of the joint of the two shells
REAR_TURN = math.atan2(0.0224, 0.0901)                 # lean of the rear wall
REAR = (Matrix.Translation((0, 0.1021, 0.0577)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2 - REAR_TURN, 4, "X"))   # x to the right seen from behind, y up the wall, z outward
RECESS = 0.0045                                        # depth of the connector panel at its centre; the wall around it is bowed
SCREEN = (0.0450, 0.0669, 0.1871)                      # half width, lower and upper end on the face
KEYS_Y, SOFT_Y, KEY_DX = 0.0297, 0.0483, 0.0241
KEY_X = [(i - 1.5) * KEY_DX for i in range(4)]
KEY_NAMES = ("cal", "mode", "setup", "help")
FEET = [(sx * 0.0602, y) for sx in (-1, 1) for y in (-0.0967, 0.1006)]
# rear panel: name, x seen from the front, height on the wall from the upper row, how far its plug or socket sticks out
INPUTS = (("ph_input", -0.0531, 0.0, 0.0440), ("temperature_input", -0.0360, 0.0, 0.0420), ("reference_input", -0.0225, 0.0, 0.0060), ("ec_input", 0.0282, 0.0, 0.0520),
          ("usb_port", -0.0118, -0.0193, 0.0010), ("power_input", 0.0408, -0.0193, 0.0300))
SWITCH = (0.0529, -0.0181)

# ------------------------------------------------------------------------------------------ electrode arm
# The arm lies in the plane x = AXIS[0]; points are (y, z), with the front at negative y. LEAN and DROP are its angles at zero.
AXIS = (0.1182, 0.1006)                                # swivel axis; the steel plate holds the foot of the housing in its hole
LEAN, DROP = math.radians(-14), math.radians(32)       # lower arm from the vertical to the front; upper arm below the horizontal
LEANS, DROPS = (math.radians(-20), math.radians(35)), (math.radians(0), math.radians(56))
L1, L2 = 0.2180, 0.1678
LOWER, UPPER = (0.0163, 0.0163), (0.0053, -0.0189)     # from the pivots of the leading bars to those of the second bars
P1 = (-0.0105, 0.0247)                                 # lower pivot in the frame of the foot
P2 = (P1[0] + LOWER[0], P1[1] + LOWER[1])
FOOT_PIN = (P1[0] + 0.0306, P1[1] + 0.0294)            # springs of the lower arm
ELBOW = (-0.0222, 0.0214)                              # from the pivot of the lower arm to that of the upper arm
KNEE = (ELBOW[0] + UPPER[0], ELBOW[1] + UPPER[1])      # pivot of the second bar of the upper arm in the elbow bracket
BAR_X, BAR_R = 0.0046, 0.00475                         # half width and half depth of the bars
SPRING_X, HOOK_X = 0.0129, 0.0122                      # axis of the coils; groove of the pins that holds their hooks


def lower_vector(a):
    return (-L1 * math.sin(a), L1 * math.cos(a))


def upper_vector(b):
    return (-L2 * math.cos(b), -L2 * math.sin(b))


def lower_spring(a):
    """From the pin on the foot to the pin on the elbow bracket."""
    y, z = lower_vector(a)
    return (P2[0] + y - FOOT_PIN[0], P2[1] + z - FOOT_PIN[1])


def upper_spring(b):
    """From the pin on the elbow bracket to the pin on the probe holder."""
    y, z = upper_vector(b)
    return (y + UPPER[0], z + UPPER[1])


def turn(v):
    """Rotation about X that points +Z along v."""
    return math.atan2(-v[0], v[1])


def follow(spring, span, zero):
    """Angle of a spring per angle of its arm (least squares over the range)."""
    steps = [span[0] + (span[1] - span[0]) * i / 40 - zero for i in range(41)]
    angles = [(turn(spring(zero + s)) - turn(spring(zero)) + math.pi) % (2 * math.pi) - math.pi for s in steps]
    return sum(s * a for s, a in zip(steps, angles)) / sum(s * s for s in steps)


# ------------------------------------------------------------------------------------------ probes
SEAT = -0.0153                                         # ledge in the clips below the pivot of the holder
CLIP_R, LIP_R = 0.0081, 0.0065
CAP_R, GRIP_R = 0.0076, 0.0075                         # collisions of the pH cap and the temperature grip, 0.4 mm thinner than the parts, so they slide out of the holder when pulled at a slant
PROBES = {"ph_probe": (-0.0093, -0.0610), "ec_probe": (0.0093, -0.0610), "temperature_probe": (0.0, -0.0340)}
TIPS = {"ph_probe": -0.1240, "ec_probe": -0.0981, "temperature_probe": -0.1403}
OUTLET = {"ph_probe": 0.0690, "ec_probe": 0.0670, "temperature_probe": 0.0490}
CABLE = {k: k.replace("_probe", "_cable") for k in PROBES}
CABLE_R = {"ph_probe": 0.0015, "ec_probe": 0.0019, "temperature_probe": 0.0011}
CABLE_MAT = {"ph_probe": "black", "ec_probe": "black", "temperature_probe": "white"}
# cables: (x, height above the bar) in the clips of the upper arm; x behind the lower arm; radii of the arcs about the pivots
CLIPPED = {"ph_probe": (-0.00205, 0.00635), "ec_probe": (0.0014, 0.00675), "temperature_probe": (-0.00055, 0.0090)}
BEHIND = {"ph_probe": -0.0016, "ec_probe": 0.0020, "temperature_probe": -0.0043}
HOLDER_ARC = {"ph_probe": (0.0820, 48, 46), "ec_probe": (0.0820, 48, 46), "temperature_probe": (0.0510, 44, 50)}   # radius, angle in front of the bar where it starts, angle above the front where it ends
ELBOW_ARC = {k: v[1] + 0.0043 for k, v in CLIPPED.items()}
KNUCKLE_ARC = {k: 0.0060 + r for k, r in CABLE_R.items()}
REAR_END = 120                                         # angle where the cables leave the arc about the pivot of the upper arm
RING_R = {"ph_probe": 0.0339, "ec_probe": 0.0374, "temperature_probe": 0.0312}                             # turn of slack around the foot
FOOT_ARC = {k: r - P2[0] for k, r in RING_R.items()}
CLIPS = ((0.0110, 0.0205, 1), (0.0330, 0.0430, -1), (0.0560, 0.0655, 1))                                   # along the bar; side of the wall


# ------------------------------------------------------------------------------------------ meshes
def rounded(points, n=6):
    """Outline through (a, b, radius) corners."""
    out = []
    for (pa, pb, _), (a, b, r), (qa, qb, _) in zip([points[-1], *points[:-1]], points, [*points[1:], points[0]]):
        if r < 1e-6:
            out.append((a, b))
            continue
        c, u, v = Vector((a, b)), Vector((pa - a, pb - b)).normalized(), Vector((qa - a, qb - b)).normalized()
        half = u.angle(v) / 2
        centre = c + (u + v).normalized() * r / math.sin(half)
        s, e = c + u * r / math.tan(half) - centre, c + v * r / math.tan(half) - centre
        sweep = math.atan2(s.x * e.y - s.y * e.x, s.dot(e))
        out += [tuple(centre + Matrix.Rotation(sweep * i / n, 2) @ s) for i in range(n + 1)]
    return out


def plate(outline, x0, x1, bevel=0.0):
    """(y, z) outline extruded along X; the edges of its two faces are rounded."""
    bm = bmesh.new()
    a, b = ([bm.verts.new((x, y, z)) for y, z in outline] for x in (x0, x1))
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        rim = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-7]
        bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return finish(bm)


def across(y, z):
    """Frame of a pin along X."""
    return Matrix.Translation((0, y, z)) @ ALONG_X


def hole(y, z, r, x0=-0.1, x1=0.1):
    return lathe([(0, x0), (r, x0), (r, x1), (0, x1)], across(y, z), seg=32)


def pin(y, z, r=0.0018, half=0.0100):
    return ("steel", lathe([(0, -half), (r - 0.0002, -half), (r, -half + 0.0002), (r, half - 0.0002), (r - 0.0002, half), (0, half)], across(y, z), seg=24), True)


def spring_pin(y, z):
    """Pin through a bracket; its grooved ends carry the springs."""
    side = [(0, 0.0146), (0.0016, 0.0146), (0.0022, 0.0140), (0.0022, 0.0132), (0.0013, 0.0128), (0.0013, 0.0116), (0.0022, 0.0112), (0.0022, 0.0106), (0.0018, 0.0104)]
    return ("steel", lathe([(r, -x) for r, x in side] + side[::-1], across(y, z), seg=24), True)


def bar(length, angle):
    """Bar from its pivot at the origin to a second pivot; both ends are round and drilled."""
    outline = [(BAR_R * math.cos(t), BAR_R * math.sin(t) + (length if t < math.pi else 0)) for t in (math.pi * i / 12 for i in range(24))]
    outline = [(y, z) for y, z in outline[:13]] + [(-BAR_R, 0.0)] + outline[13:] + [(BAR_R, 0.0)]
    body = plate(outline, -BAR_X, BAR_X, 0.0009)
    for z in (0, length):
        body = cut(body, hole(0, z, 0.0021))
    return finish(body, Matrix.Rotation(angle, 4, "X"))


def coils(length, angle):
    """Left and right spring, hooked to the pin at the origin; the other half hangs on the opposite pin."""
    out, r, wire, pitch = [], 0.00244, 0.00027, 0.00125
    for x, hook in ((-SPRING_X, -HOOK_X), (SPRING_X, HOOK_X)):
        n = round((length - 0.0045) / pitch * 8)
        path = [(x + r * math.cos(math.pi * i / 4), r * math.sin(math.pi * i / 4), length - pitch * i / 8) for i in range(n + 1)]
        path += [(hook, 0.0010, 0.0034)] + [(hook, 0.0017 * math.sin(math.radians(t)), 0.0017 * math.cos(math.radians(t))) for t in range(20, 341, 32)]
        out.append(("steel", finish(tube(path, wire, 4), Matrix.Rotation(angle, 4, "X")), True))
    return out


def polar(c, r, deg):
    """Point (y, z) at an angle from the front (-Y) upward and on to the back."""
    a = math.radians(deg)
    return (c[0] - r * math.cos(a), c[1] + r * math.sin(a))


def arc(x, c, r, a0, a1, n=30):
    return [(x, *polar(c, r, a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def bend(p, u, q, v, pull=0.45, n=14):
    """Smooth curve from p in the direction u to q in the direction v."""
    p, q = Vector(p), Vector(q)
    d = (q - p).length * pull * 3
    u, v = Vector(u).normalized() * d, Vector(v).normalized() * d
    out = []
    for i in range(1, n):
        t = i / n
        out.append(tuple((2 * t ** 3 - 3 * t * t + 1) * p + (t ** 3 - 2 * t * t + t) * u + (3 * t * t - 2 * t ** 3) * q + (t ** 3 - t * t) * v))
    return out


def along(v, n):
    """Unit vectors along and above a bar."""
    d = Vector((0, *v)).normalized()
    return d, Vector((0, *n)).normalized()


# ------------------------------------------------------------------------------------------ housing
HALF_WIDTH = curve([(0.0, 0.0753), (0.0072, 0.0755), (0.0500, 0.0778), (0.0900, 0.0793), (0.1300, 0.0800), (0.1700, 0.0795), (0.2110, 0.0782), (0.2185, 0.0779)])


def outline(d, e):
    """Outline of the housing in the plane d below its face, e inside the edge."""
    low, high = 0.0877 * d + e, FACE_L - 0.0507 * d - e
    w = lambda s: HALF_WIDTH(s) - 0.056 * max(0.0, d - SEAM) - e
    front = [(x, low + 0.0024 * (x / 0.0704) ** 2, 0) for x in (-0.055, -0.035, -0.012, 0.012, 0.035, 0.055)]
    rear = [(x, high - 0.0051 * (x / 0.0765) ** 2, 0) for x in (0.060, 0.040, 0.014, -0.014, -0.040, -0.060)]
    side = [(w(low + (high - low) * t), low + (high - low) * t, 0) for t in (0.08, 0.2, 0.32, 0.44, 0.56, 0.68, 0.8, 0.92)]
    corner = [(w(low), low + 0.0026, 0.0050 - e), (w(high), high - 0.0051, 0.0030 - e / 2)]
    left = [(-x, y, r) for x, y, r in (corner[0], *side, corner[1])]
    return rounded([*front, corner[0], *side, corner[1], *rear, *left[::-1]])


def shell():
    rows = [(0.0, 0.0028), (0.0003, 0.0017), (0.0010, 0.0008), (0.0020, 0.0002), (0.0030, 0.0), (SEAM, 0.0), (SEAM + 0.0001, 0.0006), (SEAM + 0.0005, 0.0006), (SEAM + 0.0006, 0.0), (0.0500, 0.0), (0.1000, 0.0)]
    body = finish(skin([[(x, y, -d) for x, y in outline(d, e)] for d, e in rows]), FACE)
    body = cut(body, box((0, 0, BOTTOM - 0.0500), (0.4, 0.5, 0.1000)))
    arch = [(0.0724, 0.0034), (0.0664, 0.0125), (0.0586, 0.0191), (0.0455, 0.0248), (0.0286, 0.0269), (0.0038, 0.0264), (-0.0223, 0.0235), (-0.0484, 0.0172), (-0.0693, 0.0107), (-0.0880, 0.0034)]
    body = cut(body, plate([(0.0745, -0.0100)] + arch + [(-0.0900, -0.0100)], -0.2, 0.2))
    hw, y0, y1 = SCREEN
    window = rounded_box([(hw, (y1 - y0) / 2, 0.0008, -0.0028), (hw + 0.0014, (y1 - y0) / 2 + 0.0014, 0.0018, 0.0010)])
    body = cut(body, finish(window, FACE @ Matrix.Translation((0, (y0 + y1) / 2, 0))))
    panel = skin([[(-0.0605, -0.0430, z), (0.0605, -0.0430, z), (0.0630, 0.0200, z), (-0.0630, 0.0200, z)] for z in (-RECESS, 0.0100)])
    bore = lathe([(0, -0.0100), (0.0036, -0.0100), (0.0036, 0.0100), (0, 0.0100)], REAR @ Matrix.Translation((-SWITCH[0], SWITCH[1], 0)), seg=32)
    return cut(cut(body, finish(panel, REAR)), bore)


def on_face(x, y, z=0.0):
    return tuple(FACE @ Vector((x, y, z)))


def label(body, x, y, size, z=0.00005, frame=FACE, bold=0.0):
    return finish_label(glyphs(body, size, bold), frame @ Matrix.Translation((x, y, z)))


def finish_label(bm, m):
    bm.transform(m)
    return bm


def pad(x, y, w, h, rad, z0, z1):
    """Thin rounded plate on the sloped face."""
    bm = rounded_box([(w / 2, h / 2, rad, z0), (w / 2, h / 2, rad, z1 - 0.0001), (w / 2 - 0.0001, h / 2 - 0.0001, rad - 0.0001, z1)])
    return finish(bm, FACE @ Matrix.Translation((x, y, 0)))


def dot(x, y, r, z):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=r)
    bm.transform(FACE @ Matrix.Translation((x, y, z)))
    return bm


def screen():
    """Colour display behind the window: two channels, a message line and the names of the soft keys."""
    hw, y0, y1 = SCREEN
    mid, z = (y0 + y1) / 2, -0.00245
    out = [("black", pad(0, mid, 2 * hw - 0.0002, y1 - y0 - 0.0002, 0.0007, -0.0040, -0.0027), True), ("print", pad(0, mid, 2 * hw - 0.0030, y1 - y0 - 0.0030, 0.0004, -0.0030, -0.0025), False)]
    rule = lambda y, w=2 * hw - 0.0030, x=0.0: ("dark", box((x, y, z), (w, 0.0004, 0.00002), 0, FACE), False)
    top = y1 - 0.0015
    out += [rule(top - 0.0090), rule(top - 0.0550), rule(top - 0.1020), rule(top - 0.1080), ("red", label("Measure", 0.0130, top - 0.0045, 0.0060, z), False),
            ("blue", box((-0.0315, top - 0.0045, z), (0.0240, 0.0090, 0.00002), 0, FACE), False), ("print", label("10:30\n2026-12", -0.0315, top - 0.0045, 0.0036, z + 0.00004), False)]
    for k, (y, value, unit, temperature) in enumerate(((top - 0.0090, "7.00", "pH", "25.0 °C"), (top - 0.0550, "1413", "µS/cm", "25.0 °C"))):
        out += [("blue", box((-0.0325, y - 0.0028, z), (0.0220, 0.0052, 0.00002), 0, FACE), False), ("print", label(f"Channel {k + 1}", -0.0325, y - 0.0028, 0.0042, z + 0.00004), False),
                ("blue", label("Stable", 0.0350, y - 0.0075, 0.0042, z), False), ("blue", label(value, -0.0020, y - 0.0185, 0.0230, z, bold=0.022), False), ("blue", label(unit, 0.0310, y - 0.0235, 0.0070, z, bold=0.015), False),
                ("blue", label("Last Cal.: 2026-12-01", -0.0225, y - 0.0350, 0.0040, z), False), ("blue", label(temperature, 0.0310, y - 0.0385, 0.0066, z, bold=0.015), False)]
    for x, body in zip(KEY_X, ("Display", "Log", "Hold", "Channel")):
        out.append(("blue", label(body, x * 0.90, top - 0.1125, 0.0042, z), False))
    return out + [("dark", box((x, top - 0.1125, z), (0.0004, 0.0090, 0.00002), 0, FACE), False) for x in (-0.0217, 0, 0.0217)]


def housing():
    out = [("casing", shell(), True)] + screen()
    out += [("black", lathe([(0, 0), (0.0050, 0), (0.0055, 0.0005), (0.0055, BOTTOM + 0.0004), (0, BOTTOM + 0.0004)], Matrix.Translation((x, y, 0)), seg=32), True) for x, y in FEET]
    for x, body in zip(KEY_X, KEY_NAMES):
        out += [("blue", pad(x, y, 0.0180, 0.0128, 0.0018, -0.0010, 0.00015), True) for y in (SOFT_Y, KEYS_Y)]
        out += [("print", dot(x, SOFT_Y, 0.0021, 0.0002), False), ("print", label(body.upper(), x, KEYS_Y, 0.0047, 0.0002, bold=0.012), False)]
    return out + [("blue", label("pH  •  ISE  •  EC", 0, 0.0132, 0.0056), False)]


# ------------------------------------------------------------------------------------------ rear panel, plugs and power adapter
def socket(name):
    """Frame of a connector: z points out of the recessed panel."""
    x, y = next((x, y) for n, x, y, _ in INPUTS if n == name)
    return REAR @ Matrix.Translation((-x, y, -RECESS))


def rear_panel():
    ring = lambda name, r, inner, h, mat: (mat, lathe([(inner, -0.0010), (r, -0.0010), (r, h - 0.0003), (r - 0.0003, h), (inner, h)], socket(name), seg=40), True)
    core = lambda name, r, h, mat: (mat, lathe([(0, -0.0010), (r, -0.0010), (r, h), (0, h)], socket(name), seg=24), True)
    out = [ring("ph_input", 0.0066, 0.0050, 0.0018, "steel"), core("ph_input", 0.0048, 0.0145, "steel"), ring("ec_input", 0.0092, 0.0070, 0.0106, "black"), core("ec_input", 0.0072, 0.0060, "black"),
           ring("temperature_input", 0.0051, 0.0030, 0.0056, "white"), core("temperature_input", 0.0031, 0.0020, "black"), ring("reference_input", 0.0051, 0.0022, 0.0060, "black"), core("reference_input", 0.0023, 0.0040, "steel")]
    usb, power = socket("usb_port"), socket("power_input")
    out += [("steel", box((0, 0, 0.0010), (0.0128, 0.0120, 0.0040), 0.0008, usb), True), ("black", box((0, 0, 0.0031), (0.0090, 0.0080, 0.0004), 0, usb), False), ("steel", box((0, 0.0004, 0.0034), (0.0052, 0.0028, 0.0004), 0, usb), False),
            ("black", box((0, 0, 0.0015), (0.0100, 0.0122, 0.0050), 0.0006, power), True)]
    collar = REAR @ Matrix.Translation((-SWITCH[0], SWITCH[1], -RECESS))
    out.append(("black", lathe([(0.0036, -0.0010), (0.0042, -0.0010), (0.0042, 0.0012), (0.0036, 0.0012)], collar, seg=32), True))
    print_z = 0.00005 - RECESS
    for body, x, y, size in (("Channel 1", 0.0372, -0.0112, 0.0030), ("Channel 2", -0.0282, -0.0124, 0.0030), ("pH/ORP/ISE", 0.0531, -0.0080, 0.0021), ("Temp.", 0.0360, -0.0080, 0.0024), ("Ref.", 0.0225, -0.0080, 0.0024),
                             ("EC", -0.0160, -0.0080, 0.0024), ("USB", 0.0118, -0.0280, 0.0028), ("Power\n12 Vdc", -0.0290, -0.0200, 0.0028), ("ON\nOFF", -0.0529, -0.0265, 0.0026)):
        out.append(("dark", label(body, x, y, size, print_z, REAR), False))
    return out


def plug(name, profile, mat, boot):
    """Plug in a socket with a boot around the cable."""
    m = socket(name)
    length = profile[-1][1]
    return [(mat, lathe([(0, profile[0][1])] + profile + [(0, length)], m, seg=32), True),
            ("black" if boot[2] == "black" else boot[2], lathe([(0, length - 0.0005), (boot[0], length - 0.0005), (boot[1], INPUT_L[name]), (0, INPUT_L[name])], m, seg=20), True)]


INPUT_L = {n: length for n, _, _, length in INPUTS}


def plugs():
    return (plug("ph_input", [(0.0058, 0.0019), (0.0072, 0.0024), (0.0072, 0.0160), (0.0058, 0.0175), (0.0058, 0.0290)], "steel", (0.0042, 0.0022, "black"))
            + plug("ec_input", [(0.0088, 0.0107), (0.0092, 0.0112), (0.0092, 0.0250), (0.0078, 0.0270), (0.0078, 0.0390)], "black", (0.0052, 0.0026, "black"))
            + plug("temperature_input", [(0.0045, 0.0057), (0.0048, 0.0061), (0.0048, 0.0240), (0.0040, 0.0290)], "white", (0.0026, 0.0016, "white"))
            + plug("power_input", [(0.0050, 0.0041), (0.0050, 0.0180), (0.0045, 0.0200)], "black", (0.0030, 0.0018, "black")))


def rear_paths():
    """{probe or "power": (material, radius, path)} of the cables on the table; they end in the turn of slack around the foot."""
    out = {}
    lanes = {"ec_probe": ("ec_input", 0.0), "ph_probe": ("ph_input", -0.0040), "temperature_probe": ("temperature_input", -0.0074)}
    for k, (name, dy) in lanes.items():
        r, ring, m = CABLE_R[k], RING_R[k], socket(name)
        a, b = m @ Vector((0, 0, INPUT_L[name] - 0.0010)), m @ Vector((0, 0, INPUT_L[name] + 0.0100))
        leave = [(AXIS[0] - ring * math.sin(math.radians(t)), AXIS[1] + ring * math.cos(math.radians(t)), ring_z(k)) for t in (-32, -26, -20)]
        mid = [(a.x + 0.0080, 0.1800 + dy, 0.0420), (a.x + 0.0220, 0.1900 + dy, 0.0100), (a.x + 0.0400, 0.1860 + dy, r + 0.0003)]
        if a.x < 0:
            mid += [(0.0400, 0.1700 + dy, r + 0.0003)]
        out[k] = (CABLE_MAT[k], r, spline([a, b, *mid, (0.0880, 0.1530 + dy, r + 0.0010), *leave[::-1]], 8))
    m = socket("power_input")
    a, b = m @ Vector((0, 0, INPUT_L["power_input"] - 0.0010)), m @ Vector((0, 0, INPUT_L["power_input"] + 0.0100))
    out["power"] = ("black", 0.0015, spline([a, b, (0.0430, 0.1780, 0.0330), (0.0480, 0.2100, 0.0150), (0.0440, 0.2380, 0.0030), (0.0240, 0.2440, 0.0040), (0.0100, 0.2420, 0.0100), (-0.0020, 0.2420, 0.0120)], 8))
    return out


def ring_z(k):
    return 0.0022 + CABLE_R[k]


def rear_cables():
    out = [(mat, tube(path, r), True) for mat, r, path in rear_paths().values()]
    for k, ring in RING_R.items():
        r = CABLE_R[k]
        out.append((CABLE_MAT[k], lathe([(ring + r * math.cos(math.pi * i / 6), ring_z(k) + r * math.sin(math.pi * i / 6)) for i in range(12)], Matrix.Translation((*AXIS, 0)), seg=72), True))
    # plug-in power adapter, lying on the table
    x, y = -0.0350, 0.2420
    out += [("black", box((x, y, 0.0140), (0.0620, 0.0440, 0.0280), 0.0030), True), ("black", box((x - 0.0390, y, 0.0140), (0.0180, 0.0340, 0.0150), 0.0030), True),
            ("black", lathe([(0, 0.0300), (0.0040, 0.0300), (0.0022, 0.0440), (0, 0.0440)], Matrix.Translation((x, y, 0.0120)) @ ALONG_X, seg=20), True), ("grey", box((x, y, 0.02805), (0.0400, 0.0280, 0.0001)), False)]
    return out + [("steel", lathe([(0, -0.0665), (0.0014, -0.0665), (0.0020, -0.0655), (0.0020, -0.0475), (0, -0.0475)], Matrix.Translation((x, y + s * 0.0095, 0.0140)) @ ALONG_X, seg=16), True) for s in (-1, 1)]


def steel_plate():
    """Plate under the housing: the foot of the housing stands in its hole, its outer end carries the arm."""
    step = lambda p: 0.0014 * min(1.0, max(0.0, (p - 0.0430) / 0.0040))
    half = lambda p: 0.0153 * math.sqrt(max(0.0, 1 - (p / 0.0153) ** 2)) if p < 0 else 0.0153 - 0.0008 * min(1.0, p / 0.0846)
    ps = [-0.0153 * math.cos(math.pi / 2 * i / 10) for i in range(11)] + [0.0200, 0.0430, 0.0440, 0.0450, 0.0460, 0.0470, 0.0846]
    ps[0] = -0.01528
    rings = [[(AXIS[0] - p, AXIS[1] + s * half(p), step(p) + z) for s, z in ((-1, 0.0001), (1, 0.0001), (1, 0.0019), (-1, 0.0019))] for p in ps]
    body = skin(rings)
    for p, r in ((AXIS[0] - FEET[-1][0], 0.0103), (0.0792, 0.0016)):
        body = cut(body, lathe([(0, -0.01), (r, -0.01), (r, 0.02), (0, 0.02)], Matrix.Translation((AXIS[0] - p, AXIS[1], 0)), seg=40))
    return [("white", body, True)]


# ------------------------------------------------------------------------------------------ electrode arm
def foot():
    y, z = P1
    cheek = [(y + a, z + b, r) for a, b, r in ((0.0385, -0.0225, 0.0006), (0.0356, 0.0525, 0.0085), (-0.0085, 0.0015, 0.0020), (-0.0104, -0.0225, 0.0006))]
    out = [("white", plate(rounded(cheek, 8), *sorted((s * 0.0059, s * 0.0099)), 0.0008), True) for s in (-1, 1)]
    out += [("white", box((0, y + 0.0140, z - 0.0210), (0.0125, 0.0480, 0.0030)), True), ("white", lathe([(0, 0.0021), (0.0170, 0.0021), (0.0174, 0.0025), (0.0174, 0.0056), (0.0169, 0.0061), (0, 0.0061)], seg=56), True)]
    return out + [pin(*P1), pin(*P2), spring_pin(*FOOT_PIN)]


def elbow_cheek():
    return rounded([(ELBOW[0] + a, ELBOW[1] + b, r) for a, b, r in ((0.0443, -0.0020, 0.0040), (-0.0083, 0.0064, 0.0045), (-0.0056, -0.0244, 0.0040), (0.0235, -0.0282, 0.0025), (0.0426, -0.0095, 0.0030))])


def elbow():
    out = [("white", plate(elbow_cheek(), *sorted((s * 0.0072, s * 0.0097)), 0.0006), True) for s in (-1, 1)]
    hexagon = [(KNEE[0] + 0.0031 * math.cos(math.pi * i / 3), KNEE[1] + 0.0031 * math.sin(math.pi * i / 3)) for i in range(6)]
    nut = [(0.0031 * math.cos(math.pi * i / 3), 0.0031 * math.sin(math.pi * i / 3)) for i in range(6)]
    return out + [spring_pin(*LOWER), spring_pin(*ELBOW), pin(0, 0, half=0.0097), pin(*KNEE, half=0.0097), ("steel", plate(hexagon, -0.0099, -0.0090), True), ("steel", plate(nut, 0.0097, 0.0122, 0.0003), True)]


def knob():
    """Knurled screw that clamps the elbow."""
    out = [("steel", lathe([(0, 0.0099), (0.0046, 0.0099), (0.0046, 0.0150), (0.0066, 0.0150), (0.0071, 0.0155), (0.0071, 0.0200), (0.0065, 0.0206), (0.0030, 0.0206), (0.0026, 0.0212), (0, 0.0212)], Matrix.Rotation(-math.pi / 2, 4, "Y"), seg=48), True)]
    ridge = lambda i: Matrix.Rotation(2 * math.pi * i / 30, 4, "X")
    return out + [("steel", box((-0.0178, 0.0071, 0), (0.0042, 0.0006, 0.0007), 0, ridge(i)), False) for i in range(30)]


def upper_bar():
    """Leading bar of the upper arm with the three cable clips on its upper side."""
    out = [("white", bar(L2, turn(upper_vector(DROP))), True)]
    m = Matrix.Rotation(turn(upper_vector(DROP)), 4, "X")
    for z0, z1, side in CLIPS:
        c, h = (z0 + z1) / 2, z1 - z0
        out += [("white", box((0, 0.0108, c), (0.0094, 0.0012, h), 0.0003, m), True), ("white", box((side * 0.0041, 0.0078, c), (0.0012, 0.0068, h), 0.0003, m), True)]
    return out


def lower_bars():
    v = lower_vector(LEAN)
    m = Matrix.Rotation(turn(v), 4, "X")
    knuckle = lathe([(0.0021, -0.0070), (0.0046, -0.0070), (0.0050, -0.0066), (0.0050, 0.0066), (0.0046, 0.0070), (0.0021, 0.0070)], across(0, L1), seg=32)
    rod = [("white", bar(L1, turn(v)), True), ("white", finish(knuckle, m), True)]
    return [("white", bar(L1, turn(v)), True)], rod


def rod_clips():
    """Two clips that hold the cables behind the lower arm."""
    m, out = Matrix.Rotation(turn(lower_vector(LEAN)), 4, "X"), []
    for z in (0.0800, 0.1560):
        out += [("black", box((0, 0.0052, z), (0.0128, 0.0010, 0.0070), 0.0002, m), True), ("black", box((0, 0.0107, z), (0.0128, 0.0010, 0.0070), 0.0002, m), True)]
        out += [("black", box((s * 0.0061, 0.0080, z), (0.0010, 0.0062, 0.0070), 0.0002, m), True) for s in (-1, 1)]
    return out


def holder():
    """Block with a hole and two clips that are open to the front; a ledge at the bottom of each carries the cap of a probe."""
    rings = []
    for z, e in ((-0.0178, 0.0008), (-0.0170, 0.0), (0.0031, 0.0), (0.0039, 0.0008)):
        corners = ((0.0190 - e, -0.0660 + e, 0.0014), (0.0110 - e, -0.0025 - e, 0.0010), (-0.0110 + e, -0.0025 - e, 0.0010), (-0.0190 + e, -0.0660 + e, 0.0014))
        rings.append([(x, y, z) for x, y in rounded(corners)])
    block = skin(rings)
    for x, y in PROBES.values():
        block = cut(block, lathe([(0, -0.03), (LIP_R, -0.03), (LIP_R, SEAT), (CLIP_R, SEAT), (CLIP_R, 0.03), (0, 0.03)], Matrix.Translation((x, y, 0)), seg=64))
        if x:
            block = cut(block, box((x, y - 0.0050, 0), (0.0128, 0.0100, 0.1)))
    block = cut(block, box((0, -0.0660, 0), (0.0013, 0.0090, 0.1)))
    block = cut(block, box((0, 0, 0), (0.0112, 0.0112, 0.1)))
    cheek = rounded([(0.0056, 0.0060, 0.0030), (-0.0045, 0.0060, 0.0015), (-0.0060, 0.0036, 0), (-0.0060, -0.0178, 0), (-0.0128, -0.0178, 0.0030), (-0.0045, -0.0276, 0.0010), (0.0102, -0.0276, 0.0036), (0.0085, -0.0165, 0.0030), (0.0058, -0.0030, 0.0030)])
    out = [("white", block, True)] + [("white", plate(cheek, *sorted((s * 0.0064, s * 0.0101)), 0.0004), True) for s in (-1, 1)]
    return out + [("white", box((0, -0.0025, -0.0227), (0.0130, 0.0036, 0.0098)), True), pin(0, 0, half=0.0102), spring_pin(*UPPER)]


# ------------------------------------------------------------------------------------------ probes: the origin is the ledge of the holder
def boot(z, length, r0=0.0036, r1=0.0024, mat="black"):
    return (mat, lathe([(0, z - 0.0005), (r0, z - 0.0005), (r0, z + length * 0.45), (r1, z + length), (0, z + length)], seg=24), True)


def ph_probe():
    """Glass electrode with a refill screw in its cap."""
    tip = TIPS["ph_probe"]
    ball_z, shoulder = tip + 0.0047, tip + 0.0186
    outer = [(0.0047 * math.sin(math.radians(a)), ball_z - 0.0047 * math.cos(math.radians(a))) for a in range(0, 131, 13)] + [(0.0037, tip + 0.0084), (0.0046, tip + 0.0125), (0.0056, tip + 0.0165), (0.0060, shoulder), (0.0060, 0.0010)]
    inner = [(0.0050, 0.0010), (0.0050, shoulder + 0.0008), (0.0026, tip + 0.0092)] + [(0.0041 * math.sin(math.radians(a)), ball_z - 0.0041 * math.cos(math.radians(a))) for a in range(130, -1, -13)]
    screw = Matrix.Translation((0, 0, 0.0070)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    out = [("glass", lathe(outer + inner, seg=48), True), ("glass", lathe([(0.0021, shoulder - 0.0050), (0.0026, shoulder - 0.0050), (0.0026, 0.0010), (0.0021, 0.0010)], seg=32), True),
           ("steel", lathe([(0, tip + 0.0030), (0.0004, tip + 0.0030), (0.0004, 0.0010), (0, 0.0010)], seg=12), True), ("black", lathe([(0, -0.0080), (0.0011, -0.0080), (0.0011, 0.0010), (0, 0.0010)], seg=16), True),
           ("leaf", lathe([(0, 0.0001), (0.0072, 0.0001), (0.0080, 0.0009), (0.0080, 0.0152), (0.0079, 0.0153), (0.0079, 0.0156), (0.0080, 0.0157), (0.0080, 0.0523), (0.0074, 0.0529), (0.0044, 0.0529), (0.0044, 0.0561), (0.0040, 0.0565), (0, 0.0565)], seg=56), True),
           ("leaf", lathe([(0, 0.0070), (0.0052, 0.0070), (0.0052, 0.0098), (0.0048, 0.0102), (0, 0.0102)], screw, seg=48), True)]
    out += [("leaf", box((0.0053, 0, 0.0086), (0.0006, 0.0008, 0.0026), 0, screw @ Matrix.Rotation(2 * math.pi * i / 26, 4, "Z")), False) for i in range(26)]
    return out + [boot(0.0565, OUTLET["ph_probe"] - 0.0565)]


def ec_probe():
    """Conductivity probe: an amber sleeve around a core with four platinum rings."""
    tip, cap = TIPS["ec_probe"], 0.01925
    sleeve = lathe([(0.0044, tip), (0.0061, tip), (0.0061, cap - 0.0055), (0.0044, cap - 0.0055)], seg=56)
    sleeve = cut(sleeve, box((0, 0, tip), (0.0096, 0.0200, 0.0200)))
    for s in (-1, 1):
        sleeve = cut(sleeve, lathe([(0, 0.0030), (0.0017, 0.0030), (0.0017, 0.0100), (0, 0.0100)], Matrix.Translation((s * 0.0036, 0, tip + 0.0462)) @ Matrix.Rotation(math.pi / 2, 4, "X"), seg=24))
    out = [("pei", sleeve, True), ("pei", lathe([(0, tip), (0.0022, tip), (0.0027, tip + 0.0100), (0.0027, cap - 0.0055), (0, cap - 0.0055)], seg=32), True),
           ("black", lathe([(0.0044, tip + 0.0487), (0.00613, tip + 0.0487), (0.00613, tip + 0.0495), (0.0044, tip + 0.0495)], seg=56), False),
           ("leaf", lathe([(0, cap - 0.0061), (0.0063, cap - 0.0061), (0.0077, cap - 0.0006), (0.0077, cap), (0.0083, cap), (0.0083, cap + 0.0365), (0.0078, cap + 0.0370), (0, cap + 0.0370)], seg=56), True)]
    out += [("steel", lathe([(0.0026, tip + z - 0.0010), (0.00276, tip + z - 0.0010), (0.00276, tip + z + 0.0010), (0.0026, tip + z + 0.0010)], seg=32), False) for z in (0.0176, 0.0223, 0.0338, 0.0390)]
    return out + [boot(cap + 0.0370, OUTLET["ec_probe"] - cap - 0.0370, 0.0040, 0.0028)]


def temperature_probe():
    """Steel stem in a ribbed grip."""
    grip = lathe([(0, -0.0303), (0.0048, -0.0303), (0.0053, -0.0298), (0.0053, -0.0030), (0.0080, 0.0040), (0.0080, 0.0325), (0.0074, 0.0339), (0.0056, 0.0342), (0.0054, 0.0396), (0.0050, 0.0400), (0, 0.0400)], seg=56)
    for i in range(6):
        grip = cut(grip, box((0.0088, 0, 0.0185), (0.0030, 0.0032, 0.0290), 0.0008, Matrix.Rotation(math.pi / 3 * (i + 0.5), 4, "Z")))
    tip = TIPS["temperature_probe"]
    return [("white", grip, True), ("steel", lathe([(0, tip), (0.0010, tip + 0.0002), (0.0017, tip + 0.0012), (0.0017, -0.0290), (0, -0.0290)], seg=24), True), boot(0.0400, OUTLET["temperature_probe"] - 0.0400, 0.0030, 0.0016, "white")]


# ------------------------------------------------------------------------------------------ cables
def degrees(v):
    """Angle of a direction (y, z) from the front upward."""
    return math.degrees(math.atan2(v[1], -v[0])) % 360


def tangent(deg):
    a = math.radians(deg)
    return Vector((0, math.sin(a), math.cos(a)))


def shares(low, high):
    """Length of three arcs that together span any angle from low to high without passing its ends."""
    span = high / 3 + 0.5
    assert span < low, (span, low)
    return span


def holder_angles(k):
    """At zero: end of the arc at the probe, its start at the bar and the length of the three pieces."""
    _, lead, end = HOLDER_ARC[k]
    start = lambda b: 180 - math.degrees(b) - lead
    return end, start(DROP), shares(start(DROPS[1]) - end, start(DROPS[0]) - end)


def elbow_angles():
    """The same for the arc about the pivot of the upper arm: its start at the bar and its end at the rear."""
    start = lambda b: 90 - math.degrees(b)
    return start(DROP), REAR_END, shares(REAR_END - start(DROPS[0]), REAR_END - start(DROPS[1]))


def holder_cable(k):
    """From the seated probe to the arc about the pivot of the holder."""
    (x, y), r, (end, _, span) = PROBES[k], HOLDER_ARC[k][0], holder_angles(k)
    top = (x, y, SEAT + OUTLET[k] - 0.0010)
    return [(CABLE_MAT[k], tube([top] + bend(top, Z, (x, *polar((0, 0), r, end)), tangent(end), 0.36) + arc(x, (0, 0), r, end, end + span), CABLE_R[k]), True)]


def middle_cable(k):
    """Piece of that arc between holder and arm."""
    end, start, span = holder_angles(k)
    mid = (start + end) / 2
    return [(CABLE_MAT[k], tube(arc(PROBES[k][0], (0, 0), HOLDER_ARC[k][0], mid - span / 2, mid + span / 2), CABLE_R[k] - 0.00003), True)]


def arm_cable(k):
    """From the last clip of the upper arm to the same arc."""
    (x, _), r, (cx, n), (_, start, span) = PROBES[k], HOLDER_ARC[k][0], CLIPPED[k], holder_angles(k)
    d, up = along(upper_vector(DROP), (-math.sin(DROP), math.cos(DROP)))
    clip, centre = Vector((cx, 0, 0)) + d * CLIPS[-1][1] + up * n, upper_vector(DROP)
    path = [tuple(clip)] + bend(clip, d, (x, *polar(centre, r, start)), -tangent(start), 0.40, 20) + arc(x, centre, r, start, start - span)
    return [(CABLE_MAT[k], tube(path, CABLE_R[k] - 0.00006), True)]


def clipped_cable(k):
    """Through the clips of the upper arm to the arc over the elbow."""
    x, n = CLIPPED[k]
    start, _, span = elbow_angles()
    d, up = along(upper_vector(DROP), (-math.sin(DROP), math.cos(DROP)))
    at = lambda s: Vector((x, 0, 0)) + d * s + up * n
    path = [at(CLIPS[-1][1]), at(0.0400), at(0.0130)] + bend(at(0.0130), -d, (x, *polar((0, 0), ELBOW_ARC[k], start)), tangent(start), 0.36)
    return [(CABLE_MAT[k], tube(path + arc(x, (0, 0), ELBOW_ARC[k], start, start + span), CABLE_R[k]), True)]


def elbow_piece(k):
    """Piece of that arc between arm and elbow bracket."""
    start, end, span = elbow_angles()
    mid = (start + end) / 2
    return [(CABLE_MAT[k], tube(arc(CLIPPED[k][0], (0, 0), ELBOW_ARC[k], mid - span / 2, mid + span / 2), CABLE_R[k] - 0.00003), True)]


def elbow_cable(k):
    """Over the elbow bracket to the arc about the end of the second lower bar."""
    x, z, r = CLIPPED[k][0], BEHIND[k], KNUCKLE_ARC[k]
    _, end, span = elbow_angles()
    path = arc(x, ELBOW, ELBOW_ARC[k], end - span, end)
    path += bend(path[-1], tangent(end), (z, *polar(LOWER, r, 88)), tangent(88), 0.36) + arc(z, LOWER, r, 88, 180 - math.degrees(LEANS[1]))
    return [(CABLE_MAT[k], tube(path, CABLE_R[k] - 0.00006), True)]


FOOT_LEAD = 36                                         # angle behind the lower arm where the cables join the arc about its lower pivot


def rod_cable(k):
    """Down the back of the lower arm."""
    x, r, big = BEHIND[k], KNUCKLE_ARC[k], FOOT_ARC[k]
    v = lower_vector(LEAN)
    d, back = along(v, (math.cos(LEAN), math.sin(LEAN)))
    span = math.degrees(LEANS[1] - LEANS[0]) + 1.5
    top = 180 - math.degrees(LEAN)
    path = arc(x, v, r, top - span, top)
    leave = Vector((x, 0, 0)) + d * 0.0560 + back * r
    first = 90 - math.degrees(LEAN) + FOOT_LEAD
    path += [leave] + bend(leave, -d, (x, *polar((0, 0), big, first)), tangent(first), 0.40)
    return [(CABLE_MAT[k], tube(path + arc(x, (0, 0), big, first, first + span), CABLE_R[k]), True)]


def foot_cable(k):
    """From the arc about the lower pivot down to the turn of slack around the foot."""
    x, big, ring = BEHIND[k], FOOT_ARC[k], RING_R[k]
    first = 90 - math.degrees(LEANS[0]) + FOOT_LEAD + 0.5
    last = first + math.degrees(LEANS[1] - LEANS[0]) + 2
    path = arc(x, P2, big, first, last)
    t = math.radians(28)
    end = Vector((-ring * math.sin(t), ring * math.cos(t), ring_z(k)))
    path += bend(path[-1], tangent(last), end, (-math.cos(t), -math.sin(t), 0), 0.36, 18) + [tuple(end)]
    return [(CABLE_MAT[k], tube(path, CABLE_R[k] - 0.00003), True)]


def cables():
    """{link: cable parts}. The three free pieces of each probe are links of their own, so that a program can hide them."""
    out = {"body": rear_cables(), "arm_base": [], "elbow_bracket": [], "lower_rod": rod_clips(), "upper_arm": [], "elbow_cables": []}
    for k, name in CABLE.items():
        out["arm_base"] += foot_cable(k)
        out["lower_rod"] += rod_cable(k)
        out["elbow_bracket"] += elbow_cable(k)
        out["upper_arm"] += clipped_cable(k)
        out["elbow_cables"] += elbow_piece(k)
        out |= {name: holder_cable(k), f"{name}_middle": middle_cable(k), f"{name}_arm": arm_cable(k)}
    return out


def plain_parts():
    """{link: [(material, bmesh, has_mass)]} of the bare mechanism, each in its link frame."""
    lead, rod = lower_bars()
    low, high = [max(math.hypot(*spring(s)) for s in span) / 2 + 0.0010 for spring, span in ((lower_spring, LEANS), (upper_spring, DROPS))]
    a, b = turn(lower_spring(LEAN)), turn(upper_spring(DROP))
    button = lathe([(0, -0.0020), (0.0034, -0.0020), (0.0034, 0.0048), (0.0030, 0.0052), (0, 0.0052)], REAR.to_3x3().to_4x4(), seg=32)
    return {"body": housing() + rear_panel() + plugs() + steel_plate(), "power_button": [("black", button, True)], "arm_base": foot(), "lower_arm": lead, "lower_rod": rod,
            "lower_springs": coils(low, a), "elbow_bracket": elbow(), "lower_springs_top": coils(low, a + math.pi), "tension_knob": knob(), "upper_arm": upper_bar(),
            "upper_rod": [("white", bar(L2, turn(upper_vector(DROP))), True)], "upper_springs": coils(high, b), "probe_holder": holder(), "upper_springs_bottom": coils(high, b + math.pi),
            "ph_probe": ph_probe(), "ec_probe": ec_probe(), "temperature_probe": temperature_probe()}


def parts(with_cables=True):
    out = plain_parts()
    for link, plist in (cables() if with_cables else {}).items():
        out[link] = out.get(link, []) + plist
    return out


# ------------------------------------------------------------------------------------------ joints, frames and collision shapes
NORMAL = tuple(REAR.to_3x3() @ Vector((0, 0, 1)))
# child: parent, type, origin, axis, lower, upper, inspection position
JOINTS = {"power_button": ("body", "prismatic", tuple(REAR @ Vector((-SWITCH[0], SWITCH[1], -RECESS))), tuple(-v for v in NORMAL), 0.0, 0.0015, 0.0),
          "arm_base": ("body", "revolute", (*AXIS, 0), Z, -1.571, 1.571, 0.2),
          "lower_arm": ("arm_base", "revolute", (0, *P1), X, LEANS[0] - LEAN, LEANS[1] - LEAN, 0.25),
          "lower_rod": ("arm_base", "revolute", (0, *P2), X, LEANS[0] - LEAN, LEANS[1] - LEAN, None),
          "lower_springs": ("arm_base", "revolute", (0, *FOOT_PIN), X, None, None, None),
          "elbow_bracket": ("lower_arm", "revolute", (0, *lower_vector(LEAN)), X, LEAN - LEANS[1], LEAN - LEANS[0], None),
          "lower_springs_top": ("elbow_bracket", "revolute", (0, *LOWER), X, None, None, None),
          "tension_knob": ("elbow_bracket", "continuous", (0, 0, 0), NEG_X, None, None, 0.0),
          "upper_arm": ("elbow_bracket", "revolute", (0, *ELBOW), NEG_X, DROP - DROPS[1], DROP - DROPS[0], 0.35),
          "upper_rod": ("elbow_bracket", "revolute", (0, *KNEE), NEG_X, DROP - DROPS[1], DROP - DROPS[0], None),
          "upper_springs": ("elbow_bracket", "revolute", (0, *ELBOW), NEG_X, None, None, None),
          "probe_holder": ("upper_arm", "revolute", (0, *upper_vector(DROP)), NEG_X, DROPS[0] - DROP, DROPS[1] - DROP, None),
          "upper_springs_bottom": ("probe_holder", "revolute", (0, *UPPER), NEG_X, None, None, None),
          **{k: ("probe_holder", "floating", (x, y, SEAT), None, None, None, (0.0, 0.0, 0.0)) for k, (x, y) in PROBES.items()}}
JOINTS["ph_probe"] = (*JOINTS["ph_probe"][:6], (-0.1000, -0.0350, 0.0500))
LOW, HIGH = follow(lower_spring, LEANS, LEAN), follow(upper_spring, DROPS, DROP)
MIMIC = {"lower_rod": ("lower_arm", 1.0), "lower_springs": ("lower_arm", LOW), "elbow_bracket": ("lower_arm", -1.0), "lower_springs_top": ("lower_arm", LOW),
         "upper_rod": ("upper_arm", 1.0), "upper_springs": ("upper_arm", HIGH), "probe_holder": ("upper_arm", -1.0), "upper_springs_bottom": ("upper_arm", HIGH)}
for _link, (_lead, _factor) in MIMIC.items():
    if JOINTS[_link][4] is None:
        JOINTS[_link] = (*JOINTS[_link][:4], _factor * JOINTS[_lead][4], _factor * JOINTS[_lead][5], None)
_half = tuple(q / 2 for q in JOINTS["upper_arm"][4:6])
CABLE_JOINTS = {"elbow_cables": ("elbow_bracket", "revolute", (0, *ELBOW), NEG_X, *_half, None)}
CABLE_MIMIC = {"elbow_cables": ("upper_arm", 0.5)}
for _name in CABLE.values():                           # the free pieces of the cables; a program hides them when the probe is taken out
    CABLE_JOINTS |= {_name: ("probe_holder", "fixed", (0, 0, 0), None, None, None, None), f"{_name}_arm": ("upper_arm", "fixed", (0, 0, 0), None, None, None, None),
                     f"{_name}_middle": ("upper_arm", "revolute", (0, *upper_vector(DROP)), NEG_X, -_half[1], -_half[0], None)}
    CABLE_MIMIC[f"{_name}_middle"] = ("upper_arm", -0.5)
# the halves of the springs slide in each other and the pieces of the cables along each other; a probe pushes the other cables aside
SPRINGS = {frozenset(p) for p in (("lower_springs", "lower_springs_top"), ("upper_springs", "upper_springs_bottom"))}
FREE = [link for link in CABLE_JOINTS if link != "elbow_cables"]
CONTACTS = SPRINGS | {frozenset(p) for p in (("body", "arm_base"), ("arm_base", "lower_rod"), ("lower_rod", "elbow_bracket"), ("elbow_bracket", "upper_arm"), ("elbow_cables", "elbow_bracket"), ("elbow_cables", "upper_arm"))}
CONTACTS |= {frozenset((f"{v}_arm", "upper_arm")) for v in CABLE.values()} | {frozenset((a, b)) for a in FREE for b in [*FREE, *PROBES] if a != b}
CLIP_END = Vector((0, *upper_vector(DROP))).normalized() * CLIPS[-1][1]
# name, link, origin, rpy, purpose
FRAMES = ([(f"soft_key_{i + 1}", "body", on_face(x, SOFT_Y, 0.0002), (SLOPE, 0, 0), "control") for i, x in enumerate(KEY_X)]
          + [(f"{n}_key", "body", on_face(x, KEYS_Y, 0.0002), (SLOPE, 0, 0), "control") for n, x in zip(KEY_NAMES, KEY_X)]
          + [(n, "body", tuple(socket(n) @ Vector((0, 0, length))), (-math.pi / 2 + REAR_TURN, 0, 0), "tool_attachment") for n, _, _, length in INPUTS]
          + [("holder_grip", "probe_holder", (0, -0.0140, -0.0070), (0, 0, 0), "grasp")]
          + [(f"{k}_seat", "probe_holder", (x, y, SEAT), (0, 0, 0), "insertion_axis") for k, (x, y) in PROBES.items()]
          + [(f"{k}_grip", k, (0, 0, {"ph_probe": 0.0360, "ec_probe": 0.0400, "temperature_probe": 0.0270}[k]), (0, 0, 0), "grasp") for k in PROBES]
          + [(f"{k}_tip", k, (0, 0, TIPS[k]), (math.pi, 0, 0), "sensor_tip") for k in PROBES]
          + [(f"{name}_outlet", k, (0, 0, OUTLET[k]), (0, 0, 0), "cable_end") for k, name in CABLE.items()]
          + [(f"{name}_anchor", "upper_arm", tuple(CLIP_END + Vector((CLIPPED[k][0], 0, 0)) + Vector((0, -math.sin(DROP), math.cos(DROP))) * CLIPPED[k][1]), (math.pi / 2 + DROP, 0, 0), "cable_end") for k, name in CABLE.items()])


def collisions():
    """Simple shapes; the clips of the holder are open. Cables and springs have none."""
    length = FACE_L
    body = [("box", on_face(0, length / 2, -0.0120), (SLOPE, 0, 0), (0.1560, length, 0.0240))]
    body += [("box", (0, (y0 + y1) / 2, (z0 + z1) / 2), (0, 0, 0), (0.1520, y1 - y0, z1 - z0)) for y0, y1, z0, z1 in
             ((0.0725, 0.1000, BOTTOM, 0.0850), (0.1000, 0.1110, BOTTOM, 0.0600), (0.0300, 0.0725, 0.0275, 0.0730), (-0.0250, 0.0300, 0.0275, 0.0560), (-0.1050, -0.0860, BOTTOM, 0.0150))]
    body += [cyl((x, y, 0.0018), 0.0055, 0.0036) for x, y in FEET]
    body += [("box", (AXIS[0] - 0.0140, AXIS[1], 0.0010), (0, 0, 0), (0.0590, 0.0306, 0.0020)), ("box", (-0.0350, 0.2420, 0.0140), (0, 0, 0), (0.0620, 0.0440, 0.0280)), ("box", (-0.0740, 0.2420, 0.0140), (0, 0, 0), (0.0180, 0.0340, 0.0150))]
    y, z = P1
    base = [("box", (s * 0.0079, y + (a + b) / 2, z + (c - 0.0225) / 2), (0, 0, 0), (0.0040, b - a, c + 0.0225)) for s in (-1, 1) for a, b, c in ((0.0180, 0.0372, 0.0330), (0, 0.0180, 0.0110), (-0.0100, 0, 0.0005))]
    base += [("box", (0, y + 0.0140, z - 0.0210), (0, 0, 0), (0.0125, 0.0480, 0.0030)), cyl((0, 0, 0.0041), 0.0174, 0.0040)]
    rod = lambda v: [("box", (0, v[0] / 2, v[1] / 2), (turn(v), 0, 0), (2 * BAR_X, 2 * BAR_R - 0.0004, math.hypot(*v) + 0.0080))]
    tilt = math.radians(-8)
    bracket = [("box", (s * 0.00845, ELBOW[0] + 0.0180, ELBOW[1] - 0.0112), (tilt, 0, 0), (0.0025, 0.0480, 0.0270)) for s in (-1, 1)]
    d, n = Vector((0, *upper_vector(DROP))).normalized(), Vector((0, -math.sin(DROP), math.cos(DROP)))
    clips = [("box", tuple(d * (CLIPS[0][0] + CLIPS[-1][1]) / 2 + n * 0.0080), (turn(upper_vector(DROP)), 0, 0), (0.0094, 0.0066, CLIPS[-1][1] - CLIPS[0][0]))]
    mid, h = (0.0039 - 0.0178) / 2, 0.0217
    wall = lambda x0, x1, y0, y1, z0=-0.0178, z1=0.0039: ("box", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (0, 0, 0), (x1 - x0, y1 - y0, z1 - z0))
    c, hx = PROBES["temperature_probe"][1], PROBES["ec_probe"][0]
    f = PROBES["ec_probe"][1]
    hold = [wall(-0.0120, 0.0120, c + CLIP_R, -0.0058), wall(-0.0165, 0.0165, f + CLIP_R, c - CLIP_R), wall(-hx + CLIP_R, hx - CLIP_R, -0.0660, f + CLIP_R)]
    hold += [wall(*sorted((s * CLIP_R, s * 0.0148)), c - CLIP_R, c + CLIP_R) for s in (-1, 1)] + [wall(*sorted((s * (hx + CLIP_R), s * (hx + CLIP_R + 0.0012))), -0.0660, f + CLIP_R) for s in (-1, 1)]
    hold += [wall(*sorted((s * 0.0064, s * 0.0104)), -0.0058, 0.0095, -0.0276, 0.0058) for s in (-1, 1)]
    for x, y in PROBES.values():
        hold += [wall(x - CLIP_R, x + CLIP_R, y + 0.0064, y + CLIP_R, -0.0178, SEAT)] + [wall(*sorted((x + s * 0.0064, x + s * CLIP_R)), y - 0.0050, y + 0.0064, -0.0178, SEAT) for s in (-1, 1)]
        if x:                                               # the tips of a clip hold the cap, the 12 mm shaft passes between them
            hold += [wall(*sorted((x + s * 0.0064, x + s * CLIP_R)), y - 0.0064, y - 0.0052) for s in (-1, 1)]
        else:
            hold += [wall(-CLIP_R, CLIP_R, y - CLIP_R, y - 0.0064, -0.0178, SEAT)]
    up = lambda r, z0, z1: cyl((0, 0, (z0 + z1) / 2), r, z1 - z0)
    ph, ec, t = (TIPS[k] for k in PROBES)
    return {"body": body, "power_button": [("cylinder", tuple(REAR.to_3x3() @ Vector((0, 0, 0.0026))), (math.pi / 2 - REAR_TURN, 0, math.pi), (0.0034, 0.0052))], "arm_base": base,
            "lower_arm": rod(lower_vector(LEAN)), "lower_rod": rod(lower_vector(LEAN)), "elbow_bracket": bracket, "tension_knob": [cyl((-0.0125, 0, 0), 0.0046, 0.0050, (0, math.pi / 2, 0)), cyl((-0.0178, 0, 0), 0.0071, 0.0056, (0, math.pi / 2, 0))],
            "upper_arm": rod(upper_vector(DROP)) + clips, "upper_rod": rod(upper_vector(DROP)), "probe_holder": hold,
            "ph_probe": [up(0.0047, ph, ph + 0.0150), up(0.0060, ph + 0.0150, 0), up(CAP_R, 0, 0.0529), up(0.0040, 0.0529, OUTLET["ph_probe"])],
            "ec_probe": [up(0.0061, ec, 0.0192), up(0.0092, 0.0192, 0.0212), up(0.0083, 0.0212, 0.0562), up(0.0040, 0.0562, OUTLET["ec_probe"])],
            "temperature_probe": [up(0.0017, t, -0.0303), up(0.0053, -0.0303, 0), up(GRIP_R, 0, 0.0339), up(0.0054, 0.0339, OUTLET["temperature_probe"])]}


def sweeps():
    steps = lambda lo, hi, n: [lo + (hi - lo) * i / n for i in range(n + 1)]
    low, high = [JOINTS[k][4:6] for k in ("lower_arm", "upper_arm")]
    out = [dict(lower_arm=a, upper_arm=b) for a in steps(*low, 8) for b in steps(*high, 8)]
    out += [dict(arm_base=s) for s in steps(0, 1.571, 6)]                                                   # outward, at measuring height
    out += [dict(arm_base=s, lower_arm=0.1, upper_arm=high[1]) for s in steps(-1.571, 1.571, 16)]           # over the housing, raised
    out += [{k: (0, 0, q), "upper_arm": b} for k in PROBES for q in steps(0, 0.16, 8) for b in (0, high[1])]
    return out + [dict(power_button=0.0015), dict(tension_knob=0.05)]


# ------------------------------------------------------------------------------------------ scene
def flexible_cable(objs):
    """Curve from the last clip to the pH electrode for the inspection position; it follows both ends."""
    k, name = "ph_probe", CABLE["ph_probe"]
    data = bpy.data.curves.new("bench_meter_flexible_cable", "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution, data.resolution_u = "3D", CABLE_R[k], 4, 48
    data.materials.append(material(CABLE_MAT[k]))
    ob = bpy.data.objects.new("bench_meter_flexible_cable", data)
    bpy.context.scene.collection.objects.link(ob)
    points = data.splines.new("BEZIER").bezier_points
    points.add(1)
    bpy.context.view_layer.update()
    for i, (end, reach) in enumerate(((f"bench_meter_{name}_anchor", 0.11), (f"bench_meter_{name}_outlet", 0.09))):
        m = bpy.data.objects[end].matrix_world.copy()
        p, d = m.translation, m.to_3x3() @ Vector((0, 0, 1))
        points[i].handle_left_type = points[i].handle_right_type = "FREE"
        points[i].co = p
        points[i].handle_right, points[i].handle_left = p + d * reach, p + d * reach
        hook = ob.modifiers.new(end, "HOOK")
        hook.object = bpy.data.objects[end]
        hook.matrix_inverse = m.inverted()
        hook.vertex_indices_set([3 * i, 3 * i + 1, 3 * i + 2])
    return ob


def show(objs, opened):
    """The rigid cable of the seated pH electrode gives way to a flexible one when the electrode is taken out."""
    name = CABLE["ph_probe"]
    loose = bpy.data.objects.get("bench_meter_flexible_cable")
    if loose is None:
        loose = flexible_cable(objs)
    states = {objs[link]: opened for link in (name, f"{name}_middle", f"{name}_arm")} | {loose: not opened}
    for ob, hidden in states.items():
        ob.hide_render = ob.hide_viewport = hidden
    return list(states)


# ------------------------------------------------------------------------------------------ cable values
# Real values of the cables. The makers of the probes and of the meter state the lengths and, for a cable with a BNC plug, 3.0 mm;
# the other diameters were measured in photos. The weights are those of similar cables from data sheets, scaled to the diameter:
# RG 174 (2.8 mm, 12 g/m), LiYCY 6 x 0.14 (4.9 mm, 38 g/m) and LiYCY 2 x 0.14 (3.9 mm, 20 g/m). The bending stiffnesses are sums
# over wires, insulation and sheath and hold to about a factor of 1.5.
CABLE_VALUES = {"ph_probe": dict(length=1.0, mass_per_length=0.0138, bending_stiffness=1.9e-4), "ec_probe": dict(length=1.0, mass_per_length=0.0229, bending_stiffness=2.2e-4),
                "temperature_probe": dict(length=1.0, mass_per_length=0.0064, bending_stiffness=2.7e-5)}
CABLE_SOURCES = {"length": "maker", "diameter": "maker", "mass_per_length": "similar cable", "bending_stiffness": "calculated"}
# at zero, along the paths above: from the plug to the last clip of the arm, and from there to the probe
ROUTED = {"ph_probe": (0.835, 0.162), "ec_probe": (0.791, 0.163), "temperature_probe": (0.802, 0.128)}
POWER_ROUTED = 0.169


def slack(k):
    """Cable the turn around the foot gives when it is pulled out: it takes 300 degrees of the ring instead of the direct 60."""
    return RING_R[k] * math.radians(300 - 60)


def cable_values():
    """The cables of cables.json; a loose one hangs from its anchor on the arm to its outlet on the probe."""
    out = []
    for k, name in CABLE.items():
        values, (routed, free) = CABLE_VALUES[k], ROUTED[k]
        out.append(dict(name=f"bench_meter_{name}", connects=[f"bench_meter_{k}", f"bench_meter_{k.replace('_probe', '_input')}"], diameter=2 * CABLE_R[k], **values,
                        sources=CABLE_SOURCES | ({} if k == "ph_probe" else {"diameter": "photo"}), drawn_length=round(routed + free, 3),
                        loose=dict(anchor=f"bench_meter_{name}_anchor", outlet=f"bench_meter_{name}_outlet", length=round(values["length"] - routed + slack(k), 3),
                                   color=[round(c, 3) for c in PALETTE[CABLE_MAT[k]]["color"]], replaces=[f"bench_meter_{name}{piece}" for piece in ("", "_middle", "_arm")])))
    return out + [dict(name="bench_meter_power_cable", connects=["power adapter", "bench_meter_power_input"], diameter=0.0030, length=None, sources=dict(diameter="photo"), drawn_length=POWER_ROUTED)]


def cable_weights(model):
    """Mass of the rigid pieces of each loose cable: together they weigh as much as the cable they stand for."""
    out = {}
    for k, name in CABLE.items():
        solid = {link: inertia(model[link])[0] for link in (name, f"{name}_middle", f"{name}_arm")}
        out |= {link: CABLE_VALUES[k]["mass_per_length"] * ROUTED[k][1] * m / sum(solid.values()) for link, m in solid.items()}
    return out


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with_cables = "--no-cables" not in sys.argv
    shapes = collisions()
    model = parts(with_cables)
    more = dict(joints=JOINTS | CABLE_JOINTS, mimic=MIMIC | CABLE_MIMIC, contacts=CONTACTS, show=show, cables=cable_values(), weights=cable_weights(model)) if with_cables else dict(joints=JOINTS, mimic=MIMIC, contacts=SPRINGS)
    run(Model("bench_meter", model, frames=FRAMES, collisions={link: shapes.get(link, []) for link in model}, sweeps=sweeps(), **more))


if __name__ == "__main__":
    main()
