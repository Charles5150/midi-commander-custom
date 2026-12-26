"""The AbleSet bridge (lib/ablesetBridge.py, AbleSet_Bridge.py, #240): the
pedal's CCs as AbleSet's OSC commands, AbleSet's values as CCs and text back,
and the OSC they travel in, over a local UDP socket as AbleSet would."""
import os
import socket
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib import ablesetBridge as ab  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.midiDevice import text_sysex  # noqa: E402

CH = 0xB0                   # channel 1


def lit(midi):
    """The song buttons' CCs in `midi`, {song: value}, 1 the first."""
    return {m[1] - ab.FIRST_SONG + 1: m[2] for m in midi
            if m[0] == CH and ab.FIRST_SONG <= m[1] < ab.FIRST_SONG + ab.SONGS}


def sent(packets):
    return [ab.osc_parse(p)[0] for p in packets]


class OscTest(unittest.TestCase):
    def test_round_trip(self):
        packet = ab.osc_message("/x/y", "Intro", 3, 0.5, True, False)
        self.assertEqual(len(packet) % 4, 0)
        self.assertEqual(ab.osc_parse(packet), [("/x/y", ["Intro", 3, 0.5, True, False])])

    def test_the_bytes(self):
        # As the OSC 1.0 specification pads them: to four bytes, a string with at least one NUL
        self.assertEqual(ab.osc_message("/global/stop"), b"/global/stop\0\0\0\0,\0\0\0")
        self.assertEqual(ab.osc_message("/setlist/jumpBySongs", -1),
                         b"/setlist/jumpBySongs\0\0\0\0,i\0\0" + struct.pack(">i", -1))

    def test_a_bundle(self):
        inner = [ab.osc_message("/global/isPlaying", 1), ab.osc_message("/setlist/activeSongName", "Lights")]
        bundle = b"#bundle\0" + b"\0" * 8 + b"".join(struct.pack(">i", len(m)) + m for m in inner)
        self.assertEqual(ab.osc_parse(bundle), [("/global/isPlaying", [1]), ("/setlist/activeSongName", ["Lights"])])

    def test_not_osc(self):
        for junk in (b"hello\0\0\0", b"/a\0\0,i\0\0\0", b"/a\0\0,q\0\0"):
            with self.assertRaises(ValueError):
                ab.osc_parse(junk)

    def test_accents(self):
        self.assertEqual(ab.osc_parse(ab.osc_message("/s", "Canción"))[0][1], ["Canción"])

    def test_subscribing(self):
        # AbleSet sends its values to the port given, on the address the request came from
        self.assertEqual(sent([ab.subscribe(39061)]), [("/subscribe", ["auto", 39061, "MIDI Commander"])])
        b = ab.AbleSetBridge()
        self.assertEqual(sent(b.start(39061)),
                         [("/subscribe", ["auto", 39061, "MIDI Commander"]), ("/getValues", [39061])])


class BridgeTest(unittest.TestCase):
    def test_buttons_send_their_commands(self):
        b = ab.AbleSetBridge()
        for number, command in ((ab.SONG_BACK, ("/setlist/jumpBySongs", [-1])),
                                (ab.SONG_ON, ("/setlist/jumpBySongs", [1])),
                                (ab.SECTION_BACK, ("/setlist/jumpBySections", [-1])),
                                (ab.SECTION_ON, ("/setlist/jumpBySections", [1])),
                                (ab.STOP, ("/global/stop", [])), (ab.GO, ("/setlist/go", []))):
            with self.subTest(number):
                packets, back = b.from_pedal([CH, number, 127])
                self.assertEqual((sent(packets), back), ([command], []))

    def test_play_and_loop_toggle_on_either_value(self):
        # The pedal's toggle sends 127 then 0; each is a press, AbleSet's value sets the light
        b = ab.AbleSetBridge()
        for number, address in ((ab.PLAY, "/global/playPause"), (ab.LOOP, "/loop/toggle")):
            for value in (127, 0):
                self.assertEqual(sent(b.from_pedal([CH, number, value])[0]), [(address, [])])
        self.assertEqual(b.from_ableset("/global/isPlaying", [1]), [[CH, ab.PLAY, 127]])
        self.assertEqual(b.from_ableset("/global/isPlaying", [0.0]), [[CH, ab.PLAY, 0]])
        self.assertEqual(b.from_ableset("/setlist/loopEnabled", [1]), [[CH, ab.LOOP, 127]])

    def test_a_song_button_jumps_to_its_song(self):
        b = ab.AbleSetBridge()
        b.from_ableset("/setlist/songs", ["Intro", "Lights", "Run"])
        b.from_ableset("/setlist/activeSongName", ["Intro"])
        packets, back = b.from_pedal([CH, ab.FIRST_SONG + 1, 127])
        self.assertEqual(sent(packets), [("/setlist/jumpToSong", [2])])     # AbleSet counts from 1
        self.assertEqual(back, [])          # its press lit it; AbleSet's answer keeps it so
        self.assertEqual(b.from_pedal([CH, ab.FIRST_SONG + 1, 0]), ([], []))  # its group switching it off
        # A song the setlist does not have: nothing asked, the one playing lit again
        packets, back = b.from_pedal([CH, ab.FIRST_SONG + 5, 127])
        self.assertEqual((packets, lit(back)), ([], {i: 127 if i == 1 else 0 for i in range(1, 9)}))

    def test_the_song_playing_lit_and_named(self):
        b = ab.AbleSetBridge()
        self.assertEqual(lit(b.from_ableset("/setlist/songs", ["Intro", "Lights", "Run"])),
                         dict.fromkeys(range(1, 9), 0))
        midi = b.from_ableset("/setlist/activeSongName", ["Lights"])
        self.assertEqual(lit(midi), {i: 127 if i == 2 else 0 for i in range(1, 9)})
        self.assertIn(text_sysex("Lights", "small", "always"), midi)
        self.assertEqual(b.from_ableset("/setlist/activeSectionName", ["Chorus"]),
                         [text_sysex("Lights / Chorus", "small", "always")])
        self.assertIn(text_sysex("Run / Chorus", "small", "always"), b.from_ableset("/setlist/activeSongName", ["Run"]))
        # A song past the eighth, or not in the list, lights none
        self.assertEqual(set(lit(b.from_ableset("/setlist/activeSongName", ["Encore"])).values()), {0})

    def test_the_setlist_reordered(self):
        b = ab.AbleSetBridge()
        b.from_ableset("/setlist/activeSongName", ["Run"])
        self.assertEqual(lit(b.from_ableset("/setlist/songs", ["Run", "Intro"]))[1], 127)

    def test_what_it_does_not_follow(self):
        b = ab.AbleSetBridge()
        self.assertEqual(b.from_ableset("/heartbeat", []), [])
        self.assertEqual(b.from_ableset("/global/tempo", [120.0]), [])
        self.assertEqual(b.from_pedal([CH, 99, 127]), ([], []))
        self.assertEqual(b.from_pedal([0xB1, ab.STOP, 127]), ([], []))     # another channel
        self.assertEqual(b.from_pedal([0x90, 60, 100]), ([], []))

    def test_on_the_way_out(self):
        b = ab.AbleSetBridge()
        b.from_ableset("/global/isPlaying", [1])
        self.assertEqual(b.stop(), [[CH, ab.PLAY, 0], text_sysex("", "small", "always")])
        self.assertEqual(b.stop(), [text_sysex("", "small", "always")])     # dark already

    def test_another_channel_and_places(self):
        b = ab.AbleSetBridge(channel=16, place="line")
        self.assertEqual(b.from_ableset("/global/isPlaying", [True]), [[0xBF, ab.PLAY, 127]])
        self.assertEqual(sent(b.from_pedal([0xBF, ab.STOP, 127])[0]), [("/global/stop", [])])
        self.assertEqual(b.stop()[1:], [text_sysex("", "line", "always")])
        with self.assertRaises(ValueError):
            ab.AbleSetBridge(channel=0)


class TemplateTest(unittest.TestCase):
    def test_the_template_sends_what_the_bridge_reads(self):
        sections = read_config_csv(os.path.join(ROOT, "templates", "AbleSet.csv"))
        settings = dict(zip(sections["Global_Settings"]["Label"], sections["Global_Settings"]["Value"]))
        self.assertEqual(settings["LED_Feedback"], "Y", "the bridge lights the buttons through it")
        rows = sections["Button_Settings"]
        rows = rows[rows["A_CommandType"] == "CC"]
        cc = {(int(r["Bank_Number"]), r["Button_Identifier"]): int(r["A_Number_(PC/CC/Note)"])
              for _, r in rows.iterrows()}
        self.assertEqual([cc[(1, b)] for b in "1234ABCD"], list(range(ab.FIRST_SONG, ab.FIRST_SONG + ab.SONGS)))
        self.assertEqual({cc[(0, b)] for b in "1234ABCD"}, set(ab.COMMANDS))
        bridge = ab.AbleSetBridge()
        for number in cc.values():
            self.assertNotEqual(bridge.from_pedal([CH, number, 127])[0], [], number)


class UdpTest(unittest.TestCase):
    def test_over_udp(self):
        # A stand-in AbleSet on a local port: the subscription arrives, and its values come back
        ableset = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        bridge_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(ableset.close)
        self.addCleanup(bridge_sock.close)
        ableset.bind(("127.0.0.1", 0))
        bridge_sock.bind(("127.0.0.1", 0))
        for s in (ableset, bridge_sock):
            s.settimeout(2)
        b = ab.AbleSetBridge()
        port = bridge_sock.getsockname()[1]
        for p in b.start(port):
            bridge_sock.sendto(p, ableset.getsockname())
        data, came_from = ableset.recvfrom(65536)
        self.assertEqual(ab.osc_parse(data)[0][0], "/subscribe")
        ableset.sendto(ab.osc_message("/setlist/activeSectionName", "Bridge"), ("127.0.0.1", port))
        data, _ = bridge_sock.recvfrom(65536)
        (address, args), = ab.osc_parse(data)
        self.assertEqual(b.from_ableset(address, args), [text_sysex("Bridge", "small", "always")])


class PortTest(unittest.TestCase):
    def test_a_port_that_cannot_be_is_refused_at_once(self):
        import contextlib
        import io
        from unittest import mock
        import AbleSet_Bridge
        for argv in (['--port', '0'], ['--port', '99999'], ['--listen', '99999']):
            with self.subTest(argv=argv), mock.patch("sys.argv", ["AbleSet_Bridge.py", *argv]), \
                    contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit) as end:
                AbleSet_Bridge.main()
            self.assertEqual(end.exception.code, 2)
            self.assertIn("1 to 65535", said.getvalue())


if __name__ == "__main__":
    unittest.main()
