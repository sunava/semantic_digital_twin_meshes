# Laboratory Bottle, Screw Cap

One-litre borosilicate glass laboratory bottle with a 45 mm neck thread, a loose ribbed screw cap and a loose pouring ring.

Concept model by Yannick Schröder, with the DURAN laboratory bottle GL 45, 1000 ml as its reference.
Its outline and print were measured in the product photo and in a photo of a real one.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows rest at frame 1,
an inspection pose at frame 60, and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (label field and scale) toward negative Y. Origin at floor level, centre of the bottle.
Use a unique URDF parser prefix for each instance.
Size: 101 mm across, 230 mm high with the cap on, 225 mm to the glass rim. The outline was read off two photos and is accurate to about 1 mm. The wall thickness is an estimate.
Collision uses rings of boxes for the bottle, neck, pouring ring and cap, so the open bottle can be filled, poured and reached into.
Masses/inertias are approximate model parameters (bottle 504 g, cap 14 g, pouring ring 1.4 g, empty), not manufacturer specifications.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `laboratory_bottle_pouring_ring_joint` | floating | free | set apart | loose pouring ring on the rim, under the cap |
| `laboratory_bottle_cap_joint` | floating | free | set apart | loose screw cap |

## Opening the bottle

Cap and pouring ring are loose bodies: their joints are of the type `floating`, so they can be taken off and put down anywhere. All positions at 0 show the closed bottle.
The thread has a pitch of 4 mm, but turning and lifting are not coupled. A program that wants to show the unscrewing lifts the cap by 0.004 per turn; after about two and a quarter turns it is free.

| Step | Height of the cap | Height of the pouring ring |
| --- | --- | --- |
| Closed | 0 | 0 |
| Cap free of the thread | 0.009 | 0 |
| Cap clear above the pouring ring | 0.024 or more | 0 |
| Pouring ring off the rim | aside | 0.006 or more |

A program that has no `floating` joints must attach both parts at these positions or leave them out.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `laboratory_bottle_contents_volume` | `laboratory_bottle_body` | container_volume |
| `laboratory_bottle_bottle_grip` | `laboratory_bottle_body` | grasp |
| `laboratory_bottle_neck_thread` | `laboratory_bottle_body` | tool_attachment |
| `laboratory_bottle_cap_grip` | `laboratory_bottle_cap` | grasp |
| `laboratory_bottle_pouring_ring_grip` | `laboratory_bottle_pouring_ring` | grasp |
| `laboratory_bottle_pour_edge` | `laboratory_bottle_pouring_ring` | pour_edge |

`laboratory_bottle_pour_edge` marks the front of the drip lip, where liquid leaves when the bottle is tipped forward. `laboratory_bottle_neck_thread` is the centre of the glass rim.
The scale marks every 100 ml from 100 to 900 ml: height = 0.0068 + 0.0001464 × volume in ml.

The URDF supplies geometry, articulation and frames. It does not model the liquid, the hold of the thread, the seal between cap and pouring ring, or glass breakage.
