"""A Program Change's bank cut for want of its MSB, lib/bankSelect.py (#283)."""
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roundtrip_support import DEMO_CSV, FakePedal  # noqa: E402
import CSV_to_Flash as tool  # noqa: E402
from lib import bankSelect, slotIO, webBridge  # noqa: E402
from lib.blankConfig import blank_sections  # noqa: E402
from lib.cmdBinaryPacker import cmd_pc  # noqa: E402
from lib.configCsv import read_config_csv, write_sections  # noqa: E402
from lib.configPacker import empty_power_on_settings  # noqa: E402
from lib.configSchema import BS, BSH, CMD_FIELDS, MODE  # noqa: E402


def pc(bank, msb="", force="", kind="PC"):
    return {**dict.fromkeys(CMD_FIELDS, ""), "CommandType": kind, BS: bank, BSH: msb, MODE: force}


def put(sections, name, index, cmd, slot="A"):
    df = sections[name].astype(object)
    cells = {f"{slot}_{f}": v for f, v in cmd.items()}
    df = df.reindex(columns=list(df.columns) + [c for c in cells if c not in df.columns]).astype(object)
    for c, v in cells.items():
        df.at[index, c] = v
    sections[name] = df


class BankSelectTest(unittest.TestCase):
    def test_beside_the_command(self):
        self.assertEqual(bankSelect.note(pc("300")), "only 44 is sent: tick Send bank MSB for 300")
        self.assertEqual(bankSelect.note(pc("128", "N", kind="pc")), "only 0 is sent: tick Send bank MSB for 128")
        self.assertEqual(bankSelect.note(pc("300", "", "Y")), "only 44 is sent: Force goes without the MSB that 300 needs")
        for cmd in (pc("127"), pc("0"), pc(""), pc(float("nan")), pc("300", "Y"), pc("300", kind="CC"),
                    pc("300", kind="wrong"), pc("x"), {}):
            self.assertEqual(bankSelect.note(cmd), "", cmd)

    def test_it_says_what_is_packed(self):
        for bank in (0, 1, 127, 128, 129, 255, 300, 16383):
            for msb in ("", "N", "Y"):
                _, _, high, low = cmd_pc(pc(str(bank), msb))
                whole = (high << 7 if high < 0x80 else 0) + low == bank
                said = bankSelect.note(pc(str(bank), msb))
                self.assertEqual(said == "", whole, (bank, msb))
                if said:
                    self.assertTrue(said.startswith(f"only {low} is sent"), said)

    def test_before_a_write(self):
        sections = blank_sections()
        self.assertEqual(bankSelect.warning(sections), [])
        put(sections, "Button_Settings", 0, pc("300"))
        put(sections, "Button_Settings", 0, pc("300"), "B")             # the same place and bank: once
        put(sections, "Button_Settings", 1, pc("200", "", "Y"))
        put(sections, "Button_Settings", 2, {**pc("300"), "Off": "Y"})      # not sent
        put(sections, "Button_Settings", 3, pc("300", "Y"))
        said = bankSelect.warning(sections)
        self.assertEqual(said[1:-1], ["- Bank 0, button 1: 300 goes out as 44",
                                      "- Bank 0, button 2: 200 goes out as 72, as Force goes without the MSB"])
        for i in range(4, 20):
            put(sections, "Button_Settings", i, pc("300"))
        said = bankSelect.warning(sections)
        self.assertEqual((len(said), said[-2]), (bankSelect.SHOWN + 3, "- and 8 more"))

    def test_every_list_is_looked_at(self):
        sections = read_config_csv(DEMO_CSV)
        self.assertEqual(bankSelect.warning(sections), [])
        lists = {"LongPress_Settings": ", long press", "DoublePress_Settings": ", double press",
                 "BankEnter_Settings": ", on entering", "BankSwitch_Settings": " switch, ", "PowerOn_Settings": "At power on"}
        for name, where in lists.items():
            one = dict(sections)
            if name not in one:
                one[name] = empty_power_on_settings()
            put(one, name, one[name].index[0], pc("300"))
            said = bankSelect.warning(one)
            self.assertEqual(len(said), 3, name)
            self.assertIn(where, said[1])

    def test_csv_to_flash_says_it_and_writes(self):
        sections = blank_sections()
        put(sections, "Button_Settings", 0, pc("300"))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "c.csv")
            write_sections(path, sections, "")
            for yes, answers in ((True, []), (False, ["y"])):
                pedal = FakePedal()
                with mock.patch.object(tool, "MidiCommander", lambda: pedal), \
                        mock.patch.object(slotIO, "time", mock.Mock(sleep=lambda s: None)), \
                        mock.patch("builtins.input", side_effect=answers), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    code = tool.main(argparse.Namespace(csv_file=path, slot=None, yes=yes))
                self.assertEqual((code, pedal.resets), (0, 1))
                self.assertIn("- Bank 0, button 1: 300 goes out as 44", out.getvalue())
                self.assertNotIn("WARNING: ", out.getvalue())   # the configurator takes that as a part left out

    def test_the_page(self):
        self.assertIn("only 44", webBridge.bank_note(json.dumps(pc("300"))))
        with open(DEMO_CSV, "rb") as f:
            text = webBridge.csv_to_sections(f.read())
        self.assertEqual(json.loads(webBridge.bank_warning(text)), [])


if __name__ == "__main__":
    unittest.main()
