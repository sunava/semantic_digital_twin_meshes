# Pallet Rack Bay, Three Levels

Single pallet-rack bay for nine Euro pallets: two upright frames, two beam levels and the floor level, three pallets per level stored along the depth.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. The rack has no moving parts, so its timeline shows how it is used:
frame 1 is the empty rack, frame 60 shows nine example loads (#163 Palletised Carton Load) on the pallet positions,
and frame 120 is empty again. The example loads live only in the `example_loads_163` collection of the `.blend`
and in `renders/open.webp`; `model.urdf` and `assets/` hold the empty rack.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_pallet_rack_bay_three_levels.py` rebuilds every file in this folder from the reference dimensions.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the footprint.
Use a unique URDF parser prefix for each instance.
Collision uses one box per upright, foot plate, brace, beam and beam connector (32 boxes), so every pallet position stays open.
Masses/inertias are approximate model parameters from primitive volumes and typical densities (hollow steel profiles as an
equivalent 1,900 kg/m³, solid steel foot plates 7,850 kg/m³), not manufacturer specifications.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Overall | 2850 x 1100 x 3600 | catalogue (clear bay width 2700 + two 75 mm uprights, frame depth 1100, frame height 3600) |
| Storage levels | 3, including the floor | catalogue |
| Beam levels | beam tops at 1600 and 3100 (lower compartment 1500, second 1400) | catalogue lower compartment height; second ours, within the 200 mm rule |
| Beams | 2700 x 40 x 100 (CE 100/40, 2500 kg per pair) | catalogue |
| Uprights | 75 wide x 70 deep | width catalogue, depth chosen by us |
| Pallet positions | 3 per level, 800 wide, 75 mm gaps; 1200 deep, 50 mm overhang front and back | catalogue pallet and rack depth; gaps common practice |
| Braces, foot plates, connectors | 25 section; 120 x 120 x 8 | chosen by us |

The catalogue rates this configuration for pallets up to 800 kg; one #163 load is about 121 kg.

## Moving parts

The body is a single rigid link; the object has no moving parts.

| Joint | Motion | Inspection position |
| --- | --- | --- |
| none | - | - |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `pallet_rack_bay_three_levels_pallet_position_1a` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_1b` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_1c` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_2a` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_2b` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_2c` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_3a` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_3b` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_pallet_position_3c` | `pallet_rack_bay_three_levels_body` | place_surface |
| `pallet_rack_bay_three_levels_wall_anchor` | `pallet_rack_bay_three_levels_body` | wall_mount |

Level 1 is the floor, level 3 the top beams; a, b, c run from left to right seen from the front.
Each pallet-position frame sits on the surface the pallet stands on, at the centre of the pallet footprint, Z up.
Any object whose origin is at floor level and the centre of its footprint (as #163 and #186 are) can be placed
on a frame directly: put the object's origin on the frame.

The URDF supplies geometry and frames. It does not model beam deflection, load ratings, floor anchors,
the 50 mm hole pattern, safety accessories (collision guards, mesh back panels) or rack-line connections to further bays.
