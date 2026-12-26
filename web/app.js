// The web configurator: edit a configuration, read and write the pedal's
// slots, watch and play the pedal, and update its firmware. The editors are
// built from python/lib/configSchema.py, packing is python/lib (see py.js).

import { Tools } from "./py.js";
import { Pedal, Timeout, SWITCHES, LED_LEVELS, SCREEN_WIDTH, SCREEN_HEIGHT, versionAtLeast, versionBehind, isIOS, noWebMidi, SelfTestTally, selfTestLeds, TEXT_PLACE, TEXT_KEEP } from "./pedal.js";
import { FULL, settingsOf, toMidi, checkSweep, calibrate, checkValues, median, taper } from "./expcal.js";
import { loadImage, flash, Dfu, DFU_FILTER, UpdateError } from "./dfu.js";
import { Simulator } from "./sim.js";
import { shareLink, linkedCsv } from "./share.js";
import { History, IndexedStore, KEEP, fileName } from "./history.js";
import { Undo } from "./undo.js";
import * as setlist from "./setlist.js";
import { footswitch, letGo } from "./footswitch.js";
import { int, col, cell, writeCell, findRow, sectionLater, takeIn, rowLater as makeRowLater, rowsLater, isNamed } from "./sections.js";

const slotHistory = new History(new IndexedStore());

const $ = (sel, root = document) => root.querySelector(sel);

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "value") el.value = v;
    else if (k === "checked") el.checked = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) el.append(c.nodeType ? c : String(c));
  return el;
}

const state = {
  tools: null,
  schema: null,
  config: null,        // sections: {name: {columns, rows}}
  fileName: "",
  dirty: false,
  clean: null,         // the configuration as last opened, saved or written, as undo keeps it
  edits: 0,            // counts the changes, so a write knows if more came while it ran
  onPedal: null,       // a slot as last read or written (#207): {slot, simulated, held}
  notOnPedal: null,    // what the configuration changes from it: lines, null when not known
  bank: 0,
  button: "1",
  press: "Short",
  openCommand: null,   // on a narrow screen, the command being edited: "Short 0 1 A"
  tab: "banks",
  pedal: null,
  version: "",
  slots: null,         // {target, active, valid}
  midiAccess: null,
  sim: null,           // the simulated pedal (sim.js), once started
  simulated: false,    // state.pedal is the simulated one
  monitor: [],         // what the pedal sent, newest last: {port, msg}
  showClock: false,
  dfuPayload: null,
  dfuName: "",
  busy: false,
  deviceChosen: {},    // {channel: device} picked from the dictionary in this session
  communityUsed: [],   // the community devices picked in this session, for the menus
  toolsError: "",      // why the configurator's Python did not load
  expHeld: [null, null],   // what Live holds each expression pedal at, null: let go
  expPedal: null,      // the pedal expHeld is about
  updateStuck: false,  // the last update failed with the pedal in its update mode
  newest: null,        // the latest release's firmware, beside the page: { version, file } (#215)
  newestOffered: false,
  stageList: 0,        // the setlist the Stage view follows, 0: as the pedal goes
};

// --- Messages -----------------------------------------------------------------
// An error stays until closed, read or not; the rest go after a few seconds
// or until the next message: what it said is over by then
function toast(text, kind = "info") {
  const error = kind === "error";
  dropErrors();
  const el = h("div", { class: `toast ${kind}`, role: error ? "alert" : null }, h("span", {}, text),
    error ? h("button", { class: "close", "aria-label": "Close", onclick: () => el.remove() }, "×") : null);
  $("#toasts").append(el);
  if (!error) setTimeout(() => el.remove(), 4500);
}

function dropErrors() {
  for (const el of document.querySelectorAll("#toasts .error")) el.remove();
}

// What went wrong and what to do about it, there until closed: for the
// messages too long to read in a toast
function notice(title, ...body) {
  const box = $("#notice");
  box.className = "notice";
  box.replaceChildren(h("strong", {}, title), ...body.map((b) => (typeof b === "string" ? h("p", {}, b) : b)),
    h("button", { class: "close", "aria-label": "Close", onclick: () => { box.hidden = true; } }, "×"));
  box.hidden = false;
}

function setBusy(text, done = null, total = null) {
  const bar = $("#busy");
  if (text === null) {
    bar.hidden = true;
    state.busy = false;
    renderToolbar();
    return;
  }
  state.busy = true;
  bar.hidden = false;
  $("#busy-text").textContent = text;
  const p = $("#busy-progress");
  if (total) { p.max = total; p.value = done; p.hidden = false; } else p.hidden = true;
  renderToolbar();
}

function download(name, text, type = "text/csv") {
  // On iOS a download may go nowhere in an app's browser: the share sheet saves to Files
  if (isIOS() && navigator.share && navigator.canShare) {
    const file = new File([text], name, { type });
    if (navigator.canShare({ files: [file] })) {
      navigator.share({ files: [file] }).catch(() => {});
      return;
    }
  }
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = h("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Where the focus is, as the child positions down from body, so it can go back
// to the same place once that part of the page is drawn again
function focusPath() {
  const path = [];
  for (let el = document.activeElement; el && el !== document.body; el = el.parentElement) {
    if (!el.parentElement) return null;
    path.unshift([...el.parentElement.children].indexOf(el));
  }
  return path.length ? path : null;
}

function keepingFocus(draw) {
  const path = focusPath();
  draw();
  if (!path || (document.activeElement && document.activeElement !== document.body)) return;
  let el = document.body;
  for (const i of path) { if (!el.children[i]) break; el = el.children[i]; }
  const focusable = "button, input, select, textarea, summary, a[href]";
  const target = el.matches(focusable) ? el : el.querySelector(focusable);
  if (target) target.focus();
}

// The lists that scroll on their own, left where they were once drawn again,
// or with what is chosen in them in the middle when that would be out of sight
const SCROLLERS = [".bank-list", ".pages"];

function keepingScroll(draw) {
  const were = SCROLLERS.map((s) => { const el = $(s); return el && [el.scrollLeft, el.scrollTop]; });
  draw();
  SCROLLERS.forEach((s, i) => {
    const el = $(s);
    if (!el) return;
    if (were[i]) [el.scrollLeft, el.scrollTop] = were[i];
    const chosen = el.querySelector(".active");
    if (!chosen) return;
    const box = el.getBoundingClientRect(), at = chosen.getBoundingClientRect();
    if (at.left < box.left || at.right > box.right) el.scrollLeft += (at.left + at.right - box.left - box.right) / 2;
    if (at.top < box.top || at.bottom > box.bottom) el.scrollTop += (at.top + at.bottom - box.top - box.bottom) / 2;
  });
}

// The list of banks turns into a row on a narrow page, as on turning a phone
matchMedia("(max-width: 760px)").addEventListener("change", () => keepingScroll(() => {}));

// A name for a field's control where no label holds it
function named(ctl, name) {
  const el = ctl.matches("input, select") ? ctl : ctl.querySelector(":scope > input, :scope > select");
  if (el) el.setAttribute("aria-label", name);
  return ctl;
}

function infoDialog(title, body) {
  return new Promise((resolve) => {
    const dlg = h("dialog", { class: "dialog" },
      h("h3", {}, title),
      ...(Array.isArray(body) ? body : [body]).map((p) => (p.nodeType ? p : h("p", {}, p))),
      h("div", { class: "dialog-buttons" }, h("button", { class: "primary", onclick: () => dlg.close() }, "Close")));
    dlg.addEventListener("close", () => { dlg.remove(); resolve(); });
    document.body.append(dlg);
    dlg.showModal();
  });
}

// check, when given, says whether the dialog can go on; while it cannot, it stays open
function confirmDialog(title, body, ok = "Continue", check = null) {
  return new Promise((resolve) => {
    const dlg = h("dialog", { class: "dialog" },
      h("h3", {}, title),
      ...(Array.isArray(body) ? body : [body]).map((p) => (p.nodeType ? p : h("p", {}, p))),
      h("div", { class: "dialog-buttons" },
        h("button", { onclick: () => { dlg.close(); resolve(false); } }, "Cancel"),
        h("button", { class: "primary", onclick: () => { if (check && !check()) return; dlg.close(); resolve(true); } }, ok)));
    dlg.addEventListener("close", () => { dlg.remove(); resolve(false); });
    document.body.append(dlg);
    dlg.showModal();
  });
}

// --- The configuration ----------------------------------------------------------
const section = (name) => state.config && state.config[name];
const yes = (v) => /^y/i.test(String(v || "").trim());

function setCell(sec, row, name, value) {
  if (writeCell(sec, row, name, value)) changed();
}

function commandColumns() {
  return state.schema.slots.flatMap((s) => state.schema.cmdFields.map((f) => `${s}_${f}`));
}

// {sec, row} of the row of a section whose key columns hold keys, or null
const rowOf = (name, keys) => findRow(section(name), keys);

// The same, with a row to write in when there is none (sections.js): looking
// at a button adds nothing
const rowLater = (name, keys) => makeRowLater(state.config, name, keys, commandColumns());

function globalValue(label) {
  const sec = section("Global_Settings");
  const row = sec && sec.rows.find((r) => r[0] === label);
  return row ? row[1] : "";
}

function configName() {
  return globalValue("ConfigName").trim() || "configuration";
}

let checkTimer = null;
const undo = new Undo();
const snapshot = () => JSON.stringify(state.config);

// What one action changes is one step: the steps of an action are noted
// together once it is done
let noting = null;
function noteChange() {
  clearTimeout(noting);
  noting = null;
  if (state.config) undo.note(snapshot());
}

function changed() {
  if (!noting) noting = setTimeout(() => { noteChange(); renderToolbar(); });
  takeIn(state.config);
  state.dirty = true;
  state.edits++;
  afterChange();
}

function afterChange() {
  renderToolbar();
  clearTimeout(checkTimer);
  checkTimer = setTimeout(() => { recount(); buttonSays(); }, 350);
}

// What the pedal holds (#207): the slot last read or written, kept as it
// packs, and the changes on screen since, as a write would list them
function pedalHolds(slot, config = state.config) {
  try {
    state.onPedal = { slot, simulated: state.simulated, held: state.tools.onPedal(config) };
  } catch (e) {
    state.onPedal = null;
  }
  recount();
}

// Checks the configuration as well: both pack it, so it is packed once
function recount() {
  if (state.config && state.tools) {
    let r;
    try {
      r = state.tools.changesSince(state.onPedal ? state.onPedal.held : "", state.config);
    } catch (e) {
      r = { problem: e.message, changes: null };
    }
    showProblem(r.problem);
    if (r.changes) state.notOnPedal = r.changes;     // one that does not pack keeps the last count
  }
  if (!state.onPedal || !state.config) state.notOnPedal = null;
  drawPedalState();
}

function drawPedalState() {
  const btn = $("#pedal-state");
  const held = state.onPedal && state.onPedal.simulated === state.simulated ? state.onPedal : null;
  const lines = held && state.config ? state.notOnPedal : null;
  btn.hidden = !lines || !lines.length;
  if (btn.hidden) return;
  const n = lines.length;
  btn.textContent = `${n} change${n === 1 ? "" : "s"} not on the ${state.simulated ? "simulated pedal" : "pedal"}`;
  btn.title = `Since slot ${held.slot + 1} was read or written. Click for the list`;
}

async function showNotOnPedal() {
  const held = state.onPedal;
  const lines = state.notOnPedal;
  if (!held || !lines || !lines.length) return;
  const n = lines.length;
  const body = [
    h("p", { class: "hint" }, `Slot ${held.slot + 1} holds the configuration as it was last read or written. Writing it again changes ${n === 1 ? "this" : `these ${n} things`}:`),
    h("ul", { class: "changes" }, lines.map((l) => h("li", {}, l)))];
  if (!state.pedal) {
    body.push(h("p", { class: "hint" }, "Connect the pedal to write them."));
    await infoDialog("Not on the pedal yet", body);
    return;
  }
  if (await confirmDialog("Not on the pedal yet", body, "Write to pedal…")) writeToPedal(held.slot);
}

// What the button in the editor does, in one sentence, said again after a change
const PRESS_SECTIONS = { Short: "Button_Settings", Long: "LongPress_Settings", Double: "DoublePress_Settings" };
// The names lib/buttonWords.py says things by
function wordsContext() {
  const rows = (name) => (section(name) || { rows: [] });
  const names = rows("Preset_Names"), banks = rows("Bank_Naming");
  return {
    devices: deviceMap(),
    global_channel: globalValue("Global_Channel"),
    presets: Object.fromEntries(names.rows.map((x) => [cell(names, x, "Program"), cell(names, x, "Name")])),
    banks: Object.fromEntries(banks.rows.map((x) => [cell(banks, x, "Bank_Number"), [cell(banks, x, "Bank_Name_Large"), cell(banks, x, "Bank_Info_Small")]])),
  };
}

const rowCells = (sec, row) => Object.fromEntries(sec.columns.map((c, i) => [c, row[i] ?? ""]));

function buttonSays() {
  if (!state.tools || !state.config) return;
  const context = wordsContext();
  const empty = { Short: "Pressed, it does nothing yet.", Long: "Held, it does nothing yet: a list when held is optional.", Double: "Pressed twice, it does nothing yet: a list for two presses is optional." };
  // A global button is the same button of another bank, whatever is written in it
  const own = rowOf("Button_Settings", { Bank_Number: state.bank, Button_Identifier: state.button });
  const shared = own && yes(cell(own.sec, own.row, "Global")) ? int(globalValue("Global_Bank")) : null;
  const bank = shared ?? state.bank;
  document.querySelectorAll(".editor .says[data-press]").forEach((p) => {
    const press = p.dataset.press;
    const r = rowOf(PRESS_SECTIONS[press], { Bank_Number: bank, Button_Identifier: state.button });
    let text = "";
    if (r) {
      try {
        text = state.tools.buttonWords(rowCells(r.sec, r.row), press, context);
      } catch (e) { /* a half-typed command says nothing yet */ }
    }
    p.textContent = (bank === state.bank ? "" : `Global: it is button ${state.button} of bank ${bank}. `) + (text || empty[press]);
    p.classList.toggle("empty", !text);
  });
}

function checkConfig() {
  if (!state.config) return "";
  return showProblem(state.tools.check(state.config));
}

function showProblem(problem) {
  const box = $("#problem");
  box.hidden = !problem;
  box.textContent = problem ? `Needs fixing before it can be saved or written: ${problem}` : "";
  return problem;
}

function setConfig(sections, fileName) {
  dropErrors();
  state.config = sections;
  state.fileName = fileName;
  clearTimeout(noting);
  noting = null;
  undo.reset(snapshot());
  state.clean = undo.current;
  state.dirty = false;
  state.bank = 0;
  state.button = "1";
  state.press = "Short";
  state.deviceChosen = {};
  if (state.tab === "welcome") state.tab = "banks";
  render();
  recount();
}

// Undo and redo (#210): the configuration goes back, and the editors show it
// where they were
function undoRedo(back) {
  if (!state.config || state.busy) return;
  const active = document.activeElement;
  if (active && active.matches("input, select, textarea")) active.blur();     // a field being typed in counts first
  noteChange();
  const snap = back ? undo.undo() : undo.redo();
  if (snap === null) return;
  state.config = JSON.parse(snap);
  state.dirty = snap !== state.clean;
  state.edits++;
  render();
  afterChange();
}

async function confirmDiscard() {
  if (!state.dirty) return true;
  return confirmDialog("Discard the changes?", "The configuration open has changes that were not saved or written to the pedal.", "Discard");
}

// --- Fields ------------------------------------------------------------------
// One editor for a field spec (see configSchema.py). get() gives the stored
// text, set(text) stores one.
function fieldControl(spec, get, set) {
  const v = get();
  switch (spec.kind) {
    case "int": {
      const input = h("input", { type: "number", min: spec.lo, max: spec.hi, value: v, class: "num" });
      input.addEventListener("change", () => {
        let t = input.value.trim();
        if (t !== "") {
          const n = Math.max(spec.lo, Math.min(spec.hi, parseInt(t, 10)));
          t = Number.isNaN(n) ? "" : String(n);
          input.value = t;
        }
        set(t);
      });
      return input;
    }
    case "choice": {
      const shown = spec.options.includes(v) ? v : (v === "" && spec.blank !== undefined ? spec.blank : spec.options.find((o) => o.toLowerCase() === String(v).toLowerCase()) ?? spec.options[0]);
      const sel = h("select", {}, spec.options.map((o) => h("option", { value: o }, o === "" ? "—" : o)));
      sel.value = shown;
      sel.addEventListener("change", () => set(sel.value === spec.blank ? "" : sel.value));
      return sel;
    }
    case "check": {
      const box = h("input", { type: "checkbox", checked: yes(v) });
      box.addEventListener("change", () => set(box.checked ? "Y" : (spec.off !== undefined ? spec.off : "N")));
      return box;
    }
    case "combo": {
      const id = `list-${Math.random().toString(36).slice(2)}`;
      const input = h("input", { list: id, value: v, class: "short" });
      input.addEventListener("change", () => set(input.value.trim()));
      return h("span", {}, input, h("datalist", { id }, spec.options.map((o) => h("option", { value: o }))));
    }
    case "modifiers": {
      const mask = int(v) || 0;
      return h("span", { class: "inline" }, spec.options.map(([name, bit]) => {
        const box = h("input", { type: "checkbox", checked: Boolean(mask & bit) });
        box.addEventListener("change", () => {
          const m = int(get()) || 0;
          set(String(box.checked ? m | bit : m & ~bit));
        });
        return h("label", { class: "check" }, box, name);
      }));
    }
    case "scene": {
      const text = String(v);
      const names = { "+": "On", "-": "Off" };
      const code = { On: "+", Off: "-" };
      return h("span", { class: "inline" }, spec.options.map((b, i) => {
        const sel = h("select", {}, ["-", "On", "Off"].map((o) => h("option", { value: o }, o)));
        sel.value = names[text[i]] || "-";
        sel.addEventListener("change", () => {
          const cur = String(get()).padEnd(8, ".").split("");
          cur[i] = code[sel.value] || ".";
          set(cur.join(""));
        });
        return h("label", { class: "scene" }, b, sel);
      }));
    }
    case "button_mode": {
      // Button's KeyMode: an action, then the list when not the short one
      const words = String(v).trim().split(/\s+/).filter(Boolean);
      let list = spec.lists[0];
      if (words.length && spec.lists.slice(1).includes(words[words.length - 1])) list = words.pop();
      const action = spec.actions.includes(words.join(" ")) ? words.join(" ") : spec.actions[0];
      const lsel = h("select", { "aria-label": `${spec.label || "Mode"}: list` }, spec.lists.map((o) => h("option", { value: o }, o)));
      const asel = h("select", { "aria-label": `${spec.label || "Mode"}: action` }, spec.actions.map((o) => h("option", { value: o }, o)));
      lsel.value = list;
      asel.value = action;
      const store = () => {
        const mode = asel.value + (lsel.value === spec.lists[0] ? "" : ` ${lsel.value}`);
        set(mode === spec.actions[0] ? "" : mode);
      };
      lsel.addEventListener("change", store);
      asel.addEventListener("change", store);
      return h("span", { class: "inline" }, lsel, asel);
    }
    default: {
      const input = h("input", { value: v, maxlength: spec.max || 64, class: spec.max && spec.max <= 8 ? "short" : "" });
      input.addEventListener("change", () => {
        const t = spec.display ? state.tools.shown(input.value, spec.max || 64) : input.value;
        input.value = t;
        set(t);
      });
      return input;
    }
  }
}

function labelled(label, control, hint) {
  return h("label", { class: "field" }, h("span", { class: "field-label" }, label), control, hint ? h("span", { class: "hint" }, hint) : null);
}

// --- Command lists -----------------------------------------------------------
// On a narrow screen every command but the one being edited is folded to a
// line saying what it does (#258); a wide one shows them all
const narrow = matchMedia("(max-width: 760px)");
narrow.addEventListener("change", drawCommandLists);
const listDraws = new WeakMap();   // a list's element: what draws it again
function drawCommandLists() {
  document.querySelectorAll(".commands").forEach((el) => listDraws.get(el)?.());
}

// Opens a command, or folds it with null, keeping the row tapped where it is:
// the one folded above it would move it from under the finger
function openCommand(id, row) {
  const wrap = row.parentElement;
  const at = [...wrap.children].indexOf(row);
  const top = row.getBoundingClientRect().top;
  state.openCommand = id;
  drawCommandLists();
  const now = wrap.children[at];
  (now.matches("button") ? now : now.querySelector("button.slot")).focus({ preventScroll: true });
  window.scrollBy({ top: now.getBoundingClientRect().top - top, behavior: "instant" });
}

// The ten commands A-J of a row, each its type and the fields that type shows.
// `id` names the list, so a command stays open when the page is drawn again;
// `button`: a switch sends it, so what it does has a release
function commandList(id, sec, row, types, { three = true, button = true } = {}) {
  const { slots } = state.schema;
  const wrap = h("div", { class: "commands" });
  let folded = [];    // [slot, the element its line is in]
  const say = () => {
    if (!folded.length) return;
    let lines = [];
    try {
      lines = state.tools.commandLines(rowCells(sec, row), button, wordsContext());
    } catch (e) { /* a half-typed command: its type says enough */ }
    for (const [slot, el] of folded) el.textContent = lines[slots.indexOf(slot)] || cell(sec, row, `${slot}_CommandType`);
  };
  const draw = () => keepingFocus(() => {
    wrap.replaceChildren();
    folded = [];
    let last = slots.length - 1;
    while (last > 0 && !cell(sec, row, `${slots[last]}_CommandType`)) last--;
    const filled = last > 0 || cell(sec, row, `${slots[0]}_CommandType`);
    const shownCount = Math.min(slots.length, Math.max(filled ? last + 2 : 1, three && !narrow.matches ? 3 : 1));
    slots.slice(0, shownCount).forEach((slot, i) => {
      const own = `${id} ${slot}`;
      if (!narrow.matches || state.openCommand === own) {
        wrap.append(commandRow(sec, row, slot, types, draw, narrow.matches ? (el) => openCommand(null, el) : null));
        return;
      }
      const type = cell(sec, row, `${slot}_CommandType`).trim();
      const off = type && yes(cell(sec, row, `${slot}_Off`));
      const line = h("span", { class: "line" }, i > last || !filled ? "Add a command" : "No command");
      if (type) folded.push([slot, line]);
      const el = h("button", { class: `command folded kind-${kindOf(type)}${type ? "" : " empty"}${off ? " off" : ""}`, "aria-expanded": "false" },
        h("span", { class: "slot" }, slot), line, off ? h("span", { class: "is-off" }, "Off") : null);
      el.addEventListener("click", () => openCommand(own, el));
      wrap.append(el);
    });
    if (shownCount < slots.length && !narrow.matches) wrap.append(h("div", { class: "hint" }, `${slots.length - shownCount} more below, as the ones above fill`));
    say();
  });
  // A command's line can depend on another's fields: an LFO on the CC below it
  wrap.addEventListener("change", () => setTimeout(say));
  listDraws.set(wrap, draw);
  draw();
  return wrap;
}

// --- Device dictionary -----------------------------------------------------------
// Which device is on each channel: what the commands point to, or what was
// picked; worked out again after a change
let deviceCache = { edits: -1, config: null, map: {} };
function deviceMap() {
  if (deviceCache.edits !== state.edits || deviceCache.config !== state.config) {
    let map = {};
    try {
      map = state.tools.deviceGuess(state.config, state.deviceChosen);
    } catch (e) { /* a configuration that does not read yet names nothing */ }
    deviceCache = { edits: state.edits, config: state.config, map };
  }
  return deviceCache.map;
}

// The channel a command goes out on: the Global channel, when set, carries them all
function sentChannel(text) {
  return int(globalValue("Global_Channel")) || int(text) || 1;
}

const NAMED_TYPES = ["CC", "PC", "Note"];

// "HX Stomp: FS4" for a command, or ""
function deviceText(type, get) {
  if (!NAMED_TYPES.includes(type)) return "";
  const device = deviceMap()[sentChannel(get("Channel_(PC/CC/Note/PB)"))];
  const name = device ? state.tools.deviceName(device, type, get("Number_(PC/CC/Note)"), get("OnValue_(CC/PB)"), get("Toggle_(CC/PB/Note)")) : "";
  return name ? `${device}: ${name}` : "";
}

// A menu of every device's commands; filled when opened, the device on this
// channel first. The community devices are too many for it: "More devices…"
// finds one by name, and the ones picked join the menu
function devicePicker(types, channel, pick, label) {
  const sel = h("select", { class: "device", title: "Fill this command from a device's MIDI map", "aria-label": label }, h("option", { value: "" }, "Device…"));
  let shown = [];
  const fill = () => {
    if (sel.options.length > 1) return;
    const devices = state.tools.devices().concat(state.communityUsed);
    const here = deviceMap()[channel()];
    shown = devices.slice().sort((a, b) => (b.name === here) - (a.name === here));
    shown.forEach((d, di) => {
      const opts = d.commands.map((e, ci) => [e, ci]).filter(([e]) => types.includes(e.fields.CommandType));
      if (opts.length) sel.append(h("optgroup", { label: d.community ? `${d.name} (OpenMIDI)` : `${d.maker} ${d.name}` }, opts.map(([e, ci]) => h("option", { value: `${di}:${ci}` }, e.name))));
    });
    sel.append(h("option", { value: "more" }, "More devices…"));
  };
  sel.addEventListener("focus", fill);
  sel.addEventListener("mousedown", fill);
  sel.addEventListener("change", async () => {
    const value = sel.value;
    sel.value = "";
    if (!value) return;
    if (value === "more") {
      const found = await findCommunityCommand(types);
      if (!found) return;
      if (!state.communityUsed.includes(found.device)) state.communityUsed.push(found.device);
      sel.replaceChildren(h("option", { value: "" }, "Device…"));
      pick(found.device, found.command);
      return;
    }
    const [di, ci] = value.split(":").map(Number);
    pick(shown[di], shown[di].commands[ci]);
  });
  return sel;
}

// The community devices (OpenMIDI): a search by maker and model, then the
// device's commands; {device, command} or null
async function findCommunityCommand(types) {
  let devices;
  try {
    devices = await state.tools.communityDevices();
  } catch (e) {
    toast(`Cannot load the community devices: ${e.message}. Check the internet connection and try again.`, "error");
    return null;
  }
  const search = h("input", { type: "search", placeholder: "Maker or model", "aria-label": "Search devices" });
  const list = h("select", { size: 10, class: "community-devices", "aria-label": "Devices" });
  const commands = h("select", { "aria-label": "Command" });
  let matches = [];
  const showCommands = () => {
    const d = matches[list.selectedIndex];
    const opts = d ? d.commands.map((e, ci) => [e, ci]).filter(([e]) => types.includes(e.fields.CommandType)) : [];
    commands.replaceChildren(...opts.map(([e, ci]) => h("option", { value: ci }, e.name)));
  };
  const filter = () => {
    const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    matches = devices.filter((d) => words.every((w) => d.name.toLowerCase().includes(w)));
    list.replaceChildren(...matches.map((d) => h("option", {}, d.name)));
    if (matches.length) list.selectedIndex = 0;
    showCommands();
  };
  search.addEventListener("input", filter);
  list.addEventListener("change", showCommands);
  filter();
  const body = [labelled("Search", search), list, labelled("Command", commands),
    h("p", { class: "hint" }, `${devices.length} devices from OpenMIDI, written down by its community and not checked here: check the numbers and values against the device's manual.`)];
  if (!(await confirmDialog("More devices", body, "Fill"))) return null;
  const device = matches[list.selectedIndex];
  if (!device || commands.value === "") return null;
  return { device, command: device.commands[Number(commands.value)] };
}

// `fold`, on a narrow screen, folds the row it is given
function commandRow(sec, row, slot, types, redraw, fold = null) {
  const { cmdFields, commandSpecs, noCommand } = state.schema;
  const get = (f) => cell(sec, row, `${slot}_${f}`);
  let type = get("CommandType").trim();
  const known = types.find((t) => t.toLowerCase() === type.toLowerCase());
  type = type ? known || type : noCommand;
  const spec = commandSpecs[type] || { fields: [] };
  const visible = (f) => !f.when || Object.entries(f.when).every(([c, vals]) => {
    const cur = get(c);
    const fs = spec.fields.find((x) => x.col === c);
    const shown = fs && fs.kind === "choice" ? (fs.options.includes(cur) ? cur : (cur === "" && fs.blank !== undefined ? fs.blank : fs.options[0])) : cur;
    return vals.includes(shown);
  });

  // What the desktop editor writes: the fields shown, empty for the rest
  const store = (newType, values) => {
    const s = commandSpecs[newType] || { fields: [] };
    const out = Object.fromEntries(cmdFields.map((f) => [f, ""]));
    out["Toggle_(CC/PB/Note)"] = "N";
    out.CommandType = newType === noCommand ? "" : newType;
    const cur = (c) => (c in values ? values[c] : get(c));
    for (const f of s.fields) {
      const whenOk = !f.when || Object.entries(f.when).every(([c, vals]) => {
        const fs = s.fields.find((x) => x.col === c);
        let v = cur(c);
        if (fs && fs.kind === "choice") v = fs.options.includes(v) ? v : (v === "" && fs.blank !== undefined ? fs.blank : fs.options[0]);
        return vals.includes(v);
      });
      if (!whenOk) continue;
      let v = cur(f.col);
      if (f.kind === "choice" && !(v === "" && f.blank !== undefined) && !f.options.includes(v)) {
        v = f.options.find((o) => o.toLowerCase() === String(v).toLowerCase()) ?? (f.default ?? f.options[0]);
        if (v === f.blank) v = "";
      }
      // A field the mode before did not show: what is in its column was another
      // field's, Setting's On for its Channel, Value's Into for its Top
      // (the same choice under another mode, Value's own number, stays)
      const same = f.kind === "choice" && f.options.includes(v) && s.fields.some((x) => x !== f && x.col === f.col && x.label === f.label && visible(x));
      if (newType === type && !visible(f) && !same) v = f.kind !== "choice" || (f.default ?? f.options[0]) === f.blank ? "" : (f.default ?? f.options[0]);
      if (f.kind === "int" && !/^-?\d*$/.test(String(v).trim())) v = "";
      if (v === "" && f.default !== undefined && f.kind !== "choice") v = f.default;
      out[f.col] = v;
    }
    // Turned off stays off through a change of type; no command is never off
    out.Off = newType === noCommand ? "" : cur("Off");
    for (const f of cmdFields) setCell(sec, row, `${slot}_${f}`, out[f]);
  };

  const typeSel = h("select", { class: "type", "aria-label": `Command ${slot}: type` }, (types.includes(type) ? types : [...types, type]).map((t) => h("option", { value: t }, t)));
  typeSel.value = type;
  typeSel.addEventListener("change", () => {
    const t = typeSel.value;
    const s = commandSpecs[t] || { fields: [] };
    const fresh = {};
    for (const f of s.fields) {
      if (f.kind === "choice") fresh[f.col] = f.default ?? (f.blank !== undefined ? "" : f.options[0]);
      else fresh[f.col] = f.start ?? f.default ?? (f.kind === "check" ? "N" : "");
      if (t === type && get(f.col) !== "") delete fresh[f.col];
    }
    store(t, fresh);
    redraw();
  });

  // From the dictionary: the type, number and values; the channel stays, or
  // on a new command is the one the device is already on
  const picker = types.some((t) => NAMED_TYPES.includes(t)) ? devicePicker(types, () => sentChannel(get("Channel_(PC/CC/Note/PB)")), (d, e) => {
    const values = { ...e.fields };
    if (!NAMED_TYPES.includes(type)) {
      const known = Object.entries(deviceMap()).find(([, name]) => name === d.name);
      values["Channel_(PC/CC/Note/PB)"] = known ? known[0] : get("Channel_(PC/CC/Note/PB)") || "1";
    }
    if (values.CommandType === "PC" && type !== "PC") values["Number_(PC/CC/Note)"] = "0";
    const ch = sentChannel(values["Channel_(PC/CC/Note/PB)"] ?? get("Channel_(PC/CC/Note/PB)"));
    state.deviceChosen[ch] = d.name;
    deviceCache.edits = -1;
    store(values.CommandType, values);
    redraw();
  }, `Command ${slot}: fill from a device`) : null;

  const nameHint = h("span", { class: "hint device-name" });
  const cutHint = h("span", { class: "hint cut" });
  const showName = () => {
    nameHint.textContent = deviceText(type, get);
    cutHint.textContent = type === "PC" ? state.tools.bankNote(Object.fromEntries(cmdFields.map((f) => [f, get(f)]))) : "";
  };
  const params = h("div", { class: "params" });
  for (const f of spec.fields) {
    if (!visible(f)) continue;
    const ctl = fieldControl(f, () => get(f.col), (v) => {
      store(type, { [f.col]: v });
      if (spec.fields.some((x) => x.when && f.col in x.when) || spec.hint_by === f.col) redraw();
      else showName();
    });
    const el = f.kind === "check" ? h("label", { class: "check" }, ctl, f.label) : labelled(f.label, ctl);
    // How much of a narrow screen's line it needs
    if (["scene", "modifiers", "button_mode"].includes(f.kind)) el.classList.add("whole");
    else if ((f.kind === "choice" && f.options.some((o) => o.length > 7)) || (f.kind === "text" && !(f.max <= 8))) el.classList.add("wide");
    params.append(el);
  }
  let hint = spec.hint || "";
  if (spec.hint_by) {
    const f = spec.fields.find((x) => x.col === spec.hint_by);
    let v = get(spec.hint_by);
    if (f && f.kind === "choice") v = f.options.includes(v) ? v : (v === "" && f.blank !== undefined ? f.blank : f.options[0]);
    hint = (spec.hints || {})[v] ?? hint;
  }
  if (hint) params.append(h("span", { class: "hint" }, hint));
  showName();
  params.append(nameHint, cutHint);
  // On: unticked, the command stays in the list and the CSV but is not sent
  const off = type !== noCommand && /^y/i.test(get("Off").trim());
  const onBox = type === noCommand ? null : h("input", { type: "checkbox", class: "on", title: "Untick to keep this command without sending it", "aria-label": `Command ${slot}: on` });
  if (onBox) {
    onBox.checked = !off;
    onBox.addEventListener("change", () => { store(type, { Off: onBox.checked ? "" : "Y" }); redraw(); });
  }
  const letter = fold ? h("button", { class: "slot", "aria-expanded": "true", "aria-label": `Command ${slot}: fold`, onclick: () => fold(el) }, slot) : h("span", { class: "slot" }, slot);
  const el = h("div", { class: `command kind-${type === noCommand ? "none" : kindOf(type)}${type === noCommand ? " empty" : ""}${off ? " off" : ""}` },
    letter, onBox ? h("label", { class: "check on-box" }, onBox, "On") : h("span", { class: "on-box" }), typeSel, picker, params);
  return el;
}

// The colour family of a command type, as the legend under the buttons names them
const KIND_OF = { CC: "cc", CCInc: "cc", Listen: "cc", PC: "pc", Note: "note", SysEx: "sysex", Bank: "bank" };
const kindOf = (type) => KIND_OF[type] || (type ? "other" : "none");
function firstType(sec, row) {
  return row ? cell(sec, row, "A_CommandType").trim() : "";
}

function summary(sec, row) {
  if (!row) return "";
  const t = cell(sec, row, "A_CommandType");
  if (!t) return "";
  const n = cell(sec, row, "A_Number_(PC/CC/Note)");
  const on = cell(sec, row, "A_OnValue_(CC/PB)");
  const mode = cell(sec, row, "A_KeyMode_(Key)");
  const more = state.schema.slots.slice(1).filter((s) => cell(sec, row, `${s}_CommandType`)).length;
  const main = { PC: n, CC: n, Note: n, CCInc: n, Listen: n, Bank: `${mode} ${on}`.trim(), Tap: mode, Key: on, Media: on, Wait: mode, MMC: mode }[t] ?? "";
  return `${t} ${main}`.trim() + (more ? ` +${more}` : "");
}

// --- Toolbar and tabs -------------------------------------------------------
const TABS = [
  ["banks", "Banks"], ["global", "Global"], ["expression", "Expression"], ["bankswitch", "Bank switches"],
  ["sysex", "SysEx"], ["setlist", "Setlist"], ["combos", "Combos"], ["midimap", "MIDI map"], ["presets", "Preset names"],
  ["live", "Live pedal"], ["stage", "Stage"],
  ["firmware", "Firmware"],
];
// The tabs in four sections: what the buttons do, how the pedal behaves, playing it, its firmware
const SECTIONS = [
  ["Edit", ["banks", "bankswitch", "expression", "combos", "setlist"]],
  ["Settings", ["global", "sysex", "midimap", "presets"]],
  ["Play", ["live", "stage"]],
  ["Firmware", ["firmware"]],
];
const tabLabel = Object.fromEntries(TABS);
const sectionOf = (tab) => SECTIONS.find(([, tabs]) => tabs.includes(tab));
// The tab last open in each section, so going back to one finds it as it was left
const lastTab = Object.fromEntries(SECTIONS.map(([name, tabs]) => [name, tabs[0]]));

function renderToolbar() {
  keepingFocus(drawToolbar);
}

function drawToolbar() {
  const conn = $("#connection");
  conn.replaceChildren();
  if (state.pedal) {
    const slot = state.slots && !state.slots.single ? ` · running slot ${state.slots.active + 1}` : "";
    conn.append(h("span", { class: state.simulated ? "pill ok sim" : "pill ok" },
      `${state.simulated ? "Simulated pedal" : "Midi Commander"} ${state.version}${slot}`));
    if (state.simulated) conn.append(h("button", { disabled: state.busy, onclick: stopSimulation, title: "Stop the simulated pedal; what was written to it stays for next time" }, "Stop"));
  } else if (state.simulated) {
    conn.append(h("span", { class: "pill sim" }, "Simulated pedal restarting…"));
  } else {
    conn.append(h("button", { class: "primary", disabled: state.busy, onclick: connect }, "Connect the pedal"));
    conn.append(h("button", { disabled: state.busy, onclick: simulate, title: "The pedal's own firmware, running in this page" }, "Try without a pedal"));
  }
  const name = $("#config-name");
  name.textContent = state.config ? configName() : "No configuration open";
  $("#config-state").textContent = state.config && state.dirty ? "Unsaved changes" : "";
  drawPedalState();
  $("#btn-save").disabled = !state.config || state.busy;
  $("#btn-print").disabled = !state.config || state.busy;
  $("#btn-share").disabled = !state.config || state.busy;
  $("#btn-write").disabled = !state.config || !state.pedal || state.busy;
  $("#btn-write").hidden = !state.pedal;     // nothing to write to: Connect the pedal is the action then
  $("#btn-read").disabled = !state.pedal || state.busy || !state.tools;
  $("#btn-backup").disabled = !state.pedal || state.busy || !state.tools;
  $("#btn-previous").disabled = state.busy || !state.tools;
  $("#btn-open").disabled = !state.tools || state.busy;
  $("#btn-demo").disabled = !state.tools || state.busy;
  $("#btn-template").disabled = !state.tools || state.busy;
  $("#btn-blank").disabled = !state.tools || state.busy;
  $("#btn-undo").disabled = !state.config || state.busy || !undo.canUndo;
  $("#btn-redo").disabled = !state.config || state.busy || !undo.canRedo;
  $("#btn-replace").disabled = !state.config || state.busy || !state.tools;
  // The start page's own buttons, as the toolbar's
  const start = { "start-read": $("#btn-read").disabled, "start-open": $("#btn-open").disabled, "start-demo": $("#btn-demo").disabled, "start-template": $("#btn-template").disabled, "start-blank": $("#btn-blank").disabled };
  for (const [id, off] of Object.entries(start)) { const b = document.getElementById(id); if (b) b.disabled = off; }
}

function render() {
  keepingScroll(() => keepingFocus(draw));
}

function draw() {
  drawToolbar();
  const nav = $("#tabs");
  const [open, pages] = sectionOf(state.tab);
  lastTab[open] = state.tab;
  // Playing the pedal has its own look, dark like a stage, so the two modes never mix up
  document.body.classList.toggle("stage-look", open === "Play");
  nav.replaceChildren(
    h("div", { class: "sections" }, SECTIONS.map(([name]) => h("button", {
      class: name === open ? "active" : "",
      "aria-current": name === open ? "true" : null,
      onclick: () => { state.tab = lastTab[name]; render(); },
    }, name))),
    h("div", { class: "pages" }, pages.length < 2 ? [] : pages.map((id) => h("button", {
      class: state.tab === id ? "tab active" : "tab",
      "aria-current": state.tab === id ? "page" : null,
      onclick: () => { state.tab = id; render(); },
    }, tabLabel[id]))));
  stopLive();     // whatever comes next: Live and Stage start again on their own
  const main = $("#main");
  main.replaceChildren();
  const needsConfig = !["live", "stage", "firmware"].includes(state.tab);
  if (needsConfig && !state.config) {
    main.append(welcome());
    return;
  }
  ({
    banks: renderBanks, global: renderGlobal, expression: renderExpression, bankswitch: renderBankSwitch,
    sysex: renderSysex, setlist: renderSetlist, combos: renderCombos, midimap: renderMidiMap, presets: renderPresetNames, live: renderLive,
    stage: renderStage, firmware: renderFirmware,
  })[state.tab](main);
}

function welcome() {
  const start = (id, title, text, onclick, disabled) => h("button", { id, class: "start-option", disabled, onclick }, h("strong", {}, title), h("span", {}, text));
  return h("section", { class: "welcome" },
    h("h2", {}, "Configure your Midi Commander"),
    h("p", { class: "lead" }, "Nothing to install. Pick where to start; you can change everything after, and nothing reaches the pedal until you write it."),
    state.toolsError ? toolsFailed() : state.tools ? null : h("p", { class: "hint" }, "Loading the configurator’s Python… the first time takes a few seconds."),
    h("div", { class: "start-options" },
      start("start-read", "Read from the pedal", "Edit what the pedal holds now. Connect it first.", readFromPedal, !state.pedal || !state.tools || state.busy),
      start("start-template", "Start from your rig", "Pick the amps, effects and apps on your board for a ready-made layout.", openTemplate, !state.tools || state.busy),
      start("start-open", "Open a CSV file", "A configuration saved here, by the desktop configurator or the command line tools.", openFile, !state.tools || state.busy),
      start("start-demo", "Open the demo", "Every feature in use, to look around and borrow from.", openDemo, !state.tools || state.busy),
      start("start-blank", "Start empty", "Every bank and button blank, for a device the list does not have.", openBlank, !state.tools || state.busy)),
    h("p", { class: "hint" }, "No pedal at hand? Try without a pedal, at the top: the pedal’s own firmware runs in the page, with the demo in it, and everything here works on it as on the real one."),
    h("p", { class: "hint" }, "Chrome, Edge or Opera on a computer: they have Web MIDI and WebUSB. Firefox has Web MIDI, through a site permission add-on it offers when you connect, but no WebUSB, so no firmware update. The page asks to use MIDI devices with SysEx when you connect."));
}

function toolsFailed() {
  return h("div", { class: "problem card" },
    h("strong", {}, "The configurator’s Python could not load"),
    h("p", {}, `${state.toolsError}. It comes from cdn.jsdelivr.net: check the internet connection, or whether a blocker or a company network stops that site, then reload the page. Without it a configuration cannot be opened, read or written; Live pedal and Firmware still work.`),
    h("button", { onclick: () => location.reload() }, "Reload the page"));
}

// --- Banks -------------------------------------------------------------------
function bankName(b) {
  const r = rowOf("Bank_Naming", { Bank_Number: b });
  return r ? cell(r.sec, r.row, "Bank_Name_Large").trim() : "";
}

// A bank's note for the Stage view: in the CSV only, never on the pedal, one
// line there, with \n for a line break and \\ for a backslash
function bankNote(b) {
  const r = rowOf("Bank_Naming", { Bank_Number: b });
  const text = r ? cell(r.sec, r.row, "Notes") : "";
  return text.replace(/\\(n|\\)/g, (_, c) => (c === "n" ? "\n" : "\\"));
}

function setBankNote(b, text) {
  const r = rowLater("Bank_Naming", { Bank_Number: b });
  const stored = text.replace(/\r\n?/g, "\n").trimEnd().replace(/\\/g, "\\\\").replace(/\n/g, "\\n");
  if (stored || cell(r.sec, r.row, "Notes")) setCell(r.sec, r.row, "Notes", stored);
}

function renderBanks(main) {
  const { numBanks, buttonIds, shortCommandTypes, commandTypes, enterCommandTypes, buttonFields } = state.schema;
  const list = h("nav", { class: "bank-list" }, [...Array(numBanks)].map((_, b) => h("button", {
    class: b === state.bank ? "active" : "",
    "aria-current": b === state.bank ? "true" : null,
    onclick: () => { state.bank = b; render(); },
  }, h("span", { class: "num" }, b), bankName(b) || "—")));

  const naming = rowLater("Bank_Naming", { Bank_Number: state.bank });
  const head = h("div", { class: "bank-head" },
    h("h2", {}, `Bank ${state.bank}`),
    labelled("Name", fieldControl({ kind: "text", max: 4, display: true }, () => cell(naming.sec, naming.row, "Bank_Name_Large"),
      (v) => { setCell(naming.sec, naming.row, "Bank_Name_Large", v); $(".bank-list .active").lastChild.textContent = v || "—"; })),
    labelled("Info line", fieldControl({ kind: "text", max: 8, display: true }, () => cell(naming.sec, naming.row, "Bank_Info_Small"),
      (v) => setCell(naming.sec, naming.row, "Bank_Info_Small", v))),
    h("div", { class: "song-buttons" },
      h("button", { onclick: saveSong, title: "This bank and what it runs, as a file to load into a bank of any configuration" }, "Save song"),
      h("button", { onclick: loadSong, title: "Replace this bank with a song file" }, "Load song")));

  // The eight buttons as on the pedal: 1-4 on top, A-D underneath
  const btnSec = section("Button_Settings");
  const pedal = h("div", { class: "pedal-grid" }, buttonIds.map((id) => {
    const r = rowOf("Button_Settings", { Bank_Number: state.bank, Button_Identifier: id });
    const has = (name) => { const x = rowOf(name, { Bank_Number: state.bank, Button_Identifier: id }); return Boolean(x && firstType(x.sec, x.row)); };
    const more = [has("LongPress_Settings") ? "held" : "", has("DoublePress_Settings") ? "twice" : ""].filter(Boolean);
    return h("button", {
      class: `pedal-button kind-${kindOf(firstType(btnSec, r && r.row))}${id === state.button ? " active" : ""}`,
      "aria-current": id === state.button ? "true" : null,
      onclick: () => { state.button = id; render(); },
    }, h("span", { class: "id" }, id), h("span", { class: "label" }, (r && cell(r.sec, r.row, "Label")) || " "), h("span", { class: "sum" }, summary(btnSec, r && r.row)),
      more.length ? h("span", { class: "more", title: "Also does something when " + more.map((m) => (m === "twice" ? "pressed twice" : m)).join(" and when ") }, "+ " + more.join(", ")) : null);
  }));
  const legend = h("div", { class: "kinds", "aria-label": "Colours of the messages" },
    [["cc", "Control Change"], ["pc", "Program Change"], ["note", "Note"], ["sysex", "SysEx"], ["bank", "Bank"], ["other", "Other"]].map(([k, name]) =>
      h("span", { class: `kind-${k}` }, name)));

  // The editor in three parts read top to bottom (#208): what a press does,
  // once or twice; what a hold does; and how the button shows on the pedal
  const fieldOf = Object.fromEntries(buttonFields.map((f) => [f.col, f]));
  const own = rowLater("Button_Settings", { Bank_Number: state.bank, Button_Identifier: state.button });
  const ownField = (name) => {
    const f = fieldOf[name];
    const ctl = fieldControl(f, () => cell(own.sec, own.row, f.col), (v) => { setCell(own.sec, own.row, f.col, v); if (f.col === "Label") { $(".pedal-button.active .label").textContent = v || " "; $(".editor-label").textContent = v; } });
    return f.kind === "check" ? h("label", { class: "check" }, ctl, f.label) : labelled(f.label, ctl);
  };
  const says = (press) => h("p", { class: "says", "data-press": press, "aria-live": "polite" });
  const part = (title, hint, ...body) => h("section", { class: "part" }, h("h4", {}, title), hint ? h("p", { class: "hint" }, hint) : null, ...body);

  const twice = state.press === "Double";
  const pressed = twice ? rowLater("DoublePress_Settings", { Bank_Number: state.bank, Button_Identifier: state.button }) : own;
  const onceTwice = h("div", { class: "subtabs", "aria-label": "Pressed once or twice" }, [["Short", "Once"], ["Double", "Twice"]].map(([id, label]) => h("button", {
    class: state.press === id ? "active" : "", "aria-pressed": state.press === id ? "true" : "false", onclick: () => { state.press = id; render(); },
  }, label)));
  const held = rowLater("LongPress_Settings", { Bank_Number: state.bank, Button_Identifier: state.button });
  const longLabel = labelled("Label while held", fieldControl({ kind: "text", max: 4, display: true }, () => cell(held.sec, held.row, "Long_Label"),
    (v) => setCell(held.sec, held.row, "Long_Label", v)));
  longLabel.title = "Shown in place of the label while a Bank command set to Reveal is held";

  const editor = h("section", { class: "card editor" },
    h("div", { class: "editor-head" }, h("h3", {}, `Button ${state.button}`, h("span", { class: "editor-label" }, cell(own.sec, own.row, "Label"))),
      ownField("Global"),
      h("button", { class: "copy-to-banks", onclick: copyToBanks, title: "This button, all three presses, made the same in a range of banks" }, "Copy to banks…")),
    part("When pressed", null,
      h("div", { class: "part-row" }, onceTwice, twice ? null : ownField("Instant_Press")),
      says(state.press),
      commandList(`${state.press} ${state.bank} ${state.button}`, pressed.sec, pressed.row, twice ? commandTypes : shortCommandTypes, { three: !twice })),
    part("When held", null,
      says("Long"),
      h("div", { class: "fields" }, ownField("Momentary_Hold"), ownField("Off_After_Hold")),
      commandList(`Long ${state.bank} ${state.button}`, held.sec, held.row, commandTypes, { three: false })),
    part("Light and label", null,
      h("div", { class: "fields" }, ownField("Label"), ownField("On_Label"), ownField("On_Label_Source"), longLabel, ownField("Light_Mode"), ownField("Group")),
      h("div", { class: "fields" }, ownField("Tempo_Flash"), ownField("Reload_When_Lit"), ownField("Reset_On_Bank"))));

  const enter = rowLater("BankEnter_Settings", { Bank_Number: state.bank });
  const enterCard = h("details", { class: "card" }, h("summary", {}, "On entering this bank"),
    h("p", { class: "hint" }, "Sent every time the bank is entered; after a Leave, on leaving it. ",
      h("button", { onclick: copyEnterToBanks, title: "This list made the same in a range of banks" }, "Copy to banks…")),
    commandList(`Enter ${state.bank}`, enter.sec, enter.row, enterCommandTypes, { button: false }));

  const expCard = h("details", { class: "card" }, h("summary", {}, "Expression pedals in this bank"));
  const exp = rowOf("BankExpression_Settings", { Bank_Number: state.bank });
  if (exp) {
    expCard.append(h("p", { class: "hint" }, "Empty: as set in the Expression tab. CC: a number, Off, Speed, Tempo, Wheel or Arrows. With Tempo, Min and Max are BPM."),
      h("div", { class: "fields" }, state.schema.sectionColumns.BankExpression_Settings.map((f) =>
        labelled(f.label, fieldControl(f, () => cell(exp.sec, exp.row, f.col), (v) => setCell(exp.sec, exp.row, f.col, v))))));
  }

  const note = h("textarea", { rows: 4, "aria-label": `Notes for bank ${state.bank}`, placeholder: "Key, capo, cues, lyrics…" });
  note.value = bankNote(state.bank);
  note.addEventListener("change", () => setBankNote(state.bank, note.value));
  const noteCard = h("details", { class: "card", open: Boolean(note.value) }, h("summary", {}, "Notes for the Stage view"),
    h("p", { class: "hint" }, "Shown large in the Stage tab while the pedal is on this bank. Kept in the CSV file, and in a song file saved from this bank; the pedal never holds them, so reading from the pedal brings none."),
    note);

  main.append(h("div", { class: "banks" }, list, h("div", { class: "bank-main" }, head, pedal, legend, editor, noteCard, enterCard, exp ? expCard : null)));
  buttonSays();
}

// --- Global --------------------------------------------------------------------
function renderGlobal(main) {
  const sec = section("Global_Settings");
  const { globalGroups, globalFields } = state.schema;
  const rowFor = (label) => {
    let row = sec.rows.find((r) => r[0] === label);
    if (!row) { row = [label, ""]; sec.rows.push(row); }
    return row;
  };
  const present = new Set(sec.rows.map((r) => r[0]));
  main.append(h("div", { class: "global" }, globalGroups.map(([group, items]) => h("section", { class: "card" },
    h("h3", {}, group),
    items.map(([label, name, hint]) => {
      const spec = globalFields[label] || { kind: "text", max: 64 };
      const row = present.has(label) ? rowFor(label) : null;
      const ctl = fieldControl(spec, () => (row ? row[1] : ""), (v) => { const r = rowFor(label); if (r[1] !== v) { r[1] = v; changed(); } });
      return h("div", { class: "setting" }, h("span", { class: "setting-name" }, name), named(ctl, name), h("span", { class: "hint" }, hint));
    }))), powerOnCard(), channelPortsCard()));
}

// The list the pedal sends once at power on (firmware 1.47)
function powerOnCard() {
  const r = rowLater("PowerOn_Settings", { List: "Power_On" });
  return h("section", { class: "card" },
    h("h3", {}, "Power on list"),
    h("p", { class: "hint" }, "Sent once when the pedal starts, after the wait set in Power, followed by what Send again at power on asks for: a patch to load, a tuner to turn off, the gear set up before the first song. Bank commands are skipped, and a Wait holds back only the rest of this list. Not in safe mode. Needs firmware 1.47."),
    commandList("Power on", r.sec, r.row, state.schema.commandTypes, { button: false }));
}

// The output each channel goes to; only the channels not on both are rows
function channelPortsCard() {
  const sec = sectionLater(state.config, "Channel_Ports", state.schema.channelPortColumns);
  const rowFor = (ch) => sec.rows.find((row) => int(cell(sec, row, "Channel")) === ch);
  const set = (ch, v) => {
    const row = rowFor(ch);
    if (!v || v === "Both") {
      if (row) { sec.rows.splice(sec.rows.indexOf(row), 1); changed(); }
      return;
    }
    if (row) { setCell(sec, row, "Port", v); return; }
    const fresh = sec.columns.map(() => "");
    fresh[col(sec, "Channel")] = String(ch);
    fresh[col(sec, "Port")] = v;
    sec.rows.push(fresh);
    sec.rows.sort((a, b) => int(cell(sec, a, "Channel")) - int(cell(sec, b, "Channel")));
    changed();
  };
  const spec = { kind: "choice", options: state.schema.channelPorts, blank: "Both" };
  return h("section", { class: "card" },
    h("h3", {}, "Output by channel"),
    h("p", { class: "hint" }, "Where each channel's commands go when the configuration is written to the pedal: say once that channel 3 is the amp on DIN and channel 10 the computer on USB. Every PC, CC, note, bend, pressure, CCInc and PCInc on that channel gets a Chan above it with that output, unless it has a Chan of its own. The expression pedals, the MIDI map and the clock are not changed. Needs firmware 0.84."),
    h("div", { class: "presets" }, Array.from({ length: 16 }, (_, i) =>
      labelled(`Channel ${i + 1}`, fieldControl(spec, () => cell(sec, rowFor(i + 1), "Port"), (v) => set(i + 1, v))))));
}

// --- Expression ----------------------------------------------------------------
// One card per pedal: what it reads and sends live, a guided calibration and a
// check, then its settings. The math is in expcal.js.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// One reader of GET_PEDALS for every view that wants it, about 20 times a
// second, while one is on the page and the page is in sight
const expFeed = { listeners: new Set(), running: false };
function onPedals(fn) {
  expFeed.listeners.add(fn);
  runExpFeed();
  return () => expFeed.listeners.delete(fn);
}
async function runExpFeed() {
  if (expFeed.running) return;
  expFeed.running = true;
  try {
    while (expFeed.listeners.size && state.pedal) {
      if (document.visibilityState === "visible" && !state.busy) {
        try {
          const p = await state.pedal.getPedals();
          const t = performance.now();
          for (const fn of [...expFeed.listeners]) fn(p, t);
        } catch (e) { /* busy or gone: try again */ }
      }
      await sleep(40);
    }
  } finally {
    expFeed.running = false;
  }
}

// SVG, which h() cannot make
function svg(tag, attrs = {}, ...children) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null && v !== false) el.setAttribute(k, v);
  for (const c of children.flat()) if (c) el.append(c.nodeType ? c : document.createTextNode(String(c)));
  return el;
}

const expSettings = (sec, row) => settingsOf((col) => cell(sec, row, col));
const pct = (raw) => `${(100 * Math.max(0, Math.min(FULL, raw))) / FULL}%`;

// Why the pedal cannot be calibrated from here, or ""
function calibrationBlocked() {
  if (!state.pedal) return "Connect the pedal to calibrate it.";
  if (state.simulated) return "The simulated pedal has nothing in its jacks to calibrate.";
  if (!versionAtLeast(state.version, 0, 27)) return `The pedal runs ${state.version}: update it in the Firmware tab.`;
  return "";
}

function renderExpression(main) {
  const sec = section("Expression_Settings");
  if (!sec) {
    main.append(h("p", {}, "This configuration has no expression pedal settings: the pedal uses its defaults."));
    return;
  }
  const blocked = calibrationBlocked();
  main.append(h("section", { class: "exp-intro" },
    h("div", {},
      h("strong", {}, "Live view and calibration"),
      h("p", { class: "hint" }, state.pedal
        ? state.simulated
          ? "The simulated pedal has nothing in its jacks: move its pedals in the Live pedal tab, and the bars here follow them. Calibrating needs the real pedal."
          : "Each bar shows what the jack reads, 0 to 4095, and the CC it sends with the settings below. Calibrate measures your pedal and fills in its readings, so it goes evenly from 0 to 127."
        : "Connect the pedal to see each expression pedal move here, and to calibrate it: a sweep, then five positions held, and the readings are worked out for you.")),
    h("details", { class: "help" }, h("summary", {}, "How calibrating works"),
      h("ol", {},
        h("li", {}, h("strong", {}, "Sweep."), " Ten seconds of moving the pedal slowly from heel to toe and back: it finds the two ends and says if the pot or its wiring look wrong."),
        h("li", {}, h("strong", {}, "Hold positions."), " Heel, a quarter, halfway, three quarters and toe, four seconds each. The pedal's display says where to go."),
        h("li", {}, h("strong", {}, "Result."), " The heel and toe readings, with a small margin so 0 and 127 are always reached, and for a pedal that does not rise evenly the readings at ¼ ½ ¾ (firmware 1.41 or later). Apply puts them in this configuration; Write to pedal sends them."),
        h("li", {}, h("strong", {}, "Check."), " Once written, a sweep counts the values the pedal sends and flags any jump.")))));
  main.append(h("div", { class: "global exp-grid" }, sec.rows.map((row, i) => {
    const n = int(cell(sec, row, "Pedal")) || i + 1;
    const index = n - 1;
    const check = h("div", { class: "exp-check", hidden: true });
    return h("section", { class: "card exp-card" },
      h("div", { class: "exp-head" },
        h("h3", {}, h("span", { class: "exp-badge" }, `EXP${n}`), ` Pedal ${n}`),
        h("div", { class: "exp-actions" },
          h("button", { class: "primary", disabled: Boolean(blocked) || state.busy, title: blocked || "Measure the pedal and work out its readings", onclick: () => calibrateWizard(sec, row, index, n) }, "Calibrate…"),
          h("button", { disabled: Boolean(blocked) || state.busy, title: blocked || "Sweep the pedal and count the values it sends", onclick: () => checkSweepView(check, index, n) }, "Check"))),
      expLiveView(sec, row, index),
      check,
      h("div", { class: "fields" }, state.schema.expressionFields.map((f) => {
        const ctl = fieldControl(f, () => cell(sec, row, f.col), (v) => setCell(sec, row, f.col, v));
        return f.kind === "check" ? h("label", { class: "check" }, ctl, f.label) : labelled(f.label, ctl);
      })));
  })));
}

// The jack's reading on a bar, with the heel, middle and toe readings marked,
// and the CC it sends with these settings
function expLiveView(sec, row, index) {
  const c = expSettings(sec, row);
  const marks = [["heel", c.min], ...(c.mid || []).map((v, k) => [["¼", "½", "¾"][k], v]), ["toe", c.max]];
  const fill = h("div", { class: "exp-fill" });
  const needle = h("div", { class: "exp-needle" });
  const raw = h("span", { class: "exp-raw" }, "—");
  const cc = h("span", { class: "exp-cc" }, "—");
  const ccFill = h("div", { class: "exp-cc-fill" });
  // One line of fixed height, so the card never grows or shrinks as it changes
  const sent = h("span", { class: "hint exp-sent" }, "");
  let differs = 0;	// readings in a row where the pedal's own value is 2 or more away
  const view = h("div", { class: `exp-live${state.pedal ? "" : " off"}` },
    h("div", { class: "exp-meter", "aria-hidden": "true" },
      h("div", { class: "exp-track" }, fill, needle, marks.map(([name, v]) => h("span", { class: "exp-mark", style: `left:${pct(v)}`, title: `${name}: ${v}` }, h("i", {}, name)))),
      h("div", { class: "exp-scale" }, h("span", {}, "0"), h("span", {}, "jack reading"), h("span", {}, "4095"))),
    h("div", { class: "exp-readouts" },
      h("div", { class: "exp-readout" }, h("span", { class: "exp-label" }, "Reads"), raw),
      h("div", { class: "exp-readout" }, h("span", { class: "exp-label" }, "Sends"), cc, h("div", { class: "exp-cc-bar" }, ccFill)),
      sent));
  if (!state.pedal) return view;
  const stop = onPedals((p) => {
    if (!view.isConnected) { stop(); return; }
    const [r, v] = p[index];
    const now = toMidi(expSettings(sec, row), r);
    raw.textContent = String(r);
    cc.textContent = String(now);
    fill.style.width = pct(r);
    needle.style.left = pct(r);
    ccFill.style.width = `${(100 * now) / 127}%`;
    // A reading or two behind while the pedal moves is not a difference: only one that
    // lasts about half a second (10 readings) says the pedal holds other settings
    differs = Math.abs(v - now) >= 2 ? differs + 1 : 0;
    sent.textContent = differs >= 10 ? `the pedal sends ${v} with what it holds now` : "as the pedal sends it";
  });
  return view;
}

// The pedal's display line, for the steps of a calibration; given back at the end
function pedalSays(text) {
  if (!state.pedal || !versionAtLeast(state.version, 0, 46)) return Promise.resolve();
  return state.pedal.setText(text, TEXT_PLACE.line, text ? TEXT_KEEP.always : TEXT_KEEP.bank).catch(() => {});
}

// Raw → CC over the whole jack, before and after, with the positions held
function calChart(before, after, held) {
  const W = 560, H = 230, L = 40, B = 26, T = 10, R = 12;
  const x = (raw) => L + ((W - L - R) * raw) / FULL, y = (v) => T + ((H - T - B) * (127 - v)) / 127;
  const line = (c) => Array.from({ length: 257 }, (_, i) => Math.min(FULL, i * 16)).map((raw) => `${x(raw).toFixed(1)},${y(toMidi(c, raw)).toFixed(1)}`).join(" ");
  const grid = [0, 32, 64, 96, 127].map((v) => [svg("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: "grid" }), svg("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end" }, v)]);
  const xs = [0, 1024, 2048, 3072, 4095].map((raw) => svg("text", { x: x(raw), y: H - 8, "text-anchor": "middle" }, raw));
  const dots = held.map(([name, raw], j) => raw === null || raw === undefined ? null : svg("g", {},
    svg("line", { x1: x(raw), x2: x(raw), y1: T, y2: H - B, class: "held" }),
    svg("circle", { cx: x(raw), cy: y(toMidi(after, raw)), r: 4.5, class: "dot" }),
    svg("text", { x: x(raw) + 4, y: T + 34 + j * 12, class: "held-label" }, name)));
  return svg("svg", { class: "cal-chart", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "What each reading sends, before and after" },
    grid, xs, dots,
    svg("polyline", { points: line(before), class: "before" }),
    svg("polyline", { points: line(after), class: "after" }),
    svg("g", { class: "legend" },
      svg("line", { x1: L + 10, x2: L + 34, y1: T + 14, y2: T + 14, class: "before" }), svg("text", { x: L + 40, y: T + 18 }, "now"),
      svg("line", { x1: L + 80, x2: L + 104, y1: T + 14, y2: T + 14, class: "after" }), svg("text", { x: L + 110, y: T + 18 }, "calibrated")));
}

// A trace of the sweep, reading against time
function sweepTrace(samples) {
  const W = 560, H = 110;
  const pts = samples.map((v, i) => `${((W * i) / Math.max(1, samples.length - 1)).toFixed(1)},${(H - 4 - ((H - 8) * v) / FULL).toFixed(1)}`).join(" ");
  return svg("svg", { class: "sweep-trace", viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", "aria-hidden": "true" },
    [0.25, 0.5, 0.75].map((f) => svg("line", { x1: 0, x2: W, y1: H * f, y2: H * f, class: "grid" })),
    svg("polyline", { points: pts, class: "after" }));
}

const HOLD_POSITIONS = [
  ["HEEL", "Heel", "all the way back, heel down"],
  ["1/4", "A quarter", "a quarter of the way down"],
  ["1/2", "Halfway", "halfway down"],
  ["3/4", "Three quarters", "three quarters of the way down"],
  ["TOE", "Toe", "all the way down, toe down"],
];
const SWEEP_MS = 10000, HOLD_MS = 4000, SETTLE_MS = 1500;

// The guided calibration of one pedal, in a dialog: sweep, hold, result
function calibrateWizard(sec, row, index, n) {
  const run = { stop: false };
  let sweep = [], held = [null, null, null, null, null];
  const body = h("div", { class: "wizard-body" });
  const steps = ["Sweep", "Hold positions", "Result"].map((s, k) => h("li", {}, h("span", {}, String(k + 1)), s));
  const dlg = h("dialog", { class: "dialog wizard", "aria-label": `Calibrate pedal ${n}` },
    h("div", { class: "wizard-head" }, h("h3", {}, `Calibrate EXP${n}`), h("ol", { class: "wizard-steps" }, steps)),
    body);
  const step = (k) => steps.forEach((el, j) => { el.className = j < k ? "done" : j === k ? "current" : ""; });
  const close = () => { run.stop = true; if (dlg.open) dlg.close(); };
  dlg.addEventListener("close", () => { run.stop = true; pedalSays(""); dlg.remove(); });
  document.body.append(dlg);
  dlg.showModal();
  const buttons = (...b) => h("div", { class: "dialog-buttons" }, h("button", { onclick: close }, "Cancel"), ...b);

  // Readings for ms milliseconds, each given to each(raw, elapsed); [] when stopped
  const collect = (ms, each) => new Promise((resolve) => {
    const start = performance.now(), got = [];
    const stop = onPedals((p, t) => {
      if (run.stop) { stop(); resolve([]); return; }
      const el = t - start;
      got.push([p[index][0], el]);
      each(p[index][0], el);
      if (el >= ms) { stop(); resolve(got); }
    });
    if (!state.pedal) { stop(); resolve([]); }
  });

  const live = h("span", { class: "wizard-live" }, "—");
  const timeBar = () => { const f = h("div", { class: "time-fill" }); return [h("div", { class: "time-bar" }, f), f]; };

  const showSweepIntro = () => {
    step(0);
    body.replaceChildren(
      h("p", { class: "lead-sm" }, "Move the pedal slowly from heel to toe and back, all the way, three or four times in ten seconds."),
      h("p", { class: "hint" }, "Rock it at an even speed, without stopping in the middle: the readings it passes through tell how its pot rises. Nothing is sent to your devices that the pedal would not send anyway."),
      buttons(h("button", { class: "primary", onclick: doSweep }, "Start the sweep")));
  };

  const doSweep = async () => {
    const [bar, fill] = timeBar();
    const trace = h("div", { class: "trace-box" }, sweepTrace([]));
    const left = h("span", { class: "wizard-count" }, "10");
    body.replaceChildren(
      h("div", { class: "wizard-now" }, h("span", { class: "wizard-big" }, "Sweep"), left, h("span", { class: "hint" }, "reading "), live),
      bar, trace,
      h("p", { class: "hint" }, "Heel to toe and back, slowly, all the way."),
      buttons());
    pedalSays("SWEEP");
    const samples = [];
    const got = await collect(SWEEP_MS, (raw, el) => {
      samples.push(raw);
      live.textContent = String(raw);
      left.textContent = String(Math.max(0, Math.ceil((SWEEP_MS - el) / 1000)));
      fill.style.width = `${Math.min(100, (100 * el) / SWEEP_MS)}%`;
      if (samples.length % 3 === 0) trace.replaceChildren(sweepTrace(samples));
    });
    if (run.stop) return;
    pedalSays("");
    sweep = got.map(([v]) => v);
    showSweepResult();
  };

  const showSweepResult = () => {
    const verdict = checkSweep(sweep);
    const lo = sweep.length ? Math.min(...sweep) : 0, hi = sweep.length ? Math.max(...sweep) : 0;
    const taperWords = { linear: "rises evenly (linear)", log: "rises late: logarithmic, audio taper", "reverse log": "rises early: reverse logarithmic", jump: "jumps" }[verdict.taper];
    body.replaceChildren(
      h("div", { class: "trace-box" }, sweepTrace(sweep)),
      h("dl", { class: "wizard-facts" },
        h("dt", {}, "Lowest reading"), h("dd", {}, String(lo)),
        h("dt", {}, "Highest reading"), h("dd", {}, String(hi)),
        h("dt", {}, "Readings"), h("dd", {}, `${sweep.length} in ${SWEEP_MS / 1000} s`),
        verdict.fatal ? null : [h("dt", {}, "The pot"), h("dd", {}, taperWords || "—")]),
      verdict.warnings.length
        ? h("ul", { class: verdict.fatal ? "wizard-warn bad" : "wizard-warn" }, verdict.warnings.map((w) => h("li", {}, w)))
        : h("p", { class: "wizard-ok" }, "The pedal looks right."),
      buttons(h("button", { onclick: doSweep }, "Sweep again"),
        verdict.fatal ? null : h("button", { class: "primary", onclick: () => doHold(0) }, "Next: hold positions")));
  };

  const doHold = async (k) => {
    step(1);
    if (k >= HOLD_POSITIONS.length) { showResult(); return; }
    const [short, name, where] = HOLD_POSITIONS[k];
    const [bar, fill] = timeBar();
    const phase = h("span", { class: "wizard-phase" }, "Move there");
    const results = h("ol", { class: "hold-list" }, HOLD_POSITIONS.map(([, nm], j) => h("li", { class: j < k ? "done" : j === k ? "current" : "" }, nm, h("span", {}, held[j] === null ? "" : String(Math.round(held[j]))))));
    body.replaceChildren(
      h("div", { class: "wizard-now" }, h("span", { class: "wizard-big" }, name), phase, h("span", { class: "hint" }, "reading "), live),
      h("p", { class: "lead-sm" }, `Put the pedal ${where}, and hold it still.`),
      bar, results,
      h("p", { class: "hint" }, `${k + 1} of ${HOLD_POSITIONS.length}. The pedal's display says ${short}. Four seconds each: the last two and a half count.`),
      buttons(h("button", { onclick: () => { run.skip = true; } }, "Skip: use the sweep only")));
    pedalSays(short);
    run.skip = false;
    const got = await collect(HOLD_MS, (raw, el) => {
      if (run.skip) run.stop = true;
      live.textContent = String(raw);
      fill.style.width = `${Math.min(100, (100 * el) / HOLD_MS)}%`;
      fill.classList.toggle("holding", el >= SETTLE_MS);
      phase.textContent = el >= SETTLE_MS ? `Hold still… ${Math.max(0, Math.ceil((HOLD_MS - el) / 1000))}` : "Move there";
    });
    if (run.skip) { run.stop = false; run.skip = false; held = [null, null, null, null, null]; pedalSays(""); showResult(); return; }
    if (run.stop) return;
    const still = got.filter(([, el]) => el >= SETTLE_MS).map(([v]) => v);
    held[k] = still.length ? median(still) : null;
    doHold(k + 1);
  };

  const showResult = () => {
    step(2);
    pedalSays("");
    let cal;
    try {
      cal = calibrate({ sweep, held });
    } catch (e) {
      body.replaceChildren(h("ul", { class: "wizard-warn bad" }, h("li", {}, `Cannot calibrate: ${e.message}. Try again, moving the pedal all the way.`)),
        buttons(h("button", { class: "primary", onclick: showSweepIntro }, "Start again")));
      return;
    }
    const before = expSettings(sec, row);
    const after = settingsOf((col) => ({ Min_ADC: cal.min, Max_ADC: cal.max, Middle_Points: cal.mid, Curve: cal.curve, Invert: cal.invert ? "Y" : "N" }[col] ?? cell(sec, row, col)));
    const quarters = held.slice(1, 4).every((v) => v !== null) ? held.slice(1, 4) : [0.25, 0.5, 0.75].map((x) => taper(Math.min(cal.heel, cal.toe), Math.max(cal.heel, cal.toe), cal.k, cal.invert ? 1 - x : x));
    const at = (c) => quarters.map((r) => toMidi(c, r)).join(" · ");
    const old = (col) => cell(sec, row, col) || "—";
    const tr = (name, was, now) => h("tr", { class: String(was) === String(now) ? "" : "changed" }, h("td", {}, name), h("td", {}, String(was)), h("td", {}, String(now) || "—"));
    const needsNewer = cal.mid && !versionAtLeast(state.version, 1, 41);
    body.replaceChildren(
      h("div", { class: "result-grid" },
        h("div", {},
          h("table", { class: "grid result-table" },
            h("thead", {}, h("tr", {}, h("th", {}), h("th", {}, "Now"), h("th", {}, "Calibrated"))),
            h("tbody", {},
              tr("Heel reading", old("Min_ADC"), cal.min),
              tr("Toe reading", old("Max_ADC"), cal.max),
              tr("Readings at ¼ ½ ¾", old("Middle_Points"), cal.mid || "—"),
              tr("Curve", old("Curve"), cal.curve),
              tr("Invert", yes(cell(sec, row, "Invert")) ? "Y" : "N", cal.invert ? "Y" : "N"),
              tr("Sends where you held ¼ ½ ¾", at(before), at(after)))),
          h("p", { class: "hint" }, cal.linear
            ? "The pedal rises about evenly: the heel and toe readings are enough, no middle points needed."
            : `The pedal does not rise evenly (shape ${cal.k.toFixed(3)}, 1 is even; fit within ${Math.round(cal.rms)} counts): the middle points make each quarter of the travel a quarter of the range.`),
          cal.invert ? h("p", { class: "hint" }, "It reads higher at the heel than at the toe, so Invert is ticked.") : null,
          needsNewer ? h("p", { class: "wizard-warn" }, `Middle points need firmware 1.41 or later; the pedal runs ${state.version}. Update it, or it ignores them.`) : null),
        h("div", { class: "chart-box" }, calChart(before, after, HOLD_POSITIONS.map(([s], j) => [s, held[j]])),
          h("p", { class: "hint" }, "What each reading of the jack sends, now and calibrated; the lines are the positions you held."))),
      h("p", { class: "hint" }, "Apply puts these in the configuration open here, marked as changed. Then Write to pedal, and Check."),
      buttons(h("button", { onclick: showSweepIntro }, "Start again"),
        h("button", { class: "primary", onclick: () => {
          setCell(sec, row, "Min_ADC", String(cal.min));
          setCell(sec, row, "Max_ADC", String(cal.max));
          setCell(sec, row, "Middle_Points", cal.mid);
          setCell(sec, row, "Curve", cal.curve);
          setCell(sec, row, "Invert", cal.invert ? "Y" : "N");
          close();
          render();
          toast(`EXP${n} calibrated in the configuration. Write to pedal, then Check.`);
        } }, "Apply")));
  };

  showSweepIntro();
}

// After writing: a sweep that counts the values the pedal sends, and flags jumps
async function checkSweepView(box, index, n) {
  const [bar, fill] = [h("div", { class: "time-bar" }), h("div", { class: "time-fill" })];
  bar.append(fill);
  const left = h("strong", {}, "10");
  box.hidden = false;
  box.replaceChildren(h("p", {}, "Sweep the pedal slowly, heel to toe and back, for ", left, " seconds."),
    bar, state.dirty ? h("p", { class: "hint" }, "The configuration open has changes the pedal does not have: the check measures what the pedal holds.") : null);
  pedalSays("CHECK");
  const values = [];
  await new Promise((resolve) => {
    const start = performance.now();
    const stop = onPedals((p, t) => {
      if (!box.isConnected) { stop(); resolve(); return; }
      const el = t - start;
      values.push(p[index][1]);
      left.textContent = String(Math.max(0, Math.ceil((SWEEP_MS - el) / 1000)));
      fill.style.width = `${Math.min(100, (100 * el) / SWEEP_MS)}%`;
      if (el >= SWEEP_MS) { stop(); resolve(); }
    });
    if (!state.pedal) { stop(); resolve(); }
  });
  pedalSays("");
  if (!box.isConnected) return;
  if (!values.length) { box.replaceChildren(h("p", { class: "wizard-warn bad" }, "No reading came from the pedal.")); return; }
  const c = checkValues(values);
  const good = !c.jumps.length && c.lo === 0 && c.hi === 127 && c.distinct >= 30;
  const shown = c.sequence.length > 48 ? [...c.sequence.slice(0, 24), "…", ...c.sequence.slice(-23)] : c.sequence;
  box.replaceChildren(
    h("p", { class: good ? "wizard-ok" : "wizard-warn" }, good
      ? `EXP${n} looks right: ${c.distinct} different values, from 0 to 127, no jumps.`
      : [`${c.distinct} different values, from ${c.lo} to ${c.hi}.`,
        c.lo > 0 || c.hi < 127 ? " It does not reach both ends: calibrate again, or sweep all the way." : "",
        c.jumps.length ? ` ${c.jumps.length} jump${c.jumps.length > 1 ? "s" : ""} wider than 20: ${c.jumps.slice(0, 4).map(([a, b]) => `${a} → ${b}`).join(", ")}. A quick sweep jumps too: if it does again slowly, calibrate.` : "",
        c.distinct < 30 && !c.jumps.length ? " Few values: sweep more slowly, or calibrate." : ""].join("")),
    h("p", { class: "check-seq" }, shown.join(" ")),
    h("button", { onclick: () => checkSweepView(box, index, n) }, "Check again"));
}

// --- Bank switches -------------------------------------------------------------
function renderBankSwitch(main) {
  main.append(h("p", { class: "hint" }, "Page and Page+MIDI step through banks as pages in bank or setlist order. Bank+MIDI, Page+MIDI and MIDI only run these switch commands. All modes ignore Bank commands in these lists. With MIDI only, a label on the short press puts the switch on the screen, five cells to a row, and Momentary when held sends the short list as the switch goes down and lets it go on release: a toggle held goes back as it was (firmware 1.42; not with a long press list)."));
  for (const [sw, press] of [["Down", "Short"], ["Down", "Long"], ["Up", "Short"], ["Up", "Long"]]) {
    const r = rowLater("BankSwitch_Settings", { Switch: sw, Press: press });
    const label = press === "Short"
      ? h("div", { class: "fields" }, labelled("Label", fieldControl({ kind: "text", max: 4, display: true },
        () => cell(r.sec, r.row, "Label"), (v) => setCell(r.sec, r.row, "Label", v))),
        h("label", { class: "check" }, fieldControl({ kind: "check" },
          () => cell(r.sec, r.row, "Momentary_Hold"), (v) => setCell(r.sec, r.row, "Momentary_Hold", v)),
          "Momentary when held"))
      : null;
    main.append(h("section", { class: "card" }, h("h3", {}, `Bank ${sw}, ${press.toLowerCase()} press`), label, commandList(`Switch ${sw} ${press}`, r.sec, r.row, state.schema.commandTypes)));
  }
}

// --- Simple tables ---------------------------------------------------------------
function table(sec, rows, keyCol, keyLabel, fields) {
  return h("table", { class: "grid" },
    h("thead", {}, h("tr", {}, h("th", {}, keyLabel), fields.map((f) => h("th", {}, f.label)))),
    h("tbody", {}, rows.map((row) => h("tr", {}, h("td", { class: "key" }, cell(sec, row, keyCol)),
      fields.map((f) => h("td", {}, named(fieldControl(f, () => cell(sec, row, f.col), (v) => setCell(sec, row, f.col, v)), `${f.label}, ${keyLabel} ${cell(sec, row, keyCol)}`)))))));
}

function renderSysex(main) {
  const { sec, rows } = rowsLater(state.config, "SysEx_Strings", "Index", 16, ["Bytes"]);
  main.append(h("div", { class: "sysex" }, h("p", { class: "hint" }, "Up to 23 bytes each, in hex without F0 and F7, for example 41 10 42 12. VV is where a value goes, and CS, last, a Roland checksum. A SysEx command sends one by its number."),
    table(sec, rows, "Index", "#", state.schema.sectionColumns.SysEx_Strings)));
}

// The setlists of the Setlist section, {1..4: {name, banks}}: banks by
// position, "" where there is none. A row's List is 1 when empty.
function setlistsOf(sec) {
  const lists = {};
  for (let n = 1; n <= state.schema.setlistCount; n++) lists[n] = { name: "", banks: Array(state.schema.setlistMax).fill("") };
  for (const row of sec ? sec.rows : []) {
    const list = lists[Number(cell(sec, row, "List") || 1)];
    if (!list) continue;
    if (cell(sec, row, "Name")) list.name = cell(sec, row, "Name");
    const pos = Number(cell(sec, row, "Position")), bank = cell(sec, row, "Bank_Number");
    if (bank !== "" && pos >= 1 && pos <= state.schema.setlistMax) list.banks[pos - 1] = bank;
  }
  return lists;
}

// Back into the section, with List and Name only when they are used, as the
// tools write it
function writeSetlists(lists) {
  const used = Object.entries(lists);
  const several = used.some(([n, l]) => n !== "1" && l.banks.some((b) => b !== ""));
  const named = used.some(([, l]) => l.name);
  const columns = ["Position", "Bank_Number", ...(several || named ? ["List"] : []), ...(named ? ["Name"] : [])];
  const rows = [];
  for (const [n, l] of used) {
    const songs = l.banks.map((b, i) => [String(i + 1), b]).filter(([, b]) => b !== "");
    if (l.name && !songs.length) songs.push(["", ""]);
    songs.forEach(([pos, bank], i) => rows.push(columns.map((c) => ({ Position: pos, Bank_Number: bank, List: n, Name: i ? "" : l.name }[c]))));
  }
  state.config.Setlist = { columns, rows };
  changed();
}

function renderSetlist(main) {
  const lists = setlistsOf(section("Setlist"));
  const n = state.setlist || 1, list = lists[n];
  const picks = h("div", { class: "subtabs" }, Object.keys(lists).map((k) => h("button", {
    class: String(n) === k ? "active" : "", "aria-pressed": String(n) === k ? "true" : "false",
    onclick: () => { state.setlist = Number(k); render(); },
  }, `Setlist ${k}`)));
  const name = h("input", { type: "text", maxlength: state.schema.setlistNameLen, value: list.name, "aria-label": `Name of setlist ${n}`, placeholder: "no name" });
  // The same setting as in the Global tab: with it off, a setlist does nothing
  const follow = h("input", { type: "checkbox", checked: yes(globalValue("Setlist_Mode")) });
  const off = h("p", { class: "hint" }, "Off: Bank Up and Bank Down go through every bank by its number, whatever is in the setlists.");
  off.hidden = follow.checked;
  follow.addEventListener("change", () => {
    const r = rowLater("Global_Settings", { Label: "Setlist_Mode" });
    setCell(r.sec, r.row, "Value", follow.checked ? "Y" : "N");
    off.hidden = follow.checked;
  });
  name.addEventListener("change", () => { list.name = name.value.trim(); writeSetlists(lists); });
  main.append(h("p", { class: "hint" }, "The order Bank Up and Bank Down follow. Up to four, one for each show: the pedal follows the first until a Bank command with the action Setlist picks another, and shows its name as it does."),
    h("label", { class: "check" }, follow, "Follow the setlist"), off,
    h("div", { class: "setlist-head" }, picks, h("label", { class: "field" }, "Name ", name),
      h("button", { onclick: () => importSetlist(n, list.name), title: "A setlist exported from BandHelper, OnSong or AbleSet, or a text file with a song a line" }, "Import setlist"),
      h("button", { onclick: () => songMidi(n), title: "The MIDI each song sends from BandHelper or OnSong when it is loaded: the pedal goes to its bank and shows its title" }, "Song MIDI")),
    setlistTable(n, lists));
}

// The positions of setlist n: the bank of each, and its song moved, taken out
// or given room above (#256). The rows stay and what they hold changes, so the
// focus is never lost.
function setlistTable(n, lists) {
  const list = lists[n];
  const spec = state.schema.sectionColumns.Setlist[0];
  const button = (text, label, what) => h("button", { title: label, onclick: what }, text);
  const trs = [];
  const rows = list.banks.map((_, i) => {
    const row = {
      pick: named(fieldControl(spec, () => list.banks[i], (v) => { list.banks[i] = v; writeSetlists(lists); show(); }),
        `${spec.label}, setlist ${n} position ${i + 1}`),
      song: h("td", { class: "song" }),
      grip: h("td", { class: "key" }, String(i + 1)),
      up: button("↑", "Move up", () => put(setlist.move(list.banks, i, i - 1), i - 1, "up")),
      down: button("↓", "Move down", () => put(setlist.move(list.banks, i, i + 1), i + 1, "down")),
      insert: button("+", "Insert a song here", () => put(setlist.insert(list.banks, i), i, "pick")),
      remove: button("×", "Remove", () => put(setlist.remove(list.banks, i), i, "remove")),
    };
    row.tr = h("tr", {}, row.grip, h("td", {}, row.pick), row.song,
      h("td", { class: "moves" }, row.up, row.down, row.insert, row.remove));
    dragSong(row.grip, i, trs, () => setlist.last(list.banks), (to) => put(setlist.move(list.banks, i, to), to, "pick"));
    return row;
  });
  trs.push(...rows.map((r) => r.tr));

  function show() {
    rows.forEach((row, i) => {
      const b = list.banks[i], may = setlist.can(list.banks, i);
      const title = b === "" ? "" : bankTitle(Number(b));
      row.pick.value = b;
      row.song.textContent = title;       // the bank's name and info line, as the running order reads
      row.tr.classList.toggle("empty", b === "");
      row.grip.title = b === "" ? "" : "Drag to move the song";
      for (const [k, says] of [["up", "Move up"], ["down", "Move down"], ["insert", "Insert a song before"], ["remove", "Remove"]]) {
        row[k].disabled = !may[k];
        row[k].setAttribute("aria-label", `${says}, position ${i + 1}${title ? `, ${title}` : ""}`);
      }
      row.tr.classList.toggle("after", !may.remove);
    });
  }

  // The new order, and the focus on the song that moved, to go on moving it
  function put(banks, i, focus) {
    noteChange();                         // what was changed just before is a step of its own
    list.banks = banks;
    writeSetlists(lists);
    show();
    const row = rows[i];
    [row[focus], row.up, row.down, row.pick].find((el) => !el.disabled).focus();
  }

  show();
  return h("table", { class: "grid setlist" },
    h("thead", {}, h("tr", {}, h("th", {}, "Position"), h("th", {}, spec.label), h("th", {}, "Song"), h("th", {}))),
    h("tbody", {}, trs));
}

// A song dragged by its position, with a mouse or a finger: a line shows where
// it would go, the page scrolls at its edges and Escape leaves it where it was
function dragSong(grip, from, trs, last, drop) {
  let to = null, y = 0;
  const mark = () => trs.forEach((tr, i) => {
    tr.classList.toggle("dragged", to !== null && i === from);
    tr.classList.toggle("drop-above", to !== null && i === to && to < from);
    tr.classList.toggle("drop-below", to !== null && i === to && to > from);
  });
  const aim = () => {
    const under = trs.findIndex((tr) => y < tr.getBoundingClientRect().bottom);
    to = Math.min(under < 0 ? trs.length - 1 : under, last());
    mark();
  };
  const scroll = (before) => (now) => {
    if (to === null || !grip.isConnected) return;
    const way = y < 60 ? -1 : y > window.innerHeight - 60 ? 1 : 0;
    if (way) { window.scrollBy(0, way * Math.min(40, (now - before) / 2)); aim(); }
    requestAnimationFrame(scroll(now));
  };
  const escape = (e) => { if (e.key === "Escape") { e.preventDefault(); end(); } };
  const end = () => { to = null; mark(); document.removeEventListener("keydown", escape); };
  grip.addEventListener("pointerdown", (e) => {
    if (e.button || to !== null || trs[from].classList.contains("empty")) return;
    e.preventDefault();
    grip.setPointerCapture(e.pointerId);
    document.addEventListener("keydown", escape);
    y = e.clientY;
    to = from;
    mark();
    requestAnimationFrame(scroll(performance.now()));
  });
  grip.addEventListener("pointermove", (e) => { if (to !== null) { y = e.clientY; aim(); } });
  grip.addEventListener("pointerup", () => { const at = to; end(); if (at !== null && at !== from) drop(at); });
  grip.addEventListener("lostpointercapture", end);     // let go some other way: nothing moves
}

function renderCombos(main) {
  const sec = sectionLater(state.config, "Combo_Settings", state.schema.comboColumns);
  const fields = state.schema.sectionColumns.Combo_Settings;
  main.append(h("p", { class: "hint" }, "Two switches pressed together run another button's list. Switches: two of 1-4, A-D, e.g. 3+4. In bank: a number or All."),
    sec.rows.length ? h("div", { class: "table-scroll" }, h("table", { class: "grid" },
      h("thead", {}, h("tr", {}, h("th", {}, "#"), fields.map((f) => h("th", {}, f.label)), h("th", {}))),
      h("tbody", {}, sec.rows.map((row, i) => h("tr", {}, h("td", { class: "key" }, String(i + 1)),
        fields.map((f) => h("td", {}, named(fieldControl(f, () => cell(sec, row, f.col), (v) => setCell(sec, row, f.col, v)), `${f.label}, combo ${i + 1}`))),
        h("td", {}, h("button", { "aria-label": `Remove combo ${i + 1}`, onclick: () => { sec.rows.splice(i, 1); changed(); render(); } }, "Remove"))))))) : h("p", {}, "No combos yet."),
    h("button", {
      disabled: sec.rows.length >= state.schema.comboCount,
      onclick: () => { sec.rows.push(sec.columns.map((c) => ({ Switches: "1+2", Bank: "All", Run_Bank: "0", Run_Button: "1", Run_List: "Short" }[c] ?? ""))); changed(); render(); },
    }, "Add a combo"));
}

// One card per entry: what it matches, then what it becomes. The fields shown
// follow the types, so a change of type draws the card again.
function renderMidiMap(main) {
  const sec = sectionLater(state.config, "MidiMap_Settings", state.schema.midiMapColumns);
  const fields = state.schema.sectionColumns.MidiMap_Settings;
  const shown = (f, row) => !f.when || Object.entries(f.when).every(([c, vals]) => vals.includes(cell(sec, row, c)));
  const control = (f, row) => {
    const ctl = fieldControl(f, () => cell(sec, row, f.col), (v) => {
      setCell(sec, row, f.col, v);
      // A Run needs a bank and a button, and an entry that was not one has none
      if (f.col === "Out_Type" && v === "Run") {
        if (cell(sec, row, "Run_Bank") === "") setCell(sec, row, "Run_Bank", "0");
        if (cell(sec, row, "Run_Button") === "") setCell(sec, row, "Run_Button", "1");
      }
      if (f.col.endsWith("_Type")) render();
    });
    return f.kind === "check" ? h("label", { class: "check" }, ctl, f.label) : labelled(f.label, ctl);
  };
  const part = (row, prefix, title) => h("div", { class: "fields" }, h("strong", { class: "map-part" }, title),
    fields.filter((f) => prefix.some((p) => f.col.startsWith(p)) && shown(f, row)).map((f) => control(f, row)));
  main.append(
    h("p", { class: "hint" }, "What a computer sends over USB, turned into what the device on the DIN output wants: another type, channel, number or value range (from 127 to 0 turns it round, one value alone always sends it), or a button's list, run as a Macro runs it. Every entry that matches acts. Empty number: any, or the same. Needs firmware 0.90."),
    ...sec.rows.map((row, i) => h("section", { class: "card" },
      h("h3", {}, `Entry ${i + 1} `, h("button", { "aria-label": `Remove entry ${i + 1}`, onclick: () => { sec.rows.splice(i, 1); changed(); render(); } }, "Remove")),
      part(row, ["In_"], "When"),
      part(row, ["Out_", "Run_", "Keep"], "Becomes"))),
    ...(sec.rows.length ? [] : [h("p", {}, "No entries yet.")]),
    h("button", {
      disabled: sec.rows.length >= state.schema.midiMapCount,
      onclick: () => {
        const fresh = { In_Type: "PC", Out_Type: "CC", Out_Number: "0", Run_Bank: "0", Run_Button: "1", Run_List: "Short", Keep: "N" };
        sec.rows.push(sec.columns.map((c) => fresh[c] ?? ""));
        changed();
        render();
      },
    }, "Add an entry"));
}

// Every program 0-127 with a box for its name; only the named ones are rows
function renderPresetNames(main) {
  const sec = sectionLater(state.config, "Preset_Names", state.schema.presetNameColumns);
  const rowFor = (p) => sec.rows.find((row) => int(cell(sec, row, "Program")) === p);
  const set = (p, v) => {
    const row = rowFor(p);
    if (!v) {
      if (row) { sec.rows.splice(sec.rows.indexOf(row), 1); changed(); }
      return;
    }
    if (row) { setCell(sec, row, "Name", v); return; }
    const fresh = sec.columns.map(() => "");
    fresh[col(sec, "Program")] = String(p);
    fresh[col(sec, "Name")] = v;
    sec.rows.push(fresh);
    sec.rows.sort((a, b) => int(cell(sec, a, "Program")) - int(cell(sec, b, "Program")));
    changed();
  };
  const spec = { kind: "text", max: state.schema.presetNameLength, display: true };
  main.append(
    h("p", { class: "hint" }, "A name for each program of your device, up to 8 characters. A label, a bank name or an info line with $N shows the name of the program it stands for instead of its number: put $N on a PCInc button and it shows the preset you are on. Needs firmware 1.20."),
    h("div", { class: "presets" }, Array.from({ length: state.schema.presetNameCount }, (_, p) =>
      labelled(String(p), fieldControl(spec, () => cell(sec, rowFor(p), "Name"), (v) => set(p, v))))));
}

// --- Files -----------------------------------------------------------------
async function openFile() {
  if (state.busy || !(await confirmDiscard())) return;
  const input = h("input", { type: "file", accept: ".csv,text/csv" });
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    try {
      setConfig(state.tools.csvToSections(new Uint8Array(await file.arrayBuffer())), file.name);
      toast(`Opened ${file.name}`);
    } catch (e) {
      toast(`Cannot open ${file.name}: ${e.message}`, "error");
    }
  });
  input.click();
}

async function openDemo() {
  if (state.busy || !(await confirmDiscard())) return;
  try {
    setConfig(state.tools.csvToSections(await state.tools.fetchFile("demo-all-features.csv")), "demo-all-features.csv");
  } catch (e) {
    toast(`Cannot open the demo: ${e.message}. Check the internet connection and try again.`, "error");
  }
}

async function openBlank() {
  if (state.busy || !(await confirmDiscard())) return;
  setConfig(state.tools.blank(), "");
}

// The templates that come with the tools (python/templates), one per device:
// templates/index.json lists them, since a web server lists no folder. Up to
// four devices, each on its channel, make one configuration (lib/rigWizard.py)
async function openTemplate() {
  if (state.busy || !(await confirmDiscard())) return;
  let names, titles;
  try {
    names = JSON.parse(new TextDecoder().decode(await state.tools.fetchFile("templates/index.json"))).map((n) => n.replace(/\.csv$/, ""));
    titles = state.tools.rigTitles(names);
  } catch (e) {
    toast(`Cannot list the templates: ${e.message}. Check the internet connection and try again.`, "error");
    return;
  }
  const order = [...names].sort((a, b) => titles[a].localeCompare(titles[b]));
  const channels = () => h("select", {}, Array.from({ length: 16 }, (_, i) => h("option", { value: String(i + 1) }, String(i + 1))));
  const rows = [0, 1, 2, 3].map((i) => {
    const device = h("select", {}, [...(i ? [h("option", { value: "" }, "—")] : []), ...order.map((n) => h("option", { value: n }, titles[n]))]);
    const channel = channels();
    channel.value = String(i + 1);
    const follow = h("input", { type: "checkbox", checked: true });
    return { device, channel, follow, el: h("div", { class: "rig-row" },
      named(device, i ? `Device ${i + 1}` : "Main device"), named(channel, `Channel of device ${i + 1}`),
      i ? h("label", { class: "check" }, follow, " changes preset with the banks") : null) };
  });
  // Two devices on one channel: said here, so nothing picked is lost
  const clash = h("p", { class: "problem", role: "alert", hidden: true });
  const check = () => {
    const seen = {};
    let said = "";
    for (const r of rows) {
      r.el.classList.toggle("unused", !r.device.value);
      if (!r.device.value) continue;
      if (seen[r.channel.value]) said = `${titles[r.device.value]} and ${seen[r.channel.value]} are both on channel ${r.channel.value}: give each device a channel of its own.`;
      seen[r.channel.value] = titles[r.device.value];
    }
    clash.textContent = said;
    clash.hidden = !said;
    return !said;
  };
  for (const r of rows) for (const el of [r.device, r.channel]) el.addEventListener("change", check);
  check();
  if (!(await confirmDialog("Start from your rig", [
    h("p", { class: "hint" }, "The main device first, then up to three more, each on the MIDI channel it is set to. The main device’s template makes the configuration; each of the others brings its footswitches or looper in a bank of its own."),
    h("div", { class: "rig" }, h("div", { class: "rig-row rig-head" }, h("span", {}, "Device"), h("span", {}, "Channel")), ...rows.map((r) => r.el)), clash,
    h("p", { class: "hint" }, "Everything goes out of both USB and DIN, so each device needs a channel of its own. Change it all as you like afterwards, and save it under your own name.")], "Make it", check))) return;
  const picked = rows.filter((r) => r.device.value);
  try {
    const parts = await Promise.all(picked.map(async (r) => ({
      template: r.device.value, channel: r.channel.value, follow: r.follow.checked,
      csv: new TextDecoder().decode(await state.tools.fetchFile(`templates/${r.device.value}.csv`)),
    })));
    const rig = state.tools.buildRig(parts);
    setConfig(rig.sections, "");
    state.dirty = parts.length > 1 || parts[0].channel !== "1";
    if (state.dirty) state.clean = null;
    renderToolbar();
    await infoDialog(parts.length > 1 ? "Your rig" : `The ${titles[parts[0].template]} template`, [
      h("p", {}, "Set up on the devices:"),
      h("ul", {}, rig.notes.map((n) => h("li", {}, n[0].toUpperCase() + n.slice(1) + ".")))]);
  } catch (e) {
    toast(`Cannot make that configuration: ${e.message}`, "error");
  }
}

function saveCsv() {
  const problem = checkConfig();
  if (problem) { toast("Fix the configuration first: " + problem, "error"); return; }
  const name = state.fileName && !/^demo-all-features/.test(state.fileName) ? state.fileName : `${configName().replace(/[^\w-]+/g, "_")}.csv`;
  download(name, "﻿" + state.tools.sectionsToCsv(state.config));
  state.fileName = name;
  state.dirty = false;
  noteChange();
  state.clean = undo.current;
  renderToolbar();
}

// The configuration in a link (share.js): opening it loads the configuration
async function shareConfig() {
  const problem = checkConfig();
  if (problem) { toast("Fix the configuration first: " + problem, "error"); return; }
  let link;
  try {
    link = await shareLink(location.href, state.tools.sectionsToCsv(state.config));
  } catch (e) {
    toast(`Cannot make the link: ${e.message}`, "error");
    return;
  }
  const field = h("textarea", { class: "share-link", readonly: true, rows: 4, onfocus: (e) => e.target.select() }, link);
  const copy = h("button", { class: "primary", onclick: async () => {
    try {
      await navigator.clipboard.writeText(link);
      copy.textContent = "Copied";
    } catch {
      field.focus();
      toast("Copy the selected link by hand", "error");
    }
  } }, "Copy the link");
  const share = navigator.share
    ? h("button", { onclick: () => navigator.share({ title: configName(), url: link }).catch(() => {}) }, "Share…")
    : null;
  const kb = (link.length / 1024).toFixed(1);
  const dlg = h("dialog", { class: "dialog" },
    h("h3", {}, `Share “${configName()}”`),
    h("p", {}, "Whoever opens this link gets the configuration open in the configurator, to look at, change, save or write to their pedal. It is all in the link, bank notes and setlists too: nothing is uploaded anywhere."),
    field,
    h("p", { class: "hint" }, `${kb} KB long.${link.length > 8000 ? " Some chats and forums cut links this long: if it arrives cut short, send the CSV file instead." : ""}`),
    h("div", { class: "dialog-buttons" },
      h("button", { onclick: () => dlg.close() }, "Close"), share, copy));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

// A configuration in the page's address, from a shared link
async function openLinked() {
  let csv;
  try {
    csv = await linkedCsv(location.hash);
  } catch (e) {
    toast(`Cannot open the shared configuration: ${e.message}. Ask for the link again, or for the CSV file.`, "error");
    return;
  }
  if (!csv || state.busy || !(await confirmDiscard())) return;
  try {
    setConfig(state.tools.csvToSections(csv), "");
    toast(`Opened the shared configuration “${configName()}”`);
  } catch (e) {
    toast(`Cannot open the shared configuration: ${e.message}`, "error");
    return;
  }
  // The address back to the plain page: a reload then keeps no stale copy
  history.replaceState(null, "", location.pathname + location.search);
}

// A bank as a song file, to load into a bank of any configuration (lib/songFile.py)
function saveSong() {
  const problem = checkConfig();
  if (problem) { toast("Fix the configuration first: " + problem, "error"); return; }
  try {
    const { name, text } = state.tools.saveSong(state.config, state.bank);
    download(name, "\ufeff" + text);
  } catch (e) {
    toast(`Bank ${state.bank} cannot be saved as a song: ${e.message}`, "error");
  }
}

function loadSong() {
  const bank = state.bank;
  const input = h("input", { type: "file", accept: ".csv,text/csv" });
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    let loaded;
    try {
      loaded = state.tools.loadSong(state.config, new Uint8Array(await file.arrayBuffer()), bank);
    } catch (e) {
      toast(`${file.name} does not go into bank ${bank}: ${e.message}`, "error");
      return;
    }
    const notes = loaded.notes.map((n) => n[0].toUpperCase() + n.slice(1) + ".");
    if (!(await confirmDialog("Load song", [`Replace everything in bank ${bank}, its name included, with ${file.name}?`,
      ...(notes.length ? [h("ul", {}, notes.map((n) => h("li", {}, n)))] : [])], "Load"))) return;
    state.config = loaded.sections;
    state.bank = bank;
    changed();
    render();
    toast(`${file.name} is in bank ${bank}`);
  });
  input.click();
}

// A setlist exported from another app, as setlist n: each song to the bank
// carrying its name, or to a free bank named after it (lib/setlistImport.py)
function importSetlist(n, name) {
  const input = h("input", { type: "file", accept: ".csv,.txt,.tsv,.html,.htm,text/csv,text/plain,text/html" });
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    let done;
    try {
      done = state.tools.importSetlist(state.config, new Uint8Array(await file.arrayBuffer()), file.name, n,
        name || file.name.replace(/\.[^.]*$/, ""), true, true);
    } catch (e) {
      toast(`${file.name} cannot be imported: ${e.message}`, "error");
      return;
    }
    const found = done.places.filter((p) => p[2] === "found").length;
    const fresh = done.places.filter((p) => p[2] === "new");
    const notes = done.notes.map((t) => t[0].toUpperCase() + t.slice(1) + ".");
    const said = `${done.places.length} songs: ${found} found in a bank by name` +
      (fresh.length ? `, ${fresh.length} in free banks named after them (${fresh.slice(0, 6).map((p) => `${p[1]} ${p[0]}`).join(", ")}${fresh.length > 6 ? "…" : ""})` : "") + ".";
    if (!(await confirmDialog("Import setlist", [`Replace setlist ${n} with ${file.name}?`, said,
      ...(notes.length ? [h("ul", {}, notes.map((t) => h("li", {}, t)))] : [])], "Import"))) return;
    state.config = done.sections;
    state.setlist = n;
    changed();
    render();
    toast(`${file.name} is setlist ${n}`);
  });
  input.click();
}

// The MIDI BandHelper or OnSong sends as each song loads, in hex: the change to
// its bank, by Change bank from MIDI, and its title on the display (#238, #251)
function songMidi(n) {
  let done;
  try {
    done = state.tools.songMidi(state.config, null, "", n);
  } catch (e) {
    toast(`No MIDI for setlist ${n}: ${e.message}`, "error");
    return;
  }
  const rows = h("tbody"), notes = h("ul"), from = h("p", { class: "hint" });
  const fill = (what) => {
    from.textContent = what;
    rows.replaceChildren(...done.rows.map(([title, bank, place, hex], i) => h("tr", {},
      h("td", { class: "key" }, String(i + 1)),
      h("td", {}, title, h("br"), h("small", {}, bank === null ? "no bank" : `bank ${bank}` + (place === null ? "" : `, song ${place + 1}`))),
      h("td", {}, h("code", { class: "hex" }, hex)),
      h("td", {}, h("button", { onclick: async () => { await navigator.clipboard.writeText(hex); toast(`${title} copied`); } }, "Copy")))));
    notes.replaceChildren(...done.notes.map((t) => h("li", {}, t[0].toUpperCase() + t.slice(1) + ".")));
  };
  fill(done.rows.length ? `The songs of setlist ${n}, titled by their banks' names.`
    : `Setlist ${n} has no songs: pick a setlist file, or put songs in it first.`);
  const input = h("input", { type: "file", accept: ".csv,.txt,.tsv,.html,.htm,text/csv,text/plain,text/html" });
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    try {
      done = state.tools.songMidi(state.config, new Uint8Array(await file.arrayBuffer()), file.name, n);
      fill(`The songs of ${file.name}, each found in a bank by its name.`);
    } catch (e) {
      toast(`${file.name} cannot be read: ${e.message}`, "error");
    }
  });
  const dlg = h("dialog", { class: "dialog wide" },
    h("h3", {}, "Song MIDI"),
    h("p", {}, "Paste a song's line into BandHelper (a MIDI preset's Raw MIDI field) or OnSong (the song's MIDI: a Program or Control event for the bank, then a SysEx one for the title), so loading the song takes the pedal to its bank and writes its title on the display. Bank and title together need firmware 1.64; before it, the bank's own name shows."),
    from, notes,
    h("table", { class: "grid song-midi" }, h("thead", {}, h("tr", {}, h("th", {}, "#"), h("th", {}, "Song"), h("th", {}, "MIDI"), h("th", {}))), rows),
    h("div", { class: "dialog-buttons" },
      h("button", { onclick: () => input.click(), title: "A setlist exported from BandHelper, OnSong or AbleSet, with the songs' full titles" }, "From a setlist file…"),
      h("button", { onclick: () => download(`setlist-${n}-midi.txt`, done.text, "text/plain") }, "Download"),
      h("button", { class: "primary", onclick: () => dlg.close() }, "Close")));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

// --- Many banks at once (#209) -----------------------------------------------------
function bankChoice(selected, label) {
  return named(h("select", {}, [...Array(state.schema.numBanks)].map((_, b) =>
    h("option", { value: String(b), selected: b === selected }, bankName(b) ? `${b} ${bankName(b)}` : String(b)))), label);
}

// The button in the editor made the same in a range of banks, the same switch each time
async function copyToBanks() {
  const bank = state.bank, button = state.button;
  const first = bankChoice(Math.min(bank + 1, state.schema.numBanks - 1), "First bank");
  const last = bankChoice(state.schema.numBanks - 1, "Last bank");
  const programs = state.tools.hasProgram(state.config, bank, button);
  const countUp = h("input", { type: "checkbox", disabled: !programs });
  const example = h("span", { class: "hint" });
  const say = () => {
    const a = int(first.value), b = int(last.value);
    example.textContent = programs
      ? `Each program goes up one a bank at a time, counted from bank ${bank}: a PC 10 here sends PC ${10 + Math.min(a, b) - bank} in bank ${Math.min(a, b)}.`
      : "It sends no Program Change, so there is nothing to count up.";
  };
  first.addEventListener("change", say);
  last.addEventListener("change", say);
  say();
  const ok = await confirmDialog(`Copy button ${button} to banks`, [
    `Button ${button} of bank ${bank}, its label, LED mode and flags and its short, long and double press lists, replaces button ${button} of every bank from:`,
    h("div", { class: "bank-range" }, first, h("span", {}, "to"), last),
    h("label", { class: "check" }, countUp, "Count its programs up, one a bank"),
    example,
  ], "Copy");
  if (!ok) return;
  let done;
  try {
    done = state.tools.copyToBanks(state.config, bank, button, int(first.value), int(last.value), countUp.checked);
  } catch (e) {
    toast(`Button ${button} was not copied: ${e.message}`, "error");
    return;
  }
  state.config = done.sections;
  changed();
  render();
  const banks = done.banks;
  toast(`Button ${button} copied to ${banks.length === 1 ? "bank" : "banks"} ${banks.length > 2 ? `${banks[0]}-${banks[banks.length - 1]}` : banks.join(" and ")}`);
}

// A bank's enter list, its Leave part and all, made the same in a range of banks
async function copyEnterToBanks() {
  const bank = state.bank;
  const first = bankChoice(Math.min(bank + 1, state.schema.numBanks - 1), "First bank");
  const last = bankChoice(state.schema.numBanks - 1, "Last bank");
  const countUp = h("input", { type: "checkbox", disabled: !state.tools.enterHasProgram(state.config, bank) });
  const ok = await confirmDialog("Copy the enter list to banks", [
    `What bank ${bank} sends on entering and on leaving it replaces that of every bank from:`,
    h("div", { class: "bank-range" }, first, h("span", {}, "to"), last),
    h("label", { class: "check" }, countUp, "Count its programs up, one a bank"),
    h("span", { class: "hint" }, "Or let the pedal count: a Value on Use, Bank above a PC sends the bank's own number (firmware 1.63)."),
  ], "Copy");
  if (!ok) return;
  let done;
  try {
    done = state.tools.copyEnterToBanks(state.config, bank, int(first.value), int(last.value), countUp.checked);
  } catch (e) {
    toast(`The enter list was not copied: ${e.message}`, "error");
    return;
  }
  state.config = done.sections;
  changed();
  render();
  const banks = done.banks;
  toast(`Enter list copied to ${banks.length === 1 ? "bank" : "banks"} ${banks.length > 2 ? `${banks[0]}-${banks[banks.length - 1]}` : banks.join(" and ")}`);
}

const REPLACE_KINDS = ["Any", "PC", "CC", "Note", "PB", "Pressure", "CCInc", "PCInc"];
const NUMBERED = ["PC", "CC", "Note", "CCInc"];
function channelChoice(first, label) {
  return named(h("select", {}, h("option", { value: "" }, first), [...Array(16)].map((_, i) => h("option", { value: String(i + 1) }, String(i + 1)))), label);
}

// Every command of a type, channel and number changed to another, everywhere
async function replaceCommands() {
  if (!state.config || !state.tools) return;
  $("#file-menu").hidePopover?.();
  const kind = named(h("select", {}, REPLACE_KINDS.map((k) => h("option", { value: k }, k === "Any" ? "Any type" : k))), "Type");
  const channel = channelChoice("Any", "Channel");
  const number = named(h("input", { type: "number", min: 0, max: 127, placeholder: "Any" }), "Number");
  const newChannel = channelChoice("Keep", "New channel");
  const newNumber = named(h("input", { type: "number", min: 0, max: 127, placeholder: "Keep" }), "New number");
  const numbered = () => {
    const on = NUMBERED.includes(kind.value);
    number.disabled = newNumber.disabled = !on;
    if (!on) number.value = newNumber.value = "";
  };
  kind.addEventListener("change", numbered);
  numbered();
  const ok = await confirmDialog("Replace commands", [
    "Every command that matches, in every bank and press, on entering a bank, in the global buttons, the power on list, the MIDI map's messages out and the expression pedals, is changed.",
    h("div", { class: "replace-grid" },
      h("span", { class: "field-label" }, "Find"), kind, channel, number,
      h("span", { class: "field-label" }, "Change to"), h("span", {}), newChannel, newNumber),
    h("p", { class: "hint" }, "To move a device to another channel: Any type, its channel, and the new channel. Its output by channel moves too when nothing else uses either channel. An empty channel in a command is channel 1. Undo takes it all back."),
  ], "Replace");
  if (!ok) return;
  let done;
  try {
    done = state.tools.replaceCommands(state.config, kind.value, channel.value, number.value, newChannel.value, newNumber.value);
  } catch (e) {
    toast(`Nothing was replaced: ${e.message}`, "error");
    return;
  }
  if (!done.changed) { toast("No command matches"); return; }
  state.config = done.sections;
  changed();
  render();
  const said = `${done.changed} ${done.changed === 1 ? "command" : "commands"} changed`;
  if (done.outputs) notice(said, `${done.outputs}.`);
  else toast(said);
}

// The configuration as a page to print, in a tab of its own
function cheatSheet() {
  const problem = checkConfig();
  if (problem) { toast("Fix the configuration first: " + problem, "error"); return; }
  const page = state.tools.cheatSheet(state.config, state.deviceChosen);
  const url = URL.createObjectURL(new Blob([page], { type: "text/html" }));
  if (!window.open(url, "_blank")) download(`${configName().replace(/[^\w-]+/g, "_")}.html`, page);
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

// --- The pedal -----------------------------------------------------------------
async function connect() {
  try {
    if (!navigator.requestMIDIAccess) throw new Error(noWebMidi());
    if (!state.midiAccess) {
      state.midiAccess = await navigator.requestMIDIAccess({ sysex: true });
      state.midiAccess.addEventListener("statechange", () => { if (!state.pedal && !state.busy && !state.simulated) setTimeout(() => attach(true), 800); });
    }
    await attach(false);
  } catch (e) {
    if (e.name === "SecurityError" || e.name === "NotAllowedError") {
      notice("The browser did not allow MIDI for this page",
        "The configurator needs MIDI devices with SysEx to talk to the pedal, and the browser remembers a refusal. To allow it: click the icon left of the address bar, open the site settings, set “MIDI devices” (in Chrome “Control and reprogram your MIDI devices”) to Allow, then reload the page.");
    } else {
      toast(e.message || (e.code ? "the browser could not start MIDI" : String(e)), "error");
    }
  }
}

// One at a time: each port of a pedal plugged in says it is there, and two
// attached at once would both listen, the monitor showing everything twice
let attaching = null;
async function attach(quiet) {
  while (attaching) await attaching;
  if (state.pedal) return;
  attaching = attachNow(quiet);
  try { await attaching; } finally { attaching = null; }
}

async function attachNow(quiet) {
  let pedal = null;
  try {
    const simulated = state.simulated;
    pedal = await Pedal.open(simulated ? state.sim.access : state.midiAccess);
    if (simulated) pedal.pause = 0;
    else pedal.onMessage = (msg) => logMessage("USB", msg);
    state.version = await pedal.version();
    try { state.slots = await pedal.useSlot(null); } catch (e) { state.slots = null; }
    pedal.onGone = () => { pedal.close(); if (state.pedal === pedal) { state.pedal = null; state.slots = null; render(); } };
    if (simulated !== state.simulated) { pedal.close(); return; }
    state.pedal = pedal;
    $("#notice").hidden = true;     // whatever stood in the way, it is past
    if (!quiet) toast(simulated ? `Simulated pedal on: firmware ${state.version}` : `Connected: firmware ${state.version}`);
    render();
    if (!simulated) offerNewest();
  } catch (e) {
    if (pedal && state.pedal !== pedal) pedal.close();     // its ports and listeners, or they pile up at every try
    if (quiet) return;
    if (e instanceof Timeout && !state.simulated) {
      notice("The Midi Commander does not answer the configurator",
        "It is there, but it runs another firmware, most likely MeloAudio’s own: this configurator needs this project’s firmware. Install it in the Firmware tab: unplug the pedal, hold Bank Down and D while plugging it in, and it starts in its update mode.",
        "If it runs this project’s firmware already, unplug it and plug it in again.");
      state.tab = "firmware";
      render();
    } else {
      toast(e.message || String(e), "error");
    }
  }
}

// --- The simulated pedal ----------------------------------------------------------
async function simulate() {
  try {
    setBusy("Starting the simulated pedal");
    if (!state.sim) {
      const sim = await Simulator.load();
      sim.access.addEventListener("statechange", (e) => {
        if (e.port.type === "input" && e.port.state === "connected" && state.simulated && !state.pedal) setTimeout(() => attach(true), 50);
      });
      sim.onOutput = (port, msg) => logMessage(port, msg);
      state.sim = sim;
    }
    state.simulated = true;
    state.sim.start();
    // Its ports show up once it has booted, as a pedal's do, and the
    // statechange above attaches it
    if (!await waitFor(() => state.pedal, 10000, 50)) throw new Error("it did not answer");
    toast(`Simulated pedal on: firmware ${state.version}`);
    if (state.pedal && state.slots && !state.slots.valid.length) await demoIntoSimulation();
  } catch (e) {
    toast(`The simulated pedal could not start: ${e.message}`, "error");
    stopSimulation();
  } finally {
    setBusy(null);
    render();
  }
}

// A simulated pedal starts empty: the demo goes in slot 1, as a first look
async function demoIntoSimulation() {
  if (!state.tools) {
    setBusy("Loading the configurator’s Python");
    await waitFor(() => state.tools || state.toolsError, 120000, 300);
    if (!state.tools) {
      notice("The simulated pedal is on, but empty", "The demo is written to it with the configurator’s Python, which " +
        (state.toolsError ? "could not load. Reload the page to try again." : "has not loaded yet. Stop it and try again in a moment."));
      return;
    }
  }
  const packed = state.tools.pack(state.tools.csvToSections(await state.tools.fetchFile("demo-all-features.csv")));
  setBusy("Writing the demo to the simulated pedal");
  const pedal = state.pedal;
  await pedal.useSlot(0);
  await pedal.writeImage(state.version, packed.config, packed.image, () => {}, (d, t) => setBusy("Writing the demo to the simulated pedal", d, t), state.tools.sizes.ext2Offset);
  pedal.reset();
  toast("The simulated pedal holds the demo in slot 1. Write any configuration to it as to the pedal.");
}

function stopSimulation() {
  state.simulated = false;
  const pedal = state.pedal;
  state.pedal = null;
  state.slots = null;
  if (pedal) pedal.close();
  if (state.sim) state.sim.stop();
  render();
}

async function slotName(pedal, slot) {
  await pedal.useSlot(slot);
  const head = await pedal.readSettings(32);
  return String.fromCharCode(...head.slice(16, 32).map((b) => (b >= 32 && b < 127 ? b : 32))).trim();
}

function slotChooser(label, withEmpty) {
  const valid = state.slots ? state.slots.valid : [0];
  const slots = state.slots && !state.slots.single ? [0, 1, 2, 3] : [0];
  const sel = h("select", {}, slots.filter((s) => withEmpty || valid.includes(s)).map((s) =>
    h("option", { value: s }, `Slot ${s + 1}${slots.length > 1 && s === state.slots.active ? " (running)" : ""}${valid.includes(s) ? "" : " (empty)"}`)));
  sel.value = state.slots ? state.slots.active : 0;
  return { sel, el: labelled(label, sel) };
}

async function readFromPedal() {
  if (state.busy || !state.pedal || !(await confirmDiscard())) return;
  const pick = slotChooser("Read", false);
  if (!(await confirmDialog("Read a configuration from the pedal", [pick.el], "Read"))) return;
  const slot = Number(pick.sel.value);
  const pedal = state.pedal;
  if (!pedal) { toast("The pedal was unplugged: connect it and read again", "error"); return; }
  try {
    setBusy(`Reading slot ${slot + 1}`);
    await pedal.useSlot(slot);
    const { data, image } = await pedal.readImage(state.version, state.tools.sizes, (d, t) => setBusy(`Reading slot ${slot + 1}`, d, t));
    setConfig(state.tools.imageToSections(data, image), "");
    pedalHolds(slot);
    toast(`Read slot ${slot + 1}: ${configName()}`);
  } catch (e) {
    toast(`Reading failed: ${e.message}`, "error");
  } finally {
    setBusy(null);
  }
}

// Every slot read first, then saved from a click in a dialog: files downloaded
// after a wait, with no click just before, the browser asks about or blocks
async function backupSlots() {
  if (state.busy || !state.pedal) return;
  const pedal = state.pedal;
  const valid = state.slots ? state.slots.valid : [0];
  if (!valid.length) { toast("No slot holds a configuration: there is nothing to back up."); return; }
  const files = [];
  try {
    for (const slot of valid) {
      setBusy(`Backing up slot ${slot + 1}`);
      await pedal.useSlot(slot);
      const { data, image } = await pedal.readImage(state.version, state.tools.sizes, (d, t) => setBusy(`Backing up slot ${slot + 1}`, d, t));
      const sections = state.tools.imageToSections(data, image);
      const name = (sections.Global_Settings.rows.find((r) => r[0] === "ConfigName") || [, ""])[1].trim() || "configuration";
      files.push([`slot${slot + 1}-${name.replace(/[^\w-]+/g, "_")}.csv`, "﻿" + state.tools.sectionsToCsv(sections)]);
    }
  } catch (e) {
    toast(`Backup failed: ${e.message}`, "error");
    return;
  } finally {
    setBusy(null);
  }
  const links = h("ul", {}, files.map(([name, text]) => h("li", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); download(name, text); } }, name))));
  const many = files.length > 1;
  if (await confirmDialog(`Back up ${files.length} slot${many ? "s" : ""}`, [links,
    h("p", { class: "hint" }, many ? "Save them all, or one at a time from the list. The browser may ask once whether the page may download several files." : "Save it as a CSV file.")], many ? "Save all" : "Save")) {
    files.forEach(([name, text]) => download(name, text));
  }
}

// What a slot held, kept before it is written over (#214). Says why, if it
// could not be kept; nothing stops the write for that. The simulated pedal's
// are not kept: a few tries there would push out what the real one held
async function keepSlot(slot, data, image) {
  if (state.simulated) return "";
  try {
    const sections = state.tools.imageToSections(data, image);
    const name = (sections.Global_Settings.rows.find((r) => r[0] === "ConfigName") || [, ""])[1].trim();
    await slotHistory.keep(slot, name, state.tools.sectionsToCsv(sections));
    return "";
  } catch (e) {
    console.warn("Could not keep the slot", e);
    return e.message || String(e);
  }
}

async function previousVersions() {
  if (state.busy || !state.tools) return;
  let found;
  try { found = await slotHistory.versions(); } catch (e) { toast(`The previous versions could not be read: ${e.message}`, "error"); return; }
  const dlg = h("dialog", { class: "dialog previous-dialog" });
  const close = () => dlg.close();
  const use = async (v, write) => {
    close();
    if (!(await confirmDiscard())) return;
    try {
      setConfig(state.tools.csvToSections(new TextEncoder().encode(v.csv)), fileName(v));
    } catch (e) { toast(`That version could not be opened: ${e.message}`, "error"); return; }
    if (write) await writeToPedal(v.slot);
  };
  const rows = found.map((v) => h("li", { class: "previous" },
    h("strong", {}, `Slot ${v.slot + 1}`),
    h("span", {}, v.name || "Unnamed", h("small", {}, new Date(v.when).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }))),
    h("button", { onclick: () => use(v, false) }, "Open"),
    h("button", { onclick: () => download(fileName(v), "\ufeff" + v.csv) }, "Download"),
    h("button", { class: "primary", disabled: !state.pedal, title: state.pedal ? "" : "Connect the pedal first", onclick: () => use(v, true) }, `Write back to slot ${v.slot + 1}`)));
  dlg.append(
    h("h3", {}, "Previous versions of the slots"),
    h("p", { class: "hint" }, `Before each write the configurator keeps what the slot held, the last ${KEEP} of each slot, in this browser. Write one back to undo a write, or open it to look first.`),
    rows.length ? h("ul", { class: "previous-list" }, rows) : h("p", {}, "None yet: the first write to the pedal keeps one."),
    h("div", { class: "dialog-buttons" }, h("button", { onclick: close }, "Close")));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

const MANY_CHANGES = 100;
async function writeToPedal(preset) {
  if (!state.pedal) { toast("Connect the pedal first", "error"); return; }
  const problem = checkConfig();
  if (problem) { toast("Fix the configuration first: " + problem, "error"); return; }
  const edits = state.edits;
  const sent = snapshot();      // what goes to the pedal, should more change while it is written
  let packed;
  try { packed = state.tools.pack(state.config); } catch (e) { toast(e.message, "error"); return; }
  const pedal = state.pedal;
  const pick = slotChooser("Write to", true);
  if (Number.isInteger(preset)) pick.sel.value = preset;
  const note = h("p", { class: "hint" }, "");
  const changes = h("div", {});
  const old = state.tools.firmwareNeeds(state.config, state.version);
  const tooOld = old.length ? h("div", { class: "wizard-warn too-old" },
    h("p", {}, old[0]),
    h("ul", {}, old.slice(1, -1).map((l) => h("li", {}, l.replace(/^- /, "")))),
    h("p", {}, old[old.length - 1]),
    h("button", { onclick: (e) => { e.target.closest("dialog").close(); state.tab = "firmware"; render(); } }, "Go to Firmware")) : null;
  const cut = state.tools.bankWarning(state.config);
  const cutBox = cut.length ? h("div", { class: "wizard-warn too-old" },
    h("p", {}, cut[0]),
    h("ul", {}, cut.slice(1, -1).map((l) => h("li", {}, l.replace(/^- /, "")))),
    h("p", {}, cut[cut.length - 1])) : null;
  // One look at a time, and over before the write: each selects a slot. A
  // look is the whole slot read and compared, so a newer one stops it
  let looking = Promise.resolve();
  let lookId = 0;
  let seen = null;      // the last slot read whole, kept before it is written over
  const look = async (id) => {
    const s = Number(pick.sel.value);
    changes.replaceChildren();
    if (state.slots && !state.slots.valid.includes(s)) { note.textContent = "The slot is empty: all of it goes in."; return; }
    const reading = (d, t) => {
      if (id !== lookId) throw new Error("stale");
      note.textContent = `Reading slot ${s + 1} to say what changes… ${Math.round((100 * d) / t)}%`;
    };
    try {
      reading(0, 1);
      await pedal.useSlot(s);
      const { data, image } = await pedal.readImage(state.version, state.tools.sizes, reading);
      seen = { slot: s, data, image };
      const lines = state.tools.changes(data, image, state.config);
      const name = String.fromCharCode(...data.slice(16, 32).map((b) => (b >= 32 && b < 127 ? b : 32))).trim();
      note.textContent = lines.length ? `It holds “${name}”. Writing ${lines.length > MANY_CHANGES ? `replaces it: ${lines.length} things change.` : `changes ${lines.length === 1 ? "this" : `these ${lines.length} things`}:`}` : `It holds “${name}”, already exactly this configuration.`;
      const list = h("ul", { class: "changes" }, lines.map((l) => h("li", {}, l)));
      // Another configuration altogether: the list is there, but not in the way
      changes.replaceChildren(lines.length > MANY_CHANGES ? h("details", {}, h("summary", {}, "Show them"), list) : list);
    } catch (e) {
      if (id === lookId) note.textContent = `Could not read the slot to say what changes: ${e.message}`;
    }
  };
  const showNow = () => { const id = ++lookId; looking = looking.then(() => look(id)); };
  pick.sel.addEventListener("change", showNow);
  showNow();
  const ok = await confirmDialog(`Write “${configName()}” to the pedal`,
    [pick.el, tooOld, cutBox, note, changes, h("p", {}, `${packed.image.length} bytes. The pedal restarts when it is written.`)].filter(Boolean), tooOld ? "Write anyway" : "Write");
  if (!ok) { lookId++; return; }
  lookId++;     // a look still reading stops: the write goes on at once
  if (state.pedal !== pedal) {      // perhaps another one, or on another firmware
    toast("The pedal was unplugged meanwhile: nothing was written. Press Write to pedal again.", "error");
    return;
  }
  const slot = Number(pick.sel.value);
  let erased = false;     // from the erase on, the slot is no longer what it was
  try {
    setBusy(`Writing slot ${slot + 1}`);
    await looking;
    let notKept = "";
    if (!state.slots || state.slots.valid.includes(slot)) {
      if (!seen || seen.slot !== slot) {
        const reading = (d, t) => setBusy(`Reading slot ${slot + 1} to keep it`, d, t);
        await pedal.useSlot(slot);
        seen = { slot, ...(await pedal.readImage(state.version, state.tools.sizes, reading)) };
      }
      notKept = await keepSlot(slot, seen.data, seen.image);
      setBusy(`Writing slot ${slot + 1}`);
    }
    await pedal.useSlot(slot);
    let warning = "";
    const log = (m) => { console.log(m); if (m === "Erasing the slot") erased = true; if (m.startsWith("WARNING: ")) warning = m.slice(9); };
    await pedal.writeImage(state.version, packed.config, packed.image, log, (d, t) => setBusy(`Writing slot ${slot + 1}`, d, t), state.tools.sizes.ext2Offset);
    setBusy("Restarting the pedal");
    state.dirty = state.edits !== edits || warning !== "";     // what changed during the write, or was left out, is not on the pedal
    if (!state.dirty) { noteChange(); state.clean = undo.current; }
    if (warning) { state.onPedal = null; recount(); }      // part of it is not on the pedal: what is, is not known
    else pedalHolds(slot, JSON.parse(sent));
    pedal.reset();
    if (notKept) warning = (warning ? warning + "; and " : "") + `what the slot held could not be kept (${notKept})`;
    toast(warning ? `Written to slot ${slot + 1}, but ${warning}` : `Written to slot ${slot + 1}; the pedal restarts`, warning ? "error" : undefined);
  } catch (e) {
    if (erased) { state.onPedal = null; recount(); }
    toast(erased ? `Writing failed: ${e.message}. The slot is incomplete: write it again.` : `Writing failed: ${e.message}. Nothing was changed.`, "error");
  } finally {
    setBusy(null);
  }
}

// --- Live pedal ------------------------------------------------------------------
let live = null;

function stopLive() {
  letGo();     // drawn again or left, the view sees no finger lift
  if (live) { live.stop = true; live = null; }
}

function ledColor(level) {
  const t = level / LED_LEVELS;
  const mix = (a, b) => Math.round(a + (b - a) * t);
  return `rgb(${mix(0x2c, 0xff)}, ${mix(0x2c, 0x45)}, ${mix(0x2e, 0x3a)})`;
}

function renderLive(main) {
  if (!state.pedal) {
    main.append(h("p", {}, "Connect the pedal, or try without one, to see its display and LEDs, press its switches from here and see what it sends."));
    return;
  }
  if (!versionAtLeast(state.version, 0, 27)) {
    main.append(h("p", {}, `The live view needs firmware 0.27 or later; the pedal runs ${state.version}. Update it in the Firmware tab.`));
    return;
  }
  const canvas = h("canvas", { width: 128, height: 64, class: "screen" });
  const switchEl = (sw) => {
    const led = h("span", { class: "led", "data-sw": sw });
    const btn = h("button", { class: "footswitch", "aria-label": sw === "UP" ? "Bank up" : sw === "DOWN" ? "Bank down" : `Switch ${sw}` }, sw === "UP" ? "BANK ▲" : sw === "DOWN" ? "BANK ▼" : sw);
    footswitch(btn, (down) => state.pedal && state.pedal.press(sw, down).catch(() => {}));
    return h("div", { class: "sw" }, btn, led);
  };
  const info = h("p", { class: "hint live-info" }, "");
  main.append(h("div", { class: "live" },
    h("div", { class: "pedal-body" },
      h("div", { class: "row top" }, ["1", "2", "3", "4", "UP"].map(switchEl)),
      canvas,
      h("div", { class: "row bottom" }, ["A", "B", "C", "D", "DOWN"].map(switchEl))),
    info,
    expressionControls(),
    monitorView(),
    selfTestView()));
  stopLive();
  const me = (live = { stop: false });
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(128, 64);
  let frame = -1;
  (async () => {
    while (!me.stop && state.pedal) {
      try {
        const s = await state.pedal.getState();
        s.leds.forEach((lv, i) => { const el = $(`.led[data-sw="${SWITCHES[i]}"]`, main); if (el) el.style.background = ledColor(lv); });
        info.textContent = `Bank ${s.bank}${s.bankName ? " " + s.bankName : ""} · slot ${s.slot + 1}${s.asleep ? " · asleep" : ""}${s.safeMode ? " · safe mode" : ""}`;
        if (s.frame !== frame || s.frame === null) {
          frame = s.frame;
          const buf = await state.pedal.getScreen();
          for (let y = 0; y < SCREEN_HEIGHT; y++) {
            for (let x = 0; x < 128; x++) {
              const on = (buf[x + (y >> 3) * SCREEN_WIDTH] >> (y & 7)) & 1;
              const o = (y * 128 + x) * 4;
              img.data.set(on ? [0xee, 0xf6, 0xff, 255] : [4, 5, 6, 255], o);
            }
          }
          ctx.putImageData(img, 0, 0);
        }
      } catch (e) { /* busy or gone: try again */ }
      await new Promise((r) => setTimeout(r, 120));
    }
  })();
}

// The expression pedals moved from here, through the pedal's SET_PEDAL (0.70)
function expressionControls() {
  if (!versionAtLeast(state.version, 0, 70)) return null;
  if (state.expPedal !== state.pedal) { state.expPedal = state.pedal; state.expHeld = [null, null]; }
  const pedalEl = (i) => {
    // What the pedal holds survives leaving the tab: the slider comes back where it was
    const slider = h("input", { type: "range", min: 0, max: 16383, value: state.expHeld[i] ?? 0, "aria-label": `Expression pedal ${i + 1}` });
    const letGo = h("button", { disabled: state.expHeld[i] === null }, "Let go");
    let sending = false, want = null;
    const send = async () => {
      if (sending) return;
      sending = true;
      while (want !== null && state.pedal) {
        const v = want;
        want = null;
        try { await state.pedal.setPedal(i, true, v); } catch (e) { /* gone */ }
      }
      sending = false;
    };
    slider.addEventListener("input", () => { want = state.expHeld[i] = Number(slider.value); letGo.disabled = false; send(); });
    letGo.addEventListener("click", async () => {
      want = state.expHeld[i] = null;
      letGo.disabled = true;
      try { await state.pedal.setPedal(i, false); } catch (e) { /* gone */ }
    });
    return h("label", { class: "exp" }, h("span", {}, `Expression ${i + 1}`), h("span", { class: "hint" }, "heel"), slider, h("span", { class: "hint" }, "toe"), letGo);
  };
  return h("section", { class: "card exp-controls" },
    h("h3", {}, "Expression pedals"),
    h("p", { class: "hint" }, state.simulated
      ? "The simulated pedal has nothing in its jacks: move a pedal here."
      : "Moving one here holds it there, over what is in its jack, until you let go."),
    pedalEl(0), pedalEl(1));
}

// The hardware self-test (1.40): the switches only count, the LEDs light in
// turn, the jacks are read raw; then what was found, in words (lib/selfTest.py)
function selfTestView() {
  if (!versionAtLeast(state.version, 1, 40)) return null;
  const NAMES = { DOWN: "Bank Down", UP: "Bank Up" };
  // Laid out as on the pedal: 1-4 and Bank Up, then A-D and Bank Down
  const cells = SWITCHES.map((sw) => h("li", { "data-sw": sw }, NAMES[sw] || sw));
  const shown = ["1", "2", "3", "4", "UP", "A", "B", "C", "D", "DOWN"].map((sw) => cells[SWITCHES.indexOf(sw)]);
  const jacks = h("p", { class: "hint selftest-jacks" }, "");
  const found = h("ul", { class: "selftest-found" });
  const go = h("button", { class: "primary" }, "Start the self-test");
  let run = null;
  const show = (t) => cells.forEach((li, i) => {
    li.textContent = `${NAMES[SWITCHES[i]] || SWITCHES[i]}: ${t.presses[i]}` + (t.bounces[i] ? ` · ${t.bounces[i]} bounce${t.bounces[i] > 1 ? "s" : ""}` : "");
    li.classList.toggle("down", t.down[i]);
    li.classList.toggle("bad", t.bounces[i] > 0);
    li.classList.toggle("done", t.presses[i] > 0);
  });
  go.addEventListener("click", async () => {
    if (run) { run.stop = true; return; }
    const me = (run = { stop: false });
    const owner = live, start = performance.now(), tally = new SelfTestTally();
    go.textContent = "Stop and check";
    found.replaceChildren();
    while (!me.stop && !(owner && owner.stop) && state.pedal) {
      try {
        tally.add(await state.pedal.selfTest(true, selfTestLeds(performance.now() - start)));
        const p = await state.pedal.getPedals();
        tally.addPedals(p);
        show(tally);
        jacks.textContent = `Expression jacks, raw 0-4095: ${p[0][0]} · ${p[1][0]}`;
      } catch (e) { /* busy or gone: try again */ }
      await new Promise((r) => setTimeout(r, 60));
    }
    try { await state.pedal.selfTest(false); } catch (e) { /* it ends by itself in 3 s */ }
    run = null;
    go.textContent = "Start the self-test";
    found.replaceChildren(...tally.report().map((t) => h("li", {}, t)));
  });
  return h("section", { class: "card selftest" },
    h("h3", {}, "Hardware self-test"),
    h("p", { class: "hint" }, "Before a gig: while it runs the switches only count, nothing is sent and no toggle changes. " +
      "Press each switch a few times as on stage, watch every LED light in turn, and sweep each expression pedal slowly, stopping here and there. " +
      "A switch that bounces, one stuck down or a pot that jumps is named when you stop."),
    go, h("ul", { class: "selftest-switches" }, shown), jacks, found);
}

// --- Stage -------------------------------------------------------------------------
// The tempo, bar and beat, from the clock the pedal sends over USB
const clock = { times: [], ticks: -1, running: false, last: 0 };

function clockMessage(msg) {
  const now = performance.now();
  switch (msg[0]) {
    case 0xf8:
      if (now - clock.last > 500) clock.times = [];
      clock.times.push(now);
      if (clock.times.length > 49) clock.times.shift();
      clock.last = now;
      if (clock.running) clock.ticks++;
      break;
    case 0xfa: clock.running = true; clock.ticks = -1; break;
    case 0xfb: clock.running = true; break;
    case 0xfc: clock.running = false; break;
    case 0xf2: clock.ticks = ((msg[2] << 7) | msg[1]) * 6 - 1; break;   // sixteenths
  }
}

// "120 BPM", with "bar 3 · 2" while the clock runs, or "" with no clock
function clockText() {
  const t = clock.times;
  if (t.length < 25 || performance.now() - clock.last > 500) return "";
  const bpm = 60000 / (((t[t.length - 1] - t[0]) / (t.length - 1)) * 24);
  let text = `${Math.round(bpm)} BPM`;
  if (clock.running && clock.ticks >= 0) {
    const beats = Number(globalValue("Beat_Counter")) || 4, beat = Math.floor(clock.ticks / 24);
    text += ` · bar ${Math.floor(beat / beats) + 1} · ${(beat % beats) + 1}`;
  }
  return text;
}

// Where the bank is in a setlist: {list, pos, songs}, songs its banks in order
// and pos the index of this one there, or null. The setlist chosen in the
// view, or else the one it was last found in, or the first that has it. A
// bank in a setlist twice is the place after the last one, when it is that.
function setlistPlace(bank, last) {
  if (!state.config) return null;
  const lists = setlistsOf(section("Setlist"));
  const order = state.stageList ? [state.stageList] : [last && last.list, ...Object.keys(lists).map(Number)].filter(Boolean);
  for (const n of order) {
    const songs = lists[n].banks.filter((b) => b !== "").map(Number);
    const at = songs.flatMap((b, i) => (b === bank ? [i] : []));
    if (!at.length) continue;
    const before = last && last.list === n ? last.pos : -2;
    const pos = at.includes(before + 1) ? before + 1 : at.includes(before) ? before : at[0];
    return { list: n, name: lists[n].name, pos, songs };
  }
  return null;
}

function bankTitle(b) {
  const r = rowOf("Bank_Naming", { Bank_Number: b });
  const info = r ? cell(r.sec, r.row, "Bank_Info_Small").trim() : "";
  return [bankName(b) || `Bank ${b}`, info].filter(Boolean).join(", ");
}

async function keepAwake(me) {
  try { if (navigator.wakeLock && document.visibilityState === "visible" && !me.stop) me.lock = await navigator.wakeLock.request("screen"); } catch (e) { /* not allowed: the screen may sleep */ }
}

function renderStage(main) {
  if (!state.pedal) {
    main.append(h("p", {}, "Connect the pedal, or try without one: this view follows it, the song large, its place in the setlist, the tempo, the buttons and your notes, for a tablet or a laptop on a stand."));
    return;
  }
  if (!versionAtLeast(state.version, 0, 27)) {
    main.append(h("p", {}, `The Stage view needs firmware 0.27 or later; the pedal runs ${state.version}. Update it in the Firmware tab.`));
    return;
  }
  const lists = state.config ? setlistsOf(section("Setlist")) : {};
  const used = Object.entries(lists).filter(([, l]) => l.banks.some((b) => b !== ""));
  const pick = used.length ? h("select", { "aria-label": "Setlist" },
    h("option", { value: "" }, "Setlist: as the pedal goes"),
    used.map(([n, l]) => h("option", { value: n, selected: state.stageList === Number(n) }, `Setlist ${n}${l.name ? " " + l.name : ""}`))) : null;
  if (pick) pick.addEventListener("change", () => { state.stageList = Number(pick.value) || 0; });
  const view = h("div", { class: "stage" });
  // Without the Fullscreen API (iPhone, the iOS Web MIDI browsers) the view
  // covers the page instead, with a button to give it back
  const close = h("button", { class: "stage-close", "aria-label": "Leave full screen", onclick: () => { view.classList.remove("covering"); full.focus(); } }, "×");
  const cover = () => { view.classList.add("covering"); close.focus(); };
  view.addEventListener("keydown", (e) => { if (e.key === "Escape" && view.classList.contains("covering")) close.click(); });
  // The button is not in what fills the screen, so the focus goes with it
  view.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && view.isConnected) full.focus(); });
  const full = h("button", { onclick: () => {
    if (document.fullscreenElement || document.webkitFullscreenElement) return (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    const enter = view.requestFullscreen || view.webkitRequestFullscreen;
    if (!enter) return cover();
    try { Promise.resolve(enter.call(view)).catch(cover); } catch (e) { cover(); }
  } }, "Full screen");
  main.append(h("div", { class: "stage-bar" }, full, pick,
    h("span", { class: "hint" }, state.config
      ? "Notes are written in the Banks tab. The tempo shows while the pedal sends MIDI clock."
      : "Open the configuration the pedal runs to see its setlist and your notes here.")), view);

  const place = h("div", { class: "stage-place" }), tempo = h("div", { class: "stage-tempo" });
  const name = h("div", { class: "stage-name" }), info = h("div", { class: "stage-info" });
  const preview = h("div", { class: "stage-preview" }), note = h("div", { class: "stage-note" });
  const next = h("div", { class: "stage-next" });
  const tiles = ["1", "2", "3", "4", "A", "B", "C", "D"].map((id) => h("div", { class: "tile" }, h("span", { class: "id" }, id), h("span", { class: "label" })));
  view.append(close,
    h("div", { class: "stage-top" }, place, tempo), name, info, preview, note, next, h("div", { class: "stage-tiles" }, tiles));

  stopLive();
  const me = (live = { stop: false, lock: null });
  keepAwake(me);
  const visible = () => { if (document.visibilityState === "visible") keepAwake(me); };
  document.addEventListener("visibilitychange", visible);
  let shown = "", where = null;
  (async () => {
    while (!me.stop && state.pedal) {
      try {
        const s = await state.pedal.getState();
        // The configuration open here, if it is the one on the pedal
        const ours = state.config && isNamed(bankName(s.bank), s.bankName, (t, n) => state.tools.shown(t, n));
        where = ours ? setlistPlace(s.bank, where) : null;
        const key = JSON.stringify([s, ours, where, state.stageList, state.edits]);
        if (key !== shown) {
          shown = key;
          name.textContent = s.bankName || `Bank ${s.bank}`;
          const r = ours && rowOf("Bank_Naming", { Bank_Number: s.bank });
          info.textContent = r ? cell(r.sec, r.row, "Bank_Info_Small").trim() : "";
          note.textContent = ours ? bankNote(s.bank) : "";
          preview.textContent = s.preview !== null ? `▲▼ ${ours ? bankTitle(s.preview) : `Bank ${s.preview}`}` : "";
          place.textContent = where ? `${where.name || `Setlist ${where.list}`}, song ${where.pos + 1} of ${where.songs.length}` : `Bank ${s.bank}`;
          next.textContent = !where ? "" : where.pos + 1 < where.songs.length ? `Next: ${bankTitle(where.songs[where.pos + 1])}` : "Last song";
          tiles.forEach((t, i) => {
            t.lastChild.textContent = s.labels[i];
            t.classList.toggle("on", s.toggles[i]);
            t.classList.toggle("empty", !s.labels[i]);
          });
          view.classList.toggle("asleep", s.asleep);
        }
        tempo.textContent = clockText();
      } catch (e) { /* busy or gone: try again */ }
      await new Promise((r) => setTimeout(r, 150));
    }
    document.removeEventListener("visibilitychange", visible);
    if (me.lock) me.lock.release().catch(() => {});
  })();
}

// --- What the pedal sends ---------------------------------------------------------
const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const hex = (b) => b.toString(16).toUpperCase().padStart(2, "0");

function describeMidi(port, m) {
  if (port === "keys") {
    if (m[0] === 1) {
      const keys = m.slice(3).filter(Boolean);
      if (!keys.length && !m[1]) return "all keys up";
      return [m[1] ? `modifiers ${hex(m[1])}` : "", keys.length ? `key${keys.length > 1 ? "s" : ""} ${keys.map(hex).join(" ")}` : ""].filter(Boolean).join(", ");
    }
    if (m[0] === 3) {
      const held = ["left", "right", "middle", "back", "forward"].filter((_, i) => m[1] & (1 << i));
      const wheel = (m[2] << 24) >> 24;
      return [held.length ? `mouse ${held.join(" + ")}` : wheel ? "" : "mouse up", wheel ? `wheel ${wheel > 0 ? "+" : ""}${wheel}` : ""].filter(Boolean).join(", ");
    }
    const usage = m[1] | (m[2] << 8);
    return usage ? `media key ${hex(usage >> 8)}${hex(usage & 0xff)}` : "media key up";
  }
  const s = m[0], ch = `ch ${(s & 15) + 1}`;
  const note = (n) => `${NOTE_NAMES[n % 12]}${Math.floor(n / 12) - 1} (${n})`;
  switch (s >> 4) {
    case 0x8: return `Note off ${note(m[1])} · ${ch}`;
    case 0x9: return m[2] ? `Note on ${note(m[1])} vel ${m[2]} · ${ch}` : `Note off ${note(m[1])} · ${ch}`;
    case 0xa: return `Poly pressure ${note(m[1])} = ${m[2]} · ${ch}`;
    case 0xb: return `CC ${m[1]} = ${m[2]} · ${ch}`;
    case 0xc: return `PC ${m[1]} · ${ch}`;
    case 0xd: return `Channel pressure ${m[1]} · ${ch}`;
    case 0xe: return `Pitch bend ${((m[2] << 7) | m[1]) - 8192} · ${ch}`;
  }
  const names = { 0xf8: "Clock", 0xfa: "Start", 0xfb: "Continue", 0xfc: "Stop", 0xfe: "Active sensing", 0xff: "Reset" };
  if (names[s]) return names[s];
  if (s === 0xf2) return `Song position ${(m[2] << 7) | m[1]}`;
  if (s === 0xf0) return `SysEx ${m.length} bytes: ${m.slice(0, 12).map(hex).join(" ")}${m.length > 12 ? " …" : ""}`;
  return m.map(hex).join(" ");
}

function logMessage(port, msg) {
  if (port === "USB") clockMessage(msg);
  if (msg[0] === 0xf8 && !state.showClock) return;
  state.monitor.push({ port, text: describeMidi(port, Array.from(msg)) });
  if (state.monitor.length > 200) state.monitor.splice(0, state.monitor.length - 200);
  const list = $("#monitor-list");
  if (list) {
    list.append(monitorLine(state.monitor[state.monitor.length - 1]));
    while (list.childElementCount > 200) list.firstChild.remove();
    list.scrollTop = list.scrollHeight;
  }
}

function monitorLine(e) {
  return h("li", {}, h("span", { class: `port ${e.port.toLowerCase()}` }, e.port === "keys" ? "Keys" : e.port), e.text);
}

function monitorView() {
  const list = h("ol", { id: "monitor-list", class: "monitor" }, state.monitor.map(monitorLine));
  const clock = h("input", { type: "checkbox", checked: state.showClock });
  clock.addEventListener("change", () => { state.showClock = clock.checked; });
  setTimeout(() => { list.scrollTop = list.scrollHeight; });
  return h("section", { class: "card monitor-card" },
    h("div", { class: "monitor-head" },
      h("h3", {}, "What the pedal sends"),
      h("label", { class: "hint" }, clock, " clock"),
      h("button", { onclick: () => { state.monitor = []; list.replaceChildren(); } }, "Clear")),
    h("p", { class: "hint" }, state.simulated
      ? "Over USB, on the DIN output and as computer keys: the simulated pedal sends nowhere else."
      : "What comes in over USB. The DIN output and the computer keys are not seen from here: try the simulated pedal for those."),
    list);
}

// --- Firmware ----------------------------------------------------------------------
// The newest firmware (#215): the latest release's .dfu, put beside the page
// when it is published (.github/workflows/pages.yml); none when run from the
// repository
let newestRead = null;
function newestFirmware() {
  newestRead ??= fetch("firmware/latest.json", { cache: "no-cache" })
    .then((r) => (r.ok ? r.json() : null))
    .then((n) => (n && n.version && n.file ? n : null))
    .catch(() => null)
    .then((n) => { state.newest = n; return n; });
  return newestRead;
}

// Once a pedal is connected, and once per visit: the newest firmware when the
// pedal runs an older one
async function offerNewest() {
  const n = await newestFirmware();
  if (!n || state.simulated || !state.pedal || state.newestOffered || !versionBehind(state.version, n.version)) return;
  state.newestOffered = true;
  notice(`Firmware ${n.version} is out`,
    `The pedal runs ${state.version}. Update it from here, with nothing to download: the configurations stay, and it takes about 15 seconds.`,
    h("div", { class: "buttons" }, h("button", { class: "primary", onclick: updateToNewest }, `Update to ${n.version}`)));
  $("#notice").classList.add("news");
}

async function useNewest() {
  const n = state.newest;
  setBusy(`Loading firmware ${n.version}`);
  try {
    const r = await fetch(`firmware/${encodeURIComponent(n.file)}`);
    if (!r.ok) throw new Error(`the page could not load it (${r.status})`);
    state.dfuPayload = loadImage(new Uint8Array(await r.arrayBuffer()));
    state.dfuName = n.file;
    return true;
  } catch (e) {
    toast(`Firmware ${n.version}: ${e.message}`, "error");
    return false;
  } finally {
    setBusy(null);
    render();
  }
}

async function updateToNewest() {
  $("#notice").hidden = true;
  state.tab = "firmware";
  render();
  if (await useNewest() && navigator.usb) await updateFirmware();
}

function renderFirmware(main) {
  const file = h("input", { type: "file", accept: ".dfu", "aria-label": "Firmware file" });
  const info = h("p", {}, state.dfuPayload ? `${state.dfuName}: ${state.dfuPayload.length} bytes, ready.` : "No file chosen.");
  file.addEventListener("change", async () => {
    const f = file.files[0];
    if (!f) return;
    try {
      state.dfuPayload = loadImage(new Uint8Array(await f.arrayBuffer()));
      state.dfuName = f.name;
    } catch (e) {
      state.dfuPayload = null;
      toast(`${f.name}: ${e.message}`, "error");
    }
    render();
  });
  if (state.simulated) {
    main.append(h("section", { class: "card firmware" },
      h("h3", {}, "Update the firmware"),
      h("p", {}, `The simulated pedal runs the firmware this page came with, ${state.version}, and has nothing to update. Connect the pedal to update it.`)));
    return;
  }
  const usb = Boolean(navigator.usb);
  main.append(h("section", { class: "card firmware" },
    h("h3", {}, "Update the firmware"),
    h("p", {}, (state.newest
      ? `This page carries the newest firmware, ${state.newest.version}: use it, or choose a .dfu file from the project’s releases.`
      : "Choose a .dfu file from the project’s releases.")
      + " The pedal restarts in its update mode by itself (firmware 0.58 or later), the file is written and read back, and the pedal starts again. About 15 seconds; your configurations stay."),
    state.newest ? h("div", { class: "buttons" },
      h("button", { disabled: state.busy || state.dfuName === state.newest.file, onclick: () => useNewest() }, `Use ${state.newest.version}`),
      state.pedal && versionBehind(state.version, state.newest.version)
        ? h("span", { class: "hint" }, `The pedal runs ${state.version}: ${state.newest.version} is newer.`) : null) : null,
    usb ? null : h("p", { class: "problem" }, isIOS()
      ? "An iPad or iPhone cannot update the pedal: no browser there has WebUSB. Use Chrome, Edge or Opera on a computer."
      : "This browser has no WebUSB: use Chrome, Edge or Opera on a computer."),
    state.updateStuck ? h("p", { class: "problem" }, "The last update did not finish. The pedal waits in its update mode, with its screen dark: press Update again, with the same file. It does not need to be connected first.") : null,
    file, info,
    h("div", { class: "buttons" },
      h("button", { class: "primary", disabled: !state.dfuPayload || !usb || state.busy, onclick: updateFirmware }, "Update"),
      h("span", { class: "hint" }, state.pedal ? `The pedal runs ${state.version}.` : "Connect the pedal first, or put it in update mode by hand: hold Bank Down and D while plugging it in.")),
    h("p", { class: "hint" }, "The first time, the browser asks which device to use: choose “STM32 BOOTLOADER” or “DFU in FS Mode”. On Windows the bootloader needs the WinUSB driver (Zadig), as for dfu-util.")));
}

async function waitFor(pred, ms, step = 250) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    const v = await pred();
    if (v) return v;
    await new Promise((r) => setTimeout(r, step));
  }
  return null;
}

async function askForBootloader() {
  // A device the page may use already, or the browser's chooser (it needs a click)
  const found = await Dfu.find(navigator.usb);
  if (found) return found;
  return new Promise((resolve) => {
    const dlg = h("dialog", { class: "dialog" },
      h("h3", {}, "Allow the pedal’s update mode"),
      h("p", {}, "The browser needs your permission to write to the pedal. Press Choose and pick the bootloader in the list."),
      h("div", { class: "dialog-buttons" },
        h("button", { onclick: () => { dlg.close(); resolve(null); } }, "Cancel"),
        h("button", { class: "primary", onclick: async () => {
          try { const d = await navigator.usb.requestDevice({ filters: [DFU_FILTER] }); dlg.close(); resolve(d); } catch (e) { /* chose nothing */ }
        } }, "Choose")));
    document.body.append(dlg);
    dlg.addEventListener("close", () => { dlg.remove(); resolve(null); });   // Escape too
    dlg.showModal();
  });
}

async function updateFirmware() {
  const payload = state.dfuPayload;
  const ok = await confirmDialog("Update the firmware", `Write ${state.dfuName} (${payload.length} bytes) to the pedal? Keep the USB cable in until it has started again.`, "Update");
  if (!ok) return;
  let inUpdateMode = false;     // from here on, a failure leaves the pedal waiting there
  try {
    let device = await Dfu.find(navigator.usb);
    let sent = false;     // the pedal was asked to go to update mode, and went
    if (state.pedal) {
      setBusy("Asking the pedal to restart in update mode");
      let onItsWay;
      try { onItsWay = await state.pedal.enterDfu(); } catch (e) {
        throw new UpdateError(`the firmware on the pedal (${state.version}) cannot restart in update mode by itself. Unplug it, hold Bank Down and D while plugging it in, and try again.`);
      }
      if (!onItsWay) throw new UpdateError("the firmware on the pedal is not running behind the stock bootloader: nothing was changed.");
      sent = true;
      const p = state.pedal;
      state.pedal = null;
      p.close();
      renderToolbar();
      device = await waitFor(() => Dfu.find(navigator.usb), 8000, 400);
    }
    setBusy("Waiting for the update mode");
    if (!device) device = await askForBootloader();
    if (!device) {
      throw new UpdateError(sent
        ? "no bootloader chosen. The pedal waits in update mode: press Update again and choose it."
        : "no pedal in update mode. Unplug the USB cable and plug it in again: it starts in update mode, and you can try again.");
    }
    inUpdateMode = true;
    await flash(device, payload, {
      log: (m) => setBusy(m),
      progress: (d, t, what) => setBusy({ erase: "Erasing", write: "Writing", verify: "Checking" }[what], d, t),
    });
    setBusy("Waiting for the pedal to start");
    if (state.midiAccess) {
      await waitFor(async () => { await attach(true); return state.pedal; }, 20000, 800);
    }
    state.updateStuck = false;
    toast(state.pedal ? `Updated: the pedal runs ${state.version}` : "Updated. Connect the pedal again to see its version.");
  } catch (e) {
    state.updateStuck = inUpdateMode;
    toast(`Update failed: ${e.message}`, "error");
  } finally {
    setBusy(null);
    render();
  }
}

// --- Start -------------------------------------------------------------------------
window.addEventListener("beforeunload", (e) => { if (state.dirty || state.busy) { e.preventDefault(); e.returnValue = ""; } });

document.addEventListener("DOMContentLoaded", async () => {
  newestFirmware().then((n) => { if (n && state.tab === "firmware") render(); });
  $("#btn-open").addEventListener("click", openFile);
  $("#btn-demo").addEventListener("click", openDemo);
  $("#btn-template").addEventListener("click", openTemplate);
  $("#btn-blank").addEventListener("click", openBlank);
  $("#btn-read").addEventListener("click", readFromPedal);
  $("#pedal-state").addEventListener("click", showNotOnPedal);
  $("#btn-print").addEventListener("click", cheatSheet);
  $("#btn-save").addEventListener("click", saveCsv);
  $("#btn-share").addEventListener("click", shareConfig);
  $("#btn-write").addEventListener("click", writeToPedal);
  $("#btn-backup").addEventListener("click", backupSlots);
  $("#btn-previous").addEventListener("click", previousVersions);
  const mac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  $("#btn-undo kbd").textContent = mac ? "⌘Z" : "Ctrl+Z";
  $("#btn-redo kbd").textContent = mac ? "⇧⌘Z" : "Ctrl+Y";
  $("#btn-undo").addEventListener("click", () => undoRedo(true));
  $("#btn-redo").addEventListener("click", () => undoRedo(false));
  $("#btn-replace").addEventListener("click", replaceCommands);
  // Cmd/Ctrl+Z undoes, with Shift (or Ctrl+Y) it redoes
  document.addEventListener("keydown", (e) => {
    if (!(e.metaKey || e.ctrlKey) || e.altKey || document.querySelector("dialog[open]")) return;
    const k = e.key.toLowerCase();
    if (k !== "z" && !(k === "y" && e.ctrlKey && !e.metaKey)) return;
    e.preventDefault();
    undoRedo(k === "z" && !e.shiftKey);
  });
  // The File menu opens under its button, and closes once an item is chosen
  const menu = $("#file-menu"), menuButton = $("#btn-menu");
  menu.addEventListener("toggle", (e) => {
    if (e.newState !== "open") return;
    const r = menuButton.getBoundingClientRect();
    menu.style.top = `${r.bottom + 6}px`;
    menu.style.left = `${Math.max(8, Math.min(r.left, window.innerWidth - menu.offsetWidth - 8))}px`;
    menu.querySelector("button:not(:disabled)")?.focus();
  });
  menu.addEventListener("click", (e) => { if (e.target.closest("button")) menu.hidePopover(); });
  // Said to be a menu, it goes by the arrows as one
  menu.addEventListener("keydown", (e) => {
    const items = [...menu.querySelectorAll("button:not(:disabled)")], at = items.indexOf(document.activeElement);
    const to = { ArrowDown: at + 1, ArrowUp: at < 0 ? -1 : at - 1, Home: 0, End: -1 }[e.key];
    if (to === undefined || !items.length) return;
    e.preventDefault();
    items.at(to % items.length).focus();
  });
  render();
  try {
    state.tools = await Tools.load((s) => { $("#py-status").textContent = s + "…"; });
    state.schema = state.tools.schema;
    $("#py-status").textContent = "";
  } catch (e) {
    state.toolsError = e.message || String(e);
    $("#py-status").textContent = "";
    render();
    return;
  }
  render();
  await openLinked();
  window.addEventListener("hashchange", openLinked);
});

// For the tests (web/tests): the page's state and its steps
window.mc = { state, setConfig, shareConfig, openLinked, connect, simulate, stopSimulation, checkConfig, render };
