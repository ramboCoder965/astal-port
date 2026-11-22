# Milestone status

Owner requested a pause/save on 2026-11-21. The current session has stopped; replacement-helper instructions are in docs/AI_HANDOFF.md.

- 0 — done: hash table, complete file sizes, three-pressing comparisons, canonical 3S choice and article review recorded; survey tests pass and Git metadata writes now work. BIOS first-read behavior remains a milestone 1 tracing follow-up.
- 1 — blocked: satrecomp selected and slave BIOS mask bug corrected; interpreter-only Linux and Windows builds link, two Linux 900-frame boots match, and Wine matches all 900 hashes / 15 PNGs. Await owner confirmation that saved frames show the Sega logo; visual acceptance is not assumed.
- 2 — in progress: milestone 1 visual check remains explicitly blocked; independent coverage work now translates the boot/title/first-stage, 25 selector scene-entry, intro/system overlay (`LOG.BIN`, `APT.BIN`, `BPT.BIN`, `CPT.BIN`), natural attract-cycle (modes `02`/`08`/`09`/`03`/`07`), options/controls/sound-test/P2-secret-mode/P1-stage-select (`options-probe.txt`, verified in-menu at end mode `08`), 2P bird-mode (`gameplay-2p-bird.txt`), extended R11 gameplay, and all 16 post-load boss/action-stage (`scenes-play/` covering all 5 boss rounds + all 11 action stages) paths (`89,347` block records at `63,467` addresses), with core `A0SYS.BIN` subsystems named in `games/astal/src/addresses.h`. Prior boot/menu/gameplay and all 25 scene-entry suites passed on both Linux and Wine; all newly added Linux suites (including fixed `options-probe`, `gameplay-2p-bird`, and all 16 `scenes-play` 5,400-frame suites) pass full Linux interpreter/native parity with zero fallbacks and clear code-write audits. Final-database Windows cross-build and Wine `--wine-reference` validation for the new movies, plus visual/reference correctness, remain open.
- 3 — blocked: requires milestone 2 coverage and reference captures.
- 4 — blocked: requires milestone 3 correctness.
- 5 — blocked: requires milestone 4 acceptance.
- 6 — blocked: requires milestone 5 acceptance.
- 7 — blocked: requires milestone 6 acceptance.
- 8 — blocked: requires milestone 7 acceptance.
- 9 — blocked: optional, requires explicit owner request after the working port.
- 10 — blocked: requires preceding required milestone acceptance.
