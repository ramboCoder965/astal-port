# Astal — Native PC Port (Linux, Windows & macOS)

A native Windows, Linux, and macOS port of **Astal** (Sega Saturn) built by **static recompilation**: the game's SH-2 machine code is translated ahead of time to C++ and compiled against a hardware-level runtime powered by [satrecomp](https://github.com/tmcleroy/satrecomp) and SDL 3. I created this because Astal was one of my favorite games growing up, and I find it extremely nostalgic. Saturn emulation is always annoying (at least I find a lot of the emulators annoying to use in various ways) so I decided to create this, and also to see how AI ports are made. I may also at some point decompile the game, but that's not the point of this app currently.

**This repository holds no game data, disc images, Saturn BIOS or generated game code.** The release builds hold no files from the disc either, but they do contain the game's program code, translated to machine code for your computer: that is what makes them a native port. You need your own disc image of **Astal (USA)** to play.

---

## Supported Disc Images

All three USA pressings of **Astal (USA)** (`1S`, `2S`, and `3S`) are supported (REDUMP files preferably, however the app will hash files on any disc dump presented). CHD files are supported too, as are `.cue`, `.mds`, `.iso`, `.bin`, `.img` and a `.zip` of any of these.

A **Japanese** disc can't be played by itself, but its voices and songs can be added to the USA game.

### Installing

1. **Start the game.** The first time, it asks where to keep its data:
   - **This account:** `~/.local/share/astal` (Linux), `%APPDATA%\Astal` (Windows), `~/Library/Application Support/Astal` (macOS).
   - **Portable:** a folder `AstalData` next to the program, to take along with it.
2. **Choose your disc image.** It is checked and copied into that folder, with your settings and saves. The image you chose is not needed after that.
3. **Japanese voices (optional):** `Settings > Game data > Install a disc...`, choose the Japanese disc, then `Settings > Audio > Voices`.

`Settings > Game data > Delete installed data...` takes the disc and the voices out again, to make room or to install anew. Settings and saves stay.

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
- **Steam Deck (SteamOS):** Add the extracted `astal` script as a Non-Steam Game in Desktop Mode (or launch from Game Mode). Native SDL 3 gamepad support works directly with Steam Deck controls, Vulkan is used automatically, and `Display -> Widescreen = 16:10` (`358x224`) or `4:3` integer scaling both work cleanly on the Deck's `1280x800` screen. The release build needs glibc 2.35 or newer (Ubuntu 22.04, SteamOS 3.5 and later).

### Windows (`astal-windows-x86_64.zip`)

Extract the zip archive and run `astal.exe`:

- SDL 3.4.20 and zlib are statically linked into `astal.exe`; the required MinGW-w64 runtime DLLs (`libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`) are bundled alongside `astal.exe`.
- Uses **Direct3D 12** by default (`--video gpu`); pass `--video d3d11` for the optional **Direct3D 11** backend, or `--video software` for the software renderer.

### macOS (`astal-macos-universal.zip`)

Unzip it and open **`Astal.app`** (macOS 13 or newer, Apple Silicon and Intel).

- The app is not signed by a registered developer, so macOS refuses it the first time: allow it in System Settings > Privacy & Security > **Open Anyway**, or run `xattr -cr Astal.app`.
- If you want it portable, move the app out of Downloads first: macOS runs a freshly downloaded app from a read-only place.
- Uses **Metal**; `--video software` is the software renderer.

---

## Controls

**Pausing the game opens the menu**, with the quick save, all settings and save states. It also opens at any time with **`Esc`**, **`F1`**, or **`Select + Start`** / **`L3`** on a gamepad.

On the title screen:

- **Continue** goes back to your quick save (shown once there is one).
- **Level Select** starts from any level you have reached (shown once you have got past the first).
- **Quit** closes the game.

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

- **Voices:** `English` (default) or `Japanese`, once a Japanese disc is installed

### Difficulty (on the title screen only)
- **Easy mode:** two hits cost what one does in the original, for Astal and the bird
- **Japanese difficulty:** 5 points of health and unlimited continues, as in the Japanese release. The game's own health display has room for 3, and shows 3 until fewer are left.
- **Game difficulty** and **Starting lives**

### Gameplay
- **Pause menu** and **Title menu:** `Original` for the game's own alone
- **Run-ahead:** less input latency

### Extras (all Off by default)
- **Alternate title screen:** Boots into the unused alternate title screen (`TIT.BIN`, mode `04`) with full stage/boss/cutscene select and extended sound test
- **Alternate VHS Sega logo:** Plays the unused alternate Sega logo (`LOG.BIN`, mode `01`) on boot
- **Developer debug display:** Toggles the resident debug overlay live
- **Unlock Secret Mode and Stage Select:** Enables Secret Mode and Stage Select on the normal title screen without entering the two-controller button codes
- **Skip opening logos:** Skips `APT.BIN` and soft-reset logos straight to the title screen

## Building from Source

Prerequisites: Linux x86_64 host, C++20 compiler (GCC/Clang), CMake, Ninja, Python 3 (with Pillow for tests), and MinGW-w64 + Wine for Windows cross-builds and checks.

```sh
# 1. Fetch pinned toolkit/library revisions and apply patches
./tools/setup_evaluation.sh

# 2. Build Linux native port (requires work/astal/blocks.txt generated from your disc)
CMAKE_PREFIX_PATH="$(pwd)/work/deps/SDL" make

# 3. Cross-build Windows port
./tools/build_windows.sh

# 4. Build for other people's machines (Zig 0.16 in work/deps/zig; for macOS also SDL's .dmg, unpacked to work/deps/SDL-dmg)
./tools/build_portable.sh linux
./tools/build_portable.sh macos-arm64 && ./tools/build_portable.sh macos-x86_64

# 5. Run tests and build release archives
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/check_runtime.py
python3 tools/package_release.py --verify-disc-dir work/disc/3S \
    --linux-build build/portable-linux/astal --sdl-lib-dir build/portable-linux/SDL/lib \
    --macos-build build/portable-macos-arm64/astal --macos-build build/portable-macos-x86_64/astal
```

---

## License & Third-Party Notices

This project is licensed under the **GNU General Public License v3.0 only (GPL-3.0-only)** — see [LICENSE](LICENSE).

Full third-party attributions and component license notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), with component license texts in `licenses/`. Astal and all associated trademarks and assets belong to their respective rights holders.
