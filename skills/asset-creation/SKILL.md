---
name: asset-creation
description: Create or rebuild reusable Blender assets (characters, mascots, props and products) in any visual style. Asks the director to choose Quick Blockout or Professional Asset Build, enforces neutral gray-form stop-and-review gates before lookdev, hair/fur grooming or rigging, validates collections/scale/origins, and packages versioned .blend files with optional GLB/FBX exports.
---

# Asset Creation

Build reusable, clean Blender assets under the director's review. Works for characters, mascots, props and products in any visual style (realistic, stylized or graphic). Never lock a project into a single look, and never combine modeling, materials, hair/fur grooming, rigging and export into one unreviewed pass.

## Before you start

1. **Check the project library first.** Look inside the project's approved asset folders before creating anything new. Reuse or revise an existing asset only with the director's approval, and never overwrite an approved version.
2. **Confirm the brief.** Record:
   - Asset category (character, mascot, prop, product) and intended shots or actions
   - Visual style target and any reference images or existing base meshes
   - Real-world dimensions (meters) and front orientation (`-Y` forward, `+Z` up)
   - Delivery target: Blender-native renders only, or real-time/export formats (GLB, FBX, USD)
   - Project folder chosen with the director (never default user projects into `ArtCraft` or an unrelated app folder)
3. **Focus on the connected Blender instance.** Ignore unrelated open Blender windows on the computer unless the director explicitly directs you to one.

## Choose the lane (required)

Before modeling, ask the director which lane they want (unless they already named one):

| Lane | When to use | What you deliver |
|---|---|---|
| **Quick Blockout** | Placeholders, camera tests, layout checks or early staging | Fast primitives or simple proxy forms, explicitly labeled **BLOCKOUT** in the name, report and preview. Never present it as a finished hero asset. |
| **Professional Asset Build** | Reusable hero characters, mascots, props or products | Staged modeling with hard visual checkpoints. Stop and wait for director approval after every gate below. |

## Professional Asset Build (staged gates)

Consult [Staged workflow and standards](references/staged-workflow.md) for gray review shader setup, turnaround angles, hair/fur delivery rules and packaging standards. Run [asset_review.py](scripts/asset_review.py) to validate collections and render neutral gray 4-angle stills.

Never skip ahead past an unapproved gate.

### Gate 1 · Starting point
Confirm references, real-world scale, `-Y` front orientation, delivery target and starting geometry:
- An approved clean base mesh or existing `.blend` asset, **or**
- A fresh modeling blockout built from structured forms.

If anything material is missing or ambiguous, **stop** and ask before creating geometry.

### Gate 2 · Primary gray form
Build the overall silhouette and proportions using a **neutral gray clay review material** (standard sculpting/modeling inspection shader so form reads clearly without color or dramatic lighting).
- Break the silhouette into clean anatomical or structural parts (for characters: head, torso, arms, legs, hands/feet and major landmarks such as eye sockets, brow, nose/muzzle and jaw; for props/products: primary chassis, housings, grips, joints and moving parts).
- **Build characters and articulated assets as separate, articulation-ready clay pieces by default, right at Gate 2.** Do not fuse a character into one solid body mesh. A single solid piece cannot be articulated, and separate pieces let the director point to one part (for example the face, head, an arm, an eye or a garment) and have only that piece revised without disturbing or re-sculpting the rest of the model.
  - Typical separate parts for an articulated character: head, neck/torso, arms, legs, hands/feet/hooves, removable eyes and eyelids, ears, tail, and removable clothing and accessories built over a complete body underneath.
  - Give each joint a clean overlap or socket (neck-to-head, shoulder, hip, wrist/ankle) so rotating a part later never opens a visible gap.
  - Use a single continuous deforming body mesh only when the director explicitly asks for one. Even then, keep eyes, teeth, hair, clothing and accessories as separate objects.
  - See [Articulation-ready clay breakdown](references/staged-workflow.md#modeling-quality-baseline) for naming and joint details.
- Shape each part as a clean continuous form with real modeling tools (`Mirror`, `Subdivision Surface`, extrude, loop cuts, inset, bevel, bridging, curves or sculpt/remesh). Do not leave overlapping stacks of raw primitive spheres and cylinders.
- Save a new numbered version (e.g. `<asset>_v001.blend`).
- Render **front, side, 3/4 and back** neutral gray inspection stills and report real-world dimensions.
- **Mandatory side-by-side reference check before Gate 2.** Whenever a reference image exists, run [asset_review.py](scripts/asset_review.py) with `--render-dir <folder>` and `--reference <image_path>`, then visually inspect `compare_ref.png` (reference, front view and front close-up side by side), `overlay_front.png` (reference blended over the front view) and `closeup_front.png` alongside the turnaround views before presenting Gate 2. Compare the reference directly against the neutral gray clay **front** view, **3/4** view and a **close-up crop of the face or key focal area**, not just full-body turnaround thumbnails. Write down every concrete silhouette and proportion mismatch before presenting Gate 2:
  - For characters and creatures: head-to-torso ratio, chin/jaw/muzzle depth, eye sockets and 3D eye shape, ear shape/width/tips, collar/hood/clothing wrap around the neck and torso, and belly/limb volume.
  - For props and other hero assets: primary silhouette, major part proportions and focal detail readability in gray clay.
- **Visual critique-and-rebuild pass before showing Gate 2.** Never rubber-stamp pass 1 on hero or character assets. Run at least one dedicated visual critique-and-rebuild pass that fixes the listed mismatches, and repeat it until major silhouette and proportion discrepancies are resolved before showing Gate 2 to the director. Stay lean on simple props where pass 1 already matches cleanly. See [Gate 2 visual self-critique](references/staged-workflow.md#gate-2-visual-self-critique).
- A clean [asset_review.py](scripts/asset_review.py) report only validates scale, grounding, origins and collection structure. It never validates likeness, anatomy or silhouette fidelity.
- **STOP.** Wait for the director's explicit approval of the primary form before adding secondary detail or materials.

### Gate 3 · Secondary form and hair/fur blockout
Refine features, clothing/armor/panel shapes, seams, recesses, bevels and structural transitions in neutral gray.
- For characters or mascots with hair or fur, block out the **volume, parting, silhouette and flow** as sculpted or curve-based masses in neutral gray — not final individual strands.
- Save a new numbered version.
- Render updated 4-angle turnarounds plus close-ups of key features (face, hands, hero details).
- **STOP.** Wait for director approval before starting lookdev or color shading.

### Gate 4 · Lookdev (materials, eyes and UVs)
Only *after* the gray form is approved:
- Create clean UVs and build PBR or procedural materials appropriate to the style target (for characters: skin shading/subsurface scattering where suited, layered eyes with cornea/iris/pupil, clothing roughness and weave variation).
- Review under neutral studio lighting first so colors and roughness read honestly.
- Save a new numbered version and render neutral-lit 4-angle stills and close-ups.
- **STOP.** Wait for director approval before grooming or final detail.

### Gate 5 · Detail and grooming
Step up the approved hair/fur blockout (and fine surface detail) to the exact level requested:
- **Blender-native renders:** use Blender Hair Curves with clumping, taper, frizz and Principled Hair BSDF (or matching geometry curves).
- **GLB / FBX / real-time export:** use **hair cards** or **modeled/sculpted tufts** with baked maps — never rely on Blender-only hair particle/curve shaders surviving export.
- Save a new numbered version and render close-ups plus turnarounds.
- **STOP.** Wait for director approval before final packaging.

### Gate 6 · Clean asset package
1. Put the asset inside **one clearly named collection** (no loose top-level objects).
2. Apply scale (`1, 1, 1`) and verify clean object naming and modifiers.
3. Set a sensible origin: the assembled asset rests on `Z = 0`, centered between the feet and facing `-Y` for characters/mascots (any root empty or armature at `(0, 0, 0)`); resting surface or grip/contact point for props/products. Individual articulated parts may keep their origin at their own joint pivot (see [Packaging standards](references/staged-workflow.md#packaging-standards)).
4. Remove or keep out stray studio lights, cameras and test helpers from the asset collection.
5. Run [asset_review.py](scripts/asset_review.py) to confirm scale, bounds, origin and clean collection structure.
6. Save a versioned master `.blend` (never overwrite previously approved versions), deliver inspection stills and export GLB/FBX **only if requested**.
7. Optional mesh-health check before packaging or export: run [qa_check.py](scripts/qa_check.py) on the asset's meshes (see [Mesh-health check](references/staged-workflow.md#mesh-health-check-optional)).
8. Record the approved version, relative path, dimensions, export status and known limits in the project's `PROJECT.md`.

## Rigging handoff

Do **not** rig inside the same pass as initial modeling. Once the director approves the packaged asset:
- Hand off body, limb, prop and movement setup to [character-articulation](../character-articulation/SKILL.md).
- Hand off facial controls and expression sheets to [facial-rigging-and-expressions](../facial-rigging-and-expressions/SKILL.md).

## Repeated & Modular Asset Assemblies (Geometry Nodes)

When an asset master itself contains **2+ repeated or modular parts** (slats, rivets, shelving modules, repeated trim, parametric brackets, or scatter dressing), build those repetitions inside the asset master with [geometry-nodes](../geometry-nodes/SKILL.md) and [build_geometry_nodes.py](../geometry-nodes/scripts/build_geometry_nodes.py) instead of duplicating geometry in Python. Keep outputs as unrealized instances unless an explicit `blenderbot_realize_reason` custom property justifies realizing them, and keep exposed modifier input names stable because [promote.py](scripts/promote.py) tracks them in the compatibility signature.

## Master Promotion, Compatibility & Rollback

Every approved asset master is registered and promoted with [promote.py](scripts/promote.py), which stores immutable releases under `assets/<category>/<id>/releases/<id>-v00X.blend` and atomically updates the canonical active master `assets/<category>/<id>/<id>_approved.blend` (cross-platform, no symlinks). Promotion verifies dependency closure (no embedded duplicates of other registered assets) and checks structural compatibility (collections, objects, meshes, bones, rig custom properties, shape keys, and driver validity). Incompatible structural changes stop promotion with a migration report instead of silently breaking scenes. Use `promote.py rollback` to restore any prior immutable release cleanly.
