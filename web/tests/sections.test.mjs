import test from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { cell, writeCell, findRow, sectionLater, takeIn, rowLater, rowsLater, isNamed } from "../sections.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const config = () => ({ Bank_Naming: { columns: ["Bank_Number", "Name"], rows: [["0", "HOME"]] } });

test("looking for what is not there changes nothing", () => {
  const c = config(), before = JSON.stringify(c);
  rowLater(c, "PowerOn_Settings", { List: "Power_On" }, ["A_CommandType"]);
  rowLater(c, "Bank_Naming", { Bank_Number: 3 }, []);
  sectionLater(c, "Channel_Ports", ["Channel", "Port"]);
  assert.equal(rowsLater(c, "SysEx_Strings", "Index", 16, ["Bytes"]).rows.length, 16);
  takeIn(c);
  assert.equal(JSON.stringify(c), before);
});

test("the same value in a column not there adds no column", () => {
  const c = config(), { sec, row } = findRow(c.Bank_Naming, { Bank_Number: "0.0" });
  assert.equal(writeCell(sec, row, "Notes", ""), false);
  assert.equal(writeCell(sec, row, "Name", "HOME"), false);
  assert.deepEqual(sec.columns, ["Bank_Number", "Name"]);
  assert.equal(writeCell(sec, row, "Notes", "capo 2"), true);
  assert.equal(cell(sec, row, "Notes"), "capo 2");
});

test("rows of one missing section, shown together, all go in as they are written", () => {
  const c = config();
  const [down, up] = ["Down", "Up"].map((s) => rowLater(c, "BankSwitch_Settings", { Switch: s, Press: "Short" }, ["Label"]));
  writeCell(up.sec, up.row, "Label", "NEXT");
  takeIn(c);
  writeCell(down.sec, down.row, "Momentary_Hold", "Y");
  takeIn(c);
  assert.deepEqual(c.BankSwitch_Settings, { columns: ["Switch", "Press", "Label", "Momentary_Hold"],
    rows: [["Up", "Short", "NEXT", ""], ["Down", "Short", "", "Y"]] });
  assert.equal(rowLater(c, "BankSwitch_Settings", { Switch: "Up", Press: "Short" }, []).row, up.row);
});

test("numbered rows go in together, in order", () => {
  const c = { SysEx_Strings: { columns: ["Index", "Bytes"], rows: [["0", "41"]] } };
  const { sec, rows } = rowsLater(c, "SysEx_Strings", "Index", 4, ["Bytes"]);
  writeCell(sec, rows[2], "Bytes", "7E");
  writeCell(sec, rows[3], "Bytes", "7F");
  assert.deepEqual(c.SysEx_Strings.rows, [["0", "41"], ["1", ""], ["2", "7E"], ["3", "7F"]]);
});

test("a bank's name is the pedal's, cut to four characters and with no accents there", () => {
  // Tools.shown's own function: Stage lost the notes and the setlist of such a bank
  const names = ["Ñu", "Canción", "Søren", "home", "", "AB CD", "HOME"];
  const script = "import sys, json\nfrom lib.displayText import display_text\nprint(json.dumps({n: display_text(n) for n in json.loads(sys.argv[1])}))";
  const texts = JSON.parse(execFileSync(process.env.PYTHON || "python3", ["-c", script, JSON.stringify(names)], { cwd: path.join(root, "python") }));
  const display = (t, n) => texts[t].slice(0, n);
  for (const [name, onPedal] of [["Ñu", "Nu"], ["Canción", "Canc"], ["Søren", "Sore"], ["home", "HOME"], ["", ""], ["AB CD", "AB C"]]) {
    assert.ok(isNamed(name, onPedal, display), name);
  }
  assert.ok(!isNamed("HOME", "LOOP", display));
  assert.ok(!isNamed("", "HOME", display));
});
