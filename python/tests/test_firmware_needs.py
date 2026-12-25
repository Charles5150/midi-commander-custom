"""What a configuration asks of a pedal running an older firmware (#257)."""

import argparse
import contextlib
import io
import json
import os
import re
import unittest
from unittest import mock

from roundtrip_support import DEMO_CSV, FakePedal

import CSV_to_Flash as tool
import lib.configSchema as schema
import lib.firmwareNeeds as fw
import lib.webBridge as wb
from lib.blankConfig import blank_sections
from lib.configCsv import read_config_csv, write_sections
from lib.configDiff import config_sections

BANK = {"Bank_Number": "3", "Bank_Name_Large": "MIX"}


def lines(version, **sections):
    return fw.too_old({"Bank_Naming": [BANK], **sections}, version)


def button(**cells):
    return [{"Bank_Number": "3", "Button_Identifier": "A", **cells}]


def command(kind, **fields):
    names = {"mode": schema.MODE, "num": schema.NUM, "on": schema.ON, "off": schema.OFF}
    return {"A_CommandType": kind, **{f"A_{names[k]}": v for k, v in fields.items()}}


class Tables(unittest.TestCase):
    """A new command, mode or option is not forgotten in firmwareNeeds."""

    def test_every_command_type(self):
        types = set(schema.SHORT_COMMAND_TYPES + schema.ENTER_COMMAND_TYPES) - {schema.NO_COMMAND}
        self.assertEqual(set(fw.COMMANDS), types)

    def test_every_setting(self):
        self.assertEqual(set(fw.SETTINGS), {label for _, items in schema.GLOBAL_GROUPS for label, _, _ in items})
        self.assertEqual(set(fw.BUTTON), {f["col"] for f in schema.BUTTON_FIELDS})
        self.assertEqual(set(fw.EXPRESSION), {f["col"] for f in schema.EXPRESSION_FIELDS})

    def test_the_options_exist(self):
        for (kind, col), values in fw.OPTIONS.items():
            fields = [f for f in schema.COMMAND_SPECS[kind]["fields"] if f["col"] == col]
            known = {o for f in fields for o in f.get("options", f.get("lists", [])) + f.get("actions", [])}
            if any(f["kind"] == "check" for f in fields):
                continue
            self.assertLessEqual(set(values), known, (kind, col))
        for label, values in fw.SETTING_OPTIONS.items():
            spec = schema.GLOBAL_FIELDS[label]
            self.assertTrue(spec["kind"] == "int" or set(values) <= set(spec["options"]), label)
        for col, values in fw.EXPRESSION_OPTIONS.items():
            spec = next(f for f in schema.EXPRESSION_FIELDS if f["col"] == col)
            self.assertLessEqual(set(values), set(spec["options"]))

    def test_the_hints_say_the_same(self):
        # Every "(firmware 1.xx)" of a command's hints is one of its versions here
        for kind, spec in schema.COMMAND_SPECS.items():
            said = set(re.findall(r"firmware (\d\.\d\d)", json.dumps([spec.get("hint", ""), spec.get("hints", {})])))
            here = {fw.COMMANDS[kind]} | {v for (k, _), vs in fw.OPTIONS.items() if k == kind for v in vs.values()}
            if kind == "Tap":
                here.add(fw.TAP_OUT_EVERY)
            self.assertLessEqual(said, here, kind)

    def test_not_newer_than_this_firmware(self):
        path = os.path.join(os.path.dirname(__file__), "..", "..", "firmware", "Core", "Inc", "main.h")
        with open(path, encoding="utf-8") as f:
            now = re.search(r'FIRMWARE_VERSION "([^"]+)"', f.read())[1]
        self.assertLessEqual(fw.parse(fw.NEWEST), fw.parse(now))


class TooOld(unittest.TestCase):
    def test_a_command(self):
        rows = button(**command("Timer", mode="Stopwatch"))
        self.assertEqual(lines("1.50", Button_Settings=rows), ["Timer needs 1.66: Bank 3 MIX, button A"])
        self.assertEqual(lines("1.66", Button_Settings=rows), [])
        self.assertEqual(lines("1.50", LongPress_Settings=rows),
                         ["Timer needs 1.66: Bank 3 MIX, button A, long press"])

    def test_the_latest_of_its_parts_counts(self):
        for row, expected in (
                (command("Value", mode="Use", num="Bank"), "Value on Bank needs 1.63"),
                (command("Value", mode="Use", num="2"), "Value Use needs 1.53"),
                (command("Tap", mode="Out", num="1/8."), "Tap Out every 1/8. needs 1.59"),
                (command("Tap", mode="Out", num="1/4"), "Tap Out needs 1.25"),
                (command("Ramp", off="Current"), "Ramp from Current needs 1.65"),
                (command("PC", mode="Force"), "PC Force needs 1.27"),
                (command("CC", mode="Y"), "CC Random needs 1.56")):
            self.assertEqual(lines("1.20", Button_Settings=button(**row)), [f"{expected}: Bank 3 MIX, button A"])
        self.assertEqual(lines("0.20", Button_Settings=button(**command("CC", on="127"))), [])

    def test_the_rest(self):
        self.assertEqual(lines("1.0", Global_Settings=[{"Label": "Gig_View", "Value": "Y"},
                                                       {"Label": "Silent_Wake", "Value": "N"}]),
                         ["Gig view needs 1.32: Global"])
        self.assertEqual(lines("1.10", Button_Settings=button(Label="$V", On_Label="ON")),
                         ["Label when on needs 1.37: Bank 3 MIX, button A", "$V in a text needs 1.20: Bank 3 MIX, button A"])
        self.assertEqual(lines("1.50", Button_Settings=button(Label="$S")),
                         ["$S, the stopwatch, in a text needs 1.66: Bank 3 MIX, button A"])
        self.assertEqual(lines("1.10", Button_Settings=button(Label="$5.x"[:4])),
                         ["$5 in a text needs 1.20: Bank 3 MIX, button A"])
        self.assertEqual(lines("1.10", Expression_Settings=[{"Pedal": "1", "Output": "Zones", "Takeover": "Jump"}]),
                         ["Sends Zones needs 1.31: Expression pedal 1"])
        self.assertEqual(lines("1.10", SysEx_Strings=[{"Index": "4", "Bytes": "7E VV"}]),
                         ["VV or CS in a SysEx needs 1.30: SysEx string 4"])
        self.assertEqual(lines("0.50", MidiMap_Settings=[{"In_Type": "PC"}]), ["The MIDI map needs 0.90"])
        self.assertEqual(lines("0.20", DoublePress_Settings=button(**command("CC"))),
                         ["Double press needs 0.26: Bank 3 MIX, button A, double press"])

    def test_places_are_gathered(self):
        rows = [r for b in "ABCD1" for r in button(**command("Timer")) if not r.update(Button_Identifier=b)]
        self.assertEqual(lines("1.50", Button_Settings=rows),
                         ["Timer needs 1.66: Bank 3 MIX, button A; Bank 3 MIX, button B; Bank 3 MIX, button C; and 2 more"])

    def test_versions(self):
        rows = button(**command("Timer"))
        self.assertEqual(len(lines("1.45-cfw.1", Button_Settings=rows)), 1)
        for unknown in ("", None, "?"):
            self.assertEqual(lines(unknown, Button_Settings=rows), [])

    def test_a_blank_configuration_needs_nothing(self):
        self.assertEqual(fw.needs(config_sections(blank_sections())), [])

    def test_the_demo(self):
        demo = config_sections(read_config_csv(DEMO_CSV))
        self.assertEqual(fw.warning(demo, fw.NEWEST), [])
        said = fw.warning(demo, "0.31")
        self.assertEqual(len(said), fw.SHOWN + 3)
        self.assertRegex(said[-2], r"^- and \d+ more$")


class Tools(unittest.TestCase):
    def flash(self, version, yes, answers=()):
        pedal = FakePedal(version=version)
        sections = blank_sections()
        rows = sections["Button_Settings"]
        rows.loc[0, "A_CommandType"], rows.loc[0, f"A_{schema.MODE}"] = "Timer", "Stopwatch"
        path = os.path.join(self.dir, "c.csv")
        write_sections(path, sections, "")
        with mock.patch.object(tool, "MidiCommander", lambda: pedal), \
                mock.patch("builtins.input", side_effect=list(answers)), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = tool.main(argparse.Namespace(csv_file=path, slot=None, yes=yes))
        return code, pedal.resets, out.getvalue()

    def setUp(self):
        import tempfile
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = folder.name

    def test_csv_to_flash(self):
        code, resets, out = self.flash("1.50", True)
        self.assertEqual((code, resets), (0, 1))
        self.assertIn("This pedal runs firmware 1.50, too old", out)
        self.assertIn("- Timer needs 1.66: Bank 0, button 1", out)
        self.assertNotIn("WARNING: ", out)       # the configurator takes that as a part left out
        self.assertEqual(self.flash("1.50", False, ["y", "n"])[:2], (1, 0))
        self.assertEqual(self.flash("1.50", False, ["y", "y"])[:2], (0, 1))
        code, _, out = self.flash("1.67", False, ["y"])
        self.assertEqual(code, 0)
        self.assertNotIn("too old", out)

    def test_the_page(self):
        with open(DEMO_CSV, "rb") as f:
            text = wb.csv_to_sections(f.read())
        self.assertEqual(json.loads(wb.firmware_needs(text, "1.67")), [])
        self.assertEqual(json.loads(wb.firmware_needs(text, "1.30"))[-1], fw.ADVICE)


if __name__ == "__main__":
    unittest.main()
