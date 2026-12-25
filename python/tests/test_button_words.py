"""lib/buttonWords: a button's list as one plain sentence, for the editors."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from lib.binaryUnpacker import unpack_command  # noqa: E402
from lib.buttonWords import describe, describe_each  # noqa: E402
from lib.cmdBinaryPacker import pack_row  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configSchema import CMD_FIELDS, COMMAND_TYPES, SLOTS  # noqa: E402

DEMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo-all-features.csv")


def row(*cmds, **options):
    """A row with commands A, B, ... from dicts of their fields."""
    out = {f"{slot}_{f}": "" for slot in SLOTS for f in CMD_FIELDS}
    for slot, cmd in zip(SLOTS, cmds):
        for f, v in cmd.items():
            out[f"{slot}_{f}"] = v
    out.update(options)
    return out


def cc(number, on="127", off="0", toggle="N", ch="1"):
    return {"CommandType": "CC", "Number_(PC/CC/Note)": number, "OnValue_(CC/PB)": on,
            "OffValue_(CC)": off, "Toggle_(CC/PB/Note)": toggle, "Channel_(PC/CC/Note/PB)": ch}


class TestWords(unittest.TestCase):
    def test_a_cc_toggle_a_momentary_and_one_without_an_off(self):
        self.assertEqual(describe(row(cc("6", toggle="Y"))),
                         "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the next press.")
        self.assertEqual(describe(row(cc("6"))),
                         "Pressed, it sends 127 on CC 6 (channel 1) while held, and 0 on release.")
        self.assertEqual(describe(row(cc("6", off=""))), "Pressed, it sends 127 on CC 6 (channel 1).")
        self.assertEqual(describe(row(cc("6"), Off_After_Hold="Y")),
                         "Pressed, it sends 127 on CC 6 (channel 1) on a tap, and 0 after it when held.")

    def test_what_an_empty_field_sends(self):
        def said(kind, **more):
            return describe(row({"CommandType": kind, **more}))
        self.assertEqual(said("PC"), "Pressed, it loads program 0 (channel 1).")
        self.assertEqual(said("CC"), "Pressed, it sends 0 on CC 0 (channel 1).")
        self.assertEqual(said("Note"), "Pressed, it plays note C-1 (channel 1) while held.")
        self.assertEqual(said("CCInc"), "Pressed, it steps CC 0 (channel 1) up.")
        self.assertEqual(said("Pressure"), "Pressed, it sends aftertouch 127 (channel 1).")
        mode = "KeyMode_(Key)"
        self.assertEqual(said("Macro", **{mode: "Long"}), "Pressed, it runs the long list of button 1 in bank 0.")
        self.assertEqual(said("Tap", **{mode: "Set"}), "Pressed, it sets the tempo to 120 BPM.")
        self.assertEqual(said("Bank", **{mode: "Setlist"}), "Pressed, it picks setlist 1.")
        self.assertEqual(said("Seq"), "Pressed, it plays no steps yet.")
        self.assertEqual(said("Exp"), "Pressed, it needs a CC for expression pedal 1.")
        self.assertEqual(said("NRPN"), "Pressed, it needs a parameter number.")

    def test_an_empty_field_is_said_as_the_pedal_takes_it(self):
        # Packed and read back, the fields hold what the pedal takes for an empty one
        for kind, mode in (("PC", ""), ("Pressure", ""), ("Macro", ""), ("Macro", "Double"), ("Tap", "Set"),
                           ("Tap", "Scale"), ("Bank", "Setlist"), ("Bank", "Config"), ("Bank", "Up"), ("Bank", "GoTo")):
            cmd = {"CommandType": kind, "KeyMode_(Key)": mode}
            packed = pack_row({f"A_{f}": v for f, v in cmd.items()})
            read = unpack_command(bytes(packed[:4]))
            with self.subTest(kind, mode=mode):
                self.assertEqual(describe(row(cmd)), describe(row(read)))

    def test_what_is_picked_by_name(self):
        mode, on = "KeyMode_(Key)", "OnValue_(CC/PB)"
        self.assertEqual(describe(row({"CommandType": "Bank", mode: "Setlist", on: "Next"})),
                         "Pressed, it picks the next setlist.")
        self.assertEqual(describe(row({"CommandType": "Chan", mode: "Both"})),
                         "Pressed, it sends what follows to both outputs.")
        self.assertIn("DIN", describe(row({"CommandType": "Chan", mode: "DIN"})))

    def test_a_note_s_duration_is_in_steps_of_10_ms(self):
        note = {"CommandType": "Note", "Number_(PC/CC/Note)": "60", "Duration_(Note/PB)": "50"}
        self.assertEqual(describe(row(note)), "Pressed, it plays note C4 (channel 1) for 500 ms.")

    def test_the_press_names_the_list(self):
        r = row({"CommandType": "Tap", "KeyMode_(Key)": "Tap"})
        self.assertEqual(describe(r, "Long"), "Held, it taps the tempo.")
        self.assertEqual(describe(r, "Double"), "Pressed twice, it taps the tempo.")
        self.assertEqual(describe(row()), "")

    def test_a_device_a_preset_and_a_bank_by_name(self):
        pc = {"CommandType": "PC", "Number_(PC/CC/Note)": "3", "Channel_(PC/CC/Note/PB)": "2"}
        self.assertEqual(describe(row(pc), presets={"3": "AMBIENT"}),
                         "Pressed, it loads program 3 AMBIENT (channel 2).")
        bank = {"CommandType": "Bank", "KeyMode_(Key)": "GoTo", "OnValue_(CC/PB)": "1"}
        self.assertEqual(describe(row(bank), banks={"1": ["LOOP", "looper"]}),
                         "Pressed, it goes to bank 1, LOOP (looper).")
        named = describe(row(cc("52", toggle="Y")), devices={1: "HX Stomp"})
        self.assertTrue(named.startswith("Pressed, it switches HX Stomp: "), named)

    def test_the_global_channel_carries_them_all(self):
        self.assertIn("(channel 9)", describe(row(cc("6", ch="2")), global_channel="9"))

    def test_a_chan_says_where_the_next_command_goes(self):
        def chan(channels, output=""):
            return {"CommandType": "Chan", "Channel_(PC/CC/Note/PB)": channels, "KeyMode_(Key)": output}
        one = cc("20", off="")
        self.assertEqual(describe(row(chan("2-4"), one, cc("21", off="")), global_channel="9"),
                         "Pressed, it sends 127 on CC 20 (channels 2, 3 and 4) and sends 127 on CC 21 (channel 9).")
        self.assertEqual(describe(row(chan("", "DIN"), {"CommandType": "PC", "Number_(PC/CC/Note)": "5"})),
                         "Pressed, it loads program 5 (channel 1), over DIN only.")
        # The device on the channel it goes out on, not on the command's own
        hx = cc("52", toggle="Y")
        self.assertIn("HX Stomp: ", describe(row(chan("2"), hx), devices={2: "HX Stomp"}))
        self.assertNotIn("HX Stomp: ", describe(row(chan("2"), hx), devices={1: "HX Stomp"}))
        self.assertEqual(describe_each(row(chan("2 3", "USB"), one))[:2], [
            "Sends the next command on channels 2 and 3, over USB only",
            "Sends 127 on CC 20 (channels 2 and 3), over USB only"])
        self.assertEqual(describe(row(chan("2 3"))), "Pressed, it sends the next command on channels 2 and 3.")
        # What lets it through and what stops it, as the pedal does (sim.test.mjs)
        test = {"CommandType": "If", "KeyMode_(Key)": "Value =", "Number_(PC/CC/Note)": "1", "OnValue_(CC/PB)": "0"}
        for between, reaches in ((test, True), ({}, False), ({**cc("1"), "Off": "Y"}, False)):
            with self.subTest(between):
                self.assertEqual("channels 2 and 3" in describe(row(chan("2 3"), between, one)), reaches)

    def test_an_lfo_swings_the_cc_after_it(self):
        lfo = {"CommandType": "LFO", "OnValue_(CC/PB)": "1/8"}
        self.assertEqual(describe(row(lfo, cc("14", toggle="Y"))),
                         "Pressed, it swings CC 14 (channel 1) every 1/8, and stops on the next press.")

    def test_cycle_states_listen_and_the_options(self):
        cycle = {"CommandType": "Cycle", "OnValue_(CC/PB)": "B"}
        listen = {"CommandType": "Listen", "Number_(PC/CC/Note)": "23"}
        r = row(cc("1", off=""), cycle, cc("2", off=""), listen, Group="1", Momentary_Hold="Y")
        self.assertEqual(describe(r),
                         "Pressed, it sends 127 on CC 1 (channel 1); the next press sends 127 on CC 2 (channel 1), "
                         "and round again. Its light follows CC 23 from the device. Lighting it switches off "
                         "the others of group 1. Held, it stays on only while held.")

    def test_a_toggle_held_back_for_good_only_lights_it(self):
        """The Mackie Control template: an If that never holds keeps a toggle
        note from going out, there for the LED to follow."""
        note = {"CommandType": "Note", "Number_(PC/CC/Note)": "94", "Velocity_(Note)": "127",
                "Channel_(PC/CC/Note/PB)": "1"}
        never = {"CommandType": "If", "KeyMode_(Key)": "Value <", "Number_(PC/CC/Note)": "1", "OnValue_(CC/PB)": "0"}
        self.assertEqual(describe(row(note, never, {**note, "Toggle_(CC/PB/Note)": "Y"})),
                         "Pressed, it plays note A#6 (channel 1) while held. "
                         "Its light follows note A#6 (channel 1) from the computer.")
        # An If that can hold says nothing more, as before
        maybe = {**never, "OnValue_(CC/PB)": "3"}
        self.assertNotIn("light", describe(row(note, maybe, {**note, "Toggle_(CC/PB/Note)": "Y"})))

    def test_an_if_is_said_with_what_it_guards(self):
        def test(mode, on, number="2"):
            return {"CommandType": "If", "KeyMode_(Key)": mode, "Number_(PC/CC/Note)": number, "OnValue_(CC/PB)": on}
        pc = {"CommandType": "PC", "Number_(PC/CC/Note)": "5"}
        self.assertEqual(describe(row(test("Value =", "3"), pc, cc("6", off=""))),
                         "Pressed, it loads program 5 (channel 1) if value 2 = 3 and sends 127 on CC 6 (channel 1).")
        self.assertEqual(describe(row(test("Value =", "3"), test("Bank is", "4"), pc)),
                         "Pressed, it loads program 5 (channel 1) if value 2 = 3 and the bank is 4.")

    def test_what_drives_the_cc_below_is_said_with_it(self):
        add = {"CommandType": "Exp", "KeyMode_(Key)": "Add", "OnValue_(CC/PB)": "2"}
        taps = {"CommandType": "Tap", "KeyMode_(Key)": "Out"}
        seq = {"CommandType": "Seq", "OnValue_(CC/PB)": "100 -", "KeyMode_(Key)": "1/8"}
        self.assertEqual(describe(row(add, cc("6"))), "Pressed, it makes expression pedal 2 also send CC 6 (channel 1).")
        self.assertEqual(describe(row(taps, cc("6"))), "Pressed, it taps CC 6 (channel 1) at the tempo.")
        self.assertEqual(describe(row(seq, cc("6"))),
                         "Pressed, it plays the steps 100 -, every 1/8 and sends them on CC 6 (channel 1).")
        # With no CC below them there is still something to say
        self.assertEqual(describe(row(add)), "Pressed, it makes expression pedal 2 also send the CC below.")
        self.assertEqual(describe_each(row(add, cc("6")))[:2], [
            "Makes expression pedal 2 also send the CC below", "Makes expression pedal 2 also send CC 6 (channel 1)"])

    def test_a_button_of_another_bank_says_which(self):
        press = {"CommandType": "Button", "Number_(PC/CC/Note)": "3", "KeyMode_(Key)": "On"}
        self.assertEqual(describe(row(press)), "Pressed, it works button 3 (on).")
        self.assertEqual(describe(row({**press, "OnValue_(CC/PB)": "7"}), banks={"7": ("SOLO", "")}),
                         "Pressed, it works button 3 in bank 7, SOLO (on).")
        self.assertEqual(describe(row({**press, "OnValue_(CC/PB)": "7", "KeyMode_(Key)": "Reset"})),
                         "Pressed, it starts cycle button 3 in bank 7 again.")

    def test_a_value_says_what_it_does_to_it(self):
        def said(mode):
            return describe(row({"CommandType": "Value", "KeyMode_(Key)": mode, "OnValue_(CC/PB)": "5"}))
        self.assertEqual([said(m) for m in ("", "Set", "Add", "Sub")], [
            "Pressed, it sets value 1 to 5.", "Pressed, it sets value 1 to 5.",
            "Pressed, it adds 5 to value 1.", "Pressed, it takes 5 from value 1."])

    def test_every_button_of_the_demo_reads(self):
        """No command of the demo falls through to a bare type name."""
        sections = read_config_csv(DEMO)
        for name, press in (("Button_Settings", "Short"), ("LongPress_Settings", "Long"),
                            ("DoublePress_Settings", "Double")):
            for r in sections[name].to_dict("records"):
                r = {k: ("" if v != v else str(v)) for k, v in r.items()}
                text = describe(r, press)
                self.assertNotRegex(text, r"it sends [A-Z][A-Za-z]+[.,]", (r["Bank_Number"], r["Button_Identifier"], text))

    def test_a_line_for_each_command(self):
        lfo = {"CommandType": "LFO", "OnValue_(CC/PB)": "1/4", "KeyMode_(Key)": "Sine"}
        test = {"CommandType": "If", "KeyMode_(Key)": "Value <", "Number_(PC/CC/Note)": "2", "OnValue_(CC/PB)": "3"}
        off = {**cc("9", off=""), "Off": "Y"}
        lines = describe_each(row(lfo, off, cc("6"), test, {}, cc("7")))
        self.assertEqual(lines, [
            "Swings the CC below every 1/4", "Sends 127 on CC 9 (channel 1)", "Swings CC 6 (channel 1) every 1/4",
            "Sends the next command only if value 2 < 3", "",
            "Sends 127 on CC 7 (channel 1) while held, and 0 on release", "", "", "", ""])

    def test_a_list_no_switch_holds_has_no_release(self):
        note = {"CommandType": "Note", "Number_(PC/CC/Note)": "60"}
        self.assertEqual(describe_each(row(cc("7"), note, cc("8", toggle="Y")), button=False)[:3], [
            "Sends 127 on CC 7 (channel 1)", "Plays note C4 (channel 1)",
            "Sends 127 on CC 8 (channel 1), then 0 on the next press"])

    def test_every_command_type_has_a_line(self):
        for kind in COMMAND_TYPES[1:] + ["Cycle", "Leave"]:
            line = describe_each(row({"CommandType": kind}))[0]
            self.assertTrue(line, kind)
            self.assertNotEqual(line, f"Sends {kind}")

    def test_the_web_bridge_gives_the_lines(self):
        from lib.webBridge import command_lines
        self.assertEqual(json.loads(command_lines(json.dumps(row(cc("6", off=""))), True, "{}")),
                         ["Sends 127 on CC 6 (channel 1)"] + [""] * 9)

    def test_the_web_bridge(self):
        from lib.webBridge import button_words
        context = json.dumps({"devices": {}, "global_channel": "", "presets": {}, "banks": {}})
        self.assertEqual(button_words(json.dumps(row(cc("6", toggle="Y"))), "Short", context),
                         "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the next press.")


if __name__ == "__main__":
    unittest.main()
