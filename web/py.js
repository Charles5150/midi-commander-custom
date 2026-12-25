// The configurator's Python (python/lib) running in the page with Pyodide, so
// a configuration is checked and packed exactly as the command line tools do.

import { fresh } from "./build.js";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";

// Everything webBridge.py imports; tests/test_web_bridge.py keeps this complete
const FILES = [
  "webBridge.py", "bankClipboard.py", "bankReorder.py", "bankSelect.py", "blankConfig.py", "bulkEdit.py", "binaryUnpacker.py", "buttonWords.py", "channelPorts.py", "cheatSheet.py", "cmdBinaryPacker.py", "configCsv.py", "configDiff.py", "configPacker.py",
  "configSchema.py", "deviceDictionary.py", "devices.json", "displayText.py", "firmwareNeeds.py", "flashLayout.py", "rigWizard.py", "settingsBinaryPacker.py", "setlistImport.py", "songFile.py",
];

// Published, the tools' files sit next to the page; in the repository, in python/
export async function toolsBase() {
  const bases = location.pathname.includes("/web/") ? ["../python/", "./"] : ["./", "../python/"];
  for (const base of bases) {
    try {
      const r = await fetch(new URL(base + "lib/webBridge.py", import.meta.url), { method: "HEAD" });
      if (r.ok) return new URL(base, import.meta.url);
    } catch (e) { /* try the next */ }
  }
  throw new Error("cannot find the configurator's Python files");
}

function pyError(e) {
  // Only the last line of a Python traceback says what is wrong
  const lines = String(e.message || e).trim().split("\n");
  const last = lines[lines.length - 1];
  return new Error(last.replace(/^\w+(Error|Exception): /, ""));
}

export class Tools {
  static async load(status = () => {}) {
    status("Loading Python");
    const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
    const py = await loadPyodide({ indexURL: PYODIDE });
    status("Loading pandas");
    await py.loadPackage("pandas");
    const base = await toolsBase();
    py.FS.mkdirTree("/tools/lib");
    await Promise.all(FILES.map(async (name) => {
      const r = await fetch(...fresh(new URL("lib/" + name, base)));
      if (!r.ok) throw new Error(`cannot load ${name}`);
      py.FS.writeFile("/tools/lib/" + name, new Uint8Array(await r.arrayBuffer()));
    }));
    py.runPython("import sys; sys.path.insert(0, '/tools'); import lib.webBridge");
    return new Tools(py, base);
  }

  constructor(py, base) {
    this.py = py;
    this.base = base;
    this.bridge = py.pyimport("lib.webBridge");
    this.schema = JSON.parse(this.bridge.schema_json());
    this.sizes = {
      config: this.bridge.CONFIG_SIZE,
      doubleOffset: this.bridge.DOUBLE_PRESS_OFFSET,
      double: this.bridge.DOUBLE_PRESS_SIZE,
      ext2Offset: this.bridge.EXT2_OFFSET,
      ext2: this.bridge.EXT2_SIZE,
    };
  }

  _call(fn, ...args) {
    try {
      return fn(...args);
    } catch (e) {
      throw pyError(e);
    }
  }

  csvToSections(bytes) {
    return JSON.parse(this._call(this.bridge.csv_to_sections, bytes));
  }

  // A configuration with nothing in it yet
  blank() {
    return JSON.parse(this._call(this.bridge.blank));
  }

  sectionsToCsv(sections) {
    return this._call(this.bridge.sections_to_csv, JSON.stringify(sections));
  }

  // "" when the configuration packs, otherwise what is wrong and where
  check(sections) {
    return this._call(this.bridge.check, JSON.stringify(sections));
  }

  pack(sections) {
    const r = this._call(this.bridge.pack, JSON.stringify(sections));
    const [config, image] = r.toJs();
    r.destroy();
    return { config: Uint8Array.from(config), image: Uint8Array.from(image) };
  }

  imageToSections(data, image) {
    return JSON.parse(this._call(this.bridge.image_to_sections, data, image));
  }

  // What writing the configuration over a slot read from the pedal changes: lines of text
  changes(data, image, sections) {
    return JSON.parse(this._call(this.bridge.changes, data, image, JSON.stringify(sections)));
  }

  // What a pedal on this firmware is too old for: a heading, "- " lines and
  // what to do, or [] when it knows it all
  firmwareNeeds(sections, version) {
    return JSON.parse(this._call(this.bridge.firmware_needs, JSON.stringify(sections), version));
  }

  // A PC with a bank above 127 that sends only its low part: what to say beside
  // the command, or "", and the same for the whole configuration, as the lines above
  bankNote(fields) {
    return this._call(this.bridge.bank_note, JSON.stringify(fields));
  }

  bankWarning(sections) {
    return JSON.parse(this._call(this.bridge.bank_warning, JSON.stringify(sections)));
  }

  // The configuration as the pedal holds it once written, kept to compare with later
  onPedal(sections) {
    return this._call(this.bridge.on_pedal, JSON.stringify(sections));
  }

  // {problem, changes}: what stops the configuration from packing, as check says
  // it, and what it changes from what onPedal gave ("": nothing held): lines,
  // or null when it does not pack or nothing is held
  changesSince(held, sections) {
    return JSON.parse(this._call(this.bridge.changes_since, held, JSON.stringify(sections)));
  }

  // The device dictionary (devices.json): [{name, maker, setup, commands: [{name, fields}]}]
  devices() {
    if (!this._devices) this._devices = JSON.parse(this.bridge.devices_json());
    return this._devices;
  }

  // The community devices (openmidi.json, ~2 MB), fetched the first time
  // they are asked for; as devices() gives them
  async communityDevices() {
    if (!this._community) {
      this.py.FS.writeFile("/tools/lib/openmidi.json", await this.fetchFile("lib/openmidi.json"));
      this._community = JSON.parse(this.bridge.community_json());
    }
    return this._community;
  }

  // {name, text}: a bank as a song file (lib/songFile.py)
  saveSong(sections, bank) {
    return JSON.parse(this._call(this.bridge.save_song, JSON.stringify(sections), bank));
  }

  // {sections, places, notes}: a setlist export's songs as setlist `which`
  importSetlist(sections, bytes, filename, which, name, newBanks, tempo) {
    return JSON.parse(this._call(this.bridge.import_setlist, JSON.stringify(sections), bytes, filename, which, name, newBanks, tempo));
  }

  // {text, rows, notes}: the MIDI each song sends from BandHelper or OnSong,
  // for a setlist export's songs, or setlist which's when bytes is null
  songMidi(sections, bytes, filename, which) {
    return JSON.parse(this._call(this.bridge.song_midi, JSON.stringify(sections), bytes, filename, which));
  }

  // {sections, notes}: a song file's bytes loaded into a bank
  loadSong(sections, bytes, bank) {
    return JSON.parse(this._call(this.bridge.load_song, JSON.stringify(sections), bytes, bank));
  }

  // {sections, banks}: a button copied to the same button of banks first-last,
  // its programs counting up a bank at a time with countUp (lib/bulkEdit.py)
  copyToBanks(sections, bank, button, first, last, countUp) {
    return JSON.parse(this._call(this.bridge.copy_to_banks, JSON.stringify(sections), bank, button, first, last, countUp));
  }

  // The same for a bank's enter list
  copyEnterToBanks(sections, bank, first, last, countUp) {
    return JSON.parse(this._call(this.bridge.copy_enter_to_banks, JSON.stringify(sections), bank, first, last, countUp));
  }

  enterHasProgram(sections, bank) {
    return this._call(this.bridge.enter_has_program, JSON.stringify(sections), bank);
  }

  hasProgram(sections, bank, button) {
    return this._call(this.bridge.has_program, JSON.stringify(sections), bank, button);
  }

  // {sections, changed}: every command of a kind, channel and number given a
  // new channel or number; "" looks at any and keeps it
  replaceCommands(sections, kind, channel, number, newChannel, newNumber) {
    return JSON.parse(this._call(this.bridge.replace_commands, JSON.stringify(sections), kind, channel, number, newChannel, newNumber));
  }

  // {template: device name} for template names
  rigTitles(names) {
    return JSON.parse(this._call(this.bridge.rig_titles, JSON.stringify(names)));
  }

  // {sections, notes}: a configuration for the devices on a board, [{template, csv, channel, follow}]
  buildRig(parts) {
    return JSON.parse(this._call(this.bridge.build_rig, JSON.stringify(parts)));
  }

  // The configuration as a page to print (lib/cheatSheet.py)
  cheatSheet(sections, chosen) {
    return this._call(this.bridge.cheat_sheet, JSON.stringify(sections), JSON.stringify(chosen));
  }

  // {channel: device} the configuration's commands point to, or the user chose
  deviceGuess(sections, chosen) {
    return JSON.parse(this._call(this.bridge.device_guess, JSON.stringify(sections), JSON.stringify(chosen)));
  }

  // A button's list in one sentence (lib/buttonWords.py): row {column: cell},
  // context {devices, global_channel, presets, banks}
  buttonWords(row, press, context) {
    return this._call(this.bridge.button_words, JSON.stringify(row), press, JSON.stringify(context));
  }

  // What each of the list's commands does, "" for the empty ones; button: a
  // switch sends the list, so it has a release
  commandLines(row, button, context) {
    return JSON.parse(this._call(this.bridge.command_lines, JSON.stringify(row), button, JSON.stringify(context)));
  }

  deviceName(device, type, number, on, toggle) {
    return this.bridge.device_name(device, type, String(number), String(on), String(toggle));
  }

  shown(text, width) {
    return this.bridge.shown(text, width);
  }

  // A file the tools come with: the demo, a template
  async fetchFile(path) {
    const r = await fetch(...fresh(new URL(path, this.base)));
    if (!r.ok) throw new Error(`cannot load ${path}`);
    return new Uint8Array(await r.arrayBuffer());
  }
}
