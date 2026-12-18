# Hand Pallet Truck, Loaded

The #144 hand pallet truck carrying one #163 palletised carton load on its forks: pumping the drawbar lifts the forks and the load with them.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (forks and load raised, drawbar tilted, release lever pulled), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_hand_pallet_truck_loaded.py` composes this folder from #144 and #163 (nothing is modelled anew).
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the truck's footprint, as in #144.
Use a unique URDF parser prefix for each instance.
The load link `hand_pallet_truck_loaded_load_body` hangs from `hand_pallet_truck_loaded_forks` by the fixed joint `hand_pallet_truck_loaded_load_joint`
at (0, 0.155, 0) in the forks frame, centred on #144's fork surface, so it rides the fork lift. At rest the pallet stands on the floor.
Collision is #144's (boxes per fork channel and plate, cylinders per wheel, roller, column and handle) plus #163's two boxes (pallet and carton load).
Masses/inertias are approximate model parameters copied from #144 and #163 (about 231 kg together), not specifications.

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `hand_pallet_truck_loaded_forks_joint` | prismatic | 0.11 |
| `hand_pallet_truck_loaded_drawbar_joint` | revolute | 1 |
| `hand_pallet_truck_loaded_release_lever_joint` | revolute | 0.45 |
| `hand_pallet_truck_loaded_left_steer_wheel_joint` | continuous | 0 |
| `hand_pallet_truck_loaded_right_steer_wheel_joint` | continuous | 0 |
| `hand_pallet_truck_loaded_left_load_roller_joint` | continuous | 0 |
| `hand_pallet_truck_loaded_right_load_roller_joint` | continuous | 0 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `hand_pallet_truck_loaded_tether_anchor` | `hand_pallet_truck_loaded_body` | wall_mount |
| `hand_pallet_truck_loaded_fork_surface` | `hand_pallet_truck_loaded_forks` | place_surface |
| `hand_pallet_truck_loaded_handle_grip` | `hand_pallet_truck_loaded_drawbar` | grasp |
| `hand_pallet_truck_loaded_release_lever_tip` | `hand_pallet_truck_loaded_release_lever` | control |
| `hand_pallet_truck_loaded_load_load_top_surface` | `hand_pallet_truck_loaded_load_body` | place_surface |
| `hand_pallet_truck_loaded_load_stack_anchor` | `hand_pallet_truck_loaded_load_body` | wall_mount |
| `hand_pallet_truck_loaded_load_front_fork_pocket_grip` | `hand_pallet_truck_loaded_load_body` | grasp |
| `hand_pallet_truck_loaded_load_back_fork_pocket_grip` | `hand_pallet_truck_loaded_load_body` | grasp |

The URDF supplies geometry, articulation and frames. It does not model the hydraulic pump and valve, steering rotation of the wheel unit,
the load-roller linkage, braking, load ratings, or the load sliding on the forks (it is fixed to them).
