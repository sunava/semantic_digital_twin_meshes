# Shelving Divider

![Closed or resting pose](renders/rest.png)

Width × depth × height is **3050 × 850 × 1810 mm**. Overall envelope includes the bench and closed pulls. Bay spacing, panel thickness and 90 degree swings estimated from long_self1–7. Lounge face points toward -Y.

Load [model.urdf](model.urdf) with its local GLB files in metres, Z up.
The origin is at the floor centre with the front toward −Y. Use a unique
prefix for each instance. Collision shapes are separate from the visuals.
Mass and inertia use estimated bulk densities and the parallel axis theorem.
[semantics.json](semantics.json) gives coordinates relative to the named links.

Run the repository’s room loader at `scripts/sofa_room/load_in_blender.py` in an empty Blender scene.
Hide **Visual Meshes** and show **URDF Collisions → Solid Colliders** in the
Outliner to inspect collision faces. Switch to **Wireframe Colliders** to
compare them with the visual meshes.

## Motion

![Moving parts](renders/open.png)

All joints start at zero. Select a joint empty in Blender and adjust
**Object Properties → Custom Properties → Open** from 0 to 1.
The handle centre, grip axis and outward normal follow the moving link.
Check the URDF limits before commanding a robot. These are geometric
estimates and the model has no actuators.

Nine doors face the lounge and two face the bench.

![Bench face](renders/bench.png)

![Bench cabinets with both doors open](renders/bench_open.png)

The pull, its two fasteners and the hinge plates follow the door.
The posts, hinge pins, bench and shelf supports stay fixed. In the Sofa
Room sidebar, select a joint or **All** and use **Opening** or a preset.

## Open sides

![Window end](renders/window_end.png)
![Aisle end](renders/aisle_end.png)

The following bays are open between the front and back posts. Both
the visible panels and the collision shapes leave these openings clear.
Coordinates are in millimetres in the divider frame.

| Position | X | Height above floor |
| --- | ---: | --- |
| Window end | −1516 | 21–377 and 769–1125 |
| Between the two upper mug bays | 1100 | 1143–1406 |
| Aisle end | 1516 | 395–751 and 1143–1406 |

Above the oak panel on the bench face, the bay is open from the
lounge to the bench between heights 1143 and 1406 mm. It also opens
upwards through the deck. Two black cross rails run from front to
back at X = −925 and −125 mm, centred at a height of 1415 mm.
The grey inserts on either side are 1415 mm above the floor,
9 mm below the tops of the rails.

The shelf boards, steel posts and doors still bound the openings.
Use the marked storage volumes in [semantics.json](semantics.json)
for placement. The opening beside a bay does not enlarge its annotated
storage volume.
