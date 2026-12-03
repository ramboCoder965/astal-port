// SPDX-License-Identifier: GPL-3.0-only
// Synthetic VDP1/VDP2 video unit tests (Software vs GPU). No disc, BIOS, game bytes, or audio device.
#include "../third_party/eval/satrecomp/port/frame_pacer.h"
#include "../third_party/eval/satrecomp/video/gpu.h"
#include "../third_party/eval/satrecomp/video/renderer.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>

namespace {

using satrecomp::video::Gpu;
using satrecomp::video::Memory;
using satrecomp::video::Renderer;

constexpr uint32_t kWidth = 320;
constexpr uint32_t kHeight = 224;

void require(bool cond, const char *msg) {
    if (!cond) {
        throw std::runtime_error(msg);
    }
}

void writeBe16(uint8_t *buf, uint32_t addr, uint16_t val) {
    buf[addr] = static_cast<uint8_t>(val >> 8);
    buf[addr + 1] = static_cast<uint8_t>(val & 0xFF);
}

struct Rgb {
    int r, g, b;
};

Rgb unpackPixel(uint32_t px) {
    return {static_cast<int>(px & 0xFFu), static_cast<int>((px >> 8) & 0xFFu), static_cast<int>((px >> 16) & 0xFFu)};
}

// Convert Saturn 15-bit BGR555 (5-bit per channel) to 8-bit using satrecomp's << 3 rule.
uint16_t bgr555(int r5, int g5, int b5, bool msb = false) {
    return static_cast<uint16_t>((msb ? 0x8000u : 0u) | ((b5 & 31) << 10) | ((g5 & 31) << 5) | (r5 & 31));
}

struct VideoFixture {
    std::vector<uint8_t> vram1 = std::vector<uint8_t>(0x80000, 0);
    std::vector<uint8_t> fb0 = std::vector<uint8_t>(0x40000, 0);
    std::vector<uint8_t> fb1 = std::vector<uint8_t>(0x40000, 0);
    std::vector<uint8_t> vram2 = std::vector<uint8_t>(0x80000, 0);
    std::vector<uint8_t> cram = std::vector<uint8_t>(0x1000, 0);
    Memory mem{};

    VideoFixture() {
        mem.vram1 = vram1.data();
        mem.fb[0] = fb0.data();
        mem.fb[1] = fb1.data();
        mem.vram2 = vram2.data();
        mem.cram = cram.data();
    }

    void clear() {
        std::fill(vram1.begin(), vram1.end(), 0);
        std::fill(fb0.begin(), fb0.end(), 0);
        std::fill(fb1.begin(), fb1.end(), 0);
        std::fill(vram2.begin(), vram2.end(), 0);
        std::fill(cram.begin(), cram.end(), 0);
    }

    void setCram(uint32_t index, uint16_t rgb555) {
        writeBe16(cram.data(), (index * 2u) & 0xFFEu, rgb555);
    }

    void writeVdp1Cmd(uint32_t index, const uint16_t words[16]) {
        const uint32_t base = index * 32u;
        for (uint32_t i = 0; i < 16; i++) {
            writeBe16(vram1.data(), base + i * 2u, words[i]);
        }
    }

    void writeEndCmd(uint32_t index) {
        const uint16_t end[16] = {0x8000};
        writeVdp1Cmd(index, end);
    }
};

struct DualRunner {
    SDL_GPUDevice *device = nullptr;
    bool gpuReady = false;

    explicit DualRunner(bool allowNoGpu) {
        if (!SDL_Init(SDL_INIT_VIDEO)) {
            if (allowNoGpu) {
                return;
            }
            throw std::runtime_error(std::string("SDL_Init(SDL_INIT_VIDEO) failed: ") + SDL_GetError());
        }
        device = satrecomp::video::CreateDevice(false);
        if (!device && !allowNoGpu) {
            throw std::runtime_error(std::string("satrecomp::video::CreateDevice failed: ") + SDL_GetError());
        }
        gpuReady = (device != nullptr);
    }

    ~DualRunner() {
        if (device) {
            SDL_DestroyGPUDevice(device);
        }
        SDL_Quit();
    }

    template <typename SetupFn, typename PostLineFn>
    void renderBoth(VideoFixture &fix, uint32_t cmdCount, SetupFn &&setup, PostLineFn &&postLine,
                    std::vector<uint32_t> &swOut, std::vector<uint32_t> &gpuOut) {
        // Software pass
        {
            std::fill(fix.fb0.begin(), fix.fb0.end(), 0);
            std::fill(fix.fb1.begin(), fix.fb1.end(), 0);
            Renderer r(fix.mem);
            r.Reset(true);
            r.SetMode(Renderer::Mode::Software, [&](uint32_t *px, uint32_t w, uint32_t h) {
                swOut.assign(px, px + static_cast<size_t>(w) * h);
            });
            r.WriteVdp1Reg(0x00, 0x0000); // TVMR
            r.WriteVdp1Reg(0x02, 0x0003); // FBCR: manual swap
            r.WriteVdp1Reg(0x04, 0x0000); // PTMR
            r.WriteVdp1Reg(0x06, 0x0000); // EWDR
            r.WriteVdp1Reg(0x08, 0x0000); // EWLR
            r.WriteVdp1Reg(0x0A, ((320u / 8u) << 9) | 224u); // EWRR
            setup(r);
            r.SetResolution(kWidth, kHeight, false);
            r.SetField(false);
            r.LatchDisplayMode();
            r.BeginFrame();
            r.EraseFramebuffer(0);
            if (cmdCount > 0) {
                r.BeginDrawing();
                for (uint32_t i = 0; i < cmdCount; i++) {
                    r.DrawCommand(i * 32u);
                }
                r.EndDrawing();
                r.SwapFramebuffer();
            } else {
                r.SwapFramebuffer();
            }
            for (uint32_t y = 0; y < kHeight; y++) {
                r.RenderLine(y);
            }
            postLine(r);
            r.EndFrame();
        }

        if (!gpuReady) {
            gpuOut = swOut;
            return;
        }

        // GPU pass
        {
            Gpu gpu;
            require(gpu.Init(device), "Gpu::Init failed");
            gpu.SetScale(1);
            gpu.SetOutputSize(kWidth, kHeight);

            Renderer r(fix.mem);
            r.Reset(true);
            r.SetMode(Renderer::Mode::Gpu, nullptr);
            r.SetGpuFrameCallback([&](const satrecomp::video::Frame &frame) {
                gpu.Draw(frame);
                require(gpu.Read(gpuOut), "Gpu::Read failed");
            });
            r.WriteVdp1Reg(0x00, 0x0000);
            r.WriteVdp1Reg(0x02, 0x0003);
            r.WriteVdp1Reg(0x04, 0x0000);
            r.WriteVdp1Reg(0x06, 0x0000);
            r.WriteVdp1Reg(0x08, 0x0000);
            r.WriteVdp1Reg(0x0A, ((320u / 8u) << 9) | 224u);
            setup(r);
            r.SetResolution(kWidth, kHeight, false);
            r.SetField(false);
            r.LatchDisplayMode();
            r.BeginFrame();
            r.EraseFramebuffer(0);
            if (cmdCount > 0) {
                r.BeginDrawing();
                for (uint32_t i = 0; i < cmdCount; i++) {
                    r.DrawCommand(i * 32u);
                }
                r.EndDrawing();
                r.SwapFramebuffer();
            } else {
                r.SwapFramebuffer();
            }
            for (uint32_t y = 0; y < kHeight; y++) {
                r.RenderLine(y);
            }
            postLine(r);
            r.EndFrame();
            gpu.Shutdown();
        }
    }

    template <typename SetupFn>
    void renderBoth(VideoFixture &fix, uint32_t cmdCount, SetupFn &&setup,
                    std::vector<uint32_t> &swOut, std::vector<uint32_t> &gpuOut) {
        renderBoth(fix, cmdCount, setup, [](Renderer &) {}, swOut, gpuOut);
    }
};

void checkMaxDelta(const std::vector<uint32_t> &a, const std::vector<uint32_t> &b, int limit, const char *ctx) {
    require(a.size() == kWidth * kHeight && b.size() == kWidth * kHeight, "Unexpected framebuffer dimensions");
    int worst = 0;
    for (size_t i = 0; i < a.size(); i++) {
        const Rgb pa = unpackPixel(a[i]);
        const Rgb pb = unpackPixel(b[i]);
        worst = std::max({worst, std::abs(pa.r - pb.r), std::abs(pa.g - pb.g), std::abs(pa.b - pb.b)});
    }
    if (worst > limit) {
        std::cerr << ctx << ": max channel delta " << worst << " exceeded limit " << limit << "\n";
        throw std::runtime_error(ctx);
    }
}

void setupNbg0Bitmap(Renderer &r, uint16_t ramctl, uint16_t ccctl) {
    r.WriteVdp2Reg(0x00, 0x8000); // TVMD: DISP=1, 320x224 normal
    r.WriteVdp2Reg(0x0E, ramctl); // RAMCTL
    r.WriteVdp2Reg(0x10, 0x4444); // CYCA0L: NBG0 character/bitmap
    r.WriteVdp2Reg(0x12, 0x4444); // CYCA0U
    r.WriteVdp2Reg(0x20, 0x0001); // BGON: NBG0 on
    r.WriteVdp2Reg(0x28, 0x0012); // CHCTLA: NBG0 bitmap 256-col 512x256
    r.WriteVdp2Reg(0x3C, 0x0000); // MPOFN: NBG0 bitmap at 0x00000
    r.WriteVdp2Reg(0x78, 0x0001); // ZMXIN0: 1.0x horizontal zoom
    r.WriteVdp2Reg(0x7C, 0x0001); // ZMYIN0: 1.0x vertical zoom
    r.WriteVdp2Reg(0xEC, ccctl);  // CCCTL
    r.WriteVdp2Reg(0xF8, 0x0004); // PRINA: NBG0 pri 4
}

// 1. VDP2 Gradation (BOKEN/BOKN) + CRMD==0 hardware gate (R31 accuracy)
void testGradationAndCrmdGate(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(31, 0, 0)); // red (248, 0, 0)
    fix.setCram(2, bgr555(0, 0, 31)); // blue (0, 0, 248)
    for (uint32_t y = 0; y < kHeight; y++) {
        for (uint32_t x = 0; x < 512; x++) {
            fix.vram2[y * 512u + x] = (x < 100) ? 1u : 2u;
        }
    }

    // 1a: CRMD=0, BOKEN=1, BOKN=2 (NBG0) -> gradation MUST blur at x=100,101
    std::vector<uint32_t> swOn, gpuOn;
    runner.renderBoth(
        fix, 0,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x0000, 0xA000); // CRMD=0, BOKEN=1, BOKN=2 (NBG0)
        },
        swOn, gpuOn);
    checkMaxDelta(swOn, gpuOn, 1, "Gradation CRMD=0 SW vs GPU");
    // At x=100: (2*blue + red + red)/4 = (124, 0, 124)
    const Rgb px100 = unpackPixel(swOn[10u * kWidth + 100u]);
    const Rgb px101 = unpackPixel(swOn[10u * kWidth + 101u]);
    require(std::abs(px100.r - 124) <= 1 && std::abs(px100.b - 124) <= 1, "Gradation x=100 did not blend 50/50");
    require(std::abs(px101.r - 62) <= 1 && std::abs(px101.b - 186) <= 1, "Gradation x=101 did not blend 25/75");

    // 1b: CRMD=1 (like R31.BIN RAMCTL=0x130E), BOKEN=1 -> hardware disables gradation!
    std::vector<uint32_t> swCrmd1, gpuCrmd1;
    runner.renderBoth(
        fix, 0,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x1000, 0xA000); // CRMD=1, BOKEN=1, BOKN=2
        },
        swCrmd1, gpuCrmd1);
    checkMaxDelta(swCrmd1, gpuCrmd1, 0, "Gradation CRMD=1 SW vs GPU");
    const Rgb raw100 = unpackPixel(swCrmd1[10u * kWidth + 100u]);
    require(raw100.r == 0 && raw100.b == 248, "CRMD=1 erroneously applied gradation blur");
}

// 2. VDP1 13-bit signed edge-delta wrapping (R64 cmd 00100 regression guard)
void testVdp1EdgeWrap(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(0, 31, 0)); // green
    fix.setCram(2, bgr555(0, 0, 31)); // blue
    // Put solid 8x8 pattern at VRAM1 0x10000 (idx 1) and 0x10100 (idx 2)
    std::fill(fix.vram1.begin() + 0x10000, fix.vram1.begin() + 0x10020, 0x11u);
    std::fill(fix.vram1.begin() + 0x10100, fix.vram1.begin() + 0x10120, 0x22u);

    // cmd 0: system clip 319,223
    const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
    // cmd 1: wrapped scaled sprite (dy = 1724 - (-2814) = 4538 -> sign_extend<13> = -3654 -> offscreen)
    const uint16_t wrapped[16] = {
        0x0001, 0, 0x0080, 0x0000, 0x10100 / 8, (1u << 8) | 8u,
        static_cast<uint16_t>(static_cast<int16_t>(-1668) & 0x1FFF),
        static_cast<uint16_t>(static_cast<int16_t>(-2814) & 0x1FFF),
        0, 0, 2869, 1724,
    };
    // cmd 2: normal 8x8 sprite at (20, 20)
    const uint16_t control[16] = {0x0000, 0, 0x0080, 0x0000, 0x10000 / 8, (1u << 8) | 8u, 20, 20};
    fix.writeVdp1Cmd(0, sysClip);
    fix.writeVdp1Cmd(1, wrapped);
    fix.writeVdp1Cmd(2, control);
    fix.writeEndCmd(3);

    std::vector<uint32_t> swOut, gpuOut;
    runner.renderBoth(
        fix, 3,
        [](Renderer &r) {
            r.WriteVdp2Reg(0x00, 0x8000);
            r.WriteVdp2Reg(0x0E, 0x0000);
            r.WriteVdp2Reg(0xF0, 0x0505); // PRISA: sprite pri 5
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "VDP1 13-bit edge wrap SW vs GPU");
    const Rgb bg = unpackPixel(gpuOut[10u * kWidth + 10u]);
    const Rgb fg = unpackPixel(gpuOut[22u * kWidth + 22u]);
    require(bg.r == 0 && bg.g == 0 && bg.b == 0, "Wrapped VDP1 sprite leaked pixels on screen");
    require(fg.g == 248 && fg.b == 0, "Control VDP1 sprite missing");
}

// 3. GPU BG sprite-window cutout (R64 sprite window guard)
void testBgSpriteWindow(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(31, 0, 0)); // NBG0 red
    fix.setCram(2, bgr555(0, 31, 0)); // sprite green
    for (uint32_t y = 0; y < kHeight; y++) {
        std::fill_n(&fix.vram2[y * 512u], 320, 1u);
    }
    // Sprite texture at 0x10000: 16x16 palette idx 2
    std::fill(fix.vram1.begin() + 0x10000, fix.vram1.begin() + 0x10080, 0x22u);

    const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
    // Type 2 sprite format: bit 15 is shadow/window bit! CMDCOLR = 0x8000 sets MSB=1 on sprite pixels.
    const uint16_t winSprite[16] = {0x0000, 0, 0x0080, 0x8000, 0x10000 / 8, (2u << 8) | 16u, 40, 40};
    fix.writeVdp1Cmd(0, sysClip);
    fix.writeVdp1Cmd(1, winSprite);
    fix.writeEndCmd(2);

    // WCTLA=0x0020 enables sprite window (bit 5) for NBG0 (inverted=false -> cut where shadowBit==1).
    // SPCTL=0x0012 (type 2, useSpriteWindow=1); WCTLC=0x2000 (spriteWindowEnabled=1).
    std::vector<uint32_t> swOut, gpuOut;
    runner.renderBoth(
        fix, 2,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x0000, 0x0000);
            r.WriteVdp2Reg(0xD0, 0x0020); // WCTLA: NBG0 sprite window enabled
            r.WriteVdp2Reg(0xD4, 0x2000); // WCTLC: sprite window enable
            r.WriteVdp2Reg(0xE0, 0x0012); // SPCTL: type 2, useSpriteWindow=1
            r.WriteVdp2Reg(0xF0, 0x0101); // sprite pri 1 (below NBG0 pri 4)
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "BG sprite-window cutout SW vs GPU");
    const Rgb inside = unpackPixel(gpuOut[45u * kWidth + 45u]);
    const Rgb outside = unpackPixel(gpuOut[10u * kWidth + 10u]);
    // Inside sprite window: NBG0 (248,0,0) is cut out, revealing back screen (vram2[0..1]=0x0101 -> (8,64,0)).
    require(inside.r == 8 && inside.g == 64 && inside.b == 0, "NBG0 was not cut out inside sprite window");
    require(outside.r == 248 && outside.g == 0, "NBG0 was erroneously cut out outside sprite window");
}

// 4. VDP2 SFCCMD (CRAM bit 15) + post-CC colour offset (R12/R22 accuracy)
void testSpecialCcAndPostCcOffset(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(0, 0, 20, false)); // NBG0 entry 1: MSB=0 (no CC)
    fix.setCram(2, bgr555(0, 0, 20, true));  // NBG0 entry 2: MSB=1 (CC enabled)
    fix.setCram(3, bgr555(20, 0, 0, false)); // NBG1 entry 3: red backdrop
    for (uint32_t y = 0; y < kHeight; y++) {
        for (uint32_t x = 0; x < 320; x++) {
            fix.vram2[y * 512u + x] = (x < 160) ? 1u : 2u;
            fix.vram2[0x40000u + y * 512u + x] = 3u;
        }
    }

    std::vector<uint32_t> swOut, gpuOut;
    runner.renderBoth(
        fix, 0,
        [](Renderer &r) {
            r.WriteVdp2Reg(0x00, 0x8000);
            r.WriteVdp2Reg(0x0E, 0x0000);
            r.WriteVdp2Reg(0x10, 0x4444); // CYCA0L: NBG0
            r.WriteVdp2Reg(0x12, 0x4444);
            r.WriteVdp2Reg(0x18, 0x5555); // CYCB0L: NBG1
            r.WriteVdp2Reg(0x1A, 0x5555);
            r.WriteVdp2Reg(0x20, 0x0003); // BGON: NBG0 + NBG1
            r.WriteVdp2Reg(0x28, 0x1212); // CHCTLA: NBG0 & NBG1 256-col bitmaps
            r.WriteVdp2Reg(0x3C, 0x0020); // MPOFN: NBG0=0x00000, NBG1=0x40000
            r.WriteVdp2Reg(0x78, 0x0001); // ZMXIN0: 1.0x
            r.WriteVdp2Reg(0x7C, 0x0001); // ZMYIN0: 1.0x
            r.WriteVdp2Reg(0x88, 0x0001); // ZMXIN1: 1.0x
            r.WriteVdp2Reg(0x8C, 0x0001); // ZMYIN1: 1.0x
            r.WriteVdp2Reg(0xEC, 0x0001); // CCCTL: NBG0 CC on
            r.WriteVdp2Reg(0xEE, 0x0003); // SFCCMD: N0CCMD=3 (CRAM bit 15)
            r.WriteVdp2Reg(0xF8, 0x0204); // PRINA: NBG0=4, NBG1=2
            r.WriteVdp2Reg(0x108, 0x000F); // CCRNA: NBG0 ratio = 15 -> 16:16 (50%, VDP2 31-r : 1+r)
            r.WriteVdp2Reg(0x110, 0x0001); // CLOFEN: NBG0 color offset A
            r.WriteVdp2Reg(0x114, 15);     // COAR: +15 red (post-CC)
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "SFCCMD + post-CC offset SW vs GPU");
    const Rgb noCc = unpackPixel(gpuOut[10u * kWidth + 50u]);
    const Rgb withCc = unpackPixel(gpuOut[10u * kWidth + 200u]);
    // Entry 1 (no CC): blue=(0,0,160) + offset(+15,0,0) -> (15, 0, 160)
    require(noCc.r == 15 && noCc.b == 160, "SFCCMD MSB=0 pixel blended unexpectedly");
    // Entry 2 (CC 16:16 with red(160,0,0)): (80,0,80) + offset(+15,0,0) -> (95, 0, 80)
    require(withCc.r == 95 && withCc.b == 80, "SFCCMD MSB=1 or post-CC offset mismatch");

    // Verify hardware ratio=0 (31:1 blend, used by APT.BIN opening artwork) against black backdrop
    runner.renderBoth(
        fix, 0,
        [](Renderer &r) {
            r.WriteVdp2Reg(0x00, 0x8000);
            r.WriteVdp2Reg(0x0E, 0x0000);
            r.WriteVdp2Reg(0x10, 0x4444);
            r.WriteVdp2Reg(0x12, 0x4444);
            r.WriteVdp2Reg(0x20, 0x0001);  // BGON: NBG0 only (second = black back screen)
            r.WriteVdp2Reg(0x28, 0x0012);  // CHCTLA: NBG0 256-col bitmap
            r.WriteVdp2Reg(0x78, 0x0001);
            r.WriteVdp2Reg(0x7C, 0x0001);
            r.WriteVdp2Reg(0xEC, 0x0001);  // CCCTL: NBG0 CC on
            r.WriteVdp2Reg(0xEE, 0x0003);  // SFCCMD: N0CCMD=3
            r.WriteVdp2Reg(0xF8, 0x0004);
            r.WriteVdp2Reg(0x108, 0x0000); // CCRNA: ratio=0 -> 31:1
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "VDP2 ratio=0 (31:1) SW vs GPU");
    const Rgb ratio0Cc = unpackPixel(gpuOut[10u * kWidth + 200u]);
    require(ratio0Cc.b == ((160 * 31) >> 5), "VDP2 ratio=0 did not apply 31:1 hardware weight (expected 155)");
}

// 5. VDP2 active-display register latching (VBLANK COAR write must not bleed into GPU frame)
void testActiveDisplayRegLatch(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(10, 10, 10));
    for (uint32_t y = 0; y < kHeight; y++) {
        for (uint32_t x = 0; x < 320; x++) {
            fix.vram2[y * 512u + x] = 1u;
        }
    }

    std::vector<uint32_t> swOut, gpuOut;
    runner.renderBoth(
        fix, 0,
        [](Renderer &r) {
            r.WriteVdp2Reg(0x00, 0x8000);
            r.WriteVdp2Reg(0x0E, 0x0000);
            r.WriteVdp2Reg(0x10, 0x4444);
            r.WriteVdp2Reg(0x12, 0x4444);
            r.WriteVdp2Reg(0x20, 0x0001); // NBG0
            r.WriteVdp2Reg(0x28, 0x0012); // NBG0 256-col bitmap
            r.WriteVdp2Reg(0x78, 0x0001);
            r.WriteVdp2Reg(0x7C, 0x0001);
            r.WriteVdp2Reg(0xF8, 0x0004);
            r.WriteVdp2Reg(0x110, 0x0001); // CLOFEN: NBG0
            r.WriteVdp2Reg(0x114, 16);     // COAR: +16 during active display
        },
        [](Renderer &r) {
            // Simulate VBLANK-in fade update after line 223 before EndFrame()
            r.WriteVdp2Reg(0x114, 48);
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "VBLANK COAR write bled into GPU frame");
    const Rgb px = unpackPixel(gpuOut[10u * kWidth + 10u]);
    require(px.r == 96, "Expected active-display COAR (+16 -> 80+16=96), got VBLANK value");
}

// 6. Milestone 4: VDP1 sprite interpolation by stable identity (independent of list order),
//    snapping on spawn, death, animation-frame change, and teleport (>48 px), with zero simulation feedback.
void testInterpStableIdentityAndSnap(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(31, 0, 0));   // sprite A: red
    fix.setCram(2, bgr555(0, 31, 0));   // sprite B: green
    fix.setCram(3, bgr555(0, 0, 31));   // sprite C (anim/spawn/teleport): blue
    std::fill(fix.vram1.begin() + 0x10000, fix.vram1.begin() + 0x10020, 0x11u); // 8x8 idx 1
    std::fill(fix.vram1.begin() + 0x10100, fix.vram1.begin() + 0x10120, 0x22u); // 8x8 idx 2
    std::fill(fix.vram1.begin() + 0x10200, fix.vram1.begin() + 0x10220, 0x33u); // 8x8 idx 3

    auto runBackend = [&](bool useGpu) {
        VideoFixture f;
        f.vram1 = fix.vram1;
        f.cram = fix.cram;
        Renderer r(f.mem);
        std::unique_ptr<Gpu> gpu;
        std::vector<uint32_t> tickOut, interpOut;
        if (useGpu) {
            gpu = std::make_unique<Gpu>();
            require(gpu->Init(runner.device), "Gpu::Init failed in testInterpStableIdentityAndSnap");
            gpu->SetScale(1);
            gpu->SetOutputSize(kWidth, kHeight);
            r.SetMode(Renderer::Mode::Gpu, nullptr);
            r.SetGpuFrameCallback([&](const satrecomp::video::Frame &frame) {
                gpu->Draw(frame);
                gpu->Read(tickOut);
            });
            r.SetInterpGpuFrameCallback([&](const satrecomp::video::Frame &frame) {
                gpu->Draw(frame);
                gpu->Read(interpOut);
            });
        } else {
            r.SetMode(Renderer::Mode::Software, [&](uint32_t *px, uint32_t w, uint32_t h) {
                tickOut.assign(px, px + static_cast<size_t>(w) * h);
            });
            r.SetInterpFrameCallback([&](uint32_t *px, uint32_t w, uint32_t h) {
                interpOut.assign(px, px + static_cast<size_t>(w) * h);
            });
        }
        r.SetInterpEnabled(true);
        r.Reset(true);
        r.SetResolution(kWidth, kHeight, false);
        r.WriteVdp1Reg(0x00, 0x0000);
        r.WriteVdp1Reg(0x06, 0x0000);
        r.WriteVdp1Reg(0x08, 0x0000);
        r.WriteVdp1Reg(0x0A, ((kWidth / 8) << 9) | (kHeight - 1));
        r.WriteVdp2Reg(0x00, 0x8000);
        r.WriteVdp2Reg(0x0E, 0x0000);
        r.WriteVdp2Reg(0xF0, 0x0505);
        r.LatchDisplayMode();

        auto stepTick = [&](int cmdCount) {
            r.EraseFramebuffer(0);
            r.SwapFramebuffer();
            r.BeginDrawing();
            for (int i = 0; i < cmdCount; i++) {
                r.DrawCommand(static_cast<uint32_t>(i) * 0x20u);
            }
            r.EndDrawing();
            r.BeginFrame();
            for (uint32_t y = 0; y < kHeight; y++) {
                r.RenderLine(y);
            }
            r.EndFrame();
        };

        const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
        // Tick 1:
        //   id=1 (red)   at (20, 40)
        //   id=2 (green) at (120, 40)
        //   id=3 (blue)  at (20, 100) [will die on tick 2 -> must not ghost]
        //   id=4 (blue)  at (100, 100) [will teleport +80 px -> must snap]
        //   id=5 (red)   at (200, 100) [will change animation CMDSRCA -> must snap]
        const uint16_t t1_s1[16] = {0x0000, 0, 0x0080, 0x0000, 0x10000 / 8, (1u << 8) | 8u, 20, 40, 0, 0, 0, 0, 0, 0, 0, 1};
        const uint16_t t1_s2[16] = {0x0000, 0, 0x0080, 0x0000, 0x10100 / 8, (1u << 8) | 8u, 120, 40, 0, 0, 0, 0, 0, 0, 0, 2};
        const uint16_t t1_s3[16] = {0x0000, 0, 0x0080, 0x0000, 0x10200 / 8, (1u << 8) | 8u, 20, 100, 0, 0, 0, 0, 0, 0, 0, 3};
        const uint16_t t1_s4[16] = {0x0000, 0, 0x0080, 0x0000, 0x10200 / 8, (1u << 8) | 8u, 100, 100, 0, 0, 0, 0, 0, 0, 0, 4};
        const uint16_t t1_s5[16] = {0x0000, 0, 0x0080, 0x0000, 0x10000 / 8, (1u << 8) | 8u, 200, 100, 0, 0, 0, 0, 0, 0, 0, 5};
        f.writeVdp1Cmd(0, sysClip);
        f.writeVdp1Cmd(1, t1_s1);
        f.writeVdp1Cmd(2, t1_s2);
        f.writeVdp1Cmd(3, t1_s3);
        f.writeVdp1Cmd(4, t1_s4);
        f.writeVdp1Cmd(5, t1_s5);
        f.writeEndCmd(6);
        stepTick(6); // draws tick 1 into backbuffer
        stepTick(6); // swaps tick 1 onto display!

        // Tick 2: SWAP list order of id=1 and id=2!
        //   id=2 (green) moves 120->140 (midpoint 130)
        //   id=1 (red)   moves 20->40   (midpoint 30)
        //   id=3 died (removed)
        //   id=4 teleports 100->180 (+80 > 48 -> snap to 180)
        //   id=5 changes animation 0x10000 -> 0x10200 and moves 200->220 (-> snap to 220)
        //   id=6 spawns at (60, 160) (-> snap to 60)
        const uint16_t t2_s2[16] = {0x0000, 0, 0x0080, 0x0000, 0x10100 / 8, (1u << 8) | 8u, 140, 40, 0, 0, 0, 0, 0, 0, 0, 2};
        const uint16_t t2_s1[16] = {0x0000, 0, 0x0080, 0x0000, 0x10000 / 8, (1u << 8) | 8u, 40, 40, 0, 0, 0, 0, 0, 0, 0, 1};
        const uint16_t t2_s4[16] = {0x0000, 0, 0x0080, 0x0000, 0x10200 / 8, (1u << 8) | 8u, 180, 100, 0, 0, 0, 0, 0, 0, 0, 4};
        const uint16_t t2_s5[16] = {0x0000, 0, 0x0080, 0x0000, 0x10200 / 8, (1u << 8) | 8u, 220, 100, 0, 0, 0, 0, 0, 0, 0, 5};
        const uint16_t t2_s6[16] = {0x0000, 0, 0x0080, 0x0000, 0x10200 / 8, (1u << 8) | 8u, 60, 160, 0, 0, 0, 0, 0, 0, 0, 6};
        f.writeVdp1Cmd(0, sysClip);
        f.writeVdp1Cmd(1, t2_s2);
        f.writeVdp1Cmd(2, t2_s1);
        f.writeVdp1Cmd(3, t2_s4);
        f.writeVdp1Cmd(4, t2_s5);
        f.writeVdp1Cmd(5, t2_s6);
        f.writeEndCmd(6);
        stepTick(6); // draws tick 2 into backbuffer
        stepTick(6); // swaps tick 2 onto display!

        const std::vector<uint32_t> canonicalTick2 = tickOut;
        require(r.RenderInterpolated(0.5f, false), "RenderInterpolated(0.5f) failed");
        require(r.LastInterpStats().matchedSprites == 2, "Expected exactly 2 matched sprites (id=1 and id=2)");

        // id=1 (red) at midpoint x=30, y=40 (not at 20 or 40)
        require(unpackPixel(interpOut[44u * kWidth + 34u]).r == 248, "id=1 did not interpolate to midpoint x=30");
        require(unpackPixel(interpOut[44u * kWidth + 22u]).r == 0, "id=1 left ghost at prev x=20");
        // id=2 (green) at midpoint x=130, y=40
        require(unpackPixel(interpOut[44u * kWidth + 134u]).g == 248, "id=2 did not interpolate to midpoint x=130");
        // id=3 (dead) must not appear anywhere at (20, 100)
        require(unpackPixel(interpOut[104u * kWidth + 24u]).b == 0, "Dead sprite id=3 ghosted");
        // id=4 (teleported 100->180) must snap to 180 (not midpoint 140)
        require(unpackPixel(interpOut[104u * kWidth + 184u]).b == 248, "Teleported sprite id=4 did not snap to 180");
        require(unpackPixel(interpOut[104u * kWidth + 144u]).b == 0, "Teleported sprite id=4 erroneously interpolated to 140");
        // id=5 (animation change) must snap to 220 (not midpoint 210)
        require(unpackPixel(interpOut[104u * kWidth + 224u]).b == 248, "Anim-changed sprite id=5 did not snap to 220");
        require(unpackPixel(interpOut[104u * kWidth + 214u]).b == 0, "Anim-changed sprite id=5 erroneously interpolated to 210");
        // id=6 (spawned) must snap to 60
        require(unpackPixel(interpOut[164u * kWidth + 64u]).b == 248, "Spawned sprite id=6 missing at 60");

        // Verify zero simulation feedback: another tick with same state must still match canonicalTick2 exactly
        stepTick(6);
        checkMaxDelta(canonicalTick2, tickOut, 0, "RenderInterpolated corrupted canonical simulation output");
        if (gpu) {
            gpu->Shutdown();
        }
    };

    runBackend(false);
    if (runner.gpuReady) {
        runBackend(true);
    }
}

// 7. Milestone 4: Wrap-aware VDP2 scroll interpolation and camera-cut snap
void testInterpScrollWrapAndCut(DualRunner &) {
    VideoFixture fix;
    fix.setCram(1, bgr555(0, 0, 0));    // background black
    fix.setCram(2, bgr555(31, 31, 0));  // yellow vertical marker at x=0..15 in 512x256 bitmap
    for (uint32_t y = 0; y < 256; y++) {
        for (uint32_t x = 0; x < 512; x++) {
            fix.vram2[y * 512u + x] = (x < 16) ? 2u : 1u;
        }
    }

    Renderer r(fix.mem);
    std::vector<uint32_t> tickOut, interpOut;
    r.SetMode(Renderer::Mode::Software, [&](uint32_t *px, uint32_t w, uint32_t h) {
        tickOut.assign(px, px + static_cast<size_t>(w) * h);
    });
    r.SetInterpFrameCallback([&](uint32_t *px, uint32_t w, uint32_t h) {
        interpOut.assign(px, px + static_cast<size_t>(w) * h);
    });
    r.SetInterpEnabled(true);
    r.Reset(true);
    r.SetResolution(kWidth, kHeight, false);
    setupNbg0Bitmap(r, 0x0000, 0x0000);
    r.LatchDisplayMode();

    auto renderAtScrollX = [&](uint16_t scrollX) {
        r.WriteVdp2Reg(0x70, scrollX); // SCXIN0
        r.BeginFrame();
        for (uint32_t y = 0; y < kHeight; y++) {
            r.RenderLine(y);
        }
        r.EndFrame();
    };

    // Wrap across 512-dot bitmap boundary: 508 -> 4 (+8 px wrapped). Midpoint must be scrollX = 0!
    renderAtScrollX(508);
    renderAtScrollX(4);
    require(r.RenderInterpolated(0.5f, false), "Scroll wrap RenderInterpolated failed");
    // At scrollX=0, yellow marker (bitmap x=0..15) is at screen x=0..15 (and screen x=16 is black).
    require(unpackPixel(interpOut[10u * kWidth + 0u]).r == 248 && unpackPixel(interpOut[10u * kWidth + 15u]).r == 248,
            "Wrap-aware scroll did not land at scrollX=0");
    require(unpackPixel(interpOut[10u * kWidth + 16u]).r == 0,
            "Wrap-aware scroll leaked past x=15");

    // Camera cut (> 64 px): 4 -> 200. Midpoint must snap to 200 (not 102)!
    renderAtScrollX(200);
    require(r.RenderInterpolated(0.5f, false), "Camera cut RenderInterpolated failed");
    require(r.LastInterpStats().snappedFrame, "Camera cut (>64 px) did not snap frame");
    // At scrollX=200, screen x=312..319 wraps to bitmap x=0..7 (yellow), while screen x=0 is bitmap x=200 (black).
    require(unpackPixel(interpOut[10u * kWidth + 314u]).r == 248 && unpackPixel(interpOut[10u * kWidth + 0u]).r == 0,
            "Camera cut did not snap to scrollX=200");
}

// 8. Milestone 4: 10-minute (36,000-tick) FramePacer wall-time parity across Off / 60 / 90 / 120 / Match display
void testFramePacer10MinuteWallTime() {
    using port::FramePacer;
    using port::FrameRateMode;
    constexpr uint64_t kTenMinTicks = 36000;
    const uint64_t kStartNs = 1'000'000'000ull;
    const uint64_t expectedEndNs = kStartNs + static_cast<uint64_t>(std::llround(static_cast<double>(kTenMinTicks) * FramePacer::kNtscTickNs));

    struct Config {
        FrameRateMode mode;
        double displayHz;
        double expectedPresentRatio;
    };
    const Config configs[] = {
        {FrameRateMode::Off, 60.0, 1.0},
        {FrameRateMode::Fps60, 60.0, 1.0},
        {FrameRateMode::Fps90, 120.0, 1.5},
        {FrameRateMode::Fps120, 120.0, 2.0},
        {FrameRateMode::MatchDisplay, 144.0, 144.0 / FramePacer::kNtscFieldHz},
    };

    for (const Config &cfg : configs) {
        FramePacer pacer;
        pacer.Reset(kStartNs);
        uint64_t nowNs = kStartNs;
        uint64_t presents = 0;
        while (pacer.TickCount() < kTenMinTicks) {
            pacer.ConsumeDueTicks(nowNs, 100);
            if (pacer.ShouldPresent(nowNs)) {
                const float alpha = pacer.InterpolationAlpha(nowNs, cfg.mode, cfg.displayHz, 100);
                require(alpha >= 0.0f && alpha <= 1.0f, "FramePacer alpha out of [0, 1]");
                presents++;
            }
            if (pacer.TickCount() >= kTenMinTicks) {
                break;
            }
            nowNs = pacer.NextWakeNs(nowNs, cfg.mode, cfg.displayHz, 100);
        }
        const uint64_t elapsedNs = nowNs - kStartNs;
        const uint64_t expectedElapsedNs = expectedEndNs - kStartNs;
        const uint64_t diffNs = elapsedNs > expectedElapsedNs ? (elapsedNs - expectedElapsedNs) : (expectedElapsedNs - elapsedNs);
        // Must finish within 1 tick (~16.715 ms) of the exact 10-minute wall time across every setting.
        require(diffNs <= static_cast<uint64_t>(FramePacer::kNtscTickNs), "10-minute movie wall time drifted by more than 1 tick");
        const double actualRatio = static_cast<double>(presents) / static_cast<double>(kTenMinTicks);
        require(std::fabs(actualRatio - cfg.expectedPresentRatio) < 0.02, "Presentation frame rate ratio mismatch");
    }
}

void testIntegerScalingAndFitRects(DualRunner &runner) {
    using satrecomp::video::FitPicture;

    // 1080p (4x = 896), 1440p (6x = 1344), 2160p (9x = 2016) integer scaling checks for 320x224
    const SDL_FRect r1080Sq = FitPicture(1920, 1080, 320.0f, 224.0f, 4.0f / 3.0f, 0, 1);
    require(r1080Sq.w == 1280.0f && r1080Sq.h == 896.0f && r1080Sq.x == 320.0f && r1080Sq.y == 92.0f,
            "1080p integer square-pixel rect mismatch");
    const SDL_FRect r1440Sq = FitPicture(2560, 1440, 320.0f, 224.0f, 4.0f / 3.0f, 0, 1);
    require(r1440Sq.w == 1920.0f && r1440Sq.h == 1344.0f && r1440Sq.x == 320.0f && r1440Sq.y == 48.0f,
            "1440p integer square-pixel rect mismatch");
    const SDL_FRect r2160Sq = FitPicture(3840, 2160, 320.0f, 224.0f, 4.0f / 3.0f, 0, 1);
    require(r2160Sq.w == 2880.0f && r2160Sq.h == 2016.0f && r2160Sq.x == 480.0f && r2160Sq.y == 72.0f,
            "2160p integer square-pixel (9x) rect mismatch");

    // 4:3 NTSC integer scaling checks
    const SDL_FRect r2160Ntsc = FitPicture(3840, 2160, 320.0f, 224.0f, 4.0f / 3.0f, 0, 0);
    require(r2160Ntsc.h == 2016.0f && r2160Ntsc.w == 2688.0f && r2160Ntsc.x == 576.0f && r2160Ntsc.y == 72.0f,
            "2160p integer 4:3 rect mismatch");

    // Fit-height (sharp-bilinear) at 1080p / 1440p / 2160p
    const SDL_FRect r1080Fit = FitPicture(1920, 1080, 320.0f, 224.0f, 4.0f / 3.0f, 1, 0);
    require(r1080Fit.w == 1440.0f && r1080Fit.h == 1080.0f && r1080Fit.x == 240.0f && r1080Fit.y == 0.0f,
            "1080p fit-height 4:3 rect mismatch");
    const SDL_FRect r2160Fit = FitPicture(3840, 2160, 320.0f, 224.0f, 4.0f / 3.0f, 1, 0);
    require(r2160Fit.w == 2880.0f && r2160Fit.h == 2160.0f && r2160Fit.x == 480.0f && r2160Fit.y == 0.0f,
            "2160p fit-height 4:3 rect mismatch");

    // Fill (stretch) check
    const SDL_FRect r2160Fill = FitPicture(3840, 2160, 320.0f, 224.0f, 4.0f / 3.0f, 1, 2);
    require(r2160Fill.w == 3840.0f && r2160Fill.h == 2160.0f && r2160Fill.x == 0.0f && r2160Fill.y == 0.0f,
            "2160p fill rect mismatch");

    if (!runner.gpuReady) {
        return;
    }

    // GPU 1x, 4x, and 9x integer-scale exactness test: downsampling by N must reproduce 1x bit-for-bit.
    VideoFixture f;
    f.setCram(1, bgr555(31, 10, 5));
    f.setCram(2, bgr555(5, 25, 31));
    std::fill(f.vram1.begin() + 0x10000, f.vram1.begin() + 0x10020, 0x11u); // 8x8 idx 1

    const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
    const uint16_t sprite[16] = {0x0000, 0, 0x0080, 0x0000, 0x10000 / 8, (1u << 8) | 8u, 100, 80, 0, 0, 0, 0, 0, 0, 0, 0};
    f.writeVdp1Cmd(0, sysClip);
    f.writeVdp1Cmd(1, sprite);
    f.writeEndCmd(2);

    Renderer r(f.mem);
    satrecomp::video::Frame captured;
    r.SetMode(Renderer::Mode::Gpu, nullptr);
    r.SetGpuFrameCallback([&](const satrecomp::video::Frame &frame) { captured = frame; });
    r.Reset(true);
    r.SetResolution(kWidth, kHeight, false);
    r.WriteVdp1Reg(0x00, 0x0000);
    r.WriteVdp1Reg(0x06, 0x0000);
    r.WriteVdp1Reg(0x08, 0x0000);
    r.WriteVdp1Reg(0x0A, ((kWidth / 8) << 9) | (kHeight - 1));
    r.WriteVdp2Reg(0x00, 0x8000);
    r.WriteVdp2Reg(0x0E, 0x0000);
    r.WriteVdp2Reg(0xF0, 0x0505);
    r.LatchDisplayMode();

    for (int tick = 0; tick < 2; tick++) {
        r.EraseFramebuffer(0);
        r.SwapFramebuffer();
        r.BeginDrawing();
        r.DrawCommand(0x00);
        r.DrawCommand(0x20);
        r.EndDrawing();
        r.BeginFrame();
        for (uint32_t y = 0; y < kHeight; y++) {
            r.RenderLine(y);
        }
        r.EndFrame();
    }

    auto renderAtScale = [&](uint32_t outScale, uint32_t internalScale, std::vector<uint32_t> &out) {
        satrecomp::video::Gpu gpu;
        require(gpu.Init(runner.device), "Gpu::Init failed in integer-scale test");
        gpu.SetScale(internalScale);
        gpu.SetOutputSize(320u * outScale, 224u * outScale);
        gpu.Draw(captured);
        gpu.Draw(captured);
        require(gpu.Read(out), "Gpu::Read failed in integer-scale test");
        gpu.Shutdown();
    };

    std::vector<uint32_t> img1x, img4x, img9x, imgHighRes;
    renderAtScale(1, 1, img1x);
    renderAtScale(4, 1, img4x);
    renderAtScale(9, 1, img9x);
    renderAtScale(4, 4, imgHighRes);
    require(img1x.size() == 320u * 224u && img4x.size() == 1280u * 896u && img9x.size() == 2880u * 2016u &&
                imgHighRes.size() == 1280u * 896u,
            "Unexpected GPU output dimensions in integer-scale test");

    auto verifyIntegerUpscale = [&](const std::vector<uint32_t> &scaled, uint32_t s, const char *label) {
        const uint32_t w = 320u * s;
        for (uint32_t y = 0; y < 224u; y++) {
            for (uint32_t x = 0; x < 320u; x++) {
                const uint32_t expected = img1x[y * 320u + x];
                for (uint32_t dy = 0; dy < s; dy++) {
                    for (uint32_t dx = 0; dx < s; dx++) {
                        if (scaled[(y * s + dy) * w + (x * s + dx)] != expected) {
                            throw std::runtime_error(std::string(label) + ": pixel mismatch at (" + std::to_string(x) + "," +
                                                     std::to_string(y) + ")");
                        }
                    }
                }
            }
        }
    };

    verifyIntegerUpscale(img4x, 4, "GPU 4x integer scale");
    verifyIntegerUpscale(img9x, 9, "GPU 9x integer scale");
}

// Milestone 6: verify widescreen 398x224 (extra=39) widening without RBG0 when explicit pillarbox
// callback is active, 3-way HUD quad splitting/anchoring, and clean 4:3 pillarboxing on single-screen scenes.
void testWidescreenAndHudSplit(DualRunner &runner) {
    if (!runner.gpuReady) {
        return;
    }
    VideoFixture f;
    f.setCram(1, bgr555(0, 28, 8));   // NBG0 bitmap colour (green)
    f.setCram(2, bgr555(31, 24, 0));  // HUD sprite colour (gold)
    // Fill 512x256 8bpp NBG0 bitmap at VRAM2 0x00000 with colour 1.
    std::fill(f.vram2.begin(), f.vram2.begin() + 512u * 256u, 1u);
    // HUD 320x32 sprite texture in VDP1 VRAM at 0x70000 (4bpp idx 2).
    std::fill(f.vram1.begin() + 0x70000, f.vram1.begin() + 0x70000 + 320u * 32u / 2u, 0x22u);

    const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
    const uint16_t hudBar[16] = {0x0000, 0, 0x0080, 0x0000, 0x70000 / 8, (40u << 8) | 32u, 0, 192, 0, 0, 0, 0, 0, 0, 0, 0};
    f.writeVdp1Cmd(0, sysClip);
    f.writeVdp1Cmd(1, hudBar);
    f.writeEndCmd(2);

    auto runWide = [&](bool pillarbox, std::vector<uint32_t> &out) {
        Renderer r(f.mem);
        satrecomp::video::Frame captured;
        r.SetMode(Renderer::Mode::Gpu, nullptr);
        r.SetWidescreen(39);
        r.SetPillarboxExplicit(true);
        r.SetPillarbox(pillarbox);
        r.SetWidescreenAdjustQuad([](uint32_t, uint32_t tex, uint16_t w, uint16_t h,
                                     float corner[4][2], float clip[4], uint32_t extra,
                                     Renderer::WideQuadPiece pieces[2]) -> int {
            if (tex < 0x70000u || w != 320u || h != 32u) {
                return 0;
            }
            const float ex = static_cast<float>(extra);
            float orig[4][2];
            for (int i = 0; i < 4; i++) {
                orig[i][0] = corner[i][0];
                orig[i][1] = corner[i][1];
                corner[i][0] = orig[i][0] - ex;
            }
            clip[0] = 0.0f;
            clip[2] = 104.0f;
            for (int i = 0; i < 4; i++) {
                pieces[0].corner[i][0] = orig[i][0];
                pieces[0].corner[i][1] = orig[i][1];
                pieces[1].corner[i][0] = orig[i][0] + ex;
                pieces[1].corner[i][1] = orig[i][1];
            }
            pieces[0].clip[0] = 104.0f + ex;
            pieces[0].clip[1] = clip[1];
            pieces[0].clip[2] = 216.0f + ex;
            pieces[0].clip[3] = clip[3];
            pieces[1].clip[0] = 216.0f + 2.0f * ex;
            pieces[1].clip[1] = clip[1];
            pieces[1].clip[2] = 320.0f + 2.0f * ex;
            pieces[1].clip[3] = clip[3];
            return 2;
        });
        r.SetGpuFrameCallback([&](const satrecomp::video::Frame &frame) { captured = frame; });
        r.Reset(true);
        r.SetResolution(kWidth, kHeight, false);
        r.WriteVdp1Reg(0x00, 0x0000);
        r.WriteVdp1Reg(0x06, 0x0000);
        r.WriteVdp1Reg(0x08, 0x0000);
        r.WriteVdp1Reg(0x0A, ((kWidth / 8) << 9) | (kHeight - 1));
        setupNbg0Bitmap(r, 0x0000, 0x0000);
        r.WriteVdp2Reg(0xF0, 0x0505); // sprites priority 5
        r.WriteVdp2Reg(0xF8, 0x0003); // NBG0 priority 3
        r.LatchDisplayMode();

        for (int tick = 0; tick < 2; tick++) {
            r.EraseFramebuffer(0);
            r.SwapFramebuffer();
            r.BeginDrawing();
            r.DrawCommand(0x00);
            r.DrawCommand(0x20);
            r.EndDrawing();
            r.BeginFrame();
            for (uint32_t y = 0; y < kHeight; y++) {
                r.RenderLine(y);
            }
            r.EndFrame();
        }
        require(captured.width == 398u && captured.height == 224u, "Widescreen frame must be 398x224");
        require(captured.blankSides == (pillarbox ? 39u : 0u), "blankSides mismatch in widescreen test");

        satrecomp::video::Gpu gpu;
        require(gpu.Init(runner.device), "Gpu::Init failed in widescreen test");
        gpu.SetScale(1);
        gpu.SetOutputSize(398, 224);
        gpu.Draw(captured);
        gpu.Draw(captured);
        require(gpu.Read(out), "Gpu::Read failed in widescreen test");
        gpu.Shutdown();
    };

    std::vector<uint32_t> wideImg, pillarImg;
    runWide(false, wideImg);
    runWide(true, pillarImg);

    // Wide mode: NBG0 must be visible in left margin (x=10, y=50) and right margin (x=388, y=50),
    // and HUD bar must be anchored at left edge (x=5, y=200) and right edge (x=392, y=200).
    require((wideImg[50u * 398u + 10u] & 0xFFFFFFu) != 0u, "NBG0 missing in left widescreen margin");
    require((wideImg[50u * 398u + 388u] & 0xFFFFFFu) != 0u, "NBG0 missing in right widescreen margin");
    require((wideImg[200u * 398u + 5u] & 0xFFFFFFu) == (wideImg[200u * 398u + 200u] & 0xFFFFFFu),
            "Left HUD piece not anchored to left edge");
    require((wideImg[200u * 398u + 392u] & 0xFFFFFFu) == (wideImg[200u * 398u + 200u] & 0xFFFFFFu),
            "Right HUD piece not anchored to right edge");

    // Pillarbox mode: left [0..38] and right [359..397] columns must be pure black.
    for (uint32_t y = 0; y < 224u; y += 16u) {
        for (uint32_t x = 0; x < 39u; x++) {
            require((pillarImg[y * 398u + x] & 0xFFFFFFu) == 0u, "Pillarbox left bar not black");
            require((pillarImg[y * 398u + (397u - x)] & 0xFFFFFFu) == 0u, "Pillarbox right bar not black");
        }
    }
}


// 11. VDP2 sprite shadow ordering and priority (R14/R21/R23/R41 Mednafen reference parity): an MSB shadow darkens
// the picture after colour calculation, and only when the shadow sprite is not below the top layer
void testShadowAfterCcAndPriority(DualRunner &runner) {
    VideoFixture fix;
    fix.setCram(1, bgr555(31, 0, 0)); // NBG0 red (248,0,0)
    fix.setCram(2, bgr555(0, 31, 0)); // sprite green (0,248,0)
    for (uint32_t y = 0; y < kHeight; y++) {
        std::fill_n(&fix.vram2[y * 512u], 320, 1u);
    }
    std::fill(fix.vram1.begin() + 0x10000, fix.vram1.begin() + 0x10080, 0x22u);
    const uint16_t sysClip[16] = {0x0009, 0, 0, 0, 0, 0, 0, 0, 0, 0, 319, 223};
    // Type 2 sprite data: bit 15 is the shadow bit; CMDCOLR 0x8000 gives every dot MSB=1 (an MSB shadow sprite)
    const uint16_t msbSprite[16] = {0x0000, 0, 0x0080, 0x8000, 0x10000 / 8, (2u << 8) | 16u, 40, 40};
    fix.writeVdp1Cmd(0, sysClip);
    fix.writeVdp1Cmd(1, msbSprite);
    fix.writeEndCmd(2);

    // A: the sprite on top, colour calculated against NBG0 at ratio 16, then halved by its own MSB shadow
    std::vector<uint32_t> swOut, gpuOut;
    runner.renderBoth(
        fix, 2,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x0000, 0x0040); // CCCTL: SPCCEN
            r.WriteVdp2Reg(0xE0, 0x0702);       // SPCTL: type 2, CC for priority <= 7
            r.WriteVdp2Reg(0xF0, 0x0006);       // PRISA: S0 priority 6 (above NBG0's 4)
            r.WriteVdp2Reg(0x100, 0x0010);      // CCRSA: S0 ratio 16
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "MSB shadow after CC SW vs GPU");
    const Rgb a = unpackPixel(swOut[45u * kWidth + 45u]);
    // CC: R=(0*15+248*17)>>5=131, G=(248*15+0*17)>>5=116; then the shadow halves: (65,58,0)
    require(a.r == 65 && a.g == 58 && a.b == 0, "MSB shadow was not applied after colour calculation");

    // B: the shadow sprite below NBG0 (which takes shadows): NBG0 shows undarkened
    runner.renderBoth(
        fix, 2,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x0000, 0x0000);
            r.WriteVdp2Reg(0xE0, 0x0002); // SPCTL: type 2
            r.WriteVdp2Reg(0xE2, 0x0101); // SDCTL: NBG0 takes shadows, transparent shadows on
            r.WriteVdp2Reg(0xF0, 0x0002); // PRISA: S0 priority 2 (below NBG0's 4)
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "Shadow below top layer SW vs GPU");
    const Rgb b = unpackPixel(swOut[45u * kWidth + 45u]);
    require(b.r == 248 && b.g == 0 && b.b == 0, "A shadow sprite below the top layer darkened it");

    // C: the same sprite above NBG0: NBG0 is not shown there, the sprite is, darkened by its MSB
    runner.renderBoth(
        fix, 2,
        [](Renderer &r) {
            setupNbg0Bitmap(r, 0x0000, 0x0000);
            r.WriteVdp2Reg(0xE0, 0x0002);
            r.WriteVdp2Reg(0xE2, 0x0101);
            r.WriteVdp2Reg(0xF0, 0x0006);
        },
        swOut, gpuOut);
    checkMaxDelta(swOut, gpuOut, 0, "MSB shadow sprite on top SW vs GPU");
    const Rgb c = unpackPixel(swOut[45u * kWidth + 45u]);
    require(c.r == 0 && c.g == 124 && c.b == 0, "An MSB shadow sprite on top was not darkened");
}

} // namespace

int main(int argc, char **argv) {
    bool allowNoGpu = false;
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--allow-no-gpu") == 0) {
            allowNoGpu = true;
        }
    }
    try {
        DualRunner runner(allowNoGpu);
        testGradationAndCrmdGate(runner);
        testVdp1EdgeWrap(runner);
        testBgSpriteWindow(runner);
        testSpecialCcAndPostCcOffset(runner);
        testActiveDisplayRegLatch(runner);
        testInterpStableIdentityAndSnap(runner);
        testInterpScrollWrapAndCut(runner);
        testFramePacer10MinuteWallTime();
        testIntegerScalingAndFitRects(runner);
        testWidescreenAndHudSplit(runner);
        testShadowAfterCcAndPriority(runner);
        std::cout << "runtime_video: 11/11 tests passed (gpu=" << (runner.gpuReady ? "yes" : "no") << ")\n";
        return 0;
    } catch (const std::exception &ex) {
        std::cerr << "runtime_video: FAIL: " << ex.what() << "\n";
        return 1;
    }
}
