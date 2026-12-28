"""Shared Blender code for the laboratory models built from a script (run inside Blender 5.2+).

A build script describes its object as a Model and calls run(model). That writes model.blend,
model.urdf, assets/*.glb and renders/{rest,open}.webp (rest only without joints) into objects/laboratory/<slug>/ and prints the
size, joints and frames for objects/laboratory/collection.json on a line starting with ENTRY. Loose
contents (Pieces) are separate bodies: piece.urdf is one of them, contents.json lists all their poses.
cables.json lists the real values of the object's cables, for a program that lets the loose ones flex.

    blender --background --factory-startup --python scripts/<build script>.py -- [--no-render] [--out <folder>]
"""
import json
import math
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1200, 960
SEG = 64


@dataclass
class Pieces:
    """Identical loose bodies in or on the object; they are not links of its URDF."""
    label: str
    parts: list          # [(material, bmesh, has_mass)] in the piece frame
    collisions: list     # [(kind, centre, rpy, dimensions)]
    poses: list          # [x, y, z, qx, qy, qz, qw] in the root link frame
    names: list          # one name per pose
    carrier: str | None = None     # link that takes the pieces along when it moves


@dataclass
class Model:
    """One articulated object. All lengths are metres."""
    slug: str
    parts: dict          # link: [(material, bmesh, has_mass)], each in its link frame, root link first
    joints: dict         # child link: (parent, type, origin, axis, lower, upper, inspection position); a "floating" link is
                         # loose: it has no axis and no limits, and its positions are offsets (x, y, z) from the origin; a
                         # "fixed" link only keeps parts separate that a program may want to hide
    frames: list         # (name, link, origin, rpy, purpose)
    collisions: dict     # link: [(kind, centre, rpy, dimensions)]
    sweeps: list         # poses ({link: position}) in which no two links may intersect
    contacts: set = field(default_factory=set)     # frozenset link pairs that touch by design
    pieces: Pieces | None = None
    mimic: dict = field(default_factory=dict)      # child link: (child link of the leading joint, multiplier)
    cables: list = field(default_factory=list)     # one dict per cable, as cables.json lists them
    weights: dict = field(default_factory=dict)    # link: mass that replaces the one of its solid parts
    show: Callable | None = None                   # show(objects, opened) hides and shows objects for the rest and the inspection
                                                   # position and returns them


# Collection palette: off-white, clay accent, dark grey; plus grey, PTFE and glass. The laboratory models that follow a real
# product carry its colours instead, from "white" down.
PALETTE = {
    "board": dict(color=(0.62, 0.60, 0.56), rough=0.45),
    "accent": dict(color=(0.55, 0.14, 0.05), rough=0.5),
    "dark": dict(color=(0.05, 0.055, 0.055), rough=0.6),
    "grey": dict(color=(0.30, 0.31, 0.31), rough=0.55),
    "ptfe": dict(color=(0.78, 0.79, 0.78), rough=0.4),
    "print": dict(color=(0.80, 0.80, 0.78), rough=0.7),
    "glass": dict(color=(0.96, 0.98, 0.98), rough=0.02, glass=True),
    "clear_pp": dict(color=(0.93, 0.95, 0.95), rough=0.30, glass=True, alpha=0.5),
    "milky_pp": dict(color=(0.86, 0.87, 0.86), rough=0.35, glass=True, alpha=0.7, transmission=0.45),
    "amber": dict(color=(0.30, 0.09, 0.02), rough=0.05, glass=True, alpha=0.8, transmission=0.85),
    "steel": dict(color=(0.56, 0.57, 0.58), rough=0.28, metal=True),
    "clear_pet": dict(color=(0.88, 0.91, 0.90), rough=0.28, glass=True, alpha=0.5, transmission=0.8),
    "white": dict(color=(0.76, 0.77, 0.77), rough=0.4),
    "black": dict(color=(0.010, 0.010, 0.011), rough=0.35),
    "blue": dict(color=(0.006, 0.055, 0.27), rough=0.25),
    "mechanism": dict(color=(0.30, 0.31, 0.31), rough=0.55),
    "tray_blue": dict(color=(0.012, 0.075, 0.42), rough=0.35),
    "pet": dict(color=(0.96, 0.975, 0.975), rough=0.03, glass=True, alpha=0.22),
    "eco_blue": dict(color=(0.13, 0.27, 0.42), rough=0.35),
    "clear_blue": dict(color=(0.52, 0.74, 0.98), rough=0.05, glass=True, alpha=0.38),
    "casing": dict(color=(0.76, 0.77, 0.77), rough=0.4),
    "red": dict(color=(0.55, 0.012, 0.012), rough=0.4),
    "leaf": dict(color=(0.018, 0.19, 0.040), rough=0.35),
    "pei": dict(color=(0.80, 0.64, 0.20), rough=0.04, glass=True, alpha=0.5),
    "cream": dict(color=(0.68, 0.55, 0.29), rough=0.45),
    "ivory": dict(color=(0.66, 0.62, 0.50), rough=0.45),
    "natural": dict(color=(0.74, 0.69, 0.54), rough=0.35),
    "teal": dict(color=(0.095, 0.31, 0.34), rough=0.4),
    "adapter": dict(color=(0.0, 0.26, 0.42), rough=0.35),
    "petrol": dict(color=(0.012, 0.135, 0.19), rough=0.4),
    "mint": dict(color=(0.20, 0.55, 0.53), rough=0.45),
    "aqua": dict(color=(0.22, 0.55, 0.59), rough=0.45),
    "royal": dict(color=(0.016, 0.022, 0.24), rough=0.35),
    "coil": dict(color=(0.70, 0.69, 0.58), rough=0.45),
    "maroon": dict(color=(0.30, 0.04, 0.03), rough=0.35),
    "lcd": dict(color=(0.133, 0.130, 0.068), rough=0.15),
    "smoke": dict(color=(0.035, 0.032, 0.027), rough=0.05, glass=True, alpha=0.8, transmission=0.55),
    "orange": dict(color=(0.72, 0.095, 0.006), rough=0.35),
    "apricot": dict(color=(0.74, 0.22, 0.022), rough=0.3),
    "bone": dict(color=(0.69, 0.68, 0.62), rough=0.45),
    "yellow_pp": dict(color=(0.88, 0.86, 0.30), rough=0.30, glass=True, alpha=0.65, transmission=0.5),
    "cobalt": dict(color=(0.006, 0.030, 0.46), rough=0.3),
}
DENSITY = {"board": 905, "accent": 905, "dark": 905, "grey": 905, "ptfe": 2200, "glass": 2230, "clear_pp": 905, "milky_pp": 905, "clear_pet": 1350, "steel": 7900, "amber": 2230, "print": 905,
           "white": 905, "black": 905, "blue": 905, "mechanism": 1390, "tray_blue": 905, "clear_blue": 905, "eco_blue": 905, "pet": 1350, "casing": 640, "red": 905, "leaf": 905, "pei": 1270, "cream": 1050, "ivory": 1050, "natural": 905,
           "teal": 905, "adapter": 905, "petrol": 1050, "mint": 905, "aqua": 905, "royal": 905, "coil": 1200, "maroon": 1410, "lcd": 905, "smoke": 1180, "orange": 905, "apricot": 905, "bone": 1130, "yellow_pp": 905, "cobalt": 905}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*d["color"], 0.3 if d.get("glass") else 1)
    m.use_nodes = True
    sh = m.node_tree.nodes.get("Principled BSDF")
    sh.inputs["Base Color"].default_value = (*d["color"], 1)
    sh.inputs["Roughness"].default_value = d["rough"]
    if d.get("metal"):
        sh.inputs["Metallic"].default_value = 1.0
    if d.get("glass"):
        sh.inputs["Transmission Weight"].default_value = d.get("transmission", 1.0)
        sh.inputs["IOR"].default_value = 1.47
    return m


def glass_for_export(on):
    """GLBs carry glass as plain alpha blending, which every URDF viewer understands."""
    for name, d in PALETTE.items():
        if d.get("glass") and name in bpy.data.materials:
            sh = bpy.data.materials[name].node_tree.nodes.get("Principled BSDF")
            sh.inputs["Transmission Weight"].default_value = 0.0 if on else d.get("transmission", 1.0)
            sh.inputs["Alpha"].default_value = d.get("alpha", 0.28) if on else 1.0


# ------------------------------------------------------------------------------------------ meshes
ALONG_NEG_X = Matrix.Rotation(-math.pi / 2, 4, "Y")        # local Z -> -X
ALONG_NEG_Y = Matrix.Rotation(math.pi / 2, 4, "X")         # local Z -> -Y


def lathe(profile, m=None, seg=SEG, groove=None):
    """Revolve (r, z) points about Z. Ends on the axis give a solid, otherwise the profile closes itself.

    groove(r, z, angle) is taken off the radius, for ribs and flutes."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            angles = [2 * math.pi * i / seg for i in range(seg)]
            radii = [r - (groove(r, z, a) if groove else 0.0) for a in angles]
            rings.append([bm.verts.new((q * math.cos(a), q * math.sin(a), z)) for q, a in zip(radii, angles)])
    pairs = list(zip(rings, rings[1:]))
    if len(rings[0]) > 1 and len(rings[-1]) > 1:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        for i in range(seg):
            j = (i + 1) % seg
            ring = [a[0]] if len(a) == 1 else [a[i], a[j]]
            ring += [b[0]] if len(b) == 1 else [b[j], b[i]]
            bm.faces.new(ring)
    return finish(bm, m)


def box(center, size, bevel=0.0, m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(v.co[i] * size[i] + center[i] for i in range(3))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return finish(bm, m)


def thread(root, crest, z0, pitch, turns, width, per_turn=48):
    """Raised right-hand screw thread on a cylinder of radius root, fading out at both ends."""
    bm = bmesh.new()
    n = round(turns * per_turn)
    rows = []
    for i in range(n + 1):
        a = 2 * math.pi * i / per_turn
        fade = min(1.0, i / (per_turn / 8), (n - i) / (per_turn / 8))
        r, z = root - 0.0002, z0 + pitch * i / per_turn
        top = root + (crest - root) * fade
        rows.append([bm.verts.new((q * math.cos(a), q * math.sin(a), z + dz))
                     for q, dz in ((r, -width / 2), (top, -width / 5), (top, width / 5), (r, width / 2))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return finish(bm)


def skin(rings, closed=False):
    """Solid through outlines with the same number of points, capped at both ends or, if closed, joined from the last to the first."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(rows, rows[1:] + rows[:1] if closed else rows[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if not closed:
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
    return finish(bm)


def extrude(outline, lo, hi, axis):
    """Outline extruded along X ((y, z) points), Y ((x, z) points) or Z ((x, y) points)."""
    place = {"X": lambda p, c: (c, *p), "Y": lambda p, c: (p[0], c, p[1]), "Z": lambda p, c: (*p, c)}[axis]
    return skin([[place(p, c) for p in outline] for c in (lo, hi)])


def loft(sections, seg=SEG):
    """Solid through superellipse sections (centre, u axis, v axis, half width, half height, exponent)."""
    rings = []
    for c, u, v, a, b, n in sections:
        ring = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            x, y = (math.copysign(abs(f) ** (2 / n), f) for f in (math.cos(t), math.sin(t)))
            ring.append(Vector(c) + Vector(u) * a * x + Vector(v) * b * y)
        rings.append(ring)
    return skin(rings)


def rounded_box(rings, per_corner=8):
    """Solid through rounded rectangles (half width, half depth, corner radius, z), capped at both ends.

    Running up the outside and back down the inside gives an open box.
    """
    rows = []
    for hx, hy, rad, z in rings:
        row = []
        for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for i in range(per_corner + 1):
                a = math.pi / 2 * (k + i / per_corner)
                row.append((sx * (hx - rad) + rad * math.cos(a), sy * (hy - rad) + rad * math.sin(a), z))
        rows.append(row)
    return skin(rows)


def spline(points, per=12):
    """Smooth path through the points (Catmull-Rom)."""
    p = [Vector(q) for q in points]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(per):
            t = i / per
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def smooth(rows, steps=5):
    """Catmull-Rom curve through tuples of numbers, e.g. the rows of a table of cross sections."""
    out = []
    ext = [rows[0], *rows, rows[-1]]
    for p0, p1, p2, p3 in zip(ext, ext[1:], ext[2:], ext[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [rows[-1]]


def tube(path, r, seg=12):
    """Cable: a round solid along a path."""
    bm, rows, up = bmesh.new(), [], None
    path = [Vector(q) for q in path]
    for i, c in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        up = (d.orthogonal() if up is None else up - d * up.dot(d)).normalized()
        v = d.cross(up)
        rows.append([bm.verts.new(c + r * (up * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
    for a, b in zip(rows, rows[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return finish(bm)


def ball(center, r):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    return finish(bm)


def finish(bm, m=None):
    if m is not None:
        bm.transform(m)
        bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def on_cylinder(r, phi, z):
    """Point on a vertical cylinder; phi = 0 faces the front (-Y) and grows toward +X."""
    return Vector((r * math.sin(phi), -r * math.cos(phi), z))


def patch(r, phi0, phi1, z0, z1, r1=None, corner=0.0):
    """Printed mark: a thin open surface that follows a vertical cylinder, or a cone with radius r1 at z1. corner rounds its corners."""
    bm = bmesh.new()
    n = max(1, math.ceil((phi1 - phi0) / math.radians(1 if corner else 4)))
    cols = []
    for i in range(n + 1):
        phi = phi0 + (phi1 - phi0) * i / n
        gap = max(0.0, corner - r * min(phi - phi0, phi1 - phi))
        inset = corner - math.sqrt(max(0.0, corner * corner - gap * gap)) * 0.999
        cols.append([bm.verts.new(on_cylinder(q, phi, z)) for q, z in ((r, z0 + inset), (r if r1 is None else r1, z1 - inset))])
    for a, b in zip(cols, cols[1:]):
        bm.faces.new((a[0], b[0], b[1], a[1]))
    return bm


def trace(r, points, width):
    """Printed line on a vertical cylinder, through (distance along the circumference, z) points."""
    bm, rows = bmesh.new(), []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        n = Vector((a[1] - b[1], b[0] - a[0])).normalized() * width / 2
        rows.append([bm.verts.new(on_cylinder(r, (p[0] + k * n.x) / r, p[1] + k * n.y)) for k in (1, -1)])
    for (a, b), (c, d) in zip(rows, rows[1:]):
        bm.faces.new((a, b, d, c))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() * Vector((1, 1, 0))) < 0:
            f.normal_flip()
    return bm


def glyphs(body, size, bold=0.0, font=None):
    """Flat text mesh in the XY plane, centred on the origin; bold widens the strokes by that part of the size. font names a
    font that ships with Blender, such as Inter.woff2; without it the built-in font is used."""
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u, cu.offset = body, size, "CENTER", "CENTER", 3, bold * size
    if font:
        cu.font = bpy.data.fonts.load(str(Path(bpy.utils.system_resource("DATAFILES", path="fonts")) / font), check_existing=True)
    ob = bpy.data.objects.new("text", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    return bm


def text(body, r, phi, z, size, stretch=1.0, upward=False, bold=0.0, font=None):
    """Printed text wrapped on a vertical cylinder, centred on (phi, z); stretch widens the letters, upward turns the line to read from below."""
    bm = glyphs(body, size, bold, font)
    if upward:
        bm.transform(Matrix.Rotation(math.pi / 2, 4, "Z"))
    for _ in range(4):                                       # strokes may leave the cylinder by 0.01 mm
        long = [e for e in bm.edges if (stretch * (e.verts[0].co.x - e.verts[1].co.x)) ** 2 > 8 * r * 0.00001]
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for v in bm.verts:
        v.co = on_cylinder(r, phi + stretch * v.co.x / r, z + v.co.y)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) < 0:
            f.normal_flip()
    return bm


def front_text(body, center, size, depth=None):
    """Printed text facing the front (-Y); depth(x) lets it follow a curved face."""
    bm = glyphs(body, size)
    if depth:                                                # long strokes need points in between to follow the curve
        for _ in range(3):
            long = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > size / 6]
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    depth = depth or (lambda x: 0.0)
    for v in bm.verts:
        v.co = Vector((center[0] + v.co.x, center[1] + depth(v.co.x), center[2] + v.co.y))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    return bm


def top_text(body, center, size):
    """Printed text on a horizontal face, read from the front."""
    bm = glyphs(body, size)
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    return bm


def lettering(body, size, m):
    """Printed text: the letters lie in the XY plane of the matrix and are read from its +Z side."""
    bm = glyphs(body, size)
    bm.transform(m)
    bm.normal_update()
    n = m.to_3x3() @ Vector((0, 0, 1))
    for f in bm.faces:
        if f.normal.dot(n) < 0:
            f.normal_flip()
    return bm


def cut(bm, cutter, operation="DIFFERENCE"):
    """Boolean difference (or INTERSECT, UNION) of two closed parts."""
    obs = []
    for part in (bm, cutter):
        me = bpy.data.meshes.new("cut")
        part.to_mesh(me)
        part.free()
        ob = bpy.data.objects.new("cut", me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    mod = obs[0].modifiers.new("cut", "BOOLEAN")
    mod.operation, mod.solver, mod.object = operation, "EXACT", obs[1]
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(obs[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = bmesh.new()
    out.from_mesh(me)
    for ob in obs:
        bpy.data.objects.remove(ob)
    return out


def curve(points):
    """Smooth function through (x, y) points without overshoot (monotone cubic), constant outside them."""
    xs, ys = zip(*points)
    h = [b - a for a, b in zip(xs, xs[1:])]
    d = [(b - a) / w for a, b, w in zip(ys, ys[1:], h)]
    slopes = [0.0] * len(xs)
    for i in range(1, len(d)):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            slopes[i] = (a + b) / (a / d[i - 1] + b / d[i])
    slopes[0], slopes[-1] = d[0], d[-1]

    def value(x):
        if x <= xs[0] or x >= xs[-1]:
            return ys[0] if x <= xs[0] else ys[-1]
        i = next(k for k, b in enumerate(xs[1:]) if x <= b)
        t = (x - xs[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * slopes[i]
                + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * slopes[i + 1])
    return value


def bezier(p0, p1, p2, p3, n=18):
    pts = []
    for i in range(n + 1):
        t = i / n
        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        pts.append(tuple(sum(w[k] * p[a] for k, p in enumerate((p0, p1, p2, p3))) for a in range(2)))
    return pts


# ------------------------------------------------------------------------------------------ shared parts
BOTTLE_R, BOTTLE_RIM = 0.0505, 0.2250            # one-litre GL 45 bottle: outer radius, height of the glass
# (r, z) of the outside from the shoulder to the bead under the thread, read off two photos of the bottle
BOTTLE_SHOULDER = [(0.0505, 0.1360), (0.0502, 0.1405), (0.0492, 0.1440), (0.0474, 0.1477), (0.0464, 0.1494), (0.0460, 0.1503), (0.0447, 0.1531), (0.0443, 0.1539),
                   (0.0415, 0.1587), (0.0380, 0.1642), (0.0340, 0.1702), (0.0300, 0.1762), (0.0268, 0.1810), (0.0245, 0.1855), (0.0233, 0.1888), (0.0230, 0.1912), (0.0234, 0.1930),
                   (0.0248, 0.1944), (0.0252, 0.1956), (0.0248, 0.1968), (0.0225, 0.1985), (0.0206, 0.2005)]


def bottle_profile():
    """Closed (r, z) profile of the one-litre glass bottle: 101 mm across, rim at 225 mm."""
    outer = [(0, 0.0030), (0.0290, 0.0026), (0.0370, 0.0014), (0.0385, 0.0002), (0.0395, 0.0)]
    outer += [(0.0395 + 0.0110 * math.sin(a), 0.0110 - 0.0110 * math.cos(a)) for a in (math.pi / 2 * i / 9 for i in range(1, 10))]
    outer += smooth(BOTTLE_SHOULDER, 3) + [(0.0205, 0.2020), (0.0205, 0.2240), (0.0198, 0.2250)]
    inner = [(0.0163, 0.2250), (0.0157, 0.2242)]
    inner += smooth([(0.0157, 0.2040), (0.0159, 0.1980), (0.0167, 0.1930), (0.0180, 0.1886), (0.0200, 0.1842), (0.0228, 0.1795), (0.0260, 0.1748), (0.0298, 0.1693),
                     (0.0336, 0.1639), (0.0372, 0.1588), (0.0406, 0.1538), (0.0434, 0.1493), (0.0456, 0.1452), (0.0470, 0.1410), (0.0474, 0.1360)], 3)
    inner += [(0.0474, 0.0200)] + [(0.0390 + 0.0084 * math.cos(a), 0.0128 - 0.0084 * math.sin(a)) for a in (math.pi / 2 * i / 9 for i in range(9))] + [(0.0370, 0.0046), (0.0290, 0.0062), (0, 0.0068)]
    return outer + inner


def bottle_level(ml):
    """Height of a mark of the bottle's scale."""
    return 0.0068 + ml * 0.0001464


def bottle():
    """Parts of the one-litre bottle: glass with a GL 45 thread, and the print with scale and label field, which faces the front."""
    out = [("glass", lathe(bottle_profile(), seg=96), True), ("glass", thread(0.0205, 0.0222, 0.2062, 0.0040, 2.25, 0.0026), True)]
    r, deg = BOTTLE_R + 0.00006, math.radians
    for ml in range(100, 1000, 100):
        out.append(("grey", patch(r, deg(-9.5), deg(20.9), bottle_level(ml) - 0.00025, bottle_level(ml) + 0.00025), False))
        out.append(("grey", text(str(ml), r, deg(30.8), bottle_level(ml), 0.0058), False))
    out.append(("grey", patch(r, deg(-62), deg(-17.2), 0.0402, 0.0654, corner=0.0040), False))
    out += [("grey", text("1000 ml", r, deg(-37), 0.0690, 0.0064), False), ("grey", text("APPROX. VOL.", r, deg(-11.8), 0.0750, 0.0030, upward=True), False)]
    x0, x1, z0, z1, c = -0.0510, -0.0214, 0.0214, 0.0277, 0.0018               # empty frame for a code, open at the top
    corner = lambda x, z, a0: [(x + c * math.cos(a0 + math.pi / 2 * i / 6), z + c * math.sin(a0 + math.pi / 2 * i / 6)) for i in range(7)]
    frame = [(x0 + 0.0035, z1), *corner(x0 + c, z1 - c, math.pi / 2), *corner(x0 + c, z0 + c, math.pi), *corner(x1 - c, z0 + c, -math.pi / 2), *corner(x1 - c, z1 - c, 0), (x1 - 0.0035, z1)]
    return out + [("grey", trace(r, frame, 0.0005), False)]


def bottle_shapes():
    """Collision shapes of the bottle, which keep it hollow with an open neck."""
    return ([cyl((0, 0, 0.0036), 0.0500, 0.0072)] + ring(BOTTLE_R, 0.0031, 0.0072, 0.1400) + cone_ring(0.0503, 0.1410, 0.0245, 0.1860, 0.0030)
            + ring(0.0250, 0.0060, 0.1860, 0.2000, 8) + ring(0.0205, 0.0045, 0.2000, BOTTLE_RIM))


TIP_L = 0.0710                 # 50-1000 ul pipette tip: length,
TIP_SHOULDER = 0.0526          # height of the collar, which rests in a hole of radius TIP_HOLE_R
TIP_HOLE_R = 0.0040

# (r, z) from the outlet up; the wall has a step where the tip holds 100, 500 and 1000 ul
TIP_OUTER = [(0.00062, 0.0), (0.00108, 0.0054), (0.00156, 0.0106), (0.00200, 0.0157), (0.00234, 0.0198), (0.00250, 0.0200), (0.00287, 0.0244), (0.00312, 0.0278),
             (0.00334, 0.0330), (0.00343, 0.0369), (0.00357, 0.0371), (0.00372, 0.0450), (0.00388, 0.0525), (0.00419, 0.0527), (0.00426, 0.0605), (0.00436, 0.0670),
             (0.00439, 0.0704), (0.00430, TIP_L)]
TIP_INNER = [(0.00035, 0.0), (0.00079, 0.0054), (0.00123, 0.0106), (0.00163, 0.0157), (0.00198, 0.0200), (0.00251, 0.0244), (0.00277, 0.0278), (0.00298, 0.0330),
             (0.00310, 0.0371), (0.00321, 0.0450), (0.00333, 0.0525), (0.00368, 0.0560), (0.00382, 0.0640), (0.00390, TIP_L)]
TIP_MARKS = (100, 500, 1000)       # ul


def profile_radius(profile, z):
    """Radius of a rising (r, z) profile at height z."""
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return profile[-1][0]


def tip_volume(z, inner=TIP_INNER):
    """Inner volume of a tip up to height z, in ul."""
    total = 0.0
    for (r0, z0), (_, z1) in zip(inner, inner[1:]):
        if z <= z0:
            break
        top = min(z, z1)
        r = profile_radius(inner, top)
        total += math.pi / 3 * (top - z0) * (r0 * r0 + r0 * r + r * r)
    return total * 1e9


def tip_level(ul, inner=TIP_INNER):
    """Height of the liquid surface for a filled volume."""
    lo, hi = 0.0, inner[-1][1]
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tip_volume(mid, inner) < ul else (lo, mid)
    return lo


def pipette_tip(seg=48, ribs=12, outer=TIP_OUTER, inner=TIP_INNER, marks=(), rib=0.0080, plastic="milky_pp"):
    """Disposable tip, outlet at the origin, opening up. The default is the 1000 ul tip of #176 and #177: its collar has twelve drop-shaped
    grips and sealing lips inside. Other tips get ribs of length rib on the collar and printed rings at the filling heights of marks."""
    tip = [(plastic, lathe(outer + inner[::-1], seg=seg), True)]
    if outer is TIP_OUTER:
        for z in (0.0645, 0.0658, 0.0671, 0.0684):
            r = profile_radius(inner, z)
            tip.append((plastic, lathe([(r + 0.00005, z - 0.0003), (r - 0.00006, z), (r + 0.00005, z + 0.0003)], seg=seg), False))
        for i in range(ribs):
            tip.append(("clear_pp", drop(outer, 2 * math.pi * i / ribs, 0.0540, 0.0592, 0.00065), False))
        return tip
    for ul in marks:
        z, h, t = tip_level(ul, inner), 0.0002, 0.00006
        a, b = profile_radius(outer, z - h), profile_radius(outer, z + h)
        tip.append(("grey", lathe([(a - t, z - h), (a + t, z - h), (b + t, z + h), (b - t, z + h)], seg=seg), False))
    for i in range(ribs):
        tip.append((plastic, box((outer[-1][0] - 0.0001, 0, outer[-1][1] - 0.0010 - rib / 2), (0.0004, 0.0007, rib), 0.0001, Matrix.Rotation(2 * math.pi * i / ribs, 4, "Z")), True))
    return tip


def drop(profile, phi, z0, z1, half):
    """Drop-shaped mark on a (r, z) profile, round at z0 and pointed at z1."""
    bm = bmesh.new()
    rows = []
    for t in (0.0, 0.06, 0.16, 0.30, 0.50, 0.75, 1.0):
        z = z0 + (z1 - z0) * t
        r, w = profile_radius(profile, z) + 0.00003, half * (math.sqrt(1 - (1 - t / 0.30) ** 2) if t < 0.30 else 1 - ((t - 0.30) / 0.70) ** 1.4)
        rows.append([bm.verts.new(on_cylinder(r, phi + s * w / r, z)) for s in ((-1, 1) if w > 1e-6 else (0,))])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((*a, *b[::-1]))
    return finish(bm)


# ------------------------------------------------------------------------------------------ collision shapes
def ring(r, t, z0, z1, n=12):
    """Wall of a hollow cylinder (outer radius r, thickness t) as n boxes."""
    out = []
    w = 2 * r * math.tan(math.pi / n)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rm = r - t / 2
        out.append(("box", (rm * math.cos(a), rm * math.sin(a), (z0 + z1) / 2), (0, 0, a), (t, w * (rm / r), z1 - z0)))
    return out


def path_shapes(path, r, every=8):
    """Cylinders along a cable path."""
    pts = [Vector(q) for q in path]
    pts = pts[:-1:every] + [pts[-1]]
    out = []
    for a, b in zip(pts, pts[1:]):
        d = b - a
        out.append(("cylinder", tuple((a + b) / 2), (0, math.acos(d.z / d.length), math.atan2(d.y, d.x)), (r, d.length)))
    return out


def cone_ring(r0, z0, r1, z1, t, n=12):
    """Sloped shoulder between two radii as n tilted boxes."""
    out = []
    length = math.hypot(r1 - r0, z1 - z0)
    tilt = math.atan2(r1 - r0, z1 - z0)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rm = (r0 + r1) / 2 - t / 2
        out.append(("box", (rm * math.cos(a), rm * math.sin(a), (z0 + z1) / 2), (0, tilt, a),
                    (t, 2 * rm * math.tan(math.pi / n), length)))
    return out


def cyl(c, r, length, rpy=(0, 0, 0)):
    return ("cylinder", c, rpy, (r, length))


def grid_bars(rows, columns, pitch, half, limit_x, limit_y, z0, z1):
    """Tray with a centred grid of square openings (half width half) as bars between them, out to the limits. The pitch may be (x, y)."""
    out = []
    px, py = pitch if isinstance(pitch, tuple) else (pitch, pitch)
    for n, limit, axis, p in ((rows, limit_y, 1, py), (columns, limit_x, 0, px)):
        first = -(n - 1) / 2 * p
        edges = [(-limit, first - half)] + [(first + k * p + half, first + (k + 1) * p - half) for k in range(n - 1)] + [(-first + half, limit)]
        for a, b in edges:
            c, size = [0, 0, (z0 + z1) / 2], [2 * limit_x, 2 * limit_y, z1 - z0]
            c[axis], size[axis] = (a + b) / 2, b - a
            out.append(("box", tuple(c), (0, 0, 0), tuple(size)))
    return out

# ------------------------------------------------------------------------------------------ mass
def pipette_tip_collisions():
    """Below the shoulder the shapes are slimmer than the tip, so that a tray can carry the collar on a ledge
    of about 1 mm; with less, soft contacts let the tip slip through its hole."""
    return ([cyl((0, 0, 0.0100), 0.0012, 0.0200)] + ring(0.0026, 0.0008, 0.0200, 0.0370, 8) + ring(0.0030, 0.0006, 0.0370, TIP_SHOULDER - 0.0004, 8)
            + ring(0.0043, 0.0005, TIP_SHOULDER, TIP_L, 8))


def inertia(plist):
    """Mass, centre of mass and inertia about it, integrated over the closed parts."""
    mass, first, second = 0.0, Vector((0, 0, 0)), [[0.0] * 3 for _ in range(3)]
    for mat, bm, has_mass in plist:
        if not has_mass:
            continue
        rho = DENSITY[mat]
        v, f1, f2 = 0.0, Vector((0, 0, 0)), [[0.0] * 3 for _ in range(3)]
        for a, b, c in ((l.vert.co for l in tri) for tri in bm.calc_loop_triangles()):
            d = a.dot(b.cross(c))
            s = a + b + c
            v += d / 6
            f1 += d / 24 * s
            for i in range(3):
                for j in range(3):
                    f2[i][j] += d / 120 * (a[i] * a[j] + b[i] * b[j] + c[i] * c[j] + s[i] * s[j])
        sign = 1 if v > 0 else -1
        mass += sign * rho * v
        first += sign * rho * f1
        for i in range(3):
            for j in range(3):
                second[i][j] += sign * rho * f2[i][j]
    com = first / mass
    for i in range(3):
        for j in range(3):
            second[i][j] -= mass * com[i] * com[j]
    tr = sum(second[i][i] for i in range(3))
    return mass, com, [[(tr if i == j else 0) - second[i][j] for j in range(3)] for i in range(3)]


# ------------------------------------------------------------------------------------------ urdf
def num(v):
    return f"{0.0 if abs(v) < 1e-12 else v:.6g}"


def vec(v):
    return " ".join(num(x) for x in v)

def link_xml(name, mass, shapes):
    m, com, inr = mass
    out = [f'  <link name="{name}">',
           f'    <inertial><origin xyz="{vec(com)}" rpy="0 0 0"/><mass value="{num(m)}"/><inertia ixx="{num(inr[0][0])}" '
           f'ixy="{num(inr[0][1])}" ixz="{num(inr[0][2])}" iyy="{num(inr[1][1])}" iyz="{num(inr[1][2])}" izz="{num(inr[2][2])}"/></inertial>',
           f'    <visual><origin xyz="0 0 0" rpy="0 0 0"/><geometry><mesh filename="assets/{name}.glb"/></geometry></visual>']
    for kind, c, rpy, dims in shapes:
        geo = f'<box size="{vec(dims)}"/>' if kind == "box" else f'<cylinder radius="{num(dims[0])}" length="{num(dims[1])}"/>'
        out.append(f'    <collision><origin xyz="{vec(c)}" rpy="{vec(rpy)}"/><geometry>{geo}</geometry></collision>')
    return out + ["  </link>"]


def piece_urdf(model):
    name = f"{model.slug}_piece"
    lines = link_xml(name, inertia(model.pieces.parts), model.pieces.collisions)
    return "\n".join(['<?xml version="1.0"?>', f'<robot name="{name}">', *lines, "</robot>"]) + "\n"


def contents(model):
    """contents.json as text, one pose per line."""
    p, mass = model.pieces, inertia(model.pieces.parts)[0]
    head = dict(piece_urdf="piece.urdf", frame=f"{model.slug}_{next(iter(model.parts))}", piece=p.label, count=len(p.poses),
                mass_each=round(mass, 6), mass_total=round(mass * len(p.poses), 5), poses_format="x y z qx qy qz qw in the root link frame")
    lines = json.dumps(head, indent=1)[:-2] + ',\n "names": ' + json.dumps(p.names) + ',\n "poses": [\n'
    return lines + ",\n".join("  " + json.dumps([round(v, 6) for v in q]) for q in p.poses) + "\n ]\n}\n"


def cables(model):
    """cables.json as text. Lengths and diameters are metres, masses kilograms per metre and bending stiffnesses N m^2."""
    return json.dumps(dict(units="m, kg/m, N/m, N m^2", cables=model.cables), indent=1, ensure_ascii=False) + "\n"


def weighed(mass, kilograms):
    """Mass, centre and inertia of a link, scaled to a known mass."""
    m, com, inr = mass
    return kilograms, com, [[v * kilograms / m for v in row] for row in inr]


def urdf(model, masses):
    out = ['<?xml version="1.0"?>', f'<robot name="{model.slug}">']
    for link, mass in masses.items():
        out += link_xml(f"{model.slug}_{link}", mass, model.collisions[link])
    for link, (parent, kind, xyz, axis, lo, hi, _) in model.joints.items():
        if kind in ("floating", "fixed"):
            out.append(f'  <joint name="{model.slug}_{link}_{"joint" if kind == "floating" else "fixed"}" type="{kind}"><parent link="{model.slug}_{parent}"/><child link="{model.slug}_{link}"/>'
                       f'<origin xyz="{vec(xyz)}" rpy="0 0 0"/></joint>')
            continue
        bounds = "" if kind == "continuous" else f'lower="{num(lo)}" upper="{num(hi)}" '
        out += [f'  <joint name="{model.slug}_{link}_joint" type="{kind}">',
                f'    <parent link="{model.slug}_{parent}"/><child link="{model.slug}_{link}"/>',
                f'    <origin xyz="{vec(xyz)}" rpy="0 0 0"/><axis xyz="{vec(axis)}"/>',
                f'    <limit {bounds}effort="20" velocity="1"/>']
        if link in model.mimic:
            lead, factor = model.mimic[link]
            out.append(f'    <mimic joint="{model.slug}_{lead}_joint" multiplier="{num(factor)}" offset="0"/>')
        out.append("  </joint>")
    for name, parent, xyz, rpy, _ in model.frames:
        # a negligible inertial keeps loaders from assigning a default 1 kg to frame links
        out.append(f'  <link name="{model.slug}_{name}"><inertial><origin xyz="0 0 0" rpy="0 0 0"/><mass value="1e-06"/>'
                   '<inertia ixx="1e-12" ixy="0" ixz="0" iyy="1e-12" iyz="0" izz="1e-12"/></inertial></link>')
        out.append(f'  <joint name="{model.slug}_{name}_fixed" type="fixed"><parent link="{model.slug}_{parent}"/><child link="{model.slug}_{name}"/>'
                   f'<origin xyz="{vec(xyz)}" rpy="{vec(rpy)}"/></joint>')
    return "\n".join(out + ["</robot>"]) + "\n"

# ------------------------------------------------------------------------------------------ scene
def link_mesh(name, plist):
    mats = []
    joined = bmesh.new()
    for mat, bm, _ in plist:
        if mat not in mats:
            mats.append(mat)
        for f in bm.faces:
            f.material_index = mats.index(mat)
            f.smooth = True
        tmp = bpy.data.meshes.new("tmp")
        bm.to_mesh(tmp)
        joined.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name)
    joined.to_mesh(me)
    joined.free()
    for m in mats:
        me.materials.append(material(m))
    me.set_sharp_from_angle(angle=math.radians(32))
    return me


def set_pose(model, objs, values):
    for link, (_, kind, xyz, axis, *_rest) in model.joints.items():
        if kind == "fixed":
            continue
        lead, factor = model.mimic.get(link, (link, 1.0))
        if kind == "floating":
            objs[link].location = Vector(xyz) + Vector(values.get(link, (0, 0, 0)))
            continue
        ob, q = objs[link], factor * values.get(lead, 0.0)
        if kind == "prismatic":
            ob.location = Vector(xyz) + Vector(axis) * q
        elif max(map(abs, axis)) == 1:
            ob.rotation_euler = Vector(axis) * q
        else:
            ob.rotation_euler = Matrix.Rotation(q, 3, Vector(axis)).to_euler()
    bpy.context.view_layer.update()


def inspection(model):
    pose = {link: j[6] for link, j in model.joints.items() if j[1] != "fixed"}
    return pose | {link: round(factor * pose[lead], 6) for link, (lead, factor) in model.mimic.items()}


def build_scene(model):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    masses = {link: inertia(p) for link, p in model.parts.items()}
    masses |= {link: weighed(masses[link], kilograms) for link, kilograms in model.weights.items()}
    objs = {}
    for link, plist in model.parts.items():
        ob = bpy.data.objects.new(f"{model.slug}_{link}", link_mesh(f"{model.slug}_{link}", plist))
        scene.collection.objects.link(ob)
        objs[link] = ob
    for link, j in model.joints.items():
        objs[link].parent = objs[j[0]]
        objs[link].location = j[2]
    for name, parent, xyz, rpy, purpose in model.frames:
        e = bpy.data.objects.new(f"{model.slug}_{name}", None)
        e.empty_display_type, e.empty_display_size = "ARROWS", 0.015
        e.parent, e.location, e.rotation_euler = objs[parent], xyz, rpy
        e["purpose"] = purpose
        scene.collection.objects.link(e)
    bpy.context.view_layer.update()
    if model.pieces:
        me = link_mesh(f"{model.slug}_piece", model.pieces.parts)
        col = bpy.data.collections.new(f"{model.slug}_contents")
        scene.collection.children.link(col)
        for name, q in zip(model.pieces.names, model.pieces.poses):
            ob = bpy.data.objects.new(f"{model.slug}_piece_{name}", me)
            ob.rotation_mode = "QUATERNION"
            ob.location, ob.rotation_quaternion = q[:3], (q[6], *q[3:6])
            col.objects.link(ob)
            if model.pieces.carrier:
                ob.parent = objs[model.pieces.carrier]
                ob.matrix_parent_inverse = ob.parent.matrix_world.inverted()
    scene.frame_start, scene.frame_end = 1, 120
    for frame, pose in ((1, {}), (60, inspection(model)), (120, {})):
        set_pose(model, objs, pose)
        for ob in model.show(objs, bool(pose)) if model.show else ():
            ob.keyframe_insert("hide_render", frame=2 if pose else frame)
            ob.keyframe_insert("hide_viewport", frame=2 if pose else frame)
        for link in model.joints:
            objs[link].keyframe_insert("location", frame=frame)
            objs[link].keyframe_insert("rotation_euler", frame=frame)
    scene.frame_set(1)
    return objs, masses


def export_glbs(objs, folder):
    (folder / "assets").mkdir(parents=True, exist_ok=True)
    glass_for_export(True)
    tris = {}
    meshes = {link: ob.data for link, ob in objs.items()}
    meshes.update({"piece": me for me in bpy.data.meshes if me.name.endswith("_piece")})
    for link, me in meshes.items():
        tmp = bpy.data.objects.new("export", me)
        bpy.context.scene.collection.objects.link(tmp)
        bpy.ops.object.select_all(action="DESELECT")
        tmp.select_set(True)
        bpy.context.view_layer.objects.active = tmp
        bpy.ops.export_scene.gltf(filepath=str(folder / "assets" / f"{me.name}.glb"), export_format="GLB", use_selection=True,
                                  export_yup=False, export_apply=True, export_animations=False, export_extras=False)
        tris[link] = sum(len(p.vertices) - 2 for p in me.polygons)
        bpy.data.objects.remove(tmp)
    glass_for_export(False)
    return tris


# ------------------------------------------------------------------------------------------ checks
def bvh(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def loose_objects(model):
    return list(bpy.data.collections[f"{model.slug}_contents"].objects) if model.pieces else []


def triangles(ob, faces):
    """World triangles of some faces of a part."""
    out = {i: [] for i in faces}
    ob.data.calc_loop_triangles()
    for t in ob.data.loop_triangles:
        if t.polygon_index in out:
            out[t.polygon_index].append([tuple(ob.matrix_world @ ob.data.vertices[v].co) for v in t.vertices])
    return out


def pierces(a, b, tri):
    """True if the edge from a to b passes through a triangle (double precision)."""
    minus = lambda p, q: (p[0] - q[0], p[1] - q[1], p[2] - q[2])
    cross = lambda p, q: (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    dot = lambda p, q: p[0] * q[0] + p[1] * q[1] + p[2] * q[2]
    d, u, v, w = minus(b, a), minus(tri[1], tri[0]), minus(tri[2], tri[0]), minus(a, tri[0])
    h = cross(d, v)
    det = dot(u, h)
    if abs(det) < 1e-22:
        return False
    n = cross(w, u)
    s, t, at = dot(w, h) / det, dot(d, n) / det, dot(v, n) / det
    return s >= 0 and t >= 0 and s + t <= 1 and 0 <= at <= 1


def meet(a, b, tree_a, tree_b):
    """True if two parts cross. The overlap test alone also reports parallel faces that only run close to each other."""
    pairs = tree_a.overlap(tree_b)
    if not pairs:
        return False
    near_a, near_b = (triangles(ob, {p[k] for p in pairs}) for k, ob in enumerate((a, b)))
    edges = lambda t: ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))
    return any(any(pierces(*e, t) for e in edges(s)) or any(pierces(*e, s) for e in edges(t)) for i, j in pairs for s in near_a[i] for t in near_b[j])


def check_clearance(model, objs):
    """No two links may intersect anywhere along the joint ranges, except at designed contacts."""
    loose = [(ob, bvh(ob)) for ob in loose_objects(model)]
    problems = {(a.name, b.name, "{}") for i, (a, s) in enumerate(loose) for b, t in loose[i + 1:] if meet(a, b, s, t)}
    for pose in model.sweeps:
        set_pose(model, objs, pose)
        if loose and model.pieces.carrier:
            loose = [(ob, bvh(ob)) for ob in loose_objects(model)]
        trees = {link: bvh(ob) for link, ob in objs.items()}
        problems |= {(ob.name, link, "piece") for link, tree in trees.items() for ob, t in loose if meet(ob, objs[link], t, tree)}
        names = list(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if frozenset((a, b)) not in model.contacts and meet(objs[a], objs[b], trees[a], trees[b]):
                    problems.add((a, b, json.dumps({k: [round(q, 3) for q in v] if isinstance(v, tuple) else round(v, 3) for k, v in pose.items()})))
    set_pose(model, objs, {})
    return len(model.sweeps), sorted(problems)


def world_points(obs):
    return [ob.matrix_world @ v.co for ob in obs for v in ob.data.vertices]


# ------------------------------------------------------------------------------------------ render
def track_to(ob, target):
    ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()


def studio(points):
    """Same studio as the other catalogue renders: three soft boxes, ivory ground, orthographic camera."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except TypeError:
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
    scene.cycles.samples = 256
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 64
    scene.cycles.transmission_bounces = 64
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.75                # ground renders close to the catalogue backdrop #e4e3e0
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.3
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, span = (lo + hi) / 2, max(hi - lo)
    bpy.ops.mesh.primitive_plane_add(size=200 * span, location=(center.x, center.y, min(0.0, lo.z) - 0.0002))
    ground = bpy.context.object
    gm = bpy.data.materials.new("Warm ivory background")
    gm.use_nodes = True
    sh = gm.node_tree.nodes.get("Principled BSDF")
    sh.inputs["Base Color"].default_value = (0.86, 0.85, 0.82, 1)
    sh.inputs["Roughness"].default_value = 0.8
    ground.data.materials.append(gm)
    for off, energy, size in (((-2.8, -3.7, 5), 400, 4), ((3, -0.5, 2.8), 160, 3), ((0, 3, 4), 200, 3)):
        data = bpy.data.lights.new("Softbox", "AREA")
        light = bpy.data.objects.new("Softbox", data)
        scene.collection.objects.link(light)
        light.location = center + Vector(off) * span
        data.energy, data.shape, data.size = 0.55 * energy * span * span, "DISK", size * span
        track_to(light, center)
    data = bpy.data.cameras.new("Catalogue camera")
    cam = bpy.data.objects.new("Catalogue camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    data.type = "ORTHO"
    direction = Vector((1.25, -2.1, 1.25)).normalized()
    cam.location = center + direction
    track_to(cam, center)
    rot = cam.rotation_euler.to_matrix()
    right, up = rot.col[0], rot.col[1]
    hz, vt = [p.dot(right) for p in points], [p.dot(up) for p in points]
    cam.location = (center + right * ((min(hz) + max(hz)) / 2 - center.dot(right))
                    + up * ((min(vt) + max(vt)) / 2 - center.dot(up)) + direction * span * 5)
    data.ortho_scale = max(max(hz) - min(hz), (max(vt) - min(vt)) * WIDTH / HEIGHT) * 1.14
    data.clip_start, data.clip_end = span * 0.001, span * 300

def inverted_parts(objs):
    """Closed parts whose faces point inward. Viewers that hide back faces would show them hollow."""
    out = []
    for ob in objs.values():
        bm, seen = bmesh.new(), set()
        bm.from_mesh(ob.data)
        for start in bm.faces:
            if start in seen:
                continue
            part = [start]
            seen.add(start)
            for f in part:
                near = [g for e in f.edges for g in e.link_faces if g not in seen]
                seen.update(near)
                part += dict.fromkeys(near)
            if all(len(e.link_faces) == 2 for f in part for e in f.edges):
                corners = ([loop.vert.co for loop in f.loops] for f in part)
                if sum(q[0].dot(a.cross(b)) for q in corners for a, b in zip(q[1:], q[2:])) < -1e-12:
                    out.append((ob.name, tuple(round(c, 4) for c in start.calc_center_median())))
        bm.free()
    return out


def run(model):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "objects" / "laboratory" / model.slug
    folder.mkdir(parents=True, exist_ok=True)
    objs, masses = build_scene(model)
    poses, problems = check_clearance(model, objs)
    print(f"CLEARANCE {poses} poses, {len(problems)} intersections", *problems, sep="\n  ")
    inverted = inverted_parts(objs)
    print(f"ORIENTATION {len(inverted)} inverted parts", *inverted, sep="\n  ")
    rest = world_points(objs.values())
    size = [round(max(p[i] for p in rest) - min(p[i] for p in rest), 4) for i in range(3)]
    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "model.blend"), compress=True)
    (folder / "model.blend1").unlink(missing_ok=True)
    tris = export_glbs(objs, folder)
    (folder / "model.urdf").write_text(urdf(model, masses), encoding="utf-8")
    if model.pieces:
        (folder / "piece.urdf").write_text(piece_urdf(model), encoding="utf-8")
        (folder / "contents.json").write_text(contents(model), encoding="utf-8")
    if model.cables:
        (folder / "cables.json").write_text(cables(model), encoding="utf-8")
    joints = [dict(name=f"{model.slug}_{k}_joint", type=j[1], lower=j[4], upper=j[5], inspect=None if j[1] == "floating" else inspection(model)[k]) for k, j in model.joints.items() if j[1] != "fixed"]
    frames = [dict(name=f"{model.slug}_{n}", link=f"{model.slug}_{p}", purpose=u) for n, p, _, _, u in model.frames]
    print("ENTRY " + json.dumps(dict(size=size, joints=joints, frames=frames, triangles=tris,
                                     mass={k: round(m[0], 4) for k, m in masses.items()})))
    if "--no-render" in args:
        return
    for ob in bpy.context.scene.objects:
        ob.animation_data_clear()
    set_pose(model, objs, inspection(model))
    moved = loose_objects(model) if model.pieces and model.pieces.carrier else []
    studio(rest + world_points([*objs.values(), *moved]))
    (folder / "renders").mkdir(exist_ok=True)
    for name, pose in (("rest", {}), ("open", inspection(model))) if model.joints else (("rest", {}),):
        set_pose(model, objs, pose)
        if model.show:
            model.show(objs, name == "open")
        bpy.context.scene.render.filepath = str(folder / "renders" / f"{name}.webp")
        bpy.ops.render.render(write_still=True)
