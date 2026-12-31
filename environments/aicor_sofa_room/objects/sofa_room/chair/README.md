# Chair

A rigid backless stool with an oak seat, polished square tubing and four glides.
The model follows three reference photos. All dimensions, materials and mass
properties are estimates.

| Seat and frame | Underside and fittings |
| --- | --- |
| ![Oak seat on an open chrome frame](renders/chair.png) | ![Underside strip, mounting tabs and glides](renders/underside.png) |

Load [model.urdf](model.urdf) as a free rigid body. It references
[assets/chair.glb](assets/chair.glb) relative to the URDF. Both use metres and a
Z-up basis. The chair origin is at floor level between the four glides.
[semantics.json](semantics.json) describes the seat surface in that local frame.
Transform it with the chair pose when the chair moves.

| Property | Estimate |
| --- | --- |
| Width × depth × height | 400 × 400 × 500 mm |
| Seat thickness | 20 mm |
| Frame width and depth | 394 mm |
| Tube cross section | 15 × 15 mm |
| Glide height | 4 mm |
| Mass | 4.39 kg |

The seat, underside strip, eight rails and four uprights have individual box
collisions. Four cylinders represent the glides. The open space inside the frame
remains accessible. Small mounting tabs and fasteners are visual details only.
The inertia estimate assumes oak at 700 kg/m³, steel tubing at 7,850 kg/m³
with 1 mm walls, a 20 g strip and four 2.5 g glides.
