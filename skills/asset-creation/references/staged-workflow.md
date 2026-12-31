# Staged Asset Workflow and Standards

Reference companion to [asset-creation](../SKILL.md). All rules are general Blender and apply to any visual style.

## Neutral gray clay review material

A neutral gray review shader is a standard modeling and sculpting inspection tool. It removes distracting color, reflections and dramatic lighting so silhouette, proportions and surface transitions can be judged honestly.

- **Base Color:** mid neutral gray (`0.5, 0.5, 0.5`)
- **Roughness:** `0.68` (soft matte shading with readable form rolloff)
- **Specular IOR Level:** `0.35`
- **Metallic:** `0.0`
- **Application:** apply non-destructively with `view_layer.material_override` during review renders so original material slots are never overwritten.

For lighting during gray-form gates, use balanced neutral lighting (a soft key at ~45°, subtle fill from the opposite side and a light back/rim to separate the silhouette from a neutral mid-dark background).

## Turnaround inspection angles

Render all four standard angles at every form gate:

1. **Front (`-Y`):** faces straight toward the camera from the negative Y side. Checks symmetry, proportions, stance and primary silhouette.
2. **Side (`+X`):** profile view. Checks depth, posture, jaw/muzzle/brow projection, rim thickness and contact flatness.
3. **Front 3/4:** ~35° yaw and ~12° elevation off front. Checks volume transitions and how the hero angle reads.
4. **Back (`+Y`):** rear silhouette. Checks unfinished geometry, hair/clothing back flow, seams and symmetry.

Frame each view from the evaluated world bounding box of the asset collection (including any Geometry Nodes instances via `depsgraph.object_instances`) with ~12–15% margin so nothing crops. When an asset contains 2+ repeated or modular components, author them as instanced Geometry Nodes inside the asset master per [geometry-nodes](../../geometry-nodes/SKILL.md).

## Gate 2 visual self-critique

Gate 2 is approved on how the gray form looks next to the reference, not on a script report. Before presenting Gate 2, critique the model yourself and fix what does not match.

### Side-by-side reference check (required)

When working from reference images or a design brief, place the reference directly beside the neutral gray clay **front** view, the **3/4** view and a **close-up crop of the face or key focal area**. Full-body turnaround thumbnails are too small to reveal proportion errors in the face and focal details. Write down every concrete silhouette and proportion mismatch before presenting Gate 2:

Whenever a reference image exists, generate this comparison with [asset_review.py](../scripts/asset_review.py) before presenting Gate 2. Pass `--reference <image_path>` together with `--render-dir <folder>` (and `--gray-override` for the neutral clay look):

```text
blender --background <asset>_v001.blend --python <skill>/scripts/asset_review.py -- \
  --collection <AssetCollection> --render-dir renders/<asset>_v001_gray --gray-override \
  --reference references/<asset>_reference.png --report renders/<asset>_v001_gray/report.json
```

Besides the four turnaround stills, the script writes three images into the render folder:

- `closeup_front.png`: a front close-up framing the upper part of the asset (face, head, upper body or key focal area).
- `compare_ref.png`: a side-by-side sheet of the reference, the front view and the front close-up, scaled without stretching.
- `overlay_front.png`: the reference fitted over the front view at partial opacity, so silhouette and proportion drift stands out.

Inspect `compare_ref.png`, `overlay_front.png` and `closeup_front.png` together with the front, 3/4 and back views, and use them for the written mismatch list. `--reference` needs `--render-dir`; without it the script stops with an error. The comparison images are inspection aids only: they do not score likeness, so judge the match yourself.

- **Characters and creatures:** head-to-torso ratio, chin/jaw/muzzle depth, eye sockets and 3D eye shape, ear shape/width/tips, collar/hood/clothing wrap around the neck and torso, and belly/limb volume.
- **Props and other hero assets:** primary silhouette, major part proportions and focal detail readability in gray clay.

Because Gate 2 parts are separate clay pieces (see [Modeling quality baseline](#modeling-quality-baseline)), revise only the part that is wrong, such as the head, an ear or a garment, without rebuilding the rest of the asset.

### Critique-and-rebuild pass

- Never rubber-stamp pass 1 on hero or character assets.
- Run at least one dedicated visual critique-and-rebuild pass that addresses every mismatch on the written list, saving each pass as a new numbered version.
- Repeat the side-by-side check and rebuild until major silhouette and proportion discrepancies are resolved, then show Gate 2 to the director together with the reference comparison.
- Stay lean on simple props: if pass 1 already matches the reference cleanly, do not force extra rebuilds.

### What the review script does not check

A clean report from [asset_review.py](../scripts/asset_review.py) only validates scale, grounding, origins and collection structure. It never validates likeness, anatomy or silhouette fidelity, so a passing report is never a reason to skip the visual critique.

## Modeling quality baseline

**Articulation-ready clay breakdown (Gate 2 default):**

- Break characters and articulated assets into separate, watertight, clearly named clay meshes at Gate 2 (for example `Head`, `Torso`, `Arm_L`, `Arm_R`, `Leg_L`, `Leg_R`, `Hand_L`, `Hand_R`, `Foot_L`, `Foot_R`, `Eye_L`, `Eye_R`, `Eyelid_L`, `Eyelid_R`, `Ear_L`, `Ear_R`, `Tail`, `Hoodie`). Do not fuse them into one solid body mesh.
- Include clean joint overlap or sockets (neck-to-head, shoulder, hip, wrist/ankle) so rotating parts during articulation never opens a visible gap.
- Build removable clothing, armor and accessories over a complete body underneath so garments can come on and off cleanly.
- Keep a single-piece continuous body mesh only when the director explicitly requests one, and even then keep eyes, teeth, hair, clothing and accessories as separate objects.
- Shape each separate part as a clean continuous form with real modeling tools, rather than leaving stacks of raw or floating primitive balls.
- Use non-destructive modifiers (`Mirror`, `Subdivision Surface`, `Bevel`, `Solidify`, `Weighted Normal`) while iterating, and verify shading normals before packaging.
- Keep separate functional pieces named clearly (for example `Head`, `Torso`, `Eye_L`, `Eye_R`, `Hair_Blockout`, `Hoodie`, `Grip_Handle`).
- Bevel hard edges so light catches them naturally; razor-sharp 90° edges read artificial under studio lighting.

## Hair and fur delivery rules

Choose the grooming method to match the **final delivery target** before leaving Gate 3:

| Target | Recommended method | Watch-out |
|---|---|---|
| Blender-native stills & video (EEVEE / Cycles) | Blender Hair Curves (clump, taper, frizz, Principled Hair BSDF) or stylized curve locks | Verify render time and memory before long animations; keep the approved Gate 3 massing for reference |
| GLB / FBX / game engine / web export | Hair cards with alpha/normal textures or modeled/sculpted tufts and clumps | Procedural Hair Curves and Blender shader nodes do **not** export natively — convert or author cards/tufts explicitly |
| Quick Blockout lane | Simple sculpted or curve massing labeled `BLOCKOUT` | Never present proxy massing as groomed hair or fur |

## Packaging standards

- **Collection:** one named root collection matching the asset (e.g. `Asset_Hero`, `Prop_Wrench`).
- **Scale:** applied `(1.0, 1.0, 1.0)` on mesh, curve and armature objects in the collection; verify real-world size in meters.
- **Origin:**
  - **Asset-level grounding and root pivot:** the assembled asset rests on `Z = 0`, centered on `X = 0`, facing `-Y`. Any root empty or armature sits at `(0, 0, 0)`.
  - **Articulated sub-parts:** an individual movable part may place its object origin either at `(0, 0, 0)` or at its natural joint pivot (for example the shoulder, neck base or eye center), so it rotates cleanly. Either way, the sub-part origin must stay inside or near the asset's bounding volume. Do not move every part's origin onto the floor.
  - Props and products: functional resting surface on `Z = 0` or the exact grip/mount pivot, facing `-Y` where directional.
- **Cleanliness:** no studio review lights, turnaround cameras, reference empties or unused test meshes inside the exported/linkable asset collection.
- **Versioning:** save every approved gate as its own numbered `.blend` (for example `asset_v001.blend`, `asset_v002.blend`). Never overwrite an approved version.

## Mesh-health check (optional)

At Gate 6, or before an export, [qa_check.py](../scripts/qa_check.py) can check the mesh and material health of one asset. It looks for z-fighting, detached or floating parts, inward or inconsistent normals, non-manifold and degenerate geometry, duplicate vertices, unapplied or negative scale, UV problems, unweighted vertices on rigged meshes, and material problems such as empty slots or missing texture files.

```text
blender -b asset_v006.blend --python skills/asset-creation/scripts/qa_check.py -- --objects Head Body --profile render
```

- Keep the default `--profile render` for Blender-native assets. It treats missing UVs as a warning and skips open boundaries, so clay and lookdev assets are not failed for things they do not need yet. Faces with no material assigned are still an error in every profile, so give clay parts the gray review material first. Use `--profile game` only when the asset is going to a real-time engine that needs UVs and applied scale. `print` and `roblox` are also available.
- Pass the mesh objects of **one** asset with `--objects`. Without names it checks the selected meshes, or all visible meshes if nothing is selected, and a floor, set piece or review helper in that set can be reported as a detached part.
- Characters built as separate clay parts are checked together. Parts that touch or overlap within the contact tolerance pass; a part that does not touch the rest is reported as floating, and a part fully enclosed inside another (such as an eye inside a head) is only a warning.
- It prints one JSON object. `"pass": false` means it found errors, listed under `"errors"`; `"warnings"` lists lesser issues. The exit status is 0 whenever the check ran, even when `"pass"` is false. Add `--require-pass` to exit with status 1 when `"pass"` is false. Execution errors print `"ok": false` and exit 1.
- It checks mesh and material health only. It does **not** check visual likeness, anatomy, silhouette or style, and a passing result never replaces the director's review or the [asset_review.py](../scripts/asset_review.py) structure checks.
