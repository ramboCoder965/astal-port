// SPDX-License-Identifier: GPL-3.0-only
// Addresses verified in the player-owned Astal (USA) (3S) image; no game bytes.
#pragma once

#include <cstdint>

namespace astal {

// Resident A0SYS program. These names describe observed control flow, not rewrites.
inline constexpr std::uint32_t kMainLoop = 0x060b0000;
inline constexpr std::uint32_t kMainFrameTail = 0x060b0994;
inline constexpr std::uint32_t kMasterVBlankIn = 0x060b6bec;
inline constexpr std::uint32_t kMasterVBlankOut = 0x060b6c5c;
inline constexpr std::uint32_t kSlaveMain = 0x060b7ac4;
inline constexpr std::uint32_t kDiscReadErrorLoop = 0x060b0f58;
inline constexpr std::uint32_t kWaitForVideoSync = 0x060e5854;
inline constexpr std::uint32_t kVBlankInVideoUpdate = 0x060e58bc;
inline constexpr std::uint32_t kVBlankOutVideoUpdate = 0x060e59a0;

// Big-endian words in guest memory, not bytes as the initial plan assumed.
inline constexpr std::uint32_t kModeWord = 0x060dbb82;
inline constexpr std::uint32_t kModeStateWord = 0x060dbb84;
inline constexpr std::uint32_t kModeSubstateWord = 0x060dbb86;

// Longwords polled by kWaitForVideoSync and cleared by the VBlank library paths.
inline constexpr std::uint32_t kVideoSyncRequested = 0x060f5afc;
inline constexpr std::uint32_t kVideoSyncBusy = 0x060f5b00;

} // namespace astal
