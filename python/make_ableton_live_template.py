#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the Ableton Live template, python/templates/Ableton_Live.csv.

Live answers no Program Change, so its first two banks are the Session View
and the transport on Live's own keyboard shortcuts, sent by the pedal as a
USB keyboard to the Live window in front, and eight FX buttons whose CCs,
with tap tempo's, are mapped once in MIDI Map mode (see the CC_* constants
and the manual). Three more are Session view through the Remote Script in
hosts/ableton, which names and lights the buttons and launches what they
stand for: eight clips, eight scenes and four Loopers. A setlist keeps Bank
Up / Down on the five.

A button's light follows its CC coming back, 1 slow, 2 steady, 3 fast, with
Listen commands. Those follow a toggle and these must be momentary, so
behind the CC there is an If that never holds and the same CC as a toggle,
never sent, as in the Loopy Pro template.

    python3 python/make_ableton_live_template.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib.templateMaker import full_range_pedals, global_settings, write_template  # noqa: E402
from make_demo_config import Demo  # noqa: E402

OUT = os.path.join(HERE, "templates", "Ableton_Live.csv")

CHANNEL = "1"
SHIFT = "2"             # the Key command's modifier
# Live's shortcuts
KEYS = (("1", "SCN-", "", "up"),        # the scene above
        ("2", "SCN+", "", "down"),      # the scene below
        ("3", "LNCH", "", "enter"),     # launches the scene selected
        ("4", "METR", "", "o"),         # the metronome, Live 12
        ("A", "PLAY", "", "space"),     # play from the start marker / stop
        ("B", "CONT", SHIFT, "space"),  # continue from where it stopped
        ("C", "REC", "", "f9"))         # record
# MIDI Map mode: 127 on the press, 0 on the release for tap, 127 on and
# 0 off for the FX
CC_TAP = "20"
CC_FX = ("21", "22", "23", "24", "25", "26", "27", "28")
CC_EXP1 = "11"
CC_EXP2 = "1"

# The Remote Script's SESSION_CC and what follows from it
CC_BANK = "69"          # entering a bank of the script's 127, leaving it 0
CC_CLIP, CC_SCENE, CC_LOOPER, CC_STOP, CC_CLEAR = 70, 78, 86, 90, 94
LOOKS = (("1", "Slow"), ("2", "Steady"), ("3", "Fast"))

LIVE_BANK = 0
FX_BANK = 1
CLIP_BANK, SCENE_BANK, LOOPER_BANK = 2, 3, 4     # the script knows them by name
BUTTONS = ("1", "2", "3", "4", "A", "B", "C", "D")


def session_button(d, bank, btn, label, number):
    """A button of the script's: its CC on the press, its light from the script."""
    number = str(number)
    d.cc(bank, btn, label, number, ch=CHANNEL)
    # Value 1 below 0: a test that never holds
    d.button(bank, btn, slot="B", CommandType="If",
             **{"KeyMode_(Key)": "Value <", "Number_(PC/CC/Note)": "1", "OnValue_(CC/PB)": "0"})
    d.cc(bank, btn, label, number, toggle="Y", ch=CHANNEL, slot="C")
    for slot, (value, look) in zip("DEF", LOOKS):
        d.button(bank, btn, slot=slot, CommandType="Listen",
                 **{"Number_(PC/CC/Note)": number, "OnValue_(CC/PB)": value, "OffValue_(CC)": "0",
                    "KeyMode_(Key)": look})
    d.instant_press(bank, btn)


def build():
    d = Demo()
    names = {LIVE_BANK: ("LIVE", "session"), FX_BANK: ("FX", "mapped"), CLIP_BANK: ("CLIP", "live"),
             SCENE_BANK: ("SCEN", "live"), LOOPER_BANK: ("LOPR", "live")}
    for btn, label, mods, key in KEYS:
        d.key(LIVE_BANK, btn, label, mods, key)
    d.cc(LIVE_BANK, "D", "TAP", CC_TAP, ch=CHANNEL)
    for btn, number, n in zip(BUTTONS, CC_FX, range(1, 9)):
        d.cc(FX_BANK, btn, f"FX{n}", number, toggle="Y", ch=CHANNEL)
    for i, btn in enumerate(BUTTONS):
        session_button(d, CLIP_BANK, btn, f"CL{i + 1}", CC_CLIP + i)
        session_button(d, SCENE_BANK, btn, f"SC{i + 1}", CC_SCENE + i)
    for i, (loop, stop) in enumerate(zip("1234", "ABCD")):
        session_button(d, LOOPER_BANK, loop, f"LP{i + 1}", CC_LOOPER + i)
        d.cc(LOOPER_BANK, stop, f"ST{i + 1}", str(CC_STOP + i), ch=CHANNEL)
        # Held, clear the loop; a tap stops it on the release
        d.long_press(LOOPER_BANK, stop, CommandType="CC",
                     **{"Channel_(PC/CC/Note/PB)": CHANNEL, "Number_(PC/CC/Note)": str(CC_CLEAR + i),
                        "OnValue_(CC/PB)": "127", "OffValue_(CC)": "0", "Toggle_(CC/PB/Note)": "N"})
        d.long_label(LOOPER_BANK, stop, f"CLR{i + 1}")
    for bank in (CLIP_BANK, SCENE_BANK, LOOPER_BANK):
        for slot, value in (("A", "127"), ("C", "0")):
            d.on_enter(bank, slot, CommandType="CC", **{"Channel_(PC/CC/Note/PB)": CHANNEL,
                       "Number_(PC/CC/Note)": CC_BANK, "OnValue_(CC/PB)": value})
        d.on_enter(bank, "B", CommandType="Leave")
    full_range_pedals(d)
    return d, names


def main() -> int:
    d, names = build()
    settings = global_settings("Ableton Live", CHANNEL, CC_EXP1, CC_EXP2, extra=(("Setlist_Mode", "Y"),))
    return write_template(OUT, d, names, settings,
                          "Ableton Live template, generated by make_ableton_live_template.py",
                          setlist=[LIVE_BANK, FX_BANK, CLIP_BANK, SCENE_BANK, LOOPER_BANK])


if __name__ == "__main__":
    sys.exit(main())
