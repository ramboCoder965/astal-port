# Milestone status

Owner requested a pause/save on 2026-11-21. The current session has stopped; replacement-helper instructions are in docs/AI_HANDOFF.md.

- 0 — done: hash table, complete file sizes, three-pressing comparisons, canonical 3S choice and article review recorded; survey tests pass and Git metadata writes now work. BIOS first-read behavior remains a milestone 1 tracing follow-up.
- 1 — blocked: satrecomp selected and slave BIOS mask bug corrected; interpreter-only Linux and Windows builds link, two Linux 900-frame boots match, and Wine matches all 900 hashes / 15 PNGs. Await owner confirmation that saved frames show the Sega logo; visual acceptance is not assumed.
- 2 — in progress: milestone 1 visual check remains explicitly blocked; independent coverage work now translates the boot/title/first-stage paths. Boot (3,600 frames), title-to-mode-05 (1,800), and an input probe (3,600) pass with zero fallbacks, three matching Linux runs and Wine parity. Updated CD selector partitions and retained Play endpoints release the observed first-stage load stall: the interpreter and translated 3,600-frame probe reach state 02 with changing PNG samples and pass three Linux replays plus Wine parity. A 9,000-frame exploration also progresses. All 25 alternate-title selector choices now have 3,600-frame recordings with verified loaded overlays; expanded Linux/Windows builds link and all 25 pass interpreter comparison plus three native replays with zero fallbacks. All 25 scene-entry Wine comparisons also pass; the selector UI passes Linux checks. Full scene progression, normal-gameplay branches, intro overlays and visual/reference correctness remain unverified.
- 3 — blocked: requires milestone 2 coverage and reference captures.
- 4 — blocked: requires milestone 3 correctness.
- 5 — blocked: requires milestone 4 acceptance.
- 6 — blocked: requires milestone 5 acceptance.
- 7 — blocked: requires milestone 6 acceptance.
- 8 — blocked: requires milestone 7 acceptance.
- 9 — blocked: optional, requires explicit owner request after the working port.
- 10 — blocked: requires preceding required milestone acceptance.
