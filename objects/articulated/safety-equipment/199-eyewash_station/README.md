# Eyewash Station

Plumbed-in emergency eye and face wash on a wall bracket. Push the large plate on the right to start the water; the covers
flip off the two nozzles and the water drains through the bowl.

Original concept model by Haneesh Mekala.
Typology drawn from a published eyewash datasheet; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (push plate pushed back, both nozzle covers open, water running), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_eyewash_station.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at the back-bottom edge, centred on the wall
bracket; the back face at y = 0 lies on the wall. The lowest point is the drain trap.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part and a ring of tilted boxes for the bowl wall, so the bowl stays open.
Masses/inertias are approximate model parameters (about 4.8 kg in total; the reference weighs 4 kg), not manufacturer specifications.

The joints are independent: pushing the plate does not open the covers. On the real product the water jets lift them, so move
the cover joints together with the plate to mimic that.
The water exists only in `model.blend` and the open render: it grows from nothing at frame 1 to full flow at frame 60. It is
not in the URDF or the GLB files, so a simulator has to add its own.
The nozzles sit 250 mm above the origin. The reference asks for nozzles 838 to 1143 mm above the floor, so mount the origin
between 588 and 893 mm high.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 393 x 388 x 300 | changed by us (reference 429 x 400 x 295) |
| Wall to nozzles | 245 | changed by us (reference 275) |
| Bowl | Ø280, 286 with the rim, 60 deep | chosen by us |
| Nozzle spacing | 120 | chosen by us |
| Spray heads | Ø34, seven holes, tilted 0.2 rad inward | chosen by us |
| Water jets | 85 above the nozzles | chosen by us (reference: at most 203) |
| Nozzle covers | Ø39, open 2.0 rad (115°) | chosen by us |
| Push plate | 100 x 105 | chosen by us |
| Push plate travel | 0.9 rad (52°) | chosen by us |
| Nozzle height above the floor | 838 to 1143 | reference (mounting rule) |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Outline | 429 wide, wall to nozzles 275 | 393 wide, wall to nozzles 245 | proportion, -8 % and -11 % |
| Bowl | rounded bowl | straight-sided cone with a rolled rim | profile |
| Push plate | tilted plate with a printed hand symbol | plain upright orange plate | edges and details |
| Drain | curved trap and pipe fittings | plain round trap with a straight pipe to the wall | edges and details |
| Nozzles | slim spray heads, one flow control | curved tap arms with hex nuts and flared spray heads | profile |
| Nozzle covers | loose dust covers lifted by the water | covers on a hinge with an orange lift tab | mechanism style; the covers stay attached |
| Wall sign | separate sign included | left out | module split |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `eyewash_station_push_plate_joint` | revolute, 0 to 0.9 rad; pushes back toward the wall to open the water | 0.800 |
| `eyewash_station_left_nozzle_cover_joint` | revolute, 0 to 2 rad; flips up from the front edge | 1.900 |
| `eyewash_station_right_nozzle_cover_joint` | revolute, 0 to 2 rad; flips up from the front edge | 1.900 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `eyewash_station_wall_anchor` | `eyewash_station_body` | wall_mount |
| `eyewash_station_water_inlet` | `eyewash_station_body` | tool_attachment |
| `eyewash_station_drain_outlet` | `eyewash_station_body` | tool_attachment |
| `eyewash_station_bowl_volume` | `eyewash_station_body` | container_volume |
| `eyewash_station_push_plate_contact` | `eyewash_station_push_plate` | control |
| `eyewash_station_left_cover_grip` | `eyewash_station_left_nozzle_cover` | grasp |
| `eyewash_station_right_cover_grip` | `eyewash_station_right_nozzle_cover` | grasp |

`eyewash_station_water_inlet` and `eyewash_station_drain_outlet` lie on the wall plane, where the building's pipes connect.

The URDF supplies geometry, articulation and frames. It does not model water, flow control, the stay-open valve, drainage
or wall-fixing strength.
