# Bench Meter with Electrode Arm

Two-channel pH and conductivity bench meter with a screen and eight touch keys, a spring-balanced electrode arm that keeps its holder level, and three loose probes with their cables.

Concept model by Yannick Schröder, with the Hanna Instruments bench meter HI5522 with its electrode arm, the pH electrode HI1131B, the conductivity probe HI76312 and the temperature probe HI7662-T as its reference.
The housing follows the drawings in its manual; the arm and the probes were measured in photos.
Brand names and logos are left off. The manufacturer has not made, checked or endorsed this model.

`model.blend` is editable in Blender 5.2 or newer. Its timeline shows the probes in the holder at
frame 1, the raised arm with the pH electrode taken out at frame 60, and the first pose again at frame 120.
`model.urdf` loads independently using only local `assets/*.glb` files.
Licensed under BSD-3-Clause (see LICENSE.txt and NOTICE.md); keep both with every copy.

Coordinates are metres, Z up, front toward negative Y, origin at the centre of the housing on the support surface. The electrode arm stands on the right side.
Use a unique URDF parser prefix for each instance.
Size: the housing is 160 mm wide, 231 mm deep and 94 mm high. With the arm, the probes, the cables and the power adapter the meter is 259 mm wide, 378 mm deep and 272 mm high at zero joint positions.
The dimensions of the housing come from the drawings in the manual. Those of the arm and the probes were measured in photos and are accurate to about 2 mm. The depth of the rear panel, the power adapter, the path of the cables and the limits of the joints are estimates.
Collision uses boxes and cylinders. The hole and the two clips of the probe holder are open, with a ledge at the bottom that carries the probes. The collision cylinders of the pH electrode's cap and of the temperature probe's grip are 0.4 mm thinner than the parts, so that the probes slide out of the holder even when they are pulled at a slant. The rear connectors, the plugs, the springs and the cables have no collision shapes.
Masses/inertias are approximate model parameters (housing with power adapter and rear cables 1.16 kg, arm with probes 0.23 kg), not manufacturer specifications. The rigid pieces of the loose cables weigh as much as the real cable they stand for.

## Taking the probes out

The three probes are loose bodies: their joints are of the type `floating`, so a program can take them out of the holder and put them down anywhere, for example in a beaker.
Lift the pH electrode or the conductivity probe by 60 mm, until its cap is above the clip; then its thin shaft fits through the open front of the clip. The temperature probe comes out of its hole straight up, by 160 mm.
To put a probe back, place its link at the pose of its seat frame, for example `bench_meter_ph_probe_seat`. A program that has no `floating` joints must attach the probes at these frames.

Between the arm and each probe the cable consists of three rigid pieces, for the pH electrode `bench_meter_ph_cable`, `bench_meter_ph_cable_middle` and `bench_meter_ph_cable_arm`. They belong to the seated probe. When the probe leaves its seat, hide them and let a flexible cable hang from `bench_meter_ph_cable_anchor`, at the last clip of the arm, to `bench_meter_ph_cable_outlet` on the probe. `cables.json` has its length, weight and stiffness (see [Cables](#cables)).

## The level probe holder

Two parallelograms in the arm keep the probe holder level, so the probes hang upright in every position. Three joints of the arm are free: `bench_meter_arm_base_joint`, `bench_meter_lower_arm_joint` and `bench_meter_upper_arm_joint`.
The other bars, the elbow bracket, the probe holder, the springs and the cables follow them through `<mimic>` elements in the URDF. A loader that ignores `<mimic>` must set these joints itself, with the factors in the table below.
Each spring consists of two halves that slide in each other, so it gets longer and shorter with the arm.

With a = lower arm, b = upper arm and s = arm base (radians), the middle between the pH electrode and the conductivity probe is at:

| Quantity | Formula |
| --- | --- |
| Distance r from the arm axis | 0.0937 + 0.218 × sin(a − 0.2443) + 0.1678 × cos(0.5585 − b) |
| Height h of the pivot of the holder | 0.0461 + 0.218 × cos(a − 0.2443) − 0.1678 × sin(0.5585 − b) |
| Position X | 0.1182 + r × sin(s) |
| Position Y | 0.1006 − r × cos(s) |

The tip of the pH electrode is 0.139 below that pivot, the tip of the conductivity probe 0.113 and the tip of the temperature probe 0.156. At zero the pH electrode ends 29 mm above the support surface.
Not every combination is free: with low arm positions the tips reach below the support surface, and an inward swing (negative) hits the housing. The inward swing is clear with the lower arm at 0.1 and the upper arm at 0.559.

## Moving parts

| Joint | Motion | Range | Inspection position | Function |
| --- | --- | --- | --- | --- |
| `bench_meter_power_button_joint` | prismatic | 0 to 0.0015 | 0 | on/off button in the rear panel, positive presses it in |
| `bench_meter_arm_base_joint` | revolute | -1.571 to 1.571 | 0.2 | swings the arm: positive outward, away from the housing |
| `bench_meter_lower_arm_joint` | revolute | -0.10472 to 0.855211 | 0.25 | leans the lower arm: positive toward the front |
| `bench_meter_lower_rod_joint` | revolute | -0.10472 to 0.855211 | 0.25 | second bar of the lower arm, follows `lower_arm` |
| `bench_meter_lower_springs_joint` | revolute | -0.110081 to 0.898994 | 0.262799 | lower half of its springs, follows `lower_arm` × 1.05 |
| `bench_meter_elbow_bracket_joint` | revolute | -0.855211 to 0.10472 | -0.25 | stays level: follows `lower_arm` × −1 |
| `bench_meter_lower_springs_top_joint` | revolute | -0.110081 to 0.898994 | 0.262799 | upper half of these springs, follows `lower_arm` × 1.05 |
| `bench_meter_tension_knob_joint` | continuous | unlimited | 0 | knurled screw that clamps the elbow |
| `bench_meter_upper_arm_joint` | revolute | -0.418879 to 0.558505 | 0.35 | raises (positive) or lowers the probe holder |
| `bench_meter_upper_rod_joint` | revolute | -0.418879 to 0.558505 | 0.35 | second bar of the upper arm, follows `upper_arm` |
| `bench_meter_upper_springs_joint` | revolute | -0.405568 to 0.540757 | 0.338878 | upper half of its springs, follows `upper_arm` × 0.968 |
| `bench_meter_probe_holder_joint` | revolute | -0.558505 to 0.418879 | -0.35 | stays level: follows `upper_arm` × −1 |
| `bench_meter_upper_springs_bottom_joint` | revolute | -0.405568 to 0.540757 | 0.338878 | lower half of these springs, follows `upper_arm` × 0.968 |
| `bench_meter_ph_probe_joint` | floating | free | set apart | loose pH electrode, seated at the origin |
| `bench_meter_ec_probe_joint` | floating | free | seated | loose conductivity probe, seated at the origin |
| `bench_meter_temperature_probe_joint` | floating | free | seated | loose temperature probe, seated at the origin |
| `bench_meter_elbow_cables_joint` | revolute | -0.20944 to 0.279253 | 0.175 | middle piece of the cables over the elbow, follows `upper_arm` × 0.5 |
| `bench_meter_ph_cable_middle_joint` | revolute | -0.279253 to 0.20944 | -0.175 | middle piece of its cable, follows `upper_arm` × −0.5 |
| `bench_meter_ec_cable_middle_joint` | revolute | -0.279253 to 0.20944 | -0.175 | middle piece of its cable, follows `upper_arm` × −0.5 |
| `bench_meter_temperature_cable_middle_joint` | revolute | -0.279253 to 0.20944 | -0.175 | middle piece of its cable, follows `upper_arm` × −0.5 |

## Cables

Each probe has its own cable to its connector on the rear: pH electrode to `bench_meter_ph_input`, conductivity probe to `bench_meter_ec_input`, temperature probe to `bench_meter_temperature_input`. A fourth cable connects `bench_meter_power_input` with the power adapter, which lies on the table behind the housing and belongs to the `bench_meter_body` link.
The cables run through three clips on the upper arm, over the elbow, down behind the lower arm and in one turn around the foot. They are rigid parts of the links and stay connected in every pose: where a cable crosses a pivot it runs in a circle around the axis, and the pieces slide along each other.

`cables.json` lists the values of the cables for a program that lets the loose ones flex. The Z axes of the anchor and outlet frames point the way the cable leaves them.

| Cable | Length | Diameter | Weight | Bending stiffness | Loose length |
| --- | --- | --- | --- | --- | --- |
| pH electrode | 1.0 m | 3.0 mm | 13.8 g/m | 1.9 × 10⁻⁴ N·m² | 0.307 m |
| Conductivity probe | 1.0 m | 3.8 mm | 22.9 g/m | 2.2 × 10⁻⁴ N·m² | 0.366 m |
| Temperature probe | 1.0 m | 2.2 mm | 6.4 g/m | 2.7 × 10⁻⁵ N·m² | 0.329 m |
| Power adapter | not known | 3.0 mm | – | – | – |

- **Length**: stated by the maker for each of the three probes. The model draws 1.00, 0.95 and 0.93 m of it.
- **Diameter**: the maker states 3.0 mm for its cables with a BNC plug, and the photos agree. The other diameters were measured in photos.
- **Weight**: taken from the data sheets of similar cables and scaled to the diameter: RG 174 for the pH electrode, LiYCY 6 × 0.14 mm² for the conductivity probe, LiYCY 2 × 0.14 mm² for the temperature probe.
- **Bending stiffness**: calculated from the wires, the insulation and the sheath, right to about a factor of 1.5. No measured value was found.
- **Loose length**: from the last clip to the probe once the turn around the foot is pulled out. With that turn in place only 0.17 to 0.21 m are left, and a probe hardly gets out of the holder.

## Interaction frames

| Frame | Attached to | Purpose |
| --- | --- | --- |
| `bench_meter_soft_key_1` | `bench_meter_body` | control |
| `bench_meter_soft_key_2` | `bench_meter_body` | control |
| `bench_meter_soft_key_3` | `bench_meter_body` | control |
| `bench_meter_soft_key_4` | `bench_meter_body` | control |
| `bench_meter_cal_key` | `bench_meter_body` | control |
| `bench_meter_mode_key` | `bench_meter_body` | control |
| `bench_meter_setup_key` | `bench_meter_body` | control |
| `bench_meter_help_key` | `bench_meter_body` | control |
| `bench_meter_ph_input` | `bench_meter_body` | tool_attachment |
| `bench_meter_temperature_input` | `bench_meter_body` | tool_attachment |
| `bench_meter_reference_input` | `bench_meter_body` | tool_attachment |
| `bench_meter_ec_input` | `bench_meter_body` | tool_attachment |
| `bench_meter_usb_port` | `bench_meter_body` | tool_attachment |
| `bench_meter_power_input` | `bench_meter_body` | tool_attachment |
| `bench_meter_holder_grip` | `bench_meter_probe_holder` | grasp |
| `bench_meter_ph_probe_seat` | `bench_meter_probe_holder` | insertion_axis |
| `bench_meter_ec_probe_seat` | `bench_meter_probe_holder` | insertion_axis |
| `bench_meter_temperature_probe_seat` | `bench_meter_probe_holder` | insertion_axis |
| `bench_meter_ph_probe_grip` | `bench_meter_ph_probe` | grasp |
| `bench_meter_ec_probe_grip` | `bench_meter_ec_probe` | grasp |
| `bench_meter_temperature_probe_grip` | `bench_meter_temperature_probe` | grasp |
| `bench_meter_ph_probe_tip` | `bench_meter_ph_probe` | sensor_tip |
| `bench_meter_ec_probe_tip` | `bench_meter_ec_probe` | sensor_tip |
| `bench_meter_temperature_probe_tip` | `bench_meter_temperature_probe` | sensor_tip |
| `bench_meter_ph_cable_outlet` | `bench_meter_ph_probe` | cable_end |
| `bench_meter_ec_cable_outlet` | `bench_meter_ec_probe` | cable_end |
| `bench_meter_temperature_cable_outlet` | `bench_meter_temperature_probe` | cable_end |
| `bench_meter_ph_cable_anchor` | `bench_meter_upper_arm` | cable_end |
| `bench_meter_ec_cable_anchor` | `bench_meter_upper_arm` | cable_end |
| `bench_meter_temperature_cable_anchor` | `bench_meter_upper_arm` | cable_end |

The Z axes of the key frames point out of the sloped face, so a finger presses against them. The keys are touch keys and do not move; the four soft keys have their meaning on the screen above them. The connector frames are where the cables leave the plugs, or the sockets that are free; their Z axes point out of the rear, those of the probe tips point down. `bench_meter_holder_grip` is the middle of the probe holder, for guiding the arm.

The screen shows a fixed picture.
The URDF supplies geometry, articulation and frames. It does not model the flexing of the cables, the force of the springs and the friction that hold the arm in place, the measurement, or the behaviour of the keys.
