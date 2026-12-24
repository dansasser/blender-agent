---
name: voice-production
description: Cast and record character voices for a film, then check every take. Use for voice auditions, designed or reference voices, choosing takes, line timing against picture, pronunciation, efforts and sighs, or swapping one line without changing the voice.
---

# Voice Production

Every character needs one voice the director chose by ear, and every line must fit its place in the picture. Bring your own voice tool. Public options include ElevenLabs, OpenAI TTS, a local open-source voice model such as Piper or Kokoro, or recorded human voice actors. Confirm the voice tool the project uses and that the director has approved it. Ask before spending credits.

## Cast

1. Take exact lines and their start and end frames from the approved script.
2. Write a short description of the person: age, energy, where they are and who they are talking to. "A busy customer calling from her kitchen, a little hurried" beats "female, 30."
3. Make at least two takes of one line per candidate, dry: no music, effects or phone sound. Give each take a fixed seed and put it in the file name.
4. Let the director choose by ear, on the picture if you can. **You probably can't hear it. Say so.** Never pick for them.

Keep the voices easy to tell apart. When two characters could be confused, give the second one a different energy as well as a different pitch. A smooth narrator and a hurried, unpolished caller work well together.

## Record the rest

The chosen take becomes that character's reference recording. Make new lines from the same recording, its exact words and the same seed, so the voice stays the same person. Save the request and the service's receipt beside each file. Keep takes that were not chosen.

- One line per file. Never one long read cut up later.
- Spell for the ear. If a brand name is said wrong, change the spelling sent to the voice, not the script.
- A real line usually beats a grunt. The director dropped an "oof" and a long sigh for "Gotta get someone on that phone."
- If someone answers a question, the audience has to hear the question.
- The voice belongs to the character until the director changes it.

## Check every take

Write a `lines.json` as shown at the top of [check_takes.py](scripts/check_takes.py), then run it.

```sh
python check_takes.py lines.json
```

It measures the spoken length without the silence at either end, the loudness, clipping and, if you add what a speech-to-text tool heard, the words. A take that is too long needs a quicker read or a longer window. Don't speed it up. Sound-alike words such as "breaks" for "brakes" are the tool's mistake.

## Hand over

Give the animator and the mixer the dry file, the exact words, the frame where the first word starts and which take the director approved. The silence before the first word is in the script's report: subtract it when placing the file.
