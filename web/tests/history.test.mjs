// The previous versions of the slots, kept before each write (web/history.js)
import { test } from "node:test";
import assert from "node:assert/strict";
import { History, MemoryStore, KEEP, fileName } from "../history.js";

test("a slot is kept, and the same again is not", async () => {
  const h = new History(new MemoryStore());
  assert.equal(await h.keep(0, "DEMO ALL", "a", 1), true);
  assert.equal(await h.keep(0, "DEMO ALL", "a", 2), false);
  assert.equal(await h.keep(1, "DEMO ALL", "a", 3), true);     // another slot is its own
  assert.equal(await h.keep(0, "DEMO ALL", "b", 4), true);
  assert.deepEqual((await h.versions()).map((v) => [v.slot, v.when]), [[0, 4], [1, 3], [0, 1]]);
});

test("a few per slot, the newest", async () => {
  const h = new History(new MemoryStore());
  for (let i = 0; i < KEEP + 3; i++) await h.keep(0, "X", `c${i}`, i);
  await h.keep(2, "Y", "z", 100);
  const mine = (await h.versions()).filter((v) => v.slot === 0).map((v) => v.when);
  assert.deepEqual(mine, [7, 6, 5, 4, 3]);
  assert.equal((await h.versions()).length, KEEP + 1);
});

test("named as the desktop names them", () => {
  const when = new Date(2026, 11, 6, 15, 1, 0).getTime();
  assert.equal(fileName({ slot: 0, name: "DEMO ALL", when }), "slot1-20261206-150100-DEMO_ALL.csv");
  assert.equal(fileName({ slot: 3, name: "  ", when }), "slot4-20261206-150100-configuration.csv");
});
