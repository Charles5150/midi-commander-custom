// pedal.js's choice of slot, against a make believe pedal that answers
// SELECT_SLOT as a given firmware would. The same rules as select_slot in
// python/lib/slotIO.py. Run from the repository root: node --test web/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { CMD, Pedal, Timeout, Gone, parseState, parseSelfTest, SelfTestTally, selfTestLeds, versionBehind } from "../pedal.js";

// answer(slot) gives [target, active, valid mask] for a SELECT_SLOT of slot
// (0x7f to only ask), or null for no answer
function fakePedal(answer, version = "1.67") {
  const pedal = Object.create(Pedal.prototype);
  pedal.asked = [];
  pedal.ask = async (data) => {
    if (data[0] === CMD.GET_VERSION) return [...version].map((c) => c.charCodeAt(0));
    pedal.asked.push(data[1]);
    const a = answer(data[1]);
    if (!a) throw new Timeout("no answer");
    return a;
  };
  return pedal;
}

const current = (active, valid) => {
  let target = active;
  return (s) => { if (s !== 0x7f) target = s; return [target, active, valid]; };
};

test("a SysEx the pedal sends goes to the monitor, its answers do not", () => {
  const pedal = new Pedal(new EventTarget(), new EventTarget(), null);
  const seen = [];
  pedal.onMessage = (m) => seen.push(m);
  const mmc = [0xf0, 0x7f, 0x7f, 0x06, 0x02, 0xf7];
  for (const m of [[0xb0, 1, 2], mmc, [0xf0, 0x7d, 59, 49, 0xf7]]) pedal._receive(m);
  assert.deepEqual(seen, [[0xb0, 1, 2], mmc]);
  assert.deepEqual(pedal.queue, [[0x7d, 59, 49]]);
});

test("a slot is asked for by number and taken as the pedal answers it", async () => {
  const pedal = fakePedal(current(1, 0b0111));
  assert.deepEqual(await pedal.useSlot(2), { target: 2, active: 1, valid: [0, 1, 2] });
  assert.deepEqual(await pedal.useSlot(null), { target: 1, active: 1, valid: [0, 1, 2] });
  assert.deepEqual(pedal.asked, [0x7f, 2, 0x7f, 1], "the active slot asked for, never assumed");
});

test("a slot the pedal did not take is refused", async () => {
  const pedal = fakePedal((s) => [0, 0, 0b0011]);
  await assert.rejects(pedal.useSlot(1), /did not accept slot 2/);
});

test("firmware before 0.24 has slot 1 only", async () => {
  const pedal = fakePedal(() => null, "0.23");
  assert.deepEqual(await pedal.useSlot(null), { target: 0, active: 0, valid: [0], single: true });
  assert.deepEqual(await pedal.useSlot(0), { target: 0, active: 0, valid: [0], single: true });
  await assert.rejects(pedal.useSlot(2), /single configuration; slots need 0.24/);
});

test("a lost answer is asked for again, never taken for old firmware", async () => {
  const answer = current(0, 0b1111);
  let asks = 0;
  const pedal = fakePedal((s) => (++asks === 3 ? null : answer(s)));
  await pedal.useSlot(2);          // the look before a write leaves the pedal pointing here
  assert.deepEqual(await pedal.useSlot(0), { target: 0, active: 0, valid: [0, 1, 2, 3] });
  assert.deepEqual(pedal.asked, [0x7f, 2, 0x7f, 0x7f, 0]);
  await assert.rejects(fakePedal(() => null).useSlot(0), Timeout, "newer firmware that never answers");
});

test("a late answer does not pass for the next block's", async () => {
  // Block 0's answer comes once the wait for it is over, and block 1 is lost once
  const pedal = Object.create(Pedal.prototype);
  const flash = new Map();
  let lost = false, given = false;
  Object.assign(pedal, { queue: [], waiters: [], pause: 0 });
  const say = (...d) => pedal._receive([0xf0, 0x7d, ...d, 0xf7]);
  const waitFor = pedal.waitFor;
  pedal.waitFor = (rsp, ms, accept) => waitFor.call(pedal, rsp, Math.min(ms, 60), accept);
  pedal.output = { send: ([, , cmd, hi, lo, ...nibbles]) => {
    if (cmd === CMD.ERASE_FLASH) { setTimeout(() => say(CMD.RSP_ERASE_FLASH)); return; }
    if (cmd === CMD.READ_FLASH) {
      setTimeout(() => {
        if (!given) { given = true; say(CMD.RSP_WRITE_FLASH); }
        say(CMD.RSP_READ_FLASH, hi, lo, ...(flash.get(lo) || Array(32).fill(15)));
      });
      return;
    }
    if (lo === 1 && !lost) { lost = true; return; }
    flash.set(lo, nibbles.slice(0, 32));
    if (lo !== 0) setTimeout(() => say(CMD.RSP_WRITE_FLASH));
  } };
  const image = new Uint8Array(48).fill(0x11);
  await pedal.writeImage("1.67", image, image);
  assert.deepEqual([...flash.keys()].sort(), [0, 1, 2]);
});

test("an error other than no answer is not taken for old firmware", async () => {
  const pedal = Object.create(Pedal.prototype);
  pedal.ask = async () => { throw new Error("port gone"); };
  await assert.rejects(pedal.useSlot(0), /port gone/);
});

test("once the pedal is unplugged nothing is sent to it, and nobody waits for it", async () => {
  // Plugged in again it is on the same port: an erase sent there went through,
  // its answer unheard, and the slot was left empty
  const sent = [];
  const pedal = new Pedal(new EventTarget(), new EventTarget(), { send: (m) => sent.push(m) });
  const asking = pedal.useSlot(2);
  assert.equal(sent.length, 1);
  pedal.close();
  await assert.rejects(asking, Gone, "not taken for firmware with no slots");
  const image = new Uint8Array(48).fill(0x11);
  await assert.rejects(pedal.useSlot(0), Gone);
  await assert.rejects(pedal.writeImage("1.67", image, image), /disconnected/);
  pedal.reset();
  assert.equal(sent.length, 1);
});

test("the bank Bank Up and Down are previewing is read from the state, none as 7F", () => {
  const state = (preview) => [3, 0, 1, 0, ..."SONG".split("").map((c) => c.charCodeAt(0)), ...Array(32).fill(0x20),
    ...Array(10).fill(0), 0, 0, 0, ...Array(8).fill(0), 0, preview, ...Array(8).fill(0)];
  assert.equal(parseState(state(5)).preview, 5);
  assert.equal(parseState(state(0x7f)).preview, null);
  assert.equal(parseState(state(5).slice(0, 62)).preview, null, "older firmware sends none");
  assert.equal(parseState(state(5)).bankName, "SONG");
  assert.deepEqual(parseState(state(5)).toggles.slice(0, 2), [true, false]);
});

// The MIDIAccess of the iOS Web MIDI browsers (Web MIDI Browser's polyfill):
// port maps whose values() is not iterable, one listener list shared by every
// port, called with this = the port that received, thenables for Promises
function iosAccess(names) {
  const listeners = [];
  const port = (name, type) => ({
    name, type, id: `${type}-${name}`,
    addEventListener: (t, f) => listeners.push(f),
    removeEventListener: (t, f) => listeners.splice(listeners.indexOf(f), 1),
    open() { return { then: (ok) => setTimeout(() => ok(this), 0) }; },
    receive(data) { listeners.forEach((f) => f.call(this, { data })); },
  });
  const map = (list) => ({ size: list.length, forEach: (cb) => list.forEach((p) => cb(p)), values: () => ({ next: () => ({ done: true }) }) });
  const inputs = names.map((n) => port(n, "input"));
  return { inputs: map(inputs), outputs: map(names.map((n) => port(n, "output"))), addEventListener() {}, removeEventListener() {}, list: inputs };
}

test("the pedal is found and heard through the iOS browsers' Web MIDI, other inputs not", async () => {
  const access = iosAccess(["Keys", "MIDI Commander Custom"]);
  const pedal = await Pedal.open(access);
  assert.equal(pedal.input.name, "MIDI Commander Custom");
  const heard = [];
  pedal.onMessage = (m) => heard.push(m);
  access.list[0].receive([0x90, 60, 100]);
  access.list[1].receive([0xb0, 7, 64]);
  assert.deepEqual(heard, [[0xb0, 7, 64]]);
});

test("MIDI without SysEx is refused, saying so", async () => {
  const access = iosAccess(["MIDI Commander Custom"]);
  access.sysexEnabled = false;
  await assert.rejects(Pedal.open(access), /without SysEx/);
});

// The same answers through python/lib/selfTest.py and pedal.js say the same
test("the self-test says what the Python tools say", () => {
  const answers = [
    [...Array(10)].flatMap((_, i) => [i === 9 ? 0 : 120, 0]).concat([0, 4]),   // Bank Up down
    [...Array(10)].flatMap((_, i) => [i === 9 ? 0 : 5, i === 1 ? 3 : 0]).concat([0, 4]),
  ];
  const pedals = [2000, 2003, 2900, 2005, 2008].map((v) => [[v, 64], [10, 0]]);
  const js = new SelfTestTally();
  answers.forEach((a) => js.add(parseSelfTest(a)));
  pedals.forEach((p) => js.addPedals(p));
  const script = [
    "import json, sys",
    "from lib.midiDevice import parse_self_test",
    "from lib.selfTest import Tally, led_mask",
    "a, p = json.loads(sys.argv[1])",
    "t = Tally()",
    "[t.add(parse_self_test(x)) for x in a]",
    "[t.add_pedals(x) for x in p]",
    "print(json.dumps([t.report(), t.presses, [led_mask(s / 10 + 0.05) for s in range(50)]]))",
  ].join("\n");
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
  const out = execFileSync(process.env.PYTHON || "python3", ["-c", script, JSON.stringify([answers, pedals])], { cwd: path.join(root, "python") });
  const [report, presses, leds] = JSON.parse(out);
  assert.deepEqual(js.report(), report);
  assert.deepEqual(js.presses, presses);
  assert.equal(js.presses[0], 133, "past the 7 bits");
  assert.deepEqual([...Array(50)].map((_, s) => selfTestLeds(s * 100 + 50)), leds);
});

test("versionBehind: an older pedal, as lib/firmwareRelease.py says", () => {
  assert.ok(versionBehind("1.45", "1.47"));
  assert.ok(versionBehind("0.99", "1.0"));
  assert.ok(versionBehind("1.9", "1.47"));
  assert.ok(!versionBehind("1.47", "1.47"));
  assert.ok(!versionBehind("1.48", "1.47"));
  assert.ok(!versionBehind("1.45-cfw.1", "1.45"));
  assert.ok(versionBehind("1.45-cfw.1", "v1.46"));
  assert.ok(!versionBehind("unknown", "1.47"));
  assert.ok(!versionBehind("1.45", null));
});
