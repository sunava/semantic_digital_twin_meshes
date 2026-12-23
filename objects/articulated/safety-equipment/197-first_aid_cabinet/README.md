# First-Aid Cabinet

Sheet-steel first-aid cabinet for a wall. Turn the latch and pull the door open to reach two shelves and three door trays;
a tray at the bottom folds down as a small work surface.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (door open, latch turned, folding tray let down), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_first_aid_cabinet.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge centre;
the back face at y = 0 lies on the wall.
Use a unique URDF parser prefix for each instance.
Collision uses one box per sheet panel, so the compartment, the shelves and the door trays stay open.
Sheets that carry things collide as 6 mm thick boxes under the same visible 1.5 mm surface, so items dropped on them do not
fall through in a simulator. Under the cabinet floor this reaches 4.5 mm below the origin.
Masses/inertias are approximate model parameters (about 13 kg empty), not manufacturer specifications.

The joints are independent: the door can move while the latch is closed, so turn the latch first. The folding tray can only
come down when the door is open; behind a closed door it hits the door. It lies flat at 1.57 rad.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 420 x 175 x 580, 202 deep with the handle | changed by us (reference 452 x 170 x 552) |
| Door | 420 x 580 x 18 | chosen by us |
| Door trays | three, 340 x 74 x 45 | count from reference; size chosen by us |
| Shelves | two, 417 x 88, at 180 and 370 high | count from reference; size chosen by us |
| Folding tray | 320 x 137, 15 lip | part from reference; size chosen by us |
| Sheet thickness | 1.5 | chosen by us |
| Door opening angle | 1.92 rad (110°) | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Outline | 452 wide, 552 high | 420 wide, 580 high | proportion, -7 % and +5 % |
| Lock | cylinder lock with a key | turn latch without a key | mechanism style; a robot can work it |
| Door pull | none listed | orange bar handle below the latch | mechanism style |
| Folding tray | position not given | closes the front of the lowest compartment when up | layout |
| Bottom compartment | not described | fixed cheek panels beside the folding tray | module split |
| Door sign | not described | plain grey cross | chosen by us; neutral, the collection has no green |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `first_aid_cabinet_door_joint` | revolute, 0 to 1.92 rad; opens on hinges at the right edge | 1.400 |
| `first_aid_cabinet_latch_joint` | revolute, 0 to 1.57 rad; turns clockwise seen from the front | 1.570 |
| `first_aid_cabinet_folding_tray_joint` | revolute, 0 to 1.57 rad; folds down and out from the bottom edge | 1.200 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `first_aid_cabinet_wall_anchor` | `first_aid_cabinet_body` | wall_mount |
| `first_aid_cabinet_top_surface` | `first_aid_cabinet_body` | place_surface |
| `first_aid_cabinet_lower_compartment` | `first_aid_cabinet_body` | container_volume |
| `first_aid_cabinet_shelf_1_surface` | `first_aid_cabinet_body` | place_surface |
| `first_aid_cabinet_shelf_2_surface` | `first_aid_cabinet_body` | place_surface |
| `first_aid_cabinet_door_grip` | `first_aid_cabinet_door` | grasp |
| `first_aid_cabinet_door_tray_1_volume` | `first_aid_cabinet_door` | container_volume |
| `first_aid_cabinet_door_tray_2_volume` | `first_aid_cabinet_door` | container_volume |
| `first_aid_cabinet_door_tray_3_volume` | `first_aid_cabinet_door` | container_volume |
| `first_aid_cabinet_latch_control` | `first_aid_cabinet_latch` | control |
| `first_aid_cabinet_folding_tray_grip` | `first_aid_cabinet_folding_tray` | grasp |
| `first_aid_cabinet_folding_tray_surface` | `first_aid_cabinet_folding_tray` | place_surface |

`first_aid_cabinet_folding_tray_surface` points up only when the tray is fully down (1.57 rad).

The URDF supplies geometry, articulation and frames. It does not model the latch bolt, tray stays, first-aid contents,
load ratings or wall-fixing strength.
