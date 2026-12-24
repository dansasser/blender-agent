"""Encode, join, add sound to and check review movies with FFmpeg. Never overwrites a file.

python movie.py frames renders/clip01-v001 clip01-v001.mp4 --fps 24
python movie.py join 0-10s-v001.mp4 clip01-v001.mp4 clip02-v001.mp4
python movie.py sound cut-v001.mp4 mix-v001.wav cut-v001-sound-v001.mp4
python movie.py check cut-v001-sound-v001.mp4 --size 1080x1920 --fps 24 --frames 1440 --sound
python movie.py match renders/approved renders/candidate --start 0 --end 239
python movie.py sheet review/stills sheet.jpg
"""
import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import subprocess
import sys

FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE_BIN", "ffprobe")
PICTURE = ["-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


def run(*args):
    done = subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-n", *map(str, args)],
                          capture_output=True, text=True, encoding="utf8", errors="replace")
    if done.returncode:
        raise ValueError(done.stderr.strip()[-1500:])
    return done.stderr


def new(path):
    if path.exists():
        raise ValueError(f"{path} already exists. Use the next version number")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def probe(path):
    """Count the real frames in the file. A header can be wrong."""
    done = subprocess.run([FFPROBE, "-v", "error", "-count_frames", "-show_streams", "-show_format",
                           "-of", "json", str(path)], capture_output=True, text=True, check=True)
    data = json.loads(done.stdout)
    picture = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if not picture:
        raise ValueError(f"No picture in {path}")
    sound = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    return dict(size=(picture["width"], picture["height"]), fps=Fraction(picture["r_frame_rate"]),
                frames=int(picture["nb_read_frames"]), pixels=picture.get("pix_fmt"),
                sound=bool(sound), sound_seconds=float(sound.get("duration", 0)) if sound else 0)


def numbered(folder):
    found = sorted((int(m[1]), p) for p in folder.glob("f_*.png") if (m := re.fullmatch(r"f_(\d+)", p.stem)))
    if not found:
        raise ValueError(f"No f_0000.png style frames in {folder}")
    return found


def frames(folder, out, fps):
    found = numbered(folder)
    first, last = found[0][0], found[-1][0]
    if last - first + 1 != len(found):
        raise ValueError("Frames are missing: " + str(sorted(set(range(first, last + 1)) - {n for n, _ in found})[:20]))
    run("-framerate", fps, "-start_number", first, "-i", folder / "f_%04d.png",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", *PICTURE, new(out))
    return len(found)


def join(out, clips):
    """Re-encode the join. Copied streams can stop at the first join on some phones."""
    facts = [probe(c) for c in clips]
    if len(clips) < 2 or len({(f["size"], f["fps"]) for f in facts}) != 1:
        raise ValueError("Join two or more clips with the same size and frame rate")
    inputs = [x for c in clips for x in ("-i", c)]
    graph = "".join(f"[{i}:v:0]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]"
    run(*inputs, "-filter_complex", graph, "-map", "[v]", *PICTURE, new(out))
    wanted, got = sum(f["frames"] for f in facts), probe(out)["frames"]
    if got != wanted:
        raise ValueError(f"The join has {got} frames instead of {wanted}")
    return got


def sound(movie, mix, out):
    """Put a mix under the picture without touching the picture."""
    run("-i", movie, "-i", mix, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
        "-b:a", "256k", "-movflags", "+faststart", new(out))
    return probe(out)["frames"]


def check(movie, size=None, fps=None, count=None, want_sound=False):
    facts, problems = probe(movie), []
    if size and facts["size"] != tuple(size):
        problems.append("size is %dx%d" % facts["size"])
    if fps and facts["fps"] != Fraction(fps):
        problems.append(f"frame rate is {facts['fps']}")
    if count and facts["frames"] != count:
        problems.append(f"{facts['frames']} frames")
    length = facts["frames"] / float(facts["fps"])
    if want_sound and not facts["sound"]:
        problems.append("no sound track")
    if want_sound and facts["sound"] and abs(facts["sound_seconds"] - length) > .1:
        problems.append(f"sound runs {facts['sound_seconds']:.2f} s against {length:.2f} s of picture")
    run("-v", "error", "-xerror", "-i", movie, "-f", "null", "-")
    return facts, length, problems


def match(one, two, start, end, minimum=60.0):
    """Compare rendered frames. Identical is inf. Above about 60 dB the eye sees no change."""
    low = []
    for n in range(start, end + 1):
        pair = [folder / f"f_{n:04d}.png" for folder in (one, two)]
        text = run("-i", pair[0], "-i", pair[1], "-lavfi", "psnr", "-f", "null", "-")
        value = re.findall(r"average:(inf|[\d.]+)", text)[-1]
        if float(value) < minimum:
            low.append((n, value))
    return low


def sheet(folder, out, columns=6, width=216, font=None):
    """Tile the PNGs in name order, left to right."""
    files = sorted(folder.glob("*.png"))
    if not files:
        raise ValueError(f"No PNG files in {folder}")
    label = ""
    if font:
        safe = str(font).replace("\\", "/").replace(":", "\\:")
        label = f",drawtext=fontfile='{safe}':text='%s':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.5"
    chains = [f"[{i}:v]scale={width}:-2,setsar=1" + (label % f.stem if label else "") + f"[s{i}]"
              for i, f in enumerate(files)]
    rows = -(-len(files) // columns)
    graph = ";".join(chains) + ";" + "".join(f"[s{i}]" for i in range(len(files))) + \
        f"concat=n={len(files)}:v=1:a=0,tile={columns}x{rows}"
    run(*[x for f in files for x in ("-i", f)], "-filter_complex", graph, "-frames:v", 1, "-update", 1, new(out))
    return [f.stem for f in files]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jobs = parser.add_subparsers(dest="job", required=True)
    p = jobs.add_parser("frames"); p.add_argument("folder", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--fps", default="24")
    p = jobs.add_parser("join"); p.add_argument("out", type=Path); p.add_argument("clips", type=Path, nargs="+")
    p = jobs.add_parser("sound"); p.add_argument("movie", type=Path); p.add_argument("mix", type=Path)
    p.add_argument("out", type=Path)
    p = jobs.add_parser("check"); p.add_argument("movie", type=Path); p.add_argument("--size")
    p.add_argument("--fps"); p.add_argument("--frames", type=int); p.add_argument("--sound", action="store_true")
    p = jobs.add_parser("match"); p.add_argument("one", type=Path); p.add_argument("two", type=Path)
    p.add_argument("--start", type=int, required=True); p.add_argument("--end", type=int, required=True)
    p.add_argument("--minimum", type=float, default=60)
    p = jobs.add_parser("sheet"); p.add_argument("folder", type=Path); p.add_argument("out", type=Path)
    p.add_argument("--columns", type=int, default=6); p.add_argument("--width", type=int, default=216)
    p.add_argument("--font", type=Path, help="font file, to print each file name on its tile")
    o = parser.parse_args()
    if o.job == "frames":
        print("ENCODED", frames(o.folder, o.out, o.fps), "frames", o.out)
    elif o.job == "join":
        print("JOINED", join(o.out, o.clips), "frames", o.out)
    elif o.job == "sound":
        print("SOUND ADDED", sound(o.movie, o.mix, o.out), "frames", o.out)
    elif o.job == "sheet":
        print("SHEET", o.out, "|", " ".join(sheet(o.folder, o.out, o.columns, o.width, o.font)))
    elif o.job == "match":
        low = match(o.one, o.two, o.start, o.end, o.minimum)
        for n, value in low:
            print("MATCH frame", n, value, "dB")
        print("MATCH", "FAIL" if low else "PASS", o.end - o.start + 1, "frames")
        return bool(low)
    else:
        size = [int(x) for x in o.size.lower().split("x")] if o.size else None
        facts, length, problems = check(o.movie, size, o.fps, o.frames, o.sound)
        print("MOVIE %dx%d" % facts["size"], f"{facts['fps']} fps", facts["frames"], "frames", f"{length:.2f} s",
              "with sound" if facts["sound"] else "silent")
        print("CHECK", "FAIL " + "; ".join(problems) if problems else "PASS")
        return bool(problems)
    return False


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
