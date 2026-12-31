---
name: stage-setup
description: Assemble, dress, revise, inspect or reset reusable Blender stages at story time zero. Replace cast, props and complete rooms while preserving continuity and checking widescreen and vertical coverage. Use when staging actors and props from a film brief or script, documenting asset gaps, checking physical marks, and proving that a populated set can reopen independently of a take. For studio preparation before animation.
---

# Stage Setup

Deliver a versioned, populated Blender file the agent can reopen and inspect. Keep it independent of performance, editing and camera cuts. Respect the production's approved tools, locations, versioning, approval stages and render policy. Stay inside the requested phase.

## Choose the technical reference

- For a new production, a transferred pose, a physical placement issue or a reset test, consult [Blender techniques](references/techniques.md). [stage_tools.py](scripts/stage_tools.py) supplies reusable scene snapshots, transform comparison, world-space mesh checks and static parenting.
- For ordinary inspection, open the saved stage directly. No reconstruction is needed.

## Revise an existing stage

Read [Revision and coverage](references/revisions.md) for a replacement, additional location, lighting pass or second framing. Before moving anything record the last accepted stage, the intended change and the objects that must stay fixed. Capture independent baseline and reopened states with [revision.py](scripts/revision.py). Prove unchanged marks outside the change and verify the replacement itself against physical requirements.

Where the production keeps a learning register, record reusable findings with their evidence and open tests when documenting the revision. Keep film measurements in the case study and project files.

## Establish the opening

Read the production's tool stack, studio playbook, asset inventory, articulation notes and current direction before relying on a handoff. Distinguish time zero from the world origin. Use the approved script when one exists. If the director wants the stage assembled first, use the latest treatment and label unresolved marks provisional. Reconcile them at script approval.

Make an inventory by location of the cast, wardrobe, set dressing, support surfaces, practical lights, props and their opening states. Include things outside the opening camera view. For each later entrance, handoff or state change, establish the initial location or offstage status. Keep later graphics, duplicate insert props and alternate performances out of the opening setup unless explicitly needed.

## Assemble the set

- Inspect the actual Blender collections, dimensions, dependencies, parents, pivots, rigs, visibility and linked instances. Count distinct usable designs separately from file versions. Check dressing embedded inside larger collections before marking anything missing.
- Work on a new numbered file. Preserve the original assets and all takes. Inspect any live scene before using it. Prefer a separate background session when starting from an existing file. Never clear or replace a user's open session.
- Keep reusable set and asset masters linked by relative `//` paths via [place_asset.py](scripts/place_asset.py). Give independently movable or rigged items minimal Library Overrides (`--override`). **Never Append** production assets or movable parts. Author any Geometry Nodes distributions (2+ repeated/modular/scattered items) inside the asset or set master per [geometry-nodes](../geometry-nodes/SKILL.md) and link that master into the stage rather than building new node distributions directly in a stage file. Exclude original placeholders and duplicate actors, tools or vehicles, and verify cameras and lights inherited from source collections.
- Existing cuts can supply poses and assembled props. Evaluate each pose at its own reference time and transfer it to the static stage. Preserve world transforms, local bone pose, object visibility and grip relationships. Exclude action tracks, cut markers, temporary shot fixes that no longer fit and hidden insert duplicates. After changing scenes, reacquire the active view layer before dependency updates.
- Choose a layout that lets the agent inspect, light and reset each location without disturbing another. Record locations and origins. Save the complete starting arrangement independently of a take.

## Put actors on their marks

Start with fixed surfaces, mounts, furniture and load-bearing props. Establish the prop's grip or contact point, then pose the actor to it with the production's rigging method. Preserve the independent motion of removable props. Verify reach, footing, gaze and the orientation of controls and screens. Inspect off-camera routes and both sides of contact points.

Check evaluated geometry in world space, including collection instances and their transforms. Bounds are useful for screening. Use actual surfaces for close clearances and distinguish intended contact from unwanted intersection. Examples include the centerline and depth of a seated socket, each wheel on the floor, a receiver in its cradle, the two ends of a hanging cord, and fingers clear of a display. Check hidden duplicates and inherited scale if placement looks wrong. A static contact check cannot certify a future motion.

Give the agent named inspection cameras for room geography, opposite angles and critical contacts. Keep the cameras independently movable. Use inspection stills to assess framing, light, reach and occlusion. These do not establish final cinematography.

## Prove the reset

1. Record source files, relative dependencies, active view, frame, important dimensions, prop states, transforms and pose bones, including evaluated instances. Preserve an independent pre-save reference.
2. Save at story time zero and open the numbered file in a fresh Blender process without running the build. Check missing data, relative paths, static state, active camera, actor poses and intended contacts. Compare the reopened marks with the saved reference using a stated numerical tolerance. Separate an unused import handle from a broken live dependency.
3. In a disposable session, move a camera and verify that nobody moves. Move one grouped prop, check which pieces follow, and verify the reset. Test another frame for inherited animation. Keep these tests out of the saved stage.
4. Inspect actual views from the reopened file. Report confirmed defects, provisional decisions and untested interactions separately. For each gap record the existing source, location, evidence, required change, affected action and a physical acceptance test. Avoid creating missing assets without authorization.
5. Hand off the stage path, camera guide, reset instructions, inspection evidence, outstanding asset needs and approval status. Keep creative approval with the director. Stop before animation unless explicitly authorized to continue.

## Asset Ownership & Placement

Always place approved assets and sets with [place_asset.py](scripts/place_asset.py) (relative `//` links from `production-registry.json`, with `--override` for animatable/movable assets and `--verify-reload` to prove reload integrity). Validate every stage with [ownership.py](../../tools/ownership.py). Single-asset flyer or product shots follow the exact same routine by linking the asset onto a minimal studio set master.
