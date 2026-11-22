// SPDX-License-Identifier: GPL-3.0-only
// Synthetic CD-register transactions. No disc, BIOS, game bytes, display or audio device.
#include "../third_party/eval/satrecomp/machine/machine.h"
#include "../third_party/eval/satrecomp/runtime/state.h"
#include "../third_party/eval/satrecomp/runtime/recomp.h"
#include "../third_party/eval/satrecomp/runtime/lift.h"

#include <array>
#include <cstdio>
#include <memory>
#include <stdexcept>

using satrecomp::machine::Machine;
using Words = std::array<uint16_t, 4>;
constexpr uint32_t kCd = 0x05890000;

static void require(bool condition, const char *message) {
    if (!condition) throw std::runtime_error(message);
}

static Words command(Machine &machine, Words input, bool selectorComplete = true) {
    machine.BusWrite16(kCd + 8, 0); // clear prior IRQs so a stale ESEL cannot pass the test
    for (unsigned i = 0; i < 4; ++i) machine.BusWrite16(kCd + 0x18 + 4 * i, input[i]);
    const uint16_t irq = machine.BusRead16(kCd + 8);
    require(irq & 1, "CD command did not complete");
    if (selectorComplete) require(irq & 0x40, "selector-complete IRQ missing");
    Words output{};
    for (unsigned i = 0; i < 4; ++i) output[i] = machine.BusRead16(kCd + 0x18 + 4 * i);
    output[0] &= 0xff; // drive status is independent of the filter payload
    return output;
}

int main() {
    try {
        auto machine = std::make_unique<Machine>();
        machine->Reset(true);
        // Deliberately distinct bytes catch swapped masks, values, file and channel fields.
        command(*machine, {0x4234, 0x5678, 0x1709, 0xabcd});
        require(command(*machine, {0x4300, 0, 0x1700, 0}) == Words{0x34, 0x5678, 9, 0xabcd},
                "filter 23 subheader did not round-trip");
        require(command(*machine, {0x4300, 0, 0, 0}) == Words{0, 0, 0, 0}, "filters alias one another");
        command(*machine, {0x4441, 0, 0x1700, 0});
        require(command(*machine, {0x4500, 0, 0x1700, 0}) == Words{0x41, 0, 0, 0},
                "filter 23 mode did not round-trip");
        require(command(*machine, {0x4500, 0, 0, 0}) == Words{0, 0, 0, 0}, "filter modes alias");

        std::vector<uint8_t> state;
        satrecomp::Archive save(state, true);
        machine->Serialize(save);
        command(*machine, {0x4480, 0, 0x1700, 0});
        require(command(*machine, {0x4500, 0, 0x1700, 0}) == Words{0, 0, 0, 0},
                "filter-mode reset retained old mode");
        require(command(*machine, {0x4300, 0, 0x1700, 0}) == Words{0, 0, 0, 0},
                "filter-mode reset retained old conditions");
        satrecomp::Archive load(state, false);
        machine->Serialize(load);
        require(load.Ok(), "machine state could not be restored");
        require(command(*machine, {0x4300, 0, 0x1700, 0}) == Words{0x34, 0x5678, 9, 0xabcd},
                "filter conditions missing from saved state");
        require(command(*machine, {0x4500, 0, 0x1700, 0}) == Words{0x41, 0, 0, 0},
                "filter mode missing from saved state");
        command(*machine, {0x4810, 0, 0, 0});
        require(command(*machine, {0x4300, 0, 0x1700, 0}) == Words{0, 0, 0, 0},
                "selector initialization retained old conditions");
        require(command(*machine, {0x4500, 0, 0x1700, 0}) == Words{0, 0, 0, 0},
                "selector initialization retained old mode");
        command(*machine, {0x4212, 0x3456, 0x1707, 0x89ab});
        machine->Reset(true);
        require(command(*machine, {0x4300, 0, 0x1700, 0}) == Words{0, 0, 0, 0},
                "hard reset retained filter state");
        // An independently authored branch-to-self fixture lets the scheduler advance the drive.
        // It contains no BIOS or game program. Sector payloads are generated from their FAD.
        std::vector<uint8_t> rom(0x200);
        rom[2] = 1; // reset PC = 0x100
        rom[4] = 6; rom[6] = 0x20; // reset SP = 0x06002000
        rom[0x100] = 0xaf; rom[0x101] = 0xfe; rom[0x102] = 0; rom[0x103] = 9;
        machine->LoadRom(rom.data(), rom.size());
        machine->Reset(true);
        satrecomp::Options options;
        options.mode = satrecomp::Mode::Native;
        satrecomp::Attach(*machine, options);
        satrecomp::SetDiscSectorReader([](uint32_t fad, uint8_t *data) {
            for (unsigned i = 0; i < 2048; ++i) data[i] = static_cast<uint8_t>(fad + i);
            return true;
        });
        command(*machine, {0x4000, 200, 0, 3});
        command(*machine, {0x4441, 0, 0, 0});
        command(*machine, {0x42ff, 0xffff, 0x00ff, 0xffff}); // XA conditions do not select Mode 1 data
        command(*machine, {0x4603, 0x0201, 0, 0}); // true -> partition 2, false -> filter 1
        require(command(*machine, {0x4100, 0, 0, 0}) == Words{0, 200, 0, 3},
                "filter range did not round-trip");
        require(command(*machine, {0x4700, 0, 0, 0}) == Words{0, 0x0201, 0, 0},
                "filter connections did not round-trip");
        command(*machine, {0x4000, 205, 0x0100, 2});
        command(*machine, {0x4440, 0, 0x0100, 0});
        command(*machine, {0x4603, 0x07ff, 0x0100, 0});
        command(*machine, {0x3000, 0, 0, 0});
        command(*machine, {0x1080, 200, 0x0080, 8}, false);
        for (int i = 0; i < 5; ++i) machine->RunFrame();
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 3, "range 0 routed wrong sectors");
        require(command(*machine, {0x5100, 0, 0x0700, 0}, false)[3] == 2, "false-chain routing failed");
        require(command(*machine, {0x5100, 0, 0, 0}, false)[3] == 0, "data leaked to partition 0");
        require(command(*machine, {0x5000, 0, 0, 0}, false)[1] == 195, "pool capacity counted dropped sectors");
        std::vector<uint8_t> partitionState;
        satrecomp::Archive savePartitions(partitionState, true);
        machine->Serialize(savePartitions);
        command(*machine, {0x4804, 0, 0, 0});
        satrecomp::Archive loadPartitions(partitionState, false);
        machine->Serialize(loadPartitions);
        require(loadPartitions.Ok(), "partition state could not be restored");
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 3 &&
                command(*machine, {0x5100, 0, 0x0700, 0}, false)[3] == 2,
                "state restoration lost partition ownership");
        require(command(*machine, {0x5400, 2, 0x0200, 0}) == Words{0, 202, 0, 0},
                "sector information ignored the partition-relative offset");
        command(*machine, {0x6100, 1, 0x0200, 1}, false);
        require(machine->BusRead16(0x05818000) == 0xc9ca, "partition-relative offset selected wrong payload");
        command(*machine, {0x0600, 0, 0, 0}, false);
        command(*machine, {0x6300, 0, 0x0700, 0xffff}, false);
        require(machine->BusRead16(0x05818000) == 0xcdce, "get-and-delete lost the transfer payload");
        require(command(*machine, {0x5100, 0, 0x0700, 0}, false)[3] == 0, "delete retained selected sectors");
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 3, "delete damaged another partition");
        command(*machine, {0x4800, 0, 0x0700, 0});
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 3, "reset cleared another partition");
        command(*machine, {0x4800, 0, 0x0200, 0});
        require(command(*machine, {0x5000, 0, 0, 0}, false)[1] == 200, "partition reset did not free pool slots");

        command(*machine, {0x4480, 0, 0, 0});
        command(*machine, {0x4603, 0x02ff, 0, 0});
        command(*machine, {0x1080, 1000, 0x0080, 204}, false);
        for (int i = 0; i < 90; ++i) machine->RunFrame();
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 200, "buffer did not stop at 200 sectors");
        command(*machine, {0x6200, 5, 0x0200, 3}, false);
        for (int i = 0; i < 3; ++i) machine->RunFrame();
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 200, "full drive did not resume after deletion");
        command(*machine, {0x6200, 0xffff, 0x0200, 1}, false);
        for (int i = 0; i < 3; ++i) machine->RunFrame();
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 200, "last-sector deletion/resume failed");
        require(command(*machine, {0x5000, 0, 0, 0}, false)[1] == 0, "capacity accounting underflowed");

        command(*machine, {0x4804, 0, 0, 0});
        command(*machine, {0x4000, 100, 0, 0}); // empty range must reject even its starting FAD
        command(*machine, {0x4440, 0, 0, 0});
        command(*machine, {0x4603, 0x0200, 0, 0}); // deliberately cyclic false connector
        command(*machine, {0x1080, 100, 0x0080, 5}, false);
        for (int i = 0; i < 3; ++i) machine->RunFrame();
        require(command(*machine, {0x5000, 0, 0, 0}, false)[1] == 200, "empty range or cyclic chain leaked sectors");
        command(*machine, {0x4480, 0, 0, 0});
        command(*machine, {0x3000, 0, 0xff00, 0});
        command(*machine, {0x1080, 100, 0x0080, 5}, false);
        for (int i = 0; i < 3; ++i) machine->RunFrame();
        require(command(*machine, {0x5000, 0, 0, 0}, false)[1] == 200, "disconnected drive stored sectors");
        command(*machine, {0x4804, 0, 0, 0});
        command(*machine, {0x3000, 0, 0, 0});
        command(*machine, {0x4603, 0x02ff, 0, 0});
        command(*machine, {0x1080, 200, 0x0080, 8}, false); // exclusive end 208
        command(*machine, {0x1080, 205, 0x00ff, 0xffff}, false); // preserve that end
        for (int i = 0; i < 5; ++i) machine->RunFrame();
        require(command(*machine, {0x5100, 0, 0x0200, 0}, false)[3] == 3,
                "no-change play end was treated as a relative length");
        require((machine->BusRead16(kCd + 0x18) >> 8) == 1, "drive did not pause at retained end");
        satrecomp::Finish();
        puts("PASS: CD selector readback, partition routing, payloads, capacity, reset and state restoration");
        return 0;
    } catch (const std::exception &error) {
        fprintf(stderr, "FAIL: %s\n", error.what());
        return 1;
    }
}
