# Research notes

## 2026-11-21 — Milestone 0: disc survey

Commands: `python3 tools/survey_discs.py`; `python3 -m unittest discover -s tools -p "test_*.py" -v`.

The survey opens original tracks in binary read-only mode and writes extracted payloads only under `work/disc/{1S,2S,3S}/`. Its JSON report is `work/disc-survey.json`. No proprietary bytes are included in these notes.

### Formats and hashes

Each labelled pressing has a two-track BIN/CUE layout: track 1 MODE1/2352, 261,677 sectors (615,464,304 bytes); track 2 AUDIO, 9,075 sectors (21,344,400 bytes). Track 1 INDEX 01 is 00:00:00. Track 2 INDEX 00 is 00:00:00 and INDEX 01 is 00:01:74 (149 sectors into its file). CATALOG is all zeroes. CUE files differ only in pressing-specific filenames.

| Pressing | Track | SHA-256 |
|---|---|---|
| 1S | 1 | `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0` |
| 1S | 2 | `acc51add11ebb6c00c5e301b328171de12a3b22419dc6e03320cc4c72cee5130` |
| 2S | 1 | `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0` |
| 2S | 2 | `78ce7735aa40496b25f107b0fd8ff4bb894c109f06625e7cdad0a949ee0666bf` |
| 3S | 1 | `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0` |
| 3S | 2 | `f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81` |

The three ZIP archives contain the corresponding two tracks and CUE. Streaming decompression and SHA-256 checks confirmed that all six archived BINs match the loose tracks. ZIPs were not extracted back into `versions/`.

### Comparison and canonical choice

Choose **3S** as the canonical labelled pressing, following the plan’s latest-labelled-pressing preference. This is a naming choice, not proof of a different game revision: every raw data-track hash is identical. All 266 regular extracted files have identical names, lengths, LBAs and SHA-256 hashes across the three pressings. An independent file-by-file byte comparison also passed. Each ISO contains one additional CD-DA pseudo-file described below.

Audio track bytes differ substantially; do not claim the complete discs are identical. No audio correction, alignment, or replacement has been applied. The cause (mastering, read offsets, or something else) remains unverified.

| Pair | Differing audio bytes | First / last differing byte (zero-based) | Sectors with differences |
|---|---:|---|---:|
| 1S / 2S | 20,311,575 | 351,732 / 21,325,582 | 8,918 |
| 1S / 3S | 19,219,063 | 351,728 / 21,325,582 | 8,918 |
| 2S / 3S | 20,371,703 | 351,728 / 21,325,582 | 8,918 |

### ISO layout and extraction findings

The ISO volume label is empty. Its declared length is 270,752 blocks, exactly the sum of both track lengths. The root directory is at LBA 20, length 14,336 bytes. ISO directory integers were checked in both endian encodings. Ordinary file extents and MODE1 sync/mode bytes were validated during extraction.

`CDDA1;1` is a pseudo-file at LBA 261,826 with declared length 18,280,448 bytes = 8,926 logical blocks. It begins at track 2 INDEX 01 (261,677 + 149), and reaches the end of the audio file. It is not a MODE1 file: raw audio sectors are 2,352 bytes. The extractor records the ISO entry without inventing a 2,048-byte payload extraction; compare the complete raw track hash separately. The corresponding audio span is 20,993,952 raw bytes.

Two initial assumptions failed: requiring ISO volume length to fit track 1, then treating every ISO record as MODE1 data. Inspection of the directory and CUE resolved both as mixed-mode layout facts; no further generic variation was attempted.

### Saturn header and first-read candidate

All three headers agree: hardware `SEGA SEGASATURN`, maker `SEGA ENTERPRISES`, product `MK-81019`, version `V1.003`, date `19950606`, disc `CD-1/1`, area field `UT`, peripherals field `J`, title `ASTAL`. These are raw ASCII identifiers; region/peripheral semantics have not been independently decoded.

Big-endian header fields: initial program size 0x8000, master/slave stack fields zero, first-read load address **0x060b0000**, first-read size field zero. Do not treat the zero length as an empty executable. `A0SYS.BIN` is the first non-directory ISO record, at LBA 30, 285,616 bytes, and contains SH-2-looking code at its start. It is the first-read candidate; boot tracing must still establish the BIOS selection and entry behavior. The header’s load address agrees with the article’s primary-loop address; that alone does not establish the loop semantics.

`APT.BIN`, `BPT.BIN`, `CPT.BIN` and matching `.CPK` files really exist. Their role and Cinepak decoding path still need runtime verification. Files named `*RBG0.SCL` are evidence to investigate rotation-plane use, not proof of hardware configuration.

### Additional MDF/MDS image

`versions/Astal (U)(Saturn)/` also contains an unlabelled image outside the three-pressing comparison:

| File | Bytes | SHA-256 |
|---|---:|---|
| 250 Astal (U).mds | 574 | `d2cc31ac143761e54b5bb9228d36ad4c528d28feafa54e21c8b6354b68056030` |
| 250 Astal (U).mdf | 636,455,904 | `e0042e58be7765ac7834664a33ccf41242ce11748f9b8c94c462f898796545aa` |

The MDF length is 270,602 × 2,352 bytes. Its first sector exposes the same raw Saturn ASCII header. The first 615,464,304 raw bytes hash to `b466b0690fdc8b8967e8be1f223c88030fba3065c16a8111e4c6fc49d30ea056`, so it is not a byte-identical concatenation of the labelled data track. Applying the strict labelled-disc extractor stopped at CDDA1; partial output under `work/disc/mdf/` is not a validated extraction. Proper MDS track mapping is deferred; this image is not selected or advertised as supported.

### SHIRO article review

Read the supplied local HTML’s full article text and captions (Bo Bayles, 2025-04-23). Local parsed text is in ignored `work/shiro-text.txt`. The plan covers its principal discoveries. Additional details: the alternate title resembles the title in the anime intro and is described as less polished; the Japanese intro has vocals; the debug display is not described as showing useful coordinates; the author found no further button cheats; the unused Mario sprite belongs to opening-movie code, with no discovered display path. Mode 06 remains unexplained, rather than identified as a useful feature. Captions distinguish the alternate logo, intro still, alternate/normal title pair and soft-reset logo.

All article patch/mode/debug addresses remain unverified against executing code. No patches have been applied and no game art is tracked. The article and its downloaded asset folder are excluded by `.gitignore`.

### Complete ISO file listing (common to all three pressings)

All names below omit ISO version suffix `;1`. CDDA1 is listed with its ISO pseudo-file size. Per-file SHA-256 values are retained in the ignored JSON report.

| Path | Bytes | LBA |
|---|---:|---:|
| A0SYS.BIN | 285616 | 30 |
| AAADSP.SND | 1344 | 691 |
| AAAREAMP.SND | 42 | 692 |
| AAASDDRV.TSK | 20308 | 681 |
| APT.BIN | 108120 | 786 |
| APT.CPK | 38187012 | 839 |
| APTGIN.B15 | 143360 | 19556 |
| APTKIN.B15 | 143360 | 19486 |
| AST_ABS.TXT | 14 | 28 |
| AST_BIB.TXT | 1 | 29 |
| AST_CPY.TXT | 1 | 27 |
| BPT.BIN | 25352 | 19626 |
| BPT.CPK | 24811596 | 19639 |
| CDDA1 | 18280448 | 261826 |
| CPT.BIN | 25324 | 31755 |
| CPT.CPK | 38792024 | 31768 |
| DEMO_BG.SCL | 114688 | 109350 |
| ENDING.P16 | 47136768 | 238510 |
| HOSEKI.SCL | 17920 | 109406 |
| LOG.BIN | 73468 | 750 |
| PLCG.BIN | 315152 | 170 |
| PLCG1.BIN | 131072 | 324 |
| PLCG2.BIN | 131072 | 388 |
| PLCG3.BIN | 17800 | 452 |
| PLCG4.BIN | 131072 | 461 |
| PLCG5.BIN | 131072 | 525 |
| R11.BIN | 328972 | 109415 |
| R11ASS.SCL | 915456 | 121570 |
| R11ENECG.BIN | 476548 | 109766 |
| R11INTR.P16 | 4489216 | 110018 |
| R11MAIN.P16 | 19169280 | 112210 |
| R11NBG1.SCL | 89856 | 122017 |
| R11RBG0.SCL | 130816 | 122061 |
| R11SCLMP.BIN | 37894 | 109999 |
| R11SE.SND | 378346 | 109576 |
| R11SEQ.SND | 10168 | 109761 |
| R11VOI01.P16 | 1613824 | 122125 |
| R11VOI02.P16 | 581632 | 122913 |
| R12.BIN | 330188 | 123197 |
| R12ASS.SCL | 1400832 | 132677 |
| R12ENECG.BIN | 435196 | 123550 |
| R12INTR.P16 | 1556480 | 123909 |
| R12MAIN.P16 | 16400384 | 124669 |
| R12NBG1.SCL | 108800 | 123776 |
| R12NBG2.SCL | 161792 | 123830 |
| R12SCLMP.BIN | 25606 | 123763 |
| R12SE.SND | 380314 | 123359 |
| R12SEQ.SND | 9834 | 123545 |
| R13.BIN | 301664 | 133361 |
| R13ASS.SCL | 1265664 | 142329 |
| R13ENECG.BIN | 287452 | 133667 |
| R13NBG1.SCL | 37632 | 133821 |
| R13NBG2.SCL | 63744 | 133840 |
| R13NBG3.SCL | 98560 | 133872 |
| R13SCLMP.BIN | 26122 | 133808 |
| R13SE.SND | 313014 | 133509 |
| R13SEQ.SND | 8520 | 133662 |
| R14.BIN | 335462 | 142947 |
| R14BOSS.BIN | 542488 | 143602 |
| R14ENECG.BIN | 623060 | 143293 |
| R14NBG0.SCL | 36352 | 143867 |
| R14NBG1.SCL | 313344 | 143885 |
| R14SCLMP.BIN | 7174 | 143598 |
| R14SE.SND | 358530 | 143111 |
| R14SEQ.SND | 10782 | 143287 |
| R19.BIN | 234086 | 144038 |
| R19CLR.P16 | 10584064 | 87902 |
| R19DEMO.SCL | 130560 | 144297 |
| R19ENECG.BIN | 35212 | 144279 |
| R19SE.SND | 247910 | 144153 |
| R19SEQ.SND | 8134 | 144275 |
| R21.BIN | 314310 | 144361 |
| R21ASS.SCL | 931840 | 152192 |
| R21ENECG.BIN | 436856 | 144701 |
| R21INTR.P16 | 2097152 | 144920 |
| R21MAIN.P16 | 12795904 | 145944 |
| R21NBG1.SCL | 113152 | 152647 |
| R21RBG0.SCL | 131328 | 152703 |
| R21SCLMP.BIN | 9222 | 144915 |
| R21SE.SND | 367022 | 144515 |
| R21SEQ.SND | 10748 | 144695 |
| R22.BIN | 330838 | 152768 |
| R22ENECG.BIN | 404404 | 153106 |
| R22NBG0.SCL | 56832 | 153308 |
| R22NBG1.SCL | 64512 | 153336 |
| R22RBG0.SCL | 130560 | 153368 |
| R22SCLMP.BIN | 7690 | 153304 |
| R22SE.SND | 350018 | 152930 |
| R22SEQ.SND | 10110 | 153101 |
| R23.BIN | 273216 | 153432 |
| R23ENECG.BIN | 204764 | 153699 |
| R23NBG0.SCL | 51200 | 153803 |
| R23NBG1.SCL | 28928 | 153828 |
| R23RBG0.SCL | 96256 | 153843 |
| R23SCLMP.BIN | 7690 | 153799 |
| R23SE.SND | 261292 | 153566 |
| R23SEQ.SND | 8242 | 153694 |
| R24.BIN | 305152 | 153890 |
| R24ENECG.BIN | 212100 | 154224 |
| R24INTR.P16 | 655360 | 154333 |
| R24MAIN.P16 | 14008320 | 154653 |
| R24NBG0.SCL | 93184 | 161493 |
| R24NBG1.SCL | 131072 | 161539 |
| R24RBG0.SCL | 38400 | 161603 |
| R24SCLMP.BIN | 9738 | 154328 |
| R24SE.SND | 368354 | 154039 |
| R24SEQ.SND | 9964 | 154219 |
| R29.BIN | 234086 | 161622 |
| R29CLR.P16 | 10502144 | 93070 |
| R29DEMO.SCL | 130304 | 161881 |
| R29ENECG.BIN | 35212 | 161863 |
| R29SE.SND | 247910 | 161737 |
| R29SEQ.SND | 8134 | 161859 |
| R31.BIN | 297101 | 161945 |
| R31ENECG.BIN | 254428 | 162273 |
| R31NBG0.SCL | 71168 | 162463 |
| R31NBG1.SCL | 16640 | 162498 |
| R31NBG2.SCL | 39936 | 162507 |
| R31NBG3.SCL | 119296 | 162527 |
| R31RBG0.SCL | 123136 | 162586 |
| R31SCLMP.BIN | 131602 | 162398 |
| R31SE.SND | 360650 | 162091 |
| R31SEQ.SND | 9274 | 162268 |
| R32INTR.P16 | 1458176 | 133921 |
| R32MAIN.P16 | 15761408 | 134633 |
| R33.BIN | 303708 | 162647 |
| R33ENECG.BIN | 295180 | 162978 |
| R33NBG0.SCL | 185600 | 163129 |
| R33NBG1.SCL | 56576 | 163220 |
| R33RBG0.SCL | 88320 | 163248 |
| R33SCLMP.BIN | 11786 | 163123 |
| R33SE.SND | 361410 | 162796 |
| R33SEQ.SND | 9772 | 162973 |
| R39.BIN | 234086 | 163292 |
| R39CLR.P16 | 10805248 | 98198 |
| R39DEMO.SCL | 128256 | 163551 |
| R39ENECG.BIN | 35212 | 163533 |
| R39SE.SND | 247910 | 163407 |
| R39SEQ.SND | 8134 | 163529 |
| R41.BIN | 340080 | 163614 |
| R41ASS.SCL | 829440 | 173652 |
| R41ENECG.BIN | 348812 | 163947 |
| R41INTR.P16 | 3063808 | 164140 |
| R41MAIN.P16 | 16416768 | 165636 |
| R41NBG1.SCL | 118528 | 174057 |
| R41NBG2.SCL | 131840 | 174115 |
| R41NBG3.SCL | 75520 | 174180 |
| R41SCLMP.BIN | 44166 | 164118 |
| R41SE.SND | 329438 | 163781 |
| R41SEQ.SND | 8946 | 163942 |
| R42.BIN | 335720 | 174217 |
| R42ASS.SCL | 2183168 | 185479 |
| R42ENECG.BIN | 419424 | 174575 |
| R42INTR.P16 | 1146880 | 174783 |
| R42MAIN.P16 | 20758528 | 175343 |
| R42NBG1.SCL | 72704 | 186545 |
| R42NBG3.SCL | 77056 | 186581 |
| R42SCLMP.BIN | 5126 | 174780 |
| R42SE.SND | 385816 | 174381 |
| R42SEQ.SND | 8492 | 174570 |
| R43.BIN | 336966 | 186619 |
| R43ENECG.BIN | 455876 | 186971 |
| R43NBG0.SCL | 66560 | 187198 |
| R43NBG1.SCL | 21760 | 187231 |
| R43NBG2.SCL | 71936 | 187242 |
| R43SCLMP.BIN | 7690 | 187194 |
| R43SE.SND | 371406 | 186784 |
| R43SEQ.SND | 9780 | 186966 |
| R43VOI01.P16 | 180224 | 187278 |
| R43VOI02.P16 | 409600 | 187366 |
| R43VOI05.P16 | 319488 | 187566 |
| R43VOI06.P16 | 204800 | 187722 |
| R43VOI07.P16 | 409600 | 187822 |
| R43VOI11.P16 | 245760 | 188022 |
| R43VOI15.P16 | 745472 | 188142 |
| R43VOI17.P16 | 229376 | 188506 |
| R43VOI18.P16 | 745472 | 188618 |
| R43VOI35.P16 | 1204224 | 188982 |
| R43VOI36.P16 | 1302528 | 189570 |
| R49.BIN | 234086 | 190206 |
| R49CLR.P16 | 10895360 | 103474 |
| R49DEMO.SCL | 129280 | 190465 |
| R49ENECG.BIN | 35212 | 190447 |
| R49SE.SND | 247910 | 190321 |
| R49SEQ.SND | 8134 | 190443 |
| R51.BIN | 372062 | 190529 |
| R51ASS.SCL | 1495040 | 199113 |
| R51ENECG.BIN | 630088 | 190900 |
| R51INTR.P16 | 786432 | 191305 |
| R51MAIN.P16 | 15204352 | 191689 |
| R51NBG1.SCL | 48128 | 191219 |
| R51RBG0.SCL | 125696 | 191243 |
| R51SCLMP.BIN | 21510 | 191208 |
| R51SE.SND | 376046 | 190711 |
| R51SEQ.SND | 9244 | 190895 |
| R52INTR.P16 | 1327104 | 50934 |
| R52MAIN.P16 | 17055744 | 51582 |
| R53.BIN | 293342 | 199843 |
| R53ENECG.BIN | 467648 | 200174 |
| R53INTR.P16 | 311296 | 200410 |
| R53MAIN.P16 | 10895360 | 200562 |
| R53NBG0.SCL | 59904 | 205915 |
| R53NBG1.SCL | 37376 | 205945 |
| R53NBG2.SCL | 59904 | 205964 |
| R53NBG3.SCL | 73984 | 205994 |
| R53RBG0.SCL | 66048 | 205882 |
| R53SCLMP.BIN | 12302 | 200403 |
| R53SE.SND | 371666 | 199987 |
| R53SEQ.SND | 9816 | 200169 |
| R53VOI01.P16 | 5554176 | 206031 |
| R53VOI02.P16 | 1015808 | 208743 |
| R61INTR.P16 | 3883008 | 59910 |
| R61MAIN.P16 | 20299776 | 61806 |
| R62INTR.P16 | 1441792 | 71718 |
| R62MAIN.P16 | 17874944 | 72422 |
| R64.BIN | 304808 | 209239 |
| R64BOSS.BIN | 109332 | 209779 |
| R64ENECG.BIN | 382964 | 209582 |
| R64NBG0.SCL | 20736 | 209877 |
| R64NBG1.SCL | 179200 | 209888 |
| R64NBG2.SCL | 28928 | 209976 |
| R64RBG0.SCL | 88320 | 209833 |
| R64SCLMP.BIN | 18446 | 209769 |
| R64SE.SND | 386500 | 209388 |
| R64SEQ.SND | 9940 | 209577 |
| R91.BIN | 234420 | 209991 |
| R91ENECG.BIN | 258576 | 210287 |
| R91SE.SND | 358672 | 210106 |
| R91SEQ.SND | 9544 | 210282 |
| R91VOI01.P16 | 3047424 | 210414 |
| R91VOI02.P16 | 3047424 | 211902 |
| R91VOI03.P16 | 3047424 | 213390 |
| R91VOI04.P16 | 3047424 | 214878 |
| R91VOI05.P16 | 3047424 | 216366 |
| R91VOI06.P16 | 3047424 | 217854 |
| R94.BIN | 252700 | 219342 |
| R94ENECG.BIN | 349156 | 219643 |
| R94NBG0.SCL | 143360 | 219814 |
| R94SE.SND | 350382 | 219466 |
| R94SEQ.SND | 8770 | 219638 |
| R94VOI01.P16 | 2342912 | 219884 |
| R95.BIN | 273856 | 221028 |
| R95ENECG.BIN | 408732 | 221345 |
| R95MAIN.P16 | 1064960 | 221545 |
| R95OVER.P16 | 2277376 | 222065 |
| R95SE.SND | 371578 | 221162 |
| R95SEQ.SND | 454 | 221344 |
| R96.BIN | 245182 | 223177 |
| R96ENECG.BIN | 342620 | 223634 |
| R96NBG0.SCL | 286976 | 237610 |
| R96NBG1.SCL | 193792 | 237751 |
| R96NBG2.SCL | 71936 | 237846 |
| R96PIC.BIN | 689664 | 223297 |
| R96VOI01.P16 | 28278784 | 223802 |
| R97.BIN | 229212 | 237882 |
| R97CG1.SCL | 491520 | 238112 |
| R97CG2.SCL | 322560 | 238352 |
| R97ENECG.BIN | 240572 | 237994 |
| RB1INTR.P16 | 2834432 | 81150 |
| RB2INTR.P16 | 638976 | 82534 |
| RB2MAIN.P16 | 10354688 | 82846 |
| STAGECLR.P16 | 1138688 | 108794 |
| SUBTITLE.BIN | 115752 | 693 |
| TIT.BIN | 26648 | 50710 |
| TIT1.B24 | 215040 | 50724 |
| TIT2.B24 | 215040 | 50829 |
| TRCG.BIN | 187712 | 589 |

## Environment blockers and next step

`git init` failed: `.git/description` cannot be created because `.git` is a read-only mount. It is an empty placeholder, not an existing repository. `.gitignore` was written before attempting initialization. No commits exist; do not report milestone 0 fully complete until repository initialization and a safe initial commit are possible.

Toolkit clone attempts: `git clone --depth 1 https://github.com/tmcleroy/satrecomp.git third_party/eval/satrecomp` failed with `Could not resolve host: github.com`. The saturnkit and saturn-recomp clone commands failed with the same DNS error. No toolkit is chosen, vendored, built, or boot-tested. Browser-backed search can see upstream repository pages, but that does not supply a buildable pinned checkout. No runtime was started from scratch.

Available: Python 3, Git, CMake, Ninja, GNU C++, 7z. MinGW-w64 and Wine executables are absent. SDL3 3.2.28 is available via pkg-config. Reference emulator availability still requires checking. No Windows links, native game boots, frame dumps, or determinism checks have passed.

Upstream discovery only: [satrecomp](https://github.com/tmcleroy/satrecomp), [saturnkit](https://github.com/vs-sr-dev/saturnkit), [saturn-recomp](https://github.com/callumjenkins/saturn-recomp). The online saturn-recomp README describes a game.toml workflow and optional GPL VDP1 path, so do not assume the plan’s game.cfg layout or a universal toolkit licence without examining the chosen checkout. This is documentation evidence, not a capability score or a test result.

Checks passed: four synthetic unit tests (raw payload boundaries, malformed sectors, ISO endian mismatch, truncated directory records); complete three-pressing extraction and track hashing; archived BIN hash verification; independent extracted-file byte comparisons.

Repeatability check: rerunning the survey against existing matching extraction outputs produced a byte-identical JSON report (`work/disc-survey-repeat.json`); no source image writes occur.

## Repository access recheck after owner initialization

The owner initialized the host repository at the original path. `git status --short` now recognizes the repository and lists only the intended project files as untracked; the branch has no commits. This supersedes the earlier empty-placeholder observation. `git add -- .gitignore AGENTS.md PLAN.md THIRD_PARTY_NOTICES.md docs tools` still fails inside this tool session: `Unable to create .../.git/index.lock: Read-only file system`. The session permission profile explicitly grants read access to `.git`. No metadata has been relocated and no alternate repository was created. Host ownership and ext4 writability do not remove the session restriction.

`git ls-remote https://github.com/tmcleroy/satrecomp.git HEAD` succeeded and reported `b258214c29e12186ba85e4a8984a0407ea9d9479`. However, fresh clone attempts for all three toolkits still fail with `Could not resolve host: github.com` in this session. The successful read-only remote query does not establish that clone commands have network access. No checkout or build is available.

## 2026-11-21 — Continuation: environment access restored

Git staging succeeds at the original path and toolkit cloning now works. This supersedes the prior session restrictions above. Reran all four synthetic disc-survey tests successfully; staged paths contain only project text and tools, with media/extracted/generated paths excluded. Milestone 0 acceptance evidence is complete. Milestone 1 evaluation proceeds from pinned local checkouts; no boot capability is inferred from README claims.
