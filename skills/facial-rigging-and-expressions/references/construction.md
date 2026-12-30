# Construction and fitting

## Recover the actor first

Start with a versioned copy. Identify the rig, head, eye centers and radii, visible forward direction, mouth plane, and which bones drive gaze and brows. Record matrices in a consistent space and sample the neutral face from front, three-quarter, profile and the production angle. Inspect glints, cap, hair, cheeks and scarf. Check that the proposed eye and mouth parts follow the head through a temporary pose and reset. Do not remove an existing mouth until the replacement and its target have been identified in the copy.

Measure the actual model’s local axes, units, attachment points and surface spacing before placing any controls.

## Controls and drivers

Use the integer **Face pose** as an audition selector. Zero and sixteen cleared sliders restore rest. Each slider adds to the selected expression's offset and clamps to its range. A positive slider can appear inactive on a saturated preset. Test against zero first.

| Sliders | Range | Result |
|---|---|---|
| Blink L/R | 0 to 1 | Closes both lids on that side |
| Upper L/R and Lower L/R | −1 to 1 | Positive narrows, negative opens |
| Brow lift L/R and Brow tilt L/R | −1 to 1 | Lift changes height, positive tilt draws the inner end down |
| Jaw open | 0 to 1 | Opens the stylized surface mouth |
| Mouth width, Smile, Crooked | −1 to 1 | Spread, raise corners, or offset the two corners in opposite directions |
| Teeth and Tongue | 0 to 1 | Reveal details inside the aperture as it opens |

Store five preset offsets per slider. Combine them with the manual value and clamp to the declared range. Use simple drivers with local targets. Update the rig and view layer before sampling.

Map selectors by expression meaning. Keep a neutral pose and record the other five presets in the actor’s control map. Tune brows and lids together before the mouth.

## Eyes and brows

1. Fit two curved shells around each eye with a slight overlap at closure. Reverse winding for the lower lid. Choose the rotation axis from the eyeball and lid geometry. Close it in front of the pupil and glint. A clear fully closed lid can still clip at a quarter blink.
2. Test eye extremes at the actual gaze. Keep pupils, glints and eye centers aligned.
3. Calibrate iris travel on the curved eye at the limits of gaze. Preserve the existing gaze control and its rest offset.
4. Retain the brow bone. Convert a desired lift and signed tilt through the brow's local basis before writing shape keys. Check the inner ends independently against hair, eyes and headwear.

## Mouth and attachment

Include bone length when computing the parent inverse. Verify the new attachment on the posed head. For a surface mouth, work on the face curvature. Build a common grid with fixed vertex order for the aperture, teeth and tongue. Shape width, smile curvature, asymmetry and opening on corresponding rows. Project toward the face along the local forward-to-surface axis, then add thickness and bevel. Verify normals and projection at the extreme corners.

Measure depth from the actual face surface. Multiply each detail's reveal by jaw opening and recess it at rest. Check the closed side view for stray edges. Inspect narrow rounded shapes for crossed lips or floating interiors and wide openings against nose and scarf. A skeleton with a moving jaw needs its own solution.

## Fit back to the set

Author and test facial updates on the actor master, then promote via [promote.py](../../asset-creation/scripts/promote.py) (which checks bone, slider, shape-key, and driver compatibility before updating `<id>_approved.blend`). In stage scenes, link the approved actor collection with minimal Library Overrides via [place_asset.py](../../stage-setup/scripts/place_asset.py) rather than appending locally, and verify with [ownership.py](../../../tools/ownership.py).

Check the entire actor’s wardrobe, headwear, hand attachments and prop contacts across every expression. Include oblique views and recheck dependent labels and displays.

Keep the review camera, lights and temporary fit out of the permanent stage. Record which asset actually occupies each mark.
