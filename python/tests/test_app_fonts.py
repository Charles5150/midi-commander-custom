"""lib/appFonts: the configurator's own fonts come with it, and load."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import lib.appFonts as fonts  # noqa: E402


class TestFonts(unittest.TestCase):
    def test_every_file_and_its_licence_is_there(self):
        for name in fonts.FILES:
            self.assertTrue(os.path.isfile(os.path.join(fonts.FONT_DIR, name)), name)
        for licence in ("OFL-ibmplexsans.txt", "OFL-ibmplexmono.txt", "OFL-archivo.txt", "OFL-archivonarrow.txt"):
            self.assertTrue(os.path.isfile(os.path.join(fonts.FONT_DIR, licence)), licence)

    def test_every_role_names_a_file_it_loads(self):
        for name, file in fonts.FAMILIES.values():
            self.assertIn(file, fonts.FILES, name)

    @unittest.skipUnless(sys.platform == "darwin", "CoreText registers them on macOS")
    def test_they_load_on_macos(self):
        self.assertTrue(fonts.load())
        self.assertEqual(fonts.family("sans"), "IBM Plex Sans")


if __name__ == "__main__":
    unittest.main()
