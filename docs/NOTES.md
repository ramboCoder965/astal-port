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

## 2026-11-21 — Milestone 1 evaluation and interpreter bring-up

All evaluation sources are ignored under `third_party/eval/`. Pinned revisions:

| Project | Commit | Licence |
|---|---|---|
| satrecomp | `b258214c29e12186ba85e4a8984a0407ea9d9479` | GPL-3.0-only |
| saturnkit | `3e03fb9f838b229d959f9f15f31b49fafbce4c04` | MIT plus component notices |
| saturn-recomp | `2c162134c6fb5eb1c66596d9c30226089aed33c5` | MIT plus components; optional GPL VDP1 |
| SDL | `f00dc919ca35b9756316e86c4777392de442f9b2` (3.4.20) | zlib |
| zlib (Windows build) | `51b7f2abdade71cd9bb0e7a373ef2610ec6f9daf` (1.3.1) | zlib |

Read the toolkit READMEs and notices; satrecomp's CONTRIBUTING, all seven technical docs, example and build.mk. Inspected the actual runtime, renderer and build paths rather than assuming README coverage. The table below scores source availability, not Astal correctness: **yes** means an implementation exists; **partial** has known omissions; all unvisited Astal scenes remain unverified.

| Required feature | satrecomp | saturnkit | saturn-recomp |
|---|---|---|---|
| Two SH-2s | Yes, interpreter fallback and block recording | Yes, coroutine slave; unknown entries stop | Yes, coroutine slave; unknown entries stop |
| VDP1 scaled/distorted sprites | Yes; software and GPU | Yes, software | Yes, software, optional GPL rasterizer |
| VDP2 scrolling/line scroll | Yes | Yes | Partial: no line scroll |
| Layer colour calculation | Missing | Yes, normal top-two blend | Yes, with special colour calculation |
| Windows | Partial sprite-window GPU support | Rectangles; missing sprite window | Rectangles; special modes incomplete |
| Rotation planes | RBG0; missing RBG1 | RBG0/coefficient tables; missing RBG1 | Neither rotation plane implemented |
| SCSP / 68000 | Own chip/DSP/interpreter | Chip/DSP + Musashi | Chip/DSP + Musashi |
| CD-DA | Yes, music path; direct drive path needs game validation | Yes, CD-block audio | Yes |
| Cinepak through game code | Disc-sector path and interpreter exist; Astal playback unverified | Depends on discovery/translated overlays | Depends on discovery/translated overlays |
| Backup RAM | Console-format image, HLE services | Console-format image, HLE services | Console-format image, HLE services |
| Windows / Linux | Native Linux and Windows cross-builds link; Wine boot matches Linux | Linux instruction build passed; Windows not checked | Linux instruction/runtime builds ran; Windows not checked |
| GPU rendering | SDL GPU VDP1/RBG0; normal screens CPU | Software with OpenGL presentation | Software with SDL presentation |
| Widescreen hooks | Yes; game-specific culling/HUD work still needed | Game keys/interpolation hooks; no ready wide renderer | Game hooks; no ready wide renderer |
| Input movies / determinism | Movies and per-frame state hashes | Script/recorded input; no equivalent full-state check harness identified | Script/recorded input, agent/reference tools; no equivalent full-state check harness identified |

Choice: **satrecomp**, with the local BIOS fix below. It provides the interpreter-first path, fallback counting, hash harness and SDL GPU interface required by this plan. It is not a complete Saturn model. saturnkit is the documented fallback if this approach fails, and has broader VDP2 colour calculation; saturn-recomp currently lacks the rotation and line-scroll paths Astal may need. Neither alternative was falsely counted as having booted Astal. The chosen toolkit sets the project licence to GPL-3.0-only; LICENSE and THIRD_PARTY_NOTICES.md now record this.

### Toolkit checks

- satrecomp `make check` initially failed compiling four SDL GPU feature-property names against system SDL 3.2.28. Built SDL 3.4.20 under `work/deps/SDL` and explicitly refreshed the cached SDL3_DIR. Full unmodified toolkit `make check` then passed: audit, shared-copy verification, example interpreter program, launcher with dummy video/audio screenshot smoke, and sync-toolkit integrity tests (`work/satrecomp-check-sdl34.log`). Its launcher smoke ran only against dummy drivers, with no visible window or audio. The subsequent BIOS correction changes this baseline and is separately checked by Astal boot replay below.
- saturnkit's own generated `--optest` compiled on Linux: 775 functions, **9,300 vectors, zero failures** (`work/saturnkit-selftest.log`). There is no top-level pytest/CTest suite in this checkout. Full generated runtime executable also linked.
- saturn-recomp's wrapper `tools/check.sh` could not start because uv and clang++ are absent. Ran its Python tests directly with PYTHONPATH=src: **379 passed, 2 failed**, both localhost-upload tests. Reran the entire playtest test file outside the network sandbox: **24 passed**, identifying those failures as sandbox-sensitive rather than a toolkit pass in the original environment.
- saturn-recomp's own instruction test, built headless with SATURN_NO_NET=ON: **775 functions, 9,300 vectors, zero failures**. Runtime tests with the same options: **220/226 pass**, six achievement-state cases fail (`work/saturn-recomp-runtime-tests.log`). Do not report this toolkit's complete suite as green. Default networking configurations started fetching optional dependencies; stopped those configurations and used the documented no-network mode for the runtime evaluation. Optional GPL rasterizer suite not run.

### Astal boot failure and fix

The unmodified satrecomp interpreter reached both CPUs and issued real CD reads, but 600- and 1,800-frame runs were entirely black. At both endpoints the master waited at **060e5864**, polling **060f5afc**; the slave waited at **060b7b7a**. Extending the run did not fix the approach, so investigated the cause rather than extending it again.

Temporary logging of BIOS mask writes showed the slave's call returning to **060b7b08**, with r4=0000000f, replacing the master's mask with 0000000f and disabling its VBlank interrupts. Disassembly confirms the slave startup calls the BIOS pointer at 06000340 with that value. The master had already installed VBlank handlers at 060b6bec / 060b6c5c, whose library paths clear the synchronization flags. Temporary instrumentation was removed.

`tools/patches/satrecomp-slave-scu-mask.patch` keeps BIOS mask/save-memory/status writes on the master, while retaining A-bus acknowledgement. This fixes both set/change services through their existing shared helper, without modifying Astal code or data. Independent behavior evidence: [Yabause's BIOS model](https://raw.githubusercontent.com/Yabause/yabause/master/yabause/src/bios.c) suppresses master mask writes on slave calls; [Nova's author's release notes](https://www.patreon.com/nova_emu/posts/nova-v0-7-0-118648844) specifically report a slave SYS_SETSCUIM fix for Astal. No implementation was copied from either. An actual BIOS/reference-machine comparison remains required for complete correctness, especially undocumented slave-call side effects.

After the correction Astal advances to mode word **0002** at 060dbb82 by frame 900 and produces native **320x224** images. The article describes this as the opening mode; exact logo appearance still needs the owner. Note the mode is accessed as a **word** by this pressing, not the byte asserted in PLAN.md. The debug address is also initialized with a word store; its semantics remain unverified. The toolkit HLE loads A0SYS.BIN at 060b0000 by choosing the first root file; this confirms this runtime's first-read path, not an independent hardware BIOS trace.

`python3 tools/check_boot.py --disc 'versions/Astal (USA) (3S)/Astal (USA) (3S).cue'` runs with headless, mute, software video, fresh saves and settings. Two independent **900-frame** runs matched every state hash and all **15** PNGs. Frames 540,600,660,720,780,840,900 are nonblack; all samples are 320x224. Both runs report **zero translated blocks**; no lifted routines are registered. Report: `work/astal/boot-check-yrqt5gvr/report.json`; SHA-256 of each complete hash log: `60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`. This is a boot-repeatability check, not milestone 2 coverage or reference accuracy.

### Reproducing the bring-up

`sh tools/setup_evaluation.sh` fetches exact source revisions, applies the local patch (or checks it is already applied), and builds local native SDL. Then `CMAKE_PREFIX_PATH="$PWD/work/deps/SDL" make` builds the interpreter-only executable. Python Pillow is needed for `tools/check_boot.py`. Existing build directories configured against another SDL must have SDL3_DIR refreshed explicitly. The Makefile uses the pinned evaluation checkout directly rather than a toolkit synced copy; no toolkit sources or generated game code are vendored. `tools/build_windows.sh` builds static SDL and zlib plus the port using `cmake/mingw64.cmake`; ASTAL_MINGW_ROOT optionally selects a workspace-local MinGW installation.

Owner preference: all emulator, Wine and native tests must remain headless and muted. Audio checks may write files only; no playback. This is now also recorded in AGENTS.md.

### Owner scope correction

The owner now requests **Astal (USA) (3S) only**. No compatibility, CI, movie coverage or release support is required for 1S, 2S or the unlabelled MDF. Their survey evidence remains historical. Milestone 8 must validate the 3S track pair, not merely product MK-81019 / V1.003: track 1 SHA-256 `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0`, track 2 SHA-256 `f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81`. All boot checks in this continuation already use 3S. Current toolkit bring-up checks only header product/version, so strict rejection of other pressings is a pending milestone 8 requirement, not a claimed implemented feature.

### Windows cross-build and Wine result

System installation via `sudo -n apt-get install --no-install-recommends g++-mingw-w64-x86-64-posix wine64` required interactive authentication, so no system packages were installed. Downloaded Ubuntu packages with apt-get and extracted them using dpkg-deb under `work/deps/mingw` and `work/deps/wine`. MinGW GCC 13-posix and Wine 10.0 are now usable locally. The zlib shared-library resource build initially selected the host preprocessor; a local cross-gcc alias fixed that experiment. The committed build script builds only zlibstatic, avoiding that unnecessary DLL/resource target.

`ASTAL_MINGW_ROOT="$PWD/work/deps/mingw/usr" sh tools/build_windows.sh` passes, including static Windows SDL 3.4.20, static zlib 1.3.1 and `build/astal-windows/astal.exe`. GCC runtime DLLs are copied beside the executable. The executable imports standard Windows system DLLs plus libgcc_s_seh-1.dll, libstdc++-6.dll and libwinpthread-1.dll. This is a development cross-build, not a release package.

The locally unpacked Wine needed a `usr/share/wine/wine -> .` relative symlink for its relocated NLS search. A loader trace then identified its missing external zlib1.dll dependency in user32. Copied the package's architecture-appropriate DLLs into the isolated prefix's system32/syswow64 directories (and Wine's local DLL directories). Prefixes 1 and 2 are failed setup experiments; prefix 3 is the working one. Wine requires a runtime socket under /run/user/1000, so its runs used the approved sandbox escalation. All runs unset DISPLAY and WAYLAND_DISPLAY, set dummy SDL video/audio, and use --headless --mute. Nothing was displayed or played.

The successful invocation uses the local `work/deps/wine/usr/lib/x86_64-linux-gnu/wine/wine`, WINEPREFIX=`$PWD/work/astal/wine-prefix-3`, WINEDLLPATH=`$PWD/work/deps/wine/usr/lib/x86_64-linux-gnu/wine`, WINEDEBUG=-all and WINEDLLOVERRIDES='winemenubuilder.exe=d;winedbg.exe=d'. Windows paths use `Z:/home/buheshma/Development/Astal/...`. Output is `work/astal/wine-smoke/`. Exit status **0**, **900 frames**, **zero compiled blocks**, **zero lifted routines**, and **115,606,210 interpreted block runs**. After normalizing CRLF, **all 900 state hashes match Linux**, and decoding the **15 PNGs** yields identical pixels at 320x224. Comparison report: `work/astal/wine-smoke/report.json`.

Both Linux and Windows link checks and silent boot repeatability checks pass. Because the agent does not identify pictures by looking at them, the Sega-logo-specific visual acceptance is explicitly pending in docs/HUMAN_CHECKS.md. No milestone 2 translation work has begun.

## 2026-11-21 — Milestone 2: conservative static translation

Milestone 1's Sega-logo-specific human check remains blocked, not waived. PLAN.md allows work after an earlier milestone is explicitly logged as blocked, and AGENTS.md asks for independent work to continue while human checks wait. Translation consistency and coverage recording do not depend on visually identifying that logo. No reference-rendering or visual acceptance is claimed here.

Recorded original boot for 3,600 frames and a short Start-button exploration movie for 3,000 frames. The initial union contained **4,518 block records**, including the recorder's static discovery; it is not a claim that all those blocks executed. The initial translator output had **50,073 instructions**, 4,518 native blocks and 480 multi-block functions. All block databases and generated C++ remain under ignored work/astal/.

### Optimizer mismatch and chosen configuration

The new coverage checker caught the default multi-block-function optimization diverging from the interpreter at **frame 111**. A 120-frame probe isolated the issue: both default native execution and native execution with linked calls disabled differed at frames **111, 112 and 116**; individual-block execution did not. At frame 111 the work RAM/CPU snapshot shows different execution positions (blocks PC 060eefce versus fused PC 060b7600); by frame 120 the RAM and printed registers reconverge. This is a frame-boundary scheduling difference, not an acceptable reason to ignore state hashes. The exact optimizer defect remains open.

A focused 900-frame run with multi-block functions disabled, linked calls still allowed, and code-write auditing enabled matches every interpreter hash and has **zero fallbacks**. We therefore use the translator's existing **--max-function-blocks 1** option for Astal. This still statically translates game code; it is not an interpreter workaround. `satrecomp-generator-args.patch` adds a generic RECOMP_ARGS build variable; the project's Makefile selects the conservative option. Windows generation now invokes the same `make gen` path as Linux. No generated C++ is edited by hand.

### Coverage harness and boot result

`tools/check_coverage.py` runs one interpreter control, one block-only translated control, and **three native replays**, with fresh saves and settings for every run. It checks complete, sequential per-frame hashes, zero fallback/single-step/lift counts in translated runs, the code-write audit, sampled decoded PNG pixels, subprocess completion, and optionally the final verified 3S mode word. Optional Wine validation can reuse a completed native report through --wine-reference, avoiding unnecessary repeated native tests. CRLF is normalized for state-log comparison. Reports certify translation consistency, not hardware accuracy; hardware warnings are retained in them.

The conservative **3,600-frame boot movie** passes all five Linux runs. Each translated run reports **504,744,712 compiled block runs, zero interpreter fallbacks, zero single-stepped instructions and zero lifted routines**. All 3,600 state hashes and 12 sampled pictures match the interpreter. Report: `work/astal/coverage-boot-olhbk_7n/report.json`. The Windows build also passes against this baseline: all 3,600 hashes / 12 sampled pictures match, zero fallbacks, with the code-write audit clear (`work/astal/coverage-boot-6eb3g0uy/report.json`). These reports use the initial 4,518-block database; later overlay coverage expands it.

`tools/check_boot.py` now explicitly selects interpreter execution even after translated code is present. Test defaults in make run/record and the toolkit check script are headless and muted. The setup helper applies and verifies all tracked local patches idempotently. The coverage-checker tests reject incomplete/out-of-order hashes, missing execution statistics, unexpected interpreter fallbacks, runtime exceptions, missing/failed code auditing and differing state/pixels. All ten synthetic project tests pass.

### Title read failure, selector acknowledgement and overlay coverage

The Start-button movie initially changed the observed mode word from 02 to 08 at frame **637**, then stopped progressing. Random-input exploration through 6,000 frames did not get past it; repeating inputs was not a fix. Disassembly and short string references identify the execution path at **060b0f58** as the game's GFS-read-error loop. This is now named in games/astal/src/addresses.h, along with the main loop, slave entry, verified VBlank handlers and video synchronization functions/words. These declarations contain addresses and descriptive names only, no instructions or game data.

A command trace isolated **CD command 40 (Set Filter Range)**: HIRQ was **0b85** after it, missing selector-complete bit **0040**, whereas neighbouring selector setup commands gave **0bc5**. The fallback handler returned status without ESEL, so the game kept polling and eventually entered its error path. `satrecomp-cd-filter-range-ack.patch` adds command 40 to the existing selector-setup acknowledgement path. This is deliberately limited to acknowledgement: the existing runtime still has one unfiltered partition and does **not** implement complete range/subheader filtering. Do not call it a complete CD-filter implementation.

With that correction, the same movie advances through the title's internal states and enters **mode 05 at frame 1539**, then state 0001 at frame 1540. Three independent 64-byte spans at guest **06002020**, **06002080**, **06002100** match R11.BIN at file offsets 20, 80, 100, uniquely among the BINs surveyed. The first-stage program is therefore loaded at **06002000**. Repeated byte comparison, not a shared generic entry stub, establishes that identification. Its exact rendered appearance still needs the human follow-up.

The expanded union now contains **7,148 block records at 7,119 unique addresses**, with **29 addresses carrying multiple code versions**. This includes code loaded at an address already used by other programs. Static discovery contributes unreached blocks too; block count is not an executed-instruction coverage percentage. Generated sources and databases remain ignored. The runtime's per-entry code comparison and code-write audit are enabled in coverage checks, so overwritten overlays must match their current bytes before translation is used. The full APT/BPT/CPT and all-stage lifecycle is not yet covered. No SCU DSP use conclusion has been established.

### Current movie checks

All runs use only the owner-selected 3S disc, native software rendering, headless/mute flags and fresh save/settings files. No game hooks, rewrites or restored-content switches were added. The game's code still handles the file loading, pad reads and movie paths.

| Movie | Checked frames | Observed endpoint | Native report |
|---|---:|---|---|
| boot.txt | 3,600 | Opening path | work/astal/coverage-boot-olhbk_7n/report.json |
| menu-start.txt | 1,800 | Mode 05, R11.BIN loaded | work/astal/coverage-menu-start-9ksx1nld/report.json |
| gameplay-probe.txt | 3,600 | Mode 05 after scripted pad exploration | work/astal/coverage-gameplay-probe-op8v6d9a/report.json |

The menu movie passes the interpreter control, block-only control and three native runs with **218,971,189 compiled blocks per translated run and zero fallbacks**, matching all 1,800 hashes and six sampled PNGs. Wine also passes against that report (`work/astal/coverage-menu-start-8kyqu_vo/report.json`). The longer gameplay probe passes the same Linux checks with **430,932,282 compiled blocks and zero fallbacks**, matching all 3,600 hashes and 12 sampled PNGs. The normalized hash-log SHA-256 values are respectively `ef07276ae2f00cd1d4838569ae28875f2a8e2453fd010fcffd03dc2c496e8ba0` and `9b358e26d13c3ec33c63a4cedb4a00cb803e1aedfdfdeab3d0e719499a921bf1`.

The native reports show the code-write audits passing. Remaining warnings include **CD commands 43/45 (filter readback)** and **VDP2 layer colour calculation**. The longer probe reports 281,235 affected composition lines. Identical incorrect output on two platforms is not proof of hardware correctness; these remain open for reference comparison and fixes. Neither full-stage playability nor all-movie milestone 2 acceptance is claimed.

Reproduce recording with `make record FRAMES=3600 ARGS='--movie games/astal/movies/gameplay-probe.txt'`, then build with `CMAKE_PREFIX_PATH="$PWD/work/deps/SDL" make` (the recordings stay in work/astal/blocks.txt). Reproduce a fresh native suite with `python3 tools/check_coverage.py --disc 'versions/Astal (USA) (3S)/Astal (USA) (3S).cue' --movie games/astal/movies/gameplay-probe.txt --frames 3600 --expect-mode 5`. Windows uses the same generated code through tools/build_windows.sh; --wine, --wine-prefix and --wine-reference select silent cross-platform validation using an existing native report.

The owner now requires **lossless PNG only** for generated images. All capture paths already write PNG; no generated BMP captures were found. The rule is recorded in AGENTS.md. If a future backend produces BMP, convert and verify decoded pixels before deleting that generated BMP, leaving source media/dependency assets untouched.

The longer probe's Wine run also passes: all 3,600 hashes and 12 PNG samples match the interpreter/Linux report, **430,932,282 compiled blocks, zero fallbacks**, and a clear code-write audit (`work/astal/coverage-gameplay-probe-ilhb7pw5/report.json`). A further scripted pixel check finds that all **seven** gameplay-probe samples from frames 1800 through 3600 are identical to each other. The mode and R11 load are verified, but visible movement/ongoing stage simulation has **not** been demonstrated; investigate this apparent post-load stall before calling the first stage playable. Its cause is not yet established.

## 2026-11-21 — Existing private SCSP library: development policy

The owner identified `https://github.com/ramboCoder965/saturn-scsp` and the local checkout `/home/buheshma/Development/scsp-independent/` as the existing independently developed SCSP library. It is **private and must remain private**. This task updates Astal's instructions only; it does not select/install a dependency, change repository visibility, publish anything, or alter toolkit audio.

### Verified repository state

Read-only GitHub connector checks confirm repository visibility **private** and [PR #1](https://github.com/ramboCoder965/saturn-scsp/pull/1) **merged** into main at `a85d5a4f938c0fbc309d886e5d428b313f28064e` (merged_at `2026-11-22T03:24:56Z`, still November 21 in the project timezone). The PR head was scsp-consolidation at `5935e378798c850b867670e4302bdf1c4f96c4b8`. The clean local checkout is on main at the merge commit. Its README, docs/COMPONENTS.md, docs/PROVENANCE.md and CMakeLists.txt were inspected read-only. The merged main commit is the reviewed **candidate** for future reuse; no Astal dependency pin was added. Recheck current merge/revision state before any eventual selection or update.

### Consolidation validation reported by Claude, not rerun here

| Component/check | Reported consolidation result | Qualification |
|---|---|---|
| Attack envelope | 54/54 reference vectors, zero sample mismatches | Emulator observations, not hardware measurements; vector redistribution rights uncleared |
| Slot voice | Existing state-contract tests pass | 13 historical archive mismatches remain; older reference probes were not rerun |
| DELAY | Four suites pass: arithmetic, parameters, resource, executor | Bounded measured DELAY program profile, not a general DSP; historical reference streams were not rerun |
| Combined consumer/integration | Pass | Public headers/namespaced targets work together; not an Astal integration test |
| CTest | All seven targets pass | Reported on consolidation; attack-vector test is omitted when private vectors are absent |
| ASan and UBSan | All seven checks pass | Reported consolidation run, not rerun during this documentation task |
| MinGW-w64 | Cross-build compiles without warnings | Compile validation only, not execution on Windows |

The PR records historical slot-voice acceptance at 48/48 unseen probes and 246/259 archive comparisons, and historical DELAY validation at 229 streams with zero failures. These historical figures are not fresh consolidation results. They must not be promoted to claims of full SCSP or physical-hardware correctness.

### Reuse policy and scope

AGENTS.md now directs agents to consult this library before duplicating attack-envelope, slot-voice or DELAY functionality, while retaining working toolkit audio unless a demonstrated Astal requirement justifies replacing a specific part. PLAN.md repeats that policy in the decisions and milestone 3 audio work; neither integration, library access nor new SCSP research is a prerequisite for other Astal work. The current post-load stall has not been diagnosed as an SCSP problem and this update does not change that.

The inspected C++17 library exposes `saturn_scsp::attack_envelope`, `saturn_scsp::slot_voice`, `saturn_scsp::delay` and umbrella `saturn_scsp::scsp`. These target names describe an available interface, not a new Astal build dependency. Decay/release and a general DSP are absent; slot voice takes caller-supplied envelope attenuation, and the DELAY executor rejects unsupported profiles. Keep Astal's driver, register/RAM policy and adapters in Astal. Any eventual integration needs its motivating failure, exact reviewed revision, provenance/notices, affected component checks and headless/muted Linux/Wine determinism plus file-only audio comparisons recorded separately.

The software's MIT notices do not override the owner's instruction to keep the repository and its contents private. No library source, test vectors, probes or captures were copied into Astal. THIRD_PARTY_NOTICES.md records the library as **optional and not integrated**. Existing milestone statuses and acceptance checks are unchanged. Verification for this task consists of repository/PR metadata, local commit/clean-tree inspection, documentation consistency and git diff checks; no component, sanitizer, cross-build or Astal runtime tests were rerun for these prose-only edits.


## 2026-11-21 — First-stage loading: CD selector partitions and retained endpoints

Investigation of the unchanged post-load PNGs found missing CD behavior, without changing game code, toolkit audio, graphics or timing. Initial selector readback tests failed against the old runtime because commands 43/45 had no implementation or ESEL completion. Keeping configuration per selector fixes that readback, but a 3,600-frame trial still stalled. Readback alone was insufficient.

The game then configures several FAD ranges, links their false outputs and plays a span covering multiple files. The old single global queue reported every sector in every partition; clearing one partition discarded all data. The replacement patch `tools/patches/satrecomp-cd-selector-readback.patch` retains command 40 acknowledgement and adds per-selector range/condition/mode readback, true-to-partition/false-to-filter routing, and partition-relative sector counts, transfers, deletion and reset in a shared 200-sector pool. FAD tags preserve order and payload identity when another partition is compacted or cleared. Full-pool deletion resumes the existing reader. Configuration and ownership serialize with the machine's CD state; old development savestates are not compatible with this changed state layout. Use fresh saves for verification.

Partition routing alone was also insufficient: a 9,000-frame probe still left mode 05/state 01/substate 01, with all sampled post-load pictures unchanged. The trace initially suggested a skipped early file, but transfer counts confirm all 64 sectors were consumed before the drive jumped to the stage program. Two later ranges were over 12,000 sectors farther on, so the old 3,600-frame test alone could not settle completion. The longer trial showed the reader continuing past every requested file with empty partitions.

The remaining demonstrated error was Play command 10's **FFFFFF end sentinel**. Astal establishes an absolute endpoint with a relative-length command, then seeks forward while retaining that endpoint. The runtime instead added 7FFFFF sectors to the new pickup position. Preserving the established endpoint releases this observed stall: the exploratory 9,000-frame run reaches mode 05/state 02/substate 01, and all 25 PNG samples at frames 1800–9000 differ. This is evidence of ongoing simulation/display changes; it does not establish correct artwork, controls, sound or a completed stage. That initial exploration still used interpreter fallbacks for newly reached code, which must be recorded and translated before acceptance.

Protocol sources consulted: [Sega CD Communication Interface / System Library manual](https://antime.kapsi.fi/sega/files/ST-162-062094.pdf), especially selector topology, partition storage and retained play positions; [Yabause developer command reference](https://wiki.yabause.org/index.php5?title=CDCommands) for register layouts and selector-complete IRQs. The implementation is independently authored. It handles the normalized Mode 1 payload path used here; **Mode 2/XA subheader routing, inverted range selection, track/index play and full drive/repeat behavior are not implemented or certified**. Stored subheader readback does not imply XA filtering support. This remains a bounded extension of the selected runtime, not a new Saturn emulator.

`tests/runtime_cd.cpp` uses an independently authored branch-to-self fixture and generated sector payloads; it contains no game or BIOS bytes. It checks selector isolation/readback, clean IRQ completion, mode/hard/selector resets, state restoration, chained routing, partition-relative offsets and sector information, get-and-delete payload retention, clearing another partition, shared capacity/pause/resume, cycle/disconnect handling and the retained-end sentinel. `tools/check_runtime.py` links this fixture against built core objects while excluding port and generated game objects. The final synthetic suite passes natively and under headless, muted Wine. All ten Python tooling tests pass. The consolidated CD patch applies cleanly to the pinned upstream files, reproduces the tested sources, and is recognized as already applied by setup's reverse-check path.

Evidence remains ignored under `work/astal/stall-cd-before/`, `stall-cd-after/`, `stall-cd-routed/`, `stall-routed-trace/`, `stall-cd-long/` and `stall-cd-end/`; unit logs are `work/astal/stall-routing-unit-final.log` and `stall-routing-unit-wine.log`. Temporary snapshot instrumentation was removed. All captures are lossless PNG; no visible or audible test applications were launched.

### Updated translated coverage after the CD fixes

Recording the 9,000-frame exploration and conservative static discovery expands the ignored database to **11,446 records at 11,339 unique addresses**. Generation emits 143,056 instructions, with no fused multi-block functions and no skipped records. These are database counts, not a percentage of game execution covered. Linux and MinGW-w64 builds link successfully.

The updated boot (3,600 frames), menu (1,800) and first-stage input probe (3,600) each pass the interpreter control, block-only control and three native replays. All sampled decoded PNGs and per-frame state hashes match; every translated run has zero interpreter fallbacks, single-stepped instructions and lifted routines, and the code-write audit passes.

| Movie | Frames | Compiled blocks per native run | Updated Linux report |
|---|---:|---:|---|
| boot.txt | 3,600 | 504,744,712 | work/astal/coverage-boot-slip5_tg/report.json |
| menu-start.txt | 1,800 | 218,973,713 | work/astal/coverage-menu-start-kxa8hdi_/report.json |
| gameplay-probe.txt | 3,600 | 438,657,151 | work/astal/coverage-gameplay-probe-o745ilfg/report.json |

The gameplay probe's interpreter endpoint is mode **05**, state **02**, substate **01**; its seven PNG samples from 1800 through 3600 are all distinct. Its normalized hash-log SHA-256 is `774b815c66220b85b3c7708f0b455cd7bcf10e5321834d24bed651297261aa23`. These reports supersede the earlier movie baselines for the current CD implementation. No unknown-CD-command warning remains in them. VDP2 composition warnings remain, including 655,152 unsupported colour-calculation lines in the first-stage probe; matching output is still not reference correctness or owner approval. Milestone 2 remains in progress because all-stage/boss/cutscene coverage is incomplete. Updated PNG inspection instructions are in docs/HUMAN_CHECKS.md.

The updated menu Wine run matches all 1,800 hashes and six PNGs, with 218,973,713 compiled blocks, zero fallbacks and a clear code-write audit: `work/astal/coverage-menu-start-ujovu292/report.json`.

The updated first-stage Wine run also passes against the new Linux/interpreter baseline: all **3,600 hashes and 12 PNG samples** match, **438,657,151 compiled blocks**, zero fallbacks/single steps/lifted routines, and a clear code-write audit (`work/astal/coverage-gameplay-probe-a77amxia/report.json`). This establishes translation/platform parity across the observed transition into state 02. It does not establish all-stage coverage or reference accuracy.

The updated boot Wine regression passes too: all 3,600 hashes and 12 PNG samples match the interpreter/Linux report, 504,744,712 compiled blocks and zero fallbacks, with a clear audit (`work/astal/coverage-boot-k8nd5rxg/report.json`). Thus all three currently recorded movie checks pass on both platforms after this CD change. Every run was headless/muted with fresh settings and backup storage; no original media was modified and no game-derived bytes, captures or generated code are staged.


## 2026-11-21 — Alternate-title selector as a coverage route

Verified the article's mode-switch location against the 3S resident program: **060b02a8** selects normal title mode 08, storing through the mode-word pointer. The current instruction is not the article's proposed replacement. No instruction bytes were patched. The test instead sets the verified mode word **060dbb82** to **0004** before frame 637, after the same opening-skip input has produced title mode 08/state 00. Both disc tracks remain read-only.

`tools/patches/satrecomp-coverage-writes.patch` adds the opt-in headless diagnostic `SATRECOMP_TEST_WRITES=FRAME:ADDRESS:VALUE,...`: decimal frames, hexadecimal high-work-RAM word addresses/values, applied through the CPU bus before a frame. It rejects odd addresses, non-RAM targets and oversized values; it is inactive when unset and refuses windowed operation. It does not install a player-facing extra or rewrite game routines. `tools/check_coverage.py --test-write 637:060DBB82:0004` applies the same write to interpreter, block-only, three native and Wine runs, records it in the report, checks its execution log and rejects a Wine reference with different writes. Forced-scene reports are separate from normal boot baselines. The bounded-write CLI checks pass, as do all 12 Python tooling tests.

The mode-04 route loads **TIT.BIN** at **06002000**: three distinct 64-byte spans at offsets 20/80/100 match the extracted file. Its code exposes GAME START, STAGE SELECT and PCM TEST. Letting it idle returns through mode 09; the first 1,800-frame no-confirm trial therefore ended at the soft-reset logo rather than remaining on the selector. Opening the title at frame 900, pressing Down at 1000 and Start at 1200 enters its selector. This uses the game's own input path, not a direct scene-table override.

TIT's selector has **25 choices**: the count is a longword at **06008a58**, two-character labels begin at **06008a1c**, and the chosen index is at **06008a5c**. These addresses belong to TIT's overlay/BSS and are reused after it exits. The selected round/stage words are **060dbb8a / 060dbb8c**, with the generated program name at **060dbb8e**. The title's result word **060dbb88** dispatches 0 to mode 06 (the selected-scene route), 1 to mode 09, and 2 to the normal mode-05 game path. Disassembly plus observed selected-overlay loading establishes this use of mode 06; it does not identify all other possible uses of that mode. Names are recorded in games/astal/src/addresses.h.

`tools/record_scenes.py` validates a complete selector RAM capture, reads its actual choices, generates input movies with Up/Down/Start timing under ignored work/, and records each choice headlessly/muted with fresh settings/backup, separate block databases, hashes, PNGs and periodic RAM snapshots. Parallel recordings do not share a writable block database. Final block sets must be unioned before translation. No scene table or other game-derived binary is copied into tracked source.

The initial three-scene calibration used prefix-only identification. R11 and R94 matched uniquely, but R19's first spans also matched R29/R39/R49; this was an identification ambiguity, not proof of a loading failure. The corrected recorder finds three nontrivial, disjoint 64-byte spans unique to each file among the 25 selector candidates. For those four shared-prefix programs, distinguishing spans lie much later in the loaded file and can include constant data rather than instructions. Reported offsets allow rechecking without publishing their bytes. The R19 capture matches its three identifying spans, and none of the other three candidates' identifying spans. A matching loaded overlay proves that file's presence, not a completed scene, normal-gameplay correctness or full branch coverage.

Diagnostics: SATRECOMP_PEEK reads **longwords** through the SH-2 bus; use aligned addresses (060dbb80, 060dbb84, 060dbb88, 060dbb8c) when logging these adjacent words. Reading at 060dbb8a aliases the aligned longword in this model and is not an independent observation of the requested round. Big-endian words read from dumped RAM are used for reported mode/state/stage values.


### Complete selector-entry recording batch

`work/astal/scenes-xetzlzbc/report.json` records all **25/25** selector choices, each for 3,600 frames, with its intended loaded file observed in the RAM snapshots. Twenty endpoints are mode 06/state 01/substate 01; five have returned to mode 08 by the end. These endpoint differences are recorded, not interpreted as proof of successful scene completion. No unknown-CD-command warning appears in the batch. Composition/colour-calculation correctness remains open. All inputs, file spans, RAM, PNGs and block databases remain ignored under work/.

The isolated recording databases were unioned with the existing database by **address and exact code bytes**, retaining multiple versions at one address. The union contains **69,342 block records at 51,322 addresses**. Conservative generation emits **936,843 instructions**, zero fused functions and zero skipped blocks. This is discovered/static coverage, not a percentage of game behavior covered. The expanded Linux/Windows builds and replay checks are separate from the initial mixed interpreter/translated recordings.

`tools/check_scenes.py` checks movies from a recording report. It verifies each movie's recorded SHA-256, copies only the input text into a fresh validation folder, and invokes the normal coverage checker for an interpreter control, a block-only control and three native runs. Optional `--wine --wine-prefix --native-reference` runs Wine comparisons serially against the native batch's per-scene reports. The same recorded probe writes are required throughout. Scene-entry parity does not establish a full stage playthrough or all normal-gameplay branches.

Reproduce the discovery batch with `python3 tools/record_scenes.py --selector-ram work/astal/stage-selector-menu/high.bin`. The selector RAM capture is produced by the tracked stage-select.txt movie with the mode-04 test write and a 1,400-frame run. To validate a rebuilt union: `python3 tools/check_scenes.py --recording-report work/astal/scenes-xetzlzbc/report.json`. Optional --scene arguments select named choices without repeating other checks. Do not run concurrent recordings against one writable block database; each recorder output is intentionally isolated.

The union has **13,267 addresses with multiple distinct byte records**; no pair at one address is merely a shorter/longer identical prefix. The generic program entry at 06002000 has only three byte variants, while later addresses have up to 15. This is why a shared entry stub cannot establish which scene file loaded. Code-write auditing and byte checks remain enabled in replay validation. The complete local patch set was also applied to a fresh archive of the pinned toolkit commit; every modified tracked source matched the active checkout exactly, and setup's reverse checks all passed.

With the diagnostic unset, a fresh 900-frame headless/muted boot matches every hash and all three sampled PNGs from the previous interpreter baseline (`work/astal/probe-default-boot/`). This check used the new port diagnostic with the previous generated block set while the expanded set compiled. A normal-boot native report was deliberately supplied to a forced-mode Wine request and rejected before launching Wine because its probe-write metadata differed.

The canonical selector-entry movies are `games/astal/movies/scenes/rXX.txt`, byte-identical to the verified recordings' authored input files. Replay one directly with the coverage checker, for example `python3 tools/check_coverage.py --disc 'versions/Astal (USA) (3S)/Astal (USA) (3S).cue' --movie games/astal/movies/scenes/r19.txt --frames 3600 --test-write 637:060DBB82:0004`. Their test-only mode write is required; omitting it produces a different path and must not be called a selector-scene check.


### Expanded build and native replay validation

Both expanded Linux and MinGW-w64 builds link successfully. A fresh default 900-frame boot using the expanded **69,342-block** build matches the previous interpreter baseline's 900 hashes and three decoded PNGs (`work/astal/scene-default-boot/`), with 115,606,227 compiled block runs, zero fallbacks and a clear code-write audit.

All **25/25** scene-entry movies pass the full Linux suite in `work/astal/scene-checks-ewddr54d/report.json`: 25 interpreter controls, 25 block-only controls and **three native replays per scene**, totaling **125 runs / 450,000 frames**. Each translated run has zero interpreter fallbacks, single steps or lifted routines, matches all 3,600 hashes and 12 PNG samples, and passes the code-write audit. Expected end modes also match the recording. The scene-specific reports are linked from the batch report.

Every scene's late samples change: 23 have seven distinct PNG samples from frames 1800 through 3600; R11 and R94 each have six distinct samples out of seven. This rules out the previously observed completely static sampled output for these probes, but does not identify the pictures or establish correct game behavior.

The first three completed native results were collected into a clearly scoped subset reference (`work/astal/scene-native-first3.json`) while the rest of the batch ran. R11, R12 and R13 also pass Wine comparisons in `work/astal/scene-checks-7yx6h0wa/report.json`, with matching full hashes and PNG samples, zero fallbacks and clear audits. The remaining Wine scene checks are recorded separately; do not mistake this initial three-scene subset for a full cross-platform pass.

The expanded build also passes fresh full native suites for the three normal-path movies: `work/astal/coverage-boot-upgkodlx/report.json` (3,600 frames), `work/astal/coverage-menu-start-n28342_k/report.json` (1,800), and `work/astal/coverage-gameplay-probe-ycaqv77_/report.json` (3,600). Every translated replay has zero fallbacks and a clear audit; their interpreter hash-log digests remain identical to the pre-expansion baselines.

The unconfirmed selector UI has its own 1,400-frame full native suite, `work/astal/coverage-stage-select-9h6uq7ma/report.json`: expected mode 04, 176,906,553 compiled blocks per translated run, zero fallbacks, matching hashes/four PNG samples and clear audits. The first UI command omitted the required mode write and correctly failed the end-mode assertion (mode 08); the corrected command includes --test-write. This UI-only path is distinct from confirming a scene choice.


### Completed Wine checkpoint

The already-running 25-scene Wine batch has now completed successfully: the first three pass in `work/astal/scene-checks-7yx6h0wa/report.json`, and the other 22 pass in `work/astal/scene-checks-b5e9od7m/report.json`. Together they cover **25/25** scene entries, each matching all 3,600 hashes and 12 PNG samples, with zero fallbacks and clear audits. All three already-queued normal-path Wine regressions also pass: boot in `work/astal/coverage-boot-2tbqcxsh/report.json`, menu in `work/astal/coverage-menu-start-6ihx1lvh/report.json`, and gameplay probe in `work/astal/coverage-gameplay-probe-a220ucr5/report.json`. No further Windows checks were added. The selector UI's Linux suite is complete; its separate Wine replay can wait for the milestone matrix.

### Windows validation cadence

The owner questioned the time spent on Windows verification. Full cross-builds and the entire Wine movie matrix were being run too frequently while coverage was still growing; this added turnaround without unlocking the next Linux investigation. AGENTS.md and PLAN.md now make Linux the routine development loop, with checkpoint Windows cross-builds/small silent smoke tests and targeted tests for platform-specific changes. Full cross-platform movie parity remains a milestone acceptance requirement and is also appropriate when investigating a demonstrated platform/parity issue. Do not repeat the full Wine matrix for each new discovery.

## 2026-11-21 — Intro/system overlays, attract cycle, and extended R11 coverage (Linux)

### Verified 10-mode dispatch and overlay loaders (`A0SYS.BIN`, 3S)

Disassembly of `A0SYS.BIN` around `060b096c` (`braf` dispatch table for modes `00` through `09`) and `060b16c4` (mode `05` handler) confirms the resident mode handlers and dynamic overlays loaded at `06002000`:

- Mode `00` (`060b0060`): initial boot / loading.
- Mode `01` (`060b0070`): loads `LOG.BIN` (alternate Sega logo), then transitions to mode `03` (`BPT.BIN`).
- Mode `02` (`060b024c`): loads `APT.BIN` (opening animation). An unpressed 9,000-frame probe (`work/astal/probe-intro/`) stays in mode `02` with `APT.BIN` resident and five distinct nonblack PNG samples, executing 1,284,070,868 compiled blocks with zero fallbacks.
- Mode `03` (`060b02f0`): loads `BPT.BIN` (anime intro video) and sets next-attract word `060dbbc8` to `0007` when returning to mode `08`.
- Mode `04` (`060b0392`): loads `TIT.BIN` (unused alternate title screen / stage selector).
- Mode `05` (`060b05e0` -> `060b16c4`): normal gameplay; state `0x0d` (`060b2320`) loads `CPT.BIN`.
- Mode `06` (`060b05ea`): selected-scene route from `TIT.BIN`.
- Mode `07` (`060b076c`): auto demo (loads `R11.BIN` and runs scripted gameplay before returning to mode `08`).
- Mode `08` (`060b045c`): normal title screen; idling cycles through mode `09` into mode `03` (`BPT.BIN`), and after returning to mode `08` cycles through mode `09` into mode `07` (auto demo).
- Mode `09` (`060b0108`): soft-reset / attract-cycle Sega logo.

These verified resident addresses are named in `games/astal/src/addresses.h` (addresses and descriptive names only, no game bytes).

### SCU DSP static scan (3S `.BIN` files)

A static 32-bit literal scan across all `.BIN` files extracted from `Astal (USA) (3S)` (`work/disc/3S/*.BIN`) found **zero** references to SCU DSP register addresses (`05fe0080`–`05fe008c` / `25fe0080`–`25fe008c`). The only SCU base literals (`05fe0000` / `25fe0000` in `A0SYS.BIN` and `SUBTITLE.BIN`) belong to Sega's SBL SCU DMA library (`060e7900`–`060e7d60`, referencing `25fe0000`/`25fe0004`/`25fe0008`). This is a static literal scan, not a runtime proof against dynamically computed offsets, so SCU DSP non-use remains a strong observation rather than a closed hardware audit.

### Expanded block database and Linux parity suites

Added `tools/union_blocks.py` (with unit tests in `tools/test_union_blocks.py`) to union isolated recording databases strictly by `(address, exact code bytes)` while preserving distinct versions at shared addresses. All 14 Python unit tests pass.

Unioning the handoff database (`69,342` records, `work/astal/blocks-handoff-2026-11-21.txt`, preserved untouched) with the isolated recordings (`probe-intro`, `probe-mode01`, `probe-mode03`, `probe-cpt`, `probe-mode07`, `probe-mode09`, `probe-title-idle`, `probe-attract`, `probe-options`, `probe-r11-play`) yields **73,219 records (+3,877 new) at 53,740 addresses**, with **14,208 addresses carrying multiple distinct code versions** (`work/astal/blocks.txt`, SHA-256 `582a642a7b01d94eaf53e9e56e0bb92117cf315bb93e8afc74b678b510468bee`). Conservative generation (`--max-function-blocks 1`) emits **984,804 instructions** across 184 files, zero fused functions and zero skipped blocks. The expanded Linux binary links cleanly.

All seven newly added movies plus a `gameplay-probe.txt` regression pass full Linux `tools/check_coverage.py` suites (interpreter control, block-only control, and three native replays each; 40 runs / 147,000 frames total) with **zero interpreter fallbacks, zero single-stepped instructions, zero lifted routines**, exact per-frame hash and decoded PNG matches, clear code-write audits, and no unknown-CD-command warnings:

| Movie | Frames | Test writes | End mode | Compiled blocks / native run | Hash-log SHA-256 | Linux report |
|---|---:|---|---:|---:|---|---|
| `attract-cycle.txt` | 6,600 | none | `07` | 803,805,518 | `4ba93292e631a490050a74b1f5933b11c28b82da324c3af6b2daa941d1bf0e84` | `work/astal/coverage-attract-cycle-kjekciwu/report.json` |
| `options-probe.txt` | 2,400 | none | `09` | 286,200,166 | `361f0a3ffa1125bdb5a0a253534f95e17d39b45b091b111c916cfd7724e9a3c3` | `work/astal/coverage-options-probe-ey4ggv09/report.json` |
| `gameplay-extended.txt` | 5,400 | none | `05` | 660,889,059 | `31f7ce9cd83f481e750265729d0fb1c87876a89bf16ed0661326130527e77bd1` | `work/astal/coverage-gameplay-extended-z1ny1o4e/report.json` |
| `gameplay-probe.txt` (regression) | 3,600 | none | `05` | 438,657,151 | `774b815c66220b85b3c7708f0b455cd7bcf10e5321834d24bed651297261aa23` | `work/astal/coverage-gameplay-probe-ka4yw1kh/report.json` |
| `mode01-logo.txt` | 1,800 | `637:060DBB82:0001` | `03` | 229,037,162 | `05258fae70b0abf0170af2104651506589e949569fe9da3df4fa163a0e68813a` | `work/astal/coverage-mode01-logo-067r5fxr/report.json` |
| `mode03-bpt.txt` | 3,600 | `637:060DBB82:0003` | `03` | 509,578,774 | `a84087177ff69fae950b0c28cf2467bdf80843f6adcee90200bc2ac453c92b9d` | `work/astal/coverage-mode03-bpt-zzgvt9_f/report.json` |
| `mode05-cpt.txt` | 2,400 | `637:060DBB82:0005,637:060DBB84:000D,637:060DBB86:0000` | `05` | 335,940,649 | `2c5300bba578040fcaf728176f0cf70b62fb7f0bfb2a460aa9418dbb34408ec2` | `work/astal/coverage-mode05-cpt-_qzwivh7/report.json` |
| `mode07-autodemo.txt` | 3,600 | `637:060DBB82:0007` | `08` | 438,729,228 | `bf2d1ac1d28c91a01025ec42bb7f64345908b2d738a8d7aa3c1da45a9df670f8` | `work/astal/coverage-mode07-autodemo-j4845vt2/report.json` |

`gameplay-probe.txt` retains the exact pre-expansion hash-log SHA-256 (`774b815c66220b85b3c7708f0b455cd7bcf10e5321834d24bed651297261aa23`). Overlay loading (`LOG.BIN`, `APT.BIN`, `BPT.BIN`, `CPT.BIN`, `R11.BIN`) was verified in RAM traces using three unique 64-byte spans per overlay. VDP2 colour-calculation composition warnings remain across these runs. Windows cross-build and Wine checks for these newly added movies are deferred per the Linux-first cadence. Full-stage playthroughs, extended post-load inputs on the remaining 24 selector scenes, and reference visual/audio correctness remain open.

## 2026-11-21 (cont.) — Core `A0SYS.BIN` naming, `R94.BIN` Options/Secret Mode/Stage Select, and 2P Bird Mode (Linux)

### Verified `A0SYS.BIN` subsystem addresses & `IP.BIN` blocks (`games/astal/src/addresses.h`)

Disassembly of `work/disc/3S/A0SYS.BIN` (base `0x060b0000`) verified the remaining Milestone 2 resident subsystem addresses (recorded in `games/astal/src/addresses.h` without game bytes):
- **Pad read & controller RAM**: `kPadRead` (`0x060b804c`, called every frame from `kMainFrameTail` `0x060b09c4`) calls SBL `PER_GetPer` (`0x060dfd98`) and repeat helper `0x060b835a`, populating P1/P2 remapped & raw held/edge words at `0x060cf588`–`0x060cf59a`.
- **File load**: SBL `GFS_NameToId`/`Open`/`Close`/`GetFileSize`/`Load`/`Fread` (`0x060e8008`–`0x060e8454`) load `*PT.BIN` and `SUBTITLE.BIN` to `0x06002000`; `kStageAssetLoader` (`0x060b1288`) indexes stage table `0x060c2830` and queues SBL `STM_*` transfers for `R*.BIN` and stage assets.
- **Sound commands**: `kSoundQueueEnqueue` (`0x060b91c0`) pushes 16-byte packets to an 8-slot ring buffer at `0x060dba7c`; `kSoundQueueFlush` (`0x060b92d0`, called every frame from `kMainFrameTail`) drains to SCSP RAM command slots at `0x25a00700` and reads status from `0x25a00780`; `kSoundDirectCommand` is at `0x060b997c`.
- **Scroll setup (VDP2)**: SBL `SCL_Vdp2Init`/`Open`/`Close`/`SetPosition` (`0x060e19bc`, `0x060e30f8`, `0x060e310c`, `0x060e3128`) and game wrappers `0x060bdeaa` (`RAMCTL`), `0x060bdee0` (enable), `0x060bdf2c` (blank), `0x060bdf5c` (reset scroll/line registers).
- **Sprite list build (VDP1)**: SBL `SPR_2Initial`/`SetChar`/`OpenCommand`/`SetSprite` (`0x060e0dd8`, `0x060e0e74`, `0x060e0ffa`, `0x060e1110`) and SCU-DMA VDP1 upload `kVdp1DmaUpload` (`0x060bad60`).
- **Object pool & update**: `kObjectPoolInit` (`0x060baf70`), `kObjectAlloc` (`0x060bafb8`), and `kObjectUpdateLoop` (`0x060baf08`) manage the 255-slot × 128-byte doubly-linked object pool at `0x060c74f4`, invoked per-frame by overlays.
- **Unmatched `0x06002e00`/`0x06002e20`/`0x06002e40` blocks**: Verified to come from raw **`IP.BIN`** (Track 1 system area, sectors 0..15, offsets `0x0e00`, `0x0e20`, `0x0e40`), which the BIOS loads at boot to `0x06002000` and enters at `0x06002e00` before `A0SYS.BIN` (`0x060b0000`) takes over; later overlays overwrite those RAM addresses.

### `R94.BIN` Options/Secret Mode/Stage Select & `R11.BIN` 2P Bird Mode coverage

- Replaced `games/astal/movies/options-probe.txt` (which previously timed out to mode `09` without entering Options) with a 3,600-frame normal-boot movie that enters `OPTIONS`, exercises `CONTROLS` (1P/2P control types), `STEREO/MONO`, SE Sound Test, BGM/Voice Sound Test, Difficulty, Lives, enters the P2 `SECRET MODE` button sequence (`0x0603e57c`), exits Options, enters the P1 `STAGE SELECT` button sequence (`0x0603eed4`), and navigates `STAGE SELECT` (`0x06026414`) before starting mode `05`. Verified in `work/astal/probe-options-v2/` (452 newly discovered blocks, including `0x06023cde` Secret Mode unlock, `0x060266fa` Stage Select unlock, 140 Options blocks, 57 Controls blocks, and 31 Stage Select blocks).
- Added `games/astal/movies/gameplay-2p-bird.txt` (4,200 frames, normal mode-05 `R11.BIN` entry) exercising P1 movement/combat alongside active P2 bird-mode inputs (`0x0400` take off/land, `0x8000`/`4000`/`1000`/`2000` flight, `0x0100` attack, `0x0200` high-speed flight, `0x0010` Z) and a pause/unpause cycle. Verified in `work/astal/probe-2p-bird/` (35 newly discovered blocks, including `0x0603e970` 2P active switch and `0x06017f66` 2P flight).
- Unioned `work/astal/probe-options-v2/blocks.txt` and `work/astal/probe-2p-bird/blocks.txt` into `work/astal/blocks.txt` (preserving `work/astal/blocks-handoff-2026-11-21.txt` untouched): **73,810 records (+591 new) at 54,111 addresses**, with **14,381 multi-version addresses** (SHA-256 `65e78dd5d9370adbe3b32b9f3a432d42369e83189b223706a1f1050916a2b5b2`). Conservative generation (`--max-function-blocks 1`) emits **990,862 instructions** across 185 files, zero fused functions, zero skipped blocks.
- Full Linux `tools/check_coverage.py` parity suites (interpreter, block-only, and 3 native replays each; 15 runs total) pass with zero interpreter fallbacks, zero single-stepped instructions, zero lifted routines, clear code-write audits, and zero unknown CD commands:
  - `options-probe.txt` (3,600f, no test writes, end mode `05`, `435,263,199` compiled blocks, hash-log SHA-256 `0c969570e7f17baf970ff78d3d4f328baf028c5b19e703dfac63ffbc838f0527`): `work/astal/coverage-options-probe-_w84g25k/report.json`.
  - `gameplay-2p-bird.txt` (4,200f, no test writes, end mode `05`, `517,061,601` compiled blocks, hash-log SHA-256 `6a30486d899ad05f1b735fa05641cad0a85cedf110ef132f26571e41fa100656`): `work/astal/coverage-gameplay-2p-bird-ci0qkz9p/report.json`.
  - `gameplay-probe.txt` regression (3,600f, no test writes, end mode `05`, `438,657,151` compiled blocks, unchanged hash-log SHA-256 `774b815c66220b85b3c7708f0b455cd7bcf10e5321834d24bed651297261aa23`): `work/astal/coverage-gameplay-probe-tu9gt6fh/report.json`.

### Post-load boss & action-stage gameplay coverage (`scenes-play/`, 8 scenes on Linux)

Added 8 deterministic 5,400-frame post-load gameplay/combat/2P-bird/pause movies under `games/astal/movies/scenes-play/` (keeping `games/astal/movies/scenes/r*.txt` untouched; all require `--test-write 637:060DBB82:0004`): all 5 boss rounds (`r14`, `r23`, `r43`, `r53`, `r64`) and 3 representative action stages (`r22`, `r31`, `r41`).

Unioning the 8 isolated recordings (`work/astal/probe-scenes-play/<scene>/blocks.txt`) into `work/astal/blocks.txt` yields **79,762 records (+5,952 new) at 58,259 addresses**, with **15,779 multi-version addresses** (SHA-256 `e4d2d1f53c2f41ae0fc85d0d63103c9aa3500c6f097c60d7dd3201309f641851`). Conservative generation (`--max-function-blocks 1`) emits **1,080,540 instructions** across 200 files, zero fused functions, zero skipped blocks.

All 8 `scenes-play` movies pass full Linux `tools/check_coverage.py` parity suites (interpreter, block-only, and 3 native replays each; 40 runs / 216,000 frames total) with zero interpreter fallbacks, zero single-stepped instructions, zero lifted routines, exact hash and PNG matches, clear code-write audits, and zero unknown CD commands:

| Movie | Frames | New blocks found | End mode | Compiled blocks / native run | Hash-log SHA-256 | Linux report |
|---|---:|---:|---:|---:|---|---|
| `scenes-play/r14.txt` | 5,400 | +821 | `06` | 662,787,909 | `e5ee256dc72f54f9a0cc15200e4f703eae41e27cdc8abe71a2d5fea648162484` | `work/astal/coverage-r14-05j9ylv3/report.json` |
| `scenes-play/r23.txt` | 5,400 | +190 | `05` | 651,896,697 | `a6f965749db782ad2df69e7f8e701e94831058d2c6d40759d9cc6e33f0226b0f` | `work/astal/coverage-r23-bl9266w2/report.json` |
| `scenes-play/r43.txt` | 5,400 | +372 | `09` | 645,803,727 | `337d4941ddd36f2e22c4fe0c0714d499114faad073c1be1295613ea39b24d864` | `work/astal/coverage-r43-zs088nph/report.json` |
| `scenes-play/r53.txt` | 5,400 | +518 | `08` | 649,469,150 | `bcc82e652e34bdcf153384658a1c1f4917eeeeb10a4123cdcf8ba33bdc308afb` | `work/astal/coverage-r53-fdd16snw/report.json` |
| `scenes-play/r64.txt` | 5,400 | +635 | `09` | 636,952,524 | `8032078bb9971c3439106b40b3cf2fb6322144e71b8c2693ea3aca593ad5d948` | `work/astal/coverage-r64-4sbwcdhv/report.json` |
| `scenes-play/r22.txt` | 5,400 | +549 | `09` | 656,033,030 | `4f3cf6aa5a57e8d0253116dfc10d3a657d63f46013ccccb32ffdec7ea6461516` | `work/astal/coverage-r22-iqh25ykg/report.json` |
| `scenes-play/r31.txt` | 5,400 | +199 | `05` | 647,875,375 | `a3571ca22857da3da570f0a9c367b9f674cf8148a76014fa0420847acd28a4bc` | `work/astal/coverage-r31-4x9u3mmq/report.json` |
| `scenes-play/r41.txt` | 5,400 | +1162 | `08` | 657,624,389 | `65d9beef81ccf3751e81fe0457462cb386284f2406064560e1def18f22b814cc` | `work/astal/coverage-r41-nnf0qc2o/report.json` |

Note: `r22`, `r43`, `r53`, `r64`, `r41` transition to mode `08`/`09` after stage/boss timeout or player death during the 5,400-frame script; `r14` remains in mode `06` for all 3,300 post-load frames; `r23` and `r31` exit `mode 06` to `mode 08` (Title Screen `R94.BIN`) by `f~2700` (~500 active frames in-scene) before the `3600`/`3680` Start presses inadvertently launch `mode 05` (`R11.BIN`). Remaining post-load action stages (`r12`, `r13`, `r21`, `r24`, `r33`, `r42`, `r51`) and checkpoint Windows/Wine validation for the expanded database remain open.

### Review cleanup & Windows/Wine smoke checkpoint

- **`games/astal/src/addresses.h`**: Corrected the 32-bit big-endian longword widths for `kSecretModeFlag`, `kStereoModeLong` (`0x060dbbd4`), `kDifficultyLong` (`0x060dbbe0`), `kLivesSettingLong` (`0x060dbbe4`), and `kStageSelectUnlockedFlag` (`0x060dbcb8`), and noted that SBL API names (`kPer*`, `kGfs*`, `kScl*`, `kSpr2*`) are inferred from call/register patterns rather than debug symbols.
- **Fixed `games/astal/movies/options-probe.txt` Stage Select entry**: Removed the extra Down press after unlocking P1 Stage Select (`2970 2000`) so `2940 2000` moves cursor `1 (OPTIONS) -> 2 (STAGE SELECT)` rather than wrapping to `0 (GAME START)`. Verified via `work/astal/probe-options-v3/trace.bin` (`mode=0008`, `title_res=0000`, `sec32=1`, `stgsel32=1` across `f=2900..3600`, `0` new blocks needed) and full Linux `check_coverage.py --expect-mode 8` (`427,273,326` compiled blocks, `0` fallbacks, hash-log SHA-256 `da874c4e850737850289c6f9c5c637f8741dd7e3d9e9f952aa4f5b3ac78d0b07`, report `work/astal/coverage-options-probe-z8jhe6u1/report.json`).
- **Windows cross-build & Wine smoke checkpoint**: Cross-built `build/astal-windows/astal.exe` (156 MB, 79,762 blocks) against pre-installed `work/deps/{SDL-windows,zlib-windows}` (note: `tools/build_windows.sh` fails in this checkout unless `third_party/eval/{SDL,zlib}` are present or the script reuses `work/deps/`). Wine `--wine-reference` smoke tests passed on `options-probe.txt` (pre-cleanup 3,600f, `work/astal/coverage-options-probe-h5xmph_1/report.json`) and `scenes-play/r14.txt` (5,400f, `work/astal/coverage-r14-t_8gfcax/report.json`) with zero fallbacks and exact Linux/Wine hash and PNG parity.

### Remaining 7 action stages (`r12, r13, r21, r24, r33, r42, r51`), `r23`/`r31` non-Start refinement, and `gameplay-2p-bird.txt` (Linux)

Added post-load gameplay/combat/2P-bird movies (without `0800` Start presses, so scene exits cannot launch `mode 05`) for the remaining 7 action stages (`r12`, `r13`, `r21`, `r24`, `r33`, `r42`, `r51`), updated `scenes-play/r23.txt` and `scenes-play/r31.txt` to remove the Start presses, and extended `games/astal/movies/gameplay-2p-bird.txt` to 4,800 frames.

Unioning the 10 isolated recordings (`work/astal/probe-scenes-play-2/*/blocks.txt`) into `work/astal/blocks.txt` yields **89,347 records (+9,585 new) at 63,467 addresses**, with **18,897 multi-version addresses** (SHA-256 `3703f10c49ae33085b415abc16fae57ae3644e5dcc3a74baa7787d0917beefce`). Conservative generation (`--max-function-blocks 1`) emits **1,222,896 instructions** across 224 files, zero fused functions, zero skipped blocks.

All 10 movies pass full Linux `tools/check_coverage.py` parity suites (50 runs / 267,000 frames total) with zero interpreter fallbacks, zero single-stepped instructions, zero lifted routines, exact hash/PNG matches, clear code-write audits, and zero unknown CD commands:

| Movie | Frames | New blocks found | Verified `mode 06` span | End mode | Compiled blocks / native run | Hash-log SHA-256 | Linux report |
|---|---:|---:|---|---:|---:|---|---|
| `scenes-play/r12.txt` | 5,400 | +1184 | `1800..4800` | `08` | 608,261,894 | `05d81dd8e82cdc75d104b664ce678232c75c221432cbd59c2a009cb85d34df01` | `work/astal/coverage-r12-_w9w2u6u/report.json` |
| `scenes-play/r13.txt` | 5,400 | +679 | `1800..2700` | `03` | 654,959,175 | `8b90c10da11584302d5544ba3f6920be47cfc8e706399102da7b4617530349ce` | `work/astal/coverage-r13-27x5x14y/report.json` |
| `scenes-play/r21.txt` | 5,400 | +874 | `1800..3900` | `09` | 639,227,267 | `f5fde841f3c7bb339d626b6b357243aad080c236318aeb759c4c7867b1abef49` | `work/astal/coverage-r21-_vwevj6b/report.json` |
| `scenes-play/r24.txt` | 5,400 | +561 | `1800..3000` | `09` | 649,473,972 | `da4209cf2030d3988a290e2943b318efead2233853f5158a30b9ffdeba317e12` | `work/astal/coverage-r24-he8kzufe/report.json` |
| `scenes-play/r33.txt` | 5,400 | +541 | `1800..5400` | `06` | 624,789,783 | `159f0edfaa24c5d72cde74b1793bbace3692c7bf6608560389978f5d85116c96` | `work/astal/coverage-r33-6kvbqhx5/report.json` |
| `scenes-play/r42.txt` | 5,400 | +911 | `1800..4200` | `08` | 653,259,512 | `731b0d401d32e3074f435006f40ea6e0f1ab1ea037c00002867bbe3b24acf511` | `work/astal/coverage-r42-84qvumf9/report.json` |
| `scenes-play/r51.txt` | 5,400 | +918 | `1800..3900` | `08` | 655,959,960 | `49ac65ab40b4d725749827ee81ff6658cb40faf8941c81c696f4827f31146741` | `work/astal/coverage-r51-7gd_ty1x/report.json` |
| `scenes-play/r23.txt` | 5,400 | +305 | `1800..2700` | `09` | 638,615,673 | `372de2fe1b602fcaee47178810dc0430700ec7813d45e8f97c8082d77e2d693e` | `work/astal/coverage-r23-exniaip3/report.json` |
| `scenes-play/r31.txt` | 5,400 | +324 | `1800..2700` | `09` | 632,285,088 | `1b87312fcc01e9d01fca4df3a82826c672bd13c40ca6d38137dcae1a966da6c8` | `work/astal/coverage-r31-s31bqdbg/report.json` |
| `gameplay-2p-bird.txt` | 4,800 | +0 | `mode 05` | `05` | 588,986,292 | `23f8399744ebb2f13c3a7f8a09af1a22ea378c4566e4b7e8d8d6380f7d101596` | `work/astal/coverage-gameplay-2p-bird-f2lyhoas/report.json` |

All 11 action stages and all 5 boss rounds now have post-load Linux parity coverage under `games/astal/movies/scenes-play/`.

### Final `89,347`-block Windows cross-build & Wine `--wine-reference` validation (23/23 suites)

Rebuilt `build/astal-windows/astal.exe` (177 MB, `89,347` blocks across `224` generated files) with MinGW-w64 against `work/deps/{SDL-windows,zlib-windows}` and validated all 23 new/updated movies under Wine (`--wine-reference` against each saved Linux report, using matching `--shot-every` intervals, zero interpreter fallbacks, zero single-stepped instructions, zero lifted routines, clear code-write audits, and exact per-frame hash and PNG matches):

| Movie | Frames | Wine `--wine-reference` report |
|---|---:|---|
| `attract-cycle.txt` | 6,600 | `work/astal/coverage-attract-cycle-0j67j_t1/report.json` |
| `gameplay-extended.txt` | 5,400 | `work/astal/coverage-gameplay-extended-jpy91crs/report.json` |
| `mode01-logo.txt` | 1,800 | `work/astal/coverage-mode01-logo-k7en8a8x/report.json` |
| `mode03-bpt.txt` | 3,600 | `work/astal/coverage-mode03-bpt-yfigp_x8/report.json` |
| `mode05-cpt.txt` | 2,400 | `work/astal/coverage-mode05-cpt-bjb5j_0r/report.json` |
| `mode07-autodemo.txt` | 3,600 | `work/astal/coverage-mode07-autodemo-ulw720x0/report.json` |
| `options-probe.txt` | 3,600 | `work/astal/coverage-options-probe-6xhh1xf4/report.json` |
| `gameplay-2p-bird.txt` | 4,800 | `work/astal/coverage-gameplay-2p-bird-71ptd48n/report.json` |
| `scenes-play/r14.txt` | 5,400 | `work/astal/coverage-r14-kjv6fxe3/report.json` |
| `scenes-play/r23.txt` | 5,400 | `work/astal/coverage-r23-bz_vr2p5/report.json` |
| `scenes-play/r43.txt` | 5,400 | `work/astal/coverage-r43-u56jr1ip/report.json` |
| `scenes-play/r53.txt` | 5,400 | `work/astal/coverage-r53-dfcfvwlh/report.json` |
| `scenes-play/r64.txt` | 5,400 | `work/astal/coverage-r64-ebtoql6q/report.json` |
| `scenes-play/r22.txt` | 5,400 | `work/astal/coverage-r22-mf2y6xvr/report.json` |
| `scenes-play/r31.txt` | 5,400 | `work/astal/coverage-r31-hptlxidc/report.json` |
| `scenes-play/r41.txt` | 5,400 | `work/astal/coverage-r41-o0d3x1i5/report.json` |
| `scenes-play/r12.txt` | 5,400 | `work/astal/coverage-r12-y580_tbe/report.json` |
| `scenes-play/r13.txt` | 5,400 | `work/astal/coverage-r13-r83687vg/report.json` |
| `scenes-play/r21.txt` | 5,400 | `work/astal/coverage-r21-csn4n7xr/report.json` |
| `scenes-play/r24.txt` | 5,400 | `work/astal/coverage-r24-wont76bz/report.json` |
| `scenes-play/r33.txt` | 5,400 | `work/astal/coverage-r33-limoh__d/report.json` |
| `scenes-play/r42.txt` | 5,400 | `work/astal/coverage-r42-yg6lkiv2/report.json` |
| `scenes-play/r51.txt` | 5,400 | `work/astal/coverage-r51-c644b9zd/report.json` |

### Harness hardening & final `stage-select.txt` Wine parity (52/52 movies — Milestone 2 done)

- **`tools/check_coverage.py`** & **`tools/test_check_coverage.py`**:
  - Added `collect_warnings(log)` to capture `sound CPU:`, `CPU: illegal instruction`, `video: RBG0:`, `video: NBG`, `video: sprites (framebuffer rotation)`, and `satrecomp: the CD drive did not get ready` alongside existing CD/video warnings.
  - Added `infer_shot_every(pictures)` so `--wine-reference` automatically matches the reference report's screenshot interval when `--shot-every` is omitted, and automatically sets `WINEDLLPATH` when `wine` lives next to `x86_64-unix`/`x86_64-windows` (all 16 Python unit tests pass).
- **`tools/build_windows.sh`**: Updated to reuse prebuilt `work/deps/SDL-windows` and `work/deps/zlib-windows` when `third_party/eval/{SDL,zlib}` are absent; verified `ASTAL_MINGW_ROOT="$PWD/work/deps/mingw/usr" sh tools/build_windows.sh` exits 0 cleanly.
- **`stage-select.txt` Wine parity**: Passed `--wine-reference` against `/home/buheshma/Development/Astal/work/astal/coverage-stage-select-9h6uq7ma/report.json` (`1,400` frames, `--test-write 637:060DBB82:0004 --expect-mode 4`, `176,906,553` compiled blocks, `0` fallbacks, exact hashes/PNGs; report `work/astal/coverage-stage-select-cgcjmpmw/report.json`). All **52/52** movies in `games/astal/movies/` now pass Linux and Wine parity, completing Milestone 2.

## 2026-11-22 — Milestone 3 kickoff: `tools/pngdiff.py`

- Added `tools/pngdiff.py` (with unit tests in `tools/test_pngdiff.py`) to perform pixel-exact RGBA PNG comparisons (`diff_pixels`, `diff_percent`, `max_channel_delta`, `mean_abs_delta`, `bbox`, and optional lossless `.png` diff visualization).
- Verified `19/19` Python unit tests pass and smoke-tested `tools/pngdiff.py` against `options-probe` Linux vs Wine `frame-001800.png` (`MATCH 320x224`, exit `0`) and `frame-001500.png` vs `frame-001800.png` (`DIFF`, exit `1`).
- `mednafen` and `ymir` are not installed in this environment; logged the reference-capture prerequisite in `docs/HUMAN_CHECKS.md`.

### Owner boot artwork observation & reference emulator setup (Ymir + Mednafen)

- **Boot artwork vs Sega logo**: The owner inspected the boot captures and reported seeing opening artwork rather than a Sega logo. Tracing `boot.txt` (`work/astal/review-boot-trace/trace.bin`, frames `60..900`) confirms that satrecomp's default HLE BIOS skips the Saturn BIOS Sega-logo sequence and `A0SYS.BIN` transitions from `mode 00` to `mode 02` (`APT.BIN` opening artwork) by frame `240`; Astal's own Sega logo screens are `mode 09` (`R91.BIN`) and `mode 01` (`LOG.BIN`).
- **Reference emulators**: Added `/emulator/` to `.gitignore` for the owner-provided Ymir (`emulator/ymir-linux-x86_64-AVX2-v0.4.1/`); verified the US Saturn BIOS path referenced in `Ymir.toml` (`/mnt/guru/sf3-private/recovery/bios/Sega Saturn BIOS (USA).bin`) is readable. Downloaded and unpacked Mednafen `1.32.1` (`mednafen`, `libvorbisidec1`, `libtrio2`) into `work/deps/mednafen/` and verified headless `--help` execution (`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`).

### Safeguarded Mednafen capture (`tools/capture_mednafen.py`) & `tools/audiodiff.py`

- **Oversized recording root cause & fix**: Unconstrained Mednafen `-qtrecord -qtrecord.vcodec raw` recorded Saturn at `10560x480` uncompressed (~15.2 MB/frame), reaching 10.4 GB and exhausting disk space. Added `tools/capture_mednafen.py` (with unit tests in `tools/test_capture_mednafen.py`) enforcing:
  - Pre-flight disk-space floor (`--min-free-mb`, default `2048` MiB)
  - Strict codec allowlist (`cscd` or `png` only; `raw` rejected)
  - Live watchdog polling every `0.2s` for `--seconds`, `--max-mb` (default `128` MiB), and disk floor
  - Automatic lossless PNG extraction via `ffmpeg` (`scale=320:224:flags=neighbor` when needed) followed by deletion of `video.mov`
- **Audio comparison (`tools/audiodiff.py`, `tools/test_audiodiff.py`)**: Compares `.wav` and raw `s16le` `.pcm` (`SATRECOMP_AUDIO_DUMP`) files (`frames`, `rms`, `peak`, `first_nonzero_frame`, `max_sample_delta`, `rms_diff`, `correlation`). All **24/24** Python unit tests pass.
- **First Mednafen-vs-Astal boot reference capture**:
  - Mednafen (`work/astal/m3-ref-mednafen-boot/capture.json`): `cscd` codec, `20.6s`, `peak_mov_bytes=61,284,378` (58.4 MiB, deleted after extraction), `audio.wav` `1,009,115` frames (`22.8824s`, `rms=0.023165`, `peak=0.399384`, `first_nz=77191`), `23` extracted PNGs (`sec-003..014` BIOS logo/copyright, `sec-021..023` `APT.BIN` opening artwork).
  - Astal (`work/astal/m3-astal-boot-audio/boot.pcm`): `664,016` frames (`15.0571s`, `rms=0.019543`, `peak=0.158447`, `first_nz=240056`).
  - Nearest 1-fps opening-artwork comparison (`frame-000720.png` vs `sec-023.png`): `mean_abs_delta=20.128582`, `max_delta=248` (reflecting 1-fps phase offset, `682x448 -> 320x224` Mednafen downscale, and missing VDP2 colour calculation in `satrecomp`).

### VDP2 software colour calculation (`tools/patches/satrecomp-vdp2-color-calc.patch`)

- Added `tools/patches/satrecomp-vdp2-color-calc.patch` (reverse-check verified on `third_party/eval/satrecomp`), decoding VDP2 `CCRSA..CCRSD` (`0x100..0x106`), `CCRNA/B/R/LB` (`0x108..0x10E`), `SPCTL` `SPCCN`/`SPCCCS` (`0xE0` bits 8..13), and `CCCTL` `CCMD`/`CCRTMD`/`EXCCEN`/`BOKEN` (`0xEC` bits 8..10, 15) in `video/regs.{h,cpp}`, tracking sprite CC ratio index + RGB flag and second-highest priority pixel in `video/renderer.{h,cpp}`, and performing integer ratio (`(top * (32 - r) + sec * r) >> 5`) and additive (`min(255, top + sec)`) blending in `ComposeLine`.
- Linux `tools/check_coverage.py` suites pass with **zero** `video: composition (colour calculation)` warnings (down from `133,041` on `boot`, `468,499` on `options-probe`, `655,152` on `gameplay-probe`), `0` fallbacks, and exact interpreter/blocks/native-1..3 parity:
  - `boot.txt` (900f, unchanged `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`): `work/astal/coverage-boot-swrf3jsk/report.json`.
  - `options-probe.txt` (3,600f, `--expect-mode 8`, `hash_log_sha256=78d406f552c3664c214a65e2fdc4f185fbc8110c56160701a348a08087376a17`): `work/astal/coverage-options-probe-kjuszx6_/report.json`.
  - `gameplay-probe.txt` (3,600f, `hash_log_sha256=0863fb587211cb87a0e9cf938b03409c772b8d8973c3ef0d827788ab623ca0ac`): `work/astal/coverage-gameplay-probe-gv5rt4lj/report.json`.
- `tools/pngdiff.py` comparing pre- vs post-patch `gameplay-probe` frames confirms non-CC frames (`frame-001800.png`: `0/71,680` diff pixels) are bit-identical while active `R11.BIN` gameplay frames render blended pixels (`frame-002400.png`: `2,193` px, `frame-003000.png`: `5,621` px, `frame-003600.png`: `5,086` px).
- Note: `hash_log` includes the rendered framebuffer hash, so the saved Wine `--wine-reference` reports from before this patch will need a Linux+Wine refresh at the next Windows checkpoint; GPU-backend (`video/gpu.cpp`) colour calculation and exact Mednafen frame-locked visual verification remain open.

### Post-VDP2-CC Windows/Wine parity, deterministic audio dump, and backup RAM audit

- **Windows cross-build & Wine parity**: Rebuilt `build/astal-windows/astal.exe` (177 MB) via `ASTAL_MINGW_ROOT="$PWD/work/deps/mingw/usr" sh tools/build_windows.sh` with `satrecomp-vdp2-color-calc.patch` applied. Wine `--wine-reference` checks pass on all three post-CC Linux references with zero fallbacks and exact Linux/Wine pixel & hash parity:
  - `boot.txt` (900f): `work/astal/coverage-boot-i0xskud_/report.json`
  - `options-probe.txt` (3,600f, `--expect-mode 8`): `work/astal/coverage-options-probe-ttn0oakq/report.json`
  - `gameplay-probe.txt` (3,600f): `work/astal/coverage-gameplay-probe-xb90wkc3/report.json`
- **Audio determinism (`SATRECOMP_AUDIO_DUMP` + `tools/audiodiff.py`)**: Two independent headless, muted runs of `gameplay-probe.txt` (`3,600` frames, `work/astal/m3-audio-det-1/audio.pcm` vs `work/astal/m3-audio-det-2/audio.pcm`) match bit-for-bit (`2,656,325` frames / `60.2341s`, `rms=0.044526`, `peak=0.495605`, `first_nz=240056`, `max_delta=0`, `rms_diff=0.0`, `corr=1.0`). `options-probe.txt` audio dump (`work/astal/m3-audio-options/audio.pcm`) also produces `2,656,325` frames (`rms=0.032649`, `peak=0.618103`, `first_nz=240056`).
- **Backup RAM audit (`third_party/eval/satrecomp/port/main.cpp`)**: `backup.bin` is a standard 32,768-byte Saturn `"BackUpRam Format"` image (`satrecomp::hle::OpenBackup` at `main.cpp:590`). Note for Milestone 3/8: when `--backup` is omitted, `main.cpp:579-590` currently creates a temporary `satrecomp-backup-<pid>.bin` in `temp_directory_path()` and deletes it at exit (`main.cpp:1349`); a persistent per-user default path (`SDL_GetPrefPath`) is not yet wired when `--backup` is omitted.

### Persistent per-user backup RAM default & `r14`/`r22` warning check

- **`r14`/`r22` VDP2 warning check**: Running `scenes-play/r14.txt` (`5,400`f boss, `work/astal/m3-warn-r14/run.log`) and `scenes-play/r22.txt` (`5,400`f river, `work/astal/m3-warn-r22/run.log`) with `satrecomp-vdp2-color-calc.patch` produces **zero** `video:` / `sound CPU:` / `CD drive:` warnings and `0` fallbacks.
- **`tools/patches/satrecomp-per-user-backup.patch`**: Added `DefaultUserDataDir()` in `third_party/eval/satrecomp/port/main.cpp` (`%APPDATA%/Astal` on Windows, `$XDG_DATA_HOME/astal` or `~/.local/share/astal` on POSIX). Interactive runs (`!opt.headless`) now default `--backup` to `<user_data>/backup.bin` and `--settings` to `<user_data>/settings.ini`, while `--headless` runs without `--backup` retain an isolated temporary backup deleted on exit. Verified Linux (`build/astal-dev/astal`) and MinGW-w64 Windows (`build/astal-windows/astal.exe`) builds, `32,768`-byte `"BackUpRam Format"` persistence across repeated runs (`work/astal/m3-bup-test/backup.bin`), and headless isolation (`XDG_DATA_HOME` untouched).

### Tick rate (M4), controls (M7), and Milestone 8 extras verification in 3S

- **Game tick rate (Milestone 4)**: Disassembly of `A0SYS.BIN` (`kMainLoop` `0x060b0000`, `kMainFrameTail` `0x060b0994`, `kWaitForVideoSync` `0x060e5854`) and all 25 `R*.BIN` stage overlays confirms **60 Hz (1 VBlank per tick, ~59.94 Hz)** throughout gameplay: all 25 `R*.BIN` overlays call SBL `SCL_SetFrameInterval(1)` (`0x060e578c`), and `A0SYS`/`LOG`/`APT`/`BPT`/`CPT`/`TIT` pass `0xFFFF` (1 VBlank once VDP1 finishes). The multi-VBlank divider branch (`r4 >= 2`) is never enabled by any 3S binary.
- **Controls (`docs/CONTROLS.md`, Milestone 7)**: Documented all 6 Control Types (`0..5`, `0x060b835a`), exact `R94.BIN` control labels (`0x0603ed0c..0x0603ed38`), pause/soft-reset precedence (`0x060bece0` / `0x060b09c8`), 2P bird activation (`0x0603e970`, 1800f AI revert `0x0603e9ec`), both two-controller codes, and the recommended action-based modern pad mapping.
- **Milestone 8 3S addresses (`games/astal/src/addresses.h`)**:
  - `0x060b02a8` is `e208` (`mov #8, r2`); `e204` selects `kMode04AlternateTitle` (`TIT.BIN`).
  - `kDebugDisplayWord` (`0x060dbb9e`, 16-bit BE) gates 4 resident debug-print/CPU-bar helpers (`0x060b700c`, `0x060b70c6`, `0x060b71b0`, `0x060b72c4`) and per-stage `R*.BIN` debug text.
  - `kCurrentHpByte`/`kMaxHpByte` (`0x060dbd38`/`0x060dbd39`) are hardcoded to `3` at 6 sites in `kMode05Handler`; `kContinuesUsedLong` (`0x060dbd34`) is checked `>= 1` in `R95.BIN` (`0x0602bb04`).
  - `"ASS HEAD"` (`0x060c2cf0`), `"ASS PALETTE"` (`0x060c2cfc`), and `"ASS SCHAR"` (`0x060c2d08`) are stripped developer log strings in `A0SYS.BIN` `0x060b2898` passed to a no-op `rts; nop` stub at `0x060beb94` — not an unused display mode.

### Disc verification (`tools/verify_disc.py`) & release hygiene scanner (`tools/package_check.py`)

- Added `tools/verify_disc.py` (`tools/test_verify_disc.py`) to validate `.cue` track SHA-256 hashes against canonical **Astal (USA) (3S)** (distinguishing 3S from 1S/2S via Track 2). Verified live on `versions/Astal (USA) (3S)/Astal (USA) (3S).cue` (`OK`).
- Added `tools/package_check.py` (`tools/test_package_check.py`) to scan directories and `.zip`/`.tar.*` archives for disc file hashes, Saturn headers/BIOS images, `.cue`/`.bmp` files, and generated `blocks*.cpp`/`blocks.txt`. Verified live on `docs/` and `games/` against `work/disc/3S` (`CLEAN`). All **28/28** Python unit tests pass.

### Milestone 8 Extras (`games/astal/src/astal_game.cpp`) & GPU Shader Compiler Check

- Implemented `satrecomp::RegisterGame()` in `games/astal/src/astal_game.cpp` registering 5 opt-in `"Extras"` features (all `flags = 0`, default OFF, save-state serialized via `OnState`):
  - `alt_title`: switches `kModeWord` `08 -> 04` (`TIT.BIN`) on entry to mode `08`.
  - `vhs_logo`: switches `kModeWord` `00 -> 02 -> 01` (`LOG.BIN`) once at boot.
  - `debug_display`: sets `kDebugDisplayWord` (`0x060dbb9e`) to `1` when enabled (`0` when turned off).
  - `unlock_stage_select`: sets `kSecretModeFlag` (`0x060dbbd0`) and `kStageSelectUnlockedFlag` (`0x060dbcb8`) to `1` in mode `08`.
  - `jp_difficulty`: raises `kMaxHpByte`/`kCurrentHpByte` (`3 -> 5`; **wrong bytes, corrected 2026-12-26: see "Pre-release work"**) and keeps `kContinuesUsedLong` at `0` in modes `05`/`06`.
- Verified Linux (`build/astal-dev/astal`) and MinGW-w64 Windows (`build/astal-windows/astal.exe`) builds, `--list-features` on both platforms, and bit-exact all-off determinism on `boot.txt` (`900`f, `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`, `work/astal/coverage-boot-ys279l69/report.json`) + Wine `--wine-reference` (`work/astal/coverage-boot-ct7hlxlh/report.json`) and `gameplay-probe.txt` (`3,600`f, `hash_log_sha256=0863fb587211cb87a0e9cf938b03409c772b8d8973c3ef0d827788ab623ca0ac`, `work/astal/coverage-gameplay-probe-wu3trdpl/report.json`).
- Verified each of the 5 features individually ON via headless `--dump-ram`: `vhs_logo` (`mode=0001` @400f/600f), `alt_title` (`mode=0004` @1050f), `debug_display` (`dbg=0001` @400f), `unlock_stage_select` (`secret=1, stage_select=1` @1050f), and `jp_difficulty` (`cur_hp=5, max_hp=5, continues=0` @3600f).
- Checked `which glslangValidator spirv-cross`: neither tool is installed in this environment, so GPU-backend shader (`video/shaders.inc`) regeneration for VDP2 colour calculation is deferred.

### Shader Tools (`glslangValidator`, `spirv-cross`) & GPU-Mode VDP2 Colour Calculation

- Unpacked Ubuntu `glslang-tools` (`16.2.0`), `spirv-tools`, and `spirv-cross` into untracked `work/deps/shader-tools/` and regenerated `third_party/eval/satrecomp/video/shaders.inc` via `tools/gen_shaders.py`.
- Implemented VDP2 colour calculation in the GPU backend (`video/frame.h`, `video/renderer.cpp` `GpuEndFrame()`, `video/gpu.cpp` `ComposeUniforms`, `video/shaders/compose.frag`): tracks top and second-highest priority layers, evaluates sprite CC conditions (`0..3`) and layer CC enable masks, applies sprite shadow/colour offsets to both layers, and performs additive or 5-bit ratio blending (`ccCtrl`, `ccSpriteLow/High`, `ccLayerLow/High`).
- Exported all software and GPU VDP2 colour-calculation changes into `tools/patches/satrecomp-vdp2-color-calc.patch` (reverse-check verified on `third_party/eval/satrecomp`).
- Rebuilt Linux (`build/astal-dev/astal`) and MinGW-w64 Windows (`build/astal-windows/astal.exe`); software determinism on `boot.txt` (`900`f, `work/astal/coverage-boot-pxb0n_b2/report.json`) retains exact `hash_log_sha256` (`60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`, `0` fallbacks).
- Headless `--video gpu` probe (`SDL_VIDEODRIVER=dummy`) reports `No GPU renderer (No supported SDL_GPU backend found!): drawing in software` and exits cleanly; live GPU-window visual check is logged in `docs/HUMAN_CHECKS.md`.

### Owner Verification Report (2026-11-22) — Cold-Boot Logo & GPU VDP1 `MSB ON` Shadow Fix

- **Owner playtest (`build/astal-dev/astal`, Ubuntu 26.04, RTX 3090)**: Title screen, Stage 1 (`R11.BIN`) loading/initial ~2 min playability, controls (move/jump/attack/grab/throw), SFX, BGM, pause/resume, and `--video software` all passed.
- **Cold-boot Sega logo investigation**: Disassembly of `A0SYS.BIN` (`0x060b0000..0x060b006e`) confirms `kMode00Boot` (`0x060b0060`) unconditionally sets `kModeWord = 2` (`APT.BIN` opening artwork via `mov #2, r9; mov.w r9, @(0x060dbb82)`). On real Saturn hardware (matching Mednafen `work/astal/m3-ref-mednafen-boot/`), only the Saturn BIOS Sega logo plays before `APT.BIN`; `mode 09` (`R91.BIN`) is the attract-cycle/soft-reset logo and `mode 01` (`LOG.BIN`) is the unused VHS logo. No in-game Sega logo is skipped unintentionally at cold boot.
- **GPU Stage 1 shadow discrepancy root cause & fix**:
  - State dump of `gameplay-probe.txt` frame `2399` (`vram1` command table + `fb0`) confirmed Stage 1 draws Astal's ground shadow using two distorted sprites (`@003a0`, `@003c0`, `type=2`, `pmod=0x8090` = **`MSB ON`** bit 15, `colr=0x0840`, `src=0x0e2c0`/`0x0d8c0`), writing `0x8000` into `fb0` (`846` pixels) over empty background (`0x0000`) so VDP2 compositing halves the ground brightness.
  - `video/shaders/quad.frag` + `video/gpu.cpp` previously ignored `mode & 0x8000` (`MSB ON`), `mode & 3 == 1` (`shadow`), and `mode & 3 == 3` (`half-transparent`).
  - Added `m_spritesCopy` (`video/gpu.h`, `video/gpu.cpp`), batched RMW copy-pass snapshots before `MSB ON` / `shadow` / `half-transparent` quads, implemented `MSB ON` (`dst | 0x8000u`), `shadow`, and `half-transparent` in `video/shaders/quad.frag`, removed `m_gpuNotDone++` from `video/vdp1.cpp`, regenerated `video/shaders.inc`, and updated `tools/patches/satrecomp-vdp2-color-calc.patch` (reverse-check verified).
  - Rebuilt Linux (`build/astal-dev/astal`) and Windows (`build/astal-windows/astal.exe`); `gameplay-probe.txt` (`3,600`f, `work/astal/coverage-gameplay-probe-vm74ajbp/report.json`) retains exact `hash_log_sha256` (`0863fb587211cb87a0e9cf938b03409c772b8d8973c3ef0d827788ab623ca0ac`, `0` fallbacks). Re-verification of `--video gpu` Stage 1 shadow logged in `docs/HUMAN_CHECKS.md`.

### Temporary Developer `VISUAL TEST` Title-Screen Menu (`games/astal/src/visual_test.{h,cpp}`)

- Added an isolated temporary developer module (`games/astal/src/visual_test.{h,cpp}`, gated by `ASTAL_ENABLE_VISUAL_TEST 1`) wired into `games/astal/src/astal_game.cpp`.
- Active automatically in interactive desktop window mode (and opt-in via `--features visual_test` for headless tests); completely inactive in default headless test runs.
- In `mode 08` (`R94.BIN`), unlocks the third title menu slot (`kStageSelectUnlockedFlag = 1`), patches the in-RAM `"STAGE SELECT"` string at `0x0603eeb0` (`kR94StageSelectLabel`) to `"VISUAL TEST\0"`, and watches the title menu object (`0x060253d0`) for state `4` (item 2 confirmed).
- Opens a `SetHud()` two-tab overlay (`Effects Showcase` with 15 real effect-focused scenes including `R11` shadows, `R22` water, `R12` mist/glow, `R41` CC, bosses `R14`/`R23`/`R43`/`R53`/`R64`, `APT`/`BPT`, and `R91`/`LOG` logos; `Stage Select (25)` with all 25 verified `R*.BIN` scenes), navigated with D-pad/A/B/C/Start while `LiftPadRead` (`0x060b804c`, `0x1C63039393F223D9ull`) suppresses underlying `R94.BIN` input only while the overlay is open.
- Verified Linux (`build/astal-dev/astal`) and Windows (`build/astal-windows/astal.exe`) builds, unchanged `boot.txt` all-off determinism (`60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`, `0` lifted, `work/astal/coverage-boot-30hevm3s/report.json`), and end-to-end headless navigation (`VISUAL TEST` -> `Water & Transparency [R22]` -> `mode=6, round=2, stage=2, R22.BIN` loaded at `0x06002000`).

### Stage 1 (`R11.BIN`) Diagonal God Rays Investigation & Fresh Post-CC Captures

- **Root cause**: The opaque white diagonal shapes in `work/astal/coverage-gameplay-extended-z1ny1o4e/native-1/frame-003000.png` and `frame-004800.png` were captured on 2026-11-21 **before** VDP2 colour calculation (`tools/patches/satrecomp-vdp2-color-calc.patch`). Stage 1 (`R11.BIN`) draws the god rays as two-tier VDP1 polygons (`type=4`, `pmod=0x00e0`, `colr=0x4eff` outer ray and `colr=0x56ff` inner core ray) blended via VDP2 sprite colour calculation; without VDP2 CC they rendered as opaque white `(248, 248, 248)`.
- **Verified in current build**: On frame `3000` (`f2999` state `fb0`), outer-ray pixels (`0x4eff`, `12,342` px) now average RGB `(145.6, 149.1, 183.2)` and inner-core pixels (`0x56ff`, `1,094` px) average RGB `(176.9, 205.3, 221.4)`.
- **Fresh `gameplay-extended.txt` parity suite** (`5,400`f, `work/astal/coverage-gameplay-extended-qhampko9/report.json`): passes all 5 runs (`660,889,059` compiled blocks, `0` fallbacks, `0` lifted, `runtime_warnings: []`, `end_mode=5`, `hash_log_sha256=38efa22c6cba4f468e8ccbe17959569439be7e2536e98e1d4de11e66419da300`). `tools/pngdiff.py` vs pre-CC `z1ny1o4e`: `frame-003000.png` differs on `12,965/71,680` px (`max_delta=140`, `bbox=[55, 0, 319, 132]`); `frame-004800.png` differs on `7,594/71,680` px (`max_delta=122`, `bbox=[4, 0, 319, 122]`). **Owner visual acceptance (2026-11-22)**: god-ray rendering visually accepted on `qhampko9` captures; pixel-perfect reference fidelity remains unverified.

### Milestone 3 Frame-Locked Visual & Audio Comparison (`tools/compare_ref.py`)

- Added `tools/compare_ref.py` (`tools/test_compare_ref.py`) providing `align_image()` (best-match candidate selection, `mad`, `rmse`, `max_delta`, `mean_bias_rgb`, `pct_within_8/16/32`) and `align_audio()` (20ms RMS envelope cross-correlation to align across Mednafen's BIOS prefix); **30/30** Python unit tests pass.
- Compared `work/astal/m3-ref-mednafen-boot/` (`sec-021..023`, `audio.wav`) against `astal` `APT.BIN` captures (`--shot-every 5`, `1200` frames):
  - `sec-021.png` best-matches `f-000560`: `MAD=15.70`, `mean_bias_rgb=[-0.052, -0.55, 0.42]`; `sec-022.png` best-matches `f-000635` (`MAD=22.65`); `sec-023.png` best-matches `f-000700` (`MAD=19.62`). Note: Mednafen `qtrecord` outputs `682x448` (non-integer `2.13125x` horizontal stretch of `320x224`), so nearest-neighbor downscaling to `320x224` introduces horizontal sampling jitter rather than exact 1:1 pixels.
  - Audio alignment (`audio.wav` vs `1200f` `SATRECOMP_AUDIO_DUMP`): `lag_seconds=2.8` (`123,480` frames), `envelope_corr=0.5369` (Mednafen includes the Saturn BIOS chime), `ref_rms=0.023068` vs `cand_rms=0.023768` (`rms_ratio=1.0304`, within 3%).
- Checked `emulator/ymir-linux-x86_64-AVX2-v0.4.1/ymir-sdl3 --help`: Ymir has no headless/CLI frame or audio dump flags.

### Milestone 7 Action-Based Default Gamepad & P2 Keyboard Bindings (`tools/patches/satrecomp-astal-bindings.patch`)

- Updated `third_party/eval/satrecomp/port/bindings.h` (exported and reverse-check verified in `tools/patches/satrecomp-astal-bindings.patch`):
  - **Gamepad defaults (Astal Type 0 action-based)**: `C`/Jump = South, `B`/Attack = West, `A`/Bird = East, `X` = North, `Y` = Left Shoulder, `Z` = Right Shoulder, `L`/`R` = Triggers, `Start` = Start.
  - **P2 keyboard defaults** (non-colliding with P1, look keys, and frontend hotkeys): `T/G/F/H` directions, `Right Shift` Start, `V/B/N` (`A/B/C`), `M/,/.` (`X/Y/Z`), `R/Y` (`L/R`), enabling 2P bird mode and the two-controller Secret Mode code without a second pad.

### Final Boss (`R64.BIN`) GPU Crash Root Cause & Fix (`tools/patches/satrecomp-gpu-window-guard.patch`)

- **Reproduced & diagnosed**: Running Final Boss (`R64.BIN`) via `VISUAL TEST` in `--video gpu` (`SDL_VIDEODRIVER=offscreen`, `SATRECOMP_GPU_NO_READ=1`) crashed with `SIGSEGV` (`-11`); `--video software` did not crash.
- **GDB stack trace**: `Renderer::RenderLine` -> `Renderer::GpuRow` -> `Renderer::WindowLines` -> `Renderer::WindowLine<WindowSet<3>>` (`third_party/eval/satrecomp/video/layers.cpp:205-211`).
- **Root cause**: `R64.BIN` enables the sprite window bit (`set.enabled[2]`) on a scroll layer. In software mode, `ComposeLine` calls `SpriteLine` before `WindowLines`, sizing `m_sprite.shadowOrWindow` to `width`. In GPU mode (`GpuRow`), sprites are drawn on the GPU, so `SpriteLine` never runs and `m_sprite.shadowOrWindow` is empty (`size() == 0`), causing an out-of-bounds read in `WindowLine`.
- **Fix**: Guarded `m_sprite.shadowOrWindow` in `Renderer::WindowLine` with `haveSpriteWindow = m_sprite.shadowOrWindow.size() >= width` (`tools/patches/satrecomp-gpu-window-guard.patch`, reverse-check verified).
- **Verified**: `--video gpu` `R64` `VISUAL TEST` (`3,600` frames) now completes with exit code `0` (`3,318` VDP1 draws).

### `visual_test.cpp` Scene Label Audit & Fix

- Audited all `kEffectEntries` and `kStageEntries` against `work/disc/3S/R*.BIN` `.P16` track references, `R94.BIN` Sound Test titles, and `coverage-r*-*/native-1/frame-002400.png`:
  - `R21`/`R22` are **Volcanic Valley** (lava & fire dragon), `R23` is **Sea of Clouds**, `R24` is **Boss 2** (cavern vortex), `R31` is **The River of Dreams** (swirling water), `R33` is **The Forest Fiend** (vortex floor & vines), `R41` is **Glacial Rift** (ice cavern & mist), `R42` is **The Crystal Palace** (purple/cyan crystal cavern), `R51` is **The Plains of Destiny**, and `R12` is **Into the Darkness** (dark stalactite cave & light shafts).
- Updated `games/astal/src/visual_test.cpp` labels/routing accordingly and verified item 1 (`Water & River Waves [R31]`) loads `R31.BIN` (`mode=6, round=3, stage=1`).

### Milestone 7 Automatic P1/P2 Gamepad Slot Assignment (`tools/patches/satrecomp-gamepad-slots.patch`)

- Replaced the shifting `std::vector<SDL_Gamepad *> gamepads` in `third_party/eval/satrecomp/port/frontend_sdl.cpp` with fixed player slots `slots[2]` / `slotIds[2]` + `extraPads` (exported & reverse-check verified in `tools/patches/satrecomp-gamepad-slots.patch`):
  - `SDL_EVENT_GAMEPAD_ADDED` deduplicates by `SDL_JoystickID` and pointer, assigning to the lowest free slot (`0` then `1`, else `extraPads`).
  - `SDL_EVENT_GAMEPAD_REMOVED` clears only the disconnected slot (`slots[1]` stays P2 if P1 disconnects; reconnecting fills `slots[0]`; `extraPads` never steal P1/P2).
  - P1/P2 keyboard bindings remain active alongside connected gamepads; connecting a second controller does not auto-enable Astal's 2P bird mode.
- Added `tools/test_gamepad_slots.py` using SDL3's `SDL_AttachVirtualJoystick` / `SDL_DetachVirtualJoystick` to verify slot stability, duplicate-event suppression, and P1/P2 input isolation.

### VDP2 `SFCCMD` Special CC (CRAM Bit 15) & Post-CC Colour Offset Ordering

- **VDP2 register analysis (`@f2399` state dumps)**:
  - `R12.BIN` (*Into the Darkness* cave) sets `CCCTL=0x0041` (`NBG0` CC enabled at `23/32` ratio) + **`SFCCMD=0x0003`** (`N0CCMD=3`, colour-calculation enable by CRAM bit 15 MSB). Out of `1,343` non-zero CRAM entries, only `16` have bit 15 set and `1,327` have bit 15 clear; without `SFCCMD`, all `1,327` solid cave-wall colours were blended at 72% transparency.
  - `R22.BIN` (*Volcanic Valley* fire dragon) sets `CLOFEN=0x0011` (`NBG0` + `RBG0`, not Sprites), `COA/COB=(+15,+15,+15)`, and `CCCTL=0x0040` (Sprites CC). Applying colour offset before CC on both `top` and `second` differed from Saturn VDP2 hardware, which applies colour offset to `top` *after* colour calculation.
  - `R64.BIN` (*Final Boss*) normally has `WCTLA..C=0303/0303/0003` at f2399 and enables a scroll-layer sprite window on later frames; our `WindowLine` guard prevents the GPU crash, while GPU-mode per-pixel BG sprite-window cutout remains a documented limitation.
- **General fix (`tools/patches/satrecomp-vdp2-color-calc.patch`, reverse-check verified; supersedes `satrecomp-gpu-window-guard.patch`)**:
  - Decoded `SFCCMD` (`0x1800EE`) into `BGParams::specialColorCalcMode` (`regs.h`, `regs.cpp`).
  - Preserved CRAM bit 15 in bit 31 of `Renderer::Color()` and bypassed `FloorLine()` when `RBG0` uses `SFCCMD != 0` (`layers.cpp`).
  - Added `LayerAllowsCC()` and moved `colorOffset` application after CC blending in both Software (`renderer.cpp`) and GPU (`GpuRow` packs per-pixel CC flag into alpha bit 3; `compose.frag` reads `a & 8`, splits `applyShadow`/`applyColorOffset`, `shaders.inc` regenerated).
- **Verification**:
  - Linux (`build/astal-dev/astal`) & Windows (`build/astal-windows/astal.exe`) compiled and linked cleanly.
  - `boot.txt` (`900`f, `work/astal/coverage-boot-hniduo4h/report.json`) & `gameplay-probe.txt` (`3,600`f, `work/astal/coverage-gameplay-probe-j4hhezyy/report.json`) retain exact baseline hashes (`60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7` & `0863fb587211cb87a0e9cf938b03409c772b8d8973c3ef0d827788ab623ca0ac`, `warnings=[]`).
  - `scenes-play/r12.txt` (`3,600`f, `work/astal/coverage-r12-evjnq69e/report.json`): passes all 5 runs (`0` fallbacks, `warnings=[]`, `hash_log_sha256=94190497882fa4616223d40bbb3036e39d04f2d5c73e10f9dc291a555a588f2c`); `frame-002400.png` changed on `17,334/71,680` px (`max_delta=115`, `bbox=[136, 0, 302, 168]`) vs pre-`SFCCMD` `coverage-r12-_w9w2u6u`.
  - Software vs GPU parity (`--internal-scale 1 --output 320x224` `@f2400`): `r12` `MAD=0.1056` (`99.866%` within 8), `r22` `MAD=1.006` (`98.779%` within 8). `31/31` Python unit tests pass.

### Testing-Only Player Invulnerability (`--test-invulnerable` & Visual Test `X` Toggle) & Regression Matrix

- **Address byte-order fix (`games/astal/src/addresses.h`)**: Traced `0x060dbd38..0x060dbd3a` with `SATRECOMP_PEEK` across `r43.txt` and `r22.txt`: `0x060dbd38` is `kReserveLivesByte` (`3 -> 2 -> 1`), `0x060dbd39` is `kCurrentHpByte` (`3 -> 2 -> 1 -> 0`), and `0x060dbd3a` is `kMaxHpByte` (`3`).
- **Implemented `--test-invulnerable` (`port/main.cpp` -> `tools/patches/satrecomp-test-invulnerable.patch`, reverse-check verified) and `test_invulnerable` / `X` toggle in `games/astal/src/visual_test.cpp`**:
  - Default OFF; active only when `--test-invulnerable` / `--features test_invulnerable` is passed or toggled ON with `X` in `VISUAL TEST` (`[INVULN: ON/OFF]`).
  - Restores `kCurrentHpByte = kMaxHpByte`, `kReserveLivesByte >= 3`, and `kContinuesUsedLong = 0` in modes `05`/`06` without altering movement, attacks, hit animations, enemy AI, or RNG.
- **Verified**:
  - `boot.txt` (`900`f, `work/astal/coverage-boot-0m0atfug/report.json`): unchanged `hash_log_sha256` (`60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`), `0` fallbacks.
  - Extended 5,400f `scenes-play/r43.txt` boss survival: without invulnerability `end_mode=9` (death/Game Over); with `--test-invulnerable` (both `--video software` and `--video gpu`) and via `VISUAL TEST` `X` toggle, `end_mode=6, hp=3/3, lives=3`.
  - Software vs GPU `@f2400` regression matrix (`--internal-scale 1 --output 320x224`): `R11` `MAD=0.0385` (`99.854%` <=8), `R41` `MAD=0.0339` (`99.933%` <=8), `R42` `MAD=0.0240` (`99.967%` <=8), `R64` `MAD=1.1199` (`96.914%` <=8, remaining delta from unimplemented GPU BG sprite-window cutout).
- **Mednafen `R12`/`R22` reference status**: Mednafen Saturn lacks headless stage-jump input scripting/RAM-cheat CLI automation for arbitrary mid-game stages, so `R12`/`R22` Software-vs-GPU parity is verified while direct Mednafen frame-locked `R12`/`R22` captures remain an open human/interactive check (`docs/HUMAN_CHECKS.md`).

### GPU BG Sprite-Window Cutout, VDP1 13-Bit Signed Edge Wrap (`R64`), and `scenes-play/` Parity Sweep

- **GPU-mode per-pixel BG sprite-window cutout (`tools/patches/satrecomp-vdp2-color-calc.patch`, reverse-check verified)**:
  - `video/layers.cpp`: In `Renderer::WindowLine`, when `m_gpu` is active and `set.enabled[2]` (sprite window) is set, bits `4` (`0x10`, cut when `!shadowBit`) or `5` (`0x20`, cut when `shadowBit`) are deferred into `out[x]` instead of reading an empty `m_sprite.shadowOrWindow`. CPU-side cutout checks in `NormalLine` and `RotationLine` mask with `& 1u` so deferred GPU bits do not suppress CPU BG rendering.
  - `video/renderer.cpp`: `Renderer::GpuRow` packs `win[x] & 0x30u` alongside priority (`bits 0..2`) and CC enable (`bit 3`) into the BG layer alpha byte.
  - `video/shaders/compose.frag` (+ regenerated `video/shaders.inc`): Added `bgCutBySpriteWindow(a, shadowBit)` and applied it to `rbg0` (when not `floorLayer`) and `nbg0..nbg3`.
- **VDP1 13-bit signed edge-delta wrap in GPU mode (`video/vdp1.cpp`, `Renderer::Vdp1AddQuad`)**:
  - **Root cause (`R64 @f3600`, `MAD=29.3029`)**: `SATRECOMP_VDP1_DUMP=3214` revealed `cmd 00100` (`type 1` scaled sprite, `40x40`, `colr 19E0`, `A=(-1668,-2814)`, `C=(2869,1724)`). Its edge span `dy = 4538` exceeds VDP1's 13-bit signed delta range (`[-4096, +4095]`); `Rail::Begin` (`video/counters.h:343`) wraps deltas with `bit::sign_extend<13>(4538) = -3654`, walking upward off-screen (`0` pixels drawn), whereas `Vdp1AddQuad` previously stretched the 40x40 sprite across the full 320x224 frame.
  - **Fix**: Applied `bit::sign_extend<13>` edge-delta wrapping (`A->D`, `B->C`, and `A->B`/`D->C` when `>= 4096`) in `Vdp1AddQuad`.
- **Verification**:
  - Linux (`build/astal-dev/astal`) & MinGW-w64 Windows (`build/astal-windows/astal.exe`) compiled cleanly.
  - `boot.txt` (`900`f): Linux (`work/astal/coverage-boot-slq1kiz4/report.json`) retains `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7` (`0` fallbacks); Wine `--wine-reference` (`work/astal/coverage-boot-tl3ile4n/report.json`, `0` fallbacks) passes with exact parity.
  - `R64` Software vs GPU (`--internal-scale 1 --output 320x224`): `@f2400` `MAD=1.1199` (`96.914% <=8`), `@f3000` `MAD=0.6852` (`97.054% <=8`), `@f3600` `MAD=0.5072` (`97.522% <=8`, `mean_bias_rgb=[0.004, 0.005, -0.001]`, down from `MAD=29.3029` / `51.752% <=8`).
  - `31/31` Python unit tests pass.
  - **10-stage `scenes-play/` Software vs GPU `@f2400` parity sweep** (`--internal-scale 1 --output 320x224`, `SATRECOMP_TEST_WRITES=637:060DBB82:0004`):
    - `r13`: `MAD=0.2369` (`99.978% <=8`), `warns=[]`
    - `r14`: `MAD=0.0285` (`99.955% <=8`), `warns=[]`
    - `r21`: `MAD=0.0240` (`99.967% <=8`), `warns=[]`
    - `r23`: `MAD=0.0387` (`99.940% <=8`), `warns=[]`
    - `r24`: `MAD=1.3934` (`95.893% <=8`), `warns=[]`
    - `r31`: `MAD=0.4353` (`99.478% <=8`), `warns=[video: composition (colour calculation): 152544 lines drawn without something they ask for]` (extended/gradation CC in *The River of Dreams* — logged as next Milestone 3 follow-up)
    - `r33`: `MAD=0.0394` (`99.957% <=8`), `warns=[]`
    - `r43`: `MAD=0.1721` (`99.957% <=8`), `warns=[]`
    - `r51`: `MAD=0.0240` (`99.967% <=8`), `warns=[]`
    - `r53`: `MAD=0.1476` (`99.566% <=8`), `warns=[]`

### VDP2 Gradation CC (`R31`), 7-Movie Audit, Audio/Mednafen Tool Fixes, and Backup RAM Audit

- **VDP2 Gradation Calculation (`BOKEN` + `BOKN`, `tools/patches/satrecomp-vdp2-color-calc.patch`, reverse-check verified)**:
  - **Root cause (`R31` `152,544`-line warning)**: Probing `R31.BIN` (*The River of Dreams*) VDP2 registers showed `CCCTL=0x9050` on frames `1719..2399` (`681 * 224 = 152,544` lines): `BOKEN=1` (horizontal 3-dot gradation), `BOKN=1` (`RBG0`), `EXCCEN=0` (no 3-layer extended CC), `CCRNR` ramping `0x16 -> 0x1F`.
  - **Fix**: Decoded `colorCalcGradationLayer` (`kBokenLayer[Bits(CCCTL, 12, 14)]`) in `video/regs.{h,cpp}`, forwarded `colorCalcGradation` + `colorCalcGradationLayer` in `video/frame.h`, `video/renderer.cpp` (`GpuEndFrame`), and `video/gpu.cpp` (`ccCtrl.y` bit 2 + `ccLayerHigh.w`, no UBO layout change), and implemented VDP2 3-dot horizontal gradation (`(2*C(x) + C(x-1) + C(x-2)) >> 2`) in both `Renderer::ComposeLine()` (`video/renderer.cpp`) and `video/shaders/compose.frag` (`shaders.inc` regenerated).
  - **Verified**:
    - `scenes-play/r31.txt` (2400f, `SATRECOMP_TEST_WRITES=637:060DBB82:0004`): **zero** `video: composition` warnings in both `--video software` and `--video gpu` (`work/astal/m3-r31-grad-{sw,gpu}/run.log`); SW-vs-GPU `@f2400` `MAD=0.5345` (`99.478% <=8`).
    - `boot.txt` (900f): Linux (`work/astal/coverage-boot-2cy0htws/report.json`) retains `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7` (`0` fallbacks); Windows (`build/astal-windows/astal.exe`) and Wine `--wine-reference` (`work/astal/coverage-boot-6acg7sxz/report.json`, `0` fallbacks) pass.
- **Non-`scenes-play/` 7-movie SW-vs-GPU & warning audit (`work/astal/m3-diag-audit/`)**:
  - **Zero** `video:` / `sound CPU:` / `CD drive:` warnings across all 14 runs (`boot`, `options-probe`, `mode01-logo`, `mode03-bpt`, `mode05-cpt`, `mode07-autodemo`, `gameplay-extended`).
  - `boot` (`@600`/`@900`), `mode01-logo` (`@900`/`@1200`), `mode03-bpt` (`@1200..@3600`), and `mode05-cpt` (`@1200..@2400`) all match with `MAD=0.0000` (`100.0% <=8`); `options-probe` (`@1500` `0.1379`, `@2100`/`@3300` `0.0000`) and `gameplay-extended` (`@2400` `0.0385`, `@3000` `0.0437`, `@3600` `0.0109`).
  - **Next follow-up**: `mode07-autodemo.txt @3600` (`mode 08` title backdrop) showed `MAD=6.5505` (`65.036% <=8`, `25,062` px differing across full frame while `@1200..@3000` were `<=0.1686`).
- **Audio & CD-DA audit (`work/astal/m3-diag-audio/`)**:
  - `boot.pcm`, `options-probe.pcm`, `gameplay-probe.pcm`, and `mode03-bpt.pcm` all have `0` clipping samples, `<4e-4` DC offset, and `0` `sound CPU:`/`CD drive:` warnings; no SCSP defect observed (private SCSP components remain unintegrated).
  - Fixed `tools/compare_ref.py` `align_audio()` `max_shift` bound so longer candidate audio can align against a shorter Mednafen post-BIOS tail (`tools/test_compare_ref.py`); `boot.pcm` vs `work/astal/m3-ref-mednafen-boot/audio.wav` now reports `envelope_corr=0.9965` at `lag_seconds=11.08` (`rms_ratio=1.1872`, `r=0.999999` sample-level cross-correlation; constant `+1.48 dB` Mednafen SCSP mixer scaling).
- **Mednafen 2x2 crop fix & Astal Backup RAM verification**:
  - Mednafen `-ss.correct_aspect 0` outputs exact 2x2 integer pixels pillarboxed inside `682x448` (`x=[22,662)`) or `704x448` (`x=[32,672)`). Added `build_crop_scale_filter()` in `tools/capture_mednafen.py` (`tools/test_capture_mednafen.py`) to crop before `scale=320:224:flags=neighbor`, cutting `APT.BIN` `sec-025` vs `f-000815` MAD from `19.62` down to `8.69` (`7.57` excluding Mednafen's top 8 blanked scanlines). `33/33` Python unit tests pass.
  - Binary scan of all `work/disc/3S/*.BIN` confirms **zero** `BUP_Init`/`BUP_VECTOR` (`0x06000350`/`0x06000354`) calls in Astal (USA) (3S); both `astal` (`options-probe` `backup.bin`) and Mednafen `.bkr` retain clean formatted 32,768-byte images with `0` non-zero blocks after the header. Astal does not use Saturn internal Backup RAM.

### `mode07-autodemo @f3600` Resolution, `R31` `CRMD==0` Hardware Gradation Gate, and Two-Tier Regression Suite

- **`mode07-autodemo @f3600` root cause (`work/astal/m3-diag-m07/`) — not a rendering bug**:
  - Isolation with `SATRECOMP_FLOOR=image` and `SATRECOMP_HIDE_LAYERS=2..62` produces bit-identical GPU output (`4752a3473be6`, `MAD=6.5505`, `mean_bias_rgb=[+0.026, -0.190, -0.028]`).
  - Frame 3600 VDP2 register dump shows `BGON=0x0000` (all VDP2 scroll/rotation layers OFF); the scene is the mode-08 title crystal vortex drawn by 4 full-screen ~11°-rotated `192x192` VDP1 distorted sprites (`type=2`, `pmod=0x10A0` `kHighSpeedShrink`).
  - `95.91%` of differing pixels match an exact 3x3 SW neighbor; simulating `raster.cpp`'s discrete Bresenham `LineWalk` + `Beside()` hole-fill overdraw vs `quad.frag`'s continuous bilinear inverse reproduces the observed ~41% phase-boundary diff rate. Expected VDP1 distorted-sprite quantization at `1x` scale; no code fix required.
- **`R31` VDP2 Gradation Hardware Gate (`CRMD == 0` + Normal TV mode)**:
  - `R31.BIN` (`work/astal/m3-diag-r31/f2400-high.bin`) sets `CCCTL=0x9050` (`BOKEN=1, BOKN=1` RBG0) while **`RAMCTL=0x130E` (`CRMD=1`, Color RAM Mode 1)**.
  - Per the Sega Saturn VDP2 User's Manual (`ST-058-R2-060194`, Ch. 12) and `emulator/ymir-linux-x86_64-AVX2-v0.4.1/CHANGELOG.md` line 140 (`#927`: *"Disable color gradation if color RAM mode is not 0. Fixes the fog effect in The River of Dreams level in Astal"*), VDP2 gradation is **hardware-disabled** when `CRMD != 0` or not in Normal TV mode. Without that gate, `R31 @f2400` erroneously blurred `16,622 / 71,680` pixels (`23.19%`).
  - **Fix (`tools/patches/satrecomp-vdp2-color-calc.patch`, reverse-check verified)**: Gated `colorCalcGradation` in `third_party/eval/satrecomp/video/regs.cpp` on `Bit(raw[CCCTL], 15) && vramControl.colorRAMMode == 0 && (TVMD.HRESOn & 2) == 0` (and `kBokenLayer` maps reserved `011` to `0xFF`).
  - **Mednafen `R31` cheat-jump probe (`work/astal/m3-diag-r31-ref/`)**: Mednafen `ss` loads `cheats/ss.cht` (`2 L` host little-endian), but lacks a CLI input-movie script flag, `kPadRead` overwrites cheat-injected Start presses, and forcing `060dbb82=6` before `A0SYS` boot init yields a black screen; `R31`'s live `RAMCTL=0x130E` + VDP2 manual + Ymir `#927` settle hardware behavior.
  - **Verified**: Rebuilt Linux (`build/astal-dev/astal`) & Windows (`build/astal-windows/astal.exe`); `boot.txt` (900f) Linux (`work/astal/coverage-boot-bpz55sx7/report.json`) and Wine `--wine-reference` (`work/astal/coverage-boot-eh66jao3/report.json`) retain `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7` (`0` fallbacks).
- **Two-Tier Automated Video Regression Suite**:
  - **Tier 1 (`tests/runtime_video.cpp`, `tools/check_runtime.py --test all`)**: Self-contained C++ Software-vs-GPU unit tests (no disc/BIOS) verifying VDP2 gradation (`CRMD=0` exact 50/50 & 25/75 blend vs `CRMD=1` unblurred), VDP1 13-bit signed edge-delta wrapping (`dy=4538` off-screen), GPU BG sprite-window cutout, and `SFCCMD` CRAM bit-15 + post-CC colour offset ordering (`4/4` tests pass with `gpu=yes`, plus `runtime_cd` PASS).
  - **Tier 2 (`tools/check_gpu_parity.py`, `tools/test_check_gpu_parity.py`)**: Real-game SW-vs-GPU parity & warning-gate harness rejecting silent GPU-to-SW fallback (`"No GPU renderer"`), any `video:`/`sound CPU:`/`CD drive:` warnings, missing/black frames, and threshold/SHA-256 regressions. Core suite (`work/astal/gpu-parity-2_j7qf3l/report.json`) passes all 4 cases: `r31` (`@2400 mad=0.4353, 99.48% <=8`, locked SW SHA-256 `d89e91afc967a8a23b17994e12166df5eed0fca9a7d9cb67f18de099f9d6bdfd`), `r64` (`@2400 mad=1.1199`, `@3000 mad=0.6852`, `@3600 mad=0.5072`), `r12` (`@2400 mad=0.1056`), and `r22` (`@2400 mad=1.0060`). `36/36` Python unit tests pass.

### VDP2 Active-Display Register Latching for GPU End-of-Frame (`Hardware accuracy`, `Renderer parity`)

- **Discovery (`mode01-logo @900`)**: A 14-scene SW-vs-GPU parity sweep (`work/astal/m3-sweep-feqc6l8h`) found zero runtime warnings across all 14 scenes (`mode01-logo`, `mode03-bpt`, `mode05-cpt`, `r13`, `r14`, `r21`, `r23`, `r24`, `r33`, `r41`, `r42`, `r43`, `r51`, `r53`), with 12/14 passing tightly and `mode01-logo @900` showing a uniform `+4` blue/RGB fade offset (`MAD=1.9814`, `100% <= 8`) where `gpu @900` matched `sw @901` bit-for-bit (`mad=0.0000, max=0`).
- **Root cause**: `Renderer::GpuEndFrame()` read `m_regs2` (`colorOffset`, `layerCCRatios`, `colorCalcEnableMask`, `spriteParams`, `shadow`) at VBLANK-end (`VDP2EndFrame`), after the game's VBLANK-in interrupt had already written the next frame's fade/CC registers (`COAR/COAB`), putting GPU fades 1 frame ahead of Software `ComposeLine()` and Saturn active display.
- **Fix (`tools/patches/satrecomp-vdp2-color-calc.patch`, reverse-check verified)**: Latched `m_gpuRegs2 = m_regs2` in `Renderer::BeginFrame()` and on the last active display line (`y + 1 == m_height`) in `Renderer::GpuLine()`, and updated `Renderer::GpuEndFrame()` to read `m_gpuRegs2`.
- **Verification**:
  - Added `testActiveDisplayRegLatch` to `tests/runtime_video.cpp` (`5/5` tests pass with `gpu=yes` via `python3 tools/check_runtime.py --test all`), plus `runtime_cd` PASS and `36/36` Python unit tests.
  - Added `mode01-logo`, `mode03-bpt` (`BPT.BIN` Cinepak), and `mode05-cpt` (`CPT.BIN` Cinepak) to `tools/check_gpu_parity.py --suite extended`; all `10/10` extended cases pass (`work/astal/gpu-parity-auxc9ptc/report.json`), including `mode01-logo @900` (`mad=0.0000, 100.00% <= 8`), `mode03-bpt` (`mad=0.0000/0.0739/0.0310`), `mode05-cpt` (`mad=0.0000/0.0739/0.0310`), and `r22 @2400` (`mad` improved from `1.0060` to `0.4191`).
  - Rebuilt Windows (`build/astal-windows/astal.exe`) and verified `boot.txt` (900f) under Wine (`work/astal/coverage-boot-frtyfuik/report.json`, `0` fallbacks, exact Linux/Wine parity).

### VDP2 `31-r : 1+r` Hardware Color-Calculation Ratio Table & Mednafen `slstart=8..231` Active-Line Window (`Hardware accuracy`, `Reference parity`, `Renderer parity`)

- **Root cause of remaining Mednafen `APT.BIN` delta (`MAD=8.69` / `0.00%` exact)**:
  1. `tools/capture_mednafen.py` previously passed `-ss.slstart 0 -ss.slend 223`. In Mednafen's Saturn core (`ss.slstart=0, ss.slend=239` 240-line field), the 224 active NTSC VDP2 scanlines are centered at **`8..231`**; `0..223` captured 8 top VBLANK overscan lines (`y=0..7` all black) and shifted the image down by 8 lines while clipping VDP2 lines `216..223`.
  2. Disassembly of `APT.BIN` (`0x06002b0a..0x06002b60` and `0x06004ad2`) plus `SATRECOMP_PEEK` of `APT.BIN`'s private VDP2 mirror (`0x0600b488..0x0600b4a0`) showed `APT.BIN` writes `CCCTL = 0x0043` (`NBG0 + NBG1 + Sprites` CC ON) and `CCRNA = 0x0000` (`ratio = 0`) directly to hardware (`0x25f800ec`/`0x25f80108`).
  3. Per the Sega Saturn VDP2 User's Manual (`ST-058-R2-060194`, Table 12.1 "Color Calculation Ratio"), Ymir (`ymir::vdp::VDP2Regs::Write` `(~ratio) & 0x1F = 31 - ratio` + `VDP2DrawLine`), and Mednafen, 5-bit CC ratio `r` (`0..31`) weights the two layers as **`(31 - r) : (1 + r)`** (`31:1` at `r=0` through `0:32` at `r=31`), whereas `satrecomp-vdp2-color-calc.patch` previously used `(32 - r) : r` (`32:0` at `r=0`).
- **Fix**:
  - Updated `Renderer::ComposeLine()` (`third_party/eval/satrecomp/video/renderer.cpp`) to `topWeight = 31u - ratio; secWeight = 1u + ratio;`.
  - Updated `third_party/eval/satrecomp/video/shaders/compose.frag` (+ regenerated `video/shaders.inc`) to use `(31 - r)` and `(1 + r)` with integer-exact 8-bit floor truncation (`floor((cTop * float(31 - r) + cSec * float(1 + r)) / 32.0) / 255.0` and `floor((c0 * 2.0 + c1 + c2) * 0.25) / 255.0` for gradation), exported and reverse-check verified in `tools/patches/satrecomp-vdp2-color-calc.patch`.
  - Updated `tools/capture_mednafen.py` (`tools/test_capture_mednafen.py`) to `-ss.slstart 8 -ss.slend 231`.
- **Verification**:
  - **Mednafen full-frame (`320x224`) reference parity (`work/astal/m3-ref-mednafen-sl8/`)**: `sec-024.png` vs `f-000739.png` achieves **`99.29%` bit-for-bit exact pixel match** (`MAD=0.6268`, `99.29% <= 8`); `sec-025.png` vs `f-000799.png` achieves **`98.93%` bit-for-bit exact pixel match** (`MAD=1.0201`, `98.93% <= 8`, `mean_bias_rgb=[0.338, 0.415, 0.263]` at 5-frame step `f-000800` `MAD=2.2085`).
  - **Tier 1 (`tests/runtime_video.cpp`)**: Added `ratio=0` (`31:1`, `160 -> 155`) and `ratio=15` (`16:16`, 50%) assertions with `maxDelta=0`; `5/5` tests pass (`gpu=yes`), `runtime_cd` PASS, `36/36` Python unit tests pass.
  - **Tier 2 (`tools/check_gpu_parity.py`, `work/astal/gpu-parity-cvg7owes/report.json`)**: `boot @600/@900` retains `MAD=0.0000` (`100.00% <= 8`), `r31 @2400` MAD improves from `0.4353` to **`0.2311`** (`99.48% <= 8`, locked SW SHA-256 `86abe3a58088835e5cb9b8e64c3baf08b84462a1375c021b29b14d56fc915a21`), `r12 @2400` MAD improves from `0.1056` to **`0.0397`** (`99.87% <= 8`), `r22 @2400` MAD improves to **`0.4053`** (`98.78% <= 8`), and `r64` passes (`@2400 1.1270`, `@3000 0.7147`, `@3600 0.5338`).
  - **Linux + Wine `boot.txt` 900f suite (`work/astal/coverage-boot-bg2n47hl/report.json`)**: All 6 runs (`interpreter`, `blocks`, `native-1..3`, `wine`) pass with `0` fallbacks, unchanged `hash_log_sha256=60bc138fd483b71a101ee544610009ae7f1b21b34a7c27e9e7608b0633f909f7`, and identical Linux/Wine PNGs.

### Automated Hands-Free Mednafen Stage/Mode Jump (`build_jump_cheats`) & 100% Pixel-Exact Reference Verification

- **Why earlier Mednafen `cheats/ss.cht` stage-jump probes failed**:
  1. Mednafen's cheat parser reads **two lines per cheat** (line 1 = `%c %c %d %c %d %08x %16llx %n`, line 2 = condition line, empty when unconditional). Omitting the empty condition lines caused every even-numbered cheat line to be swallowed as a condition line (`3 cheats loaded` instead of `5`).
  2. Mednafen's Saturn cheat memory callbacks (`CheatMemRead`/`CheatMemWrite`) operate on the big-endian SH-2 byte bus (`2 B`), not little-endian (`2 L`). Using `2 L` byte-swapped 16-bit instructions/values (`0x0002 -> 0x0200`).
  3. Patching `kMode02OpeningIntro` (`0x060b028a = 0x0009` `nop` over `jsr @r2`, `0x060b028e = 0x0009` `nop` over `bra 0x060b0994`, and `0x060b02a8 = 0xe2XX` `mov #mode, r2`) plus `kRequestedRoundWord` (`0x060dbb8a`) and `kRequestedStageWord` (`0x060dbb8c`) allows `mode 00` and `APT.BIN` GFS loading to complete normally and then falls directly through `APT.BIN`'s normal exit path into any target mode/stage (`mode 06` for any of the 25 `R*.BIN` scenes, `mode 03` for `BPT.BIN` Cinepak, etc.) with **zero controller input**.
- **Tooling (`tools/capture_mednafen.py`, `tools/test_capture_mednafen.py`)**:
  - Added `build_jump_cheats(mode, round_num, stage_num)` and CLI flags `--jump-mode`, `--jump-round`, `--jump-stage`; `37/37` Python unit tests pass.
- **Frame-locked full-frame (`320x224`) Mednafen Saturn reference results (`work/astal/m3-ref-mednafen-*/`)**:

| Scene / Overlay | Mednafen Capture Dir | Sampled Seconds (`sec-022..026`) | Best `astal` Frames | `MAD` | Bit-for-Bit Exact Pixels (`diff == 0`) | `% Within 8` | Mean RGB Bias |
|---|---|---|---|---|---|---|---|
| `R11.BIN` (*Crystal Forest* Stage 1: god rays & shadow) | `work/astal/m3-ref-mednafen-r11/` | `sec-024..026` | `f-000701`, `761`, `821` | **`0.0000`** | **`100.00%`** (`71,680/71,680`) | **`100.00%`** | `[0.0, 0.0, 0.0]` |
| `R12.BIN` (*Into the Darkness*: `SFCCMD` CRAM MSB light shafts) | `work/astal/m3-ref-mednafen-r12/` | `sec-023..026` | `f-000649`, `708`, `768`, `828` | **`0.0000`** | **`100.00%`** (`71,680/71,680`) | **`100.00%`** | `[0.0, 0.0, 0.0]` |
| `R22.BIN` (*Volcanic Valley*: fire dragon & post-CC colour offset) | `work/astal/m3-ref-mednafen-r22/` | `sec-022..026` | `f-000614`, `674`, `733`, `793`, `853` | **`0.0000`** | **`100.00%`** (`71,680/71,680`) | **`100.00%`** | `[0.0, 0.0, 0.0]` |
| `R64.BIN` (*Final Boss* Jerado) | `work/astal/m3-ref-mednafen-r64/` | `sec-022..026` | `f-000592`, `652`, `711`, `771`, `831` | **`0.0000`** | **`100.00%`** (`71,680/71,680`) | **`100.00%`** | `[0.0, 0.0, 0.0]` |
| `BPT.BIN` (Mode 03 Cinepak anime intro video) | `work/astal/m3-ref-mednafen-bpt/` | `sec-022..025` | `f-000637`, `696`, `756`, `776` | **`0.0000`** | **`100.00%`** (`71,680/71,680`) | **`100.00%`** | `[0.0, 0.0, 0.0]` |
| `R31.BIN` (*The River of Dreams*: `CRMD=1` gradation gate) | `work/astal/m3-ref-mednafen-r31/` | `sec-022..026` | `f-000613`, `673`, `732`, `792`, `852` | **`0.0034`..`0.0075`** | **`99.56%`..`99.61%`** | **`100.00%`** | `[-0.002, 0.001, 0.001]` |
| `APT.BIN` (Mode 02 opening artwork: `31:1` CC ratio) | `work/astal/m3-ref-mednafen-apt/` | `sec-023..025` | `f-000684`, `739`, `799` | **`0.6268`..`2.0564`** | **`98.18%`..`99.29%`** | **`98.18%`..`99.29%`** | `[0.338, 0.415, 0.263]` |

### Expanded 18-Scene / 75-Checkpoint Mednafen Reference Suite, `APT`/`R31` Spatial Diff Audit, and `tools/check_ref_parity.py`

- **Expanded `scenes-play/` Mednafen capture catalog (`18` scenes, `75` frame-locked checkpoints)**:
  - Captured and frame-aligned all remaining 11 `scenes-play/` stages (`r13`, `r14`, `r21`, `r23`, `r24`, `r33`, `r41`, `r42`, `r43`, `r51`, `r53`) via `tools/capture_mednafen.py --jump-mode 6 --jump-round <R> --jump-stage <S>` alongside `apt`, `bpt`, `r11`, `r12`, `r22`, `r31`, and `r64` (`work/astal/m3-ref-mednafen-*/`, summary `work/astal/m3-ref-mednafen-11stages-summary.json`, precomputed RGBA SHA-256 catalog `work/astal/m3-ref-catalog-shas.json`).
  - **12 of 18 scenes (`51 / 75` checkpoints)** achieve **`100.00%` bit-for-bit pixel-exact agreement (`MAD = 0.0000`, `max_delta = 0`, `71,680 / 71,680` pixels identical)**: `BPT.BIN` (`4` cps), `R11.BIN` (`3` cps), `R12.BIN` (`4` cps), `R13.BIN` (`4` cps), `R22.BIN` (`5` cps), `R24.BIN` (`5` cps), `R33.BIN` (`5` cps), `R42.BIN` (`3` cps), `R43.BIN` (`5` cps), `R51.BIN` (`3` cps), `R53.BIN` (`5` cps), and `R64.BIN` (`5` cps).

| Scene | Overlay / Stage | Checkpoints (`sec -> astal_frame`) | Exact Pixel-Match % (`diff == 0`) | `% Within 8` | `MAD` Range | Max Delta | Mean RGB Bias (`sec-024`) |
|---|---|---|---|---|---|---|---|
| `apt` | Mode 02 (`APT.BIN` opening artwork) | `23->684, 24->739, 25->799` (3) | `98.18% – 99.29%` | `98.18% – 99.29%` | `0.6268 – 2.0564` | `240` | `[0.338, 0.415, 0.263]` |
| `bpt` | Mode 03 (`BPT.BIN` Cinepak intro) | `22->637, 23->696, 24->756, 25->776` (4) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r11` | Round 1-1 (`R11.BIN` *Crystal Forest*) | `24->701, 25->761, 26->821` (3) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r12` | Round 1-2 (`R12.BIN` *Into the Darkness*) | `23->649, 24->708, 25->768, 26->828` (4) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r13` | Round 1-3 (`R13.BIN` *The Sacred Tree*) | `23->649, 24->708, 25->768, 26->828` (4) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r14` | Boss 1 (`R14.BIN` *Belz*) | `24->719, 25->779, 26->839` (3) | `99.28% – 99.54%` | `99.28% – 99.54%` | `0.0683 – 0.1884` | `60 – 120` | `[-0.035, -0.007, -0.162]` |
| `r21` | Round 2-1 (`R21.BIN` *Volcanic Valley I*) | `23->639, 24->698, 25->758, 26->818` (4) | `98.13% – 98.79%` | `98.19% – 100.00%` | `0.0175 – 0.4663` | `4 – 76` | `[-0.970, -0.175, -0.037]` |
| `r22` | Round 2-2 (`R22.BIN` *Volcanic Valley II*) | `22->614, 23->674, 24->733, 25->793, 26->853` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r23` | Round 2-3 (`R23.BIN` *Sea of Clouds*) | `22->616, 23->676, 24->735, 25->795, 26->855` (5) | `99.34% – 99.36%` | **`100.00%`** | `0.0035 – 0.0038` | `2` | `[0.004, 0.001, 0.007]` |
| `r24` | Boss 2 (`R24.BIN` *Cavern Vortex*) | `22->607, 23->667, 24->726, 25->786, 26->846` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r31` | Round 3-1 (`R31.BIN` *The River of Dreams*) | `22->613, 23->673, 24->732, 25->792, 26->852` (5) | `99.56% – 99.61%` | **`100.00%`** | `0.0034 – 0.0075` | `5` | `[-0.002, 0.001, 0.001]` |
| `r33` | Round 3-3 (`R33.BIN` *The Forest Fiend*) | `22->621, 23->681, 24->740, 25->800, 26->860` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r41` | Round 4-1 (`R41.BIN` *Glacial Rift*) | `23->637, 24->696, 25->755, 26->816` (4) | `98.48% – 99.33%` | `98.48% – 99.43%` | `0.0694 – 0.3036` | `15 – 34` | `[-0.143, -0.150, -0.155]` |
| `r42` | Round 4-2 (`R42.BIN` *The Crystal Palace*) | `24->692, 25->753, 26->813` (3) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r43` | Boss 4 (`R43.BIN` *Geist*) | `22->588, 23->648, 24->708, 25->767, 26->828` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r51` | Round 5-1 (`R51.BIN` *The Plains of Destiny*) | `24->697, 25->758, 26->818` (3) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r53` | Boss 5 (`R53.BIN` *Dark Astal*) | `22->586, 23->646, 24->704, 25->764, 26->824` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |
| `r64` | Final Boss (`R64.BIN` *Jerado*) | `22->592, 23->652, 24->711, 25->771, 26->831` (5) | **`100.00%`** | **`100.00%`** | **`0.0000`** | `0` | `[0.0, 0.0, 0.0]` |

- **`APT.BIN` spatial difference map & `31:1` colour-calculation investigation (`work/astal/m3-diag-apt-r31-spatial/`)**:
  - Generated lossless PNG spatial difference maps `apt-diff-sec-024-vs-f000739.png` (`510 / 71,680` differing px = `0.711%`, **`99.289%` bit-for-bit identical**) and `apt-diff-sec-025-vs-f000799.png` (`770 / 71,680` differing px = `1.074%`, **`98.926%` bit-for-bit identical**).
  - Connected-component BFS clustering confirms all `510` differing pixels in `sec-024` and `770` differing pixels in `sec-025` are partitioned into **14 and 15 small (`4x4`–`14x14`) VDP1 floating light-mote/sparkle sprite clusters**, while `100.00%` of the surrounding `320x224` VDP2 `NBG0`/`NBG1` `31:1` (`CCRNA=0`) colour-calculated artwork is **bit-for-bit identical (`diff == [0, 0, 0]`)**. The localized sprite-mote offset is a 1-frame sub-timer phase difference between HLE BIOS boot duration and full Saturn BIOS boot duration, not a `31:1` colour-calculation error.
- **`R31.BIN` and localized particle-band residual audit (`work/astal/m3-diag-apt-r31-spatial/r31-diff-sec-024-vs-f000732.png`)**:
  - On `R31.BIN` (`sec-024` vs `f-000732`, `MAD = 0.0036`, `99.614%` exact, `100.00% <= 8`), **223 of 224 scanlines** (`y = 0..191` and `y = 193..223`, `71,360 / 71,360` px) are **`100.00%` bit-for-bit identical (`diff == [0, 0, 0]`)**. All `277` differing pixels (`max_delta = 5`) lie on the single waterline boundary scanline `y = 192`.
  - Bounding-box audits of the remaining non-zero-MAD stages confirm localized entry/particle sub-timer bands while `>98.1%` of each frame is `100.00%` bit-for-bit identical: `R14` (`332` px = `0.463%` in `x=[124..182], y=[182..191]`), `R21` (`1,156` px = `1.613%` in `x=[0..148], y=[156..182]`), `R23` (`476` px = `0.664%`, `max_delta=2` in `x=[0..51], y=[110..125]`), and `R41` (`477` px = `0.665%` in `x=[31..128], y=[160..175]`). No new hardware-accuracy defect was found, and no renderer code was altered.
- **Automated Mednafen Reference Regression Harness (`tools/check_ref_parity.py`, `tools/test_check_ref_parity.py`)**:
  - Encodes all 18 scenes and 75 checkpoints (`--suite core` for the 7-scene core set; `--suite extended` for all 18 scenes / 75 checkpoints).
  - Validates `capture.json` metadata (`codec`, `video_stream` width/height, `extracted_frames`, `mov_deleted`), exact `(224, 320, 3)` dimensions, reference RGBA SHA-256 integrity, candidate RGBA SHA-256, `pct_exact`, `pct_within_8`, `mad`, zero runtime warnings, and `SATRECOMP_TEST_WRITES` application, and deletes non-checkpoint intermediate candidate screenshots.
  - Verified `python3 tools/check_ref_parity.py --suite extended --jobs 4` passes all **18/18 scenes (`75/75` checkpoints)** (`work/astal/ref-parity-bcyoun3m/report.json`), alongside `40/40` Python unit tests, `python3 tools/check_runtime.py --test all` (`5/5` `runtime_video` + `runtime_cd`), and `python3 tools/check_gpu_parity.py --suite core` (`4/4` PASS, `work/astal/gpu-parity-sz19ucn6/report.json`).

### Milestone 3 completion pass (2026-12-02)

Four parallel investigations (video residuals, audio reference, power-on-to-credits coverage, video follow-up). Full write-ups and evidence (ignored): `work/astal/m3-final/{video,video2,audio,coverage}-report.md`. Baseline rerun before changes: `work/astal/ref-parity-uc_9ml6c/report.json` (18/18, 6 scenes non-exact).

**Method change.** Mednafen was re-captured at full frame rate for the investigated scenes. Every astal frame was compared with every reference frame, so a residual can now be classified: a constant per-frame difference is a rendering defect, and a time or state shift is not. Captures are deterministic: old `sec-024` equals the new full-rate frame `m-01405`. Astal runs at about 59.83 reference fps when mapping later seconds (`tools/align_ref_frames.py`). An apparent R33 mismatch from 34 to 57 s came only from mapping at 60 or 59.94 fps; at 59.83 those seconds are 100% exact.

**Renderer fix: sprite shadow vs colour calculation** (`tools/patches/satrecomp-vdp2-color-calc.patch`, and the HLSL copy in `satrecomp-zzzzzz-d3d11-backend.patch`; software `ComposeLine` and `compose.frag`; test `testShadowAfterCcAndPriority`).
- The shadow is now applied to the blended pixel after colour calculation, and only as the top layer allows.
- It no longer darkens a layer that has higher priority than the shadow sprite.
- Per-pixel dumps reproduce the reference exactly, e.g. r23 (115,1) (12,7,31) and r41 (166,100) (88,87,80).
- r14, r21, r23, r41 and the R11 autodemo sec-40 shadow (rows 156 to 158) are now 100.00% exact.
- boot.txt `hash_log_sha256` is unchanged (`382e84c9...`). Stage frames containing shadow plus colour calculation get new hashes, legitimately.

**Proven non-defects, proposed for owner approval** (`docs/HUMAN_CHECKS.md`):
- **R31 row 192 only, max channel delta 5.**
  - The RBG0 coefficient table has 192 entries but the window shows 193 lines, so line 192 reads VDP2 VRAM byte 0x18300, which the game never writes.
  - On a real-BIOS boot that longword holds `0x0D0A0D13` left by the BIOS boot animation; it is present in Mednafen VRAM at 4 s, before the game runs. The HLE BIOS leaves it 0.
  - Substituting the value reproduces 320/320 pixels. Matching it would need BIOS-derived data (rule 1).
- **Title fade (mode 08 sec 20, R91 sec 45), max delta 4, about 33 frames.**
  - The colour-offset writes (+4 per frame at VBlank-in) match the reference.
  - The reference drops one game frame during the fade, so content trails the fade by one frame; the port drops none.
  - An interpreter run with per-instruction cycle cost ×1.6 reproduces the reference 250/250 frames, against 215 unscaled.
- **R43 idle run after about 27 s.**
  - Exact until reference frame m-01538. The first differences are objects one animation frame apart; 219 of 276 differing regions are explained by a 1 to 4 frame shift.
  - Under load the reference drops 39 frames to the port's 22. ×1.6 cycle cost stays exact to about 44 s.
  - Cause: the CPU cost model is nominal per instruction, with no bus wait states.
- **APT (mode 02) VDP1 light motes, 98.18 to 99.29% exact.**
  - The VDP2 artwork is bit-exact. The mote state diverges from the first frame; no astal frame f619 to f798 matches.
  - Uniform cycle scaling (3/2, 5/3, 8/5) does not fix it (0/90 frames). The cause is open: the HLE-vs-real BIOS boot path or CD timing. Stopped after two attempts.

**Not adopted: a bus-accurate CPU cost model.** It would remove the fade and early R43 differences. It needs full regeneration of translated code and would change lag-frame behaviour everywhere, so every exact scene would need re-checking. A uniform scale is too crude to ship.

**Coverage: power-on to credits** (`work/astal/m3-final/coverage-report.md`).
- **Stage order:** the table at 060C2830, indexed by 060DBD28, gives R11 R12 R14 R13 R31 R33 R21 R22 R23 R24 R41 R42 R43 R51 R53 R64; row 16 is the ending row.
- **Mode-05 transitions:**
  - The interludes R19/R29/R39/R49 follow the bosses R14/R33/R24/R43.
  - CPT.BIN follows R53, then R64.
  - The R96 ending and R97 credits (about 18,800 frames, run to completion) follow R64, then R91, BPT and the title (mode 09). Secret Mode is set.
  - Death with no lives leads to R95 game over/continue.
- **Clear write:** longword 060DBBBC is never written by the game. Its low word at 060DBBBE = 1 makes mode 05 treat the stage as cleared, and is the documented forced-clear write. R52.BIN is named in A0SYS but absent from the disc.
- **New movies:**
  - `chain-to-credits.txt`: 66,000 frames with write `2100:060DBBBE:0001`. All transitions are the game's own.
  - `gameover-r14.txt` and `continue-r14.txt`: 9,000 frames each. The death is natural, from a forced R14 start with one life.
- **New blocks:** 498 records from the ending, credits and game-over/continue code. Unioned by address and exact bytes into `work/astal/blocks.txt`: 89,845 records at 63,744 addresses; previous copy `blocks-pre-m3final.txt`.
- **Replay after rebuild:** game over and continue have 0 fallbacks and 3 identical native runs (`coverage-gameover-r14-44ntz74p`, `coverage-continue-r14-w17d77l3`). The full chain (66,000 frames) also passes: 0 fallbacks, interpreter/block-only/3 native hashes identical (`coverage-chain-to-credits-dzwwu3ej`). Wine checkpoint after the HLSL change: boot.txt and scenes-play/r41 match Linux exactly (`coverage-boot-dweumoua`, `coverage-r41-5_jb02c8`). Note: `work/wine-prefix` and `work/astal/wine-prefix-smoke` are incompletely initialised (Wine user32 cannot load zlib1.dll); use a working prefix such as the main checkout's `work/astal/wine-prefix-3` with the bundled `work/deps/wine/usr/lib/x86_64-linux-gnu/wine/wine` (the `usr/bin/wine64-stable` wrapper points at a system path).

**Reference suite** (`tools/check_ref_parity.py`):
- Now 36 cases: `--suite extended` keeps the original 18; `--suite scenes` adds R19/R29/R39/R49, R91, R94, R95, R96, R97, the ending, CPT after R53, mode 05/07/08/09/04 and late R11/R64.
- Merged build: 36/36 PASS, 210 checkpoints (`work/astal/ref-parity-bxibjr52/report.json`). Every checkpoint is 100.00% exact except APT.
- Default timeout raised to 900 s; cases that save every frame exceeded 180 s under 6 jobs.
- **Not reference-compared:** LOG.BIN (the mode-01 jump is black in both emulators), the Options screens, R97 after about 56 s, and CPT after 95 s. The interludes, ending and credits are compared via jump entry, not via the natural chain.

**Audio reference** (`tools/check_audio_ref.py`, 13 unit tests; `work/astal/m3-final/audio-ref-gxco5i4a/report.json`).
- 18/18 scenes pass. Six (r14, r24, r31, r33, r53, r64) pass only under one known exception.
- **Exception — CD seek time:** `machine/cd.cpp` reads (0x10) and seeks (0x11) with no seek delay. Streamed stage music, which is PCM from the data track, starts 0.19 to 0.39 s early after seeks of 63k to 138k sectors.
  - Short seeks (12k sectors or less) agree within ±0.016 s.
  - Picture and frame-tied effects are unaffected.
  - A deterministic seek model would lengthen every load and re-baseline every movie, frame-indexed write and hash. Left for an owner decision.
- **Levels:** a uniform +1.48 dB vs Mednafen, which reference matches hardware unknown. Stereo balance within 0.05 dB; octave bands within 1.45 dB.
- No sound-chip voice, envelope or effect defect was found. The private SCSP library was not needed or integrated.
- CD-DA (track 2) was never requested by any tested scene. The Audio menu's "CD audio volume" therefore does not affect stage music.

## Milestone 4 — Frame Pacing, 60 / 90 / 120 fps Interpolation & VSync / VRR

Graphics fix category: `Performance` (opt-in presentation-rate interpolation above 60 Hz, defaulting to `Off` so original ~60 Hz pixels and logic timing remain untouched).

### 1. Empirical Tick-Rate & Cutscene Cadence Measurement

- Measured `kFrameCounterLong` (`0x060dbb4c`) vs VBLANK ticks across `mode01-logo`, `mode02-apt`, `mode03-bpt`, `mode05-cpt`, `mode08-title`, `stage-r11`, `stage-r31`, `boss-r14`, and `boss-r64` via `SATRECOMP_PEEK`:
  - All SH-2 main-loop modes and all 25 `R*.BIN` overlays advance logic at **1 tick per NTSC VBlank (~59.8261 Hz in `satrecomp`, 60 Hz nominal)** (`119/119` counter increments across 120 active ticks; `APT.BIN` runs its own internal 60 Hz VBlank loop).
  - Inspected all 3 Sega FILM / Cinepak `.CPK` streams on disc (`APT.CPK`, `BPT.CPK`, `CPT.CPK`): all are `320x224` encoded at **15.00 fps** (`time_scale=30, dur=2` in `APT.CPK`/`BPT.CPK`; `time_scale=600, dur=40` in `CPT.CPK` — 1 new video frame per 4 NTSC VBlanks).

### 2. Astal Sprite-List Builder & Stable Object-Slot Identity Tracking

- Reverse-engineered Astal's sprite queue in `A0SYS.BIN` (`games/astal/src/addresses.h`) and verified exact `0x000C0 + k * 0x20` VDP1 VRAM command addresses against `SATRECOMP_VDP1_DUMP` at frame 760:
  - `kCurrentObjectPtr` (`0x060dc6c4`), `kSpriteQueueCopyCmd` (`0x060b9b04`), `kSpriteQueueReset` (`0x060b9b34`), `kSpriteQueueFlush` (`0x060b9b5e`), `kSpriteQueueAdd0..9` (`0x060b9dac..0x060babc0`), `kSpriteDmaQueueCount` (`0x060d2ee0`), `kSpriteQueueCount` (`0x060d2ee4`), `kSpriteQueueCommands` (`0x060d37ec`), `kSpriteZBucketTable` (`0x060d57ec`), `kSpriteZBucketCounts` (`0x060d77ec`), `kSpriteTopBucketTable` (`0x060d78ec`), `kSpriteTopBucketCount` (`0x060d79fc`).
- Registered 12 read-only observer lifts in `games/astal/src/astal_game.cpp` (`ObserveSpriteQueueReset`, `ObserveSpriteQueueFlush`, `ObserveSpriteQueueAdd0..9` — all returning `false` so original recompiled SH-2 code always runs unaltered with `lifted routines run 0 times`).
- Updated `satrecomp::Call()` (`runtime/recomp.cpp`) so observer lifts returning `false` execute and continue cleanly into the native callee without altering cycle/call accounting.
- Added `Game::commandIdentity(vdp1Address)` and `Game::disallowInterpolation()` callbacks (`runtime/game.{h,cpp}`):
  - `QueryCommandIdentity` maps each emitted VDP1 command address to `(objectPtr << 16) | perObjectDrawOrdinal` for stable cross-tick matching independent of Z-bucket sort order.
  - `DisallowInterpolation` snaps cleanly on mode/round/stage transitions, Cinepak cutscenes (`mode == 3` or `mode == 5 && state == 0x0d`), and gameplay pause.

### 3. Decoupled Presentation, `FramePacer`, VDP1/VDP2 Interpolation & VSync/VRR (`tools/patches/satrecomp-z-frame-pacing-interp.patch`)

- **`port/frame_pacer.h`**: Added `FrameRateMode` (`Off`, `Fps60`, `Fps90`, `Fps120`, `MatchDisplay`) and `FramePacer` with monotonic fixed-step simulation deadlines (`kNtscTickNs = 1e9 / 59.8261`), `ConsumeDueTicks()`, `ShouldPresent()`, `InterpolationAlpha()`, and `NextWakeNs()`. Game logic speed never scales with display/target refresh rate.
- **VDP1 & VDP2 Interpolation (`video/renderer.{h,cpp}`, `video/layers.cpp`, `video/raster.cpp`, `video/frame.h`, `video/gpu.{h,cpp}`)**:
  - Latches `m_displayCommands` / `m_prevDisplayCommands` and `m_displayVram1` inside `SwapFramebuffer()`, phase-locked to the VDP1 buffer actually displayed alongside tick `T`'s VDP2 layers.
  - Matches VDP1 sprites by stable `identity` (from `Game::commandIdentity`), interpolating positions/scales/distortion vertices while never interpolating animation frame (`CMDSRCA`), palette (`CMDCOLR`), or priority; snaps on spawn, death (no ghosting), animation/palette change, teleport/wrap (`> 48` px), scene cut, or camera cut (`> 64` px).
  - Interpolates per-line VDP2 scroll positions and zoom factors with wrap-aware arithmetic (and `RBG0` perspective floor lines).
  - Software mode renders into scratch `m_interpFB` + `m_interpFramebuffer`; GPU mode renders into scratch `m_spritesInterp` (`Frame::directDisplayDraw = true`), leaving double-buffered simulation state untouched.
- **Options & VSync/VRR (`port/port.h`, `port/main.cpp`, `port/frontend_sdl.cpp`, `runtime/game.cpp`)**:
  - Added Display options `"frame_rate"` (`Off|60|90|120|Match display`, default `Off`) and `"vsync"` (`Off|On`, default `Off`), with `--features` accepting case-insensitive choice names (`frame_rate=120`, `vsync=On`) as well as indices.
  - Wired `SDL_GPU_PRESENTMODE_VSYNC` vs `IMMEDIATE`/`MAILBOX` and `SDL_SetRenderVSync()` for VSync/VRR switching, plus `--interp-shot-every N:PREFIX` for headless mid-frame verification.
  - Exported all Milestone 4 `satrecomp` changes to `tools/patches/satrecomp-z-frame-pacing-interp.patch` (`1,331` lines; verified forward-apply on patched base and reverse-apply on `third_party/eval/satrecomp`).

### 4. Milestone 4 Verification Results

- **Unit & Timing Acceptance (`tests/runtime_video.cpp`, `python3 tools/check_runtime.py --test all`)**:
  - `runtime_cd`: PASS.
  - `runtime_video`: **`8/8` tests passed (`gpu=yes`)**, including:
    - `testInterpStableIdentityAndSnap`: verifies stable object-ID matching across reordered VDP1 command slots, animation-change snap, teleport snap (`> 48` px), and zero ghosting on despawn (both SW and GPU).
    - `testInterpScrollWrapAndCut`: verifies wrap-aware VDP2 scroll interpolation and camera-cut snap (`> 64` px).
    - `testFramePacer10MinuteWallTime`: simulates a full 10-minute (`36,000`-tick) run across `Off`, `60`, `90`, `120`, and `MatchDisplay` (144 Hz), confirming identical wall-clock duration within 1 tick (`16.715 ms`) and exact presentation counts.
- **Per-Tick Hash Identity (`frame_rate=120` vs `90` vs `60` vs `Off`) & Active-Motion Interpolation**:
  - `boot.txt` (900f, SW), `gameplay-probe.txt` (2450f & 2700f, SW + GPU Vulkan), and `mode03-bpt.txt` (1350f, SW): bit-for-bit identical per-frame hash logs across `Off`, `60`, `90`, and `120`, with `0` interpreter fallbacks and `0` lifted routines run.
  - Active-motion mid-frame captures (`work/astal/m4-interp-verify/`, `gameplay-probe.txt` frames 2450 & 2700): confirms non-zero smooth interpolation in both SW (`frame 2450: 26,924/71,680 px = 37.56%, MAD=6.589`; `frame 2700: 20,725/71,680 px = 28.91%, MAD=4.091`) and GPU Vulkan (`frame 2450: 26,924 px, MAD=6.588`; `frame 2700: 20,725 px, MAD=4.091`), with identical SW-vs-GPU parity on interpolated frames (`frame 2450 MAD=0.0618`, `frame 2700 MAD=0.0285`).
- **Regression Suites & Cross-Platform Windows/Wine**:
  - `python3 -m unittest discover -s tools -p 'test_*.py'`: `40/40` PASS.
  - `python3 tools/check_gpu_parity.py --suite core`: `4/4` PASS (`work/astal/gpu-parity-atrtyk3c/report.json`).
  - `python3 tools/check_ref_parity.py --suite core`: `7/7` stages (`29/29` checkpoints) PASS (`work/astal/ref-parity-_7pdy_b2/report.json`).
  - MinGW-w64 Windows cross-build (`build/astal-windows/astal.exe`) compiled cleanly with zero warnings; headless/muted Wine smoke test (`boot.txt` 900f) confirmed `--list-features` (`frame_rate`, `vsync`), bit-for-bit identical Wine `120` vs `60` hashes, and exact Wine-vs-Linux `120` hash parity.
  - Human visual/playtest check logged in `docs/HUMAN_CHECKS.md`.

## Milestone 5 — Resolution up to 4K, Unaltered Pixels & Fullscreen Modes

Graphics fix category: `Renderer parity` / `Hardware accuracy` (default output is unaltered native Saturn pixels scaled by integer multiples with point sampling; optional high-res VDP1/VDP2 enhancement and non-integer scaling modes default to off).

### 1. Native-Pixel Default, Scaling Modes & Aspect Ratio (`tools/patches/satrecomp-zz-resolution-scaling.patch`)

- **Default unaltered-pixel pipeline (`video/gpu.{h,cpp}`, `port/main.cpp`, `port/frontend_sdl.cpp`)**:
  - Updated `display_scaling` choices to `Integer` (default `0`), `Fit (sharp-bilinear)` (`1`), `Fit (nearest)` (`2`), and `Smooth` (`3`).
  - Updated `display_shape` choices to `4:3` (default `0`, NTSC aspect ratio), `Square pixels` (`1`, exact `NxN` integer pixel blocks), and `Fill` (`2`, stretch off by default).
  - Updated `FitPicture()` in `video/gpu.cpp` so `Integer` scaling computes the largest whole multiple of native lines (`224`) that fits in both dimensions, centred:
    - `1080p` (`1920x1080`): `4x = 896` lines (`1280x896` Square pixels, `1195x896` 4:3 NTSC).
    - `1440p` (`2560x1440`): `6x = 1344` lines (`1920x1344` Square pixels, `1792x1344` 4:3 NTSC).
    - `2160p` (`3840x2160`): `9x = 2016` lines (`2880x2016` Square pixels, `2688x2016` 4:3 NTSC, with small top/bottom bars).
  - Updated `Gpu::Present()` and `showSoftware()` (SDL_Renderer) to use point sampling (`SDL_GPU_FILTER_NEAREST` / `SDL_SCALEMODE_NEAREST`) for `Integer` and `Fit (nearest)`, 2-pass sharp-bilinear (Pass 1: exact integer `NEAREST` prescale into `m_sharpTex`/`sharpTexture`; Pass 2: `LINEAR` fit-height blit) for `Fit (sharp-bilinear)`, and `LINEAR` for `Smooth`.
- **Optional High-Res VDP1/VDP2 Enhancement (`high_res_sprites`, default `Off`)**:
  - Added `"high_res_sprites"` (`"High-res sprites & zoom (enhancement)"`, `Off|On`, default `Off`) and `Gpu::SetHighRes(bool)`.
  - When `Off` (default), `Gpu::SizeFor()` renders at native Saturn resolution (`320x224`) with `internalScale = 1` before point-sampled presentation. When `On`, scaled/rotated VDP1 sprites and zoomed VDP2 planes render directly at output resolution using point-sampled original texels.
- **Windowed, Borderless & Exclusive Fullscreen + Display Resolution List**:
  - Added `"display_mode"` (`Windowed` | `Borderless fullscreen` | `Exclusive fullscreen`, default `Windowed`) and `"fullscreen_res"` (`Desktop` | `1920x1080` | `2560x1440` | `3840x2160`, dynamically appended with unique `WxH` modes from `SDL_GetFullscreenDisplayModes(SDL_GetPrimaryDisplay())` at startup).
  - Wired `SDL_GetClosestFullscreenDisplayMode()` + `SDL_SetWindowFullscreenMode()` + `SDL_SetWindowFullscreen()` for live switching and `F11` / `Alt+Enter` toggling.
  - Exported all Milestone 5 `satrecomp` changes to `tools/patches/satrecomp-zz-resolution-scaling.patch` (`469` lines; verified forward-apply on patched base and reverse-apply on `third_party/eval/satrecomp`).

### 2. Milestone 5 Verification Results

- **Runtime & Fit-Rect Unit Tests (`tests/runtime_video.cpp`, `python3 tools/check_runtime.py --test all`)**:
  - `runtime_cd`: PASS.
  - `runtime_video`: **`9/9` tests passed (`gpu=yes`)**, including `testIntegerScalingAndFitRects` verifying `1080p`/`1440p`/`2160p` `FitPicture()` rects across `Integer`, `Square pixels`, `4:3`, `Fit (sharp-bilinear)`, and `Fill`, plus synthetic GPU `1x` / `4x` / `9x` exact integer-scale downsampling (`0` differing pixels) and `SetScale(4)` high-res rendering.
- **Real-Game `1x` / `4x` / `9x` Integer-Scale Acceptance (`work/astal/m5-accept-scales/`)**:
  - Verified across 6 Astal scenes (`apt @700`, `r11 @2400`, `r12 @2400`, `r22 @2400`, `r31 @2400`, `r64 @2400`) in GPU Vulkan mode (`--internal-scale 1`): `1x` (`320x224`), `4x` (`1280x896`), and `9x` (`2880x2016`) produce **100% uniform `NxN` pixel blocks** and downsampling by `4x` and `9x` reproduces the `1x` native frame with **`0` differing pixels** on all 6 scenes.
- **Regression Suites & Cross-Platform Windows/Wine**:
  - `python3 -m unittest discover -s tools -p 'test_*.py'`: `40/40` PASS.
  - `python3 tools/check_gpu_parity.py --suite core`: `4/4` PASS (`work/astal/gpu-parity-avpt6hyb/report.json`).
  - `python3 tools/check_ref_parity.py --suite core`: `7/7` stages (`29/29` checkpoints) PASS (`work/astal/ref-parity-qf0ck66p/report.json`).
  - MinGW-w64 Windows cross-build (`build/astal-windows/astal.exe`) compiled cleanly with zero warnings; headless/muted Wine smoke test (`boot.txt` 900f) confirmed all Display options in `--list-features` and exact Wine-vs-Linux hash parity.
  - Human visual/playtest check logged in `docs/HUMAN_CHECKS.md`.

## Milestone 6 — Widescreen (16:9 / 16:10, HUD Anchoring & Per-Stage Pillarbox)

Graphics fix category: `Compatibility` / `Renderer parity` (opt-in wider view at the same pixel scale, defaulting to `4:3` so original 4:3 pixels and determinism are untouched).

### 1. Stage Art, VDP2 Map Width & 21:9 Feasibility Audit

- Audited `A0SYS.BIN`'s resident NBG0 tile-column streamer (`kScrollUpdate = 0x060b3208`, init `0x060b2f76`):
  - Standard zoom allocates a `32`-tile (`512` px) scrolling buffer with a `3`-tile (`48` px) pre-stream margin on each side (`768` px / `48` tiles in zoomed-out `R11` sections).
  - `16:9` (`398x224`, `extra = 39` px/side) and `16:10` (`358x224`, `extra = 19` px/side) both fit strictly inside the `48` px pre-stream margin without showing wrapped tiles during scrolling.
  - `21:9` (`~522x224`, `extra = 101` px/side) exceeds the `512` px VDP2 scroll plane width and wraps on 512 px planes, so `21:9` is intentionally excluded per `PLAN.md` item 6.
- Visually and numerically audited all 16 gameplay/boss stages (`work/astal/m6-sweep-raw/`) plus non-gameplay modes:
  - **10 scrolling action stages (widescreen enabled)**: `R11` (*Crystal Forest*), `R12` (*Into the Darkness*), `R13` (*The Sacred Tree*), `R21` (*Volcanic Valley I*), `R22` (*Volcanic Valley II*), `R23` (*Sea of Clouds*), `R31` (*The River of Dreams*), `R41` (*Glacial Rift*), `R42` (*The Crystal Palace*), `R51` (*The Plains of Destiny*).
  - **6 single-screen boss arenas (stay 4:3 pillarboxed)**: `R14` (*Belz* — unmapped magenta VRAM outside `0..320`), `R24` (*Cavern Vortex* — 320px floor ends at sides), `R33` (*The Forest Fiend*), `R43` (*Geist* — white unmapped side borders), `R53` (*Dark Astal* — 320px sky backdrop ends at sides), `R64` (*Jerado* — 320px arena floor/cone ends at sides).
  - **Non-gameplay scenes (stay 4:3 pillarboxed)**: modes `00/01/02/03/04/07/08/09`, `mode 05 state 0x0d` (`CPT.BIN` Cinepak), and overlays `R19/R29/R39/R49/R91/R94/R95/R96/R97`.

### 2. Runtime & Game-Side Implementation (`tools/patches/satrecomp-zzz-widescreen.patch`, `games/astal/src/astal_game.cpp`)

- **Runtime (`third_party/eval/satrecomp`, exported to `tools/patches/satrecomp-zzz-widescreen.patch`, `320` lines, reverse-check verified)**:
  - Added `Game::wideBaseWidth` (`320` for Astal), `satrecomp::WideExtra()`, `Renderer::SetPillarboxExplicit()` (so NBG-only 2D stages like `R12`/`R13`/`R41`/`R42` widen without requiring `RBG0`), and `Game::widescreenAdjustQuad` (allowing presentation-side VDP1 HUD anchoring and 3-way quad splitting without mutating guest state).
  - Upgraded the `"widescreen"` Display option to multi-choice `4:3` (default) / `16:9` (`398x224`, `extra=39`) / `16:10` (`358x224`, `extra=19`), wired to `--widescreen`, `--aspect W:H`, and `--features widescreen=...`.
- **Game-side hooks (`games/astal/src/addresses.h`, `games/astal/src/astal_game.cpp`)**:
  - Explicit per-mode, per-stage data table `kWidescreenStageTable[]` driving `PillarboxScene()`.
  - **Sprite culling widening**: widens `A0SYS.BIN`'s resident right-edge culling literals (`kSpriteQueueAdd3CullX = 0x060ba122`, `kSpriteQueueAdd4CullX = 0x060ba4b8`, `kSpriteQueueAdd5CullX = 0x060ba660`) from `320` to `320 + extra` when widescreen is active, restoring `320` in 4:3.
  - **Camera level-edge clamps**: shifts Object Slot 4 (`0x060c76f4`) `minCenterX` (`+44`, default `160.0`) inward by `+extra` and `maxCenterX` (`+48`, `levelWidth - 160.0`) inward by `-extra` (including per-tick re-application and step-deficit compensation for stages like `R11`/`R42`/`R51` that re-write `minCenterX = 160.0` each frame), eliminating wrapped/blank left and right level-edge columns.
  - **1:1 VDP1 HUD anchoring (`AdjustAstalHudQuad`)**: identifies Astal's bottom HUD sprites (`texture >= 0x70000`, `y >= 184`), splits the `320x32` ornate golden HUD bar into Left `[0..104]`, Center `[104..216]`, and Right `[216..320]` at exact 1:1 original pixel size via hardware quad clipping, and anchors left/right HUD icons (lives, P1/P2 apples & trays, 1P/2P label, bird oval) flush to the left and right edges while keeping the center crystal gauge centered.
  - Zero guest RAM writes occur when `WideExtra() == 0` (4:3 default), preserving bit-for-bit 4:3 determinism.

### 3. Milestone 6 Verification Results

- **Unit Tests (`tests/runtime_video.cpp`, `python3 tools/check_runtime.py --test all`)**:
  - `runtime_cd`: PASS.
  - `runtime_video`: **`10/10` tests passed (`gpu=yes`)**, including `testWidescreenAndHudSplit` verifying `398x224` NBG-only widening, 3-way HUD anchoring at left/right edges, and pure-black 4:3 pillarboxing.
- **19-Case Widescreen Determinism & Coverage Acceptance (`work/astal/m6-accept/`)**:
  - **`19/19` PASSED** across double-replay determinism (`r1 == r2` per-frame state hashes), exact dimensions (`398x224` in 16:9, `358x224` in 16:10), active left/right margins on all 10 scrolling action stages (`r11-16x9`, `r11-16x10`, `r12`, `r13`, `r21`, `r22`, `r23`, `r31`, `r41`, `r42`, `r51`), and `0.0%` pure-black pillarbox bars on all 6 single-screen boss arenas (`r14`, `r24`, `r33`, `r43`, `r53`, `r64`) plus `boot-apt` and `mode03-bpt`.
- **4:3 Zero-Regression & Cross-Platform Windows/Wine**:
  - `python3 -m unittest discover -s tools -p 'test_*.py'`: `40/40` PASS.
  - `python3 tools/check_gpu_parity.py --suite core`: `4/4` PASS (`work/astal/gpu-parity-0fepjoje/report.json`).
  - `python3 tools/check_ref_parity.py --suite core --jobs 4`: `7/7` stages (`29/29` checkpoints) PASS (`work/astal/ref-parity-ol6ub8e3/report.json`).
  - MinGW-w64 Windows cross-build (`build/astal-windows/astal.exe`) compiled and linked cleanly; headless/muted Wine smoke test (`boot.txt` 900f) verified exact Wine-vs-Linux hash parity.
  - Human per-stage visual/playtest check logged in `docs/HUMAN_CHECKS.md`.

## Milestone 7 — Controllers & Input (DS4 / DualSense / Xbox, Hotplug, 8-Way Stick & Rebinding UI)

- **Implementation (`third_party/eval/satrecomp/port/input_config.h`, `port/main.cpp`, `port/menu.{h,cpp}`, `port/frontend_sdl.cpp`, exported to `tools/patches/satrecomp-zzzz-controllers-input.patch`, `809` lines, reverse-check verified)**:
  - **Community mapping DB**: `RunWindowed()` invokes `recomp::AddGamepadMappings()` on startup for both the executable directory and the user settings directory (`gamecontrollerdb.txt`).
  - **Device recognition & matching menu glyphs**: `DetectPadDeviceType()` recognizes DualShock 4, DualSense, and Xbox controllers (`SDL_GetGamepadType()` + name fallback) and formats both menu hints (`MenuHintStrings`) and Controls rows (`PadInputGlyph`) using matching PlayStation (`Cross/Circle/Square/Triangle/L1/R1/L2/R2/Options/Share/Create`) or Xbox (`A/B/X/Y/LB/RB/LT/RT/Menu/View`) labels.
  - **Radial deadzone + 8-way gate**: Replaced square axis threshold in `ReadGamepad()` with `StickTo8Way()` (`10000 / 32767` ≈ `30.5%` radial deadzone + eight `45°` sectors) alongside the physical D-pad.
  - **Hotplug & Pause on disconnect**: Refactored stable P1/P2 hotplug slots into `GamepadSlotManager` (`slots[2]`, `slotIds[2]`, `slotTypes[2]`, `extraPads`), wired the opt-in `pause_on_disconnect` (`Controls`, `Off|On`, default `Off`) feature to open the pause menu with a player-specific notice when an active P1/P2 controller disconnects mid-game.
  - **Full in-game rebinding UI & per-device persistence**: Added `Controls` menu page (`P1 Gamepad`, `P1 Keyboard`, `P2 Gamepad`, `P2 Keyboard`, `Reset controls to defaults`) with live key/button/trigger capture (`Esc` cancels) and per-device-type persistence (`LoadBindingsForDevice` / `SaveBindingsForDevice` writing `[gamepad1.ds4]`, `[gamepad1.dualsense]`, `[gamepad1.xbox]`, `[keyboard1]`, `[keyboard2]` while preserving unrelated `settings.ini` sections). Confirmed zero rumble calls in codebase.
- **Verification**:
  - **SDL3 virtual joystick C++ acceptance test (`tests/runtime_input.cpp`, `python3 tools/check_runtime.py --test all`)**:
    - `runtime_input`: **`4/4` tests passed** covering DS4/DualSense/Xbox detection & glyphs, radial deadzone + 8-way gate across all 8 sectors, action-based default mappings + P2 keyboard coexistence, and SDL3 virtual joystick add, input isolation, live remap, per-device-type save/reload, remove (slot 0 disconnect without shifting P2), and re-add (refilling lowest free slot with independent device profile).
    - `runtime_cd`: PASS; `runtime_video`: `10/10` PASS (`gpu=yes`).
  - `python3 -m unittest discover -s tools -p 'test_*.py'`: `40/40` PASS (including `test_gamepad_slots.py`).
  - MinGW-w64 Windows cross-build (`build/astal-windows/astal.exe`) compiled and linked cleanly; headless/muted Wine smoke test (`boot.txt` 900f) verified exact Wine-vs-Linux hash parity.
  - Human check with real DualShock 4, DualSense, and Xbox pads over USB and Bluetooth logged in `docs/HUMAN_CHECKS.md`.

### Milestone 8 — Frontend, Options, First-Run Verification, Audio Volumes & Restored Content (2026-11-23)

- **First-run disc picker & strict two-track SHA-256 verification (`third_party/eval/satrecomp/port/disc_verify.h`, `port/main.cpp`, `port/frontend_sdl.cpp`, `launcher/src/description.cpp`, exported to `tools/patches/satrecomp-zzzzz-frontend-disc-audio.patch`, reverse-check verified)**:
  - Implemented zero-dependency FIPS 180-4 SHA-256 (`port::Sha256`) and `port::VerifyAstal3SDisc()` validating both Track 1 (`615,464,304` bytes, `7a5292f0f1752adde56e469828476caa5d0f20201c0bc93449113e2e04acbea0`) and Track 2 (`21,344,400` bytes, `f183038bcb718d53055a2345ab6b169ce963d8fc3f3f39c8904c6cd8afa84e81`) of **Astal (USA) (3S)**, rejecting 1S/2S (Track 1 matches, Track 2 differs), wrong games, and non-2-track/non-`.cue` images with explicit messages.
  - Interactive runs without `--disc` load a cached verified `[disc]` entry from per-user `settings.ini` (re-verifying automatically if path, size, or mtime changes) or launch `RunFirstRunDiscPicker()` (SDL3 native file dialog `SDL_ShowOpenFileDialog` + `SDL_ShowMessageBox` error/retry loop). Added `--verify-disc PATH` CLI option; `OpenDiscFiles()` and `launcher/src/description.cpp` enforce the same 3S check.
- **Overlay menu, per-user `settings.ini` fix, and audio volumes (`port/main.cpp`, `port/frontend_sdl.cpp`, `sound/chip.{h,cpp}`)**:
  - Fixed `Port::Init()` so `opt.settingsPath` defaults to `<DefaultUserDataDir>/settings.ini` (`~/.local/share/astal/settings.ini` on Linux, `%APPDATA%/Astal/settings.ini` on Windows) *before* `satrecomp::LoadFeatures()` runs, ensuring saved settings persist across launches.
  - Added `Audio` menu page with `Master volume` (`audio_master_volume`, applied via `SDL_SetAudioStreamGain`), `CD audio volume` (`audio_cd_volume`), and `Sound chip volume` (`audio_sfx_volume`) in 10% steps (`100%`..`0%`, default `100%`). At default `100%`, SCSP and CD-DA samples pass through with zero arithmetic, preserving bit-exact Milestone 3 audio hashes.
- **Restored content, investigation findings, and QoL (`games/astal/src/astal_game.cpp`)**:
  - All extras default to OFF: `alt_title` (mode `04` `TIT.BIN`, next title/boot), `vhs_logo` (mode `01` `LOG.BIN`, next boot), `debug_display` (`0x060dbb9e`, live runtime toggle), `unlock_stage_select` (`0x060dbbd0`/`0x060dbcb8`, runtime toggle on title screen), `jp_difficulty` (5 HP + unlimited continues, runtime toggle in gameplay), and QoL `skip_logos` (skips opening `APT.BIN` and soft-reset `R91.BIN` straight to `mode 08` or `mode 04` if `alt_title` is on, setting `kTitleResultWord = 1` to match `kMode02OpeningIntro`'s normal exit handoff at `0x060b02b6..0x060b02ba`).
  - **Mode 06 & `"ASS HEAD"` / `"ASS PALETTE"`**: Confirmed `mode 06` (`kMode06SelectedScene`, `0x060b05ea`) is the internal scene-launch dispatcher used by `TIT.BIN` (`mode 04`) when `kTitleResultWord == 0` (already exposed via `alt_title` stage select, not a standalone user mode), and `"ASS HEAD"` / `"ASS PALETTE"` / `"ASS SCHAR"` (`0x060c2cf0..0x060c2d08`) are stripped debug log strings passed to a no-op `rts; nop` stub at `0x060beb94` (not exposed). Unused Mario sprite left untouched.
  - Save states (`SaveState`/`LoadState`, slots 1–9, `Reset game`, `Set/Go to reset point`) are built into the overlay menu and serialize all Astal extra tracking state in `OnState`.
- **Verification**:
  - `python3 tools/check_runtime.py --test all`: `runtime_disc` **`10/10` PASS** (NIST SHA-256 vectors, valid 3S, 1S/2S Track 2 rejection, wrong Track 1, non-`.cue` rejection, `settings.ini` cache hit/miss/invalidation), `runtime_input` `4/4` PASS, `runtime_video` `10/10` (`gpu=yes`), `runtime_cd` PASS.
  - Real disc verification on Linux & Windows/Wine: `--verify-disc` accepts `Astal (USA) (3S).cue` and rejects `1S`/`2S` with clear Track 2 message; `--disc 1S.cue` is rejected before boot.
  - All-extras-off determinism: `boot.txt` (900f) matches Milestone 3 baseline (`work/astal/coverage-boot-bg2n47hl/native-1/hashes.txt`) bit-for-bit on both Linux and Wine; `gameplay-probe.txt` (3,600f) is bit-for-bit deterministic across runs.
  - Every extra/QoL verified headlessly: `skip_logos` (`mode 08` @500f), `skip_logos,alt_title` (`mode 04` @500f), `vhs_logo` (`mode 01` @400f), `debug_display` (`0x060dbb9e=1` @400f), `unlock_stage_select` (`secret=1, stage_select=1` @1050f), `jp_difficulty` (`5/5 HP, 0 continues` @3600f), `audio_sfx_volume=50%` (scales SCSP output), save-state round-trip (`gameplay-probe.txt` save/load @2400f -> frames `2400..2699` bit-for-bit identical), and `settings.ini` persistence.
  - `python3 -m unittest discover -s tools -p 'test_*.py'`: `40/40` PASS; `check_gpu_parity.py --suite core`: `4/4` PASS; `check_ref_parity.py --suite core`: `7/7` (`29/29` checkpoints) PASS.
  - Interactive first-run dialog, overlay menu, audio volume balance, and extras/QoL visual check logged in `docs/HUMAN_CHECKS.md`.















## Milestone 10 — Release Engineering (2026-11-23)

- **Pre-release cleanup**: Set `ASTAL_ENABLE_VISUAL_TEST 0` in `games/astal/src/visual_test.h` and rebuilt both Linux (`build/astal-dev/astal`) and Windows (`build/astal-windows/astal.exe`).
- **Release documentation & licenses**:
  - Added root `README.md` covering supported `Astal (USA) (3S)` disc SHA-256 verification, first-run disc picker and CLI flags, Linux/Steam Deck/Windows instructions, all Display/Audio/Controls/Extras options (all enhancements default off), source build instructions, and GPL-3.0-only licensing.
  - Updated `THIRD_PARTY_NOTICES.md` for release archives (preserving the private SCSP non-integration notice) and added verbatim component license texts under `licenses/` (`SDL3-zlib.txt`, `zlib.txt`, `libchdr-BSD-3-Clause.txt`, `GCC-Runtime-Library-Exception-3.1.txt`).
- **Packaging & hygiene**:
  - Added `tools/package_release.py` (with unit tests in `tools/test_package_release.py`) producing `work/release/astal-linux-x86_64.tar.gz` (`37,728,379` bytes, stripped `bin/astal`, bundled `lib/libSDL3.so.0`, portable `./astal` launcher script setting `LD_LIBRARY_PATH`) and `work/release/astal-windows-x86_64.zip` (`49,618,325` bytes, stripped `astal.exe` with static SDL 3.4.20 & zlib 1.3.1, bundled `libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll`), plus `work/release/SHA256SUMS.txt`.
  - Both archives passed `tools/package_check.py --disc-dir work/disc/3S` (`clean=True`, `0` forbidden items).
  - Noted via `objdump -T` that the local Linux host builds against `GLIBC_2.43`; `.github/workflows/ci.yml` builds Linux release artifacts on `ubuntu-22.04` (`GLIBC_2.35`) to ensure Steam Deck (SteamOS) and broad Linux distro compatibility.
- **CI & Full Verification (`tools/ci_check.py`, `.github/workflows/ci.yml`)**:
  - `45/45` Python unit tests pass (`unittest discover -s tools -p 'test_*.py'`).
  - All C++ runtime tests pass (`runtime_cd`, `runtime_video 10/10 gpu=yes`, `runtime_input 4/4`, `runtime_disc 10/10`).
  - Full `27/27` Linux + Wine movie suite passed (`boot`, `menu-start`, `gameplay-extended`, `mode01-logo`, `mode03-bpt`, `mode05-cpt`, `gameplay-probe`, `gameplay-2p-bird`, `mode07-autodemo`, `options-probe`, `stage-select`, `attract-cycle`, and all 15 `scenes-play/r12..r64`), with `0` interpreter fallbacks, `0` runtime warnings, clear code-write audits, and bit-exact per-frame hash parity between Linux and Wine.
  - Clean-environment release archive acceptance passed on both `astal-linux-x86_64.tar.gz` (verified bundled `libSDL3.so.0` resolution via `ldd` under minimal `env`) and `astal-windows-x86_64.zip` (under Wine): both extracted into fresh temp directories with only the archive and 3S disc image reached Stage 1 gameplay (`menu-start.txt`, `1,800` frames, `218,973,713` recompiled blocks, `0` fallbacks, identical Linux/Wine final hash `1800 7d65adf76b5b32b2`).
- **Patch-series reproducibility fix (CI verification)**:
  - Verified applying all 15 patches in `tools/patches/` onto a fresh checkout of `satrecomp` at `b258214c29e12186ba85e4a8984a0407ea9d9479`. Caught and fixed two fresh-checkout blockers: removed the duplicate `coverage-writes` hunk from `tools/patches/satrecomp-per-user-backup.patch`, regenerated `tools/patches/satrecomp-zzzzz-frontend-disc-audio.patch` cleanly on top of the preceding 14 patches, added ordered `tools/patches/series`, updated `tools/setup_evaluation.sh` to apply patches in `series` order, and added a unit test verifying `series` matches `tools/patches/*.patch` (`46/46` Python unit tests PASS).
  - Verified on a fresh clone that all 15 patches apply cleanly and reproduce `third_party/eval/satrecomp` 100% byte-for-byte.
  - Post-release `tools/check_gpu_parity.py --suite core` (`ASTAL_ENABLE_VISUAL_TEST 0`) passes `4/4` (`r31`, `r64`, `r12`, `r22`).

## Milestone 9 — Optional Direct3D 11 Backend (2026-11-23)

- **Category**: `Renderer parity` (Windows-only Direct3D 11 presentation and VDP renderer backend behind the shared GPU renderer interface).
- **Shader pipeline reuse**:
  - Extended `third_party/eval/satrecomp/tools/gen_shaders.py` to compile all 5 shaders (`quad.vert`, `quad.frag`, `screen.vert`, `compose.frag`, `hud.frag`) to HLSL Shader Model 5.0 (`spirv-cross --hlsl --shader-model 50`) alongside SPIR-V and MSL, emitting `#ifdef _WIN32` `k_<name>_hlsl` strings in `video/shaders.inc`.
- **Shared renderer interface & D3D11 backend (`tools/patches/satrecomp-zzzzzz-d3d11-backend.patch`)**:
  - Added abstract `satrecomp::video::GpuBackend` in `video/gpu.h` (`class Gpu : public GpuBackend`, `port.gpu` typed as `GpuBackend *`), keeping all call sites in `port/main.cpp` and `port/frontend_sdl.cpp` backend-agnostic.
  - Added Windows-only `video/gpu_d3d11.{h,cpp}` (`class GpuD3D11 final : public GpuBackend`), compiled and linked against `d3d11`, `dxgi`, and `d3dcompiler_47` on `WIN32`. Supports hardware D3D11 (`D3D_FEATURE_LEVEL_11_1`/`11_0`) with `D3D_DRIVER_TYPE_WARP` fallback for headless/CI runs, VDP1 RMW/MSB-only batching, VDP2 composition, `KeepSprites`/`PutSpritesBack`, `ApplyHud`, `SetOverlay`, `SetWindowLayer`, 2-pass sharp-bilinear presentation, `FitPicture` scaling/aspect modes, VSync toggle (`IDXGISwapChain::Present`), and clean `DetachWindow()` swapchain teardown.
  - Selectable at launch via `--video d3d11` on Windows (returns a clear Windows-only error on Linux).
- **Verification**:
  - Added `tools/check_d3d11_parity.py` (+ `tools/test_check_d3d11_parity.py`): **10/10** cases (`boot`, `mode01-logo`, `mode03-bpt`, `r11-native` `320x224`, `r11-widescreen` `398x224`, `r11-highres-4x` `1280x896`, `r12`, `r22`, `r31`, `r64`) pass under Wine (`astal.exe --video d3d11`) vs Linux SDL_GPU (`astal --video gpu`) with **38/38** sampled PNGs and **20,700/20,700** per-frame hashes **100.00% bit-for-bit pixel-identical** (`0` diff pixels, `max_delta=0`).
  - Verified on a fresh `satrecomp@b258214c` clone that all 16 patches in `tools/patches/series` apply cleanly and reproduce `third_party/eval/satrecomp` 100% byte-for-byte.
  - Rebuilt both release archives (`tools/package_release.py --verify-disc-dir work/disc/3S`, `0` forbidden items), `47/47` Python unit tests pass, and `tools/check_runtime.py` passes (`runtime_cd`, `runtime_video 10/10`, `runtime_input 4/4`, `runtime_disc 10/10`).

## Multi-Pressing Disc Recognition & ZIP Installer Support (1S / 2S / 3S) (2026-11-23)

- **Owner update**: Added `games/Astal (USA) (1S).zip` and `games/Astal (USA) (2S).zip` (gitignored via `/games/*.zip` in `.gitignore`) and requested the installer recognize them and pull the correct data from all three USA pressings.
- **Implementation (`tools/patches/satrecomp-zzzzzzz-multi-pressing-disc.patch`)**:
  - Updated `port/disc_verify.h` (`VerifyAstalDisc`, `VerifyAstalZipDisc`, `PrepareAstalDisc`) to recognize all three verified USA pressings (`1S`, `2S`, `3S`) by Track 1 (`7a5292f0...`, byte-identical across all three pressings) and Track 2 SHA-256 (`1S`: `acc51add...`, `2S`: `78ce7735...`, `3S`: `f183038b...`).
  - Added streaming zlib ZIP verification (in-memory without disk writes for `--verify-disc`) and automatic extraction into `<user_data>/disc/Astal-USA-<pressing>/` for first-run setup (`RunFirstRunDiscPicker` in `port/frontend_sdl.cpp`, accepting `*.cue;*.zip`) and `--disc <file.zip>` in `port/main.cpp`, plus `launcher/src/description.cpp`.
  - Updated `tools/verify_disc.py`, `tools/test_verify_disc.py`, `tools/package_check.py` (scanning all 1S/2S/3S track hashes), `tests/runtime_disc.cpp`, and `README.md`.
- **Verification**:
  - `runtime_disc` `13/13` PASS (incl. `1S` CUE, `3S` CUE, `2S` Deflate ZIP streaming verify + extraction, unknown Track 2 / wrong Track 1 / bad extension rejection, and `settings.ini` caching).
  - `47/47` Python unit tests PASS.
  - Real disc verification & boot-to-gameplay: `build/astal-dev/astal --verify-disc` passes on `games/Astal (USA) (1S).zip`, `games/Astal (USA) (2S).zip`, and `versions/Astal (USA) (3S)/Astal (USA) (3S).cue`; booting `menu-start.txt` (`1,800` frames to Stage 1 gameplay) directly from both `1S.zip` and `2S.zip` extracts the tracks cleanly and produces the exact same `1800 7d65adf76b5b32b2` final hash (`218,973,713` recompiled blocks, `0` fallbacks) as `3S`.

## macOS Port & In-Game Settings Disc Installer (2026-11-23)

- **In-game Settings Disc Installer (all ports: Linux, Windows, macOS)** (`tools/patches/satrecomp-zzzzzzzz-macos-and-menu-installer.patch`):
  - Added `Menu::Action::DiscInstaller` and a `Disc` settings page with `Run disc installer...` in `port/menu.{h,cpp}`.
  - Factored `RunDiscPickerDialog` in `port/frontend_sdl.cpp` / `port/port.h` so both first-run setup and `Disc -> Run disc installer...` in the live overlay menu share the exact same `.cue`/`.zip` picker, two-track SHA-256 verifier (`1S`/`2S`/`3S`), zlib ZIP extractor, and `settings.ini` persistence.
- **macOS port (`Metal` via SDL 3)**:
  - Updated `DefaultUserDataDir()` in `port/main.cpp` to use `~/Library/Application Support/Astal` on `#elif defined(__APPLE__)`.
  - Added `tools/build_macos.sh` (builds pinned SDL 3 or uses Homebrew SDL 3, links Metal via SDL 3, `CMAKE_OSX_DEPLOYMENT_TARGET=13.0`) and `tools/package_macos.sh` (creates self-contained `Astal.app` bundle with stripped `Contents/MacOS/astal`, bundled `Contents/Frameworks/libSDL3.0.dylib` via `install_name_tool`, docs, `licenses/`, `Info.plist`, ad-hoc `codesign`, zipped into `work/release/astal-macos-<arch>.zip`, scanned by `tools/package_check.py`).
  - Added `build-macos` job (`runs-on: macos-14`) to `.github/workflows/ci.yml` and updated `tools/check_runtime.py` to include `work/deps/SDL-macos/include`.
  - Note: Local dev host is Linux, so macOS execution is logged in `docs/HUMAN_CHECKS.md` for verification on real macOS hardware / GitHub Actions `macos-14`.

## 2026-12-02 — Owner sign-off, merge and cleanup

- The owner approved Milestone 3 exceptions A–E as is, so Milestone 3 is done.
- `ai/astal-m2-continuation` was fast-forwarded into `master`, and the helper worktree was removed.
- **Kept, ignored, under `work/astal/`:** `blocks.txt` (89,845 records), `gen/`, the Mednafen reference captures (`m3-ref-mednafen-*` and `m3-final/ref-*`, used by `tools/check_ref_parity.py`), the agent reports in `reports/`, and a working Wine prefix at `work/astal/wine-prefix`.
- **Deleted:** old run outputs and diagnostics, broken Wine prefixes, stale builds, the old release and `mac-transfer` archives, and the evaluation-only saturnkit and saturn-recomp toolkits.
- Wine: use `work/deps/wine/usr/lib/x86_64-linux-gnu/wine/wine` with `--wine-prefix work/astal/wine-prefix`.

## Pre-release work (2026-12-26)

### Corrections to earlier findings
- **Health and lives.** `0x060dbd38` is the **bird's health**, `0x060dbd39` **Astal's health** and `0x060dbd3a` the **lives** (the pick-up code caps them at 3, 3 and 99). Earlier code took them for lives, current and maximum health, so `jp_difficulty` and `extra_lives` wrote the wrong bytes. A routine in every stage (`R14.BIN` `0x0600ea0a`) shares the health there is between the two, so 3 and 3 does not mean a new life: that is told by a lost life, no health, or the title screen (mode 8) before it.
- **Pause.** `0x060dbb74` is only the *request* (Start was pressed). `0x060bece0` clears it a few frames later and sets `0x060dbb68` = 1, which is the paused state until Start again (`0x060beba0`). `DisallowInterpolation` used the request and so did not see a pause that lasted; it uses the state now.

### Hooks
- A conditional branch that is not taken does not end a translated block, so a lift placed right after one never runs. A hit is counted right after such a branch: `easy_mode` therefore hooks the hurt sound `0x060b7750` (r4 = 16 the bird, 17 Astal, 18 both), called right before or after the point is taken off, and knows the place by the return address and a hash of the code there (`tools/find_player_sites.py`, 229 places in 25 programs).
- The title menu's rows are drawn by lifting `0x06025654` (`R94.BIN`) with the game's own text routine. Level Select is the game's stage select, cut short after the furthest level reached (`progress.ini`).
- None of this runs in a movie, or changes anything with the options at their defaults: all 55 movies give the same per-frame hashes as before (`5f5caf0`).

### Discs
- `Astal (U)(Saturn)` `.mds`/`.mdf`: two tracks, 2,352 bytes a sector, no gap between them in the file. Every file on it matches the USA release; the images differ outside the files.
- USA and Japanese key files that tell the releases apart: `CPT.BIN`, `R19SEQ.SND`, `R42SEQ.SND` (32 KB in all).
- The Japanese voices are 29 `.P16` streams and 3 `.CPK` movies (248 MB), many longer than the USA files. They are served as sectors past the end of the disc (from 350,000), and the directory's records are changed as the game reads them; the game keeps the directory from its start, so a change of voices needs a reset. The movies are as long as the USA ones and stay in step.
- With 5 points of health the display still shows 3: it has no room for more.

### Release builds
- `tools/build_portable.sh`: Zig 0.16 (Clang 21) with glibc 2.35, and for macOS 13 on arm64 and x86_64, linked with SDL's own framework; `-ffp-contract=off`, so that arm64 does the same sums. `rcodesign` joins the two and signs the app ad hoc. A build made with this host's GCC needs glibc 2.43 and runs on Ubuntu 26.04 only.
