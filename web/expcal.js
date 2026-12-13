// Expression pedal calibration in the browser: what a reading sends with a
// pedal's settings (firmware/Core/Src/expression.c, adc_to_midi and
// scale_output), what a sweep says about the pedal (python/lib/pedalCheck.py),
// and new settings from a sweep and held positions, fitted to the taper of a
// pot read under load (expression-calibration.md).

export const FULL = 4095;
export const DEFAULT_MIN = 80;     // EXP_DEFAULT_MIN / EXP_DEFAULT_MAX
export const DEFAULT_MAX = 3900;
export const POINTS = 3;           // the middle points at ¼ ½ ¾

const int = (v, d) => { const n = parseInt(String(v ?? "").trim(), 10); return Number.isNaN(n) ? d : n; };

// "3278 3732 3913" as three numbers, or null when empty or not three
export function parsePoints(text) {
  const parts = String(text ?? "").trim().split(/[\s,;]+/).filter(Boolean).map(Number);
  return parts.length === POINTS && parts.every((n) => Number.isInteger(n)) ? parts : null;
}

// A pedal's settings as the firmware reads them (load_calibration): an
// Expression_Settings row's cells by column name
export function settingsOf(get) {
  let min = int(get("Min_ADC"), DEFAULT_MIN), max = int(get("Max_ADC"), DEFAULT_MAX);
  if (min > FULL || max > FULL || min < 0 || min + 100 > max) { min = DEFAULT_MIN; max = DEFAULT_MAX; }
  // Middle points count only when they rise from the heel's to the toe's
  let mid = parsePoints(get("Middle_Points"));
  if (mid && ![min, ...mid, max].every((v, i, a) => i === 0 || v > a[i - 1])) mid = null;
  const curve = ["Linear", "Log", "Exp"].find((c) => c.toLowerCase() === String(get("Curve") || "").trim().toLowerCase()) || "Linear";
  const invert = /^y/i.test(String(get("Invert") || "").trim());
  let outMin = int(get("Out_Min"), 0), outMax = int(get("Out_Max"), 127);
  // On Tempo the range is in BPM, 30 + 2 x the stored value (tempo_range_byte)
  if (/^tempo$/i.test(String(get("Output") || "").trim())) {
    const byte = (bpm) => Math.floor((Math.max(30, Math.min(284, bpm)) - 29) / 2);
    outMin = byte(outMin); outMax = byte(outMax);
  }
  if (outMin < 0 || outMin > 127) outMin = 0;
  if (outMax < 0 || outMax > 127) outMax = 127;
  if (outMin === 0 && outMax === 0) outMax = 127;
  return { min, max, mid, curve, invert, outMin, outMax };
}

// How far through the calibrated travel a reading is, 0..full (travel())
function travel(c, sample, full) {
  let lo = c.min, hi = c.max, base = 0, step = full;
  if (c.mid) {
    step = Math.floor(full / 4);
    let k = 0;
    while (k < POINTS && sample >= c.mid[k]) lo = c.mid[k++];
    if (k < POINTS) hi = c.mid[k];
    base = k * step;
  }
  return base + Math.floor(((sample - lo) * step) / (hi - lo));
}

// The 7-bit value a raw reading sends, before the output range (adc_to_midi)
export function positionOf(c, sample) {
  if (sample <= c.min) return c.invert ? 127 : 0;
  if (sample >= c.max) return c.invert ? 0 : 127;
  let n = travel(c, sample, 1024);
  if (c.invert) n = 1024 - n;
  let v;
  if (c.curve === "Exp") v = Math.floor((n * n * 127) / (1024 * 1024));
  else if (c.curve === "Log") { const m = 1024 - n; v = 127 - Math.floor((m * m * 127) / (1024 * 1024)); }
  else v = Math.floor((n * 127) / 1024);
  return Math.min(127, v);
}

// Into the output range, hi below lo turning it round (scale_output)
export function scaleOutput(v, lo, hi) {
  if (lo === 0 && hi === 127) return v;
  let num = v * (hi - lo);
  num += num >= 0 ? 63 : -63;
  return lo + Math.trunc(num / 127);
}

// The CC value a raw reading sends with these settings
export function toMidi(c, sample) {
  return scaleOutput(positionOf(c, sample), c.outMin, c.outMax);
}

// --- What a sweep says (python/lib/pedalCheck.py, check) ----------------------------
const NOISE = 12, STUCK = 200, LOW_END = 150, TOP_END = FULL - 150, NARROW = Math.floor((FULL * 35) / 100);
const JUMP = 40, MIN_MOVING = 30, TAPER = 2.5;

export function moving(samples) {
  return samples.slice(1).filter((b, i) => Math.abs(b - samples[i]) > NOISE);
}

function gap(samples, lo, hi) {
  const seen = [...new Set(samples)].sort((a, b) => a - b);
  let best = null;
  for (let i = 1; i < seen.length; i++) if (!best || seen[i] - seen[i - 1] > best[1] - best[0]) best = [seen[i - 1], seen[i]];
  if (!best || 100 * (best[1] - best[0]) < JUMP * (hi - lo)) return null;
  const [a, b] = best;
  let crossings = 0;
  for (let i = 1; i < samples.length; i++) if (Math.min(samples[i - 1], samples[i]) <= a && Math.max(samples[i - 1], samples[i]) >= b) crossings++;
  return crossings >= 2 ? [a, b] : null;
}

// {ok, fatal, taper, warnings}: warnings in plain words, the worst first;
// fatal when the sweep cannot calibrate anything
export function checkSweep(samples) {
  if (!samples.length) return { fatal: true, warnings: ["No reading came from the pedal: connect it and try again."] };
  const lo = Math.min(...samples), hi = Math.max(...samples), span = hi - lo;
  if (span < STUCK) {
    if (hi < LOW_END) return { fatal: true, warnings: ["The jack reads nothing. Check that the pedal is plugged in with a stereo (TRS) cable: a guitar (TS) cable, or a pedal wired with tip and ring the other way round, reads as an empty jack."] };
    if (lo > TOP_END) return { fatal: true, warnings: ["The jack stays at the top whatever the pedal does. Its wiring does not match: set the pedal's polarity switch the other way, if it has one, or check the cable is stereo (TRS)."] };
    return { fatal: true, warnings: [`The pedal only moved ${span} counts. Move it over its full range and try again.`] };
  }
  const warnings = [];
  let taper = "linear";
  const g = gap(samples, lo, hi);
  if (g) {
    warnings.push(`The pedal jumps from ${Math.floor((100 * (g[0] - lo)) / span)} % to ${Math.floor((100 * (g[1] - lo)) / span)} % of its travel without passing in between. If you swept it slowly, its wiring does not match the jack: set the pedal's polarity switch the other way (TRS / tip-ring), if it has one. A sweep that is too quick does the same: try again, slower.`);
    taper = "jump";
  }
  if (span < NARROW) warnings.push(`The pedal uses only ${Math.floor((100 * span) / FULL)} % of the jack's range. It works after calibrating, in coarser steps; if it has a minimum knob or a polarity switch, check how they are set.`);
  if (!g) {
    const m = moving(samples);
    if (m.length >= MIN_MOVING) {
      const low = m.filter((v) => v < lo + span / 4).length, high = m.filter((v) => v > hi - span / 4).length;
      if (low >= TAPER * Math.max(high, 1)) { taper = "log"; warnings.push("Most of the travel sends low values: the pedal's pot looks logarithmic (audio taper). The middle points below even it out."); }
      else if (high >= TAPER * Math.max(low, 1)) { taper = "reverse log"; warnings.push("Most of the travel sends high values: the pedal's pot looks reverse logarithmic. The middle points below even it out."); }
    }
  }
  return { fatal: false, taper, lo, hi, warnings };
}

// --- Fitting --------------------------------------------------------------------
export const median = (values) => {
  const s = [...values].sort((a, b) => a - b);
  if (!s.length) return NaN;
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
};

// The quantile q of a list, by linear interpolation
export function quantile(values, q) {
  const s = [...values].sort((a, b) => a - b);
  if (!s.length) return NaN;
  const at = q * (s.length - 1), i = Math.floor(at);
  return i + 1 < s.length ? s[i] + (s[i + 1] - s[i]) * (at - i) : s[i];
}

// The readings of a sweep that stand for its travel: at one speed, the share
// of the time below a reading is how far along it is. The pedal resting at
// an end (within 2 % of it, hardly moving) is not travel, and is left out.
export function sweepTravel(samples, a, b) {
  const edge = 0.02 * (b - a);
  return samples.filter((v, i) => {
    const atEnd = v <= a + edge || v >= b - edge;
    if (!atEnd) return true;
    const prev = i > 0 ? samples[i - 1] : v, next = i + 1 < samples.length ? samples[i + 1] : v;
    return Math.abs(v - prev) > NOISE || Math.abs(next - v) > NOISE;
  });
}

// A pot read under load: the reading at x (0 heel .. 1 toe) for a shape k;
// k = 1 is a straight line, k < 1 rises early, k > 1 late
export const taper = (heel, toe, k, x) => heel + ((toe - heel) * x) / (x + k * (1 - x));

// The k that fits points [[x, reading], ...] best, least squares: a golden
// section search over log k. {k, rms}
export function fitTaper(heel, toe, points) {
  const cost = (lk) => points.reduce((s, [x, r]) => s + (r - taper(heel, toe, Math.exp(lk), x)) ** 2, 0);
  let a = Math.log(0.002), b = Math.log(500);
  const g = (Math.sqrt(5) - 1) / 2;
  let c = b - g * (b - a), d = a + g * (b - a);
  for (let i = 0; i < 120; i++) {
    if (cost(c) < cost(d)) b = d; else a = c;
    c = b - g * (b - a);
    d = a + g * (b - a);
  }
  const lk = (a + b) / 2;
  return { k: Math.exp(lk), rms: Math.sqrt(cost(lk) / Math.max(points.length, 1)) };
}

/*
 * New settings for a pedal from what was measured: sweep, the readings of a
 * sweep (heel to toe and back, at about one speed); held, the medians at
 * heel, ¼, ½, ¾ and toe, any of them null when not taken.
 * {min, max, mid ("" for none), curve, invert, k, rms, heel, toe, linear, points}
 */
export function calibrate({ sweep = [], held = [null, null, null, null, null] } = {}) {
  const lo = sweep.length ? Math.min(...sweep) : NaN, hi = sweep.length ? Math.max(...sweep) : NaN;
  let heel = held[0] ?? NaN, toe = held[4] ?? NaN;
  // A pedal reading higher at the heel than at the toe is turned round by Invert
  const invert = Number.isFinite(heel) && Number.isFinite(toe) ? heel > toe : false;
  if (!Number.isFinite(heel)) heel = invert ? hi : lo;
  if (!Number.isFinite(toe)) toe = invert ? lo : hi;
  // The ends reached in the sweep count too: past the held ones is still the end
  if (sweep.length) { heel = invert ? Math.max(heel, hi) : Math.min(heel, lo); toe = invert ? Math.min(toe, lo) : Math.max(toe, hi); }
  if (!Number.isFinite(heel) || !Number.isFinite(toe) || Math.abs(toe - heel) < STUCK) throw new Error("the pedal did not move enough to calibrate it");
  // Worked on as rising from heel to toe; an inverted pedal's x runs the other way
  const a = Math.min(heel, toe), b = Math.max(heel, toe);
  const pos = (x) => (invert ? 1 - x : x);
  const points = [];
  [0.25, 0.5, 0.75].forEach((x, i) => { if (Number.isFinite(held[i + 1])) points.push([pos(x), held[i + 1], "held"]); });
  const m = sweepTravel(sweep, a, b);
  if (m.length >= MIN_MOVING) [0.25, 0.5, 0.75].forEach((x) => points.push([x, quantile(m, x), "sweep"]));
  const fit = points.length ? fitTaper(a, b, points) : { k: 1, rms: 0 };
  const span = b - a, margin = Math.max(8, Math.round(span * 0.01));
  const min = Math.ceil((a + margin) / 10) * 10, max = Math.floor((b - margin) / 10) * 10;
  let mid = [0.25, 0.5, 0.75].map((x) => Math.round(taper(a, b, fit.k, x)));
  // Close to a straight line: no middle points, Linear is as good
  const linear = Math.abs(Math.log(fit.k)) < Math.log(1.15) || mid.every((v, i) => Math.abs(v - (a + span * (i + 1) / 4)) < 0.03 * span);
  if (!linear) {
    // Rising, inside the ends, as the tools require
    mid = mid.map((v) => Math.min(max - 3, Math.max(min + 3, v)));
    for (let i = 1; i < mid.length; i++) if (mid[i] <= mid[i - 1]) mid[i] = mid[i - 1] + 1;
  }
  return { min, max, mid: linear ? "" : mid.join(" "), curve: "Linear", invert, k: fit.k, rms: fit.rms, heel, toe, linear, points };
}

// What a check sweep's CC values say: {distinct, sequence, jumps}; the values
// in the order they came, repeats dropped, and the steps wider than jump
export function checkValues(values, jump = 20) {
  const sequence = values.filter((v, i) => i === 0 || v !== values[i - 1]);
  const jumps = [];
  for (let i = 1; i < sequence.length; i++) if (Math.abs(sequence[i] - sequence[i - 1]) > jump) jumps.push([sequence[i - 1], sequence[i]]);
  return { distinct: new Set(values).size, sequence, jumps, lo: Math.min(...values), hi: Math.max(...values) };
}
