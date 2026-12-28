# Gantry Autosampler

Bench-top sampling robot: a three-axis gantry with a syringe adapter, needle guides and a plunger drive, a stack of three drawers with two loose 54-position trays and vials, a wash station, an injection valve, a hand terminal and the external cables. A second URDF has the autosampler syringe (#183) in the adapter.

Concept model by Yannick Schröder, with the CTC Analytics HTS PAL autosampler with a three-drawer stack, a fast wash station and a Rheodyne injection valve as its reference.
It was measured in photos of one instrument; the overall size and the rear side come from its manual.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows the home position at
frame 1, the arm moved out with the slide lowered and the top drawer open at frame 60, and the home position again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front toward negative Y. The origin is on the support surface, below the middle of the beam in X; the syringe axis is at y = 0.004 in the home position.
Use a unique URDF parser prefix for each instance.
Size: the beam is 828 mm long, and the injection unit reaches 648 mm above the support surface. With all attachments, the cables, the power supply and the hand terminal in front of it the object is 861 mm wide, 884 mm deep and 648 mm high at zero joint positions.
Collision uses boxes, cylinders and rings of boxes. The tray positions, the wash ports, the needle port of the valve and the drawer openings are free. The cables have collision shapes; the capillaries, the solvent hoses and small fittings have none.
Masses/inertias are approximate model parameters (13.4 kg in total with all attachments, modelled as solid parts), not manufacturer specifications.

## What was measured

The model follows one instrument with its attachments. The length of the beam and the height come from the manual. Nearly everything on the front was measured in two photos of the instrument, with both cameras fitted to the same points; seen through these cameras, model and photos agree to about 2 mm at the beam, the head, the drawers and the trays, and to about 4 mm at the loose cables and capillaries.
The connectors on the rear follow a drawing in the manual. Estimates are the length of the arm (258 mm behind the beam), the height of the trays (22.5 mm), the limits of the joints, the lower half of the injection unit's rear side, the power supply and the paths of the cables behind the beam.
Two things differ from the photos on purpose: the hand terminal lies further to the front, so that all drawers can open, and the coiled cable lies on the table instead of hanging over its edge. Handwritten notes on the instrument are left off.

## Two files: with and without a syringe

| File | Content |
| --- | --- |
| `model.urdf` | the instrument with an empty syringe adapter |
| `with_syringe.urdf` | the same instrument with the 25 µl syringe `autosampler_syringe` (#183) in the adapter |

In `with_syringe.urdf` the collar of the syringe sits between the two upper ledges of the adapter, at the frame `gantry_autosampler_syringe_seat`, and the button of its plunger hangs in the plunger holder. The plunger joint `autosampler_syringe_plunger_joint` follows `gantry_autosampler_plunger_holder_joint` through a `<mimic>` element, so moving the plunger holder by 2.4 mm draws 1 µl. A loader that ignores `<mimic>` must set both joints to the same value.
All links, joints and frames of the syringe keep their names from its own folder, for example `autosampler_syringe_needle_tip`. To use another syringe, load `model.urdf` and attach the syringe at `gantry_autosampler_syringe_seat`: the frame is where the tip of a 51 mm needle ends.
`renders/with_syringe.webp` shows the injection unit with the window open and the slide lowered.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `gantry_autosampler_x_carriage_joint` | prismatic | -0.34 to 0.34 | 0.05 | moves the arm along the beam: positive to the right |
| `gantry_autosampler_y_arm_joint` | prismatic | 0 to 0.18 | 0.1 | moves the injection unit to the front |
| `gantry_autosampler_z_slide_joint` | prismatic | 0 to 0.203 | 0.09 | lowers the syringe adapter, both needle guides and the plunger holder |
| `gantry_autosampler_needle_guide_joint` | prismatic | 0 to 0.038 | 0 | passive: is pushed up relative to the slide when it stands on a vial or a port |
| `gantry_autosampler_upper_guide_joint` | prismatic | 0 to 0.02394 | 0 | second guide for the needle, follows `needle_guide` × 0.63 |
| `gantry_autosampler_plunger_holder_joint` | prismatic | 0 to 0.06 | 0.03 | pulls the plunger of a syringe up (positive) and pushes it down |
| `gantry_autosampler_cover_joint` | prismatic | 0 to 0.19 | 0.19 | slides the smoked window up, to reach the syringe |
| `gantry_autosampler_drawer_bottom_joint` | prismatic | 0 to 0.2115 | 0 | pulls the bottom drawer out |
| `gantry_autosampler_drawer_middle_joint` | prismatic | 0 to 0.2115 | 0 | pulls the middle drawer out |
| `gantry_autosampler_drawer_top_joint` | prismatic | 0 to 0.2115 | 0.2115 | pulls the top drawer out |
| `gantry_autosampler_tray_front_joint` | floating | free | in the drawer | loose tray, in the front half of the top drawer at the origin |
| `gantry_autosampler_tray_rear_joint` | floating | free | in the drawer | loose tray, in the rear half of the top drawer at the origin |
| `gantry_autosampler_terminal_joint` | prismatic | 0 to 0.1 | 0 | lifts the hand terminal off the table |
| `gantry_autosampler_terminal_cable_joint` | revolute | 0 to 0.3428 | 0 | follows `terminal` × 3.428, so that the coiled cable rises with it |
| `gantry_autosampler_jog_wheel_joint` | continuous | unlimited | 0.8 | turns without end |
| `gantry_autosampler_select_button_joint` | prismatic | 0 to 0.0015 | 0 | presses the button in the middle of the wheel |

The function keys of the terminal are fixed shapes with `control` frames. The terminal lies loosely on the table.
On the instrument the upper needle guide only starts to move when the lower one touches it. Here it moves evenly over the whole stroke; the end positions are the same.

## Cables

| Cable | From | To |
| --- | --- | --- |
| Terminal cable, partly coiled | front of the terminal | SER 3 |
| Valve cable | rear of the valve drive | AUX 1 |
| Wash station cable | solenoid valves of the wash station | INTERFACE 2 |
| Supply cable | power supply on the table | POWER |
| Mains lead | power supply | mains plug, lying on the table |

The cables are rigid and belong to the `gantry_autosampler_base` link, except for the coiled part, which is the link `gantry_autosampler_terminal_cable`. It turns about its far end on the table when the terminal is lifted, through a `<mimic>` element with the factor 3.428, and ends inside the cable boot of the terminal in every position. A loader that ignores `<mimic>` must set this joint itself.
The cable therefore limits the terminal to the 0.1 of its joint. To carry the terminal further away, the consuming application has to detach it, hide `gantry_autosampler_terminal_cable` and let a flexible cable hang from `gantry_autosampler_terminal_cable_anchor` on the table to `gantry_autosampler_terminal_cable_outlet` in the cable boot. The Z axes of these frames point the way the cable leaves them.

`cables.json` lists the values of the cables:

| Cable | Real length | Drawn length | Diameter |
| --- | --- | --- | --- |
| Terminal cable, partly coiled | 0.70 m | 1.05 m | 5.0 mm |
| Valve cable | 0.76 m | 0.72 m | 4.4 mm |
| Wash station cable | 0.80 m | 1.62 m | 8.4 mm |
| Supply cable | 2.00 m | 0.47 m | 4.4 mm |
| Mains lead | not known | 0.15 m | 6.0 mm |

- **Real length**: from the parts lists of the instrument. They do not say whether the 0.70 m of the spiral cable are relaxed or stretched. The cable of the wash station in the photos is coiled and longer than the listed one, and the model follows the photos. The supply cable and the mains lead are drawn shortened.
- **Diameter**: measured in photos.
- **Coil**: 39 turns with a radius of 7.7 mm, 0.218 m long at rest. Its wire weighs 42 g/m, scaled from the data sheet of LiYCY 8 × 0.14 mm², so the loose part weighs 81 g.
- **Stiffness**: calculated from the wires, the insulation and the sheath, right to about a factor of 1.5: 6.8 × 10⁻⁴ N·m² for the wire, which makes 4.4 N/m for stretching the whole coil.
The wiring of the moving axes runs inside the housings and is not modelled.

## Moving the needle

The needle always points down, so its position follows directly from three joints:

| Quantity | Formula |
| --- | --- |
| Needle tip X | x_carriage |
| Needle tip Y | 0.004 − y_arm |
| Needle tip Z | 0.2064 − z_slide |
| Underside of the needle guide | 0.2034 − z_slide + needle_guide |

| Target | x_carriage | y_arm | z_slide with the guide on the target |
| --- | --- | --- | --- |
| Front tray, position n | −0.2199 + 0.01403 × column | 0.0949 + 0.01338 × row | 0.005 (on a vial) |
| Rear tray, position n | −0.2199 + 0.01403 × column | 0.0065 + 0.01338 × row | 0.005 (on a vial) |
| `gantry_autosampler_wash_port_1` | 0.148 | 0.0635 | 0.0669 |
| `gantry_autosampler_wash_port_2` | 0.148 | 0.088 | 0.0669 |
| `gantry_autosampler_injection_port` | −0.3246 | 0.0345 | 0.0244 |

Column = (n − 1) modulo 9 and row = (n − 1) divided by 9, rounded down. The tray rows hold for a fully open top drawer (0.2115).
To put the needle into a target, lower z_slide further and raise needle_guide by the same amount, so that the guide stays where it is. In a simulation with contacts the guide can be left without a drive; it then yields by itself. In a vial, z_slide 0.0378 with needle_guide 0.0328 puts the tip about 2 mm above the glass bottom.
Move x_carriage and y_arm only with z_slide at 0. The needle guide then passes 5 mm above the vials in the open top drawer, but not above the front panel of this drawer: keep y_arm below 0.165 while a drawer is open. At the lower end of z_slide the guide is just above the support surface.

## Trays and vials

The top drawer holds two loose trays with 54 positions each, numbered from the rear left in rows of nine. Their joints are of the type `floating`, so a program can take them out and put them down anywhere; a program that has no `floating` joints must attach them at the `gantry_autosampler_drawer_top_front_plate` and `gantry_autosampler_drawer_top_rear_plate` frames. The other two drawers are empty. Each drawer takes two plates or trays with the common footprint of 127.8 × 85.5 mm, at its `front_plate` and `rear_plate` frames.

The four vials are not part of `model.urdf`: every vial is its own free body. `contents.json` lists their poses (`x y z qx qy qz qw`) in the `gantry_autosampler_base` frame for a closed drawer, with the position in the tray under `names` (front tray, positions 1, 2, 10 and 11).
`piece.urdf` is one closed 2 ml vial, 11.6 mm across and 33 mm high, as a single rigid body.
`vial.urdf` is the same vial with a cap that turns (`gantry_autosampler_vial_cap_joint`) and lifts off (`gantry_autosampler_vial_cap_lift_joint`, 0 to 0.05). Both files have their origin at the bottom of the vial, so the same poses apply.
The vial is closed in the collision model of `piece.urdf`. To let the needle go through the septum, switch off contacts between the vials and the syringe.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `gantry_autosampler_syringe_seat` | `gantry_autosampler_z_slide` | tool_attachment |
| `gantry_autosampler_syringe_adapter_grip` | `gantry_autosampler_z_slide` | grasp |
| `gantry_autosampler_needle_guide_face` | `gantry_autosampler_needle_guide` | tool_attachment |
| `gantry_autosampler_plunger_socket` | `gantry_autosampler_plunger_holder` | tool_attachment |
| `gantry_autosampler_cover_grip` | `gantry_autosampler_cover` | grasp |
| `gantry_autosampler_injection_port` | `gantry_autosampler_base` | tool_attachment |
| `gantry_autosampler_solvent_bottle_1` | `gantry_autosampler_base` | container_volume |
| `gantry_autosampler_solvent_bottle_2` | `gantry_autosampler_base` | container_volume |
| `gantry_autosampler_wash_port_1` | `gantry_autosampler_base` | tool_attachment |
| `gantry_autosampler_wash_port_2` | `gantry_autosampler_base` | tool_attachment |
| `gantry_autosampler_drawer_bottom_grip` | `gantry_autosampler_drawer_bottom` | grasp |
| `gantry_autosampler_drawer_bottom_front_plate` | `gantry_autosampler_drawer_bottom` | place_surface |
| `gantry_autosampler_drawer_bottom_rear_plate` | `gantry_autosampler_drawer_bottom` | place_surface |
| `gantry_autosampler_drawer_middle_grip` | `gantry_autosampler_drawer_middle` | grasp |
| `gantry_autosampler_drawer_middle_front_plate` | `gantry_autosampler_drawer_middle` | place_surface |
| `gantry_autosampler_drawer_middle_rear_plate` | `gantry_autosampler_drawer_middle` | place_surface |
| `gantry_autosampler_drawer_top_grip` | `gantry_autosampler_drawer_top` | grasp |
| `gantry_autosampler_drawer_top_front_plate` | `gantry_autosampler_drawer_top` | place_surface |
| `gantry_autosampler_drawer_top_rear_plate` | `gantry_autosampler_drawer_top` | place_surface |
| `gantry_autosampler_tray_front_grip` | `gantry_autosampler_tray_front` | grasp |
| `gantry_autosampler_tray_rear_grip` | `gantry_autosampler_tray_rear` | grasp |
| `gantry_autosampler_tray_front_position_1` | `gantry_autosampler_tray_front` | sample_holder |
| `gantry_autosampler_tray_rear_position_1` | `gantry_autosampler_tray_rear` | sample_holder |
| `gantry_autosampler_terminal_grip` | `gantry_autosampler_terminal` | grasp |
| `gantry_autosampler_f1_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_f2_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_f3_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_f4_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_esc_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_stop_key` | `gantry_autosampler_terminal` | control |
| `gantry_autosampler_terminal_cable_anchor` | `gantry_autosampler_base` | cable_end |
| `gantry_autosampler_terminal_cable_outlet` | `gantry_autosampler_terminal` | cable_end |
| `gantry_autosampler_jog_wheel_rim` | `gantry_autosampler_jog_wheel` | control |
| `gantry_autosampler_select_button_top` | `gantry_autosampler_select_button` | control |

The Z axes of `gantry_autosampler_needle_guide_face` and of the needle tip of the syringe point down. Those of the ports point up, out of the port; those of the grip frames on the drawers, the window and the syringe adapter point to the front.

On a real gantry the attachments are clamped where they are needed, so measure the positions of the ports before using them on an instrument.
The URDF supplies geometry, articulation and frames. It does not model the drives, the liquid, the valve switching, the wash pumps, the flexing of the cables, or the way the instrument opens its drawers.
