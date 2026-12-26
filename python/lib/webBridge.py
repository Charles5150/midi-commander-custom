"""The web configurator's way into the tools' own code.

The page (web/) runs this module in the browser with Pyodide, so a CSV is
read, checked and packed there exactly as CSV_to_Flash.py does it. What
crosses to JavaScript is plain JSON text and bytes: sections as
{name: {"columns": [...], "rows": [[text, ...], ...]}}, with "" for an empty cell.
"""

import json
import os
import tempfile
from math import ceil

import pandas as pd

import lib.binaryUnpacker as unpacker
import lib.bankSelect as bank_select
import lib.bulkEdit as bulk
from lib.blankConfig import blank_sections
from lib.configCsv import SECTION_ARGS, check_whole, read_config_csv, write_config_csv
from lib.configDiff import config_sections, diff, image_sections
from lib.configPacker import EXPRESSION_SECTION, empty_expression_settings, pack_config, pack_flash_image, sysex_problem
from lib.firmwareNeeds import warning
from lib.configSchema import schema
from lib.cheatSheet import cheat_sheet as _cheat_sheet
import lib.deviceDictionary as devices
import lib.rigWizard as rig
import lib.songFile as songs
import lib.setlistImport as setlist_import
from lib.displayText import display_text
# The sizes the page needs to read a slot come from here too
from lib.flashLayout import (  # noqa: F401
    CONFIG_SIZE, DOUBLE_PRESS_OFFSET, DOUBLE_PRESS_SIZE, EXT2_OFFSET, EXT2_SIZE, FLASH_PAGE_SIZE,
    GLOBAL_DEFAULTS, SLOT_PAGES,
)


def _bytes(data) -> bytes:
    """Bytes from Python, or from a JavaScript Uint8Array in the page."""
    return data.to_bytes() if hasattr(data, "to_bytes") else bytes(data)


def _cell(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value)


def _to_json(sections: dict) -> str:
    return json.dumps({
        name: {"columns": list(df.columns), "rows": [[_cell(v) for v in row] for row in df.itertuples(index=False)]}
        for name, df in sections.items()
    })


def _from_json(text: str) -> dict:
    """Sections as read_config_csv gives them: strings, NaN for an empty cell."""
    out = {}
    for name, sec in json.loads(text).items():
        rows = [[v if v != "" else float("nan") for v in row] for row in sec["rows"]]
        out[name] = pd.DataFrame(rows, columns=sec["columns"], dtype=object)
    return out


def shown(text: str, width: int) -> str:
    """What the pedal's display makes of text, cut to width characters."""
    return display_text(text)[:width]


def schema_json() -> str:
    return json.dumps(schema())


def _devices_json(found) -> str:
    return json.dumps([
        {"name": d["name"], "maker": d["maker"], "model": d.get("model", d["name"]),
         "setup": d.get("setup", ""), "community": d.get("community", False),
         "commands": [{"name": e["name"], "fields": devices.fields(e)} for e in d["commands"]]}
        for d in found
    ])


def devices_json() -> str:
    """The device dictionary, each command with the CSV fields it fills."""
    return _devices_json(devices.DEVICES)


def community_json() -> str:
    """The community devices, as devices_json gives them; the page puts
    lib/openmidi.json in place first, when they are asked for."""
    return _devices_json(devices.community())


def device_guess(text: str, chosen: str = "{}") -> str:
    """{channel: device} for sections JSON; `chosen`, {channel: device} picked."""
    found = devices.guess(devices.config_commands(_from_json(text)), json.loads(chosen))
    return json.dumps({str(ch): name for ch, name in found.items()})


def device_name(device: str, cmd_type: str, number: str, on: str, toggle: str) -> str:
    """The dictionary's name for a command on `device`, or ""."""
    return devices.entry_name(device, cmd_type, number, on, toggle) or ""


def cheat_sheet(text: str, chosen: str = "{}") -> str:
    """The configuration as a page to print, lib/cheatSheet.py."""
    return _cheat_sheet(_from_json(text), json.loads(chosen))


def _read_csv(data) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        f.write(_bytes(data))
        path = f.name
    try:
        return read_config_csv(path)
    finally:
        os.unlink(path)


def csv_to_sections(data: bytes) -> str:
    """A configuration CSV's bytes, as sections JSON."""
    return _to_json(_with_defaults(check_whole(_read_csv(data))))


def _with_defaults(sections: dict) -> dict:
    """An older CSV with the settings it lacks at their defaults, to see and
    edit, as the desktop configurator opens it. The pedal gets the same."""
    sections.setdefault(EXPRESSION_SECTION, empty_expression_settings())
    df = sections["Global_Settings"]
    have = set(df["Label"].astype(str).str.strip())
    missing = [(label, value) for label, value in GLOBAL_DEFAULTS.items() if label not in have]
    if missing:
        sections["Global_Settings"] = pd.concat(
            [df.astype(object), pd.DataFrame(missing, columns=["Label", "Value"], dtype=object)], ignore_index=True)
    return sections


def sections_to_csv(text: str, note: str = "Written by the web configurator") -> str:
    sections = _from_json(text)
    missing = [n for n, _ in SECTION_ARGS[:3] if n not in sections]
    if missing:
        raise ValueError(f"the configuration has no {', '.join(missing)}")
    kwargs = {arg: sections.get(name) for name, arg in SECTION_ARGS}
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        path = f.name
    try:
        write_config_csv(path, note=note, **kwargs)
        with open(path, encoding="utf-8") as f:
            return f.read()
    finally:
        os.unlink(path)


def pack(text: str):
    """(configuration, flash image) for sections JSON, as CSV_to_Flash.py packs
    them. Raises ValueError saying where, for anything the pedal would not take."""
    sections = _from_json(text)
    missing = [n for n, _ in SECTION_ARGS[:3] if n not in sections]
    if missing:
        raise ValueError(f"the configuration has no {', '.join(missing)}")
    sysex = sections.get("SysEx_Strings")
    if sysex is not None and "Bytes" in sysex.columns:
        index = sysex["Index"] if "Index" in sysex.columns else range(len(sysex))
        for i, text in zip(index, sysex["Bytes"]):
            problem = sysex_problem(text)
            if problem:
                raise ValueError(f"SysEx string {i}: {problem}")
    config = pack_config(sections)
    image = pack_flash_image(sections)
    pages = ceil(len(config) / FLASH_PAGE_SIZE)
    if pages > SLOT_PAGES:
        raise ValueError(f"the configuration needs {pages} flash pages, more than the {SLOT_PAGES} a slot has")
    return config, image


def check(text: str) -> str:
    """"" when the sections pack, otherwise what is wrong."""
    try:
        pack(text)
    except (ValueError, KeyError) as e:
        return str(e) or type(e).__name__
    return ""


def image_to_sections(data: bytes, image: bytes) -> str:
    """Sections JSON for a slot read from the pedal: its configuration, and the
    same followed by the extension areas it has (see slotIO.read_image)."""
    data, image = _bytes(data), _bytes(image)
    sections = unpacker.unpack_sections(data, image)
    # Through a CSV and back, so the cells are the text a CSV file holds
    csv = sections_to_csv(_to_json({k: v for k, v in sections.items() if v is not None}))
    return csv_to_sections(csv.encode("utf-8"))



def changes(data: bytes, image: bytes, text: str) -> str:
    """What writing sections JSON over a slot read from the pedal changes, as
    a JSON list of lines; [] when the slot already holds it."""
    pack(text)   # says what is wrong, where, as a write would
    return json.dumps(diff(image_sections(_bytes(data), _bytes(image)), config_sections(_from_json(text))))


def firmware_needs(text: str, version: str) -> str:
    """What a pedal on this firmware is too old for in sections JSON, as a
    JSON list of lines (lib/firmwareNeeds.py); [] when it knows it all."""
    return json.dumps(warning(config_sections(_from_json(text)), version))


def bank_note(cmd: str) -> str:
    """What to say beside a command, as JSON fields, whose bank is cut (lib/bankSelect.py); ""."""
    return bank_select.note(json.loads(cmd))


def bank_warning(text: str) -> str:
    """The Program Changes of sections JSON whose bank is cut, as a JSON list
    of lines; [] when there are none."""
    return json.dumps(bank_select.warning(_from_json(text)))


def on_pedal(text: str) -> str:
    """Sections JSON as the pedal holds them once written, kept to compare
    with later (#207); raises for one the pedal would not take."""
    return json.dumps(config_sections(_from_json(text)))


def changes_since(held: str, text: str) -> str:
    """{"problem", "changes"}: what stops the sections JSON from packing, as
    check says it, and what it changes from `held`, as on_pedal gave it: lines,
    or null when it does not pack or nothing is held. Packed once for both."""
    try:
        config, image = pack(text)
    except (ValueError, KeyError) as e:
        return json.dumps({"problem": str(e) or type(e).__name__, "changes": None})
    lines = diff(json.loads(held), image_sections(config, image)) if held else None
    return json.dumps({"problem": "", "changes": lines})


def save_song(text: str, bank: int) -> str:
    """{"name", "text"}: a bank of sections JSON as a song file (lib/songFile.py)."""
    sections = _from_json(text)
    return json.dumps({"name": songs.file_name(sections, bank), "text": songs.save_song(sections, bank)})


def load_song(text: str, data: bytes, bank: int) -> str:
    """{"sections", "notes"}: sections JSON with a song file's bytes loaded into bank."""
    sections, notes = songs.load_song(_from_json(text), _read_csv(data), bank)
    # Through a CSV and back, as the page keeps them
    csv = sections_to_csv(_to_json({k: v for k, v in sections.items() if v is not None}))
    return json.dumps({"sections": json.loads(csv_to_sections(csv.encode("utf-8"))), "notes": notes})


def import_setlist(text: str, data: bytes, filename: str, which: int, name: str, new_banks: bool,
                   tempo: bool) -> str:
    """{"sections", "places", "notes"}: sections JSON with a setlist export's
    songs as setlist which (lib/setlistImport.py); places [[title, bank or
    null, "found", "new" or ""]]."""
    songs_read = setlist_import.read_songs(_bytes(data), filename)
    sections, places, notes = setlist_import.import_setlist(
        _from_json(text), songs_read, int(which), name or None, bool(new_banks), bool(tempo))
    csv = sections_to_csv(_to_json({k: v for k, v in sections.items() if v is not None}))
    return json.dumps({"sections": json.loads(csv_to_sections(csv.encode("utf-8"))),
                       "places": [[s.title, b, how] for s, b, how in places], "notes": notes})


def song_midi(text: str, data, filename: str, which: int) -> str:
    """{"text", "rows", "notes"}: the MIDI each song sends from BandHelper or
    OnSong (lib/setlistImport.py), for the songs of a setlist export, or of
    setlist which when data is None; rows [[title, bank or null, place or
    null, hex]], text the messages to paste; none for an empty setlist."""
    sections = _from_json(text)
    banks = None
    if data is None or type(data).__name__ == "JsNull":   # the page's null
        data = None
        songs, banks = setlist_import.setlist_songs(sections, int(which))
    else:
        songs = setlist_import.read_songs(_bytes(data), filename)
    if not songs and data is not None:
        raise ValueError(f"no songs in {filename}")
    rows, notes = setlist_import.song_midi(sections, songs, int(which), banks)
    return json.dumps({"text": setlist_import.midi_text(rows), "notes": notes,
                       "rows": [[s.title, b, p, h] for s, b, p, h in rows]})


def rig_titles(names: str) -> str:
    """{template: the device's name} for a JSON list of template names."""
    return json.dumps({n: rig.title(n) for n in json.loads(names)})


def blank() -> str:
    """A configuration with nothing in it yet, as sections JSON."""
    return _to_json(blank_sections())


def build_rig(parts: str) -> str:
    """{"sections", "notes"}: a configuration for the devices of a JSON list of
    {"template", "csv" (its text), "channel", "follow"} (lib/rigWizard.py)."""
    devices = [{**p, "sections": _read_csv(p["csv"].encode("utf-8"))} for p in json.loads(parts)]
    sections, notes = rig.build_rig(devices)
    # Through a CSV and back, as the page keeps them
    csv = sections_to_csv(_to_json({k: v for k, v in sections.items() if v is not None}))
    return json.dumps({"sections": json.loads(csv_to_sections(csv.encode("utf-8"))), "notes": notes})


def button_words(row: str, press: str, context: str) -> str:
    """One sentence for a button's list, lib/buttonWords.py: `row` the row's
    cells by column, `context` {devices, global_channel, presets, banks}."""
    from lib.buttonWords import describe
    c = json.loads(context)
    return describe(json.loads(row), press, c.get("devices"), c.get("global_channel", ""),
                    c.get("presets"), c.get("banks"))


def command_lines(row: str, button: bool, context: str) -> str:
    """[line] for each command A-J of a list, "" for the empty ones; as button_words."""
    from lib.buttonWords import describe_each
    c = json.loads(context)
    return json.dumps(describe_each(json.loads(row), button, c.get("devices"), c.get("global_channel", ""),
                                    c.get("presets"), c.get("banks")))


def copy_to_banks(text: str, bank: int, button: str, first: int, last: int, count_up: bool) -> str:
    """{"sections", "banks"}: a button copied to the same button of a range of banks (lib/bulkEdit.py)."""
    sections, banks = bulk.copy_to_banks(_from_json(text), bank, button, first, last, bool(count_up))
    return json.dumps({"sections": json.loads(_to_json(sections)), "banks": banks})


def copy_enter_to_banks(text: str, bank: int, first: int, last: int, count_up: bool) -> str:
    """{"sections", "banks"}: a bank's enter list copied to a range of banks (lib/bulkEdit.py)."""
    sections, banks = bulk.copy_enter_to_banks(_from_json(text), bank, first, last, bool(count_up))
    return json.dumps({"sections": json.loads(_to_json(sections)), "banks": banks})


def enter_has_program(text: str, bank: int) -> bool:
    return bulk.enter_has_program(_from_json(text), bank)


def has_program(text: str, bank: int, button: str) -> bool:
    return bulk.has_program(_from_json(text), bank, button)


def replace_commands(text: str, kind: str, channel, number, new_channel, new_number) -> str:
    """{"sections", "changed", "outputs"}: a command replaced everywhere (lib/bulkEdit.py); "" for any."""
    def opt(v):
        v = str(v if v is not None else "").strip()
        return int(v) if v else None
    sections, changed, outputs = bulk.replace_everywhere(
        _from_json(text), kind, opt(channel), opt(number), opt(new_channel), opt(new_number))
    return json.dumps({"sections": json.loads(_to_json(sections)), "changed": changed, "outputs": outputs})
