"""What each setting and command field is, for the editors.

The desktop configurator builds its global settings from GLOBAL_GROUPS and
GLOBAL_FIELDS; the web configurator (web/) builds everything from schema(),
as JSON. Plain data, no GUI toolkit: Pyodide runs this module in the browser.

A field is a dict:
  col      the CSV column (for a command, without its "A_" prefix)
  label    what the editor calls it
  kind     int (lo, hi), choice (options), check (Y/N), text (max, display:
           goes on the pedal's display), combo (options, free text allowed),
           and for commands the special modifiers, scene and button_mode
  blank    the choice stored as an empty cell
  default  what a new command starts with
  when     {col: [values]}: shown only while that column holds one of them
"""

import lib.channelPorts as channelPorts
from lib.cmdBinaryPacker import (
    BUTTON_ACTIONS, BUTTON_STATE_ACTIONS, BUTTON_STATE_MAX, CHAN_OUTPUTS, EXP_TARGETS, HID_SPECIAL_KEYS, IF_BUTTONS, IF_BANK_TESTS, IF_BUTTON_TESTS,
    IF_PROGRAM_NAMES, IF_TESTS, IF_VALUE_TESTS, FROM_MODES, LFO_DIVISIONS, LFO_SHAPES, LISTEN_LOOKS, MACRO_LISTS, MEDIA_KEYS,
    MMC_COMMANDS, MMC_LOCATE_MAX, NRPN_KINDS, NRPN_MAX, OFF_FIELD, RAMP_MAX_MS, SCENE_BUTTONS, SCENE_MODES,
    SETTING_CONFIGURED_NAME, SETTING_KINDS, SETTING_STATES, TIMER_MODES,
    SONG_MODES, SONG_POSITION_MAX, SYSEX_MODES, VAR_COUNT, VAR_DEFAULT_TOP, VAR_MODES, VAR_RANDOM, VAR_TEMPO, VAR_TEMPO_FROM, VAR_TEMPO_TO, VAR_USE, VAR_USE_INTO, VAR_USE_PLACES, VAR_USE_ZERO, WAIT_BAR_MAX, TEMPO_EXP_MIN, TEMPO_EXP_MAX,
)
from lib.configPacker import (
    BUTTON_IDS, COMBO_COLUMNS, COMBO_COUNT, MIDI_MAP_COLUMNS, MIDI_MAP_COUNT, MIDI_MAP_OUT_TYPES,
    MIDI_MAP_TYPES, NUM_BANKS, EXP_OUTPUT_CHOICES, PRESET_NAME_COLUMNS, SETLIST_MAX, SYSEX_STRING_COUNT,
)
from lib.flashLayout import LABEL_SOURCES, PRESET_NAME_COUNT, PRESET_NAME_LEN, SETLIST_COUNT, SETLIST_NAME_LEN

CHANNELS = [str(i) for i in range(1, 17)]
BANKS = [str(b) for b in range(NUM_BANKS)]
LED_MODES = ["Normal", "Reverse", "AlwaysOn"]
BUTTON_GROUPS = ["None", "1", "2", "3", "4"]
BANK_SWITCH_MODES = ["Bank", "Bank+MIDI", "MIDI only", "Page", "Page+MIDI"]
NO_COMMAND = "(none)"
THIS_BANK = "This bank"
COMMAND_TYPES = [NO_COMMAND, "PC", "PCInc", "CC", "Note", "PB", "CCInc", "Key", "Media", "Bank",
                 "SysEx", "Tap", "Start", "Stop", "MMC", "Song", "Panic", "Scene", "Wait", "Ramp",
                 "LFO", "Seq", "Exp", "Chan", "Value", "If", "Macro", "Button", "Listen", "NRPN",
                 "Pressure", "Setting", "Timer"]
# Cycle splits a button's short press list into states, so only that list offers it
SHORT_COMMAND_TYPES = COMMAND_TYPES + ["Cycle"]
# Leave splits a bank's enter list into the commands on entering and on leaving
ENTER_COMMAND_TYPES = COMMAND_TYPES + ["Leave"]
TAP_MODES = ["Tap", "Clock", "Set", "Up", "Down", "Up Repeat", "Down Repeat", "Record", "Playback", "Erase",
             "Out", "Save", "Scale"]
WAIT_MODES = ["Time", "Beat", "Bar", "Count"]
CCINC_DIRECTIONS = ["Up", "Down", "Up Repeat", "Down Repeat"]
# PCInc's Back: the program before the last one on the channel (firmware 1.48)
PCINC_DIRECTIONS = CCINC_DIRECTIONS + ["Back"]
BANK_MODES = ["GoTo", "Up", "Down", "Config", "NextConfig", "Page", "PageHold", "Back", "Reveal", "Direct", "Lock", "GigView",
              "Setlist"]
SETLIST_CHOICES = ["1", "2", "3", "4", "Next"]
CONFIG_SLOT_NAMES = ["1", "2", "3", "4"]
KEY_MODES = ["Normal", "Down", "Up"]
KEY_NAMES = (
    [chr(c) for c in range(ord("a"), ord("z") + 1)]
    + [str(d) for d in range(10)]
    + [k for k in HID_SPECIAL_KEYS if k != "escape"]
)
MODIFIERS = [("Ctrl", 1), ("Shift", 2), ("Alt", 4), ("Cmd", 8)]
SLOTS = [chr(ord("A") + i) for i in range(10)]

# Per-slot CSV columns (without the "A_" prefix)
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
    "KeyMode_(Key)",
    OFF_FIELD,
]

# Global settings, grouped by what they are about: (CSV label, name, hint)
GLOBAL_GROUPS = [
    ("Configuration", [
        ("ConfigName", "Configuration name", "shown on the display at boot, 16 characters"),
        ("Boot_Banner", "Banner at power on", "the pedal's Banner Text or this name, then the version, cross the display; any switch skips it"),
        ("Gig_View", "Gig view", "the song's name and info line in large letters in place of the labels; a press shows the labels for 3 s"),
        ("MIDI_Monitor", "MIDI monitor", "Mark: a mark in the display's corner as MIDI comes in over USB; In: and the last message received, for 2 s; All: received or sent"),
        ("MIDI_Channel", "MIDI channel", "used by the expression pedals"),
        ("Global_Channel", "Global channel", "every command goes out on it, whatever channel it carries"),
        ("Exp1_CC", "Expression pedal 1 CC", "1-127"),
        ("Exp2_CC", "Expression pedal 2 CC", "1-127"),
    ]),
    ("Presses", [
        ("Long_Press_ms", "Long press after", "ms held, 100-2500"),
        ("Double_Press_ms", "Double press within", "ms between presses, 100-1000"),
        ("Combo_ms", "Two switches together within", "ms between them, 20-250, see the Combos tab"),
        ("Remember_State", "Remember state", "come back in the last bank with every toggle as it was"),
        ("Edit_Lock", "Lock on-pedal editing", "the two bank switches held together no longer open the editor"),
    ]),
    ("LEDs", [
        ("LED_Brightness", "Brightness", "% for a lit LED, 1-100"),
        ("LED_Rest_Brightness", "Brightness at rest", "% for LEDs lit at rest by Reverse and AlwaysOn"),
        ("Bank_Up_LED_Mode", "Bank Up LED", ""),
        ("Bank_Down_LED_Mode", "Bank Down LED", ""),
        ("LED_Feedback", "Follow the computer", "CC and notes from USB light the toggles that send them"),
        ("Link_Toggles", "Link toggles", "toggles sending the same CC or note share their state, in every bank"),
    ]),
    ("Banks", [
        ("Bank_Switch_Mode", "Bank switches", "what Bank Up / Down do, see the Bank Switch tab"),
        ("Bank_Jump_Step", "Long press jumps", "0–31 banks. Set to 0 to disable the jump."),
        ("Bank_Preview", "Preview banks", "seconds a bank shown by Bank Up / Down waits for a button to confirm it, 0 = off"),
        ("Setlist_Mode", "Follow the setlist", "Bank Up / Down use the order in the Setlist tab"),
        ("Setlist_Display", "… and show the place", "the info line shows the song's place and the next one, 3/12>INTR"),
        ("Bank_Change_Mode", "Change bank from MIDI", "an incoming PC or CC selects the bank; Song PC / Song CC, the song at that place in the setlist"),
        ("Bank_Change_Channel", "… listening on channel", ""),
        ("Bank_Change_CC", "… with CC number", "when the mode is CC or Song CC"),
        ("Global_Bank", "Global buttons bank", "the bank the buttons marked Global take everything from"),
    ]),
    ("USB MIDI", [
        ("USB_MIDI_Thru", "USB to DIN thru", "forward notes, CC, PC and other devices' SysEx"),
        ("RealTime_Passthrough", "Clock and transport thru", "forward Clock, Start, Continue and Stop"),
        ("USB_Ports", "USB MIDI ports", "3 = the pedal, the DIN output, and the pedal again for a second program; from the next start"),
        ("Skip_Same_PC", "Don't resend the same PC", "a PC the device is already on, bank included, is not sent again, so its preset does not reload; a PC with Force always is"),
        ("Clock_Follow", "Follow the host's clock", "adopt the tempo of MIDI clock from USB"),
        ("Beat_Counter", "Bar and beat on the display", "beats in a bar, shown while a clock runs; Off = not shown"),
        ("Clock_Output", "Clock goes to", "where the pedal's clock, and its Start and Stop, go out"),
        ("Clock_Burst", "Clock only for", "beats of clock after a Start or a tempo change, then quiet, for a delay that wobbles under a steady clock; 0 = all along"),
        ("Clock_Off_Banks", "No clock in banks", "banks the clock does not go out in, as 3 5-7"),
        ("Remote_Mode", "Press from the computer", "CC or notes from USB press the switches"),
        ("Remote_Channel", "… listening on channel", ""),
        ("Remote_First", "… from number", "1 2 3 4 A B C D, Bank Down, Bank Up take ten in a row"),
        ("Kemper_Mode", "Talk to a Kemper", "the rig name on the display, the modules on the LEDs and its tuner on the screen"),
        ("GT1000_Mode", "Talk to a GT-1000", "the patch name on the display, and the effects its ASSIGNs switch by CC on the LEDs"),
    ]),
    ("Power", [
        ("Sleep_After_Min", "Sleep after", "idle minutes before the display and LEDs go out, 0 = never"),
        ("Silent_Wake", "Silent wake", "asleep, a press only wakes the pedal and sends nothing"),
        ("Power_On_Resend", "Send again at power on", "the bank's enter list, and the lists of the toggles that are on, so the gear matches the LEDs"),
        ("Power_On_Delay_ms", "Power on messages after", "milliseconds the pedal waits before its power on list and what it sends again, so slower gear has finished booting; rounded to tenths of a second"),
    ]),
]


def _int(lo, hi, **kw):
    return {"kind": "int", "lo": lo, "hi": hi, **kw}


def _choice(options, **kw):
    return {"kind": "choice", "options": list(options), **kw}


CHECK = {"kind": "check"}

# The editor of each global setting; a label not here is free text
GLOBAL_FIELDS = {
    "MIDI_Channel": _choice(CHANNELS),
    **{label: CHECK for label in ("RealTime_Passthrough", "USB_MIDI_Thru", "Remember_State",
                                  "Setlist_Mode", "Setlist_Display", "Clock_Follow", "LED_Feedback", "Link_Toggles",
                                  "Edit_Lock", "Gig_View", "Silent_Wake", "Kemper_Mode", "GT1000_Mode", "Skip_Same_PC")},
    "Bank_Up_LED_Mode": _choice(LED_MODES),
    "Bank_Down_LED_Mode": _choice(LED_MODES),
    "Exp1_CC": _int(1, 127),
    "Exp2_CC": _int(1, 127),
    "Bank_Change_CC": _int(0, 127),
    "Long_Press_ms": _int(100, 2500),
    "Double_Press_ms": _int(100, 1000),
    "Combo_ms": _int(20, 250),
    "USB_Ports": _choice(["1", "3"]),
    "Beat_Counter": _choice(["Off"] + [str(n) for n in range(1, 16)]),
    "Clock_Output": _choice(["Both", "USB", "DIN"]),
    "Clock_Burst": _int(0, 32),
    "Boot_Banner": _choice(["Off", "Slow", "Normal", "Fast"]),
    "MIDI_Monitor": _choice(["Off", "Mark", "In", "All"]),
    "LED_Brightness": _int(1, 100),
    "LED_Rest_Brightness": _int(1, 100),
    "Bank_Preview": _int(0, 60),
    "Bank_Jump_Step": _int(0, 31),
    "Bank_Change_Mode": _choice(["Off", "PC", "CC", "Song PC", "Song CC"]),
    "Bank_Switch_Mode": _choice(BANK_SWITCH_MODES),
    "Sleep_After_Min": _int(0, 60),
    "Power_On_Resend": _choice(["Off", "Bank", "Bank+Toggles"]),
    "Power_On_Delay_ms": _int(0, 25000),
    "Remote_Mode": _choice(["Off", "CC", "Note"]),
    "Remote_First": _int(0, 118),
    "Global_Channel": _choice(["Off"] + CHANNELS),
    "Global_Bank": _choice(["Off"] + BANKS),
    "Bank_Change_Channel": _choice(["Any"] + CHANNELS),
    "Remote_Channel": _choice(["Any"] + CHANNELS),
    "ConfigName": {"kind": "text", "max": 16, "display": True},
}

# A button's own settings, besides its command lists
BUTTON_FIELDS = [
    {"col": "Label", "label": "Label", "kind": "text", "max": 4, "display": True},
    {"col": "On_Label", "label": "Label when on", "kind": "text", "max": 4, "display": True},
    {"col": "On_Label_Source", "label": "Label source", **_choice(LABEL_SOURCES, blank=LABEL_SOURCES[0])},
    {"col": "Light_Mode", "label": "LED", **_choice(LED_MODES)},
    {"col": "Group", "label": "Exclusive group", **_choice(BUTTON_GROUPS, blank="None")},
    {"col": "Momentary_Hold", "label": "Momentary when held", "kind": "check", "off": ""},
    {"col": "Off_After_Hold", "label": "Send Off only after a hold", "kind": "check", "off": ""},
    {"col": "Tempo_Flash", "label": "Flash at the tempo", "kind": "check", "off": ""},
    {"col": "Global", "label": "Global", "kind": "check", "off": ""},
    {"col": "Reset_On_Bank", "label": "Reset on bank change", "kind": "check", "off": ""},
    {"col": "Instant_Press", "label": "Press at once", "kind": "check", "off": ""},
    {"col": "Reload_When_Lit", "label": "Reload when lit", "kind": "check", "off": ""},
]

CH = "Channel_(PC/CC/Note/PB)"
NUM = "Number_(PC/CC/Note)"
ON = "OnValue_(CC/PB)"
OFF = "OffValue_(CC)"
BS = "BankSelect_(PC)"
BSH = "BankSelectHighByte_(PC)"
TOG = "Toggle_(CC/PB/Note)"
VEL = "Velocity_(Note)"
DUR = "Duration_(Note/PB)"
MODE = "KeyMode_(Key)"


def _f(col, label, spec, **kw):
    return {"col": col, "label": label, **spec, **kw}


def _channel():
    return _f(CH, "Ch", _choice(CHANNELS))


def _toggle(label="Toggle"):
    return _f(TOG, label, CHECK)


def _when(col, *values):
    return {"when": {col: list(values)}}


# The fields each command type shows, as the desktop configurator's command
# editor has them; hint says what the command does, or hints by the value of
# hint_by. Start, Stop, Panic and (none) have none. An empty field with a
# default takes it; start is only what a new command begins with, where empty is
# 0: a note with no velocity sounds as nothing.
COMMAND_SPECS = {
    "PC": {"fields": [_channel(), _f(NUM, "Program", _int(0, 127)),
                      _f(BS, "BankSel", _int(0, 16383)), _f(BSH, "Send bank MSB", CHECK),
                      _f(MODE, "Force", CHECK)],
           "hint": "Force: sent even when Skip_Same_PC would drop it, to reload the preset"},
    "CC": {"fields": [_channel(), _f(NUM, "CC#", _int(0, 127)), _f(ON, "On", _int(0, 127), start="127"),
                      _f(OFF, "Off", _int(0, 127)), _toggle(), _f(MODE, "Random", CHECK, off="")],
           "hint": "Random: a value from Off (0 when empty) to On each time it goes on (firmware 1.56)"},
    "Pressure": {"fields": [_channel(), _f(ON, "On", _int(0, 127), start="127"), _f(OFF, "Off", _int(0, 127)),
                            _toggle()],
                 "hint": "Channel Pressure"},
    "NRPN": {"fields": [_f(MODE, "Kind", _choice(NRPN_KINDS, blank=NRPN_KINDS[0])),
                        _f(NUM, "Param", _int(0, NRPN_MAX))],
             "hint": "the CC below sends its values to this parameter"},
    "Note": {"fields": [_channel(), _f(NUM, "Note", _int(0, 127)), _f(VEL, "Vel", _int(0, 127), start="100"),
                        _f(DUR, "Dur", _int(0, 127)), _toggle()],
             "hint": "Dur: how long it sounds, in steps of 10 ms (50 is half a second); empty: while held"},
    "PB": {"fields": [_channel(), _f(ON, "Bend", _int(-8192, 8191)), _f(DUR, "Dur", _int(0, 127)),
                      _toggle()]},
    "Key": {"fields": [_f(NUM, "Modifiers", {"kind": "modifiers",
                                             "options": [[n, b] for n, b in MODIFIERS]}),
                       _f(ON, "Key", {"kind": "combo", "options": KEY_NAMES}),
                       _f(MODE, "Mode", _choice(KEY_MODES)), _f(DUR, "Dur", _int(0, 127)),
                       _toggle("Hold")]},
    "CCInc": {"fields": [_channel(), _f(NUM, "CC#", _int(0, 127)),
                         _f(MODE, "Dir", _choice(CCINC_DIRECTIONS)),
                         _f(OFF, "Step", _int(1, 127)), _f(ON, "Start", _int(0, 127)),
                         _toggle("Wrap")]},
    "PCInc": {"fields": [_channel(), _f(MODE, "Dir", _choice(PCINC_DIRECTIONS)),
                         _f(OFF, "Step", _int(1, 127), **_when(MODE, *CCINC_DIRECTIONS)),
                         _f(NUM, "Last", _int(0, 127), default="127", **_when(MODE, *CCINC_DIRECTIONS)),
                         _f(TOG, "Wrap", CHECK, **_when(MODE, *CCINC_DIRECTIONS))],
              "hint_by": MODE,
              "hints": {"Back": "the preset the channel was on before; pressed again, forward again"}},
    "Tap": {"fields": [_f(MODE, "Action", _choice(TAP_MODES)),
                       _f(ON, "BPM", _int(30, 300), default="120", **_when(MODE, "Set")),
                       _f(ON, "Taps", _int(0, 127), default="4", **_when(MODE, "Out")),
                       _f(NUM, "Every", _choice(LFO_DIVISIONS), default="1/4", **_when(MODE, "Out")),
                       _f(ON, "Percent", _int(10, 400), default="200", **_when(MODE, "Scale")),
                       _f(TOG, "Toggle", CHECK, default="Y", **_when(MODE, "Scale")),
                       _f(OFF, "Step", _int(1, 127), default="1",
                          **_when(MODE, "Up", "Down", "Up Repeat", "Down Repeat"))],
            "hint_by": MODE,
            "hints": {"Tap": "Tap sets the tempo, Clock starts/stops the MIDI clock",
                      "Clock": "Tap sets the tempo, Clock starts/stops the MIDI clock",
                      "Record": "records this bank's presses from the next beat on, until pressed again "
                                "or the clock stops; they play back on their beats whenever the clock runs here",
                      "Playback": "switches playing back recorded presses off and on",
                      "Erase": "drops this bank's recorded presses",
                      "Out": "sends the CC below Taps times, every beat or note division, and again after each "
                             "change of tempo, until the bank changes (0: all the time), for a device with a tap "
                             "CC; Every other than 1/4 needs firmware 1.59",
                      "Save": "keeps the tempo for next time: writes it into this bank's enter list, in its "
                              "Tap Set or in an empty command",
                      "Scale": "sets the tempo to Percent of itself: 200 doubles it, 50 halves it; "
                               "as a toggle the next press puts it back (firmware 1.58)"}},
    "SysEx": {"fields": [_f(MODE, "Mode", _choice(SYSEX_MODES, blank=SYSEX_MODES[0])),
                         _f(NUM, "String", _choice([str(i) for i in range(SYSEX_STRING_COUNT)])),
                         _f(ON, "Value", _int(0, 127), **_when(MODE, "", "Send"))],
              "hint_by": MODE,
              "hints": {"": "edit the bytes in SysEx strings; Value goes where the string has VV",
                        "Send": "edit the bytes in SysEx strings; Value goes where the string has VV",
                        "Value": "the CC or CCInc below sends its values through this string, where it has VV"}},
    "Bank": {"fields": [_f(MODE, "Action", _choice(BANK_MODES)),
                        _f(ON, "Bank", _choice(BANKS), **_when(MODE, "GoTo", "Page", "PageHold")),
                        _f(ON, "Slot", _choice(CONFIG_SLOT_NAMES), default="1", **_when(MODE, "Config")),
                        _f(ON, "Banks", _int(1, 31), default="8", **_when(MODE, "Up", "Down")),
                        _f(ON, "Setlist", _choice(SETLIST_CHOICES), default="1", **_when(MODE, "Setlist"))],
             "hint_by": MODE,
             "hints": {"NextConfig": "next slot holding a configuration",
                       "PageHold": "this bank as a page only while held; let go, back (firmware 1.49)",
                       "Back": "the bank you came from",
                       "Reveal": "while held, the buttons show their long press labels",
                       "Direct": "two presses choose any bank: its group of eight, then the bank",
                       "Lock": "locks every switch but those holding a Lock, which unlocks; best in a combination",
                       "GigView": "the song's name in large letters in place of the labels, or the labels back",
                       "Setlist": "follow this setlist from its first song; Next, the next one with songs"}},
    "MMC": {"fields": [_f(MODE, "Action", _choice(MMC_COMMANDS), default="Play"),
                       _f(ON, "At (s)", _int(0, MMC_LOCATE_MAX), default="0", **_when(MODE, "Locate"))],
            "hint": "MIDI Machine Control, to every device"},
    "Song": {"fields": [_f(MODE, "Send", _choice(SONG_MODES), default="Select"),
                        _f(ON, "Song", _int(0, 127), default="0", **_when(MODE, "Select")),
                        _f(ON, "Beat", _int(0, SONG_POSITION_MAX), default="0", **_when(MODE, "Position"))],
             "hint_by": MODE,
             "hints": {"Select": "song number", "Position": "sixteenth notes from the start"}},
    "Media": {"fields": [_f(ON, "Key", _choice(MEDIA_KEYS)), _f(DUR, "Dur", _int(0, 127)),
                         _toggle("Hold")]},
    "Scene": {"fields": [_f(MODE, "Do", _choice(SCENE_MODES, blank=SCENE_MODES[0])),
                         _f(ON, "Buttons", {"kind": "scene", "options": list(SCENE_BUTTONS)},
                            **_when(MODE, SCENE_MODES[0])),
                         _f(NUM, "Button", _choice(SCENE_BUTTONS), default="1",
                            **_when(MODE, *SCENE_MODES[1:]))],
              "hint_by": MODE,
              "hints": {m: "the toggles now go into its first scene"
                        for m in SCENE_MODES[1:]}},
    "Wait": {"fields": [_f(MODE, "Wait", _choice(WAIT_MODES, blank="Time")),
                        _f(DUR, "ms", _int(0, 2550), **_when(MODE, "Time")),
                        _f(NUM, "Beats", _int(1, WAIT_BAR_MAX), default="4", **_when(MODE, "Bar", "Count"))],
             "hint_by": MODE,
             "hints": {"Time": "pauses the commands below it, in steps of 10 ms",
                       "Beat": "the commands below wait for the next beat",
                       "Bar": "the commands below wait for the next bar",
                       "Count": "a count-in: a whole bar at least, counted down on the display"}},
    "Cycle": {"fields": [_f(ON, "Label", {"kind": "text", "max": 4, "display": True})],
              "hint": "the commands below are the next state; empty = the button's label"},
    "Leave": {"fields": [], "hint": "the commands below are sent on leaving the bank instead"},
    "Chan": {"fields": [_f(CH, "Channels", {"kind": "text", "max": 47}),
                        _f(MODE, "Output", _choice(CHAN_OUTPUTS, blank="Both"))],
             "hint": "\"1 2 3\" or \"1-3\"; empty: its own"},
    "Ramp": {"fields": [_f(DUR, "ms", _int(0, RAMP_MAX_MS)),
                        _f(OFF, "From", _choice(FROM_MODES, blank=FROM_MODES[0]))],
             "hint": "the CC right below walks to its value over this time; From Current: "
                     "from the last value sent, as a pedal left it (firmware 1.65)"},
    "LFO": {"fields": [_f(ON, "Every", _choice(LFO_DIVISIONS), default="1/4"),
                       _f(MODE, "Shape", _choice(LFO_SHAPES), default="Sine"),
                       _f(OFF, "From", _choice(FROM_MODES, blank=FROM_MODES[0]))],
            "hint": "the CC right below swings between Off and On, locked to the tempo; From Current: "
                    "gliding in from the last value sent, as a pedal left it (firmware 1.65)"},
    "Seq": {"fields": [_f(ON, "Steps", {"kind": "text", "max": 15}),
                       _f(MODE, "Every", _choice(LFO_DIVISIONS), default="1/8")],
            "hint": "two steps, \"100 -\"; one Seq after another makes a longer sequence"},
    "Value": {"fields": [_f(NUM, "Value", _choice([str(i) for i in range(1, VAR_COUNT + 1)]), default="1",
                            **_when(MODE, "", *[m for m in VAR_MODES if m != VAR_MODES[VAR_USE]])),
                         _f(NUM, "Value", _choice([str(i) for i in range(1, VAR_COUNT + 1)] + VAR_USE_PLACES),
                            default="1", **_when(MODE, VAR_MODES[VAR_USE])),
                         _f(MODE, "Do", _choice(VAR_MODES)),
                         _f(ON, "By", _int(0, 127), **_when(MODE, "", *VAR_MODES[:VAR_USE])),
                         _f(OFF, "Top", _int(0, 127), default=str(VAR_DEFAULT_TOP),
                            **_when(MODE, "", *VAR_MODES[:VAR_USE])),
                         _f(ON, "Plus", _int(-VAR_USE_ZERO, VAR_USE_ZERO - 1), default="0",
                            **_when(MODE, VAR_MODES[VAR_USE])),
                         _f(OFF, "Into", _choice(VAR_USE_INTO), default=VAR_USE_INTO[0],
                            **_when(MODE, VAR_MODES[VAR_USE])),
                         _f(ON, "From", _int(0, 127), default="0", **_when(MODE, VAR_MODES[VAR_RANDOM])),
                         _f(OFF, "To", _int(0, 127), default=str(VAR_DEFAULT_TOP),
                            **_when(MODE, VAR_MODES[VAR_RANDOM])),
                         _f(ON, "0 at BPM", _int(TEMPO_EXP_MIN, TEMPO_EXP_MAX), default=str(VAR_TEMPO_FROM),
                            **_when(MODE, VAR_MODES[VAR_TEMPO])),
                         _f(OFF, "127 at BPM", _int(TEMPO_EXP_MIN, TEMPO_EXP_MAX), default=str(VAR_TEMPO_TO),
                            **_when(MODE, VAR_MODES[VAR_TEMPO]))],
              "hint_by": MODE,
              "hints": {VAR_MODES[VAR_USE]: "puts the value, plus this, into the command right below: "
                                            "Number is the program, CC or note, Value the On value, "
                                            "velocity or SysEx VV, Off the CC's Off (firmware 1.53). Bank: the number "
                                            "of this bank; Setlist: the song's place, from 1 (firmware 1.63)",
                        VAR_MODES[VAR_RANDOM]: "sets the value to a random one, from and to both included "
                                               "(firmware 1.56)",
                        VAR_MODES[VAR_TEMPO]: "sets the value from the tempo, 0 to 127 between these BPMs, "
                                              "in steps of 2; a Use and a CC below send it (firmware 1.61)"},
              "hint": "the pedal's own values, all zero at power on; past the top it starts again"},
    "If": {"fields": [_f(MODE, "Only if", _choice(IF_TESTS)),
                      _f(NUM, "Button", _choice(IF_BUTTONS), default="1",
                         **_when(MODE, *[IF_TESTS[i] for i in IF_BUTTON_TESTS])),
                      _f(NUM, "Value", _choice([str(i) for i in range(1, VAR_COUNT + 1)]), default="1",
                         **_when(MODE, *[IF_TESTS[i] for i in IF_VALUE_TESTS])),
                      _f(ON, "Is", _int(0, 127), **_when(MODE, *[IF_TESTS[i] for i in IF_VALUE_TESTS])),
                      _f(ON, "Bank", _int(0, 31), **_when(MODE, *[IF_TESTS[i] for i in IF_BANK_TESTS])),
                      _f(CH, "Ch", _choice(CHANNELS), **_when(MODE, *IF_PROGRAM_NAMES)),
                      _f(ON, "Program", _int(0, 127), **_when(MODE, *IF_PROGRAM_NAMES))],
           "hint": "the command right below only goes out then; another If asks for both"},
    "Macro": {"fields": [_f(ON, "Bank", _int(0, 31)),
                         _f(NUM, "Button", _choice(SCENE_BUTTONS), default="1"),
                         _f(MODE, "List", _choice(MACRO_LISTS))],
              "hint": "that button's list is run here, so a sequence used in many banks is stored once"},
    "Button": {"fields": [_f(ON, "Bank", _choice([THIS_BANK] + BANKS, blank=THIS_BANK)),
                          _f(NUM, "Button", _choice(SCENE_BUTTONS), default="1"),
                          _f(MODE, "List / Do", {"kind": "button_mode", "lists": MACRO_LISTS,
                                                 "actions": BUTTON_ACTIONS}),
                          _f(OFF, "State", _int(1, BUTTON_STATE_MAX), **_when(MODE, *BUTTON_STATE_ACTIONS))],
               "hint": "as a foot would; Set sends nothing. Back, Go To, Set To and Reset move a cycle button "
                       "through its states (firmware 1.51)"},
    "Listen": {"fields": [_f(NUM, "CC", _int(0, 127)), _f(ON, "On", _int(0, 127)),
                          _f(OFF, "Off", _int(0, 127)),
                          _f(MODE, "LED", _choice(LISTEN_LOOKS, blank=LISTEN_LOOKS[0]))],
               "hint": "the CC the device reports on; empty: 127/0. LED: how On shows"},
    "Setting": {"fields": [_f(MODE, "Change", _choice(SETTING_KINDS)),
                           _f(ON, "To", _choice(SETTING_STATES), **_when(MODE, *SETTING_KINDS[:3])),
                           _f(ON, "%", {"kind": "combo", "options": ["10", "25", "50", "100", SETTING_CONFIGURED_NAME]},
                              default="25", **_when(MODE, SETTING_KINDS[3])),
                           _f(ON, "Channel", {"kind": "combo", "options": [str(c) for c in range(1, 17)]
                                              + [SETTING_CONFIGURED_NAME]},
                              default="1", **_when(MODE, SETTING_KINDS[4])),
                           _f(ON, "Semitones", {"kind": "combo", "options": ["-12", "12", "0", SETTING_CONFIGURED_NAME]},
                              default="12", **_when(MODE, *SETTING_KINDS[5:])),
                           _toggle()],
                "hint": "live, until power off; Out Off mutes what the pedal sends there. "
                        "A toggle puts the configured way back when off (firmware 1.52). "
                        "Thru Channel and Transpose change what the USB thru passes on (firmware 1.54)"},
    "Timer": {"fields": [_f(MODE, "Do", _choice(TIMER_MODES)),
                         _f(ON, "Min", _int(0, 99), default="5", **_when(MODE, "Countdown")),
                         _f(OFF, "Sec", _int(0, 59), default="0", **_when(MODE, "Countdown"))],
              "hint_by": MODE,
              "hints": {"Stopwatch": "starts it, or stops it where it is; $S in a label or an info line "
                                     "shows it (firmware 1.66)",
                        "Countdown": "starts it, or stops it where it is; at 0:00 the display says TIME UP; $S in "
                                     "a label or an info line shows it (firmware 1.66)",
                        "Reset": "back to its start, stopped; best on a long press (firmware 1.66)"}},
    "Exp": {"fields": [_f(ON, "Pedal", _choice(["1", "2"])), _f(MODE, "To", _choice(EXP_TARGETS)),
                       _f(NUM, "CC#", _int(0, 127), **_when(MODE, "CC")),
                       _f(CH, "Ch", _choice(["Own"] + CHANNELS, blank="Own"), **_when(MODE, "CC")),
                       _f(NUM, "Length", _choice(LFO_DIVISIONS), default="1/1", **_when(MODE, "Loop")),
                       _toggle()],
            "hint_by": MODE,
            "hints": {"Add": "also sends the CC below: Off at the heel, On at the toe",
                      "Wheel": "scrolls as a mouse wheel, faster towards the toe",
                      "Arrows": "scrolls with the arrow keys, faster towards the toe",
                      "Loop": "records the pedal from the next beat, then plays it back in time; "
                              "a toggle stops it when off (firmware 1.55)"},
            "hint": "until the bank changes; a toggle gives it back when off"},
}

# The other sections, edited as tables: the columns each shows, and how
EXPRESSION_FIELDS = [
    {"col": "Min_ADC", "label": "Heel reading", **_int(0, 4095)},
    {"col": "Max_ADC", "label": "Toe reading", **_int(0, 4095)},
    # The readings at a quarter, half and three quarters of the way, as "1200 2000 2900"
    {"col": "Middle_Points", "label": "Readings at \u00bc \u00bd \u00be", "kind": "text", "max": 20},
    {"col": "Curve", "label": "Curve", **_choice(["Linear", "Log", "Exp"])},
    {"col": "Invert", "label": "Invert", **CHECK},
    {"col": "Channel", "label": "Channel", **_choice(["Global"] + CHANNELS)},
    {"col": "Output", "label": "Sends", **_choice(EXP_OUTPUT_CHOICES)},
    # In BPM when it sends Tempo (firmware 1.60): 30 to 284
    {"col": "Out_Min", "label": "Out min", **_int(0, 284)},
    {"col": "Out_Max", "label": "Out max", **_int(0, 284), "default": "127"},
    {"col": "Toe_Button", "label": "Toe taps", **_choice(["None"] + BUTTON_IDS, blank="None")},
    {"col": "Toe_Level", "label": "\u2026 above", **_int(1, 127), "default": "120"},
    {"col": "Heel_Button", "label": "Heel taps", **_choice(["None"] + BUTTON_IDS, blank="None")},
    {"col": "Heel_Level", "label": "\u2026 below", **_int(0, 127), "default": "7"},
    {"col": "Auto_Button", "label": "Auto-engage", **_choice(["None"] + BUTTON_IDS, blank="None")},
    {"col": "Auto_Off_ms", "label": "\u2026 off after ms", **_int(10, 2540), "default": "500"},
    {"col": "Send_On_Bank", "label": "Send on entering a bank", **CHECK},
    {"col": "Takeover", "label": "Takes a CC over", **_choice(["Jump", "CatchUp", "Scaled"]), "default": "Jump"},
    {"col": "Display", "label": "Shows it moving", **_choice(["Off", "Number", "Bar", "Bar+Label"]), "default": "Off"},
    # Sends Switches: a box of switches on the jack, see the manual
    {"col": "Box_1", "label": "Box switch 1 holds", **_choice(["None"] + BUTTON_IDS + ["Down", "Up"], blank="None")},
    {"col": "Box_2", "label": "Box switch 2 holds", **_choice(["None"] + BUTTON_IDS + ["Down", "Up"], blank="None")},
    {"col": "Box_3", "label": "Box switch 3 holds", **_choice(["None"] + BUTTON_IDS + ["Down", "Up"], blank="None")},
    # Sends Zones: what entering each zone taps, heel first, as "1 2 3 4"
    {"col": "Zones", "label": "Zones tap", "kind": "text", "max": 31},
]

SECTION_COLUMNS = {
    "SysEx_Strings": [{"col": "Bytes", "label": "Bytes (hex)", "kind": "text", "max": 80}],
    "Setlist": [{"col": "Bank_Number", "label": "Bank", **_choice([""] + BANKS)}],
    "BankExpression_Settings": [
        {"col": f"Exp{p}_{c}", "label": f"Pedal {p} {c}", "kind": "text", "max": 6}
        for p in (1, 2) for c in ("CC", "Channel", "Min", "Max")],
    "Combo_Settings": [
        {"col": "Switches", "label": "Switches", "kind": "text", "max": 7},
        {"col": "Bank", "label": "In bank", "kind": "text", "max": 3},
        {"col": "Run_Bank", "label": "Runs bank", **_int(0, 31)},
        {"col": "Run_Button", "label": "button", **_choice(BUTTON_IDS)},
        {"col": "Run_List", "label": "list", **_choice(MACRO_LISTS)},
    ],
    # Out_* only for a message, Run_* only for a list: "when" as in commands
    "MidiMap_Settings": [
        {"col": "In_Type", "label": "type", **_choice(list(MIDI_MAP_TYPES))},
        {"col": "In_Channel", "label": "ch", **_choice(["Any"] + CHANNELS, blank="Any")},
        {"col": "In_Number", "label": "number", "kind": "text", "max": 3,
         "when": {"In_Type": ["Note", "CC", "PC"]}},
        {"col": "In_Min", "label": "from", **_int(0, 127)},
        {"col": "In_Max", "label": "to", **_int(0, 127)},
        {"col": "Out_Type", "label": "type", **_choice(list(MIDI_MAP_OUT_TYPES))},
        {"col": "Out_Channel", "label": "ch", **_choice(["Same"] + CHANNELS, blank="Same"),
         "when": {"Out_Type": list(MIDI_MAP_TYPES)}},
        {"col": "Out_Number", "label": "number", "kind": "text", "max": 4,
         "when": {"Out_Type": list(MIDI_MAP_TYPES)}},
        {"col": "Out_Min", "label": "from", **_int(0, 127), "when": {"Out_Type": list(MIDI_MAP_TYPES)}},
        {"col": "Out_Max", "label": "to", **_int(0, 127), "when": {"Out_Type": list(MIDI_MAP_TYPES)}},
        {"col": "Run_Bank", "label": "bank", **_int(0, 31), "when": {"Out_Type": ["Run"]}},
        {"col": "Run_Button", "label": "button", **_choice(BUTTON_IDS), "when": {"Out_Type": ["Run"]}},
        {"col": "Run_List", "label": "list", **_choice(MACRO_LISTS), "when": {"Out_Type": ["Run"]}},
        {"col": "Keep", "label": "Also as it came", **CHECK},
    ],
}


def schema() -> dict:
    """Everything the web editor needs, as plain JSON data."""
    return {
        "numBanks": NUM_BANKS,
        "buttonIds": BUTTON_IDS,
        "slots": SLOTS,
        "cmdFields": CMD_FIELDS,
        "noCommand": NO_COMMAND,
        "commandTypes": COMMAND_TYPES,
        "shortCommandTypes": SHORT_COMMAND_TYPES,
        "enterCommandTypes": ENTER_COMMAND_TYPES,
        "commandSpecs": COMMAND_SPECS,
        "globalGroups": [[g, [list(item) for item in items]] for g, items in GLOBAL_GROUPS],
        "globalFields": GLOBAL_FIELDS,
        "buttonFields": BUTTON_FIELDS,
        "expressionFields": EXPRESSION_FIELDS,
        "sectionColumns": SECTION_COLUMNS,
        "setlistMax": SETLIST_MAX,
        "setlistCount": SETLIST_COUNT,
        "setlistNameLen": SETLIST_NAME_LEN,
        "comboCount": COMBO_COUNT,
        "comboColumns": COMBO_COLUMNS,
        "midiMapCount": MIDI_MAP_COUNT,
        "midiMapColumns": MIDI_MAP_COLUMNS,
        "presetNameColumns": PRESET_NAME_COLUMNS,
        "presetNameCount": PRESET_NAME_COUNT,
        "presetNameLength": PRESET_NAME_LEN,
        "channelPortColumns": channelPorts.COLUMNS,
        "channelPorts": channelPorts.PORTS,
    }
