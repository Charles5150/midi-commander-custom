// The songs of a setlist, moved about (#256). A setlist is its positions, a
// bank in each and "" where there is none; each of these gives a new list of
// the same length. python/lib/setlistEdit.py does the same for the desktop.

// The place of the last song, -1 with none
export function last(banks) {
  return banks.findLastIndex((b) => b !== "");
}

// The song at from goes to to, and those between close up
export function move(banks, from, to) {
  const out = [...banks];
  out.splice(to, 0, ...out.splice(from, 1));
  return out;
}

// An empty position at i for a song to come. The songs from there on go one
// down, as far as the next empty position; null when there is none left.
export function insert(banks, i) {
  const gap = banks.indexOf("", i);
  return gap < 0 ? null : move(banks, gap, i);
}

// Position i out, and the songs after it one up
export function remove(banks, i) {
  return [...banks.slice(0, i), ...banks.slice(i + 1), ""];
}

// What can be done at position i
export function can(banks, i) {
  const end = last(banks), song = banks[i] !== "";
  return { up: song && i > 0, down: song && i < end, insert: song && banks.indexOf("", i) >= 0, remove: i <= end };
}
