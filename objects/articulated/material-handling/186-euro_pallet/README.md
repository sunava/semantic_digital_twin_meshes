# Euro Pallet, Empty

Empty 1200 x 800 x 144 mm four-way block pallet: five top boards on three cross boards, nine blocks and three bottom boards, with open fork pockets on all four sides.

Original concept model by Haneesh Mekala.
Typology drawn from the published Euro pallet specification; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows rest at frame 1,
the same pose at frame 60 (the pallet has no moving parts), and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_euro_pallet.py` rebuilds every file in this folder from the reference dimensions.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the footprint; the 800 mm side faces the front.
Use a unique URDF parser prefix for each instance.
Collision uses one box per board and block (20 boxes), so all four fork openings stay open.
Mass is set to the reference weight of about 25 kg, spread over the board and block volumes; inertia is approximate.

## Reference dimensions

| Part | Count | Size (mm) |
| --- | --- | --- |
| Top boards | 3 + 2 | 1200 x 145 x 22 and 1200 x 100 x 22 |
| Cross (stringer) boards | 3 | 800 x 145 x 22 |
| Blocks | 6 + 3 | 145 x 100 x 78 and 145 x 145 x 78 |
| Bottom boards | 2 + 1 | 1200 x 100 x 22 and 1200 x 145 x 22 |
| Fork openings, 800 mm sides | 2 per side | 227.5 wide x 100 high, from the floor |
| Fork openings, 1200 mm sides | 2 per side | 382.5 wide x 78 high, above the bottom boards |

## Moving parts

The body is a single rigid link; the object has no moving parts, so the rest and inspection renders are the same.

| Joint | Motion | Inspection position |
| --- | --- | --- |
| none | - | - |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `euro_pallet_top_surface` | `euro_pallet_body` | place_surface |
| `euro_pallet_front_fork_entry` | `euro_pallet_body` | grasp |
| `euro_pallet_back_fork_entry` | `euro_pallet_body` | grasp |
| `euro_pallet_left_fork_entry` | `euro_pallet_body` | grasp |
| `euro_pallet_right_fork_entry` | `euro_pallet_body` | grasp |

Each fork-entry frame sits at the middle of its side, halfway up the opening, with X pointing into the pallet: a pair of forks centred on it passes through both pockets.

The URDF supplies geometry and frames. It does not model wood flex, nails, load ratings (1,500 kg safe working load on the reference pallet), breakage or the official marking stamps.
