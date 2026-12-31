# The Blender studio playbook

| Tool contact | Prop at rest | Eye line |
| --- | --- | --- |
| ![Mechanic under the raised vehicle with the socket seated](images/ratchet.jpg) | ![Red receiver in its cradle with the coiled cord relaxed](images/handset.jpg) | ![Caller looking down at the phone in the kitchen](images/caller.jpg) |

*Fig. 01* · **From the bay to the kitchen** · The socket must stay seated, the receiver must lift and the caller’s gaze must land on the screen.

**You direct. The agent does the work.** Start by asking what you already have. A character, a tool and a furnished kitchen all belong in the asset library. You should be able to open the set tomorrow, change one thing and shoot another take.

The examples come from a real film about a mechanic in a repair shop and a caller in her kitchen. The “Ask the agent” boxes are things you can say. Swap in your own characters and props.

| Part | What you decide | Evidence from this production |
|---|---|---|
| [1 · Studio setup](#1-studio-setup) | Can the agent reach the right scene and tools? | Connections tested on an existing host |
| [2 · Asset library](#2-asset-library) | What can we reuse and what needs work? | Demonstrated |
| [3 · Sets](#3-sets) | Can the action happen in this space? | Demonstrated |
| [4 · Characters and props](#4-characters-and-props) | Do they look and move right? | Demonstrated in silent rehearsals |
| [5 · Script](#5-script) | What happens and in what order? | Demonstrated on the first cut |
| [6 · Production stage](#6-production-stage) | Where does everything start? | Demonstrated |
| [7 · Voices](#7-voices) | Who voices each character? | Demonstrated on the first cut |
| [8 · Animation](#8-animation) | Does the performance work with the voices? | Demonstrated on the first cut |
| [9 · Sound and music](#9-sound-and-music) | What should the audience hear? | Demonstrated. Final master still to come |
| [10 · Final review and delivery](#10-final-review-and-delivery) | Is this the exact file you want to release? | Drafts demonstrated. Final delivery still to come |

**About the evidence.** The agent made a full 60-second cut with voices, effects and music, all as drafts. The director then chose to rebuild the film with better acting. The lessons here come from both. Nothing has been mastered or released yet, so the last steps are marked that way.

**New to Blender?** Start with Part 1. **Already connected?** Go straight to the [asset inventory](#2-asset-library). **Coming back to a project?** Ask the agent to identify the last approved version, the latest candidate and the decision still waiting for you.

## 1 Studio setup

**Tested on one host.** The [setup guide](SETUP.md) covers Blender, the two sides of the Blender Lab MCP connection, project skills and optional extensions. Follow the [readiness checklist](READINESS.md) before letting the agent change anything. Use the [field guide](FIELD_GUIDE.md) for shortcuts and troubleshooting.

![Your agent contacts the Blender Lab server, which reaches the open scene via the add-on or starts a separate process on a saved copy.](images/connections.svg)

*Fig. 02* · **Check the window and the file** · The live route sees the open scene. The background route reads what was saved.

Give the agent the [package instructions](../AGENTS.md) and your project brief. If you’re starting fresh, use the [starter brief](../templates/project/PROJECT.md). Keep your film in its own folder, separate from this package.

> **Ask the agent** · Read my brief. Tell me which project you’re in, what’s open in Blender and which saved file you can inspect separately. List the skills this host actually finds. Leave everything unchanged.

Compare the live object names with the **Outliner**, the list in the upper right of Blender. A background check opens the saved file, so it won’t show changes you haven’t saved. If the two answers don’t match, find out which version is right before anyone edits.

| Skill to look for | What it helps the agent do |
|---|---|
| `asset-creation` | Build reusable assets in two lanes (Quick Blockout or Professional Asset Build) with gray-form approval gates |
| `set-creation` | Build and assemble reusable locations with relative-path library links before staging |
| `geometry-nodes` | Build non-destructive, instanced Geometry Nodes setups for repeated, modular, or scattered elements (2+ copies) |
| `stage-setup` | Place assets, record starting positions, change a set and verify the reset |
| `facial-rigging-and-expressions` | Fit controls and compare still expressions on a compatible character |
| `editable-motion-paths` | Revise existing motion on a copy using the matching Blender extension |
| `character-articulation` | Pose arms, legs and props, act without words and find why something looks wrong |
| `animation-quality-control` | Measure contacts, sliding, drift and sudden turns |
| `clip-production` | Draft, join, compare, lock and check clips |
| `voice-production` | Cast voices, record lines and check they fit |
| `sound-design` | Build effects on exact frames |
| `mix-and-master` | Balance voices, effects and music and measure the master |

Ask which skills your current job needs. Being in the ZIP doesn’t mean a skill is installed, so have the agent confirm it can use each one.

**Ready to proceed** when the agent can identify the correct scene, the intended saved copy and the tools for the requested job. If you’re discussing an idea, say so. An agent should wait for an assignment before building it.

## 2 Asset library

**Demonstrated.** Begin with the inventory, even if you have a clear picture of the film in your head. A phone on the shelf might look finished until someone has to pick it up.

> **Ask the agent** · Check our library for the actors, vehicles, tools, phones, locations and materials we need. Show me what we can use, what needs a change and what’s missing. Don’t build anything yet.

For each one, ask which version it is, what it can do, what’s been checked and what you need to decide. List every location, even one that’s only in a single shot.

| What the agent finds | Next instruction you can give |
|---|---|
| The right asset already exists | Link that version using a path relative to the scene. Check that it reopens. |
| It looks right but cannot perform the action | Name the missing movement. Authorize a new version and protect the original. |
| It is missing | Agree on the appearance and required actions. Have the agent build it in Blender and return inspection views. |

**Two lanes for new assets.** Use [asset-creation](../skills/asset-creation/SKILL.md) whenever something is missing or needs rebuilding. Pick **Quick Blockout** for fast placeholders and camera tests (labeled as a blockout), or **Professional Asset Build** for reusable hero assets with hard stop-and-review gates: starting point, primary neutral gray form (front, side, 3/4 and back), secondary form and hair/fur massing, lookdev, grooming/detail (matched to Blender-native vs. GLB/FBX delivery), and clean asset packaging. Never combine modeling, materials, hair/fur, rigging and export into one unreviewed pass. Keep the project folder where the director chooses—never default it into an unrelated app folder.

For a new asset, check scale against its surroundings, recognizable part names, the material finish and the parts that should move separately. A **pivot** is the point a part rotates around. A sign can look perfect at rest and still turn around the wrong point.

**What happened with the smartphone.** The side view showed a rim, but the front looked flat. The director wanted one physical phone that held up from every angle. The agent raised the case above the glass, recessed the display and checked the same object from three angles. On this model the lip measured 1.15 mm. The agent also checked that the thumb could tap the screen and swipe without catching the rim. The revised phone was approved.

| Before | Revised | Three-quarter | Profile |
| --- | --- | --- | --- |
| ![Original calling screen with a thin dark edge](images/phone-before.jpg) | ![Revised front showing rounded raised teal case](images/phone-after.jpg) | ![Recessed glass and bezel at an angle](images/phone-angle.jpg) | ![Deep teal side of the same phone with fingers behind it](images/phone-side.jpg) |

*Fig. 03* · **Read the rim from the front** · Compare the same calling screen. Follow the teal lip from the front around the corner to the edge.

**Blender tip** · Pick the object in the Outliner, move your pointer over the 3D Viewport and choose **View → Frame Selected**. Orbit around it. Compare the silhouette and material edges from the front, side and an angle between them.

**Decision** · Approve the exact asset version or describe what looks wrong. Have the agent write down where the file is, how to control it and what it’s approved for. Keep a picture of it to compare against later.

## 3 Sets

**Demonstrated.** A set gives the actors room to do the work. Dress it with enough of the world around them to judge scale, sightlines and travel.

> **Ask the agent** · Show me the whole location first. Then show where the actor stands, what they can reach and the route to the next action. Keep the cast and props on their marks while you change views.

In the shop the agent needed space beneath the vehicle, past the bumper, through the office doorway and up to the telephone. A **mark** is a repeatable position for an actor, prop or camera. Start with the actor’s marks and the entire route. Check what the moving tool, hands and feet must clear.

In the kitchen the agent reviewed a wide view of the cabinets, refrigerator, worktop and window, then the caller’s stance and phone grip. Both portrait and widescreen views came from the same location. The kitchen was approved before the revised face controls went onto the working stage.

| Working wall | Reverse |
| --- | --- |
| ![Full figure centered against the sink and cabinets](images/kitchen-master.jpg) | ![Reverse angle across the breakfast area](images/kitchen-reverse.jpg) |
| **Across the table** | **Door and stove** |
| ![Caller beyond the flowers and breakfast setting](images/kitchen-table.jpg) | ![Profile with the door and stove visible](images/kitchen-entry.jpg) |

*Fig. 04* · **Walk around one kitchen** · Use the refrigerator, table and door as landmarks. The view across the table puts the caller in context.

**Building vs. staging a location.** Use [set-creation](../skills/set-creation/SKILL.md) to build and assemble the location itself (layout blockout, architecture, relative-path links from `Assets/`, excluding source studio lights and cameras, set dressing and sightlines). Whenever an asset or set master needs **2+ repeated, modular, or scattered copies** (foliage, rocks, clutter, tiles, shelving stock, seating rows, fences, streetlights, cables), use [geometry-nodes](../skills/geometry-nodes/SKILL.md): link each approved prop collection via `place_asset.py --source-only`, build the modifier with `build_geometry_nodes.py` as unrealized instances, and verify with `geometry_nodes_check.py`. Keep unique hero props and individually rigged/animated characters as direct linked overrides. Once the set is approved and saved, hand it off to [stage-setup](../skills/stage-setup/SKILL.md) for story-time-zero marks, physical contact checks, inspection cameras and reset proofs.

**Blender tip** · Changing cameras does not change the output dimensions. Check the shape of the frame in Output Properties on a copy. A cropped view can hide a vehicle that is parked correctly. Verify its position before asking the agent to move it.

**Decision** · Can you picture the action happening here? Ask the agent to save and reopen the dressed set, show the important views again and identify anything still blocking the action. Leave final actor positions open until the script settles them.

## 4 Characters and props

**Demonstrated through silent rehearsals.** This is still asset preparation. You’re deciding whether the cast and props can perform the work. Dialogue, final timing and camera cuts stay open.

### Check the face in the scene

A **rig** is the set of controls that moves a model. Ask for a sheet of expressions on the character alone and again under the actual lighting and camera angle.

> **Ask the agent** · Show me his expressions out in the open and under the vehicle. Keep his working pose and tool grip. Show me her expressions in the kitchen with her eyes on the phone. Return both faces to neutral.

The agent checked the mechanic’s eyelids, brows, gaze and mouth under the vehicle, then checked the caller with the phone. Compare each side of the face, the profile and the intended eye line. Look for a mouth that lifts off the cheek or a pupil that disappears when the head turns. Make sure he’s still holding the tool the same way. Still pictures show what the mouth can do. Lip sync comes later, with the real voice.

| Concentration | Surprise | Relief |
| --- | --- | --- |
| ![Concentrated expression in isolation](images/focus.jpg) | ![Surprised expression in isolation](images/surprise.jpg) | ![Relieved expression in isolation](images/relief.jpg) |
| **Under the car** | **Under the car** | **Under the car** |
| ![Concentration under the vehicle](images/focus-bay.jpg) | ![Surprise under the vehicle](images/surprise-bay.jpg) | ![Relief under the vehicle](images/relief-bay.jpg) |

*Fig. 05* · **Expressions in the studio and under the car** · Read down each column. The brow and eyelids must still carry the expression when the cap and vehicle narrow the view.

| Neutral | Frustration | Impatience |
| --- | --- | --- |
| ![Caller watching the phone with relaxed brows](images/caller-neutral.jpg) | ![Caller frowns with lowered brows](images/caller-frustrated.jpg) | ![Caller closes her eyes with an impatient expression](images/caller-impatient.jpg) |

*Fig. 06* · **Hold the phone still** · Compare the brows and eyelids against the fixed phone and kitchen. These are static expression checks.

### Give each prop its own test

| Prop | What the agent tested | What to inspect |
|---|---|---|
| Removable cap | Four pieces moved together under one control | Does it stay fitted during movement and return to the same place after removal? |
| Desk telephone | The receiver lifts from its cradle while the base stays put | Do both cord ends follow, and does the slack clear the counter? |
| Hanging OPEN sign | Swing and spin were tested separately and in a short swivel preview | Watch the suspension points, clearance and return to rest. |
| Smartphone | The same phone supported distinct screen states, a tap and a swipe | Check the thumb against the glass and the grip from behind. |

**Blender tip** · On a copy, select the relevant control and look under **Object Properties → Custom Properties**. Ask which values mean “at rest.” For the sign, changing the swing alone made it easier to see where it hung. Adding spin then showed how the two motions combined.

| Cap detached | Swing | Spin |
| --- | --- | --- |
| ![Detached cap on the floor near the actor](images/cap-off.jpg) | ![OPEN sign swinging beneath two attachment points](images/sign-swing.jpg) | ![Sign and crossbar turning together on the swivel](images/sign-turn.jpg) |

*Fig. 07* · **Separate the controls** · The cap comes off as one piece. The sign tilts around its hanger and turns around a vertical axis.

### Review one movement at a time

The approved sequence began with the mechanic working the ratchet, withdrawing it and pulling himself out on the wheeled creeper. The next test began only after he was clear of the bumper. He sat up, got to his feet and took seven hurried steps through the doorway to the phone. Each approved movement ended where the next one started.

| Working position | Steering out | Clear |
| --- | --- | --- |
| ![Mechanic reaches up from the creeper beneath the car](images/working.jpg) | ![Creeper moving past the bumper](images/rolling.jpg) | ![Mechanic on the creeper clear of the raised car](images/clear.jpg) |

*Fig. 08* · **Clear the bumper** · Watch the wheels and boots against the stationary lift. The tool must clear before travel begins.

> **Ask the agent** · Start from the approved walk. Have him lift the receiver to his right ear. Keep the ratchet in his left hand and let the cord follow naturally. Show the entire reach, then the grip close up. Stop at his ear.

The agent makes you a short silent clip of every new movement and checks it first. The [movement review](ARTICULATION_REVIEW.md) has the details. Watch it once at normal speed. On the replay, look at the hands, feet and anything the first angle hid.

### Two decisions from the review room

**Approved correction · Getting to his feet.** The first rise passed contact checks, but the front view showed his knees spreading too far. Simply pulling them inward made his shins cross the belt. The agent let the waist rise relative to the thighs and reduced the outward step. Peak knee spacing went from 791 mm to 422 mm on this character. The director approved the narrower rise after seeing the same motion from the front and side. The lesson is to watch how the whole body gets up. Those numbers are for this character only.

| Seated | Push off | Standing |
| --- | --- | --- |
| ![Seated on the creeper beside the doorway](images/rise-seated.jpg) | ![Feet planted as the hips come up](images/rise-transfer.jpg) | ![Upright with the ratchet in his left hand](images/rise-upright.jpg) |

*Fig. 09* · **Follow the weight** · Three frames from the approved front replay. Look at the distance between the knees as the hips rise.

![The first rise reached 791 mm between the knees. The approved rise peaked at 422 mm.](images/knee-spacing.svg)

*Fig. 10* · **Why the second take worked** · Peak knee spacing fell from 791 mm to 422 mm on this rig. The director judged the result in motion.

**Approved correction · Answering the phone.** The grip held, but the back of the hand showed a lump and the arm appeared to turn almost a full circle. The director described what he saw without having to name the bone responsible. The first revision put the thumb opposite the fingers. On replay the director caught a second problem. The wrist twisted independently of the forearm.

The next try kept the wrist in line with the forearm and let the receiver turn inside his fingers. It passed every measurement. The director still saw a problem on the replay: the hand was turning backward.

The agent tried turning the arm the other way. The director still saw a twist. The arm was never the real problem. **The receiver was sitting the wrong way around in its cradle.** Once the agent turned it around, the hand could close on it and keep one fixed grip all the way to the ear. The director approved that lift.

That is worth remembering. When a movement won’t come right after two tries, stop adjusting it and look at how the scene is set up.

| First try · 5.35 s | First try · 8.80 s |
| --- | --- |
| ![Flagged take with receiver across the palm and raised elbow](images/pickup-elbow.jpg) | ![Flagged take with the receiver horizontal in the hand](images/pickup-hand.jpg) |
| **Arm reversed · 5.35 s** | **Arm reversed · 8.80 s** |
| ![Second take with the hand turning the opposite way and the cord in front of the face](images/turn-elbow.jpg) | ![Second take with the receiver nearly upright](images/turn-hand.jpg) |
| **Approved · 5.35 s** | **Approved · 8.80 s** |
| ![Approved lift with the knuckles facing out and the receiver rising toward the ear](images/lift-elbow.jpg) | ![Approved grip with all the fingers wrapped around the handle](images/lift-hand.jpg) |

*Fig. 11* · **Three tries at one lift** · The same two moments each time. Look at the back of the hand, then the cord. In the last row the hand stays the same shape and the cord stays off his face.

**Blender tip** · Use the Left and Right arrows over the Timeline to step one frame at a time. If the clip shows more than one angle, tell the agent which angle as well as the time. A pose may stay on screen for two frames. That’s normal for this style.

**Decision** · Say which movement and version you approve, or name the view, moment and visible problem. Ask to see the revision at matching speed and angles. A compliment leaves the decision open. Record the result in the [learning register](../templates/project/LEARNING.md) and wait for the next assignment.

## 5 Script

**Demonstrated on the first cut.** The director had already described the situation while the agent prepared the assets. Now you turn that into an agreed list of what we see, what people say and how they react. What you learned testing the assets will show what the story still needs.

> **Ask the agent** · Go through the story with me one action at a time. Show what the audience sees and hears, which assets each action needs and where you still need a decision from me. Leave those choices open.

In the shop story the telephone keeps ringing until the receiver reaches the mechanic’s ear. Then he hears a dial tone. From the kitchen, the audience sees the other end of that call. She ends it, looks at her phone and swipes to the next shop. That connection gives the agent a reason to check the receiver at his ear, the caller’s screen states and the moment her thumb touches the glass.

| End the call | Choose the next shop |
| --- | --- |
| ![Thumb on the red end-call button](images/end-call.jpg) | ![Thumb reaching across the handheld display to the next call button](images/screen-touch.jpg) |

*Fig. 12* · **Connect the two ends of the call** · The phone states establish which moment the audience needs to see. Exact timing comes later, with the voices.

**Check the draft** · Can you follow cause and effect without the agent explaining it? Does the second view agree with the first? If an earlier cut exists, name what to carry forward and what should improve. For the ending, the director wanted the words to appear in the character’s world and wanted him to react to them. If you want people to visit a site or call, have a voice say it as well as showing it.

**Decision** · Resolve open story choices with the director. If a new action needs a missing control or prop, return to the asset work for that item. Approve the script before you choose voices.

## 6 Production stage

**Demonstrated.** The agent put everyone on the set at the very first frame, so they could check the actors and the sets together. Once the script is approved, make sure those starting spots still fit the story. This arrangement of people, props and travel is called **blocking**.

> **Ask the agent** · Show me the production at the opening instant, including what’s outside the first camera view. Give me the camera guide, starting controls and reset instructions. Close and reopen a copy and show me that the marks hold.

| Check | What the agent inspected in the working stage |
|---|---|
| Shop | The mechanic under the vehicle, cap fitted, tool seated, boots and creeper clear |
| Office and exterior | Receiver in its cradle, cord resting, sign facing the street, vehicles in the right positions |
| Kitchen | Caller on her mark, phone held with the starting list visible |
| Cameras and light | Faces, hands, travel routes and room boundaries visible from useful angles |
| Reset | The six movement controls back at their starting values and the original marks restored |

The agent used 19 inspection cameras. Those are for looking around. They aren’t 19 shots. Moving a camera never moves the actors.

| Bay | Socket | Office |
| --- | --- | --- |
| ![Raised yellow vehicle, service bay and mechanic](images/bay.jpg) | ![Vertical view from beneath the vehicle showing the hand on the tool](images/socket.jpg) | ![Receiver resting on the counter inside the office](images/desk.jpg) |

*Fig. 13* · **Return to the opening marks** · Start with the whole bay. Confirm the grip from below, then check the counter in the next room.

**Blender tip** · A linked asset refers back to a library file. Before animating a part, ask the agent to make sure it can move in this scene and that the change is still there after reopening. The library file itself should stay as it was.

![Side replay of the mechanic passing the office doorway on the approach to the telephone.](images/office.jpg)

*Fig. 14* · **Try the complete route** · The approved walk reaches the counter with the ratchet still in hand. Check the doorway and the distance to the phone before moving a prop.

**Decision** · Accept the opening stage only after a fresh open, a missing-file check and a reset test. Keep the camera guide and return instructions with the production. If a new take needs a closer view, start with the camera. If the desk phone moves, recheck the route, reach, grip, cord and framing. If you want him to hesitate longer, save that for Part 8.

## 7 Voices

**Demonstrated on the first cut.** Use the `voice-production` skill. Bring your own voice tool, such as ElevenLabs, OpenAI TTS, a local open-source voice model such as Piper or Kokoro, or recorded human voice actors. Check that your project has access to it and has approved it.

> **Ask the agent** · From the approved script, group the exact lines by character. Give me clean voice auditions with no music or effects. Let me choose before recording the rest.

Ask for at least two takes of each line. Listen to the same line across candidates, then hear a second line from the preferred voice. Listen for a consistent speaker, suitable pace and a believable intention. Keep the approved dry recording, its exact transcript and the voice identifier together under that character. **Dry** means the recording has no added effects or background sound.

| Closed | Ah | Oo |
| --- | --- | --- |
| ![Closed clay mouth in a front view](images/mouth-rest.jpg) | ![Open mouth with tongue visible](images/mouth-ah.jpg) | ![Narrow rounded lips](images/mouth-oo.jpg) |

*Fig. 15* · **Before lip sync** · These stills verify that the rig can make the shapes. Only the selected recording tells the animator when to use them.

**What the director’s ear caught.** The shop’s assistant was answering a question nobody had heard, so the caller got a line. A grunt and a long sigh were cut for a real line that explained why he makes the change. None of that shows up in a measurement. The caller and the narrator are both women, so the caller’s voice was designed to be brighter, quicker and less polished. You can tell them apart at once.

**The agent checks the rest.** It measures how long each take really speaks, compares that to the frames available and checks the words with speech-to-text. It probably can’t hear the performance. It should say so and leave the choice to you.

**Decision** · Name the selected voice and exact take for each character. Flag any line that needs another read. A voice selection stays in force until the director authorizes a change. Give the animator the approved audio and the matching words.

## 8 Animation

**Demonstrated on the first cut.** Use the `character-articulation` and `clip-production` skills. A silent rehearsal proves how the body or prop can move. The recorded voice, the scripted cue and the reaction determine when it moves in the film.

> **Ask the agent** · Start at the approved pose. Time this action to the approved recording. Show me the lead-in, the contact and the reaction with the neighboring shot. Keep the previous approved frames unchanged.

1. Mark the line, pause or sound cue on the timeline. Set the main poses for gaze, weight, hands and mouth. A **keyframe** stores a value at a particular time. Inspect the motion Blender creates between those poses.
2. Check lip shapes against the actual recording. Watch the face at normal speed, then step through important syllables. Keep hands, gaze and prop positions continuous across a cut.
3. Follow the [movement review](ARTICULATION_REVIEW.md) for each new or revised action. A close-up can expose a problem the wide shot hides. Then check the action in the actual shot with its sound.
4. Use the agreed review lengths. This production uses **five-second clips at 24 frames per second**, or **120 frames per clip**. Review pairs as a ten-second draft at half size. If one clip needs correction, change just that clip and review the pair again. Render approved clips at full size and lock them. Get permission before reopening locked work.

![Two clips of 120 frames each form one 240-frame, ten-second review at 24 fps.](images/clip-pair.svg)

*Fig. 16* · **Review across the cut** · The join comes five seconds into the pair. Check the last frame of the first clip and the first frame of the next.

| Frame 215 | Frame 216 | Frame 1115 | Frame 1116 |
| --- | --- | --- | --- |
| ![Close under the car with the tool in his raised hand](images/cut-under.jpg) | ![Wide low angle of him under the car with the same hand raised](images/cut-wide.jpg) | ![OPEN sign hanging in the shop window](images/cut-sign.jpg) | ![Low angle of him rolling out from under the car](images/cut-bay.jpg) |

*Fig. 17* · **The two frames that make a cut** · Across the first cut, check that the same hand holds the same tool in the same place. Across the second, check that the audience can tell where they are.

**Build the film up in steps (visual-first pyramid).** Review drafts are **visual-only (no sound yet)** by default unless the director asks for sound early. Approve three low-res 10s clips one by one (or 5s/10s as preferred), join them into **30s Block 1** for continuous review, set it aside, approve the next three 10s clips and join **30s Block 2**, then join both 30s blocks into a **60s Block** and check the middle seam and flow. Join only what’s approved. Add sound (LoopCraft/SoundCraft or your chosen audio tool) and run full-resolution renders in the background only after the visual blocks are approved. When something changes, render just those frames and have the agent prove the approved ones are the same as before.

**When the actor hits the set.** On the first cut his hat went through the car’s bumper as he sat up. The agent now checks every frame for this. The fix was in the action: he rolls clear before he sits up.

**Blender tip** · A new key can change the curve leading out of an earlier pose. Ask for a comparison of protected frames after edits. Check the first frame on each side of a camera change. Watch the exported movie to judge pace, since the viewport may play slowly.

**Decision** · Name the accepted clip revisions and the exact range they cover. Keep notes on unresolved sound cues. A short silent fitting and an approved, voice-timed shot are separate decisions.

## 9 Sound and music

**Demonstrated on the first cut. The final master is still to come.** Use the `sound-design` and `mix-and-master` skills. LoopCraft makes the effects. SoundCraft puts everything together and mixes it. Start by listening to the voices with the locked picture. Add one layer at a time so the director can hear what each contributes.

![Listening passes for voices, effects, music and the complete mix.](images/sound-passes.svg)

*Fig. 18* · **Build the mix in passes** · Each listening pass has a different question. Return to the affected layer if a word or cue disappears.

> **Ask the agent** · Play the scene with only the voices first. Then let me hear the ratchet, the telephone and the handset in context. Hold the music until we’ve judged those cues.

| Pass | Agent work | Director listens for |
|---|---|---|
| Effects | Design effects in LoopCraft on exact frames, then place them against picture in SoundCraft. Record the source and license of any outside sample | Do the steps sound like steps? Does the ring stop when the receiver reaches his ear? |
| Music | Make an instrumental backing track with the project's music tool, such as Freesound for Creative Commons licensed music and effects, a local DAW or synthesizer, or public AI audio and music tools such as ElevenLabs Sound Effects or Suno, subject to their licenses, and fit it to the picture. After approval, compose over it in LoopCraft | Does the music support the change in mood while leaving words and key sounds audible? |
| Mix and master | Balance voices, then effects, then music in SoundCraft. Check the agreed delivery levels | Can you understand every line on headphones and a phone speaker? |

**Three notes that changed the sound.**

- *“It’s like static.”* The agent had added quiet room noise. The director had it removed. Music fills that space now, so don’t add room noise unless you ask for it.
- *“Blop blop blop blop when he steps.”* The footsteps came from a drum, and a drum has a note. Short bursts of plain noise sounded like boots.
- *“A little high on the ring.”* The ring came down to about 10 dB under the voices. Music sits about 15 dB under.

If the planned music source cannot deliver a usable track, bring that decision back to the director. The studio’s planned master targets are **−14 LUFS integrated** for overall loudness and **−1 dBTP or lower** for true peaks. Confirm the destination’s requirements for your production. Measurements support the listening review.

**Decision** · Approve the effects, music and finished mix by listening. Retain the separate recordings, mix session and exact approved master.

## 10 Final review and delivery

**Drafts demonstrated. Final delivery is still to come.** Join the locked shots in order at the agreed frame rate. Check the actual delivered file from beginning to end. In this production the target is **1080 × 1920 portrait at 24 fps**. The wider rehearsal views were inspection aids.

![Watch the story silently, step through contacts and cuts, then listen for voices and synchronization.](images/review-passes.svg)

*Fig. 19* · **Watch the file you plan to deliver** · Use the same export for all three checks so that a correction cannot slip past an earlier review.

> **Ask the agent** · Give me the exact export, its version and a report for story, continuity, picture settings and sound. Mark any issue with its time. Preserve the approved shots.

| Pass | How to review |
|---|---|
| Story and acting | Watch at normal speed with sound off. Can you read each goal, action and reaction? Does the character respond to the ending? |
| Picture and continuity | Step through contacts and both sides of each cut. Inspect the hands, feet, props, background and first frame after camera switches. Confirm dimensions, frame rate, duration and total frames. |
| Listening and sync | Play the exported mix against the picture. Check the chosen voices, lips, ring, contact sounds and music. Listen again on a phone and headphones. |

**Watch it on a real phone.** One joined draft played fine on the computer and stopped at 30 seconds on the director’s phone. The clips had been stuck together without re-encoding. The `clip-production` skill always re-encodes the join and counts the frames.

**Read the words over the picture.** Medium blue lettering disappeared because it was as bright as the sky behind it. Dark gray was readable, but the director didn’t like it. White letters with a dark shadow worked in both the close and wide shots. Check every frame the words are up, right to the end.

**Blender tip** · Draft renders can leave a smaller resolution percentage or an old output folder selected. Have the agent confirm the final dimensions, 100% scale and new destination before a full render. Agree on the render method and expected time before a long run.

For each check use **PASS** for confirmed success, **FAIL** for an observed defect and **OPEN** for missing evidence. The agent fixes what it can, checks again and then shows you. If a clip is silent, sound stays OPEN.

**Decision** · The director approves the exact export. Keep everything together: brief, script, assets, stage, clips, voices and mix. Then you can come back and change one thing without starting over.

[Back to the studio](#the-blender-studio-playbook) · [Setup](SETUP.md) · [Troubleshooting](FIELD_GUIDE.md) · [Movement review](ARTICULATION_REVIEW.md)

## Asset Ownership Contract

Every production—from a single-asset studio still to a multi-shot film—links approved asset masters (`assets/<category>/<id>/<id>_approved.blend`) onto set masters (including minimal studio sets) with relative `//` paths and minimal Library Overrides. See [tools/ownership.py](../tools/ownership.py), [place_asset.py](../skills/stage-setup/scripts/place_asset.py), and [promote.py](../skills/asset-creation/scripts/promote.py).
