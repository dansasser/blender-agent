"""Measure a mix and check that each line starts on its frame. Changes nothing.

python check_mix.py mix-v001.wav --seconds 60 --lufs -14 --peak -1
python check_mix.py voices-only-v001.wav --seconds 60 --fps 24 --starts 332,534,739

Check line starts on a bounce of the voices alone. Music hides the gaps between lines.
"""
import argparse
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


def measure(path):
    text = listen(path, "ebur128=peak=true")
    pick = lambda pattern: float((re.findall(pattern, text) or ["-inf"])[-1])
    seconds = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(path)], capture_output=True, text=True, check=True).stdout)
    return dict(seconds=seconds, lufs=pick(r"I[:]\s*(-?[\d.]+|-inf) LUFS"), peak=pick(r"Peak[:]\s*(-?[\d.]+|-inf) dBFS"))


def starts(path, fps, quiet="-45dB", gap=.1):
    text = listen(path, f"silencedetect=n={quiet}:d={gap}")
    found = [float(x) * fps for x in re.findall(r"silence_end: ([\d.]+)", text)]
    begins = re.findall(r"silence_start: (-?[\d.]+)", text)
    return found if begins and float(begins[0]) <= .01 else [0.0, *found]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mix", type=Path)
    parser.add_argument("--seconds", type=float)
    parser.add_argument("--lufs", type=float, help="loudness target, within 1 either way")
    parser.add_argument("--peak", type=float, help="highest true peak allowed")
    parser.add_argument("--fps", type=float, default=24)
    parser.add_argument("--starts", help="comma list of frames where lines begin")
    parser.add_argument("--within", type=float, default=2, help="frames either side")
    o = parser.parse_args()
    facts, problems = measure(o.mix), []
    print(f"MIX {facts['seconds']:.2f} s, {facts['lufs']:.1f} LUFS, true peak {facts['peak']:.1f} dBTP")
    if o.seconds and abs(facts["seconds"] - o.seconds) > .05:
        problems.append(f"length should be {o.seconds:g} s")
    if o.lufs is not None and abs(facts["lufs"] - o.lufs) > 1:
        problems.append(f"loudness should be near {o.lufs:g} LUFS")
    if o.peak is not None and facts["peak"] > o.peak:
        problems.append(f"true peak should be {o.peak:g} dBTP or lower")
    if o.starts:
        found = starts(o.mix, o.fps)
        for wanted in (float(x) for x in o.starts.split(",")):
            near = min(found, key=lambda f: abs(f - wanted), default=float("inf"))
            print(f"LINE wanted frame {wanted:g}, heard at {near:.1f}")
            if abs(near - wanted) > o.within:
                problems.append(f"no line starts near frame {wanted:g}")
    print("CHECK", "FAIL " + "; ".join(problems) if problems else "PASS")
    return bool(problems)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"{type(error).__name__}: {error}")
