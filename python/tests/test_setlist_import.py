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

from lib.blankConfig import blank_sections  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configPacker import pack_flash_image, setlists  # noqa: E402
from lib.setlistImport import (  # noqa: E402
    Song, bank_names, import_setlist, large_name, match_bank, midi_text, read_songs, setlist_songs, song_midi,
    title_sysex,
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

    def test_lines_counted_again_in_each_set(self):
        self.assertEqual(titles(read_songs("Set 1\n1 Heroes\n2 Jump\nSet 2\n1 Alive\n2 Black\n")),
                         ["Heroes", "Jump", "Alive", "Black"])
        self.assertEqual(titles(read_songs("1 Heroes\n2 Jump\nEncore\n3 Alive\n")), ["Heroes", "Jump", "Alive"])
        # Back to 1 with nothing dividing them, or a single line, is no count
        self.assertEqual(titles(read_songs("1 Heroes\n2 Jump\n1 Alive\n")), ["1 Heroes", "2 Jump", "1 Alive"])
        self.assertEqual(titles(read_songs("1 Thing\n")), ["1 Thing"])

    def test_titles_that_start_or_end_as_numbers_and_lengths_do(self):
        self.assertEqual(titles(read_songs("10:15 Saturday Night\n7-11\n5:15\n01-Heroes\n2.Jump\n3. 10:15 Saturday Night 3:42\n")),
                         ["10:15 Saturday Night", "7-11", "5:15", "Heroes", "Jump", "10:15 Saturday Night"])

    def test_the_tempo_and_the_length_in_either_order(self):
        for line in ("Heroes - 120 BPM - 4:05", "Heroes 4:05 120 BPM", "Heroes (120 BPM) (4:05)", "Heroes (4:05) (120 BPM)"):
            self.assertEqual(read_songs(line), [Song("Heroes", 120)], line)

    def test_a_csv_of_one_column(self):
        self.assertEqual(titles(read_songs('Title\n"Hello, Goodbye"\nJump\nHello, Dolly\n', "x.csv")),
                         ["Hello, Goodbye", "Jump", "Hello, Dolly"])
        self.assertEqual(titles(read_songs('"Heroes"\nJump\n', "x.csv")), ["Heroes", "Jump"])

    def test_csv_with_a_header(self):
        text = "Title,Artist,Key,Tempo\nHeroes,David Bowie,D,112\n\"Jump, Jump\",Kris Kross,C,98.6\nSet Break,,,\n"
        self.assertEqual(read_songs(text, "friday.csv"), [Song("Heroes", 112), Song("Jump, Jump", 99)])

    def test_semicolons_tabs_and_other_names(self):
        self.assertEqual(read_songs("Song Name;BPM\nHeroes;112\n"), [Song("Heroes", 112)])
        self.assertEqual(read_songs("Name\tTempo\nHeroes\t\n", "x.tsv"), [Song("Heroes")])

    def test_csv_without_a_header_is_its_first_column(self):
        self.assertEqual(titles(read_songs("Heroes,Bowie\nJump,Van Halen\n", "x.csv")), ["Heroes", "Jump"])

    def test_csv_without_a_header_that_counts_its_songs(self):
        self.assertEqual(titles(read_songs("1,Heroes,120\n2,Jump,90\n", "x.csv")), ["Heroes", "Jump"])
        self.assertEqual(titles(read_songs("7,Prince\n22,Taylor Swift\n", "x.csv")), ["7", "22"])

    def test_excel_s_unicode_text(self):
        self.assertEqual(read_songs("Title\tBPM\r\nCanción\t120\r\n".encode("utf-16"), "x.txt"), [Song("Canción", 120)])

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

    def test_a_large_name_its_info_line_goes_on_with_is_one_song_s(self):
        names = {0: ("COME", "Come Tog"), 1: ("JUMP", "120 BPM")}
        self.assertEqual(match_bank("Come Together", names), 0)
        self.assertIsNone(match_bank("Come As You Are", names))
        self.assertEqual(match_bank("Jump Around", names), 1)       # an info line about something else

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

    def test_songs_that_start_alike_have_a_bank_each(self):
        songs = [Song(t, 100 + i) for i, t in enumerate((
            "Come Together", "Come As You Are", "Somebody to Love", "Somebody Told Me", "Heroes", "Hero of the Day",
            "I Want to Break Free", "I Want to Hold Your Hand", "Come Together"))]
        out, places, _ = import_setlist(blank_sections(), songs, tempo=True)
        self.assertEqual([b for _, b, _ in places], [0, 1, 2, 3, 4, 5, 6, 7, 0])
        self.assertEqual(bank_names(out)[3], ("STM", "SomeTold"))
        pack_flash_image(out)
        # The next night, in another order, each is found in its own bank
        again, places, _ = import_setlist(out, list(reversed(songs)))
        self.assertEqual([(b, how) for _, b, how in places], [(b, "found") for b in (0, 7, 6, 5, 4, 3, 2, 1, 0)])
        self.assertEqual(bank_names(again), bank_names(out))

    def test_two_songs_in_a_bank_there_was_are_said(self):
        sections = blank_sections()
        naming = sections["Bank_Naming"] = sections["Bank_Naming"].astype(object)
        naming.loc[naming["Bank_Number"].astype(str) == "4", "Bank_Info_Small"] = "Somebody"
        _, places, notes = import_setlist(sections, [Song("Somebody to Love"), Song("Somebody Told Me")])
        self.assertEqual([b for _, b, _ in places], [4, 4])
        self.assertIn("Somebody to Love and Somebody Told Me are both in bank 4, whose name starts them", notes)

    def test_a_tap_set_turned_off_is_left_alone(self):
        out, _, _ = import_setlist(blank_sections(), [Song("Heroes", 112)], tempo=True)
        enter = out["BankEnter_Settings"]
        enter["A_Off"] = ["Y" if str(b) == "0" else "" for b in enter["Bank_Number"]]
        out, _, _ = import_setlist(out, [Song("Heroes", 90)], tempo=True)
        row = out["BankEnter_Settings"].iloc[0]
        self.assertEqual((row["A_OnValue_(CC/PB)"], row["B_CommandType"], row["B_OnValue_(CC/PB)"]), ("112", "Tap", "90"))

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
        sections = read_config_csv(ABLESET)
        g = sections["Global_Settings"]
        g.loc[g["Label"] == "Setlist_Mode", "Value"] = "N"
        _, _, notes = import_setlist(sections, [Song("AbleSet")], 1, None)
        self.assertTrue(any("Follow the setlist is off" in n for n in notes))

    def test_no_song_with_a_bank_keeps_the_list_there_is(self):
        demo = read_config_csv(DEMO)
        with self.assertRaisesRegex(ValueError, "no bank is free"):
            import_setlist(demo, [Song("A Song Nobody Has")])
        with self.assertRaisesRegex(ValueError, "is in a bank$"):
            import_setlist(demo, [Song("A Song Nobody Has")], new_banks=False)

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


def with_globals(sections, **values):
    """The sections with some Global_Settings changed."""
    g = sections["Global_Settings"].copy()
    for label, value in values.items():
        g.loc[g["Label"] == label, "Value"] = value
    return {**sections, "Global_Settings": g}


class SongMidiTest(unittest.TestCase):
    """The MIDI BandHelper or OnSong sends as a song loads (#238)."""

    def setUp(self):
        self.demo = read_config_csv(DEMO)

    def test_the_title_is_the_text_sysex_the_pedal_takes(self):
        from lib.midiDevice import text_sysex
        for title in ("Heroes", "Canción del Mariachi", "A title far too long to fit on the display at all"):
            self.assertEqual(title_sysex(title), text_sysex(title, "line", "bank"))

    def test_a_bank_by_number(self):
        # The demo changes bank on CC 32, any channel
        rows, notes = song_midi(self.demo, [Song("Song 1")])
        self.assertEqual(rows[0][1:], (12, None, "B0 20 0C"))
        self.assertEqual(notes, [])
        pc = with_globals(self.demo, Bank_Change_Mode="PC", Bank_Change_Channel="5")
        self.assertEqual(song_midi(pc, [Song("Song 1")])[0][0][3], "C4 0C")

    def test_a_song_by_its_place_in_the_setlist(self):
        order = setlists(self.demo["Setlist"])[1][1]
        song = with_globals(self.demo, Bank_Change_Mode="Song PC", Bank_Change_Channel="16")
        rows, _ = song_midi(song, [Song("Song 1")])
        self.assertEqual(rows[0][2], order.index(12))
        self.assertEqual(rows[0][3], f"CF {order.index(12):02X}")
        # Not following the setlist, the number is the bank
        off = with_globals(song, Setlist_Mode="N")
        self.assertEqual(song_midi(off, [Song("Song 1")])[0][0][3], "CF 0C")
        # A bank outside the setlist only writes its title
        outside = [b for b in range(32) if b not in order and bank_names(self.demo)[b][0]]
        name = bank_names(self.demo)[outside[0]][0]
        rows, notes = song_midi(song, [Song(name)], banks=[outside[0]])
        self.assertEqual(rows[0][3], " ".join(f"{b:02X}" for b in title_sysex(name)))
        self.assertIn(f"not in setlist 1: {name}: only the title is sent", notes)

    def test_the_title_goes_behind_the_bank_change(self):
        # Only when it says more than the bank's own name does (#251)
        full = "Song 1, the long version"
        rows, _ = song_midi(self.demo, [Song(full), Song("SONG 1"), Song("S01")])
        self.assertEqual(rows[0][1:], (12, None, "B0 20 0C " + " ".join(f"{b:02X}" for b in title_sysex(full))))
        self.assertEqual([r[3] for r in rows[1:]], ["B0 20 0C"] * 2)
        song = with_globals(self.demo, Bank_Change_Mode="Song PC", Bank_Change_Channel="16")
        place = setlists(self.demo["Setlist"])[1][1].index(12)
        self.assertTrue(song_midi(song, [Song(full)])[0][0][3].startswith(f"CF {place:02X} F0 7D 48 02 00 "))
        # A bank with no name: its song is only called after its number
        self.demo["Bank_Naming"].loc[:, ["Bank_Name_Large", "Bank_Info_Small"]] = ""
        self.assertEqual(song_midi(self.demo, [Song("Bank 12")], banks=[12])[0][0][3], "B0 20 0C")

    def test_songs_no_bank_carries_and_no_bank_change(self):
        rows, notes = song_midi(self.demo, [Song("Heroes")])
        self.assertEqual(rows[0][1], None)
        self.assertTrue(rows[0][3].startswith("F0 7D 48"))
        self.assertIn("no bank carries Heroes: only the title is sent", notes)
        rows, notes = song_midi(with_globals(self.demo, Bank_Change_Mode="Off"), [Song("Song 1")])
        self.assertTrue(rows[0][3].startswith("F0"))
        self.assertIn("Off in the Global tab", notes[0])
        rows, notes = song_midi({}, [Song("Heroes")])
        self.assertEqual(rows[0][3], "F0 7D 48 02 00 48 65 72 6F 65 73 F7")
        with self.assertRaisesRegex(ValueError, "1-4"):
            song_midi(self.demo, [Song("Heroes")], which=5)

    def test_the_setlist_s_own_songs(self):
        songs, banks = setlist_songs(self.demo, 1)
        self.assertEqual(banks, setlists(self.demo["Setlist"])[1][1])
        rows, _ = song_midi(self.demo, songs, banks=banks)
        self.assertEqual([r[1] for r in rows], banks)
        text = midi_text(rows)
        self.assertTrue(text.startswith(f"// 1. {songs[0].title} (bank {banks[0]})\n{rows[0][3]}\n"))

    def test_the_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "friday.txt")
            out = os.path.join(tmp, "midi.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("1. Heroes\n2. Song 1\n")
            run = subprocess.run([sys.executable, os.path.join(ROOT, "Song_MIDI.py"), path, "--csv", DEMO, "-o", out],
                                 capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("2 songs written", run.stdout)
            self.assertIn("no bank carries Heroes", run.stderr)
            with open(out, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("// 1. Heroes (no bank)\nF0 7D 48 02 00 48 65 72 6F 65 73 F7\n", text)
            self.assertIn("// 2. Song 1 (bank 12)\nB0 20 0C\n", text)
            run = subprocess.run([sys.executable, os.path.join(ROOT, "Song_MIDI.py")],
                                 capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(run.returncode, 2)
