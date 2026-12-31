# Large sofa

The AICOR sofa room's three-seat sofa has black upholstery, box arms and
slim chrome supports. The tall rear supports carry the back cushions above
a narrow gap.

The GLB embeds the black leather colour, tangent-space grain and roughness
maps. The three seats have different compression patterns. The folds,
continuous piping, stitches and bevels on the blades are modelled in the
mesh. Use a renderer with physically based materials and an illuminated
environment to see the grain and chrome reflections change with the view.

| Front and seats | Rear supports |
| --- | --- |
| ![Three seat cushions and matching back panels](renders/rest.png) | ![Tall rear supports and gap below the back](renders/rear.png) |

Copy the whole folder and load [model.urdf](model.urdf) as one free rigid body.
The URDF resolves [assets/large_sofa.glb](assets/large_sofa.glb) locally.
Both use metres and Z up. The origin lies on the floor at the centre of the
footprint, with the front facing −Y. There are no joints or joint limits.

## Dimensions and estimated physics

| Property | Value | Basis |
| --- | --- | --- |
| Width across arms | 2.04 m | 204 cm |
| Front-to-back depth | 0.7874 m | 31 in |
| Floor to arm tops | 0.7239 m | 28.5 in |
| Seat height | 0.421 m | Estimated from five reference photos |
| Under-seat clearance | 0.156 m | Estimated between the two side supports |
| Mass | 52.19 kg | Estimated from the collision boxes |

The room measurement notes call the 31-inch dimension the width. The model
uses it as depth, with the long dimension running across all three seats.
The inertia estimate combines the individual box inertias about the common
centre of mass using the parallel axis theorem. Effective densities account
for voids in the upholstery and frame. They are 85 kg/m³ for upholstered
sections, 3,200 kg/m³ for metal supports and 1,000 kg/m³ for glide pads.
The shaped upholstery, stitching and edge treatments leave the collision
boxes and mass properties unchanged.
