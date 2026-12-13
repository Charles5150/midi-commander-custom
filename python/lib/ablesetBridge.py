"""AbleSet and the pedal, both ways (AbleSet_Bridge.py, #240).

AbleSet, the setlist player for Ableton Live, takes OSC commands over UDP on
port 39051 and sends its state to clients that /subscribe. The bridge turns
the CCs the AbleSet template's buttons send into AbleSet's commands, and its
state into CCs back to the pedal, which LED_Feedback lights the buttons with,
and the song's and section's names on the display.

AbleSetBridge knows no socket, so a test can drive it message by message;
the OSC here is the little the bridge needs: strings, ints, floats and
booleans, one message to a packet, bundles unpacked.
Commands and values: https://ableset.com/docs/osc
"""
import struct

from lib.midiDevice import text_sysex

ABLESET_PORT = 39051        # where AbleSet listens for OSC
CLIENT_NAME = "MIDI Commander"

# The template's CCs (make_ableset_template.py builds it from these)
SONG_BACK, SONG_ON, SECTION_BACK, SECTION_ON, PLAY, STOP, LOOP, GO = range(20, 28)
FIRST_SONG = 30
SONGS = 8                   # CCs 30 to 37: songs 1 to 8 of the setlist

COMMANDS = {
    SONG_BACK: ("/setlist/jumpBySongs", -1),
    SONG_ON: ("/setlist/jumpBySongs", 1),
    SECTION_BACK: ("/setlist/jumpBySections", -1),
    SECTION_ON: ("/setlist/jumpBySections", 1),
    PLAY: ("/global/playPause",),
    STOP: ("/global/stop",),
    LOOP: ("/loop/toggle",),
    GO: ("/setlist/go",),
}
ON, OFF = 127, 0


def cc(channel: int, number: int, value: int) -> list:
    return [0xB0 | (channel - 1), number, value]


# --- OSC ------------------------------------------------------------------
def _padded(data: bytes) -> bytes:
    return data + b"\0" * (4 - len(data) % 4)


def osc_message(address: str, *args) -> bytes:
    """One OSC message: str as s, bool as T or F, int as i, float as f."""
    tags, body = ",", b""
    for a in args:
        if isinstance(a, bool):
            tags += "T" if a else "F"
        elif isinstance(a, int):
            tags += "i"
            body += struct.pack(">i", a)
        elif isinstance(a, float):
            tags += "f"
            body += struct.pack(">f", a)
        else:
            tags += "s"
            body += _padded(str(a).encode("utf-8"))
    return _padded(address.encode("utf-8")) + _padded(tags.encode()) + body


def _string(data: bytes, at: int):
    end = data.index(b"\0", at)
    return data[at:end].decode("utf-8", "replace"), (end // 4 + 1) * 4


def osc_parse(data: bytes) -> list:
    """[(address, [args])] from a packet: a message or a bundle of them.
    Raises ValueError on what is not OSC."""
    try:
        if data.startswith(b"#bundle\0"):
            out, at = [], 16
            while at + 4 <= len(data):
                size = struct.unpack(">i", data[at:at + 4])[0]
                out += osc_parse(data[at + 4:at + 4 + size])
                at += 4 + size
            return out
        address, at = _string(data, 0)
        if not address.startswith("/"):
            raise ValueError("not an OSC address")
        if at >= len(data):
            return [(address, [])]
        tags, at = _string(data, at)
        args = []
        for t in tags[1:]:
            if t == "s" or t == "S":
                s, at = _string(data, at)
                args.append(s)
            elif t == "i":
                args.append(struct.unpack(">i", data[at:at + 4])[0])
                at += 4
            elif t == "f":
                args.append(struct.unpack(">f", data[at:at + 4])[0])
                at += 4
            elif t == "d":
                args.append(struct.unpack(">d", data[at:at + 8])[0])
                at += 8
            elif t == "h":
                args.append(struct.unpack(">q", data[at:at + 8])[0])
                at += 8
            elif t in "TF":
                args.append(t == "T")
            elif t == "N":
                args.append(None)
            else:
                raise ValueError(f"OSC type {t!r}")
        return [(address, args)]
    except (struct.error, IndexError, UnicodeDecodeError) as e:
        raise ValueError(str(e)) from None


def subscribe(port: int) -> bytes:
    """/subscribe: AbleSet sends its values as they change to `port` of the
    address the request came from, and a /heartbeat every 2 seconds."""
    return osc_message("/subscribe", "auto", port, CLIENT_NAME)


def _on(value) -> bool:
    try:
        return float(value) >= 0.5
    except (TypeError, ValueError):
        return bool(value)


class AbleSetBridge:
    """What goes each way. from_pedal returns (osc, midi): OSC packets for
    AbleSet and lists of bytes for the pedal; from_ableset returns midi."""

    def __init__(self, channel: int = 1, place: str = "small"):
        if not 1 <= channel <= 16:
            raise ValueError("the channel is 1 to 16")
        self.channel = channel
        self.place = place
        self.songs = []             # the setlist's song names, in order
        self.song = ""              # the song playing, by name
        self.section = ""
        self.state = {}             # CC: on, as the pedal was last told

    def _set(self, number: int, on: bool, force: bool = False) -> list:
        if not force and self.state.get(number) == on:
            return []
        self.state[number] = on
        return [cc(self.channel, number, ON if on else OFF)]

    def _song_midi(self) -> list:
        """A CC for each song button: 127 for the song playing, 0 for the rest."""
        index = self.songs.index(self.song) if self.song in self.songs else -1
        out = []
        for i in range(SONGS):
            out += self._set(FIRST_SONG + i, i == index, force=True)
        return out

    def start(self, port: int) -> list:
        """The OSC that asks AbleSet for its state, on starting or after a silence."""
        return [subscribe(port), osc_message("/getValues", port)]

    def shown(self) -> str:
        """What the display says: the song, and the section after a slash."""
        return " / ".join(t for t in (self.song, self.section) if t)

    def _show(self) -> list:
        return [text_sysex(self.shown(), self.place, "always")]

    def stop(self) -> list:
        """For the pedal on the way out: LEDs dark, the display its own again."""
        out = [cc(self.channel, n, OFF) for n, on in sorted(self.state.items()) if on]
        self.state = {}
        return out + [text_sysex("", self.place, "always")]

    def from_pedal(self, msg) -> tuple:
        msg = list(msg)
        if len(msg) != 3 or msg[0] != 0xB0 | (self.channel - 1):
            return [], []
        number, on = msg[1], msg[2] >= 64
        if FIRST_SONG <= number < FIRST_SONG + SONGS:
            if not on:
                return [], []       # its group switching it off: AbleSet says which song is on
            song = number - FIRST_SONG + 1
            if self.songs and song > len(self.songs):
                return [], self._song_midi()    # no such song: the one playing lit again
            # Lit by its press already, and by AbleSet's activeSongName once there
            return [osc_message("/setlist/jumpToSong", song)], []
        if number in (PLAY, LOOP):
            # A toggle on the pedal, its light turned over already: each press
            # toggles AbleSet, whose value then puts the light right
            self.state[number] = on
            return [osc_message(*COMMANDS[number])], []
        if number in COMMANDS and on:
            return [osc_message(*COMMANDS[number])], []
        return [], []

    def from_ableset(self, address: str, args: list) -> list:
        """The MIDI for one of AbleSet's values."""
        first = args[0] if args else None
        if address == "/global/isPlaying":
            return self._set(PLAY, _on(first), force=True)
        if address == "/setlist/loopEnabled":
            return self._set(LOOP, _on(first), force=True)
        if address == "/setlist/songs":
            self.songs = [str(a) for a in args]
            return self._song_midi()
        if address == "/setlist/activeSongName":
            self.song = "" if first is None else str(first)
            return self._song_midi() + self._show()
        if address == "/setlist/activeSectionName":
            self.section = "" if first is None else str(first)
            return self._show()
        return []
