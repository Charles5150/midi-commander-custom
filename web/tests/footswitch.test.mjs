import test from "node:test";
import assert from "node:assert/strict";
import { footswitch, letGo } from "../footswitch.js";

// As much of a button as a footswitch uses
function button(sw, sent) {
  const btn = new EventTarget();
  const classes = new Set();
  btn.classList = { add: (c) => classes.add(c), remove: (c) => classes.delete(c), contains: (c) => classes.has(c) };
  footswitch(btn, (down) => sent.push(`${sw} ${down ? "down" : "up"}`));
  return btn;
}
const does = (btn, type, key) => btn.dispatchEvent(Object.assign(new Event(type, { cancelable: true }), { key }));

test("a switch held as the page is drawn again is let go once, and its late release sends nothing", () => {
  const sent = [];
  const one = button("1", sent), two = button("2", sent), three = button("3", sent);
  does(one, "pointerdown");
  does(two, "keydown", " ");
  does(three, "pointerdown");
  does(three, "pointerup");
  sent.length = 0;
  letGo();
  assert.deepEqual(sent, ["1 up", "2 up"]);
  assert.ok(!one.classList.contains("down") && !two.classList.contains("down"));
  does(one, "pointerup");
  does(two, "blur");
  letGo();
  assert.deepEqual(sent, ["1 up", "2 up"]);
});

test("a switch goes down and up once, whatever says so", () => {
  const sent = [];
  const btn = button("A", sent);
  does(btn, "pointerdown");
  does(btn, "keydown", "Enter");      // a key repeating, or both at once
  does(btn, "keydown", "Tab");
  does(btn, "pointerleave");
  does(btn, "pointerup");
  assert.deepEqual(sent, ["A down", "A up"]);
});
