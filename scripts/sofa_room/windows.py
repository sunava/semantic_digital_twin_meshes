"""Shared fixed window pair. Profiles and hardware in mm, interior towards −Y."""
from math import pi

import bmesh
import bpy
import numpy as np

from cabinet import turned
from oak import field, mapped_finish
from room_fixtures import HEIGHT, WALL_THICKNESS, WINDOW_WIDTH, box, collision, cylinder, finish, unwrap


def powder_coat():
    # Keep the orange peel small enough to leave the long extrusion
    # highlights intact. The tile repeats every 32 mm.
    grain = np.tanh(np.random.default_rng(42).standard_normal((256, 256)))
    colour = np.array([.907, .897, .873])+.012*grain[..., None]
    mapped_finish('Enamel', colour, .0045*grain, .34+.03*grain, (.032, .032))


def sill(link):
    collision(link, 'sill', (0, .005, .075), (WINDOW_WIDTH, .19, .15))
    finish('Skirt', '312f30')
    box('Plinth', 'Skirt', (0, .015, .055), (WINDOW_WIDTH, .17, .11))
    # A full 2 m slab with 2–5 mm grains. The reference patches give
    # a roughly 14% sRGB deviation, with isolated darker streaks.
    rng = np.random.default_rng(22)
    y, x = np.indices((384, 3072))
    x, y = x/3072, y/384
    crystals = np.tanh(field(rng, x, y, 838, 116) + .55*rng.standard_normal(x.shape))
    warp = x + .008*field(rng, x, y, 29, 6) + .002*field(rng, x, y, 106, 19)
    veins = np.exp(-48*field(rng, warp+.05*y, y, 9, 1)**2)
    tone = .165*crystals + .025*field(rng, x, y, 86, 15) - .21*veins
    mapped_finish('Granite', np.array([.752, .743, .715])+tone[..., None],
                  .023*crystals, .36-.052*crystals, (WINDOW_WIDTH, .25))
    slab = box('Sill', 'Granite', (0, .005, .13), (WINDOW_WIDTH, .19, .04), .002)
    # Unfold the front edge into the top, continuing each vein over the lip.
    uv = slab.data.uv_layers.new().data
    for face in slab.data.polygons:
        for i in face.loop_indices:
            u, v, z = slab.data.vertices[slab.data.loops[i].vertex_index].co
            if abs(face.normal.x) > .5:
                u += (z-.02)*face.normal.x
            if abs(face.normal.y) > .5:
                v += (.02-z)*face.normal.y
            uv[i].uv = (.5+u/WINDOW_WIDTH, .2+(v+.095)/.25)


def part(name, material, center, size, radius=.7):
    obj = box(name, material, tuple(v/1000 for v in center), tuple(v/1000 for v in size),
              radius/1000)
    if material == 'Enamel':
        unwrap(obj.data)
    return obj


def casting(name, material, vertices, faces, radius=.5):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.array(vertices)/1000, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(bpy.data.materials[material])
    if material == 'Enamel':
        unwrap(mesh)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if radius:
        if hasattr(mesh, 'use_auto_smooth'):
            mesh.use_auto_smooth = True
        bevel = obj.modifiers.new('Edge radius', 'BEVEL')
        bevel.width, bevel.segments, bevel.harden_normals = radius/1000, 3, True
        obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
    return obj


def mitre(name, material, x, z, height, profile, radius):
    # The four extrusions meet on the angle bisectors. Points in a
    # profile are (inset from the sash perimeter, depth from the wall).
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    n = len(profile)
    caps = [tuple(range(n)), tuple(range(n, 2*n))]
    sides = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    for i in range(4):
        vertices = [(x+sx*(468-inset), y, z+sz*(height/2-inset))
                    for sx, sz in (corners[i-1], corners[i]) for inset, y in profile]
        casting(name, material, vertices, caps+sides, radius)


def pin(name, material, center, radius, length, *, axis='Z'):
    cylinder(name, material, center, radius, length, axis, 40, min(.4, length*.2))


def sash(x, z, height):
    mitre('Perimeter seal', 'EPDM', x, z, height,
          [(-2, 15), (0, 15), (0, 91), (-2, 91)], .3)
    mitre('Sash', 'Enamel', x, z, height,
          [(0, -5), (53, -5), (58, -1), (58, 46), (70, 46), (70, 65),
           (58, 91), (0, 91)], .9)
    mitre('Glazing bead', 'Enamel', x, z, height,
          [(58, 0), (68, 0), (70, 23), (70, 46), (58, 46)], .55)
    mitre('Glass seal', 'EPDM', x, z, height,
          [(70, 23), (76, 30), (76, 58), (70, 65)], .7)
    part('Pane', 'Glazing', (x, 43, z), (784, 6, height-152), .4)
    for end in (-1, 1):
        cx = x+np.sign(x)*466
        cz = z+end*(height/2-58)
        part('Hinge leaf', 'Satin nickel', (cx-np.sign(x)*2, -6, cz), (8, 2, 94))
        pin('Pivot', 'EPDM', (cx, -13, cz), 5, 82)
        for offset, length in ((-36, 24), (0, 45), (36, 24)):
            pin('Hinge', 'Satin nickel', (cx, -13, cz+offset), 7, length)


def plate(name, material, x, z, front, back, radius, length):
    profile = [(x+radius*np.cos(t), z+side*length/2+radius*np.sin(t))
               for side in (-1, 1) for t in np.linspace(0, side*pi, 19)[::side]]
    n = len(profile)
    caps = [tuple(range(n)), tuple(range(n, 2*n))]
    sides = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    casting(name, material, [(u, y, v) for y in (front, back) for u, v in profile],
            caps+sides, .7)


def handle(x):
    plate('Escutcheon', 'Satin nickel', x, 1065, -19, -5, 15, 40)
    plate('Swivel seam', 'EPDM', x, 1065, -21, -19, 13.5, 40)
    side = np.sign(x)
    part('Retainer', 'Lock', (x+side*15.3, -12, 1050), (.6, 12, 20), .25)
    part('Release', 'EPDM', (x+side*15.1, -16, 1079), (.2, 6, 11), .08)
    # Horizontal sections through the rounded lock body narrow into
    # an oval grip. At the bottom the grip turns back towards the sash.
    rings = [
        # height, front, back, half-width, superellipse exponent
        (1099, -44, -23, 1, .4), (1098, -46, -22, 6, .35),
        (1095, -47.5, -21, 10, .32), (1091, -48, -21, 13, .32),
        (1086, -48, -21, 14, .32), (1075, -48, -21, 14, .32),
        (1065, -48, -21, 14, .32), (1060, -49, -21, 14, .34),
        (1057, -52, -21, 14, .37), (1054, -61, -21, 14, .4),
        (1052, -66, -21, 14, .44), (1050, -67, -21, 14, .48),
        (1043, -67, -21, 13, .5), (1039, -67, -22, 12, .53),
        (1036, -67, -25, 11, .56), (1034, -67, -31, 10, .62),
        (1032, -67, -39, 9.5, .76), (1029, -67, -44, 9, .88),
        (1024, -67, -47, 8.6, .96), (1017, -67, -48, 8.5, 1),
        (997, -66.5, -48.5, 8.2, 1), (960, -66, -49, 8, 1),
    ]
    n = 48
    a = np.arange(n)*2*pi/n
    u, v = np.cos(a), np.sin(a)
    vertices = []
    for z, front, back, r, exponent in rings:
        dx = r*np.sign(u)*np.abs(u)**exponent
        dy = (back-front)/2*np.sign(v)*np.abs(v)**exponent
        vertices.extend(zip(x+dx, (back+front)/2+dy, np.full(n, z)))
    for t in np.linspace(0, pi/2, 13)[1:]:
        r = 16-8.5*v
        vertices.extend(zip(x+8*u, -41.5-r*np.cos(t), 960-r*np.sin(t)))
    for t in np.linspace(0, pi/2-.025, 12):
        vertices.extend(zip(x+8*u*np.cos(t), np.full(n, -31+8*np.sin(t)), 944+8.5*v*np.cos(t)))
    last = len(vertices)-n
    faces = [tuple(range(n)), tuple(range(last, last+n))]
    for start in range(0, last, n):
        for i in range(n):
            left, right = start+i, start+(i+1) % n
            faces.append((left, right, right+n, left+n))
    lever = casting('Lever', 'Satin nickel', vertices, faces, 0)
    for face in lever.data.polygons:
        face.use_smooth = True
    pin('Cylinder seal', 'EPDM', (x, -48, 1085), 8, 2, axis='Y')
    pin('Lock cylinder', 'Lock', (x, -53, 1085), 7, 8, axis='Y')
    part('Key slot', 'EPDM', (x, -57.25, 1085), (1.7, .5, 7), .2)
    part('Key ward', 'EPDM', (x+1.4, -57.25, 1086), (1.1, .5, 2.5), .2)


def transom(x):
    sash(x, 2605, 606)
    # Inclined slats behind the glazing, with a cord at each end.
    for row in range(21):
        blade = part('Blind', 'Slats', (x, 71, 2395+21*row), (784, 24, 1), .35)
        blade.rotation_euler.x = -.19
    for side in (-1, 1):
        part('Blind rail', 'Slats', (x, 71, 2605+side*231), (784, 25, 8))
        for depth in (59, 83):
            part('Cord', 'Cord', (x+side*262, depth, 2605), (1.3, 1, 454), .4)
    cx = np.sign(x)*60
    plate('Catch', 'Satin nickel', cx, 2605, -13, -5, 13.5, 50)
    # A rolled edge surrounds the dark socket in each upper catch.
    turned('Socket rim', (cx, -13, 2605), (0, -1, 0),
           [(0, 9.5), (1.3, 9.4), (1.8, 8.7), (1.8, 7.6), (.9, 6.7), (0, 6.7)],
           bpy.data.materials['Satin nickel'], hollow=True)
    pin('Recess', 'EPDM', (cx, -13.1, 2605), 6.7, .2, axis='Y')


def window(link):
    collision(link, 'closed_window', (0, WALL_THICKNESS/2, HEIGHT/2),
              (WINDOW_WIDTH, WALL_THICKNESS, HEIGHT))
    sill(link)
    powder_coat()
    finish('Glazing', 'f7fdff', .025)
    glass = bpy.data.materials['Glazing'].node_tree.nodes.get('Principled BSDF')
    transmission = 'Transmission Weight' if 'Transmission Weight' in glass.inputs else 'Transmission'
    glass.inputs[transmission].default_value = 1
    glass.inputs['IOR'].default_value = 1.5
    finish('Satin nickel', 'c6c4be', .322, .86)
    finish('Lock', 'b7af9f', .23, .94)
    finish('EPDM', '19191c', .59)
    finish('Slats', 'a4acb5', .39, .38)
    finish('Cord', '7e8186', .78)
    for x in (-980, 0, 980):
        part('Mullion', 'Enamel', (x, 48, 1575), (40, 96, 2850), 1.2)
    for sign in (-1, 1):
        x = sign*490
        for z, h in ((175, 50), (2090, 140), (2230, 140), (2955, 90)):
            part('Rail', 'Enamel', (x, 51, z), (940, 90, h), 1.25)
        sash(x, 1110, 1816)
        # The slim horizontal guard is visible through the lower pane.
        pin('Guard', 'Satin nickel', (x, 78, 960), 15, 784, axis='X')
        for side in (-1, 1):
            part('Guard socket', 'Enamel', (x+side*397, 78, 960), (10, 36, 44), 2)
        transom(x)
        handle(sign*55)
