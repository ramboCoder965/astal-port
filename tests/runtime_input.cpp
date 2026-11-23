// SPDX-License-Identifier: GPL-3.0-only
// Milestone 7 automated acceptance test using SDL3's virtual joystick API:
// covers add, remove, re-add, pause-on-disconnect trigger, DualShock 4 / DualSense / Xbox
// device recognition & button glyphs, radial deadzone + 8-way stick gate, live remap,
// per-device-type settings.ini persistence, and P2 keyboard coexistence.
#include "input_config.h"

#include <SDL3/SDL.h>

#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr uint16_t kUp = 1u << 12;
constexpr uint16_t kDown = 1u << 13;
constexpr uint16_t kLeft = 1u << 14;
constexpr uint16_t kRight = 1u << 15;
constexpr uint16_t kStart = 1u << 11;
constexpr uint16_t kA = 1u << 10;
constexpr uint16_t kB = 1u << 8;
constexpr uint16_t kC = 1u << 9;
constexpr uint16_t kX = 1u << 6;
constexpr uint16_t kY = 1u << 5;
constexpr uint16_t kZ = 1u << 4;
constexpr uint16_t kL = 1u << 3;
constexpr uint16_t kR = 1u << 7;

void require(bool cond, const std::string &msg) {
    if (!cond) {
        throw std::runtime_error(msg);
    }
}

uint16_t readPadWithBindings(SDL_Gamepad *gp, const port::Bindings &b, int player) {
    uint16_t pad = 0;
    for (int a = 0; a < port::ActionCount(); a++) {
        const port::PadInput in = b.pad[player][a];
        if ((in.button >= 0 && SDL_GetGamepadButton(gp, static_cast<SDL_GamepadButton>(in.button))) ||
            (in.axis >= 0 && SDL_GetGamepadAxis(gp, static_cast<SDL_GamepadAxis>(in.axis)) > 16000)) {
            pad |= port::ActionBits(a);
        }
    }
    const int16_t lx = SDL_GetGamepadAxis(gp, SDL_GAMEPAD_AXIS_LEFTX);
    const int16_t ly = SDL_GetGamepadAxis(gp, SDL_GAMEPAD_AXIS_LEFTY);
    pad |= port::StickTo8Way(lx, ly, kUp, kDown, kLeft, kRight);
    return pad;
}

void testGlyphsAndDeviceDetection() {
    using port::PadDeviceType;
    using port::PadInput;

    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_PS4, "Controller") == PadDeviceType::DualShock4,
            "PS4 type must map to DualShock4");
    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_PS5, "Controller") == PadDeviceType::DualSense,
            "PS5 type must map to DualSense");
    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_XBOXONE, "Controller") == PadDeviceType::Xbox,
            "XboxOne type must map to Xbox");
    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_STANDARD, "DualSense Wireless Controller") ==
                PadDeviceType::DualSense,
            "Name fallback must recognize DualSense");
    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_STANDARD, "DualShock 4") == PadDeviceType::DualShock4,
            "Name fallback must recognize DualShock 4");
    require(port::DetectPadDeviceTypeFromInfo(SDL_GAMEPAD_TYPE_STANDARD, "Xbox Series X") == PadDeviceType::Xbox,
            "Name fallback must recognize Xbox");

    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_SOUTH, -1}, PadDeviceType::DualSense) == "Cross", "DS5 South");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_EAST, -1}, PadDeviceType::DualSense) == "Circle", "DS5 East");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_WEST, -1}, PadDeviceType::DualSense) == "Square", "DS5 West");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_NORTH, -1}, PadDeviceType::DualSense) == "Triangle", "DS5 North");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_BACK, -1}, PadDeviceType::DualSense) == "Create", "DS5 Create");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_BACK, -1}, PadDeviceType::DualShock4) == "Share", "DS4 Share");
    require(port::PadInputGlyph({-1, SDL_GAMEPAD_AXIS_LEFT_TRIGGER}, PadDeviceType::DualShock4) == "L2", "DS4 L2");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_SOUTH, -1}, PadDeviceType::Xbox) == "A", "Xbox A");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_WEST, -1}, PadDeviceType::Xbox) == "X", "Xbox X");
    require(port::PadInputGlyph({SDL_GAMEPAD_BUTTON_START, -1}, PadDeviceType::Xbox) == "Menu", "Xbox Menu");
    require(port::PadInputGlyph({-1, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER}, PadDeviceType::Xbox) == "RT", "Xbox RT");

    const auto dsHints = port::MenuHintStrings(PadDeviceType::DualSense);
    require(dsHints.first == "Enter or Cross" && dsHints.second == "Esc or Circle", "DualSense menu hints");
    const auto xbHints = port::MenuHintStrings(PadDeviceType::Xbox);
    require(xbHints.first == "Enter or A" && xbHints.second == "Esc or B", "Xbox menu hints");
}

void testRadialDeadzoneAnd8WayGate() {
    auto gate = [](int16_t x, int16_t y) { return port::StickTo8Way(x, y, kUp, kDown, kLeft, kRight, 10000); };
    require(gate(0, 0) == 0, "Center must be neutral");
    require(gate(6000, 6000) == 0, "Inside radial deadzone (r=8485 < 10000) must be neutral");
    require(gate(20000, 3000) == kRight, "Pure East sector must not trigger diagonal");
    require(gate(20000, 20000) == (kRight | kDown), "SE sector");
    require(gate(2000, 22000) == kDown, "Pure South sector");
    require(gate(-20000, 20000) == (kLeft | kDown), "SW sector");
    require(gate(-22000, -2000) == kLeft, "Pure West sector");
    require(gate(-20000, -20000) == (kLeft | kUp), "NW sector");
    require(gate(-2000, -22000) == kUp, "Pure North sector");
    require(gate(20000, -20000) == (kRight | kUp), "NE sector");
}

void testDefaultBindingsAndP2Keyboard() {
    const port::Bindings def = port::DefaultBindings();
    // Action-based Astal Type 0 defaults: C (idx 7) = South, B (idx 6) = West, A (idx 5) = East,
    // X (idx 8) = North, Y (idx 9) = LB, Z (idx 10) = RB, L (idx 11) = LT, R (idx 12) = RT, Start (idx 4) = Start.
    require(def.pad[0][7].button == SDL_GAMEPAD_BUTTON_SOUTH, "Jump (C) must default to South");
    require(def.pad[0][6].button == SDL_GAMEPAD_BUTTON_WEST, "Attack (B) must default to West");
    require(def.pad[0][5].button == SDL_GAMEPAD_BUTTON_EAST, "Bird (A) must default to East");
    require(def.pad[0][8].button == SDL_GAMEPAD_BUTTON_NORTH, "X must default to North");
    require(def.pad[0][9].button == SDL_GAMEPAD_BUTTON_LEFT_SHOULDER, "Y must default to Left Shoulder");
    require(def.pad[0][10].button == SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER, "Z must default to Right Shoulder");
    require(def.pad[0][11].axis == SDL_GAMEPAD_AXIS_LEFT_TRIGGER, "L must default to Left Trigger");
    require(def.pad[0][12].axis == SDL_GAMEPAD_AXIS_RIGHT_TRIGGER, "R must default to Right Trigger");
    require(def.pad[0][4].button == SDL_GAMEPAD_BUTTON_START, "Start must default to Start");

    // P2 keyboard must remain fully bound so 2P bird mode & Secret Mode code stay enterable on keyboard.
    for (int a = 0; a < port::kBoundActionCount; a++) {
        require(def.key[1][a] != SDL_SCANCODE_UNKNOWN, "P2 keyboard action must be bound");
    }
}

void testVirtualJoystickHotplugAndRemap() {
    require(SDL_Init(SDL_INIT_GAMEPAD), std::string("SDL_Init(GAMEPAD) failed: ") + SDL_GetError());
    std::vector<SDL_JoystickID> attached;
    port::GamepadSlotManager mgr;

    const std::filesystem::path tmpIni = std::filesystem::temp_directory_path() / "astal-m7-input-test.ini";
    std::error_code ec;
    std::filesystem::remove(tmpIni, ec);
    {
        std::ofstream f(tmpIni);
        f << "[features]\npause_on_disconnect = 1\n";
    }

    auto attachPad = [&](const char *name) -> SDL_JoystickID {
        SDL_VirtualJoystickDesc desc{};
        SDL_INIT_INTERFACE(&desc);
        desc.type = SDL_JOYSTICK_TYPE_GAMEPAD;
        desc.naxes = 6;
        desc.nbuttons = 15;
        desc.button_mask = 0x7FFFu;
        desc.axis_mask = 0x3Fu;
        desc.name = name;
        const SDL_JoystickID jid = SDL_AttachVirtualJoystick(&desc);
        require(jid != 0, std::string("SDL_AttachVirtualJoystick failed: ") + SDL_GetError());
        attached.push_back(jid);
        return jid;
    };

    try {
        // 1. Add P1 (DualSense) and P2 (Xbox)
        const SDL_JoystickID p1Id = attachPad("DualSense Wireless Controller");
        const SDL_JoystickID p2Id = attachPad("Xbox Series X Controller");
        require(mgr.OnAdded(p1Id) == 0, "First pad must take slot 0");
        require(mgr.OnAdded(p2Id) == 1, "Second pad must take slot 1");
        require(mgr.OnAdded(p2Id) == -1, "Duplicate add must be ignored");
        require(mgr.slotTypes[0] == port::PadDeviceType::DualSense, "Slot 0 must detect DualSense");
        require(mgr.slotTypes[1] == port::PadDeviceType::Xbox, "Slot 1 must detect Xbox");

        // 2. Verify action-based default mapping on virtual P1 & isolation from P2
        port::Bindings b = port::LoadBindingsForDevice(tmpIni.string(), mgr.slotTypes[0], mgr.slotTypes[1]);
        SDL_Joystick *j1 = SDL_GetGamepadJoystick(mgr.slots[0]);
        require(j1 != nullptr, "P1 virtual joystick null");
        require(SDL_SetJoystickVirtualButton(j1, SDL_GAMEPAD_BUTTON_SOUTH, true), "Set virtual South");
        SDL_UpdateGamepads();
        require((readPadWithBindings(mgr.slots[0], b, 0) & kC) != 0, "South must press Saturn C (Jump)");
        require(readPadWithBindings(mgr.slots[1], b, 1) == 0, "P1 press must not leak to P2");
        require(SDL_SetJoystickVirtualButton(j1, SDL_GAMEPAD_BUTTON_SOUTH, false), "Release virtual South");

        // Verify left stick 8-way gate through virtual joystick axis
        require(SDL_SetJoystickVirtualAxis(j1, SDL_GAMEPAD_AXIS_LEFTX, 24000), "Set virtual LX");
        require(SDL_SetJoystickVirtualAxis(j1, SDL_GAMEPAD_AXIS_LEFTY, -24000), "Set virtual LY");
        SDL_UpdateGamepads();
        require(readPadWithBindings(mgr.slots[0], b, 0) == (kRight | kUp), "Virtual stick NE must set Right+Up");
        require(SDL_SetJoystickVirtualAxis(j1, SDL_GAMEPAD_AXIS_LEFTX, 0), "Reset LX");
        require(SDL_SetJoystickVirtualAxis(j1, SDL_GAMEPAD_AXIS_LEFTY, 0), "Reset LY");
        SDL_UpdateGamepads();

        // 3. Live remap P1 Jump (C, action 7) on DualSense to North (Triangle) and save per device type
        b.pad[0][7] = {SDL_GAMEPAD_BUTTON_NORTH, -1};
        require(port::SaveBindingsForDevice(tmpIni.string(), b, port::PadDeviceType::DualSense, port::PadDeviceType::Xbox),
                "SaveBindingsForDevice (DualSense) failed");

        // Reload and verify remapped button works on virtual DualSense
        const port::Bindings reloadedDs5 =
            port::LoadBindingsForDevice(tmpIni.string(), port::PadDeviceType::DualSense, port::PadDeviceType::Xbox);
        require(reloadedDs5.pad[0][7].button == SDL_GAMEPAD_BUTTON_NORTH, "Reloaded DualSense Jump must be North");
        require(SDL_SetJoystickVirtualButton(j1, SDL_GAMEPAD_BUTTON_NORTH, true), "Press remapped North");
        SDL_UpdateGamepads();
        require((readPadWithBindings(mgr.slots[0], reloadedDs5, 0) & kC) != 0, "Remapped North must trigger Saturn C");
        require(SDL_SetJoystickVirtualButton(j1, SDL_GAMEPAD_BUTTON_NORTH, false), "Release remapped North");
        SDL_UpdateGamepads();

        // 4. Remove P1 -> returns slot 0 (pause-on-disconnect signal) while P2 stays in slot 1
        require(mgr.OnRemoved(p1Id) == 0, "Removing P1 must report slot 0");
        SDL_DetachVirtualJoystick(p1Id);
        attached.erase(std::remove(attached.begin(), attached.end(), p1Id), attached.end());
        require(mgr.slots[0] == nullptr && mgr.slotIds[1] == p2Id, "P2 must remain in slot 1 after P1 disconnect");

        // 5. Re-add a DualShock 4 into slot 0 -> keeps its own device profile separate from DualSense!
        const SDL_JoystickID ds4Id = attachPad("DualShock 4 Controller");
        require(mgr.OnAdded(ds4Id) == 0, "Re-added pad must refill lowest free slot 0");
        require(mgr.slotTypes[0] == port::PadDeviceType::DualShock4, "Slot 0 must detect DualShock 4");

        port::Bindings ds4Bindings =
            port::LoadBindingsForDevice(tmpIni.string(), port::PadDeviceType::DualShock4, port::PadDeviceType::Xbox);
        require(ds4Bindings.pad[0][7].button == SDL_GAMEPAD_BUTTON_SOUTH,
                "DS4 must keep default South Jump separate from DualSense remap");
        // Remap DS4 Jump to East (Circle) and save, then verify DualSense still retains North (Triangle)!
        ds4Bindings.pad[0][7] = {SDL_GAMEPAD_BUTTON_EAST, -1};
        require(port::SaveBindingsForDevice(tmpIni.string(), ds4Bindings, port::PadDeviceType::DualShock4,
                                            port::PadDeviceType::Xbox),
                "SaveBindingsForDevice (DS4) failed");

        const port::Bindings checkDs5 =
            port::LoadBindingsForDevice(tmpIni.string(), port::PadDeviceType::DualSense, port::PadDeviceType::Xbox);
        const port::Bindings checkDs4 =
            port::LoadBindingsForDevice(tmpIni.string(), port::PadDeviceType::DualShock4, port::PadDeviceType::Xbox);
        require(checkDs5.pad[0][7].button == SDL_GAMEPAD_BUTTON_NORTH, "DualSense profile must be preserved");
        require(checkDs4.pad[0][7].button == SDL_GAMEPAD_BUTTON_EAST, "DualShock 4 profile must be preserved");

        // Verify unrelated [features] section was preserved in settings.ini
        std::ifstream in(tmpIni);
        std::string content((std::istreambuf_iterator<char>(in)), {});
        require(content.find("pause_on_disconnect = 1") != std::string::npos,
                "SaveBindingsForDevice must preserve [features] section");
    } catch (...) {
        mgr.CloseAll();
        for (SDL_JoystickID id : attached) {
            SDL_DetachVirtualJoystick(id);
        }
        std::filesystem::remove(tmpIni, ec);
        SDL_Quit();
        throw;
    }

    mgr.CloseAll();
    for (SDL_JoystickID id : attached) {
        SDL_DetachVirtualJoystick(id);
    }
    std::filesystem::remove(tmpIni, ec);
    SDL_Quit();
}

} // namespace

int main() {
    try {
        testGlyphsAndDeviceDetection();
        testRadialDeadzoneAnd8WayGate();
        testDefaultBindingsAndP2Keyboard();
        testVirtualJoystickHotplugAndRemap();
        std::cout << "runtime_input: 4/4 tests passed (SDL3 virtual joystick add/remove/re-add/remap)\n";
        return 0;
    } catch (const std::exception &ex) {
        std::cerr << "runtime_input: FAIL: " << ex.what() << "\n";
        return 1;
    }
}
