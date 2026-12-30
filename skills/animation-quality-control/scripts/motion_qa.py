"""Frame-indexed checks. All thresholds use meters and degrees unless specified."""
import math
import runpy
from collections import Counter
from pathlib import Path
import sys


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

_reports = runpy.run_path(str(Path(__file__).parent / "upstream" / "algorithms.py"))
contact_report = _reports["contact_report"]
quaternion_report = _reports["quaternion_report"]


def action_report(actor, *, channel=None):
    """Inventory the active Action slot, optionally filtering by RNA path."""
    ad = actor.animation_data
    if not ad or not ad.action:
        return dict(status="inconclusive", curves=0)
    curves = [curve for layer in ad.action.layers for strip in layer.strips
              for bag in strip.channelbags if bag.slot_handle == ad.action_slot_handle
              for curve in bag.fcurves if channel is None or curve.data_path == channel]
    counts = Counter(k.interpolation for f in curves for k in f.keyframe_points)
    return dict(status="inspect" if counts else "inconclusive", curves=len(curves),
                keys=sum(counts.values()), interpolation=dict(counts),
                muted=sum(f.mute for f in curves), invalid=sum(not f.is_valid for f in curves))


def planted(frames, points_m, fps, *, ground_m, band_m, speed_m_s, slip_m,
            min_frames=3):
    """Score one declared plant. Never credit a partial or subsampled plant."""
    report = contact_report(frames, points_m, fps, ground_m, band_m,
                            speed_m_s, slip_m, min_frames)
    dense = all(b == a + 1 for a, b in zip(frames, frames[1:]))
    complete = (report["contact_count"] == 1 and
                report["contacts"][0]["sample_count"] == len(frames))
    report["complete"] = dense and complete
    if report["status"] == "pass" and not report["complete"]:
        report["status"] = "inconclusive"
    return report


def grip(frames, positions_m, rotations, *, tolerance_m, tolerance_deg):
    """Measure relative grip from an agreed initial sample, including gradual drift."""
    if not (len(frames) == len(positions_m) == len(rotations)):
        raise ValueError("Unequal sample counts")
    if any(not math.isfinite(t) or t < 0 for t in (tolerance_m, tolerance_deg)):
        raise ValueError("Invalid grip tolerance")
    if any(len(p) != 3 or not all(map(math.isfinite, p)) for p in positions_m):
        raise ValueError("Invalid position")
    rotations_report = quaternion_report(frames, rotations)
    if rotations_report["invalid_quaternion_count"]:
        return dict(status="fail", rotations=rotations_report)
    if len(frames) < 2:
        return dict(status="inconclusive")
    def unit(q):
        norm = math.hypot(*q)
        return [x / norm for x in q]
    q0 = unit(rotations[0])
    distances = [math.dist(p, positions_m[0]) for p in positions_m]
    angles = [math.degrees(2 * math.acos(min(1., abs(sum(
        a * b for a, b in zip(q0, unit(q))))))) for q in rotations]
    bad = [f for f, d, a in zip(frames, distances, angles)
           if d > tolerance_m or a > tolerance_deg]
    dense = all(b == a + 1 for a, b in zip(frames, frames[1:]))
    return dict(status="fail" if bad else ("pass" if dense else "inconclusive"),
                peak_m=max(distances), peak_deg=max(angles), failed=bad,
                rotations=rotations_report)


def frame_samples(scene, frames, measure):
    """Callback returns detached values evaluated at each requested frame."""
    mark = scene.frame_current, scene.frame_subframe
    try:
        for frame in frames:
            scene.frame_set(frame)
            yield frame, measure()
    finally:
        scene.frame_set(mark[0], subframe=mark[1])


def relative_pose(rig, bone, prop):
    """Call after a dependency-graph update. Remove scale and reject sheared prop axes."""
    import bpy
    graph = bpy.context.evaluated_depsgraph_get()
    actor = rig.evaluated_get(graph)
    handle = prop.evaluated_get(graph).matrix_world
    # A prop can have unapplied uniform or nonuniform scale. Use rigid world axes.
    axes = handle.to_3x3().normalized()
    if not axes.is_orthogonal or axes.determinant() <= 0:
        raise ValueError("Invalid or sheared reference axes")
    frame = axes.to_4x4()
    frame.translation = handle.translation
    rel = frame.inverted() @ actor.matrix_world @ actor.pose.bones[bone].matrix
    return tuple(rel.translation * bpy.context.scene.unit_settings.scale_length), tuple(rel.to_quaternion())


def vertices(obj):
    """Return evaluated world-space points for one mesh, in Blender units."""
    import bpy
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    try:
        if not mesh or not mesh.vertices:
            raise ValueError("Empty geometry " + obj.name)
        return [ev.matrix_world @ v.co for v in mesh.vertices]
    finally:
        ev.to_mesh_clear()


def surface(obj):
    """World-space evaluated surface used by the contact matrix."""
    import bpy
    from mathutils.bvhtree import BVHTree
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    try:
        if not mesh or not mesh.polygons:
            raise ValueError("No faces on " + obj.name)
        return BVHTree.FromPolygons([ev.matrix_world @ v.co for v in mesh.vertices],
                                    [tuple(p.vertices) for p in mesh.polygons])
    finally:
        ev.to_mesh_clear()


def contacts(objects, required=(), forbidden=()):
    """Only score explicitly declared pairs of intersecting surfaces."""
    yes, no = [set(tuple(sorted(p)) for p in pairs) for pairs in (required, forbidden)]
    if yes & no or any(len(p) != 2 or p[0] == p[1] for p in yes | no):
        raise ValueError("Conflicting or invalid contact pairs")
    if not (yes or no):
        return dict(status="inconclusive")
    names = {n for pair in yes | no for n in pair}
    trees = {n: surface(objects[n]) for n in names}
    hits = {(a, b) for a, b in yes | no if trees[a].overlap(trees[b])}
    return dict(status="fail" if yes - hits or hits & no else "pass",
                missing=sorted(yes - hits), unexpected=sorted(hits & no))


def clearance(points, *, axis, limit, direction, scale, minimum_m):
    """Signed gap from a plane. Positive direction means coordinates >= limit."""
    if axis not in (0, 1, 2) or direction not in (-1, 1) or scale <= 0 or minimum_m < 0:
        raise ValueError("Invalid plane parameters")
    gaps = [(p[axis] - limit) * direction * scale for p in points]
    if not gaps or not all(map(math.isfinite, gaps)) or not math.isfinite(minimum_m):
        raise ValueError("Invalid geometry or margin")
    gap = min(gaps)
    return dict(status="pass" if gap >= minimum_m else "fail", gap_m=gap)


def ownership_report(registry_path=None, *, scene_role='stage'):
    """Run the authoritative asset ownership audit and return asset revisions + failures."""
    return ownership.validate_open_scene(registry_path=registry_path, scene_role=scene_role)
