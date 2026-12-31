---
name: mesh-constructor
description: Implement photorealistic 3D environments from Mesh Architect GitHub issues. Build and verify the meshes, push the completed work to an integration branch on the user's fork and close finished issues.
disable-model-invocation: true
---

# Mesh Constructor

Implement the work the user selected from [Mesh Architect](ARCHITECT.md). Start from an environment parent issue, a single ticket or a set of tickets identified in the current conversation. Creating or approving a plan never starts implementation. Deliver the completed work on one integration branch. **Do not create a pull request, push to `main` or merge into `main`.**

## Process

### 1. Read the selected issues and references

- Verify the user's fork and its parent against Git remotes and GitHub. Use the verified fork for pushes and specify `-R OWNER/REPO` for GitHub CLI issue commands. If the target is unclear, ask the user to identify the fork. Never fall back to upstream.
- Read the selected issues, parent, comments, acceptance criteria and dependencies. For a parent, include its approved child tickets. For a selection, keep other tickets as context only. Resolve native sub-issues and blockers, using `Part of` and `Blocked by` references where needed.
- Apply the user's latest corrections. Map each ticket to its deliverable, measurements, approved estimates, reference views and checks. Flag conflicts that would change the result. Respect implementation holds and work already assigned to others.
- Resolve reference IDs through the user's private file mapping. Read the actual images. Give workers read-only access to the relevant references and guidance, including material absent from fresh worktrees. Keep private photos, comparison sheets, metadata and local paths out of commits and issues.

### 2. Schedule independent tickets

Create or resume an integration branch from the intended project revision. Verify that it contains the required assets and tooling. Preserve the user's uncommitted changes. Never reset a dirty worktree.

Start with tickets whose prerequisites are verified on the integration branch. A verified merge unblocks local dependents even while the corresponding GitHub issue remains open. For an external dependency, verify the required result is present before proceeding. Report missing prerequisites, cycles and held work. Continue independent tickets.

- Delegate each ready ticket to a fresh implementation subagent in its own branch and worktree based on the latest integration commit. Run independent tickets in parallel. Coordinate shared generators, materials and scene files to avoid conflicting edits.
- Give each worker the ticket, baseline commit, relevant reference IDs, constraints and acceptance checks. Use pointers to shared evidence and prior results. Keep full renders and logs local.

### 3. Build and refine each mesh

Use the target project's conventions. The repository’s sofa room build guide in `scripts/sofa_room/README.md` provides examples for Blender generation, selective previews and verification. Derive each new environment from its own evidence.

<implementation-rules>

1. Inspect the reference views and comparable assets. Identify measured landmarks, proportions, silhouette, support points, materials, visible construction and moving parts. Keep estimates distinct from measurements.
2. Use test-driven development for measurable behaviour, following the `tdd` skill when available. Add or adapt a focused check, confirm it detects the problem, then implement the smallest complete change. Preserve reusable generators and regenerate affected outputs.
3. Build geometry at the agreed scale. Check the silhouette, gaps and contact points from matching camera positions before refining details. Model features that affect shape, such as rounded edges, seams, folds, joints and hardware.
4. Apply physically based materials. Match texture scale, grain direction, colour, roughness and reflections under consistent lighting. Check close-ups and a second angle where available.
5. Export and reload the asset. Render from the reference viewpoints. Inspect the images side by side, correct discrepancies and repeat. Recheck previously accepted views after each correction. Record remaining differences honestly.
6. Verify all applicable ticket criteria. For AICOR-style assets, check metres, Z up, GLB materials, URDF links, semantics, collision alignment and standalone Blender loading. Sweep moving parts through their travel and check limits, clearance and attached handles.

</implementation-rules>

If missing evidence would affect geometry, materials, placement or motion, ask for the smallest useful additional view. Specify camera position, height, direction, framing, object state and the decision it resolves. For scale, ask for a measurement between named landmarks. If the evidence is unavailable, propose a specific estimate and explain its effect. Pause only the affected work and its dependents until evidence arrives or the user accepts the estimate.

### 4. Integrate and verify the environment

Each worker incorporates the latest integration changes, reruns affected checks and returns its commit, evidence for each acceptance criterion and any unresolved differences. Have a merger subagent integrate verified work, retest affected interactions and release newly unblocked tickets. Keep failed integrations out of the verified set.

Before assembly, compare the integrated assets with the approved inventory. Flag missing prerequisites without expanding the selected scope. Combine the room shell, fixtures and objects using the approved counts and poses. Reuse shared designs while preserving independent identities and movement. Check supports, access, collisions, articulation and clearances in the assembled room. Preserve measured dimensions when resolving conflicts.

Load the deliverable from a clean copy using relative resources. Inspect overview, detail and open-state renders against the corresponding references. Run project validation and relevant tests. In this repository, use the following commands with `BLENDER` set to the executable path.

```sh
python3 scripts/validate_resources.py
BLENDER="${BLENDER:?Set BLENDER to the executable path}" python3 -m unittest discover -s tests
```

Check for skipped Blender tests. Report any missing verification. Review the integration diff with the `code-review` skill when available, delegate fixes to a fresh worker and repeat affected checks. Present the finished environment for one visual review, or the selected assets for a partial request. Show the most useful views, remaining uncertainties and test results. Routine object iterations do not require individual approval.

### 5. Push the integration branch and close finished issues

1. Commit the verified work to the integration branch. Check the push destination and push only that branch to the same branch name on the user's GitHub fork. Never force-push.
2. Verify that the remote integration branch points to the tested commit. If the push or verification fails, leave the issues open and report the problem.
3. For each selected issue whose acceptance criteria are met by the pushed work, comment with the branch, commit link and verification results, then close it as completed. Leave blocked, incomplete or unverified issues open.
4. Close a selected parent issue last, only after all required child issues are complete and the assembled environment passes the parent's acceptance criteria.
5. Confirm the issue states on GitHub. Report the remote branch link, commit, closed issues and any remaining work. Leave the integration branch in place.

