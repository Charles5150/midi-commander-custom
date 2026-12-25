import test from "node:test";
import assert from "node:assert/strict";
import { cell, writeCell, findRow, sectionLater, takeIn, rowLater, rowsLater } from "../sections.js";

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
