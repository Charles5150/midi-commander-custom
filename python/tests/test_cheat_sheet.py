"""The cheat sheet, lib/cheatSheet.py: every configuration that comes with
the tools makes one, and it says what the pedal would do in words."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # in_parts, beside
from in_parts import in_parts  # noqa: E402
import lib.webBridge as bridge  # noqa: E402
from lib.blankConfig import blank_sections  # noqa: E402
from lib.cheatSheet import cheat_sheet  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configPacker import empty_power_on_settings  # noqa: E402

DEMO = os.path.join(ROOT, "demo-all-features.csv")
CSVS = [DEMO] + sorted(glob.glob(os.path.join(ROOT, "templates", "*.csv")))


def template(name):
    return read_config_csv(os.path.join(ROOT, "templates", f"{name}.csv"))


def set_global(sections, label, value):
    g = sections["Global_Settings"]
    g.loc[g["Label"] == label, "Value"] = value


class CheatSheetTest(unittest.TestCase):
    def test_a_modifier_on_its_own(self):
        sections = template("HX_Stomp")
        df = sections["Button_Settings"] = sections["Button_Settings"].astype(object)
        for field, value in {"CommandType": "Key", "Number_(PC/CC/Note)": "3", "OnValue_(CC/PB)": "",
                             "KeyMode_(Key)": "Down"}.items():
            df.loc[df.index[0], f"A_{field}"] = value
        self.assertIn("Key Ctrl+Shift down", cheat_sheet(sections))

    def every_configuration_makes_one(self, paths):
        for path in paths:
            with self.subTest(os.path.basename(path)):
                page = cheat_sheet(read_config_csv(path))
                self.assertTrue(page.startswith("<!doctype html>"))
                self.assertIn("<h2>Banks</h2>", page)

    def test_the_banks_notes(self):
        sections = blank_sections()
        buttons = sections["Button_Settings"] = sections["Button_Settings"].astype(object)
        buttons.loc[buttons.index[0], "Label"] = "SOLO"
        naming = sections["Bank_Naming"] = sections["Bank_Naming"].astype(object)
        plain = cheat_sheet(sections)
        self.assertNotIn("Bank notes</label>", plain)
        naming["Notes"] = ""
        self.assertEqual(cheat_sheet(sections), plain, "an empty column is no note")
        self.assertEqual(cheat_sheet(sections, notes=True), plain)

        # Bank 0 has a button in use; bank 31 a note and nothing else
        empty = 31
        naming.loc[naming["Bank_Number"].astype(str) == "0", "Notes"] = "Capo 2, <Am>\\n  C:\\\\new & old"
        naming.loc[naming["Bank_Number"].astype(str) == str(empty), "Notes"] = "Speech"
        page = cheat_sheet(sections)
        self.assertIn('<p class="notes">Capo 2, &lt;Am&gt;\n  C:\\new &amp; old</p>', page)
        self.assertRegex(page, rf'<section class="bank only-notes"><h3>Bank {empty} .*</h3>\n<p class="notes">Speech</p>\n</section>')
        self.assertIn("Bank notes</label>", page)
        self.assertIn("\n<body>\n", page)           # hidden until its box is ticked
        page = cheat_sheet(sections, notes=True)
        self.assertIn('\n<body class="with-notes">\n', page)
        self.assertIn('autocomplete="off" checked ', page)
        # From the page they come through its bridge
        text = bridge._to_json(sections)
        self.assertIn('<p class="notes">Speech</p>', bridge.cheat_sheet(text))

    def test_the_power_on_list(self):
        sections = template("HX_Stomp")
        self.assertNotIn("<td>At power on</td>", cheat_sheet(sections))
        power = empty_power_on_settings().astype(object)
        power.at[0, "A_CommandType"], power.at[0, "A_Channel_(PC/CC/Note/PB)"] = "PC", "9"
        power.at[0, "A_Number_(PC/CC/Note)"] = "42"
        sections["PowerOn_Settings"] = power
        self.assertRegex(cheat_sheet(sections), "<td>At power on</td><td>Program 42[^<]*ch 9")

    def test_the_demo(self):
        page = cheat_sheet(read_config_csv(DEMO))
        self.assertIn("<h1>DEMO ALL</h1>", page)
        # The switches as on the pedal, 1-4 then A-D, and the presses in words
        self.assertLess(page.index('<span class="id">4</span><b>KEYS'), page.index('<span class="id">A</span><b>MEDI'))
        self.assertIn("Bank go to 1 LOOP (looper)", page)
        self.assertIn("<i>Long:</i> Macro", page)
        self.assertIn("Key Cmd+z", page)
        self.assertIn("Program 1 CRUNCH, ch 1", page)
        self.assertIn("then ", page)                       # a Cycle's next state
        self.assertIn("<i>On entering:</i>", page)
        self.assertIn("<i>Pedals here:</i> pedal 1 off; pedal 2 CC 7 ch 2, 40 to max", page)
        # The setlist in its order, the combinations
        songs = [page.index(f"<td>{s}</td>") for s in ("S01", "S04", "S02", "S03")]
        self.assertEqual(songs, sorted(songs))
        self.assertIn("B+C together, in every bank", page)
        # A bank with nothing in it is left out
        self.assertNotIn("Bank 31 ", page.replace("Bank 31 S01", ""))

    def test_a_global_button_is_the_one_it_follows(self):
        # It came out blank: what is written in its own bank is never used
        def cell(sections, bank, button):
            page = cheat_sheet(sections)
            block = page[page.index(f"<h3>Bank {bank} "):]
            block = block[block.index(f'<span class="id">{button}</span>'):]
            return re.sub("<[^>]*>", "", block[:block.index("</div>")])

        sections = read_config_csv(DEMO)
        there = cell(sections, 30, "D")
        self.assertRegex(there, "^DTAP / REC *Press: Tap tempo *Long: Tap Action Record")
        self.assertEqual(cell(sections, 13, "D"), there + "global, from bank 30")
        # What it holds of its own is not said, and a combination runs the other too
        df = sections["Button_Settings"] = sections["Button_Settings"].astype(object)
        mine = (df["Bank_Number"].astype(str) == "13") & (df["Button_Identifier"] == "D")
        df.loc[mine, ["Label", "A_CommandType", "A_KeyMode_(Key)"]] = ["MINE", "Bank", "Up"]
        self.assertEqual(cell(sections, 13, "D"), there + "global, from bank 30")
        combos = sections["Combo_Settings"] = sections["Combo_Settings"].astype(object)
        combos.loc[combos.index[0], ["Run_Bank", "Run_Button", "Run_List"]] = ["13", "D", "Short"]
        self.assertIn("<td>bank 13 button D TAP</td>", cheat_sheet(sections))
        # With no bank set aside it is its own again
        set_global(sections, "Global_Bank", "Off")
        self.assertTrue(cell(sections, 13, "D").startswith("DMINE"))
        self.assertNotIn("global", cell(sections, 13, "D"))

    def test_a_known_device_names_its_commands(self):
        page = cheat_sheet(template("HX_Stomp"))
        self.assertIn("HX Stomp: Snapshot 1", page)
        self.assertIn("HX Stomp: Preset (Program 0, ch 1)", page)
        self.assertIn("HX Stomp: EXP 1 (CC 1, ch 1)", page)

    def test_a_device_picked_names_them(self):
        sections = template("Ableton_Live")
        self.assertNotIn("Tone Master Pro:", cheat_sheet(sections))
        page = cheat_sheet(sections, {"1": "Tone Master Pro"})
        self.assertIn("Tone Master Pro on channel 1", page)

    def test_the_setlist_tempo(self):
        sections = read_config_csv(DEMO)
        e = sections["BankEnter_Settings"]
        row = e.index[e["Bank_Number"] == "13"][0]
        e.loc[row, ["B_CommandType", "B_KeyMode_(Key)", "B_OnValue_(CC/PB)"]] = ["Tap", "Set", "96"]
        self.assertIn("<td>13</td><td>96 BPM</td>", cheat_sheet(sections))

    def test_a_pedal_in_zones(self):
        sections = read_config_csv(DEMO)
        e = sections["Expression_Settings"]
        e.loc[e["Pedal"] == "2", ["Output", "Zones"]] = ["Zones", "A None C"]
        self.assertIn("<td>Pedal 2</td><td>3 zones, heel first</td><td>zone 1 presses A, zone 3 presses C</td>",
                      cheat_sheet(sections))

    def test_everything_on_the_global_channel(self):
        sections = read_config_csv(DEMO)
        self.assertIn("CC Ch 1, ", cheat_sheet(sections))
        set_global(sections, "Global_Channel", "9")
        page = cheat_sheet(sections)
        said = set(re.findall(r"\b[Cc]h (\d+(?: \d+)*)", page))
        self.assertEqual(said, {"9", "1 2 3"})              # but for the one a Chan sends on three
        self.assertIn("CC 11, ch 9, 0 to 127", page)        # a pedal
        self.assertIn("pedal 2 CC 7 ch 9, 40 to max", page)  # and in a bank

    def test_a_chan_is_said_with_the_command_it_reaches(self):
        page = cheat_sheet(read_config_csv(DEMO))
        self.assertIn("Program 10 VERSE, ch 1 (DIN only); CC Ch 1, CC# 70, On 127, Off 0 (USB only)", page)
        self.assertNotIn("Chan ", page)
        chan = {"CommandType": "Chan", "Channel_(PC/CC/Note/PB)": "2 3"}
        cc = {"CommandType": "CC", "Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "20", "OnValue_(CC/PB)": "127"}
        test = {"CommandType": "If", "KeyMode_(Key)": "Value =", "Number_(PC/CC/Note)": "1", "OnValue_(CC/PB)": "0"}
        use = {"CommandType": "Value", "KeyMode_(Key)": "Use", "Number_(PC/CC/Note)": "1", "OffValue_(CC)": "Number"}
        for between, says in ((None, "2 3"), (test, "2 3"), (use, "2 3"), ({**cc, "Off": "Y"}, "1")):
            with self.subTest(between):
                sections = blank_sections()
                buttons = sections["Button_Settings"] = sections["Button_Settings"].astype(object)
                for slot, cmd in zip("ABC", [c for c in (chan, between, cc) if c]):
                    for field, value in cmd.items():
                        buttons.loc[buttons.index[0], f"{slot}_{field}"] = value
                self.assertIn(f"CC Ch {says}, CC# 20", cheat_sheet(sections))

    def test_a_box_of_switches_on_a_jack(self):
        sections = read_config_csv(DEMO)
        exp = sections["Expression_Settings"] = sections["Expression_Settings"].astype(object)
        exp.loc[exp.index[0], ["Output", "Box_1", "Box_2", "Box_3"]] = ["Switches", "A", "Down", "None"]
        exp.loc[exp.index[1], "Output"] = "PitchBend"
        page = cheat_sheet(sections)
        self.assertIn("<td>a box of switches</td><td>switch 1 holds A, switch 2 holds Bank Down</td>", page)
        self.assertIn("<td>PitchBend, ch 2, 0 to 127</td>", page)

    def test_a_bank_that_only_changes_the_pedals(self):
        sections = blank_sections()
        self.assertNotIn("<h3>Bank 5", cheat_sheet(sections))
        exp = sections["BankExpression_Settings"] = sections["BankExpression_Settings"].astype(object)
        exp.loc[[str(int(float(b))) == "5" for b in exp["Bank_Number"]], "Exp1_CC"] = "74"
        page = cheat_sheet(sections)
        self.assertIn("<h3>Bank 5", page)
        self.assertIn("pedal 1 CC 74", page)

    def test_text_is_escaped(self):
        sections = read_config_csv(DEMO)
        set_global(sections, "ConfigName", "R&B <live>")
        self.assertIn("<h1>R&amp;B &lt;live&gt;</h1>", cheat_sheet(sections))

    def test_a_mistake_is_said(self):
        sections = read_config_csv(DEMO)
        sections["Button_Settings"].loc[0, "A_CommandType"] = "Nonsense"
        with self.assertRaisesRegex(ValueError, "Nonsense"):
            cheat_sheet(sections)

    def test_the_page_gets_it(self):
        with open(DEMO, "rb") as f:
            text = bridge.csv_to_sections(f.read())
        self.assertEqual(bridge.cheat_sheet(text), cheat_sheet(read_config_csv(DEMO)))
        self.assertIn("Tone Master Pro on channel 2",
                      bridge.cheat_sheet(text, json.dumps({"2": "Tone Master Pro"})))

    def test_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "sheet.html")
            r = subprocess.run([sys.executable, "Cheat_Sheet.py", os.path.join("templates", "Volante.csv"), "-o", out,
                                "--device", "2=H90"], cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as f:
                self.assertIn("H90 on channel 2", f.read())
            r = subprocess.run([sys.executable, "Cheat_Sheet.py", "missing.csv"], cwd=ROOT, capture_output=True)
            self.assertEqual(r.returncode, 2)


in_parts(CheatSheetTest, "test_every_configuration_makes_one", CheatSheetTest.every_configuration_makes_one, CSVS)


if __name__ == "__main__":
    unittest.main()
