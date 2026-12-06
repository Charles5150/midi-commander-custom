#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the demo configuration, which exercises every feature.

The result, python/demo-all-features.csv, doubles as a reference for the CSV
format and as a manual test plan: each bank concentrates on one feature and
its button labels say what to expect. Run this again after adding a feature so
the demo keeps covering everything:

    python3 python/make_demo_config.py
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES  # noqa: E402
from lib.configCsv import write_config_csv  # noqa: E402
from lib.configPacker import (  # noqa: E402
    BUTTON_IDS,
    COMBO_COLUMNS,
    MIDI_MAP_COLUMNS,
    PRESET_NAME_COLUMNS,
    NUM_BANKS,
    empty_bank_enter_settings,
    empty_bank_switch_settings,
    empty_expression_settings,
    empty_sysex_strings,
    setlist_frame,
)

OUT = os.path.join(HERE, "demo-all-features.csv")

# What each bank is for. Banks past the themed ones become a setlist, which is
# what the Bank commands in bank 0 and the long-press bank jumps are for.
BANKS = {
    0: ("HOME", "index"),
    1: ("LOOP", "looper"),
    2: ("FX", "led modes"),
    3: ("PTCH", "$N"),        # the preset you are on, by its name
    4: ("KEYS", "keyboard"),
    5: ("MEDI", "media"),
    6: ("TMPO", "tap+clock"),
    7: ("KNOB", "cc+ramp"),
    8: ("SYX", "sysex"),
    9: ("NOTE", "note+bend"),
    10: ("NAV", "bank jump"),
    11: ("MIX", "mixed $1"),  # value 1, which ALL5 counts round
}
SETLIST_FROM = 12   # banks 12..29 are "songs"
GLOBAL_BANK = 30    # the bank set aside for the buttons that are the same everywhere
PAGE_BANK = 31      # the second page of the first song
# Two switches pressed together: 3+4 toggles the tuner in every bank, except
# on the first song, where the same pair clears the looper instead. B+C locks
# the switches, and unlocks them, in every bank, 3+C turns the gig view on
# and off, and A+B goes on to the next setlist.
COMBOS = [
    {"Switches": "3+4", "Bank": "All", "Run_Bank": str(GLOBAL_BANK), "Run_Button": "B", "Run_List": "Short"},
    {"Switches": "3+4", "Bank": str(SETLIST_FROM), "Run_Bank": str(GLOBAL_BANK), "Run_Button": "4",
     "Run_List": "Short"},
    {"Switches": "B+C", "Bank": "All", "Run_Bank": str(GLOBAL_BANK), "Run_Button": "3", "Run_List": "Short"},
    {"Switches": "3+C", "Bank": "All", "Run_Bank": str(GLOBAL_BANK), "Run_Button": "2", "Run_List": "Short"},
    {"Switches": "A+B", "Bank": "All", "Run_Bank": str(GLOBAL_BANK), "Run_Button": "1", "Run_List": "Short"},
]
# Names for the programs of the amp on channel 1: bank 3 shows the one you are
# on in its info line, as NEXT and PREV step through them
PRESET_NAMES = [
    {"Program": "0", "Name": "CLEAN"}, {"Program": "1", "Name": "CRUNCH"}, {"Program": "2", "Name": "LEAD"},
    {"Program": "3", "Name": "AMBIENT"}, {"Program": "4", "Name": "ACOUSTIC"},
    {"Program": "10", "Name": "VERSE"}, {"Program": "11", "Name": "CHORUS"}, {"Program": "12", "Name": "SOLO"},
]
# The MIDI map: what a computer sends turned into what the rig on the DIN
# output wants. A scene change from the DAW (PC on channel 15) becomes two CCs
# for a pedal on channel 2, the mod wheel on channel 14 turns round into the
# volume on channel 1 and still goes on as it came, a pad (note 36) holds the
# tuner on while it is down, and the pitch bend wheel becomes CC 4.
MIDI_MAP = [
    {"In_Type": "PC", "In_Channel": "15", "Out_Type": "CC", "Out_Channel": "2", "Out_Number": "20",
     "Out_Min": "127", "Keep": "N"},
    {"In_Type": "PC", "In_Channel": "15", "Out_Type": "CC", "Out_Channel": "2", "Out_Number": "21",
     "Keep": "N"},
    {"In_Type": "CC", "In_Channel": "14", "In_Number": "1", "Out_Type": "CC", "Out_Channel": "1",
     "Out_Number": "11", "Out_Min": "127", "Out_Max": "0", "Keep": "Y"},
    {"In_Type": "Note", "In_Channel": "14", "In_Number": "36", "Out_Type": "Run",
     "Run_Bank": str(GLOBAL_BANK), "Run_Button": "B", "Run_List": "Short", "Keep": "N"},
    {"In_Type": "PitchBend", "In_Channel": "14", "Out_Type": "CC", "Out_Channel": "1", "Out_Number": "4",
     "Keep": "N"},
]
# The order Bank Up/Down follow with Setlist_Mode on: home, then songs out of
# numeric order, which is the point of having a setlist at all
DEMO_SETLIST = [0, 12, 15, 13, 14, 18, 16, 17, 19, 20]
# A second show, shorter, which A+B picks: the setlists are named, and the
# display shows the name as it changes to one
DEMO_SETLISTS = {1: ("FULL SET", DEMO_SETLIST), 2: ("ACOUSTIC", [12, 13, 17, 21])}


def blank_button_rows():
    """One row per bank/button with every column present and empty."""
    columns = ["Bank_Number", "Button_Identifier", "Label"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += ["Light_Mode", "Group", "Momentary_Hold", "Tempo_Flash", "Global",
                "Reset_On_Bank", "Instant_Press", "Reload_When_Lit"]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    rows = []
    for bank in range(NUM_BANKS):
        for btn in BUTTON_IDS:
            row = {c: "" for c in columns}
            row.update(
                {
                    "Bank_Number": str(bank),
                    "Button_Identifier": btn,
                    "Label": "",
                    "Light_Mode": "Normal",
                }
            )
            for slot in SLOT_NAMES:
                row[f"{slot}_Toggle_(CC/PB/Note)"] = "N"
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)


class Demo:
    def __init__(self):
        self.buttons = blank_button_rows()
        self.long = empty_long_rows()
        self.double = empty_long_rows()
        from lib.configPacker import empty_bank_expression_settings
        self.bank_exp = empty_bank_expression_settings()
        self.enter = empty_bank_enter_settings()
        self.sysex = empty_sysex_strings()
        self.bank_switch_frame = empty_bank_switch_settings()
        self.exp = empty_expression_settings()

    # --- helpers --------------------------------------------------------
    def _index(self, frame, bank, btn=None):
        mask = frame["Bank_Number"].astype(str) == str(bank)
        if btn is not None:
            mask &= frame["Button_Identifier"].astype(str) == btn
        found = frame[mask]
        assert len(found) == 1, (bank, btn, len(found))
        return found.index[0]

    def button(self, bank, btn, label=None, light=None, slot="A", **fields):
        i = self._index(self.buttons, bank, btn)
        if label is not None:
            self.buttons.at[i, "Label"] = label
        if light is not None:
            self.buttons.at[i, "Light_Mode"] = light
        for key, value in fields.items():
            self.buttons.at[i, f"{slot}_{key}"] = value

    def long_press(self, bank, btn, slot="A", **fields):
        i = self._index(self.long, bank, btn)
        for key, value in fields.items():
            self.long.at[i, f"{slot}_{key}"] = value

    def on_label(self, bank, btn, text):
        # The column only in a configuration that uses it, as the templates do not
        if "On_Label" not in self.buttons.columns:
            self.buttons.insert(3, "On_Label", "")
        self.buttons.at[self._index(self.buttons, bank, btn), "On_Label"] = text

    def long_label(self, bank, btn, text):
        self.long.at[self._index(self.long, bank, btn), "Long_Label"] = text

    def bank_expression(self, bank, **fields):
        i = self._index(self.bank_exp, bank)
        for key, value in fields.items():
            self.bank_exp.at[i, key] = value

    def double_press(self, bank, btn, slot="A", **fields):
        i = self._index(self.double, bank, btn)
        for key, value in fields.items():
            self.double.at[i, f"{slot}_{key}"] = value

    def bank_switch(self, switch, press, slot="A", label=None, **fields):
        """A command on one of the Bank Down/Up switches, and its label."""
        frame = self.bank_switch_frame
        mask = (frame["Switch"].astype(str) == switch) & (frame["Press"].astype(str) == press)
        found = frame[mask]
        assert len(found) == 1, (switch, press, len(found))
        i = found.index[0]
        if label is not None:
            frame.at[i, "Label"] = label
        for key, value in fields.items():
            column = f"{slot}_{key}"
            assert column in frame.columns, column
            frame.at[i, column] = value

    def on_enter(self, bank, slot="A", **fields):
        i = self._index(self.enter, bank)
        for key, value in fields.items():
            self.enter.at[i, f"{slot}_{key}"] = value

    # --- shorthands for each command type --------------------------------
    def group(self, bank, btn, group):
        self.buttons.at[self._index(self.buttons, bank, btn), "Group"] = str(group)

    def momentary_hold(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Momentary_Hold"] = "Y"

    def tempo_flash(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Tempo_Flash"] = "Y"

    def global_button(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Global"] = "Y"

    def reset_on_bank(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Reset_On_Bank"] = "Y"

    def instant_press(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Instant_Press"] = "Y"

    def reload_when_lit(self, bank, btn):
        self.buttons.at[self._index(self.buttons, bank, btn), "Reload_When_Lit"] = "Y"

    def cc(self, bank, btn, label, number, on="127", off="0", toggle="N", ch="1", light=None, slot="A"):
        self.button(bank, btn, label, light, slot, CommandType="CC",
                    **{"Channel_(PC/CC/Note/PB)": ch, "Number_(PC/CC/Note)": number,
                       "OnValue_(CC/PB)": on, "OffValue_(CC)": off,
                       "Toggle_(CC/PB/Note)": toggle})

    def pc(self, bank, btn, label, program, ch="1", bank_select="", msb="N", slot="A", force=""):
        self.button(bank, btn, label, None, slot, CommandType="PC",
                    **{"Channel_(PC/CC/Note/PB)": ch, "Number_(PC/CC/Note)": program,
                       "BankSelect_(PC)": bank_select, "BankSelectHighByte_(PC)": msb,
                       "KeyMode_(Key)": force})

    def key(self, bank, btn, label, mods, keyname, mode="Normal", duration="", toggle="N", slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="Key",
                    **{"Number_(PC/CC/Note)": mods, "OnValue_(CC/PB)": keyname,
                       "KeyMode_(Key)": mode, "Duration_(Note/PB)": duration,
                       "Toggle_(CC/PB/Note)": toggle})

    def media(self, bank, btn, label, keyname, slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="Media",
                    **{"OnValue_(CC/PB)": keyname})

    def bank_cmd(self, bank, btn, label, action, value, slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="Bank",
                    **{"KeyMode_(Key)": action, "OnValue_(CC/PB)": str(value)})

    def ccinc(self, bank, btn, label, number, direction, step, start, wrap="N", ch="1", slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="CCInc",
                    **{"Channel_(PC/CC/Note/PB)": ch, "Number_(PC/CC/Note)": number,
                       "KeyMode_(Key)": direction, "OffValue_(CC)": str(step),
                       "OnValue_(CC/PB)": str(start), "Toggle_(CC/PB/Note)": wrap})

    def sysex_cmd(self, bank, btn, label, index, slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="SysEx",
                    **{"Number_(PC/CC/Note)": str(index)})

    def tap(self, bank, btn, label, action, slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="Tap",
                    **{"KeyMode_(Key)": action})

    def note(self, bank, btn, label, number, velocity="100", duration="", toggle="N", ch="1", slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="Note",
                    **{"Channel_(PC/CC/Note/PB)": ch, "Number_(PC/CC/Note)": number,
                       "Velocity_(Note)": velocity, "Duration_(Note/PB)": duration,
                       "Toggle_(CC/PB/Note)": toggle})

    def bend(self, bank, btn, label, amount, duration="", toggle="N", ch="1", slot="A"):
        self.button(bank, btn, label, None, slot, CommandType="PB",
                    **{"Channel_(PC/CC/Note/PB)": ch, "OnValue_(CC/PB)": str(amount),
                       "Duration_(Note/PB)": duration, "Toggle_(CC/PB/Note)": toggle})

    def transport(self, bank, btn, label, kind, slot="A"):
        self.button(bank, btn, label, None, slot, CommandType=kind)


def empty_long_rows():
    from lib.configPacker import empty_long_press_settings

    return empty_long_press_settings()


def build() -> Demo:
    d = Demo()

    # --- bank 0: an index, one button per themed bank ---------------------
    for btn, target, label in (
        ("1", 1, "LOOP"), ("2", 2, "FX"), ("3", 3, "PTCH"), ("4", 4, "KEYS"),
        ("A", 5, "MEDI"), ("B", 6, "TMPO"), ("C", 7, "KNOB"), ("D", 12, "SONG"),
    ):
        d.bank_cmd(0, btn, label, "GoTo", target)
    # Holding a button here jumps further into the setlist
    for btn, target in (("D", 20),):
        d.long_press(0, btn, CommandType="Bank",
                     **{"KeyMode_(Key)": "GoTo", "OnValue_(CC/PB)": str(target)})
    # Hold 1 on HOME to move to the next configuration slot holding one. HOME
    # is where every bank leads back to and where a new configuration starts.
    d.long_press(0, "1", CommandType="Bank", **{"KeyMode_(Key)": "NextConfig"})
    # Hold 3 on HOME to choose any bank with two presses: 1-4 pick a group of
    # eight banks, then the button under a bank's name goes there
    d.long_press(0, "3", CommandType="Bank", **{"KeyMode_(Key)": "Direct"})
    # Hold 2 on HOME to run the sequence stored on bank 11's WAIT button: a
    # program change, a pause and a CC, called here with one command instead of
    # being copied. Its pause is kept, so the CC still follows 200 ms later.
    d.long_press(0, "2", CommandType="Macro",
                 **{"OnValue_(CC/PB)": "11", "Number_(PC/CC/Note)": "B",
                    "KeyMode_(Key)": "Short"})

    # --- bank 1: looper, the everyday case -------------------------------
    d.cc(1, "1", "REC", "1", toggle="Y", light="AlwaysOn")
    d.on_label(1, "1", "*REC")    # while it is on
    # It reports recording and overdubbing on CC 23, 1 and 2, 0 when neither:
    # REC's LED blinks fast while it records and slowly while it overdubs
    d.button(1, "1", slot="B", CommandType="Listen",
             **{"Number_(PC/CC/Note)": "23", "OnValue_(CC/PB)": "1", "OffValue_(CC)": "0",
                "KeyMode_(Key)": "Fast"})
    d.button(1, "1", slot="C", CommandType="Listen",
             **{"Number_(PC/CC/Note)": "23", "OnValue_(CC/PB)": "2", "OffValue_(CC)": "0",
                "KeyMode_(Key)": "Slow"})
    # A double tap on REC stops, as on a looper pedal. Its own press still
    # goes out the moment it is pressed, not after the double tap window:
    # recording starts on the beat
    d.double_press(1, "1", CommandType="CC",
                   **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "3",
                      "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    d.instant_press(1, "1")
    d.cc(1, "2", "PLAY", "2", toggle="Y")
    # The looper reports whether it is playing on a CC of its own, CC 22 at 1
    # while it plays: PLAY's LED follows that rather than its own CC 2
    d.button(1, "2", slot="B", CommandType="Listen",
             **{"Number_(PC/CC/Note)": "22", "OnValue_(CC/PB)": "1", "OffValue_(CC)": "0"})
    d.cc(1, "3", "STOP", "3")
    d.cc(1, "4", "UNDO", "4")
    # Long press on UNDO clears the loop: the classic two-function button
    d.long_press(1, "4", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "5",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    for btn, number, label in (("A", 6, "TRK1"), ("B", 7, "TRK2"), ("C", 8, "TRK3"), ("D", 9, "TRK4")):
        d.cc(1, btn, label, str(number), toggle="Y")
        # One track at a time: an exclusive group, so selecting a track
        # switches the previous one off. Pressing the lit one selects it
        # again rather than leaving no track selected
        d.group(1, btn, 1)
        d.reload_when_lit(1, btn)

    # --- bank 2: the three LED modes, side by side -----------------------
    d.cc(2, "1", "NORM", "10", toggle="Y", light="Normal")
    d.cc(2, "2", "REVS", "11", toggle="Y", light="Reverse")
    d.cc(2, "3", "ALWY", "12", toggle="Y", light="AlwaysOn")
    d.cc(2, "4", "MOMT", "13")                       # momentary, no toggle
    d.cc(2, "A", "DIM", "14", toggle="Y", light="Reverse")
    d.cc(2, "B", "BLNK", "15", toggle="Y", light="AlwaysOn")
    d.cc(2, "C", "HALF", "16", on="64")              # a mid value
    d.cc(2, "D", "NOFF", "17", off="128")            # off value suppressed
    # Scenes on the long presses: 1, 2, 3, A and B are the toggles here, so
    # the scene strings leave 4, C and D alone
    d.long_press(2, "1", CommandType="Scene", **{"OnValue_(CC/PB)": "+++.++.."})   # all on
    d.long_press(2, "4", CommandType="Scene", **{"OnValue_(CC/PB)": "---.--.."})   # all off
    d.long_press(2, "A", CommandType="Scene", **{"OnValue_(CC/PB)": "+-+..-.."})   # a mix
    # A double press of A stores the toggles as they are now into that mix,
    # so it can be set up with the feet
    d.double_press(2, "A", CommandType="Scene",
                   **{"KeyMode_(Key)": "Save Long", "Number_(PC/CC/Note)": "A"})
    # MOMT does all three: a tap sends CC 13, holding it is the all-off scene
    # above, and a double press latches CC 18 on and off
    # Expression per bank: here pedal 1 is a modulation wheel instead of CC 11,
    # held between 20 and 100
    d.bank_expression(2, Exp1_CC="1", Exp1_Min="20", Exp1_Max="100")
    d.double_press(2, "4", CommandType="CC",
                   **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "18",
                      "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0", "Toggle_(CC/PB/Note)": "Y"})

    # KNOB silences pedal 1 and moves pedal 2 to CC 7 on channel 2, a volume
    # that never drops below 40
    d.bank_expression(7, Exp1_CC="Off", Exp2_CC="7", Exp2_Channel="2", Exp2_Min="40")

    # --- bank 3: program changes, with and without bank select -----------
    # Skip_Same_PC is on, so a PC the channel is already on is not sent
    # again; P 0 has Force and always is, reloading the patch bank 3 entered on
    d.pc(3, "1", "P 0", "0", force="Y")
    # Held, P 0 changes the amp on the DIN port alone and tells the computer
    # with a CC on USB alone: each Chan picks the output of the command below
    d.long_press(3, "1", CommandType="Chan", **{"KeyMode_(Key)": "DIN"})
    d.long_press(3, "1", slot="B", CommandType="PC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "10"})
    d.long_press(3, "1", slot="C", CommandType="Chan", **{"KeyMode_(Key)": "USB"})
    d.long_press(3, "1", slot="D", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "70",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    d.pc(3, "2", "P 1", "1")
    d.pc(3, "3", "CH 5", "7", ch="5")
    d.pc(3, "4", "CH16", "42", ch="16")
    d.pc(3, "A", "BS 3", "3", bank_select="3")
    d.pc(3, "B", "BSM", "4", bank_select="300", msb="Y")
    # Previous / next preset, moving from whatever program was sent last on
    # the channel: entering this bank sends PC 0, so NEXT goes to 1
    d.button(3, "C", "PREV", None, "A", CommandType="PCInc",
             **{"Channel_(PC/CC/Note/PB)": "1", "KeyMode_(Key)": "Down", "OffValue_(CC)": "1",
                "Number_(PC/CC/Note)": "127", "Toggle_(CC/PB/Note)": "Y"})
    d.button(3, "D", "NEXT", None, "A", CommandType="PCInc",
             **{"Channel_(PC/CC/Note/PB)": "1", "KeyMode_(Key)": "Up", "OffValue_(CC)": "1",
                "Number_(PC/CC/Note)": "127", "Toggle_(CC/PB/Note)": "Y"})
    # Entering this bank already selects a patch
    d.on_enter(3, CommandType="PC",
               **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0"})

    # --- bank 4: computer keyboard ----------------------------------------
    d.key(4, "1", "SPC", "0", "space")
    d.key(4, "2", "ENTR", "0", "enter")
    d.key(4, "3", "ESC", "0", "esc")
    d.key(4, "4", "TAB", "0", "tab")
    d.key(4, "A", "C+S", "1", "s")                    # Ctrl+S
    d.key(4, "B", "CMDZ", "8", "z")                   # Cmd+Z
    d.key(4, "C", "HOLD", "0", "a", toggle="Y")       # held until next press
    # Down then Up on two slots of one button: a combination built by hand
    d.key(4, "D", "SHFT", "2", "a", mode="Down")
    d.key(4, "D", None, "2", "a", mode="Up", duration="20", slot="B")

    # --- bank 5: media keys ------------------------------------------------
    for btn, name, label in (
        ("1", "play_pause", "PLAY"), ("2", "next", "NEXT"), ("3", "prev", "PREV"),
        ("4", "stop", "STOP"), ("A", "vol_up", "VOL+"), ("B", "vol_down", "VOL-"),
        ("C", "mute", "MUTE"), ("D", "record", "REC"),
    ):
        d.media(5, btn, label, name)
    # Held, the same buttons drive a recorder or a sequencer over MIDI instead
    # of the computer: MIDI Machine Control, Song Select and Song Position
    d.long_press(5, "1", CommandType="MMC", **{"KeyMode_(Key)": "Play"})
    d.long_press(5, "4", CommandType="MMC", **{"KeyMode_(Key)": "Stop"})
    d.long_press(5, "D", CommandType="MMC", **{"KeyMode_(Key)": "Record"})
    # Locate: back to the top, and to 1:02:05 into the song
    d.long_press(5, "A", CommandType="MMC",
                 **{"KeyMode_(Key)": "Locate", "OnValue_(CC/PB)": "0"})
    d.long_press(5, "B", CommandType="MMC",
                 **{"KeyMode_(Key)": "Locate", "OnValue_(CC/PB)": "3725"})
    d.long_press(5, "2", CommandType="Song",
                 **{"KeyMode_(Key)": "Select", "OnValue_(CC/PB)": "2"})
    d.long_press(5, "3", CommandType="Song",
                 **{"KeyMode_(Key)": "Position", "OnValue_(CC/PB)": "0"})
    # With a hold on almost every button, the display can tell what they do:
    # hold MUTE and each button shows the label of its long press
    d.long_press(5, "C", CommandType="Bank", **{"KeyMode_(Key)": "Reveal"})
    for btn, text in (("1", "MPLY"), ("2", "SNG2"), ("3", "TOP0"), ("4", "MSTP"),
                      ("A", "LOC0"), ("B", "1:02"), ("C", "HELD"), ("D", "MREC")):
        d.long_label(5, btn, text)
    # A double press on PLAY makes expression pedal 1 scroll on the computer,
    # with the arrow keys, for lyrics or a score, until it is pressed twice again
    d.double_press(5, "1", CommandType="Exp",
                   **{"OnValue_(CC/PB)": "1", "KeyMode_(Key)": "Arrows", "Toggle_(CC/PB/Note)": "Y"})

    # --- bank 6: tap tempo and clock ---------------------------------------
    d.tap(6, "1", "TAP", "Tap")
    # Held, it keeps the tempo for next time: entering the bank sets it again,
    # from the Tap Set it writes into the bank's enter list. The tap goes out as
    # the switch goes down, so holding it does not hold the tap back.
    d.instant_press(6, "1")
    d.long_press(6, "1", CommandType="Tap", **{"KeyMode_(Key)": "Save"})
    d.long_label(6, "1", "SAVE")
    d.tap(6, "2", "CLK", "Clock")
    d.transport(6, "3", "STRT", "Start")
    d.transport(6, "4", "STOP", "Stop")
    # An LFO locked to the tempo: while TREM is on, CC 14 swings between 127
    # and 40 once every eighth note, a tremolo that follows TAP and the clock
    d.button(6, "A", "TREM", slot="A", CommandType="LFO",
             **{"OnValue_(CC/PB)": "1/8", "KeyMode_(Key)": "Sine"})
    d.cc(6, "A", None, "14", on="127", off="40", toggle="Y", slot="B")
    d.cc(6, "B", "SYNC", "20", toggle="Y")
    # Any button can blink with the beat, not only the ones holding a Tap
    d.tempo_flash(6, "B")
    # The tempo a BPM at a time, faster while held; hold SYNC for 120 BPM
    d.button(6, "C", "BPM+", None, "A", CommandType="Tap",
             **{"KeyMode_(Key)": "Up Repeat", "OffValue_(CC)": "1"})
    d.button(6, "D", "BPM-", None, "A", CommandType="Tap",
             **{"KeyMode_(Key)": "Down Repeat", "OffValue_(CC)": "1"})
    d.long_press(6, "B", CommandType="Tap", **{"KeyMode_(Key)": "Set", "OnValue_(CC/PB)": "120"})
    # Tap out: entering the bank, and after every change of tempo while in it
    # (TAP, BPM+, BPM-, SYNC held), CC 64 on channel 3 goes out on four beats,
    # the tap of a device that takes a tap CC but not the clock (an HX Stomp's)
    d.on_enter(6, CommandType="Tap", **{"KeyMode_(Key)": "Out", "OnValue_(CC/PB)": "4"})
    d.on_enter(6, slot="B", CommandType="CC",
               **{"Channel_(PC/CC/Note/PB)": "3", "Number_(PC/CC/Note)": "64",
                  "OnValue_(CC/PB)": "127", "OffValue_(CC)": "128"})
    # Hold STRT for a four note arpeggio, locked to the tempo: two Seq
    # commands hold its four steps, an eighth note each, and the note below
    # them plays one step at a time. Hold it again to stop
    d.long_press(6, "3", CommandType="Seq",
                 **{"OnValue_(CC/PB)": "60 64", "KeyMode_(Key)": "1/8"})
    d.long_press(6, "3", slot="B", CommandType="Seq",
                 **{"OnValue_(CC/PB)": "67 72", "KeyMode_(Key)": "1/8"})
    d.long_press(6, "3", slot="C", CommandType="Note",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "60",
                    "Velocity_(Note)": "100", "Toggle_(CC/PB/Note)": "Y"})
    # Pedal 1 sends nothing here: it sets the speed of TREM and the arpeggio,
    # a half note at the heel to a sixteenth at the toe
    d.bank_expression(6, Exp1_CC="Speed", Exp1_Min="37", Exp1_Max="118")
    # Hold STOP for panic: every sound and note off, on every channel
    d.long_press(6, "4", CommandType="Panic")
    # Hold TREM to start a looper recording on the first beat of the next bar
    # of 4/4, counted from where the clock started: the Wait holds CC 21 back
    # until then
    d.long_press(6, "A", CommandType="Wait", **{"KeyMode_(Key)": "Bar", "Number_(PC/CC/Note)": "4"})
    d.long_press(6, "A", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "21",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": ""})
    # Hold CLK for the same with a count-in: a whole bar at least, counted
    # down on the display (IN 4, IN 3...) before CC 21 goes out
    d.long_press(6, "2", CommandType="Wait", **{"KeyMode_(Key)": "Count", "Number_(PC/CC/Note)": "4"})
    d.long_press(6, "2", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "21",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": ""})

    # --- bank 7: relative CC and ramps ---------------------------------------
    # Held down, the volume keeps moving, faster and faster
    d.ccinc(7, "1", "VOL+", "7", "Up Repeat", 2, 64)
    d.ccinc(7, "2", "VOL-", "7", "Down Repeat", 2, 64)
    d.ccinc(7, "3", "PAN+", "10", "Up", 8, 64)
    d.ccinc(7, "4", "PAN-", "10", "Down", 8, 64)
    d.ccinc(7, "A", "WRP+", "11", "Up", 16, 0, wrap="Y")   # wraps past 127
    d.ccinc(7, "B", "WRP-", "11", "Down", 16, 0, wrap="Y")
    # Ramps: a toggle that swells CC 12 up to 127 over 2 s and fades it back
    # down when switched off, and a momentary CC 13 that rises in half a
    # second while held and falls back when let go
    d.button(7, "C", "SWEL", slot="A", CommandType="Ramp", **{"Duration_(Note/PB)": "2000"})
    d.cc(7, "C", None, "12", toggle="Y", slot="B")
    d.button(7, "D", "RISE", slot="A", CommandType="Ramp", **{"Duration_(Note/PB)": "500"})
    d.cc(7, "D", None, "13", slot="B")

    # --- bank 8: stored SysEx ----------------------------------------------
    d.sysex.loc[0, "Bytes"] = "7E 7F 06 01"            # universal device inquiry
    d.sysex.loc[1, "Bytes"] = "41 10 42 12 40 00 7F"   # Roland-style address write
    d.sysex.loc[2, "Bytes"] = "00 20 33 01 00"         # a maker-specific example
    d.sysex_cmd(8, "1", "INQ", 0)
    d.sysex_cmd(8, "2", "ROLD", 1)
    d.sysex_cmd(8, "3", "MAKR", 2)
    d.sysex_cmd(8, "4", "EMPT", 15)                    # empty entry: sends nothing
    # A value inside a SysEx, and the Roland checksum worked out by the pedal
    # (1.30): a Boss style parameter write, the address an example. Held, INQ
    # sends it with 64; ROLD toggles it between 127 and 0 through a CC; MAKR
    # steps it up 16 at a time through a CCInc
    d.sysex.loc[3, "Bytes"] = "41 00 00 00 00 33 12 60 00 06 39 VV CS"
    d.long_press(8, "1", CommandType="SysEx", **{"Number_(PC/CC/Note)": "3", "OnValue_(CC/PB)": "64"})
    d.long_label(8, "1", "SX64")
    d.long_press(8, "2", CommandType="SysEx", **{"Number_(PC/CC/Note)": "3", "KeyMode_(Key)": "Value"})
    d.long_press(8, "2", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0", "OnValue_(CC/PB)": "127",
                    "OffValue_(CC)": "0", "Toggle_(CC/PB/Note)": "Y"})
    d.long_label(8, "2", "SX/T")
    d.long_press(8, "3", CommandType="SysEx", **{"Number_(PC/CC/Note)": "3", "KeyMode_(Key)": "Value"})
    d.long_press(8, "3", slot="B", CommandType="CCInc",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0", "KeyMode_(Key)": "Up",
                    "OffValue_(CC)": "16", "OnValue_(CC/PB)": "0", "Toggle_(CC/PB/Note)": "Y"})
    d.long_label(8, "3", "SX+")
    d.cc(8, "A", "CC30", "30")
    # Exp commands: while VOL is on, pedal 1 is a volume pedal (CC 7) instead
    # of the wah, and switching it off gives the wah back; P2 X silences pedal 2
    # while it is on
    d.button(8, "B", "P2 X", slot="A", CommandType="Exp",
             **{"OnValue_(CC/PB)": "2", "KeyMode_(Key)": "Off", "Toggle_(CC/PB/Note)": "Y"})
    d.button(8, "C", "VOL", slot="A", CommandType="Exp",
             **{"OnValue_(CC/PB)": "1", "KeyMode_(Key)": "CC", "Number_(PC/CC/Note)": "7",
                "Toggle_(CC/PB/Note)": "Y"})
    # A wah switched by pedal 1 itself (auto-engage, see the pedals below)
    d.cc(8, "D", "WAH", "33", toggle="Y")

    # --- bank 9: notes and pitch bend ---------------------------------------
    d.note(9, "1", "C3", "60")
    d.note(9, "2", "E3", "64")
    d.note(9, "3", "G3", "67")
    d.note(9, "4", "HOLD", "72", toggle="Y")
    d.note(9, "A", "1SEC", "60", duration="100")       # releases after 1 s
    d.bend(9, "B", "UP", 4000)
    d.bend(9, "C", "DOWN", -4000)
    d.bend(9, "D", "BLIP", 8191, duration="20")
    # Held, UP and DOWN set the bend range with RPN 0 (Pitch Bend
    # Sensitivity): an NRPN or RPN command turns the CC below it into that
    # parameter, and the CC's value is the number of semitones
    for btn, semis in (("B", "12"), ("C", "2")):
        d.long_press(9, btn, CommandType="NRPN", **{"KeyMode_(Key)": "RPN", "Number_(PC/CC/Note)": "0"})
        d.long_press(9, btn, slot="B", CommandType="CC",
                     **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0",
                        "OnValue_(CC/PB)": semis, "OffValue_(CC)": ""})
    # Held, BLIP swells the whole channel with Channel Pressure while held
    d.long_press(9, "D", CommandType="Pressure",
                 **{"Channel_(PC/CC/Note/PB)": "1", "OnValue_(CC/PB)": "100", "OffValue_(CC)": "0"})
    # Held, HOLD toggles a synth's NRPN 1000 between its top and bottom, in 14 bits
    d.long_press(9, "4", CommandType="NRPN", **{"KeyMode_(Key)": "NRPN 14-bit", "Number_(PC/CC/Note)": "1000"})
    d.long_press(9, "4", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0", "Toggle_(CC/PB/Note)": "Y"})

    # --- bank 10: bank navigation from buttons -------------------------------
    d.bank_cmd(10, "1", "HOME", "GoTo", 0)
    d.bank_cmd(10, "2", "UP 1", "Up", 1)
    d.bank_cmd(10, "3", "DN 1", "Down", 1)
    d.bank_cmd(10, "4", "UP 8", "Up", 8)
    d.bank_cmd(10, "A", "DN 8", "Down", 8)
    # Back returns to the bank you came from, for a detour and back
    d.bank_cmd(10, "B", "PREV", "Back", "")
    d.bank_cmd(10, "C", "SONG", "GoTo", SETLIST_FROM)
    # A button that sends MIDI and then changes bank: the order matters
    d.cc(10, "D", "GO+C", "40")
    d.button(10, "D", slot="B", CommandType="Bank",
             **{"KeyMode_(Key)": "GoTo", "OnValue_(CC/PB)": "1"})

    # --- bank 11: several commands on one button ------------------------------
    # One press fires a chain: PC, two CCs, a note and a key
    d.pc(11, "1", "ALL5", "5")
    d.cc(11, "1", None, "50", slot="B")
    d.cc(11, "1", None, "51", on="64", slot="C")
    d.note(11, "1", None, "60", duration="10", slot="D")
    d.key(11, "1", None, "0", "1", slot="E")
    # Short press versus long press on the same button
    d.cc(11, "2", "S/L", "52")
    d.long_press(11, "2", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "53",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    # Long press with its own toggle, independent of the short press
    d.cc(11, "3", "TGLS", "54", toggle="Y")
    d.long_press(11, "3", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "55",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                    "Toggle_(CC/PB/Note)": "Y"})
    # A boost that latches on a tap and is momentary when held: hold it for a
    # solo and it goes back off when you let go. It is off again whenever you
    # come back to this bank, where TGLS beside it stays as you left it
    d.cc(11, "4", "BOST", "56", toggle="Y", light="AlwaysOn")
    d.momentary_hold(11, "4")
    d.reset_on_bank(11, "4")
    d.media(11, "A", "PLAY", "play_pause")
    # Held, the same button mutes three devices at once: the Chan above the CC
    # names the channels it goes out on, whatever the global channel says
    d.long_press(11, "A", CommandType="Chan", **{"Channel_(PC/CC/Note/PB)": "1 2 3"})
    d.long_press(11, "A", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "60",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                    "Toggle_(CC/PB/Note)": "Y"})
    # A pause in the middle of a list: the program change goes out, and the CC
    # follows 200 ms later, once the device has finished loading the patch
    d.pc(11, "B", "WAIT", "6")
    d.button(11, "B", slot="B", CommandType="Wait", **{"Duration_(Note/PB)": "200"})
    d.cc(11, "B", None, "58", slot="C")   # None: keep the label the first slot set
    # Held, WAIT sets the stage for a song: it switches TGLS on, sending its CC
    # and lighting it as a foot would, and FX4 on the first song's second page
    # (bank 31), which is lit when you get there. Neither is pressed again if
    # it is on already.
    d.long_press(11, "B", CommandType="Button",
                 **{"Number_(PC/CC/Note)": "3", "KeyMode_(Key)": "On"})
    d.long_press(11, "B", slot="B", CommandType="Button",
                 **{"OnValue_(CC/PB)": str(PAGE_BANK), "Number_(PC/CC/Note)": "4",
                    "KeyMode_(Key)": "On"})
    d.ccinc(11, "C", "NUDG", "57", "Up", 4, 0, wrap="Y")
    # A cycle button: four amp channels on one switch, one per press. Each
    # Cycle command starts the next state and names it on the display
    d.pc(11, "D", "CH A", "0", ch="2")
    for n, (slot, name) in enumerate((("B", "CH B"), ("D", "CH C"), ("F", "CH D")), start=1):
        d.button(11, "D", slot=slot, CommandType="Cycle", **{"OnValue_(CC/PB)": name})
        d.pc(11, "D", None, str(n), ch="2", slot=chr(ord(slot) + 1))
    # Held, NUDG becomes a shift layer: the same button sends one CC while the
    # BOST toggle is on and another while it is off, each held back by the If
    # right above it
    d.long_press(11, "C", CommandType="If",
                 **{"KeyMode_(Key)": "Button on", "Number_(PC/CC/Note)": "4"})
    d.long_press(11, "C", slot="B", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "61",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    d.long_press(11, "C", slot="C", CommandType="If",
                 **{"KeyMode_(Key)": "Button off", "Number_(PC/CC/Note)": "4"})
    d.long_press(11, "C", slot="D", CommandType="CC",
                 **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "62",
                    "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    # Held, ALL5 counts: value 1 goes round 0, 1, 2 and each count sends its
    # own program change, so one button walks a three patch set
    d.long_press(11, "1", CommandType="Value",
                 **{"Number_(PC/CC/Note)": "1", "KeyMode_(Key)": "Add",
                    "OnValue_(CC/PB)": "1", "OffValue_(CC)": "2"})
    for n, (test_slot, cmd_slot) in enumerate((("B", "C"), ("D", "E"), ("F", "G"))):
        d.long_press(11, "1", slot=test_slot, CommandType="If",
                     **{"KeyMode_(Key)": "Value =", "Number_(PC/CC/Note)": "1",
                        "OnValue_(CC/PB)": str(n)})
        d.long_press(11, "1", slot=cmd_slot, CommandType="PC",
                     **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": str(10 + n)})
    # Entering the bank switches an effect on, and leaving it switches it off
    # again: the commands below the Leave go out on the way out
    d.on_enter(11, CommandType="CC",
               **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "59",
                  "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    d.on_enter(11, slot="B", CommandType="Leave")
    d.on_enter(11, slot="C", CommandType="CC",
               **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "59",
                  "OnValue_(CC/PB)": "0", "OffValue_(CC)": "0"})

    # --- bank 30: the buttons that are the same in every bank ----------------
    # The tap is written once here and every song bank takes it from this one,
    # its label, its LED and its tempo included, four bytes of flag instead of
    # a copy of the list. The bank is an ordinary bank otherwise: stand on it
    # and this is where its buttons are edited.
    BANKS[GLOBAL_BANK] = ("GLOB", "global")
    d.tap(GLOBAL_BANK, "D", "TAP", "Tap")
    # Held, it records the song's presses from the next beat on, and held
    # again keeps them: from then on they play back on their beats whenever
    # the clock runs in that song. The tap goes out as the switch goes down,
    # so holding it does not hold the tap back.
    d.instant_press(GLOBAL_BANK, "D")
    d.long_press(GLOBAL_BANK, "D", CommandType="Tap", **{"KeyMode_(Key)": "Record"})
    d.long_label(GLOBAL_BANK, "D", "REC")
    d.cc(GLOBAL_BANK, "C", "MUTE", "69", toggle="Y", light="AlwaysOn")
    d.bank_cmd(GLOBAL_BANK, "A", "HOME", "GoTo", 0)
    # What the two switch combinations run (see COMBOS): the tuner, and the
    # looper's clear on the first song, the lock, the gig view and the setlist
    d.cc(GLOBAL_BANK, "B", "TUNR", "68", toggle="Y")
    d.cc(GLOBAL_BANK, "4", "CLR", "5")
    d.bank_cmd(GLOBAL_BANK, "3", "LOCK", "Lock", "")
    d.bank_cmd(GLOBAL_BANK, "2", "GIG", "GigView", "")
    d.bank_cmd(GLOBAL_BANK, "1", "SET", "Setlist", "Next")

    # --- banks 12..29: a setlist, each selecting its patch on entry ----------
    for bank in range(SETLIST_FROM, GLOBAL_BANK):
        n = bank - SETLIST_FROM + 1
        BANKS[bank] = (f"S{n:02d}", f"song {n}")
        d.on_enter(bank, CommandType="PC",
                   **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": str(n)})
        # A usable set of looper controls in every song bank. REC and PLAY
        # send the same CCs as those of bank 1, and Link_Toggles keeps them
        # all showing what the looper is doing, whichever bank started it.
        d.cc(bank, "1", "REC", "1", toggle="Y", light="AlwaysOn")
        d.cc(bank, "2", "PLAY", "2", toggle="Y")
        d.cc(bank, "3", "STOP", "3")
        d.cc(bank, "4", "UNDO", "4")
        # Held, STOP switches playing back recorded presses off and on, and
        # UNDO drops the song's (TAP held records them); both still go out
        # as the switch goes down
        for btn, mode, label in (("3", "Playback", "AUTO"), ("4", "Erase", "ERAS")):
            d.instant_press(bank, btn)
            d.long_press(bank, btn, CommandType="Tap", **{"KeyMode_(Key)": mode})
            d.long_label(bank, btn, label)
        d.bank_cmd(bank, "A", "HOME", "GoTo", 0)
        d.bank_cmd(bank, "B", "PREV", "Down", 1)
        d.bank_cmd(bank, "C", "NEXT", "Up", 1)
        # The tap comes from the global bank, so it is stored once. Song 1
        # keeps its own D: that is its second page, and a global button has no
        # room for anything of its own.
        if bank != SETLIST_FROM:
            d.global_button(bank, "D")

    # --- bank 31: the first song's second page --------------------------------
    # D on song 1 shows bank 31's buttons in its place, and D there goes back.
    # Entering the page switches CC 70 on and going back switches it off.
    d.bank_cmd(SETLIST_FROM, "D", "PG 2", "Page", PAGE_BANK)
    BANKS[PAGE_BANK] = ("S01", "page 2")
    for btn, number in zip(("1", "2", "3", "4", "A", "B", "C"), range(60, 67)):
        d.cc(PAGE_BANK, btn, f"FX{number - 59}", str(number), toggle="Y")
    d.bank_cmd(PAGE_BANK, "D", "BACK", "Page", SETLIST_FROM)
    d.on_enter(PAGE_BANK, CommandType="CC",
               **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "70",
                  "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0"})
    d.on_enter(PAGE_BANK, slot="B", CommandType="Leave")
    d.on_enter(PAGE_BANK, slot="C", CommandType="CC",
               **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "70",
                  "OnValue_(CC/PB)": "0", "OffValue_(CC)": "0"})

    # --- expression pedals ----------------------------------------------------
    # Pedal 1: plain sweep, and the toe stomps the looper's REC button
    d.exp.loc[0, ["Min_ADC", "Max_ADC", "Curve", "Invert", "Channel"]] = ["100", "3900", "Linear", "N", "Global"]
    # An unused direction is left empty: "None" would come back as a null when
    # the CSV is read again, since pandas treats that word as one.
    d.exp.loc[0, ["Toe_Button", "Toe_Level", "Heel_Button", "Heel_Level"]] = ["1", "115", "", "7"]
    # Auto-engage: leaving the heel switches D on, where it is a toggle (WAH in
    # bank 8, TRK4 in bank 1), and 600 ms resting at the heel switches it off
    d.exp.loc[0, ["Auto_Button", "Auto_Off_ms"]] = ["D", "600"]
    d.exp.loc[1, ["Auto_Button", "Auto_Off_ms"]] = ["", "500"]
    # Pedal 2: logarithmic and inverted, with both switch directions in use
    d.exp.loc[1, ["Min_ADC", "Max_ADC", "Curve", "Invert", "Channel"]] = ["100", "3900", "Log", "Y", "2"]
    d.exp.loc[1, ["Toe_Button", "Toe_Level", "Heel_Button", "Heel_Level"]] = ["C", "110", "D", "5"]
    # Pedal 1 keeps the plain 7-bit CC; pedal 2 sends a 14-bit CC pair, CC 4
    # and 36 (CC 7 and 39 in bank 7)
    d.exp.loc[0, "Output"] = "CC"
    d.exp.loc[1, "Output"] = "CC14"
    # A CC left at another value: pedal 1 waits for the foot to reach it (VOL
    # in bank 8 takes it to CC 7 and back to the wah), pedal 2 goes from it to
    # the end the foot heads for
    d.exp.loc[0, "Takeover"] = "CatchUp"
    d.exp.loc[1, "Takeover"] = "Scaled"
    # While it moves, pedal 1 shows its value as a bar in the info line and
    # pedal 2 as a number, "EXP2 64"
    d.exp.loc[0, "Display"] = "Bar"
    d.exp.loc[1, "Display"] = "Number"

    # The Bank Down/Up switches send MIDI of their own as well as changing
    # bank, which is what Bank_Switch_Mode = Bank+MIDI means. A host can use
    # these to follow the pedal, and the long presses are a mute and a tuner.
    # The labels show only with Bank_Switch_Mode at MIDI only, five cells to a
    # row: change it in the Global tab to see them.
    d.bank_switch("Down", "Short", label="BK-", CommandType="CC",
                  **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "81",
                     "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                     "Toggle_(CC/PB/Note)": "N"})
    d.bank_switch("Up", "Short", label="BK+", CommandType="CC",
                  **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "82",
                     "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                     "Toggle_(CC/PB/Note)": "N"})
    # Long press Down: latching mute, so the toggle sends 127 then 0
    d.bank_switch("Down", "Long", CommandType="CC",
                  **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "83",
                     "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                     "Toggle_(CC/PB/Note)": "Y"})
    # Long press Up: tuner on the host, plus a program change to a clean patch
    d.bank_switch("Up", "Long", CommandType="CC",
                  **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "84",
                     "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0",
                     "Toggle_(CC/PB/Note)": "Y"})
    d.bank_switch("Up", "Long", slot="B", CommandType="PC",
                  **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": "0",
                     "BankSelect_(PC)": "", "BankSelectHighByte_(PC)": "N"})

    return d


def global_settings() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Label": l, "Value": v}
            for l, v in (
                ("MIDI_Channel", "1"),
                ("RealTime_Passthrough", "Y"),
                ("ConfigName", "DEMO ALL"),
                ("Exp1_CC", "11"),
                ("Exp2_CC", "4"),
                ("Bank_Up_LED_Mode", "Normal"),
                ("Bank_Down_LED_Mode", "Normal"),
                ("USB_MIDI_Thru", "Y"),
                ("USB_Ports", "1"),
                ("Skip_Same_PC", "Y"),
                ("Remember_State", "Y"),
                ("Long_Press_ms", "500"),
                ("LED_Brightness", "100"),
                ("LED_Rest_Brightness", "25"),
                ("Bank_Jump_Step", "8"),
                ("Bank_Change_Mode", "CC"),
                ("Bank_Change_Channel", "Any"),
                ("Bank_Change_CC", "32"),
                ("Bank_Switch_Mode", "Bank+MIDI"),
                ("Sleep_After_Min", "15"),
                ("Silent_Wake", "N"),
                ("Setlist_Mode", "Y"),
                ("Clock_Follow", "Y"),
                ("LED_Feedback", "Y"),
                ("Link_Toggles", "Y"),
                ("Beat_Counter", "4"),
                ("Clock_Output", "Both"),
                ("Clock_Burst", "0"),
                ("Clock_Off_Banks", ""),
                ("Double_Press_ms", "300"),
                ("Remote_Mode", "CC"),
                ("Remote_Channel", "16"),
                ("Remote_First", "102"),
                ("Global_Channel", "Off"),
                ("Edit_Lock", "N"),
                ("Kemper_Mode", "N"),
                ("GT1000_Mode", "N"),
                ("Global_Bank", str(GLOBAL_BANK)),
                ("Combo_ms", "80"),
                ("Boot_Banner", "Normal"),
                ("Gig_View", "N"),
                ("MIDI_Monitor", "Mark"),
                ("Bank_Preview", "0"),
                ("Setlist_Display", "Y"),
                ("Power_On_Delay_ms", "0"),
                ("Power_On_Resend", "Off"),
            )
        ]
    )


def main() -> int:
    d = build()
    banks = pd.DataFrame(
        [
            {"Bank_Number": str(b), "Bank_Name_Large": BANKS[b][0], "Bank_Info_Small": BANKS[b][1]}
            for b in range(NUM_BANKS)
        ]
    )
    write_config_csv(
        OUT,
        global_settings(),
        banks,
        d.buttons,
        note="Demo configuration, generated by make_demo_config.py: every feature in use",
        df_long_press=d.long,
        df_double_press=d.double,
        df_bank_expression=d.bank_exp,
        df_expression=d.exp,
        df_bank_enter=d.enter,
        df_sysex=d.sysex,
        df_bank_switch=d.bank_switch_frame,
        df_setlist=setlist_frame(DEMO_SETLISTS),
        df_combos=pd.DataFrame(COMBOS, columns=COMBO_COLUMNS),
        df_midi_map=pd.DataFrame(MIDI_MAP, columns=MIDI_MAP_COLUMNS),
        df_preset_names=pd.DataFrame(PRESET_NAMES, columns=PRESET_NAME_COLUMNS),
    )
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
