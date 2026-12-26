"""launch.py: what it tells a user who is missing something."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import launch  # noqa: E402


class HelpForSystem(unittest.TestCase):
    def test_python_too_new_for_rtmidi(self):
        with mock.patch.object(launch.sys, "version_info", (3, 14, 0)), \
             mock.patch.object(launch.platform, "system", return_value="Windows"):
            text = launch.help_for_system("pip")
        self.assertIn("Python 3.12 from python.org", text)
        self.assertIn("C++ Build Tools", text)

    def test_ready_built_python_only_names_the_compiler(self):
        with mock.patch.object(launch.sys, "version_info", (3, 12, 7)), \
             mock.patch.object(launch.platform, "system", return_value="Linux"):
            text = launch.help_for_system("pip")
        self.assertNotIn("python.org", text)
        self.assertIn("libasound2-dev", text)

    def test_tk_on_each_system(self):
        for system, needle in (("Darwin", "brew install python-tk@"), ("Linux", "python3-tk"),
                               ("Windows", "tcl/tk")):
            with mock.patch.object(launch.platform, "system", return_value=system):
                self.assertIn(needle, launch.help_for_system("tk"))

    def test_venv_path_per_system(self):
        with mock.patch.object(launch.os, "name", "nt"):
            self.assertEqual(launch.venv_python().parts[-2:], ("Scripts", "python.exe"))
        with mock.patch.object(launch.os, "name", "posix"):
            self.assertEqual(launch.venv_python().parts[-2:], ("bin", "python"))


class MakeVenv(unittest.TestCase):
    """A .venv that no longer works, without installing anything."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.venv = Path(folder.name) / ".venv"
        for patch in (mock.patch.object(launch, "VENV", self.venv), mock.patch.object(launch, "say"),
                      mock.patch.object(launch, "STAMP", self.venv / "requirements.installed")):
            patch.start()
            self.addCleanup(patch.stop)

    def make(self):
        create = launch.venv.create
        with mock.patch.object(launch.venv, "create", side_effect=lambda *a, **k: create(*a, **{**k, "with_pip": False})) as made:
            launch.make_venv()
        return made.call_count

    def test_one_whose_python_is_gone_is_made_again(self):
        self.assertEqual(self.make(), 1)
        self.assertEqual(self.make(), 0)
        launch.STAMP.write_text("installed")
        python = launch.venv_python()
        python.unlink()
        if os.name != "nt":     # as an uninstalled Homebrew Python leaves it
            python.symlink_to(self.venv / "gone" / "python3")
        self.assertEqual(self.make(), 1)
        self.assertTrue(launch.runs("-c", ""))
        self.assertFalse(launch.STAMP.exists())     # and what it needs installed again

    def test_one_cut_short_before_pip_gets_it(self):
        self.make()
        self.assertFalse(launch.runs("-c", "import pip"))
        with mock.patch.object(launch.subprocess, "call", return_value=0) as call:
            launch.install()
        self.assertEqual([c.args[0][2] for c in call.call_args_list], ["ensurepip", "pip"])


if __name__ == "__main__":
    unittest.main()
