# Astal AI handoff — 2026-11-21

The owner asked Codex to stop and save because the weekly allowance is nearly exhausted. No new development should be started by this Codex session. A replacement helper can continue when the owner invokes it. No automatic review is scheduled; the owner intends to have Codex review the helper's work tomorrow.

## Branch and review baseline

- Helper branch: `ai/astal-m2-continuation` (checked out in this workspace).
- Fixed review baseline: tag `checkpoint-astal-ai-handoff-2026-11-21`.
- Coverage checkpoint: `6695cf6`; Linux-first workflow: `361aed3`.
- Work on the helper branch, keep small commits with actual checks, and leave the baseline tag/master intact. Do not merge, squash or rewrite the baseline before review.
- Review commands: `git log --oneline checkpoint-astal-ai-handoff-2026-11-21..ai/astal-m2-continuation` and `git diff checkpoint-astal-ai-handoff-2026-11-21...ai/astal-m2-continuation`.

Read AGENTS.md, PLAN.md, docs/STATUS.md and the latest sections of docs/NOTES.md before working. The owner's latest workflow preference is Linux-first iteration: checkpoint Windows builds/small Wine smoke tests, full cross-platform matrices at milestone acceptance or for demonstrated parity problems. Do not spend the next session repeating the completed Windows matrix.

## Current state

Milestone 0 is done. Milestone 1's owner visual confirmation remains blocked; requests are already in docs/HUMAN_CHECKS.md. Milestone 2 is in progress. Later milestones have not been accepted.

The port builds Linux natively and Windows through MinGW-w64. BIOS slave interrupt-mask and CD selector/partition/retained-end bugs were fixed. The normal first-stage path reaches mode 05/state 02 with changing samples. The existing alternate-title selector reaches 25 scene choices through mode 06. All 25 requested loaded files were identified using three file-specific RAM spans, including constant-data spans where code prefixes are shared.

The expanded database has 69,342 records at 51,322 addresses; 13,267 addresses have distinct code versions. Generated output contains 936,843 instructions, zero fused functions and zero skipped blocks. Keep `RECOMP_ARGS := --max-function-blocks 1`: fused functions previously diverged from the interpreter. Do not edit generated C++ by hand or discard alternate byte versions at an address.

This is scene-entry coverage, not full playthrough/reference correctness. Further normal-gameplay branches, transitions and APT/BPT/CPT intro-overlay coverage remain open. SCU DSP use has not been settled. VDP2 colour-calculation warnings remain. No graphics/audio correctness exception has been approved.

## Completed checks — reuse the evidence

- All 25 scene movies: interpreter control, block-only control and three native replays, 3,600 frames each, zero translated fallbacks, matching every hash/12 PNG samples, clear code-write audits: `work/astal/scene-checks-ewddr54d/report.json`.
- Wine parity for all 25: `work/astal/scene-checks-7yx6h0wa/report.json` (first 3) and `work/astal/scene-checks-b5e9od7m/report.json` (other 22).
- Normal boot/menu/gameplay native suites: `work/astal/coverage-boot-upgkodlx/report.json`, `coverage-menu-start-n28342_k/report.json`, `coverage-gameplay-probe-ycaqv77_/report.json` (latter two also under work/astal/).
- Their Wine suites: `work/astal/coverage-boot-2tbqcxsh/report.json`, `coverage-menu-start-6ihx1lvh/report.json`, `coverage-gameplay-probe-a220ucr5/report.json` (all under work/astal/). Hashes and sampled pixels retain the prior normal baselines.
- Selector UI: `work/astal/coverage-stage-select-9h6uq7ma/report.json`, 1,400 frames, mode 04, full native suite passed. Its standalone Wine replay is deferred.
- All 12 Python tooling tests passed. Synthetic CD tests passed natively and under Wine in the preceding CD checkpoint. All local patches applied to a fresh pinned upstream archive and exactly reproduced the modified sources; reverse checks passed.
- No test/build job remains intentionally running. No additional Windows check was launched after the owner requested the faster cadence.

## Reproduction and local artifacts

Only **Astal (USA) (3S)** is supported. Disc: `versions/Astal (USA) (3S)/Astal (USA) (3S).cue`. Never write to versions/. Runtime binaries are `build/astal-dev/astal` and `build/astal-windows/astal.exe`. Toolkit source is pinned in tools/setup_evaluation.sh and local changes live in tools/patches/.

The current ignored block database is `work/astal/blocks.txt`, with a saved copy at `work/astal/blocks-handoff-2026-11-21.txt`; SHA-256 `ccb9d59c2cd67976a4e1c9e95e4347e70448a4a65de0084ac0926ed206e1924d`. Keep these expensive discoveries. Generated sources, extracted files, dependencies, reports and captures are also ignored and remain available in this checkout; they are not in the handoff branch.

- Build Linux: `CMAKE_PREFIX_PATH="$PWD/work/deps/SDL" make`.
- Targeted example: `python3 tools/check_coverage.py --disc 'versions/Astal (USA) (3S)/Astal (USA) (3S).cue' --movie games/astal/movies/scenes/r19.txt --frames 3600 --test-write 637:060DBB82:0004`.
- Selector movies require the test-only mode write. Normal boot/menu/gameplay movies must omit it. Reports enforce this distinction. Mode/state are big-endian words, not bytes.
- Recording report: `work/astal/scenes-xetzlzbc/report.json`; selector RAM: `work/astal/stage-selector-menu/high.bin`. tools/record_scenes.py generates isolated recording databases; union records by address AND exact code bytes before translating. Never let parallel recordings overwrite one shared database.
- tools/check_scenes.py drives batch validation, but prefer targeted Linux checks during discovery. The complete matrix has already passed for the present entry movies.

All runs must remain headless and muted, with lossless PNG captures only. Do not view screenshots as the agent; use scripted comparisons and keep owner requests in HUMAN_CHECKS.md. Keep original behavior/default graphics/timing intact. Do not track game/BIOS data, RAM, generated game code, captures, or private SCSP material.

The private independent SCSP repository remains optional and unintegrated. Do not publish it, duplicate its attack/slot/DELAY components, replace working toolkit audio without evidence, or block unrelated progress on it.

## Suggested next bounded work

Choose one milestone-2 gap on Linux: verify intro-overlay execution, or extend a scene movie with deterministic post-load inputs to cover progression/branches. Record evidence, translate newly reached blocks, check affected interpreter/compiled parity and code invalidation, then update NOTES/STATUS. Do not launch a new hardware runtime, audio rewrite, renderer enhancement or full Windows matrix as the default next step.

For tomorrow's review, report changed files, motivating failures, exact evidence paths, checks actually run, and remaining limits. Preserve the distinction between reference correctness, scene entry, and full-stage progression.
