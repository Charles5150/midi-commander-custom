"""MIDI Commander Custom: the song, the clips, the scenes and the Loopers of
Ableton Live on the pedal.

A Remote Script. The song is the last locator before the playhead, across the
pedal's top line until the next one; in a set without locators it is the
scene selected in Session view, for a set played scene by scene. Optionally,
play, record, the loop and the metronome go out as CCs, 127 when on and 0 when
off, so a toggle button sending the same CC lights with them (LED_Feedback on
in the pedal's configuration).

With the pedal as its Input too, the banks CLIP, SCEN and LOPR of the
Ableton_Live.csv template show Session view: each button named after its clip,
scene or Looper, lit while it plays, blinking slowly while it waits for its
bar (or overdubs, a Looper) and fast while it records, and launching it when
pressed. Clips are those of four tracks, the group of four the selected track
is in, in the selected scene (1-4) and the next (A-D); scenes, the group of
eight the selected one is in; Loopers, the first four in the set, 1-4 to
record, play and overdub, A-D to stop and, held, clear.

Put this folder in User Library/Remote Scripts, restart Live, and in Settings >
Link, Tempo & MIDI pick MIDI_Commander as a Control Surface with the pedal,
MIDI Commander Custom, as its Output and its Input; without the Input, only
the song and the transport. Needs the pedal's firmware 0.46 or later (0.61 for
a name longer than its place to scroll, 1.34 for Session view).

https://github.com/Charles5150/midi-commander-custom
"""

# Settings ---------------------------------------------------------------

# Where the song goes: "line" (11 large letters), "small" (18 small ones),
# "name" (4 large, in place of the bank name) or "info" (11 small, beside it)
SONG_PLACE = "line"
# "locators", "scenes", or "auto": locators when the set has any, else scenes
SONG_FROM = "auto"
# The CCs for the transport, None for none; channel 1-16
CC_CHANNEL = 16
CC_PLAY = None
CC_RECORD = None
CC_LOOP = None
CC_METRONOME = None
# Session view: the pedal's banks by name, and what each shows: "clips",
# "scenes" or "loopers". {} for none
SESSION_BANKS = {"CLIP": "clips", "SCEN": "scenes", "LOPR": "loopers"}
# The channel, and the first of the 29 CCs in a row its buttons use: clips
# 70-77, scenes 78-85, Loopers 86-89, their stop 90-93 and clear 94-97, and
# before them, 69, sent on entering and leaving those banks. This script keeps
# them from the rest of Live
SESSION_CHANNEL = 1
SESSION_CC = 70
# A clip pressed while it plays: "stop" it, or "launch" it again
PLAYING_CLIP = "stop"

# ------------------------------------------------------------------------

try:
    import unicodedata
except ImportError:  # pragma: no cover - a Live without it: accents become "?"
    unicodedata = None
try:
    import Live
except ImportError:  # outside Live, in the tests
    Live = None

PLACES = {"info": 0, "name": 1, "line": 2, "small": 3}
KEEP_ALWAYS = 1
TEXT_MAX = 32
# Live calls update_display ten times a second; the song goes out again every
# five seconds, which the pedal takes without a flicker, so a pedal plugged in
# or restarted catches up
RESEND_TICKS = 50
# How often the set is searched for Loopers
LOOPER_TICKS = 10

LABEL_MAX = 5
GET_STATE = (0xF0, 0x7D, 0x44, 0xF7)
STATE_ANSWER = (0xF0, 0x7D, 0x45)
# What a button's CC says, which the Listen commands of the template turn into
# its LED: out, slow, steady, fast
OFF, WAITING, PLAYING, RECORDING = 0, 1, 2, 3
OVERDUBBING = WAITING
EMPTY = "-"
# Each kind of bank: its first CC from SESSION_CC, and how many it has lit
CLIPS, SCENES, LOOPERS, LOOPER_STOP, LOOPER_CLEAR, SESSION_END = 0, 8, 16, 20, 24, 28
FIRST = {"clips": CLIPS, "scenes": SCENES, "loopers": LOOPERS}
LOOPER_STATES = ("stop", "record", "play", "overdub")

# Characters that do not come apart into a plain letter and a mark, as the
# tools spell them (python/lib/displayText.py)
SPELLED = {
    "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ø": "o",
    "Ø": "O", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L", "ı": "i",
    "þ": "th", "Þ": "Th", "‘": "'", "’": "'", "‚": ",", "“": '"',
    "”": '"', "„": '"', "«": '"', "»": '"', "–": "-", "—": "-",
    "−": "-", "…": "...", "·": ".", "×": "x", "÷": "/", "¡": "!",
    "¿": "?", "º": "o", "ª": "a", "°": "o", " ": " ", "\t": " ",
}


def display_text(value):
    """The text as the display can draw it: printable ASCII."""
    text = "" if value is None else str(value)
    if unicodedata is not None:
        text = unicodedata.normalize("NFC", text)
    out = []
    for c in text:
        if unicodedata is not None and unicodedata.combining(c):
            continue
        c = SPELLED.get(c, c)
        if len(c) == 1 and not 0x20 <= ord(c) <= 0x7E and unicodedata is not None:
            c = "".join(p for p in unicodedata.normalize("NFKD", c) if not unicodedata.combining(p))
        out.append("".join(p if 0x20 <= ord(p) <= 0x7E else "?" for p in c) or "?")
    return "".join(out)


def text_sysex(text, place):
    """F0 7D 48 place keep text F7: the text on the display until the host changes it."""
    body = [ord(c) for c in display_text(text)[:TEXT_MAX]]
    return tuple([0xF0, 0x7D, 0x48, PLACES[place], KEEP_ALWAYS] + body + [0xF7])


def label_sysex(button, text):
    """F0 7D 52 button 0 label F7: a button's label until the bank changes."""
    body = [ord(c) for c in display_text(text)[:LABEL_MAX].rstrip()]
    return tuple([0xF0, 0x7D, 0x52, button, 0] + body + [0xF7])


def short_label(name):
    """A name in a button's five characters: "Verse 12" as "Ver12", so numbered
    ones can be told apart."""
    text = display_text(name).strip()
    if len(text) <= LABEL_MAX:
        return text
    text = text.replace(" ", "")
    if len(text) <= LABEL_MAX:
        return text
    word = text.rstrip("0123456789")
    number = text[len(word):]
    if not number or len(number) >= LABEL_MAX:
        return text[:LABEL_MAX]
    return word[:LABEL_MAX - len(number)] + number


def index_of(items, item):
    """Where an object of Live's is in a list, 0 when it is not."""
    for i, other in enumerate(items):
        if other == item:
            return i
    return 0


# Session view ------------------------------------------------------------

def clip_slots(song):
    """The eight (track, slot) of the clip bank, None where the set has none."""
    tracks, scenes = list(song.visible_tracks), list(song.scenes)
    left = index_of(tracks, song.view.selected_track) // 4 * 4
    top = index_of(scenes, song.view.selected_scene)
    out = []
    for row in (top, top + 1):
        for column in range(left, left + 4):
            slots = tracks[column].clip_slots if column < len(tracks) else ()
            out.append((tracks[column], slots[row]) if row < len(slots) else None)
    return out


def clip_button(place):
    """(label, state) of a clip's button."""
    if place is None:
        return EMPTY, OFF
    track, slot = place
    clip = slot.clip if slot.has_clip else None
    if clip is not None:
        label = short_label(clip.name) or short_label(track.name)
    elif getattr(slot, "controls_other_clips", False):      # a group track's
        label = short_label(track.name)
    elif track.can_be_armed and track.arm:
        label = "REC"                   # pressed, it records there
    else:
        label = EMPTY
    if slot.is_triggered:
        state = WAITING
    elif clip is not None and clip.is_recording:
        state = RECORDING
    elif slot.is_playing:
        state = PLAYING
    else:
        state = OFF
    return label, state


def press_clip(place, running):
    """running: the song is. Stopped, Live still counts its clips as playing."""
    if place is None:
        return
    slot = place[1]
    recording = slot.has_clip and slot.clip.is_recording
    if PLAYING_CLIP == "stop" and running and slot.is_playing and not recording and not slot.is_triggered:
        slot.stop()
    else:
        slot.fire()


def scene_group(song):
    """The eight (index, scene) of the scene bank, None where the set has none."""
    scenes = list(song.scenes)
    top = index_of(scenes, song.view.selected_scene) // 8 * 8
    return [(i, scenes[i]) if i < len(scenes) else None for i in range(top, top + 8)]


def scene_button(place, tracks):
    """(label, state) of a scene's button. Live does not say which scene plays:
    it is the one whose every clip does."""
    if place is None:
        return EMPTY, OFF
    index, scene = place
    label = short_label(scene.name) or short_label("Scn %d" % (index + 1))
    if scene.is_triggered:
        return label, WAITING
    slots = [t.clip_slots[index] for t in tracks]
    slots = [s for s in slots if s.has_clip]
    return label, PLAYING if slots and all(s.is_playing for s in slots) else OFF


def find_loopers(song):
    """[(track, Looper)], the first four in the set, those in racks too."""
    out = []

    def look(track, devices):
        for device in devices:
            if device.class_name == "Looper":
                out.append((track, device))
            elif getattr(device, "can_have_chains", False):
                for chain in device.chains:
                    look(track, chain.devices)

    for track in list(song.tracks) + list(song.return_tracks) + [song.master_track]:
        look(track, track.devices)
    return out[:4]


def looper_parameter(looper):
    for parameter in looper.parameters:
        if parameter.name == "State":
            return parameter
    return None


def looper_states(parameter):
    """The names of the State parameter's values, in order."""
    names = [str(n).lower() for n in getattr(parameter, "value_items", ())]
    found = [next((s for s in LOOPER_STATES if n.startswith(s[:4])), None) for n in names]
    return found if set(found) == set(LOOPER_STATES) else list(LOOPER_STATES)


def looper_state(looper):
    parameter = looper_parameter(looper)
    if parameter is None:
        return "stop"
    states = looper_states(parameter)
    return states[max(0, min(int(parameter.value), len(states) - 1))]


def set_looper(looper, state):
    """Live 12's own function for the state, or the parameter before it."""
    function = getattr(looper, state, None)
    if function is not None:
        function()
        return
    parameter = looper_parameter(looper)
    if parameter is not None:
        parameter.value = looper_states(parameter).index(state)


def looper_button(place):
    """(label, state) of a Looper's button: its name, or its track's when it has none of its own."""
    if place is None:
        return EMPTY, OFF
    track, looper = place
    name = looper.name if looper.name != "Looper" else track.name
    return short_label(name), {"stop": OFF, "record": RECORDING, "play": PLAYING,
                               "overdub": OVERDUBBING}[looper_state(looper)]


def press_looper(looper):
    """Record, play, overdub, play... as a looper's one button."""
    state = looper_state(looper)
    if state == "stop":
        # Without loop_length, before Live 12, there is no telling: record
        set_looper(looper, "play" if getattr(looper, "loop_length", 0) > 0 else "record")
    else:
        set_looper(looper, "overdub" if state == "play" else "play")


def song_name(song):
    """The song's name as the settings take it, "" for none."""
    locators = list(song.cue_points)
    if SONG_FROM == "locators" or (SONG_FROM == "auto" and locators):
        now = song.current_song_time
        name = ""
        for cue in sorted(locators, key=lambda c: c.time):
            if cue.time <= now + 1e-6:
                name = cue.name
        return name
    scene = song.view.selected_scene
    return scene.name if scene is not None else ""


def transport(song):
    """(CC, value) for each transport CC set."""
    out = []
    for cc, on in ((CC_PLAY, song.is_playing), (CC_RECORD, song.record_mode),
                   (CC_LOOP, song.loop), (CC_METRONOME, song.metronome)):
        if cc is not None:
            out.append((cc, 127 if on else 0))
    return out


class MIDICommander(object):
    def __init__(self, c_instance):
        self._c = c_instance
        self._ticks = 0
        self._song = None
        self._cc = {}
        self._bank = None           # what the pedal's bank shows, a FIRST
        self._uptime = 0
        self._labels = {}
        self._states = {}
        self._loopers = []
        self._looper_ticks = 0
        self._c.log_message("MIDI Commander: started")
        self._ask()

    # What Live calls ------------------------------------------------------

    def update_display(self):
        self._ticks += 1
        if self._ticks >= RESEND_TICKS:
            self._ticks = 0
            self._song = None
            self._cc = {}
            # The LEDs again too, but not the labels: each wakes the display.
            # The answer says whether the pedal needs them
            self._states = {}
            self._ask()
        self._step()

    def refresh_state(self):
        self._song = None
        self._cc = {}
        self._show(self._bank)
        self._ask()
        self._step()

    def disconnect(self):
        self._send(text_sysex("", SONG_PLACE))
        if self._bank is not None:
            for button in self._labels:
                self._send(label_sysex(button, ""))
            for cc in self._states:
                self._send((0xB0 + SESSION_CHANNEL - 1, cc, OFF))

    def build_midi_map(self, midi_map_handle):
        # The CCs of Session view come here rather than to Live's MIDI Map
        if Live is None or not SESSION_BANKS:
            return
        for cc in range(SESSION_CC - 1, SESSION_CC + SESSION_END):
            Live.MidiMap.forward_midi_cc(self._c.handle(), midi_map_handle, SESSION_CHANNEL - 1, cc)

    def receive_midi(self, midi_bytes):
        message = tuple(midi_bytes)
        if message[:3] == STATE_ANSWER:
            self._pedal_state(message[3:-1])
        elif len(message) == 3 and message[0] == 0xB0 + SESSION_CHANNEL - 1:
            self._session_cc(message[1] - SESSION_CC, message[2])

    def connect_script_instances(self, instanciated_scripts):
        pass

    def can_lock_to_devices(self):
        return False

    def suggest_input_port(self):
        return ""

    def suggest_output_port(self):
        return "MIDI Commander Custom"

    def suggest_map_mode(self, cc_no, channel):
        return -1

    def toggle_lock(self):
        pass

    def lock_to_device(self, device):
        pass

    def unlock_from_device(self, device):
        pass

    def set_appointed_device(self, device):
        pass

    def restore_bank(self, bank):
        pass

    def show_message(self, message):
        self._c.show_message(message)

    def application(self):
        return Live.Application.get_application()

    def song(self):
        return self._c.song()

    # ----------------------------------------------------------------------

    def _send(self, message):
        self._c.send_midi(message)

    def _ask(self):
        """Ask the pedal which bank it is on; _pedal_state gets the answer."""
        if SESSION_BANKS:
            self._send(GET_STATE)

    def _pedal_state(self, data):
        if len(data) < 8:
            return
        name = "".join(chr(b) for b in data[4:8]).strip()
        bank = SESSION_BANKS.get(name)
        # Seconds since the pedal started, since firmware 1.05: fewer than
        # before, it has restarted and lost its labels
        uptime = sum(b << (7 * i) for i, b in enumerate(data[64:68]))
        if bank != self._bank or uptime < self._uptime:
            self._show(bank)
        self._uptime = uptime

    def _show(self, bank):
        """Everything of a bank goes out at the next step."""
        self._bank = bank
        self._labels = {}
        self._states = {}

    def _session_cc(self, number, value):
        if number == -1:
            # Entering a bank dropped its labels; leaving, there are none to write
            self._show(None)
            if value:
                self._ask()
            return
        if not 0 <= number < SESSION_END:
            return
        # The press has turned the button's light over: put it right
        self._states.pop(SESSION_CC + number, None)
        if value < 64:
            return
        song = self._c.song()
        try:
            if number < SCENES:
                press_clip(clip_slots(song)[number], song.is_playing)
            elif number < LOOPERS:
                place = scene_group(song)[number - SCENES]
                if place is not None:
                    place[1].fire()
            else:
                self._loopers = find_loopers(song)
                which = (number - LOOPERS) % 4
                if which < len(self._loopers):
                    looper = self._loopers[which][1]
                    if number < LOOPER_STOP:
                        press_looper(looper)
                    else:
                        set_looper(looper, "stop" if number < LOOPER_CLEAR else "clear")
        except RuntimeError as error:       # Live refusing it
            self._c.log_message("MIDI Commander: %s" % error)

    def _session(self, song):
        """[(label, state)] for the buttons of the bank the pedal is on, from 1."""
        if self._bank == "clips":
            return [clip_button(p) for p in clip_slots(song)]
        if self._bank == "scenes":
            tracks = [t for t in song.tracks if not t.is_foldable]
            return [scene_button(p, tracks) for p in scene_group(song)]
        if self._bank == "loopers":
            self._looper_ticks -= 1
            if self._looper_ticks <= 0 or not self._labels:
                self._looper_ticks = LOOPER_TICKS
                self._loopers = find_loopers(song)
            return [looper_button(p) for p in (self._loopers + [None] * 4)[:4]]
        return []

    def _session_step(self, song):
        for button, (label, state) in enumerate(self._session(song)):
            if state == PLAYING and self._bank != "loopers" and not song.is_playing:
                state = OFF         # a clip Live would go on with, silent now
            if self._labels.get(button) != label:
                self._send(label_sysex(button, label))
                self._labels[button] = label
            cc = SESSION_CC + FIRST[self._bank] + button
            if self._states.get(cc) != state:
                self._send((0xB0 + SESSION_CHANNEL - 1, cc, state))
                self._states[cc] = state

    def _step(self):
        song = self._c.song()
        name = song_name(song)
        if name != self._song:
            self._send(text_sysex(name, SONG_PLACE))
            self._song = name
        for cc, value in transport(song):
            if self._cc.get(cc) != value:
                self._send((0xB0 + CC_CHANNEL - 1, cc, value))
                self._cc[cc] = value
        self._session_step(song)


def create_instance(c_instance):
    return MIDICommander(c_instance)
