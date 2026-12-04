// The expression calibration of the web configurator (web/expcal.js): the
// firmware's mapping, the sweep check, and a fit on readings shaped like the
// Hotone Ampero II Press measured by hand (heel 69, toe 4010, k 0.076).
// Run from the repository root: node --test web/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { settingsOf, toMidi, checkSweep, calibrate, fitTaper, taper, checkValues } from "../expcal.js";

// A seeded random, so a failure can be run again
function random(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32);
}

// A sweep heel to toe and back at one speed, read every 50 ms for 10 s
function sweep(heel, toe, k, noise = 6, seed = 1) {
  const r = random(seed), out = [];
  for (let t = 0; t < 200; t++) {
    const phase = (t % 50) / 50, x = phase < 0.5 ? phase * 2 : 2 - phase * 2;
    out.push(Math.round(taper(heel, toe, k, x) + (r() - 0.5) * 2 * noise));
  }
  return out;
}

const cells = (o) => (name) => o[name] ?? "";

test("the firmware's mapping: linear, ends, middle points, out range", () => {
  const lin = settingsOf(cells({ Min_ADC: "100", Max_ADC: "3900", Curve: "Linear" }));
  assert.equal(toMidi(lin, 50), 0);
  assert.equal(toMidi(lin, 4000), 127);
  assert.equal(toMidi(lin, 2000), 63);
  const mid = settingsOf(cells({ Min_ADC: "110", Max_ADC: "3970", Middle_Points: "3278 3732 3913" }));
  assert.equal(toMidi(mid, 3278), 31);       // a quarter of the way
  assert.equal(toMidi(mid, 3732), 63);
  const bad = settingsOf(cells({ Min_ADC: "110", Max_ADC: "3970", Middle_Points: "3278 3200 3913" }));
  assert.equal(bad.mid, null);               // not rising: not used, as on the pedal
  const range = settingsOf(cells({ Min_ADC: "100", Max_ADC: "3900", Out_Min: "127", Out_Max: "0" }));
  assert.equal(toMidi(range, 50), 127);
  const inv = settingsOf(cells({ Min_ADC: "100", Max_ADC: "3900", Invert: "Y" }));
  assert.equal(toMidi(inv, 50), 127);
});

test("the sweep check names a reverse log pot and an empty jack", () => {
  assert.equal(checkSweep(sweep(69, 4010, 0.076)).taper, "reverse log");
  assert.equal(checkSweep(sweep(100, 3900, 1)).taper, "linear");
  assert.ok(checkSweep(Array(100).fill(3)).fatal);
});

test("the KB pedal: middle points close to 3278 3732 3913", () => {
  const r = random(7);
  // Held a little off the quarters, as by foot
  const held = [69, taper(69, 4010, 0.076, 0.27), taper(69, 4010, 0.076, 0.49), taper(69, 4010, 0.076, 0.76), 4010].map((v) => Math.round(v + (r() - 0.5) * 40));
  const cal = calibrate({ sweep: sweep(69, 4010, 0.076), held });
  assert.ok(Math.abs(cal.k - 0.076) < 0.01, `k ${cal.k}`);
  const mid = cal.mid.split(" ").map(Number);
  [3278, 3732, 3913].forEach((want, i) => assert.ok(Math.abs(mid[i] - want) < 40, `point ${i}: ${mid[i]} for ${want}`));
  assert.ok(Math.abs(cal.min - 110) <= 20 && Math.abs(cal.max - 3970) <= 20, `${cal.min} ${cal.max}`);
  assert.equal(cal.curve, "Linear");
  // And with them the quarters send about a quarter
  const s = settingsOf(cells({ Min_ADC: cal.min, Max_ADC: cal.max, Middle_Points: cal.mid }));
  [0.25, 0.5, 0.75].forEach((x) => assert.ok(Math.abs(toMidi(s, taper(69, 4010, 0.076, x)) - 127 * x) < 6));
});

test("a linear pedal gets no middle points", () => {
  const cal = calibrate({ sweep: sweep(120, 3950, 1), held: [120, 1080, 2040, 2990, 3950] });
  assert.equal(cal.mid, "");
  assert.ok(fitTaper(120, 3950, [[0.5, 2035]]).k > 0.9);
});

test("a pedal reading higher at the heel is inverted", () => {
  const cal = calibrate({ sweep: sweep(3950, 120, 1), held: [3950, 2990, 2040, 1080, 120] });
  assert.equal(cal.invert, true);
  assert.ok(cal.min < cal.max);
});

test("the check after writing counts values and flags jumps", () => {
  const c = checkValues([0, 0, 12, 21, 25, 73, 100, 127]);
  assert.equal(c.distinct, 7);
  assert.deepEqual(c.jumps, [[25, 73], [73, 100], [100, 127]]);
});
