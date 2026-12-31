# AICOR floor lamp

The silver floor lamp stands on a weighted circular foot. Two rods support
a rectangular uplight with a curved underside and two recessed light strips.

![Silver floor lamp with a low black switch](renders/rest.png)

## Estimated dimensions

The overall width × depth × height is **620 × 360 × 1940 mm**. All dimensions
are estimates based on proportions in two photographs and nearby fixtures.

| Part | Dimensions in mm |
| --- | --- |
| Foot including pad | 340 diameter × 20 high |
| Oval column | 90 wide × 44 deep × 1250 high |
| Two rods | 14 diameter, 598 span from column to head, 50 between centres |
| Uplight | 620 wide × 360 deep × 72 high |

Each 600 mm rod extends 2 mm into the head. The collision cylinders cover
the exposed span.

![Two recessed strips on the underside of the uplight](renders/underside.png)


## Light and materials

The GLB embeds the brushed aluminium colour, normal and metallic-roughness
maps. The diffusers use glTF transmission and emissive strength. Both
light sources are surfaces on the head, so moving a lamp also moves its
light. In Blender, use Cycles to see the light reflected on nearby surfaces.
Viewers that ignore the extensions or lack indirect lighting may show
opaque lenses, a dimmer glow or no light on the wall.

For an unlit comparison, set **Emission Strength** to zero in the
**Opal uplight** and **Opal downlight** materials. Restore 62 and 3.5,
respectively, to reproduce the previews. These are rendering estimates.
The two room placements share both materials. Changing a material
affects both, while moving either lamp leaves the other in place.

## Mass properties

The estimated **14 kg** mass comprises 8.5 kg for the foot and pad, 2.4 kg
for the column, 0.25 kg per rod and 2.6 kg for the uplight. The inertia
combines these uniformly weighted collision shapes about their shared
centre of mass, 527 mm above the floor, using the parallel axis theorem.
