#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the Sonicake Pocket Master / Smart Box template, python/templates/Sonicake_Pocket_Master.csv.

From geppo1988's fork (github.com/geppo1988/midi-commander-cfw, make_output_maps.py), on the
unit's stock MIDI map, channel 1, one bank:

  A B C D  presets P01-P04, 1 2 3 4 presets P05-P08: CC 1 with the preset's number, an
           exclusive group, so the lit one is the preset you are on; pressed lit, it loads
           the preset again
  long     the module of each button on or off: FX1 DRV AMP IR on A-D, EQ FX2 DLY RVB on
           1-4, CC 44-51, 127 / 0
  A+B      the tuner, CC 58, from bank 31
  EXP 1    CC 11, the Smart Box's expression; a Pocket Master has nothing on it
  EXP 2    CC 7, the preset volume, 0-100

    python3 python/make_sonicake_template.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib.templateMaker import NO_SEND, full_range_pedals, global_settings, write_template  # noqa: E402
from make_demo_config import Demo  # noqa: E402

OUT = os.path.join(HERE, "templates", "Sonicake_Pocket_Master.csv")
BANK = 0
SPARE = 31                      # the combo's list lives here
ORDER = (("A", 1), ("B", 2), ("C", 3), ("D", 4), ("1", 5), ("2", 6), ("3", 7), ("4", 8))
MODULES = {"A": ("FX1", "44"), "B": ("DRV", "45"), "C": ("AMP", "46"), "D": ("IR", "47"),
           "1": ("EQ", "48"), "2": ("FX2", "49"), "3": ("DLY", "50"), "4": ("RVB", "51")}
TUNER_CC = "58"


def build():
    d = Demo()
    for btn, n in ORDER:
        d.cc(BANK, btn, f"P{n:02d}", "1", on=str(n), off=NO_SEND, toggle="Y", ch="1")
        d.group(BANK, btn, 1)
        d.reload_when_lit(BANK, btn)
        label, cc = MODULES[btn]
        d.long_press(BANK, btn, CommandType="CC",
                     **{"Channel_(PC/CC/Note/PB)": "1", "Number_(PC/CC/Note)": cc, "OnValue_(CC/PB)": "127",
                        "OffValue_(CC)": "0", "Toggle_(CC/PB/Note)": "Y"})
        d.long_label(BANK, btn, label)
    d.cc(SPARE, "A", "TUNR", TUNER_CC, toggle="Y", ch="1")
    full_range_pedals(d)
    d.exp.loc[1, "Out_Max"] = "100"     # the preset volume, CC 7, goes up to 100
    combos = [{"Switches": "A+B", "Bank": str(BANK), "Run_Bank": str(SPARE), "Run_Button": "A", "Run_List": "Short"}]
    names = {BANK: ("PMSB", "PM / SB"), SPARE: ("SPAR", "combos")}
    return d, names, combos


def main() -> int:
    d, names, combos = build()
    settings = global_settings("Sonicake PM SB", "1", "11", "7")
    return write_template(OUT, d, names, settings, os.path.basename(__file__), combos=combos)


if __name__ == "__main__":
    sys.exit(main())
