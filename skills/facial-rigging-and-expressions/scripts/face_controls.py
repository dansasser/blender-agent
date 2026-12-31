"""Static face utilities. Accept an overridden (linked) or master Blender armature using the studio slider names."""
from contextlib import contextmanager
import math
from pathlib import Path
import sys
import bpy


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

SIDES = ("R", "L")
SLIDERS = tuple(name+" "+side for side in SIDES
                for name in ("Blink","Upper","Lower","Brow lift","Brow tilt")) + (
                "Jaw open","Mouth width","Smile","Crooked","Teeth","Tongue")
KEYS = ("Face pose",) + SLIDERS
SPEECH = (
    {"Mouth width": .4},
    {"Jaw open": .95, "Tongue": .84},
    {"Jaw open": .36, "Smile": .41, "Teeth": .98, "Mouth width": .87},
    {"Jaw open": .86, "Mouth width": -.69},
    {"Jaw open": .36, "Mouth width": -.94},
    {"Jaw open": .2, "Mouth width": .16, "Teeth": 1., "Smile": .09},
)

def read(rig):
    if rig.type != "ARMATURE" or rig.library or not set(KEYS).issubset(rig.keys()):
        raise ValueError("Expected a local studio face rig with selector and all 16 sliders")
    return {key:rig[key] for key in KEYS}

def _apply(rig, values):
    for key,value in values.items():
        rig[key] = value
    rig.update_tag()
    bpy.context.view_layer.update()

def pose(rig, preset=0, **sliders):
    """Set an entire static pose. Validate all inputs before making changes."""
    read(rig)
    if type(preset) is not int or set(sliders)-set(SLIDERS):
        raise ValueError("Expected an integer preset and known slider names")
    values = {"Face pose":preset, **{k:float(sliders.get(k,0.)) for k in SLIDERS}}
    for k,v in values.items():
        ui = rig.id_properties_ui(k).as_dict()
        if not math.isfinite(v) or not ui["min"] <= v <= ui["max"]:
            raise ValueError(f"{k} outside rig limits: {v}")
    _apply(rig, values)

@contextmanager
def audition(rig):
    saved = read(rig)
    try:
        yield
    finally:
        _apply(rig, saved)

def probe(rig, parts):
    """Check actual evaluated mesh response, expression diversity and reset. No saves."""
    parts = list(parts)
    if not parts or any(o.type != 'MESH' for o in parts):
        raise ValueError("Supply the facial mesh objects")
    def sample():
        graph = bpy.context.evaluated_depsgraph_get()
        rows=[]
        for obj in parts:
            ev = obj.evaluated_get(graph)
            rows.append(tuple(round(x,6) for v in ev.data.vertices for x in ev.matrix_world @ v.co))
        return tuple(rows)
    bpy.context.view_layer.update()
    original=sample()
    with audition(rig):
        for key in SLIDERS:
            base = {"Jaw open":.64} if key in ("Teeth","Tongue") else {}
            pose(rig,0,**base)
            before=sample()
            pose(rig,0,**base,**{key:.8})
            if before==sample():
                raise ValueError("No evaluated facial response to "+key)
        for cases in ([(i,{}) for i in range(6)],[(0,d) for d in SPEECH]):
            seen=set()
            for index,settings in cases:
                pose(rig,index,**settings)
                seen.add(sample())
            if len(seen)!=len(cases):
                raise ValueError("Indistinguishable static poses")
    if original!=sample():
        raise ValueError("Failed to restore initial geometry")
    return {"sliders":16,"expressions":6,"speech":6,"restored":True}


def verify_face_ownership(rig, registry_path=None):
    """Verify that linked/overridden head mesh, shape keys, and drivers remain authoritative."""
    if rig.type != "ARMATURE":
        raise ValueError("Expected an Armature object")
    return ownership.assert_ownership_or_raise(registry_path=registry_path, scene_role="stage")
