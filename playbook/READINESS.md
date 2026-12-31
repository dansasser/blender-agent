# Are we ready to work?

[Playbook](STUDIO.md) / [Setup](SETUP.md) / Readiness

Open the intended project. Identify the asset or stage file to check and compare the visible objects with Blender’s Outliner. Use a saved copy for the independent background check.

Open a terminal in your project and start your agent app: `codex`, `opencode` or `claude`. A project made with the starter already points to the package. For an older project, tell the agent where the package’s [AGENTS.md](../AGENTS.md) is. If the app asks to read outside the project folder, allow the package folder. Ask the agent which five workspace files it read. It should name TOOLS, SOUL, USER, ROLE and SECURITY.

## Ask these questions separately

**A · Can it see your window?**

> Read only. Use the live Blender MCP object summary. Tell me the scene name, workspace and object names you actually see. Do not open another file, move anything, save or render.

Compare with the Outliner. If the names do not match, stop. Check which Blender session owns the bridge. A list of available tools alone cannot identify the scene.

**B · Can it open your saved file independently?**

> Use the Blender MCP background data-block summary on the saved copy I identified. Report the scene name and counts of objects, meshes, cameras and lights. Check for missing files. Leave the open window and saved file unchanged.

Compare the results with the saved file. The background process reads the saved version. Your window should stay where it was. A failure here after A passes often points to the server’s Blender executable setting. See [common fixes](FIELD_GUIDE.md).

**C · Does the agent know how to work here?**

> Read the package instructions and project brief. Identify the project, allowed action and output location. Check which required skills this host actually discovers. Tell me which capabilities are still untested. Stop before creating anything.

Check that it identifies your project and the intended installed packages. The release checker lists bundled skills even if none have been installed. Ask for a limited functional check on a disposable copy before relying on an installed skill.

## Readiness checklist

- [ ] The package verifies and the project has a brief and learning record.
- [ ] The agent read its five workspace files, the playbook and the brief, and names the skills it can use.
- [ ] The live summary matches the visible scene.
- [ ] The background check reads the intended file and reports no missing dependencies.
- [ ] For voices and sound, the agent lists the connected tools it can actually see.
- [ ] The agent confirms it can write new versions in the project, preserve the baseline and locate FFmpeg if needed.
- [ ] You know which action you are authorizing and where it should stop.

Mark any missing requirement **OPEN**. Resolve it before the affected action. If you only need read-only inspection, a missing video encoder can wait.

## Before using a skill

Test each needed skill on a disposable copy. Ask Stage Setup to compare opening marks after reopening. Ask QA to detect a known slide and report its frame. For face work, confirm a compatible rig can return to neutral. For motion editing, verify the extension version, edit one test pose and check both neighbors and reset. For bodies, have it place one hand and run the floor check. For clips, have it join two short drafts and check the result. Record which tests passed in that project.

## Ownership & Geometry Nodes Readiness

Before rendering or delivering footage, confirm `production-registry.json` is present, all linked libraries resolve via relative `//` paths to registered `<id>_approved.blend` masters, repeated/modular set dressing uses instanced Geometry Nodes (no local-copy node sources or undocumented `Realize Instances`), and both [ownership.py](../tools/ownership.py) and [geometry_nodes_check.py](../skills/geometry-nodes/scripts/geometry_nodes_check.py) exit `0` across active set and stage scenes.
