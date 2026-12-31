# Framing and words on screen

## Agree on the words for shots

People use camera terms differently. When one director said "pan out," they meant a wider frame with every word visible, not a camera turn. Say what the audience will see, then make it.

## Frame for the real screen

- Compose vertical and widescreen separately. Changing the output size crops one of them.
- On a tall screen keep faces, hands and lettering away from the edges. Apps cover the bottom and right side with buttons.
- Too close is a common first mistake. Check that the viewer can tell who it is and what they are doing.
- When the actor moves away from an obstacle, move the camera with them.
- Follow with focus when the subject changes. In one shot the camera panned from a silent phone to the mechanic and the focus went with it.
- Let the light explain itself. A phone screen should light the face looking at it.

## Measure framing across the shot

[camera_frame.py](../scripts/camera_frame.py) checks an existing camera against the subjects across sampled frames. It projects the subjects' evaluated bounds (or their mesh vertices with `--vertices`) and reports, frame by frame, anything that leaves the safe area, goes behind the camera or crosses the near or far clip plane. It also reports how much of the safe area the subjects fill, and `--min-fill` fails a shot where they are too small (underfill).

```text
blender -b shot_v003.blend --python skills/clip-production/scripts/camera_frame.py -- --objects Hero Phone --frames 1-240:4
blender -b shot_v003.blend --python skills/clip-production/scripts/camera_frame.py -- --objects Hero --frames 1-240:4 --safe 0.06 0.18 0.86 0.94 --min-fill 0.5
```

- `--safe` takes left, bottom, right and top as fractions of the frame (default `0.05 0.05 0.95 0.95`). For vertical video, make the bottom and right margins larger, as in the second example, so faces, hands and lettering stay clear of the app buttons.
- `--frames` accepts single frames and ranges with a stride, such as `1,12,24` or `1-240:4`; the end of a range is always sampled. Without it, only the current frame is checked.
- `--create NAME` fits a new static camera that keeps the subjects inside the safe area across all sampled frames, from `--azimuth`, `--elevation` and `--lens`. Add `--activate` to make it the render camera, and `--save framed.blend` to write the result to a new file.
- It prints one JSON object with `"pass"`, `"fill"`, `"bounds"` and the failing frames under `"failures"`. The exit status is 0 whenever the check ran, even when `"pass"` is false. Add `--require-pass` to exit with status 1 when `"pass"` is false.
- Bounds are boxes unless `--vertices` is used, so a passing result is a geometry check, not a judgment of composition. Still watch the draft.
- [camera_frame.py](../scripts/camera_frame.py) evaluates `depsgraph.object_instances` for Geometry Nodes host objects so instanced scatters, arrays, and curve distributions frame accurately without realizing instances.

## Words

- Check the **widest** word on the **last** frame of the hold, and on every frame it moves.
- Keep the whole logo and every line inside the frame until the film ends.
- Judge contrast against what is really behind the letters in every frame of the shot. A medium blue looked clear in a still but was as bright as the sky behind it, so it vanished on a phone. Dark gray was readable but the director didn't like it. White letters with a dark shadow worked in every shot.
- Give each line time to be read once at a normal pace.
- If the ending asks people to visit a site or call, show it **and** have the voice say it.
- Put words in the character's world and have the character notice them.
