# ChatCut Workflow Skills

Reusable workflow skills for a talking-head editing pipeline:

1. `chatcut-a-roll-hard-cut` makes a content-only A-roll hard cut in ChatCut from a transcript or outline.
2. `chatcut-final-cut-compound-handoff` transfers an approved ChatCut cut list into a new Final Cut Pro FCPXML/FCPXMLD while preserving the original compound-clip media structure.
3. `final-cut-aroll-captions` optionally attaches an already checked, edit-relative Simplified Chinese SRT to a simple cut timeline on macOS. It requires Python 3, xmllint, accessible original media and a matching installed Final Cut Pro DTD. Keep the clean edit as fallback.

4. [davinci-independent-voice-audio](skills/davinci-independent-voice-audio/SKILL.md) processes independent voice WAVs in DaVinci Resolve over MCP. Each source gets its own timeline and WAV. The source starts at zero and a partial final frame is retained.

The skills intentionally separate editorial decisions from finishing. The first skill does not export XML; the second does not reinterpret the spoken content or transfer ChatCut visual motion.

## Repository layout

```text
skills/
  chatcut-a-roll-hard-cut/
  chatcut-final-cut-compound-handoff/
  final-cut-aroll-captions/
  davinci-independent-voice-audio/
tests/
  fixtures/
  run_tests.py
tools/
  validate_repo.py
```

Each skill folder is a self-contained package whose directory name matches the `name` in `SKILL.md`.

## Development

Run the complete local check from the repository root:

```bash
PYTHONPYCACHEPREFIX=/tmp/chatcut-workflow-skills-pycache python3 tools/validate_repo.py
PYTHONPYCACHEPREFIX=/tmp/chatcut-workflow-skills-pycache python3 tests/run_tests.py
git diff --check
```

Tests use synthetic XML, simulated Resolve objects and temporary installation directories. Never commit real media, private transcripts, Final Cut libraries, project exports, account IDs, or absolute user paths.

## Versioning

The skills version independently using Semantic Versioning. Each package has a `VERSION` file.

- Patch: a compatible correction to instructions, validation, or conversion behavior.
- Minor: a backward-compatible input mode or capability.
- Major: a breaking change to required inputs, editing policy, or output semantics.

Release tags are scoped by skill:

```text
chatcut-a-roll-hard-cut-v0.1.0
chatcut-final-cut-compound-handoff-v0.1.0
```

Treat Git as the development source of truth. Update the existing saved ChatCut Workflow Skill from a reviewed tag instead of creating duplicate skills for each revision.

## Keeping installations aligned

Edit only the packages in this repository. Run the checks above, then compare your installed copies with `python3 tools/sync_local.py`. Review differences before applying `python3 tools/sync_local.py --apply`. This backs up changed packages outside discovery directories, updates the editing skills in ~/.agents and ~/.claude and the Resolve skill in ~/.codex, and verifies installed files. Unknown extra files block replacement. No account or network changes are made.

For ChatCut My Skills, compare the existing package before replacing it by ID. Keep the version line in SKILL.md aligned with VERSION, which is repository metadata. Re-read the cloud package and compare all instruction, reference and script files. Local Skills and My Skills may show different copies. Reopen a session after updating to avoid stale instructions.

## Resolve installation

From a reviewed checkout, run the preview first. Apply only when the listed changes are expected.

```bash
python3 tools/sync_local.py --skill davinci-independent-voice-audio
python3 tools/sync_local.py --skill davinci-independent-voice-audio --apply
python3 tools/sync_local.py --skill davinci-independent-voice-audio
```

The last command should print OK. Sync is manual and one-way from Git to the installation. A legacy local SKILL.before-headsync.md stays untouched. Keep the exact project name on one line in ~/.config/davinci-independent-voice-audio/project.txt or supply it at runtime. The project, Fairlight chain, presets and media stay local. Resolve MCP, a configured 低音量A template, 音频wav_32bit and afinfo or ffprobe are required. The two Python snippets run inside Resolve MCP. Verify a real render separately after setup. To roll back, restore the affected skill from the backup path printed by the installer.

## Status

See CHANGELOG.md and each VERSION for current releases. Static and synthetic conversion checks pass; real Final Cut Pro import remains a manual acceptance step for each materially new conversion behavior.

## License

Licensed under the MIT License. See [LICENSE](LICENSE) for the full text.
