# Astal PC Port

A native port of **Astal** (Sega Saturn) for Windows, Linux and macOS, made by static recompilation with [satrecomp](https://github.com/tmcleroy/satrecomp) and SDL 3.

Astal was one of my favorite games growing up, and I've always found Saturn emulators annoying to use, so I made this. I also wanted to see how AI ports are made.

**You need your own disc image of Astal (USA).** This repo has no game data, BIOS or generated game code. The release builds have no files from the disc, but they do contain the game's program code, recompiled for your computer.

## Playing

Start the game, pick where to save its data, and choose your disc image. Any USA pressing works, in most common formats including CHD and zip.

- **Windows:** run `astal.exe`.
- **Linux / Steam Deck:** run `./astal`. Needs glibc 2.35 or newer.
- **macOS 13+:** open `Astal.app`. It isn't signed, so the first time you'll need to allow it in System Settings > Privacy & Security > **Open Anyway**.

Controllers work automatically. `Esc` or `Select + Start` opens the menu, and the full controls are in [docs/CONTROLS.md](docs/CONTROLS.md).

## Extras

It plays like the Saturn original by default. You can also turn on:

- Widescreen and higher frame rates
- High-res sprites and zoom
- Easy mode or the Japanese difficulty
- Japanese voices and songs (needs the Japanese disc)
- Unused content from the disc, like the alternate title screen

There are save states too.

## Building

You need x86_64 Linux with a C++20 compiler, CMake, Ninja and Python 3, plus `work/astal/blocks.txt` generated from your disc.

```sh
./tools/setup_evaluation.sh
CMAKE_PREFIX_PATH="$(pwd)/work/deps/SDL" make
```

For Windows, run `./tools/build_windows.sh` (needs MinGW-w64). For macOS, see `./tools/build_portable.sh`.

## License

[GPL-3.0-only](LICENSE), with third-party credits in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Astal belongs to its respective rights holders.
