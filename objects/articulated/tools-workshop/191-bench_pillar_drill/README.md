# Bench Pillar Drill

Belt-driven pillar drill for a workbench. A three-rod feed handle lowers the quill and drill chuck, the T-slot table
swings around the column and is raised by a crank, and a clear chuck guard and a belt cover hinge open.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (quill down, table raised and swung aside, guard and belt cover open), and closed/rest
again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_bench_pillar_drill.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the underside of the base, centre of the base plate.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part, so the quill bore, T-slots, table hole, belt housing and the space under
the cover stay open.
Masses/inertias are approximate model parameters (about 95 kg in total; castings, tube and motor use reduced effective
densities), not manufacturer specifications.

The table hangs on a chain of joints, swing then lift then crank, because the rack turns around the column with the table.
All joints are independent. To move linked parts together, use about 27 mm of quill travel per radian of feed handle.
With the table fully raised and the quill fully down, the chuck meets the table, as on a real machine.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Throat, spindle axis to column | 165; modelled to the column axis | reference; measuring point chosen by us |
| Quill stroke | 85 | reference |
| Column | Ø80 | reference |
| Table T-slots | 14 wide | reference |
| Overall | 369 x 585 x 1050 | changed by us (reference 434 x 665 x 998) |
| Table | 320 x 280 | changed by us (reference 300 x 280) |
| Table thickness / centre hole | 35 / 30 x 30 | chosen by us |
| Table height above the floor of the base | 200 to 500 (300 lift) | chosen by us |
| Chuck to table | 60 to 360, quill up | chosen by us |
| Base plate | 300 x 480 x 60 | chosen by us |
| Head / belt housing with cover | 170 x 293 x 200 / 240 x 475 x 190 | chosen by us |
| Quill / drill chuck | Ø60 / Ø52 x 75 | chosen by us |
| Feed rods | 165 long, Ø12, 3.14 rad for the full stroke | chosen by us |
| Motor | Ø132 x 247 | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Table width | 300 | 320 | proportion; more clamping room beside the slots |
| Table slots | diagonal | two parallel, front to back, 160 apart | layout; a vice can slide straight in from the front |
| Overall height | 998 | 1050 | proportion, +5 % |
| Overall width and depth | 434 x 665 | 369 x 585 | proportion, -15 % and -12 %; smaller bench footprint |
| Feed handle | die-cast lever with soft-grip covers | three plain round rods with tapered knobs | mechanism style |
| Emergency stop | separate switch | on the front panel under start and stop | layout; all controls face the operator |
| Chuck guard | height-adjustable screen | two-pane screen that swings aside | mechanism style; one hinge instead of a slide |
| T-slot width | 14 | 14 | kept: interface for clamps and vices |
| Quill stroke, throat, column diameter | 85, 165, 80 | 85, 165, 80 | kept: working range of the machine |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `bench_pillar_drill_table_rack_joint` | continuous, no stops; swings rack and table around the column | 0.450 |
| `bench_pillar_drill_table_joint` | prismatic, 0 to 0.3 m; raises the table along the column | 0.220 |
| `bench_pillar_drill_table_crank_joint` | continuous, no stops; height crank on the right of the table collar | 1.570 |
| `bench_pillar_drill_table_clamp_lever_joint` | revolute, 0 to 1.2 rad; locks the table height and swing | 1.000 |
| `bench_pillar_drill_quill_joint` | prismatic, 0 to 0.085 m; down from the head | 0.085 |
| `bench_pillar_drill_spindle_joint` | continuous, no stops; spindle with drill chuck, turns in the quill | 0.900 |
| `bench_pillar_drill_feed_handle_joint` | revolute, 0 to 3.14 rad; pull forward and down to lower the quill | 3.140 |
| `bench_pillar_drill_depth_stop_joint` | prismatic, 0 to 0.085 m; stop collar on the front rod | 0.060 |
| `bench_pillar_drill_chuck_guard_joint` | revolute, 0 to 1.92 rad; swings forward and left, away from the chuck | 1.400 |
| `bench_pillar_drill_belt_cover_joint` | revolute, 0 to 1.57 rad; hinged on the left edge | 1.200 |
| `bench_pillar_drill_belt_tension_lever_joint` | revolute, 0 to 0.7 rad; slackens the belt | 0.600 |
| `bench_pillar_drill_start_button_joint` | prismatic, 0 to 0.003 m; press | 0.003 |
| `bench_pillar_drill_stop_button_joint` | prismatic, 0 to 0.003 m; press | 0.003 |
| `bench_pillar_drill_emergency_stop_button_joint` | prismatic, 0 to 0.006 m; press | 0.006 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `bench_pillar_drill_base_surface` | `bench_pillar_drill_body` | place_surface |
| `bench_pillar_drill_rear_anchor` | `bench_pillar_drill_body` | wall_mount |
| `bench_pillar_drill_table_surface` | `bench_pillar_drill_table` | place_surface |
| `bench_pillar_drill_table_vice_position` | `bench_pillar_drill_table` | tool_attachment |
| `bench_pillar_drill_table_crank_grip` | `bench_pillar_drill_table_crank` | grasp |
| `bench_pillar_drill_table_clamp_grip` | `bench_pillar_drill_table_clamp_lever` | grasp |
| `bench_pillar_drill_chuck_tip` | `bench_pillar_drill_spindle` | tool_attachment |
| `bench_pillar_drill_feed_handle_grip` | `bench_pillar_drill_feed_handle` | grasp |
| `bench_pillar_drill_depth_stop_grip` | `bench_pillar_drill_depth_stop` | grasp |
| `bench_pillar_drill_chuck_guard_grip` | `bench_pillar_drill_chuck_guard` | grasp |
| `bench_pillar_drill_belt_cover_grip` | `bench_pillar_drill_belt_cover` | grasp |
| `bench_pillar_drill_belt_tension_lever_grip` | `bench_pillar_drill_belt_tension_lever` | grasp |
| `bench_pillar_drill_start_button_contact` | `bench_pillar_drill_start_button` | control |
| `bench_pillar_drill_stop_button_contact` | `bench_pillar_drill_stop_button` | control |
| `bench_pillar_drill_emergency_stop_button_contact` | `bench_pillar_drill_emergency_stop_button` | control |

`bench_pillar_drill_table_vice_position` lies on the table under the spindle axis: place a vice or workpiece origin there.
`bench_pillar_drill_chuck_tip` has Z pointing down, out of the chuck: attach a drill bit there.

The URDF supplies geometry, articulation and frames. It does not model the motor, belt drive and speed steps, the quill
return spring, chuck jaws, clamping forces, the guard and cover safety switches, emergency-stop latching or cutting loads.
