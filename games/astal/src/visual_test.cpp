// SPDX-License-Identifier: GPL-3.0-only
// Temporary developer Visual Test menu on Astal's Title Screen (mode 08).
// Isolated from normal gameplay and headless determinism runs.

#include "visual_test.h"

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace astal {

#if ASTAL_ENABLE_VISUAL_TEST

namespace {

enum class TargetKind : uint8_t {
    Stage,
    Mode,
};

struct VisualEntry {
    const char *label;
    const char *description;
    TargetKind kind;
    uint16_t a; // round (Stage) or mode (Mode)
    uint16_t b; // stage (Stage) or unused
};

constexpr VisualEntry kEffectEntries[] = {
    {"Shadows & God Rays [R11]", "Round 1-1 (The Journey Begins): MSB-on ground shadow & diagonal god rays", TargetKind::Stage, 1, 1},
    {"Water & River Waves [R31]", "Round 3-1 (The River of Dreams): swirling blue water & transparency", TargetKind::Stage, 3, 1},
    {"Dark Cave & Light Shafts [R12]", "Round 1-2 (Into the Darkness): stalactite cave & diagonal light bands", TargetKind::Stage, 1, 2},
    {"Ice Cave & Mist [R41]", "Round 4-1 (Glacial Rift): blue ice cavern, icicles & mist", TargetKind::Stage, 4, 1},
    {"Crystal Cavern & Glow [R42]", "Round 4-2 (The Crystal Palace): purple/cyan crystal lighting", TargetKind::Stage, 4, 2},
    {"Fire Dragon & Lava [R22]", "Round 2-2 (Volcanic Valley): fire-breathing dragon & magma glow", TargetKind::Stage, 2, 2},
    {"Volcanic Mountains [R21]", "Round 2-1 (Volcanic Valley): red/orange volcanic terrain", TargetKind::Stage, 2, 1},
    {"Sea of Clouds [R23]", "Round 2-3 (Sea of Clouds): floating islands, purple clouds & red sky vortex", TargetKind::Stage, 2, 3},
    {"Boss 1: Bat Swarm [R14]", "Boss 1 (R14BOSS.BIN): night sky, moon & sprite priorities", TargetKind::Stage, 1, 4},
    {"Boss 2: Cavern Vortex [R24]", "Boss 2: blue swirling cavern monster", TargetKind::Stage, 2, 4},
    {"Vortex Floor & Vines [R33]", "Round 3-3 (The Forest Fiend): purple RBG0 vortex floor & vines", TargetKind::Stage, 3, 3},
    {"RBG0 Perspective Floor [R51]", "Round 5-1 (The Plains of Destiny): cracked plains RBG0 floor", TargetKind::Stage, 5, 1},
    {"Boss 4: Crystal Branches [R43]", "Boss 4: dark branches & crystal effects", TargetKind::Stage, 4, 3},
    {"Boss 5: Geist [R53]", "Boss 5 (Destiny Unfolds): Geist on floating cloud island", TargetKind::Stage, 5, 3},
    {"Final Boss [R64]", "Final Boss (The Fight of the Future, R64BOSS.BIN): red curtain & RBG0 floor", TargetKind::Stage, 6, 4},
    {"Forest & Wind Layers [R13]", "Round 1-3 (The Deep Forest): layered forest platforms & foreground", TargetKind::Stage, 1, 3},
    {"Opening Artwork [APT]", "Mode 02 (APT.BIN): Opening artwork & fade transitions", TargetKind::Mode, 2, 0},
    {"Anime Intro Video [BPT]", "Mode 03 (BPT.BIN): Cinepak video playback", TargetKind::Mode, 3, 0},
    {"In-Game Logo: Soft Reset [R91]", "Mode 09 (R91.BIN): Standard in-game Sega logo", TargetKind::Mode, 9, 0},
    {"In-Game Logo: VHS Alt [LOG]", "Mode 01 (LOG.BIN): Unused alternate VHS Sega logo", TargetKind::Mode, 1, 0},
};

constexpr VisualEntry kStageEntries[] = {
    {"R11 - Round 1-1 (The Journey Begins)", "Forest floor, shadows & god rays", TargetKind::Stage, 1, 1},
    {"R12 - Round 1-2 (Into the Darkness)", "Dark stalactite cave & light shafts", TargetKind::Stage, 1, 2},
    {"R13 - Round 1-3 (The Deep Forest)", "Forest platforms & pastel sky", TargetKind::Stage, 1, 3},
    {"R14 - Boss 1 (The Evil Eye)", "Night sky, moon & bat swarm", TargetKind::Stage, 1, 4},
    {"R19 - Round 1-9 (Cutscene)", "Intermission / cutscene", TargetKind::Stage, 1, 9},
    {"R21 - Round 2-1 (Volcanic Valley)", "Red/orange volcanic terrain", TargetKind::Stage, 2, 1},
    {"R22 - Round 2-2 (Volcanic Valley)", "Fire dragon & magma glow", TargetKind::Stage, 2, 2},
    {"R23 - Round 2-3 (Sea of Clouds)", "Floating islands & purple clouds", TargetKind::Stage, 2, 3},
    {"R24 - Boss 2 (Cavern Vortex)", "Blue swirling cavern boss", TargetKind::Stage, 2, 4},
    {"R29 - Round 2-9 (Cutscene)", "Intermission / cutscene", TargetKind::Stage, 2, 9},
    {"R31 - Round 3-1 (The River of Dreams)", "Swirling blue water & waves", TargetKind::Stage, 3, 1},
    {"R33 - Round 3-3 (The Forest Fiend)", "Purple RBG0 vortex floor & vines", TargetKind::Stage, 3, 3},
    {"R39 - Round 3-9 (Cutscene)", "Intermission / cutscene", TargetKind::Stage, 3, 9},
    {"R41 - Round 4-1 (Glacial Rift)", "Blue ice cavern & mist", TargetKind::Stage, 4, 1},
    {"R42 - Round 4-2 (The Crystal Palace)", "Purple/cyan crystal cavern", TargetKind::Stage, 4, 2},
    {"R43 - Boss 4 (Crystal Branches)", "Dark branches & crystal effects", TargetKind::Stage, 4, 3},
    {"R49 - Round 4-9 (Cutscene)", "Intermission / cutscene", TargetKind::Stage, 4, 9},
    {"R51 - Round 5-1 (The Plains of Destiny)", "Cracked plains RBG0 floor", TargetKind::Stage, 5, 1},
    {"R53 - Boss 5 (Destiny Unfolds)", "Geist on floating cloud island", TargetKind::Stage, 5, 3},
    {"R64 - Final Boss (Fight of the Future)", "Red curtain & RBG0 floor", TargetKind::Stage, 6, 4},
    {"R91 - Logo (Mode 09)", "In-game Sega logo", TargetKind::Stage, 9, 1},
    {"R94 - Title / Options", "Title & options overlay", TargetKind::Stage, 9, 4},
    {"R95 - Continue / Game Over", "Continue / game over", TargetKind::Stage, 9, 5},
    {"R96 - Staff Roll / Credits", "Credits sequence", TargetKind::Stage, 9, 6},
    {"R97 - Ending", "Ending sequence", TargetKind::Stage, 9, 7},
};

constexpr int kEffectCount = static_cast<int>(sizeof(kEffectEntries) / sizeof(kEffectEntries[0]));
constexpr int kStageCount = static_cast<int>(sizeof(kStageEntries) / sizeof(kStageEntries[0]));

constexpr uint16_t kPadUp = 1u << 12;
constexpr uint16_t kPadDown = 1u << 13;
constexpr uint16_t kPadLeft = 1u << 14;
constexpr uint16_t kPadRight = 1u << 15;
constexpr uint16_t kPadStart = 1u << 11;
constexpr uint16_t kPadA = 1u << 10;
constexpr uint16_t kPadC = 1u << 9;
constexpr uint16_t kPadB = 1u << 8;
constexpr uint16_t kPadX = 1u << 6;

bool g_menuOpen = false;
bool g_hudShown = false;
bool g_hudDirty = true;
bool g_testInvulnerable = false;
int g_tab = 0; // 0 = Effects Showcase, 1 = Stage Select (25)
int g_cursor[2] = {0, 0};
uint16_t g_prevPad = 0;
int g_repeatTimer = 0;

bool IsInvulnerableActive() {
    return g_testInvulnerable || satrecomp::FeatureOn("test_invulnerable");
}

bool IsVisualTestActive() {
    if (satrecomp::FeatureOn("visual_test")) {
        return true;
    }
    const char *driver = SDL_GetCurrentVideoDriver();
    return driver && std::strcmp(driver, "dummy") != 0 && std::strcmp(driver, "offscreen") != 0;
}

bool LiftPadRead(satrecomp::Guest &guest) {
    if (!g_menuOpen) {
        return false;
    }
    satrecomp::SetRam16(kPad1RemappedHeld, 0);
    satrecomp::SetRam16(kPad1RemappedEdge, 0);
    satrecomp::SetRam16(kPad1RawHeld, 0);
    satrecomp::SetRam16(kPad1RawEdge, 0);
    satrecomp::SetRam16(kPad2RemappedHeld, 0);
    satrecomp::SetRam16(kPad2RemappedEdge, 0);
    satrecomp::SetRam16(kPad2RawHeld, 0);
    satrecomp::SetRam16(kPad2RawEdge, 0);
    guest.Return(100);
    return true;
}

constexpr satrecomp::Lift kVisualTestLifts[] = {
    {"AstalVisualTestPadSuppress", kPadRead, 16, 0x1C63039393F223D9ull, LiftPadRead, false, 0xFFFFu},
};

uint32_t FindTitleMenuObject() {
    for (int i = 0; i < 255; i++) {
        const uint32_t addr = kObjectPoolBase + static_cast<uint32_t>(i) * 128u;
        if (satrecomp::Ram32(addr) == kR94TitleMenuUpdate) {
            return addr;
        }
    }
    return 0;
}

void CloseMenu() {
    g_menuOpen = false;
    g_hudDirty = true;
    if (g_hudShown) {
        satrecomp::SetHud({});
        g_hudShown = false;
    }
}

void LaunchEntry(const VisualEntry &entry) {
    CloseMenu();
    if (entry.kind == TargetKind::Stage) {
        satrecomp::SetRam16(kRequestedRoundWord, entry.a);
        satrecomp::SetRam16(kRequestedStageWord, entry.b);
        satrecomp::SetRam16(kModeWord, 6);
    } else {
        satrecomp::SetRam16(kModeWord, entry.a);
    }
    satrecomp::SetRam16(kModeStateWord, 0);
    satrecomp::SetRam16(kModeSubstateWord, 0);
}

void UpdateHudOverlay() {
    if (!g_hudDirty && g_hudShown) {
        return;
    }
    const VisualEntry *entries = g_tab == 0 ? kEffectEntries : kStageEntries;
    const int count = g_tab == 0 ? kEffectCount : kStageCount;
    const int cur = std::clamp(g_cursor[g_tab], 0, count - 1);
    const int visible = 9;
    int start = std::max(0, cur - visible / 2);
    if (start + visible > count) {
        start = std::max(0, count - visible);
    }
    const int end = std::min(count, start + visible);

    std::vector<satrecomp::HudLine> lines;
    std::string header = g_tab == 0 ? "VISUAL TEST  [Effects Showcase]  |  Stage Select (25)"
                                    : "VISUAL TEST   Effects Showcase   | [Stage Select (25)]";
    header += IsInvulnerableActive() ? "   [INVULN: ON]" : "   [INVULN: OFF]";
    lines.push_back({0.06f, 0.06f, -1, std::move(header)});
    for (int i = start; i < end; i++) {
        const float y = 0.14f + static_cast<float>(i - start) * 0.068f;
        std::string text = (i == cur ? "> " : "  ") + std::string(entries[i].label);
        lines.push_back({0.06f, y, -1, text});
    }
    lines.push_back({0.06f, 0.79f, -1, entries[cur].description});
    lines.push_back({0.06f, 0.87f, -1, "Up/Down: Select  Left/Right: Tab  X: Invuln  A/C/Start: Launch  B: Back"});
    satrecomp::SetHud(std::move(lines));
    g_hudShown = true;
    g_hudDirty = false;
}

} // namespace

void RegisterVisualTest() {
    satrecomp::TheGame().features.push_back({
        "visual_test",
        "Developer",
        "Visual Test menu (headless override)",
        "Enable the title-screen Visual Test menu in headless runs (always active in desktop window mode).",
        0,
    });
    satrecomp::TheGame().features.push_back({
        "test_invulnerable",
        "Developer",
        "Testing-only player invulnerability",
        "Suppress lethal player damage during gameplay and boss tests without altering normal movement, attacks, or enemy AI.",
        0,
    });
    satrecomp::RegisterLifts(kVisualTestLifts, 1);
}

void VisualTestOnState(satrecomp::Archive &ar) {
    ar.Mark(0x56545354u);
    ar.Pod(g_menuOpen);
    ar.Pod(g_testInvulnerable);
    ar.Pod(g_tab);
    ar.Pod(g_cursor);
    ar.Pod(g_prevPad);
    ar.Pod(g_repeatTimer);
    if (!ar.Saving()) {
        g_hudDirty = true;
    }
}

void VisualTestOnFrame() {
    const uint16_t mode = satrecomp::Ram16(kModeWord);
    if (IsInvulnerableActive() && (mode == 5 || mode == 6)) {
        uint8_t *curHp = satrecomp::Ram(kCurrentHpByte);
        uint8_t *maxHp = satrecomp::Ram(kMaxHpByte);
        if (curHp && maxHp && *maxHp > 0 && *curHp < *maxHp) {
            *curHp = *maxHp;
        }
        if (uint8_t *lives = satrecomp::Ram(kReserveLivesByte); lives && *lives < 3) {
            *lives = 3;
        }
        satrecomp::SetRam32(kContinuesUsedLong, 0);
    }

    if (!IsVisualTestActive()) {
        if (g_menuOpen || g_hudShown) {
            CloseMenu();
        }
        return;
    }

    if (mode != 8) {
        if (g_menuOpen || g_hudShown) {
            CloseMenu();
        }
        return;
    }

    if (!satrecomp::FeatureOn("unlock_stage_select")) {
        satrecomp::SetRam32(kStageSelectUnlockedFlag, 1);
        if (uint8_t *label = satrecomp::Ram(kR94StageSelectLabel)) {
            if (std::memcmp(label, "STAGE SELECT", 12) == 0) {
                std::memcpy(label, "VISUAL TEST\0", 12);
            }
        }
    }

    const uint32_t obj = FindTitleMenuObject();
    if (!g_menuOpen) {
        if (obj) {
            if (uint8_t *state = satrecomp::Ram(obj + 17)) {
                if (*state == 4) {
                    *state = 1;
                    g_menuOpen = true;
                    g_hudDirty = true;
                    g_prevPad = satrecomp::ReadPad(0);
                    g_repeatTimer = 0;
                    UpdateHudOverlay();
                }
            }
        }
        return;
    }

    if (obj) {
        satrecomp::SetRam16(obj + 108, 0);
    }

    const uint16_t pad = satrecomp::ReadPad(0);
    const uint16_t edge = static_cast<uint16_t>(pad & ~g_prevPad);
    g_prevPad = pad;

    const int count = g_tab == 0 ? kEffectCount : kStageCount;
    bool stepUp = (edge & kPadUp) != 0;
    bool stepDown = (edge & kPadDown) != 0;
    if ((pad & (kPadUp | kPadDown)) && !stepUp && !stepDown) {
        g_repeatTimer++;
        if (g_repeatTimer >= 16 && (g_repeatTimer % 4) == 0) {
            stepUp = (pad & kPadUp) != 0;
            stepDown = (pad & kPadDown) != 0;
        }
    } else if (!(pad & (kPadUp | kPadDown))) {
        g_repeatTimer = 0;
    }

    if (stepUp) {
        g_cursor[g_tab] = (g_cursor[g_tab] + count - 1) % count;
        g_hudDirty = true;
    } else if (stepDown) {
        g_cursor[g_tab] = (g_cursor[g_tab] + 1) % count;
        g_hudDirty = true;
    }

    if (edge & (kPadLeft | kPadRight)) {
        g_tab ^= 1;
        g_hudDirty = true;
    }

    if (edge & kPadX) {
        g_testInvulnerable = !g_testInvulnerable;
        g_hudDirty = true;
    }

    if (edge & kPadB) {
        CloseMenu();
        return;
    }

    if (edge & (kPadA | kPadC | kPadStart)) {
        const VisualEntry *entries = g_tab == 0 ? kEffectEntries : kStageEntries;
        LaunchEntry(entries[std::clamp(g_cursor[g_tab], 0, count - 1)]);
        return;
    }

    UpdateHudOverlay();
}

#else

void RegisterVisualTest() {}
void VisualTestOnFrame() {}
void VisualTestOnState(satrecomp::Archive &) {}

#endif // ASTAL_ENABLE_VISUAL_TEST

} // namespace astal
