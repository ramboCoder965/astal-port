# Owner / environment checks

## Environment setup — 2026-11-21

- Resolved on continuation: Git metadata writes and all three GitHub toolkit clones now work.
- Resolved: MinGW-w64 and Wine were downloaded and extracted under ignored `work/deps/`; no system installation occurred. Windows cross-build and a headless, muted 900-frame Wine smoke run passed. Wine needs permission for its runtime socket outside the restricted workspace.

## Milestone 1 — Sega logo confirmation

All captured output is from **Astal (USA) (3S)**. Open the saved PNGs directly when convenient; no running emulator or audio is needed.

- **Owner observation (2026-11-22)**: `boot-check-yrqt5gvr` frames `540..900` show Astal's **opening artwork** rather than a Sega logo. Confirmed cause from `boot.txt` RAM trace (`work/astal/review-boot-trace/trace.bin`): satrecomp's default HLE BIOS skips the Saturn BIOS Sega-logo animation, and `A0SYS.BIN` transitions from `mode 00` to `mode 02` (`APT.BIN` opening artwork) by frame `240`.
- Astal's own in-game Sega logo screens live in `mode 09` (`R91.BIN`, e.g. `work/astal/coverage-attract-cycle-kjekciwu/native-1/frame-001800.png`) and `mode 01` (`LOG.BIN`, e.g. `work/astal/coverage-mode01-logo-067r5fxr/native-1/frame-000900.png` and `frame-001200.png`).
- Milestone 1 bring-up/boot acceptance is satisfied (opening artwork confirmed visually; Linux & Wine 900-frame parity verified); optional confirmation of `mode 09` / `mode 01` in-game Sega logos remains welcome.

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

## Milestone 2 — Alternate-title scene-entry samples

The test-only mode-04 route exposes the game's existing selector. All 25 choices have recorded loaded-file fingerprints, but the agent cannot identify their rendered scenes or certify successful scene completion.

- Selector images are `work/astal/stage-selector-menu/frame-001200.png` and `frame-001400.png`; confirm the menu/scene list is recognizable and describe display errors.
- Scene samples are under `work/astal/scenes-xetzlzbc/rXX/`, where XX is the selector label. Inspect `frame-001800.png`, `frame-002400.png` and `frame-003600.png`, particularly R11, R19, R64 and R97. Confirm whether each looks consistent with the selected scene and whether it is running or stalled.
- Five recorded choices return to mode 08 by frame 3600. Their return timing is an observation, not an approved behavior or a claim that a stage was completed.
- These are coverage probes that intentionally change the mode word before frame 637. Normal boot remains a separate baseline. All captures are saved lossless PNGs; no emulator or audio needs to run for inspection.

## Milestone 2 — Intro/system overlays and attract cycle samples

New Linux-verified coverage runs exercise `LOG.BIN` (mode 01), `BPT.BIN` (mode 03), `CPT.BIN` (mode 05 state 0D), mode 07 auto demo, the natural attract cycle (`attract-cycle.txt`, no test writes), and extended R11 inputs (`gameplay-extended.txt`, no test writes). All captures are saved lossless PNGs; no emulator or audio needs to run.

- `work/astal/coverage-attract-cycle-kjekciwu/native-1/`: inspect `frame-001200.png` (normal title), `frame-001800.png` (mode 09 logo), `frame-003000.png` (`BPT.BIN` anime intro), and `frame-006600.png` (mode 07 auto demo).
- `work/astal/coverage-mode03-bpt-zzgvt9_f/native-1/` (`BPT.BIN`) and `work/astal/coverage-mode05-cpt-_qzwivh7/native-1/` (`CPT.BIN`): inspect the sampled frames to confirm whether Cinepak/overlay playback is visually recognizable and note any colour/layer/sync defects.
- `work/astal/coverage-gameplay-extended-z1ny1o4e/native-1/`: pre-VDP2-CC baseline (opaque white god rays). **Updated post-VDP2-CC captures** (`work/astal/coverage-gameplay-extended-qhampko9/native-1/frame-003000.png` and `frame-004800.png`): **visually accepted by owner (2026-11-22)** — diagonal god rays blend softly over the Stage 1 background; pixel-perfect reference fidelity remains unverified.

## Later checks

An interpreter boot build exists; gameplay and full sound correctness are not yet established. Screen, sound, controller and real-Windows checks will receive exact commands and expected behavior when their milestone builds exist.

## Milestone 3 — Reference emulator & visual checks

- **Reference emulators available locally**:
  - Ymir (`emulator/ymir-linux-x86_64-AVX2-v0.4.1/`, gitignored) provided by the owner, configured with US Saturn BIOS `/mnt/guru/sf3-private/recovery/bios/Sega Saturn BIOS (USA).bin` (verified readable).
  - Mednafen `1.32.1` unpacked locally under `work/deps/mednafen/` (with `libvorbisidec1` and `libtrio2`), verified running headlessly (`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`).
- **New Milestone 2 captures available for visual inspection** (lossless PNGs, no running game needed):
  - `work/astal/coverage-options-probe-z8jhe6u1/native-1/`: `frame-001500.png` (Options menu), `frame-001800.png` (Controls), `frame-002100.png` (Sound Test), `frame-003000.png` (Title Menu with Stage Select unlocked), `frame-003300.png` / `frame-003600.png` (Stage Select screen).
  - `work/astal/coverage-gameplay-2p-bird-f2lyhoas/native-1/`: `frame-002400.png` through `frame-004800.png` (P1 + P2 bird-mode gameplay).
  - `work/astal/coverage-r*-*/native-1/`: post-load boss and action-stage captures (`scenes-play/r12`..`r64`).
- **GPU-mode VDP2 colour calculation & VDP1 `MSB ON` shadow (`--video gpu`)**:
  - `SDL_VIDEODRIVER=dummy` has no SDL_GPU device, so GPU shader rendering could not be exercised headlessly.
  - **2026-11-22 update 2**: Added VDP2 `SFCCMD` (CRAM bit-15 special CC, fixing `R12` cave walls/light shafts) and Saturn-correct post-CC colour offset ordering (`R22` fire dragon) in both Software and GPU modes, plus GPU per-pixel BG sprite-window cutout and VDP1 13-bit signed edge-delta wrap (`R64`). Inspect `work/astal/coverage-r12-evjnq69e/native-1/frame-002400.png` (or launch `Dark Cave & Light Shafts [R12]`, `Fire Dragon & Lava [R22]`, or `Final Boss [R64]` via `VISUAL TEST`) to confirm cave lighting, fire dragon brightness, and boss rendering.
  - **2026-11-22 update 3**: Fixed VDP2 active-display register latching before VBLANK (`mode01-logo @900` GPU parity `MAD=0.0000`), VDP2 `(31 - r) : (1 + r)` hardware colour-calculation ratio table + integer-exact 8-bit GPU truncation, and Mednafen `slstart=8..231` active-line window + big-endian two-line `ss.cht` stage-jump automation (`tools/capture_mednafen.py --jump-mode/--jump-round/--jump-stage`). Frame-locked full-frame (`320x224`) Mednafen reference comparisons now achieve **`100.00%` bit-for-bit pixel-exact parity (`MAD=0.0000`)** on `R11.BIN` (`sec-024..026`), `R12.BIN` (`sec-023..026`), `R22.BIN` (`sec-022..026`), `R64.BIN` (`sec-022..026`), and `BPT.BIN` Cinepak (`sec-022..025`), **`99.61%` exact (`MAD=0.0034`, `100.00% <= 8`)** on `R31.BIN` (`sec-022..026`), and **`99.29%` exact (`MAD=0.6268`)** on `APT.BIN` (`sec-024`).
  - When testing on a desktop GPU (Linux Vulkan or Windows D3D12/Vulkan), run `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue" --video gpu` into Stage 1 (`R11.BIN`) and confirm Astal's ground shadow matches `--video software` (dark, crisp half-brightness shadow) alongside translucent water/mist/glow effects.
- **Temporary `VISUAL TEST` Title-Screen Menu**:
  - Launch `./build/astal-dev/astal --disc "versions/Astal (USA) (3S)/Astal (USA) (3S).cue"` (either `--video gpu` or `--video software`), press Start on `PRESS START BUTTON`, and select `VISUAL TEST` directly below `OPTIONS`.
  - Use Up/Down to pick a scene, Left/Right to switch between `Effects Showcase` (15 curated effect scenes) and `Stage Select (25)`, `X` to toggle testing-only player invulnerability (`[INVULN: ON/OFF]`, also available via `--test-invulnerable` CLI flag), A/C/Start to launch, and B to return to the title menu.
  - Before release, set `ASTAL_ENABLE_VISUAL_TEST 0` in `games/astal/src/visual_test.h` (or remove `visual_test.{h,cpp}`).

### Milestone 3 — owner decisions and checks (2026-12-02)

Milestone 3 automated work is complete. Acceptance needs your approval of the exceptions below, which are documented differences rather than fixed ones, plus the hands-on checks. Evidence summaries: `work/astal/m3-final/{video,video2,audio,coverage}-report.md`; details in `docs/NOTES.md` under "Milestone 3 completion pass".

**Approve or reject each exception (reply with the letters):**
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
  - The alternative is to add a modelled seek delay. That lengthens every load and needs every recorded movie, frame number and hash (milestones 2 to 10) re-baselined. Say if you prefer that.

B and C share a root cause: a bus-accurate CPU timing model would remove them. It would require regenerating all translated code and re-checking every scene. Say if you want it scheduled.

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
     - `Japanese difficulty`: grants 5 life points on the HUD and unlimited continues.
     - `Skip opening logos`: skips `APT.BIN` and soft-reset `R91.BIN` straight to the title screen.
     - **Save states**: save and load a state in gameplay via the overlay menu (`Save state` / `Load state`) and confirm clean restoration.

## Milestone 10 — Release Engineering, Clean-Machine & Steam Deck Checks

- **Release archives built locally** (untracked under `work/release/`):
  - Linux: `work/release/astal-linux-x86_64.tar.gz` (`./astal` wrapper script + stripped `bin/astal` + bundled `lib/libSDL3.so.0` + docs & `licenses/`).
  - Windows: `work/release/astal-windows-x86_64.zip` (stripped `astal.exe` with static SDL3 & zlib + `libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll` + docs & `licenses/`).
  - Note: Local Linux archive was built on this host (`GLIBC_2.43`); for Steam Deck / SteamOS and older Linux distros, use the GitHub Actions `.github/workflows/ci.yml` `ubuntu-22.04` (`GLIBC_2.35`) release build artifact.
- **What to check**:
  1. **Clean Windows machine**: Copy only `astal-windows-x86_64.zip` and `Astal (USA) (3S).cue` + `.bin` files to a clean Windows 10/11 PC (without MinGW/dev tools). Extract, run `astal.exe`, select the 3S `.cue` via the first-run dialog, and confirm it boots into gameplay with Direct3D 12 and sound.
  2. **Steam Deck (SteamOS)**: Extract the `ubuntu-22.04` CI `astal-linux-x86_64.tar.gz` archive on Steam Deck, add `./astal` as a Non-Steam Game, supply the 3S disc image, and confirm Vulkan rendering, native Deck controls, and `16:10` (`358x224`) / `4:3` scaling in Game Mode.
  3. **Verify `VISUAL TEST` is removed**: Confirm the temporary `VISUAL TEST` menu item is no longer shown on the title screen (`ASTAL_ENABLE_VISUAL_TEST 0`).

## Milestone 9 — Optional Direct3D 11 Backend (Windows)

- **Commands to run (on a real Windows 10/11 machine)**:
  - Default Direct3D 12 (SDL GPU): `astal.exe --disc "Astal (USA) (3S).cue" --video gpu`
  - Direct3D 11 backend: `astal.exe --disc "Astal (USA) (3S).cue" --video d3d11`
  - Optional: compare `--video d3d11` against `--video gpu` in native `4:3`, `16:9` widescreen (`--widescreen`), `Integer` / `Fit (sharp-bilinear)` scaling, `High-res sprites & zoom`, VSync On/Off, fullscreen toggle (`F11`), and overlay/HUD display.
- **What to look for**:
  1. Confirm `--video d3d11` renders pixel-identically to `--video gpu` (D3D12) with smooth presentation, clean resizing/fullscreen switching, and working VSync toggle.
  2. Confirm no artifacts on HUD overlays, in-game pause menu, widescreen action stages, or pillarboxed boss arenas/cutscenes.

## macOS Port & In-Game Settings Disc Installer Check

- **In-game Settings Disc Installer (Linux, Windows, macOS)**:
  1. Launch the port and open the overlay menu (`Esc` / `F1` / `Select + Start` / `L3`).
  2. Navigate to **`Disc -> Run disc installer...`** and select an `Astal (USA) (1S)`, `(2S)`, or `(3S)` `.cue` or `.zip` file.
  3. Confirm it verifies both tracks by SHA-256 (extracting `.zip` to `<user_data>/disc/Astal-USA-<pressing>/`), saves the verified path in `settings.ini`, and shows `"Installed Astal (USA) (<pressing>). Restart to use the new disc."`.
- **macOS (`Astal.app`, Metal via SDL 3)** — note: the dev host is Linux, so macOS builds are compiled/packaged by GitHub Actions (`macos-14` job in `.github/workflows/ci.yml`) or locally on a Mac via `./tools/build_macos.sh && ./tools/package_macos.sh`:
  1. Extract `astal-macos-arm64.zip` on a Mac (macOS 13.0+), open `Astal.app`, supply a `1S`/`2S`/`3S` `.cue` or `.zip` via the first-run picker, and confirm Metal rendering (`--video gpu`), audio, controller input, `~/Library/Application Support/Astal/settings.ini` persistence, and `Disc -> Run disc installer...`.
