"""Pack a parsed configuration CSV into the flash image the firmware expects.

The layout is in flashLayout, which follows
firmware/Core/Inc/flash_midi_settings.h.
"""

from contextlib import contextmanager

import lib.channelPorts as channelPorts
import lib.cmdBinaryPacker as cbp
import lib.settingsBinaryPacker as sbp
from lib.displayText import display_bytes
from lib.flashLayout import (
    NUM_BANKS, BUTTON_IDS, EXP_BUTTON_IDS, BOX_SWITCH_IDS, LABEL_LEN, EXP_STRIDE,
    SYSEX_STRING_COUNT, SYSEX_STRING_MAX, BANK_SWITCH_LISTS, SETLIST_MAX, COMBO_COUNT,
    DOUBLE_PRESS_OFFSET, EXT2_OFFSET, EXT2_MARKER, EXT2_MAP_OFFSET, MIDI_MAP_COUNT, MIDI_MAP_STRIDE,
    EXT2_TAKEOVER_OFFSET, EXT2_EXP_DISPLAY_OFFSET, EXP_POINTS, EXT2_EXP_POINTS_SIZE,
    LABEL_SOURCES, EXT2_LABEL_SOURCES_SIZE,
    EXT2_CLOCK_OFFSET, CLOCK_NO_USB, CLOCK_NO_DIN, CLOCK_BURST_MAX,
    EXT2_POWER_ON_OFFSET, POWER_ON_RESEND, POWER_ON_DELAY_MAX_MS, EXT2_POWER_LIST_SIZE,
    EXT2_BANK_SWITCH_LABELS_SIZE, BANK_SWITCH_HOLD_BYTE, PRESET_NAME_LEN, PRESET_NAME_COUNT, SETLIST_COUNT, SETLIST_NAME_LEN,
)

LONG_PRESS_SECTION = "LongPress_Settings"
DOUBLE_PRESS_SECTION = "DoublePress_Settings"
EXPRESSION_SECTION = "Expression_Settings"
BANK_ENTER_SECTION = "BankEnter_Settings"
SYSEX_SECTION = "SysEx_Strings"
BANK_SWITCH_SECTION = "BankSwitch_Settings"
SETLIST_SECTION = "Setlist"
BANK_EXPRESSION_SECTION = "BankExpression_Settings"
BANK_EXP_COLUMNS = ["Bank_Number", "Exp1_CC", "Exp1_Channel", "Exp1_Min", "Exp1_Max",
                    "Exp2_CC", "Exp2_Channel", "Exp2_Min", "Exp2_Max"]
COMBO_SECTION = "Combo_Settings"
COMBO_COLUMNS = ["Switches", "Bank", "Run_Bank", "Run_Button", "Run_List"]
# MIDI map: messages arriving over USB turned into others on the DIN output
MIDI_MAP_SECTION = "MidiMap_Settings"
# Names of the programs 0-127, for $N in a label (firmware 1.20)
PRESET_NAMES_SECTION = "Preset_Names"
POWER_ON_SECTION = "PowerOn_Settings"
POWER_ON_KEY = {"List": "Power_On"}
PRESET_NAME_COLUMNS = ["Program", "Name"]
# The bank switches with a label of their own (firmware 1.08)
BANK_SWITCH_LABELED = ["Down", "Up"]
MIDI_MAP_COLUMNS = ["In_Type", "In_Channel", "In_Number", "In_Min", "In_Max",
                    "Out_Type", "Out_Channel", "Out_Number", "Out_Min", "Out_Max",
                    "Run_Bank", "Run_Button", "Run_List", "Keep"]
# The message types, by the status byte the firmware compares
MIDI_MAP_TYPES = {"Note": 0x90, "CC": 0xB0, "PC": 0xC0, "Pressure": 0xD0, "PitchBend": 0xE0}
MIDI_MAP_RUN = "Run"
MIDI_MAP_NOTHING = "Nothing"
MIDI_MAP_OUT_TYPES = {**MIDI_MAP_TYPES, MIDI_MAP_RUN: 0x01, MIDI_MAP_NOTHING: 0x00}
EXP_CURVES = {"LINEAR": 0, "LOG": 1, "EXP": 2}
# What a pedal sends: a 7-bit CC, Pitch Bend, or a 14-bit CC pair (MSB on the
# CC, LSB on CC + 32)
EXP_OUTPUTS = {"CC": 0, "PITCHBEND": 1, "CC14": 2, "SPEED": 3, "WHEEL": 4, "ARROWS": 5, "SWITCHES": 6,
               "TEMPO": 7}
EXP_OUT_SWITCHES = 6
EXP_MIN_TRAVEL = 100  # the least from Min_ADC to Max_ADC that expression.c takes
EXP_OUT_TEMPO = 7  # the tempo, Out_Min and Out_Max in BPM (firmware 1.60)
EXP_OUT_SYSEX = 0x10   # + the stored SysEx string (firmware 1.30)
EXP_OUT_ZONES = 0x20   # + the number of zones, 2-8 (firmware 1.31)
EXP_ZONES_MAX = 8
EXP_OUTPUT_CHOICES = (["CC", "PitchBend", "CC14", "Speed", "Wheel", "Arrows", "Switches", "Zones", "Tempo"]
                      + [f"SysEx {i}" for i in range(16)])
# How a pedal takes over a CC left at another value (firmware 1.18)
EXP_TAKEOVERS = {"JUMP": 0, "CATCHUP": 1, "SCALED": 2}
# What the display shows while a pedal moves (firmware 1.29)
EXP_DISPLAYS = {"OFF": 0, "NUMBER": 1, "BAR": 2, "BAR+LABEL": 3, "DETAILS": 3}
EXP_DEFAULTS = {
    "Min_ADC": "80", "Max_ADC": "3900", "Curve": "Linear", "Invert": "N",
    "Channel": "Global", "Toe_Button": "None", "Heel_Button": "None",
    "Toe_Level": "120", "Heel_Level": "7", "Out_Min": "0", "Out_Max": "127",
    "Auto_Button": "None", "Auto_Off_ms": "500", "Output": "CC", "Send_On_Bank": "N", "Takeover": "Jump",
    "Display": "Off",
    "Box_1": "None", "Box_2": "None", "Box_3": "None", "Zones": "", "Middle_Points": "",
}
BOX_COLUMNS = ["Box_1", "Box_2", "Box_3"]


def _key(bank, button) -> tuple:
    b = str(bank).strip()
    if b.endswith(".0"):
        b = b[:-2]
    return (b, str(button).strip().upper())


def _pedal(row) -> str:
    """An Expression_Settings row's pedal, "1" or "2" (a spreadsheet may have
    written "1.0")."""
    p = str(row.get("Pedal", "")).strip()
    return p[:-2] if p.endswith(".0") else p


@contextmanager
def _at(where):
    """Name the place a packing error comes from: "Button_Settings bank 3
    button B, command C (CC): Channel must be 1-16, not '17'"."""
    try:
        yield
    except ValueError as e:
        raise ValueError(f"{where}, {e}") from None


def empty_long_press_settings(num_banks=NUM_BANKS):
    """A LongPress_Settings frame with one blank row per bank/button."""
    import pandas as pd

    from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES

    rows = []
    for bank in range(num_banks):
        for btn in BUTTON_IDS:
            row = {"Bank_Number": str(bank), "Button_Identifier": btn, "Long_Label": ""}
            for slot in SLOT_NAMES:
                for f in CMD_FIELDS:
                    row[f"{slot}_{f}"] = "N" if f.startswith("Toggle") else ""
                row[f"{slot}_KeyMode_(Key)"] = ""
            rows.append(row)
    return pd.DataFrame(rows)


SYSEX_VALUE = 0x80          # where the value goes, stored in a string (firmware 1.30)
SYSEX_VALUE_TOKEN = "VV"
SYSEX_CHECKSUM_TOKEN = "CS"
ROLAND_ID = 0x41
ROLAND_COMMANDS = (0x11, 0x12)  # RQ1 and DT1: the address starts after either


def _sysex_bytes(text):
    """(stored bytes, problem): a SysEx string as stored, F0 and F7 dropped,
    VV as SYSEX_VALUE and CS as SYSEX_VALUE | the first byte it sums; or a
    plain-word problem with no bytes."""
    s = "" if text is None else str(text).strip()
    if s.lower() in ("", "nan"):
        return b"", ""
    out = []
    for token in s.replace(",", " ").split():
        t = token.lower()
        if t == SYSEX_VALUE_TOKEN.lower():
            out.append(SYSEX_VALUE_TOKEN)
            continue
        if t == SYSEX_CHECKSUM_TOKEN.lower():
            out.append(None)
            continue
        t = t[2:] if t.startswith("0x") else t
        try:
            v = int(t, 16)
        except ValueError:
            return b"", f"“{token}” is not a byte in hexadecimal, VV or CS"
        if v > 0xFF:
            return b"", f"“{token}” is not a byte in hexadecimal, VV or CS"
        out.append(v)
    while out and out[0] == 0xF0:
        out.pop(0)
    while out and out[-1] == 0xF7:
        out.pop()
    high = next((v for v in out if isinstance(v, int) and v > 0x7F), None)
    if high is not None:
        return b"", f"{high:02X} is over 7F; only F0 and F7 at the ends may be"
    out = [SYSEX_VALUE if v == SYSEX_VALUE_TOKEN else v for v in out]
    if len(out) > SYSEX_STRING_MAX:
        # Cut to fit, as it always was, unless the checksum would go with it
        kept = b"" if None in out else bytes(out[:SYSEX_STRING_MAX])
        return kept, f"{len(out)} bytes, more than the {SYSEX_STRING_MAX} a string holds"
    if None in out:
        if out.index(None) != len(out) - 1:
            return b"", "CS, the checksum, must be the last byte"
        first = next((i + 1 for i in range(2, len(out) - 1) if out[i] in ROLAND_COMMANDS), None)
        if out[0] != ROLAND_ID or first is None:
            return b"", "CS is a Roland checksum: the message must start 41 and hold 12 (or 11) before the address"
        out[-1] = SYSEX_VALUE | first
    return bytes(out), ""


def parse_sysex_bytes(text) -> bytes:
    """Parse "F0 41 10 42 F7" into the bytes to store.

    Bytes are hexadecimal, the convention every device manual uses; an
    optional 0x prefix is accepted. A leading F0 and trailing F7 are stripped
    because they are added when sending. Everything else must be 0x00..0x7F,
    or VV where a value goes, or CS last for a Roland checksum; anything
    invalid yields an empty string rather than a wrong message.
    """
    return _sysex_bytes(text)[0]


def sysex_problem(text) -> str:
    """What parse_sysex_bytes would drop in a SysEx string, or "".

    The packer keeps its rule, an empty message rather than a wrong one; an
    editor asks this first, so nothing is lost without a word."""
    return _sysex_bytes(text)[1]


def check_sysex_strings(df):
    """Raise ValueError at the first string the packer would empty or cut."""
    if df is None or "Bytes" not in df.columns:
        return
    index = df["Index"] if "Index" in df.columns else range(len(df))
    for i, text in zip(index, df["Bytes"]):
        problem = sysex_problem(text)
        if problem:
            raise ValueError(f"SysEx string {cbp.cell_text(i)}: {problem}")


def sysex_text(stored: bytes) -> str:
    """A stored SysEx string as it is written: hex bytes, VV and CS."""
    return " ".join(SYSEX_VALUE_TOKEN if b == SYSEX_VALUE else SYSEX_CHECKSUM_TOKEN if b > SYSEX_VALUE
                    else f"{b:02X}" for b in stored)


def empty_bank_switch_settings():
    """A BankSwitch_Settings frame with one blank row per switch and press."""
    import pandas as pd

    from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES

    rows = []
    for switch, press in BANK_SWITCH_LISTS:
        row = {"Switch": switch, "Press": press, "Label": "", "Momentary_Hold": "N" if press == "Short" else ""}
        for slot in SLOT_NAMES:
            for f in CMD_FIELDS:
                row[f"{slot}_{f}"] = "N" if f.startswith("Toggle") else ""
            row[f"{slot}_KeyMode_(Key)"] = ""
        rows.append(row)
    return pd.DataFrame(rows)


def empty_setlist():
    """A Setlist frame with no entries."""
    import pandas as pd

    return pd.DataFrame(columns=["Position", "Bank_Number"])


def _name(value) -> str:
    """A cell holding a name: any text but an empty cell's, None and Default too."""
    text = "" if value is None else str(value).strip()
    return "" if text.lower() == "nan" else text


def setlists(df) -> dict:
    """{list 1-4: (name, [banks in order])} of a Setlist frame, or of its rows
    as dicts. A row's List
    is the setlist it is in (firmware 1.33), 1 when empty, as in a CSV made
    before there were several; its Name names that setlist, on any of its rows.

    Rows may be in any order and may skip positions; invalid bank numbers are
    dropped rather than stored, since the firmware stops at the first one.
    """
    entries = {n: [] for n in range(1, SETLIST_COUNT + 1)}
    names = {n: "" for n in entries}
    if df is not None:
        rows = df.to_dict("records") if hasattr(df, "to_dict") else list(df)
        for i, row in enumerate(rows, start=1):
            which = _cell(row.get("List")) or "1"
            with _at(f"{SETLIST_SECTION} row {i}"):
                try:
                    n = int(float(which))
                except ValueError:
                    n = 0
                if n not in entries:
                    raise ValueError(f"List must be 1-{SETLIST_COUNT}, not {which!r}")
                name = _name(row.get("Name"))
                if name:
                    if names[n] and names[n] != name:
                        raise ValueError(f"setlist {n} is named both {names[n]!r} and {name!r}")
                    names[n] = name
            try:
                pos = float(str(row.get("Position", "")).strip())
                bank = int(float(str(row.get("Bank_Number", "")).strip()))
            except ValueError:
                continue
            if 0 <= bank < NUM_BANKS:
                entries[n].append((pos, bank))
    return {n: (names[n], [b for _, b in sorted(e, key=lambda e: e[0])][:SETLIST_MAX])
            for n, e in entries.items()}


def setlist_frame(lists: dict):
    """A Setlist frame from {list: (name, [banks])}; the List and Name columns
    only when a configuration uses them, so one with a single setlist reads
    as it always did."""
    import pandas as pd

    several = any(banks for n, (_, banks) in lists.items() if n != 1)
    named = any(name for name, _ in lists.values())
    columns = ["Position", "Bank_Number"] + (["List"] if several or named else []) + (["Name"] if named else [])
    rows = []
    for n in sorted(lists):
        name, banks = lists[n]
        if name and not banks:
            banks = [None]    # the name needs a row to stand on
        for i, b in enumerate(banks):
            row = {"Position": str(i + 1) if b is not None else "", "Bank_Number": "" if b is None else str(b)}
            if "List" in columns:
                row["List"] = str(n)
            if "Name" in columns:
                row["Name"] = name if i == 0 else ""
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def _banks_bytes(banks) -> bytes:
    return bytes(list(banks) + [0xFF] * (SETLIST_MAX - len(banks)))


def pack_setlist(df):
    """The first setlist, the one in the slot: up to SETLIST_MAX bank numbers
    ordered by Position, padded with 0xFF."""
    return _banks_bytes(setlists(df)[1][1])


def pack_ext2_setlists(df) -> bytes:
    """Setlists 2 to 4 for the second extension area (firmware 1.33), then the
    names of all four, space padded; erased where there is none."""
    lists = setlists(df)
    out = b"".join(_banks_bytes(lists[n][1]) for n in range(2, SETLIST_COUNT + 1))
    for n in range(1, SETLIST_COUNT + 1):
        name = lists[n][0]
        out += display_bytes(name, SETLIST_NAME_LEN) if name else b"\xff" * SETLIST_NAME_LEN
    return out


def empty_combos():
    """A Combo_Settings frame with no combinations."""
    import pandas as pd

    return pd.DataFrame(columns=COMBO_COLUMNS)


def parse_combo_switches(text) -> tuple:
    """"1+2", "A + B" or "3 4" -> the two switch indexes, lowest first."""
    names = str(text).upper().replace("+", " ").replace(",", " ").split()
    if len(names) != 2 or any(n not in BUTTON_IDS for n in names) or names[0] == names[1]:
        raise ValueError(f"Combination switches must be two different switches such as 1+2, not {text!r}")
    return tuple(sorted(BUTTON_IDS.index(n) for n in names))


def pack_combos(df) -> bytes:
    """Four bytes per combination: the pair, the bank it counts in plus one (0
    for every bank), and the bank, button and list it runs. Rows without
    switches are left out; the rest of the table is erased flash (0xFF)."""
    out = bytearray(b"\xff" * (COMBO_COUNT * 4))
    seen = set()
    n = 0
    if df is None:
        return bytes(out)
    for _, row in df.iterrows():
        switches = _cell(row.get("Switches"))
        if switches == "":
            continue
        a, b = parse_combo_switches(switches)
        scope_text = _cell(row.get("Bank"))
        if scope_text == "" or scope_text.upper() in ("ALL", "EVERY", "ANY"):
            scope = 0
        else:
            try:
                scope = int(float(scope_text)) + 1
            except ValueError:
                scope = -1
            if not 1 <= scope <= NUM_BANKS:
                raise ValueError(f"Combination {switches}: Bank must be All or a bank 0-31, not {scope_text!r}")
        try:
            bank = int(float(_cell(row.get("Run_Bank"))))
        except ValueError:
            bank = -1
        if not 0 <= bank < NUM_BANKS:
            raise ValueError(f"Combination {switches}: Run_Bank must be a bank 0-31, not {_cell(row.get('Run_Bank'))!r}")
        button = _cell(row.get("Run_Button")).upper()
        if button not in BUTTON_IDS:
            raise ValueError(f"Combination {switches}: Run_Button must be one of {', '.join(BUTTON_IDS)}, not {_cell(row.get('Run_Button'))!r}")
        list_text = _cell(row.get("Run_List")) or cbp.MACRO_LISTS[0]
        lists = {m.upper(): i for i, m in enumerate(cbp.MACRO_LISTS)}
        if list_text.upper() not in lists:
            raise ValueError(f"Combination {switches}: Run_List must be one of {', '.join(cbp.MACRO_LISTS)}, not {list_text!r}")
        if (a, b, scope) in seen:
            raise ValueError(f"Combination {switches} is there twice for the same bank")
        seen.add((a, b, scope))
        if n >= COMBO_COUNT:
            raise ValueError(f"At most {COMBO_COUNT} combinations fit in a configuration")
        out[n * 4 : n * 4 + 4] = bytes([a | (b << 4), scope, bank,
                                        (lists[list_text.upper()] << 4) | BUTTON_IDS.index(button)])
        n += 1
    return bytes(out)


def empty_midi_map():
    """A MidiMap_Settings frame with no entries."""
    import pandas as pd

    return pd.DataFrame(columns=MIDI_MAP_COLUMNS)


def _map_name(text, names, what):
    """A type cell -> its name in ``names``, whatever the case."""
    for name in names:
        if name.upper() == text.upper():
            return name
    raise ValueError(f"{what} must be one of {', '.join(names)}, not {text!r}")


def _map_number(text, what, blank, lo=0, hi=127):
    """A number cell of the map: ``blank`` when empty, Any or Same."""
    if text == "" or text.upper() in ("ANY", "SAME", "ALL"):
        return blank
    try:
        v = int(float(text))
    except ValueError:
        v = -1
    if not lo <= v <= hi:
        raise ValueError(f"{what} must be {lo}-{hi}, not {text!r}")
    return v


def pack_midi_map(df) -> bytes:
    """MIDI_MAP_STRIDE bytes per entry, as flash_midi_settings.h describes
    them; rows without In_Type are left out and the rest of the table is
    erased flash (0xFF)."""
    out = bytearray(b"\xff" * (MIDI_MAP_COUNT * MIDI_MAP_STRIDE))
    if df is None:
        return bytes(out)
    n = 0
    for _, row in df.iterrows():
        in_text = _cell(row.get("In_Type"))
        if in_text == "":
            continue
        n += 1
        if n > MIDI_MAP_COUNT:
            raise ValueError(f"At most {MIDI_MAP_COUNT} MIDI map entries fit in a configuration")
        with _at(f"{MIDI_MAP_SECTION} entry {n}"):
            in_type = _map_name(in_text, MIDI_MAP_TYPES, "In_Type")
            out_type = _map_name(_cell(row.get("Out_Type")) or in_type, MIDI_MAP_OUT_TYPES, "Out_Type")
            in_channel = _map_number(_cell(row.get("In_Channel")), "In_Channel", 0, 1, 16)
            numbered = in_type in ("Note", "CC", "PC")
            in_number = _map_number(_cell(row.get("In_Number")), "In_Number", 0xFF)
            if not numbered and in_number != 0xFF:
                raise ValueError(f"a {in_type} has no number: leave In_Number empty")
            in_min = _map_number(_cell(row.get("In_Min")), "In_Min", 0)
            in_max = _map_number(_cell(row.get("In_Max")), "In_Max", 127)
            if in_min > in_max:
                raise ValueError(f"In_Min {in_min} is above In_Max {in_max}")
            entry = [MIDI_MAP_TYPES[in_type], in_channel, in_number, in_min, in_max,
                     MIDI_MAP_OUT_TYPES[out_type]]
            if out_type == MIDI_MAP_RUN:
                bank = _map_number(_cell(row.get("Run_Bank")), "Run_Bank", -1, 0, NUM_BANKS - 1)
                if bank < 0:
                    raise ValueError(f"Run_Bank must be a bank 0-{NUM_BANKS - 1}")
                button = _cell(row.get("Run_Button")).upper()
                if button not in BUTTON_IDS:
                    raise ValueError(f"Run_Button must be one of {', '.join(BUTTON_IDS)}, not {_cell(row.get('Run_Button'))!r}")
                lists = {m.upper(): i for i, m in enumerate(cbp.MACRO_LISTS)}
                list_text = (_cell(row.get("Run_List")) or cbp.MACRO_LISTS[0]).upper()
                if list_text not in lists:
                    raise ValueError(f"Run_List must be one of {', '.join(cbp.MACRO_LISTS)}, not {row.get('Run_List')!r}")
                entry += [bank, (lists[list_text] << 4) | BUTTON_IDS.index(button), 0xFF, 0xFF]
            else:
                out_channel = _map_number(_cell(row.get("Out_Channel")), "Out_Channel", 0, 1, 16)
                out_number = _map_number(_cell(row.get("Out_Number")), "Out_Number", 0xFF)
                if out_type in ("Note", "CC") and out_number == 0xFF and not numbered:
                    raise ValueError(f"a {in_type} has no number to keep: give the {out_type} an Out_Number")
                lo_text, hi_text = _cell(row.get("Out_Min")), _cell(row.get("Out_Max"))
                # Neither: the value as it came; one: that value always
                out_min = _map_number(lo_text or hi_text, "Out_Min", 0xFF)
                out_max = _map_number(hi_text or lo_text, "Out_Max", 0xFF)
                entry += [out_channel, out_number, out_min, out_max]
            keep = 1 if cbp.yes_no(_cell(row.get("Keep")), "Keep") else 0
            entry += [keep, 0xFF]
        out[(n - 1) * MIDI_MAP_STRIDE : n * MIDI_MAP_STRIDE] = bytes(entry)
    return bytes(out)


def pack_long_labels(df, column="Long_Label") -> bytes:
    """The labels of the long presses (the Long_Label column of LongPress_Settings,
    firmware 0.91), or the buttons' alternate labels (the On_Label
    column of Button_Settings, firmware 1.37), LABEL_LEN bytes per button; all
    0xFF when there are none."""
    rows = {}
    if df is not None and column in df.columns:
        for _, row in df.iterrows():
            rows[_key(row["Bank_Number"], row["Button_Identifier"])] = row.get(column, "")
    if not any(_cell(v) for v in rows.values()):
        return b"\xff" * (NUM_BANKS * len(BUTTON_IDS) * LABEL_LEN)
    return b"".join(pack_label(rows.get((str(bank), btn), ""))
                    for bank in range(NUM_BANKS) for btn in BUTTON_IDS)


def pack_label_sources(df) -> bytes:
    """Two bits per button in bank order. Default-only settings leave flash erased."""
    out = bytearray(b"\xff" * EXT2_LABEL_SOURCES_SIZE)
    if df is None or "On_Label_Source" not in df:
        return bytes(out)
    sources = {_key(bank, btn): _cell(value) for bank, btn, value in
               zip(df["Bank_Number"], df["Button_Identifier"], df["On_Label_Source"])}
    for bank in range(NUM_BANKS):
        for i, btn in enumerate(BUTTON_IDS):
            source = sources.get((str(bank), btn)) or LABEL_SOURCES[0]
            if source not in LABEL_SOURCES:
                raise ValueError(f"Button_Settings bank {bank} button {btn}, On_Label_Source "
                                 f"must be one of {', '.join(LABEL_SOURCES)}, not {source!r}")
            if source != LABEL_SOURCES[0]:
                k = bank * len(BUTTON_IDS) + i
                shift = 2 * (k % 4)
                out[k // 4] &= ~(3 << shift)
                out[k // 4] |= LABEL_SOURCES.index(source) << shift
    return bytes(out)


def pack_bank_switch_labels(df) -> bytes:
    """The labels of Bank Down and Bank Up, from the Label column of their short
    press rows in BankSwitch_Settings (firmware 1.08), then a byte with a bit
    cleared for each switch whose Momentary_Hold is Y (firmware 1.42); all 0xFF
    when there are none. The switch runs the same lists in every bank, so it
    has one label."""
    labels, hold = {}, 0xFF
    if df is not None:
        for _, row in df.iterrows():
            switch = _cell(row.get("Switch")).title()
            press = _cell(row.get("Press")).title()
            text = _name(row.get("Label"))
            held = _cell(row.get("Momentary_Hold")).upper().startswith("Y")
            if (text or held) and press != "Short":
                raise ValueError(f"{BANK_SWITCH_SECTION} {switch} {press}: only the short press "
                                 f"row has a label and Momentary_Hold")
            if held and switch in BANK_SWITCH_LABELED:
                hold &= ~(1 << BANK_SWITCH_LABELED.index(switch))
            if text:
                labels[switch] = text
    if not labels and hold == 0xFF:
        return b"\xff" * EXT2_BANK_SWITCH_LABELS_SIZE
    packed = (b"".join(pack_label(labels.get(switch, "")) for switch in BANK_SWITCH_LABELED)
              if labels else b"\xff" * BANK_SWITCH_HOLD_BYTE)
    return (packed + bytes([hold])).ljust(EXT2_BANK_SWITCH_LABELS_SIZE, b"\xff")


def empty_preset_names():
    """A Preset_Names frame with no names."""
    import pandas as pd

    return pd.DataFrame(columns=PRESET_NAME_COLUMNS)


def pack_preset_names(df) -> bytes:
    """PRESET_NAME_LEN display bytes per program 0-127 (firmware 1.20), space
    padded; a program with no name stays erased."""
    out = bytearray(b"\xff" * (PRESET_NAME_COUNT * PRESET_NAME_LEN))
    seen = set()
    if df is None:
        return bytes(out)
    for n, (_, row) in enumerate(df.iterrows(), start=1):
        program, name = _cell(row.get("Program")), _name(row.get("Name"))
        if not program and not name:
            continue
        with _at(f"{PRESET_NAMES_SECTION} row {n}"):
            try:
                p = int(float(program))
            except ValueError:
                p = -1
            if not 0 <= p < PRESET_NAME_COUNT:
                raise ValueError(f"Program must be 0-{PRESET_NAME_COUNT - 1}, not {program!r}")
            if p in seen:
                raise ValueError(f"program {p} is named twice")
            seen.add(p)
            if not name:
                continue
            out[p * PRESET_NAME_LEN:(p + 1) * PRESET_NAME_LEN] = display_bytes(name, PRESET_NAME_LEN)
    return bytes(out)


def pack_ext2(sections: dict):
    """The second extension area, or None when nothing goes there."""
    parts = [pack_midi_map(sections.get(MIDI_MAP_SECTION)),
             pack_long_labels(sections.get(LONG_PRESS_SECTION)),
             pack_bank_switch_labels(sections.get(BANK_SWITCH_SECTION)),
             pack_preset_names(sections.get(PRESET_NAMES_SECTION)),
             pack_ext2_setlists(sections.get(SETLIST_SECTION)),
             pack_long_labels(sections.get("Button_Settings"), "On_Label"),
             expression_points(sections.get(EXPRESSION_SECTION)),
             pack_power_on_list(sections.get(POWER_ON_SECTION)),
             pack_label_sources(sections.get("Button_Settings"))]
    takeover = expression_takeover(sections.get(EXPRESSION_SECTION))
    shows = expression_display(sections.get(EXPRESSION_SECTION))
    with _at("Global_Settings"):
        clock = clock_settings(sections.get("Global_Settings"))
        power = power_on_settings(sections.get("Global_Settings"))
    if (takeover == 0xFF and shows == 0xFF and clock.count(0xFF) == len(clock)
            and power.count(0xFF) == len(power) and all(p.count(0xFF) == len(p) for p in parts)):
        return None
    header = bytearray(EXT2_MARKER.ljust(EXT2_MAP_OFFSET, b"\xff"))
    header[EXT2_TAKEOVER_OFFSET] = takeover
    header[EXT2_EXP_DISPLAY_OFFSET] = shows
    header[EXT2_CLOCK_OFFSET:EXT2_CLOCK_OFFSET + len(clock)] = clock
    header[EXT2_POWER_ON_OFFSET:EXT2_POWER_ON_OFFSET + len(power)] = power
    return bytes(header) + b"".join(parts)


def bank_list(text) -> list:
    """A list of banks, "3 5-7" or "3, 5, 6, 7", as sorted numbers."""
    banks = set()
    for part in _cell(text).replace(",", " ").split():
        lo, sep, hi = part.partition("-")
        try:
            first, last = int(lo), int(hi) if sep else int(lo)
        except ValueError:
            raise ValueError(f"banks must be numbers or ranges, as 3 5-7, not {text!r}") from None
        if not 0 <= first <= last < NUM_BANKS:
            raise ValueError(f"banks must be 0-{NUM_BANKS - 1}, not {part!r}")
        banks.update(range(first, last + 1))
    return sorted(banks)


def clock_settings(df) -> bytes:
    """Clock_Output, Clock_Burst and Clock_Off_Banks as bytes 6 to 11 of the
    second extension area (firmware 1.39); all 0xFF when they are the defaults,
    as erased flash is."""
    values = _global_values(df)
    out = bytearray(b"\xff" * 6)
    port = values.get("Clock_Output", "").upper() or "BOTH"
    if port not in ("BOTH", "USB", "DIN"):
        raise ValueError(f"Clock_Output must be Both, USB or DIN, not {values['Clock_Output']!r}")
    out[0] = {"BOTH": 0xFF, "USB": 0xFF & ~CLOCK_NO_DIN, "DIN": 0xFF & ~CLOCK_NO_USB}[port]
    burst = values.get("Clock_Burst", "") or "0"
    try:
        beats = int(float(burst))
    except ValueError:
        beats = -1
    if not 0 <= beats <= CLOCK_BURST_MAX:
        raise ValueError(f"Clock_Burst must be 0-{CLOCK_BURST_MAX} beats, not {burst!r}")
    if beats:
        out[1] = beats
    mask = (1 << NUM_BANKS) - 1
    for bank in bank_list(values.get("Clock_Off_Banks", "")):
        mask &= ~(1 << bank)
    out[2:6] = mask.to_bytes(4, "little")
    return bytes(out)


def _global_values(df) -> dict:
    values = {}
    if df is not None:
        for _, row in df.iterrows():
            values[str(row.get("Label", "")).strip()] = _cell(row.get("Value"))
    return values


def power_on_settings(df) -> bytes:
    """Power_On_Delay_ms and Power_On_Resend as bytes 12 and 13 of the second
    extension area (firmware 1.47): the wait in tenths of a second, and what is
    sent again; 0xFF for no wait and nothing, as erased flash is."""
    values = _global_values(df)
    delay = values.get("Power_On_Delay_ms", "") or "0"
    try:
        ms = int(float(delay))
    except ValueError:
        ms = -1
    if not 0 <= ms <= POWER_ON_DELAY_MAX_MS:
        raise ValueError(f"Power_On_Delay_ms must be 0-{POWER_ON_DELAY_MAX_MS}, not {delay!r}")
    resend = values.get("Power_On_Resend", "") or "Off"
    names = {name.upper(): name for name in POWER_ON_RESEND}
    if resend.upper() not in names:
        raise ValueError(f"Power_On_Resend must be {', '.join(POWER_ON_RESEND)}, not {resend!r}")
    tenths = (ms + 50) // 100
    return bytes([tenths if tenths else 0xFF, POWER_ON_RESEND[names[resend.upper()]]])


def empty_power_on_settings():
    """A PowerOn_Settings frame with its one list, empty."""
    import pandas as pd

    from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES
    row = dict(POWER_ON_KEY)
    for slot in SLOT_NAMES:
        for f in CMD_FIELDS:
            row[f"{slot}_{f}"] = "N" if f.startswith("Toggle") else ""
        row[f"{slot}_KeyMode_(Key)"] = ""
    return pd.DataFrame([row])


def pack_power_on_list(df) -> bytes:
    """The power on list (firmware 1.47), the row of PowerOn_Settings whose List
    is Power_On, padded to EXT2_POWER_LIST_SIZE; all 0xFF when it is empty."""
    out = b""
    if df is not None:
        for n, (_, row) in enumerate(df.iterrows(), start=1):
            name = _cell(row.get("List"))
            if name.upper() != POWER_ON_KEY["List"].upper():
                raise ValueError(f"{POWER_ON_SECTION} row {n}: List must be Power_On, not {name!r}")
            if out:
                raise ValueError(f"{POWER_ON_SECTION}: Power_On is there twice")
            with _at(f"{POWER_ON_SECTION} Power_On"):
                out = bytes(cbp.pack_row(row))
    if not any(out):
        return b"\xff" * EXT2_POWER_LIST_SIZE
    return out.ljust(EXT2_POWER_LIST_SIZE, b"\xff")


def empty_sysex_strings():
    """An empty SysEx string table."""
    import pandas as pd

    return pd.DataFrame([{"Index": str(i), "Bytes": ""} for i in range(SYSEX_STRING_COUNT)])


def pack_sysex_strings(df) -> bytes:
    rows = {}
    if df is not None:
        for _, row in df.iterrows():
            key = str(row.get("Index", "")).strip()
            if key.endswith(".0"):
                key = key[:-2]
            rows[key] = row
    out = b""
    for i in range(SYSEX_STRING_COUNT):
        row = rows.get(str(i))
        payload = parse_sysex_bytes(row.get("Bytes")) if row is not None else b""
        out += bytes([len(payload)]) + payload.ljust(SYSEX_STRING_MAX, b"\x00")
    return out


def empty_bank_enter_settings(num_banks=NUM_BANKS):
    """A BankEnter_Settings frame with one blank row per bank."""
    import pandas as pd

    from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES

    rows = []
    for bank in range(num_banks):
        row = {"Bank_Number": str(bank)}
        for slot in SLOT_NAMES:
            for f in CMD_FIELDS:
                row[f"{slot}_{f}"] = "N" if f.startswith("Toggle") else ""
            row[f"{slot}_KeyMode_(Key)"] = ""
        rows.append(row)
    return pd.DataFrame(rows)


def empty_expression_settings():
    """An Expression_Settings frame with the default calibration for both pedals."""
    import pandas as pd

    return pd.DataFrame(
        [{"Pedal": str(i + 1), **EXP_DEFAULTS} for i in range(2)]
    )


def _to_int(value, default):
    """A number of Expression_Settings; an empty cell is its default."""
    text = _cell(value)
    if text == "":
        return default
    try:
        return int(float(text))
    except (ValueError, OverflowError):
        raise ValueError(f"{EXPRESSION_SECTION}: {text!r} is not a number") from None


def expression_send_on_bank(df) -> int:
    """The Send_On_Bank flags of both pedals, as bits 2 and 3 of global byte 35
    (firmware 0.87), where older firmware leaves them alone."""
    bits = 0
    if df is not None:
        for _, row in df.iterrows():
            pedal = _pedal(row)
            if pedal in ("1", "2") and cbp.yes_no(
                    cbp.cell_text(row.get("Send_On_Bank")), f"Expression pedal {pedal}: Send_On_Bank"):
                bits |= sbp.EXP_SEND_ON_BANK << (int(pedal) - 1)
    return bits


def expression_takeover(df) -> int:
    """The Takeover of both pedals, two bits each in byte 4 of the second
    extension area (firmware 1.18), pedal 1 in the low ones; 0xFF when both
    jump, as erased flash does."""
    modes = [0, 0]
    if df is not None and "Takeover" in df.columns:
        for _, row in df.iterrows():
            pedal = _pedal(row)
            if pedal not in ("1", "2"):
                continue
            text = str(row.get("Takeover", "")).strip().upper().replace(" ", "").replace("-", "").replace("_", "")
            if text in ("", "NAN", "NONE"):
                text = "JUMP"
            if text == "CATCH":
                text = "CATCHUP"
            if text in ("SCALE", "SCALING"):
                text = "SCALED"
            if text not in EXP_TAKEOVERS:
                raise ValueError(f"Expression pedal {pedal}: Takeover must be Jump, CatchUp or Scaled, "
                                 f"not {row.get('Takeover')!r}")
            modes[int(pedal) - 1] = EXP_TAKEOVERS[text]
    if modes == [0, 0]:
        return 0xFF
    return 0xF0 | modes[0] | modes[1] << 2


def expression_display(df) -> int:
    """What the display shows while each pedal moves, two bits each in byte 5
    of the second extension area (firmware 1.29), pedal 1 in the low ones;
    0xFF when neither shows anything, as erased flash does."""
    modes = [0, 0]
    if df is not None and "Display" in df.columns:
        for _, row in df.iterrows():
            pedal = _pedal(row)
            if pedal not in ("1", "2"):
                continue
            text = str(row.get("Display", "")).strip().upper()
            if text in ("", "NAN", "NONE", "N", "NO"):
                text = "OFF"
            if text not in EXP_DISPLAYS:
                raise ValueError(f"Expression pedal {pedal}: Display must be Off, Number, Bar or Bar+Label, "
                                 f"not {row.get('Display')!r}")
            modes[int(pedal) - 1] = EXP_DISPLAYS[text]
    if modes == [0, 0]:
        return 0xFF
    # Both pedals on Bar+Label would otherwise collide with the erased Off byte.
    if modes == [3, 3]:
        return 0x0F
    return 0xF0 | modes[0] | modes[1] << 2


def pedal_readings(lo_text, hi_text, pedal) -> tuple:
    """Min_ADC and Max_ADC as numbers. The firmware takes its defaults for both,
    without a word, unless they rise by at least EXP_MIN_TRAVEL."""
    lo = max(0, min(4095, _to_int(lo_text, int(EXP_DEFAULTS["Min_ADC"]))))
    hi = max(0, min(4095, _to_int(hi_text, int(EXP_DEFAULTS["Max_ADC"]))))
    if lo + EXP_MIN_TRAVEL > hi:
        raise ValueError(f"Expression pedal {pedal}: the first reading, Min_ADC ({lo}), must be at least "
                         f"{EXP_MIN_TRAVEL} below the second, Max_ADC ({hi}). For a pedal that reads higher "
                         f"at the heel, put the lower one first and turn Invert on")
    return lo, hi


def middle_points(text, lo, hi, pedal) -> list:
    """A Middle_Points cell, "2900 3670 3820": the pedal's readings a quarter,
    half and three quarters of the way, in either order, as rising numbers
    between Min_ADC and Max_ADC; [] when the cell is empty."""
    names = _cell(text).replace(",", " ").replace("/", " ").split()
    if not names:
        return []
    try:
        points = sorted(int(float(n)) for n in names)
    except ValueError:
        points = []
    if (len(points) != EXP_POINTS or len(set(points)) != EXP_POINTS
            or not (lo < points[0] and points[-1] < hi)):
        raise ValueError(f"Expression pedal {pedal}: Middle_Points must be the {EXP_POINTS} readings at a "
                         f"quarter, half and three quarters of the way, as 1200 2000 2900, all different "
                         f"and between Min_ADC ({lo}) and Max_ADC ({hi}), not {text!r}")
    return points


def expression_points(df) -> bytes:
    """The middle points of both pedals, for the second extension area
    (firmware 1.41): all 0xFF when neither has them, as erased flash."""
    out = bytearray(b"\xff" * EXT2_EXP_POINTS_SIZE)
    if df is None or "Middle_Points" not in df.columns:
        return bytes(out)
    for _, row in df.iterrows():
        pedal = _pedal(row)
        if pedal not in ("1", "2"):
            continue
        lo, hi = pedal_readings(row.get("Min_ADC"), row.get("Max_ADC"), pedal)
        at = (int(pedal) - 1) * EXP_POINTS * 2
        for k, v in enumerate(middle_points(row.get("Middle_Points"), lo, hi, pedal)):
            out[at + 2 * k:at + 2 * k + 2] = v.to_bytes(2, "little")
    return bytes(out)


def zone_buttons(text, i=0) -> list:
    """A Zones cell, "1 2 3 4" or "None A B", heel first: the switch entering
    each zone taps, 0xFF for none."""
    names = _cell(text).replace(",", " ").replace("/", " ").split()
    if not 2 <= len(names) <= EXP_ZONES_MAX:
        raise ValueError(f"Expression pedal {i + 1}: Zones must list 2 to {EXP_ZONES_MAX} switches, "
                         f"heel first, as 1 2 3 4 or None A B, not {text!r}")
    out = []
    for name in names:
        if name.upper() in ("NONE", "-"):
            out.append(0xFF)
        elif name.upper() in EXP_BUTTON_IDS:
            out.append(EXP_BUTTON_IDS.index(name.upper()))
        else:
            raise ValueError(f"Expression pedal {i + 1}: in Zones, {name!r} is not a switch: "
                             f"{', '.join(EXP_BUTTON_IDS)} or None")
    return out


def pack_expression_settings(df) -> bytes:
    """Two 16 byte records: min/max ADC (LE), curve, invert, channel, toe and
    heel buttons and levels, output range, auto-engage button and off delay,
    output kind. With Output Switches the jack holds a box of switches, and
    bytes 7 to 9 say what its switches hold down instead; with Output Zones
    bytes 7 to 14 say what entering each zone taps."""
    rows = {}
    if df is not None:
        for _, row in df.iterrows():
            rows[_pedal(row)] = row
    out = b""
    for i in range(2):
        row = rows.get(str(i + 1))
        get = (lambda k: row.get(k, EXP_DEFAULTS[k])) if row is not None else (lambda k: EXP_DEFAULTS[k])
        lo, hi = pedal_readings(get("Min_ADC"), get("Max_ADC"), i + 1)
        # Linear, Log or Logarithmic, Exp or Exponential
        c = cbp.cell_text(get("Curve")).upper()
        if not c.startswith(("LIN", "LOG", "EXP")) and c != "":
            raise ValueError(f"Expression pedal {i + 1}: Curve must be Linear, Log or Exp, not {get('Curve')!r}")
        curve = EXP_CURVES["LOG"] if c.startswith("LOG") else EXP_CURVES["EXP"] if c.startswith("EXP") else EXP_CURVES["LINEAR"]
        invert = 1 if cbp.yes_no(cbp.cell_text(get("Invert")), f"Expression pedal {i + 1}: Invert") else 0
        ch_text = cbp.cell_text(get("Channel"))
        channel = 0 if ch_text.upper().startswith("G") or ch_text in ("", "0") else cbp.ranged_int(
            ch_text, 1, 16, f"Expression pedal {i + 1}: Channel, when not Global,")

        # Switch behaviour: a button per direction (0xFF when unused) and levels
        def button(key):
            text = cbp.cell_text(get(key)).upper()
            if text in ("", "NONE", "NAN", "OFF", "-"):
                return 0xFF
            if text not in EXP_BUTTON_IDS:
                raise ValueError(f"Expression pedal {i + 1}: {key} must be None, "
                                 f"{', '.join(EXP_BUTTON_IDS)}, not {get(key)!r}")
            return EXP_BUTTON_IDS.index(text)

        toe_btn, heel_btn = button("Toe_Button"), button("Heel_Button")
        toe_level = max(1, min(127, _to_int(get("Toe_Level"), 120)))
        heel_level = max(0, min(127, _to_int(get("Heel_Level"), 7)))
        # Output range; the firmware reads 0 to 0 as the full range, as older
        # tools wrote zeros there
        out_min = max(0, min(127, _to_int(get("Out_Min"), 0)))
        out_max = max(0, min(127, _to_int(get("Out_Max"), 127)))
        # Auto-engage: the button + 1, so the zeros older tools wrote mean none,
        # and the rest at the heel before it goes off, in 10 ms steps (0xFF is
        # erased flash)
        auto_btn = button("Auto_Button")
        auto_btn = 0 if auto_btn == 0xFF else auto_btn + 1
        auto_off = max(1, min(254, round(_to_int(get("Auto_Off_ms"), 500) / 10)))
        out_text = str(get("Output")).strip().upper().replace(" ", "").replace("-", "").replace("_", "")
        if out_text in ("", "NAN", "NONE"):
            out_text = "CC"
        if out_text in ("PB", "PITCH"):
            out_text = "PITCHBEND"
        if out_text in ("CC14BIT", "14BIT", "14BITCC"):
            out_text = "CC14"
        sysex = out_text[5:] if out_text.startswith("SYSEX") else None
        if sysex is not None and sysex.isdigit() and int(sysex) < SYSEX_STRING_COUNT:
            output = EXP_OUT_SYSEX | int(sysex)
        elif out_text == "ZONES":
            output = EXP_OUT_ZONES
        elif out_text in EXP_OUTPUTS:
            output = EXP_OUTPUTS[out_text]
        else:
            raise ValueError(f"Expression pedal {i + 1}: Output must be CC, PitchBend, CC14, Speed, Wheel, Arrows, "
                             f"Switches, Zones, Tempo or SysEx 0-15, not {get('Output')!r}")
        if output == EXP_OUT_TEMPO:  # the range in BPM
            out_min = cbp.tempo_range_byte(_to_int(get("Out_Min"), cbp.TEMPO_EXP_MIN))
            out_max = cbp.tempo_range_byte(_to_int(get("Out_Max"), cbp.TEMPO_EXP_MAX))
        if output == EXP_OUT_SWITCHES:
            box = []
            for col in BOX_COLUMNS:
                text = str(get(col)).strip()
                if text.upper() in ("", "NONE", "NAN", "OFF", "-"):
                    box.append(0xFF)
                    continue
                names = {n.upper(): n for n in BOX_SWITCH_IDS}
                if text.upper() not in names:
                    raise ValueError(f"Expression pedal {i + 1}: {col} must be None, "
                                     f"{', '.join(BOX_SWITCH_IDS)}, not {text!r}")
                box.append(BOX_SWITCH_IDS.index(names[text.upper()]))
            toe_btn, heel_btn, toe_level = box
            auto_btn = 0
        if output == EXP_OUT_ZONES:
            zones = zone_buttons(get("Zones"), i)
            output |= len(zones)
            zones += [0xFF] * (EXP_ZONES_MAX - len(zones))
            toe_btn, heel_btn, toe_level, heel_level, out_min, out_max, auto_btn, auto_off = zones

        out += bytes([lo & 0xFF, lo >> 8, hi & 0xFF, hi >> 8, curve, invert, channel,
                      toe_btn, heel_btn, toe_level, heel_level,
                      out_min, out_max, auto_btn, auto_off, output]) + bytes(EXP_STRIDE - 16)
    return out


# Bit 7 of a label's first character, free since labels are ASCII: the button
# goes back to off, and a cycle button to its start, when the bank changes.
LABEL_RESET_BIT = 0x80
# And of its second (1.17): the short list goes out as the button is pressed,
# even when it has a long or double press list.
LABEL_INSTANT_BIT = 0x80
# And of its third (1.28): the lit toggle button sends its list again when
# pressed, and stays on, rather than switch off.
LABEL_RELOAD_BIT = 0x80
# The fourth character holds the short list's CC release option.
LABEL_OFF_AFTER_HOLD_BIT = 0x80


def pack_label(value, reset=False, instant=False, reload=False, off_after_hold=False) -> bytes:
    """Label cell -> LABEL_LEN display bytes (see display_text), space padded,
    with LABEL_RESET_BIT set in the first one when ``reset`` is true and
    LABEL_INSTANT_BIT in the second when ``instant`` is, and LABEL_RELOAD_BIT
    in the third when ``reload`` is. The fourth carries ``off_after_hold``."""
    text = "" if value is None else str(value)
    if text.strip().lower() == "nan":
        text = ""
    out = bytearray(display_bytes(text.strip(), LABEL_LEN))
    if reset:
        out[0] |= LABEL_RESET_BIT
    if instant:
        out[1] |= LABEL_INSTANT_BIT
    if reload:
        out[2] |= LABEL_RELOAD_BIT
    if off_after_hold:
        out[3] |= LABEL_OFF_AFTER_HOLD_BIT
    return bytes(out)


def empty_bank_expression_settings(num_banks=NUM_BANKS):
    """A BankExpression_Settings frame: every bank keeps the pedals' own settings."""
    import pandas as pd

    rows = [{"Bank_Number": str(b), **{c: "" for c in BANK_EXP_COLUMNS[1:]}}
            for b in range(num_banks)]
    return pd.DataFrame(rows, columns=BANK_EXP_COLUMNS)


def _cell(value) -> str:
    text = "" if value is None else str(value).strip()
    return "" if text.lower() in ("nan", "none", "default") else text


def bank_exp_cc_byte(value) -> int:
    """CSV cell -> stored byte: empty/Default 0xFF, Off 0x80, Speed 0x82, Wheel 0x84,
    Arrows 0x85, Tempo 0x87, otherwise a CC 0-127."""
    text = _cell(value)
    if text == "":
        return 0xFF
    if text.lower() == "off":
        return cbp.EXP_TARGET_OFF
    if text.lower() == "speed":
        return cbp.EXP_TARGET_SPEED
    if text.lower() == "wheel":
        return cbp.EXP_TARGET_WHEEL
    if text.lower() == "arrows":
        return cbp.EXP_TARGET_ARROWS
    if text.lower() == "tempo":
        return cbp.EXP_TARGET_TEMPO
    if text.lower() == "default":
        return 0xFF
    try:
        return cbp.ranged_int(text, 0, 127, "the CC")
    except ValueError:
        raise ValueError(f"the CC must be 0-127, Off, Speed, Tempo, Wheel or Arrows, not {text!r}") from None


def bank_exp_channel_byte(value) -> int:
    """CSV cell -> stored byte: empty/Default 0xFF, otherwise a channel 1-16."""
    text = _cell(value)
    if text.lower() in ("", "default"):
        return 0xFF
    return cbp.ranged_int(text, 1, 16, "the channel")


def bank_exp_range_byte(value, tempo=False) -> int:
    """CSV cell -> stored byte: empty/Default 0xFF, otherwise a value 0-127,
    or a BPM when the bank puts the pedal on Tempo. A number outside the range,
    as BPM are once the pedal is off Tempo, counts as the nearest end, as in
    Out_Min and Out_Max."""
    text = _cell(value)
    if text.lower() in ("", "default"):
        return 0xFF
    try:
        number = int(float(text))
    except (ValueError, OverflowError):
        raise ValueError(f"must be a number or empty, not {text!r}") from None
    return cbp.tempo_range_byte(number) if tempo else max(0, min(127, number))


def _bank_rows(df):
    """(bank, row) for each row of a per bank frame with a valid Bank_Number."""
    if df is None:
        return
    for _, row in df.iterrows():
        try:
            bank = int(float(_cell(row.get("Bank_Number"))))
        except ValueError:
            continue
        if 0 <= bank < NUM_BANKS:
            yield bank, row


def expression_tempo(df) -> list:
    """Whether each pedal's own Output is Tempo."""
    tempo = [False, False]
    if df is not None:
        for _, row in df.iterrows():
            pedal = _pedal(row)
            if pedal in ("1", "2"):
                tempo[int(pedal) - 1] = str(row.get("Output", "")).strip().upper() == "TEMPO"
    return tempo


def pack_bank_expression_range(df, own_tempo=(False, False)) -> bytes:
    """Four bytes per bank: pedal 1 lowest, highest, pedal 2 lowest, highest (0xFF = the pedal's own).
    In BPM where the pedal is on Tempo there: the bank says Tempo, or keeps a pedal whose own
    Output (``own_tempo``) is Tempo."""
    out = bytearray(b"\xff" * (NUM_BANKS * 4))
    for bank, row in _bank_rows(df):
        base = bank * 4
        for k, pedal in enumerate(("Exp1", "Exp2")):
            with _at(f"{BANK_EXPRESSION_SECTION} bank {bank}, {pedal}_CC"):
                target = bank_exp_cc_byte(row.get(f"{pedal}_CC"))
            tempo = target == cbp.EXP_TARGET_TEMPO or (target == 0xFF and own_tempo[k])
            for at, end in enumerate(("Min", "Max")):
                with _at(f"{BANK_EXPRESSION_SECTION} bank {bank}, {pedal}_{end}"):
                    out[base + 2 * k + at] = bank_exp_range_byte(row.get(f"{pedal}_{end}"), tempo)
    return bytes(out)


def pack_bank_expression(df) -> bytes:
    """Four bytes per bank: pedal 1 CC, channel, pedal 2 CC, channel (0xFF = default)."""
    out = bytearray(b"\xff" * (NUM_BANKS * 4))
    for bank, row in _bank_rows(df):
        base = bank * 4
        for k, (col, byte) in enumerate((("Exp1_CC", bank_exp_cc_byte), ("Exp1_Channel", bank_exp_channel_byte),
                                         ("Exp2_CC", bank_exp_cc_byte), ("Exp2_Channel", bank_exp_channel_byte))):
            with _at(f"{BANK_EXPRESSION_SECTION} bank {bank}, {col}"):
                out[base + k] = byte(row.get(col))
    return bytes(out)


def empty_double_press_settings(num_banks=NUM_BANKS):
    """A DoublePress_Settings frame with one blank row per bank/button."""
    return empty_long_press_settings(num_banks)


def pack_double_press(sections: dict):
    """The double press commands, or None when no button has any.

    Empty command slots are packed as erased flash (0xFF), which the firmware
    reads as "no command", so the tools can skip those chunks entirely.
    """
    sections = channelPorts.apply(sections)
    rows = {}
    if DOUBLE_PRESS_SECTION in sections:
        for _, row in sections[DOUBLE_PRESS_SECTION].iterrows():
            rows[_key(row["Bank_Number"], row["Button_Identifier"])] = row
    out = bytearray()
    for bank in range(NUM_BANKS):
        for btn in BUTTON_IDS:
            row = rows.get((str(bank), btn))
            if row is None:
                packed = [0] * (cbp.MIDI_NUM_COMMANDS_PER_SWITCH * 4)
            else:
                with _at(f"{DOUBLE_PRESS_SECTION} bank {bank} button {btn}"):
                    packed = cbp.pack_row(row)
            for i in range(0, len(packed), 4):
                cmd = packed[i:i + 4]
                # Only an empty slot is left erased: the commands that share
                # the empty type (Wait, If, Macro, Button...) are kept
                out += bytes(cmd) if any(cmd) else b"\xff" * 4
    if out.count(0xFF) == len(out):
        return None
    return bytes(out)


def pack_flash_image(sections: dict) -> bytes:
    """Everything the tools write: the configuration and, when any button has
    one, the double press commands after the slot's pages (firmware 0.26),
    then the second extension area when it holds something (0.90)."""
    sections = channelPorts.apply(sections)
    double = pack_double_press(sections)
    image = pack_config(sections, has_double=double is not None)
    if double is not None:
        image = image.ljust(DOUBLE_PRESS_OFFSET, b"\xff") + double
    ext2 = pack_ext2(sections)
    if ext2 is not None:
        image = image.ljust(EXT2_OFFSET, b"\xff") + ext2
    return image


def pack_config(sections: dict, has_double=None) -> bytes:
    """``sections`` is the dict returned by ``configCsv.read_config_csv``.
    ``has_double`` saves packing the double press commands again when the
    caller already knows whether there are any."""
    sections = channelPorts.apply(sections)
    df_global = sections["Global_Settings"].set_index("Label")
    df_banks = sections["Bank_Naming"].set_index("Bank_Number")
    df_buttons = sections["Button_Settings"]

    out = []
    with _at("Global_Settings"):
        out += sbp.pack_global_settings(df_global)
    out[sbp.GLOBAL_SETTINGS_LED_FEEDBACK] |= expression_send_on_bank(sections.get(EXPRESSION_SECTION))
    # Tells the firmware this slot's double press area was written, so it never
    # reads what older firmware or tools may have left there
    if has_double is None:
        has_double = pack_double_press(sections) is not None
    if has_double:
        out[sbp.GLOBAL_SETTINGS_DOUBLE_STORED] = 1
    with _at("Bank_Naming"):
        out += sbp.pack_bank_strings(df_banks)

    # Rows may be missing (a configuration written for fewer banks) or in any
    # order; look each button up and pack an empty one when it is absent.
    button_rows = {}
    for _, row in df_buttons.iterrows():
        button_rows[_key(row["Bank_Number"], row["Button_Identifier"])] = row

    light_modes = []
    groups = []
    holds = []
    flashes = []
    globals_ = []
    labels = b""
    cycle_labels = []
    for bank in range(NUM_BANKS):
        for btn in BUTTON_IDS:
            row = button_rows.get((str(bank), btn))
            if row is None:
                out += [0] * (cbp.MIDI_NUM_COMMANDS_PER_SWITCH * 4)
                light_modes.append("Normal")
                groups.append("")
                holds.append("")
                flashes.append("")
                globals_.append("")
                labels += pack_label("")
            else:
                with _at(f"Button_Settings bank {bank} button {btn}"):
                    out += cbp.pack_row(row, cycle_labels)
                    light_modes.append(row.get("Light_Mode", "Normal"))
                    groups.append(row.get("Group", ""))
                    holds.append(row.get("Momentary_Hold", ""))
                    flashes.append(row.get("Tempo_Flash", ""))
                    globals_.append(row.get("Global", ""))
                    # Checked here, where the button is known
                    cbp.pack_button_led_modes(light_modes[-1:], groups[-1:], holds[-1:],
                                              flashes[-1:], globals_[-1:])
                    labels += pack_label(row.get("Label", ""),
                                         cbp.reset_on_bank_value(row.get("Reset_On_Bank", "")),
                                         cbp.instant_press_value(row.get("Instant_Press", "")),
                                         cbp.reload_when_lit_value(row.get("Reload_When_Lit", "")),
                                         cbp.yes_no(row.get("Off_After_Hold"), "Off_After_Hold"))
    out += cbp.pack_button_led_modes(light_modes, groups, holds, flashes, globals_)
    out += list(labels)

    # Long press command sets: rows are optional and may come in any order,
    # buttons without a row pack as "no command".
    long_rows = {}
    if LONG_PRESS_SECTION in sections:
        for _, row in sections[LONG_PRESS_SECTION].iterrows():
            long_rows[_key(row["Bank_Number"], row["Button_Identifier"])] = row
    for bank in range(NUM_BANKS):
        for btn in BUTTON_IDS:
            row = long_rows.get((str(bank), btn))
            if row is None:
                out += [0] * (cbp.MIDI_NUM_COMMANDS_PER_SWITCH * 4)
            else:
                with _at(f"{LONG_PRESS_SECTION} bank {bank} button {btn}"):
                    out += cbp.pack_row(row)

    out += list(pack_expression_settings(sections.get(EXPRESSION_SECTION)))

    # Commands sent when a bank is entered; rows are optional
    enter_rows = {}
    if BANK_ENTER_SECTION in sections:
        for _, row in sections[BANK_ENTER_SECTION].iterrows():
            key = str(row["Bank_Number"]).strip()
            if key.endswith(".0"):
                key = key[:-2]
            enter_rows[key] = row
    for bank in range(NUM_BANKS):
        row = enter_rows.get(str(bank))
        if row is None:
            out += [0] * (cbp.MIDI_NUM_COMMANDS_PER_SWITCH * 4)
        else:
            with _at(f"{BANK_ENTER_SECTION} bank {bank}"):
                out += cbp.pack_row(row, leave=True)

    out += list(pack_sysex_strings(sections.get(SYSEX_SECTION)))

    # Bank switch command lists; rows are optional and may be in any order
    sw_rows = {}
    if BANK_SWITCH_SECTION in sections:
        for _, row in sections[BANK_SWITCH_SECTION].iterrows():
            key = (str(row.get("Switch", "")).strip().title(),
                   str(row.get("Press", "")).strip().title())
            sw_rows[key] = row
    for key in BANK_SWITCH_LISTS:
        row = sw_rows.get(key)
        if row is None:
            out += [0] * (cbp.MIDI_NUM_COMMANDS_PER_SWITCH * 4)
        else:
            with _at(f"{BANK_SWITCH_SECTION} {key[0]} {key[1]}"):
                out += cbp.pack_row(row)

    out += list(pack_setlist(sections.get(SETLIST_SECTION)))
    out += list(pack_bank_expression(sections.get(BANK_EXPRESSION_SECTION)))
    out += list(pack_bank_expression_range(sections.get(BANK_EXPRESSION_SECTION),
                                           expression_tempo(sections.get(EXPRESSION_SECTION))))
    out += list(cbp.pack_cycle_labels(cycle_labels))
    out += list(pack_combos(sections.get(COMBO_SECTION)))

    return bytes(out)
