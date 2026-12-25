"""The Global_Settings rows: what each packs to, and how it reads back."""

import os
import re
import struct
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# roundtrip_support also puts python/ on the path, for lib
from roundtrip_support import DEMO_CSV, FIRMWARE, FakePedal, SAMPLE_CSV, firmware_source, pack_csv  # noqa: E402
import lib.binaryUnpacker as unpacker  # noqa: E402
import lib.cmdBinaryPacker as cbp  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
import lib.configPacker as packer  # noqa: E402
from lib.configPacker import pack_config  # noqa: E402
import lib.flashLayout as layout  # noqa: E402


class BankSwitchTest(unittest.TestCase):
    """The Bank Down/Up switches send commands of their own (upstream issue 39)."""

    def test_demo_commands_round_trip(self):
        packed = packer.pack_config(read_config_csv(DEMO_CSV))
        table = unpacker.unpack_config(packed)[7]
        rows = {(r["Switch"], r["Press"]): r for _, r in table.iterrows()}
        self.assertEqual(len(rows), 4)
        expected = {("Down", "Short"): "81", ("Up", "Short"): "82",
                    ("Down", "Long"): "83", ("Up", "Long"): "84"}
        for key, number in expected.items():
            self.assertEqual(rows[key]["A_CommandType"], "CC", key)
            self.assertEqual(rows[key]["A_Number_(PC/CC/Note)"], number, key)
        # Long presses latch, short presses do not
        self.assertEqual(rows[("Down", "Short")]["A_Toggle_(CC/PB/Note)"], "N")
        self.assertEqual(rows[("Down", "Long")]["A_Toggle_(CC/PB/Note)"], "Y")
        # A second slot on the same list is kept
        self.assertEqual(rows[("Up", "Long")]["B_CommandType"], "PC")

    def test_section_is_optional(self):
        """A CSV written before the section existed still packs."""
        sections = read_config_csv(DEMO_CSV)
        del sections[packer.BANK_SWITCH_SECTION]
        packed = packer.pack_config(sections)
        self.assertEqual(len(packed), layout.CONFIG_SIZE)
        table = unpacker.unpack_config(packed)[7]
        for _, row in table.iterrows():
            self.assertEqual(row["A_CommandType"], "")

    def test_mode_round_trips(self):
        for text, expected in (("Bank", 0), ("Bank+MIDI", 1), ("MIDI only", 2), ("Page", 3), ("Page+MIDI", 4)):
            sections = read_config_csv(DEMO_CSV)
            g = sections["Global_Settings"]
            g.loc[g["Label"] == "Bank_Switch_Mode", "Value"] = text
            packed = packer.pack_config(sections)
            self.assertEqual(packed[15], expected, text)
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual(back["Bank_Switch_Mode"], text, text)

class BankSelectTest(unittest.TestCase):
    """A Program Change must only send Bank Select when one is configured.

    The firmware sends a Bank Select byte whenever its byte is below 0x80, so
    writing 0 for an empty field made every Program Change send an unwanted
    Bank Select LSB of 0, which changes bank on some devices.
    """

    @staticmethod
    def encode(bank_select, high_byte="N", number="7"):
        row = {f"A_{f}": "" for f in unpacker.CMD_FIELDS}
        row["A_CommandType"] = "PC"
        row["A_Channel_(PC/CC/Note/PB)"] = "1"
        row["A_Number_(PC/CC/Note)"] = number
        row["A_BankSelect_(PC)"] = bank_select
        row["A_BankSelectHighByte_(PC)"] = high_byte
        row["A_KeyMode_(Key)"] = ""
        return bytes(cbp.pack_row(pd.Series(row)))[:4]

    @staticmethod
    def sends_msb(packed):
        return packed[2] < 0x80

    @staticmethod
    def sends_lsb(packed):
        return packed[3] < 0x80

    def test_empty_sends_no_bank_select(self):
        for empty in ("", "  ", float("nan"), None):
            packed = self.encode(empty)
            self.assertFalse(self.sends_msb(packed), repr(empty))
            self.assertFalse(self.sends_lsb(packed), repr(empty))
            self.assertEqual(packed[1], 7, repr(empty))

    def test_zero_still_sends_bank_select_zero(self):
        """An explicit 0 is a real Bank Select and must survive."""
        packed = self.encode("0")
        self.assertFalse(self.sends_msb(packed))
        self.assertTrue(self.sends_lsb(packed))
        self.assertEqual(packed[3], 0)

    def test_low_byte_only(self):
        packed = self.encode("5")
        self.assertFalse(self.sends_msb(packed))
        self.assertTrue(self.sends_lsb(packed))
        self.assertEqual(packed[3], 5)

    def test_high_byte(self):
        packed = self.encode("1000", high_byte="Y")
        self.assertTrue(self.sends_msb(packed))
        self.assertTrue(self.sends_lsb(packed))
        self.assertEqual((packed[2] << 7) | (packed[3] & 0x7F), 1000)

    def test_round_trip(self):
        cases = [("", "N", ""), ("0", "N", "0"), ("5", "N", "5"), ("1000", "Y", "1000")]
        for value, high, expected in cases:
            decoded = unpacker.unpack_command(self.encode(value, high))
            self.assertEqual(decoded["BankSelect_(PC)"], expected, value)
            if expected:
                self.assertEqual(decoded["BankSelectHighByte_(PC)"], high, value)

    def test_demo_has_both_kinds(self):
        """The demo must keep covering a Program Change with and without one."""
        packed = packer.pack_config(read_config_csv(DEMO_CSV))
        with_bs = without_bs = 0
        regions = [(layout.COMMANDS_OFFSET, 256), (layout.LONG_PRESS_OFFSET, 256),
                   (layout.BANK_ENTER_OFFSET, 32), (layout.BANK_SWITCH_OFFSET, 4)]
        for start, count in regions:
            for i in range(count):
                for j in range(10):
                    o = start + i * layout.BUTTON_STRIDE + j * layout.CMD_SIZE
                    if packed[o] & 0xF0 == 0xC0:
                        if packed[o + 2] < 0x80 or packed[o + 3] < 0x80:
                            with_bs += 1
                        else:
                            without_bs += 1
        self.assertGreater(without_bs, 0, "no plain Program Change in the demo")
        self.assertGreater(with_bs, 0, "no Program Change with Bank Select in the demo")

class SleepTest(unittest.TestCase):
    """Idle sleep timeout, the first setting in the widened global area."""

    def pack_with(self, value):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Sleep_After_Min", "Value"] = value
        return packer.pack_config(sections)

    def test_round_trip(self):
        for text, expected in (("0", 0), ("1", 1), ("10", 10), ("60", 60)):
            packed = self.pack_with(text)
            self.assertEqual(packed[32], expected, text)
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual(back["Sleep_After_Min"], text, text)

    def test_out_of_range_is_clamped(self):
        self.assertEqual(self.pack_with("250")[32], 60)
        self.assertEqual(self.pack_with("-5")[32], 0)

    def test_missing_setting_means_off(self):
        """A configuration written before 0.18 has no such row."""
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[g["Label"] != "Sleep_After_Min"]
        packed = packer.pack_config(sections)
        self.assertEqual(packed[32], 0)
        self.assertEqual(len(packed), layout.CONFIG_SIZE)

    def test_name_still_fits_before_it(self):
        """Widening the area must not disturb ConfigName at 16..31."""
        packed = packer.pack_config(read_config_csv(DEMO_CSV))
        self.assertEqual(packed[16:32].decode("ascii").strip(), "DEMO ALL")

class SetlistTest(unittest.TestCase):
    """Bank Up/Down order when Setlist_Mode is on."""

    def packed_setlist(self, sections):
        packed = packer.pack_config(sections)
        start = layout.SETLIST_OFFSET
        return packed, list(packed[start:start + layout.SETLIST_MAX])

    def test_demo_order_round_trips(self):
        packed, raw = self.packed_setlist(read_config_csv(DEMO_CSV))
        expected = [0, 12, 15, 13, 14, 18, 16, 17, 19, 20]
        self.assertEqual(raw[:len(expected)], expected)
        self.assertEqual(raw[len(expected):], [0xFF] * (32 - len(expected)))
        self.assertEqual(packed[33], 2)     # with Setlist_Display on
        back = unpacker.unpack_config(packed)
        self.assertEqual([int(b) for b in back[8]["Bank_Number"]], expected)
        self.assertEqual(back[0].set_index("Label")["Value"]["Setlist_Mode"], "Y")

    def test_missing_section_is_empty(self):
        sections = read_config_csv(DEMO_CSV)
        del sections[packer.SETLIST_SECTION]
        packed, raw = self.packed_setlist(sections)
        self.assertEqual(raw, [0xFF] * 32)
        self.assertEqual(len(unpacker.unpack_config(packed)[8]), 0)

    def test_order_follows_position_not_row_order(self):
        sections = read_config_csv(DEMO_CSV)
        sections[packer.SETLIST_SECTION] = pd.DataFrame(
            [{"Position": "3", "Bank_Number": "7"},
             {"Position": "1", "Bank_Number": "5"},
             {"Position": "2", "Bank_Number": "6"}])
        _, raw = self.packed_setlist(sections)
        self.assertEqual(raw[:4], [5, 6, 7, 0xFF])

    def test_invalid_banks_dropped_and_length_capped(self):
        sections = read_config_csv(DEMO_CSV)
        rows = [{"Position": str(i), "Bank_Number": str(i % 40)} for i in range(1, 60)]
        rows.append({"Position": "0", "Bank_Number": "nonsense"})
        sections[packer.SETLIST_SECTION] = pd.DataFrame(rows)
        _, raw = self.packed_setlist(sections)
        self.assertTrue(all(b < 32 for b in raw))
        self.assertEqual(len(raw), 32)

    def test_mode_off_byte(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Setlist_Mode", "Value"] = "N"
        self.assertEqual(packer.pack_config(sections)[33], 0)

    def pack_modes(self, mode, shown):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Setlist_Mode", "Value"] = mode
        if shown is None:
            sections["Global_Settings"] = g[g["Label"] != "Setlist_Display"]
        else:
            g.loc[g["Label"] == "Setlist_Display", "Value"] = shown
        return packer.pack_config(sections)

    def test_display_round_trips(self):
        for mode, shown, byte in (("Y", "Y", 2), ("Y", "N", 1), ("N", "N", 0)):
            packed = self.pack_modes(mode, shown)
            self.assertEqual(packed[33], byte, (mode, shown))
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual((back["Setlist_Mode"], back["Setlist_Display"]), (mode, shown))

    def test_display_needs_the_setlist(self):
        """Showing the place means nothing when Bank Up/Down do not follow it."""
        self.assertEqual(self.pack_modes("N", "Y")[33], 0)

    def test_display_missing_means_off(self):
        """A CSV from before 0.94 keeps the setlist as it was."""
        self.assertEqual(self.pack_modes("Y", None)[33], 1)

class SetlistCompatibilityTest(unittest.TestCase):
    """A configuration flashed by 0.18 tools must read as setlist off and empty.

    Flashing erases every configuration page and writes only what the tool
    packed, so the bytes past a 0.18 configuration are left at 0xFF, and byte
    33 was packed as 0.
    """

    def test_018_image_reads_setlist_off(self):
        image = bytearray(packer.pack_config(read_config_csv(DEMO_CSV)))
        old_size = layout.SETLIST_OFFSET          # 0.18 ended where the setlist starts
        image[33] = 0                               # 0.18 always packed zero here
        image[old_size:] = b"\xff" * (len(image) - old_size)
        frames = unpacker.unpack_config(bytes(image))
        self.assertEqual(frames[0].set_index("Label")["Value"]["Setlist_Mode"], "N")
        self.assertEqual(len(frames[8]), 0)

class ClockFollowTest(unittest.TestCase):
    """Global byte 34: adopt the tempo of MIDI clock arriving over USB."""

    def pack_with(self, value):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Clock_Follow", "Value"] = value
        return packer.pack_config(sections)

    def test_round_trip(self):
        for text, byte in (("Y", 1), ("N", 0)):
            packed = self.pack_with(text)
            self.assertEqual(packed[34], byte, text)
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual(back["Clock_Follow"], text)

    def test_missing_setting_means_off(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[g["Label"] != "Clock_Follow"]
        self.assertEqual(packer.pack_config(sections)[34], 0)

    def test_neighbours_untouched(self):
        """The new byte must not disturb the settings either side of it."""
        packed = self.pack_with("Y")
        self.assertEqual(packed[33], 2)     # Setlist_Mode and Setlist_Display in the demo
        self.assertEqual(packed[32], 15)    # Sleep_After_Min in the demo

class LedFeedbackTest(unittest.TestCase):
    """Global byte 35: incoming CC and notes set the toggle buttons that send them."""

    def pack_with(self, value):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "LED_Feedback", "Value"] = value
        g.loc[g["Label"] == "Link_Toggles", "Value"] = "N"
        return packer.pack_config(sections)

    def test_round_trip(self):
        for text, byte in (("Y", 1), ("N", 0)):
            packed = self.pack_with(text)
            self.assertEqual(packed[35] & 0x0F, byte, text)
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual(back["LED_Feedback"], text)

    def test_missing_setting_means_off(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[g["Label"] != "LED_Feedback"]
        self.assertEqual(packer.pack_config(sections)[35] & 0x01, 0)

    def test_erased_byte_reads_off(self):
        """Configurations written before 0.25 may hold 0 or erased flash here."""
        image = bytearray(self.pack_with("N"))
        for old in (0x00, 0xFF):
            image[35] = old
            back = unpacker.unpack_config(bytes(image))[0].set_index("Label")["Value"]
            self.assertEqual(back["LED_Feedback"], "N")

    def test_neighbours_untouched(self):
        packed = self.pack_with("Y")
        self.assertEqual(packed[34], 1)     # Clock_Follow in the demo
        self.assertEqual(packed[36], 30)    # Double_Press_ms in the demo
        self.assertEqual(packed[37], 1)     # the demo stores double press commands
        self.assertEqual(packed[38], 1)     # Remote_Mode CC in the demo

class LinkTogglesTest(unittest.TestCase):
    """Bit 1 of global byte 35, beside LED_Feedback in bit 0: what a toggle
    sends sets the other toggles sending the same CC or note (firmware 0.77)."""

    def pack_with(self, feedback, link):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "LED_Feedback", "Value"] = feedback
        g.loc[g["Label"] == "Link_Toggles", "Value"] = link
        return packer.pack_config(sections)

    def test_both_bits_round_trip(self):
        for feedback, link, byte in (("N", "N", 0), ("Y", "N", 1), ("N", "Y", 2), ("Y", "Y", 3)):
            packed = self.pack_with(feedback, link)
            self.assertEqual(packed[35] & 0x0F, byte, (feedback, link))
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual((back["LED_Feedback"], back["Link_Toggles"]), (feedback, link))

    def test_missing_setting_means_off(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[g["Label"] != "Link_Toggles"]
        self.assertEqual(packer.pack_config(sections)[35] & 0x0F, 1)   # LED_Feedback alone

    def test_erased_byte_reads_off(self):
        image = bytearray(self.pack_with("N", "N"))
        image[35] = 0xFF
        back = unpacker.unpack_config(bytes(image))[0].set_index("Label")["Value"]
        self.assertEqual((back["LED_Feedback"], back["Link_Toggles"]), ("N", "N"))

    def test_bits_match_firmware(self):
        import re
        from lib import settingsBinaryPacker as sbp
        defines = open(os.path.join(FIRMWARE, "Core", "Inc", "midi_defines.h")).read()
        for name, value in (("LED_FEEDBACK_HOST", sbp.LED_FEEDBACK_HOST),
                            ("LED_FEEDBACK_LINK", sbp.LED_FEEDBACK_LINK)):
            m = re.search(r"#define\s+%s\s+\((0x[0-9A-Fa-f]+)\)" % name, defines)
            self.assertIsNotNone(m, name)
            self.assertEqual(int(m.group(1), 16), value, name)

    def test_on_pedal_editor_keeps_the_other_bit(self):
        """Both are S_FLAG entries on the same byte, so saving one keeps the other."""
        editor = open(os.path.join(FIRMWARE, "Core", "Src", "editor.c")).read()
        self.assertRegex(editor, r'"LEDFEEDB",\s*GLOBAL_SETTINGS_LED_FEEDBACK,\s*S_FLAG,\s*LED_FEEDBACK_HOST')
        self.assertRegex(editor, r'"LINKTOGL",\s*GLOBAL_SETTINGS_LED_FEEDBACK,\s*S_FLAG,\s*LED_FEEDBACK_LINK')

class RemotePressTest(unittest.TestCase):
    """Global bytes 38-40: CC or notes from USB press the switches."""

    def pack_with(self, **values):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        for label, value in values.items():
            g.loc[g["Label"] == label, "Value"] = value
        return packer.pack_config(sections)

    def decoded(self, packed):
        return unpacker.unpack_config(packed)[0].set_index("Label")["Value"]

    def test_demo(self):
        packed = packer.pack_config(read_config_csv(DEMO_CSV))
        self.assertEqual(list(packed[38:41]), [1, 16, 102])

    def test_round_trip(self):
        for mode, byte in (("Off", 0), ("CC", 1), ("Note", 2)):
            for channel, ch_byte in (("Any", 0), ("1", 1), ("16", 16)):
                packed = self.pack_with(Remote_Mode=mode, Remote_Channel=channel, Remote_First="36")
                self.assertEqual(list(packed[38:41]), [byte, ch_byte, 36], (mode, channel))
                back = self.decoded(packed)
                self.assertEqual((back["Remote_Mode"], back["Remote_Channel"], back["Remote_First"]),
                                 (mode, channel, "36"))

    def test_spellings(self):
        for text, byte in (("off", 0), ("cc", 1), ("note", 2), ("Notes", 2), ("", 0)):
            self.assertEqual(self.pack_with(Remote_Mode=text)[38], byte, text)

    def test_bad_mode_rejected(self):
        with self.assertRaises(ValueError):
            self.pack_with(Remote_Mode="PC")

    def test_first_leaves_room_for_ten(self):
        self.assertEqual(self.pack_with(Remote_First="127")[40], 118)
        self.assertEqual(self.pack_with(Remote_First="-3")[40], 0)

    def test_missing_settings_mean_off(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[~g["Label"].str.startswith("Remote_")]
        self.assertEqual(list(packer.pack_config(sections)[38:41]), [0, 0, 102])

    def test_older_images_read_off(self):
        """Configurations written before 0.45 hold 0 here, or erased flash."""
        image = bytearray(self.pack_with(Remote_Mode="CC"))
        for old in (0x00, 0xFF):
            image[38] = image[39] = image[40] = old
            back = self.decoded(bytes(image))
            self.assertEqual(back["Remote_Mode"], "Off")
            self.assertEqual(back["Remote_Channel"], "Any")

class UsbPortsTest(unittest.TestCase):
    """USB_Ports, bit 1 of global byte 6 beside USB_MIDI_Thru in bit 0: the
    pedal as three USB MIDI ports (firmware 1.04)."""

    def pack_with(self, ports, thru="Y"):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "USB_Ports", "Value"] = ports
        g.loc[g["Label"] == "USB_MIDI_Thru", "Value"] = thru
        return packer.pack_config(sections)

    def test_round_trip_beside_the_thru(self):
        for ports, thru, byte in (("1", "Y", 1), ("3", "Y", 3), ("3", "N", 2), ("1", "N", 0), ("", "N", 0)):
            packed = self.pack_with(ports, thru)
            self.assertEqual(packed[6] & 3, byte, (ports, thru))
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual((back["USB_Ports"], back["USB_MIDI_Thru"]), (ports or "1", thru))

    def test_bad_values_and_erased_byte(self):
        for text in ("2", "4", "three"):
            with self.assertRaises(ValueError, msg=text):
                self.pack_with(text)
        packed = bytearray(self.pack_with("3"))
        packed[6] = 0xFF
        back = unpacker.unpack_config(bytes(packed))[0].set_index("Label")["Value"]
        self.assertEqual((back["USB_Ports"], back["USB_MIDI_Thru"]), ("1", "N"))

    def test_bits_match_firmware(self):
        from lib import settingsBinaryPacker as sbp
        text = open(os.path.join(FIRMWARE, "Core", "Inc", "midi_defines.h")).read()
        self.assertIn("#define USB_THRU_ON		(0x%02X)" % sbp.USB_THRU_ON, text)
        self.assertIn("#define USB_THREE_PORTS		(0x%02X)" % sbp.USB_THREE_PORTS, text)

    def test_skip_same_pc_bit(self):
        """Skip_Same_PC (1.27), bit 2 of the same byte."""
        from lib import settingsBinaryPacker as sbp
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g = g[g["Label"] != "Skip_Same_PC"]
        for value, bit in (("Y", 4), ("N", 0)):
            sections["Global_Settings"] = pd.concat(
                [g, pd.DataFrame([{"Label": "Skip_Same_PC", "Value": value}])], ignore_index=True)
            packed = packer.pack_config(sections)
            self.assertEqual(packed[6] & 4, bit)
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual(back["Skip_Same_PC"], value)
        packed = bytearray(packed)
        packed[6] = 0xFF
        self.assertEqual(unpacker.unpack_config(bytes(packed))[0].set_index("Label")["Value"]["Skip_Same_PC"], "N")
        text = open(os.path.join(FIRMWARE, "Core", "Inc", "midi_defines.h")).read()
        self.assertIn("#define PC_SKIP_SAME		(0x%02X)" % sbp.PC_SKIP_SAME, text)

    def test_tools_pick_the_config_port_never_din(self):
        from lib import midiDevice as md
        mac = ["IAC Driver Bus 1", "MIDI Commander Custom Pedal", "MIDI Commander Custom DIN",
               "MIDI Commander Custom Config"]
        self.assertEqual(md._pedal_ports(mac), ["MIDI Commander Custom Config", "MIDI Commander Custom Pedal"])
        windows = ["MIDI Commander Custom", "MIDIOUT2 (MIDI Commander Custom)", "MIDIOUT3 (MIDI Commander Custom)"]
        self.assertEqual(md._pedal_ports(windows), ["MIDIOUT3 (MIDI Commander Custom)", "MIDI Commander Custom"])
        linux = ["MIDI Commander Custom:MIDI Commander Custom MIDI 1 20:0",
                 "MIDI Commander Custom:MIDI Commander Custom MIDI 2 20:1",
                 "MIDI Commander Custom:MIDI Commander Custom MIDI 3 20:2"]
        self.assertEqual(md._pedal_ports(linux), [linux[2], linux[0]])
        self.assertEqual(md._pedal_ports(["MIDI Commander Custom"]), ["MIDI Commander Custom"])
        # Only the pedal's own name: another STM32 MIDI device is not the pedal
        self.assertEqual(md._pedal_ports(["STM32 Virtual ComPort", "MIDI Commander"]), [])

    def test_output_of_the_port_the_input_opened(self):
        from unittest import mock

        from lib import midiDevice as md

        class Port:
            def __init__(self, name):
                self.name = name

            def poll(self):
                return None

            def close(self):
                pass

        def open_input(name):
            if "MIDIIN3" in name:
                raise OSError("in use")     # the Config port, taken by another program
            return Port(name)

        inputs = ["MIDIIN3 (MIDI Commander Custom)", "MIDI Commander Custom"]
        outputs = ["MIDIOUT3 (MIDI Commander Custom)", "MIDI Commander Custom"]
        with mock.patch.object(md, "find_port_names", return_value=(inputs, outputs)), \
                mock.patch.object(md.mido, "open_input", open_input), \
                mock.patch.object(md.mido, "open_output", Port):
            with md.MidiCommander() as dev:
                self.assertEqual((dev.inport.name, dev.outport.name),
                                 ("MIDI Commander Custom", "MIDI Commander Custom"))

class GlobalDefaultsTest(unittest.TestCase):
    """A Global_Settings row left out packs and reads back as its default, the
    one the configurator fills in."""

    def test_missing_rows_read_back_as_the_defaults(self):
        sections = dict(read_config_csv(DEMO_CSV))
        sections["Global_Settings"] = pd.DataFrame([{"Label": "ConfigName", "Value": "BARE"}])
        back = unpacker.unpack_config(pack_config(sections))[0].set_index("Label")["Value"]
        for label, value in layout.GLOBAL_DEFAULTS.items():
            self.assertEqual(back[label], value, label)
        self.assertEqual(set(back.index) - {"ConfigName"}, set(layout.GLOBAL_DEFAULTS))


class BeatCounterTest(unittest.TestCase):
    """Beat_Counter, bits 4-7 of global byte 35: bar.beat on the display in
    bars of that many beats, 0 = off (firmware 0.88)."""

    def pack_with(self, value):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Beat_Counter", "Value"] = value
        return packer.pack_config(sections)

    def test_demo_counts_in_four(self):
        packed = packer.pack_config(read_config_csv(DEMO_CSV))
        self.assertEqual(packed[35] >> 4, 4)
        back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
        self.assertEqual(back["Beat_Counter"], "4")

    def test_round_trip_beside_the_other_bits(self):
        for text, beats, shown in (("Off", 0, "Off"), ("", 0, "Off"), ("0", 0, "Off"), ("N", 0, "Off"),
                                   ("1", 1, "1"), ("3", 3, "3"), ("7", 7, "7"), ("15", 15, "15")):
            packed = self.pack_with(text)
            self.assertEqual(packed[35], (beats << 4) | 3, text)   # the demo's LED_Feedback and Link_Toggles
            back = unpacker.unpack_config(packed)[0].set_index("Label")["Value"]
            self.assertEqual((back["Beat_Counter"], back["LED_Feedback"], back["Link_Toggles"]),
                             (shown, "Y", "Y"), text)

    def test_bad_values(self):
        for text in ("16", "-1", "four", "4.5x"):
            with self.assertRaises(ValueError, msg=text):
                self.pack_with(text)

    def test_missing_setting_and_erased_byte_read_off(self):
        sections = read_config_csv(DEMO_CSV)
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[g["Label"] != "Beat_Counter"]
        packed = bytearray(packer.pack_config(sections))
        self.assertEqual(packed[35] >> 4, 0)
        packed[35] = 0xFF
        back = unpacker.unpack_config(bytes(packed))[0].set_index("Label")["Value"]
        self.assertEqual(back["Beat_Counter"], "Off")

    def test_bits_match_firmware(self):
        from lib import settingsBinaryPacker as sbp
        text = open(os.path.join(FIRMWARE, "Core", "Inc", "midi_defines.h")).read()
        self.assertIn("#define BEAT_COUNTER_MASK	(0xF0)", text)
        self.assertIn("#define BEAT_COUNTER_SHIFT	(%d)" % sbp.BEAT_COUNTER_SHIFT, text)
        editor = open(os.path.join(FIRMWARE, "Core", "Src", "editor.c")).read()
        self.assertRegex(editor, r'"BARBEATS",\s*GLOBAL_SETTINGS_LED_FEEDBACK,\s*S_FLAG,\s*BEAT_COUNTER_MASK,\s*%d'
                         % sbp.BEAT_COUNTER_MAX)

class BootBannerTest(unittest.TestCase):
    """The configuration's name crossing the display at power on (0.62)."""

    def source(self, *name):
        return firmware_source(*name)

    def with_banner(self, value):
        sections = read_config_csv(DEMO_CSV)
        df = sections["Global_Settings"].copy()
        where = df.index[df["Label"] == "Boot_Banner"][0]
        df.at[where, "Value"] = value
        return pack_config({**sections, "Global_Settings": df})

    def test_byte_matches_firmware(self):
        import re

        from lib import settingsBinaryPacker as sbp

        m = re.search(r"#define\s+GLOBAL_SETTINGS_BANNER\s+\((\d+)\)", self.source("Inc", "midi_defines.h"))
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), sbp.GLOBAL_SETTINGS_BANNER)
        # The firmware takes the speed from the low two bits, none from erased flash
        self.assertIn("uint8_t speed = (v == 0xFF) ? 0 : (v & BANNER_SPEED_MASK);", self.source("Src", "display.c"))
        self.assertRegex(self.source("Inc", "midi_defines.h"), r"#define BANNER_SPEED_MASK\s+\(0x03\)")
        self.assertEqual(sorted(sbp.BANNER_SPEEDS.values()), [0, 1, 2, 3])

    def test_speeds(self):
        for value, byte, back in (("Off", 0, "Off"), ("slow", 1, "Slow"), ("Normal", 2, "Normal"),
                                  ("FAST", 3, "Fast"), ("", 0, "Off")):
            packed = self.with_banner(value)
            self.assertEqual(packed[46] & 0x07, byte, value)     # the demo's MIDI_Monitor above
            got = unpacker.unpack_global_settings(packed)
            self.assertEqual(got[got["Label"] == "Boot_Banner"]["Value"].iloc[0], back, value)

    def test_unknown_speed_is_refused(self):
        with self.assertRaises(ValueError):
            self.with_banner("Quick")

    def test_older_configurations_have_none(self):
        # No Boot_Banner row, and erased flash: the fixed boot screen as before
        self.assertEqual(pack_csv(SAMPLE_CSV)[46], 0)
        blank = unpacker.unpack_global_settings(b"\xff" * layout.CONFIG_SIZE)
        self.assertEqual(blank[blank["Label"] == "Boot_Banner"]["Value"].iloc[0], "Off")

    def test_demo_shows_it(self):
        self.assertEqual(pack_csv(DEMO_CSV)[46], 0x0A)       # Normal, and MIDI_Monitor Mark

class GigViewTest(unittest.TestCase):
    """The gig view from power on, Gig_View, in the banner's byte (1.32)."""

    def with_settings(self, **values):
        sections = read_config_csv(DEMO_CSV)
        df = sections["Global_Settings"].copy()
        for label, value in values.items():
            df.at[df.index[df["Label"] == label][0], "Value"] = value
        return pack_config({**sections, "Global_Settings": df})

    def value(self, packed, label):
        got = unpacker.unpack_global_settings(packed)
        return got[got["Label"] == label]["Value"].iloc[0]

    def test_with_the_banner(self):
        for gig, banner, byte in (("Y", "Normal", 0x06), ("N", "Normal", 0x02), ("Y", "Off", 0x04), ("yes", "Fast", 0x07)):
            packed = self.with_settings(Gig_View=gig, Boot_Banner=banner)
            self.assertEqual(packed[46] & 0x07, byte, (gig, banner))
            self.assertEqual(self.value(packed, "Gig_View"), "Y" if gig != "N" else "N")
            self.assertEqual(self.value(packed, "Boot_Banner"), banner)

    def test_off_without_it(self):
        self.assertEqual(pack_csv(SAMPLE_CSV)[46], 0)
        self.assertEqual(self.value(b"\xff" * layout.CONFIG_SIZE, "Gig_View"), "N")
        self.assertEqual(self.value(pack_csv(DEMO_CSV), "Gig_View"), "N")

    def test_firmware(self):
        from lib import settingsBinaryPacker as sbp
        defines = firmware_source("Inc", "midi_defines.h")
        m = re.search(r"#define GIG_VIEW_ON\s+\((0x[0-9A-F]+)\)", defines)
        self.assertEqual(int(m.group(1), 16), sbp.GIG_VIEW_ON)
        display = firmware_source("Src", "display.c")
        self.assertIn("gig_on = v != 0xFF && (v & GIG_VIEW_ON);", display)


class MidiMonitorTest(GigViewTest):
    """What the display shows of MIDI, MIDI_Monitor, in bits 3-4 of the banner's byte (1.35)."""

    def test_with_the_banner(self):
        for monitor, byte, back in (("Off", 0x06, "Off"), ("mark", 0x0E, "Mark"), ("In", 0x16, "In"),
                                    ("ALL", 0x1E, "All"), ("", 0x06, "Off")):
            packed = self.with_settings(MIDI_Monitor=monitor, Gig_View="Y", Boot_Banner="Normal")
            self.assertEqual(packed[46], byte, monitor)
            self.assertEqual(self.value(packed, "MIDI_Monitor"), back)
            self.assertEqual(self.value(packed, "Gig_View"), "Y")
            self.assertEqual(self.value(packed, "Boot_Banner"), "Normal")
        with self.assertRaisesRegex(ValueError, "MIDI_Monitor must be Off, Mark, In or All, not 'Loud'"):
            self.with_settings(MIDI_Monitor="Loud")

    def test_off_without_it(self):
        self.assertEqual(self.value(b"\xff" * layout.CONFIG_SIZE, "MIDI_Monitor"), "Off")
        self.assertEqual(self.value(pack_csv(SAMPLE_CSV), "MIDI_Monitor"), "Off")
        self.assertEqual(self.value(pack_csv(DEMO_CSV), "MIDI_Monitor"), "Mark")

    def test_firmware(self):
        from lib import settingsBinaryPacker as sbp
        defines = firmware_source("Inc", "midi_defines.h")
        self.assertRegex(defines, rf"#define MIDI_MONITOR_SHIFT\s+\({sbp.MIDI_MONITOR_SHIFT}\)")
        self.assertRegex(defines, r"#define MIDI_MONITOR_MASK\s+\(0x18\)")
        for name, value in sbp.MIDI_MONITORS.items():
            self.assertRegex(defines, rf"#define MONITOR_{name}\s+\({value}\)")


class SilentWakeTest(GigViewTest):
    """The press that wakes the pedal only wakes it, Silent_Wake, in bit 5 of the banner's byte (1.43)."""

    def test_with_the_banner(self):
        for silent, byte in (("Y", 0x2E), ("yes", 0x2E), ("N", 0x0E), ("", 0x0E)):
            packed = self.with_settings(Silent_Wake=silent, MIDI_Monitor="Mark", Gig_View="Y", Boot_Banner="Normal")
            self.assertEqual(packed[46], byte, silent)
            self.assertEqual(self.value(packed, "Silent_Wake"), "Y" if byte & 0x20 else "N")
            self.assertEqual(self.value(packed, "MIDI_Monitor"), "Mark")
            self.assertEqual(self.value(packed, "Gig_View"), "Y")

    def test_off_without_it(self):
        self.assertEqual(self.value(b"\xff" * layout.CONFIG_SIZE, "Silent_Wake"), "N")
        self.assertEqual(self.value(pack_csv(SAMPLE_CSV), "Silent_Wake"), "N")
        self.assertEqual(self.value(pack_csv(DEMO_CSV), "Silent_Wake"), "N")

    def test_firmware(self):
        from lib import settingsBinaryPacker as sbp
        defines = firmware_source("Inc", "midi_defines.h")
        m = re.search(r"#define SILENT_WAKE\s+\((0x[0-9A-F]+)\)", defines)
        self.assertEqual(int(m.group(1), 16), sbp.SILENT_WAKE)
        router = firmware_source("Src", "switch_router.c")
        self.assertIn("bool eat = sleep_is_asleep() && v != 0xFF && (v & SILENT_WAKE);", router)


class BankPreviewTest(unittest.TestCase):
    """Bank Up / Down only show a bank until a button confirms it (0.66)."""

    def source(self, *name):
        return firmware_source(*name)

    def with_preview(self, value):
        sections = read_config_csv(DEMO_CSV)
        df = sections["Global_Settings"].copy()
        where = df.index[df["Label"] == "Bank_Preview"][0]
        df.at[where, "Value"] = value
        return pack_config({**sections, "Global_Settings": df})

    def test_byte_matches_firmware(self):
        import re

        from lib import settingsBinaryPacker as sbp

        defines = self.source("Inc", "midi_defines.h")
        m = re.search(r"#define\s+GLOBAL_SETTINGS_BANK_PREVIEW\s+\((\d+)\)", defines)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), sbp.GLOBAL_SETTINGS_BANK_PREVIEW)
        m = re.search(r"#define\s+BANK_PREVIEW_MAX_S\s+\((\d+)\)", defines)
        self.assertEqual(int(m.group(1)), sbp.BANK_PREVIEW_MAX_S)
        # The last byte of the global block
        self.assertEqual(sbp.GLOBAL_SETTINGS_BANK_PREVIEW, 47)

    def test_seconds(self):
        for value, byte, back in (("0", 0, "0"), ("Off", 0, "0"), ("", 0, "0"), ("1", 1, "1"),
                                  ("5", 5, "5"), ("60", 60, "60")):
            packed = self.with_preview(value)
            self.assertEqual(packed[47], byte, value)
            got = unpacker.unpack_global_settings(packed)
            self.assertEqual(got[got["Label"] == "Bank_Preview"]["Value"].iloc[0], back, value)

    def test_out_of_range_is_refused(self):
        for value in ("61", "-1", "soon"):
            with self.assertRaises(ValueError, msg=value):
                self.with_preview(value)

    def test_older_configurations_have_none(self):
        self.assertEqual(pack_csv(SAMPLE_CSV)[47], 0)
        blank = unpacker.unpack_global_settings(b"\xff" * layout.CONFIG_SIZE)
        self.assertEqual(blank[blank["Label"] == "Bank_Preview"]["Value"].iloc[0], "0")

    def test_demo_leaves_it_off(self):
        # The stress and latency tests time Bank Up on the demo
        self.assertEqual(pack_csv(DEMO_CSV)[47], 0)

    def test_state_reports_it(self):
        from lib.midiDevice import parse_state

        self.assertIsNone(parse_state([0] * 62)["preview"])           # before firmware 0.66
        self.assertIsNone(parse_state([0] * 62 + [0x7F])["preview"])  # none
        self.assertEqual(parse_state([0] * 62 + [5])["preview"], 5)

class BankSwitchLabelTest(unittest.TestCase):
    """Labels for Bank Down and Bank Up, shown with Bank_Switch_Mode at MIDI only (1.08)."""

    def source(self, *name):
        return firmware_source(*name)

    def sections(self, labels, csv=None):
        sections = dict(read_config_csv(csv or SAMPLE_CSV))
        df = packer.empty_bank_switch_settings()
        for (switch, press), text in labels.items():
            df.loc[(df["Switch"] == switch) & (df["Press"] == press), "Label"] = text
        sections[packer.BANK_SWITCH_SECTION] = df
        return sections

    def test_layout_agrees(self):
        """After the long press labels, 16 bytes, in both the tools and the firmware."""
        header = self.source("Inc", "flash_midi_settings.h")
        self.assertIn("#define EXT2_BANK_SW_LABELS_OFF	(EXT2_LONG_LABELS_OFF + CFG_BUTTONS * BUTTON_LABEL_LEN)", header)
        self.assertIn("#define EXT2_BANK_SW_LABELS_SIZE	(16)", header)
        self.assertEqual(layout.EXT2_BANK_SWITCH_LABELS_SIZE, 16)
        self.assertEqual(layout.EXT2_PRESET_NAMES_OFFSET, layout.EXT2_BANK_SWITCH_LABELS_OFFSET + 16)
        self.assertEqual(layout.EXT2_SIZE % 16, 0)        # the tools move it 16 bytes at a time
        self.assertEqual(packer.BANK_SWITCH_LABELED, ["Down", "Up"])

    def test_round_trip(self):
        image = packer.pack_flash_image(self.sections({("Down", "Short"): "PREV", ("Up", "Short"): "nxt"}))
        ext = image[layout.EXT2_OFFSET:]
        self.assertEqual(ext[:4], b"EXT2")             # the labels alone write the area
        self.assertEqual(ext[layout.EXT2_BANK_SWITCH_LABELS_OFFSET:layout.EXT2_PRESET_NAMES_OFFSET],
                         b"PREVnxt " + b"\xff" * 8)
        back = unpacker.unpack_bank_switch_settings(image).set_index(["Switch", "Press"])["Label"]
        self.assertEqual(back.to_dict(), {("Down", "Short"): "PREV", ("Down", "Long"): "",
                                          ("Up", "Short"): "nxt", ("Up", "Long"): ""})

    def test_one_label(self):
        image = packer.pack_flash_image(self.sections({("Up", "Short"): "NEXT"}))
        labels = image[layout.EXT2_OFFSET + layout.EXT2_BANK_SWITCH_LABELS_OFFSET:]
        self.assertEqual(labels[:8], b"    NEXT")         # spaces are no label to the firmware

    def test_no_labels_no_area(self):
        self.assertIsNone(packer.pack_ext2(self.sections({})))
        sections = dict(read_config_csv(SAMPLE_CSV))
        sections.pop(packer.BANK_SWITCH_SECTION, None)
        self.assertIsNone(packer.pack_ext2(sections))
        # a CSV written before 1.08 has no Label column
        df = packer.empty_bank_switch_settings().drop(columns=["Label"])
        sections[packer.BANK_SWITCH_SECTION] = df
        self.assertIsNone(packer.pack_ext2(sections))

    def test_long_press_row_has_none(self):
        """The screen shows one label a switch: a long press row's would be lost."""
        with self.assertRaises(ValueError) as caught:
            packer.pack_flash_image(self.sections({("Down", "Long"): "JUMP"}))
        self.assertIn("Down Long", str(caught.exception))

    def test_csv_round_trip(self):
        import tempfile

        from lib.configCsv import write_config_csv

        sections = self.sections({("Down", "Short"): "PREV", ("Up", "Short"): "NEXT"}, DEMO_CSV)
        image = packer.pack_flash_image(sections)
        frames = unpacker.unpack_config(image)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "back.csv")
            write_config_csv(out, frames[0], frames[1], frames[2], df_long_press=frames[3],
                             df_expression=frames[4], df_bank_enter=frames[5], df_sysex=frames[6],
                             df_bank_switch=frames[7], df_setlist=frames[8])
            again = read_config_csv(out)
        labels = slice(layout.EXT2_BANK_SWITCH_LABELS_OFFSET, layout.EXT2_PRESET_NAMES_OFFSET)
        self.assertEqual(packer.pack_flash_image(again)[layout.EXT2_OFFSET:][labels],
                         image[layout.EXT2_OFFSET:][labels])

    def hold_sections(self, held, labels=None):
        sections = self.sections(labels or {})
        df = sections[packer.BANK_SWITCH_SECTION]
        for switch in held:
            df.loc[(df["Switch"] == switch) & (df["Press"] == "Short"), "Momentary_Hold"] = "Y"
        return sections

    def hold_byte(self, image):
        return image[layout.EXT2_OFFSET + layout.EXT2_BANK_SWITCH_LABELS_OFFSET + layout.BANK_SWITCH_HOLD_BYTE]

    def test_momentary_hold_round_trip(self):
        """Momentary when held (1.42): a cleared bit per switch after the labels."""
        for held, byte in (([], None), (["Down"], 0xFE), (["Up"], 0xFD), (["Down", "Up"], 0xFC)):
            with self.subTest(held=held):
                image = packer.pack_flash_image(self.hold_sections(held))
                if byte is None:
                    self.assertLessEqual(len(image), layout.EXT2_OFFSET)     # nothing needs the area
                    continue
                self.assertEqual(self.hold_byte(image), byte)
                back = unpacker.unpack_bank_switch_settings(image).set_index(["Switch", "Press"])
                self.assertEqual(back["Momentary_Hold"].to_dict(),
                                 {("Down", "Short"): "Y" if "Down" in held else "N", ("Down", "Long"): "",
                                  ("Up", "Short"): "Y" if "Up" in held else "N", ("Up", "Long"): ""})
                self.assertEqual(back["Label"].tolist(), ["", "", "", ""])

    def test_momentary_hold_with_labels(self):
        image = packer.pack_flash_image(self.hold_sections(["Up"], {("Down", "Short"): "PREV"}))
        at = layout.EXT2_OFFSET + layout.EXT2_BANK_SWITCH_LABELS_OFFSET
        self.assertEqual(image[at:at + 16], b"PREV    " + bytes([0xFD]) + b"\xff" * 7)
        # and labels alone leave it erased, as before
        image = packer.pack_flash_image(self.sections({("Down", "Short"): "PREV"}))
        self.assertEqual(self.hold_byte(image), 0xFF)

    def test_momentary_hold_only_on_the_short_row(self):
        sections = self.sections({})
        df = sections[packer.BANK_SWITCH_SECTION]
        df.loc[(df["Switch"] == "Up") & (df["Press"] == "Long"), "Momentary_Hold"] = "Y"
        with self.assertRaises(ValueError) as caught:
            packer.pack_flash_image(sections)
        self.assertIn("Up Long", str(caught.exception))

    def test_momentary_hold_in_the_firmware(self):
        header = self.source("Inc", "flash_midi_settings.h")
        self.assertIn(f"#define BANK_SW_HOLD_BYTE		(2 * BUTTON_LABEL_LEN)", header)
        self.assertEqual(layout.BANK_SWITCH_HOLD_BYTE, 2 * layout.LABEL_LEN)

    def test_firmware(self):
        """Ten cells only with MIDI only and a label, Bank Up on top."""
        display = self.source("Src", "display.c")
        self.assertIn("!= BANK_SWITCH_MIDI_ONLY) return NULL;", display)
        self.assertIn("flash_settings_bank_switch_labels()", display)
        self.assertIn("draw_label_cell(4, which == 1, true, label, sw_bank_switch_lit(which));", display)

class PresetNamesTest(unittest.TestCase):
    """Names for the programs 0-127, which $N in a label shows (1.20), after the
    labels of the bank switches in the second extension area."""

    def sections(self, rows, csv=SAMPLE_CSV):
        sections = dict(read_config_csv(csv))
        sections[packer.PRESET_NAMES_SECTION] = pd.DataFrame(rows, columns=packer.PRESET_NAME_COLUMNS)
        return sections

    def test_layout_agrees(self):
        header = firmware_source("Inc", "flash_midi_settings.h")
        self.assertIn("#define PRESET_NAME_LEN			(8)", header)
        self.assertIn("#define PRESET_NAME_COUNT		(128)", header)
        self.assertIn("#define EXT2_PRESET_NAMES_OFF	(EXT2_BANK_SW_LABELS_OFF + EXT2_BANK_SW_LABELS_SIZE)", header)
        self.assertEqual(layout.EXT2_SETLISTS_OFFSET, layout.EXT2_PRESET_NAMES_OFFSET + 128 * 8)
        self.assertLessEqual(layout.EXT2_SIZE, layout.EXT2_PAGES * 2048)

    def test_round_trip(self):
        image = packer.pack_flash_image(self.sections([
            {"Program": "0", "Name": "Clean"}, {"Program": "127", "Name": "Lead Boost"},
            {"Program": "5", "Name": ""}]))
        ext = image[layout.EXT2_OFFSET:]
        self.assertEqual(len(ext), layout.EXT2_SIZE)
        self.assertEqual(ext[:4], b"EXT2")              # the names alone write the area
        names = ext[layout.EXT2_PRESET_NAMES_OFFSET:]
        self.assertEqual(names[:8], b"Clean   ")
        self.assertEqual(names[8:16], b"\xff" * 8)       # no name: erased
        self.assertEqual(names[127 * 8:128 * 8], b"Lead Boo")       # cut at 8
        back = unpacker.unpack_preset_names(image)
        self.assertEqual(back.values.tolist(), [["0", "Clean"], ["127", "Lead Boo"]])

    def test_none_no_area(self):
        self.assertIsNone(packer.pack_ext2(self.sections([])))
        self.assertEqual(len(unpacker.unpack_preset_names(packer.pack_flash_image(self.sections([])))), 0)

    def test_errors(self):
        for rows, words in (([{"Program": "128", "Name": "X"}], "0-127"),
                            ([{"Program": "x", "Name": "X"}], "0-127"),
                            ([{"Program": "3", "Name": "A"}, {"Program": "3.0", "Name": "B"}], "named twice")):
            with self.assertRaises(ValueError) as caught:
                packer.pack_flash_image(self.sections(rows))
            self.assertIn(packer.PRESET_NAMES_SECTION, str(caught.exception))
            self.assertIn(words, str(caught.exception))

    def test_demo_and_csv_round_trip(self):
        import tempfile

        from lib.configCsv import write_config_csv

        sections = read_config_csv(DEMO_CSV)
        self.assertEqual(sections[packer.PRESET_NAMES_SECTION]["Name"].tolist()[:3], ["CLEAN", "CRUNCH", "LEAD"])
        image = packer.pack_flash_image(sections)
        frames = unpacker.unpack_config(image)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "back.csv")
            write_config_csv(out, frames[0], frames[1], frames[2],
                             df_preset_names=unpacker.unpack_preset_names(image))
            again = read_config_csv(out)
        names = slice(layout.EXT2_OFFSET + layout.EXT2_PRESET_NAMES_OFFSET, layout.EXT2_OFFSET + layout.EXT2_SETLISTS_OFFSET)
        self.assertEqual(packer.pack_flash_image(again)[names], image[names])

    def test_web_bridge(self):
        import json

        import lib.webBridge as bridge

        image = packer.pack_flash_image(read_config_csv(DEMO_CSV))
        sections = json.loads(bridge.image_to_sections(image[:layout.CONFIG_SIZE], image))
        self.assertEqual(sections["Preset_Names"]["rows"][0], ["0", "CLEAN"])
        self.assertIn(("Preset_Names", "df_preset_names"), bridge.SECTION_ARGS)


class MidiMapTest(unittest.TestCase):
    """Messages arriving over USB turned into others (0.90), in the second
    extension area."""

    def source(self, *name):
        return firmware_source(*name)

    def sections(self, rows):
        sections = dict(read_config_csv(DEMO_CSV))
        sections[packer.MIDI_MAP_SECTION] = pd.DataFrame(rows, columns=packer.MIDI_MAP_COLUMNS)
        return sections

    def ext2(self, rows):
        return packer.pack_flash_image(self.sections(rows))[layout.EXT2_OFFSET:]

    def test_constants_agree(self):
        header = self.source("Inc", "flash_midi_settings.h")
        for name, want in (("MIDI_MAP_UNUSED", 0xFF), ("MIDI_MAP_ANY", 0xFF), ("MIDI_MAP_NOTHING", 0),
                           ("MIDI_MAP_RUN", packer.MIDI_MAP_OUT_TYPES["Run"]), ("MIDI_MAP_KEEP", 1),
                           ("FLASH_EXT2_PAGES", layout.EXT2_PAGES),
                           ("EXT2_MARKER", struct.unpack("<I", layout.EXT2_MARKER)[0])):
            m = re.search(rf"^#define\s+{name}\s+\((0x[0-9A-Fa-f]+|\d+)U?\)", header, re.M)
            self.assertIsNotNone(m, name)
            self.assertEqual(int(m.group(1), 0), want, name)
        # The table fits its two pages, and they are above the banner's page
        self.assertLessEqual(layout.EXT2_SIZE, layout.EXT2_PAGES * 2048)
        self.assertIn("FLASH_BANNER_ADDR + FLASH_PAGE_SIZE", header)

    def test_packs_the_table(self):
        ext = self.ext2([
            {"In_Type": "PC", "In_Channel": "15", "Out_Type": "CC", "Out_Channel": "2", "Out_Number": "20",
             "Out_Min": "127"},
            {"In_Type": "cc", "In_Number": "7", "In_Min": "10", "In_Max": "100", "Out_Type": "PitchBend",
             "Out_Min": "0", "Out_Max": "127", "Keep": "Y"},
            {"In_Type": "Note", "In_Channel": "Any", "In_Number": "36", "Out_Type": "Run", "Run_Bank": "30",
             "Run_Button": "b", "Run_List": "long"},
            {"In_Type": "Pressure", "Out_Type": "Nothing"},
            {"In_Type": "Note", "In_Number": "60", "Out_Type": "", "Out_Channel": "3"},   # same type
            {"In_Type": "", "Out_Type": "CC"},                                           # left out
        ])
        self.assertEqual(ext[:4] + ext[6:16], b"EXT2" + b"\xff" * 10)   # [4] Takeover, [5] Display
        table = ext[16:]
        self.assertEqual(table[:60], bytes([
            0xC0, 15, 0xFF, 0, 127, 0xB0, 2, 20, 127, 127, 0, 0xFF,
            0xB0, 0, 7, 10, 100, 0xE0, 0, 0xFF, 0, 127, 1, 0xFF,
            0x90, 0, 36, 0, 127, 0x01, 30, 0x15, 0xFF, 0xFF, 0, 0xFF,
            0xD0, 0, 0xFF, 0, 127, 0x00, 0, 0xFF, 0xFF, 0xFF, 0, 0xFF,
            0x90, 0, 60, 0, 127, 0x90, 3, 0xFF, 0xFF, 0xFF, 0, 0xFF,
        ]))
        self.assertEqual(table[60:layout.EXT2_LONG_LABELS_OFFSET - 16],
                         b"\xff" * (layout.EXT2_LONG_LABELS_OFFSET - 16 - 60))
        back = unpacker.unpack_midi_map(bytes(layout.EXT2_OFFSET) + ext)
        self.assertEqual(back["In_Type"].tolist(), ["PC", "CC", "Note", "Pressure", "Note"])
        self.assertEqual(back.iloc[2][["Run_Bank", "Run_Button", "Run_List"]].tolist(), ["30", "B", "Long"])
        self.assertEqual(back.iloc[1][["In_Min", "In_Max", "Out_Min", "Out_Max", "Keep"]].tolist(),
                         ["10", "100", "0", "127", "Y"])
        # and packed again it is the same
        again = self.sections([])
        again[packer.MIDI_MAP_SECTION] = back
        self.assertEqual(packer.pack_flash_image(again)[layout.EXT2_OFFSET:], ext)

    def test_refuses_what_it_cannot_store(self):
        good = {"In_Type": "CC", "In_Number": "1", "Out_Type": "CC", "Out_Number": "2"}
        for field, bad in (("In_Type", "SysEx"), ("In_Channel", "17"), ("In_Channel", "0"),
                           ("In_Number", "128"), ("In_Min", "x"), ("Out_Type", "Clock"),
                           ("Out_Channel", "17"), ("Out_Number", "-1"), ("Out_Min", "200")):
            with self.assertRaises(ValueError, msg=f"{field}={bad}"):
                self.ext2([{**good, field: bad}])
        with self.assertRaises(ValueError):
            self.ext2([{**good, "In_Min": "100", "In_Max": "10"}])
        # a pitch bend has no number: none to match, none to keep
        with self.assertRaises(ValueError):
            self.ext2([{**good, "In_Type": "PitchBend"}])
        with self.assertRaises(ValueError):
            self.ext2([{**good, "In_Type": "PitchBend", "In_Number": "", "Out_Number": ""}])
        self.ext2([{**good, "In_Type": "PitchBend", "In_Number": ""}])
        for field, bad in (("Run_Bank", "32"), ("Run_Bank", ""), ("Run_Button", "E"), ("Run_List", "Triple")):
            run = {"In_Type": "PC", "Out_Type": "Run", "Run_Bank": "1", "Run_Button": "A", "Run_List": "Short"}
            with self.assertRaises(ValueError, msg=f"{field}={bad}"):
                self.ext2([{**run, field: bad}])
        self.ext2([good] * layout.MIDI_MAP_COUNT)
        with self.assertRaises(ValueError):
            self.ext2([good] * (layout.MIDI_MAP_COUNT + 1))

    def test_without_a_map_the_area_is_not_written(self):
        sections = read_config_csv(SAMPLE_CSV)
        self.assertNotIn(packer.MIDI_MAP_SECTION, sections)
        self.assertIsNone(packer.pack_ext2(sections))
        self.assertLessEqual(len(packer.pack_flash_image(sections)), layout.EXT2_OFFSET)
        self.assertEqual(len(unpacker.unpack_midi_map(packer.pack_flash_image(sections))), 0)
        # Without the marker nothing there is read, whatever it holds
        image = bytes(layout.EXT2_OFFSET) + b"EXT1" + self.ext2([{"In_Type": "PC", "Out_Type": "PC"}])[4:]
        self.assertEqual(len(unpacker.unpack_midi_map(image)), 0)

    def test_demo(self):
        """A PC from the DAW becomes two CCs, the mod wheel turns round, a pad runs the tuner."""
        m = read_config_csv(DEMO_CSV)[packer.MIDI_MAP_SECTION]
        self.assertEqual(m["In_Type"].tolist(), ["PC", "PC", "CC", "Note", "PitchBend"])
        self.assertEqual(m["Out_Type"].tolist(), ["CC", "CC", "CC", "Run", "CC"])

    def test_versions_as_the_builds_say_them(self):
        from lib.midiDevice import version_at_least as at_least

        for version in ("0.90", "1.0", "1.45-cfw.1", "1.45.4", "v0.90", " 1.67\n", "1"):
            self.assertTrue(at_least(version, 0, 90), version)
        for version in ("0.89", "0.9", "0.89-cfw.1", "", None, "unknown", "cfw 1.45"):
            self.assertFalse(at_least(version, 0, 90), version)

    def test_write_and_read_back(self):
        from unittest import mock

        import lib.slotIO as slot_io

        sections = read_config_csv(DEMO_CSV)
        config, image = slot_io.pack_sections(sections)
        with mock.patch.object(slot_io, "time", mock.Mock(sleep=lambda s: None)):
            pedal = FakePedal(version="0.90")
            slot_io.write_image(pedal, config, image)
            data, back = slot_io.read_image(pedal, "0.90")
            self.assertEqual(back, image)
            # Someone else's build, 1.45 with a suffix, has it all too
            logged = []
            pedal = FakePedal(version="1.45-cfw.1")
            slot_io.write_image(pedal, config, image, log=logged.append)
            self.assertFalse(any("WARNING" in line for line in logged), logged)
            self.assertEqual(slot_io.read_image(pedal, "1.45-cfw.1")[1], image)
            # Older firmware: everything else is written, the map is not
            logged = []
            pedal = FakePedal(version="0.89")
            slot_io.write_image(pedal, config, image, log=logged.append)
            self.assertTrue(any("0.90" in line for line in logged), logged)
            self.assertEqual(bytes(pedal.flash[0][: layout.EXT2_OFFSET]), image[: layout.EXT2_OFFSET])
            self.assertEqual(bytes(pedal.flash[0][layout.EXT2_OFFSET:]).count(0xFF), 2 * 2048)
            data, back = slot_io.read_image(pedal, "0.89")
            self.assertEqual(back, image[: layout.EXT2_OFFSET])

    def test_csv_round_trip(self):
        import tempfile

        from lib import slotIO

        image = packer.pack_flash_image(read_config_csv(DEMO_CSV))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "back.csv")
            slotIO.save_csv(path, image[: layout.CONFIG_SIZE], image)
            again = read_config_csv(path)
            self.assertIn(packer.MIDI_MAP_SECTION, again)
            self.assertEqual(packer.pack_flash_image(again), image)

    def test_firmware(self):
        """Where the firmware looks at the map, and what it leaves alone."""
        rx = self.source("..", "USB_DEVICE", "App", "usbd_midi_if.c")
        self.assertIn("if(!midi_map_message(data, thru_add)) thru_remapped(data, len);", rx)
        self.assertEqual(rx.count("thru_channel(data, len);"), 3)
        flash = self.source("Src", "flash_midi_settings.c")
        self.assertIn("eraseInit.PageAddress = FLASH_EXT2_ADDR(target_slot);", flash)
        self.assertIn("== EXT2_MARKER ? ext + offset : NULL", flash)
        self.assertIn("return ext2_part(EXT2_MAP_OFF);", flash)


if __name__ == "__main__":
    unittest.main()


class PowerOnTest(unittest.TestCase):
    """The power on list, its wait and what is sent again (1.47)."""

    def sections(self, delay=None, resend=None, commands=()):
        sections = dict(read_config_csv(SAMPLE_CSV))
        g = sections["Global_Settings"]
        g = g[~g["Label"].isin(["Power_On_Delay_ms", "Power_On_Resend"])]
        extra = [(label, value) for label, value in (("Power_On_Delay_ms", delay), ("Power_On_Resend", resend))
                 if value is not None]
        sections["Global_Settings"] = pd.concat([g, pd.DataFrame(extra, columns=["Label", "Value"])],
                                                ignore_index=True)
        df = packer.empty_power_on_settings()
        for slot, fields in commands:
            for field, value in fields.items():
                df.loc[0, f"{slot}_{field}"] = value
        sections[packer.POWER_ON_SECTION] = df
        return sections

    def header(self, image):
        at = layout.EXT2_OFFSET + layout.EXT2_POWER_ON_OFFSET
        return bytes(image[at:at + 2])

    def back(self, image):
        g = unpacker.unpack_global_settings(image).set_index("Label")["Value"]
        return g["Power_On_Delay_ms"], g["Power_On_Resend"], unpacker.unpack_power_on_settings(image)

    def test_nothing_set_needs_no_area(self):
        image = packer.pack_flash_image(self.sections())
        self.assertLessEqual(len(image), layout.EXT2_OFFSET)
        delay, resend, df = self.back(image)
        self.assertEqual((delay, resend), ("0", "Off"))
        self.assertEqual(df.loc[0, "List"], "Power_On")
        self.assertEqual(df.loc[0, "A_CommandType"], "")

    def test_round_trip(self):
        pc = {"CommandType": "PC", "Channel_(PC/CC/Note/PB)": "2", "Number_(PC/CC/Note)": "9"}
        for delay, resend, byte in (("0", "Bank", b"\xff\x01"), ("1500", "Bank+Toggles", b"\x0f\x02"),
                                    ("25000", "Off", b"\xfa\xff"), ("2549", "bank", b"\x19\x01")):
            with self.subTest(delay=delay, resend=resend):
                image = packer.pack_flash_image(self.sections(delay, resend, [("B", pc)]))
                self.assertEqual(self.header(image), byte)
                got_delay, got_resend, df = self.back(image)
                self.assertEqual(got_delay, str(round(int(delay) / 100) * 100))
                self.assertEqual(got_resend, {"bank": "Bank"}.get(resend, resend))
                self.assertEqual(df.loc[0, "A_CommandType"], "")
                self.assertEqual((df.loc[0, "B_CommandType"], df.loc[0, "B_Channel_(PC/CC/Note/PB)"],
                                  df.loc[0, "B_Number_(PC/CC/Note)"]), ("PC", "2", "9"))
                at = layout.EXT2_OFFSET + layout.EXT2_POWER_LIST_OFFSET
                self.assertEqual(image[at + 40:at + 48], b"\xff" * 8, "padded to 48")

    def test_bad_values(self):
        for delay, resend in (("25100", None), ("-1", None), ("soon", None), (None, "Always")):
            with self.subTest(delay=delay, resend=resend), self.assertRaises(ValueError):
                packer.pack_flash_image(self.sections(delay, resend))
        sections = self.sections()
        sections[packer.POWER_ON_SECTION].loc[0, "List"] = "Wake"
        with self.assertRaises(ValueError):
            packer.pack_flash_image(sections)

    def test_fits_the_area(self):
        self.assertLessEqual(layout.EXT2_SIZE, layout.EXT2_PAGES * layout.FLASH_PAGE_SIZE)
        self.assertEqual(layout.EXT2_POWER_LIST_OFFSET % 16, 0)

    def test_firmware_agrees(self):
        header = firmware_source("Inc", "flash_midi_settings.h")
        self.assertIn(f"#define EXT2_POWER_ON_OFF		({layout.EXT2_POWER_ON_OFFSET})", header)
        self.assertIn("#define EXT2_POWER_LIST_OFF		(EXT2_EXP_POINTS_OFF + EXT2_EXP_POINTS_SIZE)", header)
        self.assertIn(f"#define EXT2_POWER_LIST_SIZE	({layout.EXT2_POWER_LIST_SIZE})", header)
        self.assertIn(f"#define POWER_ON_RESEND_BANK	({layout.POWER_ON_RESEND['Bank']})", header)
        self.assertIn(f"#define POWER_ON_RESEND_TOGGLES	({layout.POWER_ON_RESEND['Bank+Toggles']})", header)
