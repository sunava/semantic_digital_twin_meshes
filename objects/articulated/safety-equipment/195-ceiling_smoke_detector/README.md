# Ceiling Smoke Detector

Wired-type optical smoke detector that hangs from a ceiling. The base stays on the ceiling; a short twist unlocks the
detector head, which then drops straight down. Smoke enters through a ring of vents around a dark chamber.

Original concept model by Haneesh Mekala.
Typology drawn from a published detector datasheet; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (head twisted loose and lowered 60 mm), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_ceiling_smoke_detector.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the centre of the ceiling mounting face:
the model hangs below it, toward negative Z, so place the origin on the ceiling.
Use a unique URDF parser prefix for each instance.
Collision uses cylinders for the discs and one box per vent rib and grip, so the vents stay open.
Masses/inertias are approximate model parameters, not manufacturer specifications.

The locking ring and the head form a chain: the ring turns in the base and carries the head with it, then the head slides
down. The joints are independent, so lower the head only after the ring has reached its full twist, as on a real detector.
To remove or replace the head completely, detach it from the ring at the end of the slide.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Diameter | Ø100, 105 across the grips | reference (Ø100); grips chosen by us |
| Overall height with base | 50 | changed by us (reference 39) |
| Base | Ø96 x 10 | chosen by us |
| Locking ring | Ø88 x 4 | chosen by us |
| Cap below the vents | Ø76 x 4 | chosen by us |
| Vents | 16 openings, 12 high | chosen by us |
| Twist to unlock | 0.35 rad (20°) | chosen by us |
| Drop | 80 | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Overall height | 39 | 50 | proportion; taller vent ring that a camera can see |
| Vents | a few wide windows in a rounded housing | 16 upright ribs around an exposed dark chamber | edges and details |
| Head outline | smooth round head | flat rim, sloped shoulder and separate cap | profile |
| Grip | plain rim | three raised orange finger grips at 120° | mechanism style; shows where a gripper holds |
| Status light | two lights | one light on the cap | layout |
| Diameter | Ø100 | Ø100 | kept: common detector size |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `ceiling_smoke_detector_bayonet_ring_joint` | revolute, 0 to 0.35 rad; twists the head loose, clockwise seen from above | 0.350 |
| `ceiling_smoke_detector_head_joint` | prismatic, 0 to 0.08 m; drops straight down after the twist | 0.060 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `ceiling_smoke_detector_ceiling_anchor` | `ceiling_smoke_detector_body` | wall_mount |
| `ceiling_smoke_detector_head_seat` | `ceiling_smoke_detector_bayonet_ring` | tool_attachment |
| `ceiling_smoke_detector_head_grip` | `ceiling_smoke_detector_head` | grasp |
| `ceiling_smoke_detector_test_point` | `ceiling_smoke_detector_head` | tool_attachment |

`ceiling_smoke_detector_test_point` lies under the cap with Z pointing down, where a test tool is held against the detector.
`ceiling_smoke_detector_head_seat` marks where a replacement head docks.

The URDF supplies geometry, articulation and frames. It does not model smoke sensing, the alarm, wiring, the status light
or the force of the locking contacts.
