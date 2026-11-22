#!/usr/bin/env python3
"""Automated SDL3 virtual-joystick test for stable P1/P2 gamepad slot assignment."""
import ctypes
from pathlib import Path
import unittest


def _load_sdl3():
    for candidate in (
        Path(__file__).resolve().parent.parent / 'work' / 'deps' / 'SDL' / 'lib' / 'libSDL3.so',
        Path('libSDL3.so.0'),
    ):
        try:
            return ctypes.CDLL(str(candidate))
        except OSError:
            continue
    return None


class VirtualJoystickDesc(ctypes.Structure):
    _fields_ = [
        ('version', ctypes.c_uint32),
        ('type', ctypes.c_uint16),
        ('padding', ctypes.c_uint16),
        ('vendor_id', ctypes.c_uint16),
        ('product_id', ctypes.c_uint16),
        ('naxes', ctypes.c_uint16),
        ('nbuttons', ctypes.c_uint16),
        ('nballs', ctypes.c_uint16),
        ('nhats', ctypes.c_uint16),
        ('ntouchpads', ctypes.c_uint16),
        ('nsensors', ctypes.c_uint16),
        ('padding2', ctypes.c_uint16 * 2),
        ('button_mask', ctypes.c_uint32),
        ('axis_mask', ctypes.c_uint32),
        ('name', ctypes.c_char_p),
        ('touchpads', ctypes.c_void_p),
        ('sensors', ctypes.c_void_p),
        ('userdata', ctypes.c_void_p),
        ('Update', ctypes.c_void_p),
        ('SetPlayerIndex', ctypes.c_void_p),
        ('Rumble', ctypes.c_void_p),
        ('RumbleTriggers', ctypes.c_void_p),
        ('SetLED', ctypes.c_void_p),
        ('SendEffect', ctypes.c_void_p),
        ('SetSensorsEnabled', ctypes.c_void_p),
        ('Cleanup', ctypes.c_void_p),
    ]


class SlotTracker:
    """Mirror of frontend_sdl.cpp's stable P1/P2 slot assignment state machine."""

    def __init__(self, sdl):
        self.sdl = sdl
        self.slots = [None, None]
        self.slot_ids = [0, 0]
        self.extra = []

    def on_added(self, jid):
        if jid == 0 or jid in self.slot_ids or any(self.sdl.SDL_GetGamepadID(g) == jid for g in self.extra):
            return
        gp = self.sdl.SDL_OpenGamepad(jid)
        if not gp:
            return
        if gp in self.slots or gp in self.extra:
            self.sdl.SDL_CloseGamepad(gp)
        elif self.slots[0] is None:
            self.slots[0] = gp
            self.slot_ids[0] = jid
        elif self.slots[1] is None:
            self.slots[1] = gp
            self.slot_ids[1] = jid
        else:
            self.extra.append(gp)

    def on_removed(self, jid):
        for i in (0, 1):
            if self.slots[i] and self.slot_ids[i] == jid:
                self.sdl.SDL_CloseGamepad(self.slots[i])
                self.slots[i] = None
                self.slot_ids[i] = 0
                return
        for idx, gp in enumerate(self.extra):
            if self.sdl.SDL_GetGamepadID(gp) == jid:
                self.sdl.SDL_CloseGamepad(gp)
                self.extra.pop(idx)
                return

    def close_all(self):
        for i in (0, 1):
            if self.slots[i]:
                self.sdl.SDL_CloseGamepad(self.slots[i])
                self.slots[i] = None
                self.slot_ids[i] = 0
        for gp in self.extra:
            self.sdl.SDL_CloseGamepad(gp)
        self.extra.clear()


class GamepadSlotTests(unittest.TestCase):
    def test_sdl3_virtual_joystick_slot_stability_and_isolation(self):
        sdl = _load_sdl3()
        if sdl is None:
            self.skipTest('libSDL3.so not available')

        sdl.SDL_Init.argtypes = [ctypes.c_uint32]
        sdl.SDL_Init.restype = ctypes.c_bool
        sdl.SDL_Quit.argtypes = []
        sdl.SDL_AttachVirtualJoystick.argtypes = [ctypes.POINTER(VirtualJoystickDesc)]
        sdl.SDL_AttachVirtualJoystick.restype = ctypes.c_uint32
        sdl.SDL_DetachVirtualJoystick.argtypes = [ctypes.c_uint32]
        sdl.SDL_DetachVirtualJoystick.restype = ctypes.c_bool
        sdl.SDL_OpenGamepad.argtypes = [ctypes.c_uint32]
        sdl.SDL_OpenGamepad.restype = ctypes.c_void_p
        sdl.SDL_CloseGamepad.argtypes = [ctypes.c_void_p]
        sdl.SDL_GetGamepadID.argtypes = [ctypes.c_void_p]
        sdl.SDL_GetGamepadID.restype = ctypes.c_uint32
        sdl.SDL_GetGamepadJoystick.argtypes = [ctypes.c_void_p]
        sdl.SDL_GetGamepadJoystick.restype = ctypes.c_void_p
        sdl.SDL_SetJoystickVirtualButton.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_bool]
        sdl.SDL_SetJoystickVirtualButton.restype = ctypes.c_bool
        sdl.SDL_GetGamepadButton.argtypes = [ctypes.c_void_p, ctypes.c_int]
        sdl.SDL_GetGamepadButton.restype = ctypes.c_bool
        sdl.SDL_UpdateGamepads.argtypes = []
        sdl.SDL_PumpEvents.argtypes = []

        self.assertTrue(sdl.SDL_Init(0x00002000))  # SDL_INIT_GAMEPAD
        attached = []
        tracker = SlotTracker(sdl)
        try:
            def attach(name):
                desc = VirtualJoystickDesc()
                desc.version = ctypes.sizeof(VirtualJoystickDesc)
                desc.type = 1  # SDL_JOYSTICK_TYPE_GAMEPAD
                desc.naxes = 6
                desc.nbuttons = 15
                desc.button_mask = 0x7FFF
                desc.axis_mask = 0x3F
                desc.name = name
                jid = sdl.SDL_AttachVirtualJoystick(ctypes.byref(desc))
                self.assertNotEqual(jid, 0)
                attached.append(jid)
                return jid

            v1 = attach(b'VPad1')
            v2 = attach(b'VPad2')
            tracker.on_added(v1)
            tracker.on_added(v2)
            self.assertEqual(tracker.slot_ids, [v1, v2])

            # Duplicate ADDED for v2 must be ignored
            tracker.on_added(v2)
            self.assertEqual(tracker.slot_ids, [v1, v2])
            self.assertEqual(len(tracker.extra), 0)

            # Input isolation: pressing South (0) on P1 does not trigger P2, and vice versa
            j1 = sdl.SDL_GetGamepadJoystick(tracker.slots[0])
            self.assertTrue(sdl.SDL_SetJoystickVirtualButton(j1, 0, True))
            sdl.SDL_UpdateGamepads()
            sdl.SDL_PumpEvents()
            self.assertTrue(sdl.SDL_GetGamepadButton(tracker.slots[0], 0))
            self.assertFalse(sdl.SDL_GetGamepadButton(tracker.slots[1], 0))

            # Removing P1 leaves P2 in slot 1 (never shifts to P1)
            tracker.on_removed(v1)
            sdl.SDL_DetachVirtualJoystick(v1)
            attached.remove(v1)
            self.assertEqual(tracker.slot_ids, [0, v2])

            # Reconnecting a pad fills lowest free slot (slot 0)
            v3 = attach(b'VPad3')
            tracker.on_added(v3)
            self.assertEqual(tracker.slot_ids, [v3, v2])

            # 3rd pad goes to extra without displacing P1/P2
            v4 = attach(b'VPad4')
            tracker.on_added(v4)
            self.assertEqual(tracker.slot_ids, [v3, v2])
            self.assertEqual(len(tracker.extra), 1)
        finally:
            tracker.close_all()
            for jid in attached:
                sdl.SDL_DetachVirtualJoystick(jid)
            sdl.SDL_Quit()


if __name__ == '__main__':
    unittest.main()
