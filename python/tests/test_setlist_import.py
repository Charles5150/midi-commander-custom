"""A setlist exported from another app as one of the pedal's setlists
(lib/setlistImport.py, Setlist_Import.py)."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from lib.configCsv import read_config_csv  # noqa: E402
from lib.configPacker import pack_flash_image, setlists  # noqa: E402
from lib.setlistImport import (  # noqa: E402
    Song, bank_names, import_setlist, large_name, match_bank, read_songs,
)

DEMO = os.path.join(ROOT, "demo-all-features.csv")
ABLESET = os.path.join(ROOT, "templates", "AbleSet.csv")


def titles(songs):
    return [s.title for s in songs]


class ReadTest(unittest.TestCase):
    def test_text(self):
        text = "Set 1\n1. Heroes (4:05)\n2) Sweet Child O' Mine 125 BPM\n\nEncore\n3 - Canción del Mariachi\n"
        self.assertEqual(read_songs(text), [Song("Heroes"), Song("Sweet Child O' Mine", 125),
                                            Song("Canción del Mariachi")])

    def test_counted_lines_lose_their_number_but_a_title_keeps_its_own(self):
        self.assertEqual(titles(read_songs("1 Heroes\n2 99 Luftballons\n")), ["Heroes", "99 Luftballons"])
        self.assertEqual(titles(read_songs("99 Luftballons\n7 Nation Army\n")), ["99 Luftballons", "7 Nation Army"])

    def test_csv_with_a_header(self):
        text = "Title,Artist,Key,Tempo\nHeroes,David Bowie,D,112\n\"Jump, Jump\",Kris Kross,C,98.6\nSet Break,,,\n"
        self.assertEqual(read_songs(text, "friday.csv"), [Song("Heroes", 112), Song("Jump, Jump", 99)])

    def test_semicolons_tabs_and_other_names(self):
        self.assertEqual(read_songs("Song Name;BPM\nHeroes;112\n"), [Song("Heroes", 112)])
        self.assertEqual(read_songs("Name\tTempo\nHeroes\t\n", "x.tsv"), [Song("Heroes")])

    def test_csv_without_a_header_is_its_first_column(self):
        self.assertEqual(titles(read_songs("Heroes,Bowie\nJump,Van Halen\n", "x.csv")), ["Heroes", "Jump"])

    def test_html_song_list(self):
        page = ("<html><table><tr><th>Title</th><th>Artist</th><th>Tempo</th></tr>"
                "<tr><td>Heroes</td><td>Bowie</td><td>112 BPM</td></tr>"
                "<tr><td><b>Jump &amp; Run</b></td><td>X</td><td></td></tr></table></html>")
        self.assertEqual(read_songs(page.encode("utf-8"), "set.html"), [Song("Heroes", 112), Song("Jump & Run")])

    def test_windows_text_and_a_tempo_out_of_range(self):
        data = "Título,BPM\r\nCanción,400\r\n".encode("cp1252")
        self.assertEqual(read_songs(data, "x.csv"), [Song("Canción")])


class MatchTest(unittest.TestCase):
    def test_a_bank_carries_a_song_by_its_info_line_or_large_name(self):
        names = {0: ("ABLE", "ableset"), 1: ("HERO", "Heroes"), 2: ("JUMP", ""), 3: ("SCOM", "Sweet Ch"),
                 4: ("A", ""), 5: ("", "")}
        self.assertEqual(match_bank("Heroes", names), 1)
        self.assertEqual(match_bank("HEROES!", names), 1)
        self.assertEqual(match_bank("Jump", names), 2)
        self.assertEqual(match_bank("Sweet Child O' Mine", names), 3)
        self.assertEqual(match_bank("A", names), 4)        # short names only when the whole title
        self.assertIsNone(match_bank("Africa", names))

    def test_large_names(self):
        self.assertEqual(large_name("Heroes"), "HERO")
        self.assertEqual(large_name("Sweet Child O' Mine"), "SCOM")
        self.assertEqual(large_name("Canción triste"), "CANC")
        self.assertEqual(large_name("Hey Jude"), "HEYJ")


class ImportTest(unittest.TestCase):
    def test_into_a_template(self):
        sections = read_config_csv(ABLESET)
        songs = read_songs("Heroes 112 bpm\nSweet Child O Mine\nAbleSet\nHeroes\n")
        out, places, notes = import_setlist(sections, songs, 2, "FRIDAY night", tempo=True)
        self.assertEqual([(b, how) for _, b, how in places], [(2, "new"), (3, "new"), (0, "found"), (2, "found")])
        self.assertEqual(setlists(out["Setlist"])[2], ("FRIDAY n", [2, 3, 0, 2]))
        self.assertEqual(setlists(out["Setlist"])[1], setlists(sections["Setlist"])[1])
        names = bank_names(out)
        self.assertEqual(names[2], ("HERO", "Heroes"))
        self.assertEqual(names[3], ("SCOM", "Sweet Ch"))
        enter = out["BankEnter_Settings"]
        row = enter[enter["Bank_Number"].astype(str) == "2"].iloc[0]
        self.assertEqual((row["A_CommandType"], row["A_KeyMode_(Key)"], row["A_OnValue_(CC/PB)"]), ("Tap", "Set", "112"))
        self.assertEqual(notes, [])
        pack_flash_image(out)
        self.assertNotIn("Tap", list(sections["BankEnter_Settings"].iloc[2]))   # the original is not touched

    def test_a_tap_set_already_there_changes(self):
        sections = read_config_csv(ABLESET)
        out, _, _ = import_setlist(sections, [Song("Heroes", 112)], 1, None, tempo=True)
        out, _, _ = import_setlist(out, [Song("Heroes", 90)], 1, None, tempo=True)
        enter = out["BankEnter_Settings"]
        row = enter[enter["Bank_Number"].astype(str) == "2"].iloc[0]
        self.assertEqual(row["A_OnValue_(CC/PB)"], "90")
        self.assertIn(str(row["B_CommandType"]), ("", "nan"))       # not a second Tap Set

    def test_without_new_banks_or_tempo(self):
        sections = read_config_csv(ABLESET)
        out, places, notes = import_setlist(sections, [Song("AbleSet", 100), Song("Nowhere")], 3, None,
                                            new_banks=False, tempo=False)
        self.assertEqual(setlists(out["Setlist"])[3], ("", [0]))
        self.assertEqual(notes, ["no bank for Nowhere"])
        self.assertTrue(out["BankEnter_Settings"].equals(sections["BankEnter_Settings"]))

    def test_follow_the_setlist_off_is_said(self):
        sections = read_config_csv(DEMO)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Setlist_Mode", "Value"] = "N"
        _, _, notes = import_setlist(sections, [Song("Nowhere at all")], 1, None)
        self.assertTrue(any("Follow the setlist is off" in n for n in notes))

    def test_no_songs_or_a_wrong_list(self):
        sections = read_config_csv(ABLESET)
        with self.assertRaisesRegex(ValueError, "no songs"):
            import_setlist(sections, [], 1)
        with self.assertRaisesRegex(ValueError, "1-4"):
            import_setlist(sections, [Song("x")], 5)


class CommandLineTest(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "friday.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write("1. Heroes 112 BPM\n2. AbleSet\n")
            out = os.path.join(tmp, "out.csv")
            run = subprocess.run([sys.executable, "Setlist_Import.py", src, "--csv", ABLESET, "--list", "2", "-o", out],
                                 cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("bank  2 (new)", run.stdout)
            self.assertEqual(setlists(read_config_csv(out)["Setlist"])[2], ("friday", [2, 0]))
            listed = subprocess.run([sys.executable, "Setlist_Import.py", src], cwd=ROOT, capture_output=True, text=True)
            self.assertIn(" 1  Heroes  (112 BPM)", listed.stdout)
            empty = os.path.join(tmp, "empty.txt")
            open(empty, "w").close()
            self.assertEqual(subprocess.run([sys.executable, "Setlist_Import.py", empty], cwd=ROOT,
                                            capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
