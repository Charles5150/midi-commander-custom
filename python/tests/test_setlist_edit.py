"""The songs of a setlist moved about, lib/setlistEdit.py (#256); the same
cases as web/tests/setlist.test.mjs."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import setlistEdit as edit  # noqa: E402

SONGS = ["5", "7", "9", "", ""]


class SetlistEditTest(unittest.TestCase):
    def test_a_song_moves_and_the_others_close_up(self):
        self.assertEqual(edit.move(SONGS, 0, 2), ["7", "9", "5", "", ""])
        self.assertEqual(edit.move(SONGS, 2, 0), ["9", "5", "7", "", ""])
        self.assertEqual(SONGS, ["5", "7", "9", "", ""])

    def test_a_place_is_made_as_far_as_the_next_empty_one(self):
        self.assertEqual(edit.insert(SONGS, 1), ["5", "", "7", "9", ""])
        self.assertEqual(edit.insert(["5", "7", "", "9"], 0), ["", "5", "7", "9"])
        self.assertIsNone(edit.insert(["5", "7"], 0))       # a full setlist loses no song

    def test_a_song_taken_out_brings_the_rest_up(self):
        self.assertEqual(edit.remove(SONGS, 0), ["7", "9", "", "", ""])
        self.assertEqual(edit.remove(["5", "", "9"], 1), ["5", "9", ""])

    def test_each_position_offers_what_it_can_do(self):
        def can(banks, i):
            return [k for k, v in edit.can(banks, i).items() if v]

        self.assertEqual((edit.last(SONGS), edit.last(["", ""])), (2, -1))
        self.assertEqual(can(SONGS, 0), ["down", "insert", "remove"])
        self.assertEqual(can(SONGS, 2), ["up", "insert", "remove"])
        self.assertEqual(can(SONGS, 3), [])
        self.assertEqual(can(["5", "", "9"], 1), ["remove"])


if __name__ == "__main__":
    unittest.main()
