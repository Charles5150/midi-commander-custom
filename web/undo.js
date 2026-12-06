// Undo and redo (#210): the configuration after each change, as text, the
// newest LIMIT kept. As lib/undoHistory.py does on the desktop.

export const LIMIT = 100;

export class Undo {
  constructor() { this.reset(null); }

  // A configuration opened: nothing to undo or redo
  reset(snap) { this.past = []; this.future = []; this.current = snap; }

  // The configuration after a change; false when it is the same
  note(snap) {
    if (snap === this.current) return false;
    if (this.current !== null) this.past.push(this.current);
    if (this.past.length > LIMIT) this.past.shift();
    this.current = snap;
    this.future = [];
    return true;
  }

  get canUndo() { return this.past.length > 0; }
  get canRedo() { return this.future.length > 0; }

  // The configuration to go back to, or null
  undo() {
    if (!this.past.length) return null;
    this.future.push(this.current);
    this.current = this.past.pop();
    return this.current;
  }

  redo() {
    if (!this.future.length) return null;
    this.past.push(this.current);
    this.current = this.future.pop();
    return this.current;
  }
}
