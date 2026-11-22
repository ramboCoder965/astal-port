# Milestone status

Owner requested a pause/save on 2026-11-21. The current session has stopped; replacement-helper instructions are in docs/AI_HANDOFF.md.

- 0 — done: hash table, complete file sizes, three-pressing comparisons, canonical 3S choice and article review recorded; survey tests pass and Git metadata writes now work. BIOS first-read behavior remains a milestone 1 tracing follow-up.
- 1 — blocked: satrecomp selected and slave BIOS mask bug corrected; interpreter-only Linux and Windows builds link, two Linux 900-frame boots match, and Wine matches all 900 hashes / 15 PNGs. Await owner confirmation that saved frames show the Sega logo; visual acceptance is not assumed.
- 2 — done: all 52 movies in `games/astal/movies/` (boot/menu/gameplay, intro/system overlays `LOG.BIN`/`APT.BIN`/`BPT.BIN`/`CPT.BIN`, natural attract cycle, options/secret-mode/stage-select, 2P bird mode, 25 selector scene-entry movies, and 16 post-load boss/action-stage `scenes-play/` movies) replay on both Linux and Wine (`89,347` block records at `63,467` addresses, `1,222,896` instructions, `0` fused, `0` skipped) with zero interpreter fallbacks, clear code-write audits, and identical per-frame hashes/PNGs; core `A0SYS.BIN` subsystems are named in `games/astal/src/addresses.h` (Milestone 1 owner visual confirmation remains explicitly blocked in `docs/HUMAN_CHECKS.md`).
- 3 — blocked: `tools/pngdiff.py` and unit tests are ready, but `mednafen` and `ymir` are not installed in this environment; reference frame/audio captures from an accurate emulator are requested in `docs/HUMAN_CHECKS.md`. VDP2 colour-calculation warnings remain open.
- 4 — blocked: requires milestone 3 correctness.
- 5 — blocked: requires milestone 4 acceptance.
- 6 — blocked: requires milestone 5 acceptance.
- 7 — blocked: requires milestone 6 acceptance.
- 8 — blocked: requires milestone 7 acceptance.
- 9 — blocked: optional, requires explicit owner request after the working port.
- 10 — blocked: requires preceding required milestone acceptance.
