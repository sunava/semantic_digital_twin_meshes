# Workbench with Drawers and Cupboard

Steel-frame workbench with a 40 mm beech top and a cabinet hung under the right side: two drawers above a hinged-door cupboard with one shelf, leaving open knee space on the left.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (both drawers pulled out, door open), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_workbench_drawers_cupboard.py` rebuilds every file in this folder from the reference dimensions.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the footprint.
Use a unique URDF parser prefix for each instance.
Collision uses one box per panel, rail and leg (41 boxes), so both drawers and the cupboard stay open and reachable.
The cupboard shelf, the cabinet floor and the drawer bottoms collide as 6 mm thick boxes under the same visible 1.5 mm
surface, so items dropped on them do not fall through in a simulator.
Masses/inertias are approximate model parameters from box volumes and typical densities (beech 700, steel 7,850 kg/m³;
fronts treated as hollow), not manufacturer specifications. Uprights and rails are solid boxes, so the frame mass is on the high side.
The drawer travel, 0.75 x inner depth, matches a 500 mm three-quarter-extension slide.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 1500 x 750 x 840 | catalogue |
| Worktop | 40 thick, beech | catalogue |
| Uprights | 80 x 35 profile | catalogue |
| Drawer fronts | 2 x 644 wide x 100 high (650 mm module) | catalogue |
| Door | 644 wide x 500 high | catalogue |
| Cabinet | 650 x 600 deep, hung under the top | depth chosen by us |
| Drawer box | 622 x 500 x 80, 12.5 mm runner space each side | chosen by us |
| Drawer slide, drawer strip | 500 long x 35 high x 6 thick, each side | chosen by us |
| Sheet / gaps / front thickness | 1.5 / 3 / 20 | chosen by us |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `workbench_drawers_cupboard_drawer_1_joint` | prismatic, 0 to 0.3739 m along −Y | 0.2991 |
| `workbench_drawers_cupboard_drawer_2_joint` | prismatic, 0 to 0.3739 m along −Y | 0.2991 |
| `workbench_drawers_cupboard_door_joint` | revolute, 0 to 1.92 rad, hinge on the left edge | 1.40 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `workbench_drawers_cupboard_drawer_1_grip` | `workbench_drawers_cupboard_drawer_1` | grasp |
| `workbench_drawers_cupboard_drawer_1_volume` | `workbench_drawers_cupboard_drawer_1` | container_volume |
| `workbench_drawers_cupboard_drawer_2_grip` | `workbench_drawers_cupboard_drawer_2` | grasp |
| `workbench_drawers_cupboard_drawer_2_volume` | `workbench_drawers_cupboard_drawer_2` | container_volume |
| `workbench_drawers_cupboard_door_grip` | `workbench_drawers_cupboard_door` | grasp |
| `workbench_drawers_cupboard_cupboard_shelf_surface` | `workbench_drawers_cupboard_body` | place_surface |
| `workbench_drawers_cupboard_cupboard_volume` | `workbench_drawers_cupboard_body` | container_volume |
| `workbench_drawers_cupboard_worktop_surface` | `workbench_drawers_cupboard_body` | place_surface |
| `workbench_drawers_cupboard_wall_anchor` | `workbench_drawers_cupboard_body` | wall_mount |

The URDF supplies geometry, articulation and frames. It does not model the slides' cabinet and middle strips or ball bearings, soft-close or locks,
the worktop's load rating (750 kg distributed on the reference bench), floor levelling or tip-over behaviour.
