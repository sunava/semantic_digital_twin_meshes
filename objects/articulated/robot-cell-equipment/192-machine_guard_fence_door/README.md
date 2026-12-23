# Machine Guard Fence with Door

Free-standing section of machine guarding: four bolted-down posts carry two fixed wire mesh panels with a hinged door
between them. A lever on both sides of the door draws the slide bolt, so the door also opens from inside.

Original concept model by Haneesh Mekala.
Typology drawn from a published machine-guarding guide; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (lever pressed, bolt drawn, door open outward), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_machine_guard_fence_door.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, midway along the fence on the post centre line.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part and one 6 mm sheet per mesh field: the 20 mm mesh openings are not modelled
as gaps in collision. The door opening is clear when the door is open.
Masses/inertias are approximate model parameters (about 89 kg in total; tubes use reduced effective densities), not
manufacturer specifications.

The hazard is behind the fence (+Y) and the door swings outward to the front (-Y). Joints are independent: draw the latch
bolt before opening the door, or it meets the keeper on the post, as on a real fence.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Panel and door leaf height | 2200 | reference |
| Posts | 60 x 40 | reference |
| Mesh opening | 20 x 100 | reference |
| Mesh wire | Ø3 | reference |
| Panel frame tube | 25 x 20 | changed by us (reference 30 x 20 or 19 x 19) |
| Overall | 3300 x 161 x 2300 | chosen by us |
| Panel and leaf width | 1000, in 1020 wide bays | chosen by us |
| Floor gap | 100 | chosen by us |
| Kick plate | 300 high, 1.5 thick | chosen by us |
| Post base plate | 60 x 140 x 8 | chosen by us |
| Lock case / lever height | 90 x 40 x 180 / 1005 above the floor | chosen by us |
| Slide bolt | Ø12 x 90, 45 stroke | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Panel frame | 30 x 20 or 19 x 19 tube | 25 x 20 tube | profile |
| Door infill | mesh or full steel sheet | mesh above a 300 high steel kick plate | material mix; protects the mesh where carts and feet hit it |
| Door lock | safety lock prepared for a switch | slide bolt and post keeper, lever on both sides | mechanism style; the bolt is a visible, movable part |
| Panel fixing | bracket system with captive bolts | plain steel clips | simplified detail |
| Panel height, post section, mesh | 2200, 60 x 40, 20 x 100 | same | kept: interface with other fence bays and safety distances |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `machine_guard_fence_door_door_joint` | revolute, 0 to 1.92 rad; swings outward, hinge on the left post | 1.400 |
| `machine_guard_fence_door_door_lever_joint` | revolute, 0 to 0.78 rad; press down, on both sides of the door | 0.700 |
| `machine_guard_fence_door_latch_bolt_joint` | prismatic, 0 to 0.045 m; draws back into the lock case | 0.045 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `machine_guard_fence_door_left_connection` | `machine_guard_fence_door_body` | tool_attachment |
| `machine_guard_fence_door_right_connection` | `machine_guard_fence_door_body` | tool_attachment |
| `machine_guard_fence_door_floor_anchor` | `machine_guard_fence_door_body` | wall_mount |
| `machine_guard_fence_door_door_pull_grip` | `machine_guard_fence_door_door` | grasp |
| `machine_guard_fence_door_door_lever_press` | `machine_guard_fence_door_door_lever` | control |
| `machine_guard_fence_door_door_lever_inside_press` | `machine_guard_fence_door_door_lever` | control |

`machine_guard_fence_door_left_connection` and `machine_guard_fence_door_right_connection` lie on the outer faces of the end
posts at floor level, X pointing away from the fence: attach the next fence section there.

The URDF supplies geometry, articulation and frames. It does not model the interlock switch or guard locking, the link between
lever and bolt, floor anchors, impact resistance or safety distances to the hazard.
