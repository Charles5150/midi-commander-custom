"""The scripts for programs on the computer, under hosts/: what they send the pedal.

The REAPER script runs here in Lua (lupa) against a REAPER made of Python; the
Ableton Live one, in Python, against a Live made of Python.
"""

import importlib.util
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from lib.configCsv import read_config_csv  # noqa: E402
from lib.displayText import SPELLED, display_text  # noqa: E402
from lib.midiDevice import (  # noqa: E402
    SYSEX_CMD_GET_STATE,
    SYSEX_RSP_GET_STATE,
    label_sysex,
    parse_state,
    text_sysex,
)

try:
    from lupa import lua54
except ImportError:  # pragma: no cover
    lua54 = None

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
REAPER_SCRIPT = os.path.join(ROOT, "hosts", "reaper", "MIDI_Commander_song_names.lua")
LIVE_SCRIPT = os.path.join(ROOT, "hosts", "ableton", "MIDI_Commander", "__init__.py")
GIG_PERFORMER_SCRIPT = os.path.join(ROOT, "hosts", "gig_performer", "MIDI_Commander.gpscript")


class FakeReaper:
    """A project of regions and markers, a transport and a list of MIDI outputs."""

    def __init__(self):
        self.outputs = ["IAC Driver Bus 1", "MIDI Commander Custom"]
        self.sent = []
        self.time = 0.0
        self.state = 0
        self.play = 0.0
        self.cursor = 0.0
        self.project = "Gig.rpp"
        # (is region, start, end, name)
        self.markers = []
        self.toggles = {}

    def api(self, lua):
        r = self

        def last_marker_and_region(_proj, t):
            marker = region = -1
            for i, (rgn, start, end, _) in enumerate(r.markers):
                if rgn and start <= t < end:
                    region = i
                if not rgn and start <= t:
                    marker = i
            return marker, region

        def enum_markers(_proj, i):
            rgn, start, end, name = r.markers[i]
            return 1, rgn, start, end, name.encode(), i, 0

        def output_name(i, _buf):
            if i < len(r.outputs):
                return True, r.outputs[i].encode()
            return False, b""

        functions = {
            "time_precise": lambda: r.time,
            "GetPlayState": lambda: r.state,
            "GetPlayPosition": lambda: r.play,
            "GetCursorPosition": lambda: r.cursor,
            "GetLastMarkerAndCurRegion": last_marker_and_region,
            "EnumProjectMarkers3": enum_markers,
            "GetProjectName": lambda _proj: r.project.encode(),
            "GetNumMIDIOutputs": lambda: 16,
            "GetMIDIOutputName": output_name,
            "SendMIDIMessageToHardware": lambda dev, msg: r.sent.append((dev, bytes(msg))),
            "GetToggleCommandState": lambda cmd: r.toggles.get(cmd, 0),
        }
        return lua.table_from({name.encode(): f for name, f in functions.items()})


@unittest.skipIf(lua54 is None, "needs lupa (pip install lupa)")
class ReaperScriptTest(unittest.TestCase):
    def load(self, settings=None):
        with open(REAPER_SCRIPT, encoding="utf-8") as f:
            source = f.read()
        for name, value in (settings or {}).items():
            source, n = re.subn(rf"^local {name} = .*$", f"local {name} = {value}", source, count=1, flags=re.M)
            self.assertEqual(n, 1, name)
        lua = lua54.LuaRuntime(unpack_returned_tuples=True, encoding=None)
        self.reaper = FakeReaper()
        lua.globals().reaper = self.reaper.api(lua)
        lua.globals().MCC_TEST = True
        return lua.execute(source.encode())

    def texts(self):
        """What went to the pedal since the last look, as (place, keep, text) or a CC."""
        out = []
        for dev, msg in self.reaper.sent:
            self.assertEqual(dev, 1)
            if msg[0] == 0xF0:
                self.assertEqual(msg[:3] + msg[-1:], bytes([0xF0, 0x7D, 0x48, 0xF7]))
                out.append((msg[3], msg[4], msg[5:-1].decode("ascii")))
            else:
                out.append(tuple(msg))
        self.reaper.sent.clear()
        return out

    def test_the_text_as_the_tools_spell_it(self):
        script = self.load()
        samples = ["Canción", "Ñu", "Straße", "Œuvre", "Café", "“Live” – 2026…", "日本", "Tab\there",
                   "é", "\x7f"]
        samples += [chr(c) for c in range(0xA0, 0x180)] + list(SPELLED)
        for text in samples:
            self.assertEqual(script.display_text(text.encode()).decode(), display_text(text), repr(text))

    def test_the_message_is_the_tools(self):
        script = self.load()
        for place, number in (("info", 0), ("name", 1), ("line", 2), ("small", 3)):
            for keep, how in (("always", 1), ("moment", 2)):
                text = "A song with a name longer than thirty-two letters"
                self.assertEqual(script.text_sysex(text.encode(), place.encode(), how), bytes(text_sysex(text, place, keep)))

    def test_the_region_names_the_song(self):
        script = self.load()
        r = self.reaper
        r.markers = [(True, 0, 100, "Sweet Child"), (True, 100, 200, "Canción")]
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Sweet Child")])
        r.time, r.cursor = 0.1, 150
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Cancion")])
        r.time = 0.2
        script.step()
        self.assertEqual(self.texts(), [])
        # Playing, the play cursor counts, not the edit cursor
        r.time, r.state, r.play = 0.3, 1, 10
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Sweet Child")])

    def test_the_project_when_no_region(self):
        script = self.load()
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Gig")])
        script = self.load({"PROJECT_NAME_AS_SONG": "false"})
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "")])

    def test_a_marker_reached_playing_shows_for_a_moment(self):
        script = self.load()
        r = self.reaper
        r.markers = [(True, 0, 100, "Song"), (False, 0, 0, "Intro"), (False, 20, 0, "Chorus")]
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Song")])
        # The cursor put past a marker: nothing
        r.time, r.cursor = 0.1, 30
        script.step()
        self.assertEqual(self.texts(), [])
        r.time, r.state, r.play = 0.2, 1, 5
        script.step()
        self.assertEqual(self.texts(), [(2, 2, "Intro")])
        r.time, r.play = 0.3, 21
        script.step()
        self.assertEqual(self.texts(), [(2, 2, "Chorus")])
        script = self.load({"PART_PLACE": "nil"})
        self.reaper.markers = r.markers
        script.step()
        self.reaper.state, self.reaper.play, self.reaper.time = 1, 25, 0.1
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Song")])

    def test_sent_again_now_and_then(self):
        script = self.load({"SONG_PLACE": '"small"'})
        r = self.reaper
        script.step()
        r.time = 4.9
        script.step()
        self.assertEqual(self.texts(), [(3, 1, "Gig")])
        r.time = 5.0
        script.step()
        self.assertEqual(self.texts(), [(3, 1, "Gig")])

    def test_no_pedal_nothing_sent(self):
        script = self.load()
        self.reaper.outputs = ["IAC Driver Bus 1"]
        script.step()
        self.assertEqual(self.reaper.sent, [])
        # Plugged in: found at the next resend
        self.reaper.outputs.append("MIDI Commander Custom")
        self.reaper.time = 5
        script.step()
        self.assertEqual(self.texts(), [(2, 1, "Gig")])

    def test_the_transport_as_ccs(self):
        script = self.load({"CC_PLAY": "20", "CC_RECORD": "21", "CC_REPEAT": "22", "CC_CHANNEL": "3"})
        r = self.reaper
        script.step()
        self.assertEqual(self.texts()[1:], [(0xB2, 20, 0), (0xB2, 21, 0), (0xB2, 22, 0)])
        r.time, r.state, r.toggles = 0.1, 5, {1068: 1}
        script.step()
        self.assertEqual(self.texts(), [(0xB2, 20, 127), (0xB2, 21, 127), (0xB2, 22, 127)])
        r.time, r.state = 0.2, 1
        script.step()
        self.assertEqual(self.texts(), [(0xB2, 21, 0)])

    def test_run_again_it_stops(self):
        """The script as REAPER runs it, on one with set_action_options and on one without."""
        for has_options in (True, False):
            with self.subTest(has_options=has_options):
                self.load()
                with open(REAPER_SCRIPT, encoding="utf-8") as f:
                    source = f.read()
                lua = lua54.LuaRuntime(unpack_returned_tuples=True, encoding=None)
                options, deferred, at_exit, lit = [], [], [], []
                api = self.reaper.api(lua)
                more = {
                    "get_action_context": lambda: (True, b"file", 0, 77),
                    "SetToggleCommandState": lambda section, command, on: lit.append((section, command, on)),
                    "RefreshToolbar2": lambda section, command: None,
                    "defer": deferred.append,
                    "atexit": at_exit.append,
                }
                if has_options:
                    more["set_action_options"] = options.append
                for name, f in more.items():
                    api[name.encode()] = f
                lua.globals().reaper = api
                lua.execute(source.encode())
                self.assertEqual(options, [1] if has_options else [])
                self.assertEqual((self.texts(), lit, len(deferred)), ([(2, 1, "Gig")], [(0, 77, 1)], 1))
                at_exit[0]()
                self.assertEqual((self.texts(), lit[1:]), ([(2, 1, "")], [(0, 77, 0)]))

    def test_stopping_gives_the_line_back(self):
        script = self.load()
        script.stop()
        self.assertEqual(self.texts(), [(2, 1, "")])


class Obj:
    def __init__(self, **fields):
        self.__dict__.update(fields)


class FakeLive:
    """What a Remote Script gets: c_instance, with a song of locators and scenes."""

    def __init__(self):
        self.sent = []
        self.logged = []
        self.scene = Obj(name="")
        self.view = Obj(selected_scene=self.scene, selected_track=None)
        self.the_song = Obj(cue_points=[], current_song_time=0.0, view=self.view, is_playing=False,
                            record_mode=False, loop=False, metronome=False, tracks=[], visible_tracks=[],
                            return_tracks=[], scenes=[self.scene], master_track=Obj(name="Main", devices=[]))

    def handle(self):
        return 7

    def song(self):
        return self.the_song

    def send_midi(self, message):
        self.assertIsTuple(message)
        self.sent.append(message)

    @staticmethod
    def assertIsTuple(message):
        assert isinstance(message, tuple) and all(isinstance(b, int) and 0 <= b <= 255 for b in message), message

    def log_message(self, text):
        self.logged.append(text)


class LiveHost(unittest.TestCase):
    def load(self, **settings):
        spec = importlib.util.spec_from_file_location("midi_commander_live", LIVE_SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for name, value in settings.items():
            self.assertTrue(hasattr(module, name), name)
            setattr(module, name, value)
        self.live = FakeLive()
        self.module = module
        script = module.create_instance(self.live)
        # It asks the pedal which bank it is on
        self.assertEqual(self.live.sent, [(0xF0, 0x7D, SYSEX_CMD_GET_STATE, 0xF7)] if module.SESSION_BANKS else [])
        self.live.sent.clear()
        return script

    def texts(self):
        out = []
        for msg in self.live.sent:
            if msg == (0xF0, 0x7D, SYSEX_CMD_GET_STATE, 0xF7):
                continue
            if msg[0] == 0xF0:
                self.assertEqual(msg[:3] + msg[-1:], (0xF0, 0x7D, 0x48, 0xF7))
                out.append((msg[3], msg[4], bytes(msg[5:-1]).decode("ascii")))
            else:
                out.append(msg)
        self.live.sent.clear()
        return out


class LiveScriptTest(LiveHost):
    def test_the_text_as_the_tools_spell_it(self):
        self.load()
        samples = ["Canci\u00f3n", "\u00d1u", "Stra\u00dfe", "\u201cLive\u201d \u2013 2026\u2026", "\u65e5\u672c",
                   "e\u0301", "\x7f", "Tab\there"] + [chr(c) for c in range(0xA0, 0x250)] + list(SPELLED)
        for text in samples:
            self.assertEqual(self.module.display_text(text), display_text(text), repr(text))

    def test_the_message_is_the_tools(self):
        self.load()
        text = "A song with a name longer than thirty-two letters"
        for place in ("info", "name", "line", "small"):
            self.assertEqual(bytes(self.module.text_sysex(text, place)), bytes(text_sysex(text, place, "always")))

    def test_the_locator_before_the_playhead(self):
        script = self.load()
        song = self.live.the_song
        song.cue_points = [Obj(time=32.0, name="Canci\u00f3n"), Obj(time=0.0, name="Sweet Child")]
        script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "Sweet Child")])
        script.update_display()
        self.assertEqual(self.texts(), [])
        song.current_song_time = 32.0
        script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "Cancion")])
        # Before the first locator: no song, the line back to the bank
        song.cue_points[1].time = 4.0
        song.current_song_time = 1.0
        script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "")])

    def test_the_scene_without_locators(self):
        script = self.load(SONG_PLACE="small")
        self.live.scene.name = "Intro jam"
        script.update_display()
        self.assertEqual(self.texts(), [(3, 1, "Intro jam")])
        self.live.view.selected_scene = Obj(name="Outro")
        script.update_display()
        self.assertEqual(self.texts(), [(3, 1, "Outro")])
        # Scenes asked for: locators are left aside
        script = self.load(SONG_FROM="scenes")
        self.live.the_song.cue_points = [Obj(time=0.0, name="Locator")]
        self.live.scene.name = "Verse"
        script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "Verse")])

    def test_sent_again_now_and_then(self):
        script = self.load()
        for _ in range(49):
            script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "")])
        script.update_display()
        self.assertEqual(self.texts(), [(2, 1, "")])
        script.refresh_state()
        self.assertEqual(self.texts(), [(2, 1, "")])

    def test_the_transport_as_ccs(self):
        script = self.load(CC_PLAY=20, CC_RECORD=21, CC_METRONOME=23, CC_CHANNEL=3)
        song = self.live.the_song
        script.update_display()
        self.assertEqual(self.texts()[1:], [(0xB2, 20, 0), (0xB2, 21, 0), (0xB2, 23, 0)])
        song.is_playing, song.metronome = True, True
        script.update_display()
        self.assertEqual(self.texts(), [(0xB2, 20, 127), (0xB2, 23, 127)])

    def test_disconnect_gives_the_line_back(self):
        script = self.load()
        script.disconnect()
        self.assertEqual(self.texts(), [(2, 1, "")])
        self.assertEqual(script.suggest_output_port(), "MIDI Commander Custom")


class FakeSlot:
    def __init__(self, name=None, **clip):
        self.clip = None if name is None else Obj(**{"name": name, "is_recording": False, **clip})
        self.is_triggered = self.is_playing = False
        self.calls = []

    @property
    def has_clip(self):
        return self.clip is not None

    def fire(self):
        self.calls.append("fire")

    def stop(self):
        self.calls.append("stop")


class FakeLooper:
    class_name = "Looper"

    def __init__(self, name="Looper", loop_length=0.0, items=("Stop", "Record", "Play", "Overdub")):
        self.name, self.loop_length, self.calls = name, loop_length, []
        self.state = Obj(name="State", value=0.0, value_items=items)
        self.parameters = [Obj(name="Device On", value=1.0), self.state]
        for call in ("record", "play", "overdub", "stop", "clear"):
            setattr(self, call, lambda call=call: self.calls.append(call))


def fake_track(name, slots, **fields):
    return Obj(**{"name": name, "clip_slots": slots, "devices": [], "can_be_armed": True, "arm": False,
                  "is_foldable": False, **fields})


class LiveSessionTest(LiveHost):
    """Session view on the pedal's buttons."""

    OUT = ("-", 0)

    def session(self, bank=None, **settings):
        script = self.load(**settings)
        song = self.live.the_song
        song.is_playing = True
        song.scenes = [Obj(name=n, is_triggered=False, calls=[]) for n in
                       ("Intro", "Verse 1", "Verse 2", "", "Chorus", "Solo", "Bridge", "Outro", "Encore")]
        for scene in song.scenes:
            scene.fire = lambda scene=scene: scene.calls.append("fire")
        clips = {("Gtr", 0): "Riff", ("Gtr", 1): "Verse riff 12", ("Bass", 0): "", ("Keys", 1): "Pad"}
        song.tracks = [fake_track(t, [FakeSlot(clips.get((t, i))) for i in range(9)])
                       for t in ("Gtr", "Bass", "Drums", "Keys", "Vox")]
        song.visible_tracks = song.tracks
        self.live.view.selected_track, self.live.view.selected_scene = song.tracks[1], song.scenes[0]
        if bank:
            self.enter(script, bank)
        return script, song

    def enter(self, script, name, uptime=100):
        """The pedal goes to a bank: its enter CC, and its answer to what that asks."""
        self.live.sent.clear()
        script.receive_midi((0xB0, 69, 127))
        self.assertEqual(self.live.sent, [(0xF0, 0x7D, SYSEX_CMD_GET_STATE, 0xF7)])
        self.live.sent.clear()
        script.receive_midi(self.answer(name, uptime))

    def answer(self, name, uptime=100):
        data = [2, 0, 0, 0] + [ord(c) for c in name.ljust(4)] + [32] * 32 + [0] * 24 + \
               [uptime & 0x7F, uptime >> 7, 0, 0, 0, 0, 0]
        self.assertEqual((parse_state(data)["bank_name"], parse_state(data)["uptime"]), (name, uptime))
        return (0xF0, 0x7D, SYSEX_RSP_GET_STATE, *data, 0xF7)

    def shown(self, script):
        """What a step sends: {button: label}, {CC: value}."""
        script.update_display()
        labels, ccs = {}, {}
        for msg in self.live.sent:
            if msg[:3] == (0xF0, 0x7D, 0x52):
                labels[msg[3]] = bytes(msg[5:-1]).decode("ascii")
                self.assertEqual(list(msg), label_sysex("1234ABCD"[msg[3]], labels[msg[3]]))
            elif msg[0] == 0xB0:
                ccs[msg[1]] = msg[2]
        self.live.sent.clear()
        return labels, ccs

    def test_nothing_off_its_banks(self):
        script, _ = self.session()
        self.assertEqual(self.shown(script), ({}, {}))
        self.enter(script, "FX")
        self.assertEqual(self.shown(script), ({}, {}))

    def test_the_clips(self):
        script, song = self.session("CLIP")
        labels, ccs = self.shown(script)
        # Four tracks of two scenes; a clip with no name takes its track's
        self.assertEqual(list(labels.values()), ["Riff", "Bass", "-", "-", "Ver12", "-", "-", "Pad"])
        self.assertEqual(ccs, dict.fromkeys(range(70, 78), 0))
        self.assertEqual(self.shown(script), ({}, {}))
        gtr, keys = song.tracks[0].clip_slots[0], song.tracks[3].clip_slots[1]
        gtr.is_triggered = True
        self.assertEqual(self.shown(script), ({}, {70: 1}))
        gtr.is_triggered, gtr.is_playing = False, True
        keys.is_playing = keys.clip.is_recording = True
        self.assertEqual(self.shown(script), ({}, {70: 2, 77: 3}))
        # A track armed: its empty slots record
        song.tracks[2].arm = True
        self.assertEqual(self.shown(script), ({2: "REC", 6: "REC"}, {}))
        # The fifth track, in the last scene: what there is not is a dash
        self.live.view.selected_track, self.live.view.selected_scene = song.tracks[4], song.scenes[8]
        song.tracks[4].clip_slots[8] = FakeSlot("Ooh")
        labels, ccs = self.shown(script)
        self.assertEqual(labels, {0: "Ooh", 1: "-", 2: "-", 4: "-", 6: "-", 7: "-"})
        self.assertEqual(ccs, {70: 0, 77: 0})

    def test_a_clip_pressed(self):
        for playing, calls in (("stop", ["fire", "stop"]), ("launch", ["fire", "fire"])):
            script, song = self.session("CLIP", PLAYING_CLIP=playing)
            self.shown(script)
            slot = song.tracks[0].clip_slots[0]
            script.receive_midi((0xB0, 70, 127))
            slot.is_playing = True
            # Its light, turned over by the press, is sent again
            self.assertEqual(self.shown(script), ({}, {70: 2}))
            script.receive_midi((0xB0, 70, 0))
            self.assertEqual(self.shown(script), ({}, {70: 2}))
            script.receive_midi((0xB0, 70, 127))
            self.assertEqual(slot.calls, calls)
        # One recording is played, not stopped, and one waiting is launched
        slot = song.tracks[3].clip_slots[1]
        slot.is_playing = slot.clip.is_recording = True
        script.receive_midi((0xB0, 77, 127))
        self.assertEqual(slot.calls, ["fire"])
        # Another channel, another CC, or no clip there: nothing
        script.receive_midi((0xB1, 70, 127))
        script.receive_midi((0xB0, 20, 127))
        self.live.view.selected_track = song.tracks[4]
        script.receive_midi((0xB0, 77, 127))
        self.assertEqual(slot.calls, ["fire"])

    def test_the_song_stopped(self):
        """Live goes on counting its clips as playing: out here, and pressed, launched."""
        script, song = self.session("CLIP")
        slot = song.tracks[0].clip_slots[0]
        slot.is_playing = True
        self.assertEqual(self.shown(script)[1][70], 2)
        song.is_playing = False
        self.assertEqual(self.shown(script), ({}, {70: 0}))
        script.receive_midi((0xB0, 70, 127))
        self.assertEqual(slot.calls, ["fire"])
        song.tracks[1].clip_slots[0].is_playing = True
        self.enter(script, "SCEN")
        self.assertEqual(self.shown(script)[1][78], 0)
        song.is_playing = True
        self.assertEqual(self.shown(script), ({}, {78: 2}))

    def test_the_application(self):
        """From Live itself: Live 12's c_instance has none to give."""
        script = self.load()
        app = Obj()
        self.module.Live = Obj(Application=Obj(get_application=lambda: app))
        self.assertIs(script.application(), app)

    def test_the_scenes(self):
        script, song = self.session("SCEN")
        labels, ccs = self.shown(script)
        self.assertEqual(list(labels.values()), ["Intro", "Vers1", "Vers2", "Scn 4", "Choru", "Solo", "Bridg", "Outro"])
        self.assertEqual(set(ccs), set(range(78, 86)))
        # One plays when all its clips do
        song.scenes[1].is_triggered = True
        song.tracks[0].clip_slots[0].is_playing = True
        self.assertEqual(self.shown(script), ({}, {79: 1}))
        song.scenes[1].is_triggered = False
        song.tracks[1].clip_slots[0].is_playing = True
        self.assertEqual(self.shown(script), ({}, {78: 2, 79: 0}))
        script.receive_midi((0xB0, 80, 127))
        self.assertEqual(song.scenes[2].calls, ["fire"])
        self.live.view.selected_scene = song.scenes[8]
        self.assertEqual(self.shown(script)[0], {0: "Encor", **{i: "-" for i in range(1, 8)}})
        script.receive_midi((0xB0, 79, 127))        # no tenth scene

    def test_the_loopers(self):
        script, song = self.session()
        first, second = FakeLooper(), FakeLooper("Vox loop", items=("Stop", "Record", "Overdub", "Play"))
        song.tracks[0].devices = [Obj(class_name="AudioEffectGroupDevice", can_have_chains=True,
                                      chains=[Obj(devices=[first])])]
        song.return_tracks = [fake_track("A", [], devices=[second])]
        self.enter(script, "LOPR")
        self.assertEqual(self.shown(script), ({0: "Gtr", 1: "Voxlo", 2: "-", 3: "-"}, {86: 0, 87: 0, 88: 0, 89: 0}))
        first.state.value, second.state.value = 1.0, 2.0
        self.assertEqual(self.shown(script), ({}, {86: 3, 87: 1}))
        first.state.value, second.state.value = 2.0, 3.0
        self.assertEqual(self.shown(script), ({}, {86: 2, 87: 2}))
        # Record, play, overdub, play; stopped with a loop, play
        for state, length, call in ((0.0, 0.0, "record"), (1.0, 0.0, "play"), (2.0, 4.0, "overdub"),
                                    (3.0, 4.0, "play"), (0.0, 4.0, "play")):
            first.state.value, first.loop_length = state, length
            script.receive_midi((0xB0, 86, 127))
            self.assertEqual(first.calls.pop(), call)
        script.receive_midi((0xB0, 91, 127))
        script.receive_midi((0xB0, 95, 127))
        self.assertEqual(second.calls, ["stop", "clear"])
        script.receive_midi((0xB0, 92, 127))        # no third Looper

    def test_a_looper_without_functions_of_its_own(self):
        script, song = self.session()
        looper = FakeLooper()
        for call in ("record", "play", "overdub", "stop", "clear", "loop_length"):
            delattr(looper, call)
        song.tracks[0].devices = [looper]
        for value in (1.0, 2.0, 3.0, 2.0):
            script.receive_midi((0xB0, 86, 127))
            self.assertEqual(looper.state.value, value)
        script.receive_midi((0xB0, 90, 127))
        self.assertEqual(looper.state.value, 0.0)

    def test_leaving_and_coming_back(self):
        script, song = self.session("CLIP")
        self.shown(script)
        script.receive_midi((0xB0, 69, 0))
        song.tracks[0].clip_slots[0].is_playing = True
        self.assertEqual(self.shown(script), ({}, {}), "no label on another bank's buttons")
        self.enter(script, "CLIP")
        labels, ccs = self.shown(script)
        self.assertEqual((len(labels), ccs[70]), (8, 2))
        # The answer to what it asks every five seconds: the labels again only
        # for a pedal that has started since
        script.receive_midi(self.answer("CLIP", 105))
        self.assertEqual(self.shown(script), ({}, {}))
        script.receive_midi(self.answer("CLIP", 3))
        self.assertEqual(len(self.shown(script)[0]), 8)

    def test_asked_and_lit_again_now_and_then(self):
        script, _ = self.session("CLIP")
        self.shown(script)
        for _ in range(48):
            script.update_display()
        self.live.sent.clear()
        script.update_display()
        self.assertIn((0xF0, 0x7D, SYSEX_CMD_GET_STATE, 0xF7), self.live.sent)
        self.assertEqual([m for m in self.live.sent if m[0] == 0xB0], [(0xB0, cc, 0) for cc in range(70, 78)])
        self.assertFalse([m for m in self.live.sent if m[:3] == (0xF0, 0x7D, 0x52)], "a label wakes the display")

    def test_the_ccs_it_takes_from_live(self):
        script = self.load()
        taken = []
        self.module.Live = Obj(MidiMap=Obj(forward_midi_cc=lambda *a: taken.append(a)))
        script.build_midi_map("map")
        self.assertEqual(taken, [(7, "map", 0, cc) for cc in range(69, 98)])

    def test_the_template_is_the_scripts(self):
        self.load()
        sections = read_config_csv(os.path.join(ROOT, "python", "templates", "Ableton_Live.csv"))
        names = sections["Bank_Naming"].set_index("Bank_Number")["Bank_Name_Large"]
        banks = {what: number for number, name in names.items()
                 for bank, what in self.module.SESSION_BANKS.items() if name == bank}
        self.assertEqual(set(banks), {"clips", "scenes", "loopers"})
        buttons = sections["Button_Settings"]
        for what, bank in banks.items():
            rows = buttons[buttons["Bank_Number"].astype(str) == str(bank)]
            first = self.module.SESSION_CC + self.module.FIRST[what]
            self.assertEqual([str(n) for n in rows["A_Number_(PC/CC/Note)"]], [str(first + i) for i in range(8)])

    def test_disconnect_gives_the_buttons_back(self):
        script, _ = self.session("LOPR")
        self.shown(script)
        script.disconnect()
        self.assertEqual(self.live.sent[1:], [tuple(label_sysex(b, "")) for b in "1234"] +
                         [(0xB0, cc, 0) for cc in range(86, 90)])



class GigPerformerScriptTest(unittest.TestCase):
    """GPScript does not run here: its tables are read from the file, and its
    spelling of a character done in Python as the script does it."""

    @classmethod
    def setUpClass(cls):
        with open(GIG_PERFORMER_SCRIPT, encoding="utf-8") as f:
            cls.source = f.read()

    def constant(self, name):
        m = re.search(rf'^\s*{name} : String\s*=\s*"((?:[^"\\]|\\.)*)"', self.source, re.M)
        self.assertIsNotNone(m, name)
        return re.sub(r'\\(.)', r'\1', m.group(1))

    def char_byte(self, c):
        accented, plain = self.constant("ACCENTED"), self.constant("PLAIN")
        if c in accented:
            c = plain[accented.index(c)]
        low, high = self.constant("PRINTABLE_LOW"), self.constant("PRINTABLE_HIGH")
        if c in low:
            return 32 + low.index(c)
        if c in high:
            return 93 + high.index(c)
        return 63

    def test_the_tables(self):
        self.assertEqual(self.constant("PRINTABLE_LOW"), "".join(chr(b) for b in range(0x20, 0x5C)))
        self.assertEqual(self.constant("PRINTABLE_HIGH"), "".join(chr(b) for b in range(0x5D, 0x7F)))
        self.assertEqual(len(self.constant("ACCENTED")), len(self.constant("PLAIN")))
        self.assertEqual(self.constant("HEX"), "0123456789ABCDEF")

    def test_spelled_as_the_tools_spell_it(self):
        for c in self.constant("ACCENTED") + self.constant("PRINTABLE_LOW") + self.constant("PRINTABLE_HIGH"):
            self.assertEqual(chr(self.char_byte(c)), display_text(c), repr(c))
        self.assertEqual(self.char_byte("\\"), ord("?"))
        self.assertEqual(self.char_byte("\u65e5"), ord("?"))

    def test_the_timer_starts_when_it_is_compiled(self):
        """GigLoaded comes only when the gig is opened: pasted into one already
        open and compiled, as the manual says, it has Initialization."""
        body = re.search(r"^Initialization$(.*?)^End$", self.source, re.M | re.S)
        self.assertIsNotNone(body)
        self.assertIn("SetTimersRunning(true)", body.group(1))

    def test_the_message(self):
        self.assertIn('result = "F0 7D 48 " + HexByte(place) + " " + HexByte(keep)', self.source)
        self.assertIn("KEEP_ALWAYS : Integer = 1", self.source)
        self.assertIn("KEEP_MOMENT : Integer = 2", self.source)
        self.assertIn("TEXT_MAX : Integer = 32", self.source)


if __name__ == "__main__":
    unittest.main()
