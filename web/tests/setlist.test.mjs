import test from "node:test";
import assert from "node:assert/strict";
import { last, move, insert, remove, can } from "../setlist.js";

const songs = ["5", "7", "9", "", ""];

test("a song moves and the others close up", () => {
  assert.deepEqual(move(songs, 0, 2), ["7", "9", "5", "", ""]);
  assert.deepEqual(move(songs, 2, 0), ["9", "5", "7", "", ""]);
  assert.deepEqual(songs, ["5", "7", "9", "", ""], "the list given is left as it was");
});

test("a place is made as far as the next empty one", () => {
  assert.deepEqual(insert(songs, 1), ["5", "", "7", "9", ""]);
  assert.deepEqual(insert(["5", "7", "", "9"], 0), ["", "5", "7", "9"]);
  assert.equal(insert(["5", "7"], 0), null, "a full setlist loses no song");
});

test("a song taken out brings the rest up", () => {
  assert.deepEqual(remove(songs, 0), ["7", "9", "", "", ""]);
  assert.deepEqual(remove(["5", "", "9"], 1), ["5", "9", ""]);
});

test("each position offers what it can do", () => {
  assert.equal(last(songs), 2);
  assert.equal(last(["", ""]), -1);
  assert.deepEqual(can(songs, 0), { up: false, down: true, insert: true, remove: true });
  assert.deepEqual(can(songs, 2), { up: true, down: false, insert: true, remove: true });
  assert.deepEqual(can(songs, 3), { up: false, down: false, insert: false, remove: false });
  assert.deepEqual(can(["5", "", "9"], 1), { up: false, down: false, insert: false, remove: true });
});
