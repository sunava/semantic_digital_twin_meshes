# Fire Hose Reel Cabinet

Fire hose reel for a wall. Turn the latch, open the door, swing the reel out, open the valve and take the nozzle from its
holder. The window in the door shows that the reel is in place.

Original concept model by Haneesh Mekala.
Typology drawn from a published fire hose cabinet datasheet; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (door open, reel swung out, valve lever and nozzle collar turned, nozzle pulled forward), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_fire_hose_reel_cabinet.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge centre;
the back face at y = 0 lies on the wall.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part, so the cabinet, the window frame and the gap around the reel stay open.
Masses/inertias are approximate model parameters (about 39 kg with the reel and hose), not manufacturer specifications.

The reel hangs on the swing arm, so it moves out with the arm and still turns freely. All joints are independent: the door can
move while the latch is closed, so turn the latch first. The arm and the nozzle need the door open; behind a closed door they
hit it. The valve lever hangs down when closed and lies along the pipe when open.
The hose is modelled as a fixed roll: it does not unwind, and the nozzle is not joined to it.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 640 x 250 x 680, 644 x 282 with hinges and handle | changed by us (reference 630 x 610 x 245, as listed) |
| Reel discs | Ø500 | reference |
| Reel width | 153 | chosen by us |
| Swing arm | hinge 285 left of centre, turns 1.57 rad | chosen by us |
| Door | 640 x 680 x 18 | chosen by us |
| Window | 420 x 470 | chosen by us |
| Sheet thickness | 1.5 | changed by us (reference 1) |
| Valve lever | 90 long, quarter turn | chosen by us |
| Nozzle | 215 long, pulls out 150 | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Cabinet height | 610 | 680 | proportion, +11 %; makes room for the nozzle and valve below the reel |
| Door | partly closed door with a small lock | steel frame with a large clear window | module split |
| Door opener | small easy-open lock | turn latch and bar handle | mechanism style; gives a gripper something to hold |
| Swing arm | arm with two joints | arm with one hinge | mechanism style; the reel swings straight out |
| Water valve | screw-down seat valve | quarter-turn lever | mechanism style; a robot can see if it is open |
| Colour | red | light orange, white reel discs | material; the collection has no red |
| Reel discs | Ø500 | same | kept: standard reel size |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `fire_hose_reel_cabinet_door_joint` | revolute, 0 to 1.92 rad; opens on hinges at the right edge | 1.400 |
| `fire_hose_reel_cabinet_latch_joint` | revolute, 0 to 1.57 rad; turns clockwise seen from the front | 1.570 |
| `fire_hose_reel_cabinet_swing_arm_joint` | revolute, 0 to 1.57 rad; swings the reel out on hinges at the left | 1.400 |
| `fire_hose_reel_cabinet_reel_joint` | continuous, no stops; turns freely on the arm | 0.000 |
| `fire_hose_reel_cabinet_valve_lever_joint` | revolute, 0 to 1.57 rad; down is closed, along the pipe is open | 1.400 |
| `fire_hose_reel_cabinet_nozzle_joint` | prismatic, 0 to 0.15 m; pulls forward out of its holder | 0.120 |
| `fire_hose_reel_cabinet_nozzle_collar_joint` | revolute, 0 to 1.57 rad; turns on the nozzle to choose closed, spray or jet | 1.570 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `fire_hose_reel_cabinet_wall_anchor` | `fire_hose_reel_cabinet_body` | wall_mount |
| `fire_hose_reel_cabinet_water_inlet` | `fire_hose_reel_cabinet_body` | tool_attachment |
| `fire_hose_reel_cabinet_cabinet_volume` | `fire_hose_reel_cabinet_body` | container_volume |
| `fire_hose_reel_cabinet_door_grip` | `fire_hose_reel_cabinet_door` | grasp |
| `fire_hose_reel_cabinet_latch_control` | `fire_hose_reel_cabinet_latch` | control |
| `fire_hose_reel_cabinet_reel_grip` | `fire_hose_reel_cabinet_reel` | grasp |
| `fire_hose_reel_cabinet_valve_lever_control` | `fire_hose_reel_cabinet_valve_lever` | control |
| `fire_hose_reel_cabinet_nozzle_grip` | `fire_hose_reel_cabinet_nozzle` | grasp |
| `fire_hose_reel_cabinet_nozzle_outlet` | `fire_hose_reel_cabinet_nozzle` | tool_attachment |
| `fire_hose_reel_cabinet_nozzle_collar_control` | `fire_hose_reel_cabinet_nozzle_collar` | control |

`fire_hose_reel_cabinet_reel_grip` is the orange knob on the front disc: use it to swing the reel out and to turn it.
`fire_hose_reel_cabinet_nozzle_outlet` has Z pointing along the water jet.

The URDF supplies geometry, articulation and frames. It does not model water, pressure, a hose that bends or unwinds, the feed
hose from the valve to the reel, the reel brake or wall-fixing strength.
