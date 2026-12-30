"""Shared copy gate. Run prepare() outside Blender before opening the copy.

Places the trial copy in the SAME directory as source.blend (as <stem>.__trial__.blend)
so all Blender '//' relative library paths stay identical and never break.
"""
import hashlib
import os
import importlib
from pathlib import Path
import shutil
import sys
import tomllib


def _find_tools_dir(start: Path) -> Path:
    """Locate tools/ownership.py for both repo checkouts and copied skill folders."""
    import os
    here = start.resolve()
    for parent in (here, *here.parents):
        candidate = parent / "tools" / "ownership.py"
        if candidate.is_file():
            return parent / "tools"
        note = parent / "AGENTS.md"
        if note.is_file():
            for line in note.read_text(encoding="utf-8").splitlines():
                token = line.strip().strip(chr(96)).strip()
                if not token or token.startswith("#"):
                    continue
                try:
                    pkg = Path(token)
                    if not pkg.is_absolute():
                        pkg = (parent / token).resolve()
                    if (pkg / "tools" / "ownership.py").is_file():
                        return pkg / "tools"
                except (OSError, ValueError):
                    # Project instructions also contain prose that is not a valid path.
                    continue
    env = os.environ.get("BLENDER_AGENT_ROOT")
    if env and (Path(env) / "tools" / "ownership.py").is_file():
        return Path(env) / "tools"
    raise ModuleNotFoundError(
        "Could not locate tools/ownership.py. Run from the Blender Agent package, "
        "or set BLENDER_AGENT_ROOT to that package folder."
    )

_TOOLS_DIR = _find_tools_dir(Path(__file__).resolve().parent)
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
import ownership  # noqa: E402


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _meta_path(work):
    return work.with_suffix(".trialmeta")


def json_role_line(scene_role, asset_id):
    import json
    return json.dumps({"scene_role": scene_role, "asset_id": asset_id})


def prepare(source, directory=None, *, scene_role=None, asset_id=None):
    """Create a sibling trial copy in source.parent so '//' relative library links stay valid.

    Working asset candidates that are not the active master or a release can record
    scene_role="asset" and asset_id so the trial is validated in asset mode.
    """
    source = Path(source).resolve(strict=True)
    if not source.is_file() or source.suffix.lower() != ".blend":
        raise ValueError("Expected an existing .blend file")
    if directory is not None:
        d = Path(directory).resolve(strict=True)
        if not d.is_dir():
            raise ValueError("Expected an existing directory")
    work = source.parent / f"{source.stem}.__trial__.blend"
    meta = _meta_path(work)
    if work.exists() or meta.exists():
        raise FileExistsError(f"Remove existing trial copy before starting a new one: {work}")
    shutil.copyfile(source, work)
    signature = digest(source)
    if digest(work) != signature:
        raise ValueError("Copy verification failed")
    lines = [signature, str(source)]
    if scene_role or asset_id:
        lines.append(json_role_line(scene_role, asset_id))
    meta.write_text("\n".join(lines), encoding="utf-8")
    return work


def check(work, *, registry=None, scene_role=None, asset_id=None):
    import bpy
    import json
    actual = Path(bpy.data.filepath).resolve(strict=True)
    if not bpy.app.background or actual != Path(work).resolve(strict=True):
        raise RuntimeError("Requires the requested file in a background process")
    meta = _meta_path(actual)
    meta_lines = meta.read_text(encoding="utf-8").split("\n")
    signature, source = meta_lines[0], meta_lines[1]
    source = Path(source)
    recorded_role = None
    recorded_asset = None
    if len(meta_lines) > 2 and meta_lines[2].strip():
        recorded = json.loads(meta_lines[2])
        recorded_role = recorded.get("scene_role")
        recorded_asset = recorded.get("asset_id")
    if (actual.samefile(source) or actual.parent != source.parent
            or not actual.name.endswith(".__trial__.blend")
            or digest(actual) != signature
            or digest(source) != signature):
        raise RuntimeError("Expected an independent, unchanged sibling trial copy")
    missing = [lib.name for lib in bpy.data.libraries
               if lib.is_missing or not Path(bpy.path.abspath(lib.filepath)).is_file()]
    if missing:
        raise RuntimeError("Unresolved libraries " + repr(missing))
    role = "stage"
    resolved_asset = None
    reg_path = Path(registry).expanduser().resolve() if registry else ownership.find_registry(source)
    if reg_path and reg_path.is_file():
        reg_file, reg = ownership.load_registry(reg_path)
        root = reg_file.parent
        src_key = os.path.normcase(str(source.resolve()))
        for aid, info in reg.get("assets", {}).items():
            candidates = [info.get("active_library_path", "")]
            candidates.extend(item.get("path", "") for item in info.get("releases", []))
            for rel_path in candidates:
                if not rel_path:
                    continue
                candidate = (root / rel_path).resolve()
                if os.path.normcase(str(candidate)) == src_key:
                    role = "asset"
                    resolved_asset = aid
                    break
            if role == "asset":
                break
        # Working candidates can live under the asset directory without being the
        # canonical active master or an immutable release.
        if role != "asset":
            src_resolved = source.resolve()
            for aid, info in reg.get("assets", {}).items():
                active_rel = info.get("active_library_path", "")
                if not active_rel:
                    continue
                asset_dir = (root / active_rel).resolve().parent
                try:
                    src_resolved.relative_to(asset_dir)
                except ValueError:
                    continue
                role = "asset"
                resolved_asset = aid
                break
    if scene_role is None:
        scene_role = recorded_role
    if asset_id is None:
        asset_id = recorded_asset
    if scene_role:
        role = scene_role
    if asset_id:
        resolved_asset = asset_id
        if not scene_role:
            role = "asset"
    ownership.assert_ownership_or_raise(registry_path=registry, scene_role=role, asset_id=resolved_asset)


def extension(work, name, version, *, registry=None, scene_role=None, asset_id=None):
    check(work, registry=registry, scene_role=scene_role, asset_id=asset_id)
    import addon_utils
    module = resolve_extension(name, addon_utils.modules())
    if addon_utils.check(module)[1]:
        addon = importlib.import_module(module)
    else:
        addon = addon_utils.enable(module, default_set=False, persistent=False)
    if addon is None:
        raise RuntimeError("Blender could not load " + module)
    with Path(addon.__file__).with_name("blender_manifest.toml").open("rb") as stream:
        info = tomllib.load(stream)
    if (info["id"], info["version"]) != (name, version):
        raise RuntimeError("Untested extension revision " + repr(info["version"]))
    return addon


def resolve_extension(name, modules):
    """Use the enabled Blender repositories and refuse ambiguous matches."""
    matches = {m.__name__ for m in modules if m.__name__.startswith("bl_ext.")
               and m.__name__.split(".")[2:] == [name]}
    if len(matches) != 1:
        raise RuntimeError(f"Expected one installed extension {name}, found {sorted(matches)}")
    return matches.pop()
