#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A setlist exported from BandHelper, OnSong, AbleSet or any app, or a text
file with a song a line, as one of the pedal's setlists (lib/setlistImport.py).

    python3 Setlist_Import.py friday.csv                        list the songs read
    python3 Setlist_Import.py friday.csv --csv my.csv           setlist 1 of my.csv
    python3 Setlist_Import.py friday.txt --csv my.csv --list 2 --name FRIDAY -o new.csv

Each song goes to the bank whose name it carries, or else to a free bank named
after it (--no-new-banks leaves it out instead). A song's BPM, when the export
has one, becomes the tempo its bank sets on entering (--no-tempo leaves it).

Exit status: 0 when done, 2 when a file cannot be read or has no songs.
"""
import argparse
import os
import sys

from lib.configCsv import read_whole_config, write_sections
from lib.setlistImport import import_setlist, read_songs


def main(args: argparse.Namespace) -> int:
    try:
        with open(args.setlist, "rb") as f:
            songs = read_songs(f.read(), os.path.basename(args.setlist))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not songs:
        print(f"error: no songs in {args.setlist}", file=sys.stderr)
        return 2
    if not args.csv:
        for i, s in enumerate(songs, 1):
            print(f"{i:2}  {s.title}" + (f"  ({s.bpm} BPM)" if s.bpm else ""))
        return 0
    try:
        sections = read_whole_config(args.csv)
        name = args.name if args.name is not None else os.path.splitext(os.path.basename(args.setlist))[0]
        out_sections, places, notes = import_setlist(
            sections, songs, args.list, name, new_banks=not args.no_new_banks, tempo=not args.no_tempo)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    for i, (song, bank, how) in enumerate(places, 1):
        where = f"bank {bank:2}" + (" (new)" if how == "new" else "") if bank is not None else "no bank"
        print(f"{i:2}  {where:15} {song.title}" + (f"  ({song.bpm} BPM)" if song.bpm and not args.no_tempo else ""))
    for n in notes:
        print(f"note: {n}")
    out = args.output or args.csv
    try:
        write_sections(out, out_sections, f"Setlist {args.list} imported from {os.path.basename(args.setlist)}")
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"Setlist {args.list} written to {out}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A setlist export as one of the pedal's setlists.")
    parser.add_argument("setlist", help="the setlist: CSV, HTML or text, a song a line")
    parser.add_argument("--csv", help="the configuration CSV to put it in")
    parser.add_argument("-o", "--output", help="write to this CSV instead of changing --csv")
    parser.add_argument("--list", type=int, default=1, help="the setlist it replaces, 1-4 (default 1)")
    parser.add_argument("--name", help="the setlist's name, 8 characters (default: the file's name)")
    parser.add_argument("--no-new-banks", action="store_true", help="leave out songs no bank is named for")
    parser.add_argument("--no-tempo", action="store_true", help="leave the banks' tempo as it is")
    sys.exit(main(parser.parse_args()))
