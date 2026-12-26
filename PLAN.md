# PLAN.md — Astal (Saturn, USA) native port for Windows and Linux

Read `AGENTS.md` first. This file is the work order. Each milestone ends with acceptance checks; do not start the next one until they pass or are logged as blocked in `docs/STATUS.md`.

## Decisions already made

| Topic | Decision | Why |
|---|---|---|
| Method | Static recompilation of the SH-2 code to C++ on top of an existing Saturn recompilation toolkit | A hand decompilation of the whole game is years of work. Toolkits for this now exist and have shipped ports. |
| Toolkit | First choice **satrecomp** (github.com/tmcleroy/satrecomp, GPL-3.0). Fallback **saturnkit** (github.com/vs-sr-dev/saturnkit, MIT). Also look at callumjenkins/saturn-recomp. | satrecomp already targets Windows, Linux and Steam Deck through SDL 3, renders on the GPU, and has widescreen hooks, saves, input movies and a check harness. |
| Language | C++20, CMake + Ninja, Python 3 for tools | What the toolkits use. |
| Graphics API | SDL 3 GPU API: **Direct3D 12 on Windows, Vulkan on Linux** | See "Direct3D 11" below. |
| Windowing, input, audio | SDL 3 | Gamepad hotplug and DualShock 4 / DualSense / Xbox support come built in. |
| Independent SCSP reuse | Existing **private** `ramboCoder965/saturn-scsp` components are available if a concrete Astal audio gap needs them; retain working toolkit audio by default | Attack envelope, slot voice and bounded DELAY are already independently developed. Reuse avoids duplication; neither integration nor new SCSP research is a milestone prerequisite. See AGENTS.md and docs/NOTES.md for scope, provenance and the reviewed merged revision. |
| Supported disc | **Astal (USA) (3S) only**, per owner direction | 1S, 2S and the unlabelled MDF are research references and require no support. |

### Direct3D 11

The owner asked for Direct3D 11 and also for a native Linux build. Direct3D 11 does not exist on Linux, and SDL 3's GPU API does not offer it, so a D3D11 renderer would be a second, Windows-only backend written by hand. The plan therefore ships on the toolkit's SDL GPU renderer (D3D12 / Vulkan). Milestone 9 adds an optional D3D11 backend for Windows if the owner still wants it once the port works. Do not start it earlier.

## Background facts to verify (not yet checked against these discs)

- Native picture: 320×224, NTSC. Confirm the actual VDP2 mode per scene.
- From the SHIRO "Under the Microscope: Astal" article (a local copy is in the repo root as `Under the Microscope_ Astal – SEGA SATURN, SHIRO!.html`; read it in full, including image captions). The article does not say which disc version its addresses belong to:
  - Main loop at `060b0000`, with 10 modes. Current mode byte at `060dbb82`.
  - Modes: 00 loading under Sega logo, 01 alternate "VHS-looking" Sega logo, 02 opening animation, 03 anime intro video, 04 **unused alternate title screen**, 05 gameplay, 06 unclear, 07 auto demo, 08 normal title screen, 09 Sega logo after soft reset.
  - Patch that boots into the unused title screen: `060b02a8 e204`.
  - The unused title screen has a stage select on by default that also reaches boss rounds and between-stage cutscenes, and a sound test that plays more tracks and shows each track's file name.
  - Debug display flag at `060dbb9e` (non-zero shows debug text).
  - Strings "ASS HEAD" / "ASS PALETTE" exist with no known way to display them.
- From The Cutting Room Floor: code files `APT.BIN`, `BPT.BIN`, `CPT.BIN`; the Japanese release gives 5 life points and unlimited continues where the USA release gives 3 and 1; the known button-code stage select ("Secret Mode") is entered from the options menu with controller 2, then a second code on controller 1.
- Video cutscenes use Sega's Cinepak ("CPK") library.

---

## Milestone 0 — Repository and disc survey

1. `git init`; write `.gitignore` covering `versions/`, `work/`, build output, generated code.
2. Inventory `versions/`: format of each image (BIN/CUE, CHD, ISO…), track list, SHA-256 of each track. Extract the ISO 9660 file system of each to `work/disc/<version>/` and diff the three trees file by file.
3. Read the Saturn header (product number, version, region, peripherals) and the first-read file of each.
4. Pick the canonical version (prefer the latest pressing if they differ) and write the reasons, plus every difference found, to `docs/NOTES.md`.
5. Read the local SHIRO HTML file and add anything this plan missed to `docs/NOTES.md`.

**Accept:** `docs/NOTES.md` has the hash table, file listing with sizes, the diff result, and the chosen version.

## Milestone 1 — Toolkit evaluation and bring-up

1. Clone satrecomp, saturnkit and saturn-recomp into `third_party/eval/`. Read each one's docs in full (for satrecomp: `docs/NEXT_GAME.md`, `CONTRIBUTING.md`, the `example/` game, `build.mk`). These projects are new and change weekly; trust the checked-out code over this plan.
2. Build each toolkit's own tests on Linux.
3. Score them against what Astal needs: both SH-2s, VDP1 scaled and distorted sprites, VDP2 scroll planes with line scroll, colour calculation, windows and (verify whether Astal uses them) rotation planes, SCSP + 68000 sound driver, CD-DA, Cinepak playback through the game's own code, backup RAM, Windows + Linux builds, GPU renderer, widescreen hooks, input movies, determinism checks.
4. Choose one. Record the choice and score table. If satrecomp's reference build against Ymir is still unavailable to outside users, plan to use Mednafen or stock Ymir frame and audio captures as the visual reference instead.
5. Create `games/astal/` from the toolkit's example, fill in the game config from milestone 0, and get a build that boots the disc on the interpreter fallback with no translated code.

**Accept:** a headless run reaches the Sega logo and writes frame PNGs to `work/`; a Windows cross-build links.
**Fallback:** if no toolkit boots the game after a real attempt at fixing the blockers, write up exactly what is missing and stop for the owner. Do not start a from-scratch runtime without sign-off.

## Milestone 2 — Coverage: from interpreter to recompiled code

**Iteration cadence:** develop and diagnose on Linux first. Use checkpoint Windows cross-builds and small headless/muted Wine smoke tests during discovery; run affected Windows tests when changing platform-specific behavior. The full Linux/Wine movie matrix below is required for milestone acceptance, rather than after every coverage expansion.

1. Record blocks reached by running headless with scripted input and random input. Write scripted movies that get through the menus and into each stage; use the stage select (button code, or forcing the mode byte) to reach every round, boss and cutscene without playing the whole game.
2. Translate, rebuild, repeat until the interpreter fallback count stays at zero across all movies.
3. Handle the awkward cases explicitly and document each: code loaded from disc at run time (the three `*PT.BIN` programs and any overlays), jump tables and computed jumps, self-modifying or copied code, slave SH-2 start-up, SCU DSP use if any.
4. Name functions as you learn them in `games/astal/src/` (main loop, mode handlers, object update, sprite list build, scroll setup, pad read, file load, sound commands).

**Accept:** every movie replays with zero interpreter fallbacks and identical per-frame hashes across three runs and across Linux and Wine.

## Milestone 3 — Correctness against a reference

1. For each movie, capture reference frames and audio from an accurate emulator (Mednafen's Saturn core or Ymir) at fixed frame numbers.
2. Script a pixel diff (`tools/pngdiff`) and an audio comparison. Fix runtime gaps in order: VDP2 layers and priorities, VDP1 sprites (scaling, distortion, Gouraud, half-transparency, mesh), colour calculation and fades, line scroll and windows, then sound (SCSP voices, envelopes, DSP effects, CD-DA timing), then video cutscenes.
   For demonstrated audio gaps, assess the existing private SCSP components before duplicating attack, slot-voice or DELAY work. Keep working toolkit audio unless evidence justifies replacing a specific part; the independent library is incomplete and must not block other development. Follow AGENTS.md's privacy, revision-selection and validation rules.
3. Backup RAM: saves load and store in the console's format in a per-user folder.
4. Add a list of human checks: full playthrough, sound balance, cutscene sync.

**Accept:** pixel-exact frames at native resolution for every sampled point, or a documented, owner-approved exception per difference. All scenes from power-on to credits reachable.

## Milestone 4 — Frame pacing and 60 / 90 / 120 fps

Game logic stays at the original tick rate in every mode.

1. **Find the game's real rate.** Measure how often the game advances logic versus VBLANK in each mode (gameplay, bosses, cutscenes). Some scenes may run at 30. Record it.
2. **Fixed-step simulation, decoupled presentation.** The simulation produces one "frame state" per tick: the resolved VDP1 command list, VDP2 scroll, zoom and line-scroll registers, colour offsets. Presentation draws from that state at the display's rate.
3. **Interpolation.** For output above the tick rate, draw in-between frames by interpolating between the last two frame states:
   - Match sprites between ticks by stable identity (the game's object slot that issued the command, found via the sprite-list builder named in milestone 2), not by list position.
   - Interpolate position, scale and distortion vertices; never interpolate animation frame, palette or priority.
   - Snap, don't interpolate, when an object spawns, dies, changes animation, or moves farther than a per-object threshold (teleports, screen wraps), and on scene cuts and camera cuts.
   - Interpolate scroll plane positions and zoom factors, with wrap-aware arithmetic.
   - Video cutscenes and fixed-rate effects play at their own rate.
4. **Options:** Off (original, lowest latency), 60, 90, 120, and "match display". Interpolation costs one tick of latency; say so in the option's description. 120 is an exact 2× of 60. 90 is 1.5×, so in-between frames land at uneven fractions; pace them by timestamp and recommend a variable-refresh display for that setting.
5. VSync on/off and variable refresh support through SDL.

**Accept:** with interpolation at 120, the simulation's per-tick hashes are identical to the 60 run for every movie (rendering cannot feed back into logic). A timing test shows a 10-minute movie finishes in the same wall time at every setting, within one tick. Human check: motion looks smooth, no ghost sprites at spawns or cuts.

## Milestone 5 — Resolution up to 4K, unaltered pixels

1. Default: render the game at native resolution, then scale to the window with integer scaling and point sampling, centred, with a correct NTSC pixel aspect ratio option (square pixels vs 4:3).
2. Scaling modes: integer (at 2160p that is 9× = 2016 lines with small bars), fit-height with sharp-bilinear (nearest-neighbour look without uneven pixel widths), stretch off by default.
3. Optional, off by default: draw VDP1 scaled and rotated sprites and VDP2 zoomed planes directly at output resolution. This uses the original texels with point sampling, so the art is unchanged but zoomed and rotated shapes get cleaner edges. Label it clearly as an enhancement.
4. Windowed, borderless and exclusive fullscreen; resolution list from the display; 1080p, 1440p, 2160p tested.

**Accept:** at 1×, 4× and 9× integer scale, downsampling the output by the scale factor reproduces the native frame exactly for every reference point.

## Milestone 6 — Widescreen

Goal: a wider view of the same world at the same pixel scale (for 16:9 about 398×224), not a stretched picture. This needs game-side changes, so it is the riskiest feature. Deliver it per scene type and fall back to 4:3 with side bars wherever it is not right.

1. Widen the VDP1 clip and VDP2 display area in the runtime; confirm the scroll planes' map size covers the extra columns without showing wrapped tiles.
2. Find and patch (as named hooks, never by editing recompiled output) the game's screen-width assumptions: object activation and removal distance, sprite culling, camera clamps at level edges, scroll-in of new tile columns, screen-edge collision for the player and bosses.
3. HUD: keep its original size, anchor it to the left and right edges.
4. Full-screen effects (fades, flashes, line-scroll water and heat effects, windows) must cover the wider area.
5. Scenes that stay 4:3: video cutscenes, title and menus, any boss arena or single-screen room whose art does not extend. Keep an explicit per-mode, per-stage table in `games/astal/src/` so each case is a data entry.
6. Options: 4:3 (default), 16:9, 16:10, 21:9 only if stage art and logic hold up.

**Accept:** every stage movie replays to completion in 16:9 without desync from a movie recorded in 16:9 (widescreen changes object activation, so 4:3 movies are not expected to match). Frame dumps at the level start, level end and each boss show no blank or wrapped columns. Human check on every stage.

## Milestone 7 — Controllers and input

1. SDL 3 gamepad API with the current community mapping database. Hotplug: connect, disconnect and reconnect at any time, including mid-game; pause on disconnect of the active pad (option). Two players supported (Astal has a second-player bird mode; verify and record how it is entered).
2. Recognise DualShock 4, DualSense and Xbox pads and show matching button glyphs in the port's own menus.
3. Default mapping. First read the game's own control assignments (manual text, options screen, the pad-read code) and write them to `docs/CONTROLS.md`. Then map **by action**: jump on the south face button (Cross / A), the main attack/grab on the west button (Square / X), the bird command on the east button (Circle / B), with Saturn X, Y, Z on north and the bumpers, Saturn L and R on the triggers, Start on Options / Menu. D-pad and left stick both drive the Saturn D-pad, with a sensible stick deadzone and 8-way gate.
4. Full rebinding UI for pad and keyboard, saved per device type. Rumble is not in the original; do not add it.
5. The two-controller cheat code must remain enterable (allow player 2 on keyboard).

**Accept:** automated test using SDL's virtual joystick covers add, remove, re-add and remap. Human check with a real DualShock 4, DualSense and Xbox pad over USB and Bluetooth on both operating systems.

## Milestone 8 — Frontend, options and restored content

1. First-run flow: ask for the disc image, verify both track hashes against Astal (USA) (3S) from milestone 0, accept only that release, and give a clear message for anything else. Product/version fields alone cannot distinguish 1S/2S/3S because their data tracks match.
2. Overlay menu (toolkit frontend, or Dear ImGui if it has none): video, frame rate, widescreen, audio volumes, controls, extras. Settings in a plain config file in the per-user folder.
3. **Extras, all off by default.** Re-locate each address in the canonical version first; the article's addresses may be for a different pressing.
   - Unused alternate title screen (mode 04) selectable as the title screen, with its full stage select (rounds, bosses, cutscenes) and extended sound test.
   - Alternate "VHS" Sega logo (mode 01) as a boot option.
   - Developer debug display (flag at `060dbb9e`).
   - Stage select without the button code.
   - Japanese-release difficulty: 5 life points and unlimited continues.
   - Investigate mode 06 and the "ASS HEAD" / "ASS PALETTE" strings; expose them only if they turn out to be usable.
   - Leave the unused Mario sprite alone: there is no code path that shows it, and it is another company's character.
4. Quality of life, off by default where they change the experience: skip logos, save states if the toolkit provides them.

**Accept:** each extra toggles at run time or on next boot as documented, and with all extras off the per-frame hashes match milestone 3.

## Milestone 9 — Optional Direct3D 11 backend (only on owner's request)

Add a Windows-only presentation and VDP renderer backend on D3D11 behind the same renderer interface, selectable at launch. Reuse the shaders through the toolkit's shader pipeline where possible.

**Accept:** pixel-identical output to the D3D12 backend for all reference points.

## Milestone 10 — Release engineering

1. CI: Linux build, Windows cross-build, the full movie check suite on both (Windows under Wine).
2. Packaging: Windows zip with a static or bundled SDL 3; Linux AppImage or tarball, Steam Deck checked.
3. `README.md` (what it is, how to supply a disc, options), licence and third-party notices, no game data anywhere in the artefacts (script a check that scans the package for disc file hashes).

**Accept:** a clean machine with only the release archive and a disc image reaches gameplay.

---

## Pre-release (owner directions, 2026-12-02)

Polish only from here; no further substantial runtime work. The owner declared this list final on 2026-12-26 and added: a content check for non-standard images, deleting the install, Quit, quick save and Continue, restarting from reached levels, and easy mode. **Done**; see `docs/STATUS.md`.

1. **Installer in the menu.**
   - Detect any provided disc image or version: 1S/2S/3S `.cue`/`.zip`, the `.mdf/.mds` image, and a Japanese release once available.
   - Create an install folder, chosen as local (per-user) or portable (next to the executable).
   - Game data always lives in that folder.
   - Start from the existing first-run picker and the overlay `Disc -> Run disc installer...` (`port/disc_verify.h`, `port/frontend_sdl.cpp`).
2. **Versioned GitHub release for every supported platform.**
   - Linux x86_64 tarball, Windows x86_64 zip (MinGW), and a universal macOS `.app`, all built on the Linux host (`tools/build_portable.sh`): CI has no block database, so its builds only interpret the game.
   - Use `tools/package_release.py`, `tools/package_check.py` (no game data in artifacts) and `.github/workflows/ci.yml`.
3. **Japanese vocals.**
   - If a Japanese disc is provided, extract its vocal audio into the install folder and add the related menu settings.
4. **Settings menu rework.**
   - Redo the non-standard settings menu and put every setting in it.
   - Make all settings except difficulty reachable from any in-game pause; the paused state is `kPausedWord`, see `games/astal/src/astal_game.cpp`.

## Things only the owner can do

Log requests in `docs/HUMAN_CHECKS.md` rather than waiting on them.

- Give the agent network access to clone the toolkits and install build dependencies (CMake, Ninja, Clang or GCC, MinGW-w64, SDL 3, Wine, Mednafen or Ymir for reference captures).
- Play-test: look and sound checks per milestone, a full playthrough, each widescreen stage.
- Test real controllers and a real Windows machine.
- Decide on milestone 9 (Direct3D 11) and on any pixel difference the agent cannot remove.

## Kick-off prompt for the agent

> Read AGENTS.md and PLAN.md in this directory. Start at milestone 0 and work through the milestones in order. After each milestone, update docs/STATUS.md and docs/NOTES.md, commit, and continue to the next without waiting for me unless a milestone's fallback says to stop. Put anything that needs my eyes or hands in docs/HUMAN_CHECKS.md.
