---
name: character-articulation
description: Pose and move Blender characters and the props they hold. Use for reaching, gripping, walking, sitting, standing, pushing, turning, looking, reacting, feet or hands in the wrong place, limbs that detach or twist, and actors passing through the set. Includes finding the real cause when a body part or prop looks wrong.
---

# Character Articulation

Make the body do the job in the story, with every hand, foot and prop where it belongs. Work on a new numbered copy. Follow the production's review steps before building on a movement.

## Before posing

1. **Measure the real rig.** Find where the visible mesh bends and check it against the bone. A bone or object name can be wrong. Record the way the fist and boot face at rest.
2. **Name what touches and when.** List each foot plant, grip, seat and head rest with its first and last frame.
3. **Start from the approved pose.** Match the last pose before this one, including face, eyes and grip.

If something already looks wrong, read [finding the cause](references/finding-the-cause.md) before moving any keys.

## Pose the limbs

Use [limbs.py](scripts/limbs.py), explained in the [posing guide](references/posing.md). It places the wrist or ankle exactly, points the elbow or knee where you ask and reports how far short a reach falls. Blender's own IK solver struggled with legs that are straight at rest. It bent the actor's knees down through the floor and sank his boots up to 21 cm. The two-bone solve on every frame fixed it.

- Set four things for every hand: wrist position, elbow direction, the way the hand points and the way the curled fingers face.
- Pose **both** arms on purpose in every shot. A forgotten arm hangs like a doll's.
- Plan each footstep on the floor first, then move the hips over the feet. Keep a planted foot flat and still until it lifts.
- Let the prop lead once the hand has it. Move the prop, then place the hand from the prop.
- Aim the eyes at something real. The eyes arrive first, then the head.
- A solve that reports a miss needs a closer body. Don't stretch the arm.

## Check the whole path

Run both checks on every frame, not just the key poses. Resolve the script folder from this skill.

```sh
blender -b shot.blend --python floor_check.py -- --actor "Actor" --start 0 --end 119
blender -b shot.blend --python clearance_check.py -- --actor "Actor" --obstacle "Car" --start 0 --end 119
```

**OPEN** means nothing was checked on some frames. Fix the name you gave it. Neither check sees a hand that looks unnatural, so render it and watch. For grip drift, foot sliding and sudden turns use the `animation-quality-control` skill if it is installed.

When the actor hits the set, change the action before the numbers. A hat went through a car bumper as the actor sat up. The fix was to roll him clear of the bumper first, raise his head less while he was close, and move the camera with him.

## Show the acting

Read [acting without words](references/acting.md) for reactions, comic timing, loose props and contact with a phone or screen.

## Minimal Library Override Boundary

Individually rigged and animated characters are an explicit exception to the [geometry-nodes](../geometry-nodes/SKILL.md) instancing rule: keep hero/animated characters as direct linked Library Overrides (`--override`) so bones, shape keys, and motion paths remain individually animatable (use Geometry Nodes only for background crowd/filler copies that do not require individual rig animation).


Animate characters through linked minimal Library Overrides (`pose.bones`, root transforms, rig custom properties, local `Action`/`action_slot`, and attachment constraints). Never localize body/head meshes, shape keys, drivers, or armature rest data in a stage scene; edit those only on the approved character master and promote via [promote.py](../asset-creation/scripts/promote.py).
