"""Run one of the tests made for the pedal, Stress_Test, Latency_Test or
Endurance_Test, on the simulated pedal of stress.test.mjs, which starts this:

    python3 stress_on_sim.py Stress_Test --seed 1

The simulator is at the other end of stdin and stdout. "s 90 3c 64" is a
message to the pedal, in hex; "r 5" runs it 5 ms, and the answer is a line of
JSON with the messages it sent. Time is the simulator's, so a run of a minute
and a half takes a couple of seconds. What the test prints goes to stderr.
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "python"))
import mido  # noqa: E402

import lib.midiDevice as midi_device  # noqa: E402

pipe, sys.stdout = sys.stdout, sys.stderr


class SimTime:
    """The time module as far as the tests use it."""

    def __init__(self):
        self.now = 0.0
        self.ran = 0            # ms the simulator has run
        self.arrived = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        ms = int(self.now * 1000 + 1e-6) - self.ran
        if ms <= 0:
            return
        self.ran += ms
        print(f"r {ms}", file=pipe, flush=True)
        self.arrived += [mido.Message.from_bytes(bytes.fromhex(m)) for m in json.loads(sys.stdin.readline())]


clock = SimTime()


class SimPort:
    name = "MIDI Commander (simulated)"

    def poll(self):
        if not clock.arrived:
            clock.sleep(0.0001)     # so that a loop that only polls gets its answer
        return clock.arrived.pop(0) if clock.arrived else None

    def send(self, msg):
        print("s " + msg.hex(), file=pipe)

    def close(self):
        pass


class SimPedal(midi_device.MidiCommander):
    def __enter__(self):
        self.inport = self.outport = SimPort()
        return self


tool = importlib.import_module(sys.argv[1])
for module in (midi_device, tool, sys.modules["Stress_Test"]):
    module.time = clock
tool.MidiCommander = SimPedal
if hasattr(tool, "STACK_MIN"):
    tool.STACK_MIN = 0      # the simulator does not measure its stack
sys.argv = sys.argv[1:]
sys.exit(tool.main())
