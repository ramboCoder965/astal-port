# Third-party notices

This port uses [satrecomp](https://github.com/tmcleroy/satrecomp), Copyright (C) 2026 Tommy McLeroy, under **GPL-3.0-only**. The project uses that licence (see `LICENSE`). Its evaluation checkout is pinned at `b258214c29e12186ba85e4a8984a0407ea9d9479` and remains untracked; `tools/patches/` contains our local patches for BIOS mask, CD selector/partition and retained-play-end handling, VDP2 colour calculation and GPU parity, frame pacing and interpolation, resolution scaling, widescreen, SDL 3 controller/input support, per-user backup/settings, strict 3S disc verification, audio volumes, and headless coverage/check tooling. All patches and synthetic tests were independently written from hardware/protocol documentation and observed register transactions; no emulator implementation was copied.

The selected toolkit's complete component notices are in `third_party/eval/satrecomp/THIRD_PARTY_NOTICES.md` and `recomp-common/THIRD_PARTY_NOTICES.md` there. It includes `recomp-common` (GPL-3.0), launcher material from `wiiparty-recomp` (GPL-3.0-or-later), `librashader`'s MIT C header, and public-domain/MIT sound decoders (`stb_vorbis`, `dr_flac`, `dr_mp3`, `dr_wav`).

## Bundled / Linked Runtime Components in Release Archives

Every release archive includes `LICENSE` (GPL-3.0-only), this `THIRD_PARTY_NOTICES.md`, and the component license texts under `licenses/`:

- **SDL 3.4.20** (zlib license, Copyright (C) 1997-2026 Sam Lantinga) — bundled as `lib/libSDL3.so.0` on Linux and as SDL's own `SDL3.framework` on macOS, statically linked on Windows. See `licenses/SDL3-zlib.txt`.
- **zlib 1.3.1** (zlib license, Copyright (C) 1995-2024 Jean-loup Gailly and Mark Adler) — linked via system `libz.so.1` on Linux, statically linked on Windows. See `licenses/zlib.txt`.
- **libchdr** (`47d7941`, BSD-3-Clause, Copyright Romain Tisserand, with its bundled public-domain LZMA SDK, BSD-3-Clause Zstandard, and public-domain/MIT `dr_flac` decoders) — compiled into the executable for `.chd` disc support. See `licenses/libchdr-BSD-3-Clause.txt`.
- **LLVM libc++, libc++abi, libunwind and compiler-rt** (Linux and macOS releases only, statically linked by Zig) — Apache-2.0 with LLVM Exceptions. See `licenses/LLVM-Apache-2.0-with-exceptions.txt`.
- **MinGW-w64 / GCC runtime libraries** (`libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`, Windows release only) — GPL-3.0 with GCC Runtime Library Exception 3.1 / MinGW-w64 winpthreads license. See `licenses/GCC-Runtime-Library-Exception-3.1.txt`.

No optional launcher binary, Dear ImGui, Inter font, flag-icons, slang-shaders, or `librashader` shared library are distributed in the game release archives. Corresponding GPL-3.0 source code for the port and its patches is available in this repository alongside the pinned upstream revisions in `tools/setup_evaluation.sh`.

## Evaluation & Development-Only Components (Not Distributed)

The fallback evaluation checkouts `saturnkit` (MIT, Musashi/SoftFloat and MAME BSD components) and `saturn-recomp` (MIT with its documented optional GPL VDP1 path) are not incorporated in the Astal executable.

Development dependencies also include locally extracted MinGW-w64 toolchains, Wine (LGPL components), and Mednafen (GPL-2.0) for development cross-builds and reference parity checks only. These stay under ignored `third_party/eval/`, `build/`, and `work/`.

The owner-supplied Astal disc images, their archives, and extracted game material remain excluded from version control and release archives under `versions/` and `work/`. Astal and its assets belong to their respective rights holders.

The locally supplied SHIRO article and saved web assets are reference material only and excluded from version control. No artwork from them is included in project source.

## Optional private SCSP components — not integrated

The owner's private `ramboCoder965/saturn-scsp` repository contains independently developed attack-envelope, slot-voice and bounded DELAY components. Its own software/documentation and the component notices are MIT-licensed according to its LICENSE and provenance records; the owner's explicit privacy instruction still forbids this agent from publishing the private repository or its reference material. Reference vectors have uncleared redistribution rights and are not covered by the software licence.

PR #1 is merged at `a85d5a4f938c0fbc309d886e5d428b313f28064e`, matching the reviewed local checkout. Astal has not imported, linked, vendored or installed this library; the revision is a candidate for evidence-driven reuse only. Preserve repository privacy, retain working toolkit audio by default, and review provenance/component notices before any integration. See `AGENTS.md` and `docs/NOTES.md` for the reported validation and its limits.
