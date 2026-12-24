"""Turn a frame-timed cue plan into a LoopCraft script.

python cues.py sounds-v001.json sounds-v001.lcscript

Run the result with LoopCraft's run_script tool in a new project. LoopCraft counts 96 ticks to a
beat. The tempo must put a whole number of ticks on each frame, so a cue lands exactly on its
frame: 120 beats a minute gives 8 ticks a frame at 24 frames a second.

The plan:
{"fps": 24, "bpm": 120, "frames": 240,
 "sounds": [
  {"name": "Desk phone", "kind": "fm", "settings": {"ratio": 3.5, "decay": 0.12},
   "notes": [{"frame": 200, "until": 222, "every": 1.25, "keys": [91, 88], "length": 1.1, "volume": 0.85}]},
  {"name": "Footsteps", "kind": "tone-gen", "preset": "Brown Noise",
   "hits": [{"frame": 40, "volume": 0.5}], "fade_frames": 2.2},
  {"name": "Wheels", "kind": "tone-gen", "preset": "Brown Noise",
   "holds": [{"frame": 101, "until": 146, "volume": 0.8}], "fade_frames": 3}]}

notes  play the instrument. With until and every, they repeat and step through keys.
hits   are short bursts of a steady noise. Use them for footsteps: a drum has a pitch and goes "blop".
holds  fade a steady noise in and out.
"""
from fractions import Fraction
import json
from pathlib import Path
import sys

TICKS_PER_BEAT = 96


def ticks_per_frame(fps, bpm):
    value = Fraction(str(bpm)) * TICKS_PER_BEAT / 60 / Fraction(str(fps))
    if value.denominator != 1:
        raise ValueError(f"{bpm} beats a minute gives {float(value):.2f} ticks a frame. "
                         f"Try {float(Fraction(str(fps)) * 60 * 8 / TICKS_PER_BEAT):g}")
    return int(value)


def build(plan):
    tick, last = ticks_per_frame(plan["fps"], plan["bpm"]), plan["frames"]
    end, bar = last * tick, TICKS_PER_BEAT * 4
    lines = []

    def do(command, **values):
        lines.append(command + " " + json.dumps(values))

    def inside(name, *frames):
        if any(not 0 <= f <= last for f in frames):
            raise ValueError(f"{name} has a cue outside the film: {frames}")

    do("file.newFromTemplate", template="empty")
    do("transport.tempo", bpm=plan["bpm"])
    do("transport.mode", mode="song")
    for i, sound in enumerate(plan["sounds"]):
        do("channel.add", kind=sound["kind"], name=sound["name"])
        do("channel.set", channel=i, insert=i + 1)
        do("mixer.set", insert=i + 1, name=sound["name"])
        if "preset" in sound:
            do("preset.apply", name=sound["preset"], channel=i)
        for key, value in sound.get("settings", {}).items():
            do("channel.param", channel=i, param=key, value=value)
    for i, sound in enumerate(plan["sounds"]):
        name, fade, points = sound["name"], sound.get("fade_frames", 2), [[0, 0.0]]
        if not any(sound.get(k) for k in ("notes", "hits", "holds")):
            raise ValueError(f"{name} has no cues")
        if sound.get("hits") and sound.get("holds"):
            raise ValueError(f"Split the hits and holds of {name} into two sounds")

        def note(frame, key, length, volume):
            do("note.add", channel=i, pattern=0, start=round(frame * tick), key=key,
               len=max(1, round(length * tick)), vel=round(volume, 3))

        for cue in sound.get("notes", ()):
            frame, step, n = Fraction(str(cue["frame"])), Fraction(str(cue.get("every", 0))), 0
            until = Fraction(str(cue.get("until", cue["frame"])))
            inside(name, frame, until)
            if until > frame and step <= 0:
                raise ValueError(f"{name}: a repeating note needs every")
            while frame < until or n == 0:
                # Stop a ring dead on its last frame.
                length = min(cue["length"], until - frame) if until > frame else cue["length"]
                note(frame, cue["keys"][n % len(cue["keys"])], length, cue["volume"])
                n += 1
                if not step:
                    break
                frame += step
        steady = [(c["frame"], c["frame"] + fade, c["volume"], True) for c in sound.get("hits", ())]
        steady += [(c["frame"], c["until"], c["volume"], False) for c in sound.get("holds", ())]
        for start, stop, volume, burst in sorted(steady):
            inside(name, start, min(stop, last))
            a, b = round(start * tick), min(end, round(stop * tick))
            if a <= points[-1][0] and len(points) > 1:
                raise ValueError(f"{name}: the cue at frame {start} overlaps the one before it")
            note(start, 60, stop - start, 1.0)
            ramp = 1 if burst else round(fade * tick)
            if not burst and 2 * ramp >= b - a:
                raise ValueError(f"{name}: the hold at frame {start} is too short for its fades")
            points += [[a, 0.0], [a + ramp, volume]] + ([] if burst else [[b - ramp, volume]]) + [[b, 0.0]]
        if steady:
            # These noise sources have no envelope of their own. Automation counts channels from 1.
            if points[-1][0] < end:
                points.append([end, 0.0])
            do("automation.add", target={"type": "channel-volume", "channel": i + 1},
               name=name + " fades", points=points, place=True)
    do("pattern.set", pattern=0, name="Sounds")
    do("pattern.length", pattern=0, bars=-(-end // bar))
    do("playlist.addClip", track=0, start=0, pattern=0, len=end)
    return lines


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        lines = build(json.loads(Path(sys.argv[1]).read_text(encoding="utf8")))
        with open(sys.argv[2], "x", encoding="utf8", newline="\n") as out:
            out.write("\n".join(lines) + "\n")
        print("CUES", len(lines), "commands", sys.argv[2])
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"{type(error).__name__}: {error}")
