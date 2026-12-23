# AED Cabinet

Unlocked indoor cabinet for an automated external defibrillator (AED). The window shows that the device is there; pull the
door open and take the defibrillator out by its handle.

Original concept model by Haneesh Mekala.
Typology drawn from a public product page; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (door open, defibrillator pulled forward), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_aed_cabinet.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge centre;
the back face at y = 0 lies on the wall.
Use a unique URDF parser prefix for each instance.
Collision uses one box per sheet panel, so the cabinet stays open around the defibrillator.
Sheets that carry things collide as 6 mm thick boxes under the same visible 1.5 mm surface, so items dropped on them do not
fall through in a simulator. Under the cabinet floor this reaches 4.5 mm below the origin.
Masses/inertias are approximate model parameters (about 10 kg, of which the defibrillator is 2.2 kg), not manufacturer specifications.

The defibrillator slides on its shelf between two low rails and needs the door open; behind a closed door it hits it. To carry
it away, detach it from its joint at the end of the slide.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 400 x 180 x 420, 404 x 207 with hinges and handle | changed by us (reference 370 x 170 x 370, as listed) |
| Window | 290 x 255 | chosen by us |
| Door opening angle | 1.92 rad (110°) | chosen by us |
| Sheet thickness | 1.5 | chosen by us |
| Shelf height | 60 | chosen by us |
| Defibrillator | 230 x 85 x 210, 255 high with the handle | chosen by us |
| Slide | 200 | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Outline | 370 x 370 square | 400 x 420 upright | proportion, +8 % and +14 %; clearance for a gripper around the handle |
| Inside | not described | raised shelf with two guide rails | layout |
| Door handle | not described | orange bar handle | mechanism style |
| Door sign | not described | plain grey cross | chosen by us; neutral colour |
| Defibrillator | not included | generic device with a carry handle | module split; gives the robot something to fetch |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `aed_cabinet_door_joint` | revolute, 0 to 1.92 rad; opens on hinges at the left edge | 1.400 |
| `aed_cabinet_defibrillator_joint` | prismatic, 0 to 0.2 m; slides forward off its shelf | 0.170 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `aed_cabinet_wall_anchor` | `aed_cabinet_body` | wall_mount |
| `aed_cabinet_top_surface` | `aed_cabinet_body` | place_surface |
| `aed_cabinet_shelf_surface` | `aed_cabinet_body` | place_surface |
| `aed_cabinet_cabinet_volume` | `aed_cabinet_body` | container_volume |
| `aed_cabinet_door_grip` | `aed_cabinet_door` | grasp |
| `aed_cabinet_defibrillator_grip` | `aed_cabinet_defibrillator` | grasp |

`aed_cabinet_shelf_surface` is where the defibrillator stands and where it goes back.

The URDF supplies geometry, articulation and frames. It does not model the door magnet, the door alarm, the defibrillator's
functions or wall-fixing strength.
