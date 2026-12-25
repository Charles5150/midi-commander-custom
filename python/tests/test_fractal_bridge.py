"""The Fractal bridge (lib/fractalBridge.py, Fractal_Bridge.py, #243): the
pedal's CCs as Fractal's SysEx, its answers as CCs, labels and text back,
against the document's own bytes and a stand-in unit."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib import fractalBridge as fb  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.midiDevice import label_sysex, text_sysex  # noqa: E402

import Fractal_Bridge  # noqa: E402

CH = 0xBF                   # channel 16
DRIVE1, DELAY1 = 118, 70


def shows(words, place="small"):
    return text_sysex(words, place, "always")


class Rig:
    """A bridge, a FakeFractal and what reaches the pedal, on a clock of the test's."""

    def __init__(self, model=0x11, **kw):
        self.bridge = fb.FractalBridge(**kw)
        self.fractal = fb.FakeFractal(model)
        self.now = 100.0
        self.midi = []          # everything sent to the pedal
        self.asked = []
        self.silent = False

    def _pass(self, both):
        fractal, pedal = both
        self.midi += pedal
        for m in fractal:
            self.asked.append(m)
            if not self.silent:
                for answer in self.fractal.receive(m):
                    self._pass(self.bridge.from_fractal(answer, self.now))

    def run(self, seconds=2.0):
        end = self.now + seconds
        while self.now < end:
            self._pass(self.bridge.ask(self.now))
            self.now += 0.01
        return self

    def press(self, number, value=127):
        self._pass(self.bridge.from_pedal([CH, number, value], self.now))

    def leds(self):
        """{CC: on} as the bridge last lit them."""
        return {m[1]: m[2] == 127 for m in self.midi if m[0] == CH}

    def labels(self):
        return {fb.VIRTUAL_SWITCHES[m[3]]: "".join(map(chr, m[5:-1])) for m in self.midi
                if m[0] == 0xF0 and m[:4] == label_sysex(m[3], "")[:4] and m[3] < 8}

    def text(self):
        return [m for m in self.midi if m[:4] == shows("")[:4]][-1]


class ProtocolTest(unittest.TestCase):
    def test_the_documents_bytes(self):
        self.assertEqual(fb.message(0x10, fb.SCENE, fb.QUERY), [0xF0, 0, 1, 0x74, 0x10, 0x0C, 0x7F, 0x66, 0xF7])
        self.assertEqual(fb.message(0x10, fb.STATUS), [0xF0, 0, 1, 0x74, 0x10, 0x13, 0x06, 0xF7])
        self.assertEqual(fb.parse([0xF0, 0, 1, 0x74, 0x10, 0x0C, 0x7F, 0x66, 0xF7]), (0x10, fb.SCENE, [0x7F]))
        self.assertIsNone(fb.parse([0xF0, 0, 1, 0x74, 0x10, 0x0C, 0x7F, 0x65, 0xF7]), "a wrong checksum")
        self.assertEqual(fb.parse([0xF0, 0, 1, 0x74, 0x10, 0x11, 7, 0, 63, 0xF7]), (0x10, fb.TUNER, [7, 0, 63]),
                         "the tuner's carries none")
        for other in ([], [0xF0, 0x7D, 0xF7], [0xB0, 1, 2], [0xF0, 0, 1, 0x74, 0x10, 0x0C, 0xF7]):
            self.assertIsNone(fb.parse(other))

    def test_effects_by_their_id(self):
        # The document's list counts from ID_TUNER, 35
        for i, label in ((46, "CMP1"), (58, "AMP1"), (62, "CAB1"), (66, "REV1"), (70, "DLY1"), (90, "PHA1"),
                         (94, "WAH1"), (110, "PIT1"), (118, "DRV1"), (121, "DRV4"), (178, "PLX1"), (195, "IRP1")):
            self.assertEqual(fb.EFFECTS[i][1], label)
        self.assertEqual(fb.effect_id("Drive 2"), 119)
        self.assertEqual(fb.effect_id(" reverb"), 66)
        self.assertEqual(fb.effect_id("dly1"), 70)
        with self.assertRaises(ValueError):
            fb.effect_id("Toaster")
        self.assertFalse({37, 42, 126, 166, 182, 190, 200} & set(fb.EFFECTS), "inputs, outputs, mixers, the looper...")

    def test_a_scenes_label(self):
        self.assertEqual([fb.scene_label(n) for n in ("", "Scene 3", "scene", "Clean", "Lead 1", "Big Verb Swell")],
                         ["", "", "", "Clean", "Lead1", "BigVe"])


class BridgeTest(unittest.TestCase):
    def test_finds_the_model_and_shows_where_it_is(self):
        for model, name in ((0x10, "Axe-Fx III"), (0x11, "FM3"), (0x12, "FM9"), (0x15, "AM4")):
            rig = Rig(model)
            rig.bridge.set_page(fb.SCENE_PAGE)
            rig.run()
            self.assertEqual(rig.bridge.notes, [f"Connected to {name}"])
            self.assertEqual(rig.text(), shows("59 Bassguy / Clean"))
            self.assertEqual([n for n, on in rig.leds().items() if on and n < 40], [30])
            labels = rig.labels()
            self.assertEqual([labels[b] for b in "1234"], ["Clean", "Crunc", "Lead1", "Lead2"])

    def test_a_scene_from_the_pedal_and_from_the_front_panel(self):
        rig = Rig().run()
        rig.press(32)
        self.assertEqual(rig.fractal.scene, 2)
        rig.press(30, 0)                    # its group switching the other off
        self.assertEqual(rig.text(), shows("59 Bassguy / Lead 1"), "at once, before any answer")
        rig.run(0.5)
        self.assertEqual(rig.fractal.scene, 2)
        rig.fractal.scene = 1
        rig.run(1.5)
        self.assertEqual([n for n in range(30, 38) if rig.leds()[n]], [31])
        self.assertEqual(rig.text(), shows("59 Bassguy / Crunch"))

    def test_an_answer_from_before_the_press_does_not_undo_it(self):
        rig = Rig().run()
        rig.press(33)
        late = fb.message(0x11, fb.SCENE, 0)
        self.assertEqual(rig.bridge.from_fractal(late, rig.now + 0.05), ([], []))
        self.assertEqual(rig.bridge.scene, 3)
        rig.bridge.from_fractal(late, rig.now + 1.0)
        self.assertEqual(rig.bridge.scene, 0, "said again later, it is so")

    def test_an_am4_has_four_scenes(self):
        rig = Rig(0x15).run()
        rig.midi.clear()
        rig.press(35)
        self.assertEqual(rig.fractal.scene, 0)
        self.assertEqual(rig.midi, [[CH, 35, 0]], "its light off again")

    def test_the_effects_of_the_preset(self):
        rig = Rig()
        rig.bridge.set_page(fb.FX_PAGE)
        rig.run()
        labels = rig.labels()
        self.assertEqual([labels[b] for b in "1234ABCD"], ["DRV1", "DRV2", "CMP1", "DLY1", "REV1", "AMP1", "CAB1", ""])
        bypassed = rig.fractal.bypassed[0]
        self.assertEqual([rig.leds()[40 + i] if 40 + i in rig.leds() else None for i in range(8)],
                         [not bypassed[e] for e in (118, 119, 46, 70, 66, 58, 62)] + [False])
        self.assertTrue(bypassed[DRIVE1])
        rig.press(40)
        self.assertFalse(bypassed[DRIVE1], "engaged")
        rig.press(43, 0)
        self.assertTrue(bypassed[DELAY1])
        rig.run(1)
        bypassed[DELAY1] = False            # switched on the unit
        rig.run(1.5)
        self.assertTrue(rig.leds()[43])
        rig.midi.clear()
        rig.press(47)
        self.assertEqual(rig.midi, [[CH, 47, 0]], "no eighth effect: its light off again")

    def test_effects_chosen_by_name(self):
        rig = Rig(effects=[fb.effect_id("Reverb 1"), fb.effect_id("Wah 1")])
        rig.bridge.set_page(fb.FX_PAGE)
        rig.run()
        self.assertEqual((rig.labels()["1"], rig.labels()["2"]), ("REV1", ""), "this preset has no wah")
        rig.fractal.load(1)
        rig.run()
        self.assertEqual((rig.labels()["1"], rig.labels()["2"]), ("REV1", "WAH1"))

    def test_a_ninth_effect_is_on_the_second_page(self):
        rig = Rig()
        rig.fractal.load(2)
        rig.bridge.set_page(fb.MORE_FX_PAGE)
        rig.run()
        self.assertEqual([rig.labels()[b] for b in "1234"], ["SYN1", "AMP1", "CAB1", ""])

    def test_presets(self):
        rig = Rig(device_channel=3).run()
        rig.asked.clear()
        rig.press(fb.PRESET_ON)
        self.assertEqual(rig.asked[:2], [[0xB2, 0, 0], [0xC2, 1]])
        rig.run()
        self.assertEqual(rig.text(), shows("Plexi 50W / Rhythm"))
        rig.press(fb.PRESET_BACK)
        rig.press(fb.PRESET_BACK)
        self.assertEqual(rig.fractal.preset, 511, "round to the last one")
        rig.fractal.load(130)
        rig.run(3)
        self.assertEqual(rig.bridge.preset, 130)
        am4 = Rig(0x15).run()
        am4.asked.clear()
        am4.press(fb.PRESET_BACK)
        self.assertEqual(am4.asked[0], [0xC0, 103], "no Bank Select")

    def test_a_preset_with_no_name_is_asked_about_once(self):
        rig = Rig()
        rig.fractal.PRESETS = [("", [], [DRIVE1])]
        rig.fractal.load(0)
        rig.run(1)
        rig.asked.clear()
        rig.run(2)
        self.assertLess(len(rig.asked), 20)

    def test_one_question_at_a_time(self):
        rig = Rig().run(0.1)
        rig.fractal.load(1)
        for _ in range(300):
            fractal, _ = rig.bridge.ask(rig.now)
            self.assertLessEqual(len(fractal), 1)
            for m in fractal:
                for a in rig.fractal.receive(m):
                    self.assertEqual(rig.bridge.from_fractal(a, rig.now)[0], [])
            rig.now += 0.01

    def test_looper_tuner_and_tap(self):
        rig = Rig()
        rig.bridge.set_page(fb.CONTROL_PAGE)
        rig.run()
        rig.press(fb.RECORD)
        rig.run(0.3)
        self.assertTrue(rig.bridge.state[fb.RECORD])
        rig.press(fb.RECORD, 0)             # a second press: overdubbing, still REC
        rig.run(0.3)
        self.assertTrue(rig.leds()[fb.RECORD])
        self.assertTrue(rig.leds()[fb.PLAY])
        rig.press(fb.PLAY, 0)
        rig.run(0.3)
        self.assertEqual(rig.fractal.looper, 0)
        self.assertFalse(rig.bridge.state[fb.RECORD])
        rig.press(fb.UNDO, 0)
        rig.press(fb.TAP)
        self.assertEqual(rig.fractal.taps, 1)
        heard = [0xF0, 0, 1, 0x74, 0x11, 0x11, 7, 0, 51, 0xF7]
        self.assertEqual(rig.bridge.from_fractal(heard, rig.now), ([], []), "the tuner is off")
        rig.press(fb.TUNE)
        self.assertTrue(rig.fractal.tuner)
        self.assertEqual(rig.bridge.from_fractal(heard, rig.now)[1], [shows("E -12")])
        heard[8] = 64
        self.assertEqual(rig.bridge.from_fractal(heard, rig.now)[1], [shows("E in tune")])
        rig.press(fb.TUNE, 0)
        self.assertFalse(rig.fractal.tuner)
        self.assertEqual(rig.text(), shows("59 Bassguy / Clean"))

    def test_the_rest_of_the_pedal_goes_through(self):
        rig = Rig().run()
        rig.bridge.from_pedal([0xF8], rig.now)
        rig._pass(rig.bridge.from_pedal([0xB0, 16, 90], rig.now))
        rig._pass(rig.bridge.from_pedal([0xC0, 5], rig.now))
        self.assertEqual(rig.fractal.other, [[0xB0, 16, 90]])
        self.assertEqual(rig.fractal.preset, 5)

    def test_the_fractal_going_away_and_coming_back(self):
        rig = Rig().run()
        rig.silent = True
        rig.midi.clear()
        rig.run(4)
        self.assertIn("FM3 went quiet", rig.bridge.notes)
        self.assertEqual(rig.midi[-2:], [label_sysex("all", ""), shows("")])
        self.assertFalse(any(rig.leds().values()))
        rig.press(31)
        self.assertFalse(rig.leds()[31], "a press with nobody there: dark again")
        rig.silent = False
        rig.run()
        self.assertEqual(rig.text(), shows("59 Bassguy / Clean"))
        self.assertTrue(rig.leds()[30])

    def test_channels(self):
        for kw in ({"channel": 17}, {"device_channel": 0}, {"channel": 1, "device_channel": 1}):
            with self.assertRaises(ValueError):
                fb.FractalBridge(**kw)


class TemplateTest(unittest.TestCase):
    def test_the_template_sends_what_the_bridge_reads(self):
        sections = read_config_csv(os.path.join(ROOT, "templates", "Fractal_Bridge.csv"))
        settings = dict(zip(sections["Global_Settings"]["Label"], sections["Global_Settings"]["Value"]))
        self.assertEqual(settings["LED_Feedback"], "Y", "the bridge lights the buttons through it")
        rows = sections["Button_Settings"]
        rows = rows[rows["A_CommandType"] == "CC"]
        self.assertEqual(set(rows["A_Channel_(PC/CC/Note/PB)"]), {"16"})
        sent = [int(n) for n in rows["A_Number_(PC/CC/Note)"]]
        self.assertEqual(sorted(sent), sorted([*range(30, 38), *range(40, 56), *range(20, 28)]))
        enter = sections["BankEnter_Settings"]
        enter = enter[enter["A_CommandType"] == "CC"]
        self.assertEqual([(r["Bank_Number"], r["A_Number_(PC/CC/Note)"], r["A_OnValue_(CC/PB)"]) for _, r in enter.iterrows()],
                         [(str(p), str(fb.PAGE), str(p)) for p in fb.PAGES])


class SessionTest(unittest.TestCase):
    def session(self, there=True):
        class FakeUnit(Fractal_Bridge.Unit):
            def open(self):
                return self.fake.there
        fake = fb.FakeFractal()
        fake.there = there
        midi, said = [], []
        return Fractal_Bridge.Session(fb.FractalBridge(), FakeUnit(fake=fake), midi.append, said.append), fake, midi, said

    def test_waits_for_the_fractal_and_starts_on_the_bank_in_use(self):
        session, fake, midi, said = self.session(there=False)
        state = [0xF0, 0x7D, 69, 1] + [0] * 60 + [0xF7]
        session.step([state], [], 10.0)
        self.assertEqual(session.bridge.page, fb.FX_PAGE)
        for i in range(400):
            session.step([], [], 10.0 + i / 100)
        self.assertEqual(said, ["Waiting for the Fractal: connect it to this computer over USB. Ctrl+C stops."])
        self.assertEqual(midi, [shows("no Fractal")])
        fake.there = True
        for i in range(400, 1000):
            session.step([], [], 10.0 + i / 100)
        self.assertEqual(said[1:], ["Connected to FM3"])
        self.assertIn(shows("59 Bassguy / Clean"), midi)
        self.assertIn(label_sysex("1", "DRV1"), midi)

    def test_the_ports(self):
        names = ["IAC Driver Bus 1", "MIDI Commander Custom", "FM3 MIDI Port", "Axe-Fx III"]
        self.assertEqual(Fractal_Bridge.fractal_port(names), "FM3 MIDI Port")
        self.assertEqual(Fractal_Bridge.fractal_port(names, "axe"), "Axe-Fx III")
        self.assertIsNone(Fractal_Bridge.fractal_port(names[:2]))


if __name__ == "__main__":
    unittest.main()
