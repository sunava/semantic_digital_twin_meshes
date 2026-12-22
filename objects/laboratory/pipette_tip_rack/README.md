# Pipette Tip Rack, 96 Tips

Disposable rack with a wide foot, a blue tray and a hinged clear lid for 1000 µl pipette tips; 96 tips hang in an 8 × 12 grid as loose bodies.

Concept model by Yannick Schröder, with the Eppendorf epT.I.P.S. rack, 50–1000 µl (order number 0030075250) as its reference.
Shape and dimensions come from product photos of the rack in its design since 2019.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows rest at frame 1,
an inspection pose at frame 60, and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (tab and press area of the lid) toward negative Y. Origin at floor level, centre of the footprint.
Use a unique URDF parser prefix for each instance.
Size: 123 × 98 × 83 mm closed, over the wide foot. The rim is 118.5 × 82 mm. These dimensions were measured in photos and are accurate to about 2 mm.
Collision uses boxes for the walls, foot and lid, and bars between the holes of the tray, so every hole is open. The openings are 6.6 mm squares, narrower than the round 8 mm holes, so that each tip rests on a ledge.
Masses/inertias are approximate model parameters (base with tray 42 g, lid 17 g, one tip 0.54 g), not manufacturer specifications.

The rack is shown after opening, without the sealing label over the lid and the tab. The labels carry neutral print instead of the original one.

## Contents

The tips are not part of `model.urdf`: every tip is its own free body. `piece.urdf` is one tip, 71 mm long, with the outlet at its origin.
It is the tip of `adjustable_pipette` (#176), with steps at 100, 500 and 1000 µl.
`contents.json` lists 96 poses (`x y z qx qy qz qw`) in the `pipette_tip_rack_body` frame, and the hole name of each pose under `names`, from A1 to H12.
Place the rack, then spawn one `piece.urdf` per pose, each with its own prefix. In `model.blend` the tips are separate objects in the `pipette_tip_rack_contents` collection, sharing one mesh.

| Hole | Position in the body frame |
| --- | --- |
| A1 (back left) | x = -0.0495, y = 0.0315, z = 0.0095 |
| Next column (2 to 12) | x + 0.009 |
| Next row (B to H) | y − 0.009 |

Contacts between parts this small need a short time step in a physics simulation, 0.5 ms or less.

## Using it with the pipette

The model of the pipette has its origin at the tip outlet. Moving its root link to the pose of a tip therefore puts the cone into that tip. The consuming application then has to attach the tip to the pipette, and must start with a pipette whose own `tip` is taken off or hidden.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `pipette_tip_rack_lid_joint` | revolute | 0 to 1.92 | 1.75 | opens the lid to the back |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `pipette_tip_rack_box_grip` | `pipette_tip_rack_body` | grasp |
| `pipette_tip_rack_tips_volume` | `pipette_tip_rack_body` | container_volume |
| `pipette_tip_rack_tip_a1` | `pipette_tip_rack_body` | tip_pickup |
| `pipette_tip_rack_lid_tab` | `pipette_tip_rack_lid` | grasp |
| `pipette_tip_rack_lid_top` | `pipette_tip_rack_lid` | place_surface |

`pipette_tip_rack_tip_a1` is the pose of the tip in hole A1; the other tips follow from the table above. `pipette_tip_rack_lid_tab` is the press area of the lid: on the real rack, a push there releases the lid.

The URDF supplies geometry, articulation and frames. It does not model the snap of the lid, the grip of a tip on the pipette cone, or sterility.
