// SPDX-License-Identifier: GPL-3.0-only
// Optional Astal (USA) (3S) extras registered via satrecomp::RegisterGame().
// All features default to off so base gameplay and determinism are unchanged.

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"
#include "visual_test.h"

#include <array>
#include <cstdint>
#include <map>
#include <tuple>

namespace {

uint16_t g_prevMode = 0;
uint16_t g_prevModeState = 0;
uint16_t g_prevRound = 0;
uint16_t g_prevStage = 0;
bool g_sceneCutThisTick = false;
bool g_vhsTriggered = false;
bool g_debugWasEnabled = false;
bool g_registered = false;

// Host-side sprite identity tracking (populated by read-only observer lifts on kSpriteQueue*).
// Never modifies guest registers, RAM, VRAM, or cycle counts.
constexpr size_t kMaxQueuedSprites = 256;
constexpr size_t kMaxVdp1Commands = 512;
std::array<uint16_t, kMaxQueuedSprites> g_queueSlot{};
std::array<uint32_t, kMaxQueuedSprites> g_queueHandler{};
std::array<uint64_t, kMaxVdp1Commands> g_vdp1CmdIdentity{};

bool ObserveSpriteQueueReset(satrecomp::Guest &) {
    g_queueSlot.fill(0);
    g_queueHandler.fill(0);
    return false; // Run original recompiled SH-2 code
}

bool ObserveSpriteQueueAdd(satrecomp::Guest &guest) {
    const uint32_t qIdx = satrecomp::Ram32(astal::kSpriteQueueCount);
    if (qIdx < kMaxQueuedSprites) {
        const uint32_t objPtr = satrecomp::Ram32(astal::kCurrentObjectPtr);
        uint16_t slot = 0;
        uint32_t handler = guest.PR();
        if (objPtr >= astal::kObjectPoolBase &&
            objPtr < astal::kObjectPoolBase + 256u * 0x80u &&
            ((objPtr - astal::kObjectPoolBase) & 0x7Fu) == 0u) {
            slot = static_cast<uint16_t>((objPtr - astal::kObjectPoolBase) >> 7);
            handler = satrecomp::Ram32(objPtr);
        }
        g_queueSlot[qIdx] = slot;
        g_queueHandler[qIdx] = handler;
    }
    return false; // Run original recompiled SH-2 code
}

bool ObserveSpriteQueueFlush(satrecomp::Guest &) {
    g_vdp1CmdIdentity.fill(0);
    const uint32_t sprCnt = satrecomp::Ram32(astal::kSpriteQueueCount);
    if (sprCnt == 0 || sprCnt > kMaxQueuedSprites) {
        return false;
    }
    std::map<std::tuple<uint16_t, uint32_t, uint16_t>, uint16_t> partCounts;
    std::array<uint64_t, kMaxQueuedSprites> qIdentity{};
    for (uint32_t q = 0; q < sprCnt; q++) {
        const uint16_t slot = static_cast<uint16_t>(g_queueSlot[q] & 0xFFu);
        const uint32_t handlerTag = g_queueHandler[q] & 0xFFFFFu;
        const uint32_t cmdAddr = astal::kSpriteQueueCommands + q * 32u;
        const uint16_t ctrl = satrecomp::Ram16(cmdAddr);
        const uint16_t srcWord = (ctrl & 0x0Fu) < 4u ? satrecomp::Ram16(cmdAddr + 8u) : satrecomp::Ram16(cmdAddr + 6u);
        const uint16_t part = partCounts[{slot, handlerTag, srcWord}]++;
        // Bit 63 marks a resolved object-slot identity:
        // [63]=1 | [62..55]=slot(8) | [54..35]=handlerTag(20) | [34..19]=srcWord(16) | [18..0]=part(19)
        qIdentity[q] = (1ull << 63) |
                       (static_cast<uint64_t>(slot) << 55) |
                       (static_cast<uint64_t>(handlerTag) << 35) |
                       (static_cast<uint64_t>(srcWord) << 19) |
                       static_cast<uint64_t>(part & 0x7FFFFu);
    }

    // kSpriteQueueFlush copies Z-buckets 0..255 then the top bucket into VDP1 commands starting at 0x000C0 (index 6).
    uint32_t zPos = 0;
    for (uint32_t b = 0; b < 256u; b++) {
        const uint8_t *cntPtr = satrecomp::Ram(astal::kSpriteZBucketCounts + b);
        const uint32_t cnt = cntPtr ? *cntPtr : 0u;
        for (uint32_t k = 0; k < cnt && zPos < kMaxQueuedSprites; k++) {
            const uint8_t *idxPtr = satrecomp::Ram(astal::kSpriteZBucketTable + b * 32u + k);
            const uint32_t qIdx = idxPtr ? *idxPtr : 0u;
            if (qIdx < sprCnt && (6u + zPos) < kMaxVdp1Commands) {
                g_vdp1CmdIdentity[6u + zPos] = qIdentity[qIdx];
            }
            zPos++;
        }
    }
    const uint8_t *topCntPtr = satrecomp::Ram(astal::kSpriteTopBucketCount);
    const uint32_t topCnt = topCntPtr ? *topCntPtr : 0u;
    for (uint32_t k = 0; k < topCnt && zPos < kMaxQueuedSprites; k++) {
        const uint8_t *idxPtr = satrecomp::Ram(astal::kSpriteTopBucketTable + k);
        const uint32_t qIdx = idxPtr ? *idxPtr : 0u;
        if (qIdx < sprCnt && (6u + zPos) < kMaxVdp1Commands) {
            g_vdp1CmdIdentity[6u + zPos] = qIdentity[qIdx];
        }
        zPos++;
    }
    return false; // Run original recompiled SH-2 code
}

uint64_t QueryCommandIdentity(uint32_t vdp1Address) {
    const uint32_t idx = (vdp1Address & 0x7FFE0u) >> 5;
    if (idx < kMaxVdp1Commands) {
        return g_vdp1CmdIdentity[idx];
    }
    return 0;
}

bool DisallowInterpolation() {
    if (g_sceneCutThisTick) {
        return true;
    }
    const uint16_t mode = satrecomp::Ram16(astal::kModeWord);
    const uint16_t state = satrecomp::Ram16(astal::kModeStateWord);
    // Mode 03 (BPT.BIN Cinepak intro) and Mode 05 State 0x0d (CPT.BIN Cinepak cutscene) play at 15 fps.
    if (mode == 3 || (mode == 5 && state == 0x0d)) {
        return true;
    }
    // When gameplay is paused, hold the paused frame without interpolation.
    if ((mode == 5 || mode == 6) && satrecomp::Ram32(astal::kPauseFlagLong) != 0) {
        return true;
    }
    return false;
}

constexpr satrecomp::Lift kSpriteIdentityLifts[] = {
    {"ObserveSpriteQueueReset", astal::kSpriteQueueReset, 40, 0xa2d70cc0da891f34ull, ObserveSpriteQueueReset},
    {"ObserveSpriteQueueFlush", astal::kSpriteQueueFlush, 40, 0x0c449c1087f8f008ull, ObserveSpriteQueueFlush},
    {"ObserveSpriteQueueAdd0",  astal::kSpriteQueueAdd0,  16, 0xbbcf63fd80d2fb3eull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd1",  astal::kSpriteQueueAdd1,  24, 0xf143fdaf6bc0c441ull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd2",  astal::kSpriteQueueAdd2,  24, 0x8e41a2cbab7987d1ull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd3",  astal::kSpriteQueueAdd3,  24, 0x8fc3a862093319a5ull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd4",  astal::kSpriteQueueAdd4,  24, 0xb40406cca552700cull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd5",  astal::kSpriteQueueAdd5,  24, 0x46db726d14f76e01ull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd6",  astal::kSpriteQueueAdd6,  24, 0xf7b39aebc91d4f3full, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd7",  astal::kSpriteQueueAdd7,  24, 0x27a8c5c72c6e43adull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd8",  astal::kSpriteQueueAdd8,  24, 0x14e189d6f4d49199ull, ObserveSpriteQueueAdd},
    {"ObserveSpriteQueueAdd9",  astal::kSpriteQueueAdd9,  24, 0x3258699e06b10ce3ull, ObserveSpriteQueueAdd},
};

void OnState(satrecomp::Archive &ar) {
    ar.Mark(0x4153544Cu);
    ar.Pod(g_prevMode);
    ar.Pod(g_vhsTriggered);
    ar.Pod(g_debugWasEnabled);
    astal::VisualTestOnState(ar);
}

void OnFrame() {
    astal::VisualTestOnFrame();
    uint16_t mode = satrecomp::Ram16(astal::kModeWord);
    const uint16_t modeState = satrecomp::Ram16(astal::kModeStateWord);
    const uint16_t round = satrecomp::Ram16(astal::kRequestedRoundWord);
    const uint16_t stage = satrecomp::Ram16(astal::kRequestedStageWord);
    g_sceneCutThisTick = (mode != g_prevMode) || (round != g_prevRound) || (stage != g_prevStage) ||
                         (mode == 5 && modeState != g_prevModeState && (modeState == 0x0d || g_prevModeState == 0x0d));
    g_prevModeState = modeState;
    g_prevRound = round;
    g_prevStage = stage;

    const bool anyEnabled = satrecomp::FeatureOn("alt_title") ||
                            satrecomp::FeatureOn("vhs_logo") ||
                            satrecomp::FeatureOn("debug_display") ||
                            satrecomp::FeatureOn("unlock_stage_select") ||
                            satrecomp::FeatureOn("jp_difficulty");
    if (!anyEnabled && !g_debugWasEnabled) {
        g_prevMode = mode;
        return;
    }

    if (satrecomp::FeatureOn("vhs_logo") && !g_vhsTriggered && g_prevMode == 0 && mode == 2) {
        satrecomp::SetRam16(astal::kModeWord, 1);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        g_vhsTriggered = true;
        mode = 1;
    }

    if (satrecomp::FeatureOn("alt_title") && mode == 8 && g_prevMode != 8) {
        satrecomp::SetRam16(astal::kModeWord, 4);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        mode = 4;
    }

    if (satrecomp::FeatureOn("debug_display")) {
        if (mode != 0) {
            satrecomp::SetRam16(astal::kDebugDisplayWord, 1);
            g_debugWasEnabled = true;
        }
    } else if (g_debugWasEnabled) {
        satrecomp::SetRam16(astal::kDebugDisplayWord, 0);
        g_debugWasEnabled = false;
    }

    if (satrecomp::FeatureOn("unlock_stage_select") && mode == 8) {
        satrecomp::SetRam32(astal::kSecretModeFlag, 1);
        satrecomp::SetRam32(astal::kStageSelectUnlockedFlag, 1);
    }

    if (satrecomp::FeatureOn("jp_difficulty") && (mode == 5 || mode == 6)) {
        uint8_t *maxHp = satrecomp::Ram(astal::kMaxHpByte);
        uint8_t *curHp = satrecomp::Ram(astal::kCurrentHpByte);
        if (maxHp && curHp && *maxHp == 3) {
            *maxHp = 5;
            if (*curHp > 0 && *curHp <= 3) {
                *curHp = static_cast<uint8_t>(*curHp + 2);
            }
        }
        satrecomp::SetRam32(astal::kContinuesUsedLong, 0);
    }

    g_prevMode = mode;
}

} // namespace

void satrecomp::RegisterGame() {
    if (g_registered) {
        return;
    }
    g_registered = true;

    Game &game = TheGame();
    game.features.push_back({
        "alt_title",
        "Extras",
        "Alternate title screen",
        "Boot to the unused TIT.BIN title screen with stage select and extended sound test.",
        0,
    });
    game.features.push_back({
        "vhs_logo",
        "Extras",
        "Alternate VHS Sega logo",
        "Show the unused VHS-style Sega logo (LOG.BIN) on startup.",
        0,
    });
    game.features.push_back({
        "debug_display",
        "Extras",
        "Developer debug display",
        "Enable the resident debug text and VBlank/HCNT CPU bar.",
        0,
    });
    game.features.push_back({
        "unlock_stage_select",
        "Extras",
        "Unlock Secret Mode and Stage Select",
        "Unlock Secret Mode and Stage Select on the title screen without entering the two-controller codes.",
        0,
    });
    game.features.push_back({
        "jp_difficulty",
        "Extras",
        "Japanese difficulty",
        "Use the Japanese release's 5 life points and unlimited continues instead of the USA 3 HP and 1 continue limit.",
        0,
    });
    astal::RegisterVisualTest();
    satrecomp::RegisterLifts(kSpriteIdentityLifts, sizeof(kSpriteIdentityLifts) / sizeof(kSpriteIdentityLifts[0]));

    game.frame = OnFrame;
    game.state = OnState;
    game.commandIdentity = QueryCommandIdentity;
    game.disallowInterpolation = DisallowInterpolation;
}
