"""The firmware each command, mode and option needs, and what a configuration
asks of a pedal running an older one (#257).

An older firmware ignores what it does not know, or takes it for something
else, and says nothing. Both configurators and CSV_to_Flash.py say it before
they write:

    This pedal runs firmware 1.50, too old for part of this configuration:
    Timer needs 1.66: Bank 3 MIX, button A

What every firmware since 0.10 knows is not here. A new command, mode or
option goes in these tables, beside its place in configSchema.py;
tests/test_firmware_needs.py says when one is missing.
"""

import re

from lib.configSchema import (
    BUTTON_FIELDS, EXPRESSION_FIELDS, GLOBAL_GROUPS, MODE, NUM, OFF, ON, CMD_FIELDS, SLOTS,
)
from lib.flashLayout import GLOBAL_DEFAULTS

# Each command type; None for one that was always there
COMMANDS = {
    "PC": None, "CC": None, "Note": None, "PB": None, "Key": None, "Start": None, "Stop": None,
    "Media": "0.10", "Bank": "0.11", "CCInc": "0.13", "SysEx": "0.13", "Tap": "0.14", "Panic": "0.21",
    "Scene": "0.23", "Wait": "0.30", "PCInc": "0.31", "Ramp": "0.34", "Cycle": "0.38", "Leave": "0.40",
    "Exp": "0.42", "LFO": "0.43", "MMC": "0.50", "Song": "0.50", "Chan": "0.51", "Seq": "0.52",
    "Value": "0.54", "If": "0.54", "Macro": "0.56", "Listen": "0.69", "Button": "0.73", "NRPN": "0.86",
    "Pressure": "0.86", "Setting": "1.52", "Timer": "1.66",
}

# The values of a command's field that came later than the command itself
OPTIONS = {
    ("PC", MODE): {"Force": "1.27"},
    ("CC", MODE): {"Random": "1.56"},
    ("CCInc", MODE): {"Up Repeat": "0.35", "Down Repeat": "0.35"},
    ("PCInc", MODE): {"Up Repeat": "0.35", "Down Repeat": "0.35", "Back": "1.48"},
    ("Media", ON): {k: "1.45" for k in ("left_click", "right_click", "middle_click", "mouse_back", "mouse_forward")},
    ("Bank", MODE): {"Config": "0.24", "NextConfig": "0.24", "Page": "0.47", "Back": "0.49", "Reveal": "0.91",
                     "Direct": "0.92", "Lock": "1.21", "GigView": "1.32", "Setlist": "1.33", "PageHold": "1.49"},
    ("SysEx", MODE): {"Value": "1.30"},
    ("Tap", MODE): {"Set": "0.37", "Up": "0.37", "Down": "0.37", "Up Repeat": "0.37", "Down Repeat": "0.37",
                    "Record": "1.24", "Playback": "1.24", "Erase": "1.24", "Out": "1.25", "Save": "1.26",
                    "Scale": "1.58"},
    ("Scene", MODE): {"Save": "0.93", "Save Long": "0.93", "Save Double": "0.93"},
    ("Wait", MODE): {"Beat": "0.85", "Bar": "0.85", "Count": "0.88"},
    ("Ramp", OFF): {"Current": "1.65"},
    ("LFO", OFF): {"Current": "1.65"},
    ("LFO", MODE): {"Smooth": "1.44"},
    ("Chan", MODE): {"USB": "0.84", "DIN": "0.84"},
    ("Exp", MODE): {"Speed": "0.70", "Add": "0.83", "Wheel": "0.95", "Arrows": "0.95", "Loop": "1.55"},
    ("Value", MODE): {"Use": "1.53", "Random": "1.56", "Tempo": "1.61"},
    ("Value", NUM): {"Bank": "1.63", "Setlist": "1.63"},
    ("If", MODE): {"Program is": "1.48", "Program is not": "1.48"},
    ("If", NUM): {"Bank Up": "1.46", "Bank Down": "1.46"},
    ("Button", MODE): {"Back": "1.51", "Go To": "1.51", "Set To": "1.51", "Reset": "1.51"},
    ("Listen", MODE): {"Slow": "0.72", "Fast": "0.72", "Dim": "0.72"},
    ("Setting", MODE): {"Thru Channel": "1.54", "Transpose": "1.54", "Transpose By": "1.54"},
}
TAP_OUT_EVERY = "1.59"      # Tap Out at another division than the beat

# The global settings, when they are not at their default; None for one that
# was always there or only goes with another
SETTINGS = {
    **dict.fromkeys(("MIDI_Channel", "RealTime_Passthrough", "ConfigName", "Exp1_CC", "Exp2_CC", "Bank_Up_LED_Mode",
                     "Bank_Down_LED_Mode", "USB_MIDI_Thru", "Remember_State", "Long_Press_ms", "LED_Brightness",
                     "LED_Rest_Brightness", "Bank_Jump_Step", "Bank_Change_Channel", "Bank_Change_CC",
                     "Double_Press_ms", "Combo_ms", "Remote_Channel", "Remote_First")),
    "Bank_Change_Mode": "0.12", "Bank_Switch_Mode": "0.17", "Sleep_After_Min": "0.18", "Setlist_Mode": "0.19",
    "Clock_Follow": "0.20", "LED_Feedback": "0.25", "Remote_Mode": "0.45", "Global_Channel": "0.51",
    "Edit_Lock": "0.53", "Kemper_Mode": "0.55", "Global_Bank": "0.57", "Boot_Banner": "0.62", "Bank_Preview": "0.66",
    "Link_Toggles": "0.77", "Beat_Counter": "0.88", "Setlist_Display": "0.94", "USB_Ports": "1.04",
    "GT1000_Mode": "1.09", "Skip_Same_PC": "1.27", "Gig_View": "1.32", "MIDI_Monitor": "1.35", "Clock_Output": "1.39",
    "Clock_Burst": "1.39", "Clock_Off_Banks": "1.39", "Silent_Wake": "1.43", "Power_On_Delay_ms": "1.47",
    "Power_On_Resend": "1.47",
}
SETTING_OPTIONS = {
    "Bank_Switch_Mode": {"Page": "1.46", "Page+MIDI": "1.46"},
    "Bank_Change_Mode": {"Song PC": "1.38", "Song CC": "1.38"},
    "Bank_Jump_Step": {"0": "1.46"},
}

# A button's own settings, when they are set
BUTTON = {
    "Label": None, "Light_Mode": None, "Group": "0.32", "Momentary_Hold": "0.39", "Tempo_Flash": "0.48",
    "Global": "0.57", "Reset_On_Bank": "0.68", "Instant_Press": "1.17", "Reload_When_Lit": "1.28",
    "On_Label": "1.37", "Off_After_Hold": "1.46", "On_Label_Source": "1.62",
}
LONG_LABEL = "0.91"

# An expression pedal's settings, when they are not at their default; None for
# one that was always there or only goes with another
EXPRESSION = {
    **dict.fromkeys(("Min_ADC", "Max_ADC", "Curve", "Invert", "Channel", "Toe_Level", "Heel_Level", "Auto_Off_ms",
                     "Box_1", "Box_2", "Box_3", "Zones")),
    "Toe_Button": "0.15", "Heel_Button": "0.15", "Out_Min": "0.33", "Out_Max": "0.33", "Auto_Button": "0.41",
    "Output": "0.44", "Send_On_Bank": "0.87", "Takeover": "1.18", "Display": "1.29", "Middle_Points": "1.41",
}
EXPRESSION_OPTIONS = {
    "Output": {"PitchBend": "0.44", "CC14": "0.44", "Speed": "0.70", "Wheel": "0.95", "Arrows": "0.95",
               "Switches": "1.10", "Zones": "1.31", "Tempo": "1.60", **{f"SysEx {i}": "1.30" for i in range(16)}},
    "Display": {"Bar+Label": "1.46"},
}
EXPRESSION_REST = {"Toe_Button": "None", "Heel_Button": "None", "Auto_Button": "None", "Out_Min": "0",
                   "Out_Max": "127", "Output": "CC", "Send_On_Bank": "N", "Takeover": "Jump", "Display": "Off"}
BANK_EXPRESSION = "0.28"
BANK_EXPRESSION_RANGE = "0.33"
BANK_EXPRESSION_CC = {"Speed": "0.70", "Wheel": "0.95", "Arrows": "0.95", "Tempo": "1.60"}

# The lists a command can be in, where the list itself came later
LONG_PRESS, DOUBLE_PRESS, ENTER_LIST, BANK_SWITCH, POWER_ON = None, "0.26", "0.12", "0.17", "1.47"
BANK_SWITCH_LABEL = "1.08"
BANK_SWITCH_HOLD = "1.42"

SETLIST, SEVERAL_SETLISTS = "0.19", "1.33"
COMBOS, MIDI_MAP, PRESET_NAMES = "0.59", "0.90", "1.20"
SYSEX_VALUE = "1.30"        # VV and CS in a SysEx string
LIVE_VALUES, LIVE_TIMER = "1.20", "1.66"

SHOWN = 10                  # needs said, and places for each
PLACES = 3

_NAMES = {label: name.lstrip("\u2026 ") for _, items in GLOBAL_GROUPS for label, name, _ in items}
_BUTTON_NAMES = {f["col"]: f["label"] for f in BUTTON_FIELDS}
_EXPRESSION_NAMES = {f["col"]: f["label"] for f in EXPRESSION_FIELDS}


def parse(version):
    """(major, minor) of "1.66" or "1.45-cfw.1", or None."""
    m = re.match(r"\s*v?(\d+)\.(\d+)", str(version or ""))
    return (int(m[1]), int(m[2])) if m else None


def _versions(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _versions(v)
    elif value:
        yield value


# The oldest firmware that knows everything here
NEWEST = max((v for table in (COMMANDS, OPTIONS, SETTINGS, SETTING_OPTIONS, BUTTON, EXPRESSION, EXPRESSION_OPTIONS,
                              BANK_EXPRESSION_CC, {"": TAP_OUT_EVERY, "$": LIVE_TIMER, "power": POWER_ON})
              for v in _versions(table)), key=parse)


def _command(cmd: dict):
    """(version, what) a command needs: the latest of its type and options."""
    kind = cmd.get("CommandType", "")
    found = [(COMMANDS.get(kind), kind)]
    for (of, col), values in OPTIONS.items():
        value = cmd.get(col, "")
        if of != kind or not value:
            continue
        # A check box holds Y in the CSV, and is the one option there is
        option = next(iter(values)) if value.upper() == "Y" and len(values) == 1 else value
        name = {OFF: f"{kind} from {option}", NUM: f"{kind} on {option}"}.get(col, f"{kind} {option}")
        found.append((values.get(option), name))
    if kind == "Tap" and cmd.get(MODE) == "Out" and cmd.get(NUM, "") not in ("", "1/4"):
        found.append((TAP_OUT_EVERY, f"Tap Out every {cmd[NUM]}"))
    return max(((v, what) for v, what in found if v), key=lambda f: parse(f[0]), default=None)


def _live(text: str):
    """(version, what) the live values in a text need, or None."""
    marks = re.findall(r"\$([VNTS$1-8])", str(text).upper())
    if "S" in marks:
        return LIVE_TIMER, "$S, the stopwatch, in a text"
    return (LIVE_VALUES, f"${marks[0]} in a text") if marks else None


def needs(sections: dict) -> list:
    """[(version, what, where)] for sections as configDiff.config_sections
    gives them, in the configuration's order."""
    out = []

    def add(version, what, where=""):
        if version:
            out.append((version, what, where))

    def text(value, where):
        found = _live(value)
        if found:
            add(*found, where)

    def commands(row, where, since=None, name=""):
        for slot in SLOTS:
            cmd = {f: row.get(f"{slot}_{f}", "") for f in CMD_FIELDS}
            if not cmd["CommandType"]:
                continue
            add(since, name, where)
            found = _command(cmd)
            if found:
                add(*found, where)
            if cmd["CommandType"] == "Cycle":
                text(cmd[ON], where)

    for r in sections.get("Global_Settings", []):
        label, value = r["Label"], r.get("Value", "")
        name = _NAMES.get(label, label)
        option = SETTING_OPTIONS.get(label, {}).get(value)
        if option:
            add(option, f"{name}: {value}", "Global")
        elif value != GLOBAL_DEFAULTS.get(label, value):
            add(SETTINGS.get(label), name, "Global")

    banks = {}
    for r in sections.get("Bank_Naming", []):
        n = r["Bank_Number"]
        banks[n] = f"Bank {n} {r.get('Bank_Name_Large', '')}".rstrip()
        text(r.get("Bank_Name_Large", ""), banks[n])
        text(r.get("Bank_Info_Small", ""), banks[n])

    for section, press, since in (("Button_Settings", "", None), ("LongPress_Settings", ", long press", LONG_PRESS),
                                  ("DoublePress_Settings", ", double press", DOUBLE_PRESS)):
        for r in sections.get(section, []):
            n = r["Bank_Number"]
            where = f"{banks.get(n, f'Bank {n}')}, button {r['Button_Identifier']}{press}"
            if section == "Button_Settings":
                for col, version in BUTTON.items():
                    value = r.get(col, "")
                    if value and value not in ("N", "None", "Toggle state"):
                        add(version, _BUTTON_NAMES[col], where)
                text(r.get("Label", ""), where)
                text(r.get("On_Label", ""), where)
            if r.get("Long_Label"):
                add(LONG_LABEL, "Long press label", where)
                text(r["Long_Label"], where)
            commands(r, where, since, "Double press")

    for r in sections.get("BankEnter_Settings", []):
        n = r["Bank_Number"]
        commands(r, f"{banks.get(n, f'Bank {n}')}, on entering", ENTER_LIST, "A list on entering a bank")

    for r in sections.get("BankSwitch_Settings", []):
        where = f"Bank {r['Switch']} switch, {r['Press'].lower()} press"
        if r.get("Label"):
            add(BANK_SWITCH_LABEL, "A bank switch's label", where)
            text(r["Label"], where)
        if r.get("Momentary_Hold") == "Y":
            add(BANK_SWITCH_HOLD, "A bank switch momentary when held", where)
        commands(r, where, BANK_SWITCH, "A list on a bank switch")

    for r in sections.get("PowerOn_Settings", []):
        commands(r, "At power on", POWER_ON, "A list at power on")

    for r in sections.get("Expression_Settings", []):
        where = f"Expression pedal {r['Pedal']}"
        for col, version in EXPRESSION.items():
            value = r.get(col, "")
            if not value or value == EXPRESSION_REST.get(col):
                continue
            option = EXPRESSION_OPTIONS.get(col, {}).get(value)
            if option or version:
                add(option or version, f"{_EXPRESSION_NAMES[col]} {value}" if option else _EXPRESSION_NAMES[col], where)

    for r in sections.get("BankExpression_Settings", []):
        n = r["Bank_Number"]
        for p in ("1", "2"):
            where = f"{banks.get(n, f'Bank {n}')}, expression pedal {p}"
            cc = r.get(f"Exp{p}_CC", "")
            if cc in BANK_EXPRESSION_CC:
                add(BANK_EXPRESSION_CC[cc], f"An expression pedal on {cc} in a bank", where)
            elif r.get(f"Exp{p}_Min") or r.get(f"Exp{p}_Max"):
                add(BANK_EXPRESSION_RANGE, "An expression pedal's range in a bank", where)
            elif cc or r.get(f"Exp{p}_Channel"):
                add(BANK_EXPRESSION, "An expression pedal's CC in a bank", where)

    for r in sections.get("SysEx_Strings", []):
        if {"VV", "CS"} & set(r.get("Bytes", "").split()):
            add(SYSEX_VALUE, "VV or CS in a SysEx", f"SysEx string {r['Index']}")

    setlist = sections.get("Setlist", [])
    if any(r.get("List", "1") not in ("", "1") for r in setlist):
        add(SEVERAL_SETLISTS, "More than one setlist", "Setlist")
    elif setlist:
        add(SETLIST, "The setlist", "Setlist")
    for section, version, what in (("Combo_Settings", COMBOS, "A combination of two switches"),
                                   ("MidiMap_Settings", MIDI_MAP, "The MIDI map"),
                                   ("Preset_Names", PRESET_NAMES, "A preset name")):
        if sections.get(section):
            add(version, what)
    return out


def too_old(sections: dict, version) -> list:
    """One line for each thing the pedal's firmware does not know, the newest
    first: "Timer needs 1.66: Bank 3 MIX, button A". [] when it knows it all,
    or its version cannot be read."""
    runs = parse(version)
    if runs is None or runs >= parse(NEWEST):
        return []
    found = {}
    for needed, what, where in needs(sections):
        if parse(needed) > runs:
            places = found.setdefault((parse(needed), needed, what), {})
            if where:
                places[where] = True
    lines = []
    for (_, needed, what), places in sorted(found.items(), key=lambda f: f[0][0], reverse=True):
        places = list(places)
        more = len(places) - PLACES
        where = "; ".join(places[:PLACES]) + (f"; and {more} more" if more > 0 else "")
        lines.append(f"{what} needs {needed}" + (f": {where}" if where else ""))
    return lines


TOO_OLD = "This pedal runs firmware "        # how the warning starts
ADVICE = "Update the firmware first, or write it anyway: the pedal ignores these or takes them for something else."


def warning(sections: dict, version) -> list:
    """The lines to say before writing: what it is about, the needs, the first
    SHOWN of them, and what to do; [] when there is nothing to say."""
    lines = too_old(sections, version)
    if not lines:
        return []
    if len(lines) > SHOWN:
        lines = lines[:SHOWN] + [f"and {len(lines) - SHOWN} more"]
    return [f"{TOO_OLD}{version}, too old for part of this configuration:"] + [f"- {line}" for line in lines] + [ADVICE]
