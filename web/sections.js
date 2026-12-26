// The configuration's sections as the editors use them: {name: {columns, rows}},
// the rows as the CSV has them. Looking at an editor must change nothing, or
// undo and redo count it as a change (#210): a section or a row that is not
// there is made on the side, and goes in once something is written in it.

export const int = (v) => { const n = parseInt(String(v).trim(), 10); return Number.isNaN(n) ? null : n; };

export function col(sec, name) {
  let i = sec.columns.indexOf(name);
  if (i < 0) {
    sec.columns.push(name);
    sec.rows.forEach((r) => r.push(""));
    i = sec.columns.length - 1;
  }
  return i;
}

export function cell(sec, row, name) {
  const i = sec.columns.indexOf(name);
  return i < 0 || !row ? "" : row[i] ?? "";
}

// Write a cell; false when it held that already
export function writeCell(sec, row, name, value) {
  if (cell(sec, row, name) === value) return false;
  if (row.attach) row.attach();
  row[col(sec, name)] = value;
  return true;
}

// The sections on the side, for each configuration
const waiting = new WeakMap();

// A section, or an empty one on the side while the configuration has none
export function sectionLater(config, name, columns) {
  if (config[name]) return config[name];
  if (!waiting.has(config)) waiting.set(config, {});
  return waiting.get(config)[name] ??= { columns: [...columns], rows: [] };
}

// After a change: the sections on the side with something in them go in
export function takeIn(config) {
  const aside = waiting.get(config) || {};
  for (const [name, sec] of Object.entries(aside)) {
    if (!sec.rows.length) continue;
    config[name] ??= sec;
    delete aside[name];
  }
}

const same = (a, b) => (int(a) !== null && int(b) !== null ? int(a) === int(b) : String(a).trim().toUpperCase() === String(b).trim().toUpperCase());

// {sec, row} of the row whose key columns hold keys, or null
export function findRow(sec, keys) {
  if (!sec) return null;
  const at = Object.entries(keys).map(([k, v]) => [sec.columns.indexOf(k), v]);
  const row = sec.rows.find((r) => at.every(([i, v]) => i >= 0 && same(r[i], v)));
  return row ? { sec, row } : null;
}

// The same, with a row on the side when there is none
export function rowLater(config, name, keys, columns) {
  const sec = sectionLater(config, name, [...Object.keys(keys), ...columns]);
  const found = findRow(sec, keys);
  if (found) return found;
  const row = sec.columns.map((c) => (c in keys ? String(keys[c]) : ""));
  row.attach = () => {
    delete row.attach;
    Object.entries(keys).forEach(([k, v]) => { row[col(sec, k)] = String(v); });
    while (row.length < sec.columns.length) row.push("");
    sec.rows.push(row);
  };
  return { sec, row };
}

// A section numbered 0, 1… in keyCol, with `count` rows: those missing are on
// the side, and go in together
export function rowsLater(config, name, keyCol, count, columns) {
  const sec = sectionLater(config, name, [keyCol, ...columns]);
  const more = [];
  for (let i = sec.rows.length; i < count; i++) {
    const row = sec.columns.map((c) => (c === keyCol ? String(i) : ""));
    row.attach = () => {
      for (const r of more) {
        delete r.attach;
        while (r.length < sec.columns.length) r.push("");
        sec.rows.push(r);
      }
    };
    more.push(row);
  }
  return { sec, rows: [...sec.rows, ...more] };
}

// Whether a bank's name, as the configuration has it, is the one the pedal
// says: it holds four characters, with no accents. Four are all there is to
// compare, so "Clean Lead" is also the CLEA of a pedal with "Clean Rhythm";
// asking for more would lose every long name. `display` is Tools.shown
export function isNamed(name, onPedal, display) {
  return display(name, 4).trim().toUpperCase() === onPedal.trim().toUpperCase();
}
