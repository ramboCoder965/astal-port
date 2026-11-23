// SPDX-License-Identifier: GPL-3.0-only
// Synthetic unit tests for two-track SHA-256 disc verification (1S/2S/3S, .cue & .zip) and settings caching.
#include "disc_verify.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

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

void AppendLE16(std::vector<uint8_t> &buf, uint16_t v) {
    buf.push_back(static_cast<uint8_t>(v & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
}

void AppendLE32(std::vector<uint8_t> &buf, uint32_t v) {
    buf.push_back(static_cast<uint8_t>(v & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 16) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 24) & 0xFFu));
}

// Build a minimal valid ZIP archive using either Store (0) or raw Deflate (8).
void WriteTestZip(const std::filesystem::path &zipPath,
                  const std::vector<std::pair<std::string, std::string>> &files,
                  bool compress) {
    std::vector<uint8_t> out;
    struct Rec {
        std::string name;
        uint16_t method;
        uint32_t crc;
        uint32_t compSize;
        uint32_t uncompSize;
        uint32_t offset;
    };
    std::vector<Rec> recs;

    for (const auto &[name, content] : files) {
        Rec r{};
        r.name = name;
        r.uncompSize = static_cast<uint32_t>(content.size());
        r.crc = static_cast<uint32_t>(crc32(0, reinterpret_cast<const Bytef *>(content.data()), r.uncompSize));
        r.offset = static_cast<uint32_t>(out.size());
        std::vector<uint8_t> payload;
        if (compress) {
            r.method = 8;
            z_stream zs{};
            deflateInit2(&zs, Z_DEFAULT_COMPRESSION, Z_DEFLATED, -MAX_WBITS, 8, Z_DEFAULT_STRATEGY);
            payload.resize(deflateBound(&zs, r.uncompSize));
            zs.next_in = reinterpret_cast<Bytef *>(const_cast<char *>(content.data()));
            zs.avail_in = r.uncompSize;
            zs.next_out = payload.data();
            zs.avail_out = static_cast<uInt>(payload.size());
            deflate(&zs, Z_FINISH);
            payload.resize(zs.total_out);
            deflateEnd(&zs);
        } else {
            r.method = 0;
            payload.assign(content.begin(), content.end());
        }
        r.compSize = static_cast<uint32_t>(payload.size());

        AppendLE32(out, 0x04034b50u);
        AppendLE16(out, 20);
        AppendLE16(out, 0);
        AppendLE16(out, r.method);
        AppendLE16(out, 0);
        AppendLE16(out, 0);
        AppendLE32(out, r.crc);
        AppendLE32(out, r.compSize);
        AppendLE32(out, r.uncompSize);
        AppendLE16(out, static_cast<uint16_t>(name.size()));
        AppendLE16(out, 0);
        out.insert(out.end(), name.begin(), name.end());
        out.insert(out.end(), payload.begin(), payload.end());
        recs.push_back(std::move(r));
    }

    const uint32_t cdOffset = static_cast<uint32_t>(out.size());
    for (const auto &r : recs) {
        AppendLE32(out, 0x02014b50u);
        AppendLE16(out, 20);
        AppendLE16(out, 20);
        AppendLE16(out, 0);
        AppendLE16(out, r.method);
        AppendLE16(out, 0);
        AppendLE16(out, 0);
        AppendLE32(out, r.crc);
        AppendLE32(out, r.compSize);
        AppendLE32(out, r.uncompSize);
        AppendLE16(out, static_cast<uint16_t>(r.name.size()));
        AppendLE16(out, 0);
        AppendLE16(out, 0);
        AppendLE16(out, 0);
        AppendLE16(out, 0);
        AppendLE32(out, 0);
        AppendLE32(out, r.offset);
        out.insert(out.end(), r.name.begin(), r.name.end());
    }
    const uint32_t cdSize = static_cast<uint32_t>(out.size()) - cdOffset;

    AppendLE32(out, 0x06054b50u);
    AppendLE16(out, 0);
    AppendLE16(out, 0);
    AppendLE16(out, static_cast<uint16_t>(recs.size()));
    AppendLE16(out, static_cast<uint16_t>(recs.size()));
    AppendLE32(out, cdSize);
    AppendLE32(out, cdOffset);
    AppendLE16(out, 0);

    std::ofstream f(zipPath, std::ios::binary);
    f.write(reinterpret_cast<const char *>(out.data()), static_cast<std::streamsize>(out.size()));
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

    // 2. Synthetic 2-track CUE & ZIP verification across 1S, 2S, 3S + rejection + cache.
    const fs::path tmp = fs::temp_directory_path() / "astal-runtime-disc-test";
    std::error_code ec;
    fs::remove_all(tmp, ec);
    fs::create_directories(tmp, ec);

    const std::string t1Data(4096, 'D');
    const std::string t2Data1S(1024, '1');
    const std::string t2Data2S(1024, '2');
    const std::string t2Data3S(1024, '3');
    const std::string t2Unknown(1024, '?');
    const std::string t1Other(4096, 'X');

    const std::string hT1 = port::Sha256::HashBytes(reinterpret_cast<const uint8_t *>(t1Data.data()), t1Data.size());
    const std::string hT2_1S = port::Sha256::HashBytes(reinterpret_cast<const uint8_t *>(t2Data1S.data()), t2Data1S.size());
    const std::string hT2_2S = port::Sha256::HashBytes(reinterpret_cast<const uint8_t *>(t2Data2S.data()), t2Data2S.size());
    const std::string hT2_3S = port::Sha256::HashBytes(reinterpret_cast<const uint8_t *>(t2Data3S.data()), t2Data3S.size());

    const port::AstalPressingSpec specs[3] = {
        {"1S", hT1.c_str(), hT2_1S.c_str(), t1Data.size(), t2Data1S.size()},
        {"2S", hT1.c_str(), hT2_2S.c_str(), t1Data.size(), t2Data2S.size()},
        {"3S", hT1.c_str(), hT2_3S.c_str(), t1Data.size(), t2Data3S.size()},
    };

    // Valid 3S CUE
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

    const port::DiscVerifyResult ok3S = port::VerifyAstalDisc(cue3S.string(), specs, 3);
    Check(ok3S.ok && ok3S.pressing == "3S", "verify_valid_3s_cue");

    // Valid 1S CUE
    const fs::path cue1S = tmp / "Astal (USA) (1S).cue";
    WriteBytes(tmp / "Astal (USA) (1S) (Track 1).bin", t1Data);
    WriteBytes(tmp / "Astal (USA) (1S) (Track 2).bin", t2Data1S);
    WriteBytes(cue1S,
               "FILE \"Astal (USA) (1S) (Track 1).bin\" BINARY\n"
               "FILE \"Astal (USA) (1S) (Track 2).bin\" BINARY\n");
    const port::DiscVerifyResult ok1S = port::VerifyAstalDisc(cue1S.string(), specs, 3);
    Check(ok1S.ok && ok1S.pressing == "1S", "verify_valid_1s_cue");

    // Valid 2S Deflate ZIP: verify in-stream + extract via PrepareAstalDisc
    const fs::path zip2S = tmp / "Astal (USA) (2S).zip";
    WriteTestZip(zip2S, {
        {"Astal (USA) (2S).cue",
         "FILE \"Astal (USA) (2S) (Track 1).bin\" BINARY\n"
         "FILE \"Astal (USA) (2S) (Track 2).bin\" BINARY\n"},
        {"Astal (USA) (2S) (Track 1).bin", t1Data},
        {"Astal (USA) (2S) (Track 2).bin", t2Data2S},
    }, true);
    const port::DiscVerifyResult ok2SZip = port::VerifyAstalDisc(zip2S.string(), specs, 3);
    Check(ok2SZip.ok && ok2SZip.pressing == "2S", "verify_valid_2s_deflate_zip");

    const port::DiscVerifyResult prep2S = port::PrepareAstalDisc(zip2S.string(), tmp / "extracted", specs, 3);
    Check(prep2S.ok && prep2S.pressing == "2S" && fs::is_regular_file(prep2S.resolvedCuePath),
          "prepare_extracts_and_verifies_2s_zip");

    // Unknown Track 2 rejected
    const fs::path cueBadT2 = tmp / "Astal (USA) (BadT2).cue";
    WriteBytes(tmp / "BadT2_1.bin", t1Data);
    WriteBytes(tmp / "BadT2_2.bin", t2Unknown);
    WriteBytes(cueBadT2, "FILE \"BadT2_1.bin\" BINARY\nFILE \"BadT2_2.bin\" BINARY\n");
    const port::DiscVerifyResult badT2 = port::VerifyAstalDisc(cueBadT2.string(), specs, 3);
    Check(!badT2.ok && badT2.reason.find("Track 2") != std::string::npos,
          "reject_unknown_track2");

    // Wrong Track 1 rejected
    const fs::path cueWrong = tmp / "Other.cue";
    WriteBytes(tmp / "Other (Track 1).bin", t1Other);
    WriteBytes(tmp / "Other (Track 2).bin", t2Data3S);
    WriteBytes(cueWrong,
               "FILE \"Other (Track 1).bin\" BINARY\n"
               "FILE \"Other (Track 2).bin\" BINARY\n");
    const port::DiscVerifyResult badT1 = port::VerifyAstalDisc(cueWrong.string(), specs, 3);
    Check(!badT1.ok && badT1.reason.find("Track 1") != std::string::npos,
          "reject_wrong_track1");

    // Unsupported extension (.iso)
    const fs::path isoPath = tmp / "astal.iso";
    WriteBytes(isoPath, t1Data);
    const port::DiscVerifyResult badExt = port::VerifyAstalDisc(isoPath.string(), specs, 3);
    Check(!badExt.ok && badExt.reason.find(".cue") != std::string::npos,
          "reject_unsupported_extension");

    // Settings.ini cache save, hit, and invalidation on file change (using 1S)
    const fs::path settingsPath = tmp / "settings.ini";
    port::SaveVerifiedDiscToSettings(settingsPath.string(), cue1S.string(), ok1S);
    Check(port::IsDiscCacheValid(settingsPath.string(), cue1S.string()),
          "settings_cache_hit_1s");
    Check(!port::IsDiscCacheValid(settingsPath.string(), cue3S.string()),
          "settings_cache_miss_other_path");
    WriteBytes(tmp / "Astal (USA) (1S) (Track 2).bin", t2Data1S + "!");
    Check(!port::IsDiscCacheValid(settingsPath.string(), cue1S.string()),
          "settings_cache_invalidated_on_size_change");

    fs::remove_all(tmp, ec);
    return g_failed == 0 ? 0 : 1;
}
