// SPDX-License-Identifier: GPL-3.0-only
// Optional Astal (USA) (3S) extras registered via satrecomp::RegisterGame().
// All features default to off so base gameplay and determinism are unchanged.

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"
#include "visual_test.h"

#include <algorithm>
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
bool g_skipLogosTriggered = false;
bool g_debugWasEnabled = false;
bool g_unlockWasEnabled = false;
bool g_jpWasEnabled = false;
int g_prevExtraLivesChoice = 0;
bool g_extraLivesWasEnabled = false;
bool g_extraLivesAppliedForRun = false;
bool g_registered = false;

// Widescreen runtime hook tracking (zero writes when widescreen is off).
bool g_wideCullPatched = false;
uint32_t g_wideCamHandler = 0;
uint32_t g_wideCamOrigMinX = 0;
uint32_t g_wideCamOrigMaxX = 0;
uint32_t g_wideCamAppliedExtra = 0;
uint32_t g_wideCamReasserts = 0;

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

// Explicit per-mode, per-stage widescreen policy table (Milestone 6).
// Cutscenes, logos, title screens, menus, clear demos, and single-screen rooms stay 4:3 (pillarboxed).
struct WidescreenStageEntry {
    uint16_t round;
    uint16_t stage;
    bool allowWidescreen;
    const char *label;
};

constexpr WidescreenStageEntry kWidescreenStageTable[] = {
    {1, 1, true,  "R11 Crystal Forest"},
    {1, 2, true,  "R12 Into the Darkness"},
    {1, 3, true,  "R13 The Sacred Tree"},
    {1, 4, false, "R14 Boss 1 (Belz, single-screen 320px arena)"},
    {1, 9, false, "R19 Round 1 Clear Demo"},
    {2, 1, true,  "R21 Volcanic Valley I"},
    {2, 2, true,  "R22 Volcanic Valley II"},
    {2, 3, true,  "R23 Sea of Clouds"},
    {2, 4, false, "R24 Boss 2 (Cavern Vortex, single-screen 320px arena)"},
    {2, 9, false, "R29 Round 2 Clear Demo"},
    {3, 1, true,  "R31 The River of Dreams"},
    {3, 3, false, "R33 Boss 3 (The Forest Fiend, single-screen 320px arena)"},
    {3, 9, false, "R39 Round 3 Clear Demo"},
    {4, 1, true,  "R41 Glacial Rift"},
    {4, 2, true,  "R42 The Crystal Palace"},
    {4, 3, false, "R43 Boss 4 (Geist, single-screen 320px arena)"},
    {4, 9, false, "R49 Round 4 Clear Demo"},
    {5, 1, true,  "R51 The Plains of Destiny"},
    {5, 3, false, "R53 Boss 5 (Dark Astal, single-screen 320px arena)"},
    {6, 4, false, "R64 Final Boss (Jerado, single-screen 320px arena)"},
    {9, 1, false, "R91 Stage Intro / Intermission"},
    {9, 4, false, "R94 Normal Title Screen"},
    {9, 5, false, "R95 Continue / Game Over"},
    {9, 6, false, "R96 Ending / Credits"},
    {9, 7, false, "R97 Options / Special"},
};

bool IsWidescreenGameplayScene() {
    const uint16_t mode = satrecomp::Ram16(astal::kModeWord);
    const uint16_t state = satrecomp::Ram16(astal::kModeStateWord);
    // Modes 00 (boot), 01 (LOG.BIN), 02 (APT.BIN), 03 (BPT.BIN Cinepak), 04 (TIT.BIN),
    // 07 (auto demo), 08 (title), 09 (soft reset) stay 4:3.
    if (mode != 5 && mode != 6) {
        return false;
    }
    // Mode 05 state 0x0d plays CPT.BIN Cinepak cutscene; keep 4:3.
    if (mode == 5 && state == 0x0d) {
        return false;
    }
    const uint16_t round = satrecomp::Ram16(astal::kRequestedRoundWord);
    const uint16_t stage = satrecomp::Ram16(astal::kRequestedStageWord);
    for (const WidescreenStageEntry &entry : kWidescreenStageTable) {
        if (entry.round == round && entry.stage == stage) {
            return entry.allowWidescreen;
        }
    }
    return false;
}

bool PillarboxScene() {
    return !IsWidescreenGameplayScene();
}

// Anchors Astal's VDP1 bottom HUD (y >= 188, texture in high VRAM >= 0x70000) to the left and right edges
// at exact 1:1 original pixel size, keeping the center emblem (x in [104, 216]) centered.
int AdjustAstalHudQuad(uint32_t /*vdp1Address*/, uint32_t texture, uint16_t width, uint16_t height,
                       float corner[4][2], float clip[4], uint32_t wideExtra,
                       satrecomp::Game::WideQuadPiece extraOut[2]) {
    if (wideExtra == 0 || texture < 0x70000u) {
        return 0;
    }
    const float extra = static_cast<float>(wideExtra);
    float minX = corner[0][0], maxX = corner[0][0];
    float minY = corner[0][1];
    for (int i = 1; i < 4; i++) {
        minX = std::min(minX, corner[i][0]);
        maxX = std::max(maxX, corner[i][0]);
        minY = std::min(minY, corner[i][1]);
    }
    // Only adjust bottom HUD band sprites (y >= 184).
    if (minY < 184.0f) {
        return 0;
    }
    // Undo the +extra shift applied by WidenQuad to recover original 320x224 coordinates.
    const float origMinX = minX - extra;
    const float origMaxX = maxX - extra;

    // Full-width 320x32 ornate golden HUD frame: split into Left [0..104], Center [104..216], Right [216..320]
    // at exact 1:1 original pixel size using hardware quad clipping.
    if (width == 320u && height == 32u && origMinX <= 1.0f && origMaxX >= 319.0f) {
        const float origCorner[4][2] = {
            {corner[0][0], corner[0][1]},
            {corner[1][0], corner[1][1]},
            {corner[2][0], corner[2][1]},
            {corner[3][0], corner[3][1]},
        };
        const float clipY0 = clip[1];
        const float clipY1 = clip[3];

        // Piece 0 (in-place): Left section [0..104] anchored flush left.
        for (int i = 0; i < 4; i++) {
            corner[i][0] = origCorner[i][0] - extra;
        }
        clip[0] = 0.0f;
        clip[1] = clipY0;
        clip[2] = 104.0f;
        clip[3] = clipY1;

        // Piece 1: Center section [104..216] stays centered.
        for (int i = 0; i < 4; i++) {
            extraOut[0].corner[i][0] = origCorner[i][0];
            extraOut[0].corner[i][1] = origCorner[i][1];
        }
        extraOut[0].clip[0] = 104.0f + extra;
        extraOut[0].clip[1] = clipY0;
        extraOut[0].clip[2] = 216.0f + extra;
        extraOut[0].clip[3] = clipY1;

        // Piece 2: Right section [216..320] anchored flush right.
        for (int i = 0; i < 4; i++) {
            extraOut[1].corner[i][0] = origCorner[i][0] + extra;
            extraOut[1].corner[i][1] = origCorner[i][1];
        }
        extraOut[1].clip[0] = 216.0f + 2.0f * extra;
        extraOut[1].clip[1] = clipY0;
        extraOut[1].clip[2] = 320.0f + 2.0f * extra;
        extraOut[1].clip[3] = clipY1;
        return 2;
    }

    // Individual left HUD icons (lives digit, P1 life apples, P1 apple tray).
    if (origMinX < 100.0f) {
        for (int i = 0; i < 4; i++) {
            corner[i][0] -= extra;
        }
        return 0;
    }
    // Individual right HUD icons (1P/2P label, bird/item oval, P2 life apples, P2 apple tray).
    if (origMaxX > 220.0f) {
        for (int i = 0; i < 4; i++) {
            corner[i][0] += extra;
        }
        return 0;
    }
    // Center HUD emblem / crystal gauge stays centered.
    return 0;
}

void ApplyWidescreenHooks() {
    const uint32_t extra = satrecomp::WideExtra();
    const bool wideActive = extra > 0 && IsWidescreenGameplayScene();

    // 1. Resident A0SYS.BIN right-side sprite culling bounds (320 -> 320 + extra).
    if (wideActive) {
        const uint16_t wideMaxX = static_cast<uint16_t>(320u + extra);
        satrecomp::SetRam16(astal::kSpriteQueueAdd3CullX, wideMaxX);
        satrecomp::SetRam16(astal::kSpriteQueueAdd4CullX, wideMaxX);
        satrecomp::SetRam16(astal::kSpriteQueueAdd5CullX, wideMaxX);
        g_wideCullPatched = true;
    } else if (g_wideCullPatched) {
        satrecomp::SetRam16(astal::kSpriteQueueAdd3CullX, 320u);
        satrecomp::SetRam16(astal::kSpriteQueueAdd4CullX, 320u);
        satrecomp::SetRam16(astal::kSpriteQueueAdd5CullX, 320u);
        g_wideCullPatched = false;
    }

    // 2. Stage camera level-edge clamps in Object Slot 4 (0x060c76f4 + 44 / + 48).
    // Shifting minCenterX inward by +extra and maxCenterX inward by -extra keeps the wider viewport
    // strictly inside [0, levelWidth] at level start and level end with zero wrapped/blank columns.
    const uint32_t camHandler = satrecomp::Ram32(astal::kCameraObjectPtr);
    if (camHandler != g_wideCamHandler) {
        g_wideCamHandler = camHandler;
        g_wideCamOrigMinX = 0;
        g_wideCamOrigMaxX = 0;
        g_wideCamAppliedExtra = 0;
        g_wideCamReasserts = 0;
    }
    if (wideActive && camHandler != 0) {
        const uint32_t curMinX = satrecomp::Ram32(astal::kCameraMinCenterXAddr);
        const uint32_t curMaxX = satrecomp::Ram32(astal::kCameraMaxCenterXAddr);
        const uint32_t padFixed = extra << 16;
        // Re-apply whenever the stage script writes/resets default 4:3 bounds (minCX == 160.0).
        if (curMinX == 0x00A00000u && curMaxX > curMinX + 2u * padFixed && curMaxX < 0x40000000u) {
            g_wideCamOrigMinX = curMinX;
            g_wideCamOrigMaxX = curMaxX;
            const uint32_t newMinX = curMinX + padFixed;
            const uint32_t newMaxX = curMaxX - padFixed;
            satrecomp::SetRam32(astal::kCameraMinCenterXAddr, newMinX);
            satrecomp::SetRam32(astal::kCameraMaxCenterXAddr, newMaxX);
            g_wideCamAppliedExtra = extra;
            // Stages like R11/R42/R51 re-write minX=160 every tick during RunFrame and step camCenterX
            // toward the player by up to 8 px/tick; pre-compensate by the observed deficit so the
            // active display lands flush at x=0 with zero wrapped/blank columns.
            const uint32_t cx = satrecomp::Ram32(astal::kCameraCenterXFixed);
            if (cx < newMinX) {
                const uint32_t deficit = g_wideCamReasserts > 0 ? std::min<uint32_t>(newMinX - cx, 8u << 16) : 0u;
                satrecomp::SetRam32(astal::kCameraCenterXFixed, newMinX + deficit);
            } else if (cx > newMaxX) {
                const uint32_t deficit = g_wideCamReasserts > 0 ? std::min<uint32_t>(cx - newMaxX, 8u << 16) : 0u;
                satrecomp::SetRam32(astal::kCameraCenterXFixed, newMaxX - deficit);
            }
            g_wideCamReasserts++;
        } else if (g_wideCamAppliedExtra != 0 && g_wideCamAppliedExtra != extra && g_wideCamOrigMinX != 0) {
            const uint32_t newMinX = g_wideCamOrigMinX + padFixed;
            const uint32_t newMaxX = g_wideCamOrigMaxX - padFixed;
            if (newMaxX > newMinX) {
                satrecomp::SetRam32(astal::kCameraMinCenterXAddr, newMinX);
                satrecomp::SetRam32(astal::kCameraMaxCenterXAddr, newMaxX);
                g_wideCamAppliedExtra = extra;
            }
        }
    } else if (!wideActive && g_wideCamAppliedExtra != 0 && camHandler != 0 && g_wideCamOrigMinX != 0) {
        satrecomp::SetRam32(astal::kCameraMinCenterXAddr, g_wideCamOrigMinX);
        satrecomp::SetRam32(astal::kCameraMaxCenterXAddr, g_wideCamOrigMaxX);
        g_wideCamAppliedExtra = 0;
    }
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
    ar.Pod(g_skipLogosTriggered);
    ar.Pod(g_debugWasEnabled);
    ar.Pod(g_unlockWasEnabled);
    ar.Pod(g_jpWasEnabled);
    ar.Pod(g_prevExtraLivesChoice);
    ar.Pod(g_extraLivesWasEnabled);
    ar.Pod(g_extraLivesAppliedForRun);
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

    ApplyWidescreenHooks();

    const bool altTitleOn = satrecomp::FeatureOn("alt_title");
    const bool vhsLogoOn = satrecomp::FeatureOn("vhs_logo");
    const bool skipLogosOn = satrecomp::FeatureOn("skip_logos");
    const bool debugOn = satrecomp::FeatureOn("debug_display");
    const bool unlockOn = satrecomp::FeatureOn("unlock_stage_select");
    const bool jpOn = satrecomp::FeatureOn("jp_difficulty");
    const int extraLivesChoice = satrecomp::FeatureValue("extra_lives");
    const bool anyEnabled = altTitleOn || vhsLogoOn || skipLogosOn || debugOn || unlockOn || jpOn || (extraLivesChoice > 0);
    if (!anyEnabled && !g_debugWasEnabled && !g_unlockWasEnabled && !g_jpWasEnabled && !g_extraLivesWasEnabled) {
        g_prevMode = mode;
        return;
    }

    if (vhsLogoOn && !g_vhsTriggered && g_prevMode == 0 && mode == 2) {
        satrecomp::SetRam16(astal::kModeWord, 1);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        g_vhsTriggered = true;
        mode = 1;
    } else if (skipLogosOn && !g_skipLogosTriggered && g_prevMode == 0 && mode == 2) {
        const uint16_t targetTitle = altTitleOn ? 4u : 8u;
        satrecomp::SetRam16(astal::kModeWord, targetTitle);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        satrecomp::SetRam16(astal::kTitleResultWord, 1);
        g_skipLogosTriggered = true;
        mode = targetTitle;
    }

    if (skipLogosOn && mode == 9 && g_prevMode != 9) {
        const uint16_t targetTitle = altTitleOn ? 4u : 8u;
        satrecomp::SetRam16(astal::kModeWord, targetTitle);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        satrecomp::SetRam16(astal::kTitleResultWord, 1);
        mode = targetTitle;
    }

    if (altTitleOn && mode == 8 && g_prevMode != 8) {
        satrecomp::SetRam16(astal::kModeWord, 4);
        satrecomp::SetRam16(astal::kModeStateWord, 0);
        satrecomp::SetRam16(astal::kModeSubstateWord, 0);
        mode = 4;
    }

    if (debugOn) {
        if (mode != 0) {
            satrecomp::SetRam16(astal::kDebugDisplayWord, 1);
            g_debugWasEnabled = true;
        }
    } else if (g_debugWasEnabled) {
        satrecomp::SetRam16(astal::kDebugDisplayWord, 0);
        g_debugWasEnabled = false;
    }

    if (unlockOn) {
        if (mode == 8) {
            satrecomp::SetRam32(astal::kSecretModeFlag, 1);
            satrecomp::SetRam32(astal::kStageSelectUnlockedFlag, 1);
            g_unlockWasEnabled = true;
        }
    } else if (g_unlockWasEnabled) {
        if (mode == 8) {
            satrecomp::SetRam32(astal::kSecretModeFlag, 0);
            satrecomp::SetRam32(astal::kStageSelectUnlockedFlag, 0);
        }
        g_unlockWasEnabled = false;
    }

    if (jpOn) {
        if (mode == 5 || mode == 6) {
            uint8_t *maxHp = satrecomp::Ram(astal::kMaxHpByte);
            uint8_t *curHp = satrecomp::Ram(astal::kCurrentHpByte);
            if (maxHp && curHp && *maxHp == 3) {
                *maxHp = 5;
                if (*curHp > 0 && *curHp <= 3) {
                    *curHp = static_cast<uint8_t>(*curHp + 2);
                }
            }
            satrecomp::SetRam32(astal::kContinuesUsedLong, 0);
            g_jpWasEnabled = true;
        }
    } else if (g_jpWasEnabled) {
        if (mode == 5 || mode == 6) {
            uint8_t *maxHp = satrecomp::Ram(astal::kMaxHpByte);
            uint8_t *curHp = satrecomp::Ram(astal::kCurrentHpByte);
            if (maxHp && curHp && *maxHp == 5) {
                *maxHp = 3;
                if (*curHp > 3) {
                    *curHp = 3;
                }
            }
        }
        g_jpWasEnabled = false;
    }

    // Extra starting lives (5..25): overrides the USA/Options cap of 5 lives without freezing life loss.
    if ((mode != 5 && mode != 6) || modeState < 2) {
        g_extraLivesAppliedForRun = false;
    }
    if (extraLivesChoice > 0) {
        const uint8_t targetLives = static_cast<uint8_t>(std::clamp(4 + extraLivesChoice, 5, 25));
        satrecomp::SetRam32(astal::kLivesSettingLong, static_cast<uint32_t>(targetLives));
        if ((mode == 5 || mode == 6) && modeState >= 2) {
            uint8_t *lives = satrecomp::Ram(astal::kReserveLivesByte);
            const bool raisedLive = (extraLivesChoice != g_prevExtraLivesChoice);
            if (lives && (!g_extraLivesAppliedForRun || raisedLive)) {
                *lives = targetLives;
                g_extraLivesAppliedForRun = true;
            }
        }
        g_extraLivesWasEnabled = true;
    } else if (g_extraLivesWasEnabled) {
        satrecomp::SetRam32(astal::kLivesSettingLong, 3u);
        g_extraLivesWasEnabled = false;
        g_extraLivesAppliedForRun = false;
    }
    g_prevExtraLivesChoice = extraLivesChoice;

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
        "Boots into Astal's unused developer title screen (TIT.BIN) with a full stage/boss/cutscene selector and extended sound test.",
        0,
    });
    game.features.push_back({
        "vhs_logo",
        "Extras",
        "Alternate VHS Sega logo",
        "Plays the unused VHS-style Sega logo animation (LOG.BIN) on startup instead of skipping straight to the opening.",
        0,
    });
    game.features.push_back({
        "debug_display",
        "Extras",
        "Developer debug display",
        "Toggles the game's built-in developer debug text and VBlank/HCNT CPU usage bar live during gameplay.",
        0,
    });
    game.features.push_back({
        "unlock_stage_select",
        "Extras",
        "Unlock Secret Mode and Stage Select",
        "Unlocks Secret Mode (99 lives, hidden sound test tracks) and Stage Select on the title screen without entering the two-controller button codes.",
        0,
    });
    game.features.push_back({
        "jp_difficulty",
        "Extras",
        "Japanese difficulty",
        "Uses the Japanese Saturn release's gentler balance: 5 life points (apples) and unlimited continues instead of the USA release's 3 life points and 1 continue.",
        0,
    });
    game.features.push_back({
        "extra_lives",
        "Extras",
        "Starting lives (5-25)",
        "Increases starting reserve lives beyond the original Options maximum of 5, up to 25 lives. Default (Off) keeps the original 3 lives. Takes effect on new game or immediately when raised mid-stage without freezing life loss.",
        0,
        {"Default", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25"},
    });
    game.features.push_back({
        "skip_logos",
        "Extras",
        "Skip opening logos",
        "Skips the opening artwork (APT.BIN) and soft-reset Sega logo (R91.BIN) straight to the title screen (takes effect on next boot or soft reset).",
        0,
    });
    astal::RegisterVisualTest();
    satrecomp::RegisterLifts(kSpriteIdentityLifts, sizeof(kSpriteIdentityLifts) / sizeof(kSpriteIdentityLifts[0]));

    game.frame = OnFrame;
    game.state = OnState;
    game.wideBaseWidth = 320;
    game.pillarbox = PillarboxScene;
    game.widescreenAdjustQuad = AdjustAstalHudQuad;
    game.commandIdentity = QueryCommandIdentity;
    game.disallowInterpolation = DisallowInterpolation;
}
