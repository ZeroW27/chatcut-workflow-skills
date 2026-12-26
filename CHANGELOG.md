# Changelog

All notable changes are recorded per skill. Versions follow Semantic Versioning.

## davinci-independent-voice-audio 0.1.0 - 2026-12-26

- Package the independent Resolve MCP voice workflow, submission and verification scripts.
- Preserve head sync and the final partial frame. Keep the project name local.
- Add scoped installation, backup and verification for the Codex skill.

## final-cut-aroll-captions 0.1.0 - 2026-12-18

- Add a separate optional Chinese SRT handoff with frame-aligned caption validation and clean fallback.

## chatcut-a-roll-hard-cut 0.1.1 - 2026-12-18

- Check available inputs and report only missing prerequisites before editing.

## chatcut-final-cut-compound-handoff 0.1.1 - 2026-12-18

- Check timeline identity and distinguish the optional caption step from the clean handoff.

- Prefer ChatCut or CheckCut's DaVinci Resolve XML export for cuts-only Final Cut handoffs.
- Preserve the original compound reference's audio subrole setting on every cut.

## chatcut-a-roll-hard-cut 0.1.0 - 2026-08-24

- Initial transcript-or-outline A-roll hard-cut workflow.
- Preserves meaningful off-script additions and selects the last complete natural take.
- Defines natural head and tail handles while prohibiting visual packaging and XML export.

## chatcut-final-cut-compound-handoff 0.1.0 - 2026-08-24

- Initial cuts-only ChatCut-to-Final-Cut handoff workflow.
- Packages compound-reference, inline-sync, and standalone conversion routes.
- Ignores ChatCut scale, position, speed, and keyframes.
- Adds frame-grid, reference, bounds, and cuts-only validation.
