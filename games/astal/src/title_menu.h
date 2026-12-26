// SPDX-License-Identifier: GPL-3.0-only
// The title menu's additions (Continue, Level Select, Quit) and the levels the player has reached. Only where the
// program around the game offers them (satrecomp::TheHost().menus): never in headless runs.
#pragma once

namespace satrecomp {
class Archive;
}

namespace astal {

void RegisterTitleMenu();
void TitleMenuOnFrame();
void TitleMenuOnState(satrecomp::Archive &ar);

} // namespace astal
