# Adjustable Pipette, 20–200 µl, Twist Button

Hand-held piston pipette for 20 to 200 µl; turning the push button sets the volume on a three-digit display. It has a calibration lock, a tip ejector of adjustable height and a loose disposable tip.

Concept model by Yannick Schröder, with the Socorex Acura manual 825, 20–200 µl (catalogue number 825.0200) as its reference.
Outline, prints and dimensions come from two photos of a real one, front and side, and from the catalogue.
Brand names and logos are left off; the prints use the Inter font, which ships with Blender. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows rest at frame 1,
an inspection pose at frame 60, and rest again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front (volume display and ejector pad) toward negative Y. The pipette is upright and the origin is the outlet of the fitted tip, so a target point for the tip is a target pose for the root link. It does not stand on its own.
Use a unique URDF parser prefix for each instance.
Size: 236 mm long without the tip and 281 mm with it. The tip is 49.6 mm long, like the 200 µl tip in the catalogue, and holds 419 µl below the cone.
The outline lies within about 0.3 mm of both photos. The inside, the stroke, the travel of the ejector and the part of the hook behind the ejector pad are estimates.
The finger hook follows the photographed pipette; in a catalogue photo it reaches about 2.5 mm further.
Collision uses boxes and cylinders for the handle, the finger hook and the button, and rings of boxes for the tip, the ejector parts and both ends of the handle.
Masses/inertias are approximate model parameters, except that the pipette without tip weighs 90 g like the real one; the tip weighs 0.3 g.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `twist_button_pipette_button_joint` | prismatic | 0 to 0.0168 | 0.0129 | pushes the piston down; a spring returns it to 0 |
| `twist_button_pipette_volume_dial_joint` | revolute | -113.097 to 0 | -17.593 | fluted column of the button; turning it sets the volume, 0 is 200 µl, clockwise seen from above is less |
| `twist_button_pipette_button_cap_joint` | continuous | unlimited | 0.8 | colour cap; turns freely, so that the thumb does not change the volume |
| `twist_button_pipette_ejector_joint` | prismatic | 0 to 0.0042 | 0.0042 | pushes the sleeve down against the tip |
| `twist_button_pipette_height_screw_joint` | revolute | -2.827 to 9.738 | 1.571 | fluted collar above the sleeve; sets the height of the sleeve |
| `twist_button_pipette_ejector_sleeve_joint` | prismatic | -0.0009 to 0.0031 | 0.0005 | height of the sleeve, positive is up; follows `height_screw` × 0.000318 |
| `twist_button_pipette_calibration_lock_joint` | prismatic | 0 to 0.0031 | 0 | slide below the display; 0 is LOCK, 0.0031 is CAL |
| `twist_button_pipette_hundreds_drum_joint` | revolute | -1.257 to 0 | -0.628 | first digit of the display |
| `twist_button_pipette_tens_drum_joint` | continuous | unlimited | -1.885 | second digit |
| `twist_button_pipette_units_drum_joint` | continuous | unlimited | -17.593 | third digit; follows `volume_dial` × 1 |
| `twist_button_pipette_tip_joint` | floating | free | set apart | loose disposable tip, fitted at the origin |

The dial and the cap move down with the button. The height screw and the sleeve move down with the ejector.

## Volume

Turning the push button changes the volume by 10 µl per turn, and the last number drum turns with it; it carries 50 marks, one per 0.2 µl. The piston moves 0.075 mm per microlitre, the value for a spindle with a pitch of 0.75 mm, which is an estimate.

| Quantity | Formula |
| --- | --- |
| Set volume V in µl | 200 + dial angle × 10 / 2π |
| First stop: button position for the volume V | 0.000075 × V |
| Second stop: tip emptied | first stop + 0.0018 |

The URDF only limits the button to the second stop at 200 µl. For smaller volumes a controller has to apply both stops and return the button to 0.

## Display

The display reads from bottom to top: hundreds, tens, units. The last drum turns with the dial through a `<mimic>` element. The other drums step like in a real counter, which a URDF cannot express, so a controller sets them:

| Joint | Position for its digit d |
| --- | --- |
| `twist_button_pipette_hundreds_drum_joint` | 0 shows 2, −0.628 shows 1, −1.257 shows 0 |
| `twist_button_pipette_tens_drum_joint` | d × 0.6283; a whole turn more or less shows the same digit |

All positions at 0 show 200. The inspection pose shows 172 µl with the button at its first stop.

## Calibration lock

`twist_button_pipette_calibration_lock_joint` is the slide of the user calibration below the display: at 0 it stands at LOCK, at 0.0031 at CAL. The URDF does not model the calibration itself.

## Ejector height

Turning the fluted collar (`twist_button_pipette_height_screw_joint`) moves the sleeve 2 mm per turn, through a `<mimic>` element: sleeve position = screw angle × 0.002 / 2π. Its range of 4 mm, from −0.0009 to 0.0031, fits the ejector to tips that sit higher or lower on the cone.
At height 0 the sleeve ends 1 mm above the fitted tip.

## Ejecting the tip

The tip is a loose body: its joint is of the type `floating`, so it can be taken off and moved anywhere. The ejector pad moves 0.0042 down. The sleeve reaches the fitted tip after 0.001 + sleeve height; at height 0 it then pushes the tip 0.0032 down, of the 0.0044 it sits on the cone.
A program that has no `floating` joints must attach the tip at the origin of the body or leave it out.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `twist_button_pipette_handle_grip` | `twist_button_pipette_body` | grasp |
| `twist_button_pipette_finger_hook` | `twist_button_pipette_body` | wall_mount |
| `twist_button_pipette_tip_cone` | `twist_button_pipette_body` | tool_attachment |
| `twist_button_pipette_volume_dial_grip` | `twist_button_pipette_volume_dial` | control |
| `twist_button_pipette_button_top` | `twist_button_pipette_button_cap` | control |
| `twist_button_pipette_ejector_pad` | `twist_button_pipette_ejector` | control |
| `twist_button_pipette_height_screw_grip` | `twist_button_pipette_height_screw` | control |
| `twist_button_pipette_calibration_lock_tip` | `twist_button_pipette_calibration_lock` | control |
| `twist_button_pipette_tip_volume` | `twist_button_pipette_tip` | container_volume |
| `twist_button_pipette_tip_outlet` | `twist_button_pipette_tip` | dispense_outlet |

The Z axes of `twist_button_pipette_tip_outlet` and `twist_button_pipette_tip_cone` point down, in the direction of flow. `twist_button_pipette_finger_hook` is the underside of the hook, where the pipette hangs on a holder. `twist_button_pipette_button_top` is on the free cap: push there, and turn the volume at `twist_button_pipette_volume_dial_grip`. The Z axis of `twist_button_pipette_calibration_lock_tip` points out of the front.

The tips of `pipette_tip_rack` (#177) and `refill_tip_rack` (#178) are too wide for this cone.
The URDF supplies geometry, articulation and frames. It does not model the liquid, the air cushion, the piston and springs inside the handle, the click stops, the grip of the tip on the cone, or the calibration.
