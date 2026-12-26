# Owner / environment checks

## Resolved

Environment setup and the milestone 1–3 visual checks are resolved. On 2026-12-02 the owner approved Milestone 3 exceptions A–E (below) as is.

## Milestone 3 — approved exceptions and remaining hands-on checks

Owner approved all five exceptions as is (2026-12-02); no runtime change is planned for them. The hands-on checks remain useful before release. Evidence summaries: `work/astal/reports/{video,video2,audio,coverage}-report.md` (ignored); details in `docs/NOTES.md` under "Milestone 3 completion pass".

**Approved exceptions:**
- **A. R31 *The River of Dreams*, screen row 192 only, max channel delta 5.**
  - The game's rotation table covers 192 lines but its window shows 193, so row 192 reads video memory the game never writes.
  - On a real console that word holds leftovers from the Sega BIOS boot animation (`0x0D0A0D13`). The port's built-in boot leaves it 0.
  - Matching it would mean shipping BIOS-derived data, which AGENTS rule 1 forbids.
- **B. Title fade-in (title mode 08, Sega-logo R91 return), max delta 4 per channel, about 0.5 s.**
  - The console drops one game frame during the fade, so for about 33 frames the picture trails the fade by one frame. The port drops none.
  - The fade values themselves are exact.
- **C. R43 boss (*Geist*) left idle beyond about 27 s.**
  - The console drops more game frames under load than the port, which uses nominal per-instruction CPU timing. Objects then drift by 1 to 4 animation frames.
  - Everything before about 27 s is exact.
- **D. APT opening artwork light motes, 98.18 to 99.29% exact.**
  - The background artwork is bit-exact; only the small floating sprites are in a different state from the first frame.
  - Cause not established: likely boot-path (real BIOS vs built-in) or CD timing. A simple CPU slowdown does not reproduce it.
- **E. Stage music starts 0.19 to 0.39 s early after long disc seeks (R14, R24, R31, R33, R64).**
  - The port's CD drive has no seek delay. Sound effects and picture are unaffected; the volume level is uniformly +1.48 dB vs Mednafen.
  - The alternative is to add a modelled seek delay. That lengthens every load and needs every recorded movie, frame number and hash (milestones 2 to 10) re-baselined.

B and C share a root cause: a bus-accurate CPU timing model would remove them. It would require regenerating all translated code and re-checking every scene.

**Hands-on checks** (no emulator needed for the first item; the rest need the game running):
1. Look at the fixed shadow rendering in saved PNGs from `python3 tools/check_ref_parity.py --suite extended --case r23 --case r41 --keep-all-frames`. Confirm shadows under translucent water and fog look natural.
2. Full playthrough on a desktop with `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"`: power-on through all 16 stages, the interludes, ending and credits. The automated chain forces stage clears (`chain-to-credits.txt`) and never plays a stage.
3. Sound by ear:
   - loudness and crackle in loud boss fights (R33, R64);
   - whether the early music start after long loads (E) is noticeable;
   - the music vs effects balance;
   - the volume sliders: "CD audio volume" probably has no effect in stages, because stage music is streamed through the sound chip;
   - noise-type effects.
4. Cutscene sync: lip and music sync in the BPT and CPT movies, and the R96 ending and R97 credits. Only the first 12 s of BPT is checked automatically.
5. Real-Windows run of the same with `--video d3d11` and the default renderer. The shadow fix changed the HLSL shader too; it is checked only by Wine smoke tests and the Linux GPU parity suite.

## Milestone 4 — Frame Pacing, 60 / 90 / 120 fps Interpolation & VSync / VRR

- **Commands to run**:
  - Default (original ~60 Hz, lowest latency, interpolation off): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"`
  - 90 fps (recommended on a VRR / FreeSync / G-Sync monitor; adds 1 tick = 16.7 ms interpolation latency): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue" --features frame_rate=90`
  - 120 fps (or Match display): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue" --features frame_rate=120` (or `frame_rate="Match display"`), optionally with `,vsync=On` (or toggle **Frame rate** and **VSync** live in the Display menu).
  - Test both `--video gpu` and `--video software` (and Windows `build/astal-windows/astal.exe` on real Windows hardware).
- **What to look for**:
  1. **Smooth motion above 60 Hz**: Run, jump, and scroll in Stage 1 (`R11.BIN`), `R22.BIN` (*Volcanic Valley*), and `R31.BIN` (*The River of Dreams*). Confirm Astal, enemies, background scroll layers, and `RBG0` perspective floors move smoothly at 90/120/Match-display without judder.
  2. **No ghost sprites or smear**: Confirm sprites snap cleanly (no ghosting, stretching, or mid-screen streaks) when enemies/effects spawn or die, when Astal changes animation frames or turns around, on camera cuts, and across stage/mode transitions.
  3. **Original gameplay speed & cutscene cadence**: Confirm gameplay speed feels identical across `Off`, `60`, `90`, `120`, and `Match display`, and that Cinepak anime cutscenes (`BPT.BIN` intro, `CPT.BIN` cutscenes) play at their original 15 fps cadence without interpolation artifacts.
  4. **VSync / VRR behavior**: Confirm toggling `VSync` On/Off takes effect cleanly without crashes, tearing behaves as expected with VSync Off, and VRR displays pace 90 fps smoothly.

## Milestone 5 — Resolution up to 4K, Unaltered Pixels & Fullscreen Modes

- **Commands to run**:
  - Default (native resolution, integer scaling with point sampling, centred, 4:3 NTSC): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"`
  - Square pixels integer scaling: `--features display_scaling=Integer,display_shape="Square pixels"`
  - Fit-height sharp-bilinear: `--features display_scaling="Fit (sharp-bilinear)"`
  - Optional high-res sprites & zoom enhancement (off by default): `--features high_res_sprites=On`
  - Borderless / Exclusive fullscreen: `--features display_mode="Borderless fullscreen"` or `--features display_mode="Exclusive fullscreen",fullscreen_res=3840x2160` (or toggle live in the Display menu / `F11` / `Alt+Enter`).
- **What to look for**:
  1. **Unaltered pixels at 1080p / 1440p / 2160p**: Confirm default `Integer` scaling produces crisp point-sampled pixels with black bars (`4x = 896` lines at 1080p, `6x = 1344` lines at 1440p, `9x = 2016` lines at 2160p) and no blur or shimmer.
  2. **Fit (sharp-bilinear) vs Smooth**: Confirm `Fit (sharp-bilinear)` fills display height with crisp pixel interiors and even pixel widths (no shimmering pixels while scrolling), and `Fill` (stretch) stays off by default.
  3. **High-res sprites & zoom enhancement**: Toggle `High-res sprites & zoom (enhancement)` On in a stage with scaled/rotated sprites (`R11`, `R22`, `R31`) and confirm cleaner edges using original point-sampled texels without altering pixel art.
  4. **Display modes**: Confirm `Windowed`, `Borderless fullscreen`, and `Exclusive fullscreen` (with the display's enumerated resolutions in `Fullscreen resolution`) switch cleanly on both Linux and real Windows hardware.

## Milestone 6 — Widescreen (16:9 / 16:10, HUD Anchoring & Per-Stage Pillarbox)

- **Commands to run**:
  - 16:9 (`398x224` native pixels): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue" --video gpu --widescreen` (or `--features widescreen=16:9`)
  - 16:10 (`358x224` native pixels): `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue" --video gpu --aspect 16:10` (or `--features widescreen=16:10`)
  - Default remains `4:3` (`320x224`); toggle **Widescreen** (`4:3` / `16:9` / `16:10`) live in the Display menu.
  - Saved headless captures are available under `work/astal/m6-accept/` (`r11-16x9`, `r11-16x10`, `r12..r64`, `boot-apt`, `mode03-bpt`).
- **What to look for**:
  1. **All 10 scrolling action stages (`R11`, `R12`, `R13`, `R21`, `R22`, `R23`, `R31`, `R41`, `R42`, `R51`)**: Confirm wider view at original pixel scale with no blank or wrapped tile columns at level start, mid-stage scrolling, or level end, and that line-scroll water/heat effects (`R31`, `R22`), fades, and shadows cover the full width.
  2. **HUD anchoring**: Confirm the bottom HUD (lives, P1/P2 apples & trays, center crystal gauge, 1P/2P label, bird oval) stays at its original 1:1 pixel size with left/right groups anchored flush to the left and right edges.
  3. **4:3-only scenes stay cleanly pillarboxed**: Confirm logos (`LOG.BIN`), opening artwork (`APT.BIN`), Cinepak cutscenes (`BPT.BIN`, `CPT.BIN`), title/menus (`R94`, `TIT.BIN`), clear demos (`R19..R49`), and all 6 single-screen boss arenas (`R14`, `R24`, `R33`, `R43`, `R53`, `R64`) display with clean black side bars and no unmapped VRAM artifacts.
  4. **Gameplay & controls**: Play through stages in 16:9 and 16:10 on Linux and real Windows hardware to confirm enemy spawning, sprite visibility at screen edges, and camera clamping feel natural.

## Milestone 7 — Controllers & Input (DS4 / DualSense / Xbox, Hotplug & Rebinding)

- **Commands to run**:
  - Linux: `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"`
  - Windows: `build/astal-windows/astal.exe --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"`
  - Optional: place a current `gamecontrollerdb.txt` next to the binary or `settings.ini` to test community mapping loading.
- **What to look for (test DualShock 4, DualSense, and Xbox pads over USB and Bluetooth on both Linux and Windows)**:
  1. **Default action mapping**: Confirm Jump = South (`Cross`/`A`), Attack/Grab = West (`Square`/`X`), Bird command = East (`Circle`/`B`), `X/Y/Z` = North + Bumpers, `L/R` = Triggers, `Start` = Options/Menu, and both D-pad and left stick (with radial deadzone and 8-way gate) move Astal cleanly without accidental diagonals.
  2. **Matching menu glyphs**: Open the in-game menu (`Esc` / `Select+Start` / `L3`) with each pad connected and confirm hints and `Controls -> P1 Gamepad` show PlayStation glyphs (`Cross`, `Circle`, `Square`, `Triangle`, `L1/R1/L2/R2`, `Options`, `Share`/`Create`) for DS4/DualSense and Xbox glyphs (`A/B/X/Y`, `LB/RB/LT/RT`, `Menu`, `View`) for Xbox.
  3. **Hotplug & Pause on disconnect**: Enable `Controls -> Pause on disconnect = On`. Disconnect and reconnect P1 (and P2 in 2P bird mode) mid-game; confirm disconnecting pauses with a notice, P2 stays in slot 2 when P1 disconnects, and reconnecting resumes control seamlessly.
  4. **Rebinding & per-device-type persistence**: Rebind a button on DualSense and a different button on Xbox via `Controls -> P1 Gamepad`; restart and swap pads to confirm each device type keeps its own saved layout in `settings.ini`. Confirm P2 keyboard (`T/G/F/H`, `V/B/N`, `R/Y`, `Right Shift`) can still enter the two-controller Secret Mode code in Options and control the 2P bird. Confirm no rumble occurs.

## Milestone 8 — First-Run Flow, Overlay Menu, Audio Volumes & Restored Content

- **Commands to run**:
  - First-run flow (no `--disc` argument): `./build/astal-dev/astal` (Linux) or `build/astal-windows/astal.exe` (Windows).
  - Verify disc directly via CLI: `./build/astal-dev/astal --verify-disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"` (and try a `1S`/`2S` `.cue` to confirm rejection).
- **What to look for**:
  1. **First-run disc picker**: Launching without `--disc` prompts to select `Astal (USA) (3S).cue` via the native OS file dialog. Selecting a `1S`/`2S` or non-3S file displays a clear rejection message and lets you choose another file; selecting `Astal (USA) (3S).cue` verifies both track SHA-256 hashes, saves the path in `<user_data>/settings.ini`, and boots directly on subsequent launches without prompting again.
  2. **Overlay menu & settings persistence**: Open the overlay menu (`Esc` / `F1` / `Select`) and confirm all sections (`Display`, `Audio`, `Controls`, `Extras`, plus Save/Load State slots) are navigable and persist across restarts in `~/.local/share/astal/settings.ini` (Linux) / `%APPDATA%\Astal\settings.ini` (Windows).
  3. **Audio volumes**: Adjust `Audio -> Master volume`, `CD audio volume`, and `Sound chip volume` live and confirm audible attenuation (and full volume at `100%`).
  4. **Restored content & QoL (`Extras`, all OFF by default)**:
     - `Alternate title screen`: boots into unused `TIT.BIN` (`mode 04`) with full stage select (rounds, bosses, cutscenes) and extended sound test.
     - `Alternate VHS Sega logo`: plays unused `LOG.BIN` (`mode 01`) on startup.
     - `Developer debug display`: toggles resident debug text & VBlank/HCNT bar live.
     - `Unlock Secret Mode and Stage Select`: unlocks Secret Mode & Stage Select on the normal title screen without entering the two-controller codes.
     - `Japanese difficulty` (now under Difficulty): 5 points of health and unlimited continues.
     - `Skip opening logos`: skips `APT.BIN` and soft-reset `R91.BIN` straight to the title screen.
     - **Save states**: save and load a state in gameplay via the overlay menu (`Save state` / `Load state`) and confirm clean restoration.

## Milestone 10 — Release Engineering, Clean-Machine & Steam Deck Checks

- **Release archives built locally** (untracked under `work/release/`):
  - Linux: `work/release/astal-linux-x86_64.tar.gz` (`./astal` wrapper script + stripped `bin/astal` + bundled `lib/libSDL3.so.0` + docs & `licenses/`).
  - Windows: `work/release/astal-windows-x86_64.zip` (stripped `astal.exe` with static SDL3 & zlib + `libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll` + docs & `licenses/`).
  - The Linux archive is built for glibc 2.35 (`tools/build_portable.sh linux`), so it runs on Ubuntu 22.04, SteamOS 3.5 and later.
- **What to check**:
  1. **Clean Windows machine**: Copy only `astal-windows-x86_64.zip` and `Astal (USA) (3S).cue` + `.bin` files to a clean Windows 10/11 PC (without MinGW/dev tools). Extract, run `astal.exe`, select the 3S `.cue` via the first-run dialog, and confirm it boots into gameplay with Direct3D 12 and sound.
  2. **Steam Deck (SteamOS)**: Extract the release's `astal-linux-x86_64.tar.gz` on Steam Deck, add `./astal` as a Non-Steam Game, supply the 3S disc image, and confirm Vulkan rendering, native Deck controls, and `16:10` (`358x224`) / `4:3` scaling in Game Mode.
  3. **Verify `VISUAL TEST` is removed**: Confirm the temporary `VISUAL TEST` menu item is no longer shown on the title screen (`ASTAL_ENABLE_VISUAL_TEST 0`).

## Milestone 9 — Optional Direct3D 11 Backend (Windows)

- **Commands to run (on a real Windows 10/11 machine)**:
  - Default Direct3D 12 (SDL GPU): `astal.exe --disc "Astal (USA) (3S).cue" --video gpu`
  - Direct3D 11 backend: `astal.exe --disc "Astal (USA) (3S).cue" --video d3d11`
  - Optional: compare `--video d3d11` against `--video gpu` in native `4:3`, `16:9` widescreen (`--widescreen`), `Integer` / `Fit (sharp-bilinear)` scaling, `High-res sprites & zoom`, VSync On/Off, fullscreen toggle (`F11`), and overlay/HUD display.
- **What to look for**:
  1. Confirm `--video d3d11` renders pixel-identically to `--video gpu` (D3D12) with smooth presentation, clean resizing/fullscreen switching, and working VSync toggle.
  2. Confirm no artifacts on HUD overlays, in-game pause menu, widescreen action stages, or pillarboxed boss arenas/cutscenes.

## Release candidate (Ubuntu, Windows, macOS)

Take the archive for each system from the GitHub release. Everything here was run headless; what needs a person is how it looks, sounds and feels, and the real file dialogs.

1. **First start.** Choose where the data goes (try Portable once), then your disc image in the system's file dialog. The game starts.
   - macOS: allow the app first (System Settings > Privacy & Security > Open Anyway). **The macOS build has not been played by anyone yet.** Look at picture, sound and controllers.
2. **Pause.** Start (or Enter) pauses and opens the menu; Resume, Start and Esc go on with the game. Quick save, then Return to title, then Continue: you are back at the same moment, paused.
3. **Settings.** Every page is easy to read at your window size and in full screen. Difficulty shows on the title screen only.
4. **Level Select** after reaching the second level; **Quit** closes the game.
5. **Easy mode:** two hits cost one point of health. Falls and other instant losses are as before.
6. **Japanese voices:** install the Japanese disc (Settings > Game data), choose Voices: Japanese, Reset game. Listen to the opening, the story scenes, a boss (R43), a stage clear and the ending.
7. **Delete installed data**, then install again. Settings, saves and progress are still there.
8. With **Japanese difficulty** the health display shows 3 of the 5 points until fewer are left. Is that good enough?
