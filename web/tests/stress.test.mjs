// The tests that work the pedal hard, python/Stress_Test.py, Latency_Test.py
// and Endurance_Test.py, run on the simulated pedal (stress_on_sim.py): they
// are only run by hand before a release, and follow the demo configuration,
// which changes. Needs what sim.test.mjs needs.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { execFileSync, spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { Simulator } from "../sim.js";
import { Pedal } from "../pedal.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../..");
const python = process.env.PYTHON || "python3";
const module = new WebAssembly.Module(fs.readFileSync(path.join(root, "web/pedal-sim.wasm")));
const firmwareVersion = /FIRMWARE_VERSION\s+"([^"]+)"/.exec(fs.readFileSync(path.join(root, "firmware/Core/Inc/main.h"), "utf8"))[1];

function boot(flash) {
  const sim = new Simulator(module, { persist: false });
  if (flash) sim.flash = Uint8Array.from(flash);
  sim.start();
  clearInterval(sim.timer);
  clearInterval(sim.saveTimer);
  sim.run(1300);
  return sim;
}

// The flash of a simulated pedal with the demo in slot 1; `tweak` is Python
// run on its sections `d` before they are packed
async function demoFlash(tweak = "") {
  const script = `import json
from lib.configCsv import read_config_csv
from lib.slotIO import pack_sections
d = read_config_csv('demo-all-features.csv')
${tweak}
print(json.dumps([bytes(part).hex() for part in pack_sections(d)]))`;
  const out = execFileSync(python, ["-c", script], { cwd: path.join(root, "python") });
  const [config, image] = JSON.parse(out).map((hex) => Uint8Array.from(Buffer.from(hex, "hex")));
  const sim = boot();
  const pedal = await Pedal.open(sim.access);
  pedal.pause = 0;
  const clock = setInterval(() => sim.run(5), 1);
  try {
    await pedal.selectSlot(0);
    await pedal.writeImage(firmwareVersion, config, image);
  } finally { clearInterval(clock); }
  pedal.reset();
  await null;
  sim.run(10);
  return sim.flash;
}

// Runs one of the tools on a simulated pedal: { code, text }, what it printed
async function run(t, flash, ...args) {
  const sim = boot(flash);
  const output = [...sim.access.outputs.values()][0];
  let sent = [];
  sim.access.inputs.values().next().value.addEventListener("midimessage", (e) => sent.push(Buffer.from(e.data).toString("hex")));
  const child = spawn(python, [path.join(here, "stress_on_sim.py"), ...args]);
  t.after(() => child.kill());
  const closed = new Promise((done) => child.on("close", done));
  let text = "";
  child.stderr.on("data", (d) => { text += d; });
  for await (const line of readline.createInterface({ input: child.stdout })) {
    if (line.startsWith("s ")) {
      output.send(Uint8Array.from(line.slice(2).split(" "), (b) => parseInt(b, 16)));
    } else {
      sim.run(Number(line.slice(2)));
      await null;
      child.stdin.write(JSON.stringify(sent) + "\n");
      sent = [];
    }
  }
  return { code: await closed, text };
}

let demo;
before(async () => { demo = await demoFlash(); });

test("the stress test passes on the demo", { timeout: 120000 }, async (t) => {
  const { code, text } = await run(t, demo, "Stress_Test", "--seed", "1");
  assert.equal(code, 0, text);
  assert.doesNotMatch(text, /^FAIL/m);
});

test("the latency test passes on the demo", { timeout: 120000 }, async (t) => {
  const { code, text } = await run(t, demo, "Latency_Test", "--seed", "1", "--presses", "10");
  assert.equal(code, 0, text);
});

test("the endurance test passes on the demo", { timeout: 120000 }, async (t) => {
  const { code, text } = await run(t, demo, "Endurance_Test", "--seed", "1", "--minutes", "3", "--rest", "5");
  assert.equal(code, 0, text);
});

test("the stress test sees a bank left without its commands", { timeout: 120000 }, async (t) => {
  const flash = await demoFlash(`e = d['BankEnter_Settings']
e.loc[e['Bank_Number'].astype(int) == 11, ['A_CommandType', 'B_CommandType', 'C_CommandType']] = None`);
  const { code, text } = await run(t, flash, "Stress_Test", "--seed", "1");
  assert.equal(code, 1, text);
  assert.match(text, /^FAIL  bursts: every bank entered is left.*CC 59 0x, PC 0 [1-9]/m);
});
