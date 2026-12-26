#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The names of an Element session's graphs, as the pedal's preset names.

    python3 Element_Names.py "My Set.els"                  list the graphs
    python3 Element_Names.py "My Set.els" --csv my.csv     put their names in my.csv
    python3 Element_Names.py "My Set.els" --csv templates/Element.csv -o my.csv

Each graph's name goes in Preset_Names under its MIDI Program, so a `$N` in a
label or a bank's info line shows the graph the pedal selected. Names of other
programs already in the CSV are kept; --replace drops them. The session is
only read.

Exit status: 0 when done, 2 when the session or the CSV cannot be read.
"""
import argparse
import sys

from lib.configCsv import read_whole_config, write_sections
from lib.elementSession import session_graphs
from lib.mainstageConcert import shown, with_names
from lib.configPacker import PRESET_NAME_COUNT


def graph_names(graphs: list) -> tuple:
    """({program: name} for the pedal, [notes on the graphs left out]), the
    programs in the notes as Element's window counts them, from 1."""
    names, notes = {}, []
    for g in graphs:
        if g.program is None or g.program >= PRESET_NAME_COUNT:
            notes.append(f"{g.name}: no MIDI Program, left out")
        elif g.program in names:
            notes.append(f"{g.name}: MIDI Program {g.program + 1} is {names[g.program]}'s too, left out")
        else:
            names[g.program] = g.name
    return names, notes


def main(args: argparse.Namespace) -> int:
    try:
        names, notes = graph_names(session_graphs(args.session))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    for program in sorted(names):
        print(f"MIDI Program {program + 1:3}  {shown(names[program]):8}  {names[program]}")
    for note in notes:
        print(f"note: {note}")
    if not names:
        print("no graph has a MIDI Program: give each one its own in Element's graph settings, and save the session")
    if not args.csv:
        return 0
    try:
        sections = read_whole_config(args.csv)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    sections["Preset_Names"] = with_names(sections.get("Preset_Names"), names, args.replace)
    out = args.output or args.csv
    try:
        write_sections(out, sections, f"Preset names from {args.session}")
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"{len(names)} names written to {out}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="An Element session's graph names, as the pedal's preset names.")
    parser.add_argument("session", help="the .els file")
    parser.add_argument("--csv", help="the configuration CSV to put the names in")
    parser.add_argument("-o", "--output", help="write to this CSV instead of changing --csv")
    parser.add_argument("--replace", action="store_true", help="drop the names of other programs")
    sys.exit(main(parser.parse_args()))
