"""Shared copy gate. Run prepare() outside Blender before opening the copy."""
import hashlib
import importlib
from pathlib import Path
import shutil
import tomllib


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(source, directory):
    source = Path(source).resolve(strict=True)
    directory = Path(directory).resolve(strict=True)
    if not directory.is_dir() or not source.is_file() or source.suffix.lower() != ".blend":
        raise ValueError("Expected a Blender file and an existing scratch directory")
    root = directory / "trial"
    root.mkdir(exist_ok=False)
    work = root / source.name
    shutil.copyfile(source, work)
    signature = digest(source)
    if digest(work) != signature:
        raise ValueError("Copy verification failed")
    (root / ".trial").write_text(signature + "\n" + str(source), encoding="utf-8")
    return work


def check(work):
    import bpy
    actual = Path(bpy.data.filepath).resolve(strict=True)
    if not bpy.app.background or actual != Path(work).resolve(strict=True):
        raise RuntimeError("Requires the requested file in a background process")
    signature, source = (actual.parent / ".trial").read_text(encoding="utf-8").split("\n", 1)
    source = Path(source)
    if (actual.samefile(source) or actual.parent.name != "trial"
            or actual.name != source.name or digest(actual) != signature
            or digest(source) != signature):
        raise RuntimeError("Expected an independent, unchanged trial copy")
    missing = [lib.name for lib in bpy.data.libraries
               if lib.is_missing or not Path(bpy.path.abspath(lib.filepath)).is_file()]
    if missing:
        raise RuntimeError("Unresolved libraries " + repr(missing))


def extension(work, name, version):
    check(work)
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
