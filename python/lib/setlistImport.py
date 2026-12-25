"""A setlist exported from BandHelper, OnSong, AbleSet or any other app, read
into one of the pedal's setlists and its bank names: the night's songs in
seconds.

What is read, whatever made it:

- a CSV (comma, semicolon or tab) whose header has a Title, Song or Name
  column, and maybe a Tempo or BPM one; without such a header, the first
  column is the song, or the second when the first only counts them;
- an HTML song list (OnSong's), the cells of its Title column;
- plain text, one song a line; a leading number ("1.", "01 -", "3)") and a
  trailing length ("4:05") or tempo ("120 BPM") are taken off, and lines
  saying only "Set 2", "Encore" or "Break" are skipped.

Each song goes to the bank whose name it carries: the bank's info line, or its
large name, starts the song's title, letters and digits compared, case and
accents ignored. A song no bank carries takes the first free bank, one with no
name and nothing on its buttons or on entering it, named from the title (its
large name the first letters, its info line the title cut to fit, or shortened
another way when that would read as another song's), unless new banks are not
wanted. With tempo, a song's BPM becomes the Tap Set its bank
sends on entering. The setlist chosen is replaced; the other three are kept.
"""

import codecs
import csv
import html
import io
import re
import unicodedata
from dataclasses import dataclass

import pandas as pd

from lib.configPacker import (
    BANK_ENTER_SECTION, SETLIST_SECTION, empty_bank_enter_settings, setlist_frame, setlists,
)
from lib.configSchema import SLOTS
from lib.displayText import display_text
from lib.flashLayout import NUM_BANKS, SETLIST_COUNT, SETLIST_MAX, SETLIST_NAME_LEN

NAMING = "Bank_Naming"
BUTTONS = "Button_Settings"
LARGE, SMALL = "Bank_Name_Large", "Bank_Info_Small"
LARGE_LEN, SMALL_LEN = 4, 8
TEMPO_MIN, TEMPO_MAX = 30, 300

TITLE_HEADERS = ("title", "song", "songtitle", "songname", "name", "titel", "titulo", "titre")
TEMPO_HEADERS = ("tempo", "bpm")
# Lines of a text setlist that divide it rather than name a song
DIVIDER = re.compile(r"^(set\s*\d*|set\s*(list|break)|encore|break|intermission|pause|descanso|bis)\s*:?$", re.I)
NUMBERED = re.compile(r"^\s*\d{1,3}\s*[.):\-](?!\d)\s*")      # not 7-11 nor 10:15 Saturday Night
COUNTED = re.compile(r"^\s*(\d{1,3})\s+(?=\S)")
LENGTH = re.compile(r"\s*[\(\[]?\b\d{1,2}:\d{2}\b[\)\]]?\s*$")
BPM_AT_END = re.compile(r"\s*[\(\[,\-]?\s*(\d{2,3}(?:[.,]\d+)?)\s*bpm\b[\)\]]?\s*$", re.I)


@dataclass
class Song:
    title: str
    bpm: int = None


def _bpm(text):
    m = re.search(r"\d{2,3}(?:[.,]\d+)?", str(text or ""))
    if not m:
        return None
    bpm = round(float(m.group(0).replace(",", ".")))
    return bpm if TEMPO_MIN <= bpm <= TEMPO_MAX else None


def _key(text) -> str:
    """Letters and digits only, lower case, no accents: what names compare by."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in text.lower() if c.isalnum() and not unicodedata.combining(c))


def _header(cell) -> str:
    return _key(cell)


def _text_of(data) -> str:
    if isinstance(data, str):
        return data
    data = bytes(data)
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):     # Excel's "Unicode Text"
        return data.decode("utf-16", errors="replace")
    for codec in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(codec)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def _from_table(rows) -> list:
    """Songs of table rows, the first one perhaps a header."""
    rows = [[c.strip() for c in r] for r in rows if any(c.strip() for c in r)]
    if not rows:
        return []
    heads = [_header(c) for c in rows[0]]
    title = next((heads.index(h) for h in TITLE_HEADERS if h in heads), None)
    tempo = next((heads.index(h) for h in TEMPO_HEADERS if h in heads), None)
    if title is None:
        counted = len(rows) > 1 and all(len(r) > 1 and r[0].rstrip(".") == str(n) for n, r in enumerate(rows, 1))
        return [s for s in (_from_line(r[1 if counted else 0]) for r in rows) if s]
    songs = []
    for r in rows[1:]:
        name = r[title] if title < len(r) else ""
        if name and not DIVIDER.match(name):
            songs.append(Song(name, _bpm(r[tempo]) if tempo is not None and tempo < len(r) else None))
    return songs


def _from_line(line: str):
    line = line.strip().strip("﻿")
    if not line or not any(c.isalnum() for c in line) or DIVIDER.match(line):
        return None
    bpm = None
    for _ in range(2):      # the tempo and the length, in either order
        m = BPM_AT_END.search(line)
        if m:
            bpm = _bpm(m.group(1))
            line = line[:m.start()]
        line = LENGTH.sub("", line).rstrip(" -–—\t") or line      # 5:15 is a song too
    line = NUMBERED.sub("", line, count=1).strip(" -–—\t")
    return Song(line, bpm) if line else None


def _from_html(text: str) -> list:
    rows = []
    for tr in re.findall(r"<tr\b.*?</tr>", text, re.S | re.I):
        cells = re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", tr, re.S | re.I)
        rows.append([html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in cells])
    if rows:
        return _from_table(rows)
    items = re.findall(r"<li\b[^>]*>(.*?)</li>", text, re.S | re.I)
    return [s for s in (_from_line(html.unescape(re.sub(r"<[^>]+>", "", i))) for i in items) if s]


def _uncounted(lines: list) -> list:
    """The lines without their numbers when they all count up from 1, 1 Heroes,
    2 Jump, or again from 1 after a line that divides the setlist; else as
    they are, as in 99 Luftballons."""
    expected, most, again = 1, 0, False
    for l in lines:
        if DIVIDER.match(l.strip()):
            again = True
            continue
        m = COUNTED.match(l)
        n = int(m.group(1)) if m else None
        if n != expected and not (n == 1 and again):
            return lines
        expected, again = n + 1, False
        most = max(most, n)
    return [COUNTED.sub("", l, count=1) if not DIVIDER.match(l.strip()) else l for l in lines] if most > 1 else lines


def read_songs(data, filename: str = "") -> list:
    """The songs of a setlist export, in order: [Song(title, bpm or None)]."""
    text = _text_of(data)
    name = filename.lower()
    if name.endswith((".html", ".htm")) or re.search(r"<(table|tr|li)\b", text, re.I):
        return _from_html(text)
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return []
    first = lines[0]
    delimiter = max(",;\t", key=first.count)
    is_table = name.endswith((".csv", ".tsv")) or (
        first.count(delimiter) and any(_header(c) in TITLE_HEADERS for c in first.split(delimiter)))
    if is_table and not first.count(delimiter):     # one column: a comma is the title's, quoted or not
        return _from_table([",".join(r)] for r in csv.reader(io.StringIO(text)))
    if is_table:
        return _from_table(csv.reader(io.StringIO(text), delimiter=delimiter))
    return [s for s in (_from_line(l) for l in _uncounted(lines)) if s]


# --- banks ---------------------------------------------------------------------
def _cell(value) -> str:
    return "" if value is None or (isinstance(value, float) and pd.isna(value)) else str(value).strip()


def _bank_no(value):
    try:
        return int(float(_cell(value)))
    except ValueError:
        return None


def bank_names(sections: dict) -> dict:
    """{bank: (large name, info line)}."""
    out = {b: ("", "") for b in range(NUM_BANKS)}
    df = sections.get(NAMING)
    if df is not None:
        for _, row in df.iterrows():
            b = _bank_no(row.get("Bank_Number"))
            if b in out:
                out[b] = (_cell(row.get(LARGE)), _cell(row.get(SMALL)))
    return out


def _used(sections: dict) -> set:
    """Banks with a command on a button or on entering."""
    used = set()
    for name in (BUTTONS, "LongPress_Settings", "DoublePress_Settings", BANK_ENTER_SECTION):
        df = sections.get(name)
        if df is None:
            continue
        kinds = [c for c in df.columns if c.endswith("_CommandType")]
        for _, row in df.iterrows():
            if any(_cell(row.get(c)) not in ("", "Off") for c in kinds):
                used.add(_bank_no(row.get("Bank_Number")))
    return used


def match_bank(title: str, names: dict):
    """The bank carrying this song's name, or None: the longest name that
    starts the title wins, the lower bank on a tie. An info line that is the
    title shortened (see short_lines) wins over them all, and a large name
    that only starts its info line, COME over "Come Tog", carries no other
    song that starts as it does."""
    t = _key(title)
    short = {_key(s) for s in short_lines(title)}
    best, best_len = None, 0
    for b, (large, small) in sorted(names.items()):
        info = _key(small)
        if info and info in short:
            return b
        begins_info = info.startswith(_key(large)) and not t.startswith(info)
        for name in (small, large, large + small):
            if name == large and begins_info:
                continue
            k = _key(name)
            if len(k) >= 3 or (k and k == t):
                if t.startswith(k) and len(k) > best_len:
                    best, best_len = b, len(k)
    return best


def large_name(title: str) -> str:
    """Four characters for a bank's large name: the initials of a title of
    three words or more, else its first letters."""
    words = [w for w in re.split(r"[^0-9A-Za-z]+", display_text(title)) if w]
    if len(words) >= 3:
        text = "".join(w[0] for w in words)
    else:
        text = "".join(words)
    return text[:LARGE_LEN].upper()


def info_line(title: str) -> str:
    return display_text(title).strip()[:SMALL_LEN].rstrip()


def short_lines(title: str) -> list:
    """Other info lines for a title, when its first letters are another song's
    too: "SomeTold", then "SomeMe", for Somebody Told Me."""
    words = [w for w in re.split(r"[^0-9A-Za-z]+", display_text(title)) if w]
    if len(words) < 2:
        return []
    rest = "".join(w[0].upper() + w[1:] for w in words[1:])
    lines = [(words[0][:4] + rest)[:SMALL_LEN], words[0][:4] + words[-1][0].upper() + words[-1][1:4]]
    return [s for s in dict.fromkeys(lines) if len(s) >= 5]


def _new_name(title: str, bank: int, names: dict, others: dict) -> tuple:
    """(large, small) for a new bank: the first info line that finds this song
    in it next time, and still finds each of the others, {title: bank}, in its own."""
    choices = [(large_name(title), s) for s in dict.fromkeys([info_line(title)] + short_lines(title))]
    for choice in choices:
        with_it = {**names, bank: choice}
        if match_bank(title, with_it) == bank and all(match_bank(t, with_it) == b for t, b in others.items()):
            return choice
    return choices[-1]


def _set_name(sections: dict, bank: int, large: str, small: str):
    df = sections.get(NAMING)
    if df is None:
        df = pd.DataFrame(columns=["Bank_Number", LARGE, SMALL])
    df = df.copy().astype(object)
    hit = [i for i, v in df["Bank_Number"].items() if _bank_no(v) == bank]
    if hit:
        df.loc[hit[0], LARGE] = large
        df.loc[hit[0], SMALL] = small
    else:
        df = pd.concat([df, pd.DataFrame([{"Bank_Number": str(bank), LARGE: large, SMALL: small}])],
                       ignore_index=True)
    sections[NAMING] = df


def _set_tempo(sections: dict, bank: int, bpm: int) -> str:
    """Make the bank's enter list set bpm; a note when it cannot."""
    df = sections.get(BANK_ENTER_SECTION)
    if df is None:
        df = empty_bank_enter_settings()
    df = df.copy().astype(object)
    hit = [i for i, v in df["Bank_Number"].items() if _bank_no(v) == bank]
    if not hit:
        row = {c: "" for c in df.columns}
        row["Bank_Number"] = str(bank)
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        hit = [len(df) - 1]
    i = hit[0]
    free = None
    for slot in SLOTS:
        kind_col = f"{slot}_CommandType"
        if kind_col not in df.columns:
            break
        kind = _cell(df.at[i, kind_col])
        off = f"{slot}_Off" in df.columns and _cell(df.at[i, f"{slot}_Off"]).upper().startswith("Y")
        if kind == "Leave":
            break
        if kind == "Tap" and not off and _cell(df.at[i, f"{slot}_KeyMode_(Key)"]).lower().startswith("set"):
            df.at[i, f"{slot}_OnValue_(CC/PB)"] = str(bpm)
            sections[BANK_ENTER_SECTION] = df
            return ""
        if kind == "" and free is None:
            free = slot
    if free is None:
        return f"bank {bank} has no free command on entering for its tempo, {bpm} BPM"
    for col in [c for c in df.columns if c.startswith(f"{free}_")]:
        df.at[i, col] = "N" if col.startswith(f"{free}_Toggle") else ""
    df.at[i, f"{free}_CommandType"] = "Tap"
    df.at[i, f"{free}_KeyMode_(Key)"] = "Set"
    df.at[i, f"{free}_OnValue_(CC/PB)"] = str(bpm)
    sections[BANK_ENTER_SECTION] = df
    return ""


def import_setlist(sections: dict, songs: list, which: int = 1, name: str = None,
                   new_banks: bool = True, tempo: bool = False):
    """(sections, places, notes): the songs as setlist ``which``, 1-4, named
    ``name`` (None keeps its name). places is [(song, bank or None, how)],
    how being "found", "new" or "" when the song has no bank."""
    if not 1 <= which <= SETLIST_COUNT:
        raise ValueError(f"the setlist must be 1-{SETLIST_COUNT}, not {which}")
    if not songs:
        raise ValueError("no songs in the file")
    out = dict(sections)
    names = bank_names(out)
    used = _used(out)
    free = [b for b in range(NUM_BANKS) if names[b] == ("", "") and b not in used]
    places, notes, banks = [], [], []
    placed = {}         # {title: bank}, each title once
    made = {}           # {new bank: the title it was made for, as _key gives it}
    shared = {}         # {bank there was: the titles found in it}
    for song in songs:
        key = _key(song.title)
        bank, how = next((b for b, k in made.items() if k == key), None), "found"
        if bank is None:    # a bank made for another song is that song's
            bank = match_bank(song.title, {b: n for b, n in names.items() if b not in made})
            if bank is not None and song.title not in shared.setdefault(bank, []):
                shared[bank].append(song.title)
        if bank is None and new_banks and free:
            bank, how = free.pop(0), "new"
            names[bank] = _new_name(song.title, bank, names, placed)
            made[bank] = key
            _set_name(out, bank, *names[bank])
        if bank is not None:
            placed.setdefault(song.title, bank)
        if bank is None:
            places.append((song, None, ""))
            continue
        places.append((song, bank, how))
        if tempo and song.bpm:
            note = _set_tempo(out, bank, song.bpm)
            if note:
                notes.append(note)
        banks.append(bank)
    if not banks:       # an empty list would only lose the one there is
        raise ValueError("none of its songs is in a bank" + (", and no bank is free for them" if new_banks else ""))
    missing = [p[0].title for p in places if p[1] is None]
    if missing:
        notes.append(("no bank for " if not new_banks else "no free bank left for ")
                     + ", ".join(missing))
    for bank, titles in shared.items():
        if len({_key(t) for t in titles}) > 1:
            notes.append(f"{' and '.join(titles)} are both in bank {bank}, whose name starts them" if len(titles) == 2
                         else f"{', '.join(titles)} are all in bank {bank}, whose name starts them")
    if len(banks) > SETLIST_MAX:
        notes.append(f"a setlist holds {SETLIST_MAX} songs: the last {len(banks) - SETLIST_MAX} are left out")
        banks = banks[:SETLIST_MAX]
    g = out.get("Global_Settings")
    if g is not None:
        mode = {_cell(r.get("Label")): _cell(r.get("Value")) for _, r in g.iterrows()}.get("Setlist_Mode", "N")
        if mode.upper() not in ("Y", "YES", "1", "TRUE"):
            notes.append("Follow the setlist is off in the Global tab: Bank Up and Down go by number until it is on")
    lists = setlists(out.get(SETLIST_SECTION))
    old_name = lists[which][0]
    lists[which] = (old_name if name is None else display_text(name).strip()[:SETLIST_NAME_LEN], banks)
    out[SETLIST_SECTION] = setlist_frame(lists)
    return out, places, notes


# --- the MIDI each song sends --------------------------------------------------
# BandHelper and OnSong send raw MIDI, in hex, when a song is loaded: the
# pedal's change to the song's bank and the SysEx writing its title on the
# display, the title alone for a song no bank carries. The change goes first:
# from firmware 1.64 a title behind it is kept for the new bank, where older
# firmware clears it and shows the bank's own name. A title the bank's name
# already says is left out.
TEXT_SYSEX_HEAD = (0xF0, 0x7D, 72, 2, 0)   # set text, whole top line, until the bank changes
TEXT_SYSEX_MAX = 32


def _globals(sections: dict) -> dict:
    g = sections.get("Global_Settings")
    if g is None:
        return {}
    return {_cell(r.get("Label")): _cell(r.get("Value")) for _, r in g.iterrows()}


def title_sysex(title: str) -> list:
    """The SysEx putting the title on the display's top line until the bank
    changes; what does not fit scrolls, up to 32 characters."""
    body = [ord(c) for c in display_text(title).strip()[:TEXT_SYSEX_MAX]]
    return list(TEXT_SYSEX_HEAD) + body + [0xF7]


def hex_bytes(data) -> str:
    return " ".join(f"{b:02X}" for b in data)


def _named(title: str, name: tuple) -> bool:
    """Whether a bank's (large, small) name shows the whole title. A bank with
    no name has no title to add: its song is called after its number."""
    large, small = name
    return _key(title) in ("", _key(small), _key(large), _key(large + small)) or not (large or small)


def song_midi(sections: dict, songs: list, which: int = 1, banks: list = None):
    """([(song, bank or None, place or None, hex)], notes): for each song the
    bytes that take the pedal to its bank, by Bank_Change_Mode, and write its
    title on the display, unless the bank's own name says it already. place is
    the song's 0-based place in setlist which when the mode picks songs by place. banks, one per song, says where the
    songs are instead of their names."""
    if not 1 <= which <= SETLIST_COUNT:
        raise ValueError(f"the setlist must be 1-{SETLIST_COUNT}, not {which}")
    g = _globals(sections)
    mode = g.get("Bank_Change_Mode", "Off") or "Off"
    channel = g.get("Bank_Change_Channel", "Any")
    ch = int(channel) - 1 if channel.isdigit() and 1 <= int(channel) <= 16 else 0
    try:
        cc = max(0, min(127, int(float(g.get("Bank_Change_CC", "0") or 0))))
    except ValueError:
        cc = 0
    by_place = mode in ("Song PC", "Song CC") and g.get("Setlist_Mode", "N").upper() in ("Y", "YES", "1", "TRUE")
    order = setlists(sections.get(SETLIST_SECTION))[which][1]
    names = bank_names(sections)
    out, notes, unplaced, unbanked = [], [], [], []
    if mode not in ("PC", "CC", "Song PC", "Song CC"):
        notes.append("Change bank from MIDI is Off in the Global tab: the songs only write their title")
    for i, song in enumerate(songs):
        bank = banks[i] if banks is not None else match_bank(song.title, names)
        place, number = None, None
        if bank is None:
            unbanked.append(song.title)
        elif by_place:
            if bank in order:
                place = number = order.index(bank)
            else:
                unplaced.append(song.title)
        elif mode in ("PC", "CC", "Song PC", "Song CC"):
            number = bank
        if number is not None:
            data = [0xC0 | ch, number] if mode.endswith("PC") else [0xB0 | ch, cc, number]
            if not _named(song.title, names.get(bank, ("", ""))):
                data += title_sysex(song.title)
        else:
            data = title_sysex(song.title)
        out.append((song, bank, place, hex_bytes(data)))
    if unbanked and mode != "Off":
        notes.append("no bank carries " + ", ".join(unbanked) + ": only the title is sent")
    if unplaced:
        notes.append(f"not in setlist {which}: " + ", ".join(unplaced) + ": only the title is sent")
    return out, notes


def setlist_songs(sections: dict, which: int = 1):
    """(songs, banks) of setlist which, the songs titled by their banks'
    names, the info line when it is the longer."""
    names = bank_names(sections)
    banks = setlists(sections.get(SETLIST_SECTION))[which][1]
    songs = []
    for b in banks:
        large, small = names.get(b, ("", ""))
        songs.append(Song((small if len(small) >= len(large) else large) or f"Bank {b}"))
    return songs, banks


def midi_text(rows: list) -> str:
    """The messages as text to paste from: a // comment naming each song
    (BandHelper's Raw MIDI field takes them), then its bytes."""
    lines = []
    for i, (song, bank, place, data) in enumerate(rows, 1):
        where = "no bank" if bank is None else f"bank {bank}" + ("" if place is None else f", song {place + 1}")
        lines += [f"// {i}. {song.title} ({where})", data, ""]
    return "\n".join(lines)
