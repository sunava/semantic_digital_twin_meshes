"""Generate the carpet, painted wall covering and fitted trim in room metres."""
from math import pi

import bpy
import numpy as np

from cabinet import screw, turned
from oak import board, field, mapped_finish
from room_fixtures import (DEPTH, HEIGHT, WALL_THICKNESS, WIDTH, WINDOW_WIDTH,
                           box, collision, finish)


CARPET_SPAN = (.325, .325)  # five 65 mm repeats, with a dot at the centre
TRIM_SPAN = (.325, .13)
WALL_SPAN = (.096, .096)


def carpet():
    """Square tufts with irregular yarn boundaries in short charcoal pile."""
    random = np.random.default_rng(23)
    t = (np.arange(1280)+.5)/1280
    x, y = np.meshgrid(t, t)
    # Marled yarn, tufts and slight changes in the direction of the nap.
    nap = field(random, x, y, 42, 33)
    tufts = field(random, x, y, 205, 233)
    fibres = random.standard_normal(x.shape)
    grain = .19*nap + .74*tufts + .84*fibres

    # A softly squared outline, roughly one tenth of the pitch. Let the
    # individual fibres interrupt the edges of the light yarn.
    u = (x*5 % 1 - .5)*65 + .23*tufts
    v = (y*5 % 1 - .5)*65 + .19*nap
    radius = (u**6+v**6)**(1/6)
    dots = np.clip(.5 + (3.15-radius+.16*fibres)*1.6, 0, 1)
    colour = np.array([.337, .332, .329]) + (.57*dots + .03*grain)[..., None]
    height = .103*grain + .07*dots
    roughness = np.clip(.862 - .047*grain - .037*dots, .64, .99)
    pile = mapped_finish('Charcoal pile', colour, height, roughness, CARPET_SPAN)
    # The binding encloses a darker cut of the same dotted covering.
    # Only the middle row is visible on the 82 mm strip.
    strip = slice(384, 896)
    trim = mapped_finish('Charcoal skirting', .65*colour[strip] + .117*dots[strip, :, None],
                         .72*height[strip], roughness[strip], TRIM_SPAN)
    return pile, trim


def paint():
    """Shallow offset rows in the ivory wall covering."""
    random = np.random.default_rng(12)
    t = (np.arange(512)+.5)/512
    x, y = np.meshgrid(t, t)
    warp = 32*x + .046*field(random, x, y, 17, 15)
    weft = 40*y + .041*field(random, x, y, 19, 18)
    yarn = np.cos(2*np.pi*warp)*np.cos(np.pi*weft)
    grain = .52*yarn + .43*np.cos(2*np.pi*weft) + .09*random.standard_normal(x.shape)
    colour = np.array([.943, .93, .896]) + .011*grain[..., None]
    return mapped_finish('Painted weave', colour, .082*grain, .73-.046*grain, WALL_SPAN)


def shell(link, windows):
    pile, trim = carpet()
    wall = paint()
    finish('Slab', '6e6e6b', .89)
    finish('Skirting cap', '212124', .49)
    half = WALL_THICKNESS/2
    slab = (WIDTH, DEPTH, WALL_THICKNESS)
    collision(link, 'floor', (WIDTH/2, DEPTH/2, -half), slab)
    box('Slab', 'Slab', (WIDTH/2, DEPTH/2, -half-.003),
        (WIDTH, DEPTH, WALL_THICKNESS-.006), 0)
    board('Carpet', (WIDTH/2, DEPTH/2, -.003), (WIDTH, DEPTH, .006), 2,
          material=pile, span=CARPET_SPAN, radius=0)

    def painted(name, center, size):
        collision(link, name, center, size)
        board(name, center, size, 2, material=wall, span=WALL_SPAN, radius=0)

    def skirting(x, y, width, depth, offset=0):
        # The dark binding curls over the cut edge. Keep the bottom flush
        # with the pile, and align the row of dots with the floor.
        board('Carpet skirting', (x, y, .041), (width, depth, .082), 2,
              material=trim, span=TRIM_SPAN, offset=(offset, -.003), radius=.00035)
        box('Binding', 'Skirting cap', (x, y, .086), (width, depth, .008), .0023)

    for side, sign in ((0, 1), (WIDTH, -1)):
        painted('end_wall', (side-half*sign, DEPTH/2, HEIGHT/2), (WALL_THICKNESS, DEPTH, HEIGHT))
        x = side+.007*sign
        collision(link, 'skirting', (x, DEPTH/2, .045), (.014, DEPTH, .09))
        skirting(x, DEPTH/2, .014, DEPTH)

    radius = WINDOW_WIDTH/2
    for start, end in zip([0] + [x+radius for x in windows], [x-radius for x in windows] + [WIDTH]):
        painted('pier', ((start+end)/2, DEPTH+half, HEIGHT/2), (end-start, WALL_THICKNESS, HEIGHT))
        # Butt the two corner pieces against the full-length end skirting.
        start, end = max(start, .014), min(end, WIDTH-.014)
        x = (start+end)/2
        skirting(x, DEPTH-.007, end-start, .014, x-WIDTH/2)

    # The plinth below the stone sill starts 70 mm in front of the
    # window wall. The 3 mm facing stays under the lip of the sill.
    for x in windows:
        skirting(x, DEPTH-.0715, WINDOW_WIDTH, .003, x-WIDTH/2)

    sockets()


def cut(body, tool):
    """Cut the opening after rounding the outer corners of the moulding."""
    tool.data.materials.clear()
    tool.data.materials.append(body.data.materials[0])
    mod = body.modifiers.new('Recess', 'BOOLEAN')
    mod.operation, mod.object = 'DIFFERENCE', tool
    bpy.context.view_layer.objects.active = body
    for modifier in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def outlet(body, x, y, z, sign, depth, pin_depth):
    """The socket face points along sign * X. All openings are blind."""
    def bore(radius, offset, length):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=64 if radius > .01 else 32, radius=radius, depth=length+.001,
            location=(x-sign*(length-.001)/2, y+offset, z), rotation=(0, pi/2, 0))
        cut(body, bpy.context.object)

    bore(.0195, 0, depth)
    back = x-depth*sign
    for side in (-1, 1):
        bore(.0026, .0095*side, depth+pin_depth)
        # Leave the insulating insert below the rim of the pin opening.
        bottom = back - sign*pin_depth
        turned('Pin sleeve', (1000*bottom, 1000*y + 9.5*side, 1000*z), (sign, 0, 0),
               [(0, 2.55), (1000*pin_depth-2, 2.55), (1000*pin_depth-2, 1.94), (.3, 1.94)],
               bpy.data.materials['Graphite ABS'])
        box('Earth clip', 'Spring steel',
            (back+sign*(depth-.001)/2, y, z+side*.0188),
            (depth-.001, .005, .0017), .00049)
    screw((1000*back, 1000*y, 1000*z), (sign, 0, 0), radius=2.2)


def sockets():
    finish('Ivory ABS', 'edece6', .32)
    finish('Graphite ABS', '303134', .38)
    finish('Anodised bezel', 'bcbab2', .33, .65)
    finish('Spring steel', 'c5c6c3', .26, .86)
    # Three outlets below the wall display. Keep the case seam just
    # behind the face and the base just above the skirting.
    box('Socket backing', 'Ivory ABS', (.0075, 2.95, .175), (.015, .065, .164), .004)
    bank = box('Three sockets', 'Ivory ABS', (.0275, 2.95, .175), (.025, .065, .164), .004)
    for z in (.125, .175, .225):
        outlet(bank, .04, 2.95, z, 1, .014, .007)

    # A shallow square faceplate between the TV console and the lamp.
    y, z = 4.125, .255
    box('Socket backing', 'Graphite ABS', (WIDTH-.0015, y, z), (.003, .079, .079), .001)
    frame = box('Socket bezel', 'Anodised bezel', (WIDTH-.008, y, z), (.01, .08, .08), .0025)
    cut(frame, box('Aperture', 'Anodised bezel', (WIDTH-.008, y, z), (.012, .056, .056), 0))
    single = box('Single socket', 'Graphite ABS', (WIDTH-.01, y, z), (.014, .055, .055), .0018)
    outlet(single, WIDTH-.017, y, z, -1, .009, .004)
    for body in (bank, single, frame):
        lip = body.modifiers.new('Moulded lip', 'BEVEL')
        lip.width, lip.segments = .00045, 3
        body.modifiers.new('Face normals', 'WEIGHTED_NORMAL')
