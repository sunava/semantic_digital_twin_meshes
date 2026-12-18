# CO2 Fire Extinguisher, 5 kg

Portable 5 kg CO2 extinguisher with a squeeze lever over a fixed carry handle, a sideways safety pin, and a discharge horn on a swivel that hangs in a clip at rest and swings forward to use.

Original concept model by Haneesh Mekala.
Typology drawn from a public product catalogue; not a replica of, or affiliated with, any manufacturer's product.

`model.blend` is editable in Blender 4.0 or newer. Its timeline shows closed/rest at frame 1,
an inspection pose at frame 60 (pin pulled, lever squeezed, horn swung forward), and closed/rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
`scripts/build_co2_fire_extinguisher_5kg.py` rebuilds every file in this folder from the reference dimensions.
Copy this entire folder, including its notices, for an authorized reuse.

Coordinates are metres, Z up, front toward negative Y. Origin at floor level, centre of the bottle.
Use a unique URDF parser prefix for each instance.
Collision uses one cylinder per round part (bottle, shoulder, neck, valve, pipe, pin, horn; a cone collides as a cylinder of its larger radius) and one box per flat part (handle, lever, valve block, clip, lug).
Masses/inertias are approximate model parameters from primitive volumes and typical densities (steel 7,850; moulded plastic 1,050–1,150; rubber 1,200 kg/m³), not manufacturer specifications.
The bottle is drawn solid, so it uses an effective 1,450 kg/m³ (steel shell plus 5 kg of CO2); the horn uses 250 kg/m³ for a hollow shell. The model weighs about 15.5 kg charged.

## Reference dimensions

| Part | Size (mm) | Source |
| --- | --- | --- |
| Agent | 5 kg CO2, stored pressure, hand lever | reference (catalogue) |
| Overall height | 670 / 698 / 743 | reference (three 5 kg CO2 datasheets) |
| Bottle diameter | 152 / 152 / 136 | reference (three 5 kg CO2 datasheets) |
| Charged weight | 12.1 / 13.9 / 20.4 kg | reference (three 5 kg CO2 datasheets) |
| Overall, ours | 237 x 217 x 707 (W x D x H, horn and lever included) | chosen by us |
| Bottle, ours | Ø140, straight part 510, shoulder 55 | chosen by us |
| Carry handle / lever | 110 / 145 long, 30 wide; lever 0.25 rad above level at rest | chosen by us |
| Safety pin | Ø5 x 36, 40 mm pull | chosen by us |
| Horn | 310 long, Ø24 to Ø90 mouth, on a 120 mm side pipe | chosen by us |
| Identification band | 40 high, black, below the shoulder | chosen by us (EN 3 CO2 colour code) |

## Design changes from the reference

| Part | Reference | Ours | Why |
| --- | --- | --- | --- |
| Proportion | 698-743 mm tall, Ø136-152 | 707 mm, Ø140, our own values inside the class | changed by us: our own size, not one product's |
| Horn mount | hose with horn, typical of 5 kg units | rigid swivel horn on a short side pipe | mechanism style: same single movable horn, and a rigid joint a robot can use |
| Handing | horn and pin side not specified | horn parked on the left in a clip, pin pulls out to the right | layout: clear left/right roles for the two hands |
| Wall mounting | separate wall bracket | hanging lug on the back of the valve head, with a `wall_anchor` frame | details: one frame for any bracket hook |
| Base | bare bottle base | rubber foot ring | details |
| Body colour | signal red | orange (`clay`) body, graphite CO2 band | material mix: the collection palette has one orange accent and no red |

## Moving parts

| Joint | Motion | Inspection position |
| --- | --- | --- |
| `co2_fire_extinguisher_5kg_squeeze_lever_joint` | revolute, 0 to 0.25 rad about +X (front end down to the handle) | 0.25 |
| `co2_fire_extinguisher_5kg_safety_pin_joint` | prismatic, 0 to 0.04 m along +X (pulled out) | 0.04 |
| `co2_fire_extinguisher_5kg_horn_joint` | revolute, 0 to 1.57 rad about −X (horn swings forward) | 1.40 |

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `co2_fire_extinguisher_5kg_carry_handle_grip` | `co2_fire_extinguisher_5kg_body` | grasp |
| `co2_fire_extinguisher_5kg_squeeze_lever_press` | `co2_fire_extinguisher_5kg_squeeze_lever` | control |
| `co2_fire_extinguisher_5kg_safety_pin_ring` | `co2_fire_extinguisher_5kg_safety_pin` | grasp |
| `co2_fire_extinguisher_5kg_horn_grip` | `co2_fire_extinguisher_5kg_horn` | grasp |
| `co2_fire_extinguisher_5kg_wall_anchor` | `co2_fire_extinguisher_5kg_body` | wall_mount |

The URDF supplies geometry, articulation and frames. It does not model the CO2 discharge, the valve's pressure or spring return,
the pin's tamper seal, the horn's cold and static build-up, the bracket itself or the fire rating.
