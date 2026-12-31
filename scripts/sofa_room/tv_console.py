"""Rebuild the six TV console visuals from the measured link frames in mm."""
import sys
from math import pi
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cabinet as c


def black():
    return c.metal('Black enamel', (.012, .012, .015), .235, .51)


def steel():
    return c.metal('Zinc plated steel', (.57, .56, .53), .26, .86)


def satin():
    return c.metal('Satin grey panels', (.39, .38, .36), .29, .29)


def surround():
    # Keep even the outer stiles inside the measured 2.4 m envelope.
    for x, r in ((-1197.5, 2.3), (-400, 4.65), (400, 4.65), (1197.5, 2.3)):
        c.panel('Frame upright', (x, -161.5, 317.5), (2*r, 13, 554), black(), r)
        c.turned('Front bead', (x, -167, 37), (0, 0, 1),
                 [(0, .8*r), (.5, r), (559, r), (560, .8*r)], black())
    for z, r in ((45, 8.7), (405, 6.95), (590, 8.6)):
        c.panel('Rail backing', (0, -160, z), (2395, 10, 2*r-.5), black(), 1)
        for x in (-800, 0, 800):
            c.turned('Front rail', (x, -167, z), (1, 0, 0),
                     [(-395, .9*r), (-394, r), (394, r), (395, .9*r)], black())


def carcass(parts):
    # The simple collision boards overlap. Fit the dividers and shelves
    # between their neighbours and stop at the inside face of the back.
    for i in range(4):
        (x, _, _), size = parts[f'side_{i}']
        outer = i in (0, 3)
        c.panel('End' if outer else 'Divider', (x, 30 if outer else 23, 317.5),
                (size[0], 370 if outer else 356, 527), radius=1.2)
        for j in range(2):
            (fx, fy, _), _ = parts[f'foot_{i}_{j}']
            c.turned('Levelling foot', (fx, fy, 0), (0, 0, 1),
                     [(0, 8), (1, 9), (3, 9), (6, 6), (7, 4)], black())
            c.turned('Adjuster', (fx, fy, 7), (0, 0, 1),
                     [(0, 3.8), (12, 3.8), (12.5, 6), (29, 6)], steel())
    c.panel('Back', (0, 208, 317.5), (2364, 14, 527))
    for i in (0, 2):
        c.panel('Deck', *parts[f'board_{i}'], radius=1.7)
    for left, right in ((-1182, -409), (-391, 391), (409, 1182)):
        c.panel('Drawer shelf', ((left+right)/2, 23, 403), (right-left, 356, 18))
    c.panel('Centre shelf', *parts['centre_shelf'])
    surround()
    for name in ('left', 'centre', 'right'):
        c.panel('Inset top', *parts['top_'+name], satin(), .42)
        for side, sign in (('left', -1), ('right', 1)):
            (x, y, z), (_, depth, height) = parts[f'guide_{name}_{side}']
            # Outer end panels encroach 3 mm into the nominal guide box.
            # Seat the channels at the actual wall and clear the moving tongue.
            width = 2.6 if abs(x) > 1100 else 11.6
            c.panel('Slide web', (x+sign*(width/2-1.6), y, z), (width, depth, height), steel(), .4)
            for dz in (-8, 8):
                c.panel('Slide lip', (x-2.85*sign, y, z+dz), (2.5, depth, 2), steel(), .36)


def perforate(back):
    """Punch the two banks of holes visible along the rear return."""
    cutters = bmesh.new()
    for sign in (-1, 1):
        for pitch in (*range(2, 32), 35, 36):
            position = Matrix.Translation((sign*pitch*.01, 0, .05))
            bmesh.ops.create_cone(cutters, cap_ends=True, segments=16, depth=.02,
                                  radius1=.0021, radius2=.0021,
                                  matrix=position @ Matrix.Rotation(pi/2, 4, 'X'))
    mesh = bpy.data.meshes.new('Punches')
    cutters.to_mesh(mesh)
    cutters.free()
    tool = bpy.data.objects.new('Punches', mesh)
    tool.location = back.location
    bpy.context.collection.objects.link(tool)
    cut = back.modifiers.new('Ventilation holes', 'BOOLEAN')
    cut.object = tool
    cut.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = back
    bpy.ops.object.modifier_apply(modifier=cut.name)
    # Keep the hole walls in the same enamel as the sheet. The cutter
    # has no material slot, so a Boolean can leave invalid slot indices.
    for face in back.data.polygons:
        face.material_index = 0
    bpy.data.objects.remove(tool, do_unlink=True)


def drawer(parts, index):
    c.panel('Veneer', *parts['face'], grain=2, radius=2.2, offset=(index*.13, .26*index))
    white = c.metal('Porcelain enamel', (.68, .68, .66), .32, .15)
    for name in ('bottom', 'left_wall', 'right_wall'):
        c.panel(name, *parts[name], white)
    perforate(c.panel('Return', *parts['back'], white))
    for sign in (-1, 1):
        c.panel('Sliding tongue', (sign*376.85, 192, -25), (1.7, 336, 11), steel(), .54)
        for dz in (-5.35, 5.35):
            c.panel('Folded edge', (sign*377.35, 192, -25+dz), (1.9, 335, 1.4), steel(), .5)
        for y in (40, 172, 338):
            c.screw((sign*377.7, y, -25), (sign, 0, 0), 2.8)
    c.pull(parts, screws=False)


def outlet(x, sign):
    return Vector((x+sign*381.4, -131, 212))


def cassette(x, sign):
    tip = outlet(x, sign)
    # The outer cassettes are inset in the end panels so the storage
    # volumes extend right up to 380 mm either side of the door centre.
    c.panel('Spring cassette', (x+sign*385.55, 24, 204), (10.9, 302, 34), black(), 1.6)
    c.turned('Stay outlet', tip+Vector((.75*sign, 0, 0)), (0, 1, 0),
             [(-.45, 1.8), (-.45, 2), (0, 2.1), (6, 2.1), (6, 1.8)], steel(), hollow=True)


def bearing(x, sign):
    for offset in (331, 380):
        cx = x+sign*offset
        c.turned('Bearing', (cx, -177, 55), (1, 0, 0),
                 [(-5, 3.6), (-4.65, 4), (4.65, 4), (5, 3.6)], steel())
        c.panel('Hinge bracket', (cx, -171.5, 50.5), (9, 14, 4.3), steel(), .8)


def drop_front(parts, origin):
    front = c.panel('Drop front', *parts['flap'], radius=1.65)
    front.data.materials.append(satin())
    for face in front.data.polygons:
        if face.normal.y > .99:
            face.material_index = 1
    # Relieve the leading corner along the hinge axis before the roundover.
    mesh = bmesh.new()
    mesh.from_mesh(front.data)
    leading = min(mesh.edges, key=lambda e: sum(v.co.y+v.co.z for v in e.verts))
    bmesh.ops.bevel(mesh, geom=[leading], offset=.0064, segments=1, affect='EDGES')
    mesh.to_mesh(front.data)
    mesh.free()
    c.pull(parts)
    for sign in (-1, 1):
        c.turned('Hinge barrel', (sign*355.5, 0, 0), (1, 0, 0),
                 [(-19, 3.7), (-18.7, 4), (18.7, 4), (19, 3.7)], steel())
        c.panel('Hinge leaf', (sign*355.5, 5, 1.35), (36, 7.6, 2.5), steel(), .45)
        x = sign*381
        c.panel('Stay plate', (x, 18.8, 132), (10, 1.6, 34), steel(), .7)
        for z in (121, 143):
            c.screw((x, 19.6, z), (0, 1, 0), 2.65)
        c.panel('Stay eye', (x, 21.3, 132), (1.65, 3.6, 5), steel(), .72)
        eye = Vector((x, 22.3, 132))
        end = outlet(origin.x, sign)
        span = end-origin-eye
        # Blender's glTF import rotates local -Z to +Y, the stretch axis.
        stay = c.turned('Retracting stay', eye, (0, 0, -1),
                        [(0, .56), (span.length, .56)], steel())
        stay.rotation_euler = span.to_track_quat('-Z', 'Y').to_euler()
        stay['stay_outlet'] = list(.001*end)


def author(link, robot):
    parts = c.boxes(link)
    name = link.get('name')
    if 'face' in parts:
        drawer(parts, ('left', 'centre', 'right').index(name.split('_')[2]))
    elif 'flap' in parts:
        joint = robot.find(f"joint[@name='{name}_joint']")
        origin = Vector(tuple(map(float, joint.find('origin').get('xyz').split())))
        drop_front(parts, origin*1000)
    else:
        carcass(parts)
        for x in (-800, 800):
            for sign in (-1, 1):
                cassette(x, sign)
                bearing(x, sign)


if __name__ == '__main__':
    c.build('tv_console', author)
