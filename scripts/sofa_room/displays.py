"""Portable display surfaces in link-local millimetres. Front faces point towards −Y."""
from math import pi

import bpy
import numpy as np

import surface_maps
from room_fixtures import box, collision, cylinder, finish, unwrap


def panel(name, material, center, size, radius=.5):
    obj = box(name, material, tuple(v/1000 for v in center), tuple(v/1000 for v in size),
              radius/1000)
    if material in ('Graphite', 'Grille'):
        unwrap(obj.data)
    return obj


def cover(name, center, size, tint, roughness):
    # A smoke-tinted cover with an air gap above the dark LCD.
    finish(name, tint, roughness)
    shader = bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    transmission = 'Transmission Weight' if 'Transmission Weight' in shader.inputs else 'Transmission'
    shader.inputs[transmission].default_value = .31
    shader.inputs['IOR'].default_value = 1.5
    panel('Cover glass', name, center, size)


def coating(name='Graphite'):
    # A 32 mm repeat, 8 samples/mm. Low relief of the stippled coating.
    n = 256
    grain = np.tanh(np.random.default_rng(21).standard_normal((n, n)))
    if name == 'Grille':
        # Stagger the acoustic perforations. Each row moves half a pitch.
        row, x = np.indices((n, n))
        r = np.hypot((x+4*(row//8)) % 8 - 3.5, row % 8 - 3.5)
        grain = np.clip(r-3.1, -1, .6) + .09*grain
        tint, relief, sheen = .87, .21, .5
    else:
        tint, relief, sheen = .08, .025, .36
    finish(name, '28272a' if name == 'Graphite' else '17171a')
    material = bpy.data.materials[name]
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')

    rgb = np.array(material.diffuse_color[:3])**(1/2.2)
    surface_maps.base_colour(tree, shader, name+' pigment', rgb*(1+tint*grain[:, :, None]))
    slopes = [relief*(np.roll(grain, 1, i) - np.roll(grain, -1, i)) for i in (1, 0)]
    normal = np.stack([*slopes, np.ones_like(grain)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    surface_maps.normal_map(tree, shader, name+' relief', normal*.5+.5)
    surface = np.stack([np.ones_like(grain), sheen-.045*grain, .47+.012*grain], axis=2)
    surface_maps.finish_map(tree, shader, name+' finish', surface)


def disc(name, material, center, radius, depth, *, axis='Y', sides=48):
    cylinder(name, material, center, radius, depth, axis, sides, min(.45, depth*.3))


def bracket():
    finish('Steel channels', '1d1e20', .37, .53)
    finish('Bolt heads', '37383c', .25, .78)
    panel('Mount bridge', 'Steel channels', (0, -26, 601), (48, 36, 66), 2)
    for sign in (-1, 1):
        # The back sits on the wall at y=0. Only the raised shoulders
        # project far enough to meet the display housing at y=−80.
        panel('Backplate', 'Steel channels', (149.5*sign, -28, 117), (251, 56, 1034), 2)
        panel('Raised channel', 'Graphite', (147*sign, -68, 117), (177, 24, 1034), 3)
        panel('Folded return', 'Graphite', (271*sign, -61, 117), (8, 10, 1034), 1)
        panel('Closure', 'Steel channels', (149.5*sign, -39, 635), (251, 78, 2), .75)
        for offset in (-54, 54):
            x = 149.5*sign+offset
            disc('Bolt', 'Bolt heads', (x, -44, 637.95), 7, 3.9, axis='Z')
            disc('Hex socket', 'Seal', (x, -44, 639.95), 3.1, .1, axis='Z', sides=6)


def camera_bar():
    coating('Grille')
    finish('Bright trim', 'bcbebc', .23, .95)
    finish('Lens carrier', '101113', .18, .35)
    finish('Lens barrel', '343538', .32, .62)
    finish('Iris', '090a10', .44)
    finish('Coated lens', '0a0f15', .095, .32)
    panel('Camera extrusion', 'Bright trim', (0, -138, 434), (1508, 88, 57), 2.5)
    for sign in (-1, 1):
        panel('Speaker grille', 'Grille', (402*sign, -184, 434), (694, 4, 51), 1)
        panel('End cap', 'Bright trim', (752.5*sign, -184, 434), (7, 4, 55), 1)
        panel('Reveal', 'Bright trim', (53.5*sign, -184, 434), (3, 4, 53), .6)
    panel('Camera window', 'Lens carrier', (0, -184, 434), (104, 4, 51), 1.5)
    for name, material, radius, start, end in (
            ('Barrel', 'Lens barrel', 16, 186, 189),
            ('Retaining ring', 'Seal', 11, 189, 190),
            ('Lens rim', 'Bright trim', 9.7, 190, 190.6),
            ('Iris', 'Iris', 9.1, 190.6, 191)):
        disc(name, material, (0, -(start+end)/2, 432), radius, end-start)
    # A shallow convex cap over the iris. Explicit rings keep the glTF
    # tessellation identical in a standalone and a complete room export.
    n = 64
    verts = [(0, -195, 432)]
    faces = []
    for row in range(16):
        t = (row+1)*pi/32
        radius = 8*np.sin(t)
        start = len(verts)
        for i in range(n):
            angle = 2*pi*i/n
            verts.append((radius*np.cos(angle), -191-4*np.cos(t), 432+radius*np.sin(angle)))
            a, b = start+i, start+(i+1) % n
            faces.append((0, a, b) if not row else (a-n, a, b, b-n))
    faces.append(tuple(reversed(range(start, start+n))))
    mesh = bpy.data.meshes.new('Convex objective')
    mesh.from_pydata(np.array(verts)/1000, [], faces)
    mesh.update()
    mesh.materials.append(bpy.data.materials['Coated lens'])
    lens = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(lens)
    for face in mesh.polygons:
        face.use_smooth = len(face.vertices) <= 4


def controls():
    finish('Standby', 'c75033', .21)
    finish('Key caps', '636467', .38, .56)
    panel('Lower strip', 'Graphite', (0, -180, -452.5), (1520, 6, 20), 1)
    panel('Receiver', 'Seal', (0, -184, -452.5), (390, 2, 19))
    panel('Controls', 'Seal', (-484, -184, -452.5), (218, 2, 19))
    disc('Standby', 'Standby', (-579, -185.5, -452.5), 2.2, 1)
    for x in (-552, -537):
        disc('Sensor', 'Coated lens', (x, -185.5, -452.5), 2.5, 1)
    for x in (-457, -437, -417, -397):
        panel('Key', 'Key caps', (x, -186, -455), (13, 2, 3), .8)


def wall_screen(link):
    collision(link, 'bracket', (0, -.04, .12), (.55, .08, 1.04))
    collision(link, 'wall_screen', (0, -.13, 0), (1.52, .10, .925))
    coating()
    finish('Seal', '0e0e11', .58)
    finish('Moulding', '222225', .44)
    finish('LCD', '0c1015', .29, .72)
    bracket()
    panel('Rear case', 'Moulding', (0, -113.5, -27), (1474, 67, 838), 6)
    panel('Case rim', 'Moulding', (0, -154.5, -28.5), (1518, 15, 868), 3)
    panel('Joint', 'Seal', (0, -162.75, -28.5), (1515, 1.5, 865))
    panel('Front case', 'Graphite', (0, -170.25, -28.5), (1520, 13.5, 868), 2)
    panel('Panel', 'LCD', (0, -178.75, -18.5), (1465, 3.5, 800))
    cover('Anti-glare glass', (0, -182.75, -18.5), (1465, 3.5, 800), '17191d', .18)
    for sign in (-1, 1):
        z = -18.5+sign*402
        panel('Glass seal', 'Seal', (0, -182, z), (1465, 10, 4))
        panel('Glass seal', 'Seal', (734.5*sign, -182, -18.5), (4, 10, 808))
        panel('Upright', 'Graphite', (748.25*sign, -183.5, -18.5), (23.5, 13, 808), 1.3)
        panel('Rail', 'Graphite', (0, -183.5, z+12*sign), (1520, 13, 20), 1.3)
    camera_bar()
    controls()


def tv_frame():
    # The outer shell rolls around the corners. A sharper inner return
    # projects 1.5 mm beyond the cover, with more metal on the lower rail.
    def ring(x, bottom, top, y, radius):
        centers = [(x-radius, top-radius), (-x+radius, top-radius),
                   (-x+radius, bottom+radius), (x-radius, bottom+radius)]
        for corner, (cx, cz) in enumerate(centers):
            for a in np.linspace(0, pi/2, 9) + corner*pi/2:
                yield (cx+radius*np.cos(a), y, cz+radius*np.sin(a))

    rings = [*ring(650, 30, 780, -14, 6), *ring(650, 30, 780, -22.5, 6),
             *ring(639, 49.5, 768.5, -22.5, 1.4), *ring(639, 49.5, 768.5, -14, 1.4)]
    n = len(rings)//4
    faces = []
    for edge in range(4):
        a, b = edge*n, (edge+1) % 4*n
        for i in range(n):
            j = (i+1) % n
            faces.append((a+i, a+j, b+j, b+i))
    mesh = bpy.data.meshes.new('Rolled rim')
    mesh.from_pydata(np.array(rings)/1000, [], faces)
    mesh.update()
    mesh.materials.append(bpy.data.materials['Graphite'])
    unwrap(mesh)
    obj = bpy.data.objects.new('TV frame', mesh)
    bpy.context.collection.objects.link(obj)
    if hasattr(mesh, 'use_auto_smooth'):
        mesh.use_auto_smooth = True
    for face in mesh.polygons:
        face.use_smooth = abs(face.normal.y) < .5
    bevel = obj.modifiers.new('Rim bevel', 'BEVEL')
    bevel.width, bevel.segments, bevel.harden_normals = .00045, 4, True
    obj.modifiers.new('Face normals', 'WEIGHTED_NORMAL')


def foot(x):
    # The resilient sole, end caps and shouldered post share the original
    # 35 × 260 mm footprint. Both feet sit directly on the console at Z=0.
    for sign in (-1, 1):
        panel('Rubber pad', 'Rubber', (x, 106*sign, .7), (17.5, 42, 1.4))
        panel('End plug', 'End plug', (x, 128.75*sign, 8.7), (19.8, 2.5, 14.4), .75)
        panel('Stand runner', 'Graphite', (x, 73.75*sign, 8.7), (20, 107.5, 14.6), .6)
    panel('Socket', 'Graphite', (x, 0, 8.7), (35, 40, 14.6), 1.2)
    panel('Shoulder', 'End plug', (x, 0, 17), (30, 30, 2), .6)
    panel('Post', 'Graphite', (x, 0, 23), (25, 23, 10), 1.25)
    panel('Seat', 'Rubber', (x, 0, 29), (29, 28, 2), .7)


def tv_screen(link):
    collision(link, 'television', (0, 0, .405), (1.3, .04, .75))
    coating()
    finish('Case', '1d1c1e', .43)
    finish('Rubber', '131316', .68)
    finish('End plug', '18181b', .36)
    finish('LCD', '0a0b0f', .24, .67)
    finish('Oxide', '262729', .31, .75)
    panel('Rear case', 'Case', (0, 7.5, 405), (1298, 25, 750), 4.5)
    panel('Case seal', 'Rubber', (0, -5.5, 405), (1293, 1, 746), .35)
    panel('Front case', 'Graphite', (0, -10, 405), (1300, 8, 750), 3)
    tv_frame()
    panel('Panel', 'LCD', (0, -16.25, 409), (1278, 4.5, 719))
    cover('TV glass', (0, -20, 409), (1276, 2, 717), '0d1016', .122)
    for sign in (-1, 1):
        panel('Glass seal', 'Rubber', (638.5*sign, -20, 409), (1, 3, 717), .25)
        panel('Glass seal', 'Rubber', (0, -20, 409+359*sign), (1278, 3, 1), .25)
        for z in (198, 367, 645):
            disc('Fastener', 'Oxide', (649.4*sign, 8, z), 3.8, .8, axis='X')
            disc('Drive', 'Rubber', (649.9*sign, 8, z), 1.6, .2, axis='X', sides=6)
        x = sign*.49
        collision(link, 'foot', (x, 0, .008), (.035, .26, .016))
        collision(link, 'post', (x, 0, .023), (.03, .03, .014))
        foot(1000*x)
