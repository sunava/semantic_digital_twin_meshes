# Vertical CNC Machining Centre

Enclosed three-axis vertical milling machine that a robot or operator loads through two sliding front doors. The T-slot table moves
in X and Y, the spindle head moves in Z, and a drum magazine with a double-ended arm stands beside the head.

Original concept model by Haneesh Mekala.
Typology drawn from a published machine layout drawing; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (doors, chip drawer and rear cabinet open, table forward and left, spindle head lowered, pendant swung out), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_vertical_cnc_machining_centre.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the enclosure width; the
overall depth, pendant to rear cabinet, runs from -1.24 to 1.20.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part, so the work area, door opening, T-slots, chip drawer and rear cabinet stay open.
Masses/inertias are approximate model parameters (about 3.9 t in total; castings and sheet panels use reduced effective
densities), not manufacturer specifications. The reference drawing gives no machine weight.

The table is a chain: the saddle moves in Y and carries the table, which moves in X. The spindle rides on the spindle head. At rest the
table is centred under the spindle and the head is at the top of its travel, so X and Y run both ways from zero.
All joints are independent. Swing the tool arm only with the spindle head at the top: lower down, the arm meets the head.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Axis travels X / Y / Z | 762 / 406 / 508 | reference |
| Spindle nose above table | 102 to 610 | reference |
| Table height above floor | 862 | reference |
| Door opening width | 1130 | reference |
| Table T-slots | three, 16 wide, 125 pitch | reference |
| Levelling pad height | 90 | reference (89) |
| Spindle to tool arm axis | 270 | changed by us (reference 255) |
| Overall | 2400 x 2439 x 2772 | changed by us (reference 3137 x 2389 x 3064) |
| Table | 1000 x 400 x 85 | changed by us (reference 914 x 368 usable) |
| Door opening height | 960, from 840 to 1800 | changed by us (reference 902) |
| Enclosure work space | 2340 x 1100 | changed by us (reference 2210 x 1070) |
| Side windows | 600 x 650, fixed | chosen by us |
| Chip drawer | 800 x 280 front, 560 deep | chosen by us |
| Tool magazine | 16 pockets on a Ø540 circle | chosen by us |
| Column / spindle head | 640 x 500 / 400 x 595 | chosen by us |
| Pendant housing | 420 x 100 x 650 | chosen by us |
| Rear cabinet | 900 x 370 x 1500 | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Chip removal | chute on the left side | pull-out drawer in the front | layout; nothing sticks out sideways and a robot can empty it |
| Table | 914 x 368 | 1000 x 400 | proportion, +9 %; more clamping room |
| Overall width | 3137 with chute | 2400 | proportion; follows from the front drawer |
| Overall height | 3064 | 2772 | proportion, -10 % |
| Door opening height | 902 | 960 | proportion; more room for a robot arm |
| Tool magazine | closed housing | open 16-pocket drum | mechanism style; the pockets can be seen and reached |
| Enclosure | sloped front and bevelled panels | upright flat panels, dark lower band | edges and details |
| Pendant | shaped console | flat box on an overhead arm with a side grip | edges and details |
| Table height, door width | 862, 1130 | same | kept: interface for loading by hand or robot |
| T-slots | 16 wide, 125 pitch | same | kept: interface for vices and clamps |
| Travels, spindle nose range | 762 x 406 x 508, 102 to 610 | same | kept: working range |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `vertical_cnc_machining_centre_saddle_joint` | prismatic, -0.203 to 0.203 m; Y axis, negative is toward the doors; carries the table | -0.160 |
| `vertical_cnc_machining_centre_table_joint` | prismatic, -0.381 to 0.381 m; X axis on the saddle | -0.250 |
| `vertical_cnc_machining_centre_spindle_head_joint` | prismatic, 0 to 0.508 m; Z axis, down from the top | 0.250 |
| `vertical_cnc_machining_centre_spindle_joint` | continuous, no stops; turns in the spindle head | 0.900 |
| `vertical_cnc_machining_centre_tool_magazine_joint` | continuous, no stops; drum beside the head, 0.393 rad per pocket | 0.589 |
| `vertical_cnc_machining_centre_tool_arm_joint` | revolute, 0 to 3.14 rad; swings between magazine and spindle; 1.57 reaches the spindle | 3.140 |
| `vertical_cnc_machining_centre_left_door_joint` | prismatic, 0 to 0.565 m; slides left | 0.565 |
| `vertical_cnc_machining_centre_right_door_joint` | prismatic, 0 to 0.565 m; slides right | 0.565 |
| `vertical_cnc_machining_centre_chip_drawer_joint` | prismatic, 0 to 0.3975 m; pulls out to the front | 0.318 |
| `vertical_cnc_machining_centre_cabinet_door_joint` | revolute, 0 to 1.92 rad; rear electrical cabinet, hinged at its left edge seen from the front | 1.400 |
| `vertical_cnc_machining_centre_pendant_joint` | revolute, 0 to 1.57 rad; swings out toward the operator | 0.900 |
| `vertical_cnc_machining_centre_emergency_stop_button_joint` | prismatic, 0 to 0.006 m; press | 0.006 |
| `vertical_cnc_machining_centre_cycle_start_button_joint` | prismatic, 0 to 0.004 m; press | 0.004 |
| `vertical_cnc_machining_centre_feed_hold_button_joint` | prismatic, 0 to 0.004 m; press | 0.004 |
| `vertical_cnc_machining_centre_jog_wheel_joint` | continuous, no stops; hand wheel for moving an axis | 1.570 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `vertical_cnc_machining_centre_work_area_volume` | `vertical_cnc_machining_centre_body` | container_volume |
| `vertical_cnc_machining_centre_floor_anchor` | `vertical_cnc_machining_centre_body` | wall_mount |
| `vertical_cnc_machining_centre_table_surface` | `vertical_cnc_machining_centre_table` | place_surface |
| `vertical_cnc_machining_centre_table_vice_position` | `vertical_cnc_machining_centre_table` | tool_attachment |
| `vertical_cnc_machining_centre_spindle_nose` | `vertical_cnc_machining_centre_spindle` | tool_attachment |
| `vertical_cnc_machining_centre_left_door_grip` | `vertical_cnc_machining_centre_left_door` | grasp |
| `vertical_cnc_machining_centre_right_door_grip` | `vertical_cnc_machining_centre_right_door` | grasp |
| `vertical_cnc_machining_centre_chip_drawer_grip` | `vertical_cnc_machining_centre_chip_drawer` | grasp |
| `vertical_cnc_machining_centre_chip_drawer_volume` | `vertical_cnc_machining_centre_chip_drawer` | container_volume |
| `vertical_cnc_machining_centre_cabinet_door_grip` | `vertical_cnc_machining_centre_cabinet_door` | grasp |
| `vertical_cnc_machining_centre_pendant_grip` | `vertical_cnc_machining_centre_pendant` | grasp |
| `vertical_cnc_machining_centre_emergency_stop_button_contact` | `vertical_cnc_machining_centre_emergency_stop_button` | control |
| `vertical_cnc_machining_centre_cycle_start_button_contact` | `vertical_cnc_machining_centre_cycle_start_button` | control |
| `vertical_cnc_machining_centre_feed_hold_button_contact` | `vertical_cnc_machining_centre_feed_hold_button` | control |
| `vertical_cnc_machining_centre_jog_wheel_knob` | `vertical_cnc_machining_centre_jog_wheel` | control |

`vertical_cnc_machining_centre_table_vice_position` is on the table top, left of centre: place a vice or fixture origin there.
`vertical_cnc_machining_centre_spindle_nose` has Z pointing down, out of the spindle: attach a tool there.

The URDF supplies geometry, articulation and frames. It does not model axis drives, spindle motor, control software, door interlocks,
emergency-stop latching, coolant, chips, cutting, or the tool arm's drop and tool handover between magazine, arm and spindle.
