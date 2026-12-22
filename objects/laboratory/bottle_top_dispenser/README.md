# Bottle-Top Dispenser

Hand-operated piston dispenser on a one-litre glass bottle; the head lifts to draw liquid, a slider sets 10 to 100 ml, the nozzle bends, and the whole dispenser comes off the bottle.

Concept model by Yannick Schröder, with the LLG-uniTOPDISPENS 2, 10–100 ml as its reference.
Its shape was measured in a photo of a real one and compared with the product photo and the manual of the maker.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows rest at frame 1,
an inspection pose at frame 60, and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (scale and slider) toward negative Y, nozzle toward negative X. Origin at floor level, centre of the bottle.
Use a unique URDF parser prefix for each instance.
Size: 220 × 101 × 539 mm with the head down. The bottle is the one of `laboratory_bottle` (#175) without its cap.
The outside was measured in a photo of a real dispenser and is accurate to about 1 mm. The parts inside the sleeve and the block, the intake tube and the joint limits of nozzle and strap are estimates.
Collision uses rings of boxes for the bottle, adapter, glass cylinder and sleeve, so the bottle, its neck and the inside of the sleeve stay hollow.
Masses/inertias are approximate model parameters (bottle 504 g, dispenser 688 g, both empty), not manufacturer specifications.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `bottle_top_dispenser_adapter_joint` | floating | free | on the bottle | loose dispenser, screwed onto the bottle at the origin |
| `bottle_top_dispenser_valve_block_joint` | continuous | unlimited | 0 | swivels the dispenser on its adapter |
| `bottle_top_dispenser_piston_head_joint` | prismatic | 0 to 0.122 | 0.0732 | lifts the piston to draw liquid, pushes it down to dispense |
| `bottle_top_dispenser_sleeve_joint` | continuous | unlimited | 0 | turns the sleeve with the scale on the glass cylinder |
| `bottle_top_dispenser_volume_slider_joint` | prismatic | 0 to 0.1098 | 0.061 | slides down to set a larger volume |
| `bottle_top_dispenser_volume_lock_joint` | revolute | 0 to 3.1416 | 0 | 0 locks the slider, 3.14 releases it |
| `bottle_top_dispenser_recirculation_valve_joint` | revolute | 0 to 1.5708 | 1.5708 | 0 dispenses, 1.57 returns the liquid to the bottle |
| `bottle_top_dispenser_nozzle_bend_1_joint` | revolute | -0.06 to 0.3142 | 0.12 | follows `nozzle` (mimic) |
| `bottle_top_dispenser_nozzle_bend_2_joint` | revolute | -0.06 to 0.3142 | 0.12 | follows `nozzle` (mimic) |
| `bottle_top_dispenser_nozzle_bend_3_joint` | revolute | -0.06 to 0.3142 | 0.12 | follows `nozzle` (mimic) |
| `bottle_top_dispenser_nozzle_bend_4_joint` | revolute | -0.06 to 0.3142 | 0.12 | follows `nozzle` (mimic) |
| `bottle_top_dispenser_nozzle_joint` | revolute | -0.06 to 0.3142 | 0.12 | bends the nozzle; at 0.314 it is straight |
| `bottle_top_dispenser_cap_strap_1_joint` | revolute | 0 to 0.8657 | 0.8657 | 0 holds the closure cap at the outlet, 0.866 lets the strap hang down |
| `bottle_top_dispenser_cap_strap_2_joint` | revolute | -0.855228 to 0 | -0.855228 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_3_joint` | revolute | -0.249587 to 0 | -0.249587 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_4_joint` | revolute | -0.109958 to 0 | -0.109958 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_5_joint` | revolute | -0.008727 to 0 | -0.008727 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_6_joint` | revolute | 0 to 0.027926 | 0.027926 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_7_joint` | revolute | 0 to 0.029671 | 0.029671 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_cap_strap_8_joint` | revolute | -0.010472 to 0 | -0.010472 | follows `cap_strap_1` (mimic) |
| `bottle_top_dispenser_nozzle_cap_joint` | revolute | -0.9 to 0.5 | -0.3665 | turns the closure cap at the end of its strap |

## Dosing

The bore of the glass cylinder is 32.3 mm, so the head rises 1.2204 mm per millilitre. The scale goes from 10 to 100 ml in steps of 2 ml.

| Quantity | Formula |
| --- | --- |
| Set volume in ml | 10 + slider position / 0.0012204 |
| Drawn volume in ml | head position / 0.0012204 |
| Highest head position for a set volume | slider position + 0.0122 |

On the real dispenser a tab of the slider meets a stop ring at the set volume. The URDF joint limits do not depend on each other, so a controller has to keep the head below the highest position in the table. In a physics simulation the collision shapes do not include this stop. The inspection pose shows 60 ml set and drawn.

## Nozzle and closure cap

The clear outlet tube lies on a notched strip. It bends at five joints, which move together through `<mimic>` elements; only `bottle_top_dispenser_nozzle_joint` has to be set.
The strap of the closure cap is a chain of eight pieces, which also move together: only `bottle_top_dispenser_cap_strap_1_joint` has to be set. The cap has its own joint.
At first the end of the strap moves straight down, off the outlet. To keep the cap level on the way, turn it by 0.36 × the position of `bottle_top_dispenser_cap_strap_1_joint`. The cap is off after 0.2. Take it off before bending the nozzle.

## Taking the dispenser off

The dispenser is a loose body: the joint of its adapter is of the type `floating`, so it can be lifted out of the bottle and put on another one with the same 45 mm neck. The intake tube reaches 0.213 below the rim.
A program that has no `floating` joints must attach the adapter at `bottle_top_dispenser_bottle_neck`.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `bottle_top_dispenser_bottle_volume` | `bottle_top_dispenser_body` | container_volume |
| `bottle_top_dispenser_bottle_grip` | `bottle_top_dispenser_body` | grasp |
| `bottle_top_dispenser_neck_adapter` | `bottle_top_dispenser_adapter` | tool_attachment |
| `bottle_top_dispenser_bottle_neck` | `bottle_top_dispenser_body` | tool_attachment |
| `bottle_top_dispenser_head_grip` | `bottle_top_dispenser_sleeve` | grasp |
| `bottle_top_dispenser_volume_slider_pad` | `bottle_top_dispenser_volume_slider` | control |
| `bottle_top_dispenser_volume_lock_tip` | `bottle_top_dispenser_volume_lock` | control |
| `bottle_top_dispenser_recirculation_valve_tip` | `bottle_top_dispenser_recirculation_valve` | control |
| `bottle_top_dispenser_dispense_outlet` | `bottle_top_dispenser_nozzle` | dispense_outlet |
| `bottle_top_dispenser_nozzle_cap_tab` | `bottle_top_dispenser_nozzle_cap` | grasp |

The Z axis of `bottle_top_dispenser_dispense_outlet` points in the direction of flow. `bottle_top_dispenser_neck_adapter` is the seat of the adapter; it lies on `bottle_top_dispenser_bottle_neck`, the centre of the glass rim.

The URDF supplies geometry, articulation and frames. It does not model the liquid, suction, valve balls, seals or friction, the thread of the adapter, or sliding the telescopic intake tube.
