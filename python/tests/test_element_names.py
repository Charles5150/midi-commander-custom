"""The Element template, and a session's graph names as the pedal's preset names (Element_Names.py)."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from Element_Names import graph_names  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configPacker import pack_flash_image  # noqa: E402
from lib.elementSession import session_graphs  # noqa: E402

PYTHON = os.path.join(HERE, "..")
TEMPLATE = os.path.join(HERE, "..", "templates", "Element.csv")

# What Element 1.1 and 1.2 save, cut to the attributes that matter here; a
# graph inside a graph and a plugin's own program are not graphs of the session
SESSION = """<?xml version="1.0" encoding="UTF-8"?>

<Session version="1" name="Gig" tempo="60.0">
  <graphs active="0">
    <Node version="1" type="Graph" name="Clean intro" renderMode="single" midiProgram="0">
      <nodes><Node type="Graph" name="Inner" midiProgram="7"/><Node type="Plugin" name="Synth" midiProgram="5"/></nodes>
    </Node>
    <Node version="1" type="Graph" name="Canción lead" midiProgram="2"/>
    <Node version="1" type="Graph" name="Again" midiProgram="2"/>
    <Node version="1" type="Graph" name="None" midiProgram="-1"/>
    <Node version="1" type="Graph" name="Never set"/>
  </graphs>
  <controllers/>
</Session>
"""


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.session = self.write("Gig.els", SESSION.encode("utf-8"))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, data):
        path = os.path.join(self.tmp.name, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def run_tool(self, *args):
        return subprocess.run([sys.executable, "Element_Names.py", *args], cwd=PYTHON, capture_output=True,
                              text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))

    def test_the_graphs_in_order(self):
        self.assertEqual([(g.name, g.program) for g in session_graphs(self.session)],
                         [("Clean intro", 0), ("Canción lead", 2), ("Again", 2), ("None", None), ("Never set", None)])

    def test_the_names_and_what_is_left_out(self):
        names, notes = graph_names(session_graphs(self.session))
        self.assertEqual(names, {0: "Clean intro", 2: "Canción lead"})
        self.assertEqual(notes, ["Again: MIDI Program 3 is Canción lead's too, left out",
                                 "None: no MIDI Program, left out", "Never set: no MIDI Program, left out"])

    def test_not_a_session(self):
        for name, data in (("a.els", b""), ("b.els", b"<Session><graphs>"), ("c.els", b"\x78\x9c\x00\xff"),
                           ("d.elg", b'<Node type="Graph" name="One"/>')):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "not an Element session"):
                session_graphs(self.write(name, data))

    def test_the_tool_writes_the_template(self):
        out = os.path.join(self.tmp.name, "mine.csv")
        result = self.run_tool(self.session, "--csv", TEMPLATE, "-o", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("MIDI Program   3  Cancion   Canción lead", result.stdout)
        self.assertIn("2 names written", result.stdout)
        sections = read_config_csv(out)
        self.assertEqual(sections["Preset_Names"].values.tolist()[:4],
                         [["0", "Clean in"], ["1", "Graph 2"], ["2", "Cancion"], ["3", "Graph 4"]])
        pack_flash_image(sections)

    def test_the_tool_lists_and_fails(self):
        result = self.run_tool(self.session)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("written", result.stdout)
        self.assertEqual(self.run_tool(TEMPLATE).returncode, 2)
        self.assertEqual(self.run_tool(os.path.join(self.tmp.name, "gone.els")).returncode, 2)


class TemplateTest(unittest.TestCase):
    def test_the_transport_the_panic_and_the_tap(self):
        buttons = read_config_csv(TEMPLATE)["Button_Settings"]
        for bank in ("0", "31"):
            rows = {r["Button_Identifier"]: r for _, r in buttons[buttons["Bank_Number"] == bank].iterrows()}
            self.assertEqual([rows[b]["A_CommandType"] for b in "ABCD"], ["Start", "Stop", "Panic", "Tap"])
            self.assertEqual((rows["D"]["B_CommandType"], rows["D"]["B_Number_(PC/CC/Note)"]), ("CC", "20"))

    def test_a_bank_is_named_by_the_program_element_shows(self):
        sections = read_config_csv(TEMPLATE)
        banks = sections["Bank_Naming"]
        self.assertEqual(banks.iloc[0][["Bank_Name_Large", "Bank_Info_Small"]].tolist(), ["G001", "$N"])
        self.assertEqual(sections["Preset_Names"].values.tolist()[31], ["31", "Graph 32"])
        settings = dict(sections["Global_Settings"][["Label", "Value"]].values.tolist())
        self.assertEqual((settings["Link_Toggles"], settings["Clock_Follow"]), ("Y", "Y"))


if __name__ == "__main__":
    unittest.main()
