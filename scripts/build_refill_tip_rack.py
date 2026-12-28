"""Build object #178, a light rack of 96 long pipette tips in a reusable base, in objects/laboratory/refill_tip_rack/.

    blender --background --factory-startup --python scripts/build_refill_tip_rack.py

See laboratory_model.py for the outputs and options. The rack follows the INTEGRA ECO rack for 1250 ul tips (order number
3744). Its dimensions were measured in two photos, with the 9 mm grid of the tips as the scale. The base follows the POPTOP
base; only its small version was found in a photo, so the height of the large one (3255) is derived from the rack. Tables are
in millimetres, the model is in metres. The tips are loose bodies (piece.urdf, contents.json) and refill.urdf is the rack alone.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import (ROOT, Model, Pieces, box, cut, cyl, grid_bars, inertia, lathe, pipette_tip,  # noqa: E402
                              ring, rounded_box, run, skin, smooth, tip_level, tip_volume, top_text, urdf)

SLUG = "refill_tip_rack"
MM = 0.001
PITCH, ROWS, COLUMNS = 9.0, "ABCDEFGH", 12

# 1250 ul tip, (r, z) in metres from the outlet up
L, SHOULDER = 0.0975, 0.0834
OUTER = [(0.0007, 0.0), (0.00140, 0.0150), (0.00275, 0.0450), (0.0036, 0.0740), (0.0037, 0.0833), (0.00405, 0.0837), (0.00405, L)]
INNER = [(0.0004, 0.0), (0.00095, 0.0150), (0.0023, 0.0450), (0.00315, 0.0740), (0.00325, 0.0826), (0.0035, 0.0850), (0.00365, L)]

# rack, in its own frame: origin at the middle of its bottom
FLANGE = 82.9                            # upper side of the thin rim
DECK = 86.6                              # the tips hang in the tray
RIM = 89.0
LID_TOP, FRAME_TOP = 102.5, 105.1
HINGE = (0, 53.3, 83.2)
TIP_Z = DECK * MM - SHOULDER + 0.0001

# base
WHITE_TOP, STEP, TOP = 72.7, 78.2, 86.3
SEAT = TOP - FLANGE + 0.6                # the rim of the rack rests just above the base
LIFT = 24.0
FLOOR = 2.1                              # frame of the carrier above the ground
LATCH = 72.75                            # lower edge of the room for the latch of the rack
RECESS = [(38.2, 72.7), (36.4, 71.6), (34.6, 67.6), (33.2, 64.6), (29.4, 58.4), (22.8, 53.0), (15.4, 50.2), (8.0, 49.3), (0, 49.2)]


def mm(*values):
    return tuple(v * MM for v in values)


def shell(rings):
    """Solid through rounded rectangles (half width, half depth, corner radius, z) in millimetres."""
    return rounded_box([mm(*r) for r in rings])


def block(center, size, bevel=0.0):
    return box(mm(*center), mm(*size), bevel * MM)


def extrude(points, y0, y1):
    """Solid between two depths from (x, z) points."""
    return skin([[Vector(mm(x, y, z)) for x, z in points] for y in (y0, y1)])


def plate(points, z0, z1):
    """Flat plate from (x, y) points."""
    return skin([[Vector(mm(x, y, z)) for x, y in points] for z in (z0, z1)])


def mirrored(points):
    """Close a right half outline with its mirror image."""
    return points + [(-x, z) for x, z in reversed(points) if x > 0]


def hole(row, column):
    """Centre of a hole: A1 is at the back left, rows run to the front, columns to the right."""
    return ((column - (COLUMNS - 1) / 2) * PITCH * MM, ((len(ROWS) - 1) / 2 - row) * PITCH * MM)


HOLES = {f"{name}{c + 1}": hole(r, c) for r, name in enumerate(ROWS) for c in range(COLUMNS)}


# ---------------------------------------------------------------------------------------- base
def base():
    """White shell with a black top that runs down into the finger recess in front."""
    body = [(77.6, 59.6, 8.0, 0.0), (79.0, 61.0, 9.2, 1.0), (79.2, 61.2, 9.4, 3.0), (76.9, 58.9, 8.6, WHITE_TOP)]
    scoop = [(27.5, 80.0), (27.0, 66.0), (24.2, 59.4), (18.0, 55.2), (10.0, 53.8), (0, 53.6)]

    def cavity(floor):
        return shell([(66.4, 48.9, 3.0, floor), (66.4, 48.9, 3.0, 120.0)])

    def recess():
        return extrude(mirrored(smooth(RECESS, 4)), -70.0, -49.5)

    def hollow():
        return skin([[Vector(mm(x * k, y, 66.0 + (z - 66.0) * k)) for x, z in mirrored(smooth(scoop, 4))] for y, k in ((-70.0, 1.1), (-59.0, 1.04), (-55.0, 0.93), (-52.2, 0.7))])

    def latch():
        """The front is set back in the middle, where the latch of the rack hangs down."""
        return block((0, -60.2, LATCH + 15.0), (78.0, 20.0, 30.0))

    white = cut(cut(shell(body), recess()), cavity(1.8))
    top = shell([(76.2, 58.2, 8.0, WHITE_TOP + 0.05), (76.0, 58.0, 8.0, STEP - 0.4), (75.6, 57.6, 7.6, STEP), (73.2, 55.2, 6.0, STEP + 0.05), (72.9, 54.9, 6.0, TOP - 0.8), (72.1, 54.1, 5.4, TOP)])
    inlay = cut(shell([(hx - 0.1, hy - 0.1, r, z) for hx, hy, r, z in body[:-1]] + [(76.8, 58.8, 8.5, WHITE_TOP + 0.05)]), recess(), "INTERSECT")
    parts = [("white", white, True), ("black", cut(cut(cut(top, cavity(1.8)), hollow()), latch()), True), ("black", cut(cut(cut(inlay, cavity(1.8)), hollow()), latch()), True)]
    for s in (1, -1):
        for z in (68.6, 65.7, 63.2, 60.6, 58.0):                              # grip lines
            y = -(61.2 - 2.3 * (z - 3.0) / (WHITE_TOP - 3.0))
            inner = 39.6 if z > 62 else 38.0
            parts.append(("white", block((s * (inner + 68.0) / 2, y, z), (68.0 - inner, 0.7, 0.8), 0.2), True))
    return parts


def carrier():
    """Black tray that lifts the rack: a floor below it and a toothed rail on each side."""
    parts = [("black", block((0, 0, 0.85), (129.0, 60.0, 1.5), 0.3), True)]
    top = TOP - FLOOR + 0.05                                                  # the rim of the rack lies on the rails
    for s in (1, -1):
        rail = [(56.2, 1.0), (65.2, 1.0), (65.2, 40.0), (63.6, 41.0), (63.6, 46.0), (65.2, 47.0), (65.2, 58.0), (63.6, 59.0), (63.6, 64.0), (65.2, 65.0), (65.2, 72.0),
                (64.0, 73.0), (64.0, top), (62.2, top), (62.2, 79.0), (56.2, 79.0 - 4.0)]
        parts.append(("black", extrude([(s * x, z) for x, z in rail], -20.0, 20.0), True))
    return [(m, cut(bm, block((0, 0, 60.0), (140.0, 8.0, 100.0))) if i else bm, mass) for i, (m, bm, mass) in enumerate(parts)]


# ---------------------------------------------------------------------------------------- rack
def fluted(hx, hy, r, z, waves=0.0):
    """Rounded rectangle whose sides follow the columns and rows of the tips in shallow waves."""
    row = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(9):
            a = math.pi / 2 * (k + i / 8)
            row.append(Vector(mm(sx * (hx - r) + r * math.cos(a), sy * (hy - r) + r * math.sin(a), z)))
        across = k % 2 == 0                                                   # after the first corner comes the back side
        half, n = (hx - r, 72) if across else (hy - r, 48)
        for i in range(1, n):
            t = half * (1 - 2 * i / n)
            wave = waves * (0.5 + 0.5 * math.cos(2 * math.pi * (t - PITCH / 2) / PITCH)) * min(1.0, (half - abs(t)) / 4.0)
            row.append(Vector(mm(sx * t, sy * (hy + wave), z) if across else mm(sx * (hx + wave), sy * t, z)))
    return row


def rack():
    """Thin clear shell with a blue tray."""
    t = 0.45
    wall = [(47.0, 31.6, 4.4, 0.0, 0), (49.2, 33.8, 4.8, 0.8, 0), (51.0, 35.6, 4.8, 2.8, 0.3), (51.7, 36.3, 5.2, 6.0, 0.9)]
    wall += [(51.7 + 2.7 * f, 36.3 + 3.2 * f, 5.2 + 1.8 * f, 6.0 + 66.0 * f, 0.9 * (1.0 - f ** 4)) for f in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]
    wall += [(54.7, 39.8, 7.0, 77.4, 0), (55.2, 40.4, 7.0, 78.3, 0), (60.4, 46.6, 8.0, 78.7, 0), (60.9, 47.1, 8.0, 79.3, 0), (61.1, 47.3, 8.0, FLANGE - t, 0), (66.9, 52.85, 9.0, FLANGE - t, 0)]
    inner = [(hx - t, hy - t, r - t, z + t if z < 3 or 78 < z < 79 else z, w) for hx, hy, r, z, w in wall[:-2]] + [(60.65, 46.85, 7.55, FLANGE, 0), (66.9, 52.85, 9.0, FLANGE, 0)]
    clear = skin([fluted(*r) for r in wall + inner[::-1]])
    parts = [("pet", clear, True)]
    for s in (1, -1):                                                         # grip tabs at the short sides
        parts.append(("pet", plate([(s * 66.8, -13.7), (s * 69.6, -10.4), (s * 70.5, -8.5), (s * 70.5, 16.1), (s * 69.4, 19.4), (s * 66.8, 23.1)], FLANGE - t, FLANGE), True))
    catch = mirrored([(13.2, 82.2), (13.2, 74.6), (11.4, 72.6), (0, 72.6)])
    parts.append(("pet", extrude(catch, -52.7, -50.7), False))

    tray = shell([(59.6, 45.8, 7.0, 79.4), (59.9, 46.1, 7.2, 83.2), (62.0, 48.5, 8.4, 83.3), (62.0, 48.5, 8.4, RIM - 0.8), (61.3, 47.8, 7.8, RIM), (58.6, 45.0, 6.0, RIM), (57.8, 44.2, 5.6, RIM - 0.7), (57.4, 43.8, 5.4, DECK)])
    tray = cut(tray, shell([(58.6, 44.8, 6.2, 70.0), (58.6, 44.8, 6.2, 83.6), (56.4, 42.8, 5.0, DECK - 1.2)]))
    holes = bmesh.new()
    for x, y in HOLES.values():
        bmesh.ops.create_cone(holes, cap_ends=True, segments=32, radius1=0.00385, radius2=0.00385, depth=0.0060, matrix=Matrix.Translation((x, y, (DECK - 1.0) * MM)))
    parts.append(("eco_blue", cut(tray, holes), True))
    return parts


def front(z):
    """Depth of the front of the dome."""
    return -42.0 + 3.1 * (z - 91.2) / 9.8


def lid():
    """Clear lid in the closed position: rim, step over the tray, dome with a raised frame, bulge and latch in front."""
    t = 0.42
    outer = [(66.9, 52.85, 9.0, FLANGE + 0.05), (66.9, 52.85, 9.0, FLANGE + 0.05 + t), (63.4, 49.9, 8.8, FLANGE + 0.05 + t), (63.0, 49.5, 8.6, 88.9), (62.5, 49.0, 8.2, 89.8), (58.0, 43.0, 7.6, 90.5), (57.1, 42.1, 7.2, 91.2),
             (56.0, 39.0, 6.6, 101.0), (55.3, 38.2, 6.2, 102.1), (54.3, 37.2, 5.6, LID_TOP), (46.2, 28.0, 8.5, LID_TOP), (45.4, 27.2, 8.0, 103.2), (44.0, 25.8, 7.4, 104.8), (43.2, 25.0, 7.0, FRAME_TOP)]
    inner = [(42.9, 24.7, 6.8, FRAME_TOP - t), (43.6, 25.4, 7.1, 104.5), (45.0, 26.8, 7.7, 102.9), (45.8, 27.6, 8.2, LID_TOP - t), (54.1, 37.0, 5.4, LID_TOP - t), (54.9, 37.8, 5.8, 101.8), (55.55, 38.55, 6.2, 100.9),
             (56.65, 41.65, 6.8, 91.0), (57.7, 42.7, 7.3, 90.1), (62.2, 48.7, 8.0, 89.4), (62.55, 49.05, 8.2, 88.7), (62.95, 49.45, 8.4, FLANGE + 0.05)]
    # both ends of the shell are open, so it is the difference of two solids
    dome = cut(shell(outer), shell([(inner[-1][0], inner[-1][1], inner[-1][2], 60.0)] + inner[::-1]))
    parts = [("pet", dome, True)]
    for s in (1, -1):
        parts.append(("pet", plate([(s * 66.8, -13.7), (s * 69.6, -10.4), (s * 70.5, -8.5), (s * 70.5, 16.1), (s * 69.4, 19.4), (s * 66.8, 23.1)], FLANGE + 0.05, FLANGE + 0.05 + t), True))
    arch = mirrored([(29.3, 91.3), (27.4, 92.6), (25.2, 96.4), (23.0, 99.4), (19.0, 101.2), (10.0, 101.7), (0, 101.7)])
    bulge = skin([[Vector(mm(x * k, front(z) + 0.1 - d * (0.2 + (z - 91.3) / 7.0), 91.3 + (z - 91.3) * k)) for x, z in arch] for d, k in ((0, 1.0), (0.8, 0.985), (1.0, 0.96))])
    parts.append(("pet", bulge, False))
    skirt = mirrored([(27.5, 83.3), (27.5, 76.2), (25.6, 74.3), (16.2, 74.3), (14.6, 71.0), (11.6, 69.4), (0, 69.4)])
    parts.append(("pet", extrude(skirt, -53.7, -53.25), True))
    window = skin([[Vector(mm(x * k, y, 76.0 + (z - 76.0) * k)) for x, z in mirrored([(15.0, 82.6), (15.0, 73.4), (12.4, 70.6), (0, 70.6)])] for y, k in ((-53.7, 1.0), (-55.4, 0.96), (-55.8, 0.92))])
    parts.append(("pet", window, False))
    z = (FRAME_TOP + 0.03) * MM
    parts += [("black", top_text("1250 µl", (-0.0230, -0.0060, z), 0.0062), False), ("black", top_text("96 long pipette tips", (-0.0150, -0.0130, z), 0.0036), False),
              ("black", top_text("S", (0.0330, -0.0130, z), 0.0046), False)]
    mark = [mm(r, FRAME_TOP + h) for r, h in ((3.6, 0.01), (4.2, 0.01), (4.2, 0.03), (3.6, 0.03), (3.6, 0.01))]
    parts.append(("black", lathe(mark, Matrix.Translation(mm(33.0, -13.0, 0)), seg=40), False))
    for _, bm, _ in parts:
        bmesh.ops.translate(bm, verts=bm.verts, vec=[-v * MM for v in HINGE])
    return parts


# child: parent, type, origin, axis, lower, upper, inspection position
JOINTS = {
    "carrier": ("base", "prismatic", mm(0, 0, FLOOR), (0, 0, 1), 0.0, LIFT * MM, LIFT * MM),
    "insert": ("carrier", "floating", (0, 0, round((SEAT - FLOOR) * MM, 5)), None, None, None, (0.0, 0.0, 0.030)),
    "lid": ("insert", "revolute", mm(*HINGE), (-1, 0, 0), 0.0, 1.92, 1.75),
}
# name, link, origin, rpy, purpose
FRAMES = [
    ("base_grip", "base", (0, 0, 0.0400), (0, 0, 0), "grasp"),
    ("insert_seat", "carrier", JOINTS["insert"][2], (0, 0, 0), "insert_seat"),
    ("insert_grip", "insert", mm(0, 0, FLANGE), (0, 0, 0), "grasp"),
    ("tips_volume", "insert", (0, 0, 0.0420), (0, 0, 0), "container_volume"),
    ("tip_a1", "insert", (*HOLES["A1"], TIP_Z), (0, 0, 0), "tip_pickup"),
    ("lid_tab", "lid", mm(0, -55.8 - HINGE[1], 76.0 - HINGE[2]), (0, 0, 0), "grasp"),
]


def collisions():
    def boxes(shapes, shift=(0, 0, 0)):
        return [("box", mm(*(a - b for a, b in zip(c, shift))), tuple(rpy[0]) if rpy else (0, 0, 0), mm(*size)) for c, size, *rpy in shapes]

    sides, tray, rack_walls, cover = [((0, 0, 0.9), (150.0, 118.0, 1.8))], [], [((0, 0, 0.6), (98.0, 68.0, 1.2))], [((0, 0, LID_TOP + 0.8), (108.0, 74.0, 1.0))]
    tilt = math.atan2(3.2, 72.0)
    for s in (1, -1):
        sides += [((s * 71.5, 0, TOP / 2), (10.0, 118.0, TOP)), ((s * 53.0, -54.0, TOP / 2), (44.0, 10.0, TOP))]
        tray += [((s * 63.2, 0, TOP / 2 - FLOOR), (2.0, 40.0, TOP)), ((s * 59.2, 0, 38.0), (6.0, 40.0, 74.0))]
        rack_walls += [((s * 53.2, 0, 40.0), (0.8, 74.0, 76.0), (0, s * tilt, 0)), ((0, s * 38.0, 40.0), (104.0, 0.8, 76.0), (-s * tilt, 0, 0)),
                       ((s * 60.8, 0, 83.8), (2.2, 96.0, 9.4)), ((0, s * 47.0, 83.8), (122.0, 2.4, 9.4)), ((s * 65.2, 0, FLANGE - 0.3), (9.0, 84.0, 0.8)), ((0, s * 50.6, FLANGE - 0.3), (122.0, 4.6, 0.8))]
        cover += [((s * 56.4, 0, 96.8), (1.0, 78.0, 10.8)), ((0, s * 40.4, 96.8), (112.0, 1.0, 10.8), (s * 0.31, 0, 0)), ((s * 63.0, 0, 86.7), (0.8, 96.0, 6.0)), ((0, s * 49.5, 86.7), (124.0, 0.8, 6.0))]
    sides += [((0, 54.0, TOP / 2), (150.0, 10.0, TOP)), ((0, -49.6, TOP / 2), (62.0, 1.4, TOP))]
    cover.append(((0, -54.4, 77.0), (28.0, 2.6, 14.0)))
    # square openings narrower than the round holes give the tip collar a ledge, as in #177
    bars = grid_bars(len(ROWS), COLUMNS, PITCH * MM, 0.0031, 0.0590, 0.0452, (DECK - 1.6) * MM, DECK * MM)
    floor = [((0, 0, 0.8), (129.0, 60.0, 1.5))]
    return {"base": boxes(sides), "carrier": boxes(floor + tray), "insert": boxes(rack_walls) + bars, "lid": boxes(cover, HINGE)}


def tip_collisions():
    """Slimmer than the tip below the shoulder, see pipette_tip_collisions."""
    return ([cyl((0, 0, 0.0150), 0.0011, 0.0300)] + ring(0.0020, 0.0006, 0.0300, 0.0560, 8) + ring(0.0027, 0.0006, 0.0560, SHOULDER - 0.0004, 8)
            + ring(0.0039, 0.0004, SHOULDER, L, 8))


def write_refill(model, folder):
    """The rack with its lid as a free body, with the same frames as in model.urdf."""
    links = ("insert", "lid")
    alone = Model(SLUG, {k: model.parts[k] for k in links}, {"lid": model.joints["lid"]}, [f for f in model.frames if f[1] in links], model.collisions, [])
    text = urdf(alone, {k: inertia(model.parts[k]) for k in links}).replace(f'<robot name="{SLUG}">', f'<robot name="{SLUG}_refill">')
    (folder / "refill.urdf").write_text(text, encoding="utf-8")
    path = folder / "contents.json"
    head, names = path.read_text(encoding="utf-8").split(' "names":', 1)
    path.write_text(head + f' "refill_urdf": "refill.urdf",\n "refill_origin": {json.dumps([0, 0, round(SEAT * MM, 5)])},\n "names":' + names, encoding="utf-8")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("TIP ul to the shoulder", round(tip_volume(0.0826, INNER)), "1250 ul at mm", round(tip_level(1250, INNER) * 1e3, 1))
    tips = Pieces("pipette tip", pipette_tip(32, 0, OUTER, INNER), tip_collisions(),
                  [[x, y, SEAT * MM + TIP_Z, 0, 0, 0, 1] for x, y in HOLES.values()], list(HOLES), carrier="insert")
    sweeps = [dict(carrier=LIFT * MM * i / 4) for i in range(5)] + [dict(lid=1.92 * i / 12) for i in range(13)] + [dict(carrier=LIFT * MM, insert=(0, 0, 0.09 * i / 6), lid=0.32 * i) for i in range(7)]
    model = Model(SLUG, {"base": base(), "carrier": carrier(), "insert": rack(), "lid": lid()}, JOINTS, FRAMES, collisions(), sweeps, pieces=tips)
    run(model)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    write_refill(model, Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "objects" / "laboratory" / SLUG)


if __name__ == "__main__":
    main()
