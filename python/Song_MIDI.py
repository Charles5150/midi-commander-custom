#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The MIDI BandHelper or OnSong sends when a song is loaded, in hex, ready to
paste: the pedal's change to that song's bank and its title on the display, or
the title alone for a song no bank carries (lib/setlistImport.py). Bank and
title together need firmware 1.64; before it, the bank's own name shows.

    python3 Song_MIDI.py --csv my.csv                       the songs of setlist 1
    python3 Song_MIDI.py friday.csv --csv my.csv            the songs of an export
    python3 Song_MIDI.py friday.txt --csv my.csv -o midi.txt
    python3 Song_MIDI.py friday.txt                         titles only, no configuration

How the pedal is taken to the song follows Change bank from MIDI in the
configuration: PC or CC send the bank's number, Song PC or Song CC the song's
place in the setlist (--list, 1 unless given) when Follow the setlist is on.
A song is found in a bank by its name, as Setlist_Import finds it. The
configuration is only read.

Exit status: 0 when done, 2 when a file cannot be read or has no songs.
"""
import argparse
import os
import sys

from lib.configCsv import read_whole_config
from lib.setlistImport import midi_text, read_songs, setlist_songs, song_midi


def main(args: argparse.Namespace) -> int:
    if not args.setlist and not args.csv:
        print("error: give a setlist, a configuration (--csv) or both", file=sys.stderr)
        return 2
    if not 1 <= args.list <= 4:
        print(f"error: the setlist must be 1-4, not {args.list}", file=sys.stderr)
        return 2
    try:
        sections = read_whole_config(args.csv) if args.csv else {}
        banks = None
        if args.setlist:
            with open(args.setlist, "rb") as f:
                songs = read_songs(f.read(), os.path.basename(args.setlist))
        else:
            songs, banks = setlist_songs(sections, args.list)
        if not songs:
            raise ValueError(f"no songs in {args.setlist or f'setlist {args.list}'}")
        rows, notes = song_midi(sections, songs, args.list, banks=banks)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    text = midi_text(rows)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(f"{len(rows)} songs written to {args.output}")
    else:
        print(text, end="")
    for n in notes:
        print(f"note: {n}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The MIDI a song sends from BandHelper or OnSong, in hex.")
    parser.add_argument("setlist", nargs="?", help="a setlist export: CSV, HTML or text, a song a line")
    parser.add_argument("--csv", help="the configuration: how the pedal changes bank, and the banks' names")
    parser.add_argument("--list", type=int, default=1, help="the setlist, 1-4 (default 1)")
    parser.add_argument("-o", "--output", help="write the messages to this file")
    sys.exit(main(parser.parse_args()))
