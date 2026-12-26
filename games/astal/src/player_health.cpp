// SPDX-License-Identifier: GPL-3.0-only
#include "player_health.h"

#include "addresses.h"
#include "game.h"
#include "lift.h"
#include "state.h"

#include <cstdint>
#include <iterator>

namespace astal {

namespace {

constexpr uint8_t kUsaHealth = 3, kJapaneseHealth = 5;

// A hit taken that easy mode has not counted yet: the next one does
bool g_astalHalfHit = false, g_birdHalfHit = false;
// A life has been lost, or no game is under way: the next time the game sets both to 3, a life starts. (Not any 3 and 3:
// the game also shares what health there is between the two.)
bool g_lifeOver = true;
uint8_t g_lastLives = 0;

// A place in a stage's code that takes a point of health off
struct HitSite {
    uint32_t returns; // where the hurt sound, played right before or after that, comes back to
    uint32_t start;   // the code there, to know it by
    uint32_t size;
    uint64_t hash;
    uint32_t healthByte;
};

// The pick-up routines keep the most health there can be in r10
bool Heal(satrecomp::Guest &guest) {
    if (satrecomp::FeatureOn("jp_difficulty")) {
        guest.R(10) = kJapaneseHealth;
    }
    return false;
}
#include "player_health_sites.inc"

// The sound of a hit. The free half of a pair of hits is given back here, one or two instructions from where the point
// is taken off (after it for some, before it for others): the game looks for a death only later.
bool HurtSound(satrecomp::Guest &guest) {
    const uint32_t returns = guest.PR();
    for (const HitSite &site : kHitSites) {
        if (site.returns != returns) {
            continue;
        }
        uint8_t code[32];
        for (uint32_t i = 0; i < site.size; i++) {
            code[i] = guest.Read8(site.start + i);
        }
        if (satrecomp::LiftHash(code, site.size) != site.hash) {
            continue; // (another stage's)
        }
        bool &half = site.healthByte == kBirdHpByte ? g_birdHalfHit : g_astalHalfHit;
        half = satrecomp::FeatureOn("easy_mode") && !half;
        if (half) {
            guest.Write8(site.healthByte, static_cast<uint8_t>(guest.Read8(site.healthByte) + 1));
        }
        break;
    }
    return false;
}

constexpr satrecomp::Lift kHurtSoundLift[] = {
    {"PlayerHurtSound", kPlayHurtSound, 28, 0xaf816c60adf62eaaull, HurtSound},
};

} // namespace

void RegisterPlayerHealth() {
    satrecomp::Game &game = satrecomp::TheGame();
    game.features.push_back({
        "easy_mode",
        "Difficulty",
        "Easy mode",
        "Astal and the bird take twice as many hits: two hits cost what one does in the original. Falls and other instant "
        "losses are as they were.",
        0,
    });
    game.features.push_back({
        "jp_difficulty",
        "Difficulty",
        "Japanese difficulty",
        "The Japanese release's gentler balance: 5 points of health and unlimited continues, where the USA release has 3 "
        "points and 1 continue.",
        0,
    });
    satrecomp::RegisterLifts(kHealLifts, std::size(kHealLifts));
    satrecomp::RegisterLifts(kHurtSoundLift, std::size(kHurtSoundLift));
}

void PlayerHealthOnState(satrecomp::Archive &ar) {
    ar.Pod(g_astalHalfHit);
    ar.Pod(g_birdHalfHit);
    ar.Pod(g_lifeOver);
    ar.Pod(g_lastLives);
}

void PlayerHealthOnFrame() {
    uint8_t *astal = satrecomp::Ram(kAstalHpByte), *bird = satrecomp::Ram(kBirdHpByte);
    const uint8_t *lives = satrecomp::Ram(kLivesByte);
    if (!astal || !bird || !lives) {
        return;
    }
    const uint16_t mode = satrecomp::Ram16(kModeWord);
    const bool playing = mode == 5 || mode == 6;
    g_lifeOver = g_lifeOver || mode == 8 || *astal == 0 || *lives < g_lastLives;
    g_lastLives = *lives;
    if (playing && g_lifeOver && *astal == kUsaHealth && *bird == kUsaHealth) {
        g_lifeOver = false;
        g_astalHalfHit = g_birdHalfHit = false;
        if (satrecomp::FeatureOn("jp_difficulty")) {
            *astal = *bird = kJapaneseHealth;
        }
    }
    if (playing && satrecomp::FeatureOn("jp_difficulty")) {
        satrecomp::SetRam32(kContinuesUsedLong, 0);
    }
}

} // namespace astal
