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
| Voice tool, bring your own | Voices. For example ElevenLabs, OpenAI TTS, a local open-source voice model such as Piper or Kokoro, or recorded human voice actors |
| Sound and music tool, bring your own | Sound effects and music beds. For example Freesound for Creative Commons licensed effects, a local DAW or synthesizer, or public AI audio and music tools such as ElevenLabs Sound Effects or Suno, subject to their licenses |
| Mixing tool, bring your own | Places, mixes and masters the sound. For example FFmpeg, which is already required, Blender's built-in Video Sequence Editor, Audacity, which is free and open source, or Reaper or DaVinci Resolve Fairlight |

Blender Agent does not include a voice, sound or mixing app. Choose the tools for your project, write them in its brief, and follow each tool's own instructions. The skills still tell the agent what to check, whichever tools you use.

The motion measurements include code from another project, with its [license](../skills/animation-quality-control/scripts/upstream/LICENSE) and [notice](../skills/animation-quality-control/scripts/upstream/NOTICE.md).
