// SPDX-License-Identifier: GPL-3.0-only
#include "title_menu.h"

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"

#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iterator>
#include <string>
#include <vector>

namespace astal {

namespace {

enum Item : uint8_t { kContinue, kGameStart, kLevelSelect, kOptions, kQuit };

// The title menu object (kR94TitleMenuUpdate): its state, and what its own menu keeps in it
constexpr uint32_t kObjectState = 17, kObjectText = 20, kObjectChoice = 104, kObjectBlink = 106, kObjectIdle = 108;
constexpr uint8_t kStateLeaving = 2, kStateStageSelect = 4;
// What the object does with each choice when its menu says something was chosen
constexpr uint8_t kChoiceStart = 0, kChoiceOptions = 1, kChoiceStageSelect = 2, kChoiceIdle = 3;
constexpr uint16_t kIdleFrames = 600;
constexpr uint16_t kEdgeUp = 0x1000, kEdgeDown = 0x2000, kEdgeStart = 0x0800;
constexpr uint32_t kConfirmSound = 0xC47C;

Item g_cursor = kGameStart;
bool g_cursorPlaced = false; // (this visit to the title: the first row is chosen until the player moves)
bool g_levelStart = false;   // the game about to start was chosen in Level Select
bool g_listLimited = false;  // the stage table is cut short after the last level reached
uint32_t g_limitAt = 0;      // the byte of it that was changed

int g_reached = 0; // the furthest level reached, as a place in the stage table (the player's, not a save state's)
bool g_reachedRead = false;

std::string ProgressPath() {
    return satrecomp::DataFilePath("progress.ini");
}

void ReadProgress() {
    if (g_reachedRead) {
        return;
    }
    g_reachedRead = true;
    if (const std::string path = ProgressPath(); !path.empty()) {
        recomp::Ini ini(path);
        ini.load();
        g_reached = std::clamp(atoi(ini.get("progress", "furthest_level").c_str()), 0, kStageTableStages - 1);
    }
}

void Reach(int level) {
    ReadProgress();
    if (level <= g_reached || level >= kStageTableStages || satrecomp::RunningAhead()) {
        return;
    }
    g_reached = level;
    if (const std::string path = ProgressPath(); !path.empty()) {
        recomp::Ini ini(path);
        ini.load();
        ini.set("progress", "furthest_level", std::to_string(level));
        ini.save();
    }
}

bool Offered() {
    return satrecomp::TheHost().menus && satrecomp::FeatureValue("title_menu") == 0;
}

bool AllLevelsUnlocked() {
    return satrecomp::Ram32(kStageSelectUnlockedFlag) != 0 && !g_levelStart;
}

const char *Text(Item item) {
    switch (item) {
    case kContinue: return "CONTINUE";
    case kGameStart: return "GAME START";
    case kLevelSelect: return "LEVEL SELECT";
    case kOptions: return "OPTIONS";
    default: return "QUIT";
    }
}

// In place of the routine that draws GAME START, OPTIONS (and STAGE SELECT) and moves between them: the same letters,
// colours, wobble, sounds and way out, with the rows this player has
bool TitleMenuItems(satrecomp::Guest &guest) {
    if (!Offered()) {
        return false;
    }
    ReadProgress();
    std::vector<Item> items;
    if (satrecomp::TheHost().quickSave) {
        items.push_back(kContinue);
    }
    items.push_back(kGameStart);
    if (g_reached > 0 || AllLevelsUnlocked()) {
        items.push_back(kLevelSelect);
    }
    items.push_back(kOptions);
    items.push_back(kQuit);
    int at = static_cast<int>(std::find(items.begin(), items.end(), g_cursor) - items.begin());
    if (!g_cursorPlaced || at == static_cast<int>(items.size())) {
        at = 0;
        g_cursorPlaced = true;
    }

    const uint32_t object = guest.R(4);
    uint32_t saved[16];
    for (unsigned n = 0; n < 16; n++) {
        saved[n] = guest.R(n);
    }
    // (the words, below the routine's stack while it draws them)
    const uint32_t words = saved[15] - 32;
    guest.R(15) = words;
    const uint16_t blink = guest.Read16(object + kObjectBlink);
    static constexpr int kWobble[] = {0, 1, 0, -1};
    const int wobble = kWobble[(blink >> 2) & 3];
    const int rowHeight = items.size() > 4 ? 9 : items.size() > 3 ? 10 : 12;
    const int top = 208 - static_cast<int>(items.size()) * rowHeight;
    for (int i = 0; i < static_cast<int>(items.size()); i++) {
        const char *text = Text(items[static_cast<size_t>(i)]);
        const int length = static_cast<int>(strlen(text));
        for (int c = 0; c <= length; c++) {
            guest.Write8(words + static_cast<uint32_t>(c), static_cast<uint8_t>(text[c]));
        }
        // (the original's places: GAME START at 128, OPTIONS at 138, STAGE SELECT at 120)
        const int x = items[static_cast<size_t>(i)] == kGameStart     ? 128
                      : items[static_cast<size_t>(i)] == kOptions     ? 138
                      : items[static_cast<size_t>(i)] == kLevelSelect ? 120
                      : items[static_cast<size_t>(i)] == kContinue    ? 134
                                                                      : 148;
        guest.Write32(object + kObjectText + 16, static_cast<uint32_t>(x + (i == at ? wobble : 0)) << 16);
        guest.Write32(object + kObjectText + 20, static_cast<uint32_t>(top + i * rowHeight) << 16);
        guest.R(4) = object + kObjectText;
        guest.R(5) = words;
        guest.Call(kR94DrawText);
    }
    guest.Write16(object + kObjectBlink, static_cast<uint16_t>(blink + 1));
    const uint16_t idle = static_cast<uint16_t>(guest.Read16(object + kObjectIdle) + 1);
    guest.Write16(object + kObjectIdle, idle);

    uint32_t chosen = 0;
    if (idle > kIdleFrames) {
        guest.Write8(object + kObjectChoice, kChoiceIdle);
        chosen = 1;
    } else {
        const uint16_t edge = guest.Read16(kPad1RawEdge);
        const int count = static_cast<int>(items.size());
        const int step = (edge & kEdgeUp) ? count - 1 : (edge & kEdgeDown) ? 1 : 0;
        if (step) {
            guest.Write16(object + kObjectIdle, 0);
            at = (at + step) % count;
            guest.R(4) = kR94CursorSoundObject;
            guest.Call(kObjectAlloc);
        }
        if (edge & kEdgeStart) {
            guest.R(4) = kConfirmSound;
            guest.Call(kPlaySoundEffect);
            switch (items[static_cast<size_t>(at)]) {
            case kContinue: satrecomp::AskHost(satrecomp::HostRequest::Continue); break;
            case kQuit: satrecomp::AskHost(satrecomp::HostRequest::Quit); break;
            case kGameStart: guest.Write8(object + kObjectChoice, kChoiceStart); chosen = 1; break;
            case kOptions: guest.Write8(object + kObjectChoice, kChoiceOptions); chosen = 1; break;
            case kLevelSelect:
                guest.Write8(object + kObjectChoice, kChoiceStageSelect);
                guest.Write32(kStageSelectIndexLong, static_cast<uint32_t>(AllLevelsUnlocked() ? 0 : g_reached));
                chosen = 1;
                break;
            }
        }
    }
    g_cursor = items[static_cast<size_t>(at)];
    for (unsigned n = 0; n < 16; n++) {
        guest.R(n) = saved[n];
    }
    guest.R(0) = chosen;
    guest.Return(2000);
    return true;
}

constexpr satrecomp::Lift kTitleMenuLifts[] = {
    {"AstalTitleMenuItems", kR94TitleMenuItems, 32, 0x6f28e0c39a6b40d2ull, TitleMenuItems},
};

uint32_t TitleMenuObject() {
    for (uint32_t i = 0; i < 255; i++) {
        const uint32_t object = kObjectPoolBase + i * 128u;
        if (satrecomp::Ram32(object) == kR94TitleMenuUpdate) {
            return object;
        }
    }
    return 0;
}

// The game's own stage select goes on to a stage only when its entry says so: no further than the player has been
void LimitLevels(bool limit) {
    if (limit == g_listLimited) {
        return;
    }
    if (limit) {
        g_limitAt = kStageTable + static_cast<uint32_t>(g_reached + 1) * kStageTableEntrySize + kStageTableSelectable;
    }
    if (uint8_t *selectable = satrecomp::Ram(g_limitAt)) {
        *selectable = limit ? 0 : 1;
        g_listLimited = limit;
    }
}

} // namespace

void RegisterTitleMenu() {
    satrecomp::TheGame().features.push_back({
        "title_menu",
        "Gameplay",
        "Title menu",
        "Extended: the title menu also has Continue (from the quick save), Level Select (the levels you have reached) and "
        "Quit. Original: the menu as it was.",
        0,
        {"Extended", "Original"},
    });
    satrecomp::RegisterLifts(kTitleMenuLifts, std::size(kTitleMenuLifts));
}

void TitleMenuOnState(satrecomp::Archive &ar) {
    ar.Pod(g_cursor);
    ar.Pod(g_cursorPlaced);
    ar.Pod(g_levelStart);
    ar.Pod(g_listLimited);
    ar.Pod(g_limitAt);
}

void TitleMenuOnFrame() {
    if (!satrecomp::TheHost().menus) {
        return;
    }
    const uint16_t mode = satrecomp::Ram16(kModeWord), modeState = satrecomp::Ram16(kModeStateWord);
    if (mode == 8) {
        const uint32_t object = Offered() ? TitleMenuObject() : 0;
        const uint8_t *state = object ? satrecomp::Ram(object + kObjectState) : nullptr;
        LimitLevels(state && *state == kStateStageSelect && !AllLevelsUnlocked() && g_reached + 1 < kStageTableStages);
        if (state && *state == kStateLeaving && satrecomp::Ram32(kStageSelectChosenLong) == 1 && !AllLevelsUnlocked()) {
            // (mode 05 looks at the chosen stage only with stage select unlocked: until it has)
            g_levelStart = true;
            satrecomp::SetRam32(kStageSelectUnlockedFlag, 1);
        }
        return;
    }
    LimitLevels(false);
    g_cursorPlaced = false;
    if (g_levelStart && (mode != 5 || modeState >= 1)) {
        g_levelStart = false;
        satrecomp::SetRam32(kStageSelectUnlockedFlag, 0);
    }
    if (mode == 5 && modeState >= 3) {
        Reach(static_cast<int>(std::min<uint32_t>(satrecomp::Ram32(kStageIndexLong), 255)));
    }
}

} // namespace astal
