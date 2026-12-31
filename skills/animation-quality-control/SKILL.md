---
name: animation-quality-control
description: Inspect Blender animation for grip drift, wrist twists, sliding feet, support, clearance, collision, interpolation and rotation discontinuities. Use for measurement or verification of poses and exported motion. Report failures without changing keys.
---

# Animation Quality Control

Gather measurements from a copy in background Blender. Use [motion_qa.py](scripts/motion_qa.py) and the [measurement guide](references/measurements.md). This skill runs locally with Blender Lab MCP. It does not start another MCP server.

1. Identify the exact scene revision, action slot, units, fps, sampled interval and intended contacts. Separate static poses, scheduled rehearsal poses and the delivered timeline. Choose clipping and drift tolerances for this asset and state them.
2. Record what must touch, what must stay clear, and when each relation changes. Measure the evaluated mesh and its support. Compare the hand to the moving handle using both position and angle. Check every frame of each declared plant.
3. Test the exact pose schedule sent to the renderer as well as isolated ranges. Include entry, release, cuts and return to rest. Verify reset and reopening. Whole-frame sampling cannot certify subframe motion.
4. Report failures by pose or frame with maximum error and units. Missing geometry, missing channels, skipped samples or unobserved actions remain open. Recheck evidence after any change. Never repair animation as part of an inspection.

Use [rehearsals and limits](references/tests.md) for practice cases and negative controls. Distinguish mechanical checks from acting quality, visual continuity, sound and the director’s approval.

## Ownership Provenance Check

Call `motion_qa.ownership_report()` (backed by [ownership.py](../../tools/ownership.py)) during motion QA to confirm every linked actor, prop, vehicle, and set resolves cleanly to its approved active revision and SHA-256 in `production-registry.json`.
