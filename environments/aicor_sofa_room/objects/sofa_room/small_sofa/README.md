# Small sofa

This single-seat armchair matches the [large sofa](../large_sofa/README.md).
The inset leather seat sits between square arms. Tall rear blades carry
the back above the seat, leaving a narrow gap.

The leather gathers in short folds around a shallow oval depression.
The arm ends have their own creases. Raised piping and stitches follow
the upper edges of all four upholstered panels. The GLB embeds the same
leather colour, normal and roughness maps as the large sofa at the same
physical scale. Use an illuminated environment to see the grain and
bevelled chrome blades catch the light as you move.

| Front and seat | Rear supports |
| --- | --- |
| ![One inset seat between box arms](renders/rest.png) | ![Tall rear supports and gap below the back](renders/rear.png) |

Copy the whole folder. Load
[model.urdf](model.urdf) as one movable rigid body with no joints.
The [GLB](assets/small_sofa.glb) uses the same frame as the URDF, in metres
with Z up. The origin is at the floor centre and the front faces −Y.

The measured width, depth and height are **0.9398 × 0.7874 × 0.7239 m**
(37 × 31 × 28.5 inches). The estimated under-seat clearance is 0.156 m.
The mass estimate of 28.11 kg uses collision boxes with effective densities
of 85 kg/m³ for upholstery, 3,200 kg/m³ for metal and 1,000 kg/m³ for pads.
The inertia combines the boxes about their common centre of mass.
The upholstery folds and trim affect only the visible surface.

## Use the seat

Keep a placed object's footprint inside the `seat_1` bounds in
[semantics.json](semantics.json), ordered `[x_min, x_max, y_min, y_max]`.
Place its underside at the estimated seat height of 0.421 m. The collision
surface is flat and the visible leather varies by a few millimetres. Move
the patch and its normal with the `small_sofa` link.
