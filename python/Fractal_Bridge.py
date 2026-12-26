#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A Fractal and the pedal, both ways: scenes, effects and presets by name.

    Fractal_Bridge.py                      the Fractal and the pedal on this computer
    Fractal_Bridge.py --effects "Drive 1,Delay 1,Reverb 1"   the effects FX switches, in order
    Fractal_Bridge.py --tuner "UM-ONE"     the port the Fractal's MIDI Out comes in by
    Fractal_Bridge.py --simulate           no Fractal: a made-up FM3 to try it with

For an Axe-Fx III, FM3, FM9 or AM4 connected to the computer over USB. Load the
bridge's template (python/templates/Fractal_Bridge.csv) on the pedal. The bridge
turns the buttons' CCs into Fractal's SysEx, with nothing to assign on the unit,
and asks it what it is doing: the scene's button and the effects that are on
are lit, whatever changed them, the buttons carry the scenes' and the effects'
names, and the preset and scene show on the display. What the pedal sends on
other channels, its expression pedals to begin with, goes on to the Fractal.
Ctrl+C stops it, and the LEDs go dark.

Exit status: 0 when stopped, 1 when the pedal is not connected.
"""
import argparse
import signal
import sys
import time

import mido

from OBS_Bridge import pedal_port
from lib.fractalBridge import CHANNEL, FX, FakeFractal, FractalBridge, effect_id
from lib.midiDevice import (MIDI_MANUF_ID, SYSEX_CMD_GET_STATE, SYSEX_RSP_GET_STATE, TEXT_PLACES,
                            parse_state, text_sysex)

RETRY = 3.0                 # seconds between looks for the Fractal's port
PORT_NAMES = ("axe-fx", "axefx", "fm3", "fm9", "am4", "fractal")


def fractal_port(names, wanted=None):
    """The first port whose name holds `wanted`, or one of Fractal's units'."""
    for n in names:
        if any(w in n.lower() for w in ([wanted.lower()] if wanted else PORT_NAMES)):
            return n
    return None


class Unit:
    """The Fractal's ports, opened again when it comes back; or a FakeFractal."""

    def __init__(self, wanted=None, fake=None):
        self.wanted = wanted
        self.fake = fake
        self.answers = []
        self.inport = self.outport = None

    def open(self) -> bool:
        if self.fake:
            return True
        self.close()
        in_name = fractal_port(mido.get_input_names(), self.wanted)
        out_name = fractal_port(mido.get_output_names(), self.wanted)
        if in_name is None or out_name is None:
            return False
        try:
            self.inport, self.outport = mido.open_input(in_name), mido.open_output(out_name)
        except (OSError, RuntimeError):
            self.close()
            return False
        return True

    def close(self):
        for port in (self.inport, self.outport):
            if port:
                port.close()
        self.inport = self.outport = None

    def send(self, data):
        if self.fake:
            self.answers += self.fake.receive(data)
        elif self.outport:
            self.outport.send(mido.Message.from_bytes(data))

    def received(self) -> list:
        if self.fake:
            out, self.answers = self.answers, []
            return out
        return [m.bytes() for m in self.inport.iter_pending()] if self.inport else []


class Session:
    """The bridge between its ports, a step at a time."""

    def __init__(self, bridge, unit, send_pedal, say):
        self.bridge = bridge
        self.unit = unit
        self.send_pedal = send_pedal
        self.say = say
        self.open = False
        self.next_try = 0.0
        self.waiting = False

    def _pass(self, both):
        fractal, pedal = both
        for m in fractal:
            self.unit.send(m)
        for m in pedal:
            self.send_pedal(m)

    def _wait(self):
        if not self.waiting:
            self.say("Waiting for the Fractal: connect it to this computer over USB. Ctrl+C stops.")
            self.send_pedal(text_sysex("no Fractal", self.bridge.place, "always"))
            self.waiting = True

    def step(self, from_pedal, from_tuner, now):
        if self.bridge.model is None and now >= self.next_try:
            # Not there, or there and silent: a port that was unplugged says nothing
            self.open = self.unit.open()
            self.next_try = now + RETRY
        if self.open:
            self._pass(self.bridge.ask(now))
        for m in self.unit.received() + from_tuner:
            self._pass(self.bridge.from_fractal(m, now))
        for m in from_pedal:
            if m[:3] == [0xF0, MIDI_MANUF_ID, SYSEX_RSP_GET_STATE]:
                try:                # which bank it was on before the bridge began
                    self._pass(self.bridge.set_page(parse_state(m[3:-1])["bank"]))
                except ValueError:
                    pass
                continue
            self._pass(self.bridge.from_pedal(m, now))
        for note in self.bridge.notes:
            self.say(note)
        self.bridge.notes.clear()
        if self.bridge.model is not None:
            if self.waiting:
                self.waiting = False
        elif now > self.next_try - RETRY + 1.0:
            self._wait()


def _interrupt(*_):
    raise KeyboardInterrupt


def main() -> int:
    parser = argparse.ArgumentParser(description="A Fractal from the pedal, and its scenes, effects and presets on it.")
    parser.add_argument("--effects", help="the effects the FX banks switch, in order, separated by commas: "
                                          "\"Drive 1,Delay 1\" (default: the ones each preset has)")
    parser.add_argument("--device", help="the Fractal's MIDI port, part of its name (default: found by itself)")
    parser.add_argument("--device-channel", type=int, default=1,
                        help="the Fractal's MIDI channel, for PRE- and PRE+ (default 1)")
    parser.add_argument("--tuner", help="the MIDI port the Fractal's MIDI Out comes in by, part of its name: "
                                        "the tuner's note goes out there, not over USB")
    parser.add_argument("--channel", type=int, default=CHANNEL, help=f"the template's MIDI channel (default {CHANNEL})")
    parser.add_argument("--place", default="small", choices=list(TEXT_PLACES),
                        help="where the preset and scene show (default small, the whole top line, small)")
    parser.add_argument("--midi", help="MIDI ports whose names hold this, in place of the pedal's (--list)")
    parser.add_argument("--simulate", action="store_true", help="a made-up FM3 in place of a real one")
    parser.add_argument("--list", action="store_true", help="list the MIDI ports and exit")
    args = parser.parse_args()

    if args.list:
        print("Inputs:\n  " + "\n  ".join(mido.get_input_names()))
        print("Outputs:\n  " + "\n  ".join(mido.get_output_names()))
        return 0
    try:
        effects = [effect_id(e) for e in args.effects.split(",") if e.strip()] if args.effects else []
        if len(effects) > FX:
            raise ValueError(f"at most {FX} effects")
        bridge = FractalBridge(args.channel, args.device_channel, args.place, effects)
    except ValueError as e:
        parser.error(str(e))

    in_name = pedal_port(mido.get_input_names(), args.midi)
    out_name = pedal_port(mido.get_output_names(), args.midi)
    if in_name is None or out_name is None:
        print(f"No MIDI port named {args.midi!r}" if args.midi else "The pedal is not connected")
        return 1
    tuner = None
    if args.tuner:
        name = next((n for n in mido.get_input_names() if args.tuner.lower() in n.lower()), None)
        if name is None:
            parser.error(f"no MIDI port named {args.tuner!r}: --list shows them")
        tuner = mido.open_input(name)

    unit = Unit(args.device, FakeFractal() if args.simulate else None)
    signal.signal(signal.SIGTERM, _interrupt)   # killed: the LEDs still go dark
    with mido.open_input(in_name) as inport, mido.open_output(out_name) as outport:
        def send_pedal(data):
            outport.send(mido.Message.from_bytes(data))

        session = Session(bridge, unit, send_pedal, lambda text: print(text, flush=True))
        try:
            send_pedal([0xF0, MIDI_MANUF_ID, SYSEX_CMD_GET_STATE, 0xF7])
            while True:
                session.step([m.bytes() for m in inport.iter_pending()],
                             [m.bytes() for m in tuner.iter_pending()] if tuner else [], time.monotonic())
                time.sleep(0.005)
        except KeyboardInterrupt:
            pass
        finally:
            for msg in bridge.stop():
                send_pedal(msg)
            unit.close()
            if tuner:
                tuner.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
