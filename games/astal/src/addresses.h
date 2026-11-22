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

} // namespace astal
