# TV Console

![Closed or resting pose](renders/rest.png)

Width × depth × height is **2400 × 430 × 600 mm**, including the closed
pulls. Height, drawer extension (320 mm) and door rotation (90°) are estimates.
The three light grey top panels support the freestanding television at Z 600 mm.

Load [model.urdf](model.urdf) with its local GLB files in metres, Z up.
The origin is at the floor centre with the front toward −Y. Use a unique
prefix for each instance. Collision shapes are separate from the visuals.
Mass and inertia use estimated bulk densities and the parallel axis theorem.
[semantics.json](semantics.json) gives coordinates relative to the named links.

Run the repository’s room loader at `scripts/sofa_room/load_in_blender.py` in an empty Blender scene.
Hide **Visual Meshes** and show **URDF Collisions → Solid Colliders** in the
Outliner to inspect collision faces. Switch to **Wireframe Colliders** to
compare them with the visual meshes.
