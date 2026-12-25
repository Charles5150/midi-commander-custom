"""The previous versions of the pedal's slots, kept before each write (#214).

Writing a slot reads it first, to say what changes; that reading is kept here
as a configuration CSV, so one wrong write does not lose what the slot held.
Restoring a backup keeps the slots it replaces the same way (#281).
A few are kept per slot, the newest; a reading the same as the newest kept for
its slot is not kept again.

Each file is named slotN-YYYYMMDD-HHMMSS-Name.csv and opens in the
configurator like any other configuration.
"""

import datetime
import os
import re
import tempfile

from lib.slotIO import save_csv

# Versions kept per slot
KEEP = 5

NAME = re.compile(r"^slot([1-9])-(\d{8}-\d{6})(?:-(.*))?\.csv$", re.IGNORECASE)


def history_dir() -> str:
    """Where the versions are kept: MIDI_COMMANDER_HISTORY, or a folder in the
    user's home."""
    return os.environ.get("MIDI_COMMANDER_HISTORY") or os.path.join(
        os.path.expanduser("~"), "Midi Commander", "Previous versions")


def versions(folder=None) -> list:
    """The kept versions, newest first: dicts of path, slot (0-3), when
    (datetime) and name."""
    folder = folder or history_dir()
    found = []
    if not os.path.isdir(folder):
        return found
    for entry in os.listdir(folder):
        m = NAME.match(entry)
        if not m:
            continue
        try:
            when = datetime.datetime.strptime(m.group(2), "%Y%m%d-%H%M%S")
        except ValueError:
            continue
        found.append({"path": os.path.join(folder, entry), "slot": int(m.group(1)) - 1,
                      "when": when, "name": (m.group(3) or "").replace("_", " ")})
    found.sort(key=lambda v: (v["when"], v["path"]), reverse=True)
    return found


def _body(path) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def keep(slot, data, image, folder=None, when=None):
    """Keep the reading of ``slot`` (0-3), as read_image gives it. Returns the
    file's path, or None when it is the same as the newest kept for the slot."""
    folder = folder or history_dir()
    when = when or datetime.datetime.now()
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".csv", dir=folder)
    os.close(fd)
    try:
        name = save_csv(tmp, data, image, note=f"Slot {slot + 1} before a write")
        mine = [v for v in versions(folder) if v["slot"] == slot]
        if mine and _body(mine[0]["path"]) == _body(tmp):
            return None
        safe = re.sub(r"[^\w-]+", "_", str(name).strip()).strip("_") or "configuration"
        path = os.path.join(folder, f"slot{slot + 1}-{when:%Y%m%d-%H%M%S}-{safe}.csv")
        os.replace(tmp, path)
        tmp = None
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(path, 0o666 & ~umask)    # mkstemp makes it private
    finally:
        if tmp:
            os.remove(tmp)
    for old in [v for v in versions(folder) if v["slot"] == slot][KEEP:]:
        os.remove(old["path"])
    return path
