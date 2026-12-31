# Wooden Stool

![Wooden stool with oak end grain and black bands](renders/rest.png)

Width × depth × height is **320 × 320 × 460 mm**.
The 20 mm seat and walls surround a **278 × 278 × 440 mm** opening.
Four brown glides support the stool. Each corner has one bent black band
with two raised fasteners per wing. The internal rails sit in shallow
recesses to keep the annotated opening clear. Wall thickness and fitting
dimensions are estimates.

![Stool on its side showing glides, joints and recessed rails](renders/underside.png)

Load [model.urdf](model.urdf) with its local GLB files in metres, Z up.
The origin is at the floor centre with the front toward −Y. Use a unique
prefix for each instance. Collision shapes are separate from the visuals.
Mass and inertia use estimated bulk densities and the parallel axis theorem.
[semantics.json](semantics.json) gives coordinates relative to the named links.

Run the repository’s room loader at `scripts/sofa_room/load_in_blender.py` in an empty Blender scene.
Toggle **URDF Collisions** in the Outliner to inspect the wireframes.
