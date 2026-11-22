# Owner / environment checks

## Environment setup — 2026-11-21

- Resolved on continuation: Git metadata writes and all three GitHub toolkit clones now work.
- Resolved: MinGW-w64 and Wine were downloaded and extracted under ignored `work/deps/`; no system installation occurred. Windows cross-build and a headless, muted 900-frame Wine smoke run passed. Wine needs permission for its runtime socket outside the restricted workspace.

## Milestone 1 — Sega logo confirmation

All captured output is from **Astal (USA) (3S)**. Open the saved PNGs directly when convenient; no running emulator or audio is needed.

- Inspect `work/astal/boot-check-yrqt5gvr/1/frame-000540.png`, `frame-000600.png`, `frame-000660.png`, and nearby samples through `frame-000900.png`. Confirm whether the expected Sega logo appears during boot and whether the opening artwork has the expected colours and layout. Earlier samples through frame 480 are black.
- The matching Windows captures are under `work/astal/wine-smoke/`; the 15 sampled pictures are pixel-identical to Linux.
- To regenerate silently: `python3 tools/check_boot.py --disc 'versions/Astal (USA) (3S)/Astal (USA) (3S).cue'`. It prints a fresh report directory.
- Record the observed logo frame(s), or describe anything wrong. Nonblack PNGs, mode changes and matching hashes prove repeatability, but do not independently identify the picture as the Sega logo. Milestone 1 visual acceptance remains pending.

## Later checks

An interpreter boot build exists; gameplay and full sound correctness are not yet established. Screen, sound, controller and real-Windows checks will receive exact commands and expected behavior when their milestone builds exist.
