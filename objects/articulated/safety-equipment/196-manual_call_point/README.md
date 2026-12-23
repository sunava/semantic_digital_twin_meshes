# Manual Fire Alarm Call Point

Surface-mounted call point: lift the clear cover, press the middle of the white panel to raise the alarm, and turn the key
below it to reset the panel.

Original concept model by Haneesh Mekala.
Typology drawn from published call point and cover datasheets; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (cover lifted, panel pressed in, key turned), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_manual_call_point.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge centre;
the back face at y = 0 lies on the wall.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part, so the window in front of the press element stays open behind the cover.
Masses/inertias are approximate model parameters, not manufacturer specifications.

The joints are independent: turning the key does not push the panel back out. To mimic a reset, move the key to 1.57 and the
press element to 0. The key can be reached with the cover closed.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Housing | 95 x 100 x 49 deep, 60 with the key | changed by us (reference 90 x 90 x 63) |
| Window | 66 x 48 | chosen by us |
| Press element | 64 x 45 x 3 | chosen by us |
| Press stroke | 4 | chosen by us |
| Clear cover | 80 x 60 x 2.5, hinged at the top | chosen by us (the cover reference gives no size) |
| Lift tab | 28 x 10 | chosen by us |
| Reset key | 12 x 12 bow, turns 1.57 rad | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Housing outline | 90 x 90 square | 95 x 100 upright | proportion, +6 % and +11 %; makes room for the key below the window |
| Front | sculpted front with a recessed window and printed symbol | plain recessed face inside a raised rim | profile |
| Corners | radius not given | 6 mm radius | edges and details |
| Reset key | loose key put into the front | key stays in the lock | mechanism style; gives the robot a fixed control |
| Cover | separate clip-on accessory | built in, with an orange lift tab | module split |
| Colour | red | light orange body, orange controls | material; the collection has no red |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `manual_call_point_press_element_joint` | prismatic, 0 to 0.004 m; presses in to raise the alarm | 0.004 |
| `manual_call_point_cover_joint` | revolute, 0 to 1.57 rad; lifts up and out from the top edge | 1.200 |
| `manual_call_point_reset_key_joint` | revolute, 0 to 1.57 rad; turns clockwise seen from the front | 1.570 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `manual_call_point_wall_anchor` | `manual_call_point_body` | wall_mount |
| `manual_call_point_press_contact` | `manual_call_point_press_element` | control |
| `manual_call_point_cover_grip` | `manual_call_point_cover` | grasp |
| `manual_call_point_reset_key_grip` | `manual_call_point_reset_key` | control |

`manual_call_point_press_contact` lies on the orange disc. With the cover closed it is behind the clear panel, so lift the cover
first.

The URDF supplies geometry, articulation and frames. It does not model the alarm circuit, the switch, the latch that holds the
pressed panel, the key's link to the panel or the light.
