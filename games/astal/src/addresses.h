// SPDX-License-Identifier: GPL-3.0-only
// Addresses verified in the player-owned Astal (USA) (3S) image; no game bytes.
#pragma once

#include <cstdint>

namespace astal {

// Resident A0SYS program. These names describe observed control flow, not rewrites.
inline constexpr std::uint32_t kMainLoop = 0x060b0000;
inline constexpr std::uint32_t kMode00Boot = 0x060b0060;
inline constexpr std::uint32_t kMode01AlternateLogo = 0x060b0070; // Loads LOG.BIN
inline constexpr std::uint32_t kMode09SoftResetLogo = 0x060b0108;
inline constexpr std::uint32_t kMode02OpeningIntro = 0x060b024c;  // Loads APT.BIN
inline constexpr std::uint32_t kMode03AnimeIntro = 0x060b02f0;    // Loads BPT.BIN
inline constexpr std::uint32_t kMode04AlternateTitle = 0x060b0392; // Loads TIT.BIN
inline constexpr std::uint32_t kMode08NormalTitle = 0x060b045c;
inline constexpr std::uint32_t kMode05GameplayEntry = 0x060b05e0;
inline constexpr std::uint32_t kMode06SelectedScene = 0x060b05ea;
inline constexpr std::uint32_t kMode07AutoDemo = 0x060b076c;
inline constexpr std::uint32_t kModeDispatchSwitch = 0x060b096c;
inline constexpr std::uint32_t kMainFrameTail = 0x060b0994;
inline constexpr std::uint32_t kMode05Handler = 0x060b16c4;
inline constexpr std::uint32_t kMode05CptOverlayState = 0x060b2320; // State 0x0d: loads CPT.BIN
inline constexpr std::uint32_t kMasterVBlankIn = 0x060b6bec;
inline constexpr std::uint32_t kMasterVBlankOut = 0x060b6c5c;
inline constexpr std::uint32_t kSlaveMain = 0x060b7ac4;
inline constexpr std::uint32_t kDiscReadErrorLoop = 0x060b0f58;
inline constexpr std::uint32_t kWaitForVideoSync = 0x060e5854;
inline constexpr std::uint32_t kVBlankInVideoUpdate = 0x060e58bc;
inline constexpr std::uint32_t kVBlankOutVideoUpdate = 0x060e59a0;

// Common load address for dynamically loaded overlays (LOG/APT/BPT/CPT/TIT/R*.BIN).
inline constexpr std::uint32_t kOverlayLoadAddress = 0x06002000;

// Big-endian words in guest memory, not bytes as the initial plan assumed.
inline constexpr std::uint32_t kModeWord = 0x060dbb82;
inline constexpr std::uint32_t kModeStateWord = 0x060dbb84;
inline constexpr std::uint32_t kModeSubstateWord = 0x060dbb86;
inline constexpr std::uint32_t kNextAttractModeWord = 0x060dbbc8;

// Verified alternate-title handoff: result 0 dispatches a selected scene through mode 06;
// result 1 returns to mode 09, result 2 starts the normal mode-05 game path.
inline constexpr std::uint32_t kTitleResultWord = 0x060dbb88;
inline constexpr std::uint32_t kRequestedRoundWord = 0x060dbb8a;
inline constexpr std::uint32_t kRequestedStageWord = 0x060dbb8c;
inline constexpr std::uint32_t kRequestedProgramName = 0x060dbb8e;

// Valid only while TIT.BIN owns the overlay at 06002000; later programs reuse this RAM.
namespace title {
inline constexpr std::uint32_t kEntry = 0x06002000;
inline constexpr std::uint32_t kSceneLabelPairs = 0x06008a1c;
inline constexpr std::uint32_t kSceneCount = 0x06008a58;
inline constexpr std::uint32_t kSelectedSceneIndex = 0x06008a5c;
}

// Longwords polled by kWaitForVideoSync and cleared by the VBlank library paths.
inline constexpr std::uint32_t kVideoSyncRequested = 0x060f5afc;
inline constexpr std::uint32_t kVideoSyncBusy = 0x060f5b00;

// Pad read & controller state RAM (A0SYS.BIN).
// Note: Function entry addresses and hardware/RAM literal pools are verified from A0SYS.BIN;
// SBL library names (kPer*, kGfs*, kScl*, kSpr2*) are inferred from call/register patterns rather than debug symbols.
inline constexpr std::uint32_t kPadRead = 0x060b804c; // Calls kPerGetPer (0x060dfd98) and repeat helper (0x060b835a)
inline constexpr std::uint32_t kPerGetPer = 0x060dfd98;
inline constexpr std::uint32_t kPadRepeatHelper = 0x060b835a;
inline constexpr std::uint32_t kPad1RemappedHeld = 0x060cf588;
inline constexpr std::uint32_t kPad1RemappedEdge = 0x060cf58a;
inline constexpr std::uint32_t kPad1RawHeld = 0x060cf58c;
inline constexpr std::uint32_t kPad1RawEdge = 0x060cf58e;
inline constexpr std::uint32_t kPad2RemappedHeld = 0x060cf594;
inline constexpr std::uint32_t kPad2RemappedEdge = 0x060cf596;
inline constexpr std::uint32_t kPad2RawHeld = 0x060cf598;
inline constexpr std::uint32_t kPad2RawEdge = 0x060cf59a;

// File load (SBL GFS primitives and stage asset loader in A0SYS.BIN).
inline constexpr std::uint32_t kGfsNameToId = 0x060e8008;
inline constexpr std::uint32_t kGfsOpen = 0x060e80b8;
inline constexpr std::uint32_t kGfsClose = 0x060e8148;
inline constexpr std::uint32_t kGfsGetFileSize = 0x060e82dc;
inline constexpr std::uint32_t kGfsLoad = 0x060e83aa;
inline constexpr std::uint32_t kGfsFread = 0x060e8454;
inline constexpr std::uint32_t kStageAssetLoader = 0x060b1288; // Uses stage table 0x060c2830 and STM helper 0x060b14b8

// Sound command queue & SCSP submission (A0SYS.BIN).
inline constexpr std::uint32_t kSoundQueueBuffer = 0x060dba7c; // 8-slot ring buffer
inline constexpr std::uint32_t kSoundQueueEnqueue = 0x060b91c0;
inline constexpr std::uint32_t kSoundQueueFlush = 0x060b92d0; // Flushes to SCSP RAM 0x25a00700; reads status 0x25a00780
inline constexpr std::uint32_t kSoundDirectCommand = 0x060b997c;

// Scroll setup (VDP2 SBL helpers and game wrappers in A0SYS.BIN).
inline constexpr std::uint32_t kSclVdp2Init = 0x060e19bc;
inline constexpr std::uint32_t kSclOpen = 0x060e30f8;
inline constexpr std::uint32_t kSclClose = 0x060e310c;
inline constexpr std::uint32_t kSclSetPosition = 0x060e3128;
inline constexpr std::uint32_t kVdp2SetRamCtl = 0x060bdeaa;
inline constexpr std::uint32_t kVdp2DisplayEnable = 0x060bdee0;
inline constexpr std::uint32_t kVdp2DisplayBlank = 0x060bdf2c;
inline constexpr std::uint32_t kVdp2ResetScroll = 0x060bdf5c;

// Sprite list build (VDP1 SBL SPR_2* and DMA upload helpers in A0SYS.BIN).
inline constexpr std::uint32_t kSpr2Initial = 0x060e0dd8;
inline constexpr std::uint32_t kSpr2SetChar = 0x060e0e74;
inline constexpr std::uint32_t kSpr2OpenCommand = 0x060e0ffa;
inline constexpr std::uint32_t kSpr2SetSprite = 0x060e1110;
inline constexpr std::uint32_t kVdp1DmaUpload = 0x060bad60;

// Object pool & update loop (A0SYS.BIN; 255 slots x 128 bytes).
inline constexpr std::uint32_t kObjectPoolBase = 0x060c74f4;
inline constexpr std::uint32_t kObjectUpdateLoop = 0x060baf08;
inline constexpr std::uint32_t kObjectPoolInit = 0x060baf70;
inline constexpr std::uint32_t kObjectAlloc = 0x060bafb8;
inline constexpr std::uint32_t kCurrentObjectPtr = 0x060dc6c4; // 32-bit BE pointer to active slot in kObjectUpdateLoop (0 outside)

// Astal high-level sprite queue & Z-bucket sorter (A0SYS.BIN -> SBL SPR_2 VDP1 table at 0x25c000c0).
inline constexpr std::uint32_t kSpriteQueueCopyCmd = 0x060b9b04;
inline constexpr std::uint32_t kSpriteQueueReset = 0x060b9b34;
inline constexpr std::uint32_t kSpriteQueueFlush = 0x060b9b5e;
inline constexpr std::uint32_t kSpriteQueueAdd0 = 0x060b9dac;
inline constexpr std::uint32_t kSpriteQueueAdd1 = 0x060b9e94;
inline constexpr std::uint32_t kSpriteQueueAdd2 = 0x060b9fa0;
inline constexpr std::uint32_t kSpriteQueueAdd3 = 0x060ba092;
inline constexpr std::uint32_t kSpriteQueueAdd4 = 0x060ba23c;
inline constexpr std::uint32_t kSpriteQueueAdd5 = 0x060ba5fc;
inline constexpr std::uint32_t kSpriteQueueAdd6 = 0x060ba780;
inline constexpr std::uint32_t kSpriteQueueAdd7 = 0x060baa58;
inline constexpr std::uint32_t kSpriteQueueAdd8 = 0x060bab08;
inline constexpr std::uint32_t kSpriteQueueAdd9 = 0x060babc0;
inline constexpr std::uint32_t kSpriteDmaQueueCount = 0x060d2ee0;  // 32-bit BE queued VDP1 DMA upload count
inline constexpr std::uint32_t kSpriteQueueCount = 0x060d2ee4;     // 32-bit BE queued sprite command count (0..256)
inline constexpr std::uint32_t kSpriteQueueCommands = 0x060d37ec;  // 256 x 32-byte staged VDP1 commands
inline constexpr std::uint32_t kSpriteZBucketTable = 0x060d57ec;   // 256 x 32-byte Z-bucket queue indices
inline constexpr std::uint32_t kSpriteZBucketCounts = 0x060d77ec;  // 256 x 1-byte per-bucket counts
inline constexpr std::uint32_t kSpriteTopBucketTable = 0x060d78ec; // 256 x 1-byte top-priority queue indices
inline constexpr std::uint32_t kSpriteTopBucketCount = 0x060d79fc; // 8-bit top-priority count

// Options / Secret Mode / Stage Select / Gameplay flags in resident RAM.
inline constexpr std::uint32_t kPauseRequestLong = 0x060dbb74;        // 32-bit BE longword (1 = Start was pressed: pause at the next chance)
inline constexpr std::uint32_t kPlayHurtSound = 0x060b7750;           // r4 = 16: the bird is hurt, 17: Astal, 18: both
inline constexpr std::uint32_t kPausedWord = 0x060dbb68;              // 16-bit BE word (1 = paused, from the request being taken to Start again)
inline constexpr std::uint32_t kDebugDisplayWord = 0x060dbb9e;        // 16-bit BE word (non-zero shows debug text & VBlank/HCNT CPU bar)
inline constexpr std::uint32_t kSoftResetFlagLong = 0x060dbba8;       // 32-bit BE longword (set to 1 on P1/P2 A+B+C+Start)
inline constexpr std::uint32_t kFrameCounterLong = 0x060dbbc0;        // 32-bit BE longword (incremented once per main-loop tick)
inline constexpr std::uint32_t kSecretModeFlag = 0x060dbbd0;          // 32-bit BE longword (0 or 1; set on Options exit after P2 Secret Mode code)
inline constexpr std::uint32_t kStereoModeLong = 0x060dbbd4;          // 32-bit BE longword (0=STEREO, 1=MONO)
inline constexpr std::uint32_t kDifficultyLong = 0x060dbbe0;          // 32-bit BE longword (1..7)
inline constexpr std::uint32_t kLivesSettingLong = 0x060dbbe4;        // 32-bit BE longword (lives - 1; boot default 3)
inline constexpr std::uint32_t kPad1ControlTypeLong = 0x060dbbec;    // 32-bit BE longword (0..5)
inline constexpr std::uint32_t kPad2ControlTypeLong = 0x060dbbf0;    // 32-bit BE longword (0..5)
inline constexpr std::uint32_t kStageSelectUnlockedFlag = 0x060dbcb8; // 32-bit BE longword (0 or 1; set on Title Menu after P1 Stage Select code)
inline constexpr std::uint32_t kContinuesUsedLong = 0x060dbd34;       // 32-bit BE longword (R95.BIN 0x0602bb04 checks >= 1 for USA continue limit)
// Three bytes set together when a life starts: health 3 and 3, and the lives from kLivesSettingLong. The pick-up code
// (PlayerHeal in player_health_sites.inc) caps the first two at 3 and the third at 99.
inline constexpr std::uint32_t kBirdHpByte = 0x060dbd38;
inline constexpr std::uint32_t kAstalHpByte = 0x060dbd39;
inline constexpr std::uint32_t kLivesByte = 0x060dbd3a;

// Mode 05: which entry of the stage table is being played, and the table (28 bytes an entry: round and stage at +0,
// the name's address at +20, and at +24 whether stage select may go on to it).
inline constexpr std::uint32_t kStageIndexLong = 0x060dbd28;
inline constexpr std::uint32_t kStageTable = 0x060c2830;
inline constexpr std::uint32_t kStageTableEntrySize = 28;
inline constexpr std::uint32_t kStageTableSelectable = 24;
inline constexpr int kStageTableStages = 16;
inline constexpr std::uint32_t kStageSelectChosenLong = 0x060dbcb4; // 32-bit BE (1: mode 05 starts at kStageSelectIndexLong)
inline constexpr std::uint32_t kStageSelectIndexLong = 0x060dbcbc;  // 32-bit BE index into kStageTable

// Valid only while R94.BIN owns the overlay at 06002000 (mode 08 normal title screen).
inline constexpr std::uint32_t kR94TitleMenuUpdate = 0x060253d0;
inline constexpr std::uint32_t kR94StageSelectLabel = 0x0603eeb0;
inline constexpr std::uint32_t kR94TitleMenuItems = 0x06025654; // draws the items, moves the cursor; 1: something chosen
inline constexpr std::uint32_t kR94DrawText = 0x06023ec8;       // (object + 20, string)
inline constexpr std::uint32_t kR94CursorSoundObject = 0x06023d4a;
inline constexpr std::uint32_t kPlaySoundEffect = 0x060b96b8;

// Camera, viewport, scroll streaming, and sprite-culling addresses (Milestone 6 widescreen).
// Slot 4 of kObjectPoolBase holds the active stage camera object across all scrolling action stages.
inline constexpr std::uint32_t kCameraObjectPtr = kObjectPoolBase + 4u * 0x80u; // 0x060c76f4
inline constexpr std::uint32_t kCameraMinCenterXAddr = kCameraObjectPtr + 44u;  // 0x060c7720 (16.16 fixed, default 160.0)
inline constexpr std::uint32_t kCameraMaxCenterXAddr = kCameraObjectPtr + 48u;  // 0x060c7724 (16.16 fixed, levelWidth - 160.0)
inline constexpr std::uint32_t kViewportLeftFixed = 0x060cf5b0;                 // 16.16 fixed camLeft
inline constexpr std::uint32_t kViewportTopFixed = 0x060cf5b4;                  // 16.16 fixed camTop
inline constexpr std::uint32_t kViewportRightFixed = 0x060cf5b8;                // 16.16 fixed camRight
inline constexpr std::uint32_t kViewportBottomFixed = 0x060cf5bc;               // 16.16 fixed camBottom
inline constexpr std::uint32_t kCameraCenterXFixed = 0x060cf5c8;                // 16.16 fixed camCenterX
inline constexpr std::uint32_t kCameraCenterYFixed = 0x060cf5cc;                // 16.16 fixed camCenterY
inline constexpr std::uint32_t kScrollUpdate = 0x060b3208;                      // A0SYS.BIN NBG0 scroll & tile-column streamer
inline constexpr std::uint32_t kSpriteQueueAdd3CullX = 0x060ba122;              // u16 BE literal 320 (0x0140)
inline constexpr std::uint32_t kSpriteQueueAdd4CullX = 0x060ba4b8;              // u16 BE literal 320 (0x0140)
inline constexpr std::uint32_t kSpriteQueueAdd5CullX = 0x060ba660;              // u16 BE literal 320 (0x0140)

} // namespace astal
