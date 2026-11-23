// SPDX-License-Identifier: GPL-3.0-only
// Synthetic unit tests for Milestone 8 two-track SHA-256 disc verification & settings caching.
#include "disc_verify.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>

namespace {

int g_failed = 0;

void Check(bool cond, const char *name) {
    if (!cond) {
        std::fprintf(stderr, "FAIL: %s\n", name);
        g_failed++;
    } else {
        std::fprintf(stdout, "PASS: %s\n", name);
    }
}

void WriteBytes(const std::filesystem::path &path, const std::string &data) {
    std::ofstream out(path, std::ios::binary);
    out.write(data.data(), static_cast<std::streamsize>(data.size()));
}

} // namespace

int main() {
    namespace fs = std::filesystem;

    // 1. NIST FIPS 180-4 SHA-256 test vectors.
    {
        const std::string empty = port::Sha256::HashBytes(nullptr, 0);
        Check(empty == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
              "sha256_empty_vector");
        const char *abc = "abc";
        const std::string abcHash = port::Sha256::HashBytes(reinterpret_cast<const uint8_t *>(abc), 3);
        Check(abcHash == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
              "sha256_abc_vector");
        const std::string longMsg(1000, 'a');
        const std::string longHash = port::Sha256::HashBytes(
            reinterpret_cast<const uint8_t *>(longMsg.data()), longMsg.size());
        Check(longHash == "41edece42d63e8d9bf515a9ba6932e1c20cbc9f5a5d134645adb5db1b9737ea3",
              "sha256_1000a_vector");
    }

    // 2. Synthetic 2-track CUE verification: valid 3S, 1S/2S Track 2 mismatch, wrong Track 1, non-cue, cache.
    const fs::path tmp = fs::temp_directory_path() / "astal-runtime-disc-test";
    std::error_code ec;
    fs::remove_all(tmp, ec);
    fs::create_directories(tmp, ec);

    const std::string t1Data(4096, 'D');
    const std::string t2Data3S(1024, '3');
    const std::string t2Data1S(1024, '1');
    const std::string t1Other(4096, 'X');
    const std::string expectedT1 = port::Sha256::HashBytes(
        reinterpret_cast<const uint8_t *>(t1Data.data()), t1Data.size());
    const std::string expectedT2 = port::Sha256::HashBytes(
        reinterpret_cast<const uint8_t *>(t2Data3S.data()), t2Data3S.size());

    // Valid 3S layout
    const fs::path cue3S = tmp / "Astal (USA) (3S).cue";
    WriteBytes(tmp / "Astal (USA) (3S) (Track 1).bin", t1Data);
    WriteBytes(tmp / "Astal (USA) (3S) (Track 2).bin", t2Data3S);
    WriteBytes(cue3S,
               "FILE \"Astal (USA) (3S) (Track 1).bin\" BINARY\n"
               "  TRACK 01 MODE1/2352\n"
               "    INDEX 01 00:00:00\n"
               "FILE \"Astal (USA) (3S) (Track 2).bin\" BINARY\n"
               "  TRACK 02 AUDIO\n"
               "    INDEX 00 00:00:00\n"
               "    INDEX 01 00:01:74\n");

    const port::DiscVerifyResult okRes = port::VerifyAstal3SDisc(
        cue3S.string(), expectedT1, expectedT2, t1Data.size(), t2Data3S.size());
    Check(okRes.ok && okRes.track1Sha256 == expectedT1 && okRes.track2Sha256 == expectedT2,
          "verify_valid_3s_cue");

    // 1S/2S simulation: Track 1 identical, Track 2 different
    const fs::path cue1S = tmp / "Astal (USA) (1S).cue";
    WriteBytes(tmp / "Astal (USA) (1S) (Track 1).bin", t1Data);
    WriteBytes(tmp / "Astal (USA) (1S) (Track 2).bin", t2Data1S);
    WriteBytes(cue1S,
               "FILE \"Astal (USA) (1S) (Track 1).bin\" BINARY\n"
               "FILE \"Astal (USA) (1S) (Track 2).bin\" BINARY\n");
    const port::DiscVerifyResult badT2 = port::VerifyAstal3SDisc(
        cue1S.string(), expectedT1, expectedT2, t1Data.size(), t2Data3S.size());
    Check(!badT2.ok && badT2.reason.find("Track 2") != std::string::npos &&
              badT2.reason.find("1S or 2S") != std::string::npos,
          "reject_1s_2s_track2_mismatch");

    // Wrong game simulation: Track 1 different
    const fs::path cueWrong = tmp / "Other.cue";
    WriteBytes(tmp / "Other (Track 1).bin", t1Other);
    WriteBytes(tmp / "Other (Track 2).bin", t2Data3S);
    WriteBytes(cueWrong,
               "FILE \"Other (Track 1).bin\" BINARY\n"
               "FILE \"Other (Track 2).bin\" BINARY\n");
    const port::DiscVerifyResult badT1 = port::VerifyAstal3SDisc(
        cueWrong.string(), expectedT1, expectedT2, t1Data.size(), t2Data3S.size());
    Check(!badT1.ok && badT1.reason.find("Track 1") != std::string::npos,
          "reject_wrong_track1");

    // Unsupported extension (.iso)
    const fs::path isoPath = tmp / "astal.iso";
    WriteBytes(isoPath, t1Data);
    const port::DiscVerifyResult badExt = port::VerifyAstal3SDisc(
        isoPath.string(), expectedT1, expectedT2, t1Data.size(), t2Data3S.size());
    Check(!badExt.ok && badExt.reason.find(".cue") != std::string::npos,
          "reject_non_cue_extension");

    // Settings.ini cache save, hit, and invalidation on file change
    const fs::path settingsPath = tmp / "settings.ini";
    port::SaveVerifiedDiscToSettings(settingsPath.string(), cue3S.string(), okRes);
    Check(port::IsDiscCacheValid(settingsPath.string(), cue3S.string()),
          "settings_cache_hit");
    Check(!port::IsDiscCacheValid(settingsPath.string(), cue1S.string()),
          "settings_cache_miss_other_path");
    WriteBytes(tmp / "Astal (USA) (3S) (Track 2).bin", t2Data3S + "!");
    Check(!port::IsDiscCacheValid(settingsPath.string(), cue3S.string()),
          "settings_cache_invalidated_on_size_change");

    fs::remove_all(tmp, ec);
    return g_failed == 0 ? 0 : 1;
}
