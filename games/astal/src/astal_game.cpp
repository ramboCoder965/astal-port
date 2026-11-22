// SPDX-License-Identifier: GPL-3.0-only
// Optional Astal (USA) (3S) extras registered via satrecomp::RegisterGame().
// All features default to off so base gameplay and determinism are unchanged.

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"
#include "visual_test.h"

#include <cstdint>

namespace {

uint16_t g_prevMode = 0;
bool g_vhsTriggered = false;
bool g_debugWasEnabled = false;
bool g_registered = false;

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

    game.frame = OnFrame;
    game.state = OnState;
}
