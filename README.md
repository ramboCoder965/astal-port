# Astal — Native PC Port (Linux, Windows & macOS)

A native Windows, Linux, and macOS port of **Astal** (Sega Saturn, USA `1S` / `2S` / `3S` pressings) built by **static recompilation**: the game's SH-2 machine code is translated ahead of time to C++ and compiled against a hardware-level runtime powered by [satrecomp](https://github.com/tmcleroy/satrecomp) and SDL 3.

**No copyrighted game data, disc images, Saturn BIOS, or generated game code is included in this repository or in release archives.** You must supply your own legally obtained **Astal (USA) (3S)** disc image.

---

## Supported Disc Images

All three USA pressings of **Astal (USA)** (`1S`, `2S`, and `3S`) are supported in 2-track BIN/CUE format (`.cue` + `.bin` files, or a `.zip` archive containing them). Track 1 (all game code and data) is byte-identical across `1S`, `2S`, and `3S`; both tracks are verified by SHA-256:

| Pressing | Track | Expected SHA-256 |
|---|---|---|
| `1S` / `2S` / `3S` | Track 1 (Data, 615,464,304 B) | `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0` |
| `1S` | Track 2 (Audio, 21,344,400 B) | `acc51add11ebb6c00c5e301b328171de12a3b22419dc6e03320cc4c72cee5130` |
| `2S` | Track 2 (Audio, 21,344,400 B) | `78ce7735aa40496b25f107b0fd8ff4bb894c109f06625e7cdad0a949ee0666bf` |
| `3S` | Track 2 (Audio, 21,344,400 B) | `f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81` |

### Supplying Your Disc Image

1. **First-run setup (recommended):** Launch `astal` (Linux) or `astal.exe` (Windows) with no arguments. A native OS file dialog prompts you to select your `Astal (USA)` `.cue` file or `.zip` archive (`1S`, `2S`, or `3S`). Both tracks are verified against the SHA-256 hashes above; if a `.zip` archive is selected, its `.cue`/`.bin` tracks are extracted automatically to `<user_data>/disc/Astal-USA-<pressing>/`. The verified `.cue` path is saved in your per-user `settings.ini` so future launches boot straight into the game.
2. **Command-line flag:**
   - Linux: `./astal --disc "/path/to/Astal (USA) (3S).cue"` (or `.zip`)
   - Windows: `astal.exe --disc "C:\path\to\Astal (USA) (3S).cue"` (or `.zip`)
3. **Standalone verification:**
   - `./astal --verify-disc "/path/to/Astal (USA) (1S).zip"` (exits `0` on verified `1S`/`2S`/`3S`, non-zero with a clear reason otherwise).

Settings, save states, and extracted disc tracks are stored in your per-user folder:
- **Linux / Steam Deck:** `~/.local/share/astal/settings.ini` (or `$XDG_DATA_HOME/astal/settings.ini`)
- **Windows:** `%APPDATA%\Astal\settings.ini`
- **macOS:** `~/Library/Application Support/Astal/settings.ini`

You can also run the disc installer at any time from the in-game overlay menu (**`Disc -> Run disc installer...`**) on Linux, Windows, and macOS to verify, extract, or switch between `1S`, `2S`, and `3S` disc images.

---

## Running on Linux, Steam Deck, Windows, and macOS

### Linux (`astal-linux-x86_64.tar.gz`)

Extract the tarball and run the included `./astal` launcher script (which loads the bundled `lib/libSDL3.so.0`):

```sh
tar -xzf astal-linux-x86_64.tar.gz
cd astal-linux-x86_64
./astal
```

- Uses **Vulkan** by default (`--video gpu`); pass `--video software` for the software renderer.
- **Steam Deck (SteamOS):** Add the extracted `astal` script as a Non-Steam Game in Desktop Mode (or launch from Game Mode). Native SDL 3 gamepad support works directly with Steam Deck controls, Vulkan is used automatically, and `Display -> Widescreen = 16:10` (`358x224`) or `4:3` integer scaling both work cleanly on the Deck's `1280x800` screen. Release binaries built in CI target `ubuntu-22.04` (glibc 2.35) for broad Linux and SteamOS compatibility.

### Windows (`astal-windows-x86_64.zip`)

Extract the zip archive and run `astal.exe`:

- SDL 3.4.20 and zlib are statically linked into `astal.exe`; the required MinGW-w64 runtime DLLs (`libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`) are bundled alongside `astal.exe`.
- Uses **Direct3D 12** by default (`--video gpu`); pass `--video d3d11` for the optional **Direct3D 11** backend, or `--video software` for the software renderer.

### macOS (`astal-macos-arm64.zip` / `Astal.app`)

Extract `astal-macos-arm64.zip` (macOS 13.0+, Apple Silicon or Intel) and open **`Astal.app`** (or run `Astal.app/Contents/MacOS/astal` from Terminal):

- Uses **Metal** by default (`--video gpu`) via SDL 3; pass `--video software` for the software renderer.
- `libSDL3.0.dylib` is bundled inside `Astal.app/Contents/Frameworks/`.
- Because CI builds are ad-hoc signed, if macOS Gatekeeper warns on first launch, right-click `Astal.app` -> **Open** (or run `xattr -cr Astal.app`).
- To build locally on a Mac: `./tools/setup_evaluation.sh && ./tools/build_macos.sh && ./tools/package_macos.sh`.

---

## Controls

Open the in-game overlay menu at any time with **`Esc`**, **`F1`**, or **`Select + Start`** / **`L3`** on a gamepad.

- **Default Gamepad Mapping (Action-Based, Type 0):**
  - **Jump / High-Speed Flight (`C`):** South (`Cross` / `A`)
  - **Attack / Grab (`B`):** West (`Square` / `X`)
  - **Bird Command / Land-Takeoff (`A`):** East (`Circle` / `B`)
  - **Direct Bird Commands (`X` / `Y` / `Z`):** North (`Triangle` / `Y`), `L1`/`LB`, `R1`/`RB`
  - **Cycle Bird Command (`L` / `R`):** `L2`/`LT`, `R2`/`RT`
  - **Pause / Confirm (`Start`):** `Options` / `Menu`
  - **Movement:** D-Pad or Left Stick (radial deadzone + 8-way gate)
- **Controller Support:** DualShock 4, DualSense, and Xbox controllers are recognized automatically with matching button glyphs in menus. Hotplugging is supported mid-game, and `Controls -> Pause on disconnect` is available. Custom community mappings can be supplied by placing `gamecontrollerdb.txt` next to the executable or `settings.ini`.
- **Keyboard & 2-Player Bird Mode:** Player 1 (`Arrows`, `Z/X/C`, `A/S/D`, `Q/E`, `Enter`) and Player 2 (`T/G/F/H`, `V/B/N`, `M/,/.`, `R/Y`, `Right Shift`) are always active alongside gamepads so 2P bird mode and the two-controller Secret Mode code remain enterable. See [docs/CONTROLS.md](docs/CONTROLS.md) for full details.

---

## Options & Enhancements

Every enhancement defaults to **Off** so the out-of-the-box experience matches original Saturn hardware (320×224 native pixels, point-sampled integer scaling, 4:3, ~59.94 Hz logic, no altered art).

### Display
- **Scaling:** `Integer` (default, crisp point-sampled integer scale), `Fit (sharp-bilinear)`, `Fit (nearest)`, `Smooth`
- **Aspect / Shape:** `4:3` NTSC (default), `Square pixels`, `Fill` (stretch, off by default)
- **Widescreen:** `4:3` (default), `16:9` (`398x224`), `16:10` (`358x224`) — widens all 10 scrolling action stages with HUD edge-anchoring and cleanly pillarboxes boss arenas, menus, logos, and cutscenes
- **Frame rate (Interpolation):** `Off` (default, original ~60 Hz, lowest latency), `60`, `90` (VRR recommended), `120`, `Match display` — game logic always stays fixed at ~59.94 Hz; interpolation adds 1 tick (16.7 ms) of latency
- **VSync:** `On` / `Off`
- **High-res sprites & zoom (enhancement):** `Off` (default) / `On` — draws scaled/rotated VDP1 sprites and zoomed VDP2 planes at output resolution using original point-sampled texels
- **Display mode:** `Windowed`, `Borderless fullscreen`, `Exclusive fullscreen` (with display-enumerated `Fullscreen resolution`; toggle with `F11` / `Alt+Enter`)

### Audio
- **Master volume**, **CD audio volume**, **Sound chip volume** (`0%`–`100%`; `100%` default is bit-exact pass-through)

### Extras (all Off by default)
- **Alternate title screen:** Boots into the unused alternate title screen (`TIT.BIN`, mode `04`) with full stage/boss/cutscene select and extended sound test
- **Alternate VHS Sega logo:** Plays the unused alternate Sega logo (`LOG.BIN`, mode `01`) on boot
- **Developer debug display:** Toggles the resident debug overlay live
- **Unlock Secret Mode and Stage Select:** Enables Secret Mode and Stage Select on the normal title screen without entering the two-controller button codes
- **Japanese difficulty:** Enables the Japanese release's 5 life points and unlimited continues
- **Skip opening logos:** Skips `APT.BIN` and soft-reset logos straight to the title screen
- **Save states:** Save and load state slots from the overlay menu

### Useful Command-Line Options
- `--disc <path>` — Launch with the specified `.cue` disc image
- `--verify-disc <path>` — Verify a `.cue` disc image against Astal (USA) (3S) SHA-256 hashes and exit
- `--video gpu|d3d11|software` — Choose SDL GPU (Vulkan/D3D12), Windows Direct3D 11 (`d3d11`), or software renderer
- `--widescreen` / `--aspect 16:9|16:10|4:3` — Launch in widescreen
- `--features key=val,...` — Override feature settings (e.g. `--features frame_rate=120,vsync=On`)
- `--headless --mute --frames N --movie <path>` — Deterministic headless replay for testing

---

## Building from Source

Prerequisites: Linux x86_64 host, C++20 compiler (GCC/Clang), CMake, Ninja, Python 3 (with Pillow for tests), and MinGW-w64 + Wine for Windows cross-builds and checks.

```sh
# 1. Fetch pinned toolkit/library revisions and apply patches
./tools/setup_evaluation.sh

# 2. Build Linux native port (requires work/astal/blocks.txt generated from your disc)
CMAKE_PREFIX_PATH="$(pwd)/work/deps/SDL" make

# 3. Cross-build Windows port
./tools/build_windows.sh

# 4. Run tests and build release archives
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/check_runtime.py
python3 tools/package_release.py --verify-disc-dir work/disc/3S
```

---

## License & Third-Party Notices

This project is licensed under the **GNU General Public License v3.0 only (GPL-3.0-only)** — see [LICENSE](LICENSE).

Full third-party attributions and component license notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), with component license texts in `licenses/`. Astal and all associated trademarks and assets belong to their respective rights holders.
