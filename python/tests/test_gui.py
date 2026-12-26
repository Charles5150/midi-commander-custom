"""The desktop configurator opens, shows every tab and saves what it loads.

It needs a display, so it runs only with GUI_TEST=1: CI runs it under
xvfb-run, and on a desktop

    GUI_TEST=1 python -m unittest python/tests/test_gui.py

opens the configurator's window for a few minutes; with pytest -n 4, four
windows at once, in under two.

Each CSV that comes with the tools is loaded, saved back from the editor's
fields, and must pack to the same bytes: whatever the editor does not show
or does not read back would be lost there.
"""
import glob
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib.configCsv import read_config_csv, write_sections  # noqa: E402
from lib.slotIO import pack_sections  # noqa: E402

CSVS = [os.path.join(ROOT, "demo-all-features.csv")] + sorted(glob.glob(os.path.join(ROOT, "templates", "*.csv")))


@unittest.skipUnless(os.environ.get("GUI_TEST") == "1", "needs a display: GUI_TEST=1")
class GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gui_configurator as g
        cls.app = g.MidiCommanderGUI()
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.saved_text = cls.app._config_text()     # nothing to ask about
        cls.app._on_close()

    def test_every_tab_shows(self):
        for name in self.app.tabview._name_list:
            with self.subTest(name):
                self.app.tabview.set(name)
                self.app.update()
                self.assertEqual(self.app.tabview.get(), name)

    def test_the_tabs_are_in_groups(self):
        import gui_configurator as g
        app = self.app
        pages = [p for _, group in g.TAB_SECTIONS for p in group]
        self.assertEqual(sorted(pages), sorted(app.tabview._name_list))
        app.tabview.set("Monitor")
        app.update()
        self.assertEqual((app.section_bar.get(), app.page_bar.get()), ("Play", "Monitor"))
        app._show_section("Edit")       # back to the page last open there
        app.update()
        self.assertIn(app.tabview.get(), dict(g.TAB_SECTIONS)["Edit"])
        app._show_section("Play")
        self.assertEqual(app.tabview.get(), "Monitor")
        menus = [app.menubar.entrycget(i, "label") for i in range(app.menubar.index("end") + 1)
                 if app.menubar.type(i) == "cascade"]
        self.assertEqual(menus, ["File", "Edit", "Pedal"])
        # The Play tabs are a dark stage, and leaving them brings the desk back
        self.assertTrue(app.stage_on)
        app._show_section("Settings")
        self.assertFalse(app.stage_on)

    def test_the_button_says_what_it_does(self):
        import gui_configurator as g
        app = self.app
        app.load_csv(CSVS[0])
        app.tabview.set("Buttons")
        app.bank_selector.set("1")
        app.on_bank_change("1")
        app.update()
        self.assertEqual(app.button_widgets["A"].name.cget("text"), "TRK1")
        self.assertEqual(app.button_widgets["A"].sum.cget("text"), "CC 6")
        app.button_widgets["A"].invoke()
        app.update()
        self.assertTrue(app.button_widgets["A"].chosen)
        self.assertEqual(app.says_label.cget("text"), "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the "
                         "next press. Lighting it switches off the others of group 1.")
        # Said again as the editor changes, before it is applied
        app.slot_editors[0].widgets["toggle"].deselect()
        app._say_button()
        self.assertIn("while held, and 0 on release", app.says_label.cget("text"))
        self.assertEqual(g.kind_of("PC"), "pc")

    def test_a_global_button_says_what_it_follows(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.tabview.set("Buttons")
        app.bank_selector.set("13")
        app.on_bank_change("13")
        app.button_widgets["D"].invoke()
        app.update()
        self.assertEqual(app.says_label.cget("text"), "Global: it is button D of bank 30. Pressed, it taps the tempo.")
        self.assertIn("bank 30. Held, it records a run of presses.", app.held_says_label.cget("text"))
        app.button_global.deselect()
        app._say_button()
        self.assertEqual(app.says_label.cget("text"), "Pressed, it does nothing yet.")

    def test_the_editor_in_three_parts(self):
        # When pressed, When held, Light and label, one under the other (#208):
        # both lists on show, each with its sentence
        app = self.app
        app.load_csv(CSVS[0])
        app.tabview.set("Buttons")
        app.bank_selector.set("1")
        app.on_bank_change("1")
        app.button_widgets["B"].invoke()
        app.update()
        self.assertEqual(len(app.slot_editors), 10)
        self.assertEqual(len(app.held_editors), 10)
        self.assertTrue(app.says_label.cget("text").startswith("Pressed"))
        self.assertTrue(app.held_says_label.cget("text").startswith("Held"))
        # A list when held left empty adds no row; one with a command does
        rows = len(app.df_long)
        had = app._press_row_found("df_long", app.editing_row) is not None
        if not had:
            app.apply_button_changes(silent=True)
            self.assertEqual(len(app.df_long), rows, "looking at a button adds nothing")
        app.held_editors[0].type_menu.set("CC")
        app.held_editors[0]._rebuild("CC")
        app._say_button()
        self.assertIn("Held, it sends", app.held_says_label.cget("text"))
        app.apply_button_changes(silent=True)
        row = app._press_row_found("df_long", app.editing_row)
        self.assertIsNotNone(row)
        self.assertEqual(app.df_long.at[row, "A_CommandType"], "CC")
        # Twice swaps the pressed list for the double press one, the held list stays
        app._set_press_mode("Double press")
        app.update()
        self.assertEqual(app.mode_switch.get(), "Twice")
        self.assertIsNone(app.instant_press)
        self.assertTrue(app.says_label.cget("text").startswith("Pressed twice"))
        self.assertEqual(app.held_editors[0].type_menu.get(), "CC")
        app._set_press_mode("Short press")
        app.update()

    def test_a_small_screen_reaches_everything(self):
        # 1366x768 less the taskbar (#206): the last thing in these tabs can be scrolled to
        app = self.app
        app.load_csv(CSVS[0])
        app.geometry("1366x728")
        for name, frame in (("Expression", app.exp_frame), ("Virtual Pedal", app.pedal_canvas.master)):
            with self.subTest(name):
                app.tabview.set(name)
                app.update()
                frame._parent_canvas.yview_moveto(1.0)
                app.update()
                last = frame.winfo_children()[-1]
                tab = app.tabview.tab(name)
                self.assertLessEqual(last.winfo_rooty() + last.winfo_height(),
                                     tab.winfo_rooty() + tab.winfo_height())
        app.geometry("1200x720")

    def test_what_a_write_changes(self):
        import subprocess
        import types
        out = lambda code, text: lambda script, *a: subprocess.CompletedProcess([], code, text, "")
        fake = types.SimpleNamespace(CHANGES_SHOWN=2, _slot_args=lambda: [])
        changes = self.app._changes_on_pedal.__func__
        fake._change_lines = types.MethodType(self.app._change_lines.__func__, fake)
        fake._run_tool = out(1, 'Slot 1 holds "X". Writing /tmp/a.csv to it changes:\nA\nB\nC\n3 changes\n')
        self.assertEqual(changes(fake, "/tmp/a.csv"),
                         'Slot 1 holds "X". Writing these settings to it changes:\n• A\n• B\n• … and 1 more\n3 changes')
        fake._run_tool = out(0, 'Slot 1 holds "X", already exactly this configuration: writing changes nothing.\n')
        self.assertTrue(changes(fake, "/tmp/a.csv").endswith("writing changes nothing."))
        fake._run_tool = out(3, "No matching MIDI device found: none\n")
        self.assertEqual(changes(fake, "/tmp/a.csv"),
                         "Could not read the pedal to say what changes. No matching MIDI device found: none")
        # #257: what the firmware is too old for, before the changes
        from lib.firmwareNeeds import ADVICE
        fake._run_tool = lambda script, *a: subprocess.CompletedProcess(
            [], 1, "Slot 2 holds no configuration: writing puts all of it there.\n",
            f"This pedal runs firmware 1.50, too old for part of this configuration:\n- Timer needs 1.66: Global\n{ADVICE}\n"
            "Kept slot 2 as x\n")
        self.assertEqual(changes(fake, "/tmp/a.csv"),
                         "This pedal runs firmware 1.50, too old for part of this configuration:\n"
                         f"\u2022 Timer needs 1.66: Global\n{ADVICE}\n\n"
                         "Slot 2 holds no configuration: writing puts all of it there.")

    def test_a_bank_cut_for_want_of_its_msb(self):
        # #283: beside the command as it is typed, and before a write
        from unittest import mock
        import gui_configurator as g
        app = self.app
        win = g.ctk.CTkToplevel(app)
        ed = g.SlotEditor(win, "A", {"CommandType": "PC", "BankSelect_(PC)": "300"})
        text = lambda: ed.bank_note.cget("text")
        self.assertEqual(text(), "(only 44 is sent: tick Send bank MSB for 300)")
        ed.widgets["force"].toggle()
        self.assertIn("Force goes without", text())
        ed.widgets["force"].toggle()
        ed.widgets["bank_msb"].toggle()
        self.assertEqual(text(), "")
        win.destroy()

        app.load_csv(CSVS[0])
        row = app.df_buttons.index[0]
        app.df_buttons = app.df_buttons.astype(object)
        for col, value in (("A_CommandType", "PC"), ("A_BankSelect_(PC)", "300"), ("A_BankSelectHighByte_(PC)", "N"),
                           ("A_KeyMode_(Key)", ""), ("A_Off", "")):
            app.df_buttons.at[row, col] = value
        with mock.patch.object(app, "_collect"), mock.patch.object(app, "_changes_on_pedal", return_value="CHANGES"), \
                mock.patch.object(app, "_run_tool") as run, \
                mock.patch.object(g.messagebox, "askyesno", return_value=False) as ask:
            app.flash_device()
        run.assert_not_called()
        self.assertIn("300 goes out as 44", ask.call_args.args[1])
        self.assertIn("\n\nCHANGES", ask.call_args.args[1])
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_calibration_sweep_is_checked(self):
        # Readings as the live view would bring them in, without a pedal
        app = self.app
        app.tabview.set("Expression")
        w = app.exp_widgets[0]
        app._calibrate_toggle(0)
        for raw in [100] * 5 + list(range(100, 4000, 100)) + [4000] * 5:
            app.calibrating[0].append(raw)
        app._sweep_draw(w, app.calibrating[0])
        app._calibrate_toggle(0)
        app.update()
        self.assertEqual((w["min"].get(), w["max"].get()), ("217", "3883"))
        self.assertIn("looks right", w["verdict"].cget("text"))
        app._calibrate_toggle(0)
        app.calibrating[0].extend([0, 2, 1, 3] * 10)
        app._calibrate_toggle(0)
        self.assertIn("TRS", w["verdict"].cget("text"))
        self.assertEqual(w["min"].get(), "217")         # left as it was

    def test_the_monitor_follows_the_inputs(self):
        import time
        from unittest import mock
        import gui_configurator as g
        app = self.app
        there = ["Keys", "Pedal"]

        def open_input(name, callback=None):
            port = mock.Mock(spec=["close", "closed"])
            port.name = name
            return port

        def wait(text):
            end = time.monotonic() + 5
            while app.lbl_monitor.cget("text") != text and time.monotonic() < end:
                app.update()
                time.sleep(0.01)
            self.assertEqual(app.lbl_monitor.cget("text"), text)
        with mock.patch.object(g.midi_monitor.mido, "get_input_names", lambda: list(there)), \
                mock.patch.object(g.midi_monitor.mido, "open_input", open_input):
            app._monitor_toggle()
            wait("listening to 2 inputs")
            app.monitor_port.set("Pedal")
            app._monitor_filter_changed()
            there.remove("Pedal")
            wait("listening to 1 input")
            self.assertEqual(app.monitor_port.get(), "Pedal")
            self.assertIn("Pedal", app.monitor_port.cget("values"))
            there += ["Pedal", "Pads"]
            wait("listening to 3 inputs")
            self.assertEqual(app.monitor_port.cget("values"), [g.MONITOR_ALL_PORTS, "Keys", "Pedal", "Pads"])
            app.monitor_port.set(g.MONITOR_ALL_PORTS)
            app._monitor_filter_changed()
            # A note is still there once the clock has run for a while
            app._monitor_clear()
            m, e = g.midi_monitor.mido.Message, g.midi_monitor.Entry
            app.monitor.queue.append(e(0.0, "Keys", m("note_on", note=61)))
            app.monitor.queue.extend(e(1.0 + i / 48, "Pads", m("clock")) for i in range(g.midi_monitor.KEEP + 10))
            wait(f"listening to 3 inputs  \u2014  {g.midi_monitor.KEEP + 1} messages, 1 shown")
            app._monitor_filter_changed()
            self.assertIn("Note On 61", app.monitor_text.get("1.0", "end"))
            app._monitor_clear()
            app._monitor_toggle()

    def test_the_self_test(self):
        # The live poll's rounds, against a make believe pedal on 1.40
        import types
        app = self.app
        app.tabview.set("Virtual Pedal")
        answers = iter([
            {"presses": [0] * 10, "bounces": [0] * 10, "down": [False] * 10},
            {"presses": [3] + [1] * 9, "bounces": [1] + [0] * 9, "down": [False] * 10},
        ])
        asked = []
        app.live = types.SimpleNamespace(self_test=lambda on, leds=0, timeout=1: asked.append((on, leds)) or
                                         (next(answers) if on else None))
        app._self_test_toggle()
        app._self_test_step([(2000, 64), (0, 0)])
        app._self_test_step([(2001, 64), (0, 0)])
        self.assertIn("1: 3 (1 bounced)", app.lbl_self_test.cget("text"))
        self.assertEqual(asked[0], (True, 1), "the first LED lit")
        app._self_test_toggle()
        self.assertEqual(asked[-1][0], False, "ended on the pedal")
        self.assertIn("Switch 1 bounced 1 time in 3 presses", app.lbl_self_test.cget("text"))
        self.assertIsNone(app.self_test)
        app.live = None

    def test_the_live_view_says_whether_it_is_on(self):
        import time
        from unittest import mock
        import gui_configurator as g
        app = self.app
        app.load_csv(CSVS[0])

        def pedals(timeout=0.5):
            if fails:
                raise fails[0]
            return [(1000, 31), (2000, 62)]
        fails = []
        pedal = mock.MagicMock(get_version=lambda *a: "1.40", get_pedals=pedals,
                               get_state=lambda timeout=1: {"leds": [0] * 10, "asleep": False, "frame": None})
        pedal.__enter__.return_value = pedal

        def wait(done, seconds=5):
            end = time.monotonic() + seconds
            while not done() and time.monotonic() < end:
                app.update()
                time.sleep(0.005)
            self.assertTrue(done())

        def shown():
            return (app.lbl_live.cget("text"), app.btn_live.cget("text"), app.exp_widgets[0]["cal"].cget("state"))
        on = ("connected, firmware 1.40", "Disconnect", "normal")
        with mock.patch.object(g, "MidiCommander", return_value=pedal), mock.patch.object(g, "LIVE_LOST_S", 0.2), \
                mock.patch.object(g.traceback, "print_exc"), mock.patch.object(app, "_read_newest"), \
                mock.patch.object(app, "_offer_update"):
            app._live_toggle()
            self.assertEqual(shown(), on)
            app.load_csv(CSVS[0])                       # makes the Expression tab again
            self.assertEqual(shown(), on)
            wait(lambda: app.exp_widgets[0]["raw"].cget("text") == "raw 1000")

            # Off and on at once: one round at a time, not two
            app._live_toggle()
            self.assertEqual(shown(), ("not connected", "Connect live view", "disabled"))
            app._live_toggle()
            waiting = [app.tk.eval(f"after info {{{i}}}") for i in app.tk.eval("after info").split()]
            self.assertEqual(len([w for w in waiting if "_live_poll" in w]), 1, waiting)

            # A switch it did not answer is only that, once it answers again
            app.lbl_pedal_live.configure(text="the pedal did not answer")
            app.pedal_shown["note"] = None
            wait(lambda: app.lbl_pedal_live.cget("text") == "connected, firmware 1.40")

            # Silent for a while, or its port gone: no longer connected, and why
            for failure, why in ((g.DeviceTimeout("none"), "the pedal stopped answering"),
                                 (OSError("port gone"), "the connection to the pedal was lost")):
                fails[:] = [failure]
                wait(lambda: app.live is None)
                self.assertEqual(shown(), (why, "Connect live view", "disabled"))
                self.assertEqual(app.lbl_pedal_live.cget("text"), why)
                self.assertIsNone(app.live_poll)
                fails.clear()
                app._live_toggle()
                self.assertEqual(shown(), on)
            app._live_toggle()
        self.assertIsNone(app.live)

    def test_alternate_label_source(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.load_button_commands(0, "1")
        self.assertEqual(app.on_label_source.value(), "Toggle state")
        app.tabview.set("Buttons")
        app.on_label_source.set("Bank Down held")
        app.update()
        for menu in (app.on_label_source, app.group):
            self.assertTrue(menu.winfo_ismapped())
            self.assertGreaterEqual(menu.winfo_width(), menu.winfo_reqwidth())
        app._set_press_mode("Long press")
        app._set_press_mode("Short press")
        self.assertEqual(app.on_label_source.value(), "Bank Down held")
        app.load_button_commands(8, "1")
        self.assertEqual(app.on_label_source.value(), "Toggle state")
        app.on_label_source.set("Bank Up held")
        app.apply_button_changes(silent=True)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "labels.csv")
            app._write_csv(path)
            app.load_csv(path)
            for idx, btn, source in [(0, "1", "Bank Down held"), (8, "1", "Bank Up held"), (1, "2", "Toggle state")]:
                app.load_button_commands(idx, btn)
                self.assertEqual(app.on_label_source.value(), source)
            # A device dump spells out the default. Just opening a button must not change it.
            app.df_buttons.at[2, "On_Label_Source"] = "Toggle state"
            app.load_button_commands(2, "3")
            app.apply_button_changes(silent=True)
            self.assertEqual(app.df_buttons.at[2, "On_Label_Source"], "Toggle state")
        app.load_csv(CSVS[0])

    def test_off_after_hold_checkbox(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.load_button_commands(0, "1")
        self.assertEqual(app.off_after_hold.value(), "N")
        app.off_after_hold.select()
        app.apply_button_changes(silent=True)
        app.load_button_commands(1, "2")
        self.assertEqual(app.off_after_hold.value(), "N")
        app.load_button_commands(0, "1")
        self.assertEqual(app.off_after_hold.value(), "Y")

    def test_a_new_note_can_be_heard(self):
        import customtkinter as ctk
        import gui_configurator as g
        frame = ctk.CTkFrame(self.app)
        try:
            ed = g.SlotEditor(frame, "A", {})
            ed._chosen("Note")
            self.assertEqual(ed.values()["Velocity_(Note)"], "100")
            ed._chosen("CC")
            self.assertEqual(ed.values()["OnValue_(CC/PB)"], "127")
            # One from a file with none stays as it is
            old = g.SlotEditor(frame, "B", {"CommandType": "Note", "Number_(PC/CC/Note)": "60"})
            self.assertEqual(old.values()["Velocity_(Note)"], "")
        finally:
            frame.destroy()

    def test_a_command_from_the_device_dictionary(self):
        import lib.deviceDictionary as dd
        self.app.load_csv(os.path.join(ROOT, "templates", "HX_Stomp.csv"))
        self.app.load_button_commands(0, "1")
        self.app.update()
        editor = self.app.slot_editors[-1]
        self.assertEqual(editor.values()["CommandType"], "")
        hx = dd.BY_NAME["HX Stomp"]
        editor.pick(hx, next(e for e in hx["commands"] if e["name"] == "FS4"))
        self.app.update()
        v = editor.values()
        self.assertEqual((v["CommandType"], v["Channel_(PC/CC/Note/PB)"], v["Number_(PC/CC/Note)"],
                          v["OnValue_(CC/PB)"], v["OffValue_(CC)"], v["Toggle_(CC/PB/Note)"]),
                         ("CC", "1", "52", "127", "0", "Y"))
        self.assertEqual(editor.name_label.cget("text"), "HX Stomp: FS4")

    def test_a_value_from_the_tempo(self):
        """Value on Tempo (1.61) shows two BPMs, 60 and 180 at first, and
        going back to Set gives By and Top their own values again."""
        self.app.load_csv(CSVS[0])
        self.app.load_button_commands(0, "1")
        self.app.update()
        editor = self.app.slot_editors[-1]
        editor.initial = {"CommandType": "Value", "Number_(PC/CC/Note)": "2", "KeyMode_(Key)": "Set",
                          "OnValue_(CC/PB)": "5", "OffValue_(CC)": "20"}
        editor.type_menu.set("Value")
        editor._rebuild("Value")
        editor._remode("Value", "Tempo")
        v = editor.values()
        self.assertEqual((v["Number_(PC/CC/Note)"], v["KeyMode_(Key)"], v["OnValue_(CC/PB)"], v["OffValue_(CC)"]),
                         ("2", "Tempo", "60", "180"))
        editor.widgets["vartop"].delete(0, "end")
        editor.widgets["vartop"].insert(0, "400")
        self.assertEqual(editor.values()["OffValue_(CC)"], "284")
        editor._remode("Value", "Set")
        v = editor.values()
        self.assertEqual((v["KeyMode_(Key)"], v["OnValue_(CC/PB)"], v["OffValue_(CC)"]), ("Set", "", "127"))

    def test_a_map_entry_made_a_run_has_a_bank(self):
        app = self.app
        app.load_csv(CSVS[0])
        w = app.midi_map_widgets[0]
        self.assertEqual(w["Run_Bank"].value(), "")
        w["Out_Type"].set("Run")
        w["Out_Type"].cget("command")("Run")
        self.assertEqual((w["Run_Bank"].value(), w["Run_Button"].value()), ("0", "1"))

    def test_a_cheat_sheet_of_what_is_edited(self):
        from unittest import mock
        import gui_configurator as g
        self.app.load_csv(os.path.join(ROOT, "templates", "HX_Stomp.csv"))
        self.app.update()
        with mock.patch.object(g.webbrowser, "open") as browser:
            self.app.cheat_sheet()
        page = browser.call_args.args[0][len("file://"):]
        with open(page, encoding="utf-8") as f:
            self.assertIn("HX Stomp: Snapshot 1", f.read())
        os.remove(page)

    def test_undo_and_redo(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        self.assertFalse(app.undo.can_undo)
        app.bank_selector.set("2")
        app.on_bank_change("2")
        row = app.df_buttons.index[(app.df_buttons["Bank_Number"].map(str).str.strip() == "2")
                                   & (app.df_buttons["Button_Identifier"].map(str).str.strip() == "B")][0]
        app.load_button_commands(row, "B")
        large = app.bank_widgets[0][0]
        before = large.get()
        large.delete(0, "end")
        large.insert(0, "UNDO")
        app._note_change()                  # as the watch every second does
        self.assertTrue(app.undo.can_undo)
        self.assertEqual(app.lbl_state.cget("text"), "Unsaved changes")
        app.undo_change()
        self.assertEqual(app.bank_widgets[0][0].get(), before)
        self.assertEqual(app.lbl_state.cget("text"), "")
        self.assertEqual(app.bank_selector.get(), "2")          # where it was
        self.assertEqual(app.editing_button[1], "B")
        self.assertEqual(app.edit_menu.entrycget("Redo", "state"), "normal")
        app.redo_change()
        self.assertEqual(app.bank_widgets[0][0].get(), "UNDO")
        app._note_change()
        self.assertFalse(app.undo.can_redo)     # the redone step is no new change
        app.load_csv(CSVS[0])               # back as it was, for the other tests
        self.assertFalse(app.undo.can_undo)

    def test_looking_at_a_button_changes_nothing(self):
        # A CC with an Off of 128, which shows as empty, and PCs with no Force
        app = self.app
        app.load_csv(next(c for c in CSVS if c.endswith("HX_Stomp.csv")))
        app.update()
        text = app._config_text()
        rows = app.df_buttons
        self.assertTrue((rows["A_OffValue_(CC)"].map(str) == "128").any())
        for bank in ("0", "1"):
            app.bank_selector.set(bank)
            app.on_bank_change(bank)
            app.enter_bank_selector.set(bank)
            app._on_enter_bank_change(bank)
            for button in "1234ABCD":
                app.button_widgets[button].invoke()
                app._note_change()
        self.assertEqual(app._config_text(), text)
        self.assertFalse(app.undo.can_undo)
        self.assertEqual(app.lbl_state.cget("text"), "")

        # What is undone can still be redone after looking at another button
        large = app.bank_widgets[0][0]
        large.delete(0, "end")
        large.insert(0, "REDO")
        app._note_change()
        app.undo_change()
        app.button_widgets["1"].invoke()
        app.button_widgets["2"].invoke()
        app.redo_change()
        self.assertEqual(app.bank_widgets[0][0].get(), "REDO")

        # And a value typed over and typed back is as it was written
        row = next(i for i in rows.index if str(rows.at[i, "A_OffValue_(CC)"]) == "128")
        app.load_csv(next(c for c in CSVS if c.endswith("HX_Stomp.csv")))
        bank, button = (str(app.df_buttons.at[row, c]).strip() for c in ("Bank_Number", "Button_Identifier"))
        app.bank_selector.set(bank)
        app.on_bank_change(bank)
        app.button_widgets[button].invoke()
        off = app.slot_editors[0].widgets["off"]
        off.insert(0, "5")
        app._note_change()
        self.assertEqual(app.df_buttons.at[row, "A_OffValue_(CC)"], "5")
        off.delete(0, "end")
        app._note_change()
        self.assertEqual(app._config_text(), text)
        app.load_csv(CSVS[0])

    def test_changes_not_on_the_pedal(self):
        # #207: after a slot is read or written, the header counts what is not on it
        from types import SimpleNamespace
        from unittest import mock
        import gui_configurator as g
        app = self.app
        app.load_csv(CSVS[0])
        app._pedal_holds("2")               # as a read of slot 2 does
        app.update()
        self.assertEqual(app.lbl_pedal.winfo_manager(), "")
        large = app.bank_widgets[0][0]
        before = large.get()
        large.delete(0, "end")
        large.insert(0, "AWAY")
        app._note_change()
        app.update()
        self.assertEqual(app.lbl_pedal.cget("text"), "1 change not on the pedal")
        self.assertEqual(app.lbl_pedal.winfo_manager(), "pack")
        with mock.patch.object(g.messagebox, "askyesno", return_value=False) as ask:
            app.show_not_on_pedal()
        self.assertIn("Slot 2 holds", ask.call_args.args[1])
        self.assertIn(f"{before} -> AWAY", ask.call_args.args[1])
        # Written: nothing left
        app.slot_selector.set("2")
        done = SimpleNamespace(returncode=0, stdout="Configuration slot 2 written\n", stderr="")
        with mock.patch.object(app, "_run_tool", return_value=done), \
                mock.patch.object(g.messagebox, "askyesno", return_value=True), \
                mock.patch.object(g.messagebox, "showinfo"):
            app.flash_device()
        app.update()
        self.assertEqual(app.not_on_pedal, [])
        self.assertEqual(app.lbl_pedal.winfo_manager(), "")
        # Part of it left out by older firmware: what the pedal holds is not known
        large.delete(0, "end")
        large.insert(0, "AGAIN")
        warned = SimpleNamespace(returncode=0, stdout="WARNING: double press needs firmware 0.26 or later\n", stderr="")
        with mock.patch.object(app, "_run_tool", return_value=warned), \
                mock.patch.object(g.messagebox, "askyesno", return_value=True), \
                mock.patch.object(g.messagebox, "showinfo"):
            app.flash_device()
        self.assertIsNone(app.on_pedal)
        self.assertEqual(app.lbl_pedal.winfo_manager(), "")
        app.slot_selector.set("Active")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_what_the_pedal_holds_is_forgotten_once_erased(self):
        from types import SimpleNamespace
        from unittest import mock
        import gui_configurator as g
        app = self.app
        erased = "Erasing Flash Settings\nErase Complete\n"

        def tool(code, said):
            return mock.patch.object(app, "_run_tool", return_value=SimpleNamespace(
                returncode=code, stdout=said, stderr=""))

        def flash(code, said):
            app.load_csv(CSVS[0])
            app._pedal_holds("Active")
            with tool(code, said), mock.patch.object(app, "_changes_on_pedal", return_value=""), \
                    mock.patch.object(g.messagebox, "askyesno", return_value=True), \
                    mock.patch.object(g, "HERE", self.folder), \
                    mock.patch.object(g.messagebox, "showerror") as error:
                app.flash_device()
            error.assert_called_once()
            return error.call_args.args[1]

        def restore(code, said):
            app._pedal_holds("Active")
            with tool(code, said), mock.patch.object(g.messagebox, "askyesno", return_value=True), \
                    mock.patch.object(g.filedialog, "askdirectory", return_value=self.folder), \
                    mock.patch.object(g.messagebox, "showerror"), \
                    mock.patch.object(g.messagebox, "showwarning") as warning, \
                    mock.patch.object(g.messagebox, "showinfo") as info:
                app.restore_slots()
            return warning, info

        with tempfile.TemporaryDirectory() as self.folder:
            open(os.path.join(self.folder, "slot1.csv"), "w").close()
            flash(1, "No matching MIDI device found: none\n")
            self.assertIsNotNone(app.on_pedal)          # nothing was touched
            flash(3, erased + "Device stopped responding: none\n")
            self.assertIsNone(app.on_pedal)
            self.assertIsNone(app.not_on_pedal)
            said = flash(4, erased + "ERROR: the pedal went away in the middle of the write: no answer. "
                                     "The slot is incomplete: flash it again.\n")
            self.assertIn("slot is incomplete", said)
            self.assertIsNone(app.on_pedal)

            restore(1, "No matching MIDI device found: none\n")
            self.assertIsNotNone(app.on_pedal)
            _, info = restore(0, erased + "Restored 1 configuration(s)\n")
            self.assertIsNone(app.on_pedal)
            self.assertEqual(info.call_args.args[1], "Restored 1 configuration(s)")
            # What an older firmware left out is said, and once
            old = "  WARNING: double press needs firmware 0.26 or later; writing everything else\n"
            warning, info = restore(0, old + erased + old + erased + "Restored 2 configuration(s)\n")
            info.assert_not_called()
            self.assertEqual(warning.call_args.args[1].count("needs firmware 0.26"), 1)

    def test_a_pedal_in_zones(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        w = app.exp_widgets[1]
        w["output"].set("Zones")
        w["zones"].set("3")
        w["zone_1"].set("A")
        w["zone_3"].set("C")
        w["zone_4"].set("D")                # past the third: not kept
        app._collect()
        self.assertEqual(app.df_exp.at[1, "Zones"], "A None C")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_middle_points_taken_from_the_pedal(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        w = app.exp_widgets[0]
        self.assertEqual(w["middle"].get(), "")
        for raw in (2900, 3670, 3820):
            w["last_raw"] = raw             # as the live view leaves it
            app._take_point(0)
        self.assertEqual(w["middle"].get(), "2900 3670 3820")
        app._collect()
        self.assertEqual(app.df_exp.at[0, "Middle_Points"], "2900 3670 3820")
        w["last_raw"] = 1000
        app._take_point(0)                  # a fourth starts again
        self.assertEqual(w["middle"].get(), "1000")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_bank_switch_momentary_when_held(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        app._on_bank_switch_change("Up / Short")
        self.assertFalse(app.bank_switch_hold.get())
        app.bank_switch_hold.select()
        app._on_bank_switch_change("Up / Long")           # keeps what was set
        self.assertIsNone(app.bank_switch_hold, "only the short press has it")
        rows = app.df_bank_switch.set_index(["Switch", "Press"])["Momentary_Hold"]
        self.assertEqual(rows[("Up", "Short")], "Y")
        self.assertEqual(rows[("Down", "Short")], "N")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_ramp_and_an_lfo_from_the_current_value(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        editor = app.power_on_editors[0]
        for kind in ("Ramp", "LFO"):
            editor.type_menu.set(kind)
            editor._rebuild(kind)
            self.assertEqual(editor.values()["OffValue_(CC)"], "", kind)
            editor.widgets["from"].set("Current")
            self.assertEqual(editor.values()["OffValue_(CC)"], "Current", kind)
            app.update()
            self.assertLess(editor.params.winfo_reqwidth(), 900, kind)
            editor.initial = editor.values()
            editor._rebuild(kind)
            self.assertEqual(editor.widgets["from"].value(), "Current", kind)
            editor.widgets["from"].set("Fixed")
            editor.initial = editor.values()
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_timer(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        editor = app.power_on_editors[0]
        editor.type_menu.set("Timer")
        editor._rebuild("Timer")
        self.assertEqual(editor.values()["KeyMode_(Key)"], "Stopwatch")
        editor._remode("Timer", "Countdown")
        editor.widgets["timermin"].set("12")
        editor.widgets["timersec"].set("30")
        editor.initial = editor.values()
        editor._rebuild("Timer")
        values = editor.values()
        self.assertEqual((values["CommandType"], values["KeyMode_(Key)"], values["OnValue_(CC/PB)"],
                          values["OffValue_(CC)"]), ("Timer", "Countdown", "12", "30"))
        app.update()
        self.assertLess(editor.params.winfo_reqwidth(), 900)
        editor._remode("Timer", "Reset")
        self.assertNotIn("timermin", editor.widgets)
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_the_power_on_list_follows_a_moved_bank(self):
        app = self.app
        app.load_csv(CSVS[0])
        for column, value in (("A_CommandType", "Macro"), ("A_Number_(PC/CC/Note)", "1"),
                              ("A_OnValue_(CC/PB)", "12"), ("A_KeyMode_(Key)", "Short")):
            app.df_power_on.at[0, column] = value
        app._fill_power_on()
        off = app.df_global.index[app.df_global["Label"] == "Clock_Off_Banks"][0]
        app.global_widgets[off].delete(0, "end")
        app.global_widgets[off].insert(0, "12")
        app.move_bank(12, 3)
        self.assertEqual(str(app.df_global.at[off, "Value"]), "3")
        self.assertEqual(app.global_widgets[off].get(), "3")
        self.assertEqual(str(app.df_power_on.at[0, "A_OnValue_(CC/PB)"]), "3")
        # Its editors show it too, and do not write the old bank back
        app._collect()
        self.assertEqual(str(app.df_power_on.at[0, "A_OnValue_(CC/PB)"]), "3")

    def test_a_file_that_is_no_configuration_is_refused(self):
        from unittest import mock
        import gui_configurator as g
        from lib.songFile import save_song
        app = self.app
        app.load_csv(CSVS[1])
        app.update()
        text, name, path = app._config_text(), app.loaded_name, app.current_csv_path
        with tempfile.TemporaryDirectory() as folder:
            for file, content in (("other.csv", "Date,Amount\n1/1/2026,20\n"),
                                  ("a.song.csv", save_song(read_config_csv(CSVS[0]), 12))):
                with open(os.path.join(folder, file), "w", encoding="utf-8") as f:
                    f.write(content)
                with self.subTest(file), mock.patch.object(g, "messagebox") as box:
                    app.load_csv(os.path.join(folder, file))
                    self.assertIn("this is", box.showerror.call_args[0][1])
                    # Or Save would write what is open over that file
                    self.assertEqual((app._config_text(), app.loaded_name, app.current_csv_path), (text, name, path))
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_power_on_list(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        self.assertEqual(len(app.power_on_editors), 10)
        app.power_on_editors[0].type_menu.set("PC")
        app.power_on_editors[0]._rebuild("PC")
        app._collect()
        self.assertEqual(app.df_power_on.loc[0, "A_CommandType"], "PC")
        self.assertIn("PowerOn_Settings", app._config_text())
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_previous_versions_of_the_slots(self):
        import shutil
        import tempfile
        from lib.configPacker import pack_config, pack_flash_image
        from lib.configCsv import read_config_csv
        from lib.slotHistory import keep
        app = self.app
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        os.environ["MIDI_COMMANDER_HISTORY"] = folder
        self.addCleanup(os.environ.pop, "MIDI_COMMANDER_HISTORY")
        sections = read_config_csv(CSVS[0])
        path = keep(2, pack_config(sections), pack_flash_image(sections))
        self.assertEqual(os.path.dirname(path), folder)

        # The write passes where to keep the slot
        seen = []
        app_run = app._run_tool
        app._run_tool = lambda script, *a: seen.append(a) or __import__("subprocess").CompletedProcess([], 0, "x\n", "")
        try:
            app._changes_on_pedal("/tmp/a.csv")
        finally:
            app._run_tool = app_run
        self.assertEqual(seen[0][1:3], ("--keep", folder))

        flashed = []
        app.flash_device = lambda: flashed.append(app.slot_selector.get())
        self.addCleanup(lambda: (delattr(app, "flash_device"), app.slot_selector.set("Active")))
        app.saved_text = app._config_text()
        app.previous_versions()
        app.update()
        win = [w for w in app.winfo_children() if isinstance(w, __import__("customtkinter").CTkToplevel)][-1]
        buttons = {b.cget("text"): b for b in self._all(win) if isinstance(b, __import__("customtkinter").CTkButton)}
        self.assertIn("Write Back to Slot 3", buttons)
        buttons["Write Back to Slot 3"].invoke()
        app.update()
        self.assertEqual(flashed, ["3"])
        self.assertEqual(app.loaded_name, os.path.basename(path))
        self.assertIsNone(app.current_csv_path)        # saving asks where: the kept file stays
        app.load_csv(CSVS[0])

    @classmethod
    def _all(cls, widget):
        for child in widget.winfo_children():
            yield child
            yield from cls._all(child)

    def test_a_song_saved_and_loaded(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.bank_selector.set("12")
        app.on_bank_change("12")
        with tempfile.TemporaryDirectory() as tmp:
            song = os.path.join(tmp, "s.song.csv")
            app.save_song(song)
            app.bank_selector.set("20")
            app.on_bank_change("20")
            app.load_song(song, ask=False)
        app.update()
        self.assertEqual(app.bank_selector.get(), "20")
        names = app.df_banks.set_index("Bank_Number")
        self.assertEqual(names.at["20", "Bank_Name_Large"], "S01")
        self.assertTrue(app._unsaved())
        buttons = app.df_buttons
        self.assertEqual(buttons[(buttons["Bank_Number"] == "20") & (buttons["Button_Identifier"] == "1")]["Label"].iloc[0], "REC")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_setlist_imported(self):
        app = self.app
        app.load_csv(os.path.join(ROOT, "templates", "AbleSet.csv"))
        app._pick_setlist("Setlist 3")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "friday.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("Title,BPM\nHeroes,112\nAbleSet,\n")
            app.import_setlist(path, ask=False)
        app.update()
        self.assertEqual(app.setlist_shown, 3)
        self.assertEqual(app.setlist_name.get(), "friday")
        app._keep_setlist()
        self.assertEqual(app.setlist_lists[3], ("friday", [2, 0]))
        self.assertEqual(app.df_banks.set_index("Bank_Number").at["2", "Bank_Name_Large"], "HERO")
        self.assertTrue(app._unsaved())
        app.load_csv(CSVS[0])               # back as it was, for the other tests
        app._pick_setlist("Setlist 1")

    def test_opening_a_file_redraws_little(self):
        # On macOS each widget appearing on a hidden tab redrew all on show:
        # 3,040 times for the demo, some seven seconds (#253)
        import tkinter as tk
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        shown = {str(w): w.grid_info() for w in app.grid_slaves()}
        size = (app.winfo_width(), app.winfo_height())
        app.bank_selector.focus_set()
        focus = app.focus_lastfor()      # focus_get is None with another window in front
        probe = tk.Frame(app.tabview, width=2, height=2)
        probe.place(x=0, y=0)
        app.update()
        seen = []
        probe.bind("<Expose>", seen.append)
        try:
            app.load_csv(CSVS[0])
            app.update()
            self.assertLess(len(seen), 100)
        finally:
            probe.destroy()
        # All back where it was
        self.assertEqual({str(w): w.grid_info() for w in app.grid_slaves()}, shown)
        self.assertEqual((app.winfo_width(), app.winfo_height()), size)
        self.assertEqual(app.focus_lastfor(), focus)
        self.assertTrue(app.tabview.winfo_viewable())
        # And when the file cannot be filled in
        with self.assertRaises(ValueError):
            with app._out_of_view():
                raise ValueError
        self.assertEqual({str(w): w.grid_info() for w in app.grid_slaves()}, shown)

    def test_song_midi(self):
        app = self.app
        app.load_csv(CSVS[0])
        app._pick_setlist("Setlist 3")       # empty in the demo: says so, no error to click
        win = app.song_midi()
        app.update()
        self.assertEqual(win.song_midi_text, "")
        win.destroy()
        app._pick_setlist("Setlist 1")
        win = app.song_midi()
        app.update()
        self.assertTrue(win.song_midi_text.startswith("// 1. "))
        self.assertIn("B0 20", win.song_midi_text)
        win.destroy()

    def test_a_rig(self):
        from unittest import mock
        import gui_configurator as g
        app = self.app
        app.saved_text = app._config_text()
        app.rig_wizard()
        win = app.rig_window
        (main, ch1, _), (other, ch2, follow) = win.rows[:2]
        main.set("HX Stomp")
        other.set("TimeLine")
        with mock.patch.object(g.messagebox, "showinfo") as info:
            win.make()
        app.update()
        self.assertIn("Bank 29 holds the TimeLine's FS, in place of the HX Stomp's 10C.", info.call_args.args[1])
        banks = app.df_banks.set_index("Bank_Number")
        self.assertEqual(banks.at["29", "Bank_Info_Small"], "TimeLine")
        self.assertTrue(app._unsaved())
        self.assertIn("not saved to a file yet", app.lbl_file.cget("text"))
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_start_empty(self):
        app = self.app
        app.load_csv(CSVS[0])
        app._note_change()
        self.assertEqual(app.setlist_off.cget("text"), "")      # the demo follows its setlist
        app.start_empty()
        app.update()
        app._note_change()
        self.assertIn("not saved to a file yet", app.lbl_file.cget("text"))
        self.assertFalse(app._unsaved())
        self.assertIn("Follow the setlist is off", app.setlist_off.cget("text"))
        self.assertEqual(set(app.df_buttons["Label"].fillna("")), {""})
        app.load_csv(CSVS[0])

    def test_many_banks_at_once(self):
        from unittest import mock
        import gui_configurator as g
        app = self.app
        app.load_csv(CSVS[0])
        app.bank_selector.set("3")
        app.on_bank_change("3")

        def at(bank, button, col):
            b = app.df_buttons
            return str(b[(b["Bank_Number"].map(str).str.strip() == bank) & (b["Button_Identifier"] == button)][col].iloc[0])
        row = app.df_buttons.index[(app.df_buttons["Bank_Number"] == "3") & (app.df_buttons["Button_Identifier"] == "3")][0]
        app.load_button_commands(row, "3")
        before = [at(b, "3", "A_CommandType") for b in ("4", "5", "6")]
        app.copy_to_banks()
        win = app.bulk_window
        win.first.set("4")
        win.last.set("6")
        win.count_up.select()
        win.ok()
        app.update()
        self.assertEqual([at(b, "3", "A_Number_(PC/CC/Note)") for b in ("4", "5", "6")], ["8", "9", "10"])
        self.assertEqual(app.bank_selector.get(), "3")
        self.assertEqual(app.editing_button[1], "3")
        self.assertEqual(app.bulk_said, "Button 3 copied to banks 4-6")

        app.replace_commands()
        win = app.bulk_window
        win.channel.set("5")
        win.new_channel.set("6")
        with mock.patch.object(g.messagebox, "showinfo") as info:
            win.ok()
        app.update()
        self.assertEqual(info.call_args.args[1], "4 commands changed.")
        self.assertEqual(at("5", "3", "A_Channel_(PC/CC/Note/PB)"), "6")
        app.undo_change()                       # the replace, as one step
        self.assertEqual(at("5", "3", "A_Channel_(PC/CC/Note/PB)"), "5")
        # A channel's output goes with it (#282), and undo takes both back
        def outputs():
            app._collect()
            return dict(zip(app.df_channel_ports["Channel"].astype(str), app.df_channel_ports["Port"]))
        app.channel_port_widgets[5].set("DIN")
        app._note_change()
        app.replace_commands()
        win = app.bulk_window
        win.channel.set("5")
        win.new_channel.set("14")
        with mock.patch.object(g.messagebox, "showinfo") as info:
            win.ok()
        app.update()
        self.assertIn("The output moved too: channel 14 goes to DIN alone.", info.call_args.args[1])
        self.assertEqual(outputs(), {"14": "DIN"})
        app.undo_change()
        self.assertEqual(outputs(), {"5": "DIN"})
        app.undo_change()
        self.assertEqual(outputs(), {})
        app.undo_change()                       # and the copy
        self.assertEqual([at(b, "3", "A_CommandType") for b in ("4", "5", "6")], before)
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_an_enter_list_copied_to_banks(self):
        app = self.app
        app.load_csv(CSVS[0])
        app.enter_bank_selector.set("11")
        app._on_enter_bank_change("11")
        editor = app.enter_editors[0]
        editor.type_menu.set("Value")
        editor._rebuild("Value")
        editor._remode("Value", "Use")
        editor.widgets["varwhich"].set("Bank")
        v = editor.values()
        self.assertEqual((v["Number_(PC/CC/Note)"], v["KeyMode_(Key)"]), ("Bank", "Use"))
        app.copy_enter_to_banks()
        win = app.bulk_window
        win.first.set("12")
        win.last.set("13")
        win.ok()
        app.update()
        enter = app.df_enter.set_index(app.df_enter["Bank_Number"].map(str))
        for b in ("12", "13"):
            self.assertEqual((enter.at[b, "A_Number_(PC/CC/Note)"], enter.at[b, "A_KeyMode_(Key)"]), ("Bank", "Use"))
        self.assertEqual(app.enter_bank_selector.get(), "11")
        self.assertEqual(app.bulk_said, "Enter list copied to banks 12-13")
        editor = app.enter_editors[0]
        self.assertEqual(editor.values()["Number_(PC/CC/Note)"], "Bank")
        editor._remode("Value", "Set")          # only a Use takes the bank
        self.assertEqual(editor.values()["Number_(PC/CC/Note)"], "1")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_command_turned_off(self):
        import gui_configurator as g
        app = self.app
        app.load_csv(CSVS[0])
        app.bank_selector.set("3")
        app.on_bank_change("3")
        row = app.df_buttons.index[(app.df_buttons["Bank_Number"] == "3") & (app.df_buttons["Button_Identifier"] == "3")][0]
        app.load_button_commands(row, "3")
        editor = app.slot_editors[0]
        self.assertEqual(editor.on_box.get(), 1)
        editor.on_box.toggle()                  # a click: unticks it and greys the letter
        self.assertTrue(editor.is_off())
        self.assertEqual(editor.values()["Off"], "Y")
        self.assertEqual(str(editor.letter.cget("text_color")), str(g.MUTED))
        app.apply_button_changes(silent=True)
        self.assertEqual(app.df_buttons.at[row, "A_Off"], "Y")
        self.assertEqual(app.df_buttons.at[row, "A_CommandType"], "PC")   # kept
        app.load_button_commands(row, "3")      # and shown off again
        self.assertTrue(app.slot_editors[0].is_off())
        app.slot_editors[0].on_box.select()
        app.apply_button_changes(silent=True)
        self.assertNotEqual(str(app.df_buttons.at[row, "A_Off"]), "Y")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_command_turned_off_where_a_file_has_none(self):
        # At power on, on the bank switches and on entering a bank, in a file with no column for it
        from unittest import mock
        import gui_configurator as g
        app = self.app
        off = "A_Off"
        for frame, editors in (("df_power_on", "power_on_editors"), ("df_bank_switch", "bank_switch_editors"),
                               ("df_enter", "enter_editors")):
            with self.subTest(frame):
                app.load_csv(CSVS[0])
                app.update()
                self.assertNotIn("Y", list(getattr(app, frame)[off]))
                getattr(app, editors)[0].on_box.toggle()
                with tempfile.TemporaryDirectory() as folder, mock.patch.object(g.messagebox, "showinfo"), \
                        mock.patch.object(g.messagebox, "showerror") as error:
                    path = os.path.join(folder, "off.csv")
                    self.assertTrue(app.save_csv(path), error.call_args)
                    app.load_csv(path)
                    self.assertIn("Y", list(getattr(app, frame)[off]))
        app.load_csv(CSVS[0])

    def test_several_setlists(self):
        from lib.configPacker import setlists
        app = self.app
        app.load_csv(CSVS[0])
        app.update()
        self.assertEqual(app.setlist_name.get(), "FULL SET")
        app._pick_setlist("Setlist 2")
        self.assertEqual(app.setlist_name.get(), "ACOUSTIC")
        self.assertEqual([w.value().split()[0] for w in app.setlist_widgets[:5]], ["12", "13", "17", "21", "(none)"])
        app.setlist_widgets[4].set(app.setlist_widgets[0].cget("values")[3])     # bank 2 at the end
        app._pick_setlist("Setlist 3")
        app.setlist_name.insert(0, "SPARE")
        app.apply_setlist_changes()
        self.assertEqual(setlists(app.df_setlist), {1: ("FULL SET", [0, 12, 15, 13, 14, 18, 16, 17, 19, 20]),
                                                    2: ("ACOUSTIC", [12, 13, 17, 21, 2]), 3: ("SPARE", []),
                                                    4: ("", [])})
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_the_songs_of_a_setlist_moved(self):
        app = self.app
        app.load_csv(CSVS[0])
        app._pick_setlist("Setlist 2")
        app._note_change()

        def songs():
            app.apply_setlist_changes()
            return app.setlist_lists[2][1]

        def live(i):
            return [k for k, b in app.setlist_moves[i].items() if b.cget("state") == "normal"]

        self.assertEqual(songs(), [12, 13, 17, 21])
        self.assertEqual((live(0), live(3), live(4)),
                         (["down", "insert", "remove"], ["up", "insert", "remove"], []))
        app.setlist_moves[0]["down"].invoke()
        self.assertEqual(songs(), [13, 12, 17, 21])
        app.setlist_moves[3]["up"].invoke()
        self.assertEqual(songs(), [13, 12, 21, 17])
        app.setlist_moves[1]["remove"].invoke()
        self.assertEqual(songs(), [13, 21, 17])
        # Room for a song: the ones after it stay while it is empty
        app.setlist_moves[1]["insert"].invoke()
        self.assertEqual([w.value().split()[0] for w in app.setlist_widgets[:5]], ["13", "(none)", "21", "17", "(none)"])
        self.assertEqual(songs(), [13, 21, 17])
        app.setlist_widgets[1].set(app.setlist_widgets[1].cget("values")[3])     # bank 2
        app._setlist_picked()
        self.assertEqual(songs(), [13, 2, 21, 17])
        app._note_change()
        # Each of them was one step
        for before in ([13, 21, 17], [13, 12, 21, 17], [13, 12, 17, 21], [12, 13, 17, 21]):
            app.undo_change()
            self.assertEqual(app.setlist_shown, 2)
            self.assertEqual(songs(), before)
        app._pick_setlist("Setlist 1")
        app.load_csv(CSVS[0])               # back as it was, for the other tests

    def test_a_command_from_a_community_device(self):
        import lib.deviceDictionary as dd
        self.app.load_csv(os.path.join(ROOT, "templates", "HX_Stomp.csv"))
        self.app.load_button_commands(0, "2")
        self.app.update()
        editor = self.app.slot_editors[-1]
        tmp = dd.find("Tone Master Pro")
        editor.pick(tmp, next(e for e in tmp["commands"] if e["name"] == "Looper PLAY/STOP"))
        self.app.update()
        v = editor.values()
        self.assertEqual((v["CommandType"], v["Number_(PC/CC/Note)"], v["OnValue_(CC/PB)"], v["OffValue_(CC)"]),
                         ("CC", "104", "127", ""))
        self.assertEqual(editor.name_label.cget("text"), "Tone Master Pro: Looper PLAY/STOP")

    def test_names_are_kept_as_written(self):
        app = self.app
        sections = read_config_csv(CSVS[0])
        places = (("Bank_Naming", "Bank_Name_Large"), ("Bank_Naming", "Bank_Info_Small"), ("Button_Settings", "Label"),
                  ("Button_Settings", "On_Label"), ("LongPress_Settings", "Long_Label"), ("BankSwitch_Settings", "Label"),
                  ("Preset_Names", "Name"))
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "names.csv")
            for name in ("2.0", " FX"):         # not the number 2, nor set to the left
                with self.subTest(name):
                    for section, column in places:
                        df = sections[section] = sections[section].astype(object)
                        df.loc[df.index[0], column] = name
                    settings = sections["Global_Settings"] = sections["Global_Settings"].astype(object)
                    settings.loc[settings["Label"] == "ConfigName", "Value"] = name
                    write_sections(path, sections, "")
                    app.load_csv(path)
                    app.bank_selector.set("0")
                    app.on_bank_change("0")
                    app.button_widgets["1"].invoke()
                    app.update()
                    app.move_bank(0, 5)         # shown again where it goes
                    app.move_bank(5, 0)
                    packed = [bytes(part) for part in pack_sections(app._sections())]
                    self.assertEqual(packed, [bytes(part) for part in pack_sections(read_config_csv(path))])
        app.load_csv(CSVS[0])                   # back as it was, for the other tests

    def test_stage_notes_are_kept(self):
        # The web configurator's notes per bank: not edited here, but kept
        sections = read_config_csv(CSVS[0])
        naming = sections["Bank_Naming"].astype(object)
        naming["Notes"] = ""
        naming.loc[naming["Bank_Number"].astype(str) == "2", "Notes"] = "Capo 2\\nslow"
        sections["Bank_Naming"] = naming
        with tempfile.TemporaryDirectory() as tmp:
            noted, out = os.path.join(tmp, "noted.csv"), os.path.join(tmp, "saved.csv")
            write_sections(noted, sections, "test")
            self.app.load_csv(noted)
            self.app.update()
            self.app._collect()
            self.app._write_csv(out)
            saved = read_config_csv(out)["Bank_Naming"].set_index("Bank_Number")
        self.assertEqual(saved.at["2", "Notes"], "Capo 2\\nslow")
        self.app.load_csv(CSVS[0])

    def test_output_by_channel(self):
        import pandas as pd
        import lib.channelPorts as channelPorts
        sections = read_config_csv(CSVS[0])
        sections[channelPorts.SECTION] = pd.DataFrame([["5", "din"]], columns=channelPorts.COLUMNS)
        with tempfile.TemporaryDirectory() as tmp:
            ported, out = os.path.join(tmp, "ported.csv"), os.path.join(tmp, "saved.csv")
            write_sections(ported, sections, "test")
            self.app.load_csv(ported)
            self.app.update()
            self.assertEqual(self.app.channel_port_widgets[5].value(), "DIN")
            self.app.channel_port_widgets[10].set("USB")
            self.app._collect()
            self.app._write_csv(out)
            saved = read_config_csv(out)
        self.assertEqual(channelPorts.channel_ports(saved[channelPorts.SECTION]), {5: "DIN", 10: "USB"})
        self.app.load_csv(CSVS[0])

    # Each CSV saved as loaded, in four parts that pytest -n runs side by side
    def test_saved_as_loaded_1(self):
        self.saved_as_loaded(CSVS[0::4])

    def test_saved_as_loaded_2(self):
        self.saved_as_loaded(CSVS[1::4])

    def test_saved_as_loaded_3(self):
        self.saved_as_loaded(CSVS[2::4])

    def test_saved_as_loaded_4(self):
        self.saved_as_loaded(CSVS[3::4])

    def saved_as_loaded(self, paths):
        for path in paths:
            with self.subTest(os.path.basename(path)):
                self.app.load_csv(path)
                self.app.update()
                with tempfile.TemporaryDirectory() as tmp:
                    out = os.path.join(tmp, "saved.csv")
                    self.app._collect()
                    self.app._write_csv(out)
                    self.assertEqual(pack_sections(read_config_csv(out)),
                                     pack_sections(read_config_csv(path)))


if __name__ == "__main__":
    unittest.main()
