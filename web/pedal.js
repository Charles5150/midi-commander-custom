// The pedal over Web MIDI: the SysEx protocol of python/lib/midiDevice.py and
// the slot reading and writing of python/lib/slotIO.py, for the browser.

export const MANUF_ID = 0x7d;
export const CMD = {
  ERASE_FLASH: 52, RSP_ERASE_FLASH: 53,
  WRITE_FLASH: 54, RSP_WRITE_FLASH: 55,
  READ_FLASH: 56, RSP_READ_FLASH: 57,
  GET_VERSION: 58, RSP_GET_VERSION: 59,
  RESET: 60,
  GET_PEDALS: 62, RSP_GET_PEDALS: 63,
  SELECT_SLOT: 64, RSP_SELECT_SLOT: 65,
  PRESS_BUTTON: 66, RSP_PRESS_BUTTON: 67,
  GET_STATE: 68, RSP_GET_STATE: 69,
  GET_SCREEN: 70, RSP_GET_SCREEN: 71,
  SET_TEXT: 72, RSP_SET_TEXT: 73,
  ENTER_DFU: 74, RSP_ENTER_DFU: 75,
  BANNER: 76, RSP_BANNER: 77,
  SET_PEDAL: 80, RSP_SET_PEDAL: 81,
  SELF_TEST: 84, RSP_SELF_TEST: 85,
};
const ENTER_DFU_CHECK = [0x44, 0x46];
// Where host text goes on the display, and how long it stays (midiDevice.TEXT_PLACES, TEXT_KEEP)
export const TEXT_PLACE = { info: 0, name: 1, line: 2, small: 3 };
export const TEXT_KEEP = { bank: 0, always: 1, moment: 2 };
export const SWITCHES = ["1", "2", "3", "4", "A", "B", "C", "D", "DOWN", "UP"];
export const LED_LEVELS = 16;
export const SCREEN_WIDTH = 130;         // columns in the pedal's buffer, 128 shown
export const SCREEN_HEIGHT = 64;
const SCREEN_PARTS = (SCREEN_HEIGHT / 8) * 2;
const SCREEN_PART_BYTES = SCREEN_WIDTH / 2;
const GONE = "the pedal was disconnected";
const WRITE_TRIES = 4;                    // see slotIO._write_chunk (#147)
const SELECT_TRIES = 3;                   // see slotIO.select_slot

// iPadOS says it is a Mac, but a Mac has no touch screen
export const isIOS = () => typeof navigator !== "undefined" &&
  (/iPad|iPhone|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1));
export const noWebMidi = () => isIOS()
  ? "Safari has no Web MIDI: on an iPad or iPhone, open this page in a browser app that adds it, such as Web MIDI Browser"
  : "this browser has no Web MIDI: use Chrome, Edge or Opera";

export class Timeout extends Error {}
export class NotFound extends Error {}
// Not a Timeout: that is a pedal which may answer yet, or firmware that cannot
export class Gone extends Error {}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const matches = (port) => /STM|MIDI Commander/.test(port.name || "");
// With USB_Ports at 3 the pedal is three ports: 1 the pedal, 2 its DIN output,
// 3 the pedal again. Named by the pedal on macOS and Linux, numbered by Windows
// ("MIDIOUT2 (MIDI Commander Custom)"), as in lib/midiDevice.py.
export function portKind(name) {
  if (/\bDIN\b|^MIDI(IN|OUT)2 \(|\bMIDI 2 \d+:\d+$/.test(name)) return "din";
  if (/\bConfig\b|^MIDI(IN|OUT)3 \(|\bMIDI 3 \d+:\d+$/.test(name)) return "config";
  return "pedal";
}
// The port meant for the tools first; never the DIN one, whose SysEx would go
// out to whatever is plugged in there
const pedalPort = (ports) => {
  // forEach, since the iOS Web MIDI browsers' maps have no iterable values()
  const all = [];
  ports.forEach((p) => all.push(p));
  const found = all.filter((p) => matches(p) && portKind(p.name) !== "din");
  return found.find((p) => portKind(p.name) === "config") || found[0];
};

export function versionAtLeast(version, major, minor) {
  const parts = String(version).trim().split(".").slice(0, 2).map((p) => parseInt(p, 10));     // "1.45-cfw.1" is 1.45
  if (parts.some(Number.isNaN)) return false;
  while (parts.length < 2) parts.push(0);
  return parts[0] > major || (parts[0] === major && parts[1] >= minor);
}

// The pedal's version is older than the newest (#215); false when either
// cannot be read, as nothing can be said then ("1.45-cfw.1" is 1.45)
export function versionBehind(version, newest) {
  const parse = (v) => { const m = /^\s*v?(\d+)\.(\d+)/.exec(String(v ?? "")); return m ? [+m[1], +m[2]] : null; };
  const a = parse(version), b = parse(newest);
  return Boolean(a && b && (a[0] < b[0] || (a[0] === b[0] && a[1] < b[1])));
}

export function unpack7(data) {
  const out = [];
  for (let i = 0; i < data.length; i += 8) {
    const high = data[i];
    data.slice(i + 1, i + 8).forEach((low, k) => out.push((low & 0x7f) | ((high >> k) & 1 ? 0x80 : 0)));
  }
  return out;
}

export function parseState(d) {
  const text = (a) => String.fromCharCode(...a.map((b) => (b >= 0x20 && b <= 0x7e ? b : 0x20))).trimEnd();
  const toggles = d[2] | (d[3] << 7);
  return {
    bank: d[0],
    slot: d[1],
    toggles: [...Array(8)].map((_, i) => Boolean((toggles >> i) & 1)),
    bankName: text(d.slice(4, 8)),
    labels: [...Array(8)].map((_, i) => text(d.slice(8 + 4 * i, 12 + 4 * i))),
    leds: d.slice(40, 50).map((v) => Math.min(v, LED_LEVELS)),
    frame: d.length >= 53 ? d[50] | (d[51] << 7) : null,
    asleep: d.length >= 53 ? Boolean(d[52]) : false,
    safeMode: d.length >= 62 ? Boolean(d[61]) : false,
    // The bank Bank Up / Down are showing, not yet confirmed (Bank_Preview, 0.66)
    preview: d.length >= 63 && d[62] < 0x7f ? d[62] : null,
  };
}

// A SELF_TEST answer (1.40): presses and bounces per switch, 7 bits that
// wrap, and the switches down, in SWITCHES order (midiDevice.parse_self_test)
export function parseSelfTest(d) {
  const n = SWITCHES.length;
  if (d.length < 2 * n + 2) throw new Error(`self-test answer too short: ${d.length} bytes`);
  const down = d[2 * n] | (d[2 * n + 1] << 7);
  return {
    presses: SWITCHES.map((_, i) => d[2 * i]),
    bounces: SWITCHES.map((_, i) => d[2 * i + 1]),
    down: SWITCHES.map((_, i) => Boolean((down >> i) & 1)),
  };
}

// The self-test's sums and what they say, as python/lib/selfTest.py
const SWITCH_NAMES = { DOWN: "Bank Down", UP: "Bank Up" };
const switchName = (i) => SWITCH_NAMES[SWITCHES[i]] || SWITCHES[i];
const switchTitle = (i) => SWITCH_NAMES[SWITCHES[i]] || `Switch ${SWITCHES[i]}`;
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const SPIKE = 150, STILL = 40, LED_STEP_MS = 400;

export function selfTestLeds(elapsedMs) {
  const step = Math.floor(elapsedMs / LED_STEP_MS) % (SWITCHES.length + 1);
  return step === SWITCHES.length ? (1 << SWITCHES.length) - 1 : 1 << step;
}

export function scratches(s) {
  let n = 0;
  for (let i = 0; i + 4 < s.length; i++) {
    const [a0, a, b, c, c1] = s.slice(i, i + 5);
    if (Math.max(Math.abs(a0 - a), Math.abs(a - c), Math.abs(c - c1)) <= STILL && Math.min(Math.abs(b - a), Math.abs(b - c)) >= SPIKE) n++;
  }
  return n;
}

export class SelfTestTally {
  constructor() {
    const zeros = () => SWITCHES.map(() => 0);
    this.presses = zeros();
    this.bounces = zeros();
    this.down = SWITCHES.map(() => false);
    this.everUp = SWITCHES.map(() => false);
    this.last = { presses: zeros(), bounces: zeros() };
    this.pedals = [[], []];
  }

  add(a) {
    SWITCHES.forEach((_, i) => {
      this.presses[i] += (a.presses[i] - this.last.presses[i] + 128) % 128;
      this.bounces[i] += (a.bounces[i] - this.last.bounces[i] + 128) % 128;
      this.down[i] = a.down[i];
      this.everUp[i] = this.everUp[i] || !a.down[i];
    });
    this.last = { presses: a.presses.slice(), bounces: a.bounces.slice() };
  }

  addPedals(readings) {
    readings.slice(0, 2).forEach(([raw], i) => this.pedals[i].push(raw));
  }

  report() {
    const out = [];
    SWITCHES.forEach((_, i) => {
      if (!this.everUp[i]) out.push(`${switchTitle(i)} was down the whole time: it is stuck, or something is resting on it.`);
    });
    SWITCHES.forEach((_, i) => {
      if (this.bounces[i]) out.push(`${switchTitle(i)} bounced ${plural(this.bounces[i], "time", "times")} in ${plural(this.presses[i], "press", "presses")}: ` +
        "it is wearing out and may fire twice on stage. Press it a few dozen times more to see if it keeps doing it; if it does, the switch wants replacing.");
    });
    this.pedals.forEach((s, i) => {
      const n = scratches(s);
      if (n) out.push(`Expression ${i + 1} jumped and came straight back ${plural(n, "time", "times")}: its pot is scratchy, or the cable or jack is loose. Try another cable first.`);
    });
    const untried = SWITCHES.map((_, i) => i).filter((i) => !this.presses[i] && this.everUp[i]).map(switchName);
    if (untried.length) out.push(`Not pressed: ${untried.join(", ")}.`);
    if (!out.length) out.push("Every switch pressed cleanly, with no bounce.");
    return out;
  }
}

export class Pedal {
  constructor(access, input, output) {
    this.access = access;
    this.input = input;
    this.output = output;
    this.queue = [];          // SysEx answers, data after F0 7D
    this.waiters = [];
    this.onMessage = null;    // everything else the pedal sends, for a monitor
    this.onGone = null;
    this.pause = 5;           // ms between written blocks; the simulated pedal needs none
    // The iOS Web MIDI browsers give every port's messages to every port's
    // listeners, calling them with this = the port that received
    const pedal = this;
    this._listen = function (e) { if (this === input || this === undefined) pedal._receive(Array.from(e.data)); };
    input.addEventListener("midimessage", this._listen);
    this._state = (e) => {
      if (e.port.id === input.id && e.port.state === "disconnected" && this.onGone) this.onGone();
    };
    access.addEventListener("statechange", this._state);
  }

  // Open the pedal's ports, asking for Web MIDI with SysEx unless given it
  static async open(access = null) {
    if (!access) {
      if (!navigator.requestMIDIAccess) throw new NotFound(noWebMidi());
      access = await navigator.requestMIDIAccess({ sysex: true });
    }
    // The iOS Web MIDI browsers give MIDI without SysEx until their settings allow it
    if (access.sysexEnabled === false) throw new NotFound(isIOS()
      ? "this browser gives MIDI without SysEx: turn SysEx on in the app's settings, then reload the page"
      : "the browser gave MIDI without SysEx, which the configurator needs");
    const input = pedalPort(access.inputs);
    const output = pedalPort(access.outputs);
    if (!input || !output) throw new NotFound("no Midi Commander found: check the USB cable, and close other programs using it");
    await input.open();
    await output.open();
    return new Pedal(access, input, output);
  }

  close() {
    this.input.removeEventListener("midimessage", this._listen);
    this.access.removeEventListener("statechange", this._state);
    this.closed = true;
    this.waiters.forEach((w) => { clearTimeout(w.timer); w.reject(new Gone(GONE)); });
    this.waiters = [];
  }

  _receive(data) {
    // A SysEx in our own number is an answer to the page; any other, an MMC or
    // a stored string, is what a button sent
    if (data[0] !== 0xf0 || data[1] !== MANUF_ID) {
      if (this.onMessage) this.onMessage(data);
      return;
    }
    const msg = data.slice(1, data[data.length - 1] === 0xf7 ? -1 : undefined);
    for (let i = 0; i < this.waiters.length; i++) {
      const w = this.waiters[i];
      if (msg[1] === w.rsp && (!w.accept || w.accept(msg.slice(2)))) {
        this.waiters.splice(i, 1);
        clearTimeout(w.timer);
        w.resolve(msg.slice(2));
        return;
      }
    }
    this.queue.push(msg);
    if (this.queue.length > 64) this.queue.shift();
  }

  flush() {
    this.queue = [];
  }

  // Once closed nothing is sent: plugged in again the pedal is there, on the
  // same port, and would do as told with nobody listening to its answer
  send(data) {
    if (this.closed) return;
    this.output.send([0xf0, MANUF_ID, ...data, 0xf7]);
  }

  // The data after the answer code rsp; accept can pass over stale answers
  waitFor(rsp, timeout = 2000, accept = null) {
    if (this.closed) return Promise.reject(new Gone(GONE));
    const i = this.queue.findIndex((m) => m[1] === rsp && (!accept || accept(m.slice(2))));
    if (i >= 0) return Promise.resolve(this.queue.splice(i, 1)[0].slice(2));
    return new Promise((resolve, reject) => {
      const w = { rsp, accept, resolve, reject };
      w.timer = setTimeout(() => {
        this.waiters.splice(this.waiters.indexOf(w), 1);
        reject(new Timeout(`no answer ${rsp} from the pedal`));
      }, timeout);
      this.waiters.push(w);
    });
  }

  // An answer still queued is a late one, to a request given up on: taken for
  // this one's, every answer after it would be one behind, and a block lost on
  // its way would pass for written
  async ask(data, rsp, timeout, accept) {
    this.queue = this.queue.filter((m) => m[1] !== rsp);
    const answer = this.waitFor(rsp, timeout, accept);
    this.send(data);
    return answer;
  }

  async version() {
    const d = await this.ask([CMD.GET_VERSION], CMD.RSP_GET_VERSION, 1000);
    return String.fromCharCode(...d).trim();
  }

  // Point the next read or write at slot 0-3, or with null only ask.
  // {target, active, valid: [slots holding a configuration]}
  async selectSlot(slot = null) {
    const d = await this.ask([CMD.SELECT_SLOT, slot === null ? 0x7f : slot], CMD.RSP_SELECT_SLOT, 1000);
    return { target: d[0], active: d[1], valid: [0, 1, 2, 3].filter((s) => d[2] & (1 << s)) };
  }

  // select_slot's rules (python/lib/slotIO.py): the active slot is asked for,
  // never assumed; firmware before 0.24, which does not answer, has slot 0 only;
  // and a slot the pedal did not take is refused, not read or written. Only its
  // version says the firmware is that old: newer firmware whose answer was lost
  // is asked again, as it may still point at another slot.
  async useSlot(slot = null) {
    const select = async (s) => {
      for (let attempt = 1; ; attempt++) {
        try {
          return await this.selectSlot(s);
        } catch (e) {
          if (!(e instanceof Timeout)) throw e;
          if (!versionAtLeast(await this.version(), 0, 24)) return null;
          if (attempt === SELECT_TRIES) throw e;
        }
      }
    };
    const now = await select(null);
    const answer = now && await select(slot === null ? now.active : slot);
    if (!answer) {
      if (slot !== null && slot !== 0) throw new Error("this firmware has a single configuration; slots need 0.24 or later");
      return { target: 0, active: 0, valid: [0], single: true };
    }
    const { target, active, valid } = answer;
    if (slot !== null && target !== slot) throw new Error(`the pedal did not accept slot ${slot + 1}`);
    return { target, active, valid };
  }

  async readChunk(index, timeout = 1000) {
    const hi = (index >> 7) & 0x7f, lo = index & 0x7f;
    const d = await this.ask([CMD.READ_FLASH, hi, lo], CMD.RSP_READ_FLASH, timeout,
      (a) => a.length >= 34 && a[0] === hi && a[1] === lo);
    const out = new Uint8Array(16);
    for (let i = 0; i < 16; i++) out[i] = (d[2 + 2 * i] << 4) | (d[3 + 2 * i] & 0x0f);
    return out;
  }

  // numBytes of the selected slot from byte start, a multiple of 16
  async readSettings(numBytes, progress, start = 0) {
    const chunks = Math.ceil(numBytes / 16);
    const out = new Uint8Array(chunks * 16);
    for (let i = 0; i < chunks; i++) {
      out.set(await this.readChunk(start / 16 + i), i * 16);
      if (progress) progress(i + 1, chunks);
    }
    return out.slice(0, numBytes);
  }

  // The selected slot, as slotIO.read_image: {data, image}
  async readImage(version, sizes, progress) {
    const data = await this.readSettings(sizes.config, progress);
    let image = data;
    const append = (offset, bytes) => {
      const out = new Uint8Array(offset + bytes.length).fill(0xff);
      out.set(image);
      out.set(bytes, offset);
      image = out;
    };
    if (versionAtLeast(version, 0, 26) && data[37] === 1) {
      append(sizes.doubleOffset, await this.readSettings(sizes.double, progress, sizes.doubleOffset));
    }
    // The second extension area counts when it starts with its marker (0.90)
    if (versionAtLeast(version, 0, 90) && sizes.ext2) {
      const head = await this.readSettings(16, null, sizes.ext2Offset);
      if (String.fromCharCode(...head.slice(0, 4)) === "EXT2") {
        const rest = await this.readSettings(sizes.ext2 - 16, progress, sizes.ext2Offset + 16);
        const ext2 = new Uint8Array(sizes.ext2);
        ext2.set(head);
        ext2.set(rest, 16);
        append(sizes.ext2Offset, ext2);
      }
    }
    return { data, image };
  }

  async _writeChunk(x, chunk, log) {
    const data = [CMD.WRITE_FLASH, (x >> 7) & 0x7f, x & 0x7f];
    for (const b of chunk) data.push(b >> 4, b & 0x0f);
    for (let attempt = 0; attempt < WRITE_TRIES; attempt++) {
      let answer;
      try {
        answer = await this.ask(data, CMD.RSP_WRITE_FLASH, 2000);
      } catch (e) {
        if (!(e instanceof Timeout)) throw e;
        this.flush();   // a late answer must not pass for the next block's
        let back;
        try {
          back = await this.readChunk(x);
        } catch (e2) {
          if (e2 instanceof Timeout) continue;
          throw e2;
        }
        if (back.every((b, i) => b === chunk[i])) {
          log(`No answer for byte ${x * 16}, but it was written`);
          return;
        }
        log(`No answer for byte ${x * 16}: sending it again`);
        continue;
      }
      if (answer.length && answer[0]) throw new Error(`the pedal could not write its flash at byte ${x * 16}`);
      return;
    }
    throw new Timeout(`no answer from the pedal for byte ${x * 16}, ${WRITE_TRIES} times`);
  }

  // Erase the selected slot and write image into it (slotIO.write_image)
  async writeImage(version, config, image, log = () => {}, progress, ext2Offset = 34816) {
    if (image.length > ext2Offset && !versionAtLeast(version, 0, 90)) {
      log("WARNING: the MIDI map and the long press labels need firmware 0.90 or later; writing everything else");
      image = config[37] === 1 ? image.slice(0, ext2Offset) : config;
    }
    if (image.length > config.length && !versionAtLeast(version, 0, 26)) {
      log("WARNING: double press needs firmware 0.26 or later; writing everything else");
      image = Uint8Array.from(config);
      image[37] = 0;
    }
    log("Erasing the slot");
    const erased = await this.ask([CMD.ERASE_FLASH, 0x42, 0x24], CMD.RSP_ERASE_FLASH, 5000);
    if (erased.length && erased[0]) throw new Error("the pedal could not erase its flash");
    const chunks = Math.ceil(image.length / 16);
    for (let x = 0; x < chunks; x++) {
      if (progress) progress(x + 1, chunks);
      const chunk = new Uint8Array(16).fill(0xff);
      chunk.set(image.slice(x * 16, x * 16 + 16));
      if (chunk.every((b) => b === 0xff)) continue;
      await this._writeChunk(x, chunk, log);
      if (this.pause) await sleep(this.pause);
    }
  }

  reset() {
    this.send([CMD.RESET]);
  }

  async getState() {
    return parseState(await this.ask([CMD.GET_STATE], CMD.RSP_GET_STATE, 1000));
  }

  // The whole screen buffer, SCREEN_WIDTH x SCREEN_HEIGHT / 8 bytes
  async getScreen() {
    const buffer = [];
    for (let part = 0; part < SCREEN_PARTS; part++) {
      const d = await this.ask([CMD.GET_SCREEN, part], CMD.RSP_GET_SCREEN, 1000, (a) => a[0] === part);
      const chunk = unpack7(d.slice(1));
      if (chunk.length !== SCREEN_PART_BYTES) throw new Error(`screen part ${part} has ${chunk.length} bytes`);
      buffer.push(...chunk);
    }
    return buffer;
  }

  async press(sw, down) {
    await this.ask([CMD.PRESS_BUTTON, SWITCHES.indexOf(sw), down ? 1 : 0], CMD.RSP_PRESS_BUTTON, 1000);
  }

  // Hold expression pedal 0-1 at position 0 (heel) to 16383 (toe), or with
  // hold false give it back its jack (firmware 0.70)
  async setPedal(pedal, hold, position = 0) {
    await this.ask([CMD.SET_PEDAL, pedal, hold ? 1 : 0, (position >> 7) & 0x7f, position & 0x7f], CMD.RSP_SET_PEDAL, 1000);
  }

  // Text on the display (firmware 0.46), as midiDevice.text_sysex: place
  // TEXT_PLACE (line: the whole line, large), keep TEXT_KEEP; an empty text
  // gives the place back to the bank. Only what the display draws is sent.
  async setText(text, place = TEXT_PLACE.line, keep = TEXT_KEEP.always) {
    const body = [...String(text)].map((c) => (c.charCodeAt(0) >= 0x20 && c.charCodeAt(0) <= 0x7e ? c.charCodeAt(0) : 0x3f)).slice(0, 32);
    await this.ask([CMD.SET_TEXT, place, keep, ...body], CMD.RSP_SET_TEXT, 1000);
  }

  // [[raw 0-4095, CC value], ...] for the two expression jacks
  async getPedals() {
    const d = await this.ask([CMD.GET_PEDALS], CMD.RSP_GET_PEDALS, 1000);
    return [0, 1].map((i) => [(d[3 * i] << 7) | d[3 * i + 1], d[3 * i + 2]]);
  }

  // Keep the self-test going 3 s more with the LEDs of the mask lit, or end
  // it (firmware 1.40); see parseSelfTest
  async selfTest(on, leds = 0) {
    return parseSelfTest(await this.ask([CMD.SELF_TEST, on ? 1 : 0, leds & 0x7f, (leds >> 7) & 0x07], CMD.RSP_SELF_TEST, 1000));
  }

  // Restart in the stock bootloader's DFU mode (firmware 0.58): true when on its way
  async enterDfu() {
    const d = await this.ask([CMD.ENTER_DFU, ...ENTER_DFU_CHECK], CMD.RSP_ENTER_DFU, 1000);
    return d.length > 0 && d[0] === 0;
  }
}
