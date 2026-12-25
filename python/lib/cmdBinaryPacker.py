import collections

import pandas as pd

from lib.displayText import display_text

MIDI_NUM_COMMANDS_PER_SWITCH = 10

CMD_NO_CMD_NIBBLE = 0x00
CMD_PC_NIBBLE = 0xC0
CMD_CC_NIBBLE = 0xB0
CMD_PB_NIBBLE = 0xE0
CMD_NOTE_NIBBLE = 0x90
CMD_START_NIBBLE = 0x10
CMD_STOP_NIBBLE = 0x20
CMD_KEY_NIBBLE = 0xD0
CMD_MEDIA_NIBBLE = 0x30
CMD_BANK_NIBBLE = 0x40
CMD_CCINC_NIBBLE = 0x50
CMD_TAP_NIBBLE = 0x70
CMD_SYSEX_NIBBLE = 0x60
SYSEX_MODE_VALUE = 1   # low nibble: the CC or CCInc below sends through the string (1.30)
SYSEX_MODES = ["Send", "Value"]
CMD_PANIC_NIBBLE = 0x80
CMD_SCENE_NIBBLE = 0xA0
# A pause shares the empty command type, marked by its low nibble, so a command
# of all zeroes stays an empty command. Byte 2 holds the pause in 10 ms units.
CMD_WAIT_MODE = 1
# A ramp too: it turns the CC command right below it into a ramp. Bytes 2 (low)
# and 3 (high) hold its time in 10 ms units.
CMD_RAMP_MODE = 2
RAMP_MAX_MS = 0xFFFF * 10
# Byte 1 of a Ramp or an LFO (1.65): start from the last value the pedal sent
# on the CC instead of the command's own
FROM_CURRENT = 1
FROM_MODES = ["Fixed", "Current"]
# And a cycle step: in a button's short press list, each one starts a new
# state, and every press sends the next state. Byte 1 is the state's label, an
# index into the configuration's cycle label table, or CYCLE_NO_LABEL to show
# the button's own label. The label text goes in OnValue in the CSV.
CMD_CYCLE_MODE = 3
CYCLE_NO_LABEL = 0x7F
CYCLE_LABEL_COUNT = 48
CYCLE_LABEL_LEN = 4
# And the split of a bank's enter list: the commands above it are sent on
# entering the bank, those below it on leaving it. The other bytes are 0.
CMD_LEAVE_MODE = 4
# And a change of what an expression pedal sends, until another one or a bank
# change. Byte 1 is the pedal (0 or 1) with the toggle bit, byte 2 the CC,
# EXP_TARGET_OFF to silence the pedal, EXP_TARGET_OWN to give it back its own
# target or EXP_TARGET_SPEED to set the speed of the LFOs and sequences, byte 3 the channel 1-16 or 0 for the pedal's own. A toggling one gives
# the pedal back its own target when switched off.
CMD_EXP_MODE = 5
EXP_TARGET_OFF = 0x80
EXP_TARGET_OWN = 0x81
EXP_TARGET_SPEED = 0x82
# Add: the pedal also sends the CC command right below, OffValue at the heel and
# OnValue at the toe (firmware 0.83); byte 3 is 0
EXP_TARGET_ADD = 0x83
# Wheel and Arrows: the pedal scrolls on the computer, as a mouse wheel or with
# the Down arrow key (firmware 0.95)
EXP_TARGET_WHEEL = 0x84
EXP_TARGET_ARROWS = 0x85
# Loop: records how the pedal moves for a stretch from the next beat, byte 3
# long (an index into LFO_DIVISIONS), then plays it back round and round in
# time; a toggling one stops when switched off (firmware 1.55)
EXP_TARGET_LOOP = 0x86
# Tempo: the pedal sets the tempo, its output range read as BPM (firmware 1.60).
# A pedal's Output or a bank's target; no Exp command, which has no room for a
# range of its own in BPM
EXP_TARGET_TEMPO = 0x87
EXP_TARGETS = ["CC", "Off", "Own", "Speed", "Add", "Wheel", "Arrows", "Loop"]
# A range end of a pedal on Tempo, 0-127, is 30 + 2 x that BPM: 30 to 284
TEMPO_EXP_MIN, TEMPO_EXP_MAX = 30, 284


def tempo_range_byte(bpm: int) -> int:
    """A BPM -> the range byte of a pedal on Tempo; odd BPMs round up."""
    bpm = max(TEMPO_EXP_MIN, min(TEMPO_EXP_MAX, int(bpm)))
    return (bpm - TEMPO_EXP_MIN + 1) // 2


def tempo_range_bpm(byte: int) -> int:
    """The range byte of a pedal on Tempo -> its BPM."""
    return TEMPO_EXP_MIN + 2 * byte
# And an LFO: turns the CC command right below it into an LFO locked to the
# tempo, swinging between its Off and On values. Byte 2 is the cycle length,
# an index into LFO_DIVISIONS, byte 3 the shape, an index into LFO_SHAPES.
CMD_LFO_MODE = 6
LFO_DIVISIONS = ["1/16T", "1/16", "1/8T", "1/8", "1/4T", "1/8.", "1/4", "1/2T",
                 "1/4.", "1/2", "1/2.", "1/1", "2/1", "4/1"]
LFO_DIV_TICKS = [4, 6, 8, 12, 16, 18, 24, 32, 36, 48, 72, 96, 192, 384]
LFO_SHAPES = ["Sine", "Triangle", "SawUp", "SawDown", "Square", "Random", "Smooth"]
# And MIDI Machine Control: a message to every device (F0 7F 7F 06 ... F7) for
# a recorder or a DAW. Byte 1 is the MMC command byte, and for Locate bytes 2
# (low 7 bits) and 3 (high 7 bits) hold the position in seconds.
CMD_MMC_MODE = 7
MMC_COMMANDS = {
    "Stop": 0x01,
    "Play": 0x02,
    "DeferredPlay": 0x03,
    "FastForward": 0x04,
    "Rewind": 0x05,
    "Record": 0x06,
    "RecordExit": 0x07,
    "Pause": 0x09,
    "Eject": 0x0A,
    "Chase": 0x0B,
    "Reset": 0x0D,
    "Locate": 0x44,
}
MMC_LOCATE = 0x44
MMC_LOCATE_MAX = 16383   # seconds, the largest the two value bytes hold
# And Song Select (F3) or Song Position Pointer (F2). Byte 1 says which, bytes
# 2 and 3 the value: the song number, or the position in sixteenth notes.
CMD_SONG_MODE = 8
SONG_SELECT, SONG_POSITION = 0, 1
SONG_MODES = ["Select", "Position"]
SONG_POSITION_MAX = 16383
# Chan: sends the command right below it on the channels it names. The sixteen
# channels are a bit each: byte 2 holds channels 1-7, byte 3 channels 8-14, and
# the two low bits of byte 1 channels 15 and 16. Bits 2 and 3 of byte 1 turn
# an output off for that command, so it goes to the DIN port or USB alone.
CMD_CHAN_MODE = 9
CHAN_15_BIT = 0x01
CHAN_16_BIT = 0x02
CHAN_NO_USB = 0x04
CHAN_NO_DIN = 0x08
# The outputs a Chan command sends to, as KeyMode says them
CHAN_OUTPUTS = {"Both": 0, "DIN": CHAN_NO_USB, "USB": CHAN_NO_DIN}
# And a step sequencer: a run of Seq commands above a CC or Note command plays
# it one step at a time, locked to the tempo. Each command holds two steps, in
# bytes 2 and 3, a step being a value 0-127, SEQ_REST for one that sends
# nothing or SEQ_NO_STEP where the sequence ends. Byte 1 is how long a step
# lasts, an index into LFO_DIVISIONS, read from the first command of the run.
CMD_SEQ_MODE = 10
SEQ_REST = 0x80
SEQ_NO_STEP = 0xFF
SEQ_STEPS_PER_CMD = 2
SEQ_MAX_STEPS = 18
SEQ_DEFAULT_DIV = "1/8"
# Var: changes one of the eight values the pedal keeps of its own, 0-127 each
# and all zero when it powers on. Byte 1 is the value 0-7 with the mode in bits
# 4-5, byte 2 the amount and byte 3 the highest it goes, 0 standing for 127.
CMD_VAR_MODE = 11
VAR_MODES = ["Set", "Add", "Sub", "Use", "Random", "Tempo"]
# Use (firmware 1.53) changes no value but puts one into the command right
# below: byte 2 is what to add, VAR_USE_ZERO standing for nothing, and byte 3
# which of that command's bytes takes it, an index + 1 into VAR_USE_INTO.
VAR_USE = 3
VAR_RANDOM = 4         # Random: a Set with bit 6 of byte 1 (1.56)
# Tempo (1.61): an Add with bit 6 of byte 1 sets the value from the tempo, byte
# 2's BPM giving 0 and byte 3's 127, each a tempo_range_byte; byte 2 above byte
# 3 turns it round, the faster the lower
VAR_TEMPO = 5
VAR_TEMPO_FROM, VAR_TEMPO_TO = 60, 180
VAR_USE_ZERO = 64
VAR_USE_INTO = ["Number", "Value", "Off"]
# What a Use can take besides a stored value (1.63), in Number: the bank's
# number, or the song's place in the setlist from 1. Byte 1's bit 3, with bit 0
# telling them apart
VAR_USE_PLACE = 0x08
VAR_USE_PLACES = ["Bank", "Setlist"]
VAR_COUNT = 8
VAR_DEFAULT_TOP = 127
# If: the command right below it only goes out when the test holds, and an If
# under another asks for both. Byte 1 is the test, an index into IF_WIRE_TESTS, byte
# 2 the button or stored value it looks at, byte 3 what it is compared with.
CMD_IF_MODE = 12
IF_TESTS = ["Button on", "Button off", "Value =", "Value <>", "Value <",
            "Value >=", "Bank is", "Bank is not"]
# On the program last sent on a channel (firmware 1.48): byte 2 the channel
# 0-15, byte 3 the program. Codes 12 and 13, after the bank switch tests.
IF_PROGRAM_NAMES = ["Program is", "Program is not"]
# The first editor used these wire tests as standalone CSV modes.
IF_BANK_SWITCH_FIELDS = {
    "Bank Up held": ("Button on", "Bank Up"),
    "Bank Up released": ("Button off", "Bank Up"),
    "Bank Down held": ("Button on", "Bank Down"),
    "Bank Down released": ("Button off", "Bank Down"),
}
IF_WIRE_TESTS = IF_TESTS + list(IF_BANK_SWITCH_FIELDS) + IF_PROGRAM_NAMES
IF_PROGRAM_TESTS = (12, 13)
IF_TESTS = IF_TESTS + IF_PROGRAM_NAMES
IF_BANK_SWITCH_CODES = {(mode, button.upper()): IF_WIRE_TESTS.index(name)
                        for name, (mode, button) in IF_BANK_SWITCH_FIELDS.items()}
IF_BUTTON_TESTS = (0, 1)
IF_VALUE_TESTS = (2, 3, 4, 5)
IF_BANK_TESTS = (6, 7)
# Macro: runs another button's command list in place, so a sequence wanted in
# many banks is stored once. Byte 1 is the bank, byte 2 the button in its low
# nibble and which of that button's lists in the high one.
CMD_MACRO_MODE = 13
MACRO_LISTS = ["Short", "Long", "Double"]
MACRO_DEPTH = 4
# Button: a Macro whose byte 3 is not 0 works another button as a foot would,
# with its toggle state and LED. Byte 3 is the action, its index in
# BUTTON_ACTIONS plus one; byte 1 may be BUTTON_THIS_BANK for the bank showing.
# The cycle actions (firmware 1.51) move a cycle button through its states
# instead: byte 3 is BUTTON_ACT_CYCLE with the state from 0 in the low nibble,
# or BUTTON_CYCLE_BACK or BUTTON_CYCLE_RESET there, and BUTTON_CYCLE_QUIET
# when it only puts the button there. The state, 1-10, is in OffValue.
BUTTON_ACTIONS = ["Press", "On", "Off", "Set On", "Set Off", "Back", "Go To", "Set To", "Reset"]
BUTTON_CYCLE_ACTIONS = ("Back", "Go To", "Set To", "Reset")
BUTTON_STATE_ACTIONS = ("Go To", "Set To")
BUTTON_THIS_BANK = 0x7F
BUTTON_ACT_CYCLE = 0x40
BUTTON_CYCLE_QUIET = 0x20
BUTTON_CYCLE_RESET = 0x0E
BUTTON_CYCLE_BACK = 0x0F
BUTTON_STATE_MAX = 10
# Listen: sends nothing; the CC a device reports the list's state on, when it
# is not the one the list sends. Byte 1 is the CC, byte 2 the value meaning on
# and byte 3 the value meaning off; one arriving counts as the nearer of them.
# The top bits of bytes 2 (low) and 3 (high) are how the LED shows the on value.
CMD_LISTEN_MODE = 14
LISTEN_LOOKS = ["Steady", "Slow", "Fast", "Dim"]
# Param: the last mode of the empty type, bits 4-6 of byte 1 its kind. NRPN
# and RPN turn the CC right below them into that parameter, the number in
# bytes 2 (low 7 bits) and 3 (high); the CC's values go out on Data Entry, and
# the 14-bit kinds send them on CC 38 as well. Pressure is a command of its
# own, Channel Pressure: toggle bit and channel in byte 1, On and Off values
# in bytes 2 and 3.
CMD_PARAM_MODE = 15
PARAM_RPN = 1
PARAM_FINE = 2
PARAM_PRESSURE = 4
NRPN_KINDS = ["NRPN", "RPN", "NRPN 14-bit", "RPN 14-bit"]   # index = kind
NRPN_MAX = 16383

# A relative Program Change is a PC whose Bank Select MSB byte, where 0x80 and
# above already meant "none", holds one of these markers
PC_REL_UP = 0x81
PC_REL_DOWN = 0x82
# The same, also firing again while the button is held
PC_REL_UP_REPEAT = 0x83
PC_REL_DOWN_REPEAT = 0x84
PC_REL_MARKERS = (PC_REL_UP, PC_REL_DOWN, PC_REL_UP_REPEAT, PC_REL_DOWN_REPEAT)
# A PC with no Bank Select MSB that goes out even when Skip_Same_PC is on
# (firmware 1.27); older firmware sends it as a plain PC
PC_FORCE = 0x85
# In the step byte of CCInc: fire again while the button is held
CCINC_REPEAT_BIT = 0x80
# Button order of a scene string, one character each: + on, - off, . leave
SCENE_BUTTONS = "1234ABCD"
IF_BUTTONS = [*SCENE_BUTTONS, "Bank Up", "Bank Down"]
# What a Scene does: Recall sets its buttons; Save stores the toggles of the
# bank as they are now into the first scene of a button's list
SCENE_MODES = ["Recall", "Save", "Save Long", "Save Double"]
SCENE_SAVE = 1

# Bank command modes, packed in the low nibble of byte 0
BANK_MODES = {"GOTO": 0, "UP": 1, "DOWN": 2}
# Setlists a configuration holds (firmware 1.33); a Bank Setlist command's
# byte 1 is one of them, 0-3, or SETLIST_NEXT
SETLIST_COUNT = 4
SETLIST_NEXT = 0x7F
# Setting (firmware 1.52): a global setting changed live, a Bank command of its
# own mode. Byte 1 is the setting, in SETTING_KINDS order, with the toggle bit;
# byte 2 is 1 on, 0 off, the LEDs' percent, or SETTING_CONFIGURED. From 1.54
# the thru's channel, 1-16, and its transposition, set or added, as semitones
# + 64 (SETTING_TRANSPOSE_ZERO), -48 to 48
BANK_MODE_SETTING = 12
SETTING_KINDS = ["USB Thru", "DIN Out", "USB Out", "LEDs", "Thru Channel", "Transpose", "Transpose By"]
SETTING_LEDS = 3
SETTING_THRU_CHANNEL = 4
SETTING_TRANSPOSE = 5
SETTING_TRANSPOSE_BY = 6
SETTING_TRANSPOSE_ZERO = 64
SETTING_TRANSPOSE_MAX = 48
SETTING_CONFIGURED = 0x7F
SETTING_CONFIGURED_NAME = "Configured"
SETTING_STATES = ["On", "Off", SETTING_CONFIGURED_NAME]

# A Timer command (firmware 1.66), packed as a Bank command with its own mode:
# the stopwatch or countdown a $S shows. Byte 1 is 1 for Reset; bytes 2 and 3
# are the minutes and seconds counted down from, both 0 for the stopwatch.
BANK_MODE_TIMER = 13
TIMER_RESET = 1
TIMER_MODES = ["Stopwatch", "Countdown", "Reset"]

# USB HID Consumer Control usage IDs (usage page 0x0C) for media keys
MEDIA_KEYS = {
    "play_pause": 0xCD,
    "play": 0xB0,
    "pause": 0xB1,
    "stop": 0xB7,
    "next": 0xB5,
    "prev": 0xB6,
    "record": 0xB2,
    "fast_forward": 0xB3,
    "rewind": 0xB4,
    "eject": 0xB8,
    "mute": 0xE2,
    "vol_up": 0xE9,
    "vol_down": 0xEA,
    # Not consumer usages: from MEDIA_MOUSE + 1 on, the firmware (1.45) holds
    # mouse buttons instead
    "left_click": 0x3F1,
    "right_click": 0x3F2,
    "middle_click": 0x3F3,
    "mouse_back": 0x3F4,
    "mouse_forward": 0x3F5,
}


# Standard command
# byte 1
# Upper 4 bits -> command types
# Lower 4 bits -> channel
# byte 2
# Most significant bit -> toggle control


# USB HID usage IDs for named keys (keyboard/keypad page). Shared with the
# unpacker so that names round-trip through the device.
HID_SPECIAL_KEYS = {
    "enter": 40,
    "esc": 41,
    "escape": 41,
    "backspace": 42,
    "tab": 43,
    "space": 44,
    "minus": 45,
    "equal": 46,
    "leftbr": 47,
    "rightbr": 48,
    "backslash": 49,
    "semicolon": 51,
    "quote": 52,
    "grave": 53,
    "comma": 54,
    "dot": 55,
    "slash": 56,
    "f1": 58,
    "f2": 59,
    "f3": 60,
    "f4": 61,
    "f5": 62,
    "f6": 63,
    "f7": 64,
    "f8": 65,
    "f9": 66,
    "f10": 67,
    "f11": 68,
    "f12": 69,
    "home": 74,
    "pageup": 75,
    "delete": 76,
    "end": 77,
    "pagedown": 78,
    "right": 79,
    "left": 80,
    "down": 81,
    "up": 82,
    }


def safe_int(val, default=0):
    try:
        if pd.isna(val) or str(val).strip() == "":
            return default
        return int(float(str(val)))
    except (ValueError, TypeError, OverflowError):
        return default


def get_hid_code(val):
    s_val = str(val).strip()

    # Map common keys (Single chars)
    if len(s_val) == 1:
        c = s_val.lower()
        if "a" <= c <= "z":
            return 4 + (ord(c) - ord("a"))
        if "1" <= c <= "9":
            return 30 + (int(c) - 1)
        if c == "0":
            return 39
        if c == " ":
            return 44  # Space

    if s_val.lower() in HID_SPECIAL_KEYS:
        return HID_SPECIAL_KEYS[s_val.lower()]

    # Or the key's own HID number; empty is no key, for the modifiers alone
    try:
        return ranged_int(val, 0, 255, "Key OnValue", 0)
    except ValueError:
        raise ValueError(f"Key OnValue must be the name of a key or its number, 0-255, not {s_val!r}") from None


def cell_text(val) -> str:
    """A CSV cell as written: empty for a blank one, 17 rather than 17.0."""
    if val is None or (not isinstance(val, str) and pd.isna(val)):
        return ""
    text = str(val).strip()
    if text.lower() == "nan":
        return ""
    return text[:-2] if text.endswith(".0") and text[:-2].lstrip("-").isdigit() else text


def ranged_int(val, low, high, what, default=None) -> int:
    """``val`` as a whole number from ``low`` to ``high``; an empty cell gives
    ``default``, or is an error when there is none. Anything else is an error."""
    text = cell_text(val)
    if text == "" and default is not None:
        return default
    try:
        number = float(text)
    except ValueError:
        number = None
    if number is None or number != int(number) or not low <= number <= high:
        raise ValueError(f"{what} must be {low}-{high}, " + (f"not {text!r}" if text else "and it is empty"))
    return int(number)


def data_byte(cmd, column, what) -> int:
    """A MIDI data byte from a column of ``cmd``, 0-127; empty is 0. A value
    that does not fit is an error: cut to its low seven bits, as it used to be,
    program 128 went out as 0 and CC 200 as CC 72."""
    return ranged_int(cmd.get(column), 0, 127, what, 0)


def duration_byte(cmd, what) -> int:
    """A Duration in tens of milliseconds, 0-127."""
    return data_byte(cmd, "Duration_(Note/PB)", f"{what} Duration, in steps of 10 ms,")


def channel_nibble(val) -> int:
    """CSV channel 1-16 -> wire value 0-15. Empty is channel 1."""
    return ranged_int(val, 1, 16, "Channel", 1) - 1


def yes_no(value, column) -> bool:
    """A Y/N cell: Y/Yes/1/True is on, empty, N or None is off."""
    s = str(value).strip().upper()
    if s in ("", "NAN", "NONE", "N", "NO", "0", "0.0", "FALSE"):
        return False
    if s in ("Y", "YES", "1", "1.0", "TRUE"):
        return True
    raise ValueError(f"{column} must be empty, Y or N, not {value!r}")


def get_toggle_bit(toggle_str):
    return 0x80 if yes_no(toggle_str, "Toggle") else 0


def keyword(cmd, column, what, *words) -> str:
    """The word of ``words`` a column of ``cmd`` starts with, whatever its case
    and spaces, or is short for, as Next is for NextConfig; the first when it
    is empty. Any other is an error, not the first."""
    text = cell_text(cmd.get(column))
    if text == "":
        return words[0]
    plain = text.upper().replace(" ", "")
    for word in words:
        if plain.startswith(word.upper()):
            return word
    for word in words:
        if len(plain) > 2 and word.upper().startswith(plain):
            return word
    raise ValueError(f"{what} must be one of {', '.join(words)}, not {text!r}")


def limited(cmd, column, low, high, what, default) -> int:
    """A number that goes to the nearest end of its range when it is past it;
    ``default`` when empty, and an error when it is not a number."""
    text = cell_text(cmd.get(column))
    try:
        return max(low, min(high, int(float(text)))) if text else default
    except (ValueError, OverflowError):
        raise ValueError(f"{what} must be {low}-{high}, not {text!r}") from None


def bank_number(cmd, what) -> int:
    """A bank 0-31 in OnValue, 0 when it is empty."""
    return limited(cmd, "OnValue_(CC/PB)", 0, 31, what, 0)


# Program Change (or patch change) command, including back select
def cmd_pc(cmd):
    """Encode a Program Change, with Bank Select only when one is asked for.

    The firmware sends a Bank Select byte whenever its byte is below 0x80, so
    0x80 or above is the only way to say "send none". Writing 0 for an empty
    field, as this used to, made every Program Change send an unwanted
    Bank Select LSB of 0, which on some devices changes bank.
    """
    # Force (KeyMode Y): sent even when the channel is already on it
    force = str(cmd.get("KeyMode_(Key)", "")).strip().upper() in ("Y", "FORCE")
    raw = str(cmd["BankSelect_(PC)"]).strip()
    if raw.lower() in ("", "nan", "none"):
        # No Bank Select at all: both bytes marked as absent
        return [
            CMD_PC_NIBBLE | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),
            data_byte(cmd, "Number_(PC/CC/Note)", "PC Number"),
            PC_FORCE if force else 0x80,
            0xFF,
        ]

    bank_select = ranged_int(cmd["BankSelect_(PC)"], 0, 16383, "PC BankSelect", 0)
    bank_select_low = bank_select & 0x7F

    if yes_no(cmd["BankSelectHighByte_(PC)"], "BankSelectHighByte"):
        if force:
            raise ValueError("A PC with Force cannot send the Bank Select MSB")
        bank_select_high = bank_select >> 7
    else:
        bank_select_high = PC_FORCE if force else 0x80

    cmd_bytes = [
        CMD_PC_NIBBLE
        | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),  # Command and channel
        data_byte(cmd, "Number_(PC/CC/Note)", "PC Number"),  # Patch number
        bank_select_high,
        bank_select_low,
    ]

    return cmd_bytes


# The firmware sends no off message for a CC whose off byte is above 0x7F
CC_NO_OFF = 0x80


def cc_off_value(val) -> int:
    """A CC's OffValue byte: 0-127, or 128 and above for no off message.
    Empty is no off message too, as the manual has always said."""
    text = cell_text(val)
    if text == "":
        return CC_NO_OFF
    try:
        number = float(text)
    except ValueError:
        number = None
    if number is None or number != int(number) or not 0 <= number <= 255:
        raise ValueError(f"CC OffValue must be 0-127, or 128 for no off message, not {text!r}")
    return int(number)


CC_RANDOM = 0x80       # top bit of a CC's On value byte: a random value from Off to On (1.56)


def cc_is_random(cmd) -> bool:
    """KeyMode Y or Random on a CC: it goes on at a random value between its
    Off value (0 when it has none) and its On value."""
    return cell_text(cmd.get("KeyMode_(Key)", "")).upper() in ("Y", "YES", "RANDOM")


def cmd_cc(cmd):
    cmd_bytes = [
        CMD_CC_NIBBLE
        | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),  # Command and channel
        data_byte(cmd, "Number_(PC/CC/Note)", "CC Number")
        | get_toggle_bit(str(cmd["Toggle_(CC/PB/Note)"])),  # command number & toggle
        data_byte(cmd, "OnValue_(CC/PB)", "CC OnValue") | (CC_RANDOM if cc_is_random(cmd) else 0),
        cc_off_value(cmd["OffValue_(CC)"]),
    ]
    return cmd_bytes


def cmd_note(cmd):
    cmd_bytes = [
        CMD_NOTE_NIBBLE
        | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),  # Command and channel
        data_byte(cmd, "Number_(PC/CC/Note)", "Note Number")
        | get_toggle_bit(str(cmd["Toggle_(CC/PB/Note)"])),  # note number & toggle
        data_byte(cmd, "Velocity_(Note)", "Note Velocity"),
        duration_byte(cmd, "Note"),
    ]
    return cmd_bytes


def cmd_pb(cmd):
    # The pitch in the CSV file will be -8192 to 8191, this needs to be centered
    # around 0x2000

    pitch = ranged_int(cmd["OnValue_(CC/PB)"], -8192, 8191, "Pitch Bend OnValue", 0) + 0x2000

    pitch_LSB = pitch & 0x7F
    pitch_MSB = (pitch >> 7) & 0x7F

    cmd_bytes = [
        CMD_PB_NIBBLE
        | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),  # Command and channel
        pitch_LSB
        | get_toggle_bit(
            str(cmd["Toggle_(CC/PB/Note)"])
        ),  # high byte of value & toggle
        pitch_MSB,
        duration_byte(cmd, "Pitch Bend"),
    ]
    return cmd_bytes


def cmd_start(cmd):
    return [CMD_START_NIBBLE, 0, 0, 0]


# Helper to get Key Mode Nibble from string
# Normal (0), Down (1), Up (2)
def _get_key_mode_nibble(cmd):
    return ("Normal", "Down", "Up").index(keyword(cmd, "KeyMode_(Key)", "Key KeyMode", "Normal", "Down", "Up"))


def cmd_key(cmd):
    """A key press: the key mode (press and release, Down or Up) in the low
    nibble of byte 0, the modifiers, the key, then the duration and hold bit."""
    mode_nibble = _get_key_mode_nibble(cmd)      # CSVs without the column press and release the key
    duration = duration_byte(cmd, "Key")
    # Toggle Y holds the key down until the next press
    toggle_bit = get_toggle_bit(str(cmd["Toggle_(CC/PB/Note)"]))
    return [
        CMD_KEY_NIBBLE | mode_nibble,
        ranged_int(cmd["Number_(PC/CC/Note)"], 0, 255, "Key Number (the modifiers)", 0),
        get_hid_code(cmd.get("OnValue_(CC/PB)", "")),
        duration | toggle_bit,
    ]


def get_media_usage(val) -> int:
    s_val = str(val).strip().lower().replace(" ", "_").replace("-", "_")
    if s_val in MEDIA_KEYS:
        return MEDIA_KEYS[s_val]
    try:
        return int(s_val, 16) if s_val.startswith("0x") else ranged_int(val, 0, 0x3FF, "Media OnValue", 0)
    except ValueError:
        raise ValueError(f"Media OnValue must be one of {', '.join(MEDIA_KEYS)} or a number, not {str(val).strip()!r}") from None


def cmd_media(cmd):
    usage = get_media_usage(cmd.get("OnValue_(CC/PB)", "")) & 0x3FF
    duration = duration_byte(cmd, "Media")
    toggle_bit = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", "")))
    return [CMD_MEDIA_NIBBLE, usage & 0xFF, (usage >> 8) & 0x03, duration | toggle_bit]


TAP_MODE_TAP, TAP_MODE_CLOCK, TAP_MODE_SET, TAP_MODE_UP, TAP_MODE_DOWN, \
    TAP_MODE_RECORD, TAP_MODE_PLAYBACK, TAP_MODE_ERASE, TAP_MODE_OUT, TAP_MODE_SAVE, TAP_MODE_SCALE = range(11)
TAP_REPEAT_BIT = 0x80
TEMPO_BPM_MIN, TEMPO_BPM_MAX = 30, 300
TAP_SCALE_MIN, TAP_SCALE_MAX, TAP_SCALE_DEFAULT = 10, 400, 200
TAPOUT_DEFAULT_DIV = "1/4"  # stored as 0, as before 1.59; others as 1 + their index


def cmd_tap(cmd):
    """Tap tempo. KeyMode picks the action: Tap, Clock to start/stop the
    clock, Set to set the tempo to OnValue BPM, or Up/Down to move it by
    OffValue BPM (1 when empty), with Repeat to keep moving while held.
    Record, Playback and Erase work the bank's recorded presses (1.24).
    Out turns the CC below it into a device's tap, sent OnValue times
    (4 when empty, 0 for all the time) after each change of tempo (1.25),
    on the beat or every Number_ note division (LFO_DIVISIONS, 1.59).
    Save writes the tempo into the bank's enter list (1.26). Scale sets the
    tempo to OnValue percent of itself (200 when empty: double time, 50 half
    time); as a toggle the next press puts it back (1.58)."""
    text = keyword(cmd, "KeyMode_(Key)", "Tap KeyMode", "Tap", "Clock", "Set", "Up", "Down", "Record", "Playback",
                   "Erase", "Out", "Save", "Scale").upper()
    if text.startswith("SCALE"):
        pct = max(TAP_SCALE_MIN, min(TAP_SCALE_MAX, safe_int(cmd.get("OnValue_(CC/PB)", ""), TAP_SCALE_DEFAULT)))
        toggle = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", "")))
        return [CMD_TAP_NIBBLE | TAP_MODE_SCALE, toggle, pct & 0x7F, pct >> 7]
    if text.startswith("OUT"):
        taps = max(0, min(127, safe_int(cmd.get("OnValue_(CC/PB)", ""), 4)))
        div = str(cmd.get("Number_(PC/CC/Note)", "")).strip()
        if div in ("", "nan") or div.replace(".", "").isdigit():
            div = TAPOUT_DEFAULT_DIV  # empty, or a number from before 1.59, which read none
        if div not in LFO_DIVISIONS:
            raise ValueError(f"Tap Out division must be one of {', '.join(LFO_DIVISIONS)}, not {div!r}")
        return [CMD_TAP_NIBBLE | TAP_MODE_OUT, 0, taps, 0 if div == TAPOUT_DEFAULT_DIV else LFO_DIVISIONS.index(div) + 1]
    for name, mode in (("RECORD", TAP_MODE_RECORD), ("PLAYBACK", TAP_MODE_PLAYBACK), ("ERASE", TAP_MODE_ERASE),
                       ("SAVE", TAP_MODE_SAVE)):
        if text.startswith(name):
            return [CMD_TAP_NIBBLE | mode, 0, 0, 0]
    if text.startswith("CLOCK"):
        return [CMD_TAP_NIBBLE | TAP_MODE_CLOCK, 0, 0, 0]
    if text.startswith("SET"):
        bpm = max(TEMPO_BPM_MIN, min(TEMPO_BPM_MAX, safe_int(cmd.get("OnValue_(CC/PB)", ""), 120)))
        return [CMD_TAP_NIBBLE | TAP_MODE_SET, 0, bpm & 0x7F, bpm >> 7]
    if text.startswith("UP") or text.startswith("DOWN"):
        down, repeat = inc_mode(cmd)
        step = max(1, min(127, safe_int(cmd.get("OffValue_(CC)", 1)) or 1))
        return [CMD_TAP_NIBBLE | (TAP_MODE_DOWN if down else TAP_MODE_UP), 0,
                step | (TAP_REPEAT_BIT if repeat else 0), 0]
    return [CMD_TAP_NIBBLE | TAP_MODE_TAP, 0, 0, 0]


def inc_mode(cmd):
    """Direction and auto-repeat of a CCInc or PCInc, from KeyMode such as
    "Up", "Down" or "Down Repeat"."""
    way = keyword(cmd, "KeyMode_(Key)", f"{cmd.get('CommandType', 'CCInc')} KeyMode", "Up", "Down")
    return way == "Down", "REPEAT" in cell_text(cmd.get("KeyMode_(Key)")).upper()


def cmd_ccinc(cmd):
    """Relative CC: each press moves the value by a step.

    OnValue is the starting value, OffValue the step, KeyMode the direction
    (Up/Down, with Repeat to fire again while held) and Toggle enables
    wrapping past the ends.
    """
    start = max(0, min(127, safe_int(cmd.get("OnValue_(CC/PB)", 0))))
    step = max(1, min(127, safe_int(cmd.get("OffValue_(CC)", 1)) or 1))
    down, repeat = inc_mode(cmd)
    wrap = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", ""))) != 0
    return [
        CMD_CCINC_NIBBLE | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),
        data_byte(cmd, "Number_(PC/CC/Note)", "CCInc Number") | (0x80 if wrap else 0),
        step | (CCINC_REPEAT_BIT if repeat else 0),
        (0x80 if down else 0) | start,
    ]


def cmd_pcinc(cmd):
    """Relative Program Change: next or previous preset.

    Moves from the program last sent on the channel. OffValue is the step,
    Number the last program in the range (127 when empty), KeyMode the
    direction (Up/Down, with Repeat to fire again while held) and Toggle
    wraps round at the ends instead of stopping. KeyMode Back goes to the
    program the channel was on before the last one, a step of 0 (firmware
    1.48), and pressed again forward again.
    """
    if str(cmd.get("KeyMode_(Key)", "")).strip().upper() == "BACK":
        return [CMD_PC_NIBBLE | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]), 0, PC_REL_UP, 0]
    step = max(1, min(127, safe_int(cmd.get("OffValue_(CC)", 1)) or 1))
    top = max(0, min(127, safe_int(cmd.get("Number_(PC/CC/Note)", ""), 127)))
    down, repeat = inc_mode(cmd)
    wrap = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", ""))) != 0
    return [
        CMD_PC_NIBBLE | channel_nibble(cmd["Channel_(PC/CC/Note/PB)"]),
        step,
        PC_REL_MARKERS[(1 if down else 0) + (2 if repeat else 0)],
        (0x80 if wrap else 0) | top,
    ]


def cmd_sysex(cmd):
    """Send a stored SysEx string. Number selects the table entry, OnValue goes
    where the string has VV. KeyMode Value sends instead the values of the CC
    or CCInc command right below, like an NRPN (firmware 1.30)."""
    index = ranged_int(cmd.get("Number_(PC/CC/Note)"), 0, 15, "SysEx Number", 0)
    mode = str(cmd.get("KeyMode_(Key)", "") or "").strip().lower()
    if mode in ("", "nan", "send"):
        return [CMD_SYSEX_NIBBLE, index, ranged_int(cmd.get("OnValue_(CC/PB)"), 0, 127, "SysEx OnValue", 0), 0]
    if mode == "value":
        return [CMD_SYSEX_NIBBLE | SYSEX_MODE_VALUE, index, 0, 0]
    raise ValueError(f"SysEx KeyMode must be Send or Value, not {cmd.get('KeyMode_(Key)')!r}")


def cmd_bank(cmd):
    """Bank change, or configuration switch.

    GoTo: OnValue is the bank. Up/Down: OnValue is the step. Config: OnValue is
    the configuration slot 1-4. NextConfig: moves to the next slot holding a
    configuration, no value. Page: OnValue is the bank shown as this bank's
    second page; pressed again, or on the page, it goes back. PageHold: the
    same page only while held, back on the release (firmware 1.49). Back: returns to
    the bank left by the last bank change, no value. Reveal: while held, the
    buttons show the labels of their long presses, no value. Direct: the
    buttons choose a group of eight banks and then one of them, no value.
    Lock: locks every switch but those holding a Lock, or unlocks, no value.
    GigView: the gig view on the display, on or off, no value (firmware 1.32).
    Setlist: follow setlist 1-4 of OnValue from its first song, or with Next
    the next one holding songs (firmware 1.33).
    """
    mode_text = keyword(cmd, "KeyMode_(Key)", "Bank KeyMode", "GoTo", "Up", "Down", "Config", "NextConfig", "PageHold",
                        "Page", "Back", "Reveal", "Direct", "Lock", "GigView", "Setlist").upper()
    if mode_text.startswith("SETLIST"):
        value = str(cmd.get("OnValue_(CC/PB)", "") or "").strip()
        if value.lower() == "next":
            return [CMD_BANK_NIBBLE | 11, SETLIST_NEXT, 0, 0]
        which = safe_int(value) if value not in ("", "nan") else 1
        if not 1 <= which <= SETLIST_COUNT:
            raise ValueError(f"Bank Setlist takes setlist 1-{SETLIST_COUNT} or Next, not {value!r}")
        return [CMD_BANK_NIBBLE | 11, which - 1, 0, 0]
    if mode_text.startswith("GIG"):
        return [CMD_BANK_NIBBLE | 10, 0, 0, 0]
    if mode_text.startswith("LOCK"):
        return [CMD_BANK_NIBBLE | 9, 0, 0, 0]
    if mode_text.startswith("DIRECT"):
        return [CMD_BANK_NIBBLE | 8, 0, 0, 0]
    if mode_text.startswith("REVEAL"):
        return [CMD_BANK_NIBBLE | 7, 0, 0, 0]
    if mode_text.startswith("BACK"):
        return [CMD_BANK_NIBBLE | 6, 0, 0, 0]
    if mode_text.startswith("PAGE"):
        bank = bank_number(cmd, "Bank Page OnValue")
        return [CMD_BANK_NIBBLE | 5, bank, 1 if mode_text.startswith("PAGEHOLD") else 0, 0]
    if mode_text.startswith("NEXT"):
        return [CMD_BANK_NIBBLE | 4, 0, 0, 0]
    if mode_text.startswith("CONFIG"):
        slot = limited(cmd, "OnValue_(CC/PB)", 1, 4, "Bank Config OnValue", 1)
        return [CMD_BANK_NIBBLE | 3, slot - 1, 0, 0]
    mode = 1 if mode_text.startswith("UP") else 2 if mode_text.startswith("DOWN") else 0
    if mode == 0:
        value = bank_number(cmd, "Bank GoTo OnValue")
    else:
        value = max(1, min(31, safe_int(cmd.get("OnValue_(CC/PB)", 0)) or 1))  # relative step
    return [CMD_BANK_NIBBLE | mode, value, 0, 0]


def cmd_setting(cmd):
    """Change a global setting live, never written to flash (firmware 1.52).

    KeyMode is the setting: USB Thru, DIN Out (what the pedal sends on the DIN
    output), USB Out (on USB), or LEDs (the brightness of a lit LED). OnValue is
    On or Off, the LEDs' percent 1-100, or Configured to put the configured way
    back. As a toggle, switching it off puts the configured way back.

    From firmware 1.54: Thru Channel sends what the USB thru passes on out on
    one channel, 1-16; Transpose moves its notes by -48 to 48 semitones, and
    Transpose By adds that to the transposition there is. Configured: as they
    come in.
    """
    names = {k.upper().replace(" ", ""): i for i, k in enumerate(SETTING_KINDS)}
    kind = cell_text(cmd.get("KeyMode_(Key)")).upper().replace(" ", "")
    if kind not in names:
        raise ValueError(f"Setting must be one of {', '.join(SETTING_KINDS)}, "
                         f"not {cmd.get('KeyMode_(Key)')!r}")
    which = names[kind]
    text = cell_text(cmd.get("OnValue_(CC/PB)"))
    if text.lower() == SETTING_CONFIGURED_NAME.lower():
        value = SETTING_CONFIGURED
    elif which == SETTING_LEDS:
        value = ranged_int(text, 1, 100, "Setting LEDs percent")
    elif which == SETTING_THRU_CHANNEL:
        value = ranged_int(text, 1, 16, "Setting Thru Channel")
    elif which >= SETTING_TRANSPOSE:
        value = SETTING_TRANSPOSE_ZERO + ranged_int(text, -SETTING_TRANSPOSE_MAX, SETTING_TRANSPOSE_MAX,
                                                    f"Setting {SETTING_KINDS[which]} semitones")
    elif text.lower() in ("on", "off", ""):
        value = 0 if text.lower() == "off" else 1
    else:
        raise ValueError(f"Setting {SETTING_KINDS[which]} must be On, Off or "
                         f"{SETTING_CONFIGURED_NAME}, not {text!r}")
    toggle = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", "")))
    return [CMD_BANK_NIBBLE | BANK_MODE_SETTING, toggle | which, value, 0]


def cmd_timer(cmd):
    """The stopwatch or countdown on the display (firmware 1.66).

    KeyMode: Stopwatch (or empty) and Countdown start it, or stop it where it
    is; Reset puts it back to its start, stopped. A Countdown takes the minutes,
    0-99, in OnValue and the seconds, 0-59, in OffValue.
    """
    text = cell_text(cmd.get("KeyMode_(Key)")).lower()
    names = {m.lower(): m for m in TIMER_MODES}
    if text and text not in names:
        raise ValueError(f"Timer must be one of {', '.join(TIMER_MODES)}, not {cmd.get('KeyMode_(Key)')!r}")
    mode = names.get(text, TIMER_MODES[0])
    minutes = seconds = 0
    if mode == "Countdown":
        minutes = ranged_int(cell_text(cmd.get("OnValue_(CC/PB)")) or "0", 0, 99, "Timer Countdown minutes")
        seconds = ranged_int(cell_text(cmd.get("OffValue_(CC)")) or "0", 0, 59, "Timer Countdown seconds")
        if not minutes and not seconds:
            raise ValueError("Timer Countdown needs a time to count down from")
    return [CMD_BANK_NIBBLE | BANK_MODE_TIMER, TIMER_RESET if mode == "Reset" else 0, minutes, seconds]


def cmd_stop(cmd):
    return [CMD_STOP_NIBBLE, 0, 0, 0]


def cmd_panic(cmd):
    """All Sound Off and All Notes Off on every channel; no parameters."""
    return [CMD_PANIC_NIBBLE, 0, 0, 0]


def cmd_scene(cmd):
    """A scene string such as "+-+..-.." in OnValue: one character per button
    in SCENE_BUTTONS order, + to switch it on, - off, anything else to leave
    it. Byte 1 holds the buttons affected, byte 2 the states wanted.

    KeyMode Save (or Save Long, Save Double) stores instead: the first scene in
    that list of button Number, of the bank showing, takes the states its
    buttons are in at the press, so scenes can be set up with the feet.
    Byte 2 holds the list and the button as a Macro's does."""
    mode = " ".join(str(cmd.get("KeyMode_(Key)", "")).split())
    if mode.lower() in ("", "nan"):
        mode = SCENE_MODES[0]
    modes = {m.upper(): i for i, m in enumerate(SCENE_MODES)}
    if mode.upper() not in modes:
        raise ValueError(f"Scene must be one of {', '.join(SCENE_MODES)}, not {mode!r}")
    if modes[mode.upper()]:
        button = button_index(cmd.get("Number_(PC/CC/Note)", "1"))
        return [CMD_SCENE_NIBBLE | SCENE_SAVE, 0, ((modes[mode.upper()] - 1) << 4) | button, 0]
    text = str(cmd.get("OnValue_(CC/PB)", "")).strip()
    if text.lower() == "nan":
        text = ""
    mask = states = 0
    for i, ch in enumerate(text[:len(SCENE_BUTTONS)]):
        if ch == "+":
            mask |= 1 << i
            states |= 1 << i
        elif ch == "-":
            mask |= 1 << i
    return [CMD_SCENE_NIBBLE, mask, states, 0]


WAIT_BAR_MAX = 32


def cmd_wait(cmd):
    """Pause before the rest of the button's commands.

    Duration is the pause in milliseconds, stored in steps of 10 ms, so the
    longest pause is 2550 ms. KeyMode Beat waits for the next beat instead, and
    Bar for the first beat of the next bar, of Number beats (4 when empty),
    counted from where the clock started. Count is a count-in: like Bar, but a
    whole bar away at least, the display counting its beats down. Byte 3
    holds the beats; byte 2 is then 0, or 1 for Count, so older firmware
    sends at once and 0.85-0.87 take a Count for a Bar.
    """
    mode = str(cmd.get("KeyMode_(Key)", "") or "").strip().lower()
    if mode in ("", "nan", "time"):
        ms = safe_int(cmd.get("Duration_(Note/PB)", 0))
        return [CMD_NO_CMD_NIBBLE | CMD_WAIT_MODE, 0, max(0, min(255, round(ms / 10))), 0]
    if mode == "beat":
        beats = 1
    elif mode in ("bar", "count"):
        text = str(cmd.get("Number_(PC/CC/Note)", "") or "").strip()
        beats = 4 if text.lower() in ("", "nan") else safe_int(text)
        if not 1 <= beats <= WAIT_BAR_MAX:
            raise ValueError(f"Wait {mode.title()} takes 1 to {WAIT_BAR_MAX} beats, not {text!r}")
    else:
        raise ValueError(f"Wait mode must be Time, Beat, Bar or Count, not {cmd.get('KeyMode_(Key)')!r}")
    return [CMD_NO_CMD_NIBBLE | CMD_WAIT_MODE, 0, 1 if mode == "count" else 0, beats]


def from_current(cmd):
    """Byte 1 of a Ramp or an LFO: OffValue says where it starts, Fixed when empty."""
    text = str(cmd.get("OffValue_(CC)", "")).strip()
    # A number is an Off value left over in a file from before 1.65, unused
    if text.lower() in ("", "nan", "fixed") or text.replace(".", "", 1).isdigit():
        return 0
    if text.lower() != "current":
        raise ValueError(f"{cmd.get('CommandType', 'Ramp')} From must be one of {', '.join(FROM_MODES)}, not {text!r}")
    return FROM_CURRENT


def cmd_ramp(cmd):
    """Turn the CC command right below into a ramp.

    Duration is the ramp time in milliseconds, stored in steps of 10 ms, so the
    longest ramp is RAMP_MAX_MS. The CC walks to its On value over that time on
    the press, and back to its Off value on the release or when a toggle is
    switched off. OffValue "Current" starts it from the last value sent.
    """
    ms = max(0, min(RAMP_MAX_MS, safe_int(cmd.get("Duration_(Note/PB)", 0))))
    steps = round(ms / 10)
    return [CMD_NO_CMD_NIBBLE | CMD_RAMP_MODE, from_current(cmd), steps & 0xFF, (steps >> 8) & 0xFF]


def cmd_lfo(cmd):
    """Turn the CC command right below into an LFO locked to the tempo.

    OnValue is the length of one cycle as a note division (LFO_DIVISIONS, "1/4"
    when empty), KeyMode the shape (LFO_SHAPES, Sine when empty). OffValue
    "Current" glides into it from the last value sent.
    """
    div = str(cmd.get("OnValue_(CC/PB)", "")).strip()
    if div in ("", "nan"):
        div = "1/4"
    if div not in LFO_DIVISIONS:
        raise ValueError(f"LFO division must be one of {', '.join(LFO_DIVISIONS)}, not {div!r}")
    shape = str(cmd.get("KeyMode_(Key)", "")).strip()
    if shape in ("", "nan"):
        shape = "Sine"
    shapes = {s.upper(): i for i, s in enumerate(LFO_SHAPES)}
    if shape.upper() not in shapes:
        raise ValueError(f"LFO shape must be one of {', '.join(LFO_SHAPES)}, not {shape!r}")
    return [CMD_NO_CMD_NIBBLE | CMD_LFO_MODE, from_current(cmd), LFO_DIVISIONS.index(div), shapes[shape.upper()]]


def cmd_exp(cmd):
    """Point an expression pedal somewhere else.

    OnValue is the pedal, 1 or 2. KeyMode says where to: CC (the default) sends
    it to CC Number, on Channel if one is given or else on the pedal's own;
    Off silences it; Own gives it back its own target; Speed makes it set how
    fast the LFOs and sequences go; Add makes it also send the CC command right
    below, from its OffValue at the heel to its OnValue at the toe; Wheel and
    Arrows make it scroll, as a mouse wheel or with the arrow keys; Loop records
    how it moves for Number_ (a note division, LFO_DIVISIONS, "1/1" when
    empty) from the next beat and then plays that back in a loop.
    """
    pedal = safe_int(cmd.get("OnValue_(CC/PB)"), 1)
    if pedal not in (1, 2):
        raise ValueError(f"Exp pedal must be 1 or 2, not {cmd.get('OnValue_(CC/PB)')!r}")
    target = str(cmd.get("KeyMode_(Key)", "")).strip().upper()
    if target in ("", "NAN", "CC"):
        cc = safe_int(cmd.get("Number_(PC/CC/Note)"), -1)
        if not 0 <= cc <= 127:
            text = cell_text(cmd.get("Number_(PC/CC/Note)"))
            raise ValueError("Exp needs a CC number 0-127" + (f", not {text!r}" if text else ": it is empty"))
    elif target == "OFF":
        cc = EXP_TARGET_OFF
    elif target == "OWN":
        cc = EXP_TARGET_OWN
    elif target == "SPEED":
        cc = EXP_TARGET_SPEED
    elif target == "ADD":
        cc = EXP_TARGET_ADD
    elif target == "WHEEL":
        cc = EXP_TARGET_WHEEL
    elif target == "ARROWS":
        cc = EXP_TARGET_ARROWS
    elif target == "LOOP":
        cc = EXP_TARGET_LOOP
    else:
        raise ValueError(f"Exp target must be CC, Off, Own, Speed, Add, Wheel, Arrows or Loop, not {cmd.get('KeyMode_(Key)')!r}")
    channel = 0
    if cc == EXP_TARGET_LOOP:
        div = str(cmd.get("Number_(PC/CC/Note)", "")).strip()
        if div in ("", "nan"):
            div = "1/1"
        if div not in LFO_DIVISIONS:
            raise ValueError(f"Exp loop length must be one of {', '.join(LFO_DIVISIONS)}, not {div!r}")
        channel = LFO_DIVISIONS.index(div)
    ch = str(cmd.get("Channel_(PC/CC/Note/PB)", "")).strip().upper()
    if cc < 0x80 and ch not in ("", "NAN", "OWN"):
        channel = safe_int(ch, 0)
        if not 1 <= channel <= 16:
            raise ValueError(f"Exp channel must be empty or 1-16, not {ch!r}")
    toggle = get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", "")))
    return [CMD_NO_CMD_NIBBLE | CMD_EXP_MODE, (pedal - 1) | toggle, cc, channel]


def cmd_mmc(cmd):
    """MIDI Machine Control, to every device on the wire.

    KeyMode is the action, one of MMC_COMMANDS: Play, Stop, Record, Pause and
    the rest. Locate takes OnValue, where to go in seconds from the start.
    """
    text = str(cmd.get("KeyMode_(Key)", "")).strip().replace(" ", "")
    if text.lower() in ("", "nan"):
        text = "Play"
    names = {k.upper(): v for k, v in MMC_COMMANDS.items()}
    if text.upper() not in names:
        raise ValueError(f"MMC action must be one of {', '.join(MMC_COMMANDS)}, not {text!r}")
    command = names[text.upper()]
    seconds = 0
    if command == MMC_LOCATE:
        seconds = max(0, min(MMC_LOCATE_MAX, safe_int(cmd.get("OnValue_(CC/PB)", 0))))
    return [CMD_NO_CMD_NIBBLE | CMD_MMC_MODE, command, seconds & 0x7F, (seconds >> 7) & 0x7F]


def cmd_song(cmd):
    """Song Select or Song Position Pointer, neither of them on a channel.

    KeyMode picks which: Select sends the song number in OnValue, 0-127;
    Position sends where to start it, in sixteenth notes from the beginning.
    """
    text = keyword(cmd, "KeyMode_(Key)", "Song KeyMode", "Select", "Position")
    which = SONG_POSITION if text == "Position" else SONG_SELECT
    top = SONG_POSITION_MAX if which == SONG_POSITION else 127
    value = max(0, min(top, safe_int(cmd.get("OnValue_(CC/PB)", 0))))
    return [CMD_NO_CMD_NIBBLE | CMD_SONG_MODE, which, value & 0x7F, (value >> 7) & 0x7F]


def parse_channel_list(text) -> int:
    """The channels of a Chan command as a bit mask, bit 0 being channel 1.

    The cell holds them in any readable form: "1 2 3", "1,2,3" or "1-3".
    """
    text = str("" if text is None else text).strip()
    if text.lower() in ("", "nan"):
        return 0
    mask = 0
    for part in text.replace(",", " ").replace(";", " ").split():
        if "-" in part[1:]:
            first, last = part.split("-", 1)
            span = range(safe_int(first), safe_int(last) + 1)
        else:
            span = [safe_int(part)]
        for channel in span:
            if not 1 <= channel <= 16:
                raise ValueError(f"Chan channels must be 1-16, not {part!r}")
            mask |= 1 << (channel - 1)
    return mask


def channel_list_text(mask: int) -> str:
    """The channels of a Chan command back as text, "1 2 3"."""
    return " ".join(str(c + 1) for c in range(16) if mask & (1 << c))


def cmd_chan(cmd):
    """Send the command right below this one on several channels, or to one
    output alone.

    Channel holds the list, "1 2 3" or "1-3". The command below goes out once
    per channel, whatever channel of its own it carries, and whatever the
    configuration's global channel says. KeyMode is the output: Both (or
    empty), USB or DIN. With an output and no channels the command keeps its
    own channel.
    """
    mask = parse_channel_list(cmd.get("Channel_(PC/CC/Note/PB)"))
    output = str(cmd.get("KeyMode_(Key)", "") or "").strip()
    if output.lower() in ("", "nan"):
        output = "Both"
    names = {k.lower(): k for k in CHAN_OUTPUTS}
    if output.lower() not in names:
        raise ValueError(f"Chan output must be Both, USB or DIN, not {output!r}")
    byte1 = CHAN_OUTPUTS[names[output.lower()]]
    if mask == 0 and byte1 == 0:
        raise ValueError("Chan needs a channel list, like 1 2 3, or an output, USB or DIN")
    if mask & (1 << 14):
        byte1 |= CHAN_15_BIT
    if mask & (1 << 15):
        byte1 |= CHAN_16_BIT
    return [CMD_NO_CMD_NIBBLE | CMD_CHAN_MODE, byte1, mask & 0x7F, (mask >> 7) & 0x7F]


def parse_steps(text) -> list:
    """The steps of one Seq command: values 0-127, or "-" for a silent step."""
    text = str("" if text is None else text).strip()
    if text.lower() in ("", "nan"):
        return []
    steps = []
    for part in text.replace(",", " ").replace(";", " ").split():
        if part in ("-", "_", "."):
            steps.append(SEQ_REST)
            continue
        value = safe_int(part, -1)
        if not 0 <= value <= 127:
            raise ValueError(f"Seq steps are 0-127, or - for a rest, not {part!r}")
        steps.append(value)
    if len(steps) > SEQ_STEPS_PER_CMD:
        raise ValueError(
            f"A Seq command holds {SEQ_STEPS_PER_CMD} steps; put the rest in the next one"
        )
    return steps


def steps_text(values) -> str:
    """The steps of a Seq command back as text, "100 -"."""
    return " ".join("-" if v == SEQ_REST else str(v) for v in values if v != SEQ_NO_STEP)


def cmd_seq(cmd):
    """Play the CC or Note command below the run of Seq commands step by step.

    OnValue holds this command's two steps, "100 -", and KeyMode how long a
    step lasts as a note division (LFO_DIVISIONS, "1/8" when empty), which
    only the first command of the run is asked for.
    """
    steps = parse_steps(cmd.get("OnValue_(CC/PB)"))
    div = str(cmd.get("KeyMode_(Key)", "")).strip()
    if div in ("", "nan"):
        div = SEQ_DEFAULT_DIV
    if div not in LFO_DIVISIONS:
        raise ValueError(f"Seq step must be one of {', '.join(LFO_DIVISIONS)}, not {div!r}")
    steps = steps + [SEQ_NO_STEP] * (SEQ_STEPS_PER_CMD - len(steps))
    return [CMD_NO_CMD_NIBBLE | CMD_SEQ_MODE, LFO_DIVISIONS.index(div), steps[0], steps[1]]


def cycle_label_text(value) -> str:
    """A Cycle command's label as stored: at most 4 characters the display draws."""
    text = "" if value is None else str(value)
    if text.strip().lower() == "nan":
        text = ""
    return display_text(text.strip())[:CYCLE_LABEL_LEN]


def cmd_cycle(cmd, cycle_labels):
    """Start the next state of a cycle button.

    ``cycle_labels`` is the configuration's label table, a list the label is
    looked up in and added to when new, so a label used on many buttons is
    stored once. None means the list being packed cannot hold states.
    """
    if cycle_labels is None:
        raise ValueError("Cycle commands only work in a button's short press list")
    label = cycle_label_text(cmd.get("OnValue_(CC/PB)", ""))
    if label == "":
        return [CMD_NO_CMD_NIBBLE | CMD_CYCLE_MODE, CYCLE_NO_LABEL, 0, 0]
    if label not in cycle_labels:
        if len(cycle_labels) >= CYCLE_LABEL_COUNT:
            raise ValueError(f"Too many different cycle labels, at most {CYCLE_LABEL_COUNT}")
        cycle_labels.append(label)
    return [CMD_NO_CMD_NIBBLE | CMD_CYCLE_MODE, cycle_labels.index(label), 0, 0]


def pack_cycle_labels(cycle_labels) -> bytes:
    """The cycle label table: used entries space padded, the rest erased."""
    out = b"".join(l.encode("ascii").ljust(CYCLE_LABEL_LEN, b" ") for l in cycle_labels)
    return out.ljust(CYCLE_LABEL_COUNT * CYCLE_LABEL_LEN, b"\xff")


def button_index(val) -> int:
    """A button as the CSV names it, "1"-"4" and "A"-"D" or 1-8, counted from 0."""
    text = str("" if val is None else val).strip().upper()
    if text in ("", "NAN"):
        return 0
    if text in SCENE_BUTTONS:
        return SCENE_BUTTONS.index(text)
    try:
        return ranged_int(val, 1, len(SCENE_BUTTONS), "Button") - 1
    except ValueError:
        raise ValueError(f"Number must be a button, one of {', '.join(SCENE_BUTTONS)}, not {cell_text(val)!r}") from None


def button_name(index: int) -> str:
    """The button back as the CSV names it, "1" or "A"."""
    return SCENE_BUTTONS[index % len(SCENE_BUTTONS)]


def cmd_var(cmd):
    """Change one of the eight values the pedal keeps of its own.

    Number is the value 1-8, KeyMode what to do with it (VAR_MODES, Set when
    empty), OnValue the amount, and OffValue the highest it goes, 127 when
    empty: adding past it starts again at zero, taking away past zero starts
    again at it. The values start at zero when the pedal powers on.
    Random (1.56) sets it to a random value from OnValue to OffValue: a Set
    with bit 6 of byte 1, which is the Random mode's index shifted in place.
    Tempo (1.61) sets it from the tempo: OnValue the BPM that gives 0 and
    OffValue the one that gives 127, 30-284 in steps of 2; the first above
    the second turns it round. An Add with bit 6, its index shifted in place.
    Use (1.53) puts it into the command below, and Number can then also be
    Bank or Setlist (1.63), see VAR_USE_PLACES.
    """
    number = cell_text(cmd.get("Number_(PC/CC/Note)"))
    place = next((i for i, n in enumerate(VAR_USE_PLACES) if n.upper() == number.upper()), None)
    which = 0 if place is not None else ranged_int(number, 1, VAR_COUNT, "Value Number", 1) - 1
    mode_text = str(cmd.get("KeyMode_(Key)", "")).strip()
    if mode_text in ("", "nan"):
        mode_text = VAR_MODES[0]
    modes = {m.upper(): i for i, m in enumerate(VAR_MODES)}
    if mode_text.upper() not in modes:
        raise ValueError(f"Value command must be one of {', '.join(VAR_MODES)}, not {mode_text!r}")
    if place is not None:
        if modes[mode_text.upper()] != VAR_USE:
            raise ValueError(f"Value {VAR_USE_PLACES[place]} is only for Use, not {mode_text!r}")
        which = VAR_USE_PLACE | place
    if modes[mode_text.upper()] == VAR_USE:
        # Use: OnValue what to add, -64 to 63, OffValue where it goes
        plus = ranged_int(cmd.get("OnValue_(CC/PB)"), -VAR_USE_ZERO, VAR_USE_ZERO - 1, "Value Use OnValue", 0)
        into = cell_text(cmd.get("OffValue_(CC)")) or VAR_USE_INTO[0]
        names = {n.upper(): i for i, n in enumerate(VAR_USE_INTO)}
        if into.upper() not in names:
            raise ValueError(f"Value Use OffValue must be one of {', '.join(VAR_USE_INTO)}, not {into!r}")
        return [CMD_NO_CMD_NIBBLE | CMD_VAR_MODE, (VAR_USE << 4) | which,
                plus + VAR_USE_ZERO, names[into.upper()] + 1]
    if modes[mode_text.upper()] == VAR_TEMPO:
        low = ranged_int(cmd.get("OnValue_(CC/PB)"), TEMPO_EXP_MIN, TEMPO_EXP_MAX, "Value Tempo OnValue", VAR_TEMPO_FROM)
        high = ranged_int(cmd.get("OffValue_(CC)"), TEMPO_EXP_MIN, TEMPO_EXP_MAX, "Value Tempo OffValue", VAR_TEMPO_TO)
        return [CMD_NO_CMD_NIBBLE | CMD_VAR_MODE, (VAR_TEMPO << 4) | which,
                tempo_range_byte(low), tempo_range_byte(high)]
    amount = max(0, min(127, safe_int(cmd.get("OnValue_(CC/PB)", 0))))
    top = str(cmd.get("OffValue_(CC)", "")).strip()
    top = VAR_DEFAULT_TOP if top in ("", "nan") else max(0, min(127, safe_int(top, VAR_DEFAULT_TOP)))
    return [CMD_NO_CMD_NIBBLE | CMD_VAR_MODE,
            (modes[mode_text.upper()] << 4) | which, amount, top]


def cmd_if(cmd):
    """Hold back the command right below unless the test holds.

    KeyMode is the test (IF_TESTS); for Program is / is not, Channel and
    OnValue the channel and program last sent on it. Otherwise Number the button ("1"-"4", "A"-"D", Bank Up or Bank Down) or the
    stored value 1-8 it looks at, and OnValue what it is compared with: a value
    0-127, or the bank for the bank tests. An If under another asks for both,
    and the test is made again on the release, so a momentary command held back
    is not sent its Off value either.
    """
    test_text = str(cmd.get("KeyMode_(Key)", "")).strip()
    if test_text in ("", "nan"):
        test_text = IF_TESTS[0]
    tests = {t.upper(): i for i, t in enumerate(IF_WIRE_TESTS)}
    if test_text.upper() not in tests:
        raise ValueError(f"If must be one of {', '.join(IF_TESTS)}, not {test_text!r}")
    test = tests[test_text.upper()]
    what = value = 0
    if test in IF_BUTTON_TESTS:
        button = str(cmd.get("Number_(PC/CC/Note)", "1")).strip()
        switch_test = IF_BANK_SWITCH_CODES.get((IF_TESTS[test], button.upper()))
        if switch_test is None:
            what = button_index(button)
        else:
            test = switch_test
    elif test in IF_VALUE_TESTS:
        what = ranged_int(cmd.get("Number_(PC/CC/Note)"), 1, VAR_COUNT, "If Number, a stored value,", 1) - 1
        value = max(0, min(127, safe_int(cmd.get("OnValue_(CC/PB)", 0))))
    elif test in IF_BANK_TESTS:
        value = bank_number(cmd, "If Bank OnValue")
    elif test in IF_PROGRAM_TESTS:
        what = channel_nibble(cmd.get("Channel_(PC/CC/Note/PB)", ""))
        value = ranged_int(cmd.get("OnValue_(CC/PB)"), 0, 127, "If Program", 0)
    return [CMD_NO_CMD_NIBBLE | CMD_IF_MODE, test, what, value]


def cmd_macro(cmd):
    """Run another button's command list in place.

    OnValue is the bank 0-31 the list lives in, Number the button ("1"-"4",
    "A"-"D") and KeyMode which of that button's lists (MACRO_LISTS, its short
    press list when empty). The called list runs with the toggle state of the
    button that called it, and macros call macros up to MACRO_DEPTH lists deep;
    a list already running is never called again, so one cannot go round for
    ever.
    """
    bank = bank_number(cmd, "Macro OnValue, the bank,")
    button = button_index(cmd.get("Number_(PC/CC/Note)", "1"))
    list_text = str(cmd.get("KeyMode_(Key)", "")).strip()
    if list_text in ("", "nan"):
        list_text = MACRO_LISTS[0]
    lists = {m.upper(): i for i, m in enumerate(MACRO_LISTS)}
    if list_text.upper() not in lists:
        raise ValueError(f"Macro must be one of {', '.join(MACRO_LISTS)}, not {list_text!r}")
    return [CMD_NO_CMD_NIBBLE | CMD_MACRO_MODE, bank,
            (lists[list_text.upper()] << 4) | button, 0]


def button_mode(text):
    """(action index, list index) of a Button's KeyMode: an action of
    BUTTON_ACTIONS, Press when empty, optionally followed by the list of
    MACRO_LISTS it works, the short press list when left out."""
    text = " ".join(str(text).split())
    if text.lower() == "nan":
        text = ""
    which = 0
    for i, name in enumerate(MACRO_LISTS):
        if text.upper() == name.upper() or text.upper().endswith(" " + name.upper()):
            which = i
            text = text[: len(text) - len(name)].strip()
            break
    actions = {a.upper(): i for i, a in enumerate(BUTTON_ACTIONS)}
    if text == "":
        text = BUTTON_ACTIONS[0]
    if text.upper() not in actions:
        raise ValueError(f"Button must be one of {', '.join(BUTTON_ACTIONS)} "
                         f"(then Long or Double for those lists), not {text!r}")
    return actions[text.upper()], which


def cmd_button(cmd):
    """Work another button as a foot would, with its toggle state and LED.

    Number is the button ("1"-"4", "A"-"D"), OnValue its bank 0-31, the bank
    showing when empty or "This bank", and KeyMode what to do (BUTTON_ACTIONS, Press when
    empty) with "Long" or "Double" after it to work that list instead of the
    short press one. Press toggles it and sends its list, On and Off only
    press it when it is not already there, Set On and Set Off change its state
    and LED and send nothing.

    Back, Go To, Set To and Reset work a cycle button's states (firmware
    1.51), in the short press list only: Back sends the state before the one
    it is on, Go To sends state OffValue (1-10), Set To only puts it there and
    Reset puts it back before its first state, so its next press sends state 1.
    """
    bank_text = str(cmd.get("OnValue_(CC/PB)", "")).strip()
    if bank_text.lower() in ("", "nan", "this bank"):
        bank = BUTTON_THIS_BANK
    else:
        bank = bank_number(cmd, "Button OnValue, the bank,")
    button = button_index(cmd.get("Number_(PC/CC/Note)", "1"))
    action, which = button_mode(cmd.get("KeyMode_(Key)", ""))
    name = BUTTON_ACTIONS[action]
    if name in BUTTON_CYCLE_ACTIONS:
        if which:
            raise ValueError(f"Button {name} works a cycle button's short press list, not its {MACRO_LISTS[which]} one")
        if name == "Back":
            act = BUTTON_ACT_CYCLE | BUTTON_CYCLE_BACK
        elif name == "Reset":
            act = BUTTON_ACT_CYCLE | BUTTON_CYCLE_QUIET | BUTTON_CYCLE_RESET
        else:
            state_text = str(cmd.get("OffValue_(CC)", "")).strip()
            state = 1 if state_text in ("", "nan") else max(1, min(BUTTON_STATE_MAX, safe_int(state_text)))
            act = BUTTON_ACT_CYCLE | (BUTTON_CYCLE_QUIET if name == "Set To" else 0) | (state - 1)
    else:
        act = action + 1
    return [CMD_NO_CMD_NIBBLE | CMD_MACRO_MODE, bank, (which << 4) | button, act]


def cmd_listen(cmd):
    """The CC a device reports this list's state on.

    Number is the CC, OnValue the value meaning on (127 when empty) and
    OffValue the value meaning off (0 when empty); a value arriving counts as
    whichever of the two it is nearer. The list's toggle then follows that CC
    alone, on the channel of its first toggling command, with LED_Feedback on
    or off. KeyMode is how the LED shows the on value, one of LISTEN_LOOKS
    (Steady when empty); several Listens on one CC give a device's states each
    their own, the nearest value winning.
    """
    number = max(0, min(127, safe_int(cmd.get("Number_(PC/CC/Note)", 0))))
    on_text = str(cmd.get("OnValue_(CC/PB)", "")).strip()
    off_text = str(cmd.get("OffValue_(CC)", "")).strip()
    on = 127 if on_text in ("", "nan") else max(0, min(127, safe_int(on_text)))
    off = 0 if off_text in ("", "nan") else max(0, min(127, safe_int(off_text)))
    look_text = str(cmd.get("KeyMode_(Key)", "")).strip()
    if look_text in ("", "nan"):
        look_text = LISTEN_LOOKS[0]
    looks = {m.upper(): i for i, m in enumerate(LISTEN_LOOKS)}
    if look_text.upper() not in looks:
        raise ValueError(f"Listen LED must be one of {', '.join(LISTEN_LOOKS)}, not {look_text!r}")
    look = looks[look_text.upper()]
    return [CMD_NO_CMD_NIBBLE | CMD_LISTEN_MODE, number,
            on | ((look & 1) << 7), off | ((look & 2) << 6)]


def cmd_nrpn(cmd):
    """Turn the CC command right below this one into an NRPN or RPN.

    KeyMode is the kind, one of NRPN_KINDS (NRPN when empty), Number the
    parameter 0-16383. The CC below keeps its channel, toggle and values; its
    On and Off values go out on Data Entry, followed by the null RPN.
    """
    text = cell_text(cmd.get("KeyMode_(Key)", ""))
    kinds = {k.upper(): i for i, k in enumerate(NRPN_KINDS)}
    if text.upper() not in kinds and text != "":
        raise ValueError(f"NRPN kind must be one of {', '.join(NRPN_KINDS)}, not {text!r}")
    kind = kinds.get(text.upper(), 0)
    number = ranged_int(cmd.get("Number_(PC/CC/Note)", ""), 0, NRPN_MAX, "NRPN parameter")
    return [CMD_NO_CMD_NIBBLE | CMD_PARAM_MODE, kind << 4, number & 0x7F, (number >> 7) & 0x7F]


def cmd_pressure(cmd):
    """Channel Pressure, a command that behaves like a CC: OnValue on the press,
    OffValue on the release or when a toggle goes off (empty sends nothing)."""
    return [CMD_NO_CMD_NIBBLE | CMD_PARAM_MODE,
            (PARAM_PRESSURE << 4) | channel_nibble(cmd.get("Channel_(PC/CC/Note/PB)", ""))
            | get_toggle_bit(str(cmd.get("Toggle_(CC/PB/Note)", ""))),
            ranged_int(cmd.get("OnValue_(CC/PB)", ""), 0, 127, "Pressure OnValue", 127),
            cc_off_value(cmd.get("OffValue_(CC)", ""))]


def cmd_none(cmd):
    return [0, 0, 0, 0]


cmd_route_table = {
    "PC": cmd_pc,
    "CC": cmd_cc,
    "Note": cmd_note,
    "PB": cmd_pb,
    "Start": cmd_start,
    "Stop": cmd_stop,
    "Panic": cmd_panic,
    "Scene": cmd_scene,
    "Key": cmd_key,
    "Media": cmd_media,
    "Bank": cmd_bank,
    "CCInc": cmd_ccinc,
    "PCInc": cmd_pcinc,
    "Tap": cmd_tap,
    "SysEx": cmd_sysex,
    "Wait": cmd_wait,
    "Ramp": cmd_ramp,
    "Exp": cmd_exp,
    "LFO": cmd_lfo,
    "MMC": cmd_mmc,
    "Song": cmd_song,
    "Chan": cmd_chan,
    "Seq": cmd_seq,
    "Value": cmd_var,
    "If": cmd_if,
    "Macro": cmd_macro,
    "Button": cmd_button,
    "Listen": cmd_listen,
    "NRPN": cmd_nrpn,
    "Pressure": cmd_pressure,
    "Setting": cmd_setting,
    "Timer": cmd_timer,
}


# Every CommandType by its lower case name, so "cc" packs as "CC"
COMMAND_TYPES = {name.lower(): name for name in [*cmd_route_table, "Cycle", "Leave"]}


def command_type(value) -> str:
    """The CommandType ``value`` names, whatever its case; "" for none.
    Anything else is an error, rather than a command that silently vanishes."""
    text = cell_text(value)
    if text.lower() in ("", "none"):
        return ""
    if text.lower() not in COMMAND_TYPES:
        raise ValueError(f"Unknown CommandType {text!r}: use one of {', '.join(COMMAND_TYPES.values())}, "
                         "or leave it empty")
    return COMMAND_TYPES[text.lower()]


def remove_prefix(text, prefix):
    if text.startswith(prefix):
        return text[len(prefix) :]
    return text


# Button LED modes. Stored in a separate table after the command area, one
# byte per button indexed by (bank * 8 + button). Kept out of the command
# bytes so they can never corrupt a command.
LED_MODE_VALUES = {"NORMAL": 0, "REVERSE": 1, "ALWAYSON": 2}
LED_MODE_NAMES = {v: k.title() if k != "ALWAYSON" else "AlwaysOn" for k, v in LED_MODE_VALUES.items()}


def led_mode_value(name) -> int:
    s = str(name).strip().upper().replace(" ", "").replace("_", "")
    if s in ("", "NAN"):
        return 0
    if "REVERSE" in s:
        return 1
    if "ALWAYS" in s:
        return 2
    if s not in LED_MODE_VALUES:
        raise ValueError(f"LED mode must be one of {', '.join(LED_MODE_NAMES.values())}, not {str(name).strip()!r}")
    return LED_MODE_VALUES[s]


# The top bits of the same byte hold the button's exclusive group, 0 for none:
# switching on a toggle button of a group switches off the others of the group
# in its bank. Older configurations always left them at zero.
BUTTON_GROUP_SHIFT = 4
BUTTON_GROUP_MAX = 4


def button_group_value(value) -> int:
    """Group number 1..BUTTON_GROUP_MAX from a CSV cell; empty or None is 0."""
    s = str(value).strip().upper()
    if s in ("", "NAN", "NONE", "0"):
        return 0
    try:
        g = int(float(s))
    except ValueError:
        raise ValueError(f"Group must be empty or 1-{BUTTON_GROUP_MAX}, not {value!r}")
    if not 0 <= g <= BUTTON_GROUP_MAX:
        raise ValueError(f"Group must be empty or 1-{BUTTON_GROUP_MAX}, not {value!r}")
    return g


# Bit 2: the LED flashes at the tempo, as a Tap button's does. Older
# configurations always left it at zero.
BUTTON_TEMPO_FLASH = 0x04


def tempo_flash_value(value) -> bool:
    """Tempo_Flash cell: Y/Yes/1/True is on, empty, N or None is off."""
    return yes_no(value, "Tempo_Flash")


# Bit 3: global. The button takes its three command lists, its label and its
# light from the same button of the bank named by Global_Bank, so the thing is
# stored once and a change to it is a change in every bank that follows it.
BUTTON_GLOBAL = 0x08


def button_global_value(value) -> bool:
    """Global cell: Y/Yes/1/True is on, empty, N or None is off."""
    return yes_no(value, "Global")


# Bit 7: momentary when held. A toggle button held past Long_Press_ms goes
# back to its previous state when released; a tap still latches it.
BUTTON_MOMENTARY_HOLD = 0x80


# The per-command column that turns a command off without deleting it: Y is off
OFF_FIELD = "Off"


def command_off(value) -> bool:
    """True for a command turned off: its Off cell holds Y."""
    return yes_no(value, OFF_FIELD)


def momentary_hold_value(value) -> bool:
    """Momentary_Hold cell: Y/Yes/1/True is on, empty, N or None is off."""
    return yes_no(value, "Momentary_Hold")


def reset_on_bank_value(value) -> bool:
    """Reset_On_Bank cell: Y/Yes/1/True is on, empty, N or None is off. Kept
    in the button's label, see configPacker.LABEL_RESET_BIT."""
    return yes_no(value, "Reset_On_Bank")


def instant_press_value(value) -> bool:
    """Instant_Press cell: Y/Yes/1/True is on, empty, N or None is off. Kept
    in the button's label, see configPacker.LABEL_INSTANT_BIT."""
    return yes_no(value, "Instant_Press")


def reload_when_lit_value(value) -> bool:
    """Reload_When_Lit cell: Y/Yes/1/True is on, empty, N or None is off. Kept
    in the button's label, see configPacker.LABEL_RELOAD_BIT."""
    return yes_no(value, "Reload_When_Lit")


def pack_button_led_modes(light_modes, groups=None, holds=None, flashes=None,
                          globals_=None) -> list:
    """Pack one LED mode byte per button from an iterable of mode names, with
    the exclusive group of each button, if given, in bits 4-6, its momentary
    hold, if given, in bit 7, its tempo flash, if given, in bit 2, and whether
    it is a global button, if given, in bit 3."""
    modes = [led_mode_value(m) for m in light_modes]
    if groups is not None:
        modes = [m | (button_group_value(g) << BUTTON_GROUP_SHIFT) for m, g in zip(modes, groups)]
    if holds is not None:
        modes = [m | (BUTTON_MOMENTARY_HOLD if momentary_hold_value(h) else 0) for m, h in zip(modes, holds)]
    if flashes is not None:
        modes = [m | (BUTTON_TEMPO_FLASH if tempo_flash_value(f) else 0) for m, f in zip(modes, flashes)]
    if globals_ is not None:
        modes = [m | (BUTTON_GLOBAL if button_global_value(g) else 0) for m, g in zip(modes, globals_)]
    return modes


def pack_row(row, cycle_labels=None, leave=False):
    """Pack a row's command list. ``cycle_labels`` is the configuration's
    cycle label table, for a short press list, where Cycle commands belong.
    ``leave`` allows one Leave command, for a bank's enter list."""
    row_byte_list = []
    leaves = 0
    # A plain dict per command: building a pandas Series for each of them made
    # packing a whole configuration take a second
    fields = row.to_dict() if hasattr(row, "to_dict") else dict(row)

    for i in range(0, MIDI_NUM_COMMANDS_PER_SWITCH):
        cmd_prefix = f"{chr(ord('A') + i)}_"
        # A column a hand written CSV leaves out reads as empty
        cmd = collections.defaultdict(str, {c[len(cmd_prefix):]: v for c, v in fields.items()
                                            if isinstance(c, str) and c.startswith(cmd_prefix)})
        cmd_type = ""
        try:
            cmd_type = command_type(cmd.get("CommandType")) if cmd else ""
            # A command turned off stays in the CSV and goes to the pedal as nothing
            if cmd_type == "" or command_off(cmd.get(OFF_FIELD)):
                cmd_byte_list = cmd_none(cmd)
            elif cmd_type == "Cycle":
                cmd_byte_list = cmd_cycle(cmd, cycle_labels)
            elif cmd_type == "Leave":
                if not leave:
                    raise ValueError("Leave commands only work in a bank's enter list")
                leaves += 1
                if leaves > 1:
                    raise ValueError("A bank's enter list takes a single Leave command")
                cmd_byte_list = [CMD_NO_CMD_NIBBLE | CMD_LEAVE_MODE, 0, 0, 0]
            else:
                cmd_byte_list = cmd_route_table[cmd_type](cmd)
        except ValueError as e:
            where = f"command {cmd_prefix[0]}" + (f" ({cmd_type})" if cmd_type else "")
            raise ValueError(f"{where}: {e}") from None

        row_byte_list += cmd_byte_list

    return row_byte_list
