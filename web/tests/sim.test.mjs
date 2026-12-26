// The simulated pedal (firmware/sim, web/sim.js) driven as the page drives
// it, through pedal.js. Needs web/pedal-sim.wasm (firmware/sim/build.sh) and
// Python with python/requirements.txt, which packs the demo as
// CSV_to_Flash.py does. Run from the repository root: node --test web/tests/
import { test, before } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { Simulator, toUsbEvents, MidiParser } from "../sim.js";
import { Pedal, portKind } from "../pedal.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const module = new WebAssembly.Module(fs.readFileSync(path.join(root, "web/pedal-sim.wasm")));
const firmwareVersion = /FIRMWARE_VERSION\s+"([^"]+)"/.exec(fs.readFileSync(path.join(root, "firmware/Core/Inc/main.h"), "utf8"))[1];

// The demo packed by the Python tools: {config, image}. `tweak`, Python run
// on its sections `d` before packing, changes it for one test
function packDemo(tweak = "") {
  const script = [
    "import sys, json",
    "from lib.configCsv import read_config_csv",
    "from lib.slotIO import pack_sections",
    "d = read_config_csv('demo-all-features.csv')",
    tweak,
    "c, i = pack_sections(d)",
    "print(json.dumps([bytes(c).hex(), bytes(i).hex()]))",
  ].join("\n");
  const out = execFileSync(process.env.PYTHON || "python3", ["-c", script], { cwd: path.join(root, "python") });
  const [config, image] = JSON.parse(out).map((hex) => Uint8Array.from(Buffer.from(hex, "hex")));
  return { config, image };
}

// A simulator whose time only moves when the test says, or while it waits on
// the pedal, as the page's timer would
function newSim() {
  const sim = new Simulator(module, { persist: false });
  sim.start();
  clearInterval(sim.timer);
  clearInterval(sim.saveTimer);
  sim.run(1300);
  return sim;
}

async function running(sim, work) {
  const clock = setInterval(() => sim.run(5), 1);
  try { return await work(); } finally { clearInterval(clock); }
}

let demo;
let demoFlash;      // the flash of a simulator with the demo written in slot 1

// The flash of a simulator with a configuration written in slot 1
async function flashWith(packed) {
  const sim = newSim();
  const pedal = await Pedal.open(sim.access);
  pedal.pause = 0;
  await running(sim, async () => {
    await pedal.selectSlot(0);
    await pedal.writeImage(firmwareVersion, packed.config, packed.image);
  });
  pedal.reset();
  await null;
  sim.run(10);
  return sim.flash;
}

before(async () => {
  demo = packDemo();
  demoFlash = await flashWith(demo);
});

function simWithDemo(flash = demoFlash) {
  const sim = new Simulator(module, { persist: false });
  sim.flash = Uint8Array.from(flash);
  sim.start();
  clearInterval(sim.timer);
  clearInterval(sim.saveTimer);
  sim.run(1300);
  return sim;
}

function watch(sim) {
  const seen = [];
  sim.onOutput = (port, msg) => seen.push(`${port} ${msg.map((b) => b.toString(16).padStart(2, "0")).join(" ")}`);
  return seen;
}

test("a blank simulator answers like the pedal, with no configuration", async () => {
  const sim = newSim();
  const pedal = await Pedal.open(sim.access);
  assert.equal(await pedal.version(), firmwareVersion);
  assert.deepEqual(await pedal.selectSlot(null), { target: 0, active: 0, valid: [] });
  assert.equal(await pedal.enterDfu(), false, "there is no bootloader to go to");
});

test("the demo written over SysEx reads back the same", async () => {
  const sim = simWithDemo();
  const pedal = await Pedal.open(sim.access);
  assert.deepEqual((await pedal.selectSlot(null)).valid, [0]);
  // As the page takes them from the tools (py.js): the double press area,
  // then the second extension area with the MIDI map, the long press labels,
  // the bank switches' labels, the preset names, the setlists, the labels
  // when on, the pedals' middle points, the power on list and the label
  // sources
  const sizes = { config: demo.config.length, double: 10240, doubleOffset: 12 * 2048, ext2Offset: 17 * 2048, ext2: 16 + 32 * 12 + 32 * 8 * 4 + 16 + 128 * 8 + 3 * 32 + 4 * 8 + 32 * 8 * 4 + 16 + 48 + 64 };
  const back = await running(sim, () => pedal.readImage(firmwareVersion, sizes));
  assert.deepEqual(back.data, demo.config);
  assert.deepEqual(back.image, demo.image);
});

test("a SysEx a button sends is listed over USB as on DIN, the pedal's answers are not", async () => {
  const flash = await flashWith(packDemo([
    "e = d['Button_Settings']",
    "row = e.index[0]",
    "e[[c for c in e.columns if c[1:2] == '_']] = e[[c for c in e.columns if c[1:2] == '_']].astype(object)",
    "e.loc[row, [c for c in e.columns if c[1:2] == '_']] = float('nan')",
    "e.loc[row, ['A_CommandType', 'A_KeyMode_(Key)']] = ['MMC', 'Play']",
  ].join("\n")));
  const sim = simWithDemo(flash);
  const pedal = await Pedal.open(sim.access);
  sim.run(200);
  const seen = watch(sim);
  assert.equal(await pedal.version(), firmwareVersion);
  sim.footswitch(0, 1);
  sim.run(100);
  sim.footswitch(0, 0);
  sim.run(100);
  assert.deepEqual(seen.filter((l) => l.includes(" f0 ")).sort(), ["DIN f0 7f 7f 06 02 f7", "USB f0 7f 7f 06 02 f7"]);
});

test("writing restarts the simulated pedal, whose ports go and come back", async () => {
  const sim = simWithDemo();
  const states = [];
  sim.access.addEventListener("statechange", (e) => { if (e.port.type === "input") states.push(e.port.state); });
  const pedal = await Pedal.open(sim.access);
  let gone = false;
  pedal.onGone = () => { gone = true; };
  pedal.reset();
  await null;
  sim.run(1);
  assert.ok(gone);
  assert.deepEqual(states, ["disconnected", "connected"]);
  const again = await Pedal.open(sim.access);
  assert.equal((await again.getState()).bankName, "HOME");
});

test("the demo's first bank on the display and in GET_STATE", async () => {
  const sim = simWithDemo();
  const pedal = await Pedal.open(sim.access);
  const s = await pedal.getState();
  assert.equal(s.bank, 0);
  assert.equal(s.bankName, "HOME");
  assert.deepEqual(s.labels, ["LOOP", "FX", "PTCH", "KEYS", "MEDI", "TMPO", "KNOB", "SONG"]);
  const screen = await pedal.getScreen();
  assert.deepEqual(screen, Array.from(sim.screen()), "GET_SCREEN is the display buffer");
  assert.ok(screen.some((b) => b !== 0), "something is drawn");
});

function tap(sim, id) {
  sim.footswitch(id, true);
  sim.run(100);
  sim.footswitch(id, false);
  sim.run(600);
}

test("the demo's index bank: switch 1 goes to the looper bank, where it sends CC 1", async () => {
  const sim = simWithDemo();
  const seen = watch(sim);
  tap(sim, 0);
  assert.deepEqual(seen.splice(0), [], "the index only changes bank");
  const pedal = await Pedal.open(sim.access);
  assert.equal((await pedal.getState()).bankName, "LOOP");
  tap(sim, 0);
  assert.deepEqual(seen.splice(0), ["USB b0 01 7f", "DIN b0 01 7f"], "over USB and on the DIN output");
  let lit = 0;
  for (let i = 0; i < 40; i++) { sim.run(25); lit = Math.max(lit, sim.leds()[0]); }
  assert.equal(lit, 16, "its LED lit");
  tap(sim, 0);
  assert.deepEqual(seen.splice(0), ["USB b0 01 00", "DIN b0 01 00"], "a toggle: off again");
});

test("momentary toggle restoration does not replay a plain CC on the same button", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",  // HOME button 1 normally changes configuration on hold
    "b = d['Button_Settings']",
    "row = (b.Bank_Number == '0') & (b.Button_Identifier == '1')",
    "b.loc[row, ['Momentary_Hold', 'Off_After_Hold']] = ['Y', 'Y']",
    "b.loc[row, ['A_CommandType', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)', 'A_OffValue_(CC)']] = ['CC', '35', '127', '0']",
    "b.loc[row, ['B_CommandType', 'B_Number_(PC/CC/Note)', 'B_OnValue_(CC/PB)', 'B_OffValue_(CC)', 'B_Toggle_(CC/PB/Note)']] = ['CC', '36', '90', '7', 'Y']",
  ].join("\n"))));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  sim.footswitch(0, true);
  sim.run(50);
  assert.deepEqual(usb(), ["USB b0 23 7f", "USB b0 24 5a"]);
  sim.run(600);
  assert.deepEqual(usb(), []);
  sim.footswitch(0, false);
  sim.run(100);
  assert.deepEqual(usb(), ["USB b0 23 00", "USB b0 24 07"]);
});

test("CC Off only after a hold uses the physical release time", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",  // HOME button 1 normally changes configuration on hold
    "b = d['Button_Settings']",
    "row = (b.Bank_Number == '0') & (b.Button_Identifier == '1')",
    "b.loc[row, ['A_CommandType', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)', 'A_OffValue_(CC)', 'Off_After_Hold']] = ['CC', '35', '127', '0', 'Y']",
    "b.loc[row, ['B_CommandType', 'B_Duration_(Note/PB)']] = ['Wait', '600']",
    "b.loc[row, ['C_CommandType', 'C_Number_(PC/CC/Note)', 'C_OnValue_(CC/PB)', 'C_OffValue_(CC)']] = ['CC', '36', '90', '7']",
    "b.loc[row, ['D_CommandType', 'D_Number_(PC/CC/Note)', 'D_Velocity_(Note)']] = ['Note', '60', '100']",
  ].join("\n"))));
  sim.run(10000);
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  for (const ms of [40, 499, 500, 800]) {
    sim.footswitch(0, true);
    sim.run(5);
    assert.deepEqual(usb(), ["USB b0 23 7f"]);
    sim.run(ms - 5);
    const afterWait = ["USB b0 24 5a", "USB 90 3c 64"];
    assert.deepEqual(usb(), ms >= 600 ? afterWait : []);
    sim.footswitch(0, false);
    sim.run(700);
    const expected = ms < 600 ? afterWait : [];
    if (ms >= 500) expected.push("USB b0 23 00", "USB b0 24 07");
    expected.push("USB 80 3c 00");  // even a quick tap must release the note
    assert.deepEqual(usb(), expected, `released after ${ms} ms`);
  }
});

test("instant press: the short list goes out as the button goes down, the long and double lists after (before 1.17, it waited)", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '1') & (b.Button_Identifier == '4'), 'Instant_Press'] = 'Y'",
    "c = d['Combo_Settings']",
    "d['Combo_Settings'] = c.iloc[0:0]",     // 3+4 would wait for its partner first
  ].join("\n"))));
  tap(sim, 0);                              // the index to LOOP
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB b0 0"));

  // REC, with a double press that stops, marked in the demo
  sim.footswitch(0, true);
  sim.run(5);
  assert.deepEqual(usb(), ["USB b0 01 7f"], "REC at once, not after the double press window");
  sim.footswitch(0, false);
  sim.run(600);
  assert.deepEqual(usb(), [], "nothing more once the window has gone by");
  sim.footswitch(0, true);
  sim.run(5);
  sim.footswitch(0, false);
  sim.run(80);
  sim.footswitch(0, true);
  sim.run(5);
  assert.deepEqual(usb(), ["USB b0 01 00", "USB b0 03 7f"], "a double tap: the first tap at once, the second the double list");
  sim.footswitch(0, false);
  sim.run(600);
  usb();

  // UNDO, with a long press that clears, marked here
  sim.footswitch(3, true);
  sim.run(5);
  assert.deepEqual(usb(), ["USB b0 04 7f"], "UNDO at once, not on release");
  sim.run(700);
  assert.deepEqual(usb(), ["USB b0 05 7f"], "held, the long list as well");
  sim.footswitch(3, false);
  sim.run(50);
  assert.deepEqual(usb(), ["USB b0 05 00", "USB b0 04 00"], "both let go");
  sim.footswitch(3, true);
  sim.run(100);
  sim.footswitch(3, false);
  sim.run(600);
  assert.deepEqual(usb(), ["USB b0 04 7f", "USB b0 04 00"], "a tap: the short list only");

  // A switch of a combination still waits for its partner first
  const combo = simWithDemo(await flashWith(packDemo(
    "b = d['Button_Settings']\nb.loc[(b.Bank_Number == '1') & (b.Button_Identifier == '4'), 'Instant_Press'] = 'Y'")));
  tap(combo, 0);
  const paired = watch(combo);
  combo.footswitch(3, true);
  combo.run(5);
  assert.deepEqual(paired, [], "UNDO is half of 3+4");
  combo.run(100);
  assert.deepEqual(paired.filter((m) => m.startsWith("USB")), ["USB b0 04 7f"], "no partner: at once after the wait, not on release");
  combo.footswitch(3, false);
  combo.run(600);

  // Without the mark, as before: STOP has neither list, so the demo's own UNDO
  const plain = simWithDemo();
  tap(plain, 0);
  const was = watch(plain);
  plain.footswitch(3, true);
  plain.run(100);
  assert.deepEqual(was.filter((m) => m.startsWith("USB")), [], "unmarked, nothing until it is let go");
  plain.footswitch(3, false);
  plain.run(50);
  assert.deepEqual(was.filter((m) => m.startsWith("USB b0 0")), ["USB b0 04 7f", "USB b0 04 00"]);
});

test("a press from the page goes through the same logic", async () => {
  const sim = simWithDemo();
  const pedal = await Pedal.open(sim.access);
  await running(sim, async () => {
    await pedal.press("2", true);
    await new Promise((r) => setTimeout(r, 60));
    await pedal.press("2", false);
    await new Promise((r) => setTimeout(r, 700));
  });
  assert.equal((await pedal.getState()).bankName, "FX");
});

test("Bank Up moves on from the index bank", async () => {
  const sim = simWithDemo();
  tap(sim, 9);
  const pedal = await Pedal.open(sim.access);
  const s = await pedal.getState();
  assert.notEqual(s.bank, 0);
  const names = fs.readFileSync(path.join(root, "python/demo-all-features.csv"), "utf8").split(/\r?\n/)
    .map((l) => l.split(",")).filter((c) => /^\d+$/.test(c[0]) && c.length >= 2);
  assert.ok(names.some((c) => Number(c[0]) === s.bank && c[1] === s.bankName), `bank ${s.bank} is ${s.bankName} in the demo`);
});

test("If reads Bank Up and Bank Down on both press and release, and the label says so (1.62)", async () => {
  for (const [name, id] of [["Bank Down", 8], ["Bank Up", 9]]) {
    const sim = simWithDemo(await flashWith(packDemo([
      "d.pop('LongPress_Settings')", // HOME button 1 should respond immediately
      "g = d['Global_Settings']",
      "g.loc[g.Label == 'Bank_Jump_Step', 'Value'] = '0'",
      "g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = 'Bank'",
      "b = d['Button_Settings']; row = (b.Bank_Number == '0') & (b.Button_Identifier == '1')",
      `b.loc[row, ['Label', 'On_Label', 'On_Label_Source']] = ['ONE', 'TWO', '${name} held']`,
      "for slot, test in [('A','Button on'), ('C','Button off')]:",
      `    b.loc[row, [slot+'_CommandType', slot+'_KeyMode_(Key)', slot+'_Number_(PC/CC/Note)']] = ['If', test, '${name}']`,
      "for slot, cc in [('B','45'), ('D','35')]:",
      "    b.loc[row, [slot+'_CommandType', slot+'_Number_(PC/CC/Note)', slot+'_OnValue_(CC/PB)', slot+'_OffValue_(CC)']] = ['CC', cc, '127', '0']",
    ].join("\n"))));
    const seen = watch(sim);
    const usb = () => seen.splice(0).filter((m) => m.startsWith("USB b0"));
    const pedal = await Pedal.open(sim.access);
    const label = async () => (await pedal.getState()).labels[0];
    assert.equal(await label(), "ONE");
    tap(sim, 0);
    assert.deepEqual(usb(), ["USB b0 23 7f", "USB b0 23 00"]);
    sim.footswitch(id, true);
    sim.run(40);
    assert.equal(await label(), "TWO");
    tap(sim, 0);
    assert.deepEqual(usb(), ["USB b0 2d 7f", "USB b0 2d 00"], "already held before the long threshold");
    sim.footswitch(0, true);
    sim.run(40);
    assert.deepEqual(usb(), ["USB b0 2d 7f"]);
    sim.footswitch(id, false);
    sim.run(40);
    sim.footswitch(0, false);
    sim.run(40);
    assert.deepEqual(usb(), ["USB b0 23 00"], "release evaluates the current switch state");
    assert.equal(await label(), "ONE");
    assert.equal((await pedal.getState()).bank, 0);
    sim.footswitch(id, true);
    sim.run(40);
    sim.footswitch(0, true);
    sim.run(40);
    sim.footswitch(0, false);
    sim.run(40);
    sim.footswitch(id, false);
    sim.run(100);
    assert.notEqual((await pedal.getState()).bank, 0, "a quick modifier press still navigates");
  }
});

test("bank switches step directly through pages and ignore Bank commands in their lists", async () => {
  for (const mode of ["Page", "Page+MIDI"]) {
    const sim = simWithDemo(await flashWith(packDemo([
      "g = d['Global_Settings']",
      `g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = '${mode}'`,
      "g.loc[g.Label == 'Bank_Jump_Step', 'Value'] = '0'",
      "g.loc[g.Label == 'Bank_Preview', 'Value'] = '0'",
      "d['Setlist'] = d['Setlist'].iloc[:3].assign(Bank_Number=['0', '12', '31'])",
      "d.pop('BankEnter_Settings')",
      "s = d['BankSwitch_Settings']",
      "s.loc[:, ['C_CommandType', 'C_KeyMode_(Key)', 'C_OnValue_(CC/PB)']] = ['Bank', 'Page', '5']",
    ].join("\n"))));
    const pedal = await Pedal.open(sim.access);
    const seen = watch(sim);
    const switchCCs = () => seen.splice(0).filter((m) => /^USB b0 5[1-4] /.test(m));

    for (const [id, destination] of [[9, 12], [9, 31], [8, 12], [9, 31], [9, 0], [8, 31]]) {
      tap(sim, id);
      assert.equal((await pedal.getState()).bank, destination);
      const cc = id === 9 ? "52" : "51";
      assert.deepEqual(switchCCs(), mode === "Page+MIDI" ? [`USB b0 ${cc} 7f`, `USB b0 ${cc} 00`] : []);
    }
    sim.footswitch(9, true);
    sim.run(800);
    sim.footswitch(9, false);
    sim.run(80);
    assert.equal((await pedal.getState()).bank, 31, "zero jump keeps the current page");
    assert.deepEqual(switchCCs(), mode === "Page+MIDI" ? ["USB b0 54 7f"] : []);
  }
});

test("page preview follows bank numbers and keeps the expression assignment across pages", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    "for label, value in [('Bank_Switch_Mode','Page+MIDI'), ('Bank_Preview','5'), ('Setlist_Mode','N'), ('Bank_Jump_Step','2')]:",
    "    g.loc[g.Label == label, 'Value'] = value",
    "d.pop('BankEnter_Settings')",
    "b = d['Button_Settings']; row = (b.Bank_Number == '31') & (b.Button_Identifier == '1')",
    "b.loc[row, ['A_CommandType','A_Channel_(PC/CC/Note/PB)','A_Number_(PC/CC/Note)','A_OnValue_(CC/PB)','A_Toggle_(CC/PB/Note)']] = ['Exp','3','74','1','Y']",
    "e = d['Expression_Settings']; e.loc[e.Pedal == '1', ['Auto_Button','Toe_Button','Takeover']] = ['', '', 'Jump']",
  ].join("\n"))));
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  const confirm = async (from, destination) => {
    const state = await pedal.getState();
    assert.equal(state.bank, from);
    assert.equal(state.preview, destination);
    tap(sim, 3);
    assert.equal((await pedal.getState()).bank, destination);
    assert.ok(!seen.splice(0).some((m) => /^USB b0 5[1-4] /.test(m)), "preview skips switch MIDI");
  };
  const movePedal = (value) => {
    sim.pedal(0, value);
    sim.run(350);
    assert.ok(seen.splice(0).some((m) => m.startsWith("USB b2 4a ")), "pedal 1 keeps channel 3, CC 74");
  };
  tap(sim, 8);
  await confirm(0, 31);
  tap(sim, 0); // engage the Exp toggle on page 31
  tap(sim, 8);
  await confirm(31, 30);
  movePedal(2000);
  sim.footswitch(9, true);
  sim.run(800);
  sim.footswitch(9, false);
  sim.run(80);
  await confirm(30, 0); // long jump of two pages returns home
  movePedal(3000);
  tap(sim, 8);
  await confirm(0, 31);
  assert.equal((await pedal.getState()).toggles[0], true);
});

test("zero bank jump keeps the current page and runs only the bank switch long list", async () => {
  for (const [mode, preview] of [["Bank", 0], ["Bank+MIDI", 0], ["Bank+MIDI", 5]]) {
    const sim = simWithDemo(await flashWith(packDemo([
      "g = d['Global_Settings']",
      "g.loc[g.Label == 'Bank_Jump_Step', 'Value'] = '0'",
      `g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = '${mode}'`,
      `g.loc[g.Label == 'Bank_Preview', 'Value'] = '${preview}'`,
    ].join("\n"))));
    sim.usbIn([0xb0, 32, 12]);              // first song, D opens its second page
    sim.run(100);
    tap(sim, 7);
    const pedal = await Pedal.open(sim.access);
    assert.equal((await pedal.getState()).bank, 31);
    const seen = watch(sim);
    const midi = () => seen.splice(0).filter((m) => /^USB [bc]/.test(m));
    for (const [id, commands] of [[8, ["USB b0 53 7f"]], [9, ["USB b0 54 7f", "USB c0 00"]]]) {
      sim.footswitch(id, true);
      sim.run(450);
      assert.deepEqual(midi(), []);
      sim.run(100);
      assert.deepEqual(midi(), mode === "Bank" ? [] : commands);
      sim.run(1000);
      sim.footswitch(id, false);
      sim.run(100);
      assert.deepEqual(midi(), [], "no repeated list, short press or page leave");
      const state = await pedal.getState();
      assert.equal(state.bank, 31);
      assert.equal(state.preview, null);
    }
    tap(sim, 9);
    const state = await pedal.getState();
    assert.equal(preview ? state.preview : state.bank, 15, "tap advances one setlist entry");
    if (preview) {
      midi();
      sim.footswitch(8, true);
      sim.run(600);
      sim.footswitch(8, false);
      sim.run(50);
      assert.deepEqual(midi(), ["USB b0 53 00"], "the long list runs while previewing");
      assert.equal((await pedal.getState()).preview, 15, "the same preview stays open");
    }
  }
});

test("a tap waiting for its double press goes out in its own bank when the bank changes", async () => {
  const flash = await flashWith(packDemo([
    "p = d['DoublePress_Settings']",        // STOP on LOOP gets a double press
    "m = (p.Bank_Number == '1') & (p.Button_Identifier == '3')",
    "p.loc[m, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)']] = ['CC', '1', '30', '127']",
  ].join("\n")));
  for (const again of [false, true]) {
    const sim = simWithDemo(flash);
    const pedal = await Pedal.open(sim.access);
    const quick = (id) => { sim.footswitch(id, true); sim.run(40); sim.footswitch(id, false); sim.run(40); };
    tap(sim, 0);                            // to LOOP
    const seen = watch(sim);
    quick(2);                               // STOP, then Bank Up inside the double press time
    quick(9);
    if (again) quick(2);                    // and switch 3 again: a press in the new bank
    sim.run(600);
    const usb = seen.filter((m) => m.startsWith("USB"));
    assert.deepEqual(usb.slice(0, 2), ["USB b0 03 7f", "USB b0 03 00"], "STOP, from LOOP");
    assert.ok(!usb.some((m) => m.startsWith("USB b0 1e")), "and no double press");
    assert.equal((await pedal.getState()).bankName, again ? "PTCH" : "HOME", "switch 3 on HOME goes to PTCH");
  }
});

test("MIDI into the page's port: raw bytes to USB events and back", () => {
  assert.deepEqual(toUsbEvents([0xb0, 10, 127]), [0xb, 0xb0, 10, 127]);
  assert.deepEqual(toUsbEvents([0xc1, 5]), [0xc, 0xc1, 5, 0]);
  assert.deepEqual(toUsbEvents([0xf8]), [0xf, 0xf8, 0, 0]);
  assert.deepEqual(toUsbEvents([0xf0, 0x7d, 58, 0xf7]), [0x4, 0xf0, 0x7d, 58, 0x5, 0xf7, 0, 0]);
  assert.deepEqual(toUsbEvents([0xf0, 0x7d, 0xf7]), [0x7, 0xf0, 0x7d, 0xf7]);
  const got = [];
  const p = new MidiParser((m) => got.push(m));
  p.push([0x90, 60, 100, 62, 0, 0xf8, 0xf0, 1, 2, 0xf7, 0xc0, 3]);
  assert.deepEqual(got, [[0x90, 60, 100], [0x90, 62, 0], [0xf8], [0xf0, 1, 2, 0xf7], [0xc0, 3]]);
  // A SysEx cut short by a status byte is lost; a clock inside one is not
  got.length = 0;
  p.push([0xf0, 1, 0xf8, 2, 0xb0, 7, 64, 0xf0, 3, 0xf7]);
  assert.deepEqual(got, [[0xf8], [0xb0, 7, 64], [0xf0, 3, 0xf7]]);
});

test("the demo's MIDI map turns what comes in over USB into what goes out on DIN", async () => {
  const sim = simWithDemo();
  const seen = watch(sim);
  const send = (bytes) => { sim.usbIn(bytes); sim.run(20); return seen.splice(0); };
  // A scene change from the DAW on channel 15 becomes two CCs on channel 2,
  // the second carrying the program; the PC itself stays behind
  assert.deepEqual(send([0xce, 5]), ["DIN b1 14 7f", "DIN b1 15 05"]);
  // The mod wheel on channel 14 turns round into CC 11 on channel 1, and goes
  // on as it came too, through the USB thru
  assert.deepEqual(send([0xbd, 1, 100]), ["DIN b0 0b 1b", "DIN bd 01 64"]);
  // The pitch bend's upper seven bits as CC 4
  assert.deepEqual(send([0xed, 0x11, 0x50]), ["DIN b0 04 50"]);
  // Nothing in the map for this one: the thru passes it untouched
  assert.deepEqual(send([0xb2, 7, 99]), ["DIN b2 07 63"]);
  // A pad (note 36) runs the global bank's tuner button: on while it is down,
  // off when it comes up, on both outputs like a press
  assert.deepEqual(send([0x9d, 36, 90]), ["USB b0 44 7f", "DIN b0 44 7f"]);
  assert.deepEqual(send([0x8d, 36, 0]), ["USB b0 44 00", "DIN b0 44 00"]);
});

test("USB on to DIN keeps its order: a transport after what came before it, a SysEx whole, a full packet of mapped CCs (before 1.19, not)", () => {
  const sim = simWithDemo();
  const seen = watch(sim);
  const take = () => seen.splice(0);
  const din = () => take().filter((m) => m.startsWith("DIN"));
  // What the pedal's own press sends, on DIN as on USB
  const asDin = (out) => out.filter((m) => m.startsWith("USB")).map((m) => m.replace("USB", "DIN"));
  // A Song Position then a Continue, in one packet: the device must move first
  sim.usbIn([0xf2, 0x00, 0x10, 0xfb]);
  sim.run(20);
  assert.deepEqual(din(), ["DIN f2 00 10", "DIN fb"]);
  sim.usbIn([0xfc]);
  sim.run(20);
  tap(sim, 1);
  take();
  // A foreign SysEx in two packets, a press of the pedal's own between them:
  // USB has the press at once, DIN after the F7
  const dump = [0xf0, 0x41, 0x10, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0xf7];
  const whole = `DIN ${dump.map((b) => b.toString(16).padStart(2, "0")).join(" ")}`;
  const events = toUsbEvents(dump);
  sim.usbEvents(events.slice(0, 8));
  sim.run(20);
  tap(sim, 1);
  const pressed = take();
  assert.ok(asDin(pressed).length, "the press sends something");
  assert.deepEqual(pressed.filter((m) => m.startsWith("DIN")), []);
  sim.usbEvents(events.slice(8));
  sim.run(20);
  assert.deepEqual(din(), [whole, ...asDin(pressed)]);
  // One the host leaves open lets the press go after a second
  sim.usbEvents(events.slice(0, 8));
  sim.run(20);
  tap(sim, 2);
  const late = take();
  assert.deepEqual(late.filter((m) => m.startsWith("DIN")), []);
  sim.run(400);
  assert.deepEqual(din(), asDin(late));
  // Sixteen mod wheel moves in one packet, each mapped to CC 11 and kept:
  // 32 messages, more than the packet brought in
  sim.usbIn(Array.from({ length: 16 }, (_, i) => [0xbd, 1, i]).flat());
  sim.run(200);
  const cc = din();
  assert.equal(cc.length, 32);
  assert.equal(cc[31], "DIN bd 01 0f");
});

test("a note's release through the MIDI map is a Note Off of the note it played (before 1.12, a Note On)", async () => {
  // Note 60 on channel 14 split by velocity onto notes 72 (always 100) and 74,
  // and note 61 as a PC
  const tweak = [
    "import pandas as pd",
    "m = d['MidiMap_Settings']",
    "rows = [['Note', '14', '60', '1', '63', 'Note', '2', '72', '100', '100', '', '', '', 'N'],",
    "        ['Note', '14', '60', '64', '127', 'Note', '2', '74', '', '', '', '', '', 'N'],",
    "        ['Note', '14', '61', '', '', 'PC', '2', '5', '', '', '', '', '', 'N']]",
    "d['MidiMap_Settings'] = pd.concat([m, pd.DataFrame(rows, columns=m.columns)], ignore_index=True)",
  ].join("\n");
  const sim = simWithDemo(await flashWith(packDemo(tweak)));
  const seen = watch(sim);
  const send = (bytes) => { sim.usbIn(bytes); sim.run(20); return seen.splice(0); };
  assert.deepEqual(send([0x9d, 60, 30]), ["DIN 91 48 64"]);
  assert.deepEqual(send([0x8d, 60, 64]), ["DIN 81 48 40", "DIN 81 4a 40"]);
  assert.deepEqual(send([0x9d, 60, 90]), ["DIN 91 4a 5a"]);
  assert.deepEqual(send([0x9d, 60, 0]), ["DIN 81 48 40", "DIN 81 4a 40"]);
  assert.deepEqual(send([0x9d, 61, 90]), ["DIN c1 05"]);
  assert.deepEqual(send([0x8d, 61, 0]), []);
});

test("a bank's enter list of 80 messages reaches USB and DIN whole (before 1.03, 32 did)", async () => {
  // Bank 7 of the demo, empty on entering, gets five CCs on all sixteen channels
  const tweak = [
    "e = d['BankEnter_Settings']",
    "r = e.index[e.Bank_Number.astype(str) == '7'][0]",
    "for k, letter in enumerate('ABCDEFGHIJ'):",
    "    if k % 2 == 0:",
    "        e.loc[r, letter + '_CommandType'] = 'Chan'",
    "        e.loc[r, letter + '_Channel_(PC/CC/Note/PB)'] = '1-16'",
    "    else:",
    "        e.loc[r, letter + '_CommandType'] = 'CC'",
    "        e.loc[r, letter + '_Channel_(PC/CC/Note/PB)'] = '1'",
    "        e.loc[r, letter + '_Number_(PC/CC/Note)'] = str(40 + k // 2)",
    "        e.loc[r, letter + '_OnValue_(CC/PB)'] = '1'",
    "        e.loc[r, letter + '_Toggle_(CC/PB/Note)'] = 'N'",
  ].join("\n");
  const sim = simWithDemo(await flashWith(packDemo(tweak)));
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  const want = [];
  for (let cc = 40; cc < 45; cc++) {
    for (let ch = 0; ch < 16; ch++) want.push(`b${ch.toString(16)} ${cc.toString(16)} 01`);
  }
  sim.usbIn([0xb0, 32, 7]);                // the demo's Bank_Change_CC: to bank 7
  sim.run(300);
  const list = (port) => seen.filter((m) => m.startsWith(port) && /^.{4}b. 2[89a-c] 01$/.test(m)).map((m) => m.slice(4));
  assert.equal((await pedal.getState()).bank, 7);
  assert.deepEqual(list("USB"), want);
  assert.deepEqual(list("DIN"), want);
});

test("Channel_Ports: the tools put a Chan above the commands of a channel, so they go to one output alone", async () => {
  const sim = simWithDemo(await flashWith(packDemo(
    "import pandas as pd; d['Channel_Ports'] = pd.DataFrame([['1', 'USB'], ['2', 'DIN']], columns=['Channel', 'Port'])"
    // Its list is full, with no room for the Chan commands
    + "; b = d['Button_Settings']; d['Button_Settings'] = b[~((b['Bank_Number'] == '11') & (b['Button_Identifier'] == 'D'))]")));
  const seen = watch(sim);
  tap(sim, 0);                              // to the looper bank
  tap(sim, 0);                              // its button 1 sends CC 1 on channel 1
  assert.deepEqual(seen.splice(0), ["USB b0 01 7f"], "channel 1 on USB alone");
  tap(sim, 0);
  assert.deepEqual(seen.splice(0), ["USB b0 01 00"], "and its off value with it");
});

test("a Chan reaches past an If, not past an empty command or one turned off (lib/buttonWords.py says it so)", async () => {
  const between = { If: ["If", "", "Value ="], empty: null, off: ["CC", "Y", ""] };
  for (const [name, cells] of Object.entries(between)) {
    const flash = await flashWith(packDemo([
      "e = d['Button_Settings']",
      "row = e.index[0]",
      "cells = [c for c in e.columns if c[1:2] == '_']",
      "e[cells] = e[cells].astype(object)",
      "e.loc[row, cells] = float('nan')",
      "e.loc[row, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)']] = ['Chan', '2 3']",
      ...(cells ? [`e.loc[row, ['B_CommandType', 'B_Off', 'B_KeyMode_(Key)', 'B_Channel_(PC/CC/Note/PB)', 'B_Number_(PC/CC/Note)', 'B_OnValue_(CC/PB)']] = ['${cells.join("', '")}', '1', '1', '0']`] : []),
      "e.loc[row, ['C_CommandType', 'C_Channel_(PC/CC/Note/PB)', 'C_Number_(PC/CC/Note)', 'C_OnValue_(CC/PB)']] = ['CC', '1', '20', '127']",
    ].join("\n")));
    const sim = simWithDemo(flash);
    await Pedal.open(sim.access);
    sim.run(200);
    const seen = watch(sim);
    sim.footswitch(0, 1);
    sim.run(100);
    sim.footswitch(0, 0);
    sim.run(500);
    assert.deepEqual(seen.filter((l) => l.startsWith("USB")),
      name === "If" ? ["USB b1 14 7f", "USB b2 14 7f"] : ["USB b0 14 7f"], name);
  }
});

test("with Song CC, the computer picks a song by its place in the setlist, past the last one nothing (before 1.38, a bank)", async () => {
  const mode = (m, list) => "g = d['Global_Settings']; g.loc[g['Label'] == 'Bank_Change_Mode', 'Value'] = '" + m + "'"
    + "; g.loc[g['Label'] == 'Setlist_Mode', 'Value'] = '" + list + "'";
  const song = simWithDemo(await flashWith(packDemo(mode("Song CC", "Y"))));
  let pedal = await Pedal.open(song.access);
  song.usbIn([0xb0, 32, 2]);                 // the third song of FULL SET: 0, 12, 15
  song.run(300);
  assert.equal((await running(song, () => pedal.getState())).bank, 15);
  song.usbIn([0xb0, 32, 40]);                // there is no 41st song
  song.run(300);
  assert.equal((await running(song, () => pedal.getState())).bank, 15, "it stays");
  const plain = simWithDemo(await flashWith(packDemo(mode("Song CC", "N"))));
  pedal = await Pedal.open(plain.access);
  plain.usbIn([0xb0, 32, 2]);                // no setlist followed: bank 3
  plain.run(300);
  assert.equal((await running(plain, () => pedal.getState())).bank, 2);
});

test("the pedal's clock goes to one output, for a burst after each tempo change, and not in the banks it is off in (before 1.39, always everywhere)", async () => {
  const set = (pairs) => pairs.map(([k, v]) => "g.loc[g['Label'] == '" + k + "', 'Value'] = '" + v + "'").join("; ");
  const clockSim = async (pairs) => simWithDemo(await flashWith(packDemo("g = d['Global_Settings']; " + set(pairs))));
  const count = (seen, what) => seen.filter((m) => m === what).length;
  const toBank = (sim, bank) => { sim.usbIn([0xb0, 32, bank]); sim.run(300); };   // Bank_Change_Mode CC 32

  // To USB alone: its Start, Stop and clock never reach the DIN output
  let sim = await clockSim([["Clock_Output", "USB"]]);
  toBank(sim, 6);                           // TEMP: CLK on switch 2
  let seen = watch(sim);
  tap(sim, 1);
  sim.run(1000);
  tap(sim, 1);
  assert.ok(count(seen, "USB f8") > 40, "the clock on USB");
  assert.equal(seen.filter((m) => m.startsWith("DIN f")).length, 0, "nothing of it on DIN");
  assert.deepEqual(seen.filter((m) => m === "USB fa" || m === "USB fc"), ["USB fa", "USB fc"]);

  // A burst of 2 beats: 48 clocks after Start, then quiet; a tempo change, 48 more
  sim = await clockSim([["Clock_Burst", "2"]]);
  toBank(sim, 6);
  seen = watch(sim);
  tap(sim, 1);
  sim.run(3000);
  assert.equal(count(seen, "DIN f8"), 48, "two beats of clock, then none");
  assert.equal(count(seen, "USB f8"), 48);
  tap(sim, 6);                              // BPM+: a tempo change
  sim.run(3000);
  assert.equal(count(seen, "DIN f8"), 96, "two beats more");
  assert.ok(seen.includes("DIN fa") && !seen.includes("DIN fc"), "it stays started");

  // Off in bank 6: running there, no clock; in bank 0 it comes, without a Start again
  sim = await clockSim([["Clock_Off_Banks", "5-6 9"]]);
  toBank(sim, 6);
  seen = watch(sim);
  tap(sim, 1);
  sim.run(1000);
  assert.equal(count(seen, "USB f8") + count(seen, "DIN f8"), 0, "no clock in bank 6");
  assert.ok(seen.includes("USB fa"), "its Start goes out");
  toBank(sim, 0);
  seen.splice(0);
  sim.run(1000);
  assert.ok(count(seen, "USB f8") > 40 && count(seen, "DIN f8") > 40, "in bank 0 it does");
  assert.ok(!seen.includes("USB fa"), "with no second Start");
});

test("the self-test: the switches only count, a quick second press is a bounce, the LEDs are the computer's, and it ends by itself (before 1.40, there was none)", async () => {
  const sim = simWithDemo();
  sim.usbIn([0xb0, 32, 2]);                 // bank 2: B is BLNK, a toggle sending CC 15
  sim.run(300);
  const pedal = await Pedal.open(sim.access);
  const before = await pedal.getState();
  const seen = watch(sim);
  const sent = () => seen.filter((m) => !m.includes(" f0 "));

  let t = await pedal.selfTest(true, 1 << 9);
  assert.deepEqual(t.presses, Array(10).fill(0), "counted from the start");
  sim.run(20);
  assert.deepEqual((await pedal.getState()).leds, [0, 0, 0, 0, 0, 0, 0, 0, 0, 16], "Bank Up's LED alone");

  tap(sim, 5);                              // B, cleanly
  sim.footswitch(5, true);                  // and again, back down 30 ms after the release
  sim.run(100);
  sim.footswitch(5, false);
  sim.run(30);
  sim.footswitch(5, true);
  sim.run(100);
  assert.deepEqual((await pedal.selfTest(true, 0)).down.map((d, i) => d && i), [false, false, false, false, false, 5, false, false, false, false]);
  sim.footswitch(5, false);
  sim.run(100);
  tap(sim, 8);                              // Bank Down
  t = await pedal.selfTest(true, 0);
  assert.equal(t.presses[5], 2);
  assert.equal(t.bounces[5], 1, "the press 30 ms after a release");
  assert.equal(t.presses[8], 1);
  assert.deepEqual(sent(), [], "nothing sent");
  const during = await pedal.getState();
  assert.equal(during.bank, 2, "Bank Down did not change the bank");
  assert.deepEqual(during.toggles, before.toggles, "nor B its toggle");

  // Ended, the pedal is itself again, its LEDs too
  await pedal.selfTest(false);
  sim.run(50);
  assert.deepEqual((await pedal.getState()).leds, before.leds);
  tap(sim, 5);
  assert.ok(sent().some((m) => / b[0-9a-f] 0f /.test(m)), "B sends its CC 15 again");

  // Started again and never asked after: three seconds on, it ends itself
  t = await pedal.selfTest(true, 0x3ff);
  assert.deepEqual(t.presses, Array(10).fill(0), "the counts start again");
  sim.run(3200);
  seen.splice(0);
  tap(sim, 5);
  assert.ok(sent().length > 0, "back to normal by itself");
});

test("held, a Bank Reveal button shows the long press labels", async () => {
  const sim = simWithDemo();
  tap(sim, 4);                              // MEDI: the media keys bank
  const pedal = await Pedal.open(sim.access);
  const own = await pedal.getState();
  assert.equal(own.bankName, "MEDI");
  const before = Array.from(sim.screen());
  sim.footswitch(6, true);                  // hold C past the long press
  sim.run(1200);
  const held = await pedal.getState();
  assert.deepEqual(held.labels, ["MPLY", "SNG2", "TOP0", "MSTP", "LOC0", "1:02", "HELD", "MREC"]);
  sim.run(50);
  assert.notDeepEqual(Array.from(sim.screen()), before, "the display shows them");
  sim.footswitch(6, false);
  sim.run(200);
  assert.deepEqual((await pedal.getState()).labels, own.labels, "let go, the buttons' own labels are back");
});

test("a Bank PageHold button shows its page only while held, the page's buttons working meanwhile", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",  // HOME's D holds to bank 20
    "b = d['Button_Settings']",
    "row = (b.Bank_Number == '0') & (b.Button_Identifier == 'D')",
    "b.loc[row, ['A_CommandType', 'A_KeyMode_(Key)', 'A_OnValue_(CC/PB)']] = ['Bank', 'PageHold', '31']",
  ].join("\n"))));
  const pedal = await Pedal.open(sim.access);
  const home = await pedal.getState();
  assert.equal(home.bank, 0);
  sim.footswitch(7, true);
  sim.run(100);
  const held = await pedal.getState();
  assert.equal(held.bank, 31, "held: the page");
  const seen = watch(sim);
  tap(sim, 0);                              // a button of the page, while D is held
  assert.ok(seen.length > 0, "the page's button sends");
  assert.equal((await pedal.getState()).bank, 31, "still on the page");
  sim.footswitch(7, false);
  sim.run(100);
  const back = await pedal.getState();
  assert.equal(back.bank, 0, "let go: the bank");
  assert.deepEqual(back.labels, home.labels);
  tap(sim, 7);                              // a quick tap: there and back
  assert.equal((await pedal.getState()).bank, 0);
});

test("Button's cycle actions: Back and Go To send a cycle button's state, Set To and Reset only move it (before 1.51, there were none)", async () => {
  // HOME's D becomes bank 11's CH A-D (PC 0-3 on channel 2), worked by 1-4.
  // Skip_Same_PC is on: no step goes to the program the channel is on
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "src = b[(b.Bank_Number == '11') & (b.Button_Identifier == 'D')].iloc[0]",
    "row = (b.Bank_Number == '0') & (b.Button_Identifier == 'D')",
    "for c in cols + ['Label']: b.loc[row, c] = src[c]",
    "for sw, mode, state in (('1', 'Go To', '1'), ('2', 'Back', ''), ('3', 'Set To', '3'), ('4', 'Reset', '')):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    b.loc[row, ['A_CommandType', 'A_Number_(PC/CC/Note)', 'A_KeyMode_(Key)', 'A_OffValue_(CC)']] = ['Button', 'D', mode, state]",
  ].join("\n"))));
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  const step = async (id) => {
    seen.length = 0;
    tap(sim, id);
    const pcs = [...new Set(seen.filter((m) => / c1 /.test(m)).map((m) => m.split(" ").pop()))];
    return [pcs.join(","), (await pedal.getState()).labels[7].trim()];
  };
  assert.deepEqual(await step(1), ["03", "CH D"], "Back before the first state: the last one");
  assert.deepEqual(await step(1), ["02", "CH C"], "Back");
  assert.deepEqual(await step(0), ["00", "CH A"], "Go To 1");
  assert.deepEqual(await step(2), ["", "CH C"], "Set To 3 only moves it");
  assert.deepEqual(await step(7), ["03", "CH D"], "so D goes on from there");
  assert.deepEqual(await step(7), ["00", "CH A"]);
  assert.deepEqual(await step(7), ["01", "CH B"]);
  assert.deepEqual(await step(3), ["", "CH A"], "Reset only moves it, before the first");
  assert.deepEqual(await step(7), ["00", "CH A"], "so D starts again at state 1");
});

test("Setting commands change the USB thru, mute an output and dim the LEDs live (before 1.52, there were none)", async () => {
  // HOME: 1 mutes the DIN output as a toggle, 2 sends a CC, 3 turns the thru
  // off and 4 puts it back as configured, A dims the LEDs to 25 % as a toggle
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'USB_MIDI_Thru', 'Value'] = 'Y'",
    "g.loc[g.Label == 'LED_Brightness', 'Value'] = '100'",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "for sw, cmd in (('1', ['Setting', 'DIN Out', 'Off', 'Y', '', '']), ('2', ['CC', '', '127', 'N', '20', '1']),",
    "                ('3', ['Setting', 'USB Thru', 'Off', 'N', '', '']), ('4', ['Setting', 'USB Thru', 'Configured', 'N', '', '']),",
    "                ('A', ['Setting', 'LEDs', '25', 'Y', '', ''])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    b.loc[row, ['A_CommandType', 'A_KeyMode_(Key)', 'A_OnValue_(CC/PB)', 'A_Toggle_(CC/PB/Note)',",
    "                'A_Number_(PC/CC/Note)', 'A_Channel_(PC/CC/Note/PB)']] = cmd",
  ].join("\n"))));
  const seen = watch(sim);
  const press = (id) => { seen.length = 0; tap(sim, id); return seen.slice(); };
  const thru = () => { seen.length = 0; sim.usbIn([0xb0, 30, 5]); sim.run(50); return seen.slice(); };
  const level = (i) => { let lit = 0; for (let n = 0; n < 40; n++) { sim.run(25); lit = Math.max(lit, sim.leds()[i]); } return lit; };

  assert.deepEqual(press(1), ["USB b0 14 7f", "DIN b0 14 7f"]);
  assert.deepEqual(press(0), [], "a Setting sends nothing");
  assert.deepEqual(press(1), ["USB b0 14 7f"], "the DIN output muted");
  assert.deepEqual(thru(), ["DIN b0 1e 05"], "but not the thru");
  assert.deepEqual(press(0), []);
  assert.deepEqual(press(1), ["USB b0 14 7f", "DIN b0 14 7f"], "switched off: as configured again");

  press(2);
  assert.deepEqual(thru(), [], "the thru off");
  press(3);
  assert.deepEqual(thru(), ["DIN b0 1e 05"], "and back as configured");

  assert.equal(level(0), 0);
  press(0);
  assert.equal(level(0), 16, "a lit LED at full brightness");
  press(4);
  assert.equal(level(4), 4, "25 %");
  assert.equal(level(0), 4, "every lit LED");
  press(4);
  assert.equal(level(0), 16, "switched off: the configured brightness");
});

test("Setting commands send the USB thru on another channel and transpose its notes, a note's off where its on went (before 1.54, there were none)", async () => {
  // HOME: 1 puts the thru on channel 3 as a toggle, 2 transposes it 12 up
  // more, 3 12 down more, 4 puts the transposition back as configured
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'USB_MIDI_Thru', 'Value'] = 'Y'",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "for sw, cmd in (('1', ['Setting', 'Thru Channel', '3', 'Y']), ('2', ['Setting', 'Transpose By', '12', 'N']),",
    "                ('3', ['Setting', 'Transpose By', '-12', 'N']), ('4', ['Setting', 'Transpose', 'Configured', 'N'])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    b.loc[row, ['A_CommandType', 'A_KeyMode_(Key)', 'A_OnValue_(CC/PB)', 'A_Toggle_(CC/PB/Note)']] = cmd",
  ].join("\n"))));
  const seen = watch(sim);
  const press = (id) => { seen.length = 0; tap(sim, id); return seen.slice(); };
  const thru = (bytes) => { seen.length = 0; sim.usbIn(bytes); sim.run(30); return seen.slice(); };

  assert.deepEqual(thru([0x90, 60, 100]), ["DIN 90 3c 64"], "as it comes");
  assert.deepEqual(press(0), [], "a Setting sends nothing");
  assert.deepEqual(thru([0x90, 62, 100]), ["DIN 92 3e 64"], "on channel 3");
  assert.deepEqual(thru([0xb0, 7, 99]), ["DIN b2 07 63"], "every channel message");
  assert.deepEqual(thru([0xe0, 0, 80]), ["DIN e2 00 50"]);
  press(1);
  assert.deepEqual(thru([0x90, 64, 100]), ["DIN 92 4c 64"], "12 up");
  assert.deepEqual(thru([0x80, 62, 64]), ["DIN 82 3e 40"], "a note played before goes off where it was played");
  press(0);
  assert.deepEqual(thru([0x80, 64, 0]), ["DIN 82 4c 00"], "on channel 3 still, though the thru is back on its own");
  assert.deepEqual(thru([0x90, 64, 100]), ["DIN 90 4c 64"]);
  assert.deepEqual(thru([0x90, 64, 0]), ["DIN 90 4c 00"], "a Note On at velocity 0 goes off where it went on");
  assert.deepEqual(thru([0x80, 60, 0]), ["DIN 80 3c 00"], "the first note, untransposed");
  press(1); press(1); press(1); press(1);
  assert.deepEqual(thru([0x90, 100, 100]), [], "48 up at most, and a note past 127 is not sent");
  assert.deepEqual(thru([0x80, 100, 0]), []);
  press(3);
  assert.deepEqual(thru([0x90, 100, 100]), ["DIN 90 64 64"], "as configured again");
  press(2);
  assert.deepEqual(thru([0x90, 5, 100]), [], "a note below 0 is not sent");
  assert.deepEqual(thru([0x90, 60, 100]), ["DIN 90 30 64"], "12 down");
  assert.deepEqual(thru([0xa0, 60, 50]), ["DIN a0 30 32"], "key pressure on the note played");
  press(3);
  assert.deepEqual(thru([0xa0, 60, 51]), ["DIN a0 30 33"], "on it still after the change");
  assert.deepEqual(thru([0x80, 60, 0]), ["DIN 80 30 00"]);
  assert.deepEqual(thru([0xa0, 60, 52]), ["DIN a0 3c 34"], "and after the note off, as the transposition is now");
});

test("a Value in Use puts a stored value into the program, note or velocity below (before 1.53, Use set the value)", async () => {
  // HOME: 1 counts value 1 up, 0-3; 2 sends PC 10 + value 1; 3 a momentary
  // note 36 + value 1; 4 note 50 at velocity 60 + value 1, behind an If
  // that holds only while value 1 is not 2
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "F = ['CommandType', 'KeyMode_(Key)', 'Number_(PC/CC/Note)', 'OnValue_(CC/PB)', 'OffValue_(CC)', 'Channel_(PC/CC/Note/PB)', 'Velocity_(Note)', 'Toggle_(CC/PB/Note)']",
    "for sw, cmds in (('1', [['Value', 'Add', '1', '1', '3', '', '', '']]),",
    "                 ('2', [['Value', 'Use', '1', '10', 'Number', '', '', ''], ['PC', '', '0', '', '', '1', '', '']]),",
    "                 ('3', [['Value', 'Use', '1', '36', 'Number', '', '', ''], ['Note', '', '0', '', '', '1', '100', 'N']]),",
    "                 ('4', [['If', 'Value <>', '1', '2', '', '', '', ''], ['Value', 'Use', '1', '60', 'Value', '', '', ''],",
    "                        ['Note', '', '50', '', '', '1', '0', 'N']])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    for slot, cmd in zip('ABC', cmds):",
    "        b.loc[row, [slot + '_' + f for f in F]] = cmd",
  ].join("\n"))));
  const seen = watch(sim);
  const press = (id) => { seen.length = 0; tap(sim, id); return seen.filter((m) => m.startsWith("USB")); };

  assert.deepEqual(press(1), ["USB c0 0a"], "value 1 is 0: PC 10");
  assert.deepEqual(press(2), ["USB 90 24 64", "USB 80 24 00"], "note 36, its Off on the same note");
  press(0);
  assert.deepEqual(press(1), ["USB c0 0b"], "value 1 is 1: PC 11");
  assert.deepEqual(press(2), ["USB 90 25 64", "USB 80 25 00"]);
  assert.deepEqual(press(3), ["USB 90 32 3d", "USB 80 32 00"], "velocity 60 + 1");
  press(0);
  assert.deepEqual(press(3), [], "an If above a Use holds back the command below both");
  press(0);
  press(0);
  assert.deepEqual(press(1), ["USB c0 0a"], "back round to 0");
});

test("a Use takes the bank's number or its place in the setlist, the same list in every bank (1.63)", async () => {
  // Every bank enters with PC = its number on channel 1 and PC = its place in
  // the setlist less 1 on channel 2, and leaves with CC 40 at its number; its
  // button 1 is a momentary note 36 + the bank
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "g = d['Global_Settings']",
    "F = ['CommandType', 'KeyMode_(Key)', 'Number_(PC/CC/Note)', 'OnValue_(CC/PB)', 'OffValue_(CC)', 'Channel_(PC/CC/Note/PB)', 'Velocity_(Note)', 'Toggle_(CC/PB/Note)']",
    "def put(df, row, cmds):",
    "    for c in [c for c in df.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]: df.loc[row, c] = ''",
    "    for slot, cmd in zip('ABCDEFGH', cmds): df.loc[row, [slot + '_' + f for f in F]] = cmd",
    "e = d['BankEnter_Settings'] = d['BankEnter_Settings'].astype(object)",
    "put(e, e.Bank_Number.notna(), [['Value', 'Use', 'Bank', '0', 'Number', '', '', ''], ['PC', '', '0', '', '', '1', '', ''],",
    "    ['Value', 'Use', 'Setlist', '-1', 'Number', '', '', ''], ['PC', '', '0', '', '', '2', '', ''], ['Leave', '', '', '', '', '', '', ''],",
    "    ['Value', 'Use', 'Bank', '0', 'Value', '', '', ''], ['CC', '', '40', '0', '0', '1', '', 'N']])",
    "b = d['Button_Settings'] = d['Button_Settings'].astype(object)",
    "put(b, b.Button_Identifier == '1', [['Value', 'Use', 'Bank', '36', 'Number', '', '', ''], ['Note', '', '0', '', '', '1', '100', 'N']])",
  ].join("\n"))));
  sim.run(10000);
  const seen = watch(sim);
  const sent = () => seen.splice(0).filter((m) => m.startsWith("USB") && !m.startsWith("USB b0 52"));  // CC 82 is Bank Up's own
  tap(sim, 9);  // Bank Up: the setlist's second song, bank 12
  sim.run(300);
  assert.deepEqual(sent(), ["USB b0 28 00", "USB c0 0c", "USB c1 01"], "left bank 0, bank 12, second in the setlist");
  tap(sim, 0);
  assert.deepEqual(sent(), ["USB 90 30 64", "USB 80 30 00"], "note 36 + 12");
  sim.footswitch(0, true);
  sim.run(100);
  tap(sim, 9);  // the bank changes under the held note
  sim.run(300);
  const moved = sent();
  assert.equal(moved[0], "USB 90 30 64");
  assert.ok(!moved.includes("USB c0 0c") && moved.includes("USB b0 28 0c") && moved.includes("USB c1 02"), `on to the third song: ${moved}`);
  sim.footswitch(0, false);
  sim.run(300);
  assert.deepEqual(sent().filter((m) => m.startsWith("USB 8")), moved.some((m) => m.startsWith("USB 8")) ? [] : ["USB 80 30 00"], "let go on the note it played");
  assert.ok(!moved.some((m) => m.startsWith("USB 8") && m !== "USB 80 30 00"));
});

test("a Random CC goes to a random value from Off to On, under a Ramp glides there and back; a Value set at random (1.56)", async () => {
  // HOME: 1 a momentary Random CC 20, 20 to 100; 2 the same under a Ramp of
  // 300 ms, 0 to 127; 3 sets value 1 at random, 10 to 12, and sends PC 0 + it
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "F = ['CommandType', 'KeyMode_(Key)', 'Number_(PC/CC/Note)', 'OnValue_(CC/PB)', 'OffValue_(CC)', 'Channel_(PC/CC/Note/PB)', 'Duration_(Note/PB)', 'Toggle_(CC/PB/Note)']",
    "for sw, cmds in (('1', [['CC', 'Y', '20', '100', '20', '1', '', 'N']]),",
    "                 ('2', [['Ramp', '', '', '', '', '', '300', ''], ['CC', 'Y', '21', '127', '0', '1', '', 'N']]),",
    "                 ('3', [['Value', 'Random', '1', '10', '12', '', '', ''], ['Value', 'Use', '1', '0', 'Number', '', '', ''],",
    "                        ['PC', '', '0', '', '', '1', '', '']])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    for slot, cmd in zip('ABC', cmds):",
    "        b.loc[row, [slot + '_' + f for f in F]] = cmd",
  ].join("\n"))));
  const seen = watch(sim);
  const usb = () => seen.filter((m) => m.startsWith("USB")).map((m) => m.split(" ").slice(1).map((x) => parseInt(x, 16)));

  const ons = new Set();
  for (let i = 0; i < 40; i++) {
    seen.length = 0;
    tap(sim, 0);
    const sent = usb();
    assert.equal(sent.length, 2, "one value on the press, Off on the release");
    assert.deepEqual(sent[0].slice(0, 2), [0xb0, 20]);
    assert.ok(sent[0][2] >= 20 && sent[0][2] <= 100, `${sent[0][2]} within 20 to 100`);
    assert.deepEqual(sent[1], [0xb0, 20, 20], "back to Off");
    ons.add(sent[0][2]);
  }
  assert.ok(ons.size >= 10, `a different value most presses, ${ons.size} of 40`);

  for (let i = 0; i < 5; i++) {
    seen.length = 0;
    sim.footswitch(1, true);
    sim.run(600);
    const up = usb().filter((m) => m[1] === 21).map((m) => m[2]);
    const top = up[up.length - 1];
    assert.equal(up[0], 0, "from Off");
    for (let k = 1; k < up.length; k++) assert.ok(up[k] >= up[k - 1], "climbing, never jumping back");
    seen.length = 0;
    sim.footswitch(1, false);
    sim.run(600);
    const down = usb().filter((m) => m[1] === 21).map((m) => m[2]);
    if (top === 0) { assert.deepEqual(down, []); continue; }
    assert.ok(down[0] <= top && top - down[0] <= 10, `back from ${top}, not from On: ${down[0]}`);
    for (let k = 1; k < down.length; k++) assert.ok(down[k] <= down[k - 1], "gliding down");
    assert.equal(down[down.length - 1], 0, "to Off");
  }

  const programs = new Set();
  for (let i = 0; i < 30; i++) {
    seen.length = 0;
    tap(sim, 2);
    const pc = usb().filter((m) => m[0] === 0xc0).map((m) => m[1]);
    if (pc.length) programs.add(pc[0]);
  }
  assert.deepEqual([...programs].sort(), [10, 11, 12], "every value from 10 to 12, nothing else");
});

test("held, a Bank Direct button chooses any bank with two presses", async () => {
  const sim = simWithDemo();
  const pedal = await Pedal.open(sim.access);
  assert.equal((await pedal.getState()).bank, 0);
  sim.footswitch(2, true);                  // hold 3 on HOME past the long press
  sim.run(1200);
  sim.footswitch(2, false);
  sim.run(200);
  let state = await pedal.getState();
  assert.equal(state.bank, 0, "nothing changes yet");
  assert.deepEqual(state.labels, ["0+", "8+", "16+", "24+", "-", "-", "-", "-"]);
  const seen = watch(sim);
  tap(sim, 2);                              // the group 16-23
  state = await pedal.getState();
  assert.deepEqual(state.labels, ["S05", "S06", "S07", "S08", "S09", "S10", "S11", "S12"]);
  assert.deepEqual(seen, [], "choosing sends nothing");
  tap(sim, 5);                              // B: bank 21
  state = await pedal.getState();
  assert.equal(state.bank, 21);
  assert.equal(state.bankName, "S10");
  assert.notEqual(state.labels[0], "16+", "the bank's own labels");
});

test("A-D, or ten seconds without a press, drop the Bank Direct chooser", async () => {
  const sim = simWithDemo();
  const pedal = await Pedal.open(sim.access);
  const home = (await pedal.getState()).labels;
  const open = () => { sim.footswitch(2, true); sim.run(1200); sim.footswitch(2, false); sim.run(200); };
  open();
  const seen = watch(sim);
  tap(sim, 4);                              // A: no group there
  let state = await pedal.getState();
  assert.equal(state.bank, 0);
  assert.deepEqual(state.labels, home);
  assert.deepEqual(seen, [], "and the press of A does nothing else");
  open();
  sim.run(9000);
  assert.equal((await pedal.getState()).labels[0], "0+", "still waiting");
  sim.run(1500);
  state = await pedal.getState();
  assert.equal(state.bank, 0);
  assert.deepEqual(state.labels, home);
});

test("a Scene Save stores the bank's toggles into a scene, kept after a restart", async () => {
  const sim = simWithDemo();
  let pedal = await Pedal.open(sim.access);
  const hold = (id) => { sim.footswitch(id, true); sim.run(1200); sim.footswitch(id, false); sim.run(600); };
  hold(2);                                  // Bank Direct on HOME: group 0+, then bank 2
  tap(sim, 0);
  tap(sim, 2);
  let state = await pedal.getState();
  assert.equal(state.bank, 2);
  assert.deepEqual(state.toggles.slice(0, 3), [false, false, false]);
  tap(sim, 1);                              // REVS and BLNK on: not the demo's mix (1 and 3)
  tap(sim, 5);
  for (let i = 0; i < 2; i++) {             // a double press of A saves into A's held scene
    sim.footswitch(4, true); sim.run(60); sim.footswitch(4, false); sim.run(60);
  }
  sim.run(800);
  state = await pedal.getState();
  assert.deepEqual(state.toggles.slice(0, 6), [false, true, false, false, false, true], "saving presses nothing");
  tap(sim, 1);                              // both off again, then held A brings them back
  tap(sim, 5);
  hold(4);
  state = await pedal.getState();
  assert.deepEqual(state.toggles.slice(0, 6), [false, true, false, false, false, true]);
  // In flash: a pedal started from it recalls the saved scene
  tap(sim, 1);
  tap(sim, 5);
  const again = new Simulator(module, { persist: false });
  again.flash = sim.flashNow();
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  again.run(1300);
  pedal = await Pedal.open(again.access);
  const holdAgain = (id) => { again.footswitch(id, true); again.run(1200); again.footswitch(id, false); again.run(600); };
  holdAgain(2);
  tap(again, 0);
  tap(again, 2);
  assert.equal((await pedal.getState()).bank, 2);
  holdAgain(4);
  state = await pedal.getState();
  assert.deepEqual(state.toggles.slice(0, 6), [false, true, false, false, false, true]);
});

test("a page the pedal was rewriting when the power went is finished from its copy at the next start", async () => {
  const sim = simWithDemo();
  let pedal = await Pedal.open(sim.access);
  const hold = (s, id) => { s.footswitch(id, true); s.run(1200); s.footswitch(id, false); s.run(600); };
  const toBank2 = (s) => { hold(s, 2); tap(s, 0); tap(s, 2); };
  toBank2(sim);
  tap(sim, 1);
  tap(sim, 5);
  for (let i = 0; i < 2; i++) {             // Scene Save: a page patch
    sim.footswitch(4, true); sim.run(60); sim.footswitch(4, false); sim.run(60);
  }
  sim.run(800);
  tap(sim, 1);
  tap(sim, 5);
  // The copy page, then the log with its last note: [page address][sum][0 when done]
  const COPY = 0x3E800, LOG = 0x3F000, BASE = 0x10000;
  const flash = sim.flashNow();
  const view = new DataView(flash.buffer, flash.byteOffset);
  let last = -1;
  for (let i = 0; i < 256; i++) if (view.getUint32(LOG + 8 * i, true) !== 0xFFFFFFFF) last = i;
  assert.ok(last >= 0, "the patch left a note");
  const note = LOG + 8 * last;
  assert.equal(view.getUint16(note + 6, true), 0, "marked done");
  const page = view.getUint32(note, true) - BASE;
  assert.ok(flash.slice(COPY, COPY + 2048).every((b) => b === 0xFF), "the copy erased for the next one");
  // Cut after the erase: the copy written, the page blank, the note not done
  const cut = flash.slice();
  cut.set(flash.slice(page, page + 2048), COPY);
  cut.fill(0xFF, page, page + 2048);
  cut[note + 6] = 0xFF; cut[note + 7] = 0xFF;
  const again = new Simulator(module, { persist: false });
  again.flash = cut;
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  again.run(1300);
  const after = again.flashNow();
  assert.deepEqual(after.slice(page, page + 2048), flash.slice(page, page + 2048), "the page is back");
  assert.equal(after[note + 6] | after[note + 7], 0, "and the note done");
  assert.ok(after.slice(COPY, COPY + 2048).every((b) => b === 0xFF), "and the copy erased");
  pedal = await Pedal.open(again.access);
  toBank2(again);
  hold(again, 4);                           // the scene saved before the cut
  const state = await pedal.getState();
  assert.deepEqual(state.toggles.slice(0, 6), [false, true, false, false, false, true]);
  // A note cut before its address was written is left alone: the page was not touched yet
  const early = flash.slice();
  early.fill(0x00, page, page + 16);
  early[note + 2] = 0xFF; early[note + 3] = 0xFF; early[note + 6] = 0xFF; early[note + 7] = 0xFF;
  const third = new Simulator(module, { persist: false });
  third.flash = early;
  third.start();
  clearInterval(third.timer);
  clearInterval(third.saveTimer);
  third.run(1300);
  assert.deepEqual(third.flashNow().slice(page, page + 16), new Uint8Array(16));
});

// The 7x10 font of the firmware as its picture draws it, rows of 16 bits
// from ' ' on, the leftmost pixel in bit 15
const font7x10 = (() => {
  const src = fs.readFileSync(path.join(root, "firmware/Middlewares/stm32-ssd1306-master/ssd1306/fonts/7x10.txt"), "utf8");
  return src.split("\n").filter((line) => /^[#.]{7}$/.test(line))
    .map((line) => parseInt(line.replace(/#/g, "1").replace(/\./g, "0").padEnd(16, "0"), 2));
})();

// Whether the info line (x 50-127, y 6-15) holds just this text
function infoLineIs(sim, text) {
  const screen = sim.screen();
  for (let x = 50; x < 128; x++) {
    for (let y = 6; y < 16; y++) {
      const i = Math.floor((x - 50) / 7), ch = text.charCodeAt(i);
      const want = i < text.length && ch > 32
        && Boolean((font7x10[(ch - 32) * 10 + y - 6] << ((x - 50) % 7)) & 0x8000);
      const lit = Boolean(screen[(y >> 3) * 130 + x] & (1 << (y & 7)));
      if (lit !== want) return false;
    }
  }
  return true;
}

test("with Setlist_Display, the info line shows the place in the setlist and the next song", () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the demo's power on banner goes by first
  assert.ok(infoLineIs(sim, "1/10>S01"), "HOME opens the setlist");
  tap(sim, 9);                              // Bank Up: the next song
  assert.ok(infoLineIs(sim, "2/10>S04"), "the second song, bank 12, and the one after it");
  tap(sim, 8);
  tap(sim, 8);                              // Bank Down from HOME: the last song
  assert.ok(infoLineIs(sim, "10/10 END"));
  tap(sim, 9);                              // round to HOME, then to a bank not in the list
  tap(sim, 0);
  assert.ok(infoLineIs(sim, "looper"), "a bank off the setlist keeps its own info");
});

// Whether the screen holds this text in the 7x10 font with its top left at x, y
function textAt(sim, x, y, text, inverted = false) {
  for (let i = 0; i < text.length; i++) {
    for (let row = 0; row < 10; row++) {
      for (let c = 0; c < 7; c++) {
        const want = Boolean((font7x10[(text.charCodeAt(i) - 32) * 10 + row] << c) & 0x8000) !== inverted;
        if (lit(sim, x + i * 7 + c, y + row) !== want) return false;
      }
    }
  }
  return true;
}

// The setlist in slot 1's flash, up to its end
const setlistAt = 0x20000 + 24048;
function setlistOf(sim) {
  const list = [];
  for (const b of sim.flashNow().subarray(setlistAt, setlistAt + 32)) {
    if (b >= 32) break;
    list.push(b);
  }
  return list;
}

// Bank Down and Bank Up held together, which opens the editor and closes it
function holdBoth(sim) {
  sim.footswitch(8, true);
  sim.footswitch(9, true);
  sim.run(2200);
  sim.footswitch(8, false);
  sim.footswitch(9, false);
  sim.run(600);
}

test("the on-pedal editor saves and reloads a disabled bank jump", () => {
  const sim = simWithDemo();
  sim.run(10000);
  holdBoth(sim);
  tap(sim, 7);                              // D opens settings
  for (let i = 0; i < 5; i++) tap(sim, 1);  // next field to BANKJUMP
  for (let i = 0; i < 8; i++) tap(sim, 2);  // decrement from the demo's 8 to 0
  tap(sim, 1);                              // moving the cursor saves the value
  assert.equal(sim.flashNow()[0x20000 + 11], 32);
  tap(sim, 0);                              // read it again and increase by one
  tap(sim, 3);
  tap(sim, 1);
  assert.equal(sim.flashNow()[0x20000 + 11], 1);
});

// HOME's button 1 plays note 60, button 2 switches to configuration 2 after
// five seconds, and pedal 1 is a plain one
const EDITOR_DEMO = [
  "b = d['Button_Settings']; r = (b.Bank_Number.astype(str) == '0') & (b.Button_Identifier.astype(str) == '1')",
  "b.loc[r, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_Velocity_(Note)', 'A_OffValue_(CC)', 'A_Toggle_(CC/PB/Note)']] = ['Note', '1', '60', '100', '', 'N']",
  "e = d['Expression_Settings']",
  "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Curve', 'Toe_Button', 'Auto_Button']] = ['0', '4095', 'Linear', '', '']",
  "r = (b.Bank_Number.astype(str) == '0') & (b.Button_Identifier.astype(str) == '2')",
  "b.loc[r, [k + c for k in 'ABC' for c in ('_CommandType', '_Channel_(PC/CC/Note/PB)', '_Number_(PC/CC/Note)', '_OnValue_(CC/PB)', '_OffValue_(CC)', '_KeyMode_(Key)')]] = ''",
  "b.loc[r, ['A_CommandType', 'A_Duration_(Note/PB)', 'B_CommandType', 'B_Duration_(Note/PB)']] = ['Wait', '2500', 'Wait', '2500']",
  "b.loc[r, ['C_CommandType', 'C_KeyMode_(Key)', 'C_OnValue_(CC/PB)']] = ['Bank', 'Config', '2']",
].join("\n");
const SLOTS_AT = [0x20000, 0x26000 + 4 * 0x800];   // configurations 1 and 2 in the flash
const quickTap = (sim, i) => { sim.footswitch(i, true); sim.run(60); sim.footswitch(i, false); sim.run(60); };

test("a note tried out in the editor is always let go, by another try or by leaving it (before 1.68, it stayed on)", async () => {
  const sim = simWithDemo(await flashWith(packDemo(EDITOR_DEMO)));
  sim.run(10000);
  holdBoth(sim);
  for (let i = 0; i < 6; i++) quickTap(sim, 1);   // to NOTE
  const seen = watch(sim);
  const notes = () => seen.splice(0).filter((m) => m.startsWith("USB")).map((m) => m.slice(4));
  quickTap(sim, 6);                         // C, 4 and C again, all within its 400 ms
  quickTap(sim, 3);
  quickTap(sim, 6);
  sim.run(600);
  assert.deepEqual(notes(), ["90 3c 64", "80 3c 00", "90 3d 64", "80 3d 00"]);
  sim.footswitch(8, true);
  sim.footswitch(9, true);
  sim.run(1850);
  quickTap(sim, 6);                         // tried out as the two seconds end
  sim.run(600);
  assert.deepEqual(notes(), ["90 3d 64", "80 3d 00"]);
});

test("an expression pedal's CC changed in the editor is the one it sends (before 1.68, from the next start)", async () => {
  const sim = simWithDemo(await flashWith(packDemo(EDITOR_DEMO)));
  sim.run(10000);
  const seen = watch(sim);
  const numbers = () => {
    seen.length = 0;
    sim.pedal(0, 3000); sim.run(500);
    sim.pedal(0, 500); sim.run(500);
    return [...new Set(seen.filter((m) => m.startsWith("USB b0")).map((m) => parseInt(m.slice(7, 9), 16)))];
  };
  assert.deepEqual(numbers(), [11]);
  holdBoth(sim);
  quickTap(sim, 7);                         // the settings
  for (let i = 0; i < 21; i++) quickTap(sim, 1);
  assert.ok(textAt(sim, 0, 52, "EXP1 CC  11", true), "the cursor on it");
  quickTap(sim, 3);
  quickTap(sim, 3);
  seen.length = 0;
  holdBoth(sim);
  assert.deepEqual(seen.filter((m) => m.startsWith("USB")), [], "nothing sent by the change");
  assert.deepEqual(numbers(), [13]);
});

test("a value being changed stops as the cursor moves on, and Up by starts at one bank", async () => {
  const sim = simWithDemo(await flashWith(packDemo(EDITOR_DEMO)));
  sim.run(10000);
  const command = () => [...sim.flashNow().subarray(0x20000 + 432, 0x20000 + 436)];
  const was = command();
  assert.equal(was[1], 60);
  holdBoth(sim);
  for (let i = 0; i < 6; i++) quickTap(sim, 1);
  sim.footswitch(3, true);                  // 4 held on NOTE while 2 goes on to VELOCITY
  sim.run(100);
  quickTap(sim, 1);
  sim.run(1500);
  sim.footswitch(3, false);
  sim.run(60);
  quickTap(sim, 5);                         // B: the next command, this one written
  assert.deepEqual(command(), [was[0], 61, was[2], was[3]]);
  quickTap(sim, 4);
  for (let i = 0; i < 3; i++) quickTap(sim, 0);   // back up to TYPE
  quickTap(sim, 3);                         // Bank
  quickTap(sim, 1);
  quickTap(sim, 3);                         // Up by
  quickTap(sim, 5);
  assert.deepEqual(command(), [0x41, 1, 0, 0]);
});

test("a configuration switched with the editor open closes the editor first, so what it held is not written over the new one", async () => {
  const packed = packDemo(EDITOR_DEMO);
  const sim = simWithDemo(await flashWith(packed));
  const pedal = await Pedal.open(sim.access);
  pedal.pause = 0;
  await running(sim, async () => {
    await pedal.selectSlot(1);
    await pedal.writeImage(firmwareVersion, packed.config, packed.image);
  });
  pedal.reset();
  await null;
  sim.run(10000);
  const command = (slot) => sim.flashNow()[SLOTS_AT[slot] + 433];
  assert.deepEqual([command(0), command(1)], [60, 60]);
  quickTap(sim, 1);                         // configuration 2, in five seconds
  holdBoth(sim);
  for (let i = 0; i < 6; i++) quickTap(sim, 1);
  quickTap(sim, 3);                         // note 61, not written yet
  assert.ok(textAt(sim, 0, 0, "EDIT COMMANDS *"));
  assert.deepEqual([command(0), command(1)], [60, 60]);
  sim.run(3000);
  assert.ok(!textAt(sim, 0, 0, "EDIT COMMANDS"), "the editor is closed");
  assert.deepEqual([command(0), command(1)], [61, 60]);
});

test("the editor's setlist screen moves, takes out and puts in songs (before 1.23, it had none)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the power on banner goes by first
  assert.deepEqual(setlistOf(sim), [0, 12, 15, 13, 14, 18, 16, 17, 19, 20]);
  tap(sim, 0);                              // the index to LOOP, bank 2
  holdBoth(sim);
  tap(sim, 7);
  tap(sim, 7);                              // D twice: the commands, the settings, the setlist
  assert.ok(textAt(sim, 0, 0, "EDIT SETLIST"), "the setlist screen");
  assert.ok(textAt(sim, 0, 12, "SONG 1   1  HOME", true), "the cursor on the first song, its bank's number and name");

  tap(sim, 1);                              // to song 2, bank 13 (12 counted from 0)
  tap(sim, 5);                              // B: one place later
  tap(sim, 1);                              // leaving the line writes it
  assert.deepEqual(setlistOf(sim), [0, 15, 12, 13, 14, 18, 16, 17, 19, 20]);

  for (let i = 0; i < 14; i++) tap(sim, 2);   // song 4 from bank 14 down past bank 1, to ---
  for (let i = 0; i < 3; i++) tap(sim, 2);    // where it stays
  tap(sim, 0);                              // back to song 3, the song taken out
  assert.deepEqual(setlistOf(sim), [0, 15, 12, 14, 18, 16, 17, 19, 20]);

  tap(sim, 6);                              // C: the bank the pedal is on, LOOP, in before song 3
  tap(sim, 4);                              // and A one place earlier
  assert.ok(textAt(sim, 0, 22, "SONG 2   2  LOOP", true));
  holdBoth(sim);                            // closing writes it
  assert.deepEqual(setlistOf(sim), [0, 1, 15, 12, 14, 18, 16, 17, 19, 20]);

  const pedal = await Pedal.open(sim.access);
  tap(sim, 9);                              // Bank Up follows the new order
  assert.equal((await running(sim, () => pedal.getState())).bank, 15);
});

test("an empty setlist is started on the pedal from its END line, and a full one takes no more", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d['Setlist'] = d['Setlist'].iloc[0:0]")));
  sim.run(10000);
  assert.deepEqual(setlistOf(sim), []);
  tap(sim, 1);                              // the index to FX, bank 3
  holdBoth(sim);
  tap(sim, 7);
  tap(sim, 7);
  assert.ok(textAt(sim, 0, 12, "END", true), "only the END line");
  tap(sim, 3);                              // 4 on END changes nothing
  tap(sim, 6);                              // C puts FX in
  tap(sim, 3);                              // and 4 makes it bank 4
  tap(sim, 1);
  assert.deepEqual(setlistOf(sim), [3]);
  for (let i = 0; i < 35; i++) tap(sim, 6); // C again and again: 32 songs at most
  holdBoth(sim);
  assert.deepEqual(setlistOf(sim), [3, ...Array(31).fill(2)]);
});

test("with USB_Ports at 3, cable 1 goes straight to DIN and the pedal answers on the cable asked", async () => {
  const flash = await flashWith(packDemo("g = d['Global_Settings']\ng.loc[g.Label == 'USB_Ports', 'Value'] = '3'"));
  const sim = simWithDemo(flash);
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  const events = [];
  sim.onUsbEvents = (data) => { for (let i = 0; i < data.length; i += 4) events.push(data.slice(i, i + 4)); };
  const bank = (await pedal.getState()).bank;
  events.length = 0;

  // On cable 1 the demo's Bank_Change_CC, a remote press and a SysEx for the
  // device behind: all on DIN as they came, none of it seen by the pedal
  sim.usbEvents([0x1b, 0xb0, 32, 7, 0x1b, 0xbf, 102, 127, 0x14, 0xf0, 0x00, 0x20, 0x17, 0x33, 0x01, 0xf7, 0x1b, 0xbf, 102, 0]);
  sim.run(300);
  assert.deepEqual(seen.filter((m) => m.startsWith("DIN")), ["DIN b0 20 07", "DIN bf 66 7f", "DIN f0 00 20 33 01 f7", "DIN bf 66 00"]);
  assert.deepEqual(events, [], "nothing back on USB");
  assert.equal((await pedal.getState()).bank, bank);
  events.length = 0;

  // GET_VERSION on cables 2 and 0 at once, their halves interleaved
  sim.usbEvents([0x24, 0xf0, 0x7d, 0x3a, 0x04, 0xf0, 0x7d, 0x3a, 0x25, 0xf7, 0, 0, 0x05, 0xf7, 0, 0]);
  sim.run(10);
  await null;
  const answers = events.filter((e) => e[1] === 0xf0 && e[3] === 0x3b).map((e) => e[0] >> 4);
  assert.deepEqual(answers, [2, 0]);
  events.length = 0;

  // What the pedal sends goes out on cables 0 and 2 alike
  sim.usbIn([0xb0, 32, 12]);               // bank 12 sends its enter list
  sim.run(300);
  await null;
  const on = (cable) => events.filter((e) => e[0] >> 4 === cable).map((e) => [e[0] & 15, ...e.slice(1)]);
  assert.ok(on(0).length > 0);
  assert.deepEqual(on(2), on(0));
  assert.deepEqual(on(1), []);
});

test("the tools know the three ports by name on macOS, Windows and Linux", () => {
  const kinds = (names) => names.map(portKind);
  assert.deepEqual(kinds(["MIDI Commander Custom", "MIDI Commander Custom Pedal", "MIDI Commander Custom DIN", "MIDI Commander Custom Config"]),
    ["pedal", "pedal", "din", "config"]);
  assert.deepEqual(kinds(["MIDI Commander Custom", "MIDIOUT2 (MIDI Commander Custom)", "MIDIIN3 (MIDI Commander Custom)"]),
    ["pedal", "din", "config"]);
  assert.deepEqual(kinds(["MIDI Commander Custom:MIDI Commander Custom MIDI 1 20:0", "MIDI Commander Custom:MIDI Commander Custom MIDI 2 20:1",
    "MIDI Commander Custom:MIDI Commander Custom MIDI 3 20:2"]), ["pedal", "din", "config"]);
});

// The Kemper reporting one parameter, as it answers the beacon
const kemperParam = (page, param, value) => [0xf0, 0x00, 0x20, 0x33, 0x00, 0x00, 0x01, 0x00, page, param, (value >> 7) & 0x7f, value & 0x7f, 0xf7];
const lit = (sim, x, y) => Boolean(sim.screen()[(y >> 3) * 130 + x] & (1 << (y & 7)));

test("with Kemper_Mode, the amp's tuner takes the screen while it is up", async () => {
  const sim = simWithDemo(await flashWith(packDemo("g = d['Global_Settings']\ng.loc[g.Label == 'Kemper_Mode', 'Value'] = 'Y'")));
  sim.run(10000);                           // the demo's power on banner goes by first
  const kemper = (page, param, value) => { sim.usbIn(kemperParam(page, param, value)); sim.run(60); };
  assert.ok(infoLineIs(sim, "1/10>S01"));

  kemper(0x7f, 0x7e, 1);                    // the tuner opens: no note yet
  assert.ok(!infoLineIs(sim, "1/10>S01"), "the tuner has the screen");
  assert.ok(lit(sim, 64, 40) && lit(sim, 64, 52), "the scale's middle mark");
  assert.ok(!lit(sim, 64, 56), "and no needle");

  kemper(0x7d, 0x54, 57);                   // an A
  kemper(0x7c, 0x0f, 8192 + 100);           // in tune: the note boxed in, the needle solid
  assert.ok(lit(sim, 48, 1) && lit(sim, 80, 1), "the box");
  assert.ok(lit(sim, 65, 56), "the needle, filled in");

  kemper(0x7c, 0x0f, 8192 + 3400);          // sharp: the needle at the right end
  assert.ok(!lit(sim, 48, 1) && !lit(sim, 80, 1), "no box");
  assert.ok(lit(sim, 122, 50) && lit(sim, 122, 60) && !lit(sim, 124, 56), "the needle's outline");
  assert.ok(!lit(sim, 65, 56));

  kemper(0x7f, 0x7e, 0);                    // closed on the amp: the bank is back
  sim.run(100);
  assert.ok(infoLineIs(sim, "1/10>S01"));

  kemper(0x7d, 0x54, 64);                   // a note opens it too, then the amp goes quiet
  assert.ok(!infoLineIs(sim, "1/10>S01"));
  sim.run(3500);
  assert.ok(infoLineIs(sim, "1/10>S01"), "an amp that stops answering takes its tuner away");
});

test("with Kemper_Mode, the button LEDs show the amp's tuner too", async () => {
  const sim = simWithDemo(await flashWith(packDemo("g = d['Global_Settings']\ng.loc[g.Label == 'Kemper_Mode', 'Value'] = 'Y'")));
  sim.run(10000);
  const kemper = (page, param, value) => { sim.usbIn(kemperParam(page, param, value)); sim.run(60); };
  // The eight button LEDs lit, as a string: 1 2 3 4 / A B C D
  const shown = () => { const l = sim.leds(); return [0, 1, 2, 3].map((i) => (l[i] ? "1" : "0")).join("") + "/" + [4, 5, 6, 7].map((i) => (l[i] ? "1" : "0")).join(""); };
  sim.usbIn([0xb0, 30, 127]);               // something lit before, by the computer or a press
  const before = Array.from(sim.leds());

  kemper(0x7f, 0x7e, 1);                    // the tuner opens: no note yet, all dark
  assert.equal(shown(), "0000/0000");
  assert.deepEqual(Array.from(sim.leds()).slice(8), [0, 0], "the bank switches dark too");
  kemper(0x7d, 0x54, 57);                   // an A
  kemper(0x7c, 0x0f, 8192 - 3000);          // far flat: 1 and A
  assert.equal(shown(), "1000/1000");
  kemper(0x7c, 0x0f, 8192 - 1000);          // a little flat: 2 and B
  assert.equal(shown(), "0100/0100");
  kemper(0x7c, 0x0f, 8192 + 100);           // in tune: all eight
  assert.equal(shown(), "1111/1111");
  kemper(0x7c, 0x0f, 8192 + 1000);          // a little sharp: 3 and C
  assert.equal(shown(), "0010/0010");
  kemper(0x7c, 0x0f, 16383);                // far sharp: 4 and D
  assert.equal(shown(), "0001/0001");

  kemper(0x7f, 0x7e, 0);                    // closed: the LEDs as they were
  assert.deepEqual(Array.from(sim.leds()), before);

  kemper(0x7d, 0x54, 64);                   // open again, then the amp goes quiet
  kemper(0x7c, 0x0f, 8192);
  assert.equal(shown(), "1111/1111");
  sim.run(3500);
  assert.deepEqual(Array.from(sim.leds()), before, "an amp that stops answering gives the LEDs back");
});

// The GT-1000 answering a question: DT1 with the address as four 7 bit bytes
function gtData(address, data) {
  const body = [(address >> 24) & 0x7f, (address >> 16) & 0x7f, (address >> 8) & 0x7f, address & 0x7f, ...data];
  const sum = (128 - (body.reduce((a, b) => a + b, 0) & 0x7f)) & 0x7f;
  return [0xf0, 0x41, 0x10, 0x00, 0x00, 0x00, 0x4f, 0x12, ...body, sum, 0xf7];
}
const hex = (bytes) => bytes.map((b) => b.toString(16).padStart(2, "0")).join(" ");
const gtAsk = (a, size) => {
  const body = [(a >> 24) & 0x7f, (a >> 16) & 0x7f, (a >> 8) & 0x7f, a & 0x7f, 0, 0, 0, size];
  const sum = (128 - (body.reduce((x, y) => x + y, 0) & 0x7f)) & 0x7f;
  return "DIN " + hex([0xf0, 0x41, 0x7f, 0x00, 0x00, 0x00, 0x4f, 0x11, ...body, sum, 0xf7]);
};

test("with GT1000_Mode, the patch name is on the display and the ASSIGNs light the buttons", async () => {
  const sim = simWithDemo(await flashWith(packDemo("g = d['Global_Settings']\ng.loc[g.Label == 'GT1000_Mode', 'Value'] = 'Y'")));
  const seen = watch(sim);
  sim.run(10000);                           // the demo's power on banner goes by first
  assert.ok(seen.includes("DIN f0 41 7f 00 00 00 4f 12 7f 00 00 01 01 7f f7"), "asked to report changes");
  assert.ok(seen.includes(gtAsk(0x00000000, 4)), "and asked for the patch number every second");
  assert.ok(!seen.some((m) => m.includes(" 4f 11 10 00 ")), "nothing of a patch not heard of yet");
  tap(sim, 1);                              // the FX bank: switch 1 sends CC 10, a toggle
  seen.length = 0;

  const unit = (address, data) => { sim.usbIn(gtData(address, data)); sim.run(60); };
  unit(0x00000000, [0, 0, 0, 12]);          // patch 12: the pedal asks for the rest of it
  assert.ok(seen.includes(gtAsk(0x10000000, 16)), "the name");
  assert.ok(seen.includes(gtAsk(0x10000300, 14)) && seen.includes(gtAsk(0x10000a40, 14)), "the sixteen ASSIGNs");

  unit(0x10000000, [..."Lead Boost      "].map((c) => c.charCodeAt(0)));
  sim.run(200);
  assert.ok(infoLineIs(sim, "Lead Boost"), "the patch name in the info line");

  // ASSIGN 1: on, target 158 (DELAY 1 ON OFF), min 0, max 1, source 31 (CC 10)
  seen.length = 0;
  unit(0x10000300, [1, 0, 0, 9, 14, 0, 0, 0, 0, 0, 0, 0, 1, 31]);
  assert.ok(seen.includes(gtAsk(0x10001d00, 1)), "the switch of the effect it switches");
  const pedal = await Pedal.open(sim.access);
  assert.equal((await running(sim, () => pedal.getState())).toggles[0], false);

  unit(0x10001d00, [1]);                    // DELAY 1 on: the button sending CC 10 lights
  sim.run(100);
  assert.equal((await running(sim, () => pedal.getState())).toggles[0], true);
  unit(0x10001d00, [0]);                    // and off again, switched on the unit
  sim.run(100);
  assert.equal((await running(sim, () => pedal.getState())).toggles[0], false);

  unit(0x10001c00, [1]);                    // an effect no ASSIGN switches changes nothing
  sim.run(100);
  assert.equal((await running(sim, () => pedal.getState())).toggles[0], false);
  const garbled = gtData(0x10001d00, [1]);
  garbled[garbled.length - 2] ^= 1;         // nor does a message with the wrong sum
  sim.usbIn(garbled);
  sim.run(100);
  assert.equal((await running(sim, () => pedal.getState())).toggles[0], false);
});

// The 6x8 font as its picture draws it, a row of 8 bits per line, the leftmost pixel in bit 7
const font6x8 = fs.readFileSync(path.join(root, "firmware/Middlewares/stm32-ssd1306-master/ssd1306/fonts/6x8.txt"), "utf8")
  .split("\n").filter((line) => /^[#.]{6}$/.test(line))
  .map((line) => parseInt(line.replace(/#/g, "1").replace(/\./g, "0").padEnd(8, "0"), 2));

// Whether the screen holds this text in the 6x8 font with its top left at x, y
test("a box of switches on an expression jack holds down the pedal's switches", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '2', ['Output', 'Min_ADC', 'Max_ADC', 'Invert', 'Box_2', 'Box_3']] = ['Switches', '0', '4095', 'N', '2', 'Up']",
  ].join("\n"))));
  const pedal = await Pedal.open(sim.access);
  const bank = async () => (await running(sim, () => pedal.getState())).bankName;
  const box = (value) => { sim.pedal(1, value); sim.run(300); };
  const seen = watch(sim);
  box(0);
  assert.equal(await bank(), "HOME");

  box(1024);                                // switch 1 holds nothing down
  box(0);
  assert.equal(await bank(), "HOME");
  box(2048);                                // switch 2 is switch 2: the index goes to FX
  box(0);
  sim.run(600);
  assert.equal(await bank(), "FX");
  box(3072);                                // switch 3 is Bank Up
  box(0);
  sim.run(600);
  assert.notEqual(await bank(), "FX");
  box(4095);                                // past the last level, a pedal at the toe: nothing
  box(0);
  assert.deepEqual(seen.filter((m) => /^(USB|DIN) b[0-9a-f] 0b /.test(m)), [], "and no CC of a pedal");
});

test("a box's switch holds as long as it is down; a press from the page lets go after 10 s (before 1.15, both did)", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '2', ['Output', 'Min_ADC', 'Max_ADC', 'Invert', 'Box_2']] = ['Switches', '0', '4095', 'N', '1']",
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '1') & (b.Button_Identifier == '1'), 'Momentary_Hold'] = 'Y'",
  ].join("\n"))));
  tap(sim, 0);                              // the index to LOOP, where switch 1 is CC 1, momentary when held
  const seen = watch(sim);
  const cc1 = () => seen.splice(0).filter((m) => m.startsWith("USB b0 01 "));
  sim.pedal(1, 2048);                       // box switch 2 holds switch 1
  sim.run(16000);
  assert.deepEqual(cc1(), ["USB b0 01 7f"], "held 16 s, still down");
  sim.pedal(1, 0);
  sim.run(600);
  assert.deepEqual(cc1(), ["USB b0 01 00"], "let go with the box");

  const pedal = await Pedal.open(sim.access);
  await running(sim, () => pedal.press("1", true));
  sim.run(16000);
  assert.deepEqual(cc1(), ["USB b0 01 7f", "USB b0 01 00"], "a press from the page left down lets go by itself");
});

function smallTextAt(sim, x, y, text, inverted = false) {
  for (let i = 0; i < text.length; i++) {
    for (let row = 0; row < 8; row++) {
      for (let c = 0; c < 6; c++) {
        const want = Boolean((font6x8[(text.charCodeAt(i) - 32) * 8 + row] << c) & 0x80) !== inverted;
        if (lit(sim, x + i * 6 + c, y + row) !== want) return false;
      }
    }
  }
  return true;
}

const cellRows = (sim) => Array.from({ length: 44 }, (_, y) => Array.from({ length: 128 }, (_, x) => lit(sim, x, y + 20)).join()).join();

test("with the bank switches at MIDI only and labelled, the screen shows ten cells", async () => {
  const demoWith = async (mode, down, up) => {
    const tweak = [
      "g = d['Global_Settings']",
      `g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = '${mode}'`,
      "s = d['BankSwitch_Settings']",
      "s['Label'] = ''",
      `s.loc[(s.Switch == 'Down') & (s.Press == 'Short'), 'Label'] = '${down}'`,
      `s.loc[(s.Switch == 'Up') & (s.Press == 'Short'), 'Label'] = '${up}'`,
    ].join("\n");
    const sim = simWithDemo(await flashWith(packDemo(tweak)));
    sim.run(10000);                         // the demo's power on banner goes by first
    return sim;
  };
  // Five to a row, Bank Up on top and Bank Down below, in the 6x8 font
  const ten = await demoWith("MIDI only", "PREV", "NEXT");
  assert.ok(smallTextAt(ten, 102, 26, "NEXT"), "Bank Up's label, top right");
  assert.ok(smallTextAt(ten, 102, 48, "PREV"), "Bank Down's label, bottom right");
  // and the computer can write on them too (1.34), four characters there
  const pedal = await Pedal.open(ten.access);
  await running(ten, () => pedal.ask([82, 9, 0, ...Array.from("Tempo", (c) => c.charCodeAt(0))], 83, 1000));
  ten.run(200);
  assert.ok(smallTextAt(ten, 102, 26, "Temp"), "Bank Up's label from the computer");
  assert.ok(smallTextAt(ten, 102, 48, "PREV"));

  // One label is enough; the other switch shows its name
  const one = await demoWith("MIDI only", "", "NEXT");
  assert.ok(smallTextAt(one, 102, 26, "NEXT"));
  assert.ok(smallTextAt(one, 108, 48, "DN"));

  // Changing bank, or with no label at all, the eight cells as before
  const plain = cellRows(await demoWith("Bank+MIDI", "", ""));
  assert.equal(cellRows(await demoWith("Bank+MIDI", "PREV", "NEXT")), plain, "the switches change bank: no labels for them");
  assert.equal(cellRows(await demoWith("MIDI only", "", "")), plain, "no labels: the screen as it always was");
});

test("at MIDI only, a bank switch momentary when held sends as it goes down: a toggle held goes back, a plain CC is On while held (1.42)", async () => {
  const tweak = (longs) => [
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = 'MIDI only'",
    "s = d['BankSwitch_Settings']",
    "s.loc[(s.Switch == 'Down') & (s.Press == 'Short'), ['Momentary_Hold', 'A_Toggle_(CC/PB/Note)']] = ['Y', 'Y']",
    "s.loc[(s.Switch == 'Up') & (s.Press == 'Short'), ['Momentary_Hold', 'A_Toggle_(CC/PB/Note)']] = ['Y', 'N']",
    longs ? "" : "s.loc[s.Press == 'Long', [c for c in s.columns if c.endswith('_CommandType')]] = ''",
  ].join("\n");
  const sim = simWithDemo(await flashWith(packDemo(tweak(false))));
  sim.run(10000);                           // the demo's power on banner goes by first
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const press = (id, ms) => { sim.footswitch(id, true); sim.run(50); const down = usb(); sim.run(ms); sim.footswitch(id, false); sim.run(300); return [down, usb()]; };

  // Bank Down, a toggle: a tap latches it, the next tap lets it go
  assert.deepEqual(press(8, 50), [["USB b0 51 7f"], []], "on as it goes down, nothing on release");
  assert.equal(sim.leds()[8], 16, "and lit");
  assert.deepEqual(press(8, 50), [["USB b0 51 00"], []]);
  assert.equal(sim.leds()[8], 0);
  // held past the long press: on only while held
  assert.deepEqual(press(8, 1500), [["USB b0 51 7f"], ["USB b0 51 00"]]);
  assert.equal(sim.leds()[8], 0);

  // Bank Up, a plain CC: On while held, Off on release, however short
  assert.deepEqual(press(9, 50), [["USB b0 52 7f"], ["USB b0 52 00"]]);
  assert.deepEqual(press(9, 1500), [["USB b0 52 7f"], ["USB b0 52 00"]]);

  // With a long press list the hold is that list's: the short one waits for the release, as before
  const withLong = simWithDemo(await flashWith(packDemo(tweak(true))));
  withLong.run(10000);
  const seen2 = watch(withLong);
  withLong.footswitch(8, true);
  withLong.run(50);
  assert.deepEqual(seen2.splice(0).filter((m) => m.startsWith("USB")), [], "nothing until it is let go");
  withLong.footswitch(8, false);
  withLong.run(300);
  assert.deepEqual(seen2.splice(0).filter((m) => m.startsWith("USB")), ["USB b0 51 7f"]);
});

test("at MIDI only, a bank switch's toggle lights its LED and its cell, and follows the computer (before 1.36, neither)", async () => {
  const tweak = [
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = 'MIDI only'",
    "s = d['BankSwitch_Settings']",
    "s['Label'] = ''",
    "s.loc[(s.Switch == 'Down') & (s.Press == 'Short'), ['Label', 'A_Toggle_(CC/PB/Note)']] = ['PREV', 'Y']",
    "s.loc[(s.Switch == 'Up') & (s.Press == 'Short'), ['Label', 'A_Toggle_(CC/PB/Note)']] = ['NEXT', 'Y']",
  ].join("\n");
  const sim = simWithDemo(await flashWith(packDemo(tweak)));
  sim.run(10000);                           // the demo's power on banner goes by first
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const down = () => smallTextAt(sim, 102, 48, "PREV", true);
  const up = () => smallTextAt(sim, 102, 26, "NEXT", true);

  tap(sim, 8);                              // Bank Down: its CC 81 on
  assert.deepEqual(usb(), ["USB b0 51 7f"]);
  assert.equal(sim.leds()[8], 16, "its LED stays lit after the press");
  assert.ok(down(), "and its cell is inverted");
  assert.equal(sim.leds()[9], 0);
  assert.ok(smallTextAt(sim, 102, 26, "NEXT"), "Bank Up's is not");

  sim.usbIn([0xb0, 81, 0]);                 // the computer turns it off
  sim.run(100);
  assert.equal(sim.leds()[8], 0);
  assert.ok(smallTextAt(sim, 102, 48, "PREV"));
  tap(sim, 8);
  assert.deepEqual(usb(), ["USB b0 51 7f"], "so the next press turns it on again");
  assert.ok(down());

  sim.usbIn([0xb0, 82, 127]);               // and Bank Up's on
  sim.run(100);
  assert.equal(sim.leds()[9], 16);
  assert.ok(up());
  tap(sim, 9);
  assert.deepEqual(usb(), ["USB b0 52 00"], "the next press turns it off");
  assert.equal(sim.leds()[9], 0);
  assert.ok(smallTextAt(sim, 102, 26, "NEXT"));
  assert.equal(sim.leds()[8], 16, "Bank Down's still on");
});

test("a button with a label for when it is on shows it while its toggle is on (before 1.37, always its own)", async () => {
  const button = "b = d['Button_Settings']\nr = (b.Bank_Number == '1') & (b.Button_Identifier == '1')\n";
  const plain = simWithDemo();
  const withOn = simWithDemo(await flashWith(packDemo(button + "b.loc[r, 'On_Label'] = 'RECG'")));
  const asOwn = simWithDemo(await flashWith(packDemo(button + "b.loc[r, ['Label', 'On_Label']] = ['RECG', '']")));
  const all = [plain, withOn, asOwn];
  const step = () => all.forEach((sim) => { tap(sim, 0); sim.run(200); });
  all.forEach((sim) => sim.run(10000));     // the demo's power on banner goes by first
  step();                                   // the looper bank, REC off
  assert.equal(cellRows(withOn), cellRows(plain), "off: its own label");
  assert.notEqual(cellRows(withOn), cellRows(asOwn));
  step();                                   // REC on
  assert.equal(cellRows(withOn), cellRows(asOwn), "on: the other one, inverted");
  assert.notEqual(cellRows(withOn), cellRows(plain));
  step();                                   // and off again
  assert.equal(cellRows(withOn), cellRows(plain));
});

test("alternate labels follow bank switches immediately, not the expression toggles on another page", async () => {
  const sim = simWithDemo(await flashWith(packDemo(`
g = d['Global_Settings']
for label, value in [('Bank_Switch_Mode','Page'), ('Bank_Preview','0'), ('Setlist_Mode','N'), ('Bank_Jump_Step','0')]:
    g.loc[g.Label == label, 'Value'] = value
d.pop('BankEnter_Settings')
d.pop('LongPress_Settings')
b = d['Button_Settings']
for button, name, source in [('1','DOWN','Bank Down held'), ('2','UP','Bank Up held')]:
    row = (b.Bank_Number == '0') & (b.Button_Identifier == button)
    b.loc[row, ['On_Label','On_Label_Source']] = [name, source]
row = (b.Bank_Number == '31') & (b.Button_Identifier == '1')
b.loc[row, ['Label','On_Label','A_CommandType','A_Channel_(PC/CC/Note/PB)','A_Number_(PC/CC/Note)','A_OnValue_(CC/PB)','A_Toggle_(CC/PB/Note)']] = ['WAH','WAH+','Exp','3','74','1','Y']
`)));
  const pedal = await Pedal.open(sim.access);
  sim.run(10000); // let the startup banner finish
  const own = await pedal.getState();
  const before = cellRows(sim);
  for (const [id, name] of [[8, "DOWN"], [9, "UP"]]) {
    sim.footswitch(id, true);
    sim.run(50);
    const held = await pedal.getState();
    const expected = own.labels.slice();
    expected[id - 8] = name;
    assert.deepEqual(held.labels, expected);
    assert.deepEqual(held.toggles, own.toggles);
    assert.notEqual(cellRows(sim), before, "redraw even before a command button is pressed");
    sim.run(800);
    sim.footswitch(id, false);
    sim.run(100);
    assert.deepEqual((await pedal.getState()).labels, own.labels);
    assert.equal(cellRows(sim), before);
  }
  tap(sim, 8); // short tap steps to page 31
  assert.equal((await pedal.getState()).bank, 31);
  assert.equal((await pedal.getState()).labels[0], "WAH");
  tap(sim, 0);
  sim.footswitch(8, true);
  sim.run(850);
  assert.equal((await pedal.getState()).labels[0], "WAH+");
  sim.footswitch(8, false);
  sim.run(100);
  assert.equal((await pedal.getState()).labels[0], "WAH+");
  tap(sim, 0);
  assert.equal((await pedal.getState()).labels[0], "WAH");
});

test("a line the display does not take is sent again, and the screen catches up (before 1.14, it froze)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the demo's power on banner goes by first
  const panel = () => sim.memory.slice(sim.e.sim_panel(), sim.e.sim_panel() + 130 * 8);
  const shows = () => Buffer.compare(panel(), sim.screen()) === 0;
  assert.ok(shows(), "the panel shows the screen");

  // The first line of the next update fails before its DMA starts, as on a
  // NACK of the address: the pedal goes to bank 7 and the panel follows
  const home = panel();
  sim.e.sim_i2c_fail(1);
  sim.usbIn([0xb0, 32, 7]);                 // the demo's Bank_Change_CC
  sim.run(500);
  const pedal = await Pedal.open(sim.access);
  assert.equal((await running(sim, () => pedal.getState())).bank, 7);
  assert.ok(shows(), "the panel caught up with the screen");
  assert.notEqual(Buffer.compare(panel(), home), 0);

  // A display that answers nothing for a while: the pedal carries on, and
  // the screen comes back with it
  sim.e.sim_i2c_fail(1000000);
  sim.usbIn([0xb0, 32, 3]);
  sim.run(1000);
  assert.equal((await running(sim, () => pedal.getState())).bank, 3);
  assert.ok(!shows(), "nothing reached the panel");
  sim.e.sim_i2c_fail(0);
  sim.run(500);
  assert.ok(shows(), "the screen is back, bank 3 on it");
});

test("middle points: a pedal that rises fast at the heel reads evenly through the readings at ¼, ½ and ¾ (1.41)", async () => {
  // The readings lhoogkamer measured on a Sonicake Vexpress (#25)
  const withPoints = async (points) => simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Curve', 'Toe_Button', 'Auto_Button', 'Middle_Points']] = ['0', '4000', 'Linear', '', '', '" + points + "']",
  ].join("\n"))));
  const cc11 = (seen) => seen.splice(0).filter((m) => m.startsWith("USB b0 0b ")).map((m) => parseInt(m.slice(-2), 16));
  const at = (sim, seen, value) => { sim.pedal(0, value); sim.run(1500); return cc11(seen).at(-1); };

  const plain = await withPoints("");
  let seen = watch(plain);
  at(plain, seen, 0);
  assert.ok(at(plain, seen, 2900) >= 90, "without them, a quarter of the way already sends 90 or more");

  const sim = await withPoints("2900 3670 3820");
  seen = watch(sim);
  at(sim, seen, 0);
  for (const [raw, want] of [[1450, 16], [2900, 32], [3285, 48], [3670, 64], [3820, 95], [3910, 111]]) {
    const got = at(sim, seen, raw);
    assert.ok(Math.abs(got - want) <= 1, `reading ${raw}: CC ${got}, not about ${want}`);
  }
  assert.equal(at(sim, seen, 4000), 127);
  assert.equal(at(sim, seen, 0), 0);

  // The configurator's virtual pedal halfway sends what the foot does halfway
  const pedal = await Pedal.open(sim.access);
  await running(sim, () => pedal.setPedal(0, true, 8192));
  sim.run(1500);
  const half = cc11(seen).at(-1);
  assert.ok(Math.abs(half - 64) <= 1, `the virtual pedal halfway sends ${half}`);
  await running(sim, () => pedal.setPedal(0, false));
});

test("a Smooth LFO glides to a new random value every cycle, never jumping; Random jumps (before 1.44, only Random)", async () => {
  // The demo's TREM (bank 6, switch A): CC 14 between 40 and 127, now one cycle a bar
  const lfoSim = async (shape) => simWithDemo(await flashWith(packDemo([
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '6') & (b.Button_Identifier == 'A'), ['A_OnValue_(CC/PB)', 'A_KeyMode_(Key)']] = ['1/1', '" + shape + "']",
  ].join("\n"))));
  const toBank = (sim, bank) => { sim.usbIn([0xb0, 32, bank]); sim.run(300); };
  const sweep = async (shape) => {
    const sim = await lfoSim(shape);
    toBank(sim, 6);
    const seen = watch(sim);
    tap(sim, 4);
    sim.run(12000);
    return seen.filter((m) => m.startsWith("USB b0 0e ")).map((m) => parseInt(m.slice(-2), 16));
  };

  const smooth = await sweep("Smooth");
  assert.ok(smooth.length > 50, `it moves: ${smooth.length} values`);
  assert.ok(smooth.every((v) => v >= 40 && v <= 127), "between Off and On");
  const steps = smooth.slice(1).map((v, i) => Math.abs(v - smooth[i]));
  assert.ok(Math.max(...steps) <= 2, `never a jump: the biggest step is ${Math.max(...steps)}`);
  assert.ok(new Set(smooth).size > 20, "it wanders over the range");

  const random = await sweep("Random");
  const jumps = random.slice(1).filter((v, i) => Math.abs(v - random[i]) > 2).length;
  assert.ok(jumps >= 3, `Random jumps once a cycle: ${jumps} jumps`);
});

test("a Ramp or an LFO From Current starts from the last value sent on the CC, without a jump (1.65)", async () => {
  // HOME: 1 a CC 20 of 90; 2 a momentary Ramp of 300 ms on CC 20, 0 to 127;
  // 3 a Sine LFO of a bar on CC 20, 0 to 127. A second flash without From.
  const build = async (from) => simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "F = ['CommandType', 'KeyMode_(Key)', 'Number_(PC/CC/Note)', 'OnValue_(CC/PB)', 'OffValue_(CC)', 'Channel_(PC/CC/Note/PB)', 'Duration_(Note/PB)', 'Toggle_(CC/PB/Note)']",
    "cc = ['CC', '', '20', '127', '0', '1', '', 'N']",
    "for sw, cmds in (('1', [['CC', '', '20', '90', '', '1', '', 'N']]),",
    "                 ('2', [['Ramp', '', '', '', '" + from + "', '', '300', ''], cc]),",
    "                 ('3', [['LFO', 'Sine', '', '1/1', '" + from + "', '', '', ''], cc])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    for slot, cmd in zip('AB', cmds):",
    "        b.loc[row, [slot + '_' + f for f in F]] = cmd",
  ].join("\n"))));
  const hold = (sim, seen, sw, ms) => {
    seen.length = 0;
    sim.footswitch(sw, true);
    sim.run(ms);
    const values = seen.filter((m) => m.startsWith("USB b0 14 ")).map((m) => parseInt(m.slice(-2), 16));
    sim.footswitch(sw, false);
    sim.run(600);
    return values;
  };
  const steps = (values) => values.slice(1).map((v, i) => Math.abs(v - values[i]));

  const sim = await build("Current");
  const seen = watch(sim);
  assert.equal(hold(sim, seen, 1, 600)[0], 0, "never sent yet: from Off, as ever");
  tap(sim, 0);
  const up = hold(sim, seen, 1, 600);
  assert.equal(up[0], 90, "the Ramp starts where the CC is");
  assert.equal(up.at(-1), 127);
  assert.ok(up.every((v, i) => i === 0 || v >= up[i - 1]), "and only climbs");

  tap(sim, 0);
  const swing = hold(sim, seen, 2, 6000);
  assert.ok(Math.abs(swing[0] - 90) <= 1, `the LFO starts where the CC is: ${swing[0]}`);
  assert.ok(Math.max(...steps(swing)) <= 4, `never a jump: ${Math.max(...steps(swing))}`);
  assert.equal(Math.max(...swing), 127, "then its whole swing");
  assert.ok(Math.min(...swing) <= 1);

  const fixed = await build("");
  const seenFixed = watch(fixed);
  tap(fixed, 0);
  assert.equal(hold(fixed, seenFixed, 1, 600)[0], 0, "without it, from Off");
  tap(fixed, 0);
  assert.ok(hold(fixed, seenFixed, 2, 6000)[0] < 60, "and the LFO where its shape is");
});

test("takeover: back on a CC it left at another value, the pedal catches up with it or scales from it (before 1.18, it jumped)", async () => {
  // Pedal 1 on its own CC 11, but on CC 1 in FX; a plain sweep, nothing else
  const withTakeover = async (mode) => simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Toe_Button', 'Auto_Button', 'Takeover']] = ['0', '4000', '', '', '" + mode + "']",
  ].join("\n"))));
  const cc11 = (seen) => seen.splice(0).filter((m) => m.startsWith("USB b0 0b ")).map((m) => parseInt(m.slice(-2), 16));
  const move = (sim, value) => { sim.pedal(0, value); sim.run(400); };

  // CC 11 left at about 32 in HOME, then FX takes the pedal to CC 1, and the
  // foot towards the toe; Bank Down back to HOME gives it CC 11 again
  async function leave(mode) {
    const sim = await withTakeover(mode);
    const pedal = await Pedal.open(sim.access);
    const seen = watch(sim);
    move(sim, 0);
    move(sim, 2048);
    move(sim, 1024);
    const left = cc11(seen).at(-1);
    assert.ok(Math.abs(left - 32) <= 1, `CC 11 left at ${left}`);
    tap(sim, 1);
    assert.equal((await running(sim, () => pedal.getState())).bankName, "FX");
    move(sim, 3600);
    assert.deepEqual(cc11(seen), [], "in FX the pedal is on CC 1");
    tap(sim, 9);
    assert.equal((await running(sim, () => pedal.getState())).bankName, "HOME");
    assert.deepEqual(cc11(seen), [], "nothing sent on the way back");
    return { sim, seen, left };
  }

  const jump = await leave("Jump");
  move(jump.sim, 3000);
  assert.ok(cc11(jump.seen).at(-1) > 85, "Jump: to where the foot is");

  const catchUp = await leave("CatchUp");
  move(catchUp.sim, 3000);
  move(catchUp.sim, 2000);
  assert.deepEqual(cc11(catchUp.seen), [], "Catch-up: nothing above the value it was left at");
  move(catchUp.sim, 900);
  let sent = cc11(catchUp.seen);
  assert.ok(sent.length > 0 && sent.at(-1) <= catchUp.left, `crossing it, the foot's own: ${sent}`);
  move(catchUp.sim, 2048);
  assert.ok(Math.abs(cc11(catchUp.seen).at(-1) - 64) <= 1, "and follows it from there");

  const scaled = await leave("Scaled");
  move(scaled.sim, 3850);
  sent = cc11(scaled.seen);
  assert.ok(sent.length > 0 && sent.every((v) => v > scaled.left && v < 110), `Scaled: from the value up, not to the foot: ${sent}`);
  move(scaled.sim, 4095);
  assert.equal(cc11(scaled.seen).at(-1), 127, "at the toe with the foot");
  move(scaled.sim, 2048);
  assert.ok(Math.abs(cc11(scaled.seen).at(-1) - 64) <= 1, "the foot's own from there");
});

// Text in the 7x10 font with its top left corner at x, y
function bigTextAt(sim, x, y, text) {
  for (let i = 0; i < text.length; i++) {
    for (let row = 0; row < 10; row++) {
      for (let c = 0; c < 7; c++) {
        const want = Boolean((font7x10[(text.charCodeAt(i) - 32) * 10 + row] << c) & 0x8000);
        if (lit(sim, x + i * 7 + c, y + row) !== want) return false;
      }
    }
  }
  return true;
}

test("live values: $N shows the preset you are on by its name, $V a button's value, as they change (before 1.20, the text as it was)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the demo's power on banner goes by first
  tap(sim, 2);                              // PTCH, whose enter list sends PC 0
  assert.ok(infoLineIs(sim, "CLEAN"), "the info line's $N: program 0 on MIDI_Channel");
  tap(sim, 7);                              // NEXT
  assert.ok(infoLineIs(sim, "CRUNCH"), "for a moment, the program it sent by its name (before 1.20, PC 1)");
  sim.run(1600);
  assert.ok(infoLineIs(sim, "CRUNCH"), "and then the bank's info line, the same");
  for (let i = 0; i < 4; i++) tap(sim, 7);
  assert.ok(infoLineIs(sim, "PC 5"), "with no name, its number");
  sim.run(1600);
  assert.ok(infoLineIs(sim, "5"));
  sim.usbIn([0xc0, 12]);                    // the computer selects one
  sim.run(200);
  assert.ok(infoLineIs(sim, "SOLO"), "whoever selects it");

  const tweak = [
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '7') & (b.Button_Identifier == '1'), 'Label'] = 'V$V'",
    "b.loc[(b.Bank_Number == '7') & (b.Button_Identifier == '2'), 'Label'] = 'VL$V'",
    "b.loc[(b.Bank_Number == '7') & (b.Button_Identifier == 'A'), 'Label'] = 'W:$V'",
  ].join("\n");
  const knob = simWithDemo(await flashWith(packDemo(tweak)));
  knob.run(10000);
  tap(knob, 6);                             // KNOB: VOL+ and VOL- start from 64
  assert.ok(bigTextAt(knob, 5, 25, "V64"), "the value a CCInc starts from");
  assert.ok(bigTextAt(knob, 34, 25, "VL64"));
  tap(knob, 0);
  assert.ok(bigTextAt(knob, 5, 25, "V66"), "pressed, the value it sent");
  tap(knob, 1);
  assert.ok(bigTextAt(knob, 34, 25, "VL62"), "each CCInc its own value");
  for (let i = 0; i < 7; i++) tap(knob, 4);  // WRP+, by 16, a toggle drawn the other way round
  assert.ok(smallTextAt(knob, 2, 48, "W:112", true), "one character more than a label fits, in the small letters");
});

// Two switches pressed together, as a foot does: the second a little after
function pair(sim, a, b) {
  sim.footswitch(a, true);
  sim.run(20);
  sim.footswitch(b, true);
  sim.run(100);
  sim.footswitch(a, false);
  sim.footswitch(b, false);
  sim.run(600);
}

test("B+C locks the demo's switches, LOCKED in the info line, and unlocks them (before 1.21, nothing did)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the power on banner goes by first
  tap(sim, 0);                              // the index to LOOP
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  pair(sim, 5, 6);
  sim.run(3000);                            // past the LOCKED readout
  assert.ok(infoLineIs(sim, "LOCKED"), "the info line says so");
  assert.deepEqual(seen.splice(0), [], "the lock itself sends nothing");

  tap(sim, 0);                              // REC
  tap(sim, 5);                              // B alone
  tap(sim, 9);                              // Bank Up
  sim.footswitch(3, true);                  // half of 3+4, held long
  sim.run(1500);
  sim.footswitch(3, false);
  sim.run(600);
  assert.deepEqual(seen.splice(0), [], "nothing goes out");
  assert.equal((await running(sim, () => pedal.getState())).bankName, "LOOP", "nor does the bank change");

  pair(sim, 6, 5);                          // the other way round
  sim.run(3000);
  assert.ok(infoLineIs(sim, "looper"), "the bank's own info again");
  tap(sim, 0);
  assert.deepEqual(seen.splice(0), ["USB b0 01 7f", "DIN b0 01 7f"], "REC answers again");
});

test("asleep, a bank change from the computer leaves the LEDs dark until a press wakes the pedal (before 1.22, it lit them)", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d['Global_Settings'].loc[d['Global_Settings']['Label'] == 'Sleep_After_Min', 'Value'] = '1'")));
  sim.run(61000);
  assert.ok(!sim.e.sim_screen_on(), "asleep after a minute");
  assert.deepEqual(sim.leds(), Array(10).fill(0), "with the LEDs out");
  sim.usbIn([0xb0, 32, 2]);                 // the demo's Bank_Change_CC: to bank 3
  sim.run(100);
  assert.ok(!sim.e.sim_screen_on(), "the screen stays off");
  assert.deepEqual(sim.leds(), Array(10).fill(0), "and so do the LEDs");
  tap(sim, 9);
  assert.ok(sim.e.sim_screen_on(), "a press wakes it");
});

test("with Silent_Wake, the press that wakes the pedal only wakes it, let go when it will (before 1.43, it also did its job)", async () => {
  const set = (label, value) => `d['Global_Settings'].loc[d['Global_Settings']['Label'] == '${label}', 'Value'] = '${value}'`;
  for (const silent of ["Y", "N"]) {
    const sim = simWithDemo(await flashWith(packDemo(`${set("Sleep_After_Min", "1")}\n${set("Silent_Wake", silent)}`)));
    const pedal = await Pedal.open(sim.access);
    tap(sim, 0);                              // the index bank: to LOOP, where switch 1 is REC
    const seen = watch(sim);
    sim.run(61000);
    assert.ok(!sim.e.sim_screen_on(), "asleep after a minute");
    sim.footswitch(0, true);
    sim.run(1500);                            // held past a long press
    assert.ok(sim.e.sim_screen_on(), "the press wakes it");
    sim.footswitch(0, false);
    sim.run(600);
    if (silent === "Y") {
      assert.deepEqual(seen.splice(0), [], "and sends nothing, down or up");
      tap(sim, 0);
      assert.deepEqual(seen.splice(0), ["USB b0 01 7f", "DIN b0 01 7f"], "the next press does its job");
      sim.run(61000);
      tap(sim, 9);                            // Bank Up
      assert.equal((await running(sim, () => pedal.getState())).bankName, "LOOP", "a bank switch only wakes it too");
      tap(sim, 9);
      assert.notEqual((await running(sim, () => pedal.getState())).bankName, "LOOP", "and then changes bank");
    } else {
      assert.deepEqual(seen.splice(0), ["USB b0 01 7f", "DIN b0 01 7f"], "without it, the press that wakes it does its job");
    }
  }
});

test("a SysEx left unfinished is dropped at the next F0, not run with the next message (before 1.22, a press)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const pedal = await Pedal.open(sim.access);
  const before = (await running(sim, () => pedal.getState())).bankName;
  const seen = watch(sim);
  sim.usbEvents([0x04, 0xf0, 0x7d, 0x42, 0x04, 0x03, 0x01, 0x00]);  // PRESS_BUTTON 4 down, no F7
  const state = await running(sim, () => pedal.getState());
  sim.run(1000);
  assert.equal(state.bankName, before, "GET_STATE answers, and no switch was pressed");
  assert.deepEqual(seen, [], "nothing goes out");
});

test("RESET from the tools keeps a bank chosen just before it (before 1.22, the restart lost it)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  sim.footswitch(0, true);                  // the index to LOOP, and at once
  sim.run(100);
  sim.footswitch(0, false);
  sim.run(100);
  const pedal = await Pedal.open(sim.access);
  pedal.reset();
  await null;
  sim.run(1);
  const again = await Pedal.open(sim.access);
  assert.equal((await running(sim, () => again.getState())).bankName, "LOOP");
});

test("a power cut in the middle of erasing the saved state does not bring an old bank back later (before 1.22, it did)", async () => {
  const STATE = 0x26000, ENTRY = 100, ENTRIES = 81;
  const sim = simWithDemo();
  sim.run(10000);
  tap(sim, 0);                              // the index to LOOP
  sim.run(3000);
  const flash = sim.flashNow();
  assert.equal(flash[STATE + 98], 0xa9, "saved in the first entry");
  // Cut after the first of the four pages was erased: the old entries are still in the others
  const cut = flash.slice();
  cut.fill(0xff, STATE, STATE + 4 * 2048);
  for (let i = 21; i < ENTRIES; i++) cut.set(flash.slice(STATE, STATE + ENTRY), STATE + i * ENTRY);
  const boot = (f) => {
    const s = new Simulator(module, { persist: false });
    s.flash = f;
    s.start();
    clearInterval(s.timer);
    clearInterval(s.saveTimer);
    s.run(1300);
    return s;
  };
  const again = boot(cut);
  again.run(10000);
  for (let i = 0; i < 24; i++) {            // more saves than the first page holds
    tap(again, i % 2 ? 8 : 9);
    again.run(2500);
  }
  const want = (await running(again, async () => (await Pedal.open(again.access)).getState())).bankName;
  assert.notEqual(want, "LOOP");
  const third = boot(again.flashNow());
  assert.equal((await running(third, async () => (await Pedal.open(third.access)).getState())).bankName, want);
});

test("at power on, after its wait: the power on list, then the bank's enter list and the toggles that are on (1.47)", async () => {
  const flash = await flashWith(packDemo([
    "from lib.configPacker import empty_power_on_settings",
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Power_On_Delay_ms', 'Value'] = '2000'",
    "g.loc[g.Label == 'Power_On_Resend', 'Value'] = 'Bank+Toggles'",
    "p = empty_power_on_settings()",
    "p.loc[0, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)']] = ['CC', '1', '20', '1']",
    "d['PowerOn_Settings'] = p",
    "e = d['BankEnter_Settings']",
    "e.loc[e.Bank_Number == '1', ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)']] = ['PC', '1', '5']",
  ].join("\n")));
  const sim = simWithDemo(flash);
  sim.run(10000);
  tap(sim, 0);                              // the index to LOOP, whose enter list sends PC 5
  tap(sim, 0);                              // and its switch 1 on: CC 1 127
  sim.run(5000);                            // the demo remembers them
  const again = new Simulator(module, { persist: false });
  again.flash = sim.flashNow();
  const seen = watch(again);
  const ours = () => seen.splice(0).filter((m) => /^USB (b0 14|c0|b0 01) /.test(m));
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  again.run(1200 + 1900);
  assert.deepEqual(ours(), [], "nothing before the wait is over");
  again.run(200);
  assert.deepEqual(ours(), ["USB b0 14 01", "USB c0 05", "USB b0 01 7f"]);
  again.run(5000);
  assert.deepEqual(ours(), [], "once");
});

test("without power on settings the pedal sends nothing when it starts, as before 1.47", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    "d['Global_Settings'] = g[~g.Label.str.startswith('Power_On')]",
  ].join("\n"))));
  sim.run(10000);
  tap(sim, 0);
  tap(sim, 0);
  sim.run(5000);
  const again = new Simulator(module, { persist: false });
  again.flash = sim.flashNow();
  const seen = watch(again);
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  again.run(5000);
  assert.deepEqual(seen.filter((m) => /^USB (c0|b0 01) /.test(m)), []);
});

test("its ports show up only once it has booted, on the bank it remembered (a page saw the first bank for a second)", async () => {
  const sim = simWithDemo();
  tap(sim, 4);                              // the index's A: MEDI, which the demo remembers
  sim.run(5000);
  const again = new Simulator(module, { persist: false });
  again.flash = sim.flashNow();
  const shown = [];
  again.access.addEventListener("statechange", (e) => { if (e.port.type === "input") shown.push(e.port.state); });
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  assert.equal(again.access.input.state, "disconnected", "not while it boots");
  while (again.access.input.state !== "connected") again.run(10);
  assert.ok(again.e.sim_ready(), "connected once it is running");
  assert.equal((await running(again, async () => (await Pedal.open(again.access)).getState())).bankName, "MEDI");
  assert.deepEqual(shown, ["connected"]);
});

test("a tap let go while the main loop is held up by a flash erase is still a press (before 1.22, it was lost)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const pedal = await Pedal.open(sim.access);
  sim.footswitch(0, true);
  sim.e.sim_systick();                      // the scan sees the press, then the loop stalls
  sim.footswitch(0, false);                 // the foot is off before the loop is back
  sim.e.sim_systick();
  sim.run(700);
  assert.equal((await running(sim, () => pedal.getState())).bankName, "LOOP", "the index went to LOOP");
});

test("the first tap after power on starts the measurement, not timed from the boot (before 1.22, 30-50 BPM)", async () => {
  const sim = new Simulator(module, { persist: false });
  sim.flash = Uint8Array.from(demoFlash);
  sim.start();
  clearInterval(sim.timer);
  clearInterval(sim.saveTimer);
  while (!sim.e.sim_ready()) sim.run(1);
  sim.usbIn([0xb0, 32, 6]);                 // to the tempo bank at once
  sim.run(10);
  assert.ok(sim.e.sim_tick() < 1950, "under 2 s after power on");
  for (let i = 0; i < 2; i++) {             // TAP twice, 500 ms apart
    sim.footswitch(0, true);
    sim.run(100);
    sim.footswitch(0, false);
    sim.run(400);
  }
  assert.ok(infoLineIs(sim, "120 BPM"), "two taps half a second apart are 120 BPM");
});

// The host's clock at 120 BPM, a clock byte every 21 ms, with what the foot
// does at given clocks: {clock: [switch, down]}
function hostClock(sim, clocks, at = {}) {
  for (let n = 0; n < clocks; n++) {
    for (const [id, down] of at[n] ?? []) sim.footswitch(id, down);
    sim.usbIn([0xf8]);
    sim.run(21);
  }
}

test("Link_Clock's clock: the pedal follows an Ableton Link session's tempo and counts its bars, joining half way through one (#198)", () => {
  // python/lib/linkClock.py's bytes, a step a 24th of a beat, for a session at
  // 100 BPM (25 ms a step): joined playing on tick 153, beat 6 3/8; stopped on
  // tick 300; played again from tick 330, which Link starts on the next bar
  const script = [
    "import json",
    "from lib.linkClock import ClockBridge",
    "b = ClockBridge(4)",
    "steps = [b.step(t, t < 300 or t >= 330) for t in range(153, 420)]",
    "print(json.dumps(steps))",
  ].join("\n");
  const steps = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", script], { cwd: path.join(root, "python") }));
  const sim = simWithDemo();
  sim.run(10000);
  sim.usbIn([0xb0, 32, 6]);                 // bank 6, whose info line is its own
  sim.run(300);
  const feed = (to) => { while (feed.tick < to) { for (const m of steps[feed.tick++ - 153]) sim.usbIn(m); sim.run(25); } };
  feed.tick = 153;

  feed(217);
  assert.ok(infoLineIs(sim, "EXT 100"), "the session's tempo, measured");
  // Beat 12 begins the session's fourth bar, the pedal's third: the bars line up
  feed(289);
  assert.ok(infoLineIs(sim, "3.1 100"), "bar 3, beat 1");
  feed(320);
  assert.ok(!infoLineIs(sim, "3.4 100") && !infoLineIs(sim, "4.1 100"), "stopped: no bar to count");
  // Start on tick 384, beat 16; tick 409 is a beat on
  feed(409);
  assert.ok(infoLineIs(sim, "1.2 100"), "from the session's Start, on its bar");
});

test("a recorded run of presses plays back on its beats whenever the clock runs in that bank, after a restart too (before 1.24, nothing did)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  sim.usbIn([0xb0, 32, 13]);                // song 2: REC, PLAY, STOP... and TAP, REC when held
  sim.run(50);
  sim.footswitch(7, true);                  // hold TAP: armed, waiting for the clock
  sim.run(700);
  sim.footswitch(7, false);
  sim.run(50);
  assert.ok(infoLineIs(sim, "REC WAIT"));
  sim.usbIn([0xfa]);                        // Start
  // REC a clock before beat 2, a tap; STOP a clock after beat 4, held 20
  // clocks, short of a long press
  hostClock(sim, 160, { 47: [[0, true]], 50: [[0, false]], 97: [[2, true]], 117: [[2, false]] });
  sim.usbIn([0xfc]);                        // Stop: kept
  sim.run(30);
  assert.ok(infoLineIs(sim, "SAVED 2"));

  const replay = (s) => {
    const seen = watch(s);
    let clock = 0;
    s.onOutput = (port, msg) => seen.push(`${port} ${msg.map((b) => b.toString(16).padStart(2, "0")).join(" ")} @${clock}`);
    s.usbIn([0xfa]);
    for (; clock < 160; clock++) { s.usbIn([0xf8]); s.run(21); }
    s.usbIn([0xfc]);
    s.run(30);
    return seen.filter((m) => m.startsWith("USB b0 0")).map((m) => m.slice(4));
  };
  // No foot now: REC on beat 2 (its first clock is clock 48), STOP on beat 4,
  // held as long as it was; STOP is half of a combination, so it goes out
  // after the combination's wait, as under a foot. REC was left on, so its
  // press puts it off.
  assert.deepEqual(replay(sim), ["b0 01 00 @48", "b0 03 7f @99", "b0 03 00 @116"]);

  const again = simWithDemo(sim.flashNow()); // kept in flash
  again.run(10000);
  again.usbIn([0xb0, 32, 13]);
  again.run(50);
  const back = replay(again);               // REC's toggle as the pedal kept it
  assert.match(back[0], /^b0 01 (00|7f) @48$/);
  assert.deepEqual(back.slice(1), ["b0 03 7f @99", "b0 03 00 @116"]);

  again.usbIn([0xb0, 32, 14]);              // song 3 has nothing recorded
  again.run(50);
  assert.deepEqual(replay(again), []);
});

test("a long press plays back long and a double press double, at any tempo; Playback stops it and Erase drops it", async () => {
  const row = (section, btn) => `${section}.loc[(${section}.Bank_Number.astype(str) == '13') & (${section}.Button_Identifier.astype(str) == '${btn}')`;
  const cc = (section, number) => `${row(section, "2")}, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)', 'A_OffValue_(CC)', 'A_Toggle_(CC/PB/Note)']] = ['CC', '1', '${number}', '127', '0', 'N']`;
  const tapMode = (btn, mode) => `${row("b", btn)}, ['A_CommandType', 'A_KeyMode_(Key)']] = ['Tap', '${mode}']`;
  const sim = simWithDemo(await flashWith(packDemo([
    "l = d['LongPress_Settings']", "dp = d['DoublePress_Settings']", "b = d['Button_Settings']",
    cc("l", 9), cc("dp", 8),                // PLAY: held CC 9, twice CC 8
    tapMode("4", "Playback"), tapMode("B", "Erase"),
  ].join("\n"))));
  sim.run(10000);
  sim.usbIn([0xb0, 32, 13]);
  sim.run(50);
  sim.footswitch(7, true);                  // hold TAP: Record
  sim.run(700);
  sim.footswitch(7, false);
  sim.usbIn([0xfa]);
  // PLAY held 40 clocks from beat 1, then twice quickly on beat 4
  hostClock(sim, 130, { 23: [[1, true]], 63: [[1, false]], 95: [[1, true]], 97: [[1, false]], 99: [[1, true]], 101: [[1, false]] });
  sim.usbIn([0xfc]);
  sim.run(30);
  assert.ok(infoLineIs(sim, "SAVED 2"));

  // Played back at 300 BPM, 8 ms a clock: 40 clocks would be too short for a
  // long press, but it is held past the threshold all the same
  const replay = () => {
    const seen = watch(sim);
    sim.usbIn([0xfa]);
    for (let n = 0; n < 160; n++) { sim.usbIn([0xf8]); sim.run(8); }
    sim.usbIn([0xfc]);
    sim.run(600);
    return seen.filter((m) => m.startsWith("USB b0 0")).map((m) => m.slice(4));
  };
  assert.deepEqual(replay(), ["b0 09 7f", "b0 09 00", "b0 08 7f", "b0 08 00"]);

  tap(sim, 3);                              // Playback off
  assert.ok(infoLineIs(sim, "PLAY OFF"));
  assert.deepEqual(replay(), []);
  tap(sim, 3);
  assert.ok(infoLineIs(sim, "PLAY ON"));
  assert.equal(replay().length, 4);
  tap(sim, 5);                              // Erase
  assert.ok(infoLineIs(sim, "ERASED"));
  assert.deepEqual(replay(), []);
});

test("with the recordings' page full, the next one rewrites it with the latest of each bank (before 1.24, there were none)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const clock = (clocks, at = {}) => {
    for (let n = 0; n < clocks; n++) {
      for (const [id, down] of at[n] ?? []) sim.footswitch(id, down);
      sim.usbIn([0xf8]);
      sim.run(8);                           // 300 BPM
    }
  };
  // UNDO pressed on each of the first `beats` beats
  const record = (bank, beats) => {
    sim.usbIn([0xb0, 32, bank]);
    sim.run(50);
    sim.footswitch(7, true);
    sim.run(700);
    sim.footswitch(7, false);
    sim.usbIn([0xfa]);
    const at = {};
    for (let b = 1; b <= beats; b++) { at[b * 24 - 1] = [[3, true]]; at[b * 24 + 2] = [[3, false]]; }
    clock(beats * 24 + 30, at);
    sim.usbIn([0xfc]);
    sim.run(30);
    assert.ok(infoLineIs(sim, `SAVED ${beats}`), `bank ${bank}`);
  };
  const played = (bank) => {
    sim.usbIn([0xb0, 32, bank]);
    sim.run(50);
    const seen = watch(sim);
    sim.usbIn([0xfa]);
    clock(70 * 24);
    sim.usbIn([0xfc]);
    sim.run(30);
    return seen.filter((m) => m === "USB b0 04 7f").length;
  };
  for (const bank of [13, 14, 15, 16, 17]) record(bank, 60);   // 364 bytes each
  record(13, 30);                           // no room left: the page is rewritten
  assert.equal(played(13), 30, "the new one");
  for (const bank of [14, 15, 16, 17]) assert.equal(played(bank), 60, `bank ${bank} kept`);
});

test("Tap Out sends a device's tap CC on four beats after entering the bank and after each change of tempo, until the bank changes (before 1.25, nothing did)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const run = (ms) => { for (let t = 0; t < ms; t += 5) sim.run(5); };
  const seen = [];
  sim.onOutput = (port, msg) => {
    if (port === "USB" && msg[0] === 0xb2 && msg[1] === 64) seen.push(sim.e.sim_tick());
  };
  sim.usbIn([0xb0, 32, 6]);                 // the tempo bank, at 120 BPM
  run(3000);
  assert.equal(seen.length, 4, "four taps on entering");
  const gaps = seen.slice(1).map((t, i) => t - seen[i]);
  assert.ok(gaps.every((g) => Math.abs(g - 500) <= 2), `a beat apart: ${gaps}`);

  seen.length = 0;
  sim.footswitch(6, true);                  // BPM+: 121, four taps more
  run(100);
  sim.footswitch(6, false);
  run(3000);
  assert.equal(seen.length, 4, "four taps after the new tempo");
  assert.ok(Math.abs(seen[3] - seen[2] - 496) <= 2, "at 121 BPM");

  seen.length = 0;
  for (let i = 0; i < 3; i++) {             // TAP three times, 600 ms apart: 100 BPM
    sim.footswitch(0, true);
    run(50);
    sim.footswitch(0, false);
    run(550);
  }
  run(3000);
  // the second and third taps set the tempo, so they go out as they are
  // tapped, and the third starts a run of four
  assert.equal(seen.length, 5, `the taps relayed and three more: ${seen.length}`);
  assert.ok(seen.slice(1).every((t, i) => Math.abs(t - seen[i] - 600) <= 2), "at 100 BPM");

  seen.length = 0;
  for (let i = 0; i < 3; i++) {             // the same tempo tapped again still taps the device
    sim.footswitch(0, true);
    run(50);
    sim.footswitch(0, false);
    run(550);
  }
  run(3000);
  assert.equal(seen.length, 5);
  assert.ok(seen.slice(1).every((t, i) => t - seen[i] > 300), "never two taps a moment apart");

  seen.length = 0;
  sim.usbIn([0xb0, 32, 7]);                 // another bank: no more taps
  sim.footswitch(6, true);
  run(100);
  sim.footswitch(6, false);
  run(3000);
  assert.deepEqual(seen, []);
});

test("Tap Save keeps the tapped tempo in the bank's enter list, set again on entering it and after a restart (before 1.26, it was lost)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const run = (s, ms) => { for (let t = 0; t < ms; t += 5) s.run(5); };
  // Bank 6 taps CC 64 on channel 3 on four beats as it is entered: how far
  // apart they are is the tempo it starts at
  const tapsOnEntering = (s) => {
    const seen = [];
    s.onOutput = (port, msg) => {
      if (port === "USB" && msg[0] === 0xb2 && msg[1] === 64) seen.push(s.e.sim_tick());
    };
    s.usbIn([0xb0, 32, 7]);
    run(s, 200);
    s.usbIn([0xb0, 32, 6]);
    run(s, 3000);
    s.onOutput = null;
    return seen.slice(1).map((t, i) => t - seen[i]);
  };
  assert.ok(tapsOnEntering(sim).every((g) => Math.abs(g - 500) <= 2), "120 BPM before anything is saved");

  for (let i = 0; i < 3; i++) {             // TAP three times, 600 ms apart: 100 BPM
    sim.footswitch(0, true);
    run(sim, 50);
    sim.footswitch(0, false);
    run(sim, 550);
  }
  run(sim, 3000);
  sim.footswitch(0, true);                  // held: Save
  run(sim, 1200);
  sim.footswitch(0, false);
  run(sim, 600);
  sim.footswitch(6, true);                  // BPM+: 101, which is not kept
  run(sim, 100);
  sim.footswitch(6, false);
  run(sim, 600);

  const gaps = tapsOnEntering(sim);
  assert.equal(gaps.length, 3);
  assert.ok(gaps.every((g) => Math.abs(g - 600) <= 2), `back at 100 BPM on entering: ${gaps}`);

  // In flash: a pedal started from it is at 120 until bank 6 sets the 100 kept
  const again = new Simulator(module, { persist: false });
  again.flash = sim.flashNow();
  again.start();
  clearInterval(again.timer);
  clearInterval(again.saveTimer);
  again.run(10000);
  const after = tapsOnEntering(again);
  assert.ok(after.length === 3 && after.every((g) => Math.abs(g - 600) <= 2), `100 BPM after a restart: ${after}`);
});

test("Tap Out taps at a note division: a dotted eighth, a half, a triplet, after entering and after each change of tempo (before 1.59, only on the beat)", async () => {
  const tapAt = async (div, taps) => {
    const tweak = [
      "e = d['BankEnter_Settings']",
      "r = e.index[e.Bank_Number.astype(str) == '6'][0]",
      `e.loc[r, 'A_Number_(PC/CC/Note)'] = '${div}'`,
      `e.loc[r, 'A_OnValue_(CC/PB)'] = '${taps}'`,
    ].join("\n");
    const sim = simWithDemo(await flashWith(packDemo(tweak)));
    sim.run(10000);
    const seen = [];
    sim.onOutput = (port, msg) => {
      if (port === "USB" && msg[0] === 0xb2 && msg[1] === 64) seen.push(sim.e.sim_tick());
    };
    const run = (ms) => { for (let t = 0; t < ms; t += 5) sim.run(5); };
    sim.usbIn([0xb0, 32, 6]);               // the tempo bank, at 120 BPM
    return { sim, seen, run };
  };
  const gaps = (seen) => seen.slice(1).map((t, i) => t - seen[i]);

  let { sim, seen, run } = await tapAt("1/8.", 6);
  run(4000);
  assert.equal(seen.length, 6, "six taps on entering");
  assert.ok(gaps(seen).every((g) => Math.abs(g - 375) <= 6), `a dotted eighth apart at 120 BPM: ${gaps(seen)}`);
  seen.length = 0;
  sim.footswitch(6, true);                  // BPM+: 121, six taps more
  run(100);
  sim.footswitch(6, false);
  run(4000);
  assert.equal(seen.length, 6, "six taps after the new tempo");
  assert.ok(gaps(seen).every((g) => Math.abs(g - 372) <= 6), `at 121 BPM: ${gaps(seen)}`);

  ({ sim, seen, run } = await tapAt("1/2", 3));
  run(5000);
  assert.equal(seen.length, 3);
  assert.ok(gaps(seen).every((g) => Math.abs(g - 1000) <= 6), `a half note apart: ${gaps(seen)}`);

  ({ sim, seen, run } = await tapAt("1/8T", 0));
  run(2000);
  const g = gaps(seen.slice(0, 9));
  assert.ok(seen.length >= 9, `all the time: ${seen.length}`);
  assert.ok(g.every((x) => Math.abs(x - 167) <= 6), `an eighth triplet apart: ${g}`);
});

test("Tap Scale doubles or halves the tempo, and as a toggle the next press puts it back, lit meanwhile (before 1.58, nothing did)", async () => {
  // Bank 6: STRT becomes x2 as a toggle, STOP /2 on every press
  const scale = (b, pct, tog) => `r = (s.Bank_Number.astype(str) == '6') & (s.Button_Identifier.astype(str) == '${b}')\n`
    + `s.loc[r, 'A_CommandType'] = 'Tap'\ns.loc[r, 'A_KeyMode_(Key)'] = 'Scale'\n`
    + `s.loc[r, 'A_OnValue_(CC/PB)'] = '${pct}'\ns.loc[r, 'A_Toggle_(CC/PB/Note)'] = '${tog}'`;
  const sim = simWithDemo(await flashWith(packDemo(["s = d['Button_Settings']", scale("3", 200, "Y"), scale("4", 50, "N")].join("\n"))));
  sim.usbIn([0xb0, 32, 6]);                 // the tempo bank
  sim.run(300);
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
  const press = (id) => { sim.footswitch(id, true); sim.run(100); sim.footswitch(id, false); sim.run(100); };
  for (let i = 0; i < 2; i++) {             // TAP twice, 500 ms apart: 120 BPM
    sim.footswitch(0, true);
    sim.run(100);
    sim.footswitch(0, false);
    sim.run(400);
  }
  assert.ok(infoLineIs(sim, "120 BPM"));
  press(2);
  assert.ok(infoLineIs(sim, "240 BPM"), "x2: double time");
  assert.ok(lit(2) > 0, "lit while doubled");
  press(2);
  assert.ok(infoLineIs(sim, "120 BPM"), "pressed again: back");
  assert.equal(lit(2), 0);

  press(2);                                 // 240, then BPM- twice: 238
  press(7);
  press(7);
  assert.ok(infoLineIs(sim, "238 BPM"));
  press(2);
  assert.ok(infoLineIs(sim, "119 BPM"), "moved since: the scale undone from where it is");

  press(3);
  assert.ok(infoLineIs(sim, "60 BPM"), "/2, rounded");
  press(3);
  assert.ok(infoLineIs(sim, "30 BPM"), "not a toggle: halved again");
  press(3);
  assert.ok(infoLineIs(sim, "30 BPM"), "no slower than 30");

  sim.usbIn([0xb0, 32, 7]);                 // away and back: STRT is off again
  sim.run(300);
  sim.usbIn([0xb0, 32, 6]);
  sim.run(300);
  for (let i = 0; i < 2; i++) {             // TAP 180 BPM
    sim.footswitch(0, true);
    sim.run(100);
    sim.footswitch(0, false);
    sim.run(233);
  }
  sim.run(300);
  assert.ok(infoLineIs(sim, "180 BPM"));
  press(2);
  assert.ok(infoLineIs(sim, "300 BPM"), "no faster than 300");
  press(2);
  assert.ok(infoLineIs(sim, "180 BPM"), "and back to 180, not 150");
});

test("Skip_Same_PC drops a PC the channel is already on, bank included, and Force sends it all the same (before 1.27, every one went out)", async () => {
  const sim = simWithDemo();
  sim.run(10000);
  const run = (ms) => { for (let t = 0; t < ms; t += 5) sim.run(5); };
  // What goes out on USB channel 1 meanwhile: PCs, and the Bank Select LSB
  const sent = (work) => {
    const seen = [];
    sim.onOutput = (port, msg) => {
      if (port === "USB" && (msg[0] === 0xc0 || (msg[0] === 0xb0 && msg[1] === 32))) seen.push(msg.slice(0, msg[0] === 0xc0 ? 2 : 3).join(" "));
    };
    work();
    sim.onOutput = null;
    return seen;
  };
  const enter = (bank) => { sim.usbIn([0xb0, 32, bank]); run(300); };
  const press = (sw) => { sim.footswitch(sw, true); run(60); sim.footswitch(sw, false); run(200); };

  assert.deepEqual(sent(() => enter(3)), ["192 0"], "bank 3 selects program 0 as it is entered");
  assert.deepEqual(sent(() => { enter(4); enter(3); }), [], "and not again: the channel is still on it");
  assert.deepEqual(sent(() => press(1)), ["192 1"], "P 1");
  assert.deepEqual(sent(() => press(1)), [], "P 1 again");
  assert.deepEqual(sent(() => { press(0); press(0); }), ["192 0", "192 0"], "P 0 has Force");
  assert.deepEqual(sent(() => { press(4); press(4); }), ["176 32 3", "192 3"], "BS 3, with its Bank Select");
  sim.usbIn([0xc0, 1]);                      // the host moved the device to program 1
  run(100);
  assert.deepEqual(sent(() => { press(1); press(4); }), ["176 32 3", "192 3"], "P 1 is where the host left it, BS 3 is not");
});

test("reload when lit: the lit button of a group sends its list again and stays on, its PC past Skip_Same_PC (before 1.28, it switched off)", async () => {
  // TRK1 also selects program 5, as a preset button would
  const withPc = [
    "b = d['Button_Settings']",
    "i = (b.Bank_Number == '1') & (b.Button_Identifier == 'A')",
    "b.loc[i, 'B_CommandType'] = 'PC'",
    "b.loc[i, 'B_Channel_(PC/CC/Note/PB)'] = '1'",
    "b.loc[i, 'B_Number_(PC/CC/Note)'] = '5'",
  ];
  const run = (sim, ms) => { for (let t = 0; t < ms; t += 5) sim.run(5); };
  // The PCs and the track CCs 6 and 7 out on USB meanwhile
  const sent = (sim, work) => {
    const seen = [];
    sim.onOutput = (port, msg) => {
      if (port === "USB" && (msg[0] === 0xc0 || (msg[0] === 0xb0 && (msg[1] === 6 || msg[1] === 7)))) {
        seen.push(msg.slice(0, msg[0] === 0xc0 ? 2 : 3).join(" "));
      }
    };
    work();
    sim.onOutput = null;
    return seen;
  };
  const press = (sim, sw) => { sim.footswitch(sw, true); run(sim, 60); sim.footswitch(sw, false); run(sim, 200); };
  const start = async (tweak) => {
    const sim = simWithDemo(await flashWith(packDemo(tweak.join("\n"))));
    sim.run(10000);
    sim.usbIn([0xb0, 32, 1]);                  // to LOOP
    run(sim, 300);
    return sim;
  };

  const sim = await start(withPc);
  assert.deepEqual(sent(sim, () => press(sim, 4)), ["176 6 127", "192 5"], "TRK1 on");
  assert.deepEqual(sent(sim, () => press(sim, 4)), ["176 6 127", "192 5"], "pressed lit: again, PC 5 included");
  assert.equal(sim.leds()[4] > 0, true, "and still lit");
  assert.deepEqual(sent(sim, () => press(sim, 5)), ["176 6 0", "176 7 127"], "TRK2 switches it off as before");
  assert.equal(sim.leds()[4], 0, "TRK1 dark");
  assert.deepEqual(sent(sim, () => press(sim, 5)), ["176 7 127"], "TRK2 again");

  // Unmarked, as before: the lit button switches off, and PC 5 stays dropped
  const plain = await start([...withPc, "b['Reload_When_Lit'] = ''"]);
  assert.deepEqual(sent(plain, () => press(plain, 4)), ["176 6 127", "192 5"]);
  const off = sent(plain, () => press(plain, 4));
  assert.deepEqual(off.filter((m) => m.startsWith("176")), ["176 6 0"], "switched off");
  assert.deepEqual(off.filter((m) => m.startsWith("192")), [], "the channel is on program 5 already");
});

test("an expression pedal shows its value on the display while it moves, as a bar or a number (before 1.29, nothing)", async () => {
  const withDisplay = async (one, two) => simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "cols = ['Min_ADC', 'Max_ADC', 'Curve', 'Invert', 'Output', 'Toe_Button', 'Heel_Button', 'Auto_Button', 'Display']",
    "e.loc[e.Pedal == '1', cols] = ['0', '4000', 'Linear', 'N', 'CC', '', '', '', '" + one + "']",
    "e.loc[e.Pedal == '2', cols] = ['0', '4000', 'Linear', 'N', 'CC', '', '', '', '" + two + "']",
  ].join("\n"))));
  const move = (sim, i, value) => { sim.pedal(i, value); sim.run(300); };

  const sim = await withDisplay("Bar", "Number");
  sim.run(10000);                           // the demo's power on banner goes by first
  move(sim, 0, 0);
  move(sim, 1, 0);
  sim.run(2000);
  assert.ok(infoLineIs(sim, "1/10>S01"), "at rest, the bank's own info");

  move(sim, 0, 2048);                       // about half way: 65 of 127
  assert.ok(textAt(sim, 50, 6, "1"), "pedal 1's number");
  assert.ok(lit(sim, 60, 11) && lit(sim, 127, 11), "the bar's frame, to the edge");
  assert.ok(lit(sim, 80, 11) && !lit(sim, 110, 11), "filled half way");
  sim.run(2000);
  assert.ok(infoLineIs(sim, "1/10>S01"), "gone after a moment");

  move(sim, 1, 4095);
  assert.ok(infoLineIs(sim, "EXP2 127"), "pedal 2 as a number");
  move(sim, 1, 1000);
  assert.ok(infoLineIs(sim, "EXP2 32"), "following the foot");

  const off = await withDisplay("Off", "Off");
  off.run(10000);
  move(off, 0, 0);
  move(off, 0, 2048);
  assert.ok(infoLineIs(off, "1/10>S01"), "Off: the info line as before");
});

test("Bar+Label shows the active label only on movement, across pages and after reset", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Bank_Switch_Mode', 'Value'] = 'Page+MIDI'",
    "g.loc[g.Label == 'Bank_Preview', 'Value'] = '0'",
    "d['Setlist'] = d['Setlist'].iloc[:2].assign(Bank_Number=['0', '31'])",
    "d.pop('BankEnter_Settings')",
    "e = d['Expression_Settings']",
    "cols = ['Output', 'Takeover', 'Auto_Button', 'Toe_Button', 'Heel_Button', 'Display']",
    "e.loc[:, cols] = ['CC', 'Jump', '', '', '', 'Bar+Label']",
    "b = d['Button_Settings']",
    "for switch, label, pedal in [('1', 'WAH', '1'), ('2', '', '2')]:",
    "    row = (b.Bank_Number == '31') & (b.Button_Identifier == switch)",
    "    b.loc[row, b.columns[2:]] = ''",
    "    b.loc[row, ['Label', 'A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)', 'A_Toggle_(CC/PB/Note)']] = [label, 'Exp', '16', '127', pedal, 'Y']",
  ].join("\n"))));
  const move = (pedal, value) => { sim.pedal(pedal, value); sim.run(350); };
  sim.run(10000);
  move(0, 1300);
  assert.ok(textAt(sim, 50, 6, "EXP1"));
  move(1, 1300);
  assert.ok(textAt(sim, 50, 6, "EXP2"));

  tap(sim, 9);                                // open the assignment page
  sim.run(2000);                              // the previous pedal readout has expired
  const seen = watch(sim);
  tap(sim, 0);
  assert.ok(!textAt(sim, 50, 6, "WAH"), "stationary selection leaves the bar hidden");
  assert.ok(!seen.some(m => m.startsWith("USB bf 7f ")), "selection sends no pedal CC");
  tap(sim, 1);
  assert.ok(!textAt(sim, 50, 6, "EXP2"), "stationary unnamed assignment");
  move(1, 2500);
  assert.ok(textAt(sim, 50, 6, "EXP2"), "unnamed assignment on movement");
  tap(sim, 9);                                // return to the home page
  move(0, 2500);
  assert.ok(seen.some(m => m.startsWith("USB bf 7f ")), "the new target receives the movement");
  assert.ok(textAt(sim, 50, 6, "WAH"), "pedal 1 kept its own label");
  assert.ok(lit(sim, 74, 11) && lit(sim, 127, 11), "the bar starts after the label");
  sim.run(2000);
  assert.ok(!textAt(sim, 50, 6, "WAH"), "the readout expires");

  tap(sim, 9);
  tap(sim, 0);
  assert.ok(!textAt(sim, 50, 6, "EXP1"), "stationary reset leaves the bar hidden");
  move(0, 1300);
  assert.ok(textAt(sim, 50, 6, "EXP1"), "next movement shows the default label");
});

test("a value inside a stored SysEx, with its Roland checksum, from a press, a toggle, a CCInc and a pedal (1.30)", async () => {
  // On DIN: over USB it goes out as well, the same
  // The demo's string 3, a Boss style write: 41 00 00 00 00 33 12, address 60 00 06 39, VV, CS
  const katana = (value) => {
    const body = [0x60, 0x00, 0x06, 0x39, value];
    const sum = body.reduce((a, b) => a + b, 0);
    return ["f0", "41", "00", "00", "00", "00", "33", "12", ...[...body, (128 - (sum % 128)) % 128].map((b) => b.toString(16).padStart(2, "0")), "f7"].join(" ");
  };
  const sim = simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Output', 'Toe_Button', 'Heel_Button', 'Auto_Button']] = ['0', '4000', 'SysEx 3', '', '', '']",
  ].join("\n"))));
  sim.run(10000);
  sim.usbIn([0xb0, 32, 8]);                 // the SYX bank
  sim.run(300);
  const hold = (sw) => {
    const seen = watch(sim);
    sim.footswitch(sw, true);
    sim.run(1200);
    sim.footswitch(sw, false);
    sim.run(300);
    sim.onOutput = null;
    return seen.filter((m) => m.startsWith("DIN ")).map((m) => m.slice(4));
  };
  assert.deepEqual(hold(0), [katana(64)], "SX64: its own value");
  assert.equal(katana(64), "f0 41 00 00 00 00 33 12 60 00 06 39 40 21 f7");
  assert.deepEqual(hold(1), [katana(127)], "SX/T on: the CC's On value, and no CC");
  assert.deepEqual(hold(1), [katana(0)], "SX/T off: its Off value");
  assert.deepEqual(hold(2), [katana(16)], "SX+: a step up");
  assert.deepEqual(hold(2), [katana(32)], "and another");

  const seen = watch(sim);
  sim.pedal(0, 0);
  sim.run(300);
  sim.pedal(0, 4095);
  sim.run(300);
  sim.onOutput = null;
  const sent = seen.filter((m) => m.startsWith("DIN ")).map((m) => m.slice(4));
  assert.ok(sent.length > 0 && sent.every((m) => m.startsWith("f0 41 ")), sent.join(", "));
  assert.equal(sent.at(-1), katana(127), "pedal 1 at the toe");
});

test("an expression pedal cut into zones taps a switch as the foot enters each, and again on entering a bank (before 1.31, only toe and heel)", async () => {
  // HOME's switches 1-4 send CC 20-23; pedal 1 in four zones, the third tapping nothing
  const zoned = async (sendOnBank) => simWithDemo(await flashWith(packDemo([
    "b = d['Button_Settings']",
    "for k, sw in enumerate('1234'):",
    "    r = (b.Bank_Number.astype(str) == '0') & (b.Button_Identifier.astype(str) == sw)",
    "    b.loc[r, ['A_CommandType', 'A_Channel_(PC/CC/Note/PB)', 'A_Number_(PC/CC/Note)', 'A_OnValue_(CC/PB)']] = ['CC', '1', str(20 + k), '127']",
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Output', 'Zones', 'Send_On_Bank']] = ['0', '4095', 'Zones', '1 2 None 4', '" + sendOnBank + "']",
  ].join("\n"))));
  const sim = await zoned("N");
  const seen = watch(sim);
  const sent = () => seen.splice(0).filter((m) => m.startsWith("USB ")).map((m) => m.slice(4));
  const move = (value, ms = 300) => { sim.pedal(0, value); sim.run(ms); };

  move(0);
  assert.deepEqual(sent(), [], "where the pedal is at first taps nothing");
  move(1500);
  assert.deepEqual(sent(), ["b0 15 7f"], "into zone 2: switch 2");
  move(1600);
  assert.deepEqual(sent(), [], "moving inside it: nothing more");
  move(2090);
  assert.deepEqual(sent(), [], "just over the edge of zone 3 is not in it yet");
  move(1990);
  assert.deepEqual(sent(), [], "nor back");
  move(2600);
  assert.deepEqual(sent(), [], "zone 3 taps nothing");
  move(4095);
  assert.deepEqual(sent(), ["b0 17 7f"], "zone 4: switch 4");
  move(1500, 20);                           // a quick sweep down through zone 2
  move(0);
  assert.deepEqual(sent(), ["b0 14 7f"], "only the zone it stops in");
  assert.deepEqual(seen.filter((m) => / b0 0b /.test(m)), [], "and no CC of a pedal");

  const again = await zoned("Y");
  const pedal = await Pedal.open(again.access);
  const seen2 = watch(again);
  again.pedal(0, 4095);
  again.run(300);
  again.usbIn([0xb0, 32, 2]);               // to FX, whose switch 4 sends CC 13
  again.run(600);
  assert.equal((await running(again, () => pedal.getState())).bankName, "FX");
  again.usbIn([0xb0, 32, 0]);               // and back
  again.run(600);
  assert.equal((await running(again, () => pedal.getState())).bankName, "HOME");
  assert.deepEqual(seen2.filter((m) => /^USB b0 (0d|17)/.test(m)).map((m) => m.slice(4)),
    ["b0 17 7f", "b0 0d 7f", "b0 0d 00", "b0 17 7f"], "with Send on entering a bank, each bank entered taps the zone the pedal is in");
});

// The 11x18 font of the firmware, as font7x10: 18 rows a character from ' ' on
const font11x18 = (() => {
  const src = fs.readFileSync(path.join(root, "firmware/Middlewares/stm32-ssd1306-master/ssd1306/fonts/11x18.txt"), "utf8");
  return src.split("\n").filter((line) => /^[#.]{11}$/.test(line))
    .map((line) => parseInt(line.replace(/#/g, "1").replace(/\./g, "0").padEnd(16, "0"), 2));
})();

// Whether the band of rows y..y+18*scale holds just this text in the large
// font, each pixel a square of scale, in the middle of the screen; the font
// has capitals only, and draws a small letter as its capital
function gigLineIs(sim, y, text, scale = 1) {
  text = text.toUpperCase();
  const w = 11 * scale, x0 = Math.floor((128 - text.length * w) / 2);
  for (let x = 0; x < 128; x++) {
    for (let row = 0; row < 18 * scale; row++) {
      const i = Math.floor((x - x0) / w), ch = text.charCodeAt(i);
      const want = x >= x0 && i < text.length
        && Boolean((font11x18[(ch - 32) * 18 + Math.floor(row / scale)] << Math.floor(((x - x0) % w) / scale)) & 0x8000);
      if (lit(sim, x, y + row) !== want) return false;
    }
  }
  return true;
}

const gigView = (sim, name, info) => gigLineIs(sim, 2, name, 2) && gigLineIs(sim, 44, info);

test("3+C turns the demo's gig view on: the song's name and info line large, the labels back for a moment on a press (before 1.32, no gig view)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the power on banner goes by first
  const seen = watch(sim);
  pair(sim, 2, 6);
  assert.ok(gigView(sim, "HOME", "1/10>S01"), "the bank's name twice the large font, its info line under it");
  assert.deepEqual(seen.splice(0), [], "the gig view itself sends nothing");

  tap(sim, 0);                              // LOOP: entering a bank keeps the gig view
  assert.ok(gigView(sim, "LOOP", "looper"), "the new bank's name at once");
  tap(sim, 1);                              // PLAY
  assert.deepEqual(seen.splice(0), ["USB b0 02 7f", "DIN b0 02 7f"], "the press does what it does");
  assert.ok(infoLineIs(sim, "looper"), "and the labels come back");
  sim.run(2000);
  assert.ok(infoLineIs(sim, "looper"), "for a moment");
  sim.run(1000);
  assert.ok(gigView(sim, "LOOP", "looper"), "then the gig view again");

  pair(sim, 2, 6);
  assert.ok(infoLineIs(sim, "looper"), "3+C again: the labels for good");
  sim.run(4000);
  assert.ok(infoLineIs(sim, "looper"));

  const host = simWithDemo();
  host.run(10000);
  pair(host, 2, 6);
  host.usbIn([0xf0, 0x7d, 0x48, 2, 1, ..."HEROES".split("").map((c) => c.charCodeAt(0)), 0xf7]);
  host.run(200);
  assert.ok(gigLineIs(host, 11, "HEROES") && gigLineIs(host, 44, "1/10>S01"),
    "the computer's song name, in the large font when twice its size does not fit");
});

test("Gig_View has the gig view on from power on", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Gig_View', 'Value'] = 'Y'",
  ].join("\n"))));
  sim.run(10000);
  assert.ok(gigView(sim, "HOME", "1/10>S01"));
});

// Text in the 11x18 font with its top left corner at x, y
function largeTextAt(sim, x, y, text, inverted = false) {
  for (let i = 0; i < text.length; i++) {
    for (let row = 0; row < 18; row++) {
      for (let c = 0; c < 11; c++) {
        const want = Boolean((font11x18[(text.charCodeAt(i) - 32) * 18 + row] << c) & 0x8000);
        if (lit(sim, x + i * 11 + c, y + row) !== (inverted ? !want : want)) return false;
      }
    }
  }
  return true;
}

test("the bank name is inset on the bank screen and in preview regardless of the stored offset bit", async () => {
  const packed = packDemo([
    "b = d['Bank_Naming']; b.loc[b.Bank_Number == '0', 'Bank_Name_Large'] = 'Quad'",
    "g = d['Global_Settings']; g.loc[g.Label == 'Bank_Preview', 'Value'] = '5'",
  ].join("\n"));
  for (const bit of [0, 0x40]) {
    packed.image[46] = (packed.image[46] & ~0x40) | bit;
    const sim = simWithDemo(await flashWith(packed));
    sim.run(10000);
    assert.ok(largeTextAt(sim, 2, 0, "QUAD"));
    assert.ok(infoLineIs(sim, "1/10>S01"));
    tap(sim, 9);
    assert.ok(largeTextAt(sim, 3, 1, "S01 ", true));
  }
});

test("A+B goes on to the demo's second setlist, named, from its first song, and the pedal keeps it through a restart (before 1.33, one setlist)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the power on banner goes by first
  const pedal = await Pedal.open(sim.access);
  assert.ok(infoLineIs(sim, "1/10>S01"), "the first setlist");
  pair(sim, 4, 5);
  assert.ok(largeTextAt(sim, 0, 8, "SETLIST 2") && largeTextAt(sim, 0, 38, "ACOUSTIC"), "its number and its name");
  assert.equal((await running(sim, () => pedal.getState())).bank, 12, "its first song");
  sim.run(1500);
  assert.ok(infoLineIs(sim, "1/4>S02"), "its place in it, and the next song");
  tap(sim, 9);
  assert.ok(infoLineIs(sim, "2/4>S06"), "Bank Up follows it");
  assert.equal((await running(sim, () => pedal.getState())).bank, 13);

  holdBoth(sim);                            // the editor's setlist screen edits it
  tap(sim, 7);
  tap(sim, 7);
  assert.ok(textAt(sim, 0, 0, "EDIT SETLIST2"));
  holdBoth(sim);

  sim.run(3000);                            // saved
  const again = simWithDemo(sim.flashNow());
  again.run(10000);
  assert.ok(infoLineIs(again, "2/4>S06"), "back on the second setlist, where it was");
  const other = await Pedal.open(again.access);
  tap(again, 9);
  tap(again, 9);
  tap(again, 9);
  assert.equal((await running(again, () => other.getState())).bank, 12, "round the second setlist");

  pair(again, 4, 5);                        // no third: round to the first
  assert.ok(largeTextAt(again, 0, 8, "SETLIST 1") && largeTextAt(again, 0, 38, "FULL SET"));
  assert.equal((await running(again, () => other.getState())).bank, 0);
});

test("a Bank Setlist command to a setlist with no songs says so and leaves the pedal where it is", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '30') & (b.Button_Identifier == '1'), 'A_OnValue_(CC/PB)'] = '3'",
  ].join("\n"))));
  sim.run(10000);
  const pedal = await Pedal.open(sim.access);
  tap(sim, 9);
  pair(sim, 4, 5);
  assert.ok(infoLineIs(sim, "NO SONGS"));
  assert.equal((await running(sim, () => pedal.getState())).bank, 12);
  sim.run(2000);
  assert.ok(infoLineIs(sim, "2/10>S04"), "still on the first setlist");
});

test("the computer writes a button's label, until the bank changes or until it changes it (before 1.34, it could not)", async () => {
  const sim = simWithDemo();
  sim.run(10000);                           // the demo's power on banner goes by first
  const pedal = await Pedal.open(sim.access);
  const seen = watch(sim);
  // SET_LABEL: the pedal's answer echoes the button and how
  const label = async (button, how, text) => {
    const answer = await running(sim, () => pedal.ask([82, button, how, ...Array.from(text, (c) => c.charCodeAt(0))], 83, 300)
      .catch(() => null));
    sim.run(200);
    return answer;
  };
  assert.deepEqual(await label(4, 0, "DLY"), [4, 0], "the pedal answers");
  assert.ok(bigTextAt(sim, 5, 47, "DLY"), "in button A's cell");
  await label(0, 1, "Delay");
  assert.ok(smallTextAt(sim, 2, 26, "Delay"), "five characters, in the small letters");
  tap(sim, 9);                              // Bank Up
  tap(sim, 8);                              // and back
  assert.ok(!bigTextAt(sim, 5, 47, "DLY"), "a label for the bank goes with it");
  assert.ok(smallTextAt(sim, 2, 26, "Delay"), "one kept stays");
  tap(sim, 0);                              // to the looper bank
  assert.ok(smallTextAt(sim, 2, 26, "Delay"), "in any bank");
  seen.splice(0);
  tap(sim, 0);
  tap(sim, 0);
  assert.deepEqual(seen.filter((m) => m.startsWith("USB")), ["USB b0 01 7f", "USB b0 01 00"],
    "while the button sends what the configuration says");
  await label(0x7f, 0, "");
  const fresh = simWithDemo();
  fresh.run(10000);
  tap(fresh, 0);
  const own = cellRows(fresh);
  assert.equal(cellRows(sim), own, "an empty label gives every button back its own");
  assert.equal(await label(10, 0, "X"), null, "a button it does not know: no answer");
  assert.equal(await label(0, 2, "X"), null, "nor a how");
  assert.equal(cellRows(sim), own);
});

// The demo with MIDI_Monitor, and Gig_View, as given
async function monitorSim(monitor, gig = "N") {
  const sim = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    `g.loc[g.Label == 'MIDI_Monitor', 'Value'] = '${monitor}'`,
    `g.loc[g.Label == 'Gig_View', 'Value'] = '${gig}'`,
  ].join("\n"))));
  sim.run(10000);
  return sim;
}

// The MIDI monitor's mark, in the top right corner
const markIs = (sim, on) => [0, 1, 2].every((y) => [124, 125, 126, 127].every((x) => lit(sim, x, y) === on));

test("two-state battery indicator tracks the warning and USB thresholds and shares the header with the MIDI mark", async () => {
  const sim = await monitorSim("In");
  const pixels = () => Array.from(sim.screen().slice(111, 123), col => col & 31);
  const hidden = Array(12).fill(0);
  const low = [31, ...Array(9).fill(17), 31, 14];
  const normal = [...Array(11).fill(31), 14];
  function supply(cv) {
    sim.e.sim_set_supply_cv(cv);
    sim.run(2100);
  }

  assert.deepEqual(pixels(), hidden, "USB power at startup");
  for (const [cv, expected] of [[228, normal], [227, low], [200, low], [228, normal], [304, normal]]) {
    supply(cv);
    assert.deepEqual(pixels(), expected, cv + " centivolts");
  }
  sim.e.sim_set_supply_cv(227);
  sim.run(1000);
  assert.deepEqual(pixels(), normal, "one low sample does not trigger the warning");
  supply(304);
  sim.usbIn([0xb2, 7, 100]);
  sim.run(20);
  assert.ok(markIs(sim, true));
  assert.deepEqual(pixels(), normal);
  sim.run(200);
  assert.ok(markIs(sim, false));
  assert.deepEqual(pixels(), normal);
  supply(305);
  assert.deepEqual(pixels(), hidden);
  supply(238);
  assert.deepEqual(pixels(), normal, "back on battery");

  // A short name in whole-line large text reserves the header, even where it is blank.
  sim.usbIn([0xf0, 0x7d, 0x48, 2, 1, 65, 0xf7]);
  sim.run(100);
  supply(218);
  assert.deepEqual(pixels(), hidden);
  sim.usbIn([0xf0, 0x7d, 0x48, 2, 1, 0xf7]);
  sim.run(100);
  assert.deepEqual(pixels(), low);

  const gig = await monitorSim("Off", "Y");
  const before = Uint8Array.from(gig.screen());
  gig.e.sim_set_supply_cv(248);
  gig.run(2100);
  assert.deepEqual(gig.screen(), before, "battery sampling leaves the gig view intact");
});

test("MIDI_Monitor: a mark as MIDI comes in over USB, and the last message received or sent (before 1.35, nothing showed)", async () => {
  const sim = await monitorSim("In");
  assert.ok(markIs(sim, false));
  const pedal = await Pedal.open(sim.access);
  await running(sim, () => pedal.getState());
  sim.run(20);
  assert.ok(infoLineIs(sim, "1/10>S01"), "the tools' own SysEx is not shown");
  sim.usbIn([0xb2, 7, 100]);
  sim.run(20);
  assert.ok(markIs(sim, true), "the mark lights");
  assert.ok(textAt(sim, 0, 6, "IN CC7=100 CH3"), "the message across the top line");
  sim.run(200);
  assert.ok(markIs(sim, false), "the mark goes out by itself");
  assert.ok(textAt(sim, 0, 6, "IN CC7=100 CH3"), "the message stays a while");
  sim.run(2000);
  assert.ok(infoLineIs(sim, "1/10>S01"), "then the bank screen is back");
  sim.usbIn([0xf8]);
  sim.run(20);
  assert.ok(markIs(sim, false), "a clock does not light it");
  for (const [bytes, text] of [[[0x90, 60, 0], "IN OFF60 CH1"], [[0x9f, 127, 127], "IN ON127=127 CH16"],
    [[0xcf, 12], "IN PC12 CH16"], [[0xe0, 0x7f, 0x7f], "IN PB=16383 CH1"], [[0xd4, 9], "IN AT=9 CH5"],
    [[0xf6], "IN TUNE"], [[0xf0, 0x41, 1, 2, 0xf7], "IN SYSEX"]]) {
    sim.usbIn(bytes);
    sim.run(20);
    assert.ok(textAt(sim, 0, 6, text), text);
  }
  sim.run(2500);
  tap(sim, 0);                              // to the looper bank
  tap(sim, 0);                              // its button 1 sends CC 1
  assert.ok(!textAt(sim, 0, 6, "OUT"), "In shows nothing sent");

  const all = await monitorSim("All");
  tap(all, 0);
  tap(all, 0);
  assert.ok(textAt(all, 0, 6, "OUT CC1=127 CH1"), "All shows what goes out too");
  assert.ok(markIs(all, false), "the mark is for what comes in");

  const mark = simWithDemo();               // the demo has Mark
  mark.run(10000);
  mark.usbIn([0xb2, 7, 100]);
  mark.run(20);
  assert.ok(markIs(mark, true));
  assert.ok(infoLineIs(mark, "1/10>S01"), "Mark shows no message");

  const off = await monitorSim("Off");
  off.usbIn([0xb2, 7, 100]);
  off.run(20);
  assert.ok(markIs(off, false));
  assert.ok(infoLineIs(off, "1/10>S01"));

  const gig = await monitorSim("In", "Y");
  gig.usbIn([0xb2, 7, 100]);
  gig.run(20);
  assert.ok(textAt(gig, 15, 48, "IN CC7=100 CH3"), "in the gig view, in the info line's place");
  assert.ok(markIs(gig, true));
});

test("Media clicks the mouse: a press clicks, Toggle holds the button for a drag (before 1.45, only media keys)", async () => {
  // The demo's media bank (5): 2 a left click, 3 a right button held until the next press
  const sim = simWithDemo(await flashWith(packDemo([
    "b = d['Button_Settings']",
    "b.loc[(b.Bank_Number == '5') & (b.Button_Identifier == '2'), 'A_OnValue_(CC/PB)'] = 'left_click'",
    "b.loc[(b.Bank_Number == '5') & (b.Button_Identifier == '3'), ['A_OnValue_(CC/PB)', 'A_Toggle_(CC/PB/Note)']] = ['right_click', 'Y']",
  ].join("\n"))));
  sim.usbIn([0xb0, 32, 5]);
  sim.run(300);
  const seen = watch(sim);
  tap(sim, 1);
  assert.deepEqual(seen, ["keys 03 01 00", "keys 03 00 00", "keys 02 00 00"], "left down, then up as the switch rises");
  seen.splice(0);
  tap(sim, 2);
  assert.deepEqual(seen, ["keys 03 02 00"], "held after the switch rises");
  seen.splice(0);
  tap(sim, 2);
  assert.deepEqual(seen, ["keys 03 00 00", "keys 02 00 00"], "let go on the next press");
  seen.splice(0);
  tap(sim, 0);
  assert.deepEqual(seen, ["keys 02 cd 00", "keys 02 00 00"], "the media keys as before");
});

test("the Mackie Control template: a button pressed and let go as on the surface, its LED following the DAW", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Mackie_Control.csv')")));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
  const press = (id) => { sim.footswitch(id, true); sim.run(100); const down = usb(); sim.footswitch(id, false); sim.run(600); return [down, usb()]; };

  // PLAY: note 94 on the press, let go on the release, and the toggle behind the If never sent
  assert.deepEqual(press(3), [["USB 90 5e 7f"], ["USB 80 5e 00"]]);
  sim.usbIn([0x90, 94, 127]);
  assert.equal(lit(3), 16, "lit as the DAW plays");
  sim.usbIn([0x90, 94, 0]);
  assert.equal(lit(3), 0, "dark when it stops");
  assert.deepEqual(press(3), [["USB 90 5e 7f"], ["USB 80 5e 00"]], "the same every press");
  sim.usbIn([0x90, 94, 0]);
  assert.equal(lit(3), 0);
  // STOP is momentary alone: lit while held only
  sim.footswitch(2, true); sim.run(100);
  assert.deepEqual(usb(), ["USB 90 5d 7f"]);
  assert.equal(sim.leds()[2], 16);
  sim.footswitch(2, false);
  assert.equal(lit(2), 0);
  assert.deepEqual(usb(), ["USB 80 5d 00"]);

  // Bank 1: Marker held while Rewind goes, both let go together
  tap(sim, 9);
  usb();
  assert.deepEqual(press(0), [["USB 90 54 7f", "USB 90 5b 7f"], ["USB 80 54 00", "USB 80 5b 00"]]);
});

test("the page turner and Zoom templates: keys tapped once with the foot left down, Space held for push-to-talk", async () => {
  const keys = (mods, key) => `keys 01 ${hex([mods, 0, key, 0, 0, 0, 0, 0])}`;
  const up = keys(0, 0);
  const hold = (sim, seen, id) => { sim.footswitch(id, true); sim.run(500); const down = seen.splice(0); sim.footswitch(id, false); sim.run(300); return [down, seen.splice(0)]; };

  const page = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Page_Turner.csv')")));
  let seen = watch(page);
  assert.deepEqual(hold(page, seen, 1), [[keys(0, 0x4f), up], []], "PG+: Right, let go after 50 ms though the foot stays down");
  assert.deepEqual(hold(page, seen, 0), [[keys(0, 0x50), up], []], "PG-: Left");
  assert.deepEqual(hold(page, seen, 3), [[keys(0, 0x3b), up], []], "SNG+: F2, for the app to learn");

  const zoom = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Zoom.csv')")));
  seen = watch(zoom);
  assert.deepEqual(hold(zoom, seen, 0), [[keys(0x0a, 0x04), up], []], "MUTE on macOS: Cmd+Shift+A");
  assert.deepEqual(hold(zoom, seen, 2), [[keys(0x04, 0x1c), up], []], "HAND: Option+Y");
  assert.deepEqual(hold(zoom, seen, 4), [[keys(0, 0x2c)], [up]], "TALK: Space held as long as the foot");
  tap(zoom, 9);
  seen.splice(0);
  assert.deepEqual(hold(zoom, seen, 0), [[keys(0x04, 0x04), up], []], "MUTE on Windows: Alt+A");
});

test("the Neural DSP template: presets lit by CC, effects toggled, and C+D going over to the Ableton setlist of PCs and notes", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Neural_DSP.csv')")));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
  const press = (id) => { tap(sim, id); sim.run(300); return usb(); };

  assert.deepEqual(press(0), ["USB b0 1e 7f"], "P1: CC 30");
  assert.deepEqual(press(1), ["USB b0 1f 7f"], "P2: CC 31, P1 switched off sending nothing");
  assert.equal(lit(1), 16);
  assert.equal(lit(0), 0);
  assert.deepEqual(press(1), ["USB b0 1f 7f"], "pressed again: reloaded, still lit");
  assert.deepEqual(press(4), ["USB b0 14 7f"], "DRIV on: CC 20 127");
  assert.equal(lit(4), 16);
  assert.deepEqual(press(4), ["USB b0 14 00"], "and off: 0");
  tap(sim, 9);
  usb();
  assert.deepEqual(press(3), ["USB b0 25 7f"], "the next bank: P8, CC 37");

  // C and D together: the next setlist, Ableton's, from its first bank
  sim.footswitch(6, true);
  sim.footswitch(7, true);
  sim.run(200);
  sim.footswitch(6, false);
  sim.footswitch(7, false);
  sim.run(600);
  usb();
  assert.deepEqual(press(0), ["USB c0 00"], "P1 in Live: PC 0");
  assert.deepEqual(press(4), ["USB 90 24 7f", "USB 80 24 00"], "DRIV in Live: note 36, the plugin toggling on the note on");
  tap(sim, 9);
  usb();
  assert.deepEqual(press(7), ["USB 90 27 7f", "USB 80 27 00"], "REV: note 39");
});

test("the Tone Master Pro, FM9, AM4, GX-100 and UAFX templates send what the manual says", async () => {
  const open = async (file) => {
    const sim = simWithDemo(await flashWith(packDemo(`d = read_config_csv('templates/${file}')`)));
    const seen = watch(sim);
    sim.run(300);
    const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
    usb();
    return { sim, usb, press: (id) => { tap(sim, id); sim.run(300); return usb(); } };
  };
  const BANK1 = ["USB b0 00 00", "USB b0 20 00", "USB c0 01"];

  let { sim, usb, press } = await open("Tone_Master_Pro.csv");
  assert.deepEqual(press(0), ["USB b0 15 7f"], "FS1 on: CC 21 127");
  assert.deepEqual(press(0), ["USB b0 15 00"], "and off");
  assert.deepEqual(press(4), ["USB b0 1a 7f"], "FS5: CC 26, there is no CC 25");
  assert.deepEqual(press(6), ["USB b0 44 7f"], "the tuner: CC 68");
  assert.deepEqual(press(7), ["USB b0 40 7f"], "tap: CC 64, nothing on the release");
  assert.deepEqual(press(7), ["USB b0 40 7f"]);
  tap(sim, 9); sim.run(300);
  assert.deepEqual(usb(), BANK1, "preset 2: CC#0 0 then the Program Change");

  ({ sim, usb, press } = await open("FM9.csv"));
  assert.deepEqual(press(0), ["USB b0 22 00"], "scene 1: CC 34 0");
  assert.deepEqual(press(4), ["USB b0 22 04"], "scene 5");
  assert.deepEqual(press(7), ["USB b0 0e 7f"], "tap: CC 14, the FM3's");
  sim.footswitch(4, true); sim.run(1200); sim.footswitch(4, false); sim.run(600);
  assert.deepEqual(usb(), ["USB b0 22 06"], "A held: scene 7");
  sim.footswitch(5, true); sim.run(1200); sim.footswitch(5, false); sim.run(600);
  assert.deepEqual(usb(), ["USB b0 22 07"], "B held: scene 8");
  tap(sim, 9); sim.run(300);
  assert.deepEqual(usb(), BANK1, "preset 1: CC#0 0 then the Program Change");

  ({ sim, usb, press } = await open("AM4.csv"));
  assert.deepEqual(press(3), ["USB c0 03"], "A4: Program Change 3");
  assert.deepEqual(press(3), ["USB c0 03"], "pressed again: sent again");
  assert.deepEqual(press(7), ["USB b0 22 03"], "scene 4: CC 34 3");
  tap(sim, 9); sim.run(300);
  assert.deepEqual(usb(), [], "a bank of presets loads nothing on entering");
  assert.deepEqual(press(0), ["USB c0 04"], "B1: Program Change 4");

  ({ sim, usb, press } = await open("GX-100.csv"));
  assert.deepEqual(press(3), ["USB b0 00 00", "USB b0 20 00", "USB c0 03"], "U01-4: CC#0 0 then Program Change 3");
  assert.deepEqual(press(4), ["USB b0 50 7f"], "FX1: CC 80 for an ASSIGN");
  assert.deepEqual(press(7), ["USB b0 53 7f"], "the tuner: CC 83");
  assert.deepEqual(press(7), ["USB b0 53 00"], "and off");

  ({ sim, usb, press } = await open("UAFX.csv"));
  assert.deepEqual(press(1), ["USB c0 01"], "preset 2: Program Change 1");
  assert.deepEqual(press(4), ["USB b0 0c 01", "USB b0 0c 00"], "the left footswitch down, then up");
  assert.deepEqual(press(5), ["USB b0 0d 01", "USB b0 0d 00"], "the right one");
  assert.deepEqual(press(7), ["USB b0 13 00"], "bypassed: CC 19 0");
  assert.deepEqual(press(7), ["USB b0 13 01"], "and on again: 1");
});

test("the irio pro template: scenes lit by CC, stomps toggled, looper pads sent on the press only, and the preset bank", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/irio_Pro.csv')")));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
  const press = (id) => { tap(sim, id); sim.run(300); return usb(); };

  assert.deepEqual(press(0), ["USB b0 14 7f"], "SC1: CC 20");
  assert.deepEqual(press(7), ["USB b0 1b 7f"], "SC8: CC 27, SC1 switched off sending nothing");
  assert.equal(lit(7), 16);
  assert.equal(lit(0), 0);
  assert.deepEqual(press(7), ["USB b0 1b 7f"], "pressed again: sent again, still lit");
  assert.equal(lit(7), 16);

  tap(sim, 9);
  usb();
  assert.deepEqual(press(0), ["USB b0 1e 7f"], "FX1 on: CC 30 127");
  assert.equal(lit(0), 16);
  assert.deepEqual(press(0), ["USB b0 1e 00"], "and off: 0");
  assert.deepEqual(press(4), ["USB b0 28 7f"], "REC: CC 40, nothing on the release");
  assert.deepEqual(press(5), ["USB b0 29 7f"], "PLAY: CC 41");
  assert.deepEqual(press(6), ["USB b0 2a 7f"], "ODUB: CC 42");
  assert.deepEqual(press(7), ["USB b0 2b 7f"], "TAP: CC 43");

  tap(sim, 9);
  usb();
  assert.deepEqual(press(1), ["USB b0 33 7f"], "PRE+: CC 51");
  assert.deepEqual(press(2), ["USB b0 34 7f"], "TUNE on: CC 52 127");
  assert.deepEqual(press(2), ["USB b0 34 00"], "and off");
  assert.deepEqual(press(4), ["USB b0 3c 7f"], "P1: CC 60");
  assert.deepEqual(press(5), ["USB b0 3d 7f"], "P2: CC 61");
  assert.equal(lit(5), 16);
  assert.equal(lit(4), 0);

  tap(sim, 9);
  usb();
  assert.deepEqual(press(0), ["USB b0 14 7f"], "and Bank Up comes back round to the scenes");
});

test("the OBS template: scene buttons an exclusive group that stays lit, every LED following what OBS_Bridge.py sends back", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/OBS.csv')")));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
  const press = (id) => { tap(sim, id); sim.run(300); return usb(); };

  assert.deepEqual(press(0), ["USB b0 1e 7f"], "SC1: CC 30");
  assert.deepEqual(press(1), ["USB b0 1e 00", "USB b0 1f 7f"], "SC2: SC1 switched off first");
  assert.equal(lit(1), 16);
  assert.equal(lit(0), 0);
  assert.deepEqual(press(1), ["USB b0 1f 7f"], "pressed again: sent again, still lit");
  assert.equal(lit(1), 16);
  // OBS switched to its third scene from elsewhere: the bridge's CCs move the light
  sim.usbIn([0xb0, 31, 0]);
  sim.usbIn([0xb0, 32, 127]);
  assert.equal(lit(1), 0);
  assert.equal(lit(2), 16);
  // REC lit while OBS records, whoever started it
  sim.usbIn([0xb0, 21, 127]);
  assert.equal(lit(4), 16);
  assert.deepEqual(press(4), ["USB b0 15 00"], "so the next press stops it");
  assert.deepEqual(press(7), ["USB b0 18 7f"], "SAVE: a press, nothing on the release");
  assert.equal(lit(7), 0);
  tap(sim, 9);
  usb();
  assert.deepEqual(press(0), ["USB b0 22 7f"], "the next bank: scene 5, CC 34");
  assert.deepEqual(press(7), ["USB b0 1c 7f"], "DESK: CC 28");
});

test("PC Back goes to the program before and forward again, If Program tests the last one, and a held button plays the solo's preset until let go (before 1.48, Back went up one)", async () => {
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings', None); d.pop('DoublePress_Settings', None)",
    "b = d['Button_Settings']",
    "def put(button, cmds, **row):",
    "    r = (b.Bank_Number == '0') & (b.Button_Identifier == button)",
    "    for s in 'ABCDEFGHIJ': b.loc[r, s + '_CommandType'] = ''",
    "    for s, (kind, fields) in zip('ABCDEFGHIJ', cmds):",
    "        b.loc[r, s + '_CommandType'] = kind",
    "        for k, v in fields.items(): b.loc[r, s + '_' + k] = v",
    "    for k, v in row.items(): b.loc[r, k] = v",
    "pc = lambda n: ('PC', {'Channel_(PC/CC/Note/PB)': '1', 'Number_(PC/CC/Note)': n})",
    "back = ('PCInc', {'Channel_(PC/CC/Note/PB)': '1', 'KeyMode_(Key)': 'Back'})",
    "put('1', [pc('5')])",
    "put('2', [pc('9')])",
    "put('3', [back])",
    "put('4', [('If', {'KeyMode_(Key)': 'Program is', 'Channel_(PC/CC/Note/PB)': '1', 'OnValue_(CC/PB)': '9'}),",
    "          ('CC', {'Channel_(PC/CC/Note/PB)': '1', 'Number_(PC/CC/Note)': '20', 'OnValue_(CC/PB)': '127', 'OffValue_(CC)': '128'})])",
    // The solo: a toggle that is momentary when held, its preset while on and back when off
    "put('A', [('CC', {'Channel_(PC/CC/Note/PB)': '1', 'Number_(PC/CC/Note)': '30', 'OnValue_(CC/PB)': '127', 'OffValue_(CC)': '0', 'Toggle_(CC/PB/Note)': 'Y'}),",
    "          ('If', {'KeyMode_(Key)': 'Button on', 'Number_(PC/CC/Note)': 'A'}), pc('12'),",
    "          ('If', {'KeyMode_(Key)': 'Button off', 'Number_(PC/CC/Note)': 'A'}), back],",
    "    Momentary_Hold='Y')",
  ].join("\n"))));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  tap(sim, 2);
  assert.deepEqual(usb(), [], "nothing to go back to yet");
  tap(sim, 0);
  tap(sim, 1);
  assert.deepEqual(usb(), ["USB c0 05", "USB c0 09"]);
  tap(sim, 3);
  assert.deepEqual(usb(), ["USB b0 14 7f"], "on program 9: the If lets the CC by");
  tap(sim, 2);
  assert.deepEqual(usb(), ["USB c0 05"], "back to 5");
  tap(sim, 3);
  assert.deepEqual(usb(), [], "on 5 now: held back");
  tap(sim, 2);
  assert.deepEqual(usb(), ["USB c0 09"], "and forward to 9 again");
  sim.usbIn([0xc0, 2]);                     // the host moved the device to program 2
  sim.run(100);
  usb();
  tap(sim, 2);
  assert.deepEqual(usb(), ["USB c0 09"], "back from where the host left it");

  sim.footswitch(4, true);                  // the solo, held
  sim.run(900);
  assert.deepEqual(usb(), ["USB b0 1e 7f", "USB c0 0c"], "its preset as the switch goes down");
  sim.footswitch(4, false);
  sim.run(600);
  assert.deepEqual(usb(), ["USB b0 1e 00", "USB c0 09"], "let go: back to the preset it was on");
  tap(sim, 4);
  assert.deepEqual(usb(), ["USB b0 1e 7f", "USB c0 0c"], "a tap latches it");
  tap(sim, 4);
  assert.deepEqual(usb(), ["USB b0 1e 00", "USB c0 09"], "and the next one goes back");
});

test("the Loopy Pro template: a clip recorded on the press and lit by Loopy, stopped on a tap and cleared held", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Loopy_Pro.csv')")));
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };

  // LP1: CC 20 the moment it goes down, 0 on the release, and the toggle behind the If never sent
  sim.footswitch(0, true); sim.run(5);
  assert.deepEqual(usb(), ["USB b0 14 7f"], "at once, though no long press waits");
  sim.footswitch(0, false); sim.run(600);
  assert.deepEqual(usb(), ["USB b0 14 00"]);
  sim.usbIn([0xb0, 20, 127]);
  assert.equal(lit(0), 16, "lit as Loopy reports the clip");
  sim.usbIn([0xb0, 20, 0]);
  assert.equal(lit(0), 0, "dark when Loopy says so");

  // ST1: a tap stops clip 1 on the release; held, CL1 clears it
  sim.footswitch(4, true); sim.run(100);
  assert.deepEqual(usb(), [], "a tap waits for the release");
  sim.footswitch(4, false); sim.run(100);
  assert.deepEqual(usb(), ["USB b0 1e 7f", "USB b0 1e 00"]);
  sim.footswitch(4, true); sim.run(700);
  assert.deepEqual(usb(), ["USB b0 28 7f"], "held: Clear Clip on CC 40");
  sim.footswitch(4, false); sim.run(100);
  assert.deepEqual(usb(), ["USB b0 28 00"]);

  // Bank LP2: clip 5 on CC 24; then CTRL, whose METR Loopy lights
  tap(sim, 9); usb();
  sim.footswitch(0, true); sim.run(5);
  assert.deepEqual(usb(), ["USB b0 18 7f"]);
  sim.footswitch(0, false); sim.run(600); usb();
  tap(sim, 9); usb();
  sim.usbIn([0xb0, 56, 127]);
  assert.equal(lit(6), 16, "the metronome lit as Loopy has it");
  tap(sim, 0);
  assert.deepEqual(usb(), ["USB b0 32 7f", "USB b0 32 00"], "UNDO");
});

test("the Ableton Live template: the Session view banks tell the script, and their buttons show what it answers", async () => {
  const sim = simWithDemo(await flashWith(packDemo("d = read_config_csv('templates/Ableton_Live.csv')")));
  sim.run(10000);
  const seen = watch(sim);
  const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
  // The LED's levels over a second, 25 ms apart: how often it changes, and its highest
  const look = (id) => {
    const levels = [];
    for (let i = 0; i < 40; i++) { sim.run(25); levels.push(sim.leds()[id]); }
    return [levels.filter((l, i) => i && (l > 0) !== (levels[i - 1] > 0)).length, Math.max(...levels)];
  };
  tap(sim, 9);
  usb();
  tap(sim, 9);
  assert.deepEqual(usb(), ["USB b0 45 7f"], "CLIP says it is shown");
  // All of a bank at once, as the script writes it
  for (let i = 0; i < 8; i++) {
    sim.usbIn([0xf0, 0x7d, 0x52, i, 0, ...Array.from(`Clip${i}`, (c) => c.charCodeAt(0)), 0xf7]);
    sim.usbIn([0xb0, 70 + i, 0]);
  }
  sim.run(300);
  for (let i = 0; i < 8; i++) {
    assert.ok(smallTextAt(sim, 2 + 32 * (i % 4), i < 4 ? 26 : 48, `Clip${i}`), `label ${i} arrives`);
  }
  usb();
  sim.footswitch(0, true); sim.run(5);
  assert.deepEqual(usb(), ["USB b0 46 7f"], "the clip on the press, the toggle behind the If never sent");
  sim.footswitch(0, false); sim.run(300);
  assert.deepEqual(usb(), ["USB b0 46 00"]);
  const looks = {};
  for (const state of [1, 2, 3, 0]) {
    sim.usbIn([0xb0, 70, state]);
    sim.run(50);
    looks[state] = look(0);
  }
  assert.deepEqual(looks[2], [0, 16], "playing: steady");
  assert.deepEqual(looks[0], [0, 0], "stopped: out");
  assert.ok(looks[1][1] === 16 && looks[1][0] >= 1 && looks[1][0] <= 3, `waiting: slow, ${looks[1]}`);
  assert.ok(looks[3][1] === 16 && looks[3][0] >= 6, `recording: fast, ${looks[3]}`);

  tap(sim, 9);
  assert.deepEqual(usb(), ["USB b0 45 00", "USB b0 45 7f"], "CLIP left, SCEN shown");
  assert.ok(!smallTextAt(sim, 2, 26, "Clip0"), "the clips' names gone with it");
  tap(sim, 9);
  usb();
  sim.footswitch(4, true); sim.run(100); sim.footswitch(4, false); sim.run(100);
  assert.deepEqual(usb(), ["USB b0 5a 7f", "USB b0 5a 00"], "a tap stops the Looper");
  sim.footswitch(4, true); sim.run(700); sim.footswitch(4, false); sim.run(100);
  assert.deepEqual(usb(), ["USB b0 5e 7f", "USB b0 5e 00"], "held, clears it");
});

test("an Exp Loop records how the pedal moves and plays it back in time until switched off (1.55)", async () => {
  // HOME's switch 1 records pedal 1 (CC 11) for half a bar and loops it
  const sim = simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Curve', 'Toe_Button', 'Auto_Button', 'Takeover']] = ['0', '4000', 'Linear', '', '', 'Jump']",
    "b = d['Button_Settings']; row = (b.Bank_Number == '0') & (b.Button_Identifier == '1')",
    "b.loc[row, ['A_CommandType','A_Channel_(PC/CC/Note/PB)','A_Number_(PC/CC/Note)','A_OnValue_(CC/PB)','A_Toggle_(CC/PB/Note)','A_KeyMode_(Key)']] = ['Exp','','1/2','1','Y','Loop']",
  ].join("\n"))));
  const pedal = await Pedal.open(sim.access);
  const bpm = (await running(sim, () => pedal.getState())).tempo || 120;
  const cycle = Math.round(2 * 60000 / bpm);   // half a bar, in ms
  const seen = watch(sim);
  const cc11 = () => seen.splice(0).filter((m) => m.startsWith("USB b0 0b ")).map((m) => parseInt(m.slice(-2), 16));
  // A sweep heel to toe and back, once every loop, so whichever stretch is
  // recorded holds all of it
  const sweep = (ms) => {
    for (let t = 0; t < ms; t += 20) {
      const x = (t % cycle) / cycle;
      sim.pedal(0, Math.round(4000 * (x < 0.5 ? 2 * x : 2 - 2 * x)));
      sim.run(20);
    }
  };
  sim.pedal(0, 0);
  sim.run(500);
  tap(sim, 0);
  sweep(3 * cycle);
  sim.pedal(0, 0);  // the foot at the heel from now on
  sim.run(300);
  cc11();
  sim.run(3 * cycle);
  const played = cc11();
  assert.ok(Math.max(...played) >= 100 && Math.min(...played) <= 20, `the loop sweeps on its own: ${played}`);
  const rises = played.slice(1).filter((v, i) => played[i] < 64 && v >= 64).length;
  assert.ok(rises >= 2 && rises <= 4, `once a loop: ${rises} rises in three`);

  tap(sim, 0);  // off: the pedal is the foot's again
  sim.run(500);
  cc11();
  sim.run(2 * cycle);
  assert.deepEqual(cc11(), [], "at the heel, nothing more moves");
});

test("the AbleSet, MultiTracks Playback, Camelot Pro and Logic Live Loops templates send what the manual says", async () => {
  const open = async (file) => {
    const sim = simWithDemo(await flashWith(packDemo(`d = read_config_csv('templates/${file}')`)));
    const seen = watch(sim);
    sim.run(300);
    seen.splice(0);
    const usb = () => seen.splice(0).filter((m) => m.startsWith("USB"));
    const lit = (id) => { let l = 0; for (let i = 0; i < 20; i++) { sim.run(25); l = Math.max(l, sim.leds()[id]); } return l; };
    return { sim, seen, usb, lit, press: (id) => { tap(sim, id); sim.run(300); return usb(); } };
  };

  let { sim, seen, usb, lit, press } = await open("AbleSet.csv");
  assert.deepEqual(press(0), ["USB b0 14 7f"], "SNG-: CC 20, nothing on the release");
  assert.deepEqual(press(4), ["USB b0 18 7f"], "PLAY: CC 24 on");
  assert.deepEqual(press(4), ["USB b0 18 00"], "and 0, which the bridge reads as a press too");
  assert.deepEqual(press(7), ["USB b0 1b 7f"], "GO: CC 27");
  tap(sim, 9); sim.run(300); usb();
  assert.deepEqual(press(2), ["USB b0 20 7f"], "song 3: CC 32");
  assert.deepEqual(press(1), ["USB b0 20 00", "USB b0 1f 7f"], "song 2: song 3 switched off first, its 0 let go by the bridge");
  sim.usbIn([0xb0, 0x22, 0x7f]); sim.usbIn([0xb0, 0x1f, 0x00]);
  assert.equal(lit(4), 16, "the bridge saying song 5 lights it");
  assert.equal(lit(1), 0, "and its 0 darkens song 2");

  ({ sim, seen, usb, lit, press } = await open("MultiTracks_Playback.csv"));
  assert.deepEqual(press(0), ["USB 90 24 64", "USB 80 24 00"], "SNG-: note 36 at velocity 100, the Note Off Playback lets go by");
  assert.deepEqual(press(7), ["USB 90 2b 64", "USB 80 2b 00"], "TAP: note 43");
  tap(sim, 9); sim.run(300); usb();
  assert.deepEqual(press(4), ["USB 90 30 64", "USB 80 30 00"], "STM1: note 48");

  ({ sim, seen, usb, lit, press } = await open("Camelot_Pro.csv"));
  assert.deepEqual(press(1), ["USB b0 15 7f", "USB b0 15 00"], "SCN+: CC 21, 127 then 0");
  assert.deepEqual(press(7), ["USB b0 1b 7f", "USB b0 1b 00"], "PANC: CC 27");
  tap(sim, 9); sim.run(300); usb();
  assert.deepEqual(press(0), ["USB c0 00"], "scene 1: Program Change 0");
  assert.deepEqual(press(7), ["USB c0 07"], "scene 8: Program Change 7");
  tap(sim, 9); sim.run(300); usb();
  assert.deepEqual(press(2), ["USB b0 20 03"], "song 3: CC 32 3");
  assert.deepEqual(press(5), ["USB b0 20 06"], "song 6, song 3 switched off sending nothing");
  assert.equal(lit(5), 16);
  assert.equal(lit(2), 0);

  ({ sim, seen, usb, lit, press } = await open("Logic_Live_Loops.csv"));
  const keys = (mods, key) => `keys 01 ${hex([mods, 0, key, 0, 0, 0, 0, 0])}`;
  const typed = (id) => { tap(sim, id); sim.run(300); return seen.splice(0).filter((m) => m.startsWith("keys"))[0]; };
  assert.equal(typed(0), keys(0x04, 0x50), "SCN-: Option+Left");
  assert.equal(typed(1), keys(0x04, 0x4f), "SCN+: Option+Right");
  assert.equal(typed(2), keys(0, 0x28), "TRIG: Return");
  assert.equal(typed(3), keys(0x04, 0x28), "QUE: Option+Return");
  assert.equal(typed(4), keys(0, 0x2c), "PLAY: Space");
  assert.equal(typed(5), keys(0x08, 0x28), "STOP: Command+Return");
  assert.equal(typed(6), keys(0, 0x15), "REC: R");
  assert.equal(typed(7), keys(0x01, 0x13), "PERF: Control+P");
  tap(sim, 9); sim.run(300); usb();
  assert.deepEqual(press(0), ["USB b0 6e 7f"], "scene 1: CC 110, to learn");
  assert.deepEqual(press(7), ["USB b0 75 7f"], "scene 8: CC 117");
  assert.equal(lit(7), 16);
  assert.equal(lit(0), 0);
});

test("a Value on Tempo puts the tempo, between two BPMs, into a CC (1.61)", async () => {
  // HOME: 1 sets 120 BPM and sends CC 30 at value 1 from the tempo, 0 at 60
  // and 127 at 180; 2 sets 90 BPM, the other way round, on CC 31; 3 sets
  // 250 BPM, past the top; 4 taps the tempo up 10 BPM and sends it again
  const sim = simWithDemo(await flashWith(packDemo([
    "d.pop('LongPress_Settings')",
    "b = d['Button_Settings']",
    "cols = [c for c in b.columns if c[:2] in [x + '_' for x in 'ABCDEFGHIJ']]",
    "F = ['CommandType', 'KeyMode_(Key)', 'Number_(PC/CC/Note)', 'OnValue_(CC/PB)', 'OffValue_(CC)', 'Channel_(PC/CC/Note/PB)', 'Duration_(Note/PB)', 'Toggle_(CC/PB/Note)']",
    "use = [['Value', 'Use', '1', '0', 'Value', '', '', '']]",
    "for sw, cmds in (('1', [['Tap', 'Set', '', '120', '', '', '', ''], ['Value', 'Tempo', '1', '60', '180', '', '', '']] + use + [['CC', '', '30', '0', '', '1', '', 'N']]),",
    "                 ('2', [['Tap', 'Set', '', '90', '', '', '', ''], ['Value', 'Tempo', '1', '180', '60', '', '', '']] + use + [['CC', '', '31', '0', '', '1', '', 'N']]),",
    "                 ('3', [['Tap', 'Set', '', '250', '', '', '', ''], ['Value', 'Tempo', '1', '60', '180', '', '', '']] + use + [['CC', '', '30', '0', '', '1', '', 'N']]),",
    "                 ('4', [['Tap', 'Up', '', '', '10', '', '', ''], ['Value', 'Tempo', '1', '60', '180', '', '', '']] + use + [['CC', '', '30', '0', '', '1', '', 'N']])):",
    "    row = (b.Bank_Number == '0') & (b.Button_Identifier == sw)",
    "    for c in cols: b.loc[row, c] = ''",
    "    for slot, cmd in zip('ABCD', cmds):",
    "        b.loc[row, [slot + '_' + f for f in F]] = cmd",
  ].join("\n"))));
  sim.run(4000);
  const seen = watch(sim);
  const ccs = () => seen.splice(0).filter((m) => m.startsWith("USB b0 ")).map((m) => m.split(" ").slice(2).map((x) => parseInt(x, 16)));
  tap(sim, 0);
  assert.deepEqual(ccs(), [[30, 64]], "120 BPM, half way from 60 to 180");
  tap(sim, 1);
  assert.deepEqual(ccs(), [[31, 95]], "90 BPM the other way round: the faster, the lower");
  tap(sim, 2);
  assert.deepEqual(ccs(), [[30, 127]], "past the top it stays at 127");
  tap(sim, 0);
  ccs();
  tap(sim, 3);
  assert.deepEqual(ccs(), [[30, 74]], "130 BPM after the tap up, in the same press");
});

test("a pedal on Tempo sets the tempo, its range in BPM, and sends no CC (1.60)", async () => {
  // Pedal 1 sends Tempo from 90 to 140 BPM, and from 100 to 120 in bank 1;
  // HOME puts pedal 2 on Tempo from 60 to 200 BPM
  const sim = simWithDemo(await flashWith(packDemo([
    "e = d['Expression_Settings']",
    "e.loc[e.Pedal == '1', ['Min_ADC', 'Max_ADC', 'Curve', 'Toe_Button', 'Heel_Button', 'Auto_Button', 'Output', 'Out_Min', 'Out_Max']] = ['0', '4000', 'Linear', '', '', '', 'Tempo', '90', '140']",
    "e.loc[e.Pedal == '2', ['Min_ADC', 'Max_ADC', 'Curve', 'Invert', 'Toe_Button', 'Heel_Button', 'Auto_Button']] = ['0', '4000', 'Linear', 'N', '', '', '']",
    "x = d['BankExpression_Settings']",
    "x.loc[x.Bank_Number == '0', ['Exp1_CC', 'Exp1_Min', 'Exp1_Max', 'Exp2_CC', 'Exp2_Min', 'Exp2_Max']] = ['', '', '', 'Tempo', '60', '200']",
    "x.loc[x.Bank_Number == '1', ['Exp1_CC', 'Exp1_Min', 'Exp1_Max']] = ['', '100', '120']",
  ].join("\n"))));
  sim.run(4000);  // the screen settles
  const tempo = (bpm) => infoLineIs(sim, `${bpm} BPM`) || infoLineIs(sim, `*${bpm} BPM`);
  const seen = watch(sim);
  const move = (i, value) => { sim.pedal(i, value); sim.run(400); };
  move(1, 2000);  // pedal 2 out of the way, at 130 BPM
  move(0, 2000); move(0, 0);
  assert.ok(tempo(90), "the heel is the low end");
  move(0, 4095);
  assert.ok(tempo(140), "the toe the high end");
  move(0, 2000);
  assert.ok(tempo(115), "every BPM in between");
  move(1, 0);
  assert.ok(tempo(60), "pedal 2 on Tempo in this bank");
  move(1, 4095);
  assert.ok(tempo(200), "200 BPM");
  assert.deepEqual(seen.splice(0).filter((m) => / b[0-9a-f] /.test(m)), [], "no CC goes out");

  sim.usbIn([0xb0, 32, 1]);  // bank 1: pedal 1 from 100 to 120, pedal 2 back on its CC
  sim.run(3000);
  move(0, 4095);
  assert.ok(tempo(120), "the bank's range, in BPM");
  move(0, 0);
  assert.ok(tempo(100), "100 BPM");
  seen.splice(0);
  move(1, 2000);
  assert.ok(seen.some((m) => / b[0-9a-f] /.test(m)), "pedal 2 sends its CC again");
});

test("a title sent behind a bank change is the new bank's, and goes with the next change (#251)", async () => {
  const text = (s) => Array.from(s, (c) => c.charCodeAt(0));
  const title = (s, how = 0) => [0xf0, 0x7d, 0x48, 2, how, ...text(s), 0xf7];
  const label = (s) => [0xf0, 0x7d, 0x52, 0, 0, ...text(s), 0xf7];
  const bank = (n) => [0xb0, 32, n];
  const shown = (sim, s) => largeTextAt(sim, 0, 0, s);
  const sim = simWithDemo();
  sim.run(10000);
  const send = (...messages) => { for (const m of messages) sim.usbIn(m); sim.run(300); };

  send(bank(12), title("HEROES"), label("Vers1"));
  assert.ok(shown(sim, "HEROES"), "the title stays");
  assert.ok(smallTextAt(sim, 2, 26, "Vers1"), "and so does a label");
  send(bank(13));
  assert.ok(!shown(sim, "HEROES") && !smallTextAt(sim, 2, 26, "Vers1"), "until the bank changes again");

  send(title("OLD"), bank(12));
  assert.ok(!shown(sim, "OLD"), "a title before the change is the old bank's");

  send(bank(12), title("SAME"));            // the bank it is on already
  assert.ok(shown(sim, "SAME"));
  tap(sim, 9);
  sim.run(300);
  assert.ok(!shown(sim, "SAME"), "a change from the pedal clears it too");

  // Two songs before the pedal gets to the first
  send(bank(14), title("FIRST"), bank(15), title("SECOND"));
  assert.ok(shown(sim, "SECOND"));
  send(bank(14), title("FIRST"), bank(16));
  assert.ok(!shown(sim, "FIRST"), "a title is only its own change's");

  send(bank(12), title("STAYS", 1));
  send(bank(13));
  assert.ok(shown(sim, "STAYS"), "one kept for good is as it was");
  send(title("", 1));

  // By its place in the setlist, and past the last song
  const song = simWithDemo(await flashWith(packDemo([
    "g = d['Global_Settings']",
    "g.loc[g.Label == 'Bank_Change_Mode', 'Value'] = 'Song_CC'",
  ].join("\n"))));
  song.run(10000);
  song.usbIn(bank(1)); song.usbIn(title("HEROES")); song.run(300);
  assert.ok(shown(song, "HEROES"));
  song.usbIn(bank(100)); song.usbIn(title("NOWHERE")); song.run(300);
  assert.ok(shown(song, "NOWHERE"), "no such song: the title is the bank's it is on");
  tap(song, 9);
  song.run(300);
  assert.ok(!shown(song, "NOWHERE"));
});

test("a stopwatch and a countdown, on $S in the info line and a label, or for a moment (#230)", async () => {
  const tweak = (info, label, bank) => [
    "b = d['Button_Settings']",
    "n = d['Bank_Naming']",
    `n.loc[n.Bank_Number.astype(str) == '${bank}', 'Bank_Info_Small'] = '${info}'`,
    "for k, mode, on, off in (('1', 'Stopwatch', '', ''), ('2', 'Countdown', '0', '3'), ('3', 'Reset', '', ''), ('4', 'Countdown', '99', '59')):",
    `    r = (b.Bank_Number == '${bank}') & (b.Button_Identifier == k)`,
    "    for c in [c for c in b.columns if c[1:2] == '_' and c[0] in 'ABCDEFGHIJ']: b.loc[r, c] = ''",
    "    b.loc[r, 'A_CommandType'] = 'Timer'",
    "    b.loc[r, 'A_KeyMode_(Key)'] = mode",
    "    b.loc[r, 'A_OnValue_(CC/PB)'] = on",
    "    b.loc[r, 'A_OffValue_(CC)'] = off",
    `b.loc[(b.Bank_Number == '${bank}') & (b.Button_Identifier == '1'), 'Label'] = '${label}'`,
  ].join("\n");
  const open = async (info, label, bank = 7) => {
    const sim = simWithDemo(await flashWith(packDemo(tweak(info, label, bank))));
    sim.run(10000);
    if (bank === 7) tap(sim, 6);
    sim.run(2000);
    return sim;
  };
  const sim = await open("T $S", "$S");
  const seen = watch(sim);
  assert.ok(infoLineIs(sim, "T 0:00"));
  tap(sim, 0);                              // 0.7 s of it
  sim.run(2600);
  assert.ok(infoLineIs(sim, "T 0:03"), "it counts, with no readout over it");
  assert.ok(bigTextAt(sim, 2, 25, "0:03"), "in the label too");
  tap(sim, 0);
  sim.run(5000);
  assert.ok(infoLineIs(sim, "T 0:03"), "stopped where it was");
  tap(sim, 0);
  sim.run(9300);
  assert.ok(infoLineIs(sim, "T 0:13"), "on from there");
  sim.run(60000);
  assert.ok(infoLineIs(sim, "T 1:13"));
  tap(sim, 2);
  sim.run(3000);
  assert.ok(infoLineIs(sim, "T 0:00"), "reset: back to 0:00, stopped");
  tap(sim, 0);
  sim.run(6000 * 1000);
  assert.ok(infoLineIs(sim, "T 1H40"), "from 100 minutes on, hours and minutes");

  tap(sim, 1);                              // a countdown from 0:03 takes its place
  assert.ok(infoLineIs(sim, "T 0:03"));
  sim.run(1000);
  assert.ok(infoLineIs(sim, "T 0:02"));
  sim.run(1600);
  assert.ok(infoLineIs(sim, "TIME UP"));
  sim.run(5500);
  assert.ok(infoLineIs(sim, "T 0:00"), "and there it stays");
  tap(sim, 1);
  assert.ok(infoLineIs(sim, "T 0:03"), "pressed again, from the top");
  sim.run(500);
  tap(sim, 2);
  sim.run(5000);
  assert.ok(infoLineIs(sim, "T 0:03"), "reset: the whole count, stopped");
  tap(sim, 3);
  assert.ok(infoLineIs(sim, "T 99:59"), "another count starts from its own time");
  assert.deepEqual(seen.splice(0), [], "none of it sends MIDI");

  const plain = await open("KNOBS", "SW");
  tap(plain, 0);
  assert.ok(infoLineIs(plain, "0:00"), "with no $S, the time for a moment");
  plain.run(4000);
  assert.ok(infoLineIs(plain, "KNOBS"));
  tap(plain, 0);
  assert.ok(infoLineIs(plain, "0:04"));

  // Under the place in the setlist the info line's $S does not show
  const listed = await open("T $S", "SW", 0);
  assert.ok(infoLineIs(listed, "1/10>S01"));
  tap(listed, 0);
  assert.ok(infoLineIs(listed, "0:00"), "so a press shows the time for a moment");
  listed.run(2000);
  assert.ok(infoLineIs(listed, "1/10>S01"));
});
