"""Build object #177, the rack of 96 pipette tips, in objects/laboratory/pipette_tip_rack/.

    blender --background --factory-startup --python scripts/build_pipette_tip_rack.py

See laboratory_model.py for the outputs and options. The shape follows the disposable Eppendorf epT.I.P.S. rack for
50-1000 ul (order number 0030075250) in its design since 2019. Its dimensions were measured in two product photos, with
the 9 mm grid of the tips as the scale. Tables are in millimetres, the model is in metres. The tips are loose bodies
(piece.urdf, contents.json) and are the same tip as the one fitted to #176.
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from laboratory_model import (TIP_HOLE_R, TIP_SHOULDER, Model, Pieces, box, cut, glyphs, grid_bars, lathe, pipette_tip,  # noqa: E402
                              pipette_tip_collisions, rounded_box, run, skin, top_text, tube)

MM = 0.001
PITCH, ROWS, COLUMNS = 9.0, "ABCDEFGH", 12
DECK = 62.0                    # top of the tray; the tips hang in it
RIM, EDGE = 58.4, 58.6         # upper edge of the base, lower edge of the closed lid
TOP = 83.0
HINGE = (0, 42.6, 57.6)
HINGES = (-33.0, 33.0)
TIP_Z = DECK * MM - TIP_SHOULDER + 0.0001
ACROSS_X = Matrix.Rotation(math.pi / 2, 4, "Y")            # local Z -> X


def mm(*values):
    return tuple(v * MM for v in values)


def shell(rings):
    """Solid through rounded rectangles (half width, half depth, corner radius, z) in millimetres."""
    return rounded_box([mm(*ring) for ring in rings])


def block(center, size, bevel=0.0):
    return box(mm(*center), mm(*size), bevel * MM)


def prism(points, x0, x1):
    """Solid between two x values from (y, z) points."""
    return skin([[Vector(mm(x, y, z)) for y, z in points] for x in (x0, x1)])


def barrel(x, length, y, z, r):
    return lathe([mm(0, -length / 2), mm(r, -length / 2), mm(r, length / 2), mm(0, length / 2)], Matrix.Translation(mm(x, y, z)) @ ACROSS_X, seg=24)


def hole(row, column):
    """Centre of a hole: A1 is at the back left, rows run to the front, columns to the right."""
    return ((column - (COLUMNS - 1) / 2) * PITCH * MM, ((len(ROWS) - 1) / 2 - row) * PITCH * MM)


HOLES = {f"{name}{c + 1}": hole(r, c) for r, name in enumerate(ROWS) for c in range(COLUMNS)}


def base():
    """White box on a wide foot, with a rim for the lid, four grip steps beside each corner and a tab in front."""
    foot = [(60.6, 47.9, 9.2, 0.0), (61.5, 48.8, 10.0, 0.9), (61.6, 48.8, 10.0, 2.6), (61.2, 48.3, 9.6, 3.6), (60.2, 47.2, 8.8, 4.2), (58.6, 45.0, 7.6, 4.5), (57.0, 40.5, 6.6, 4.8),
            (56.0, 37.9, 5.8, 5.6), (55.3, 37.0, 5.2, 7.2)]
    wall = [(55.1, 36.7, 5.0, 10.0), (55.3, 37.0, 5.0, 54.4), (55.8, 37.6, 5.2, 55.6), (57.6, 39.4, 5.4, 56.2), (58.9, 40.7, 5.6, 56.6), (59.25, 41.0, 5.8, 57.1), (59.25, 41.0, 5.8, 58.0), (58.9, 40.7, 5.5, RIM)]
    outside = shell(foot + wall)
    inside = shell([(60.2, 47.4, 8.7, -2.0), (60.2, 47.4, 8.7, 2.4), (55.5, 38.8, 5.4, 3.2), (53.9, 35.6, 4.0, 5.0), (53.8, 35.5, 3.8, 10.0), (54.0, 35.8, 3.8, 55.4), (57.5, 39.3, 4.2, 57.2), (57.5, 39.3, 4.2, 70.0)])
    out = cut(outside, inside)
    for center, size in (((2.0, -48, 0), (86, 8, 1.8)), ((2.0, 48, 0), (86, 8, 1.8)), ((-61, -6.0, 0), (6, 48, 1.8)), ((61, -6.0, 0), (6, 48, 1.8))):
        out = cut(out, block(center, size))                                   # the rack stands on its four corners
    parts = [("white", out, True)]
    for s in (1, -1):
        for side in (1, -1):
            for k in range(4):
                z = 13.9 + 9.7 * k
                step = prism([(s * 36.4, z + 9.2), (s * 36.86, z + 9.2), (s * 37.30, z + 0.4), (s * 37.20, z), (s * 36.4, z)], *sorted((side * 26.0, side * 50.6)))
                parts.append(("white", step, True))
    tab = [(-17.0, 61.7), (17.0, 61.7)] + [(17.0 * math.cos(a), 55.2 + 5.8 * math.sin(a)) for a in (-math.pi * i / 24 for i in range(25))]
    front = skin([[Vector(mm(x * k, y, z if z > 60 or k == 1 else 55.2 + (z - 55.2) * k)) for x, z in tab] for y, k in ((-37.0, 1), (-43.6, 1), (-43.9, 0.985))])
    parts.append(("white", cut(front, block((0, -39.5, 62.0), (40, 4.0, 7.0))), True))
    for x in HINGES:
        for dx in (-3.6, 3.6):
            parts.append(("white", prism([(40.2, 55.6), (42.4, 56.0), (44.0, 57.0), (44.0, 58.4), (42.9, 59.2), (41.5, 58.6), (40.2, 57.4)], x + dx - 0.7, x + dx + 0.7), True))
    return parts


def tray():
    """Blue tray with 96 holes, set into the rim of the base."""
    deck = shell([(57.0, 38.8, 3.9, 57.5), (57.0, 38.8, 3.9, DECK - 0.4), (56.6, 38.4, 3.5, DECK)])
    deck = cut(deck, shell([(55.6, 37.4, 2.5, 50.0), (55.6, 37.4, 2.5, DECK - 2.0)]))
    holes = bmesh.new()
    for x, y in HOLES.values():
        bmesh.ops.create_cone(holes, cap_ends=True, segments=32, radius1=TIP_HOLE_R, radius2=TIP_HOLE_R, depth=0.0060, matrix=Matrix.Translation((x, y, (DECK - 1.0) * MM)))
    return ("tray_blue", cut(deck, holes), True)


def label():
    """Sticker on the left side, with neutral print."""
    out = [("print", block((-55.35, 0, 29.0), (0.24, 50.0, 34.0)), False)]
    for body, y, z, size in (("50 - 1000 µL", 3.6, 40.2, 5.4), ("96 tips, sterile", 6.6, 34.2, 3.2)):
        bm = glyphs(body, size * MM)
        for v in bm.verts:
            v.co = Vector((-55.49 * MM, y * MM - v.co.x, z * MM + v.co.y))
        bm.normal_update()
        for f in bm.faces:
            if f.normal.x > 0:
                f.normal_flip()
        out.append(("black", bm, False))
    return out


def lid():
    """Transparent lid in the closed position: two flat areas on top, four slim ribs and a press area in front."""
    side = [(59.0, 40.8, 5.6, EDGE), (59.0, 40.7, 5.6, 60.0), (57.8, 38.0, 5.0, 78.6), (57.5, 37.6, 4.8, 80.8), (56.7, 36.8, 4.4, 82.3), (55.2, 35.3, 3.6, TOP)]
    out = cut(shell(side), shell([(57.9, 39.7, 4.5, 50.0), (57.9, 39.6, 4.5, 60.0), (56.7, 36.9, 3.9, 78.6), (56.5, 36.6, 3.7, 80.6), (55.9, 35.9, 3.3, 81.4), (54.2, 34.2, 2.6, 81.8)]))
    for s in (1, -1):
        flat = shell([(18.0, 31.0, 4.0, TOP - 0.7), (18.0, 31.0, 4.0, TOP + 5)])
        bmesh.ops.translate(flat, verts=flat.verts, vec=mm(s * 57.2, 0, 0))
        out = cut(out, flat)
    parts = [("clear_blue", out, True)]

    def front(z):
        """Depth of the front face."""
        return -40.7 + 2.7 * (z - 60.0) / 18.6

    for x, z0 in ((-36.0, 62.4), (-15.9, 60.0), (15.9, 60.0), (36.0, 62.4)):
        parts.append(("clear_blue", prism([(front(z0) + 0.2, z0), (front(z0) - 0.55, z0 + 0.5), (front(79.5) - 0.55, 79.0), (front(79.5) + 0.2, 79.5)], x - 0.45, x + 0.45), False))
    arc = [Vector(mm(15.6 * math.cos(a), front(66.0 + 6.5 * math.sin(a)) - 0.02, 66.0 + 6.5 * math.sin(a))) for a in (math.pi * i / 24 for i in range(25))]
    parts.append(("clear_blue", tube(arc, 0.00018, 8), False))
    for x in HINGES:
        parts.append(("clear_blue", block((x, 40.4, 70.0), (4.0, 1.6, 18.0), 0.3), True))
        parts.append(("clear_blue", prism([(40.6, 58.8), (42.6, 58.6), (42.6, 61.4), (40.0, 62.0)], x - 2.0, x + 2.0), True))
        parts.append(("clear_blue", barrel(x, 4.0, HINGE[1], HINGE[2], 1.3), True))
    z = (TOP + 0.03) * MM
    parts.append(("tray_blue", box(mm(-5.4, 26.1, TOP + 0.01), mm(52.0, 2.8, 0.02)), False))
    parts.append(("print", top_text("1000 µL", (0.0205, 0.0145, z), 0.0062), False))
    for _, bm, _ in parts:
        bmesh.ops.translate(bm, verts=bm.verts, vec=[-v * MM for v in HINGE])
    return parts


# child: parent, type, origin, axis, lower, upper, inspection position
JOINTS = {"lid": ("body", "revolute", mm(*HINGE), (-1, 0, 0), 0.0, 1.92, 1.75)}
# name, link, origin, rpy, purpose
FRAMES = [
    ("box_grip", "body", (0, 0, 0.0320), (0, 0, 0), "grasp"),
    ("tips_volume", "body", (0, 0, 0.0330), (0, 0, 0), "container_volume"),
    ("tip_a1", "body", (*HOLES["A1"], TIP_Z), (0, 0, 0), "tip_pickup"),
    ("lid_tab", "lid", mm(0, -40.6 - HINGE[1], 66.0 - HINGE[2]), (0, 0, 0), "grasp"),
    ("lid_top", "lid", mm(0, -HINGE[1], TOP - HINGE[2]), (0, 0, 0), "place_surface"),
]


def collisions():
    """The tray is a grid of bars, so every hole stays open for its tip. The square openings are narrower
    than the round holes to give the tip collar a ledge (see pipette_tip_collisions)."""
    body = []
    for s in (-1, 1):
        body += [((0, s * 42.6, 2.4), (123.0, 12.4, 4.8)), ((s * 58.3, 0, 2.4), (6.4, 97.6, 4.8)), ((0, s * 36.2, 31.0), (110.4, 1.4, 53.0)), ((s * 54.5, 0, 31.0), (1.4, 73.6, 53.0)),
                 ((0, s * 39.9, 57.4), (118.4, 2.0, 1.8)), ((s * 58.1, 0, 57.4), (2.0, 81.8, 1.8))]
    body.append(((0, -42.8, 55.8), (30.0, 2.0, 11.6)))
    cover = [((0, 0, TOP - 0.6), (113.0, 70.0, 1.2))]
    height = TOP - EDGE - 0.4
    for s in (-1, 1):
        cover.append(((s * 58.0, 0, EDGE + height / 2), (1.6, 74.0, height)))
        cover.append(((0, s * 38.8, EDGE + height / 2), (114.0, 1.6, height), (s * 0.144, 0, 0)))
    return {"body": [("box", mm(*c), (0, 0, 0), mm(*size)) for c, size in body]
            + grid_bars(len(ROWS), COLUMNS, PITCH * MM, 0.0033, 0.0570, 0.0388, (DECK - 2.0) * MM, DECK * MM),
            "lid": [("box", mm(*(a - b for a, b in zip(c, HINGE))), tuple(rpy[0]) if rpy else (0, 0, 0), mm(*size)) for c, size, *rpy in cover]}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tips = Pieces("pipette tip", pipette_tip(seg=32), pipette_tip_collisions(), [[x, y, TIP_Z, 0, 0, 0, 1] for x, y in HOLES.values()], list(HOLES))
    sweeps = [dict(lid=1.92 * i / 16) for i in range(17)]
    run(Model("pipette_tip_rack", {"body": base() + [tray()] + label(), "lid": lid()}, JOINTS, FRAMES, collisions(), sweeps, pieces=tips))


if __name__ == "__main__":
    main()
