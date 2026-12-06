"""The previous versions of the slots, kept before each write (lib/slotHistory.py)."""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib import slotHistory as sh  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configDiff import config_sections, diff  # noqa: E402
from lib.configPacker import pack_config, pack_flash_image  # noqa: E402

DEMO = os.path.join(ROOT, "demo-all-features.csv")


def packed(skip_same_pc="Y"):
    sections = read_config_csv(DEMO)
    g = sections["Global_Settings"]
    g.loc[g["Label"] == "Skip_Same_PC", "Value"] = skip_same_pc
    return pack_config(sections), pack_flash_image(sections)


def at(minute):
    return datetime.datetime(2026, 12, 6, 15, minute, 0)


class SlotHistoryTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def test_kept_as_a_configuration(self):
        path = sh.keep(0, *packed(), folder=self.dir, when=at(1))
        self.assertEqual(os.path.basename(path), "slot1-20261206-150100-DEMO_ALL.csv")
        self.assertEqual(diff(config_sections(read_config_csv(path)), config_sections(read_config_csv(DEMO))), [])
        self.assertEqual(sh.versions(self.dir),
                         [{"path": path, "slot": 0, "when": at(1), "name": "DEMO ALL"}])

    def test_the_same_again_is_not_kept(self):
        self.assertIsNotNone(sh.keep(0, *packed(), folder=self.dir, when=at(1)))
        self.assertIsNone(sh.keep(0, *packed(), folder=self.dir, when=at(2)))
        # Another slot holding the same is its own
        self.assertIsNotNone(sh.keep(1, *packed(), folder=self.dir, when=at(3)))
        self.assertIsNotNone(sh.keep(0, *packed("N"), folder=self.dir, when=at(4)))
        self.assertEqual([(v["slot"], v["when"]) for v in sh.versions(self.dir)],
                         [(0, at(4)), (1, at(3)), (0, at(1))])

    def test_a_few_per_slot(self):
        for m in range(sh.KEEP + 3):
            sh.keep(0, *packed("YN"[m % 2]), folder=self.dir, when=at(m))
        sh.keep(3, *packed(), folder=self.dir, when=at(30))
        mine = [v["when"] for v in sh.versions(self.dir) if v["slot"] == 0]
        self.assertEqual(mine, [at(m) for m in reversed(range(3, sh.KEEP + 3))])
        self.assertEqual(len(os.listdir(self.dir)), sh.KEEP + 1)

    def test_other_files_are_left_alone(self):
        open(os.path.join(self.dir, "notes.txt"), "w").close()
        open(os.path.join(self.dir, "slot9-bad.csv"), "w").close()
        self.assertEqual(sh.versions(self.dir), [])
        self.assertEqual(sh.versions(os.path.join(self.dir, "none")), [])

    def test_the_folder(self):
        old = os.environ.pop("MIDI_COMMANDER_HISTORY", None)
        self.addCleanup(lambda: os.environ.__setitem__("MIDI_COMMANDER_HISTORY", old) if old else None)
        self.assertTrue(sh.history_dir().endswith(os.path.join("Midi Commander", "Previous versions")))
        os.environ["MIDI_COMMANDER_HISTORY"] = self.dir
        self.assertEqual(sh.history_dir(), self.dir)
        os.environ.pop("MIDI_COMMANDER_HISTORY")


if __name__ == "__main__":
    unittest.main()
