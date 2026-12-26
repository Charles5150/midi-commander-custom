#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OBS Studio from the pedal: scenes, record, stream and mute, their state back on it.

    OBS_Bridge.py                          OBS on this computer, no password
    OBS_Bridge.py --password secret        the password OBS shows
    OBS_Bridge.py --host 192.168.1.20      OBS on another computer
    OBS_Bridge.py --scenes "Cam,Screen,BRB" the scenes the buttons pick, in order
    OBS_Bridge.py --mic "Mic" --desktop "Music"   the inputs MIC and DESK mute

Load the OBS template (python/templates/OBS.csv) on the pedal, and in OBS
turn on Tools > WebSocket Server Settings > Enable WebSocket server (OBS 28
or later has it built in). The bridge turns the buttons' CCs into OBS's
requests, and OBS's changes into CCs that light the buttons: REC while it
records, LIVE while it streams, MIC while the microphone is muted, and the
program scene's button, whatever changed it. The scene's name shows on the
display's info line. When OBS closes the bridge waits for it to come back.
Ctrl+C stops it, and the LEDs go dark.

Exit status: 0 when stopped, 1 when the pedal is not connected, 2 when OBS
refuses the password.
"""
import argparse
import os
import signal
import sys
import time

import mido

from lib.midiDevice import PRODUCT_NAME, TEXT_PLACES, port_kind, text_sysex
from lib.obsBridge import AUTHENTICATION_FAILED, Closed, ObsBridge, WebSocket, identify

RETRY = 3.0                 # seconds between tries to reach OBS


def pedal_port(names, wanted=None):
    """A port whose name holds `wanted`, or the pedal's own (not its DIN one)."""
    if wanted:
        found = [n for n in names if wanted.lower() in n.lower()]
    else:
        found = sorted((n for n in names if PRODUCT_NAME in n and port_kind(n) != "din"),
                       key=lambda n: port_kind(n) != "pedal")
    return found[0] if found else None


class Refused(Exception):
    """OBS will not let the bridge in: the password."""


class Session:
    """One connection to OBS: Hello, Identify, then requests and events."""

    def __init__(self, ws, bridge, send_midi, say):
        self.ws = ws
        self.bridge = bridge
        self.send_midi = send_midi
        self.say = say
        self.sent = {}
        self.next_id = 0

    def request(self, kind, data):
        self.next_id += 1
        rid = f"{kind}-{self.next_id}"
        self.sent[rid] = (kind, data)
        self.ws.send({"op": 6, "d": {"requestType": kind, "requestId": rid, "requestData": data}})

    def identify(self, password, timeout=5.0):
        deadline = time.monotonic() + timeout
        hello = None
        while time.monotonic() < deadline:
            for m in self.ws.poll(0.1):
                if m.get("op") == 0 and hello is None:
                    hello = m["d"]
                    try:
                        self.ws.send(identify(hello, password))
                    except ValueError as e:
                        raise Refused(str(e))
                elif m.get("op") == 2:
                    return m["d"]
        raise TimeoutError("OBS did not answer")

    def start(self):
        for kind, data in self.bridge.start():
            self.request(kind, data)

    def step(self, midi_in, timeout=0.01):
        for m in self.ws.poll(timeout):
            for msg in self.bridge.from_obs(m, self.sent):
                self.send_midi(msg)
        for msg in midi_in():
            requests, back = self.bridge.from_pedal(msg)
            for kind, data in requests:
                self.request(kind, data)
            for b in back:
                self.send_midi(b)
        for note in self.bridge.notes:
            self.say(note)
        self.bridge.notes.clear()


def _interrupt(*_):
    raise KeyboardInterrupt


def main() -> int:
    parser = argparse.ArgumentParser(description="OBS Studio from the pedal, and its state back on it.")
    parser.add_argument("--host", default="localhost", help="the computer OBS runs on (default: this one)")
    parser.add_argument("--port", type=int, default=4455, help="OBS's WebSocket port (default 4455)")
    parser.add_argument("--password", default=os.environ.get("OBS_WEBSOCKET_PASSWORD", ""),
                        help="OBS's WebSocket password, if it has one (or OBS_WEBSOCKET_PASSWORD)")
    parser.add_argument("--channel", type=int, default=1, help="the template's MIDI channel (default 1)")
    parser.add_argument("--scenes", help="the scenes buttons 1-4, then 1-4 of the next bank, pick, "
                                         "separated by commas (default: OBS's first eight, top first)")
    parser.add_argument("--mic", default="Mic/Aux", help="the input MIC mutes (default Mic/Aux)")
    parser.add_argument("--desktop", default="Desktop Audio", help="the input DESK mutes (default Desktop Audio)")
    parser.add_argument("--place", default="info", choices=list(TEXT_PLACES),
                        help="where the scene's name shows (default info, right of the bank's name)")
    parser.add_argument("--midi", help="MIDI ports whose names hold this, in place of the pedal's (--list)")
    parser.add_argument("--list", action="store_true", help="list the MIDI ports and exit")
    args = parser.parse_args()

    if args.list:
        print("Inputs:\n  " + "\n  ".join(mido.get_input_names()))
        print("Outputs:\n  " + "\n  ".join(mido.get_output_names()))
        return 0
    if not 1 <= args.channel <= 16:
        parser.error("--channel is 1 to 16")
    if not 1 <= args.port <= 65535:
        parser.error("--port is 1 to 65535")
    scenes = [s.strip() for s in args.scenes.split(",") if s.strip()] if args.scenes else None

    in_name = pedal_port(mido.get_input_names(), args.midi)
    out_name = pedal_port(mido.get_output_names(), args.midi)
    if in_name is None or out_name is None:
        print(f"No MIDI port named {args.midi!r}" if args.midi else "The pedal is not connected")
        return 1

    bridge = ObsBridge(args.channel, args.mic, args.desktop, args.place, scenes)
    signal.signal(signal.SIGTERM, _interrupt)   # killed: the LEDs still go dark
    with mido.open_input(in_name) as inport, mido.open_output(out_name) as outport:
        def send_midi(data):
            outport.send(mido.Message.from_bytes(data))

        def midi_in():
            return [m.bytes() for m in inport.iter_pending()]

        say = lambda text: print(text, flush=True)  # noqa: E731
        where = f"{args.host}:{args.port}"
        try:
            waiting = False
            while True:
                try:
                    ws = WebSocket.connect(args.host, args.port)
                except OSError:
                    if not waiting:
                        say(f"Waiting for OBS at {where}: Tools > WebSocket Server Settings, "
                            "Enable WebSocket server. Ctrl+C stops.")
                        send_midi(text_sysex("no OBS", args.place, "always"))
                        waiting = True
                    midi_in()                       # presses while OBS is away go nowhere
                    time.sleep(RETRY)
                    continue
                session = Session(ws, bridge, send_midi, say)
                try:
                    found = session.identify(args.password)
                    say(f"Connected to OBS at {where} (obs-websocket RPC {found.get('negotiatedRpcVersion')}), "
                        f"pedal on {in_name}. Ctrl+C stops.")
                    waiting = False
                    session.start()
                    while True:
                        session.step(midi_in)
                except Refused as e:
                    say(str(e))
                    return 2
                except Closed as e:
                    if e.code == AUTHENTICATION_FAILED:
                        say("OBS refused the password: it is in Tools > WebSocket Server Settings > Show Connect Info")
                        return 2
                    say("OBS closed the connection")
                except (OSError, TimeoutError) as e:
                    say(f"Lost OBS: {e}")
                finally:
                    ws.close()
                for msg in bridge.stop():
                    send_midi(msg)
                send_midi(text_sysex("no OBS", args.place, "always"))
                waiting = True
                time.sleep(RETRY)
        except KeyboardInterrupt:
            pass
        finally:
            for msg in bridge.stop():
                send_midi(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
