// SPDX-License-Identifier: GPL-3.0-only
// Temporary developer Visual Test menu on Astal's Title Screen (mode 08).
// Set ASTAL_ENABLE_VISUAL_TEST to 0 (or remove visual_test.{h,cpp}) before release.
#pragma once

#define ASTAL_ENABLE_VISUAL_TEST 0

namespace satrecomp {
class Archive;
}

namespace astal {

void RegisterVisualTest();
void VisualTestOnFrame();
void VisualTestOnState(satrecomp::Archive &ar);

} // namespace astal
