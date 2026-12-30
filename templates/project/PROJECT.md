# Production brief

Write down the title, the director, the current job, the tools you've approved, how reviews work, the frame rate and what the finished file must be. All paths in this project are relative to this folder. The director's own preferences are in [USER.md](USER.md).

## Assets and stage

List source assets, scene versions, dependent libraries, controls, reset procedure and camera coverage. Choose project folders with the director.

| Asset or set | Source version and relative location | Required action | Inspection evidence | Decision |
|---|---|---|---|---|
| | | | | |

### Asset and set stage gates

Track new or rebuilt hero assets (`asset-creation`) and locations (`set-creation`) separately so nothing advances past an unapproved gate.

| Asset or set | Lane (Quick Blockout / Professional / Staged) | Current gate | Last approved version | Inspection views | Decision | Next gate |
|---|---|---|---|---|---|---|
| | | | | | | |

Use the existing inventory instead of duplicating it here if the production already has one. Identify what can be reused, what needs revision and what is missing. Record provisional positions separately from the approved opening marks.

## Current state

For a new project the first approval is still open. For a resumed project keep the existing decisions. Record the accepted baseline, candidate version, review clip, decision scope, unresolved items and next authorized action. Keep the previous approved baseline during corrections.

## Review and learning

Use [the learning register](LEARNING.md) for reusable lessons. Keep private production evidence in this project.

## Session handoff

| Item | Current answer |
|---|---|
| Current phase, director and authorized task | |
| Expected result and stopping point | |
| Required skills and functional checks | |
| Agreed clip length and review size | |
| Live scene and saved copy verified | Open |
| Frame rate, format and sound scope | |
| Approved asset or set, version and intended use | |
| Approved movement and end pose | |
| Approved script, voices and timed shots | |
| Candidate and relative review path | |
| Director’s decision and remaining issues | Pending |
| Next authorized action | |

## Asset Registry & Ownership

- **Registry:** `production-registry.json` tracks approved active masters (`<id>_approved.blend`), immutable releases (`releases/<id>-v00X.blend`), SHA-256 digests, linked scenes, and render provenance.
- **Unified routine:** Single-asset flyer/product renders link the approved asset onto a minimal studio set master (backdrop + anchor + light rig) using the same linking and ownership checks as full sets.
