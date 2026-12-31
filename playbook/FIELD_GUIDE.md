# Blender field guide

[Playbook](STUDIO.md) / [Setup](SETUP.md) / [Readiness](READINESS.md)

## Find your way around

The **3D Viewport** is the scene window. The **Outliner** lists objects. The **Timeline** shows time in frames. Blender sends shortcuts to the area under your pointer. These controls assume Blender’s default keymap.

| Goal | Try this | Without a number pad or middle button |
|---|---|---|
| Find a lost object | Select its name in the Outliner. Move the pointer over the viewport and press Numpad period | View → Frame Selected |
| See the whole set | Home | View → Frame All |
| Orbit, pan, zoom | Drag the middle mouse button, Shift-drag that button, or scroll | Drag the axis gizmo, hand or magnifier in the viewport corner |
| See front, right or top | Numpad 1, 3 or 7 | Click the corresponding end of an axis on the gizmo |
| See the active camera | Numpad 0 toggles camera view | Click the camera icon beside the viewport |
| Inspect a pose | Left and Right arrows step one frame | Drag the Timeline playhead or enter the frame number |
| Find a command | F3 and type its name | Use the editor’s menus |

[Navigation reference](https://docs.blender.org/manual/en/latest/editors/3dview/navigate/navigation.html) · [Camera reference](https://docs.blender.org/manual/en/latest/editors/3dview/navigate/camera_view.html)

## Review without disturbing the shot

- **Protect the camera.** Leave camera view before orbiting. If Camera to View is enabled, navigating in camera view can move the shot. Avoid aligning the camera to your view during inspection.
- **Check the mode.** Object Mode selects whole objects. Edit Mode changes geometry. Pose Mode acts on a rig. For inspection start in Object Mode. If you accidentally start moving, rotating or scaling, press Esc before confirming.
- **Protect timing.** Check that Auto Keying is off before exploring a copy. Moving a control can create keys. New neighboring keys can also change the curve leading into an approved pose. Ask for a comparison of the protected frames.
- **Look through the problem.** For a grip, check the back of the hand and the thumb from opposite sides. Follow the shoulder, elbow and wrist together. For a rise, use a front view for knee spacing and a side view for balance. For a hinge, look at the pivot and clearance throughout the swing.
- **Check the export.** Slow viewport playback can make timing look wrong. Watch the actual clip at normal speed, then pause on the issue. Give the agent the clip version, view, timestamp and what should stay unchanged.
- **Plan a move.** Save the scene before using relative file paths. In a Blender file, `//` means the folder holding that file. Use **File → External Data → Report Missing Files** after moving a copy. Keep linked assets together. Ask before relinking or replacing anything.

## When something goes wrong

| Symptom | First check | Proof of recovery |
|---|---|---|
| Package check reports a missing or modified file | Extract the original ZIP again into a clean folder. Keep projects, caches and downloads outside it | The package verifies |
| Skill absent or duplicated | Reopen your agent app in the project. Codex and OpenCode look in `.agents/skills`. Claude Code looks in `.claude/skills`. Check for one folder per skill with SKILL.md at its top level. Identify conflicting versions before changing anything | The official picker and host discovery identify the intended installation |
| No Blender tools | Run your app’s `mcp list` command and check the server environment’s help command from [setup](SETUP.md). Start a fresh session after registration | The agent can name its Blender tools |
| Tools listed but window unreachable | Check the correct Blender instance, online permission and add-on status. Check for a conflicting listener. Keep local defaults matched | Live object names match the Outliner |
| Window works but saved-file check fails | Check the file was saved, the server’s BLENDER_PATH points to an executable and the host can read the project | Background counts match the saved scene |
| Wrong scene or unexpected changes | Stop editing. Compare the open scene, saved file and approved baseline. Preserve unsaved work separately before reopening anything | Director identifies the intended starting version |
| Motion tool refuses to edit | Check extension identity, version, duplicate repositories and an unmodified trial copy | A new isolated trial passes the copy check and protected poses stay fixed |
| Missing texture or object | Check missing-file report, the active view layer and the separate viewport and render visibility controls | The reopened scene and test view both show the intended object |
| The agent forgets the job in a long chat | Ask it to read its AGENTS.md again, then the current state in PROJECT.md | It names the approved version and the next step without asking you to decide again |
| Hands or feet drift between good poses | Ask whether every frame of the contact was solved, or only the key poses | The floor check passes on every frame |
| Actor passes through the set | Run the clearance check, then change the action so there is room | It passes and the replay looks natural |
| First frame after a cut shows the old shot | Render one frame at a time with the draft script | Both sides of the cut look right |
| Frames saved in the wrong place | Give Blender a full folder path | The new folder has every frame |
| Joined film stops early on a phone | Join it again with re-encoding | It plays to the end on that phone |
| Clip has no sound | Check whether it was commissioned as a silent rehearsal | Sound remains open until the project reaches its sound review |

## When an installed program shows as unresolved

The checker searches the current terminal’s executable search path. Set an override only in that terminal. In the release folder, use the appropriate example, entering actual executable locations without surrounding quotes. Skip the FFmpeg setting if unused.

**PowerShell**

```powershell
$env:BLENDER_BIN = Read-Host "Blender executable"
$env:FFMPEG_BIN = Read-Host "FFmpeg executable"
python -B tools/agent.py
```

**macOS or Linux**

```sh
printf 'Blender executable: '
read -r BLENDER_BIN
printf 'FFmpeg executable: '
read -r FFMPEG_BIN
export BLENDER_BIN FFMPEG_BIN
python3 -B tools/agent.py
```

A **found** result confirms the checker located a program. Test the [two Blender connections](READINESS.md) independently. Keep local settings out of the release and the shared project brief.

## Quick Reference: Ownership & Promotion

- Place an approved asset: `blender -b stage.blend --python skills/stage-setup/scripts/place_asset.py -- --registry production-registry.json --asset <id> --override --verify-reload`
- Validate a stage: `blender -b stage.blend --python tools/ownership.py -- --registry production-registry.json --require-pass`
- Promote / roll back a master: `python -B skills/asset-creation/scripts/promote.py promote|rollback --registry production-registry.json --asset-id <id> --revision v002 --verify-dependents`
- Link a Geometry Nodes source without a stray scene copy: `blender -b set_master.blend --python skills/stage-setup/scripts/place_asset.py -- --registry production-registry.json --asset <id> --scene-role set --source-only`
- Build an instanced Geometry Nodes modifier (`surface-scatter`, `grid-array`, `curve-distribute`): `blender -b set_master.blend --python skills/geometry-nodes/scripts/build_geometry_nodes.py -- --mode surface-scatter --host-object GroundPlane --source-collection <Collection> --seed 42 --save`
- Audit Geometry Nodes provenance & instances: `blender -b set_master.blend --python skills/geometry-nodes/scripts/geometry_nodes_check.py -- --registry production-registry.json --scene-role set`
