"""The device and host templates pack and read back as the manual describes.

Each row is a button of a template, as the pedal reads it back: its bank,
button, command, number and on / off values, or its key and modifiers.
The Quad Cortex, FM3, HX Stomp and Kemper Player ones have their own tests
in test_device_templates.py.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import lib.binaryUnpacker as unpacker  # noqa: E402
import lib.configPacker as packer  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402

# (bank, button, type, number, on, off); "" off sends nothing
CC_BUTTONS = {
    "H90.csv": [(0, "1", "CC", "21", "127", "127"), (0, "D", "CC", "27", "127", ""),
                (31, "1", "CC", "40", "127", "127")],
    "TimeLine.csv": [(0, "1", "CC", "102", "0", "127"), (0, "D", "CC", "93", "127", ""),
                     (30, "1", "CC", "87", "127", ""), (31, "A", "CC", "80", "0", "127")],
    "BigSky.csv": [(0, "2", "CC", "97", "127", "0"), (31, "C", "CC", "81", "0", "127")],
    "Volante.csv": [(0, "4", "CC", "45", "127", "0"), (30, "2", "CC", "49", "127", ""),
                    (31, "1", "CC", "21", "127", "0")],
    "Iridium.csv": [(0, "2", "CC", "19", "2", ""), (0, "C", "CC", "18", "3", ""),
                    (0, "D", "CC", "102", "0", "127")],
    "Ampero_II.csv": [(0, "4", "CC", "25", "4", ""), (0, "A", "CC", "79", "127", "0"),
                      (30, "B", "CC", "65", "0", "127"), (31, "4", "CC", "78", "0", "2")],
    "RC-600.csv": [(0, "1", "CC", "80", "127", "0"), (31, "3", "CC", "88", "127", "0")],
    "Gig_Performer.csv": [(0, "D", "CC", "20", "127", "0")],
    "Cantabile.csv": [(0, "D", "CC", "20", "127", "0")],
    "Element.csv": [(0, "1", "CC", "24", "127", "0"), (31, "4", "CC", "27", "127", "0")],
    "Ableton_Live.csv": [(1, "D", "CC", "28", "127", "0"), (2, "1", "CC", "70", "127", "0"),
                         (3, "D", "CC", "85", "127", "0"), (4, "A", "CC", "90", "127", "0")],
    "MainStage.csv": [(31, "A", "CC", "20", "127", "0")],
    "Enzo_X.csv": [(0, "4", "CC", "14", "0", "127"), (0, "D", "CC", "99", "127", ""),
                   (31, "2", "CC", "118", "127", "0"), (31, "3", "CC", "117", "127", "")],
    "LVX.csv": [(16, "D", "CC", "99", "127", ""), (31, "A", "CC", "100", "127", ""),
                (31, "4", "CC", "103", "127", "")],
    "MercuryX.csv": [(0, "D", "CC", "118", "127", "0"), (31, "1", "CC", "14", "0", "127")],
    "Helix.csv": [(0, "1", "CC", "69", "0", ""), (0, "B", "CC", "69", "5", ""), (0, "C", "CC", "68", "127", "0"),
                  (30, "2", "CC", "60", "0", ""), (31, "4", "CC", "52", "127", "0"),
                  (31, "A", "CC", "54", "127", "0"), (31, "D", "CC", "57", "127", "0")],
    "Helix_Stadium.csv": [(0, "A", "CC", "69", "4", ""), (0, "C", "CC", "9", "34", "34"),
                          (0, "D", "CC", "64", "127", ""), (30, "1", "CC", "62", "127", "0"),
                          (30, "2", "CC", "58", "127", ""), (31, "4", "CC", "37", "3", ""),
                          (31, "B", "CC", "9", "13", "")],
    "POD_Go.csv": [(0, "4", "CC", "69", "3", ""), (0, "B", "CC", "50", "127", "0"),
                   (30, "C", "CC", "65", "127", "0"), (31, "D", "CC", "56", "127", "0")],
    "Nano_Cortex.csv": [(0, "1", "CC", "35", "127", "0"), (0, "B", "CC", "41", "127", "0"),
                        (0, "C", "CC", "43", "127", "0"), (0, "D", "CC", "42", "127", ""),
                        (31, "1", "CC", "34", "127", "0"), (31, "3", "CC", "36", "127", "0")],
    "TONEX_Pedal.csv": [(0, "1", "CC", "12", "0", "127"), (0, "4", "CC", "32", "127", "0"),
                        (0, "C", "CC", "9", "127", "0"), (0, "D", "CC", "10", "127", ""),
                        (31, "2", "CC", "90", "127", ""), (31, "B", "CC", "87", "127", "")],
    "TONEX_Board.csv": [(0, "3", "CC", "39", "2", ""), (0, "4", "CC", "41", "127", "0"),
                        (0, "A", "CC", "35", "127", "127"), (0, "D", "CC", "45", "127", ""),
                        (31, "3", "CC", "43", "2", ""), (31, "B", "CC", "44", "127", "")],
    "Tone_Master_Pro.csv": [(0, "1", "CC", "21", "127", "0"), (0, "A", "CC", "26", "127", "0"),
                            (0, "C", "CC", "68", "127", "0"), (0, "D", "CC", "64", "127", ""),
                            (30, "2", "CC", "104", "127", ""), (30, "D", "CC", "109", "127", ""),
                            (31, "2", "CC", "29", "127", "0"), (31, "B", "CC", "69", "127", "")],
    "FM9.csv": [(0, "1", "CC", "34", "0", ""), (0, "B", "CC", "34", "5", ""), (0, "D", "CC", "14", "127", ""),
                (30, "1", "CC", "20", "127", ""), (31, "D", "CC", "47", "127", "0")],
    "AM4.csv": [(0, "A", "CC", "34", "0", ""), (25, "D", "CC", "34", "3", ""), (31, "1", "CC", "40", "127", "0"),
                (31, "B", "CC", "48", "1", ""), (31, "C", "CC", "15", "127", "0"), (31, "D", "CC", "14", "127", "")],
    "GX-100.csv": [(0, "A", "CC", "80", "127", "0"), (29, "C", "CC", "82", "127", "0"),
                   (29, "D", "CC", "83", "127", "0")],
    "UAFX.csv": [(0, "A", "CC", "12", "1", "0"), (0, "B", "CC", "13", "1", "0"), (29, "D", "CC", "19", "0", "1")],
    "AbleSet.csv": [(0, "1", "CC", "20", "127", ""), (0, "A", "CC", "24", "127", "0"),
                    (0, "D", "CC", "27", "127", ""), (1, "1", "CC", "30", "127", "0"), (1, "D", "CC", "37", "127", "0")],
    "Camelot_Pro.csv": [(0, "1", "CC", "20", "127", "0"), (0, "D", "CC", "27", "127", "0"),
                        (2, "1", "CC", "32", "1", ""), (2, "D", "CC", "32", "8", "")],
    "Logic_Live_Loops.csv": [(1, "1", "CC", "110", "127", ""), (1, "D", "CC", "117", "127", "")],
    "GP-200.csv": [(0, "1", "CC", "49", "127", "0"), (0, "C", "CC", "58", "127", "0"),
                   (0, "D", "CC", "75", "127", ""), (30, "A", "CC", "63", "0", "127"),
                   (31, "A", "CC", "76", "127", "0")],
}
# (bank, button, key, modifiers)
KEYS = {
    "MainStage.csv": [(0, "3", "left", "0"), (0, "4", "right", "0"), (0, "C", "t", "8"), (0, "D", "t", "1")],
    "Gig_Performer.csv": [(0, "2", "down", "0"), (0, "C", "t", "2")],
    "Cantabile.csv": [(0, "1", "t", "2"), (0, "2", "t", "0")],
    "Ableton_Live.csv": [(0, "3", "enter", "0"), (0, "C", "f9", "0"), (0, "B", "space", "2")],
    "Logic_Live_Loops.csv": [(0, "1", "left", "4"), (0, "2", "right", "4"), (0, "3", "enter", "0"),
                             (0, "4", "enter", "4"), (0, "A", "space", "0"), (0, "B", "enter", "8"),
                             (0, "C", "r", "0"), (0, "D", "p", "1")],
}
# The Program Change each bank sends on entering, bank: program
PROGRAMS = {
    "H90.csv": {0: 0, 30: 30}, "TimeLine.csv": {29: 29}, "BigSky.csv": {30: 30},
    "Volante.csv": {29: 29}, "Iridium.csv": {31: 31}, "Ampero_II.csv": {29: 29},
    "RC-600.csv": {0: 0, 30: 30}, "MainStage.csv": {30: 30}, "Gig_Performer.csv": {31: 31},
    "Cantabile.csv": {31: 31}, "Element.csv": {0: 0, 31: 31}, "Helix.csv": {29: 29}, "POD_Go.csv": {29: 29},
    "Nano_Cortex.csv": {30: 30}, "TONEX_Pedal.csv": {30: 30},
}
# The same, with a Bank Select before it: bank: (program, Bank Select, MSB too)
BANK_SELECTED = {
    "Helix_Stadium.csv": {0: ("0", "1", "N"), 29: ("29", "1", "N")},     # CC#32 1, User Presets
    "TONEX_Board.csv": {30: ("30", "0", "Y")},                           # CC#0 0, setlist 01
    "GP-200.csv": {0: ("0", "128", "Y")},
    "Tone_Master_Pro.csv": {0: ("0", "0", "Y"), 29: ("29", "0", "Y")},     # CC#0 0, presets 1-128
    "FM9.csv": {0: ("0", "0", "Y"), 29: ("29", "0", "Y")},                 # CC#0 0, presets 0-127                                # CC#0 1, patches 01-A to 32-D
}


def norm(value):
    s = "" if value is None else str(value).strip()
    return "" if s.lower() in ("nan", "none") else s.removesuffix(".0")


def read(name):
    tables = unpacker.unpack_config(packer.pack_config(read_config_csv(os.path.join(ROOT, "templates", name))))
    return tables[0], tables[1], tables[2], tables[5]


def row(frame, bank, btn=None):
    mask = frame["Bank_Number"].astype(str) == str(bank)
    if btn is not None:
        mask &= frame["Button_Identifier"] == btn
    return frame[mask].iloc[0]


class TemplatesTest(unittest.TestCase):
    def test_cc_buttons(self):
        for name, rows in CC_BUTTONS.items():
            buttons = read(name)[2]
            for bank, btn, kind, number, on, off in rows:
                with self.subTest(f"{name} {bank} {btn}"):
                    r = row(buttons, bank, btn)
                    self.assertEqual(r["A_CommandType"], kind)
                    self.assertEqual(norm(r["A_Number_(PC/CC/Note)"]), number)
                    self.assertEqual(norm(r["A_OnValue_(CC/PB)"]), on)
                    self.assertEqual(norm(r["A_OffValue_(CC)"]), off)

    def test_keys(self):
        for name, rows in KEYS.items():
            buttons = read(name)[2]
            for bank, btn, key, mods in rows:
                with self.subTest(f"{name} {bank} {btn}"):
                    r = row(buttons, bank, btn)
                    self.assertEqual(r["A_CommandType"], "Key")
                    self.assertEqual(norm(r["A_OnValue_(CC/PB)"]), key)
                    self.assertEqual(norm(r["A_Number_(PC/CC/Note)"]) or "0", mods)

    def test_banks_load_their_program(self):
        for name, programs in PROGRAMS.items():
            enter = read(name)[3]
            for bank, program in programs.items():
                with self.subTest(f"{name} {bank}"):
                    r = row(enter, bank)
                    self.assertEqual(r["A_CommandType"], "PC")
                    self.assertEqual(norm(r["A_Number_(PC/CC/Note)"]), str(program))
                    self.assertEqual(norm(r["A_BankSelect_(PC)"]), "")    # no Bank Select

    def test_banks_load_their_program_from_a_bank(self):
        for name, programs in BANK_SELECTED.items():
            enter = read(name)[3]
            for bank, (program, bank_select, msb) in programs.items():
                with self.subTest(f"{name} {bank}"):
                    r = row(enter, bank)
                    self.assertEqual((r["A_CommandType"], norm(r["A_Number_(PC/CC/Note)"])), ("PC", program))
                    self.assertEqual(norm(r["A_BankSelect_(PC)"]), bank_select)
                    self.assertEqual(norm(r["A_BankSelectHighByte_(PC)"]) or "N", msb)

    def test_meris_presets_on_buttons(self):
        # Six presets a bank, 1 2 3 then A B C, and the favorites after 99
        for name in ("Enzo_X.csv", "LVX.csv", "MercuryX.csv"):
            tables = unpacker.unpack_config(packer.pack_config(read_config_csv(os.path.join(ROOT, "templates", name))))
            buttons, long_press = tables[2], tables[3]
            for bank, btn, program, label in ((0, "1", "1", "P01"), (0, "C", "6", "P06"), (15, "A", "94", "P94"),
                                              (16, "3", "99", "P99"), (16, "A", "100", "FAV1"),
                                              (16, "C", "102", "FAV3")):
                with self.subTest(f"{name} {bank} {btn}"):
                    r = row(buttons, bank, btn)
                    self.assertEqual((r["A_CommandType"], norm(r["A_Number_(PC/CC/Note)"]), r["Label"]),
                                     ("PC", program, label))
            with self.subTest(f"{name} tuner"):
                r = row(long_press, 5, "4")
                self.assertEqual((r["A_CommandType"], norm(r["A_Number_(PC/CC/Note)"])), ("CC", "117"))

    def test_navigation_keys_read_back(self):
        import lib.cmdBinaryPacker as cbp
        for name, code in (("up", 82), ("down", 81), ("left", 80), ("right", 79), ("pageup", 75),
                           ("pagedown", 78), ("home", 74), ("end", 77), ("delete", 76)):
            with self.subTest(name):
                self.assertEqual(cbp.get_hid_code(name), code)
                self.assertEqual(unpacker._HID_NAMES[code], name)

    def test_presets_on_buttons(self):
        # (bank, button, program, label): the presets as Program Changes on 1-4
        for name, rows in (("AM4.csv", [(0, "1", "0", "A1"), (25, "4", "103", "Z4")]),
                           ("GX-100.csv", [(0, "1", "0", "MEM1"), (29, "4", "119", "MEM4")]),
                           ("UAFX.csv", [(0, "1", "0", "P001"), (29, "4", "119", "P120")]),
                           ("Camelot_Pro.csv", [(1, "1", "0", "SC1"), (1, "D", "7", "SC8")])):
            buttons = read(name)[2]
            for bank, btn, program, label in rows:
                with self.subTest(f"{name} {bank} {btn}"):
                    r = row(buttons, bank, btn)
                    self.assertEqual((r["A_CommandType"], norm(r["A_Number_(PC/CC/Note)"]), r["Label"]),
                                     ("PC", program, label))
        r = row(read("GX-100.csv")[2], 5, "2")      # CC#0 0 with each memory
        self.assertEqual((norm(r["A_BankSelect_(PC)"]), norm(r["A_BankSelectHighByte_(PC)"])), ("0", "Y"))

    def test_notes_for_multitracks_playback(self):
        # Every button a note at velocity 100, 1 to 126 being what Playback takes
        buttons = read("MultiTracks_Playback.csv")[2]
        for bank, first in ((0, 36), (1, 44)):
            for i, btn in enumerate(("1", "2", "3", "4", "A", "B", "C", "D")):
                with self.subTest(f"{bank} {btn}"):
                    r = row(buttons, bank, btn)
                    self.assertEqual((r["A_CommandType"], norm(r["A_Number_(PC/CC/Note)"]),
                                      norm(r["A_Velocity_(Note)"])), ("Note", str(first + i), "100"))

    def test_start_and_stop_for_the_rc600(self):
        buttons = read("RC-600.csv")[2]
        self.assertEqual((row(buttons, 0, "A")["A_CommandType"], row(buttons, 0, "B")["A_CommandType"]),
                         ("Start", "Stop"))

    def test_ableton_live_walks_its_banks(self):
        settings = read("Ableton_Live.csv")[0].set_index("Label")["Value"]
        self.assertEqual(norm(settings["Setlist_Mode"]), "Y")

    def test_expression_pedals(self):
        for name, ccs in (("H90.csv", ("16", "17")), ("TimeLine.csv", ("100", "14")), ("Iridium.csv", ("7", "13")),
                          ("Ampero_II.csv", ("11", "7")), ("RC-600.csv", ("70", "71")),
                          ("Enzo_X.csv", ("4", "60")), ("LVX.csv", ("4", "1")), ("MercuryX.csv", ("4", "1")),
                          ("Helix.csv", ("1", "2")), ("Helix_Stadium.csv", ("1", "2")), ("POD_Go.csv", ("1", "2")),
                          ("Nano_Cortex.csv", ("1", "1")), ("TONEX_Pedal.csv", ("11", "102")),
                          ("GP-200.csv", ("11", "7")), ("Tone_Master_Pro.csv", ("1", "2")),
                          ("FM9.csv", ("16", "17")), ("AM4.csv", ("16", "17")), ("GX-100.csv", ("70", "71"))):
            with self.subTest(name):
                settings = read(name)[0].set_index("Label")["Value"]
                self.assertEqual((norm(settings["Exp1_CC"]), norm(settings["Exp2_CC"])), ccs)


if __name__ == "__main__":
    unittest.main()
