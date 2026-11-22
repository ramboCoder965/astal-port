# Milestone status

Owner requested a pause/save on 2026-11-21. The current session has stopped; replacement-helper instructions are in docs/AI_HANDOFF.md.

- 0 — done: hash table, complete file sizes, three-pressing comparisons, canonical 3S choice and article review recorded; survey tests pass and Git metadata writes now work. BIOS first-read behavior remains a milestone 1 tracing follow-up.
- 1 — done: satrecomp selected and slave BIOS mask bug corrected; Linux and Windows builds link, boot frames match across Linux and Wine, and owner confirmed boot captures display Astal's opening artwork (`mode 02` `APT.BIN`; satrecomp HLE BIOS skips the Saturn BIOS Sega-logo sequence).
- 2 — done: all 52 movies in `games/astal/movies/` (boot/menu/gameplay, intro/system overlays `LOG.BIN`/`APT.BIN`/`BPT.BIN`/`CPT.BIN`, natural attract cycle, options/secret-mode/stage-select, 2P bird mode, 25 selector scene-entry movies, and 16 post-load boss/action-stage `scenes-play/` movies) replay on both Linux and Wine (`89,347` block records at `63,467` addresses, `1,222,896` instructions, `0` fused, `0` skipped) with zero interpreter fallbacks, clear code-write audits, and identical per-frame hashes/PNGs; core `A0SYS.BIN` subsystems are named in `games/astal/src/addresses.h`.
- 3 — in progress: `tools/pngdiff.py`, `tools/audiodiff.py`, and safeguarded `tools/capture_mednafen.py` (with 24/24 unit tests) are ready; VDP2 software colour calculation (`tools/patches/satrecomp-vdp2-color-calc.patch`) eliminates `video: composition` warnings across `boot`, `options-probe`, `gameplay-probe`, `r14`, and `r22` and passes Linux and Wine `--wine-reference` parity; `SATRECOMP_AUDIO_DUMP` is bit-exact deterministic (`2,656,325` frames, `max_delta=0`); persistent per-user backup RAM defaults (`tools/patches/satrecomp-per-user-backup.patch`) build on Linux and Windows with verified `32,768`-byte `"BackUpRam Format"` persistence. Next: frame-locked Mednafen/Ymir visual+audio verification and GPU-backend colour calculation.
- 4 — blocked: requires milestone 3 correctness.
- 5 — blocked: requires milestone 4 acceptance.
- 6 — blocked: requires milestone 5 acceptance.
- 7 — blocked: requires milestone 6 acceptance.
- 8 — in progress (blocked on milestone 7 acceptance for final sign-off): `games/astal/src/astal_game.cpp` implements all 5 opt-in `"Extras"` (`alt_title`, `vhs_logo`, `debug_display`, `unlock_stage_select`, `jp_difficulty`, all OFF by default), verified on Linux and Windows/Wine (`--list-features`, all-off determinism, and per-feature RAM verification).
- 9 — blocked: optional, requires explicit owner request after the working port.
- 10 — blocked: requires preceding required milestone acceptance.
