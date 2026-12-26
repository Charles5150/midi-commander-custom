#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Load a configuration CSV onto the Midi Commander over USB MIDI SysEx."""
import argparse
import sys

from lib.bankSelect import warning as cut_banks
from lib.configCsv import read_whole_config
from lib.configDiff import config_sections
from lib.firmwareNeeds import warning
from lib.midiDevice import (
    SYSEX_CMD_RESET,
    CONFIG_SLOTS,
    DeviceNotFound,
    DeviceTimeout,
    MidiCommander,
)
from lib.slotIO import FlashWriteError, SlotError, WriteCutShort, pack_sections, select_slot, write_image


def main(args: argparse.Namespace) -> int:
    try:
        sections = read_whole_config(args.csv_file)
        config, flash_contents = pack_sections(sections)
    except ValueError as e:
        # 2: the configuration itself is wrong, whatever the pedal
        print(f"ERROR: {e}")
        return 2
    except Exception as e:  # noqa: BLE001
        print(f"Error parsing {args.csv_file}: {e}")
        return 2

    content_size = len(flash_contents)
    print(f"Flash content is {content_size} bytes = {content_size / 1024} kB")

    for line in cut_banks(sections):
        print(line)

    if not args.yes:
        ans = input("Continue? (y/N) ").lower().strip()
        if ans != "y":
            return 1

    def progress(done, total):
        print(f"Writing Flash Chunk: {done}/{total}")

    try:
        with MidiCommander() as dev:
            try:
                target, active, _ = select_slot(dev, None if args.slot is None else args.slot - 1)
            except SlotError as e:
                print(f"ERROR: {e}")
                return 1
            print(f"Writing configuration slot {target + 1} "
                  f"(the pedal is running slot {active + 1})")

            try:
                version = dev.get_version()
            except DeviceTimeout:
                version = ""        # too old to say: write_image copes
            too_old = warning(config_sections(sections), version)
            if too_old:
                print("\n".join(too_old))
                if not args.yes and input("Write it anyway? (y/N) ").lower().strip() != "y":
                    return 1

            write_image(dev, config, flash_contents, log=print, progress=progress)

            print("Finished, resetting device...")
            dev.send([SYSEX_CMD_RESET])
    except DeviceNotFound as e:
        print(f"No matching MIDI device found: {e}")
        return 1
    except WriteCutShort as e:
        print(f"ERROR: {e}. The slot is incomplete: flash it again.")
        return 4
    except DeviceTimeout as e:
        print(f"Device stopped responding: {e}")
        return 3
    except FlashWriteError as e:
        print(f"ERROR: {e}. The slot is incomplete: flash it again.")
        return 4

    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description="Write a configuration CSV to the Midi Commander over USB. "
        "Make one with the configurator, Flash_to_CSV.py or a make_*_template.py script.",
    )
    p.add_argument(
        "csv_file",
        help="the configuration CSV, as the configurator saves it",
    )
    p.add_argument(
        "--slot",
        type=int,
        choices=range(1, CONFIG_SLOTS + 1),
        help="Configuration slot to write, 1-4. Defaults to the one the pedal is running.",
    )
    p.add_argument(
        "--yes",
        "-y",
        action="store_true",
        help="Skip confirmation prompt",
    )
    sys.exit(main(p.parse_args()))
