import test from "node:test";
import assert from "node:assert/strict";
import { Undo, LIMIT } from "../undo.js";

test("undo and redo go back and forth through the changes", () => {
  const u = new Undo();
  u.reset("a");
  assert.equal(u.canUndo, false);
  assert.equal(u.note("a"), false, "the same configuration is no change");
  u.note("b"); u.note("c");
  assert.equal(u.undo(), "b");
  assert.equal(u.undo(), "a");
  assert.equal(u.undo(), null);
  assert.equal(u.redo(), "b");
  assert.equal(u.canRedo, true);
  u.note("d");
  assert.equal(u.canRedo, false, "a new change drops what could be redone");
  assert.equal(u.undo(), "b");
});

test("only the newest changes are kept", () => {
  const u = new Undo();
  u.reset("0");
  for (let i = 1; i <= LIMIT + 10; i++) u.note(String(i));
  let steps = 0, last;
  for (let s; (s = u.undo()) !== null; ) { steps++; last = s; }
  assert.equal(steps, LIMIT);
  assert.equal(last, "10");
});

test("opening another configuration forgets the changes", () => {
  const u = new Undo();
  u.reset("a"); u.note("b");
  u.reset("x");
  assert.equal(u.canUndo, false);
  assert.equal(u.current, "x");
});
