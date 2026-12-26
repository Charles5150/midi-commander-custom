"""The web configurator's bridge (lib/webBridge.py) and its schema.

The page packs and unpacks through the bridge, so whatever goes through it
must come out as the command line tools make it.
"""
import glob
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # in_parts, beside
from in_parts import in_parts  # noqa: E402
from lib import webBridge as wb  # noqa: E402
import lib.flashLayout as layout  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configPacker import pack_config, pack_flash_image  # noqa: E402
from lib.configSchema import COMMAND_SPECS, ENTER_COMMAND_TYPES, SHORT_COMMAND_TYPES, schema  # noqa: E402

CSVS = [os.path.join(ROOT, "demo-all-features.csv")] + sorted(glob.glob(os.path.join(ROOT, "templates", "*.csv")))
WEB = os.path.join(os.path.dirname(ROOT), "web")


def read(path):
    with open(path, "rb") as f:
        return f.read()


class BridgeTest(unittest.TestCase):
    def test_the_web_page_lists_every_template(self):
        # templates/index.json is what the page's Template dialog offers: a
        # web server lists no folder, so a template left out of it is not offered
        with open(os.path.join(ROOT, "templates", "index.json")) as f:
            listed = json.load(f)
        self.assertEqual(listed, sorted(os.path.basename(p) for p in CSVS[1:]),
                         "python/templates/index.json lists every template, sorted")

    def test_button_label_source_through_web_editor(self):
        field = next(f for f in schema()["buttonFields"] if f["col"] == "On_Label_Source")
        self.assertEqual(field["options"], ["Toggle state", "Bank Down held", "Bank Up held"])
        self.assertEqual(field["blank"], "Toggle state")
        sections = json.loads(wb.csv_to_sections(read(CSVS[0])))
        buttons = sections["Button_Settings"]
        buttons["columns"].append(field["col"])
        for row in buttons["rows"]:
            row.append("Bank Down held" if row[buttons["columns"].index("On_Label")] else "")
        text = wb.sections_to_csv(json.dumps(sections))
        packed = wb.pack(wb.csv_to_sections(text.encode()))
        back = wb.image_to_sections(*packed)
        self.assertEqual(wb.pack(back), packed)
        self.assertIn("*REC while Bank Down held", wb.cheat_sheet(back))

    def csv_packs_the_same_through_json(self, paths):
        for path in paths:
            with self.subTest(os.path.basename(path)):
                sections = read_config_csv(path)
                config, image = wb.pack(wb.csv_to_sections(read(path)))
                self.assertEqual(config, pack_config(sections))
                self.assertEqual(image, pack_flash_image(sections))

    def csv_written_back_packs_the_same(self, paths):
        for path in paths:
            with self.subTest(os.path.basename(path)):
                text = wb.sections_to_csv(wb.csv_to_sections(read(path)))
                again = wb.csv_to_sections(text.encode("utf-8"))
                self.assertEqual(wb.pack(again), wb.pack(wb.csv_to_sections(read(path))))

    def slot_read_back_packs_the_same(self, paths):
        for path in paths:
            with self.subTest(os.path.basename(path)):
                config, image = wb.pack(wb.csv_to_sections(read(path)))
                back = wb.image_to_sections(config, image)
                self.assertEqual(wb.pack(back), (config, image))

    def test_changes_since_the_pedal(self):
        # #207: what the header counts as not on the pedal, from a slot read or written
        text = wb.csv_to_sections(read(CSVS[0]))
        held = wb.on_pedal(text)
        since = lambda t: json.loads(wb.changes_since(held, t))["changes"]  # noqa: E731
        self.assertEqual(since(text), [])
        config, image = wb.pack(text)
        self.assertEqual(since(wb.image_to_sections(config, image)), [], "a slot read back holds what was written")
        sections = json.loads(text)
        globals_ = sections["Global_Settings"]
        row = next(r for r in globals_["rows"] if r[0] == "ConfigName")
        row[1] = "OTHER"
        lines = since(json.dumps(sections))
        self.assertEqual(len(lines), 1)
        self.assertIn("OTHER", lines[0])
        btn = sections["Button_Settings"]
        btn["rows"][0][btn["columns"].index("A_CommandType")] = "Nonsense"     # does not pack: not known
        self.assertEqual(json.loads(wb.changes_since(held, json.dumps(sections))),
                         {"problem": wb.check(json.dumps(sections)), "changes": None})
        self.assertEqual(json.loads(wb.changes_since("", text)), {"problem": "", "changes": None}, "nothing held")

    def test_empty_cells_are_empty_text(self):
        sections = json.loads(wb.csv_to_sections(read(CSVS[0])))
        cells = [c for row in sections["Button_Settings"]["rows"] for c in row]
        self.assertIn("", cells)
        self.assertNotIn("nan", [c.lower() for c in cells])

    def test_a_file_from_the_first_versions(self):
        """As harvie256's tools read it: three sections, eight banks, no
        expression pedals, and a cell with a space past the table's columns."""
        pad = "," * 60
        lines = ["# Notes" + pad, "* Global_Settings" + pad, "Label,Value" + pad, "MIDI_Channel,14" + pad,
                 "RealTime_Passthrough,N" + pad, "ConfigName,RC-600" + pad, pad, "* Bank_Naming" + pad,
                 "Bank_Number,Bank_Name_Large,Bank_Info_Small" + pad]
        lines += [f"{b},BN {b},Maybe" + ("," * 16 + " " + "," * 44 if b == 5 else pad) for b in range(8)]
        fields = ["CommandType", "Channel_(PC/CC/Note/PB)", "Number_(PC/CC/Note)", "OnValue_(CC/PB)",
                  "OffValue_(CC)", "Velocity_(Note)", "Duration_(Note/PB)", "Toggle_(CC/PB/Note)",
                  "BankSelect_(PC)", "BankSelectHighByte_(PC)"]
        lines += [pad, "* Button_Settings" + pad, "Bank_Number,Button_Identifier," + ",".join(f"A_{f}" for f in fields)]
        lines += [f"{b},{k}" + (",CC,5,16,127,0,,,Y,,," if (b, k) == (1, "2") else pad) for b in range(8) for k in "1234ABCD"]
        data = "\n".join(lines).encode()
        sections = json.loads(wb.csv_to_sections(data))
        self.assertEqual(sections["Bank_Naming"]["rows"][5], ["5", "BN 5", "Maybe"])
        self.assertEqual(len(sections["Expression_Settings"]["rows"]), 2)
        values = dict(r[:2] for r in sections["Global_Settings"]["rows"])
        self.assertEqual((values["MIDI_Channel"], values["Long_Press_ms"], values["LED_Brightness"]), ("14", "500", "100"))
        # What the pedal gets is what the file alone gives
        alone = wb._read_csv(data)
        self.assertEqual(wb.pack(json.dumps(sections)), (pack_config(alone), pack_flash_image(alone)))

    def test_check_says_where(self):
        sections = json.loads(wb.csv_to_sections(read(CSVS[0])))
        self.assertEqual(wb.check(json.dumps(sections)), "")
        btn = sections["Button_Settings"]
        btn["rows"][0][btn["columns"].index("A_CommandType")] = "Nonsense"
        problem = wb.check(json.dumps(sections))
        self.assertIn("Nonsense", problem)

    def test_any_csv_is_not_a_configuration(self):
        with self.assertRaisesRegex(ValueError, "not a Midi Commander configuration: it has no Global_Settings"):
            wb.csv_to_sections(b"hello,world\n1,2\n")

    def test_check_says_what_a_sysex_string_loses(self):
        sections = json.loads(wb.csv_to_sections(read(CSVS[0])))
        sysex = sections["SysEx_Strings"]
        at = sysex["columns"].index("Bytes")
        for text, problem in [("F0 ZZ 12", "“ZZ” is not a byte"), ("41 80 12", "80 is over 7F"),
                              (" ".join(["01"] * 24), "24 bytes, more than the 23"), ("F0 41 10 42 F7", "")]:
            with self.subTest(text):
                sysex["rows"][2][at] = text
                found = wb.check(json.dumps(sections))
                self.assertIn(problem, found)
                if problem:
                    self.assertTrue(found.startswith(f"SysEx string {sysex['rows'][2][0]}: "))
                else:
                    self.assertEqual(found, "")

    def test_sizes_match_the_layout(self):
        self.assertEqual(wb.CONFIG_SIZE, layout.CONFIG_SIZE)
        self.assertEqual(wb.DOUBLE_PRESS_OFFSET, 12 * 2048)


class SchemaTest(unittest.TestCase):
    def test_json(self):
        self.assertEqual(json.loads(wb.schema_json())["numBanks"], 32)

    def test_every_type_has_its_fields(self):
        no_fields = {"(none)", "Start", "Stop", "Panic"}
        for t in set(SHORT_COMMAND_TYPES) | set(ENTER_COMMAND_TYPES):
            with self.subTest(t):
                self.assertTrue(t in COMMAND_SPECS or t in no_fields)

    def test_fields_name_real_columns(self):
        cols = set(schema()["cmdFields"])
        for t, spec in COMMAND_SPECS.items():
            for f in spec["fields"]:
                with self.subTest(t, col=f["col"]):
                    self.assertIn(f["col"], cols)
                    for col in f.get("when", {}):
                        self.assertIn(col, cols)

    def test_global_fields_cover_the_demo(self):
        labels = {label for _, items in schema()["globalGroups"] for label, _, _ in items}
        demo = set(read_config_csv(CSVS[0])["Global_Settings"]["Label"])
        self.assertEqual(demo - labels, set())

    def test_an_empty_configuration(self):
        blank = wb.blank()
        self.assertEqual(wb.check(blank), "")
        sections = json.loads(blank)
        types = [i for i, c in enumerate(sections["Button_Settings"]["columns"]) if c.endswith("CommandType")]
        self.assertEqual({row[i] for row in sections["Button_Settings"]["rows"] for i in types}, {""})
        # Written and read back it is the same, so nothing in it is odd
        config, image = wb.pack(blank)
        self.assertEqual(json.loads(wb.changes(bytes(config), bytes(image), blank)), [])

    def test_a_song_through_the_page(self):
        demo = wb.csv_to_sections(read(CSVS[0]))
        saved = json.loads(wb.save_song(demo, 12))
        self.assertEqual(saved["name"], "S01_song_1.song.csv")
        live = wb.csv_to_sections(read(os.path.join(ROOT, "templates", "Ableton_Live.csv")))
        loaded = json.loads(wb.load_song(live, saved["text"].encode("utf-8"), 5))
        self.assertIn("bank 30 button 4 was empty here and now holds what the song runs there", loaded["notes"])
        naming = loaded["sections"]["Bank_Naming"]
        self.assertIn(["5", "S01", "song 1"], naming["rows"])
        self.assertEqual(wb.check(json.dumps(loaded["sections"])), "")
        with self.assertRaisesRegex(ValueError, "not a song"):
            wb.load_song(live, read(CSVS[0]), 5)

    def test_a_setlist_through_the_page(self):
        live = wb.csv_to_sections(read(os.path.join(ROOT, "templates", "AbleSet.csv")))
        done = json.loads(wb.import_setlist(live, b"Title,BPM\nHeroes,112\nAbleSet,\n", "friday.csv", 2, "FRIDAY",
                                            True, True))
        self.assertEqual(done["places"], [["Heroes", 2, "new"], ["AbleSet", 0, "found"]])
        self.assertIn(["2", "HERO", "Heroes"], done["sections"]["Bank_Naming"]["rows"])
        self.assertEqual(wb.check(json.dumps(done["sections"])), "")
        with self.assertRaisesRegex(ValueError, "no songs"):
            wb.import_setlist(live, b"", "empty.txt", 1, "", True, True)

    def test_song_midi_through_the_page(self):
        demo = wb.csv_to_sections(read(CSVS[0]))
        done = json.loads(wb.song_midi(demo, None, "", 1))
        self.assertTrue(done["rows"] and done["text"].startswith("// 1. "))
        done = json.loads(wb.song_midi(demo, b"Heroes\nSong 1\n", "friday.txt", 1))
        self.assertEqual(done["rows"], [["Heroes", None, None, "F0 7D 48 02 00 48 65 72 6F 65 73 F7"],
                                        ["Song 1", 12, None, "B0 20 0C"]])
        with self.assertRaisesRegex(ValueError, "no songs"):
            wb.song_midi(demo, b"", "empty.txt", 1)
        self.assertEqual(json.loads(wb.song_midi(demo, None, "", 3))["rows"], [])   # empty in the demo

    def test_a_rig_through_the_page(self):
        def device(name, channel, follow=True):
            text = read(os.path.join(ROOT, "templates", f"{name}.csv")).decode("utf-8")
            return {"template": name, "csv": text, "channel": channel, "follow": follow}
        self.assertEqual(json.loads(wb.rig_titles('["HX_Stomp", "MainStage"]')),
                         {"HX_Stomp": "HX Stomp", "MainStage": "MainStage"})
        rig = json.loads(wb.build_rig(json.dumps([device("HX_Stomp", "1"), device("TimeLine", "2")])))
        self.assertIn("bank 29 holds the TimeLine's FS, in place of the HX Stomp's 10C", rig["notes"])
        self.assertIn(["29", "FS", "TimeLine"], rig["sections"]["Bank_Naming"]["rows"])
        self.assertEqual(wb.check(json.dumps(rig["sections"])), "")
        with self.assertRaisesRegex(ValueError, "both on channel 1"):
            wb.build_rig(json.dumps([device("HX_Stomp", "1"), device("TimeLine", "1")]))

    def test_many_banks_through_the_page(self):
        demo = wb.csv_to_sections(read(CSVS[0]))
        copied = json.loads(wb.copy_to_banks(demo, 3, "3", 4, 6, True))
        self.assertEqual(copied["banks"], [4, 5, 6])
        sec = copied["sections"]["Button_Settings"]
        num = sec["columns"].index("A_Number_(PC/CC/Note)")
        rows = {(r[0], r[1]): r for r in sec["rows"]}
        self.assertEqual([rows[(str(b), "3")][num] for b in (4, 5, 6)], ["8", "9", "10"])
        self.assertEqual(wb.check(json.dumps(copied["sections"])), "")
        self.assertTrue(wb.has_program(demo, 3, "3"))
        copied = json.loads(wb.copy_enter_to_banks(demo, 11, 12, 13, False))
        self.assertEqual(copied["banks"], [12, 13])
        rows = {r[0]: r[1:] for r in copied["sections"]["BankEnter_Settings"]["rows"]}
        self.assertEqual(rows["12"], rows["11"])
        self.assertEqual(wb.check(json.dumps(copied["sections"])), "")
        self.assertIsInstance(wb.enter_has_program(demo, 11), bool)
        replaced = json.loads(wb.replace_commands(demo, "Any", "2", "", "9", ""))
        self.assertGreater(replaced["changed"], 0)
        self.assertEqual(wb.check(json.dumps(replaced["sections"])), "")
        with self.assertRaisesRegex(ValueError, "say what to change"):
            wb.replace_commands(demo, "CC", "1", "7", "", "")

    def test_the_page_loads_every_module_it_needs(self):
        """web/app.js lists the Python files it copies into Pyodide."""
        with open(os.path.join(WEB, "py.js"), encoding="utf-8") as f:
            listed = set(re.findall(r'"(\w+\.py)"', f.read()))
        needed, todo = set(), ["webBridge.py"]
        while todo:
            name = todo.pop()
            if name in needed:
                continue
            needed.add(name)
            with open(os.path.join(ROOT, "lib", name), encoding="utf-8") as f:
                todo += [m + ".py" for m in re.findall(r"^\s*(?:from|import) lib\.(\w+)", f.read(), re.M)]
        self.assertEqual(needed - listed, set())
        self.assertNotIn("midiDevice.py", needed)  # mido does not run in the browser


for _name in ("csv_packs_the_same_through_json", "csv_written_back_packs_the_same", "slot_read_back_packs_the_same"):
    in_parts(BridgeTest, f"test_{_name}", getattr(BridgeTest, _name), CSVS)


if __name__ == "__main__":
    unittest.main()
