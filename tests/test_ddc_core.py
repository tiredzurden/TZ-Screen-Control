"""Tests unitarios de los parsers y la lógica de color de ddc_core."""

import unittest
from unittest import mock

import ddc_core as core

DETECT_SAMPLE = """Display 1
   I2C bus:          /dev/i2c-10
   DRM connector:    card1-DP-2
   drm_connector_id: 507
   Monitor:          MSI:MSI G27CQ4 E2:
"""

DETECT_TWO = """Display 1
   I2C bus:          /dev/i2c-3
   DRM connector:    card0-HDMI-A-1
   Monitor:          DEL:DELL U2720Q:ABC123

Display 2
   I2C bus:          /dev/i2c-10
   DRM connector:    card1-DP-2
   Monitor:          MSI:MSI G27CQ4 E2:
"""

CAPS_SAMPLE = """Model: FALCON
MCCS version: 2.0
Commands:
   Op Code: 01 (VCP Request)
VCP Features:
   Feature: 10 (Brightness)
   Feature: 12 (Contrast)
   Feature: 14 (Select color preset)
      Values:
         01: sRGB
         04: 5000 K
         05: 6500 K
         0a: 11500 K
         0b: User 1
   Feature: 16 (Video gain: Red)
   Feature: 18 (Video gain: Green)
   Feature: 1A (Video gain: Blue)
   Feature: 60 (Input Source)
      Values:
         11: HDMI-1
         0f: DisplayPort-1
   Feature: D6 (Power mode)
      Values:
         01: DPM: On,  DPMS: Off
         02: DPM: Off, DPMS: Standby
"""

GETVCP_SAMPLE = """VCP 0C C 70 170
VCP 10 C 81 100
VCP 12 C 82 100
VCP 14 SNC x07
VCP 16 C 50 100
VCP 18 C 41 100
VCP 1A C 28 100
VCP 8A ERR
VCP 90 ERR
"""


class ParserTests(unittest.TestCase):
    def test_parse_detect_single(self):
        displays = core.parse_detect(DETECT_SAMPLE)
        self.assertEqual(len(displays), 1)
        mon = displays[0]
        self.assertEqual(mon["display"], 1)
        self.assertEqual(mon["bus"], "/dev/i2c-10")
        self.assertEqual(mon["connector"], "card1-DP-2")
        self.assertEqual(mon["mfg"], "MSI")
        self.assertEqual(mon["model"], "MSI G27CQ4 E2")
        self.assertIn("card1-DP-2", mon["key"])
        self.assertIn("MSI G27CQ4 E2", mon["label"])

    def test_parse_detect_multiple_and_serial(self):
        displays = core.parse_detect(DETECT_TWO)
        self.assertEqual([d["display"] for d in displays], [1, 2])
        self.assertEqual(displays[0]["key"], "DEL|DELL U2720Q|ABC123")
        self.assertEqual(displays[1]["key"], "MSI|MSI G27CQ4 E2|card1-DP-2")

    def test_parse_detect_empty(self):
        self.assertEqual(core.parse_detect(""), [])
        self.assertEqual(core.parse_detect("No displays found"), [])

    def test_parse_capabilities(self):
        caps = core.parse_capabilities(CAPS_SAMPLE)
        self.assertIn(preset := core.VCP_PRESET, caps)
        values = dict(caps[preset]["values"])
        self.assertEqual(values[0x05], "6500 K")
        self.assertEqual(values[0x0B], "User 1")
        self.assertEqual(caps[0x10]["name"], "Brightness")
        self.assertEqual(dict(caps[0x60]["values"])[0x0F], "DisplayPort-1")

    def test_parse_getvcp_and_err(self):
        vals = core.parse_getvcp(GETVCP_SAMPLE)
        self.assertEqual(vals[0x10], {"type": "C", "value": 81, "max": 100})
        self.assertEqual(vals[0x14], {"type": "SNC", "value": 7, "max": None})
        self.assertEqual(vals[0x1A]["value"], 28)
        self.assertNotIn(0x8A, vals)
        self.assertNotIn(0x90, vals)

    def test_find_user_presets_and_candidates(self):
        caps = core.parse_capabilities(CAPS_SAMPLE)
        self.assertEqual(core.find_user_presets(caps), [0x0B])
        candidates, user = core.user_preset_candidates(caps)
        self.assertEqual(user, [0x0B])
        self.assertEqual(candidates[:2], [0x0B, 0x0A])

    def test_find_user_presets_none(self):
        caps = {0x14: {"name": "Select color preset", "values": [(0x01, "sRGB"), (0x05, "6500 K")]}}
        self.assertEqual(core.find_user_presets(caps), [])
        candidates, user = core.user_preset_candidates(caps)
        self.assertEqual(user, [])
        self.assertEqual(candidates[:4], [0x0B, 0x0A, 0x0C, 0x0F])

    def test_max_of(self):
        vals = {0x10: {"value": 50, "max": 80}, 0x14: {"value": 5, "max": None}}
        self.assertEqual(core.max_of(vals, 0x10, 100), 80)
        self.assertEqual(core.max_of(vals, 0x14, 100), 100)
        self.assertEqual(core.max_of({}, 0x10, 100), 100)


class ColorTemperatureTests(unittest.TestCase):
    def test_neutral_roundtrip(self):
        for kelvin in (3000, 4000, 5000, 6500, 7500, 9000, 10000):
            gains = core.kelvin_to_gains(kelvin)
            self.assertEqual(core.gains_to_kelvin(*gains), kelvin)

    def test_known_gains(self):
        self.assertEqual(core.kelvin_to_gains(4000), (50, 41, 28))
        self.assertEqual(core.kelvin_to_gains(6500), (50, 50, 50))
        self.assertEqual(core.kelvin_to_gains(9000), (38, 45, 50))

    def test_scales_with_neutral_and_max(self):
        gains = core.kelvin_to_gains(4000, neutral=(100, 100, 100), maxs=(100, 100, 100))
        self.assertEqual(gains, (100, 82, 56))
        gains = core.kelvin_to_gains(4000, neutral=(120, 125, 130), maxs=(255, 255, 255))
        self.assertEqual(gains, (120, 102, 73))
        # Valores 0 se sustituyen por los neutros por defecto para evitar división por cero
        self.assertEqual(
            core.kelvin_to_gains(9000, neutral=(0, 0, 0), maxs=(0, 0, 0)),
            core.kelvin_to_gains(9000),
        )

    def test_clamping(self):
        self.assertEqual(core.kelvin_to_gains(1000), core.kelvin_to_gains(3000))
        self.assertEqual(core.kelvin_to_gains(20000), core.kelvin_to_gains(10000))


class HDRDetectionTests(unittest.TestCase):
    def test_detect_hdr_state_true(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=True):
            self.assertTrue(core.detect_hdr_state())

    def test_detect_hdr_state_false(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=False):
            self.assertFalse(core.detect_hdr_state())

    def test_detect_hdr_state_none(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=None):
            self.assertIsNone(core.detect_hdr_state())

    def test_hdr_session_capable_from_proc(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=True):
            self.assertTrue(core.hdr_session_capable())

    def test_hdr_session_capable_from_bus(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=None):
            with mock.patch.object(core, "_hdr_capable", return_value=True):
                self.assertTrue(core.hdr_session_capable())

    def test_hdr_session_capable_false(self):
        with mock.patch.object(core, "_hdr_from_proc", return_value=None):
            with mock.patch.object(core, "_hdr_capable", return_value=False):
                self.assertFalse(core.hdr_session_capable())


if __name__ == "__main__":
    unittest.main()
