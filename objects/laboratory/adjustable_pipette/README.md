# Adjustable Pipette, Single Channel

Hand-held piston pipette for 100 to 1000 µl with a push button, a volume ring with a four-digit display, a tip ejector and a loose disposable tip.

Concept model by Yannick Schröder, with the Eppendorf Research plus, single channel, 100–1000 µl (order number 3123000063) as its reference.
Outlines and dimensions come from its design patent, a section drawing, the data sheet, the adjustment table and photos.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows rest at frame 1,
an inspection pose at frame 60, and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (volume display and ejector pad) toward negative Y. The pipette is upright and the origin is the outlet of the fitted tip, so a target point for the tip is a target pose for the root link. It does not stand on its own.
Use a unique URDF parser prefix for each instance.
Size: 242 mm long without the tip, as in the data sheet, and 299 mm with it. The 71 mm tip has steps at 100, 500 and 1000 µl.
Collision uses boxes and cylinders for the handle, cone and button, and rings of boxes for the tip, ejector sleeve and volume ring.
Masses/inertias are approximate model parameters, except that the pipette without tip weighs 80 g like the real one; the tip weighs 0.5 g.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `adjustable_pipette_button_joint` | prismatic | 0 to 0.0167 | 0.0147 | pushes the piston down; a spring returns it |
| `adjustable_pipette_volume_ring_joint` | revolute | -52.36 to 0 | -29.089 | sets the volume; 0 is 1000 µl, clockwise seen from above is less |
| `adjustable_pipette_ejector_joint` | prismatic | 0 to 0.008 | 0.008 | pushes the sleeve down against the tip |
| `adjustable_pipette_thousands_drum_joint` | revolute | -0.628 to 0 | -0.628 | first digit of the display |
| `adjustable_pipette_hundreds_drum_joint` | continuous | unlimited | 3.142 | second digit |
| `adjustable_pipette_tens_drum_joint` | continuous | unlimited | 0 | third digit |
| `adjustable_pipette_units_drum_joint` | continuous | unlimited | -157.081 | fourth digit; follows `volume_ring` × 5.4 |
| `adjustable_pipette_tip_joint` | floating | free | set apart | loose disposable tip, fitted at the origin |

## Volume

The ring changes the volume by 108 µl per turn, the value of the manufacturer's adjustment table. Less volume also lowers the button: its first stop stays where it is and its upper stop comes down.

| Quantity | Formula |
| --- | --- |
| Set volume V in µl | 1000 + ring angle × 108 / 2π |
| Upper stop of the button | 0.0147 × (1 − V / 1000) |
| First stop: volume dispensed | 0.0147 |
| Second stop: tip emptied | 0.0167 |

The URDF only limits the button to the travel at 1000 µl. For smaller volumes a controller has to apply the upper stop.

## Display

The digits read from top to bottom. The last drum carries the even numbers and turns with the ring through a `<mimic>` element; an odd volume stands between two numbers. The other drums step like in a real counter, which a URDF cannot express, so a controller sets them:

| Joint | Position for its digit d |
| --- | --- |
| `adjustable_pipette_thousands_drum_joint` | 0 shows 1, −0.628 shows 0 |
| `adjustable_pipette_hundreds_drum_joint` | d × 0.6283 |
| `adjustable_pipette_tens_drum_joint` | d × 0.6283 |

All positions at 0 show 1000. The inspection pose shows 500 µl with the button at its first stop.

## Ejecting the tip

The tip is a loose body: its joint is of the type `floating`, so it can be taken off and moved anywhere. The ejector sleeve reaches the fitted tip after 0.0008 and has pushed it 0.0072 down at its end position; the last part of the cone is slim enough for the tip to fall off.
A program that has no `floating` joints must attach the tip at the origin of the body or leave it out. The tips of #177 fit too.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `adjustable_pipette_handle_grip` | `adjustable_pipette_body` | grasp |
| `adjustable_pipette_finger_hook` | `adjustable_pipette_body` | wall_mount |
| `adjustable_pipette_tip_cone` | `adjustable_pipette_body` | tool_attachment |
| `adjustable_pipette_button_top` | `adjustable_pipette_button` | control |
| `adjustable_pipette_volume_ring_grip` | `adjustable_pipette_volume_ring` | control |
| `adjustable_pipette_ejector_pad` | `adjustable_pipette_ejector` | control |
| `adjustable_pipette_tip_volume` | `adjustable_pipette_tip` | container_volume |
| `adjustable_pipette_tip_outlet` | `adjustable_pipette_tip` | dispense_outlet |

The Z axes of `adjustable_pipette_tip_outlet` and `adjustable_pipette_tip_cone` point down, in the direction of flow. `adjustable_pipette_finger_hook` is the underside of the hook, where the pipette hangs on a holder.

The URDF supplies geometry, articulation and frames. It does not model the liquid, the air cushion, the piston and springs inside the handle, the spring of the tip cone, the grip of the tip on the cone, or the adjustment behind the grey `ADJ` seal.
