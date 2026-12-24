# Technology Stack

Install steps are in the [setup guide](../playbook/SETUP.md). Check each one with the [readiness list](../playbook/READINESS.md).

| Component | Needed for |
|---|---|
| Agent app | Grok Bot, Codex, OpenCode or Claude Code. The first four skills were tested in Codex. The other five come from film work done in OpenCode. No app has run all nine on one film yet |
| Python 3.11+ | Package check, new projects, clip and sound scripts. No extra Python packages |
| Blender 5.2.5 LTS | All scene work and rendering, with the EEVEE renderer |
| Blender Lab MCP 1.0.3 | Connects the agent to Blender |
| FFmpeg, with ffprobe | Encoding, joining and checking clips and sound |
| Editable Motion Paths 2.0.8 | Optional Blender extension for the skill of the same name |
| Voice and music service | Voices and music beds. A separate service with its own account |
| LoopCraft | Designs sound effects and finishes music |
| SoundCraft | Places, mixes and masters the sound |

If your project uses a different voice, sound or mixing app, write that in its brief. The skills still tell the agent what to check. The commands made for LoopCraft and SoundCraft won't carry over.

The motion measurements include code from another project, with its [license](../skills/animation-quality-control/scripts/upstream/LICENSE) and [notice](../skills/animation-quality-control/scripts/upstream/NOTICE.md).
