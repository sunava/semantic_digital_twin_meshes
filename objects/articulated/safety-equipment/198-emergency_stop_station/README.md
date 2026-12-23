# Emergency Stop Station

Enclosed emergency stop for a machine, fence or wall. Hit the mushroom button to stop; twist it clockwise to release it.

Original concept model by Haneesh Mekala.
Typology drawn from a published emergency stop datasheet; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (button pressed in and turned to the release angle), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_emergency_stop_station.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge centre of the box;
the back face at y = 0 lies on the wall or post.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part. The gap behind the button stays open, so it can travel its full stroke.
Masses/inertias are approximate model parameters, not manufacturer specifications.

The plunger and the button form a chain: the plunger presses in and carries the button, which turns on it. The joints are
independent: turning the button does not push the plunger back out. The white mark on the button shows its angle.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Box | 75 x 53 x 75 | changed by us (reference 65 x 55 x 65) |
| Button | Ø40 | reference |
| Button height | 25 above the lid, 22.5 above the ring | changed by us (reference 22.5 above the box) |
| Ring | Ø56 x 2.5 | chosen by us |
| Press stroke | 6 | chosen by us |
| Twist to release | 0.785 rad (45°) | chosen by us |
| Cable gland | 12 high, on top | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Box | 65 x 65 square | 75 x 75 square, 8 mm corner radius | proportion, +15 %; easier to see and hold |
| Lid | printed warning text around the button | plain lid with a raised dark ring | edges and details |
| Button | smooth mushroom with printed arrows | eight raised ribs and one white mark | edges and details; gives a gripper something to turn |
| Cable entry | knockouts in the sides | one gland on top | layout |
| Colours | red button on yellow | orange button on a dark ring | material; the collection has no red or yellow |
| Button diameter | Ø40 | same | kept: interface with the hand |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `emergency_stop_station_plunger_joint` | prismatic, 0 to 0.006 m; presses in to stop | 0.006 |
| `emergency_stop_station_button_joint` | revolute, 0 to 0.785 rad; turns clockwise seen from the front to release | 0.785 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `emergency_stop_station_wall_anchor` | `emergency_stop_station_body` | wall_mount |
| `emergency_stop_station_cable_entry` | `emergency_stop_station_body` | tool_attachment |
| `emergency_stop_station_button_press` | `emergency_stop_station_button` | control |
| `emergency_stop_station_button_twist` | `emergency_stop_station_button` | grasp |

`emergency_stop_station_button_press` lies on the button face and `emergency_stop_station_button_twist` in the middle of its ribbed
edge. Both move with the button.

The URDF supplies geometry, articulation and frames. It does not model the electrical contacts, the latch that holds the button
in, the release spring or the stop function of a machine.
