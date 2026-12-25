"""What a button does, in one plain sentence, for the configurators' editors.

    describe(row, "Short", devices={1: "HX Stomp"})
    -> "Pressed, it switches HX Stomp: FS4 on, and off on the next press."

`row` is one row of Button_Settings, LongPress_Settings or DoublePress_Settings
as a dict of strings (the commands A-J and, for the short press, the button's
options); `press` is "Short", "Long" or "Double". It reads the row as it is,
without packing the configuration, so the editor can say it again on every
change. The words are the cheat sheet's where they say what a command does
(lib/cheatSheet.py), with when it sends: a toggle's on and off, a momentary
CC's while held.
"""

from lib.cmdBinaryPacker import parse_channel_list
from lib.configSchema import CMD_FIELDS, IF_TESTS, MODIFIERS, NO_COMMAND, SLOTS
import lib.deviceDictionary as dictionary

PRESS_WORDS = {"Short": "Pressed", "Long": "Held", "Double": "Pressed twice"}
MEDIA_NAMES = {"play_pause": "play/pause", "prev": "previous track", "next": "next track",
               "vol_up": "volume up", "vol_down": "volume down"}
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

CHANNEL = "Channel_(PC/CC/Note/PB)"
# What goes out as a message, so where a Chan above it sends it is worth saying
SENDS = ("PC", "CC", "Note", "PB", "Pressure", "CCInc", "PCInc", "SysEx", "MMC", "Song", "Start", "Stop", "Panic")


def _yes(text) -> bool:
    return str(text or "").strip().upper().startswith("Y")


def _int(text):
    try:
        return int(str(text).strip())
    except (TypeError, ValueError):
        return None


def _note(number: str) -> str:
    n = _int(number)
    return f"{NOTE_NAMES[n % 12]}{n // 12 - 1}" if n is not None and 0 <= n <= 127 else f"note {number}"


def _chan(cmd: dict) -> tuple:
    """(channels, output) a Chan command names: ([2, 3], "USB"), each empty when it leaves it be."""
    try:
        mask = parse_channel_list(cmd.get(CHANNEL, ""))
    except ValueError:              # still being typed
        mask = 0
    mode = cmd.get("KeyMode_(Key)", "").strip().upper()
    return [ch for ch in range(1, 17) if mask >> (ch - 1) & 1], mode if mode in ("USB", "DIN") else ""


def _under_chans(cmds: list) -> list:
    """The commands, each with the Chan that reaches it as "Chan": the one
    right above, past an If, a Listen or a Value put to use. An empty command
    or one turned off in between stops it, as in the pedal."""
    out, chan = [], None
    for cmd in cmds:
        kind = cmd["CommandType"].strip()
        if _yes(cmd["Off"]):
            kind = ""
        if kind in ("Listen", "If") or (kind == "Value" and cmd["KeyMode_(Key)"].strip().lower() == "use"):
            out.append(cmd)
            continue
        out.append({**cmd, "Chan": chan} if chan and kind in SENDS else cmd)
        chan = _chan(cmd) if kind == "Chan" else None
    return out


def _channels(chans: list) -> str:
    return f"channel{'s' if len(chans) > 1 else ''} {_join([str(c) for c in chans])}"


def _places(chans: list, output: str) -> str:
    return (f" on {_channels(chans)}" if chans else "") + (f", over {output} only" if output else "")


class _Words:
    def __init__(self, devices=None, global_channel="", presets=None, banks=None):
        self.devices = {(_int(k) or 1): v for k, v in (devices or {}).items()}
        self.global_channel = str(global_channel or "").strip()
        self.presets = {str(k): v for k, v in (presets or {}).items() if v}
        self.banks = {str(k): v for k, v in (banks or {}).items()}

    def channel(self, cmd: dict) -> str:
        if self.global_channel.isdigit():
            return self.global_channel
        return cmd.get("Channel_(PC/CC/Note/PB)", "").strip() or "1"

    def followed(self, cmd: dict) -> str:
        """The note or CC a toggle command's LED follows, as said in words."""
        number = cmd.get("Number_(PC/CC/Note)", "").strip() or "0"
        what = f"note {_note(number)}" if cmd.get("CommandType", "").strip() == "Note" else f"CC {number}"
        return f"{what} (channel {self.channel(cmd)})"

    def bank(self, number: str) -> str:
        name, info = (list(self.banks.get(str(number).strip(), ("", ""))) + ["", ""])[:2]
        return f"bank {number}" + (f", {name}" if name else "") + (f" ({info})" if info else "")

    def clause(self, cmd: dict, off_after_hold: bool, swing=None) -> str:
        """What one command does, on the channels and the output the Chan above
        it names, which beat its own channel and the global one."""
        if cmd.get("CommandType", "").strip() == "Chan" and any(_chan(cmd)):
            return f"sends the next command{_places(*_chan(cmd))}"
        chans, output = cmd.get("Chan", ([], ""))
        if not chans:
            return self._clause(cmd, off_after_hold, swing) + _places([], output)
        on_one = _Words(self.devices if len(chans) == 1 else {}, chans[0], self.presets, self.banks)
        text = on_one._clause(cmd, off_after_hold, swing)
        if len(chans) > 1:
            text = text.replace(f"(channel {chans[0]})", f"({_channels(chans)})")
        return text + _places([], output)

    def _clause(self, cmd: dict, off_after_hold: bool, swing=None) -> str:
        """What one command does, as a verb phrase: "loads program 3 (CRUNCH)".
        `swing`, after an LFO or a Ramp, is how the CC is moved instead of sent."""
        kind = cmd.get("CommandType", "").strip()
        ch = self.channel(cmd)
        number = cmd.get("Number_(PC/CC/Note)", "").strip()
        on = cmd.get("OnValue_(CC/PB)", "").strip()
        off = cmd.get("OffValue_(CC)", "").strip()
        mode = cmd.get("KeyMode_(Key)", "").strip()
        duration = cmd.get("Duration_(Note/PB)", "").strip()
        toggle = _yes(cmd.get("Toggle_(CC/PB/Note)"))
        if kind in ("PC", "CC", "CCInc", "Note"):
            number = number or "0"      # what an empty cell sends
        if kind == "Macro":
            number, on = number or "1", on or "0"
        named = dictionary.describe(self.devices, ch, kind, number, on, "Y" if toggle else "N")

        if kind == "PC":
            preset = self.presets.get(number)
            what = named or f"program {number}" + (f" {preset}" if preset else "") + f" (channel {ch})"
            return f"loads {what}"
        if kind == "CC":
            where = named or f"CC {number} (channel {ch})"
            if swing:
                verb, how = swing
                return f"{verb} {where}{how}" + (", and stops on the next press" if toggle else "")
            on = on or "0"
            if (_int(off) or 0) > 127:     # 128: no off at all
                off = ""
            if mode.upper() in ("Y", "YES", "RANDOM"):
                on, named = f"a random value from {off or '0'} to {on}", ""
                where = f"CC {number} (channel {ch})"
            if named and toggle:
                return f"switches {where} on, and off on the next press"
            if named:
                return f"sends {where}"
            if toggle:
                return f"sends {on} on {where}, then {off or 'nothing'} on the next press"
            if off and off_after_hold:
                return f"sends {on} on {where} on a tap, and {off} after it when held"
            if off:
                return f"sends {on} on {where} while held, and {off} on release"
            return f"sends {on} on {where}"
        if kind == "Note":
            what = named or f"note {_note(number)} (channel {ch})"
            if toggle:
                return f"plays {what}, and stops it on the next press"
            if _int(duration):
                return f"plays {what} for {_int(duration) * 10} ms"
            return f"plays {what} while held"
        if kind == "PB":
            return f"bends the pitch to {on or '0'} (channel {ch})"
        if kind == "Pressure":
            return f"sends aftertouch {on or '127'} (channel {ch})"
        if kind == "Bank":
            if mode in ("", "GoTo"):
                return f"goes to {self.bank(on or '0')}"
            if mode in ("Up", "Down"):
                step = _int(on) or 1
                return f"goes {mode.lower()} {'a bank' if step == 1 else f'{step} banks'}"
            return {
                "Back": "goes back to the bank before",
                "Page": f"shows {self.bank(on or '0')} as a page",
                "PageHold": f"shows {self.bank(on or '0')} as a page while held",
                "NextConfig": "switches to the next configuration",
                "Config": f"switches to configuration {on or '1'}",
                "Setlist": f"picks setlist {on or 1}" if on.lower() != "next" else "picks the next setlist",
                "Reveal": "shows the long press labels while held",
                "Direct": "picks a bank with the next two presses",
                "Lock": "locks the switches",
                "GigView": "turns the gig view on or off",
            }.get(mode, f"changes bank ({mode})")
        if kind == "Tap":
            return {
                "": "taps the tempo", "Tap": "taps the tempo",
                "Clock": "starts or stops the MIDI clock",
                "Set": f"sets the tempo to {on or 120} BPM",
                "Up": "nudges the tempo up", "Down": "nudges the tempo down",
                "Up Repeat": "nudges the tempo up while held", "Down Repeat": "nudges the tempo down while held",
                "Record": "records a run of presses", "Playback": "plays the recorded run back",
                "Erase": "erases the recorded run",
                "Out": "taps a device's tempo" + (f" every {number}" if number not in ("", "1/4") else ""),
                "Save": "saves the tempo with the bank",
                "Scale": {"200": "doubles the tempo", "50": "halves the tempo"}.get(
                    on or "200", f"sets the tempo to {on}% of itself"),
            }.get(mode, "taps the tempo")
        if kind == "Key":
            bits = _int(number) or 0
            key = on.upper() if len(on) == 1 else on.capitalize()
            keys = "+".join([n for n, b in MODIFIERS if bits & b] + ([key] if key else [])) or "a key"
            if mode == "Down":
                return f"holds {keys} down on the computer"
            if mode == "Up":
                return f"lets {keys} go"
            return f"presses {keys} on the computer"
        if kind == "Media":
            name = MEDIA_NAMES.get(on.lower(), on.replace("_", " ").lower()) or "media"
            return f"presses the computer's {name} key"
        if kind == "MMC":
            return f"tells the recorder to {(mode or 'Play').lower()}"
        if kind == "Start":
            return "sends MIDI Start"
        if kind == "Stop":
            return "sends MIDI Stop"
        if kind == "Panic":
            return "silences every note"
        if kind == "Song":
            return f"selects song {on or '0'}" if mode in ("", "Select") else "sends a song position"
        if kind == "SysEx":
            return f"sends SysEx string {number or '0'}"
        if kind == "NRPN":
            if not number:
                return "needs a parameter number"
            return f"sends {(mode or 'NRPN').split()[0]} {number}"
        if kind == "Wait":
            if mode in ("", "Time"):
                return f"waits {duration} ms" if duration else "waits"
            if mode == "Count":
                return f"counts in {number or 'a bar'}"
            return f"waits for the next {mode.lower()}"
        if kind == "CCInc":
            return f"steps CC {number} (channel {ch}) {(mode or 'Up').split()[0].lower()}" + (" while held" if "Repeat" in mode else "")
        if kind == "PCInc":
            if mode == "Back":
                return "goes back to the preset it was on before"
            return f"goes to the {'previous' if (mode or 'Up').startswith('Down') else 'next'} preset"
        if kind == "Macro":
            return f"runs the {(mode or 'Short').lower()} list of button {number} in bank {on or 'this'}".replace("bank this", "this bank")
        if kind == "Button":
            number = number or "1"
            where = "" if on.lower() in ("", "this bank") else f" in {self.bank(on)}"
            if mode in ("Go To", "Set To"):
                state = cmd.get("OffValue_(CC)", "").strip() or "1"
                return f"{'sends' if mode == 'Go To' else 'puts'} cycle button {number}{where} " \
                       f"{'state' if mode == 'Go To' else 'at state'} {state}"
            if mode == "Back":
                return f"sends the state before on cycle button {number}{where}"
            if mode == "Reset":
                return f"starts cycle button {number}{where} again"
            return f"works button {number}{where}" + (f" ({mode.lower()})" if mode else "")
        if kind == "Exp":
            pedal = on or "1"
            if mode == "Off":
                return f"turns expression pedal {pedal} off"
            if mode == "Own":
                return f"gives expression pedal {pedal} back its own CC"
            if mode in ("", "CC") and not number:
                return f"needs a CC for expression pedal {pedal}"
            if mode in ("", "CC"):
                return f"points expression pedal {pedal} at CC {number}"
            if mode == "Loop":
                return f"records expression pedal {pedal} for {number or '1/1'} and loops it"
            return {
                "Speed": f"makes expression pedal {pedal} set the speed of the LFOs",
                "Add": f"makes expression pedal {pedal} also send the CC below",
                "Wheel": f"makes expression pedal {pedal} scroll the computer",
                "Arrows": f"makes expression pedal {pedal} press the arrow keys",
            }.get(mode, f"changes what expression pedal {pedal} sends")
        if kind == "Setting":
            what = mode or "USB Thru"
            if on.lower() == "configured":
                return f"puts {what} back as configured"
            if what == "LEDs":
                return f"sets the LEDs to {on or '?'} %"
            if what == "Thru Channel":
                return f"sends the USB thru on channel {on or '?'}"
            if what.startswith("Transpose"):
                try:
                    n = int(on)
                except ValueError:
                    n = None
                amount = "?" if n is None else f"{n:+d}" if n else "0"
                if what == "Transpose By":
                    return f"moves the USB thru's notes {amount} semitones more"
                return f"moves the USB thru's notes {amount} semitones" if n else "plays the USB thru's notes untransposed"
            name = {"USB Thru": "the USB thru", "DIN Out": "the DIN output", "USB Out": "the USB output"}.get(what, what)
            return f"turns {name} {(on or 'On').lower()}"
        if kind == "Timer":
            if mode == "Reset":
                return "puts the timer back to its start"
            if mode == "Countdown":
                return f"starts or stops a countdown from {_int(on) or 0}:{_int(cmd.get('OffValue_(CC)', '')) or 0:02d}"
            return "starts or stops the stopwatch"
        if kind == "Seq":
            if not on:
                return "plays no steps yet"
            return f"plays the steps {on}" + (f", every {mode}" if mode else "")
        if kind == "Scene":
            return "saves a scene" if mode.startswith("Save") else "recalls a scene"
        if kind == "Chan":
            return "sends what follows to " + ("both outputs" if mode.lower() in ("", "both") else f"the {mode} output")
        if kind == "Value":
            if mode.lower() == "use":
                plus = int(on) if on.lstrip("-").isdigit() else 0
                source = {"bank": "the bank's number", "setlist": "the song's place in the setlist"}.get(
                    number.lower(), f"value {number or 1}")
                sum_ = source + (f" {'+' if plus > 0 else '-'} {abs(plus)}" if plus else "")
                field = {"value": "value", "off": "Off value"}.get(off.lower(), "number")
                return f"puts {sum_} into the next command's {field}"
            if mode.lower() == "tempo":
                return f"sets value {number or 1} from the tempo, 0 at {on or '60'} BPM to 127 at {off or '180'}"
            if mode.lower() == "random":
                return f"sets value {number or 1} to a random one from {on or '0'} to {off or '127'}"
            if mode.lower() == "add":
                return f"adds {on or 0} to value {number or 1}"
            if mode.lower() == "sub":
                return f"takes {on or 0} from value {number or 1}"
            return f"sets value {number or 1} to {on or 0}"
        return f"sends {kind}"

    def condition(self, cmd: dict) -> str:
        """What an If asks: "value 1 > 3", "button 2 is on"."""
        test = cmd.get("KeyMode_(Key)", "").strip() or IF_TESTS[0]
        number = cmd.get("Number_(PC/CC/Note)", "").strip() or "1"
        on = cmd.get("OnValue_(CC/PB)", "").strip() or "0"
        what, _, how = test.partition(" ")
        if what == "Button":
            return f"button {number} is {how}"
        if what == "Value":
            return f"value {number} {how} {on}"
        if what == "Program":
            return f"the program {how} {on} (channel {self.channel(cmd)})"
        return f"the bank {how} {on}"

    def lines(self, row: dict, button: bool = True) -> list:
        """What each command A-J does on its own, "" for an empty one: the
        line a folded command shows. `button` is False for a list no switch
        holds down, as a bank's on entering, where nothing is released."""
        row = row or {}
        off_after_hold = button and _yes(row.get("Off_After_Hold"))
        out, swing = [], None
        for cmd in _under_chans([{f: str(row.get(f"{slot}_{f}", "") or "") for f in CMD_FIELDS} for slot in SLOTS]):
            kind = cmd["CommandType"].strip()
            number = cmd["Number_(PC/CC/Note)"].strip()
            on = cmd["OnValue_(CC/PB)"].strip()
            ms = cmd["Duration_(Note/PB)"].strip()
            if not kind or kind == NO_COMMAND:
                text = ""
            elif kind == "Listen":
                text = f"lights with CC {number or '0'} from the device"
            elif kind == "Cycle":
                text = "starts the next state" + (f", {on}" if on else "")
            elif kind == "Leave":
                text = "sends the commands below on leaving the bank"
            elif kind == "If":
                text = f"sends the next command only if {self.condition(cmd)}"
            elif kind == "LFO":
                text = "swings the CC below" + (f" every {on}" if on else " in time")
            elif kind == "Ramp":
                text = "ramps the CC below" + (f" over {ms} ms" if ms else "")
            else:
                if not button and kind == "CC" and not _yes(cmd["Toggle_(CC/PB/Note)"]) \
                        and cmd["KeyMode_(Key)"].strip().upper() not in ("Y", "YES", "RANDOM"):
                    cmd["OffValue_(CC)"] = ""
                text = self.clause(cmd, off_after_hold, None if _yes(cmd["Off"]) else swing)
                if not button:
                    text = text.replace(" while held", "")
            if text and not _yes(cmd["Off"]) and kind not in ("Listen", "If"):
                swing = _driven(cmd)
            out.append(text[:1].upper() + text[1:])
        return out

    def sentence(self, row: dict, press: str) -> str:
        row = row or {}
        cmds = []
        for cmd in _under_chans([{f: str(row.get(f"{slot}_{f}", "") or "") for f in CMD_FIELDS} for slot in SLOTS]):
            if cmd["CommandType"].strip() and cmd["CommandType"].strip() != NO_COMMAND and not _yes(cmd["Off"]):
                cmds.append(cmd)
        # A Chan is said with the command it reaches, and alone while there is none yet
        cmds = [c for c in cmds if c["CommandType"].strip() != "Chan"] or cmds
        if not cmds:
            return ""
        short = press == "Short"
        off_after_hold = short and _yes(row.get("Off_After_Hold"))
        listens = [c for c in cmds if c["CommandType"].strip() == "Listen"]
        parts, states, swing = [], [], None
        held_back, follows, asked = False, None, []
        for i, cmd in enumerate(cmds):
            kind = cmd["CommandType"].strip()
            if held_back:           # behind an If that never holds: never sent
                held_back, asked = False, []
                if kind in ("Note", "CC") and _yes(cmd.get("Toggle_(CC/PB/Note)")):
                    follows = follows or self.followed(cmd)
                continue
            if kind == "Listen":
                continue
            if kind == "If" and _never(cmd):
                held_back = True
                continue
            if kind == "Cycle":       # a new state: the next press runs what follows
                states.append(parts)
                parts = []
                continue
            if kind == "If":          # asked of the command right below
                asked.append(self.condition(cmd))
                continue
            if kind == "Leave":
                continue
            driven = _driven(cmd)
            before_cc = i + 1 < len(cmds) and cmds[i + 1]["CommandType"].strip() == "CC"
            if kind in ("LFO", "Ramp") or (driven and kind != "Seq" and before_cc):    # said with the CC below
                swing = driven
                continue
            text = self.clause(cmd, off_after_hold, swing)
            parts.append(text + (f"{',' if ',' in text else ''} if {' and '.join(asked)}" if asked else ""))
            swing, asked = driven, []
        states.append(parts)
        states = [s for s in states if s]
        if not states:
            out = f"{PRESS_WORDS.get(press, 'Pressed')}, it sends nothing of its own." if listens else ""
        elif len(states) == 1:
            out = f"{PRESS_WORDS.get(press, 'Pressed')}, it {_join(states[0])}."
        else:
            out = (f"{PRESS_WORDS.get(press, 'Pressed')}, it {_join(states[0])}; "
                   + "; ".join(f"the next press {_join(s)}" for s in states[1:]) + ", and round again.")
        extras = []
        if listens:
            c = listens[0]
            extras.append(f"Its light follows CC {c.get('Number_(PC/CC/Note)', '').strip() or '0'} from the device.")
        elif follows and short:
            extras.append(f"Its light follows {follows} from the computer.")
        if short:
            group = str(row.get("Group", "") or "").strip()
            if group not in ("", "None", "0"):
                extras.append(f"Lighting it switches off the others of group {group}.")
            if _yes(row.get("Momentary_Hold")):
                extras.append("Held, it stays on only while held.")
        return " ".join([out] + extras).strip()


def _driven(cmd: dict):
    """How the CC below an LFO, a Ramp, a Seq, a Tap Out or an Exp Add goes
    out, as (verb, the rest) around its number; None for any other command."""
    kind, mode = cmd.get("CommandType", "").strip(), cmd.get("KeyMode_(Key)", "").strip()
    on = cmd.get("OnValue_(CC/PB)", "").strip()
    ms = cmd.get("Duration_(Note/PB)", "").strip()
    if kind == "LFO":
        return "swings", f" every {on}" if on else " in time"
    if kind == "Ramp":
        return "ramps", f" over {ms} ms" if ms else ""
    if kind == "Seq":
        return "sends them on", ""
    if kind == "Tap" and mode == "Out":
        return "taps", " at the tempo"
    if kind == "Exp" and mode == "Add":
        return f"makes expression pedal {on or 1} also send", ""
    return None


def _never(cmd: dict) -> bool:
    """An If whose test cannot hold, a value below 0: what it guards is never
    sent, and only stands there for the LED to follow (the Mackie Control
    template)."""
    return (cmd.get("KeyMode_(Key)", "").strip() == "Value <"
            and cmd.get("OnValue_(CC/PB)", "").strip() in ("0", ""))


def _join(clauses: list) -> str:
    if len(clauses) <= 2:
        return " and ".join(clauses)
    return ", ".join(clauses[:-1]) + " and " + clauses[-1]


def describe(row: dict, press: str = "Short", devices=None, global_channel="", presets=None, banks=None) -> str:
    """One sentence for a button's list; "" when it sends nothing. `devices`
    is {channel: device name}, `presets` {program: name}, `banks` {number:
    (name, info line)}."""
    return _Words(devices, global_channel, presets, banks).sentence(row, press)


def describe_each(row: dict, button: bool = True, devices=None, global_channel="", presets=None, banks=None) -> list:
    """A line for each command A-J, "" for the empty ones; the rest as describe."""
    return _Words(devices, global_channel, presets, banks).lines(row, button)
