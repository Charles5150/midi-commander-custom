"""Hand written CSVs: pack as written, or say what is wrong and where (#118)."""

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import lib.flashLayout as layout  # noqa: E402
import lib.cmdBinaryPacker as cbp  # noqa: E402
import lib.configPacker as packer  # noqa: E402
import lib.webBridge as bridge  # noqa: E402
from lib.configCsv import read_config_csv, write_sections  # noqa: E402

DEMO_CSV = os.path.join(os.path.dirname(HERE), "demo-all-features.csv")


def demo():
    return read_config_csv(DEMO_CSV)


def set_command(sections, section, bank, button, letter, **fields):
    """Write ``fields`` into command ``letter`` of a button's row."""
    df = sections[section]
    at = (df["Bank_Number"].astype(str).str.replace(".0", "", regex=False) == str(bank)) \
        & (df["Button_Identifier"].astype(str) == button)
    assert at.any(), (section, bank, button)
    for name, value in fields.items():
        df.loc[at, f"{letter}_{name}"] = value
    return sections


def set_global(sections, **values):
    g = sections["Global_Settings"]
    for label, value in values.items():
        g.loc[g["Label"] == label, "Value"] = value
    return sections


def cc(**extra):
    fields = {"CommandType": "CC", "Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "20",
              "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"}
    fields.update(extra)
    return fields


class CommandTypeTest(unittest.TestCase):
    def test_any_case(self):
        want = packer.pack_config(set_command(demo(), "Button_Settings", 5, "A", "J", **cc()))
        for spelling in ("cc", "Cc", " CC "):
            got = packer.pack_config(set_command(demo(), "Button_Settings", 5, "A", "J",
                                                 **cc(CommandType=spelling)))
            self.assertEqual(got, want, spelling)

    def test_every_type_by_its_lower_case_name(self):
        for name in cbp.COMMAND_TYPES.values():
            self.assertEqual(cbp.command_type(name.lower()), name)
            self.assertEqual(cbp.command_type(name.upper()), name)

    def test_every_tool_reads_any_case(self):
        # The demo with its types in lower case, as a file written by hand has them
        with open(DEMO_CSV, encoding="utf-8") as f:
            lines = f.read().splitlines()
        types = {name: name.lower() for name in cbp.COMMAND_TYPES.values()}
        header = []
        for i, line in enumerate(lines):
            cells = line.split(",")
            if any(c.endswith("CommandType") for c in cells):
                header = cells
            elif line.startswith("*"):
                header = []
            else:
                lines[i] = ",".join(types.get(c, c) if n < len(header) and header[n].endswith("CommandType") else c
                                    for n, c in enumerate(cells))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "lower.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            self.assertIn(",cc,", "\n".join(lines))
            lower = read_config_csv(path)
        for name, df in demo().items():
            self.assertTrue(df.equals(lower[name]), name)

    def test_an_old_bank_switch_test_in_lower_case(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "old.csv")
            old = next(iter(cbp.IF_BANK_SWITCH_FIELDS))
            with open(path, "w", encoding="utf-8") as f:
                f.write("* Button_Settings,,\nBank_Number,Button_Identifier,A_CommandType,A_Number_(PC/CC/Note),"
                        f"A_KeyMode_(Key)\n0,1,if,,{old}\n0,2,Whatever,,\n")
            df = read_config_csv(path)["Button_Settings"]
        self.assertEqual(df["A_CommandType"].tolist(), ["If", "Whatever"])     # packing says what is wrong
        self.assertEqual([df.at[0, "A_KeyMode_(Key)"], df.at[0, "A_Number_(PC/CC/Note)"]],
                         list(cbp.IF_BANK_SWITCH_FIELDS[old]))

    def test_empty_and_none_are_no_command(self):
        for text in ("", None, float("nan"), "None", "none"):
            self.assertEqual(cbp.command_type(text), "")

    def test_unknown_is_an_error_that_says_where(self):
        sections = set_command(demo(), "Button_Settings", 5, "B", "C", **cc(CommandType="Program"))
        with self.assertRaises(ValueError) as e:
            packer.pack_config(sections)
        message = str(e.exception)
        self.assertIn("Button_Settings bank 5 button B, command C", message)
        self.assertIn("Unknown CommandType 'Program'", message)
        self.assertIn("PC", message)


class LocationTest(unittest.TestCase):
    def check(self, sections, *parts):
        with self.assertRaises(ValueError) as e:
            packer.pack_flash_image(sections)
        for part in parts:
            self.assertIn(part, str(e.exception))

    def test_short_press(self):
        self.check(set_command(demo(), "Button_Settings", 2, "3", "D", **cc(**{"Channel_(PC/CC/Note/PB)": "17"})),
                   "Button_Settings bank 2 button 3, command D (CC): Channel must be 1-16, not '17'")

    def test_long_press(self):
        sections = demo()
        row = sections["LongPress_Settings"].iloc[0]
        bank, button = int(float(row["Bank_Number"])), str(row["Button_Identifier"])
        set_command(sections, "LongPress_Settings", bank, button, "A", **cc(**{"Channel_(PC/CC/Note/PB)": "0"}))
        self.check(sections, f"LongPress_Settings bank {bank} button {button}, command A (CC)")

    def test_double_press(self):
        sections = demo()
        row = sections["DoublePress_Settings"].iloc[0]
        bank, button = int(float(row["Bank_Number"])), str(row["Button_Identifier"])
        set_command(sections, "DoublePress_Settings", bank, button, "B", CommandType="Nope")
        self.check(sections, f"DoublePress_Settings bank {bank} button {button}, command B")

    def test_button_column(self):
        sections = demo()
        df = sections["Button_Settings"]
        df.loc[(df["Bank_Number"].astype(str).str.replace(".0", "", regex=False) == "4")
               & (df["Button_Identifier"].astype(str) == "C"), "Group"] = "9"
        self.check(sections, "Button_Settings bank 4 button C, Group must be")

    def test_cycle_labels(self):
        sections = demo()
        for i in range(cbp.CYCLE_LABEL_COUNT + 1):
            bank, button = divmod(i, 8)
            set_command(sections, "Button_Settings", 20 + bank, layout.BUTTON_IDS[button], "J",
                        CommandType="Cycle", **{"OnValue_(CC/PB)": f"L{i}"})
        self.check(sections, "Button_Settings bank", "Too many different cycle labels")

    def test_global(self):
        self.check(set_global(demo(), Remote_Mode="PC"), "Global_Settings, Remote_Mode must be")


class ValueTest(unittest.TestCase):
    def pack_one(self, **fields):
        return cbp.pack_row({f"A_{name}": value for name, value in fields.items()})[:4]

    def test_pitch_bend_range(self):
        pb = {"CommandType": "PB", "Channel_(PC/CC/Note/PB)": "1"}
        for value in ("-8192", "0", "8191"):
            self.pack_one(**pb, **{"OnValue_(CC/PB)": value})
        for value in ("-8193", "8192", "20000"):
            with self.assertRaises(ValueError, msg=value):
                self.pack_one(**pb, **{"OnValue_(CC/PB)": value})

    def test_a_value_that_does_not_fit_is_not_another_one(self):
        # Cut to seven bits, PC 128 went out as 0, CC 200 as 72 and a note of 500 as 1160 ms
        number, on, velocity, duration = "Number_(PC/CC/Note)", "OnValue_(CC/PB)", "Velocity_(Note)", "Duration_(Note/PB)"
        bank = "BankSelect_(PC)"
        for kind, column, top, at in (("PC", number, 127, 1), ("CC", number, 127, 1), ("CC", on, 127, 2),
                                      ("CCInc", number, 127, 1), ("Note", number, 127, 1), ("Note", velocity, 127, 2),
                                      ("Note", duration, 127, 3), ("PB", duration, 127, 3), ("Key", duration, 127, 3),
                                      ("Key", number, 255, 1), ("Media", duration, 127, 3), ("PC", bank, 16383, 3)):
            fields = {"CommandType": kind, "Channel_(PC/CC/Note/PB)": "1"}
            with self.subTest(kind=kind, column=column):
                self.assertEqual(self.pack_one(**fields, **{column: str(top)})[at], top & 0xFF if column != bank else 127)
                self.assertEqual(self.pack_one(**fields, **{column: f"{top}.0"}), self.pack_one(**fields, **{column: str(top)}))
                self.assertEqual(self.pack_one(**fields, **{column: float("nan")}), self.pack_one(**fields))
                for value in (str(top + 1), "-1", "x", "1.5"):
                    with self.assertRaises(ValueError, msg=value) as e:
                        self.pack_one(**fields, **{column: value})
                    self.assertIn(f"0-{top}, not '{value}'", str(e.exception))

    def test_a_word_written_wrong_is_not_the_first_of_its_list(self):
        # `Clok` was a Tap, a bank by its name was bank 0
        mode, on, number = "KeyMode_(Key)", "OnValue_(CC/PB)", "Number_(PC/CC/Note)"
        for kind, column, good, bad, more in (
                ("Tap", mode, "Clock", "Clok", {}), ("Bank", mode, "Next", "Nxt", {}), ("Key", mode, "Down", "Dwn", {}),
                ("CCInc", mode, "down repeat", "Dn", {}), ("PCInc", mode, "Up", "Forward", {}),
                ("Song", mode, "Pos", "Place", {}), ("Bank", on, "31", "HOME", {}), ("Bank", on, "0", "S01", {}),
                ("Bank", on, "4", "LIVE", {mode: "Config"}), ("Macro", on, "31", "HOME", {}), ("Button", on, "This bank", "x", {}),
                ("Macro", number, "D", "E", {}), ("Button", number, "8", "9", {}), ("Value", number, "8", "9", {}),
                ("If", number, "a", "Z", {mode: "Button on"}), ("If", on, "31", "HOME", {mode: "Bank is"}),
                ("CC", "Toggle_(CC/PB/Note)", "TRUE", "maybe", {})):
            fields = {"CommandType": kind, "Channel_(PC/CC/Note/PB)": "1", number: "1", "OffValue_(CC)": "0", **more}
            if (kind, column) != ("PCInc", mode) and kind in ("Tap", "Bank", "Key", "Song"):
                fields[number] = ""
            with self.subTest(kind=kind, column=column):
                self.pack_one(**{**fields, column: good})
                with self.assertRaises(ValueError) as e:
                    self.pack_one(**{**fields, column: bad})
                self.assertIn(bad, str(e.exception))
        self.assertEqual(self.pack_one(**cc(**{"Toggle_(CC/PB/Note)": "TRUE"})), self.pack_one(**cc(**{"Toggle_(CC/PB/Note)": "Y"})))

    def test_a_setting_written_wrong(self):
        on = packer.pack_config(set_global(demo(), Gig_View="Y", Setlist_Mode="Y", Edit_Lock="Y"))
        self.assertEqual(packer.pack_config(set_global(demo(), Gig_View="TRUE", Setlist_Mode="yes", Edit_Lock="1")), on)
        self.assertEqual(packer.pack_config(set_global(demo(), Bank_Change_Mode="Song_CC")),
                         packer.pack_config(set_global(demo(), Bank_Change_Mode="Song CC")))
        for label, value in (("Gig_View", "maybe"), ("Clock_Follow", "ja"), ("Bank_Change_Mode", "Song"),
                             ("Bank_Switch_Mode", "Setlist"), ("Bank_Up_LED_Mode", "Dim"),
                             ("Bank_Change_Channel", "17"), ("Bank_Change_CC", "128")):
            with self.subTest(label=label), self.assertRaises(ValueError) as e:
                packer.pack_config(set_global(demo(), **{label: value}))
            self.assertIn(label, str(e.exception))
        for column, value in (("Curve", "Round"), ("Invert", "maybe"), ("Channel", "17"),
                              ("Send_On_Bank", "maybe")):
            sections = demo()
            e1 = sections["Expression_Settings"] = sections["Expression_Settings"].astype(object)
            e1.loc[e1.index[0], column] = value
            with self.subTest(column=column), self.assertRaises(ValueError) as e:
                packer.pack_flash_image(sections)
                packer.pack_config(sections)
            self.assertIn(f"{column}", str(e.exception))

    def test_true_and_false_are_read_as_the_y_and_n_the_editors_show(self):
        # as a spreadsheet writes them: they packed as yes, with the boxes clear
        sections = demo()
        buttons, lines = sections["Button_Settings"].astype(object), sections["Global_Settings"]
        buttons.loc[0, ["Global", "Instant_Press", "A_Off", "A_Toggle_(CC/PB/Note)", "Label"]] = ["TRUE", "false", "True", "1", "TRUE"]
        sections = {**sections, "Button_Settings": buttons}
        set_global({**sections, "Global_Settings": lines}, Gig_View="TRUE", ConfigName="TRUE", Bank_Jump_Step="1")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "c.csv")
            write_sections(path, sections, "test")
            back = read_config_csv(path)
        row = back["Button_Settings"].iloc[0]
        self.assertEqual([row[c] for c in ("Global", "Instant_Press", "A_Off", "A_Toggle_(CC/PB/Note)", "Label")],
                         ["Y", "N", "Y", "Y", "TRUE"])
        values = back["Global_Settings"].set_index("Label")["Value"]
        self.assertEqual([values[k] for k in ("Gig_View", "ConfigName", "Bank_Jump_Step")], ["Y", "TRUE", "1"])

    def test_a_key_written_wrong(self):
        for kind, good in (("Key", {"a": 4, "Enter": 40, "40": 40, "": 0}),
                           ("Media", {"play_pause": 0xCD, "Play Pause": 0xCD, "0xCD": 0xCD, "205": 0xCD, "": 0})):
            at = 2 if kind == "Key" else 1
            for name, byte in good.items():
                self.assertEqual(self.pack_one(CommandType=kind, **{"OnValue_(CC/PB)": name})[at], byte, name)
            for name in ("entr", "5000", "-1"):
                with self.assertRaises(ValueError, msg=name) as e:
                    self.pack_one(CommandType=kind, **{"OnValue_(CC/PB)": name})
                self.assertIn(repr(name), str(e.exception))

    def test_cc_off_value(self):
        self.assertEqual(self.pack_one(**cc(**{"OffValue_(CC)": "128"}))[3], 128)
        # Empty is no off message, as the manual says; 0 is written as 0
        self.assertEqual(self.pack_one(**cc(**{"OffValue_(CC)": ""}))[3], 128)
        self.assertEqual(self.pack_one(**cc(**{"OffValue_(CC)": "0"}))[3], 0)
        for value in ("256", "-1", "x"):
            with self.assertRaises(ValueError) as e:
                self.pack_one(**cc(**{"OffValue_(CC)": value}))
            self.assertIn("OffValue", str(e.exception))

    def test_cc_off_value_reads_back(self):
        from lib.binaryUnpacker import unpack_command
        for written, read in (("", ""), ("128", ""), ("0", "0"), ("64", "64")):
            raw = bytes(self.pack_one(**cc(**{"OffValue_(CC)": written})))
            self.assertEqual(unpack_command(raw)["OffValue_(CC)"], read, written)

    def test_channel(self):
        self.assertEqual(self.pack_one(**cc(**{"Channel_(PC/CC/Note/PB)": ""}))[0] & 0x0F, 0)
        self.assertEqual(self.pack_one(**cc(**{"Channel_(PC/CC/Note/PB)": "16"}))[0] & 0x0F, 15)
        for value in ("0", "17", "two"):
            with self.assertRaises(ValueError, msg=value):
                self.pack_one(**cc(**{"Channel_(PC/CC/Note/PB)": value}))

    def test_missing_columns_read_empty(self):
        self.assertEqual(self.pack_one(CommandType="cc", **{"Number_(PC/CC/Note)": "7"}),
                         [cbp.CMD_CC_NIBBLE, 7, 0, 128])

    def test_sysex_number(self):
        sysex = {"CommandType": "SysEx"}
        self.assertEqual(self.pack_one(**sysex, **{"Number_(PC/CC/Note)": "15"})[1], 15)
        with self.assertRaises(ValueError):
            self.pack_one(**sysex, **{"Number_(PC/CC/Note)": "16"})


class NameTest(unittest.TestCase):
    """Words that mean an empty cell elsewhere are names in a name."""
    WORDS = ["NA", "N/A", "None", "NULL", "null", "n/a", "#N/A", "<NA>"]

    def test_they_last_through_the_csv_and_the_pedal(self):
        sections = json.loads(bridge.blank())
        banks, buttons = sections["Bank_Naming"], sections["Button_Settings"]
        held = sections["LongPress_Settings"]
        for i, word in enumerate(self.WORDS):
            banks["rows"][i][1:3] = [word, word]
            buttons["rows"][i][buttons["columns"].index("Label")] = word
            held["rows"][i][held["columns"].index("Long_Label")] = word
        cycle = buttons["rows"][20]
        for column, value in (("A_CommandType", "Cycle"), ("A_OnValue_(CC/PB)", "NA"), ("B_CommandType", "PC"),
                              ("B_Number_(PC/CC/Note)", "1")):
            cycle[buttons["columns"].index(column)] = value
        next(r for r in sections["Global_Settings"]["rows"] if r[0] == "ConfigName")[1] = "NULL"
        sections["Preset_Names"] = {"columns": ["Program", "Name"],
                                    "rows": [[str(i), w] for i, w in enumerate(self.WORDS + ["Default"])]}
        sections["Setlist"] = {"columns": ["Position", "Bank_Number", "List", "Name"], "rows": [["1", "0", "1", "Default"]]}
        text = json.dumps(sections)

        read = json.loads(bridge.csv_to_sections(bridge.sections_to_csv(text).encode("utf-8")))
        back = json.loads(bridge.image_to_sections(*bridge.pack(text)))
        for got in (read, back):
            def column(section, name):
                return [r[got[section]["columns"].index(name)] for r in got[section]["rows"]]
            n = len(self.WORDS)
            self.assertEqual(column("Bank_Naming", "Bank_Name_Large")[:n], self.WORDS)
            self.assertEqual(column("Bank_Naming", "Bank_Info_Small")[:n], self.WORDS)
            self.assertEqual(column("Button_Settings", "Label")[:n], self.WORDS)
            self.assertEqual(column("LongPress_Settings", "Long_Label")[:n], self.WORDS)
            self.assertEqual(column("Button_Settings", "A_OnValue_(CC/PB)")[20], "NA")
            self.assertEqual(column("Preset_Names", "Name")[:n + 1], self.WORDS + ["Default"])
            self.assertEqual(column("Setlist", "Name")[0], "Default")
            self.assertIn(["ConfigName", "NULL"], [r[:2] for r in got["Global_Settings"]["rows"]])

    def test_elsewhere_they_are_an_empty_cell(self):
        text = "* Button_Settings,,\nBank_Number,Label,A_CommandType,A_OnValue_(CC/PB)\n0,NA,CC,NA\n"
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "x.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            row = read_config_csv(path)["Button_Settings"].iloc[0]
        self.assertEqual(row["Label"], "NA")
        self.assertNotEqual(row["A_OnValue_(CC/PB)"], row["A_OnValue_(CC/PB)"])     # NaN


class GlobalSettingsTest(unittest.TestCase):
    def test_empty_midi_channel_is_1(self):
        self.assertEqual(packer.pack_config(set_global(demo(), MIDI_Channel=""))[0], 0)

    def test_bad_midi_channel(self):
        for value in ("0", "17", "x"):
            with self.assertRaises(ValueError) as e:
                packer.pack_config(set_global(demo(), MIDI_Channel=value))
            self.assertIn("MIDI_Channel must be 1-16", str(e.exception))

    def test_empty_realtime_passthrough_is_off(self):
        self.assertEqual(packer.pack_config(set_global(demo(), RealTime_Passthrough=""))[1], 0)

    def test_missing_required_settings(self):
        sections = demo()
        g = sections["Global_Settings"]
        sections["Global_Settings"] = g[~g["Label"].isin(["MIDI_Channel", "RealTime_Passthrough"])]
        packed = packer.pack_config(sections)
        self.assertEqual(list(packed[0:2]), [0, 0])

    def test_remote_mode_no_is_off(self):
        for text in ("No", "None", "N"):
            self.assertEqual(packer.pack_config(set_global(demo(), Remote_Mode=text))[38], 0, text)

    def test_channels_out_of_range(self):
        for label in ("Remote_Channel", "Global_Channel"):
            with self.assertRaises(ValueError) as e:
                packer.pack_config(set_global(demo(), **{label: "17"}))
            self.assertIn(label, str(e.exception))

    def test_exp_cc(self):
        with self.assertRaises(ValueError):
            packer.pack_config(set_global(demo(), Exp1_CC="200"))
        # 0 is what the firmware reads as "not set", the pedal's default CC
        with self.assertRaises(ValueError) as e:
            packer.pack_config(set_global(demo(), Exp2_CC="0"))
        self.assertIn("Exp2_CC must be 1-127", str(e.exception))


class NotAConfigurationTest(unittest.TestCase):
    """Another CSV, or a song, where a whole configuration goes."""

    @classmethod
    def setUpClass(cls):
        import lib.songFile as songs
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.files = {"other": "Date,Amount\n1/1/2026,20\n", "song": songs.save_song(demo(), 12), "setlist": "Song A\n"}
        for name, text in cls.files.items():
            with open(cls.path(name), "w", encoding="utf-8") as f:
                f.write(text)

    @classmethod
    def path(cls, name):
        return os.path.join(cls.folder.name, name + ".csv")

    def tool(self, *args):
        import subprocess
        r = subprocess.run([sys.executable, *args], cwd=os.path.dirname(HERE), capture_output=True, text=True, timeout=120)
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    def test_said_as_what_it_is(self):
        from lib.configCsv import read_whole_config
        with self.assertRaisesRegex(ValueError, "not a Midi Commander configuration: it has no Global_Settings, Bank_Naming"):
            read_whole_config(self.path("other"))
        with self.assertRaisesRegex(ValueError, "this is a song"):
            read_whole_config(self.path("song"))
        self.assertIn("Global_Settings", read_whole_config(DEMO_CSV))

    def test_the_tools_say_it(self):
        out = os.path.join(self.folder.name, "out")
        for args in (("Diff_Config.py", self.path("other"), DEMO_CSV), ("Song.py", "save", self.path("other"), "1", "-o", out),
                     ("Cheat_Sheet.py", self.path("other"), "-o", out), ("CSV_to_Flash.py", self.path("other"), "--yes"),
                     ("Setlist_Import.py", self.path("setlist"), "--csv", self.path("other"), "-o", out),
                     ("Song_MIDI.py", "--csv", self.path("other"))):
            with self.subTest(args[0]):
                code, said = self.tool(*args)
                self.assertEqual(code, 2, said)
                self.assertIn("not a Midi Commander configuration", said)
                self.assertFalse(os.path.exists(out))

    def test_files_that_cannot_be_read_or_written(self):
        nowhere = os.path.join(self.folder.name, "no", "x")
        for args in (("Diff_Config.py", nowhere, DEMO_CSV), ("Cheat_Sheet.py", DEMO_CSV, "-o", nowhere),
                     ("Song_MIDI.py", self.path("setlist"), "-o", nowhere), ("Song_MIDI.py", "--csv", DEMO_CSV, "--list", "7")):
            with self.subTest(args):
                self.assertEqual(self.tool(*args)[0], 2)


if __name__ == "__main__":
    unittest.main()
