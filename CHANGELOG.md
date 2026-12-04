# Changelog

All notable changes are recorded per skill. Versions follow Semantic Versioning.

## chatcut-final-cut-compound-handoff (Unreleased)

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
