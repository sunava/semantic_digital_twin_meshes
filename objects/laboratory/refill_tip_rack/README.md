# Refill Tip Rack with Reusable Base, 96 Tips

Light clear rack with a blue tray, a hinged lid and 96 loose 1250 µl pipette tips; it lifts out of a reusable base and can be swapped.

Concept model by Yannick Schröder, with the INTEGRA ECO rack for 1250 µl tips (order number 3744) in the POPTOP base (3255) as its reference.
Shape and dimensions of the rack come from a photo of a real one and from catalogue photos.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows the closed rack in the base at
frame 1, the raised and opened rack at frame 60, and the first pose again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (latch and finger recess) toward negative Y. Origin at floor level, centre of the footprint.
Use a unique URDF parser prefix for each instance.
Size: 158 × 122 × 109 mm with the rack in the base. The rack alone is 134 × 106 mm over its rim, 141 mm over the side tabs and 105 mm high; these dimensions were measured in photos and are accurate to about 2 mm.
The base follows the small version of the product, the only one found in a photo. The height of the large version and the depth, the back and the lifting stroke of 24 mm are estimates.
Collision uses boxes for the walls, and bars between the holes of the tray, so every hole is open. The openings are 6.2 mm squares, narrower than the round 7.7 mm holes, so that each tip rests on a ledge.
Masses/inertias are approximate model parameters (base 432 g, carrier 51 g, rack 43 g, lid 13 g, one tip 0.62 g), not manufacturer specifications.

## Contents

The tips are not part of `model.urdf`: every tip is its own free body. `piece.urdf` is one tip, 97.5 mm long, with the outlet at its origin. It holds 1250 µl up to 82.8 mm above the outlet.
`contents.json` lists 96 poses (`x y z qx qy qz qw`) in the `refill_tip_rack_base` frame, for a seated rack, and the hole name of each pose under `names`, from A1 to H12.
Place the model, then spawn one `piece.urdf` per pose, each with its own prefix. In `model.blend` the tips are separate objects in the `refill_tip_rack_contents` collection; they share one mesh and follow the rack.

| Hole | Position in the base frame |
| --- | --- |
| A1 (back left) | x = -0.0495, y = 0.0315, z = 0.0073 |
| Next column (2 to 12) | x + 0.009 |
| Next row (B to H) | y − 0.009 |

Contacts between parts this small need a short time step in a physics simulation, 0.5 ms or less.

## Taking the rack out

The rack is a loose body: its joint is of the type `floating`, so it can be taken out of the base and put down anywhere. It stands on its flat bottom.
`refill.urdf` is the rack with its lid alone, for example as a second, full rack. Its origin is the middle of the bottom. For tips in a separate rack, subtract `refill_origin` (0, 0, 0.004) from the poses in `contents.json`.
To seat it, place its root link at the pose of `refill_tip_rack_insert_seat`. The rack of `model.urdf` must then be out of the base.
A program that has no `floating` joints must attach the rack at that frame.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `refill_tip_rack_carrier_joint` | prismatic | 0 to 0.024 | 0.024 | lifts the rack; at 0 it is pressed down into the base |
| `refill_tip_rack_insert_joint` | floating | free | set apart | loose rack with tray and tips, seated at the origin |
| `refill_tip_rack_lid_joint` | revolute | 0 to 1.92 | 1.75 | opens the lid of the rack to the back |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `refill_tip_rack_base_grip` | `refill_tip_rack_base` | grasp |
| `refill_tip_rack_insert_seat` | `refill_tip_rack_carrier` | insert_seat |
| `refill_tip_rack_insert_grip` | `refill_tip_rack_insert` | grasp |
| `refill_tip_rack_tips_volume` | `refill_tip_rack_insert` | container_volume |
| `refill_tip_rack_tip_a1` | `refill_tip_rack_insert` | tip_pickup |
| `refill_tip_rack_lid_tab` | `refill_tip_rack_lid` | grasp |

`refill_tip_rack_tip_a1` is the pose of the tip in hole A1; the other tips follow from the table above.

The tips are longer than those of `pipette_tip_rack` (#177) and are not meant for `adjustable_pipette` (#176); the library has no pipette for them yet.
The URDF supplies geometry, articulation and frames. It does not model the spring and catch of the base, the snap of the lid, the flexing of the thin rack, or the grip of a tip on a pipette.
