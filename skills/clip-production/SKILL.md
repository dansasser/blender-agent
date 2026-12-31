---
name: clip-production
description: Plan, render, review, join, lock and export short Blender clips using a visual-first pyramid block-approval workflow (10s -> 30s -> 60s). Use for low-res visual-only draft renders, five-second or ten-second clips, stitching approved blocks with FFmpeg, contact sheets, camera cuts, framing for vertical or widescreen, readable on-screen words, re-rendering only what changed, adding a mix and checking a final video file.
---

# Clip Production

Get to a finished film in short low-resolution pieces the director can actually judge. Never render the whole film in one shot. The clip length, frame rate and size come from the project brief. The example numbers below use 24 frames a second, 1080 × 1920 final output and half-size drafts.

## Visual-first by default

Draft review clips and rolled-up blocks are **visual-only (no sound yet)** by default unless the director explicitly asks to include sound early. Lock visual continuity, cuts and pacing first, then add sound (using LoopCraft/SoundCraft or whatever audio workflow the director prefers) and full-resolution renders after the visual blocks are approved.

## The pyramid block-approval loop (10s → 30s → 60s → …)

1. **Plan** each short clip (typically **10 seconds**, or 5s/10s as the director prefers): what the audience sees, where it cuts and how it connects to neighboring clips.
2. **Draft at half size (visual-only).** Render one short low-resolution review clip at a time. Label it clearly as a visual-only draft (no sound yet) unless sound was requested.
3. **Approve one clip at a time.** Listen to notes, change only what the director names and save their words verbatim. When fixing a clip, **re-render only the changed frames** in a new version and prove the approved ones did not move.
4. **Roll up three 10s clips into a 30s block.** Once **three 10s clips** are approved one by one, stitch them with `movie.py join` into **30s Block 1** and show the continuous 30 seconds for approval—cuts and pacing often feel different when watched in order.
5. **Set 30s Block 1 aside and build 30s Block 2.** Build and approve the next **three 10s clips** one by one, then stitch them into **30s Block 2** for approval.
6. **Roll up two 30s blocks into a 60s block.** Once **30s Block 1** and **30s Block 2** are approved, stitch them into a **60s Block** and review the middle seam and flow for approval. Continue rolling up approved blocks the same way until the full visual cut is locked.
7. **Add sound and lock full-size renders last.** Only after the visual blocks are approved, add sound (if not already mixed in, e.g. with LoopCraft/SoundCraft or the project's chosen audio tool) and run full-resolution renders in the background. Locked clips reopen only when the director says so.

Read [framing and words on screen](references/framing.md) before setting cameras or lettering. To measure safe areas, clipping and underfill across the frames of a shot, see [Measure framing across the shot](references/framing.md#measure-framing-across-the-shot).

## The commands

Resolve the script folder from this skill. Give every output a new version number. Nothing here overwrites a file.

```sh
# 1. Half-size visual-only draft clip, change check and encode
blender -b shot-v002.blend --python draft.py -- renders/v002/clip01 --percent 50 --start 0 --end 119
blender -b --factory-startup --python compare.py -- shot-v001.blend shot-v002.blend --start 0 --end 119
python movie.py match renders/v001/clip01 renders/v002/clip01 --start 0 --end 119
python movie.py frames renders/v002/clip01 clip01-v002.mp4 --fps 24

# 2. Pyramid roll-ups (re-encoded joins, visual-only until visual cut is approved)
python movie.py join 30s-block01-v001.mp4 clip01-10s-v002.mp4 clip02-10s-v001.mp4 clip03-10s-v001.mp4
python movie.py join 30s-block02-v001.mp4 clip04-10s-v001.mp4 clip05-10s-v001.mp4 clip06-10s-v001.mp4
python movie.py join 60s-block01-v001.mp4 30s-block01-v001.mp4 30s-block02-v001.mp4

# 3. After visual blocks are approved: add sound and verify full-size export
python movie.py sound film-v002.mp4 mix-v001.wav film-v002-sound-v001.mp4
python movie.py check film-v002-sound-v001.mp4 --size 1080x1920 --fps 24 --frames 1440 --sound
```

| Trap | What to do |
|---|---|
| The first frame after a cut shows the old camera | Render one frame at a time with the camera set for each. `draft.py` does this |
| Renders land in the root of the drive | Give Blender a full path. `draft.py` does this |
| The joined film stops at the first join on a phone | Re-encode the join. Never stream copy it. `movie.py join` does this |
| A fix changes a pose the director already approved | Restore the key's handles, hold the last approved pose, then run `compare.py` |
| A color change makes everything look changed | Positions match, so run `movie.py match` on the rendered frames too. Re-render only the frames that show it |
| The final render comes out small | Check for 100% and the right folder before a long render |

Time one frame before a long render and tell the director how long the rest will take. Run it in the background.

## Check before you show it

Use [the final review](references/final-review.md) on the exported file. Give the director a clickable link **and** the plain path, what changed, whether the file is visual-only or includes sound, and what is still open.

## Render Ownership Gate & Provenance

[draft.py](scripts/draft.py) and [camera_frame.py](scripts/camera_frame.py) run [ownership.py](../../tools/ownership.py) before rendering or framing and hard-stop with a structured violation report (`failing_object`, `expected_source`, `observed_source`, `repair_required`) if any production asset is appended, localized, duplicated, missing, stale, has a broken driver, or uses a local Geometry Nodes source or undocumented `Realize Instances`. `camera_frame.py` also evaluates Geometry Nodes instances (`depsgraph.object_instances`) so instanced dressing and arrays frame accurately. On valid renders, `draft.py` records render provenance (scene SHA-256, camera, action, frame range, and linked asset revisions/SHAs) in `production-registry.json` so master promotions automatically flag affected renders as `stale: true` while leaving locked footage untouched on disk.
