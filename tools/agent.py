"""Inspect a portable package and optionally initialize a separate production."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]


def resource(root, name):
    root = root.resolve(strict=True)
    if not name or PureWindowsPath(name).drive or "\\" in name or any(
            bit in ("", ".", "..") for bit in name.split("/")):
        raise ValueError(f"Expected a relative resource name: {name!r}")
    result = (root / name).resolve(strict=True)
    if not result.is_relative_to(root):
        raise ValueError(f"Resource outside root: {name}")
    return result


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _is_link(path):
    """True for a symbolic link or, on Windows, a directory junction."""
    if path.is_symlink():
        return True
    # Directory junctions are Windows reparse points. Path.is_junction() exists only on
    # Python 3.12 and newer, and this package supports Python 3.11, so read the reparse tag.
    try:
        tag = getattr(path.lstat(), "st_reparse_tag", 0)
    except OSError:
        return False
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def _is_allowed_skills_link(path, root):
    """True only for .agents/skills linked to this package's own real skills folder."""
    if path.relative_to(root).parts != (".agents", "skills"):
        return False
    parent = root / ".agents"
    skills = root / "skills"
    if _is_link(parent) or not parent.is_dir():
        return False
    if _is_link(skills) or not skills.is_dir():
        return False
    try:
        return path.resolve(strict=True) == skills.resolve(strict=True)
    except (OSError, RuntimeError):
        return False


def verify(root=ROOT):
    root = root.resolve(strict=True)
    meta = json.loads(resource(root, "manifest.json").read_text(encoding="utf8"))
    listed = meta["files"]
    found = set()
    # os.walk does not follow symbolic links, but on Windows it can descend into
    # directory junctions, so linked directories are checked and pruned here.
    for folder, dirnames, filenames in os.walk(root, followlinks=False):
        folder = Path(folder)
        kept = []
        for name in dirnames:
            path = folder / name
            rel = path.relative_to(root)
            # A git clone keeps its repository data in a top-level .git folder. It is not part of the package.
            if rel.parts[0] == ".git":
                continue
            if _is_link(path):
                if not _is_allowed_skills_link(path, root):
                    raise ValueError(f"Linked resource: {rel.as_posix()}")
                continue  # The validated .agents/skills link repeats skills; do not descend into it.
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = folder / name
            rel = path.relative_to(root)
            if rel.parts[0] == ".git":
                continue
            if _is_link(path):
                if not _is_allowed_skills_link(path, root):
                    raise ValueError(f"Linked resource: {rel.as_posix()}")
                continue
            if path.is_file() and path != root / "manifest.json":
                found.add(rel.as_posix())
    if found != set(listed):
        raise ValueError(f"Unexpected or missing files: {sorted(found ^ set(listed))}")
    for name, wanted in listed.items():
        if digest(resource(root, name)) != wanted:
            raise ValueError("Modified resource: " + name)
    cfg = json.loads(resource(root, "config/agent.json").read_text(encoding="utf8"))
    if cfg["format"] != 1:
        raise ValueError("Unsupported configuration format")
    for key in ("playbook", "review", "template", "workspace"):
        resource(root, cfg[key])
    for name in cfg["skills"]:
        resource(root, f"skills/{name}/SKILL.md")
    return meta["version"], cfg


def production(path, init, cfg):
    target = path.expanduser().resolve()
    if target.is_relative_to(ROOT) or ROOT.is_relative_to(target):
        raise ValueError("Choose a separate production directory outside the release")
    if init:
        if target.exists() or path.is_symlink():
            raise FileExistsError("A new production needs a new directory")
        template = resource(ROOT, cfg["template"])
        shutil.copytree(template, target)
        # Tell the agent app where this package is. Relative, so both folders can move together.
        try:
            where = Path(os.path.relpath(ROOT, target)).as_posix()
        except ValueError:  # Windows, on two different drives
            where = ROOT.as_posix()
        note = target / "AGENTS.md"
        note.write_text(note.read_text(encoding="utf8").replace("{agent}", where), encoding="utf8")
    if not target.is_dir():
        raise ValueError("Missing production directory")
    if not resource(target, "PROJECT.md").is_file():
        raise ValueError("Missing project brief")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--init", type=Path, help="new project directory")
    group.add_argument("--project", type=Path, help="existing project with PROJECT.md")
    args = parser.parse_args()
    version, cfg = verify()
    print("Verified package", version)
    print("Packaged skills", ", ".join(cfg["skills"]))
    for exe, var in cfg["tools"].items():
        print(exe, "found" if shutil.which(os.environ.get(var, exe)) else "unresolved", f"({var})")
    print("Host discovery, Blender bridge and extensions require separate checks.")
    if args.init or args.project:
        production(args.init or args.project, bool(args.init), cfg)
        print("Project created" if args.init else "Project brief found")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc))
