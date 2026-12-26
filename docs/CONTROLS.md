# Astal (USA) (3S) — Controls & Input Mapping

All addresses, bitmasks, and control tables below are verified directly from `A0SYS.BIN` (`0x060b0000`), `R94.BIN` (`0x06002000`), and `R11.BIN` (`0x06002000`) in **Astal (USA) (3S)**.

## 1. Saturn Pad Bitmask & Controller RAM

`kPadRead` (`0x060b804c`) reads SMPC peripheral ports every frame from `kMainFrameTail` (`0x060b09c4`), inverts active-low bits to active-high (`1 = pressed`), and calls `0x060b835a` to permute `{A, B, C}` according to each player's Control Type:

| Bit | Mask | Saturn Button |
|---:|---|---|
| 15 | `0x8000` | D-Pad Right |
| 14 | `0x4000` | D-Pad Left |
| 13 | `0x2000` | D-Pad Down |
| 12 | `0x1000` | D-Pad Up |
| 11 | `0x0800` | Start |
| 10 | `0x0400` | A |
| 9 | `0x0200` | C |
| 8 | `0x0100` | B |
| 7 | `0x0080` | R |
| 6 | `0x0040` | X |
| 5 | `0x0020` | Y |
| 4 | `0x0010` | Z |
| 3 | `0x0008` | L |

- **Player 1**: Raw held/edge at `0x060cf58c` / `0x060cf58e`; remapped held/edge at `0x060cf588` / `0x060cf58a`; Control Type (`0..5`, default `0`) at `0x060dbbec`.
- **Player 2**: Raw held/edge at `0x060cf598` / `0x060cf59a`; remapped held/edge at `0x060cf594` / `0x060cf596`; Control Type (`0..5`, default `0`) at `0x060dbbf0`.

## 2. In-Game Control Types (`0..5`)

Only `{A, B, C}` are permuted by `0x060b835a`; D-pad, Start, and `L`/`R`/`X`/`Y`/`Z` pass through unchanged.

### Player 1 (Astal)

| Type | Physical `A` | Physical `B` | Physical `C` |
|---:|---|---|---|
| **0** (default) | `USE COMMAND` (`0x0400`) | `ATTACK` (`0x0100`) | `JUMP` (`0x0200`) |
| **1** | `USE COMMAND` (`0x0400`) | `JUMP` (`0x0200`) | `ATTACK` (`0x0100`) |
| **2** | `ATTACK` (`0x0100`) | `JUMP` (`0x0200`) | `USE COMMAND` (`0x0400`) |
| **3** | `ATTACK` (`0x0100`) | `USE COMMAND` (`0x0400`) | `JUMP` (`0x0200`) |
| **4** | `JUMP` (`0x0200`) | `USE COMMAND` (`0x0400`) | `ATTACK` (`0x0100`) |
| **5** | `JUMP` (`0x0200`) | `ATTACK` (`0x0100`) | `USE COMMAND` (`0x0400`) |

### Player 2 (Bird)

| Type | Physical `A` | Physical `B` | Physical `C` |
|---:|---|---|---|
| **0** (default) | `LAND / TAKE OFF` (`0x0400`) | `ATTACK` (`0x0100`) | `HIGH SPEED FLIGHT` (`0x0200`) |
| **1** | `LAND / TAKE OFF` (`0x0400`) | `HIGH SPEED FLIGHT` (`0x0200`) | `ATTACK` (`0x0100`) |
| **2** | `ATTACK` (`0x0100`) | `HIGH SPEED FLIGHT` (`0x0200`) | `LAND / TAKE OFF` (`0x0400`) |
| **3** | `ATTACK` (`0x0100`) | `LAND / TAKE OFF` (`0x0400`) | `HIGH SPEED FLIGHT` (`0x0200`) |
| **4** | `HIGH SPEED FLIGHT` (`0x0200`) | `LAND / TAKE OFF` (`0x0400`) | `ATTACK` (`0x0100`) |
| **5** | `HIGH SPEED FLIGHT` (`0x0200`) | `ATTACK` (`0x0100`) | `LAND / TAKE OFF` (`0x0400`) |

## 3. Non-Remapped Gameplay & System Inputs

- **Player 1 D-Pad** (`0xF000`): Walk/run Left/Right, Look Up (`0x1000`), Crouch/Look Down (`0x2000`).
- **Player 1 `L` (`0x0008`) / `R` (`0x0080`)**: Cycle Bird Command slot (`0..2`, `R11.BIN` `0x0603dce0..0x0603ddce`).
- **Player 1 `X` (`0x0040`) / `Y` (`0x0020`) / `Z` (`0x0010`)**: Direct-select Bird Command (`X -> 1`, `Y -> 2`, `Z -> 0`, `R11.BIN` `0x0603e020..0x0603e0fa`).
- **Player 1 `Start` (`0x0800`)**: Pause/Unpause (`0x060bece0`: Start sets the request `0x060dbb74`, which becomes the paused state `0x060dbb68` a few frames later; suppressed if `A+B+C` are held), skip cutscenes, menu confirm.
- **Soft Reset (`A+B+C+Start`)**: Checked on raw held `0x0700` + raw edge `0x0800` for **either Player 1 or Player 2** (`0x060b09c8..0x060b0a10`), setting `0x060dbba8 = 1`.
- **Player 2 Bird Mode**: Any non-zero remapped P2 input (`0x060cf594`/`0x060cf596`) switches the Bird from AI to 2P control (`0x06052c80 = 3` in `R11.BIN` `0x0603e970`). After `1800` idle frames (~30s at 60 Hz), Bird reverts to AI (`0x0603e9ec`). P2 D-pad flies 8-way; P2 `Z` (`0x0010`) is checked in dive/attack (`0x0601a556`).

## 4. Two-Controller Secret Codes (`R94.BIN`)

1. **Secret Mode** (entered inside **Options** on **Player 2** raw edge `0x060cf59a`, 60-frame inter-press limit):
   `Left, Right, Left, Right, Up, Down, L, R, Start` (`0x0603e57c`) -> unlocks `0x060dbbd0 = 1` on Options exit (99 Lives + hidden Sound Test tracks).
2. **Stage Select** (entered on **Title Menu** after Secret Mode is unlocked, on **Player 1** raw edge `0x060cf58e`):
   `Up, Down, Left, Right, L, R, A, Y, C, Z, B, X` (`0x0603eed4`) -> unlocks `0x060dbcb8 = 1` (`STAGE SELECT` menu item).

## 5. Recommended Modern Controller Default Mapping (Action-Based, Type `0`)

Per `PLAN.md` Milestone 7 Item 3, modern gamepads map **by action** (for in-game Control Type `0`):

| Action (P1 / P2) | Saturn Button | Modern Pad (DualSense / DS4 / Xbox) |
|---|---|---|
| Jump / High-Speed Flight | `C` | South (`Cross` / `A`) |
| Attack / Grab / Bird Attack | `B` | West (`Square` / `X`) |
| Use Bird Command / Land-Takeoff | `A` | East (`Circle` / `B`) |
| Bird Command 1 (Direct) | `X` | North (`Triangle` / `Y`) |
| Bird Command 2 (Direct) | `Y` | Left Shoulder (`L1` / `LB`) |
| Bird Command 0 (Direct) | `Z` | Right Shoulder (`R1` / `RB`) |
| Cycle Bird Command Left / Right | `L` / `R` | Left / Right Trigger (`L2`/`LT`, `R2`/`RT`) |
| Pause / Confirm | `Start` | `Options` / `Menu` |
| Movement / Aim | D-Pad | D-Pad + Left Stick (deadzone + 8-way gate) |

Player 2 bindings must remain accessible on keyboard (even when only one gamepad is connected) so 2P bird mode and the two-controller Secret Mode code stay enterable.

### Implemented Default Bindings (`third_party/eval/satrecomp/port/bindings.h`, `tools/patches/satrecomp-astal-bindings.patch`)

- **Gamepad (P1 & P2)**: `C` = South, `B` = West, `A` = East, `X` = North, `Y` = Left Shoulder, `Z` = Right Shoulder, `L`/`R` = Left/Right Trigger, `Start` = Start, D-pad = D-pad.
- **Automatic P1/P2 Slot Assignment (`tools/patches/satrecomp-gamepad-slots.patch`)**: First connected gamepad assigns to P1 (`slots[0]`), second assigns to P2 (`slots[1]`), any additional pads go to `extraPads` without stealing P1/P2. Disconnecting P1 leaves P2 in `slots[1]` (never shifts P2 to P1); reconnecting fills the lowest free slot. Connecting a second controller does not auto-enable Astal's 2P bird mode (player 2 still takes off/lands with `A`).
- **Keyboard P1**: Arrows (`Up/Down/Left/Right`), `Return` (`Start`), `Z/X/C` (`A/B/C`), `A/S/D` (`X/Y/Z`), `Q/E` (`L/R`).
- **Keyboard P2**: `T/G/F/H` (`Up/Down/Left/Right`), `Right Shift` (`Start`), `V/B/N` (`A/B/C`), `M/,/.` (`X/Y/Z`), `R/Y` (`L/R`) — always active alongside connected gamepads.

### Milestone 7 Controller & Input Features (`tools/patches/satrecomp-zzzz-controllers-input.patch`)

- **Community Mapping Database**: Loads `gamecontrollerdb.txt` from the executable folder and user settings folder via `recomp::AddGamepadMappings()` on startup.
- **Device Recognition & Matching Menu Glyphs**: Recognizes DualShock 4, DualSense, and Xbox controllers (`SDL_GetGamepadType()` + name fallback) and displays matching button glyphs (`Cross/Circle/Square/Triangle/L1/R1/L2/R2/Options/Share/Create` vs `A/B/X/Y/LB/RB/LT/RT/Menu/View`) in menu hints and the Controls rebinding UI.
- **Radial Deadzone & 8-Way Stick Gate**: Left stick input passes through a radial deadzone (`10000 / 32767` ≈ `30.5%`) and 8-sector (`45°`) angular gate (`StickTo8Way`) driving the Saturn D-pad alongside the physical D-pad.
- **Pause on Disconnect**: Opt-in `Controls -> Pause on disconnect` (`Off` default, `On` opens the pause menu with a player-specific disconnect note when an active P1 or P2 controller disconnects mid-game).
- **Full In-Game Rebinding UI & Per-Device Persistence**: `Controls -> P1/P2 Gamepad` and `P1/P2 Keyboard` (plus `Reset controls to defaults`) capture any key, gamepad button, or trigger live (`Esc` cancels) and save per device type (`[gamepad1.ds4]`, `[gamepad1.dualsense]`, `[gamepad1.xbox]`, `[keyboard1]`, `[keyboard2]`) in `settings.ini` without disturbing other sections.
- **No Rumble**: Rumble is absent in the original Saturn release and is not enabled or called anywhere.
