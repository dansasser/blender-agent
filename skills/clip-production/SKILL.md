---
name: clip-production
description: Plan, render, review, join, lock and export short Blender clips. Use for draft renders, five-second clips, ten-second reviews, contact sheets, camera cuts, framing for vertical or widescreen, readable on-screen words, re-rendering only what changed, joining clips, adding a mix and checking a final video file.
---

# Clip Production

Get to a finished film in short pieces the director can actually judge. The clip length, frame rate and size come from the project brief. The numbers here are the ones that worked: 24 frames a second, 120-frame clips, 1080 × 1920.

## The loop

1. **Plan** each five-second clip: what the audience sees, where it cuts and what they hear.
2. **Draft** two clips at half size and show them as ten seconds. Say it is a draft and whether it has sound.
3. **Listen.** Change only what the director names. Save their words as they said them.
4. **Re-render only the changed frames** in a new version. Prove the approved ones did not move.
5. **Join** what is approved: ten seconds, then thirty, then the whole film.
6. **Lock.** Once the director approves and says go, render the approved clips full size in the background while work continues. Locked clips open again only when the director says so.

Read [framing and words on screen](references/framing.md) before setting cameras or lettering.

## The commands

Resolve the script folder from this skill. Give every output a new version number. Nothing here overwrites a file.

```sh
blender -b shot-v002.blend --python draft.py -- renders/v002/clip01 --percent 50 --start 0 --end 119
blender -b --factory-startup --python compare.py -- shot-v001.blend shot-v002.blend --start 0 --end 119
python movie.py match renders/v001/clip01 renders/v002/clip01 --start 0 --end 119
python movie.py frames renders/v002/clip01 clip01-v002.mp4 --fps 24
python movie.py join 0-10s-v002.mp4 clip01-v002.mp4 clip02-v002.mp4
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

Use [the final review](references/final-review.md) on the exported file. Give the director a clickable link **and** the plain path, what changed, and what is still open.
