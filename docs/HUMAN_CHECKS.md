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

## Milestone 2 — Title and first-stage visual follow-up

The agent observed mode 08 at frame 637 and mode 05 at frame 1539 using the Start-button movie. Three independent 64-byte code spans identify R11.BIN loaded at 06002000 in the final RAM dump. This establishes an execution path, not visual or gameplay correctness.

- Open `work/astal/coverage-menu-start-9ksx1nld/native-1/frame-000900.png`, `frame-001500.png` and `frame-001800.png` to confirm the normal title and first-stage display. No application needs to run and there is no sound.
- The longer input probe's captures are `work/astal/coverage-gameplay-probe-op8v6d9a/native-1/frame-002400.png`, `frame-003000.png` and `frame-003600.png`. The seven samples from frame 1800 onward are pixel-identical, so movement has not been established; identify what screen is shown and whether it looks like a loading or error screen. The movie is an exploration probe, not a claim of completed gameplay.
- These older captures predate the CD fixes documented below. Layer colour calculation remains open; selector readback commands 43/45 now have tested implementations. Visual differences must not be treated as approved exceptions.
- All generated captures are lossless PNG. Generated BMP inventory was empty when the owner added the PNG-only rule; source media and Wine/dependency resources were left untouched.

## Milestone 2 — After the CD loading fix

The updated interpreter probe reaches mode 05/state 02/substate 01 by frame 3600. All seven sampled pictures from 1800 through 3600 differ, unlike the older stalled captures. This establishes progress past the observed loading stall, but the agent cannot identify the rendered scene visually.

- Inspect `work/astal/coverage-gameplay-probe-o745ilfg/interpreter/frame-002100.png`, `frame-002400.png`, `frame-003000.png` and `frame-003600.png`. Confirm whether the first stage and player are displayed, and describe missing layers, objects or incorrect colours. These are saved PNGs; opening them requires no running game or audio.
- The same movie briefly holds Right and presses A/B after frame 2400. Confirm whether the picture changes look consistent with gameplay rather than an error, transition or corrupt display. Do not infer a completed/playable stage merely from mode/state words or changing pixels.
- Audio balance, real controls and reference correctness remain unverified. Toolkit audio is unchanged; no private SCSP components have been integrated.

## Later checks

An interpreter boot build exists; gameplay and full sound correctness are not yet established. Screen, sound, controller and real-Windows checks will receive exact commands and expected behavior when their milestone builds exist.
