"""Inspect a portable package and optionally initialize a separate production."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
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


def _same_target(link, wanted):
    """True when an existing link or junction resolves to the wanted folder."""
    try:
        return link.resolve(strict=True) == wanted.resolve(strict=True)
    except (OSError, RuntimeError):
        return False


def _make_dir_link(link, target):
    """Point link at target: a junction on Windows (no admin needed), a relative symlink elsewhere."""
    if os.name == "nt":
        done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                              capture_output=True, text=True)
        if done.returncode != 0 or not _is_link(link):
            raise OSError(f"Could not create junction {link}: {(done.stdout + done.stderr).strip()}")
    else:
        link.symlink_to(os.path.relpath(target, link.parent), target_is_directory=True)


def _prepare_agents_dir(base):
    """Make sure base/.agents is a real folder, never a link, and return it."""
    agents = base / ".agents"
    if _is_link(agents):
        raise ValueError(f"Refusing to use {agents}: it is a link. Remove it or choose another folder.")
    if agents.exists() and not agents.is_dir():
        raise ValueError(f"Refusing to use {agents}: it is a file, not a folder.")
    agents.mkdir(exist_ok=True)
    return agents


def check_repo_skills_link(root=ROOT):
    """Refuse, with a clear reason, when .agents/skills exists but is not this package's skills link.

    Returns True when the correct link is already in place. Runs before verify(), because verify()
    rejects a stray .agents/skills with a generic message."""
    root = root.resolve(strict=True)
    skills = root / "skills"
    agents = root / ".agents"
    link = agents / "skills"
    if _is_link(agents):
        raise ValueError(f"Refusing to use {agents}: it is a link. Remove it or choose another folder.")
    if agents.exists() and not agents.is_dir():
        raise ValueError(f"Refusing to use {agents}: it is a file, not a folder.")
    if _is_link(link):
        if _same_target(link, skills):
            return True
        raise ValueError(f"Refusing to replace {link}: it is a link that points somewhere else.")
    if link.exists() or link.is_symlink():
        if link.is_dir() and not any(link.iterdir()):
            return False  # An empty real folder holds nothing; link_repo_skills turns it into the link.
        raise ValueError(f"Refusing to replace {link}: it already exists and is not the package skills link.")
    return False


def link_repo_skills(root=ROOT):
    """Link <repo>/.agents/skills to <repo>/skills so Codex and OpenCode find the packaged skills."""
    root = root.resolve(strict=True)
    skills = root / "skills"
    if _is_link(skills) or not skills.is_dir():
        raise ValueError("The package skills folder is missing or is itself a link")
    link = root / ".agents" / "skills"
    if check_repo_skills_link(root):
        return "already linked"
    if link.exists():
        link.rmdir()  # Only an empty real folder can still be here after the check above.
    _prepare_agents_dir(root)
    _make_dir_link(link, skills)
    if not _same_target(link, skills):
        raise OSError(f"{link} was created but does not point to {skills}")
    return "linked"


def _skill_names(cfg):
    return list(cfg["skills"])


def _tree_files(folder):
    """Relative file paths under folder, skipping Python caches."""
    found = {}
    for path in folder.rglob("*"):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if path.is_file():
            found[path.relative_to(folder).as_posix()] = digest(path)
    return found


def _copy_matches(dest, skills, names):
    if _is_link(dest) or not dest.is_dir():
        return False
    present = {p.name for p in dest.iterdir()}
    if present != set(names):
        return False
    return all(_tree_files(dest / name) == _tree_files(skills / name) for name in names)


def wire_project_skills(project, mode, cfg, root=ROOT):
    """Give a project its own .agents/skills: copied skill folders (copy) or a link to the package (link)."""
    root = root.resolve(strict=True)
    skills = root / "skills"
    names = _skill_names(cfg)
    dest = project / ".agents" / "skills"
    if _is_link(dest):
        if mode == "link" and _same_target(dest, skills):
            return "already linked"
        raise ValueError(f"Refusing to replace {dest}: it is a link" +
                         (" that points somewhere else." if not _same_target(dest, skills) else
                          ". Remove it first if you want copied skills instead."))
    if dest.exists():
        if mode == "copy" and _copy_matches(dest, skills, names):
            return "already copied"
        if dest.is_dir() and not any(dest.iterdir()):
            dest.rmdir()
        else:
            raise ValueError(f"Refusing to replace {dest}: it already exists and differs from the packaged skills. "
                             "Move it aside if you want this command to wire the skills.")
    _prepare_agents_dir(project)
    if mode == "link":
        _make_dir_link(dest, skills)
        if not _same_target(dest, skills):
            raise OSError(f"{dest} was created but does not point to {skills}")
        return "linked"
    staging = project / ".agents" / ".skills-copying"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir()
    try:
        for name in names:
            source = skills / name
            if _is_link(source) or not (source / "SKILL.md").is_file():
                raise ValueError(f"Packaged skill is missing or linked: {name}")
            shutil.copytree(source, staging / name,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        staging.rename(dest)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    missing = [name for name in names if not (dest / name / "SKILL.md").is_file()]
    if missing:
        raise OSError(f"Copied skills are incomplete: {missing}")
    return "copied"


def print_next_steps(where, codex):
    print("Next steps:")
    print(f"  1. Start your agent app from {where}.")
    if codex:
        print("  2. In Codex, run codex mcp list and check that blender is connected.")
        print("  3. In Codex, type /skills and check that the packaged skills are listed.")
    else:
        print("  2. Check that your agent app lists the packaged skills and the blender MCP connection.")
    print("  If blender is not connected, follow playbook/SETUP.md steps 4 and 5.")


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
    parser.add_argument("--link-skills", action="store_true",
                        help="link .agents/skills in this package to its skills folder (Codex and OpenCode)")
    parser.add_argument("--codex", action="store_true",
                        help="with --init or --project, also put the skills in the project's .agents/skills (copied by default)")
    parser.add_argument("--skills", choices=("link", "copy", "none"),
                        help="with --init or --project, how to wire the project's .agents/skills: copy, link, or none")
    args = parser.parse_args()
    project_arg = args.init or args.project
    if args.link_skills and (project_arg or args.codex or args.skills):
        parser.error("--link-skills works on this package only; use --codex or --skills with --init or --project")
    if (args.codex or args.skills) and not project_arg:
        parser.error("--codex and --skills need --init <project> or --project <project>")
    if args.codex and args.skills == "none":
        parser.error("--codex wires the skills, so it cannot be combined with --skills none")
    if args.link_skills:
        check_repo_skills_link()
    version, cfg = verify()
    print("Verified package", version)
    print("Packaged skills", ", ".join(cfg["skills"]))
    for exe, var in cfg["tools"].items():
        print(exe, "found" if shutil.which(os.environ.get(var, exe)) else "unresolved", f"({var})")
    print("Host discovery, Blender bridge and extensions require separate checks.")
    if args.link_skills:
        state = link_repo_skills()
        print(f"Skills link {state}: .agents/skills -> skills")
        verify()
        print("Verified package", version, "with .agents/skills linked")
        print_next_steps("this package folder", True)
    if project_arg:
        target = production(project_arg, bool(args.init), cfg)
        print("Project created" if args.init else "Project brief found")
        mode = args.skills or ("copy" if args.codex else "none")
        if mode != "none":
            state = wire_project_skills(target, mode, cfg)
            print(f"Project skills {state}: {target / '.agents' / 'skills'} ({len(cfg['skills'])} skills)")
        print_next_steps("the project folder" if mode != "none" else "the project folder", bool(args.codex))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc))
