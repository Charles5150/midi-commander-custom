#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AbleSet from the pedal: songs, sections, play, loop, and the names on it.

    AbleSet_Bridge.py                          AbleSet on this computer
    AbleSet_Bridge.py --host 192.168.1.20      AbleSet on another computer

Load the AbleSet template (python/templates/AbleSet.csv) on the pedal and
open AbleSet, Standard or Pro, which takes OSC on port 39051. The bridge
turns the buttons' CCs into AbleSet's OSC commands, and AbleSet's state into
CCs that light the buttons: PLAY while Live plays, LOOP while the loop is on,
and the song playing's button. The song's and the section's names show on
the display's top line, "Lights Out / Chorus". When AbleSet goes quiet the bridge asks
again until it answers. Ctrl+C stops it, and the LEDs go dark.

Exit status: 0 when stopped, 1 when the pedal is not connected, 2 when the
port to listen on is taken.
"""
import argparse
import signal
import socket
import sys
import time

import mido

from OBS_Bridge import pedal_port
from lib.ablesetBridge import ABLESET_PORT, AbleSetBridge, osc_parse
from lib.midiDevice import TEXT_PLACES, text_sysex

QUIET = 5.0                 # seconds without a word from AbleSet before asking again; it beats every 2
LISTEN_PORT = 39061         # where the bridge hears AbleSet


def _interrupt(*_):
    raise KeyboardInterrupt


def main() -> int:
    parser = argparse.ArgumentParser(description="AbleSet from the pedal, and its songs and sections on it.")
    parser.add_argument("--host", default="127.0.0.1", help="the computer AbleSet runs on (default: this one)")
    parser.add_argument("--port", type=int, default=ABLESET_PORT, help=f"AbleSet's OSC port (default {ABLESET_PORT})")
    parser.add_argument("--listen", type=int, default=LISTEN_PORT,
                        help=f"the port AbleSet sends its state to (default {LISTEN_PORT})")
    parser.add_argument("--channel", type=int, default=1, help="the template's MIDI channel (default 1)")
    parser.add_argument("--place", default="small", choices=list(TEXT_PLACES),
                        help="where the song and section show (default small, the whole top line, small)")
    parser.add_argument("--midi", help="MIDI ports whose names hold this, in place of the pedal's (--list)")
    parser.add_argument("--list", action="store_true", help="list the MIDI ports and exit")
    args = parser.parse_args()

    if args.list:
        print("Inputs:\n  " + "\n  ".join(mido.get_input_names()))
        print("Outputs:\n  " + "\n  ".join(mido.get_output_names()))
        return 0
    if not 1 <= args.channel <= 16:
        parser.error("--channel is 1 to 16")
    if not (1 <= args.port <= 65535 and 1 <= args.listen <= 65535):
        parser.error("--port and --listen are 1 to 65535")

    in_name = pedal_port(mido.get_input_names(), args.midi)
    out_name = pedal_port(mido.get_output_names(), args.midi)
    if in_name is None or out_name is None:
        print(f"No MIDI port named {args.midi!r}" if args.midi else "The pedal is not connected")
        return 1

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.bind(("0.0.0.0", args.listen))
    except OSError as e:
        print(f"Cannot listen on port {args.listen}: {e}; pick another with --listen")
        return 2
    sock.settimeout(0.01)
    ableset = (args.host, args.port)
    bridge = AbleSetBridge(args.channel, args.place)
    signal.signal(signal.SIGTERM, _interrupt)   # killed: the LEDs still go dark
    with mido.open_input(in_name) as inport, mido.open_output(out_name) as outport:
        def send_midi(data):
            outport.send(mido.Message.from_bytes(data))

        def send_osc(packets):
            for p in packets:
                try:
                    sock.sendto(p, ableset)
                except OSError:
                    pass            # no route yet: asked again after the next silence

        say = lambda text: print(text, flush=True)  # noqa: E731
        where = f"{args.host}:{args.port}"
        heard = None                # when AbleSet last said something
        asked = 0.0
        try:
            while True:
                now = time.monotonic()
                if heard is not None and now - heard > QUIET:
                    say("AbleSet went quiet")
                    for msg in bridge.stop():
                        send_midi(msg)
                    heard = None
                if heard is None and now - asked > QUIET:
                    if asked == 0.0:
                        say(f"Waiting for AbleSet at {where}. Ctrl+C stops.")
                    send_midi(text_sysex("no AbleSet", args.place, "always"))
                    send_osc(bridge.start(args.listen))
                    asked = now
                try:
                    data, _ = sock.recvfrom(65536)
                except socket.timeout:
                    data = None
                except OSError:
                    data = None     # a refused send comes back here on some systems
                if data:
                    try:
                        messages = osc_parse(data)
                    except ValueError:
                        messages = []
                    if messages and heard is None:
                        say(f"Connected to AbleSet at {where}, pedal on {in_name}. Ctrl+C stops.")
                        send_midi(text_sysex("", args.place, "always"))
                    if messages:
                        heard = time.monotonic()
                    for address, values in messages:
                        for msg in bridge.from_ableset(address, values):
                            send_midi(msg)
                for m in inport.iter_pending():
                    packets, back = bridge.from_pedal(m.bytes())
                    send_osc(packets)       # even unheard: AbleSet may hear what it does not answer
                    for b in back:
                        send_midi(b)
        except KeyboardInterrupt:
            pass
        finally:
            for msg in bridge.stop():
                send_midi(msg)
            sock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
