# AGENTS.md — Astal native port

Standing rules for any coding agent working in this repository. Read `PLAN.md` next; it holds the milestones. Work through them in order and do not skip a milestone's acceptance checks.

## What this project is

A native Windows and Linux port of **Astal** (Sega Saturn, USA release) made by **static recompilation**: the game's SH-2 machine code is translated ahead of time to C++ and compiled against a runtime that stands in for the Saturn's hardware. It is not an emulator wrapper and not a hand rewrite of the game.

The game played is **Astal (USA)**: 1S, 2S and 3S, whose data track is the same, and any other image whose files all match. A Japanese disc gives its voices only. Development and tests use 3S.

## Hard rules

1. **No game data in git.** `versions/` (the disc images), anything extracted from them, the BIOS, and any generated C++ that embeds game code or data stay untracked. Add them to `.gitignore` before the first commit. The port loads the player's own disc image at run time.
2. **Never modify the files in `versions/`.** Treat them as read-only. Work on copies under `work/`.
3. **Graphics are not altered.** No filtering, no AI upscaling, no redrawn art, no changed palettes. Default output is the original pixels, point-sampled. Anything else is an option that defaults to off.
4. **Gameplay speed is fixed.** Game logic always advances at the original rate (NTSC, about 59.94 ticks per second) regardless of display refresh rate. Never scale logic timing to reach a higher frame rate.
5. **Every enhancement is a toggle** with the original behaviour as the default: widescreen, frame interpolation, restored content, difficulty options.
6. **Determinism is the test.** The same input movie must produce the same per-frame hashes on every run and on both operating systems. A change that breaks determinism is a bug, even if the game looks fine.
7. **Verify, don't trust.** Addresses, file names and toolkit features quoted in `PLAN.md` come from public write-ups and READMEs that were not checked against these disc images. Confirm each one before building on it and record the result in `docs/NOTES.md`.
8. **Licences.** The toolkit chosen in milestone 1 sets the port's licence (satrecomp is GPL-3.0-only). Keep `THIRD_PARTY_NOTICES.md` current. Copy no code from emulators whose licence conflicts with it.

## Existing independent SCSP components

- Repository: https://github.com/ramboCoder965/saturn-scsp — **PRIVATE; must remain private**. Local checkout: `/home/buheshma/Development/scsp-independent/`. Do not change its visibility or publish/vendor its source, reference vectors, probes or captures into Astal commits, public CI logs or release artifacts.
- Reuse the existing attack envelope, slot voice and bounded DELAY DSP effect when an Astal requirement calls for them; do not independently duplicate that functionality unnecessarily. Read the library's `README.md`, `docs/COMPONENTS.md` and `docs/PROVENANCE.md` before using it.
- Keep working toolkit audio in place. The library is optional: do not block Astal milestones, builds or tests on its availability, pending research or integration. Investigate an observed Astal audio failure first; adopt only the components needed to address a demonstrated gap, with game-specific adapters and sound-driver policy kept in Astal.
- PR #1 (`scsp-consolidation`) was verified merged into `main` at `a85d5a4f938c0fbc309d886e5d428b313f28064e`. This is a reviewed candidate, **not an installed Astal dependency**. Recheck merge status and the intended revision before selecting or changing a dependency; pin an exact reviewed commit rather than following a moving branch.
- Claude's consolidation report: attack 54/54 reference vectors; slot-voice tests passing with 13 historical mismatches retained; four DELAY suites and the combined consumer/integration test passing; all seven CTest targets and ASan/UBSan checks passing; Windows cross-build without warnings. These results were reported, not rerun by the Astal agent. Some historical reference probes were not rerun during consolidation, and a Windows compile is not a Windows runtime test.
- This is not a complete SCSP emulator or general DSP. Attack does not supply decay/release; slot voice requires caller-supplied envelope attenuation; DELAY supports only its measured program profile. Reference observations are not hardware acceptance, and vector redistribution rights are uncleared. Preserve these limits and provenance when evaluating reuse.
- For any actual integration, document the motivating failure and selected revision in `docs/NOTES.md`, update component notices, and verify the affected behavior with headless, muted Linux/Wine runs, deterministic hashes and file-only audio comparisons. Passing the component suites does not establish Astal audio correctness. Continue unrelated Astal work while any audio-specific question remains open.

## How to work

- All emulator, Wine and native test runs must be headless and muted so they do not interrupt the owner. Audio checks may write dumps only.
- Generated images must be lossless PNG. If a capture produces BMP, convert it losslessly to PNG and delete the generated BMP. Never alter original disc media or dependency resources to enforce this output rule.
- You cannot see the screen. Check your work with headless runs, per-frame hashes, PNG frame dumps compared by script, and audio dumps. When a result needs human eyes or hands, stop and add an entry to `docs/HUMAN_CHECKS.md` (what to run, what to look for), then continue with work that does not depend on it.
- Keep a running log in `docs/NOTES.md`: what you learned about the game (memory map, file formats, addresses per disc version), dead ends, and open questions.
- Keep `docs/STATUS.md` current: one line per milestone with done / in progress / blocked and the reason.
- Small commits, one topic each, with the check you ran in the message.
- If a milestone's approach fails twice, write down why in `docs/NOTES.md` and take the fallback named in `PLAN.md` instead of trying a third variation.
- The host is Linux. Build and test Linux natively. Build Windows by cross-compiling with MinGW-w64 and smoke-test under Wine; the owner does the real-Windows check.
- Use Linux as the routine development loop. Cross-build Windows and run a small headless/muted Wine smoke test at coherent checkpoints; use affected Windows tests for platform-specific changes. Reserve the full cross-platform movie matrix for milestone acceptance or a demonstrated platform/parity problem. Do not put every coverage discovery or small runtime iteration behind a full Windows rebuild/replay. All milestone acceptance checks still apply.
- **Categorize every graphics fix**: Every graphics fix must explicitly identify which of these categories it belongs to (in commit messages and `docs/NOTES.md`):

| Category | Meaning |
|---|---|
| `Hardware accuracy` | Corrects behavior inconsistent with Saturn hardware |
| `Reference parity` | Improves agreement with a trusted emulator |
| `Renderer parity` | Improves software/GPU agreement |
| `Compatibility` | Fixes crashes, hangs, or broken gameplay |
| `Performance` | Improves speed without changing intended behavior |

## Layout

```
Astal/
  AGENTS.md  PLAN.md
  versions/            disc images, read-only, untracked
  work/                extracted files, block databases, dumps, untracked
  third_party/         toolkit (submodule or synced copy)
  games/astal/         game.cfg, src/ (names, hooks, rewrites), movies/
  src/                 port-specific code (frontend, options, extras)
  tools/               scripts written for this project
  docs/                NOTES.md, STATUS.md, HUMAN_CHECKS.md, CONTROLS.md
```

Adjust the layout to whatever the chosen toolkit expects, and note the change here.
