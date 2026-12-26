"""Edit many banks at once (#209).

Song banks are nearly alike, and a common change (a new pedal in the loop, a
device moved to another channel) means editing bank by bank and missing one:

- copy_to_banks: a button made the same in every bank of a range, the same
  switch each time, optionally with its programs counting up a bank at a time
  (PC 10 in bank 0 gives PC 11 in bank 1, PC 12 in bank 2...);
- copy_enter_to_banks: the same for what a bank sends on entering and leaving;
- replace_commands: every command of a type, channel and number changed to
  another, or a channel moved everywhere.

They work on sections as read_config_csv gives them ({name: DataFrame}) and
return new ones, leaving those given untouched.
"""

import pandas as pd

from lib.bankClipboard import _bank, _button, _replace, _snapshot
from lib.bankReorder import copy_button, paste_button
from lib.channelPorts import follow
from lib.cmdBinaryPacker import IF_PROGRAM_NAMES, channel_list_text, parse_channel_list

ENTER_SECTION = "BankEnter_Settings"
PRESS_SECTIONS = ("Button_Settings", "LongPress_Settings", "DoublePress_Settings")
TYPE, CHANNEL, NUMBER = "CommandType", "Channel_(PC/CC/Note/PB)", "Number_(PC/CC/Note)"
VALUE, MODE = "OnValue_(CC/PB)", "KeyMode_(Key)"
# What can be looked for: the commands that go out on a channel
KINDS = ["Any", "PC", "CC", "Note", "PB", "Pressure", "CCInc", "PCInc"]
NUMBERED = {"PC", "CC", "Note", "CCInc"}
# The MIDI map's names for the same messages
MAP_TYPES = {"PC": "PC", "CC": "CC", "Note": "Note", "PB": "PitchBend"}


def _cell(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    s = str(value).strip()
    return "" if s.lower() == "nan" else s


def _int(value):
    try:
        return int(float(_cell(value)))
    except ValueError:
        return None


# --- One button to a range of banks ----------------------------------------------

def _count_up(row, step):
    """A press row with every PC's program `step` higher; None if one leaves 0-127."""
    if row is None or not step:
        return row
    row = dict(row)
    for key in list(row):
        if not key.endswith("_" + TYPE) or _cell(row[key]) != "PC":
            continue
        col = key[: -len(TYPE)] + NUMBER
        program = _int(row.get(col)) or 0
        if not 0 <= program + step <= 127:
            return None
        row[col] = str(program + step)
    return row


_PAST = "counting up, a program in bank {} would pass 127 (or go below 0)"


def _targets(bank, first, last):
    """The banks from first to last, either way round, without `bank` itself."""
    first, last = sorted((int(first), int(last)))
    targets = [t for t in range(first, last + 1) if str(t) != bank]
    if not targets:
        raise ValueError(f"the banks {first}-{last} hold only bank {bank} itself")
    return targets


def _global_bank(sections):
    """The bank set aside for the global buttons, as text, or None."""
    df = sections.get("Global_Settings")
    for _, row in [] if df is None else df.iterrows():
        if _cell(row.get("Label")) == "Global_Bank":
            bank = _int(row.get("Value"))
            return None if bank is None else str(bank)
    return None


def has_program(sections, bank, button) -> bool:
    """The button sends a PC in one of its three lists."""
    clip = copy_button(*(sections.get(n) for n in PRESS_SECTIONS), bank, button)
    rows = [clip["short"], clip["long"], clip["double"]]
    return any(_cell(v) == "PC" for r in rows if r for k, v in r.items() if k.endswith("_" + TYPE))


def copy_to_banks(sections, bank, button, first, last, count_up=False):
    """(sections, banks) with `button` of `bank` copied to the same button of
    every bank from `first` to `last`, the bank itself left out: its label, LED
    mode, flags and its short, long and double press lists. With count_up each
    PC goes one program higher a bank at a time, counted from the source bank,
    so bank b sends what the source sends plus (b - bank). A button marked
    Global leaves out the bank set aside too: there is the button it follows,
    and so do the copies, which would be lost under it."""
    b, btn = _bank(bank), _button(button)
    frames = [sections.get(n) for n in PRESS_SECTIONS]
    clip = copy_button(*frames, b, btn)
    if clip["short"] is None:
        raise ValueError(f"button {btn} of bank {b} has nothing to copy")
    targets = _targets(b, first, last)
    shared = _global_bank(sections)
    if shared is not None and _cell(clip["short"].get("Global")).upper().startswith("Y"):
        targets = [t for t in targets if str(t) != shared]
        if not targets:
            raise ValueError(f"button {btn} is Global, and bank {shared} holds the one it follows")

    for t in targets:
        step = t - int(b) if count_up else 0
        rows = [_count_up(clip[k], step) for k in ("short", "long", "double")]
        if any(r is None for r, k in zip(rows, ("short", "long", "double")) if clip[k] is not None):
            raise ValueError(_PAST.format(t))
        moved = {**clip, "short": rows[0], "long": rows[1], "double": rows[2]}
        frames = list(paste_button(*frames, moved, str(t), btn))

    out = dict(sections)
    for name, df in zip(PRESS_SECTIONS, frames):
        if df is not None:
            out[name] = df
    return out, targets


# --- One enter list to a range of banks ------------------------------------------

def enter_has_program(sections, bank) -> bool:
    """The bank sends a PC on entering or leaving it."""
    return any(_cell(v) == "PC" for r in _snapshot(sections.get(ENTER_SECTION), _bank(bank), False)
               for k, v in r.items() if k.endswith("_" + TYPE))


def copy_enter_to_banks(sections, bank, first, last, count_up=False):
    """(sections, banks) with what `bank` sends on entering and leaving it put
    in every bank from `first` to `last` in place of theirs. count_up as in
    copy_to_banks."""
    b = _bank(bank)
    df = sections.get(ENTER_SECTION)
    rows = _snapshot(df, b, False)
    if not any(_cell(v) for r in rows for k, v in r.items() if k.endswith("_" + TYPE)):
        raise ValueError(f"bank {b} sends nothing on entering it")
    targets = _targets(b, first, last)
    for t in targets:
        moved = [_count_up(r, t - int(b) if count_up else 0) for r in rows]
        if None in moved:
            raise ValueError(_PAST.format(t))
        df = _replace(df, moved, str(t))
    return {**sections, ENTER_SECTION: df}, targets


# --- One command replaced everywhere ---------------------------------------------

def _check(kind, channel, number, new_channel, new_number):
    if kind not in KINDS:
        raise ValueError(f"the type must be one of {', '.join(KINDS)}, not {kind!r}")
    for what, value, low, high in (("channel", channel, 1, 16), ("new channel", new_channel, 1, 16),
                                   ("number", number, 0, 127), ("new number", new_number, 0, 127)):
        if value is not None and not low <= value <= high:
            raise ValueError(f"the {what} must be {low}-{high}, not {value}")
    if kind not in NUMBERED and (number is not None or new_number is not None):
        raise ValueError(f"{'a command of any type' if kind == 'Any' else kind} has no number to look for or change")
    if new_channel is None and new_number is None:
        raise ValueError("say what to change: a new channel, a new number or both")
    if channel is None and number is None and kind == "Any":
        raise ValueError("say what to look for: a channel, or a type and number")


def _matches(kind, cmd_type, cmd_channel, cmd_number, channel, number):
    if kind == "Any" or cmd_type == kind:
        return (channel is None or cmd_channel == channel) and (number is None or cmd_number == number)
    return False


def _acts_on(df, idx, p):
    """(kind, column of its number) for a command that follows or steers what
    goes out on a channel, or None: an If on the program last sent on one, and
    an Exp that points a pedal at a CC on a channel of its own."""
    if any(p + c not in df.columns for c in (CHANNEL, MODE, VALUE, NUMBER)):
        return None
    cmd_type, mode = _cell(df.at[idx, p + TYPE]), _cell(df.at[idx, p + MODE]).upper()
    if cmd_type == "If" and mode in [n.upper() for n in IF_PROGRAM_NAMES]:
        return "PC", p + VALUE
    if cmd_type == "Exp" and mode in ("", "CC") and _int(df.at[idx, p + CHANNEL]) is not None:
        return "CC", p + NUMBER
    return None


def _chan_list(df, idx, p, below, kind, channel, number, new_channel):
    """A Chan's list of channels with `channel` changed to the new one, when the
    command right below it, which goes out on them, is one looked for."""
    if new_channel is None or below is None or p + CHANNEL not in df.columns:
        return 0
    try:
        mask = parse_channel_list(_cell(df.at[idx, p + CHANNEL]))
    except ValueError:
        return 0                # packing says what is wrong with it
    if not mask or (channel is not None and not mask & 1 << channel - 1):
        return 0
    cmd_type = _cell(df.at[idx, below + TYPE])
    cmd_number = _int(df.at[idx, below + NUMBER]) if below + NUMBER in df.columns else None
    if cmd_type not in KINDS or not _matches(kind, cmd_type, None, cmd_number, None, number):
        return 0
    kept = mask & ~(1 << channel - 1) if channel is not None else 0
    df.at[idx, p + CHANNEL] = channel_list_text(kept | 1 << new_channel - 1)
    return 1


def _commands(df, kind, channel, number, new_channel, new_number):
    """How many commands of one section's lists were changed, in df itself."""
    prefixes = [c[: -len(TYPE)] for c in df.columns if c.endswith("_" + TYPE)]
    count = 0
    for idx in df.index:
        cc_changed = False
        for p, below in zip(prefixes, prefixes[1:] + [None]):
            cmd_type = _cell(df.at[idx, p + TYPE])
            ch_col, num_col = p + CHANNEL, p + NUMBER
            if cmd_type == "Chan":
                count += _chan_list(df, idx, p, below, kind, channel, number, new_channel)
                continue
            if cmd_type not in KINDS:
                acts = _acts_on(df, idx, p)
                if acts is None:
                    continue
                cmd_type, num_col = acts
            cmd_channel = _int(df.at[idx, ch_col]) if ch_col in df.columns else None
            cmd_channel = cmd_channel or 1          # an empty channel is channel 1
            cmd_number = _int(df.at[idx, num_col]) if num_col in df.columns else None
            if not _matches(kind, cmd_type, cmd_channel, cmd_number, channel, number):
                continue
            if new_channel is not None:
                df.at[idx, ch_col] = str(new_channel)
            if new_number is not None:
                df.at[idx, num_col] = str(new_number)
            cc_changed = cc_changed or cmd_type in ("CC", "CCInc")
            count += 1
        if cc_changed and number is not None and new_number is not None:
            count += _listens(df, idx, prefixes, number, new_number)
    return count


def _listens(df, idx, prefixes, number, new_number):
    """The Listens of a list whose CC `number` was changed, moved with it: they
    wait for the device to report that CC, on the list's own channel."""
    count = 0
    for p in prefixes:
        if (_cell(df.at[idx, p + TYPE]) == "Listen" and p + NUMBER in df.columns
                and (_int(df.at[idx, p + NUMBER]) or 0) == number):
            df.at[idx, p + NUMBER] = str(new_number)
            count += 1
    return count


def _midi_map(df, kind, channel, number, new_channel, new_number):
    """The MIDI map's messages sent out, as commands are."""
    count = 0
    for idx in df.index:
        out_type = _cell(df.at[idx, "Out_Type"])
        cmd_type = {v: k for k, v in MAP_TYPES.items()}.get(out_type)
        if cmd_type is None:
            continue
        cmd_channel = _int(df.at[idx, "Out_Channel"]) or 1
        cmd_number = _int(df.at[idx, "Out_Number"]) if "Out_Number" in df.columns else None
        if not _matches(kind, cmd_type, cmd_channel, cmd_number, channel, number):
            continue
        if new_channel is not None:
            df.at[idx, "Out_Channel"] = str(new_channel)
        if new_number is not None:
            df.at[idx, "Out_Number"] = str(new_number)
        count += 1
    return count


def _pedals(df, pairs, kind, channel, number, new_channel, new_number):
    """Expression pedals send CCs: (CC column or None, channel column) pairs.
    Only a channel written there is looked at, not one taken from elsewhere."""
    if kind not in ("Any", "CC"):
        return 0
    count = 0
    for idx in df.index:
        for cc_col, ch_col in pairs:
            if ch_col not in df.columns:
                continue
            cmd_channel = _int(df.at[idx, ch_col])
            cc = _int(df.at[idx, cc_col]) if cc_col and cc_col in df.columns else None
            if cmd_channel is None or (number is not None and cc is None):
                continue
            if (channel is not None and cmd_channel != channel) or (number is not None and cc != number):
                continue
            if number is None and kind == "CC" and cc_col and cc is None:
                continue
            if new_channel is not None:
                df.at[idx, ch_col] = str(new_channel)
            if new_number is not None and cc_col:
                df.at[idx, cc_col] = str(new_number)
            count += 1
    return count


def replace_commands(sections, kind="Any", channel=None, number=None, new_channel=None, new_number=None):
    """(sections, changed): every command of `kind` ("Any" for every type that
    goes out on a channel) on `channel` with `number` given the new channel,
    the new number or both; None looks at any channel or number, and keeps it.

    With them go the commands that name such a channel: an If on the program
    last sent on it, an Exp that points a pedal at a CC on it and a Chan that
    sends the command below on it. A Listen on a CC whose number changes in its
    own list changes with it.

    Looked through: the command lists of every bank and button press, the
    commands on entering a bank, the global buttons, the power on list and the
    rest that hold one, the MIDI map's messages out and the expression pedals'
    own channel and CC (in the Expression tab and per bank) where one is written.
    """
    _check(kind, channel, number, new_channel, new_number)
    out, count = dict(sections), 0
    for name, df in sections.items():
        if df is None:
            continue
        df = df.copy().astype(object)
        if name == "MidiMap_Settings" and "Out_Type" in df.columns:
            n = _midi_map(df, kind, channel, number, new_channel, new_number)
        elif name == "Expression_Settings":
            n = _pedals(df, [(None, "Channel")], kind, channel, number, new_channel, new_number) if number is None else 0
        elif name == "BankExpression_Settings":
            n = _pedals(df, [("Exp1_CC", "Exp1_Channel"), ("Exp2_CC", "Exp2_Channel")],
                        kind, channel, number, new_channel, new_number)
        elif any(c.endswith("_" + TYPE) for c in df.columns):
            n = _commands(df, kind, channel, number, new_channel, new_number)
        else:
            continue
        if n:
            out[name] = df
            count += n
    return out, count


def replace_everywhere(sections, kind="Any", channel=None, number=None, new_channel=None, new_number=None):
    """(sections, changed, what to say of the outputs): replace_commands, and
    the output of a channel that moved whole (Channel_Ports) moved with it."""
    out, count = replace_commands(sections, kind, channel, number, new_channel, new_number)
    out, said = follow(sections, out, new_channel)
    return out, count, said
