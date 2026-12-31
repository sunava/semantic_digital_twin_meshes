"""Rebuild both faces of the shelving divider from the published URDF."""
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cabinet as c
import oak
import panels


def nickel():
    return c.metal('Satin hinge', (.421, .375, .303), .265, .89)


def hinge(label, parts, pivot=None):
    """Model the two mating halves on their own links at the exact URDF pivot.

    u points into the door width and v towards the back of the cupboard.
    The two fixed knuckles flank a moving sleeve around a stationary pin.
    """
    (x, y, _), _ = parts['leaf']
    side, back = (1 if x > 0 else -1), (1 if y > 0 else -1)
    origin = Vector(pivot or (0, 0, 0))
    axis = (0, 0, 1)
    steel = nickel()
    for z in (-100, 100):
        def p(u, v, h=0):
            return origin + Vector((u*side, v*back, z+h))

        if pivot is not None:
            c.turned(label+' pintle', p(0, 0), axis, [(-9.3, .92), (9.3, .92)], steel)
            for s in (-1, 1):
                c.turned(label+' knuckle', p(0, 0, s*12.3), axis,
                         [(-3, 2.37), (-2.74, 2.7), (2.74, 2.7), (3, 2.37)], steel)
                c.panel('Hinge lug', p(-3.55, .8, s*12.3), (2.42, 4.5, 5), steel, .42)
            c.panel('Mounting bracket', p(-3.15, 12.2), (3.2, 18.4, 30), steel, .66)
            # Bridge the rounded post corner at the two ends of the run.
            c.panel('Backing plate', p(0, 22.1), (10.4, 1.4, 34), steel, .52)
        else:
            c.turned('Pivot sleeve', p(0, 0), axis,
                     [(-9, 1.12), (-9, 2.42), (-8.75, 2.65),
                      (8.75, 2.65), (9, 2.42), (9, 1.12)], steel, hollow=True)
            c.panel('Hinge return', p(-.45, 10.77), (1., 16.8, 15.6), steel, .44)
            c.panel('Hinge plate', p(16.8, 18.72), (35.4, 1.44, 44), steel, .65)
            c.panel('Hinge rib', p(7.7, 19.96), (16.7, 1.05, 14), steel, .51)
            for s in (-1, 1):
                c.screw(p(23, 19.44, s*15.3), (0, back, 0), 3.65)
            c.turned('Cam flange', p(24, 19.44), (0, back, 0),
                     [(0, 7.6), (.37, 7.6), (.73, 7), (.79, 5)], steel)
            c.screw(p(24, 20.23), (0, back, 0), 3.23)


def relieve(leaf):
    # A 45-degree clearance cut lets the panel turn around the real pin.
    bm = bmesh.new()
    bm.from_mesh(leaf.data)
    edge = min((e for e in bm.edges if e.is_contiguous and
                abs(e.verts[0].co.z-e.verts[1].co.z) > .3),
               key=lambda e: (e.verts[0].co+leaf.location).xy.length)
    bmesh.ops.bevel(bm, geom=[edge], offset=.00465, segments=1, affect='EDGES')
    bm.to_mesh(leaf.data)
    bm.free()
    leaf.data.update()


def twill():
    name = 'Blue bench twill'
    if name not in bpy.data.materials:
        rng = np.random.default_rng(19)
        y, x = np.indices((768, 768))
        # Offset alternate yarns by one row in three. A yarn is 0.96 mm.
        warp = 2*np.pi*x/4 + .25*np.sin(y*np.pi/24)
        weft = 2*np.pi*y/4 + .25*np.cos(x*np.pi/24)
        over = np.tanh(3*np.sin((warp-weft)/3))
        yarn = ((1+over)*np.cos(warp) + (1-over)*np.cos(weft))*.5
        nap = rng.normal(size=x.shape)
        fleck = .068*yarn + .119*nap + .045*over
        # The two unlit reference patches have blue/red ratios of 1.33
        # and 1.39 in sRGB and roughly 8% luminance variation.
        rgb = np.array([.175, .222, .306]) * (1 + fleck[..., None])
        oak.mapped_finish(name, rgb, .043*yarn+.017*nap, .79-.033*yarn+.025*nap,
                          (.18432, .18432))
    return bpy.data.materials[name]


def cushion(name, box, back):
    center, size = box
    # Sew in local XY, then stand the back pad up. Trim 3 mm from the
    # rear of the seat where the original collision boxes overlap.
    if back:
        size = (size[0], size[2], size[1])
    else:
        center = (center[0], center[1]+1.5, center[2])
        size = (size[0], size[1]-3, size[2])
    half = np.array(size)*.0005
    skin, quads, uv = panels.shell(half, .007, (.011, .009, .02))
    thread, seams = panels.stitches(half, .007)
    points = np.vstack((skin, thread))
    x, y, z = points.T
    # Light compression along the join between cushions, soft recovery at
    # the rim. Keep every marked seat contact inside the 3 mm tolerance.
    dx = half[0]-np.abs(x)
    wear = np.exp(-((x+.017)**2+y*y)/.029)
    z -= ((z/half[2]+1)/2)**3 * (.00091*wear + .0013*np.exp(-dx/.019)
                                   + .00019*(1+np.cos(41*x+12*y)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points.tolist(), [], np.vstack((quads, seams+len(skin))).tolist())
    mesh.materials.append(twill())
    mesh.materials.append(c.metal('Indigo thread', (.033, .045, .078), .76, 0.))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), dtype=bool))
    mesh.polygons.foreach_set('material_index', np.repeat([0, 1], [len(quads), len(seams)]).astype('i'))
    coords = np.zeros((len(mesh.loops), 2), dtype='f')
    uv += .001*np.array(center[:2])
    uv += .002*np.sin(23*uv[:, ::-1]+9*uv)
    coords[:len(uv)] = uv/.18432
    mesh.uv_layers.new().data.foreach_set('uv', coords.ravel())
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)*.001
    if back:
        obj.rotation_euler.x = -np.pi/2
    bpy.context.collection.objects.link(obj)


def frame():
    return c.metal('Black enamel', (.011, .011, .012), .246, .54)


def foot(x, y):
    c.turned('Glide', (x, y, 0), (0, 0, 1),
             [(0, 6), (.3, 6.8), (1.3, 6.8), (1.6, 6), (1.6, 4), (3, 4)], nickel())


def fixed_case(parts):
    # Fit the 18 mm panels *between* decks and posts. Collision solids
    # overlap at the joints. The empty intervals in the uprights are real
    # openings and remain unobstructed all the way through the frame.
    xs = [parts[f'post_{i}_0'][0][0] for i in range(6)]
    decks = [parts[f'deck_{i}'][0][2] for i in range(5)]
    top = parts['upper_cabinet_cap'][0][2]
    decks.append(top)
    for i, x in enumerate(xs):
        for y in (-358, -4.1):
            foot(x, y)
            c.panel('Upright', (x, y, (3+top-9)/2), (14, 14, top-12), frame(), 5.)
        if i < 3:
            c.panel('Top cross rail', (x, -181, top), (14, 339.9, 18), frame(), 5.)
        for z in decks:
            c.turned('Connector', (x, -365, z), (0, -1, 0),
                     [(0, 6.9), (.75, 6.9), (1.16, 6.43), (1.2, 5.8)],
                     c.metal('Gunmetal', (.061, .06, .058), .36))
    for z in decks:
        # The upper cabinet alone has a full deck at both levels.
        start = 3 if z >= decks[4] else 0
        for i in range(start, 5):
            a = -1525 if i == 0 else xs[i]
            b = 1525 if i == 4 else xs[i+1]
            c.panel('Deck', ((a+b)/2, -181.05, z), (b-a, 339.9, 18), radius=.73)
        for y in (-358, -4.1):
            if z == top:
                c.panel('Header', (0, y, z), (3050, 14, 18), frame(), 5.)
            else:
                for a, b in zip(xs, xs[1:]):
                    c.panel('Rail', ((a+b)/2, y, z), (b-a-14, 14, 18), frame(), 5.)
    for name, ((x, y, z), (w, d, h)) in parts.items():
        if name.startswith('deck_4_insert_'):
            c.panel('Inset deck', (x, -181.05, z), (w, 339.9, h), radius=.73)
        elif name.startswith('opening_cross_rail_'):
            c.panel('Opening cross rail', (x, -181.05, z), (w, 339.9, h), frame(), 5.)
        elif name.startswith(('upright_', 'upper_side_')):
            for a, b in zip(decks, decks[1:]):
                if z-h/2 <= (a+b)/2 <= z+h/2:
                    c.panel('Side', (x, -181.05, (a+b)/2), (w, 339.9, b-a-18))
        elif name.startswith(('back_', 'planter_')):
            bay = int(name.split('_')[1])
            a, b = xs[bay], xs[bay+1]
            # Central oak veneer on the bench face, graphite on
            # the reverse. All back panels recess slightly behind the frame.
            grain = 2 if name == 'planter_1_1' else None
            c.panel(name, ((a+b)/2, -357.75 if y < -100 else -4.35, z),
                    (b-a-14, 13.5, h), grain=grain)


def bench(parts):
    for i in range(3):
        (x, _, _), (w, _, _) = parts[f'bench_base_{i}']
        c.panel('Plinth', (x, 207, 192.5), (w, 408, 379), frame(), 1.6)
        c.panel('Inset front', (x, 418, 192), (w-9, 14, 350), radius=1.65)
        for z in (10, 375):
            c.panel('Bench rail', (x, 418, z), (w, 14, 14), frame(), 5)
        for sign in (-1, 1):
            edge = x+sign*(w/2-9)
            foot(edge, 418)
            c.panel('Corner', (x+sign*(w/2-2.25), 418, 192.5), (4.5, 14, 351),
                    frame(), 1.95)
        for pad in ('pad', 'back'):
            name = f'bench_{pad}_{i}'
            cushion(name, parts[name], pad == 'back')

    # The placement patch spans all four corners of the cabinet top.
    # Round only the top rim and allow for float32 round-trip error.
    center, (w, d, h) = parts['bench_board_2']
    cap = c.panel('Cabinet top', center, (w+.0005, d+.0005, h), radius=0)
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    top = max(bm.faces, key=lambda face: face.normal.z)
    bmesh.ops.bevel(bm, geom=list(top.edges), offset=.00093, segments=5, affect='EDGES')
    bm.to_mesh(cap.data)
    bm.free()
    cap.data.update()

    xs = [parts[f'bench_side_{i}'][0][0] for i in range(3)]
    for x in xs:
        foot(x, 358)
        c.panel('Bench post', (x, 358, 372.5), (14, 14, 739), frame(), 5.)
        for low, high in ((21, 377), (395, 742)):
            c.panel('Bench wall', (x, 177, (low+high)/2), (18, 348, high-low))
    for i in range(2):
        (_, _, z), (w, _, h) = parts[f'bench_board_{i}']
        c.panel('Bench deck', (1100, 177, z), (w, 348, h))
        for a, b in zip(xs, xs[1:]):
            c.panel('Bench edge', ((a+b)/2, 358, z), (b-a-14, 14, h), frame(), 5.)
        # Fit the shelf to the clear width so the veneer ends at the sides.
        (_, y, z), (_, d, h) = parts[f'bench_shelf_{i}']
        a, b = xs[i:i+2]
        c.panel('Oak insert', ((a+b)/2, y, z), (b-a-18, d, h), grain=0,
                offset=(.067*i, .14*i))
        for inner, sign in ((a+9, 1), (b-9, -1)):
            for depth in (47, 321):
                c.turned('Shelf pin', (inner, depth, z-h/2-3), (sign, 0, 0),
                         [(0, 3), (1.45, 3), (1.83, 2.64)], nickel())


def author(link, robot):
    label = link.get('name').removeprefix('shelving_divider_')
    parts = c.boxes(link)
    if 'leaf' not in parts:
        fixed_case(parts)
        bench(parts)
        for joint in robot.iter('joint'):
            name = joint.find('child').get('link')
            center = tuple(float(v)*1000 for v in joint.find('origin').get('xyz').split())
            hinge(name, c.boxes(robot.find(f"link[@name='{name}']")), center)
        return
    oak = label in ('window', 'aisle_oak', 'middle_left', 'middle_right', 'bench_left', 'bench_right')
    offset = (.023*len(label), .234 if label.endswith('left') else -.213)
    leaf = c.panel('Leaf', *parts['leaf'], grain=2 if oak else None, offset=offset)
    relieve(leaf)
    hinge(label, parts)
    c.pull(parts)


if __name__ == '__main__':
    c.build('shelving_divider', author)
