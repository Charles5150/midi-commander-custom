"""A Fractal Audio amp modeller and the pedal, both ways (Fractal_Bridge.py, #243).

An Axe-Fx III, FM3, FM9 or AM4 answers SysEx questions over USB: the preset
and its name, the scenes' names, which effects the preset has and whether each
is on. It does not say when any of it changes, so the bridge asks, a question
at a time, and turns the answers into CCs back to the pedal, which
LED_Feedback lights the buttons with, and into text on its display.

FractalBridge knows no port and no clock, so a test can drive it message by
message; FakeFractal is a unit to try it with (--simulate).
Protocol: "Axe-Fx III MIDI for Third-Party Devices", revision 1.4,
https://www.fractalaudio.com/downloads/misc/Axe-Fx%20III%20MIDI%20for%203rd%20Party%20Devices.pdf
"""
import re
from collections import namedtuple

from lib.midiDevice import VIRTUAL_SWITCHES, label_sysex, text_sysex

Model = namedtuple("Model", "name scenes presets bank_select")
# The byte after Fractal's manufacturer ID. The document only gives the
# Axe-Fx III's; the rest answer the same questions under their own
MODELS = {
    0x10: Model("Axe-Fx III", 8, 1024, True),
    0x11: Model("FM3", 8, 512, True),
    0x12: Model("FM9", 8, 512, True),
    0x15: Model("AM4", 4, 104, False),
}
HEADER = [0xF0, 0x00, 0x01, 0x74]

BYPASS, SCENE, PATCH_NAME, SCENE_NAME, LOOPER = 0x0A, 0x0C, 0x0D, 0x0E, 0x0F
TEMPO_TAP, TUNER, STATUS = 0x10, 0x11, 0x13
QUERY = 0x7F

# The template's CCs (make_fractal_bridge_template.py builds it from these), on
# a channel of their own: whatever the pedal sends on another goes to the Fractal
CHANNEL = 16
PAGE = 19                   # sent on entering a bank, its value the page
PAGES = SCENE_PAGE, FX_PAGE, MORE_FX_PAGE, CONTROL_PAGE = range(4)
PRESET_BACK, PRESET_ON, TUNE, TAP, RECORD, PLAY, UNDO, ONCE = range(20, 28)
FIRST_SCENE = 30
SCENES = 8
FIRST_FX = 40
FX = 16                     # CCs 40 to 55: eight on each of the two effect pages

LOOPER_BUTTONS = {RECORD: 0, PLAY: 1, UNDO: 2, ONCE: 3}
# The looper's state bits that light each button; recording and overdubbing are both REC
LOOPER_LIGHTS = {RECORD: 0b101, PLAY: 0b10, ONCE: 0b1000}

# The effects a button can switch, by the ID of the first of each four, in the
# order the buttons take them: what a foot reaches for first, the amp and cab last
FAMILIES = [
    (118, "DRV", "Drive"), (94, "WAH", "Wah"), (46, "CMP", "Compressor"), (110, "PIT", "Pitch"),
    (90, "PHA", "Phaser"), (78, "CHO", "Chorus"), (82, "FLG", "Flanger"), (86, "ROT", "Rotary"),
    (106, "TRM", "Tremolo"), (70, "DLY", "Delay"), (66, "REV", "Reverb"), (74, "MTD", "Multitap Delay"),
    (138, "MGT", "Megatap Delay"), (158, "TEN", "Ten-Tap Delay"), (178, "PLX", "Plex Delay"),
    (114, "FLT", "Filter"), (98, "FRM", "Formant"), (122, "ENH", "Enhancer"), (130, "SYN", "Synth"),
    (134, "VOC", "Vocoder"), (150, "RNG", "Ring Modulator"), (162, "RES", "Resonator"),
    (54, "PEQ", "Parametric EQ"), (50, "GEQ", "Graphic EQ"), (146, "GAT", "Gate"),
    (154, "MBC", "Multiband Compressor"), (142, "XOV", "Crossover"), (102, "VOL", "Volume"),
    (170, "TMA", "Tone Match"), (195, "IRP", "IR Player"), (58, "AMP", "Amp"), (62, "CAB", "Cab"),
]
# {effect ID: (its place in that order, label, name)}
EFFECTS = {first + i: (rank * 4 + i, f"{label}{i + 1}", f"{name} {i + 1}")
           for rank, (first, label, name) in enumerate(FAMILIES) for i in range(4)}

NOTES = ["A", "Bb", "B", "C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab"]
IN_TUNE = 2                 # cents
ON, OFF = 127, 0

ASK_EVERY = 0.12            # seconds between questions
ASK_NEXT = 0.03             # and while there is something new to find out
SETTLE = 0.5                # how long an answer that denies a press may be from before it
LOADING = 1.5               # and one that denies a preset asked for, which takes it longer
QUIET = 3.0                 # seconds without an answer: the Fractal is gone


def checksum(data) -> int:
    total = 0
    for b in data:
        total ^= b
    return total & 0x7F


def message(model: int, command: int, *data) -> list:
    out = HEADER + [model, command, *data]
    return out + [checksum(out), 0xF7]


def parse(msg):
    """(model, command, data) of a Fractal message, or None. The tuner's and
    the tempo's, sent unasked on the MIDI Out jack, carry no checksum."""
    msg = list(msg)
    if len(msg) < 7 or msg[:4] != HEADER or msg[-1] != 0xF7:
        return None
    model, command = msg[4], msg[5]
    if (command, len(msg)) in ((TEMPO_TAP, 7), (TUNER, 10)):
        return model, command, msg[6:-1]
    if len(msg) < 8 or msg[-2] != checksum(msg[:-2]):
        return None
    return model, command, msg[6:-2]


def text(data) -> str:
    """A name: 32 characters, ended by a zero or padded with spaces."""
    data = list(data)
    if 0 in data:
        data = data[:data.index(0)]
    return "".join(chr(b) if 0x20 <= b < 0x7F else " " for b in data).strip()


def scene_label(name: str) -> str:
    """A scene's name in a button's five characters; "" for one never named,
    whose button keeps its own SC1 to SC8."""
    if not name or re.fullmatch(r"scene\s*\d*", name, re.I):
        return ""
    return name if len(name) <= 5 else name.replace(" ", "")[:5]


def effect_id(name: str) -> int:
    """The ID of an effect by its name or label, "Drive 1", "drv1". Raises ValueError."""
    wanted = name.replace(" ", "").lower()
    if wanted and not wanted[-1].isdigit():
        wanted += "1"
    for i, (_, label, full) in EFFECTS.items():
        if wanted in (label.lower(), full.replace(" ", "").lower()):
            return i
    raise ValueError(f"no effect called {name!r}: as Drive 1, Delay 2, Reverb")


def cc(channel: int, number: int, value: int) -> list:
    return [0xB0 | (channel - 1), number, value]


class FractalBridge:
    """What goes each way. ask, from_pedal and from_fractal return (fractal,
    pedal): lists of messages, each a list of bytes, for one and the other.
    `now` is a clock in seconds. `notes` collects what is worth printing."""

    def __init__(self, channel: int = CHANNEL, device_channel: int = 1, place: str = "small", effects=()):
        for c in (channel, device_channel):
            if not 1 <= c <= 16:
                raise ValueError("a channel is 1 to 16")
        if channel == device_channel:
            raise ValueError("the buttons' channel and the Fractal's cannot be the same")
        self.channel = channel
        self.device_channel = device_channel
        self.place = place
        self.chosen = list(effects)[:FX]    # effect IDs for the buttons, or the preset's own
        self.page = None
        self.notes = []
        self.state = {}             # CC: on, as the pedal has it
        self._forget()

    def _forget(self):
        self.model = None           # the byte that answers
        self.heard = None           # when it last did
        self.preset = None
        self.preset_name = ""
        self.known = None           # the preset the names and effects here are of
        self.scene = None
        self.scene_names = {}
        self.effects = {}           # {effect ID: on} in this preset
        self.slots = []             # the effect ID each button switches
        self.looper = 0
        self.tuning = False
        self.shown = None           # the text on the display
        self.pressed = {}           # {what: (value, until)}: presses the answers may yet deny
        self.todo = []              # questions to ask before the usual ones
        self.turn = 0
        self.next_ask = 0.0

    # --- to the Fractal --------------------------------------------------
    def _ask(self, command, *data) -> list:
        return message(self.model, command, *data)

    def _soon(self, *questions):
        """Asked next, one at a time: a burst could outrun a small unit's buffer."""
        self.todo += [q for q in questions if q not in self.todo]
        self.next_ask = 0.0

    def ask(self, now: float) -> tuple:
        """The next question, when it is time for one."""
        if self.heard is not None and now - self.heard > QUIET:
            pedal = self.stop()
            self.notes.append(f"{MODELS[self.model].name} went quiet")
            self._forget()
            return [], pedal
        if now < self.next_ask:
            return [], []
        if self.model is None:
            # Each model only answers its own byte
            self.next_ask = now + 1.0
            return [message(m, SCENE, QUERY) for m in MODELS], []
        if self.todo:
            self.next_ask = now + ASK_NEXT
            return [self._ask(*self.todo.pop(0))], []
        self.next_ask = now + ASK_EVERY
        turns = [(SCENE, QUERY), (PATCH_NAME, QUERY, QUERY)]
        if self.page == CONTROL_PAGE:
            turns.append((LOOPER, QUERY))
        elif self.page != SCENE_PAGE:
            turns.append((STATUS,))
        # A scene renamed or a preset stored: seldom, so asked seldom
        turns = turns * 4 + [(SCENE_NAME, self.scene or 0)]
        self.turn = (self.turn + 1) % len(turns)
        return [self._ask(*turns[self.turn])], []

    def _settled(self, what, value, now) -> bool:
        """False for an answer on its way since before a press."""
        wanted, until = self.pressed.get(what, (value, 0))
        return value == wanted or now >= until

    # --- the pedal's LEDs, labels and display ----------------------------
    def _set(self, number: int, on: bool) -> list:
        if self.state.get(number) == on:
            return []
        self.state[number] = on
        return [cc(self.channel, number, ON if on else OFF)]

    def _scene_lights(self) -> list:
        return [m for i in range(SCENES) for m in self._set(FIRST_SCENE + i, i == self.scene)]

    def _fx_lights(self) -> list:
        out = []
        for i in range(FX):
            out += self._set(FIRST_FX + i, i < len(self.slots) and self.effects.get(self.slots[i], False))
        return out

    def _looper_lights(self) -> list:
        return [m for n, bits in LOOPER_LIGHTS.items() for m in self._set(n, bool(self.looper & bits))]

    def _labels(self) -> list:
        """The names of what the buttons of the bank on show do, until it changes."""
        if self.model is None:
            return []
        if self.page == SCENE_PAGE:
            words = [scene_label(self.scene_names.get(i, "")) for i in range(SCENES)]
        elif self.page in (FX_PAGE, MORE_FX_PAGE):
            first = SCENES * (self.page - FX_PAGE)
            ids = self.slots[first:first + SCENES]
            words = [EFFECTS[i][1] if i in self.effects else "" for i in ids]
            words += [""] * (SCENES - len(words))
        else:
            return []
        return [label_sysex(b, w) for b, w in zip(VIRTUAL_SWITCHES, words)]

    def _show(self, words=None) -> list:
        if words is None:
            words = " / ".join(t for t in (self.preset_name, self.scene_names.get(self.scene, "")) if t)
        if words == self.shown:
            return []
        self.shown = words
        return [text_sysex(words, self.place, "always")]

    def stop(self) -> list:
        """For the pedal on the way out: LEDs dark, labels and display its own again."""
        out = [cc(self.channel, n, OFF) for n, on in sorted(self.state.items()) if on]
        self.state = {}
        self.shown = None
        return out + [label_sysex("all", ""), text_sysex("", self.place, "always")]

    # --- from the pedal --------------------------------------------------
    def set_page(self, page: int) -> tuple:
        """The pedal is on another bank of the template: its labels, and at
        once what lights it."""
        self.page = page if page in PAGES else None
        if self.model is None:
            return [], []
        question = {FX_PAGE: (STATUS,), MORE_FX_PAGE: (STATUS,), CONTROL_PAGE: (LOOPER, QUERY)}.get(self.page)
        if question:
            self._soon(question)
        return [], self._labels()

    def go_to(self, preset: int) -> list:
        """The Program Change that loads a preset, 0 the first."""
        ch = self.device_channel - 1
        out = [[0xB0 | ch, 0, preset // 128]] if MODELS[self.model].bank_select else []
        return out + [[0xC0 | ch, preset % 128]]

    def from_pedal(self, msg, now: float) -> tuple:
        msg = list(msg)
        if not msg or not 0x80 <= msg[0] < 0xF0:
            return [], []
        if msg[0] & 0x0F != self.channel - 1:
            return [msg], []        # the expression pedals, and banks of the player's own
        if msg[0] & 0xF0 != 0xB0:
            return [], []
        number, on = msg[1], msg[2] >= 64
        if number == PAGE:
            return self.set_page(msg[2])
        if self.model is None:
            return [], self._set(number, False) if self._pressed_on(number, on) else []
        if FIRST_SCENE <= number < FIRST_SCENE + SCENES:
            return self._scene_press(number, on, now)
        if FIRST_FX <= number < FIRST_FX + FX:
            return self._fx_press(number, on, now)
        if number == TUNE:
            self.state[number] = self.tuning = on
            return [self._ask(TUNER, 1 if on else 0)], [] if on else self._show()
        if number in LOOPER_BUTTONS and (on or number in LOOPER_LIGHTS):
            # Each press is one of the looper's, its light turned over by the
            # pedal already: the state asked for then puts it right
            if number in LOOPER_LIGHTS:
                self.state[number] = on
            self._soon((LOOPER, QUERY))
            return [self._ask(LOOPER, LOOPER_BUTTONS[number])], []
        if number == TAP and on:
            return [self._ask(TEMPO_TAP)], []
        if number in (PRESET_BACK, PRESET_ON) and on and self.preset is not None:
            step = 1 if number == PRESET_ON else -1
            # Counted from the one asked for, so quick presses add up
            self.preset = (self.preset + step) % MODELS[self.model].presets
            self.pressed["preset"] = (self.preset, now + LOADING)
            self._soon((PATCH_NAME, QUERY, QUERY))
            return self.go_to(self.preset), []
        return [], []

    def _pressed_on(self, number, on) -> bool:
        """Notes a toggle's light, lit by its press; True when it was turned on."""
        if FIRST_SCENE <= number < FIRST_FX + FX or number in LOOPER_LIGHTS or number == TUNE:
            self.state[number] = on
            return on
        return False

    def _scene_press(self, number, on, now) -> tuple:
        self.state[number] = on
        scene = number - FIRST_SCENE
        if not on:
            return [], []           # its group switching it off
        if scene >= MODELS[self.model].scenes:
            self.state[number] = True
            return [], self._scene_lights()
        self.scene = scene
        self.pressed["scene"] = (scene, now + SETTLE)
        self._soon((STATUS,))
        return [self._ask(SCENE, scene)], self._scene_lights() + self._show()

    def _fx_press(self, number, on, now) -> tuple:
        self.state[number] = on
        i = number - FIRST_FX
        effect = self.slots[i] if i < len(self.slots) else None
        if effect not in self.effects:
            return [], self._set(number, False)     # nothing there in this preset
        self.effects[effect] = on
        self.pressed[effect] = (on, now + SETTLE)
        return [self._ask(BYPASS, effect & 0x7F, effect >> 7, 0 if on else 1)], []

    # --- from the Fractal ------------------------------------------------
    def from_fractal(self, msg, now: float) -> tuple:
        found = parse(msg)
        if found is None:
            return [], []
        model, command, data = found
        if command == TUNER and len(data) == 3:
            return [], self._tuner(*data)
        if model not in MODELS or (self.model is not None and model != self.model):
            return [], []
        if self.model is None:
            if command != SCENE or not data:
                return [], []
            self.model = model
            self.notes.append(f"Connected to {MODELS[model].name}")
            self.heard = now
            _, pedal = self.from_fractal(msg, now)
            self._soon((PATCH_NAME, QUERY, QUERY), (STATUS,), (LOOPER, QUERY))
            return [], pedal
        self.heard = now
        if command == SCENE and data:
            return self._scene_is(data[0], now)
        if command == PATCH_NAME and len(data) > 2:
            return self._preset_is(data[0] | data[1] << 7, text(data[2:]), now)
        if command == SCENE_NAME and len(data) > 1 and data[0] < SCENES:
            name = text(data[1:])
            if self.scene_names.get(data[0]) == name:
                return [], []
            self.scene_names[data[0]] = name
            pedal = [label_sysex(VIRTUAL_SWITCHES[data[0]], scene_label(name))] if self.page == SCENE_PAGE else []
            return [], pedal + ([] if self.tuning else self._show())
        if command == STATUS:
            return [], self._status(data, now)
        if command == LOOPER and data:
            self.looper = data[0]
            return [], self._looper_lights()
        return [], []

    def _scene_is(self, scene, now) -> tuple:
        if scene >= SCENES or not self._settled("scene", scene, now):
            return [], []
        changed = scene != self.scene
        self.scene = scene
        pedal = self._scene_lights()
        if not changed:
            return [], pedal
        # Its own effects are on in each scene
        self._soon((STATUS,))
        return [], pedal + ([] if self.tuning else self._show())

    def _preset_is(self, number, name, now) -> tuple:
        if not self._settled("preset", number, now):
            return [], []
        self.preset = number
        if (number, name) == (self.known, self.preset_name):
            return [], []
        # Another preset, or another stored in its place: all of it asked again
        self.known, self.preset_name = number, name
        self.scene_names = {}
        self._soon((SCENE, QUERY), (STATUS,), *((SCENE_NAME, i) for i in range(MODELS[self.model].scenes)))
        return [], (self._labels() if self.page == SCENE_PAGE else []) + ([] if self.tuning else self._show())

    def _status(self, data, now) -> list:
        """Three bytes an effect: its ID, low first, then bit 0 bypassed."""
        effects = {}
        for i in range(0, len(data) - 2, 3):
            effect, on = data[i] | data[i + 1] << 7, not data[i + 2] & 1
            if effect in EFFECTS:
                effects[effect] = on if self._settled(effect, on, now) else self.effects.get(effect, on)
        slots = self.chosen or sorted(effects, key=lambda e: EFFECTS[e][0])[:FX]
        moved = slots != self.slots or set(effects) != set(self.effects)
        self.effects, self.slots = effects, slots
        labels = self._labels() if moved and self.page in (FX_PAGE, MORE_FX_PAGE) else []
        return self._fx_lights() + labels

    def _tuner(self, note, string, cents) -> list:
        """The note heard and how far off, "E -12", while the tuner is on."""
        if not self.tuning or note >= len(NOTES):
            return []
        off = cents - 63
        return self._show(f"{NOTES[note]} in tune" if abs(off) <= IN_TUNE else f"{NOTES[note]} {off:+d}")


class FakeFractal:
    """A Fractal as far as the bridge needs one: three presets, their scenes
    and effects, and a looper. receive() takes a message and gives the answers."""

    PRESETS = [
        ("59 Bassguy", ["Clean", "Crunch", "Lead 1", "Lead 2"], [118, 119, 46, 70, 66, 58, 62]),
        ("Plexi 50W", ["Rhythm", "Solo"], [118, 94, 90, 70, 66, 58, 62]),
        ("Ambient Pad", ["Swell"], [46, 110, 78, 70, 71, 74, 66, 67, 130, 58, 62]),
    ]

    def __init__(self, model: int = 0x11):
        self.model = model
        self.preset = self.bank = self.scene = self.looper = 0
        self.tuner = False
        self.taps = 0
        self.other = []             # the channel messages that are not a preset's
        self.load(0)

    def load(self, preset: int):
        self.preset = preset
        self.name, scenes, effects = self.PRESETS[preset % len(self.PRESETS)]
        count = MODELS[self.model].scenes
        self.scene_names = (scenes + [""] * count)[:count]
        self.scene = 0
        # {effect: bypassed} for each scene
        self.bypassed = [{e: e < 128 and (k + s) % 3 == 0 and e not in (58, 62) for k, e in enumerate(effects)}
                         for s in range(count)]

    def _name(self, name: str) -> list:
        return [ord(c) for c in name.ljust(32)[:32]]

    def receive(self, msg) -> list:
        msg = list(msg)
        if msg[0] & 0xF0 == 0xC0:
            self.load(self.bank * 128 + msg[1])
            return []
        if msg[0] < 0xF0:
            if msg[0] & 0xF0 == 0xB0 and msg[1] == 0:
                self.bank = msg[2]
            else:
                self.other.append(msg)
            return []
        found = parse(msg)
        if found is None or found[0] != self.model:
            return []
        _, command, data = found

        def answer(*out):
            return [message(self.model, command, *out)]

        if command == SCENE:
            if data[0] < len(self.scene_names):
                self.scene = data[0]
            return answer(self.scene)
        if command == PATCH_NAME:
            return answer(self.preset & 0x7F, self.preset >> 7, *self._name(self.name))
        if command == SCENE_NAME:
            i = self.scene if data[0] == QUERY else data[0]
            return answer(i, *self._name(self.scene_names[i])) if i < len(self.scene_names) else []
        if command == BYPASS:
            effect = data[0] | data[1] << 7
            effects = self.bypassed[self.scene]
            if effect not in effects:
                return []
            if data[2] != QUERY:
                effects[effect] = bool(data[2])
            return answer(data[0], data[1], int(effects[effect]))
        if command == STATUS:
            body = [37, 0, 0x40]     # an input block, which no button switches
            for e, off in self.bypassed[self.scene].items():
                body += [e & 0x7F, e >> 7, 0x40 | int(off)]
            return answer(*body)
        if command == LOOPER:
            if data[0] == 0:        # Record: records, then overdubs, then plays
                self.looper = {0: 0b1, 0b1: 0b110, 0b110: 0b10}.get(self.looper, 0b110)
            elif data[0] == 1:
                self.looper = 0 if self.looper & 0b10 else 0b10
            elif data[0] == 3:
                self.looper ^= 0b1000
            return answer(self.looper)
        if command == TUNER:
            self.tuner = bool(data[0])
        if command == TEMPO_TAP:
            self.taps += 1
        return []
