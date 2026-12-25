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

Frame each view from the evaluated world bounding box of the asset collection with ~12–15% margin so nothing crops.

## Modeling quality baseline

- Start organic characters from a clean base mesh or continuous subdivision/sculpt-remesh blockout rather than leaving separate floating primitive balls.
- Use non-destructive modifiers (`Mirror`, `Subdivision Surface`, `Bevel`, `Solidify`, `Weighted Normal`) while iterating, and verify shading normals before packaging.
- Keep separate functional pieces named clearly (for example `Body`, `Eye_L`, `Eye_R`, `Hair_Blockout`, `Hoodie`, `Grip_Handle`).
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
  - Characters and mascots: world origin `(0, 0, 0)` centered between the feet with `Z = 0` on the ground plane, facing `-Y`.
  - Props and products: functional resting surface on `Z = 0` or the exact grip/mount pivot, facing `-Y` where directional.
- **Cleanliness:** no studio review lights, turnaround cameras, reference empties or unused test meshes inside the exported/linkable asset collection.
- **Versioning:** save every approved gate as its own numbered `.blend` (for example `asset_v001.blend`, `asset_v002.blend`). Never overwrite an approved version.
