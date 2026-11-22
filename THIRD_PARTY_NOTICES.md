# Third-party notices

The current interpreter bring-up uses satrecomp, Copyright (C) 2026 Tommy McLeroy, under GPL-3.0-only. The project uses that licence (see LICENSE). Its evaluation checkout is pinned at b258214c29e12186ba85e4a8984a0407ea9d9479 and remains untracked; tools/patches/ contains our local BIOS mask, CD selector/partition and retained-play-end handling, generator-option, headless coverage-write and silent-check corrections. The CD changes and synthetic tests were independently written from protocol documentation and observed register transactions; no emulator implementation was copied.

The selected toolkit's complete component notices are in third_party/eval/satrecomp/THIRD_PARTY_NOTICES.md and recomp-common/THIRD_PARTY_NOTICES.md there. It includes recomp-common (GPL-3.0), launcher material from wiiparty-recomp (GPL-3.0-or-later), librashader's MIT C header, and public-domain/MIT sound decoders. The native executable links SDL 3.4.20 (zlib licence), zlib (zlib licence), and libchdr (BSD-3-Clause) with its bundled compatible decoders. The optional launcher also uses Dear ImGui (MIT), Inter (SIL OFL 1.1) and flag-icons (MIT); its smoke-test binary is confined to the ignored evaluation tree. No shaders or optional librashader library are distributed.

The fallback evaluation checkouts saturnkit (MIT, Musashi/SoftFloat and MAME BSD components) and saturn-recomp (MIT with its documented optional GPL VDP1 path) are not incorporated in the Astal executable. See their THIRD_PARTY.md files before selecting any components.

Development dependencies also include a pinned zlib v1.3.1 checkout (zlib licence) for the Windows cross-build, locally extracted MinGW-w64 packages (GCC and MinGW runtime licences), and Wine (LGPL components) for development tests only. These and all built programs stay under ignored third_party/eval/, build/ and work/. Any future binary release must carry full component licence texts and corresponding GPL source; this bring-up is not a release package.

The owner-supplied Astal disc images, their archives, and extracted game material remain excluded from version control under `versions/` and `work/`. Astal and its assets belong to their respective rights holders.

The locally supplied SHIRO article and saved web assets are reference material only and excluded from version control. No artwork from them is included in project source.

## Optional private SCSP components — not integrated

The owner's private `ramboCoder965/saturn-scsp` repository contains independently developed attack-envelope, slot-voice and bounded DELAY components. Its own software/documentation and the component notices are MIT-licensed according to its LICENSE and provenance records; the owner's explicit privacy instruction still forbids this agent from publishing the private repository or its reference material. Reference vectors have uncleared redistribution rights and are not covered by the software licence.

PR #1 is merged at `a85d5a4f938c0fbc309d886e5d428b313f28064e`, matching the reviewed local checkout. Astal has not imported, linked, vendored or installed this library; the revision is a candidate for evidence-driven reuse only. Preserve repository privacy, retain working toolkit audio by default, and review provenance/component notices before any integration. See AGENTS.md and docs/NOTES.md for the reported validation and its limits.
