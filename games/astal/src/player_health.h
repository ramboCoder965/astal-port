// SPDX-License-Identifier: GPL-3.0-only
// Easy mode (every second hit counts) and the Japanese release's five points of health. Both default to off.
#pragma once

namespace satrecomp {
class Archive;
}

namespace astal {

void RegisterPlayerHealth();
void PlayerHealthOnFrame();
void PlayerHealthOnState(satrecomp::Archive &ar);

} // namespace astal
