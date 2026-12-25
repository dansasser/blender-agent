# Technology Stack

Install steps are in the [setup guide](../playbook/SETUP.md). Check each one with the [readiness list](../playbook/READINESS.md).

| Component | Needed for |
|---|---|
| Agent app | Grok Bot, Codex, OpenCode or Claude Code. The first four skills were tested in Codex. The other five come from film work done in OpenCode. The asset-creation and set-creation skills were added afterward. No app has run all eleven on one film yet |
| Python 3.11+ | Package check, new projects, clip and sound scripts. No extra Python packages |
| Blender 5.2.5 LTS | All scene work and rendering, with the EEVEE renderer |
| Blender Lab MCP 1.0.3 | Connects the agent to Blender |
| FFmpeg, with ffprobe | Encoding, joining and checking clips and sound |
| Editable Motion Paths 2.0.8 | Optional Blender extension for the skill of the same name |
| Voice and music tools, bring your own | Voices and music beds. For voices, for example ElevenLabs, OpenAI TTS, a local open-source voice model such as Piper or Kokoro, or recorded human voice actors. For music beds, for example Freesound for Creative Commons licensed music and effects, a local DAW or synthesizer, or public AI audio and music tools such as ElevenLabs Sound Effects or Suno, subject to their licenses |
| [LoopCraft](https://github.com/storytold/loopcraft) | Optional. Designs sound effects and finishes music. A free, open-source ArtCraft app with a built-in MCP server |
| [SoundCraft](https://github.com/storytold/soundcraft) | Optional. Places, mixes and masters the sound. A free, open-source ArtCraft app with a built-in MCP server |

LoopCraft and SoundCraft are optional. If your project uses a different voice, sound or mixing app, write that in its brief. The skills still tell the agent what to check. The commands made for LoopCraft and SoundCraft won't carry over to a different app.

The motion measurements include code from another project, with its [license](../skills/animation-quality-control/scripts/upstream/LICENSE) and [notice](../skills/animation-quality-control/scripts/upstream/NOTICE.md).
