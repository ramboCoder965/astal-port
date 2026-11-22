# Milestone status

Owner requested a pause/save on 2026-11-21. The current session has stopped; replacement-helper instructions are in docs/AI_HANDOFF.md.

- 0 — done: hash table, complete file sizes, three-pressing comparisons, canonical 3S choice and article review recorded; survey tests pass and Git metadata writes now work. BIOS first-read behavior remains a milestone 1 tracing follow-up.
- 1 — done: satrecomp selected and slave BIOS mask bug corrected; Linux and Windows builds link, boot frames match across Linux and Wine, and owner confirmed boot captures display Astal's opening artwork (`mode 02` `APT.BIN`; satrecomp HLE BIOS skips the Saturn BIOS Sega-logo sequence).
- 2 — done: all 52 movies in `games/astal/movies/` (boot/menu/gameplay, intro/system overlays `LOG.BIN`/`APT.BIN`/`BPT.BIN`/`CPT.BIN`, natural attract cycle, options/secret-mode/stage-select, 2P bird mode, 25 selector scene-entry movies, and 16 post-load boss/action-stage `scenes-play/` movies) replay on both Linux and Wine (`89,347` block records at `63,467` addresses, `1,222,896` instructions, `0` fused, `0` skipped) with zero interpreter fallbacks, clear code-write audits, and identical per-frame hashes/PNGs; core `A0SYS.BIN` subsystems are named in `games/astal/src/addresses.h`.
- 3 — in progress: `tools/pngdiff.py`, `tools/audiodiff.py`, and safeguarded `tools/capture_mednafen.py` (with 24/24 unit tests) are ready; first headless Mednafen boot reference capture (`58.4 MiB` `cscd`, auto-cleaned) and Astal `SATRECOMP_AUDIO_DUMP` comparison completed. Next: implement VDP2 colour calculation (`video: composition` warnings) in `satrecomp` via `tools/patches/` and verify pixel-diff improvement against reference frames.
- 4 — blocked: requires milestone 3 correctness.
- 5 — blocked: requires milestone 4 acceptance.
- 6 — blocked: requires milestone 5 acceptance.
- 7 — blocked: requires milestone 6 acceptance.
- 8 — blocked: requires milestone 7 acceptance.
- 9 — blocked: optional, requires explicit owner request after the working port.
- 10 — blocked: requires preceding required milestone acceptance.
