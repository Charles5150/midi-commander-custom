// The previous versions of the pedal's slots, kept before each write (#214).
//
// Writing a slot reads it first, to say what changes; that reading is kept in
// the browser, as a configuration CSV, so one wrong write does not lose what
// the slot held. A few are kept per slot, the newest; a reading the same as the
// newest kept for its slot is not kept again. As lib/slotHistory.py does on the
// desktop.

export const KEEP = 5;

// What keep() does to the versions there are: the one to add, or null when it
// is the same as the newest of its slot, and the ids to remove
export function plan(existing, version) {
  const mine = existing.filter((v) => v.slot === version.slot).sort((a, b) => b.when - a.when);
  if (mine.length && mine[0].csv === version.csv) return { add: null, remove: [] };
  return { add: version, remove: mine.slice(KEEP - 1).map((v) => v.id) };
}

// The file a version downloads as, as the desktop names it
export function fileName(v) {
  const d = new Date(v.when);
  const p = (n) => String(n).padStart(2, "0");
  const stamp = `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
  const name = (v.name || "").trim().replace(/[^\w-]+/g, "_").replace(/^_+|_+$/g, "") || "configuration";
  return `slot${v.slot + 1}-${stamp}-${name}.csv`;
}

// A store of versions in memory, as the tests use, with the same calls as
// the browser's below
export class MemoryStore {
  constructor() { this.items = new Map(); this.next = 1; }
  async all() { return [...this.items.values()]; }
  async put(v) { const id = this.next++; this.items.set(id, { ...v, id }); return id; }
  async remove(id) { this.items.delete(id); }
}

export class IndexedStore {
  constructor(name = "midi-commander") { this.name = name; this.db = null; }

  _open() {
    if (!this.db) {
      this.db = new Promise((resolve, reject) => {
        const req = indexedDB.open(this.name, 1);
        req.onupgradeneeded = () => req.result.createObjectStore("previous", { keyPath: "id", autoIncrement: true });
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }
    return this.db;
  }

  async _do(mode, fn) {
    const db = await this._open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction("previous", mode);
      const req = fn(tx.objectStore("previous"));
      tx.oncomplete = () => resolve(req.result);
      tx.onerror = () => reject(tx.error);
    });
  }

  all() { return this._do("readonly", (s) => s.getAll()); }
  put(v) { return this._do("readwrite", (s) => s.add(v)); }
  remove(id) { return this._do("readwrite", (s) => s.delete(id)); }
}

export class History {
  constructor(store) { this.store = store; }

  // Newest first
  async versions() {
    return (await this.store.all()).sort((a, b) => b.when - a.when);
  }

  // Keep what slot (0-3) holds, its CSV and name. True when kept, false when it
  // is the same as the newest kept for the slot
  async keep(slot, name, csv, when = Date.now()) {
    const { add, remove } = plan(await this.store.all(), { slot, name, csv, when });
    if (!add) return false;
    await this.store.put(add);
    for (const id of remove) await this.store.remove(id);
    return true;
  }
}
