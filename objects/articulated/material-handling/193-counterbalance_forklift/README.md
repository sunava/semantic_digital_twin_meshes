# Counterbalance Forklift, 2.5 t

Electric four-wheel counterbalance truck of the 2.5 t class. A two-stage mast tilts and lifts the fork carriage by 3 m, both
forks slide sideways on the carriage, and the rear wheels steer. The forks enter Euro pallet #186 from all four sides.

Original concept model by Haneesh Mekala.
Typology drawn from a published truck datasheet; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (mast tilted back and part raised, forks spread, rear wheels steered), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_counterbalance_forklift.py` rebuilds the model files and renders in this folder.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the overall footprint including the forks.
Use a unique URDF parser prefix for each instance.
Collision uses boxes and cylinders per part, so the cab, the mast window, the wheel spaces and the gap between the forks stay
open.
Masses/inertias are approximate model parameters (about 4.4 t in total; the reference truck weighs 4.7 t with battery),
not manufacturer specifications.

The mast is a chain: tilt, then inner mast, then fork carriage, then forks, so each part rides on the one before it. The lift is
the sum of the two 1.5 m stages. All joints are independent: the steering wheel, levers and pedals do not drive the truck.
With the forks at rest height, tilting the mast forward pushes the fork tips into the floor: raise the carriage first.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Capacity class | 2.5 t at 500 load centre | reference |
| Mast tilt, forward / back | 5° / 8° | reference |
| Fork face to front axle | 420 | reference |
| Ground clearance | 120 | reference |
| Overall | 1196 x 3350 x 2150 | changed by us (reference 1179 x 3324 x 2181) |
| Length to fork face | 2200 | changed by us (reference 2320) |
| Wheelbase | 1550 | changed by us (reference 1652) |
| Forks, thickness x width x length | 45 x 100 x 1150 | changed by us (reference 53 x 108 x 1004) |
| Lift | 3000, two stages of 1500 | changed by us (reference 3030) |
| Fork carriage width | 1100 | changed by us (reference 1150) |
| Seat height | 1070 | changed by us (reference 1102) |
| Track, front / rear | 960 / 900 | changed by us (reference 972 / 900) |
| Tyres, front / rear | Ø580 x 220 / Ø450 x 190 | chosen by us, near the reference tyre sizes |
| Fork spacing at rest, centre to centre | 372, each fork slides out 250 | chosen by us from pallet #186 |
| Fork height at rest | 35 to 80 above the floor | chosen by us from pallet #186 |
| Rear steering angle | 1.30 rad each way | chosen by us |
| Mast sections, guard tube, load backrest, cab parts | Ø56 guard tube, 1230 high backrest | chosen by us |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Forks | 1004 long, 53 x 108 | 1150 long, 45 x 100 | proportion; supports a 1200 long pallet along its length |
| Wheelbase and body | 1652, 2320 to fork face | 1550, 2200 to fork face | proportion, -6 % and -5 %; shorter body offsets the longer forks |
| Mast tilt | tilt cylinders at the overhead guard | mast pivots at its foot, no visible tilt cylinders | mechanism style |
| Overhead guard | shaped profile frame | four round tubes with a flat slatted roof | profile |
| Body | rounded, sculpted panels | plain battery box and a separate block counterweight | edges and details |
| Hydraulic controls | armrest controls | two upright levers on the armrest | mechanism style |
| Fork entry | - | fits the 227.5 x 100 and 382.5 x 78 openings of #186 | kept: interface with the Euro pallet |
| Tilt angles, ground clearance | 5° / 8°, 120 | same | kept: working range |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `counterbalance_forklift_mast_joint` | revolute, -0.0873 to 0.1396 rad; negative tilts forward, positive tilts back | 0.100 |
| `counterbalance_forklift_inner_mast_joint` | prismatic, 0 to 1.5 m; first lift stage, up along the mast | 0.900 |
| `counterbalance_forklift_fork_carriage_joint` | prismatic, 0 to 1.5 m; second lift stage, up along the inner mast | 0.900 |
| `counterbalance_forklift_left_fork_joint` | prismatic, 0 to 0.25 m; slides outward on the carriage | 0.120 |
| `counterbalance_forklift_right_fork_joint` | prismatic, 0 to 0.25 m; slides outward on the carriage | 0.120 |
| `counterbalance_forklift_front_left_wheel_joint` | continuous, no stops; drive wheel | 0.000 |
| `counterbalance_forklift_front_right_wheel_joint` | continuous, no stops; drive wheel | 0.000 |
| `counterbalance_forklift_rear_left_steer_joint` | revolute, -1.3 to 1.3 rad; steering knuckle | 0.500 |
| `counterbalance_forklift_rear_right_steer_joint` | revolute, -1.3 to 1.3 rad; steering knuckle | 0.500 |
| `counterbalance_forklift_rear_left_wheel_joint` | continuous, no stops; rolls in its knuckle | 0.000 |
| `counterbalance_forklift_rear_right_wheel_joint` | continuous, no stops; rolls in its knuckle | 0.000 |
| `counterbalance_forklift_steering_wheel_joint` | continuous, no stops; turns on the tilted column | 0.800 |
| `counterbalance_forklift_lift_lever_joint` | revolute, -0.3 to 0.3 rad; push or pull | 0.250 |
| `counterbalance_forklift_tilt_lever_joint` | revolute, -0.3 to 0.3 rad; push or pull | 0.250 |
| `counterbalance_forklift_accelerator_pedal_joint` | revolute, 0 to 0.35 rad; press | 0.300 |
| `counterbalance_forklift_brake_pedal_joint` | revolute, 0 to 0.35 rad; press | 0.300 |
| `counterbalance_forklift_emergency_stop_button_joint` | prismatic, 0 to 0.006 m; press, on the driver's side of the front cowl | 0.006 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `counterbalance_forklift_seat_surface` | `counterbalance_forklift_body` | place_surface |
| `counterbalance_forklift_entry_grab_grip` | `counterbalance_forklift_body` | grasp |
| `counterbalance_forklift_tow_coupling` | `counterbalance_forklift_body` | tool_attachment |
| `counterbalance_forklift_tether_anchor` | `counterbalance_forklift_body` | wall_mount |
| `counterbalance_forklift_fork_surface` | `counterbalance_forklift_fork_carriage` | place_surface |
| `counterbalance_forklift_pallet_position` | `counterbalance_forklift_fork_carriage` | place_surface |
| `counterbalance_forklift_left_fork_pin_grip` | `counterbalance_forklift_left_fork` | grasp |
| `counterbalance_forklift_right_fork_pin_grip` | `counterbalance_forklift_right_fork` | grasp |
| `counterbalance_forklift_steering_wheel_knob_grip` | `counterbalance_forklift_steering_wheel` | grasp |
| `counterbalance_forklift_lift_lever_grip` | `counterbalance_forklift_lift_lever` | control |
| `counterbalance_forklift_tilt_lever_grip` | `counterbalance_forklift_tilt_lever` | control |
| `counterbalance_forklift_accelerator_pedal_contact` | `counterbalance_forklift_accelerator_pedal` | control |
| `counterbalance_forklift_brake_pedal_contact` | `counterbalance_forklift_brake_pedal` | control |
| `counterbalance_forklift_emergency_stop_button_contact` | `counterbalance_forklift_emergency_stop_button` | control |

`counterbalance_forklift_pallet_position` rides on the fork carriage and is where the origin of a Euro pallet (#186) goes when
the forks carry it lengthwise against the fork face. It lies 20 mm below the floor at rest, so raise the carriage by at least
20 mm before attaching a pallet there. To pick a pallet up from the floor, place its centre 1125 mm in front of the truck's origin.

The URDF supplies geometry, articulation and frames. It does not model drive, brakes, hydraulics, lift chains, tilt cylinders,
the link between steering wheel and rear wheels, battery, load capacity, stability or tip-over behaviour.
