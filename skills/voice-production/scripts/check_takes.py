"""Check dry voice takes against their place in the picture. Changes nothing.

python check_takes.py lines.json

lines.json sits beside the takes. File names are relative to it.
{"fps": 24, "lines": [
  {"file": "caller-01-s4401.wav", "start": 832, "end": 896,
   "text": "Can I get my brakes checked tomorrow?", "heard": "Can I get my breaks checked tomorrow?"}]}

"heard" is what a speech-to-text tool returned. Without it the words stay OPEN. The tool often
swaps words that sound alike, so read any mismatch before rejecting the take.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE_BIN", "ffprobe")


def listen(path, chain):
    done = subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-i", str(path), "-af", chain, "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf8", errors="replace")
    if done.returncode:
        raise ValueError(done.stderr.strip()[-600:])
    return done.stderr


def measure(path, quiet="-45dB"):
    total = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(path)], capture_output=True, text=True, check=True).stdout)
    text = listen(path, f"silencedetect=n={quiet}:d=0.08")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", text)]
    first = ends[0] if starts and starts[0] <= .01 and ends else 0.0
    last = starts[-1] if starts and starts[-1] > first and (len(ends) < len(starts) or ends[-1] >= total - .02) else total
    if starts and starts[0] <= .01 and (not ends or ends[0] >= total - .02):
        first = last = total
    loud = listen(path, "ebur128=peak=true")
    pick = lambda pattern: (re.findall(pattern, loud) or ["-inf"])[-1]
    return dict(begins=first, speech=last - first, lufs=float(pick(r"I[:]\s*(-?[\d.]+|-inf) LUFS")),
                peak=float(pick(r"Peak[:]\s*(-?[\d.]+|-inf) dBFS")))


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))


def main(path):
    plan = json.loads(path.read_text(encoding="utf8"))
    failed = 0
    for line in plan["lines"]:
        take = measure(path.parent / line["file"])
        window = (line["end"] - line["start"]) / plan["fps"]
        notes = []
        if take["speech"] <= 0:
            notes.append("FAIL silent")
        if take["speech"] > window:
            notes.append(f"FAIL {take['speech'] - window:.2f} s too long")
        if take["peak"] >= -.1:
            notes.append("FAIL clipping")
        if "heard" not in line:
            notes.append("OPEN words not checked")
        elif words(line["heard"]) != words(line["text"]):
            notes.append("CHECK heard: " + line["heard"])
        failed += any(n.startswith("FAIL") for n in notes)
        print(f"{line['file']}  speech {take['speech']:.2f} s of {window:.2f} s, starts {take['begins']:.2f} s in, "
              f"{take['lufs']:.1f} LUFS, peak {take['peak']:.1f} dB  " + ("; ".join(notes) or "PASS"))
    print("TAKES", len(plan["lines"]), "checked,", failed, "failed. The director still picks by ear.")
    return bool(failed or not plan["lines"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        sys.exit(main(Path(sys.argv[1])))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"{type(error).__name__}: {error}")
