---
name: mix-and-master
description: Assemble voices, effects and music against a film, balance them and make the final master. Use for placing takes on frames, choosing music beds, levels that are too loud or buried, phone filters, bounces, loudness and true peak targets.
---

# Mix and Master

The audience must understand every word on a phone speaker. Build the mix in this order: voices, effects, music. Use the mixing tool the project has approved. Public options include FFmpeg, which is already required, Blender's built-in Video Sequence Editor, Audacity, which is free and open source, or Reaper or DaVinci Resolve Fairlight. Save each session and bounce under a new number.

## Voices first

1. Place each approved take so its **first word** lands on its frame. Take off the silence at the start of the file.
2. Bring every line to about the same loudness, near −20 LUFS while you work.
3. Bounce the voices alone and check the starts. Then put that bounce on the picture and let the director watch it.

```sh
python check_mix.py voices-v001.wav --seconds 60 --fps 24 --starts 332,534,739
```

## Then effects, then music

Starting levels from the first film, measured against the voices. The director's ear decides.

| Layer | Below the voices |
|---|---|
| Phone ring | About 10 dB |
| Footsteps | About 6 dB |
| Music | About 15 dB |

- Send only the voice coming **out of** a phone through the telephone filter.
- Use the music source the project has approved. Public options include Freesound for Creative Commons licensed effects, a local DAW or synthesizer, or public AI audio and music tools such as ElevenLabs Sound Effects or Suno, subject to their licenses. Make at least two, instrumental, and let the director hear each under the film.
- A generated bed can stop before the film does. Check its length. After the director picks one, finish the ending with the project's music or sound tool, or extend and fade the bed with FFmpeg.
- Room noise stays out. The director called it static.

## Master

Confirm what the destination wants. The studio's target is −14 LUFS with true peaks at −1 dBTP or lower.

```sh
python check_mix.py mix-v004.wav --seconds 60 --lufs -14 --peak -1
```

Run speech-to-text on the finished mix. If the tool can't make out a line, a viewer on a phone may not either. Then put the mix on the picture with the `clip-production` skill if it is installed, without re-encoding the picture.

Measurements never approve a mix. Ask the director to listen on a phone and on headphones, and keep listening **OPEN** until they do.
