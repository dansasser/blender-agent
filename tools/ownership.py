"""Authoritative BlenderBot asset ownership validator and registry helper.

Enforces the single-source-of-truth linking contract across asset masters,
set masters (including minimal studio sets for single-asset/flyer renders),
stage/take scenes, camera edits, and render gates.

Can be imported by sibling BlenderBot scripts or invoked directly in Blender:
  blender -b scene.blend --python tools/ownership.py -- \
    --registry production-registry.json --scene-role stage --require-pass
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import tempfile
from pathlib import Path
import re
import sys
from typing import Any


_NUMERIC_SUFFIX_RE = re.compile(r"\.\d{3}$")
_CUSTOM_PROP_PATH_RE = re.compile(r'^\["(.+)"\]$')
_GEOMETRY_TYPES = {"MESH", "CURVE", "SURFACE", "FONT", "META", "CURVES", "POINTCLOUD", "VOLUME"}

_ALLOWED_MESH_OVERRIDE_PREFIXES = (
    "shape_keys.animation_data.drivers",
    "shape_keys.key_blocks",
)


def strip_blender_suffix(name: str) -> str:
    """Strip Blender's trailing .001/.002 disambiguation suffix."""
    return _NUMERIC_SUFFIX_RE.sub("", name)


def file_sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def find_registry(start_path: str | Path | None = None) -> Path | None:
    """Walk upward from start_path (or the open .blend file) to find production-registry.json."""
    candidate = Path(start_path) if start_path else None
    if candidate is None:
        try:
            import bpy
            if bpy.data.filepath:
                candidate = Path(bpy.data.filepath)
        except ImportError:
            candidate = None
    if candidate is None:
        candidate = Path.cwd()
    candidate = candidate.expanduser().resolve()
    cur = candidate if candidate.is_dir() else candidate.parent
    for folder in (cur, *cur.parents):
        reg = folder / "production-registry.json"
        if reg.is_file():
            return reg
    return None



from contextlib import contextmanager

_REGISTRY_LOCK_DEPTH: dict[str, int] = {}

@contextmanager
def registry_lock(registry_path: str | Path):
    """Exclusive lock so placement and promotion cannot overwrite each other's registry snapshot.

    Re-entrant within one process so publication and the registry commit can share one lock.
    """
    path = Path(registry_path).expanduser().resolve()
    key = str(path)
    if _REGISTRY_LOCK_DEPTH.get(key, 0):
        _REGISTRY_LOCK_DEPTH[key] += 1
        try:
            yield
        finally:
            _REGISTRY_LOCK_DEPTH[key] -= 1
        return
    lock_path = path.with_name(path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path, "a+b")
    try:
        if fh.seek(0, 2) == 0:
            fh.write(b"0")
            fh.flush()
        fh.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        _REGISTRY_LOCK_DEPTH[key] = 1
        try:
            yield
        finally:
            _REGISTRY_LOCK_DEPTH.pop(key, None)
    finally:
        try:
            fh.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()


def load_registry(registry_path: str | Path) -> tuple[Path, dict[str, Any]]:
    path = Path(registry_path).expanduser().resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("schema_version", 1)
    data.setdefault("assets", {})
    data.setdefault("scenes", {})
    data.setdefault("renders", [])
    return path, data


def save_registry(registry_path: str | Path, data: dict[str, Any]) -> None:
    path = Path(registry_path).expanduser().resolve()
    # Unique temp name so two writers can never share one .tmp file.
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(data, indent=2, sort_keys=False) + "\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _norm_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def mark_stale_renders(
    registry: dict[str, Any],
    asset_id: str,
    new_revision: str,
    new_sha256: str,
    reason: str,
    match_revision_only: bool = False,
) -> list[str]:
    """Mark renders that depended on an older revision of asset_id as stale.

    Locked renders are never modified on disk; only metadata in the registry
    tracks staleness so human reviewers can decide what to re-render.
    """
    flagged: list[str] = []
    for entry in registry.get("renders", []):
        revs = entry.get("asset_revisions", {})
        if asset_id not in revs:
            continue
        used = revs[asset_id]
        used_sha = used.get("sha256") if isinstance(used, dict) else None
        used_rev = used.get("revision") if isinstance(used, dict) else used
        # Rollback republishes an immutable release. Rebasing // paths can change the
        # saved bytes, so a render of the restored revision is matched by revision.
        revision_matches = used_rev == new_revision
        sha_mismatch = used_sha != new_sha256 and not (match_revision_only and revision_matches)
        if sha_mismatch or used_rev != new_revision:
            entry["stale"] = True
            reasons = entry.setdefault("stale_reasons", [])
            msg = f"{asset_id}: rendered with {used_rev}, active is {new_revision} ({reason})"
            if msg not in reasons:
                reasons.append(msg)
            flagged.append(entry.get("output_path", ""))
        else:
            # Re-evaluating after rollback: clear stale if all assets now match active
            all_match = True
            for aid, info in revs.items():
                active = registry.get("assets", {}).get(aid)
                if not active:
                    continue
                info_sha = info.get("sha256") if isinstance(info, dict) else None
                info_rev = info.get("revision") if isinstance(info, dict) else info
                if match_revision_only and aid == asset_id:
                    if info_rev and info_rev != active.get("approved_revision"):
                        all_match = False
                        break
                    continue
                if info_sha and info_sha != active.get("sha256"):
                    all_match = False
                    break
            if all_match:
                entry["stale"] = False
                entry["stale_reasons"] = []
    return flagged


class RenderSceneChangedError(RuntimeError):
    pass


def record_render_provenance(
    registry_path: str | Path,
    *,
    output_path: str | Path,
    scene_path: str | Path,
    camera: str,
    action: str | None,
    frame_range: tuple[int, int] | list[int],
    asset_revisions: dict[str, dict[str, str]],
    locked: bool = False,
    scene_sha256: str | None = None,
) -> dict[str, Any]:
    with registry_lock(registry_path):
        reg_path, reg = load_registry(registry_path)
        try:
            disk_scene_sha = file_sha256(scene_path) if Path(scene_path).is_file() else ""
        except FileNotFoundError:
            disk_scene_sha = ""
        if scene_sha256 is not None and disk_scene_sha != scene_sha256:
            raise RenderSceneChangedError(
                f"Scene file changed on disk during rendering: {scene_path}. "
                "Reopen the saved scene and render into a new output folder."
            )
        root = reg_path.parent
        out_rel = _rel_posix(Path(output_path), root)
        scene_rel = _rel_posix(Path(scene_path), root)
        stale_reasons: list[str] = []
        for aid, used in (asset_revisions or {}).items():
            active = reg.get("assets", {}).get(aid)
            if not active:
                continue
            used_sha = used.get("sha256") if isinstance(used, dict) else None
            used_rev = used.get("revision") if isinstance(used, dict) else used
            if (used_sha and used_sha != active.get("sha256")) or (used_rev and used_rev != active.get("approved_revision")):
                stale_reasons.append(
                    f"{aid}: rendered with {used_rev}, active is {active.get('approved_revision')}"
                )
        entry = {
            "output_path": out_rel,
            "scene_path": scene_rel,
            "scene_sha256": disk_scene_sha if scene_sha256 is None else scene_sha256,
            "camera": camera,
            "action": action or "",
            "frame_range": [int(frame_range[0]), int(frame_range[1])],
            "asset_revisions": asset_revisions,
            "locked": bool(locked),
            "stale": bool(stale_reasons),
            "stale_reasons": stale_reasons,
            "rendered_at": utc_now_iso(),
        }
        renders = reg.setdefault("renders", [])
        replaced = False
        for idx, existing in enumerate(renders):
            if existing.get("output_path") == out_rel:
                if existing.get("locked"):
                    # Preserve locked footage record untouched; append new record only if path differs
                    return existing
                renders[idx] = entry
                replaced = True
                break
        if not replaced:
            renders.append(entry)
        save_registry(reg_path, reg)
        return entry


def _origin_library(id_block: Any) -> tuple[Any | None, str]:
    """Return (library_or_none, mode) where mode is 'linked', 'override', or 'local'."""
    if id_block is None:
        return None, "local"
    lib = getattr(id_block, "library", None)
    if lib is not None:
        return lib, "linked"
    ov = getattr(id_block, "override_library", None)
    if ov is not None:
        ref = getattr(ov, "reference", None)
        ref_lib = getattr(ref, "library", None) if ref is not None else None
        return ref_lib, "override"
    return None, "local"


def _add_failure(
    failures: list[dict[str, Any]],
    *,
    failing_object: str,
    datablock_type: str,
    expected_source: str,
    observed_source: str,
    rule_violated: str,
    repair_required: str,
) -> None:
    failures.append({
        "failing_object": failing_object,
        "datablock_type": datablock_type,
        "expected_source": expected_source,
        "observed_source": observed_source,
        "rule_violated": rule_violated,
        "repair_required": repair_required,
    })



def _audit_object_materials(obj, omode, mat_name_to_asset, failures, scene_file, scene_role, asset_id, assets):
    """Check material ownership even when object checks exit early."""
    if getattr(obj, "material_slots", None) is None:
        return
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None:
            continue
        mlib, mmode = _origin_library(mat)
        if mmode != "local":
            continue
        base_mat = strip_blender_suffix(mat.name)
        mat_owners = mat_name_to_asset.get(base_mat, [])
        linked_object = omode in ("linked", "override")
        # A linked or overridden production object must not carry a local material,
        # even if that local copy was renamed.
        if linked_object:
            expected = "Linked material from an approved master"
            if mat_owners:
                expected = mat_owners[0][1].get("active_library_path", expected)
            _add_failure(
                failures,
                failing_object=f"{obj.name} (material={mat.name})",
                datablock_type="MATERIAL",
                expected_source=expected,
                observed_source=f"local Material datablock in {scene_file.name if scene_file else '<unsaved>'}",
                rule_violated="LOCALIZED_MATERIAL",
                repair_required=f"Reassign a linked approved material on '{obj.name}' instead of local material '{mat.name}'.",
            )
            continue
        # Independent assets may use the same names for their own local materials.
        # Only dedicated material masters require matching local materials to be linked.
        material_masters = [
            (aid, info) for aid, info in mat_owners
            if info.get("category") == "materials"
        ]
        if material_masters:
            if scene_role == "asset" and asset_id and any(aid == asset_id for aid, _ in material_masters):
                continue
            maid, mainfo = material_masters[0]
            _add_failure(
                failures,
                failing_object=f"{obj.name} (material={mat.name})",
                datablock_type="MATERIAL",
                expected_source=mainfo.get("active_library_path", ""),
                observed_source=f"local Material datablock in {scene_file.name if scene_file else '<unsaved>'}",
                rule_violated="LOCALIZED_MATERIAL",
                repair_required=f"Reassign linked material '{base_mat}' from '{mainfo.get('active_library_path', '')}'.",
            )



def _driver_identity(fcurve: Any) -> str:
    return f"{fcurve.data_path}[{int(getattr(fcurve, 'array_index', 0))}]"


def _driver_present(expected: str, found: set[str]) -> bool:
    if expected in found:
        return True
    # Older signatures stored only data_path, without the array index.
    if "[" not in expected:
        return any(item == expected or item.startswith(expected + "[") for item in found)
    return False


def _driver_broken_reason(fcurve: Any) -> str | None:
    drv = fcurve.driver
    if not fcurve.is_valid or not drv.is_valid:
        return "driver.is_valid is False"
    for var in drv.variables:
        for tgt in var.targets:
            if tgt.id is None:
                return f"driver variable '{var.name}' target id is None"
            m = _CUSTOM_PROP_PATH_RE.match(tgt.data_path or "")
            if m:
                prop_name = m.group(1)
                if prop_name not in tgt.id.keys():
                    return f"missing custom property '{prop_name}' on '{tgt.id.name}'"
    return None


def _audit_block_drivers(block, label, expected_src, failures, matched_asset) -> None:
    if block is None:
        return
    found: set[str] = set()
    ad = getattr(block, "animation_data", None)
    if ad and ad.drivers:
        for fcurve in ad.drivers:
            found.add(_driver_identity(fcurve))
            reason = _driver_broken_reason(fcurve)
            if reason:
                _add_failure(
                    failures,
                    failing_object=f"{label}.{_driver_identity(fcurve)}",
                    datablock_type="DRIVER",
                    expected_source=f"Valid driver from {expected_src}",
                    observed_source=reason,
                    rule_violated="BROKEN_OBJECT_DRIVER",
                    repair_required=f"Fix or resync driver '{fcurve.data_path}' on '{label}' from '{expected_src}'.",
                )
    if matched_asset is None:
        return
    expected = matched_asset[1].get("signature", {}).get("object_drivers", {})
    base_label = strip_blender_suffix(label)
    # Signature labels use the master object name, sometimes with .data.
    candidates = [label, base_label]
    if label.endswith(".data"):
        candidates.append(strip_blender_suffix(label[:-5]) + ".data")
    wanted: list[str] = []
    for key in candidates:
        if key in expected:
            wanted = expected[key]
            break
    for exp_dp in wanted:
        if not _driver_present(exp_dp, found):
            _add_failure(
                failures,
                failing_object=f"{label}.{exp_dp}",
                datablock_type="DRIVER",
                expected_source=f"Driver '{exp_dp}' from {expected_src}",
                observed_source="missing driver on object or datablock",
                rule_violated="MISSING_OBJECT_DRIVER",
                repair_required=f"Restore driver '{exp_dp}' on '{label}' from master '{expected_src}'.",
            )


def _same_reference_data(current: Any, expected: Any) -> bool:
    """True when current is expected, or a chain of overrides of that exact datablock."""
    seen: set[int] = set()
    while current is not None:
        if current == expected:
            return True
        ptr = current.as_pointer()
        if ptr in seen:
            return False
        seen.add(ptr)
        ov = getattr(current, "override_library", None)
        current = getattr(ov, "reference", None) if ov is not None else None
    return expected is None


def _data_source(block: Any) -> str:
    if block is None:
        return "<none>"
    lib, mode = _origin_library(block)
    source = lib.filepath if lib is not None else "local"
    return f"{block.name} from {source} ({mode})"


def _asset_collection_copies(col, owner_info: dict[str, Any]) -> bool:
    """Detect an appended copy inside an asset master from its local contents.

    A shared collection name alone does not make two independently authored
    asset masters duplicates.
    """
    sig = owner_info.get("signature", {})
    expected_objects = {strip_blender_suffix(n) for n in sig.get("objects", [])}
    expected_meshes = {strip_blender_suffix(n) for n in sig.get("meshes", [])}
    if not expected_objects:
        return False
    local_objects = [o for o in col.all_objects if _origin_library(o)[1] == "local"]
    if not local_objects:
        return False
    matched = [
        o for o in local_objects
        if strip_blender_suffix(o.name) in expected_objects
        and (
            o.type != "MESH"
            or o.data is None
            or not expected_meshes
            or strip_blender_suffix(o.data.name) in expected_meshes
        )
    ]
    if not matched:
        return False
    matched_names = {strip_blender_suffix(o.name) for o in matched}
    all_local = expected_objects.issubset(matched_names)
    mostly_matching = len(matched) == len(local_objects) and (
        len(expected_objects) == 1 or len(matched_names) >= 2
    )
    return all_local or mostly_matching


_PUBLICATION_KEY = "_blenderbot_publication"
_PUBLICATION_RE = re.compile(rb"BLENDERBOT_PUBLICATION_[0-9a-f]{32}")
_PUBLICATION_OWNER_RE = re.compile(rb"BLENDERBOT_PUBLICATION_OWNER_([0-9a-f]{32})")
_disk_publication_cache: dict[tuple[str, str], str | None] = {}


def _disk_publication(path: Path, sha: str) -> str | None:
    """Read the publication marker stored in the current master file."""
    cache_key = (_norm_key(path), sha)
    if cache_key in _disk_publication_cache:
        return _disk_publication_cache[cache_key]
    raw = path.read_bytes()
    if raw.startswith(b"\x28\xb5\x2f\xfd"):
        import io
        import zstandard
        with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(raw)) as reader:
            raw = reader.read()
    elif raw.startswith(b"\x1f\x8b"):
        import gzip
        raw = gzip.decompress(raw)
    markers = set(_PUBLICATION_RE.findall(raw))
    owners = set(_PUBLICATION_OWNER_RE.findall(raw))
    if len(owners) > 1:
        raise ValueError(f"Master contains multiple publication markers: {path}")
    if owners:
        # The file's own scenes record its publication. Other markers in the file
        # can belong to nested assets that this master overrides.
        owner = next(iter(owners)).decode("ascii")
        marker = "BLENDERBOT_PUBLICATION_" + owner
    else:
        # Masters published before owner records existed.
        marker = next(iter(markers)).decode("ascii") if len(markers) == 1 else None
        if len(markers) > 1:
            raise ValueError(f"Master contains multiple publication markers: {path}")
    if len(_disk_publication_cache) > 128:
        _disk_publication_cache.clear()
    _disk_publication_cache[cache_key] = marker
    return marker


def _loaded_publications(lib) -> set[str | None]:
    import bpy
    found: set[str | None] = set()
    blocks = getattr(bpy.data, "all_ids", None)
    groups = [blocks] if blocks is not None else [
        bpy.data.collections, bpy.data.objects, bpy.data.materials, bpy.data.meshes
    ]
    # Overrides inherit publication markers from the assets they reference.
    # Their shape keys can inherit those markers as well.
    inherited_keys: set[int] = set()
    for geometry_type in ("meshes", "curves", "lattices"):
        for geometry in getattr(bpy.data, geometry_type, []):
            if getattr(geometry, "override_library", None) is not None:
                key = getattr(geometry, "shape_keys", None)
                if key is not None:
                    inherited_keys.add(key.as_pointer())

    for group in groups:
        for block in group:
            source = getattr(block, "library", None)
            if source is None or source != lib:
                continue
            if getattr(block, "is_embedded_data", False):
                continue
            if isinstance(block, getattr(bpy.types, "Scene", ())):
                continue
            if getattr(block, "override_library", None) is not None:
                continue
            if block.as_pointer() in inherited_keys:
                continue
            try:
                value = block.get(_PUBLICATION_KEY)
            except (AttributeError, TypeError):
                continue
            if value is not None:
                found.add(str(value))
    return found


def _library_tracking():
    """Session tracking used for masters published before publication markers existed."""
    import bpy
    import types
    state = sys.modules.get("_blenderbot_library_tracking")
    if state is not None:
        return state
    state = types.ModuleType("_blenderbot_library_tracking")
    state.snapshots = {}

    def capture(_unused=None):
        state.snapshots.clear()
        for lib in bpy.data.libraries:
            try:
                path = Path(bpy.path.abspath(lib.filepath)).resolve()
                if path.is_file():
                    state.snapshots[str(lib.session_uid)] = (_norm_key(path), file_sha256(path))
            except (OSError, ReferenceError, RuntimeError):
                continue

    state.capture = bpy.app.handlers.persistent(capture)
    bpy.app.handlers.load_post.append(state.capture)
    sys.modules["_blenderbot_library_tracking"] = state
    capture()
    return state


def _loaded_library_problem(lib, path: Path, disk_sha: str) -> tuple[str, str] | None:
    """Return (expected, observed) when the in-memory library differs from disk."""
    try:
        disk_marker = _disk_publication(path, disk_sha)
    except Exception as exc:
        return ("Readable master publication marker", f"Could not read master publication marker: {exc}")
    loaded = _loaded_publications(lib)
    if disk_marker is not None or loaded:
        if loaded != {disk_marker}:
            observed = ", ".join(sorted(str(x) for x in loaded)) if loaded else "no publication marker"
            return (str(disk_marker or "no publication marker"), observed)
        return None

    state = _library_tracking()
    key = str(lib.session_uid)
    current = (_norm_key(path), disk_sha)
    previous = state.snapshots.get(key)
    if previous is None:
        state.snapshots[key] = current
        return None
    if previous != current:
        return (f"{path} (sha256={disk_sha[:12]})", f"session loaded {previous[0]} (sha256={previous[1][:12]})")
    return None


def validate_open_scene(
    registry_path: str | Path | None = None,
    *,
    scene_role: str = "stage",
    asset_id: str | None = None,
) -> dict[str, Any]:
    """Validate the currently open Blender scene against the asset ownership contract."""
    import bpy

    scene_file = Path(bpy.data.filepath).resolve() if bpy.data.filepath else None
    reg_file = Path(registry_path).expanduser().resolve() if registry_path else find_registry(scene_file)
    registry: dict[str, Any] = {}
    project_root: Path | None = None
    registry_available = bool(reg_file and reg_file.is_file())
    if registry_available:
        reg_file, registry = load_registry(reg_file)
        project_root = reg_file.parent

    failures: list[dict[str, Any]] = []
    warnings: list[str] = []
    if not registry_available:
        _add_failure(
            failures,
            failing_object=str(reg_file) if reg_file else "production-registry.json",
            datablock_type="REGISTRY",
            expected_source="production-registry.json for this project",
            observed_source="registry file not found",
            rule_violated="REGISTRY_UNAVAILABLE",
            repair_required="Restore production-registry.json in the project root (new projects get the starter registry from tools/agent.py --init) or pass an existing --registry path.",
        )
    asset_revisions: dict[str, dict[str, str]] = {}

    assets = registry.get("assets", {})
    # Build lookup tables from registry
    active_path_to_asset: dict[str, tuple[str, dict[str, Any]]] = {}
    release_path_to_asset: dict[str, tuple[str, str, dict[str, Any]]] = {}
    col_name_to_asset: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    obj_name_to_asset: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    mesh_name_to_asset: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    mat_name_to_asset: dict[str, list[tuple[str, dict[str, Any]]]] = {}

    if project_root is not None:
        for aid, info in assets.items():
            active_rel = info.get("active_library_path", "")
            if active_rel:
                active_abs = (project_root / active_rel).resolve()
                active_path_to_asset[_norm_key(active_abs)] = (aid, info)
            for rel_entry in info.get("releases", []):
                rpath = rel_entry.get("path", "")
                if rpath:
                    rabs = (project_root / rpath).resolve()
                    release_path_to_asset[_norm_key(rabs)] = (aid, rel_entry.get("revision", ""), info)
            cname = info.get("collection_name")
            if cname:
                col_name_to_asset.setdefault(cname, []).append((aid, info))
            sig = info.get("signature", {})
            for oname in sig.get("objects", []):
                obj_name_to_asset.setdefault(oname, []).append((aid, info))
            for mname in sig.get("meshes", []):
                mesh_name_to_asset.setdefault(mname, []).append((aid, info))
            for matname in sig.get("materials", []):
                mat_name_to_asset.setdefault(matname, []).append((aid, info))

    # 1. Inspect bpy.data.libraries (including transitive/nested library chains)
    lib_status: dict[str, dict[str, Any]] = {}
    for lib in sorted(bpy.data.libraries, key=lambda item: item.name):
        raw_fp = lib.filepath or ""
        is_relative = raw_fp.startswith("//")
        abs_fp = Path(bpy.path.abspath(raw_fp)).resolve() if raw_fp else None
        exists = bool(abs_fp and abs_fp.is_file() and not getattr(lib, "is_missing", False))
        parent_lib = getattr(lib, "parent", None)
        chain = [raw_fp]
        p = parent_lib
        while p is not None:
            chain.append(p.filepath)
            p = getattr(p, "parent", None)

        entry_info: dict[str, Any] = {
            "name": lib.name,
            "filepath": raw_fp,
            "resolved": str(abs_fp) if abs_fp else "",
            "is_relative": is_relative,
            "exists": exists,
            "nested_chain": chain,
            "asset_id": None,
            "approved": False,
        }
        lib_status[lib.name] = entry_info

        if raw_fp and not is_relative:
            _add_failure(
                failures,
                failing_object=lib.name,
                datablock_type="LIBRARY",
                expected_source="Relative '//' path inside the project",
                observed_source=raw_fp,
                rule_violated="ABSOLUTE_LIBRARY_PATH",
                repair_required="Convert library filepath to a relative '//' path with bpy.ops.file.make_paths_relative() or re-link via place_asset.py.",
            )

        if not exists:
            _add_failure(
                failures,
                failing_object=lib.name,
                datablock_type="LIBRARY",
                expected_source=raw_fp or "Existing approved master library",
                observed_source=f"missing file ({abs_fp})",
                rule_violated="MISSING_LIBRARY",
                repair_required="Restore the missing master .blend file or re-link to the canonical approved active path.",
            )
            continue

        if project_root is not None and abs_fp is not None:
            key = _norm_key(abs_fp)
            if key in active_path_to_asset:
                aid, ainfo = active_path_to_asset[key]
                entry_info["asset_id"] = aid
                actual_sha = file_sha256(abs_fp)
                expected_sha = ainfo.get("sha256", "")
                if expected_sha and actual_sha != expected_sha:
                    _add_failure(
                        failures,
                        failing_object=lib.name,
                        datablock_type="LIBRARY",
                        expected_source=f"{ainfo['active_library_path']} (sha256={expected_sha[:12]})",
                        observed_source=f"{raw_fp} (sha256={actual_sha[:12]})",
                        rule_violated="STALE_OR_MODIFIED_MASTER_SHA",
                        repair_required="Promote the master cleanly with promote.py or roll back to the registered approved revision.",
                    )
                else:
                    loaded_problem = _loaded_library_problem(lib, abs_fp, actual_sha)
                    if loaded_problem is not None:
                        expected_loaded, observed_loaded = loaded_problem
                        _add_failure(
                            failures,
                            failing_object=lib.name,
                            datablock_type="LIBRARY",
                            expected_source=f"{ainfo['active_library_path']} (current approved revision {ainfo.get('approved_revision', '')}; {expected_loaded})",
                            observed_source=f"stale in-memory library {raw_fp}: {observed_loaded}",
                            rule_violated="STALE_LOADED_LIBRARY",
                            repair_required="Do not save this stale session over the scene. Reopen the scene from disk to load the current approved masters.",
                        )
                    else:
                        entry_info["approved"] = True
                        asset_revisions[aid] = {
                            "revision": ainfo.get("approved_revision", ""),
                            "sha256": actual_sha,
                            "path": ainfo.get("active_library_path", ""),
                        }
            elif key in release_path_to_asset:
                aid, rel_rev, ainfo = release_path_to_asset[key]
                _add_failure(
                    failures,
                    failing_object=lib.name,
                    datablock_type="LIBRARY",
                    expected_source=ainfo.get("active_library_path", ""),
                    observed_source=f"{raw_fp} (pinned release {rel_rev})",
                    rule_violated="STALE_REVISION_LINK",
                    repair_required=f"Relink '{aid}' to canonical active path '{ainfo.get('active_library_path', '')}' instead of versioned release '{rel_rev}'.",
                )
            else:
                _add_failure(
                    failures,
                    failing_object=lib.name,
                    datablock_type="LIBRARY",
                    expected_source="Registered approved asset/set master in production-registry.json",
                    observed_source=f"{raw_fp} (unregistered or non-master .blend)",
                    rule_violated="NON_MASTER_LIBRARY_SOURCE",
                    repair_required="Remove links to non-master/take files and link only registered approved masters via place_asset.py.",
                )

    # Track which registered assets have at least one valid linked/overridden instance
    linked_asset_ids: set[str] = set()
    for obj in bpy.data.objects:
        olib, omode = _origin_library(obj)
        if omode in ("linked", "override") and olib is not None:
            linfo = lib_status.get(olib.name)
            if linfo and linfo.get("asset_id"):
                linked_asset_ids.add(linfo["asset_id"])

    # 2. Check collections for appended/local copies of registered assets
    for col in sorted(bpy.data.collections, key=lambda c: c.name):
        clib, cmode = _origin_library(col)
        base_col = strip_blender_suffix(col.name)
        owners = col_name_to_asset.get(base_col, [])
        if owners:
            owner_ids = {aid for aid, _ in owners}
            if scene_role == "asset" and asset_id is not None and cmode == "local":
                # Independent asset masters may reuse collection names. Reject only
                # local collections whose contents duplicate another registered asset.
                own_info = assets.get(asset_id)
                own_collection = (
                    own_info is not None
                    and own_info.get("collection_name") == base_col
                )
                for other_id, other_info in owners:
                    if other_id == asset_id or not _asset_collection_copies(col, other_info):
                        continue
                    # An already registered independent asset may legitimately keep
                    # its own collection even when another asset has similar contents.
                    if own_collection:
                        own_sig = own_info.get("signature", {})
                        own_objects = {strip_blender_suffix(n) for n in own_sig.get("objects", [])}
                        local_names = {
                            strip_blender_suffix(o.name)
                            for o in col.all_objects
                            if _origin_library(o)[1] == "local"
                        }
                        other_objects = {
                            strip_blender_suffix(n)
                            for n in other_info.get("signature", {}).get("objects", [])
                        }
                        if local_names.issubset(own_objects) and not own_objects == other_objects:
                            continue
                    _add_failure(
                        failures,
                        failing_object=col.name,
                        datablock_type="COLLECTION",
                        expected_source=other_info.get("active_library_path", ""),
                        observed_source=f"local collection in {scene_file.name if scene_file else '<unsaved>'} containing objects from '{other_id}'",
                        rule_violated="APPENDED_ASSET_COLLECTION",
                        repair_required=f"Delete local collection '{col.name}' and link '{other_info.get('collection_name')}' from '{other_info.get('active_library_path')}' via place_asset.py.",
                    )
                    break
                continue
            if scene_role == "asset" and asset_id in owner_ids:
                continue
            aid, ainfo = owners[0]
            if cmode == "local":
                _add_failure(
                    failures,
                    failing_object=col.name,
                    datablock_type="COLLECTION",
                    expected_source=ainfo.get("active_library_path", ""),
                    observed_source=f"local collection in {scene_file.name if scene_file else '<unsaved>'}",
                    rule_violated="APPENDED_ASSET_COLLECTION",
                    repair_required=f"Delete local collection '{col.name}' and link '{ainfo.get('collection_name')}' from '{ainfo.get('active_library_path')}' via place_asset.py.",
                )
            elif clib is not None:
                linfo = lib_status.get(clib.name, {})
                lib_aid = linfo.get("asset_id")
                # An approved containing master can store a Library Override of
                # another approved master. Follow its reference to the owning library.
                override = getattr(col, "override_library", None)
                if lib_aid is not None and lib_aid not in owner_ids and override is not None:
                    seen = {col.as_pointer()}
                    ref = getattr(override, "reference", None)
                    while ref is not None and ref.as_pointer() not in seen:
                        seen.add(ref.as_pointer())
                        ref_override = getattr(ref, "override_library", None)
                        ref_lib = getattr(ref, "library", None)
                        if ref_override is None:
                            if ref_lib is not None:
                                ref_aid = lib_status.get(ref_lib.name, {}).get("asset_id")
                                if ref_aid in owner_ids:
                                    lib_aid = ref_aid
                            break
                        ref = getattr(ref_override, "reference", None)
                # Resolve by the originating library. A shared collection name is not a violation
                # when that library is one of the registered owners of the name.
                if lib_aid not in owner_ids:
                    _add_failure(
                        failures,
                        failing_object=col.name,
                        datablock_type="COLLECTION",
                        expected_source=ainfo.get("active_library_path", ""),
                        observed_source=clib.filepath,
                        rule_violated="NESTED_OR_WRONG_MASTER_COLLECTION",
                        repair_required=f"Relink collection '{col.name}' directly from '{ainfo.get('active_library_path')}' instead of '{clib.filepath}'.",
                    )

    # 3. Check objects, mesh data, armature data, shape keys, drivers, and materials
    scene_objs = list(bpy.context.scene.objects) if bpy.context.scene else list(bpy.data.objects)
    checked_objs = {o.as_pointer(): o for o in scene_objs}
    for o in bpy.data.objects:
        checked_objs.setdefault(o.as_pointer(), o)

    for obj in sorted(checked_objs.values(), key=lambda o: o.name):
        olib, omode = _origin_library(obj)
        base_obj = strip_blender_suffix(obj.name)
        name_owners: list[tuple[str, dict[str, Any]]] = list(obj_name_to_asset.get(base_obj, []))
        if not name_owners and obj.data is not None:
            name_owners = list(mesh_name_to_asset.get(strip_blender_suffix(obj.data.name), []))
        origin_aid = None
        if olib is not None:
            origin_aid = lib_status.get(olib.name, {}).get("asset_id")
        matched_asset: tuple[str, dict[str, Any]] | None = None
        if origin_aid:
            for cand in name_owners:
                if cand[0] == origin_aid:
                    matched_asset = cand
                    break
            if matched_asset is None and origin_aid in assets:
                matched_asset = (origin_aid, assets[origin_aid])
        elif name_owners:
            matched_asset = name_owners[0]
        owner_ids = {aid for aid, _ in name_owners}

        if obj.type in _GEOMETRY_TYPES:
            _audit_object_materials(obj, omode, mat_name_to_asset, failures, scene_file, scene_role, asset_id, assets)

        # Asset-master mode: allow the asset's own objects, reject embedded duplicates of OTHER assets
        if scene_role == "asset" and asset_id is not None:
            own_info = assets.get(asset_id) if asset_id else None
            own_names: set[str] = set()
            if own_info:
                own_sig = own_info.get("signature", {})
                own_names.update(strip_blender_suffix(n) for n in own_sig.get("objects", []))
                own_names.update(strip_blender_suffix(n) for n in own_sig.get("meshes", []))
            mesh_base = strip_blender_suffix(obj.data.name) if obj.data is not None else ""
            if own_info is None:
                # First registration: the candidate is not in the registry yet, so its
                # local objects cannot be distinguished from another asset by name alone.
                pass
            elif base_obj in own_names or mesh_base in own_names or asset_id in owner_ids:
                pass
            elif name_owners and omode == "local":
                other_id, other_info = name_owners[0]
                _add_failure(
                    failures,
                    failing_object=obj.name,
                    datablock_type="OBJECT",
                    expected_source=other_info.get("active_library_path", ""),
                    observed_source=f"embedded local duplicate inside asset '{asset_id}'",
                    rule_violated="EMBEDDED_DUPLICATE_ASSET",
                    repair_required=f"Remove embedded duplicate '{obj.name}' from '{asset_id}' and link '{other_id}' at set/stage assembly instead.",
                )
            # The master's own authored objects may be local. Linked or overridden
            # dependencies inside the master still have to pass the provenance checks.
            if omode == "local":
                continue

        # Stage / Set mode checks
        if omode == "local":
            if matched_asset is not None:
                aid, ainfo = matched_asset
                rule = "UNAUTHORIZED_LOCAL_DUPLICATE" if aid in linked_asset_ids else "LOCAL_PRODUCTION_OBJECT"
                _add_failure(
                    failures,
                    failing_object=obj.name,
                    datablock_type="OBJECT",
                    expected_source=ainfo.get("active_library_path", ""),
                    observed_source=f"local object in {scene_file.name if scene_file else '<unsaved>'}",
                    rule_violated=rule,
                    repair_required=f"Delete local object '{obj.name}' and link/override from '{ainfo.get('active_library_path')}' via place_asset.py.",
                )
                continue
            # In a stage scene with a registry, local production geometry (MESH/ARMATURE) is forbidden
            # unless explicitly tagged as a non-asset stage helper.
            if scene_role == "stage" and registry_available and obj.type in (_GEOMETRY_TYPES | {"ARMATURE"}) and not obj.get("stage_helper", False):
                _add_failure(
                    failures,
                    failing_object=obj.name,
                    datablock_type=obj.type,
                    expected_source="Linked approved asset or studio set master in production-registry.json",
                    observed_source=f"local {obj.type} object in {scene_file.name if scene_file else '<unsaved>'}",
                    rule_violated="UNLINKED_STAGE_GEOMETRY",
                    repair_required=f"Move '{obj.name}' into an approved asset or studio set master and link it via place_asset.py.",
                )
            continue

        # Object is linked or overridden: trust the originating library when it is an approved master.
        # Shared object names across registered masters must not override library identity.
        if olib is not None and name_owners and origin_aid is None:
            aid, ainfo = name_owners[0]
            _add_failure(
                failures,
                failing_object=obj.name,
                datablock_type="OBJECT",
                expected_source=ainfo.get("active_library_path", ""),
                observed_source=olib.filepath,
                rule_violated="NON_MASTER_OBJECT_SOURCE",
                repair_required=f"Relink '{obj.name}' from canonical master '{ainfo.get('active_library_path')}' instead of '{olib.filepath}'.",
            )

        # Every overridden object must retain the data of its own linked reference.
        # Another registered master is approved, but it is still the wrong source.
        if omode == "override":
            ov_ref = obj.override_library.reference
            if ov_ref is None:
                _add_failure(
                    failures,
                    failing_object=obj.name,
                    datablock_type="OBJECT",
                    expected_source="Linked reference object from an approved master",
                    observed_source="library override has no reference",
                    rule_violated="BROKEN_OBJECT_OVERRIDE",
                    repair_required=f"Resync or re-link the library override '{obj.name}'.",
                )
            else:
                current_data = getattr(obj, "data", None)
                reference_data = getattr(ov_ref, "data", None)
                if not _same_reference_data(current_data, reference_data):
                    _, current_mode = _origin_library(current_data)
                    # Existing geometry and armature checks already report localized data.
                    already_reported = current_data is not None and current_mode == "local" and (
                        obj.type in _GEOMETRY_TYPES or obj.type == "ARMATURE"
                    )
                    if not already_reported:
                        rule = "WRONG_OBJECT_DATA_SOURCE"
                        if obj.type == "MESH":
                            rule = "WRONG_MESH_SOURCE"
                        elif obj.type in _GEOMETRY_TYPES:
                            rule = "WRONG_GEOMETRY_SOURCE"
                        elif obj.type == "ARMATURE":
                            rule = "WRONG_ARMATURE_SOURCE"
                        _add_failure(
                            failures,
                            failing_object=f"{obj.name} (data={current_data.name if current_data is not None else '<none>'})",
                            datablock_type=obj.type,
                            expected_source=_data_source(reference_data),
                            observed_source=_data_source(current_data),
                            rule_violated=rule,
                            repair_required=f"Restore the data datablock that '{obj.name}' uses in its linked master.",
                        )

        # Verify obj.data provenance (mesh and other geometry datablocks / Armature)
        if obj.type in _GEOMETRY_TYPES and obj.data is not None:
            me = obj.data
            dlib, dmode = _origin_library(me)
            data_kind = "MESH" if obj.type == "MESH" else obj.type
            local_rule = "LOCALIZED_MESH_DATA" if obj.type == "MESH" else "LOCALIZED_GEOMETRY_DATA"
            expected_src = (
                matched_asset[1].get("active_library_path", olib.filepath if olib else "")
                if matched_asset
                else (olib.filepath if olib else "approved master library")
            )
            if dmode == "local":
                _add_failure(
                    failures,
                    failing_object=f"{obj.name} (data={me.name})",
                datablock_type=data_kind,
                expected_source=expected_src,
                observed_source=f"local {data_kind} datablock in {scene_file.name if scene_file else '<unsaved>'}",
                rule_violated=local_rule,
                    repair_required=f"Restore linked Mesh datablock on '{obj.name}' from '{expected_src}' via library override resync or re-link.",
                )
            elif dmode == "override":
                ov = me.override_library
                bad_props = [
                    p.rna_path
                    for p in getattr(ov, "properties", [])
                    if not p.rna_path.startswith(_ALLOWED_MESH_OVERRIDE_PREFIXES)
                ]
                if bad_props:
                    _add_failure(
                        failures,
                        failing_object=f"{obj.name} (data={me.name})",
                        datablock_type="MESH",
                        expected_source=expected_src,
                        observed_source=f"forbidden mesh override properties: {bad_props}",
                        rule_violated="FORBIDDEN_MESH_OVERRIDE",
                        repair_required=f"Clear local mesh property overrides on '{me.name}'; edit geometry/shape keys only in '{expected_src}'.",
                    )
                if dlib is not None:
                    linfo = lib_status.get(dlib.name, {})
                    mesh_aid = linfo.get("asset_id")
                    if mesh_aid is None and (matched_asset is not None or origin_aid):
                        _add_failure(
                            failures,
                            failing_object=f"{obj.name} (data={me.name})",
                            datablock_type="MESH",
                            expected_source=expected_src,
                            observed_source=dlib.filepath,
                            rule_violated="NON_MASTER_MESH_SOURCE",
                            repair_required=f"Relink Mesh '{me.name}' from '{expected_src}'.",
                        )
            elif dlib is not None:
                linfo = lib_status.get(dlib.name, {})
                mesh_aid = linfo.get("asset_id")
                if mesh_aid is None and (matched_asset is not None or origin_aid):
                    _add_failure(
                        failures,
                        failing_object=f"{obj.name} (data={me.name})",
                        datablock_type="MESH",
                        expected_source=expected_src,
                        observed_source=dlib.filepath,
                        rule_violated="NON_MASTER_MESH_SOURCE",
                        repair_required=f"Relink Mesh '{me.name}' from '{expected_src}'.",
                    )

            # Drivers on the object and its datablock (rig controls, constraints, transforms)
            for drv_label, drv_block in ((obj.name, obj), (f"{obj.name}.data", me)):
                _audit_block_drivers(
                    drv_block,
                    drv_label,
                    expected_src,
                    failures,
                    matched_asset,
                )

            # Validate shape keys & drivers on this mesh
            sk = getattr(me, "shape_keys", None)
            if sk is not None:
                ad = getattr(sk, "animation_data", None)
                found_driver_paths: set[str] = set()
                if ad and ad.drivers:
                    for fcurve in ad.drivers:
                        found_driver_paths.add(_driver_identity(fcurve))
                        drv = fcurve.driver
                        broken_reason = None
                        if not fcurve.is_valid or not drv.is_valid:
                            broken_reason = "driver.is_valid is False"
                        else:
                            for var in drv.variables:
                                for tgt in var.targets:
                                    if tgt.id is None:
                                        broken_reason = f"driver variable '{var.name}' target id is None"
                                        break
                                    m = _CUSTOM_PROP_PATH_RE.match(tgt.data_path or "")
                                    if m:
                                        prop_name = m.group(1)
                                        if prop_name not in tgt.id.keys():
                                            broken_reason = f"missing custom property '{prop_name}' on '{tgt.id.name}'"
                                            break
                                if broken_reason:
                                    break
                        if broken_reason:
                            _add_failure(
                                failures,
                                failing_object=f"{obj.name}.{me.name}.{fcurve.data_path}",
                                datablock_type="DRIVER",
                                expected_source=f"Valid linked driver targeting overridden rig control from {expected_src}",
                                observed_source=broken_reason,
                                rule_violated="BROKEN_SHAPE_KEY_DRIVER",
                                repair_required=f"Fix or resync shape-key driver '{fcurve.data_path}' on '{expected_src}' and verify rig control properties.",
                            )
                # Check expected drivers from registered asset signature
                if matched_asset is not None:
                    sig_drivers = matched_asset[1].get("signature", {}).get("drivers", {})
                    base_me = strip_blender_suffix(me.name)
                    for exp_dp in sig_drivers.get(base_me, []):
                        if not _driver_present(exp_dp, found_driver_paths):
                            _add_failure(
                                failures,
                                failing_object=f"{obj.name}.{me.name}.{exp_dp}",
                                datablock_type="DRIVER",
                                expected_source=f"Driver '{exp_dp}' from {expected_src}",
                                observed_source="missing driver on shape keys",
                                rule_violated="MISSING_SHAPE_KEY_DRIVER",
                                repair_required=f"Resync library override or restore driver '{exp_dp}' on master '{expected_src}'.",
                            )


        elif obj.type == "ARMATURE" and obj.data is not None:
            arm = obj.data
            arm_expected = (
                matched_asset[1].get("active_library_path", olib.filepath if olib else "")
                if matched_asset
                else (olib.filepath if olib else "approved master library")
            )
            for drv_label, drv_block in ((obj.name, obj), (f"{obj.name}.data", arm)):
                _audit_block_drivers(drv_block, drv_label, arm_expected, failures, matched_asset)
            alib, amode = _origin_library(arm)
            if amode == "local":
                expected_src = (
                    matched_asset[1].get("active_library_path", olib.filepath if olib else "")
                    if matched_asset
                    else (olib.filepath if olib else "approved master library")
                )
                _add_failure(
                    failures,
                    failing_object=f"{obj.name} (data={arm.name})",
                    datablock_type="ARMATURE",
                    expected_source=expected_src,
                    observed_source=f"local Armature datablock in {scene_file.name if scene_file else '<unsaved>'}",
                    rule_violated="LOCALIZED_ARMATURE_DATA",
                    repair_required=f"Restore linked Armature datablock on '{obj.name}' from '{expected_src}'.",
                )
        elif omode in ("linked", "override"):
            other_expected = (
                matched_asset[1].get("active_library_path", olib.filepath if olib else "")
                if matched_asset
                else (olib.filepath if olib else "approved master library")
            )
            _audit_block_drivers(obj, obj.name, other_expected, failures, matched_asset)
            if obj.data is not None:
                _audit_block_drivers(obj.data, f"{obj.name}.data", other_expected, failures, matched_asset)

    _audit_geometry_nodes_modifiers(
        scene_file=scene_file,
        scene_role=scene_role,
        asset_id=asset_id,
        assets=assets,
        mat_name_to_asset=mat_name_to_asset,
        failures=failures,
        warnings=warnings,
    )

    passed = len(failures) == 0
    return {
        "ok": passed,
        "pass": passed,
        "scene": str(scene_file) if scene_file else "",
        "scene_role": scene_role,
        "scene_sha256": file_sha256(scene_file) if (scene_file and scene_file.is_file()) else "",
        "registry": str(reg_file) if reg_file else "",
        "libraries": list(lib_status.values()),
        "asset_revisions": asset_revisions,
        "failure_count": len(failures),
        "failures": failures,
        "warnings": warnings,
    }



_GN_HELPER_CONSUMERS = {
    "GeometryNodeProximity",
    "GeometryNodeCameraInfo",
    "ShaderNodeVectorMath",
    "ShaderNodeMath",
    "FunctionNodeCompare",
    "ShaderNodeSeparateXYZ",
}


def _read_gn_mod_input(mod: Any, identifier: str) -> Any:
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        grp = mod.properties.inputs.get(identifier)
        if grp is not None and "value" in grp:
            return grp["value"]
    return mod.get(identifier)


def _gn_interface_input_map(ng: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    iface = getattr(ng, "interface", None)
    if iface is None:
        return out
    for item in iface.items_tree:
        if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT":
            out[item.identifier] = item
    return out


def _resolve_gn_datablock_input(
    ng: Any,
    sock: Any,
    bound_inputs: dict[str, Any],
) -> Any:
    seen_socks: set[int] = set()
    cur = sock
    while cur is not None:
        sid = cur.as_pointer()
        if sid in seen_socks:
            return None
        seen_socks.add(sid)
        if not (cur.is_linked and cur.links):
            return getattr(cur, "default_value", None)
        from_sock = cur.links[0].from_socket
        from_node = from_sock.node
        if from_node.bl_idname == "NodeReroute":
            cur = from_node.inputs[0] if from_node.inputs else None
            continue
        if from_node.bl_idname == "NodeGroupInput":
            ident = getattr(from_sock, "identifier", from_sock.name)
            if ident in bound_inputs:
                return bound_inputs[ident]
            imap = _gn_interface_input_map(ng)
            iface_sock = imap.get(ident)
            return getattr(iface_sock, "default_value", None) if iface_sock is not None else None
        return None
    return None


def _downstream_consumers(out_sock: Any) -> list[str]:
    """Return bl_idnames of non-reroute downstream nodes reachable from out_sock."""
    targets: list[str] = []
    if not (out_sock and out_sock.is_linked and out_sock.links):
        return targets
    stack = [lnk.to_node for lnk in out_sock.links if lnk.to_node is not None]
    seen: set[int] = set()
    while stack:
        nd = stack.pop()
        nid = nd.as_pointer()
        if nid in seen:
            continue
        seen.add(nid)
        if nd.bl_idname == "NodeReroute":
            if nd.outputs and nd.outputs[0].is_linked:
                for lnk in nd.outputs[0].links:
                    if lnk.to_node is not None:
                        stack.append(lnk.to_node)
        else:
            targets.append(nd.bl_idname)
    return targets


def _object_info_is_helper_only(node: Any) -> bool:
    """Return True if an Object Info node only feeds exclusion/camera distance helpers, not geometry/instances."""
    geo_out = node.outputs.get("Geometry")
    if geo_out and geo_out.is_linked and geo_out.links:
        targets = _downstream_consumers(geo_out)
        if targets and all(t == "GeometryNodeProximity" for t in targets):
            return True
        return False
    other_targets: list[str] = []
    for out_name in ("Location", "Transform", "Rotation", "Scale"):
        other_targets.extend(_downstream_consumers(node.outputs.get(out_name)))
    if not other_targets:
        return True
    return all(t in _GN_HELPER_CONSUMERS for t in other_targets)


def inspect_geometry_nodes_modifier(obj: Any, mod: Any) -> dict[str, Any]:
    """Cycle-safe inspection of a Geometry Nodes modifier and any nested GeometryNodeGroup trees."""
    sources: list[dict[str, Any]] = []
    helpers: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    realize_nodes: list[str] = []

    ng = getattr(mod, "node_group", None)
    if ng is None:
        return {
            "sources": sources,
            "helpers": helpers,
            "materials": materials,
            "realize_instances": False,
            "realize_nodes": realize_nodes,
            "realize_reason": "",
        }

    root_bound: dict[str, Any] = {}
    for ident, item in _gn_interface_input_map(ng).items():
        if item.socket_type in ("NodeSocketObject", "NodeSocketCollection", "NodeSocketMaterial"):
            root_bound[ident] = _read_gn_mod_input(mod, ident)

    def _walk(tree: Any, bound: dict[str, Any], prefix: str, active_stack: frozenset[int]) -> None:
        if tree is None:
            return
        tid = tree.as_pointer()
        if tid in active_stack:
            return
        next_stack = active_stack | {tid}
        for node in tree.nodes:
            if getattr(node, "mute", False):
                continue
            bid = node.bl_idname
            node_path = f"{prefix}/{node.name}" if prefix else node.name
            if bid == "GeometryNodeGroup" and getattr(node, "node_tree", None) is not None:
                sub_tree = node.node_tree
                sub_bound: dict[str, Any] = {}
                for inp in node.inputs:
                    if inp.type in ("OBJECT", "COLLECTION", "MATERIAL"):
                        sub_ident = getattr(inp, "identifier", inp.name)
                        sub_bound[sub_ident] = _resolve_gn_datablock_input(tree, inp, bound)
                _walk(sub_tree, sub_bound, node_path, next_stack)
            elif bid == "GeometryNodeCollectionInfo":
                col = _resolve_gn_datablock_input(tree, node.inputs.get("Collection"), bound)
                if col is not None:
                    clib, cmode = _origin_library(col)
                    sources.append({
                        "node": node_path,
                        "kind": "COLLECTION",
                        "name": col.name,
                        "mode": cmode,
                        "library": clib.filepath if clib else None,
                    })
            elif bid == "GeometryNodeObjectInfo":
                ref_obj = _resolve_gn_datablock_input(tree, node.inputs.get("Object"), bound)
                if ref_obj is not None:
                    rlib, rmode = _origin_library(ref_obj)
                    rec = {
                        "node": node_path,
                        "kind": "OBJECT",
                        "name": ref_obj.name,
                        "mode": rmode,
                        "library": rlib.filepath if rlib else None,
                    }
                    if _object_info_is_helper_only(node):
                        helpers.append(rec)
                    else:
                        sources.append(rec)
            elif bid == "GeometryNodeSetMaterial":
                mat = _resolve_gn_datablock_input(tree, node.inputs.get("Material"), bound)
                if mat is not None:
                    mlib, mmode = _origin_library(mat)
                    materials.append({
                        "node": node_path,
                        "name": mat.name,
                        "mode": mmode,
                        "library": mlib.filepath if mlib else None,
                    })
            elif bid == "GeometryNodeRealizeInstances":
                realize_nodes.append(node_path)

    _walk(ng, root_bound, ng.name, frozenset())

    reason = ""
    for holder in (obj, ng):
        if holder is not None and "blenderbot_realize_reason" in holder.keys():
            val = str(holder["blenderbot_realize_reason"]).strip()
            if val:
                reason = val
                break

    return {
        "sources": sources,
        "helpers": helpers,
        "materials": materials,
        "realize_instances": len(realize_nodes) > 0,
        "realize_nodes": realize_nodes,
        "realize_reason": reason,
    }


def _audit_geometry_nodes_modifiers(
    *,
    scene_file: Path | None,
    scene_role: str,
    asset_id: str | None,
    assets: dict[str, Any],
    mat_name_to_asset: dict[str, tuple[str, dict[str, Any]]],
    failures: list[dict[str, Any]],
    warnings: list[str],
) -> None:
    import bpy

    col_name_to_asset = {
        info.get("collection_name", ""): (aid, info)
        for aid, info in assets.items()
        if info.get("category") != "materials" and info.get("collection_name")
    }
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        for mod in obj.modifiers:
            if mod.type != "NODES" or mod.node_group is None:
                continue
            info = inspect_geometry_nodes_modifier(obj, mod)
            for src in info["sources"]:
                if src["mode"] == "local":
                    base = strip_blender_suffix(src["name"])
                    reg_match = col_name_to_asset.get(base)
                    should_fail = (
                        scene_role in ("set", "stage")
                        or (reg_match is not None and reg_match[0] != asset_id)
                    )
                    if should_fail:
                        expected = (
                            reg_match[1].get("active_library_path", "linked approved master")
                            if reg_match
                            else "linked approved asset master via place_asset.py --source-only"
                        )
                        _add_failure(
                            failures,
                            failing_object=f"{obj.name}.{mod.name} ({src['node']})",
                            datablock_type=src["kind"],
                            expected_source=expected,
                            observed_source=f"local {src['kind']} '{src['name']}' in {scene_file.name if scene_file else '<unsaved>'}",
                            rule_violated="LOCAL_GEOMETRY_NODES_SOURCE",
                            repair_required=(
                                f"Link the approved master with place_asset.py --source-only and wire it into "
                                f"'{obj.name}.{mod.name}' instead of local {src['kind']} '{src['name']}'."
                            ),
                        )
            for mat in info["materials"]:
                if mat["mode"] == "local":
                    base = strip_blender_suffix(mat["name"])
                    m_matches = [
                        (aid, inf)
                        for aid, inf in (mat_name_to_asset.get(base) or [])
                        if inf.get("category") == "materials"
                    ]
                    if m_matches and not any(aid == asset_id for aid, _ in m_matches):
                        owner_id, owner_info = m_matches[0]
                        expected_src = ", ".join(
                            sorted({inf.get("active_library_path", "linked material master") for _, inf in m_matches})
                        )
                        _add_failure(
                            failures,
                            failing_object=f"{obj.name}.{mod.name} ({mat['node']})",
                            datablock_type="MATERIAL",
                            expected_source=expected_src or owner_info.get("active_library_path", "linked material master"),
                            observed_source=f"local Material '{mat['name']}'",
                            rule_violated="LOCAL_GEOMETRY_NODES_MATERIAL",
                            repair_required=(
                                f"Link material master '{owner_id}' via place_asset.py and assign it to "
                                f"Set Material node '{mat['node']}'."
                            ),
                        )
            if info["realize_instances"]:
                if not info["realize_reason"]:
                    _add_failure(
                        failures,
                        failing_object=f"{obj.name}.{mod.name} ({', '.join(info['realize_nodes'])})",
                        datablock_type="GEOMETRY_NODES",
                        expected_source="Unrealized instances (or explicit blenderbot_realize_reason justification)",
                        observed_source="Undocumented Realize Instances node",
                        rule_violated="UNDOCUMENTED_REALIZE_INSTANCES",
                        repair_required=(
                            f"Remove Realize Instances from '{obj.name}.{mod.name}' to preserve GPU instancing, "
                            "or document why realization is required in custom property 'blenderbot_realize_reason'."
                        ),
                    )
                else:
                    warnings.append(
                        f"Geometry Nodes '{obj.name}.{mod.name}' uses documented Realize Instances: {info['realize_reason']}"
                    )

    if scene_role in ("set", "stage"):
        manual_counts: dict[tuple[str, str], int] = {}
        for obj in bpy.data.objects:
            if obj.type == "EMPTY" and obj.instance_type == "COLLECTION" and obj.instance_collection is not None:
                col = obj.instance_collection
                if col.library is not None:
                    key = (col.name, col.library.filepath)
                    manual_counts[key] = manual_counts.get(key, 0) + 1
        for (col_name, lib_fp), cnt in sorted(manual_counts.items()):
            if cnt >= 2:
                warnings.append(
                    f"Suspected manual duplicate placement: {cnt} linked collection instances of '{col_name}' ({lib_fp}). "
                    "Prefer a Geometry Nodes modifier unless each copy is an individually animated hero."
                )


def assert_ownership_or_raise(
    registry_path: str | Path | None = None,
    *,
    scene_role: str = "stage",
    asset_id: str | None = None,
) -> dict[str, Any]:
    """Run validate_open_scene and raise RuntimeError with JSON diagnostics on failure."""
    report = validate_open_scene(registry_path=registry_path, scene_role=scene_role, asset_id=asset_id)
    if not report["pass"]:
        raise RuntimeError(
            "Ownership validation failed ("
            f"{report['failure_count']} violation(s)):\n"
            + json.dumps(report["failures"], indent=2)
        )
    return report


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", help="Path to production-registry.json (auto-discovered if omitted)")
    parser.add_argument("--scene-role", choices=("stage", "set", "asset"), default="stage")
    parser.add_argument("--asset-id", help="Asset id when validating an asset master (--scene-role asset)")
    parser.add_argument("--report", help="Optional JSON output path")
    parser.add_argument("--require-pass", action="store_true", help="Exit non-zero if any violation is found (default: exit non-zero on failure)")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    report = validate_open_scene(
        registry_path=args.registry,
        scene_role=args.scene_role,
        asset_id=args.asset_id,
    )
    payload = json.dumps(report, indent=2)
    if args.report:
        out = Path(args.report).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if report["pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
