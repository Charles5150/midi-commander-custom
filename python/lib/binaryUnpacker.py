"""Decode the settings binary read back from the Midi Commander into DataFrames.

This is the inverse of ``settingsBinaryPacker`` and ``cmdBinaryPacker``. The
resulting DataFrames use exactly the same column layout the GUI configurator
and ``CSV_to_Flash.py`` expect, so a device dump can be saved as a CSV and
edited or re-flashed without any further conversion.

The layout is in flashLayout, which follows
firmware/Core/Inc/flash_midi_settings.h.
"""

import pandas as pd

from lib.configPacker import (
    BANK_SWITCH_LABELED, COMBO_COLUMNS, MIDI_MAP_COLUMNS, MIDI_MAP_OUT_TYPES, MIDI_MAP_RUN, MIDI_MAP_TYPES,
    PRESET_NAME_COLUMNS, EXP_OUT_SYSEX, EXP_OUT_ZONES, EXP_ZONES_MAX, sysex_text, setlist_frame,
)
from lib.flashLayout import (
    NUM_BANKS, BANK_JUMP_DISABLED, BUTTON_IDS, default_int, EXP_BUTTON_IDS, BOX_SWITCH_IDS, LABEL_LEN, GLOBAL_SIZE, CMD_SIZE,
    BUTTON_STRIDE, COMMANDS_OFFSET, LED_MODES_OFFSET, LABELS_OFFSET, LONG_PRESS_OFFSET, EXP_OFFSET,
    EXP_STRIDE, BANK_ENTER_OFFSET, SYSEX_OFFSET, SYSEX_STRING_COUNT, SYSEX_STRING_MAX,
    SYSEX_STRING_STRIDE, BANK_SWITCH_OFFSET, BANK_SWITCH_LISTS, SETLIST_OFFSET, SETLIST_MAX,
    BANK_EXP_OFFSET, BANK_EXP_STRIDE, BANK_EXP_RANGE_OFFSET, BANK_EXP_RANGE_STRIDE,
    CYCLE_LABELS_OFFSET, COMBOS_OFFSET, COMBO_COUNT, COMBO_STRIDE, CONFIG_SIZE, DOUBLE_PRESS_OFFSET,
    DOUBLE_PRESS_SIZE, EXT2_OFFSET, EXT2_MARKER, EXT2_MAP_OFFSET, MIDI_MAP_COUNT, EXT2_TAKEOVER_OFFSET, EXT2_EXP_DISPLAY_OFFSET,
    EXT2_CLOCK_OFFSET, CLOCK_NO_USB, CLOCK_NO_DIN, CLOCK_BURST_MAX,
    EXT2_POWER_ON_OFFSET, POWER_ON_RESEND, POWER_ON_DELAY_MAX_MS, EXT2_POWER_LIST_OFFSET,
    MIDI_MAP_STRIDE, EXT2_LONG_LABELS_OFFSET, EXT2_BANK_SWITCH_LABELS_OFFSET, EXT2_SIZE,
    EXT2_PRESET_NAMES_OFFSET, PRESET_NAME_LEN, PRESET_NAME_COUNT,
    EXT2_SETLISTS_OFFSET, EXT2_SETLIST_NAMES_OFFSET, SETLIST_COUNT, SETLIST_NAME_LEN, EXT2_ON_LABELS_OFFSET,
    EXT2_EXP_POINTS_OFFSET, EXP_POINTS, EXT2_LABEL_SOURCES_OFFSET, LABEL_SOURCES,
)

from lib.cmdBinaryPacker import (
    CMD_NO_CMD_NIBBLE,
    SETLIST_NEXT,
    BANK_MODE_SETTING,
    BANK_MODE_TIMER,
    SETTING_CONFIGURED,
    SETTING_CONFIGURED_NAME,
    SETTING_KINDS,
    SETTING_LEDS,
    SETTING_THRU_CHANNEL,
    SETTING_TRANSPOSE,
    SETTING_TRANSPOSE_ZERO,
    TIMER_RESET,
    CMD_WAIT_MODE,
    CMD_RAMP_MODE,
    FROM_CURRENT,
    CMD_CYCLE_MODE,
    CMD_LEAVE_MODE,
    CMD_EXP_MODE,
    CMD_LFO_MODE,
    CMD_MMC_MODE,
    CMD_SONG_MODE,
    CMD_CHAN_MODE,
    CMD_PARAM_MODE,
    PARAM_PRESSURE,
    NRPN_KINDS,
    CHAN_15_BIT,
    CHAN_16_BIT,
    CHAN_NO_USB,
    CHAN_NO_DIN,
    channel_list_text,
    CMD_SEQ_MODE,
    steps_text,
    CMD_VAR_MODE,
    VAR_MODES,
    VAR_TEMPO,
    VAR_USE,
    VAR_USE_INTO,
    VAR_USE_PLACE,
    VAR_USE_PLACES,
    VAR_USE_ZERO,
    VAR_DEFAULT_TOP,
    CMD_IF_MODE,
    CMD_MACRO_MODE,
    MACRO_LISTS,
    BUTTON_ACTIONS,
    BUTTON_ACT_CYCLE,
    BUTTON_CYCLE_BACK,
    BUTTON_CYCLE_QUIET,
    BUTTON_CYCLE_RESET,
    BUTTON_THIS_BANK,
    CMD_LISTEN_MODE,
    LISTEN_LOOKS,
    IF_WIRE_TESTS, IF_BANK_SWITCH_FIELDS,
    IF_BUTTON_TESTS,
    IF_VALUE_TESTS,
    IF_BANK_TESTS,
    IF_PROGRAM_TESTS,
    button_name,
    MMC_COMMANDS,
    MMC_LOCATE,
    SONG_MODES,
    SONG_POSITION,
    LFO_DIVISIONS,
    LFO_SHAPES,
    EXP_TARGET_OFF,
    EXP_TARGET_SPEED,
    EXP_TARGET_ADD,
    EXP_TARGET_WHEEL,
    EXP_TARGET_ARROWS,
    EXP_TARGET_LOOP,
    EXP_TARGET_TEMPO,
    tempo_range_bpm,
    CYCLE_LABEL_COUNT,
    CYCLE_LABEL_LEN,
    PC_FORCE,
    PC_REL_MARKERS,
    CMD_CC_NIBBLE,
    CMD_BANK_NIBBLE,
    CMD_CCINC_NIBBLE,
    CMD_KEY_NIBBLE,
    CMD_MEDIA_NIBBLE,
    CMD_NOTE_NIBBLE,
    CMD_PB_NIBBLE,
    CMD_PC_NIBBLE,
    CMD_START_NIBBLE,
    CMD_SYSEX_NIBBLE,
    SYSEX_MODE_VALUE,
    CMD_TAP_NIBBLE,
    CMD_STOP_NIBBLE,
    CMD_PANIC_NIBBLE,
    CMD_SCENE_NIBBLE,
    SCENE_BUTTONS,
    SCENE_MODES,
    SCENE_SAVE,
    HID_SPECIAL_KEYS,
    MEDIA_KEYS,
    MIDI_NUM_COMMANDS_PER_SWITCH,
)

EXP_CURVE_NAMES = {0: "Linear", 1: "Log", 2: "Exp"}
EXP_OUTPUT_NAMES = {0: "CC", 1: "PitchBend", 2: "CC14", 3: "Speed", 4: "Wheel", 5: "Arrows", 6: "Switches",
                    7: "Tempo"}
EXP_OUT_TEMPO = 7
EXP_TAKEOVER_NAMES = {0: "Jump", 1: "CatchUp", 2: "Scaled"}
EXP_DISPLAY_NAMES = {0: "Off", 1: "Number", 2: "Bar", 3: "Bar+Label"}
EXP_OUT_SWITCHES = 6

SLOT_NAMES = [chr(ord("A") + i) for i in range(MIDI_NUM_COMMANDS_PER_SWITCH)]

# Per-command CSV columns, in the order the GUI writes them.
CMD_FIELDS = [
    "CommandType",
    "Channel_(PC/CC/Note/PB)",
    "Number_(PC/CC/Note)",
    "OnValue_(CC/PB)",
    "OffValue_(CC)",
    "BankSelect_(PC)",
    "BankSelectHighByte_(PC)",
    "Toggle_(CC/PB/Note)",
    "Velocity_(Note)",
    "Duration_(Note/PB)",
]

LED_MODE_NAMES = {0: "Normal", 1: "Reverse", 2: "AlwaysOn"}

# Reverse lookup for HID usage IDs -> key names. Letters and digits are
# generated; everything else comes from the packer's table. "esc" and
# "escape" share a code, keep the short spelling.
_HID_NAMES = {4 + i: chr(ord("a") + i) for i in range(26)}
_HID_NAMES.update({30 + i: str(i + 1) for i in range(9)})
_HID_NAMES[39] = "0"
for _name, _code in HID_SPECIAL_KEYS.items():
    _HID_NAMES.setdefault(_code, _name)
_MEDIA_NAMES = {code: name for name, code in MEDIA_KEYS.items()}
_MMC_NAMES = {code: name for name, code in MMC_COMMANDS.items()}


def _ascii(chunk: bytes) -> str:
    """Printable ASCII from a fixed-width field; erased flash (0xFF) reads as empty."""
    return "".join(chr(b) if 0x20 <= b <= 0x7E else " " for b in chunk).rstrip()


def _label(chunk: bytes) -> tuple:
    """Display text and the four button options in the ASCII high bits."""
    if not chunk or chunk[0] == 0xFF:
        return _ascii(chunk), "", "", "", ""

    def bit(i):
        return "Y" if len(chunk) > i and chunk[i] != 0xFF and chunk[i] & 0x80 else ""
    return _ascii(bytes(b & 0x7F for b in chunk)), bit(0), bit(1), bit(2), bit(3)


def _led_mode_name(value: int) -> str:
    return LED_MODE_NAMES.get(value, "Normal")


def _button_led_byte(value: int) -> tuple:
    """(Light_Mode, Group, Momentary_Hold, Tempo_Flash, Global) from a button's
    LED mode byte: the mode in bits 0-1, the tempo flash in bit 2, global in
    bit 3, the exclusive group in bits 4-6, momentary hold in bit 7. Erased
    flash is Normal, with none of the four."""
    if value == 0xFF:
        return "Normal", "", "", "", ""
    group = (value >> 4) & 0x07
    hold = "Y" if value & 0x80 else ""
    flash = "Y" if value & 0x04 else ""
    glob = "Y" if value & 0x08 else ""
    return (_led_mode_name(value & 0x03), str(group) if group else "", hold,
            flash, glob)


def unpack_clock_settings(data: bytes) -> list:
    """Clock_Output, Clock_Burst and Clock_Off_Banks, from the second
    extension area's header (firmware 1.39)."""
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_MAP_OFFSET])
    c = ext[EXT2_CLOCK_OFFSET:EXT2_CLOCK_OFFSET + 6] if ext.startswith(EXT2_MARKER) else b"\xff" * 6
    off = ~c[0] & (CLOCK_NO_USB | CLOCK_NO_DIN)
    port = "Both" if off in (0, CLOCK_NO_USB | CLOCK_NO_DIN) else "USB" if off == CLOCK_NO_DIN else "DIN"
    beats = c[1] if 1 <= c[1] <= CLOCK_BURST_MAX else 0
    mask = int.from_bytes(c[2:6], "little")
    banks = [b for b in range(NUM_BANKS) if not mask >> b & 1]
    return [("Clock_Output", port), ("Clock_Burst", str(beats)), ("Clock_Off_Banks", banks_text(banks))]


def unpack_power_on_globals(data: bytes) -> list:
    """Power_On_Delay_ms and Power_On_Resend, from the second extension
    area's header (firmware 1.47)."""
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_MAP_OFFSET])
    p = ext[EXT2_POWER_ON_OFFSET:EXT2_POWER_ON_OFFSET + 2] if ext.startswith(EXT2_MARKER) else b"\xff\xff"
    ms = p[0] * 100 if p[0] != 0xFF and p[0] * 100 <= POWER_ON_DELAY_MAX_MS else 0
    resend = {v: k for k, v in POWER_ON_RESEND.items()}.get(p[1], "Off")
    return [("Power_On_Delay_ms", str(ms)), ("Power_On_Resend", resend)]


def unpack_power_on_settings(image: bytes) -> pd.DataFrame:
    """The power on list (firmware 1.47), as PowerOn_Settings' one row."""
    columns = ["List"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]
    ext = bytes(image[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    stored = ext.startswith(EXT2_MARKER) and len(ext) >= EXT2_POWER_LIST_OFFSET + BUTTON_STRIDE
    row = {"List": "Power_On"}
    for slot_index, slot in enumerate(SLOT_NAMES):
        at = EXT2_POWER_LIST_OFFSET + slot_index * CMD_SIZE
        raw = ext[at:at + CMD_SIZE] if stored else b"\xff" * CMD_SIZE
        cmd = unpack_command(b"\x00" * CMD_SIZE if raw == b"\xff" * CMD_SIZE else raw)
        for f in CMD_FIELDS:
            row[f"{slot}_{f}"] = cmd[f]
        row[f"{slot}_KeyMode_(Key)"] = cmd["KeyMode_(Key)"]
    return pd.DataFrame([row], columns=columns)


def banks_text(banks: list) -> str:
    """Sorted bank numbers as "3 5-7"."""
    runs = []
    for b in banks:
        if runs and b == runs[-1][1] + 1:
            runs[-1][1] = b
        else:
            runs.append([b, b])
    return " ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


def unpack_global_settings(data: bytes) -> pd.DataFrame:
    g = data[:GLOBAL_SIZE]
    exp1 = g[2] if 0 < g[2] <= 127 else default_int("Exp1_CC")
    exp2 = g[3] if 0 < g[3] <= 127 else default_int("Exp2_CC")
    jump_step = g[11]
    if jump_step == BANK_JUMP_DISABLED:
        jump_step = 0
    elif not 1 <= jump_step < NUM_BANKS:
        jump_step = default_int("Bank_Jump_Step")
    rows = [
        ("MIDI_Channel", str((g[0] & 0x0F) + 1)),
        ("RealTime_Passthrough", "Y" if g[1] == 1 else "N"),
        ("ConfigName", _ascii(g[16:32])),
        ("Exp1_CC", str(exp1)),
        ("Exp2_CC", str(exp2)),
        ("Bank_Up_LED_Mode", _led_mode_name(g[4])),
        ("Bank_Down_LED_Mode", _led_mode_name(g[5])),
        ("USB_MIDI_Thru", "Y" if g[6] != 0xFF and g[6] & 0x01 else "N"),
        ("USB_Ports", "3" if g[6] != 0xFF and g[6] & 0x02 else "1"),
        ("Skip_Same_PC", "Y" if g[6] != 0xFF and g[6] & 0x04 else "N"),
        ("Remember_State", "Y" if g[7] == 1 else "N"),
        ("Long_Press_ms", str(g[8] * 10 if 0 < g[8] < 0xFF else default_int("Long_Press_ms"))),
        ("LED_Brightness", str(g[9] if 0 < g[9] <= 100 else default_int("LED_Brightness"))),
        ("LED_Rest_Brightness", str(g[10] if 0 < g[10] <= 100 else default_int("LED_Rest_Brightness"))),
        ("Bank_Jump_Step", str(jump_step)),
        ("Bank_Change_Mode", {1: "PC", 2: "CC", 3: "Song PC", 4: "Song CC"}.get(g[12], "Off")),
        ("Bank_Change_Channel", str(g[13]) if 1 <= g[13] <= 16 else "Any"),
        ("Bank_Change_CC", str(g[14] if g[14] <= 127 else 0)),
        ("Bank_Switch_Mode", {1: "Bank+MIDI", 2: "MIDI only", 3: "Page", 4: "Page+MIDI"}.get(g[15], "Bank")),
        ("Sleep_After_Min", "0" if g[32] in (0, 0xFF) else str(min(g[32], 60))),
        ("Silent_Wake", "Y" if g[46] != 0xFF and g[46] & 0x20 else "N"),
        ("Setlist_Mode", "Y" if g[33] in (1, 2) else "N"),
        ("Clock_Follow", "Y" if g[34] == 1 else "N"),
        ("LED_Feedback", "Y" if g[35] != 0xFF and g[35] & 0x01 else "N"),
        ("Link_Toggles", "Y" if g[35] != 0xFF and g[35] & 0x02 else "N"),
        ("Beat_Counter", str(g[35] >> 4) if g[35] != 0xFF and g[35] >> 4 else "Off"),
        ("Double_Press_ms", str(g[36] * 10 if 0 < g[36] < 0xFF else default_int("Double_Press_ms"))),
        ("Remote_Mode", {1: "CC", 2: "Note"}.get(g[38], "Off")),
        ("Remote_Channel", str(g[39]) if 1 <= g[39] <= 16 else "Any"),
        ("Remote_First", str(g[40] if g[40] <= 118 else default_int("Remote_First"))),
        ("Global_Channel", str(g[41]) if 1 <= g[41] <= 16 else "Off"),
        ("Edit_Lock", "Y" if g[42] == 1 else "N"),
        ("Kemper_Mode", "Y" if g[43] == 1 else "N"),
        ("GT1000_Mode", "Y" if g[43] == 2 else "N"),
        ("Global_Bank", str(g[44] - 1) if 1 <= g[44] <= 32 else "Off"),
        ("Combo_ms", str(g[45] * 10 if 0 < g[45] < 0xFF else default_int("Combo_ms"))),
        ("Boot_Banner", {1: "Slow", 2: "Normal", 3: "Fast"}.get(g[46] & 0x03 if g[46] != 0xFF else 0, "Off")),
        ("Gig_View", "Y" if g[46] != 0xFF and g[46] & 0x04 else "N"),
        ("MIDI_Monitor", ("Off", "Mark", "In", "All")[(g[46] >> 3) & 0x03 if g[46] != 0xFF else 0]),
        ("Bank_Preview", str(g[47] if 0 < g[47] <= 60 else 0)),
        ("Setlist_Display", "Y" if g[33] == 2 else "N"),
        *unpack_clock_settings(data),
        *unpack_power_on_globals(data),
    ]
    return pd.DataFrame(rows, columns=["Label", "Value"])


def unpack_bank_strings(data: bytes) -> pd.DataFrame:
    rows = []
    for bank in range(NUM_BANKS):
        base = GLOBAL_SIZE + bank * 12
        rows.append(
            (str(bank), _ascii(data[base : base + 4]), _ascii(data[base + 4 : base + 12]))
        )
    return pd.DataFrame(
        rows, columns=["Bank_Number", "Bank_Name_Large", "Bank_Info_Small"]
    )


def _empty_cmd() -> dict:
    cmd = {f: "" for f in CMD_FIELDS}
    cmd["Toggle_(CC/PB/Note)"] = "N"
    cmd["KeyMode_(Key)"] = ""
    return cmd


def unpack_cycle_labels(data: bytes) -> list:
    """The cycle label table; entries past the end of the data read as blank."""
    labels = []
    for i in range(CYCLE_LABEL_COUNT):
        start = CYCLE_LABELS_OFFSET + i * CYCLE_LABEL_LEN
        labels.append(_ascii(data[start : start + CYCLE_LABEL_LEN]).strip())
    return labels


def unpack_command(raw: bytes, cycle_labels=None) -> dict:
    """Decode one 4 byte command into its CSV fields. ``cycle_labels`` is the
    configuration's cycle label table, see unpack_cycle_labels."""
    b0, b1, b2, b3 = raw
    cmd = _empty_cmd()
    cmd_type = b0 & 0xF0

    channel = str((b0 & 0x0F) + 1)
    toggle = "Y" if b1 & 0x80 else "N"

    if cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_WAIT_MODE:
        cmd["CommandType"] = "Wait"
        if b3 and b2:
            cmd["KeyMode_(Key)"] = "Count"
            cmd["Number_(PC/CC/Note)"] = str(b3)
        elif b3 == 1:
            cmd["KeyMode_(Key)"] = "Beat"
        elif b3:
            cmd["KeyMode_(Key)"] = "Bar"
            cmd["Number_(PC/CC/Note)"] = str(b3)
        else:
            cmd["Duration_(Note/PB)"] = str(b2 * 10)
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_RAMP_MODE:
        cmd["CommandType"] = "Ramp"
        cmd["Duration_(Note/PB)"] = str((b2 | (b3 << 8)) * 10)
        if b1 & FROM_CURRENT:
            cmd["OffValue_(CC)"] = "Current"
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_CYCLE_MODE:
        cmd["CommandType"] = "Cycle"
        if cycle_labels is not None and b1 < len(cycle_labels):
            cmd["OnValue_(CC/PB)"] = cycle_labels[b1]
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_LEAVE_MODE:
        cmd["CommandType"] = "Leave"
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_EXP_MODE:
        cmd["CommandType"] = "Exp"
        cmd["OnValue_(CC/PB)"] = str((b1 & 0x7F) + 1)
        cmd["Toggle_(CC/PB/Note)"] = toggle
        if b2 == EXP_TARGET_OFF:
            cmd["KeyMode_(Key)"] = "Off"
        elif b2 == EXP_TARGET_SPEED:
            cmd["KeyMode_(Key)"] = "Speed"
        elif b2 == EXP_TARGET_ADD:
            cmd["KeyMode_(Key)"] = "Add"
        elif b2 == EXP_TARGET_WHEEL:
            cmd["KeyMode_(Key)"] = "Wheel"
        elif b2 == EXP_TARGET_ARROWS:
            cmd["KeyMode_(Key)"] = "Arrows"
        elif b2 == EXP_TARGET_LOOP:
            cmd["KeyMode_(Key)"] = "Loop"
            cmd["Number_(PC/CC/Note)"] = LFO_DIVISIONS[min(b3, len(LFO_DIVISIONS) - 1)]
        elif b2 < 0x80:
            cmd["KeyMode_(Key)"] = "CC"
            cmd["Number_(PC/CC/Note)"] = str(b2)
            if 1 <= b3 <= 16:
                cmd["Channel_(PC/CC/Note/PB)"] = str(b3)
        else:
            cmd["KeyMode_(Key)"] = "Own"
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_LFO_MODE:
        cmd["CommandType"] = "LFO"
        cmd["OnValue_(CC/PB)"] = LFO_DIVISIONS[min(b2, len(LFO_DIVISIONS) - 1)]
        cmd["KeyMode_(Key)"] = LFO_SHAPES[b3] if b3 < len(LFO_SHAPES) else LFO_SHAPES[0]
        if b1 & FROM_CURRENT:
            cmd["OffValue_(CC)"] = "Current"
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_SEQ_MODE:
        cmd["CommandType"] = "Seq"
        cmd["KeyMode_(Key)"] = LFO_DIVISIONS[min(b1 & 0x0F, len(LFO_DIVISIONS) - 1)]
        cmd["OnValue_(CC/PB)"] = steps_text([b2, b3])
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_MMC_MODE:
        cmd["CommandType"] = "MMC"
        cmd["KeyMode_(Key)"] = _MMC_NAMES.get(b1, "Play")
        if b1 == MMC_LOCATE:
            cmd["OnValue_(CC/PB)"] = str((b2 & 0x7F) | ((b3 & 0x7F) << 7))
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_SONG_MODE:
        cmd["CommandType"] = "Song"
        cmd["KeyMode_(Key)"] = SONG_MODES[1] if b1 == SONG_POSITION else SONG_MODES[0]
        cmd["OnValue_(CC/PB)"] = str((b2 & 0x7F) | ((b3 & 0x7F) << 7))
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_VAR_MODE:
        cmd["CommandType"] = "Value"
        cmd["Number_(PC/CC/Note)"] = str((b1 & 0x07) + 1)
        mode = (b1 >> 4) & 0x07  # bit 6 set: Random on a Set (1.56), Tempo on an Add (1.61)
        cmd["KeyMode_(Key)"] = VAR_MODES[mode] if mode < len(VAR_MODES) else VAR_MODES[0]
        if mode == VAR_USE:
            if b1 & VAR_USE_PLACE:  # the bank or its place in the setlist (1.63)
                cmd["Number_(PC/CC/Note)"] = VAR_USE_PLACES[b1 & 1]
            cmd["OnValue_(CC/PB)"] = str((b2 & 0x7F) - VAR_USE_ZERO)
            cmd["OffValue_(CC)"] = VAR_USE_INTO[min(max((b3 & 0x03) - 1, 0), len(VAR_USE_INTO) - 1)]
        elif mode == VAR_TEMPO:  # an Add with bit 6 (1.61): the range in BPM
            cmd["OnValue_(CC/PB)"] = str(tempo_range_bpm(b2 & 0x7F))
            cmd["OffValue_(CC)"] = str(tempo_range_bpm(b3 & 0x7F))
        else:
            cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
            cmd["OffValue_(CC)"] = str((b3 & 0x7F) or VAR_DEFAULT_TOP)
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_IF_MODE:
        cmd["CommandType"] = "If"
        test = b1 & 0x7F
        mode = IF_WIRE_TESTS[test] if test < len(IF_WIRE_TESTS) else IF_WIRE_TESTS[0]
        cmd["KeyMode_(Key)"] = mode
        if mode in IF_BANK_SWITCH_FIELDS:
            cmd["KeyMode_(Key)"], cmd["Number_(PC/CC/Note)"] = IF_BANK_SWITCH_FIELDS[mode]
        elif test in IF_BUTTON_TESTS:
            cmd["Number_(PC/CC/Note)"] = button_name(b2 & 0x07)
        elif test in IF_VALUE_TESTS:
            cmd["Number_(PC/CC/Note)"] = str((b2 & 0x07) + 1)
            cmd["OnValue_(CC/PB)"] = str(b3 & 0x7F)
        elif test in IF_BANK_TESTS:
            cmd["OnValue_(CC/PB)"] = str(b3 & 0x7F)
        elif test in IF_PROGRAM_TESTS:
            cmd["Channel_(PC/CC/Note/PB)"] = str((b2 & 0x0F) + 1)
            cmd["OnValue_(CC/PB)"] = str(b3 & 0x7F)
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_MACRO_MODE and b3:
        cmd["CommandType"] = "Button"
        bank = b1 & 0x7F
        cmd["OnValue_(CC/PB)"] = "" if bank == BUTTON_THIS_BANK else str(bank)
        cmd["Number_(PC/CC/Note)"] = button_name(b2 & 0x07)
        which = (b2 >> 4) & 0x03
        if b3 & BUTTON_ACT_CYCLE:            # a cycle action (firmware 1.51)
            low = b3 & 0x0F
            if low == BUTTON_CYCLE_BACK:
                action = "Back"
            elif low == BUTTON_CYCLE_RESET:
                action = "Reset"
            else:
                action = "Set To" if b3 & BUTTON_CYCLE_QUIET else "Go To"
                cmd["OffValue_(CC)"] = str(low + 1)
        else:
            action = BUTTON_ACTIONS[b3 - 1] if b3 <= BUTTON_ACTIONS.index("Set Off") + 1 else BUTTON_ACTIONS[0]
        cmd["KeyMode_(Key)"] = action + (f" {MACRO_LISTS[which]}" if 0 < which < len(MACRO_LISTS) else "")
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_MACRO_MODE:
        cmd["CommandType"] = "Macro"
        cmd["OnValue_(CC/PB)"] = str(b1 & 0x7F)
        cmd["Number_(PC/CC/Note)"] = button_name(b2 & 0x07)
        which = (b2 >> 4) & 0x03
        cmd["KeyMode_(Key)"] = MACRO_LISTS[which] if which < len(MACRO_LISTS) else MACRO_LISTS[0]
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_LISTEN_MODE:
        cmd["CommandType"] = "Listen"
        cmd["Number_(PC/CC/Note)"] = str(b1 & 0x7F)
        cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
        cmd["OffValue_(CC)"] = str(b3 & 0x7F)
        look = (b2 >> 7) | ((b3 >> 6) & 2)
        if look:
            cmd["KeyMode_(Key)"] = LISTEN_LOOKS[look]
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_PARAM_MODE and (b1 >> 4) & 7 == PARAM_PRESSURE:
        cmd["CommandType"] = "Pressure"
        cmd["Channel_(PC/CC/Note/PB)"] = str((b1 & 0x0F) + 1)
        cmd["Toggle_(CC/PB/Note)"] = toggle
        cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
        cmd["OffValue_(CC)"] = str(b3) if b3 <= 0x7F else ""
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_PARAM_MODE:
        cmd["CommandType"] = "NRPN"
        kind = (b1 >> 4) & 7
        cmd["KeyMode_(Key)"] = NRPN_KINDS[kind] if kind < len(NRPN_KINDS) else NRPN_KINDS[0]
        cmd["Number_(PC/CC/Note)"] = str((b2 & 0x7F) | ((b3 & 0x7F) << 7))
    elif cmd_type == CMD_NO_CMD_NIBBLE and (b0 & 0x0F) == CMD_CHAN_MODE:
        cmd["CommandType"] = "Chan"
        mask = (b2 & 0x7F) | ((b3 & 0x7F) << 7)
        if b1 & CHAN_15_BIT:
            mask |= 1 << 14
        if b1 & CHAN_16_BIT:
            mask |= 1 << 15
        cmd["Channel_(PC/CC/Note/PB)"] = channel_list_text(mask)
        if b1 & CHAN_NO_USB:
            cmd["KeyMode_(Key)"] = "DIN"
        elif b1 & CHAN_NO_DIN:
            cmd["KeyMode_(Key)"] = "USB"
    elif cmd_type == CMD_PC_NIBBLE and b2 in PC_REL_MARKERS:
        cmd["CommandType"] = "PCInc"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        if not b1 & 0x7F:
            cmd["KeyMode_(Key)"] = "Back"  # a step of 0 (firmware 1.48)
        else:
            cmd["OffValue_(CC)"] = str(b1 & 0x7F)
            cmd["Number_(PC/CC/Note)"] = str(b3 & 0x7F)
            index = PC_REL_MARKERS.index(b2)
            cmd["KeyMode_(Key)"] = ("Down" if index & 1 else "Up") + (" Repeat" if index & 2 else "")
            cmd["Toggle_(CC/PB/Note)"] = "Y" if b3 & 0x80 else "N"
    elif cmd_type == CMD_PC_NIBBLE:
        cmd["CommandType"] = "PC"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        cmd["Number_(PC/CC/Note)"] = str(b1 & 0x7F)
        if b2 == PC_FORCE:
            cmd["KeyMode_(Key)"] = "Y"
        if b2 < 0x80:
            # High byte present, so the value spans both bytes
            cmd["BankSelect_(PC)"] = str((b2 << 7) | (b3 & 0x7F))
            cmd["BankSelectHighByte_(PC)"] = "Y"
        elif b3 < 0x80:
            cmd["BankSelect_(PC)"] = str(b3 & 0x7F)
            cmd["BankSelectHighByte_(PC)"] = "N"
        else:
            # Neither byte holds a value: the command sends no Bank Select
            cmd["BankSelect_(PC)"] = ""
            cmd["BankSelectHighByte_(PC)"] = "N"
    elif cmd_type == CMD_CC_NIBBLE:
        cmd["CommandType"] = "CC"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        cmd["Number_(PC/CC/Note)"] = str(b1 & 0x7F)
        cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
        if b2 & 0x80:
            cmd["KeyMode_(Key)"] = "Y"  # Random (1.56)
        # Above 0x7F the CC has no off message: an empty cell, as it is written
        cmd["OffValue_(CC)"] = str(b3) if b3 <= 0x7F else ""
        cmd["Toggle_(CC/PB/Note)"] = toggle
    elif cmd_type == CMD_NOTE_NIBBLE:
        cmd["CommandType"] = "Note"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        cmd["Number_(PC/CC/Note)"] = str(b1 & 0x7F)
        cmd["Velocity_(Note)"] = str(b2 & 0x7F)
        cmd["Duration_(Note/PB)"] = str(b3 & 0x7F)
        cmd["Toggle_(CC/PB/Note)"] = toggle
    elif cmd_type == CMD_PB_NIBBLE:
        cmd["CommandType"] = "PB"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        pitch = (((b2 & 0x7F) << 7) | (b1 & 0x7F)) - 0x2000
        cmd["OnValue_(CC/PB)"] = str(pitch)
        cmd["Duration_(Note/PB)"] = str(b3 & 0x7F)
        cmd["Toggle_(CC/PB/Note)"] = toggle
    elif cmd_type == CMD_KEY_NIBBLE:
        cmd["CommandType"] = "Key"
        cmd["KeyMode_(Key)"] = {1: "Down", 2: "Up"}.get(b0 & 0x0F, "Normal")
        cmd["Number_(PC/CC/Note)"] = str(b1)
        # Code 0 is no key, only the modifiers: "0" would be the key of that name
        cmd["OnValue_(CC/PB)"] = _HID_NAMES.get(b2, str(b2)) if b2 else ""
        cmd["Duration_(Note/PB)"] = str(b3 & 0x7F)
        cmd["Toggle_(CC/PB/Note)"] = "Y" if b3 & 0x80 else "N"
    elif cmd_type == CMD_MEDIA_NIBBLE:
        cmd["CommandType"] = "Media"
        usage = b1 | ((b2 & 0x03) << 8)
        cmd["OnValue_(CC/PB)"] = _MEDIA_NAMES.get(usage, str(usage)) if usage else ""
        cmd["Duration_(Note/PB)"] = str(b3 & 0x7F)
        cmd["Toggle_(CC/PB/Note)"] = "Y" if b3 & 0x80 else "N"
    elif cmd_type == CMD_CCINC_NIBBLE:
        cmd["CommandType"] = "CCInc"
        cmd["Channel_(PC/CC/Note/PB)"] = channel
        cmd["Number_(PC/CC/Note)"] = str(b1 & 0x7F)
        cmd["OnValue_(CC/PB)"] = str(b3 & 0x7F)
        cmd["OffValue_(CC)"] = str(b2 & 0x7F)
        cmd["KeyMode_(Key)"] = ("Down" if b3 & 0x80 else "Up") + (" Repeat" if b2 & 0x80 else "")
        cmd["Toggle_(CC/PB/Note)"] = "Y" if b1 & 0x80 else "N"
    elif cmd_type == CMD_TAP_NIBBLE:
        cmd["CommandType"] = "Tap"
        mode = b0 & 0x0F
        if mode == 1:
            cmd["KeyMode_(Key)"] = "Clock"
        elif mode == 2:
            cmd["KeyMode_(Key)"] = "Set"
            cmd["OnValue_(CC/PB)"] = str((b2 & 0x7F) | ((b3 & 0x7F) << 7))
        elif mode in (3, 4):
            cmd["KeyMode_(Key)"] = ("Down" if mode == 4 else "Up") + (" Repeat" if b2 & 0x80 else "")
            cmd["OffValue_(CC)"] = str(b2 & 0x7F)
        elif mode in (5, 6, 7, 9):
            cmd["KeyMode_(Key)"] = {5: "Record", 6: "Playback", 7: "Erase", 9: "Save"}[mode]
        elif mode == 8:
            cmd["KeyMode_(Key)"] = "Out"
            cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
            if b3:
                cmd["Number_(PC/CC/Note)"] = LFO_DIVISIONS[min(b3 - 1, len(LFO_DIVISIONS) - 1)]
        elif mode == 10:
            cmd["KeyMode_(Key)"] = "Scale"
            cmd["OnValue_(CC/PB)"] = str((b2 & 0x7F) | ((b3 & 0x7F) << 7))
            cmd["Toggle_(CC/PB/Note)"] = "Y" if b1 & 0x80 else "N"
        else:
            cmd["KeyMode_(Key)"] = "Tap"
    elif cmd_type == CMD_SYSEX_NIBBLE:
        cmd["CommandType"] = "SysEx"
        cmd["Number_(PC/CC/Note)"] = str(b1)
        if b0 & 0x0F == SYSEX_MODE_VALUE:
            cmd["KeyMode_(Key)"] = "Value"
        elif b2:
            cmd["OnValue_(CC/PB)"] = str(b2 & 0x7F)
    elif cmd_type == CMD_BANK_NIBBLE and b0 & 0x0F == BANK_MODE_SETTING:
        cmd["CommandType"] = "Setting"
        which = b1 & 0x7F
        cmd["KeyMode_(Key)"] = SETTING_KINDS[which] if which < len(SETTING_KINDS) else SETTING_KINDS[0]
        cmd["OnValue_(CC/PB)"] = (SETTING_CONFIGURED_NAME if b2 == SETTING_CONFIGURED
                                  else str(b2 - SETTING_TRANSPOSE_ZERO) if which >= SETTING_TRANSPOSE
                                  else str(b2) if which in (SETTING_LEDS, SETTING_THRU_CHANNEL)
                                  else "On" if b2 else "Off")
        cmd["Toggle_(CC/PB/Note)"] = "Y" if b1 & 0x80 else "N"
    elif cmd_type == CMD_BANK_NIBBLE and b0 & 0x0F == BANK_MODE_TIMER:
        cmd["CommandType"] = "Timer"
        cmd["KeyMode_(Key)"] = "Reset" if b1 == TIMER_RESET else "Countdown" if b2 or b3 else "Stopwatch"
        if cmd["KeyMode_(Key)"] == "Countdown":
            cmd["OnValue_(CC/PB)"] = str(b2)
            cmd["OffValue_(CC)"] = str(b3)
    elif cmd_type == CMD_BANK_NIBBLE:
        cmd["CommandType"] = "Bank"
        mode = b0 & 0x0F
        cmd["KeyMode_(Key)"] = {1: "Up", 2: "Down", 3: "Config", 4: "NextConfig", 5: "Page", 6: "Back",
                                 7: "Reveal", 8: "Direct", 9: "Lock", 10: "GigView", 11: "Setlist"}.get(mode, "GoTo")
        if mode == 5 and b2:
            cmd["KeyMode_(Key)"] = "PageHold"
        if mode == 3:
            cmd["OnValue_(CC/PB)"] = str(min(b1, 3) + 1)   # slots are 1-4 for people
        elif mode == 11:
            cmd["OnValue_(CC/PB)"] = "Next" if b1 == SETLIST_NEXT else str(min(b1, SETLIST_COUNT - 1) + 1)
        elif mode in (4, 6, 7, 8, 9, 10):
            cmd["OnValue_(CC/PB)"] = ""
        else:
            cmd["OnValue_(CC/PB)"] = str(b1)
    elif cmd_type == CMD_START_NIBBLE:
        cmd["CommandType"] = "Start"
    elif cmd_type == CMD_STOP_NIBBLE:
        cmd["CommandType"] = "Stop"
    elif cmd_type == CMD_PANIC_NIBBLE:
        cmd["CommandType"] = "Panic"
    elif cmd_type == CMD_SCENE_NIBBLE and b0 & SCENE_SAVE:
        cmd["CommandType"] = "Scene"
        which = (b2 >> 4) & 0x03
        cmd["KeyMode_(Key)"] = SCENE_MODES[1 + which] if which < len(MACRO_LISTS) else SCENE_MODES[1]
        cmd["Number_(PC/CC/Note)"] = button_name(b2 & 0x07)
    elif cmd_type == CMD_SCENE_NIBBLE:
        cmd["CommandType"] = "Scene"
        cmd["OnValue_(CC/PB)"] = "".join(
            ("+" if (b2 >> i) & 1 else "-") if (b1 >> i) & 1 else "."
            for i in range(len(SCENE_BUTTONS))
        )
    # 0x00 (no command) and 0xF0 (erased flash) leave the empty template

    return cmd


def unpack_button_settings(data: bytes) -> pd.DataFrame:
    columns = ["Bank_Number", "Button_Identifier", "Label", "On_Label", "On_Label_Source"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += ["Light_Mode", "Group", "Momentary_Hold", "Tempo_Flash", "Global",
                "Reset_On_Bank", "Instant_Press", "Reload_When_Lit", "Off_After_Hold"]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    cycle_labels = unpack_cycle_labels(data)
    # Images read before 1.62 can end before the source table, even with On_Label.
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    if not ext.startswith(EXT2_MARKER):
        ext = b""
    on_labels = ext[EXT2_ON_LABELS_OFFSET:EXT2_EXP_POINTS_OFFSET]
    sources = ext[EXT2_LABEL_SOURCES_OFFSET:]
    rows = []
    for bank in range(NUM_BANKS):
        for btn_index, btn_id in enumerate(BUTTON_IDS):
            button_number = bank * len(BUTTON_IDS) + btn_index
            byte, pair = divmod(button_number, 4)
            source = (sources[byte] >> (2 * pair)) & 3 if byte < len(sources) else 3
            label_start = LABELS_OFFSET + button_number * LABEL_LEN
            label, reset, instant, reload, off_after_hold = _label(data[label_start : label_start + LABEL_LEN])
            row = {
                "Bank_Number": str(bank),
                "Button_Identifier": btn_id,
                "Label": label,
                "On_Label": _ascii(on_labels[button_number * LABEL_LEN:(button_number + 1) * LABEL_LEN]),
                "On_Label_Source": LABEL_SOURCES[0 if source == 3 else source],
                "Reset_On_Bank": reset,
                "Instant_Press": instant,
                "Reload_When_Lit": reload,
                "Off_After_Hold": off_after_hold,
            }
            for slot_index, slot in enumerate(SLOT_NAMES):
                offset = (
                    COMMANDS_OFFSET + button_number * BUTTON_STRIDE + slot_index * CMD_SIZE
                )
                cmd = unpack_command(data[offset : offset + CMD_SIZE], cycle_labels)
                for f in CMD_FIELDS:
                    row[f"{slot}_{f}"] = cmd[f]
                row[f"{slot}_KeyMode_(Key)"] = cmd["KeyMode_(Key)"]
            (row["Light_Mode"], row["Group"], row["Momentary_Hold"],
             row["Tempo_Flash"], row["Global"]) = _button_led_byte(
                data[LED_MODES_OFFSET + button_number])
            rows.append(row)

    return pd.DataFrame(rows, columns=columns)


def unpack_long_press_settings(data: bytes) -> pd.DataFrame:
    """Long press commands, with the labels the second extension area of a
    full image holds (firmware 0.91): empty when it has none."""
    df = _unpack_button_lists(data, LONG_PRESS_OFFSET)
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    labels = ext[EXT2_LONG_LABELS_OFFSET:] if ext.startswith(EXT2_MARKER) else b""
    df.insert(2, "Long_Label", [_ascii(labels[i * LABEL_LEN:(i + 1) * LABEL_LEN]) for i in range(len(df))])
    return df


def unpack_double_press_settings(data: bytes) -> pd.DataFrame:
    """Double press commands from a full image (IMAGE_SIZE bytes).

    A dump that stops at CONFIG_SIZE, read from firmware older than 0.26, has
    none: every button then decodes as empty, exactly like erased flash.
    """
    if len(data) < DOUBLE_PRESS_OFFSET + DOUBLE_PRESS_SIZE:
        data = bytes(DOUBLE_PRESS_OFFSET + DOUBLE_PRESS_SIZE)
    return _unpack_button_lists(data, DOUBLE_PRESS_OFFSET)


def _unpack_button_lists(data: bytes, base: int) -> pd.DataFrame:
    columns = ["Bank_Number", "Button_Identifier"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    rows = []
    for bank in range(NUM_BANKS):
        for btn_index, btn_id in enumerate(BUTTON_IDS):
            button_number = bank * len(BUTTON_IDS) + btn_index
            row = {"Bank_Number": str(bank), "Button_Identifier": btn_id}
            for slot_index, slot in enumerate(SLOT_NAMES):
                offset = base + button_number * BUTTON_STRIDE + slot_index * CMD_SIZE
                cmd = unpack_command(data[offset : offset + CMD_SIZE])
                for f in CMD_FIELDS:
                    row[f"{slot}_{f}"] = cmd[f]
                row[f"{slot}_KeyMode_(Key)"] = cmd["KeyMode_(Key)"]
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def unpack_bank_expression_settings(data: bytes) -> pd.DataFrame:
    """Per bank CC, channel and output range of each expression pedal; empty
    cells keep the pedal's own."""
    def cc_text(b):
        if b == EXP_TARGET_OFF:
            return "Off"
        if b == EXP_TARGET_SPEED:
            return "Speed"
        if b == EXP_TARGET_WHEEL:
            return "Wheel"
        if b == EXP_TARGET_ARROWS:
            return "Arrows"
        if b == EXP_TARGET_TEMPO:
            return "Tempo"
        return str(b) if b <= 127 else ""

    def channel_text(b):
        return str(b) if 1 <= b <= 16 else ""

    # On Tempo, as the bank says or the pedal's own Output, the range is in BPM
    own_tempo = [len(data) > EXP_OFFSET + i * EXP_STRIDE + 15 and data[EXP_OFFSET + i * EXP_STRIDE + 15] == EXP_OUT_TEMPO
                 for i in range(2)]

    def range_text(b, cc, pedal):
        if b > 127:
            return ""
        tempo = cc == EXP_TARGET_TEMPO or (cc == 0xFF and own_tempo[pedal])
        return str(tempo_range_bpm(b) if tempo else b)

    def chunk_at(offset, stride):
        chunk = bytes(data[offset : offset + stride])
        return chunk + b"\xff" * (stride - len(chunk))

    rows = []
    for bank in range(NUM_BANKS):
        chunk = chunk_at(BANK_EXP_OFFSET + bank * BANK_EXP_STRIDE, BANK_EXP_STRIDE)
        rng = chunk_at(BANK_EXP_RANGE_OFFSET + bank * BANK_EXP_RANGE_STRIDE, BANK_EXP_RANGE_STRIDE)
        rows.append({
            "Bank_Number": str(bank),
            "Exp1_CC": cc_text(chunk[0]),
            "Exp1_Channel": channel_text(chunk[1]),
            "Exp1_Min": range_text(rng[0], chunk[0], 0),
            "Exp1_Max": range_text(rng[1], chunk[0], 0),
            "Exp2_CC": cc_text(chunk[2]),
            "Exp2_Channel": channel_text(chunk[3]),
            "Exp2_Min": range_text(rng[2], chunk[2], 1),
            "Exp2_Max": range_text(rng[3], chunk[2], 1),
        })
    return pd.DataFrame(rows, columns=["Bank_Number", "Exp1_CC", "Exp1_Channel", "Exp1_Min", "Exp1_Max",
                                       "Exp2_CC", "Exp2_Channel", "Exp2_Min", "Exp2_Max"])


def unpack_expression_settings(data: bytes) -> pd.DataFrame:
    # Takeover (firmware 1.18) lives in the second extension area's header
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_MAP_OFFSET])
    takeover = ext[EXT2_TAKEOVER_OFFSET] if ext.startswith(EXT2_MARKER) else 0xFF
    shows = ext[EXT2_EXP_DISPLAY_OFFSET] if ext.startswith(EXT2_MARKER) else 0xFF
    if shows == 0xFF:
        shows = 0  # Erased or absent: both pedals off.
    # and the middle points (1.41)
    points = b""
    if ext.startswith(EXT2_MARKER):
        points = bytes(data[EXT2_OFFSET + EXT2_EXP_POINTS_OFFSET:EXT2_OFFSET + EXT2_EXP_POINTS_OFFSET + 4 * EXP_POINTS])
    rows = []
    for i in range(2):
        p = data[EXP_OFFSET + i * EXP_STRIDE : EXP_OFFSET + (i + 1) * EXP_STRIDE]
        lo = p[0] | (p[1] << 8)
        hi = p[2] | (p[3] << 8)
        if lo > 4095 or hi > 4095 or lo + 100 > hi:
            lo, hi = 80, 3900  # blank or invalid: firmware falls back to defaults
        # Output range, read as the firmware does: older tools wrote zeros
        out_min = p[11] if p[11] <= 127 else 0
        out_max = p[12] if p[12] <= 127 else 127
        if p[11] == 0 and p[12] == 0:
            out_max = 127
        # A box of switches keeps what they hold down in bytes 7 to 9, where
        # the toe and heel switches go, which it has no use for
        box = [0xFF] * 3
        if p[15] == EXP_OUT_SWITCHES:
            box = list(p[7:10])
            p = bytes(p[:7]) + bytes([0xFF, 0xFF, 120]) + bytes(p[10:13]) + bytes([0]) + bytes(p[14:])
        # Zones keep what entering each taps in bytes 7 to 14
        zones, output = "", None
        if p[15] & 0xF0 == EXP_OUT_ZONES and 2 <= p[15] & 0x0F <= EXP_ZONES_MAX:
            zones = " ".join(EXP_BUTTON_IDS[b] if b < len(EXP_BUTTON_IDS) else "None"
                             for b in p[7:7 + (p[15] & 0x0F)])
            output = "Zones"
            p = bytes(p[:7]) + bytes([0xFF, 0xFF, 120, 7, 0, 127, 0, 50]) + bytes(p[15:])
        # Middle points, read as the firmware does: only rising between the ends
        middle = ""
        if len(points) == 4 * EXP_POINTS:
            vals = [int.from_bytes(points[(i * EXP_POINTS + k) * 2:][:2], "little") for k in range(EXP_POINTS)]
            if all(a < b for a, b in zip([lo] + vals, vals + [hi])):
                middle = " ".join(str(v) for v in vals)
        if output is None:
            output = f"SysEx {p[15] & 0x0F}" if p[15] & 0xF0 == EXP_OUT_SYSEX else EXP_OUTPUT_NAMES.get(p[15], "CC")
        if p[15] == EXP_OUT_TEMPO:  # the range in BPM
            out_min, out_max = tempo_range_bpm(out_min), tempo_range_bpm(out_max)
        rows.append(
            {
                "Pedal": str(i + 1),
                "Min_ADC": str(lo),
                "Max_ADC": str(hi),
                "Curve": EXP_CURVE_NAMES.get(p[4], "Linear"),
                "Invert": "Y" if p[5] == 1 else "N",
                "Channel": str(p[6]) if 1 <= p[6] <= 16 else "Global",
                "Toe_Button": EXP_BUTTON_IDS[p[7]] if p[7] < 8 else "None",
                "Heel_Button": EXP_BUTTON_IDS[p[8]] if p[8] < 8 else "None",
                "Toe_Level": str(p[9] if 0 < p[9] <= 127 else 120),
                "Heel_Level": str(p[10] if p[10] <= 127 else 7),
                "Out_Min": str(out_min),
                "Out_Max": str(out_max),
                "Auto_Button": EXP_BUTTON_IDS[p[13] - 1] if 1 <= p[13] <= 8 else "None",
                "Auto_Off_ms": str(p[14] * 10 if p[14] not in (0, 0xFF) else 500),
                "Output": output,
                "Send_On_Bank": "Y" if data[35] != 0xFF and data[35] & (0x04 << i) else "N",
                "Takeover": EXP_TAKEOVER_NAMES.get((takeover >> (2 * i)) & 3, "Jump"),
                "Display": EXP_DISPLAY_NAMES.get((shows >> (2 * i)) & 3, "Off"),
                **{f"Box_{k + 1}": BOX_SWITCH_IDS[b] if b < len(BOX_SWITCH_IDS) else "None"
                   for k, b in enumerate(box)},
                "Zones": zones,
                "Middle_Points": middle,
            }
        )
    return pd.DataFrame(rows)


def unpack_bank_enter_settings(data: bytes) -> pd.DataFrame:
    """Commands sent when each bank is entered, one row per bank."""
    columns = ["Bank_Number"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    rows = []
    for bank in range(NUM_BANKS):
        row = {"Bank_Number": str(bank)}
        for slot_index, slot in enumerate(SLOT_NAMES):
            offset = BANK_ENTER_OFFSET + bank * BUTTON_STRIDE + slot_index * CMD_SIZE
            cmd = unpack_command(data[offset : offset + CMD_SIZE])
            for f in CMD_FIELDS:
                row[f"{slot}_{f}"] = cmd[f]
            row[f"{slot}_KeyMode_(Key)"] = cmd["KeyMode_(Key)"]
        rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def unpack_bank_switch_settings(data: bytes) -> pd.DataFrame:
    """Command lists for the Bank Down/Up switches, short and long press, with
    the label of each switch on its short press row (firmware 1.08) when the
    second extension area of a full image holds one."""
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    labels = ext[EXT2_BANK_SWITCH_LABELS_OFFSET:] if ext.startswith(EXT2_MARKER) else b""
    columns = ["Switch", "Press", "Label", "Momentary_Hold"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    rows = []
    for i, (switch, press) in enumerate(BANK_SWITCH_LISTS):
        row = {"Switch": switch, "Press": press, "Label": "", "Momentary_Hold": ""}
        if press == "Short":
            at = BANK_SWITCH_LABELED.index(switch) * LABEL_LEN
            row["Label"] = _ascii(labels[at:at + LABEL_LEN])
            # Momentary when held (firmware 1.42): a cleared bit after the labels
            hold = labels[2 * LABEL_LEN] if len(labels) > 2 * LABEL_LEN else 0xFF
            row["Momentary_Hold"] = "N" if hold & (1 << BANK_SWITCH_LABELED.index(switch)) else "Y"
        for slot_index, slot in enumerate(SLOT_NAMES):
            offset = BANK_SWITCH_OFFSET + i * BUTTON_STRIDE + slot_index * CMD_SIZE
            cmd = unpack_command(data[offset : offset + CMD_SIZE])
            for f in CMD_FIELDS:
                row[f"{slot}_{f}"] = cmd[f]
            row[f"{slot}_KeyMode_(Key)"] = cmd["KeyMode_(Key)"]
        rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def _setlist_banks(raw: bytes) -> list:
    """A stored setlist's banks; it ends at the first invalid entry."""
    banks = []
    for bank in raw[:SETLIST_MAX]:
        if bank >= NUM_BANKS:
            break
        banks.append(bank)
    return banks


def unpack_setlist(data: bytes) -> pd.DataFrame:
    """Bank numbers in setlist order: the first setlist, from the slot, and
    when `data` goes on to the second extension area the other three and the
    names (firmware 1.33)."""
    lists = {1: ("", _setlist_banks(bytes(data[SETLIST_OFFSET:SETLIST_OFFSET + SETLIST_MAX])))}
    ext = bytes(data[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    if ext.startswith(EXT2_MARKER) and len(ext) >= EXT2_ON_LABELS_OFFSET:
        for n in range(1, SETLIST_COUNT + 1):
            name = ext[EXT2_SETLIST_NAMES_OFFSET + (n - 1) * SETLIST_NAME_LEN:][:SETLIST_NAME_LEN]
            name = "" if name == b"\xff" * SETLIST_NAME_LEN else name.decode("ascii", "replace").rstrip()
            banks = lists[1][1] if n == 1 else _setlist_banks(ext[EXT2_SETLISTS_OFFSET + (n - 2) * SETLIST_MAX:])
            lists[n] = (name, banks)
    return setlist_frame(lists)


def unpack_combos(data: bytes) -> pd.DataFrame:
    """The two switch combinations; unused and invalid entries are left out."""
    rows = []
    data = bytes(data).ljust(CONFIG_SIZE, b"\xff")
    for i in range(COMBO_COUNT):
        pair, scope, bank, target = data[COMBOS_OFFSET + i * COMBO_STRIDE :][:COMBO_STRIDE]
        a, b = pair & 0x0F, pair >> 4
        if pair == 0xFF or a >= len(BUTTON_IDS) or b >= len(BUTTON_IDS) or a == b:
            continue
        if scope > NUM_BANKS or bank >= NUM_BANKS:
            continue
        which = (target >> 4) & 0x03
        rows.append({
            "Switches": f"{BUTTON_IDS[a]}+{BUTTON_IDS[b]}",
            "Bank": "All" if scope == 0 else str(scope - 1),
            "Run_Bank": str(bank),
            "Run_Button": BUTTON_IDS[target & 0x07],
            "Run_List": MACRO_LISTS[which] if which < len(MACRO_LISTS) else MACRO_LISTS[0],
        })
    return pd.DataFrame(rows, columns=COMBO_COLUMNS)


def unpack_midi_map(image: bytes) -> pd.DataFrame:
    """The MIDI map of a slot's full image, empty when its second extension
    area was never written; unused and invalid entries are left out."""
    rows = []
    ext = bytes(image[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    if not ext.startswith(EXT2_MARKER):
        return pd.DataFrame(rows, columns=MIDI_MAP_COLUMNS)
    in_names = {v: k for k, v in MIDI_MAP_TYPES.items()}
    out_names = {v: k for k, v in MIDI_MAP_OUT_TYPES.items()}
    number = lambda v, blank: blank if v == 0xFF else str(v)
    for i in range(MIDI_MAP_COUNT):
        e = ext[EXT2_MAP_OFFSET + i * MIDI_MAP_STRIDE :][:MIDI_MAP_STRIDE]
        if len(e) < MIDI_MAP_STRIDE or e[0] not in in_names or e[5] not in out_names:
            continue
        row = dict.fromkeys(MIDI_MAP_COLUMNS, "")
        row.update({
            "In_Type": in_names[e[0]],
            "In_Channel": str(e[1]) if 1 <= e[1] <= 16 else "Any",
            "In_Number": number(e[2], "Any"),
            "In_Min": str(e[3]), "In_Max": str(e[4]),
            "Out_Type": out_names[e[5]],
            "Keep": "Y" if e[10] == 1 else "N",
        })
        if row["In_Type"] not in ("Note", "CC", "PC"):
            row["In_Number"] = ""
        if row["Out_Type"] == MIDI_MAP_RUN:
            which = (e[7] >> 4) & 0x03
            row.update({
                "Run_Bank": str(e[6]) if e[6] < NUM_BANKS else "0",
                "Run_Button": BUTTON_IDS[e[7] & 0x07],
                "Run_List": MACRO_LISTS[which] if which < len(MACRO_LISTS) else MACRO_LISTS[0],
            })
        else:
            row.update({
                "Out_Channel": str(e[6]) if 1 <= e[6] <= 16 else "Same",
                "Out_Number": number(e[7], "Same"),
                "Out_Min": number(e[8], ""), "Out_Max": number(e[9], ""),
            })
        rows.append(row)
    return pd.DataFrame(rows, columns=MIDI_MAP_COLUMNS)


def unpack_preset_names(image: bytes) -> pd.DataFrame:
    """The preset names of a slot's full image (firmware 1.20), one row per
    program with a name; empty when the second extension area has none."""
    rows = []
    ext = bytes(image[EXT2_OFFSET:EXT2_OFFSET + EXT2_SIZE])
    if ext.startswith(EXT2_MARKER):
        names = ext[EXT2_PRESET_NAMES_OFFSET:]
        for p in range(PRESET_NAME_COUNT):
            raw = names[p * PRESET_NAME_LEN:(p + 1) * PRESET_NAME_LEN]
            name = "".join(chr(b) if 0x20 <= b <= 0x7E else " " for b in raw).rstrip()
            if name.strip():
                rows.append({"Program": str(p), "Name": name})
    return pd.DataFrame(rows, columns=PRESET_NAME_COLUMNS)


def unpack_sysex_strings(data: bytes) -> pd.DataFrame:
    """The stored SysEx payloads, as space separated hex bytes."""
    rows = []
    for i in range(SYSEX_STRING_COUNT):
        entry = data[SYSEX_OFFSET + i * SYSEX_STRING_STRIDE :][:SYSEX_STRING_STRIDE]
        length = entry[0]
        payload = "" if length == 0 or length > SYSEX_STRING_MAX else sysex_text(entry[1 : 1 + length])
        rows.append({"Index": str(i), "Bytes": payload})
    return pd.DataFrame(rows)


def unpack_config(data: bytes):
    """Return the six configuration frames plus the SysEx string table."""
    if len(data) < CYCLE_LABELS_OFFSET:
        raise ValueError(
            f"Settings dump is {len(data)} bytes, expected at least {CONFIG_SIZE}"
        )
    # A dump saved by tools older than 0.38 stops before the cycle labels
    if len(data) < CONFIG_SIZE:
        data = bytes(data) + b"\xff" * (CONFIG_SIZE - len(data))
    return (
        unpack_global_settings(data),
        unpack_bank_strings(data),
        unpack_button_settings(data),
        unpack_long_press_settings(data),
        unpack_expression_settings(data),
        unpack_bank_enter_settings(data),
        unpack_sysex_strings(data),
        unpack_bank_switch_settings(data),
        unpack_setlist(data),
    )


def unpack_sections(data: bytes, image: bytes) -> dict:
    """Every section of a slot read with slotIO.read_image, by its CSV name: the
    configuration proper, and the same followed by the extension areas it has."""
    (df_global, df_banks, df_buttons, _, df_exp,
     df_enter, df_sysex, _, df_setlist) = unpack_config(image)   # Takeover is in the image
    return {
        "Global_Settings": df_global,
        "Bank_Naming": df_banks,
        "Button_Settings": df_buttons,
        "LongPress_Settings": unpack_long_press_settings(image),
        "DoublePress_Settings": unpack_double_press_settings(image),
        "Expression_Settings": df_exp,
        "BankEnter_Settings": df_enter,
        "SysEx_Strings": df_sysex,
        "BankSwitch_Settings": unpack_bank_switch_settings(image),   # its labels are in the image
        "Setlist": df_setlist,
        "BankExpression_Settings": unpack_bank_expression_settings(data),
        "Combo_Settings": unpack_combos(data),
        "MidiMap_Settings": unpack_midi_map(image),
        "Preset_Names": unpack_preset_names(image),
        "PowerOn_Settings": unpack_power_on_settings(image),
    }
