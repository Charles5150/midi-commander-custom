"""Read and write configuration CSVs in the sectioned layout used by the GUI and tools.

A configuration CSV has three sections, each introduced by a line starting
with ``*`` and the section name. Lines starting with ``#`` are comments; a
``#`` anywhere else is data, as in a bank named ``F#m`` or a label ``C#1``.
"""

import codecs
import csv
import io
import re

import pandas as pd

from lib.cmdBinaryPacker import COMMAND_TYPES, IF_BANK_SWITCH_FIELDS
from lib.configSchema import BUTTON_FIELDS, EXPRESSION_FIELDS, GLOBAL_FIELDS, GLOBAL_GROUPS

PAD = "," * 50

# What pandas would take for an empty cell, as a spreadsheet's or a database's
# way of saying so. In a name or a label they are what someone wrote.
NO_VALUE = {"#N/A", "#N/A N/A", "#NA", "-1.#IND", "-1.#QNAN", "-NaN", "-nan", "1.#IND", "1.#QNAN", "<NA>",
            "N/A", "NA", "NULL", "NaN", "None", "n/a", "nan", "null"}
NAMES = {"Bank_Name_Large", "Bank_Info_Small", "Label", "On_Label", "Long_Label", "Name"}


def _without_no_values(df):
    """The frame with NO_VALUE words emptied, except where a name goes: the
    NAMES columns, the configuration's own name and a Cycle's label."""
    for col in df.columns:
        if col in NAMES:
            continue
        empty = df[col].isin(NO_VALUE)
        if col == "Value" and "Label" in df:
            empty &= df["Label"].str.strip().ne("ConfigName")
        elif col.endswith("_OnValue_(CC/PB)") and f"{col[0]}_CommandType" in df:
            empty &= df[f"{col[0]}_CommandType"].ne("Cycle")
        if empty.any():
            df[col] = df[col].mask(empty)
    return df


# The columns that hold Y or N, whatever the section, and the settings that do
YES_NO = {f["col"] for f in BUTTON_FIELDS + EXPRESSION_FIELDS if f["kind"] == "check"} | {"Keep"}
YES_NO_COMMAND = ("_Off", "_Toggle_(CC/PB/Note)", "_BankSelectHighByte_(PC)")
YES_NO_SETTINGS = {label for label, field in GLOBAL_FIELDS.items() if field["kind"] == "check"}
AS_YES_NO = {"TRUE": "Y", "YES": "Y", "1": "Y", "1.0": "Y", "FALSE": "N", "NO": "N", "0": "N", "0.0": "N"}


def _with_yes_and_no(df):
    """The frame with TRUE, which a spreadsheet writes by itself, and the other
    ways to say yes or no as the Y or N every tool looks for."""
    for col in df.columns:
        settings = col == "Value" and "Label" in df
        if not settings and col not in YES_NO and not (col[1:].startswith("_") and col[1:] in YES_NO_COMMAND):
            continue
        plain = df[col].str.strip().str.upper().map(AS_YES_NO)
        found = plain.notna()
        if settings:
            found &= df["Label"].str.strip().isin(YES_NO_SETTINGS)
        if found.any():
            df[col] = df[col].mask(found, plain)
    return df


def _with_commas(text: str) -> str:
    """The CSV with commas between its cells, whichever separator it came with."""
    title = re.search(r'^"?\*[^,;\t\n]*([,;\t])', text, re.M)
    if title is None or title[1] == ",":
        return text
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(csv.reader(io.StringIO(text), delimiter=title[1]))
    return out.getvalue()


def read_config_csv(path: str) -> dict:
    """Parse the sectioned CSV into ``{section_name: DataFrame}`` (all strings).

    The file is UTF-8, with or without the mark Excel puts at its start, or
    else Windows-1252, what Excel writes for a plain "CSV" on Windows. Its
    cells are parted by commas, or by the semicolons Excel writes where the
    comma is the decimal mark (Spain, France, Germany...), or by tabs, its
    "Unicode text", which is UTF-16.
    """
    with open(path, "rb") as f:
        data = f.read()
    try:
        utf16 = data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
        text = data.decode("utf-16" if utf16 else "utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    raw = _with_commas(io.StringIO(text, newline=None).read()).splitlines(keepends=True)

    no_comments = [l for l in raw if not l.lstrip().startswith("#")]
    titles = [
        (l.replace(",", " ").strip(" *\r\n"), i)
        for i, l in enumerate(no_comments)
        if l.startswith("*")
    ]

    sections = {}
    for i, (name, start) in enumerate(titles):
        end = titles[i + 1][1] if i + 1 < len(titles) else len(no_comments)
        # Blank cells at the end go, a space on its own too: harvie256's first
        # files have one, past the table's columns, and it stopped them opening
        lines = [re.sub(r"[,\s]+$", "", l) for l in no_comments[start + 1 : end]]
        text = "\n".join(lines)
        if not text.strip():
            continue
        df = pd.read_csv(
            io.StringIO(text), delimiter=",", header=0, engine="python", dtype=str,
            keep_default_na=False, na_values=[""],
        ).dropna(how="all")
        df = df.loc[:, ~df.columns.str.contains("^Unnamed")]
        df.columns = df.columns.str.strip()
        df = _with_yes_and_no(_without_no_values(df))
        if name == "Expression_Settings" and "Display" in df:
            legacy = df["Display"].str.strip().str.casefold().eq("details")
            df.loc[legacy, "Display"] = "Bar+Label"
        # A type written by hand in any case, "cc", is CC to every tool, and not
        # only to the one that packs it. One there is not stays, to be reported
        for command in (col for col in df.columns if col.endswith("CommandType")):
            as_named = df[command].str.strip().str.lower().map(COMMAND_TYPES)
            df[command] = df[command].where(as_named.isna(), as_named)
        # Older CSVs put the bank switch and its state together in KeyMode.
        for mode in (col for col in df.columns if col.endswith("KeyMode_(Key)")):
            prefix = mode[:-len("KeyMode_(Key)")]
            command = prefix + "CommandType"
            if command in df:
                legacy = df[mode].isin(IF_BANK_SWITCH_FIELDS) & df[command].eq("If")
                for row, wire_name in df.loc[legacy, mode].items():
                    df.loc[row, [mode, prefix + "Number_(PC/CC/Note)"]] = IF_BANK_SWITCH_FIELDS[wire_name]
        # A row cut short (the trailing commas go above) leaves its last cells
        # as None in pandas 2 and NaN in 3: NaN for all, as the tools expect
        sections[name] = df.mask(df.isna())
    return sections


# The sections in the order a CSV has them, and write_config_csv's name for each
SECTION_ARGS = [
    ("Global_Settings", "df_global"),
    ("Bank_Naming", "df_banks"),
    ("Button_Settings", "df_buttons"),
    ("LongPress_Settings", "df_long_press"),
    ("DoublePress_Settings", "df_double_press"),
    ("Expression_Settings", "df_expression"),
    ("BankEnter_Settings", "df_bank_enter"),
    ("SysEx_Strings", "df_sysex"),
    ("BankSwitch_Settings", "df_bank_switch"),
    ("Setlist", "df_setlist"),
    ("BankExpression_Settings", "df_bank_expression"),
    ("Combo_Settings", "df_combos"),
    ("MidiMap_Settings", "df_midi_map"),
    ("Preset_Names", "df_preset_names"),
    ("Channel_Ports", "df_channel_ports"),
    ("PowerOn_Settings", "df_power_on"),
]


def check_whole(sections: dict) -> dict:
    """The sections themselves, if they are a whole configuration's. Raises
    ValueError, saying what the file is not, for a song or any other CSV."""
    missing = [name for name, _ in SECTION_ARGS[:3] if name not in sections]
    if missing == ["Global_Settings"] and len(sections["Bank_Naming"]) == 1:     # as songFile.song_bank tells one
        raise ValueError("this is a song, one bank of a configuration, not a whole one: load it into a bank")
    if missing:
        raise ValueError("this is not a Midi Commander configuration: it has no "
                         f"{', '.join(missing)} section{'s' if len(missing) > 1 else ''}")
    return sections


def read_whole_config(path: str) -> dict:
    """read_config_csv for a file that must be a whole configuration."""
    return check_whole(read_config_csv(path))


def write_sections(path: str, sections: dict, note: str) -> None:
    """write_config_csv for sections as read_config_csv gives them."""
    write_config_csv(path, note=note, **{arg: sections.get(name) for name, arg in SECTION_ARGS})


def write_config_csv(
    path: str,
    df_global: pd.DataFrame,
    df_banks: pd.DataFrame,
    df_buttons: pd.DataFrame,
    note: str = "Generated by GUI",
    df_long_press: pd.DataFrame = None,
    df_double_press: pd.DataFrame = None,
    df_expression: pd.DataFrame = None,
    df_bank_enter: pd.DataFrame = None,
    df_sysex: pd.DataFrame = None,
    df_bank_switch: pd.DataFrame = None,
    df_setlist: pd.DataFrame = None,
    df_bank_expression: pd.DataFrame = None,
    df_combos: pd.DataFrame = None,
    df_midi_map: pd.DataFrame = None,
    df_preset_names: pd.DataFrame = None,
    df_channel_ports: pd.DataFrame = None,
    df_power_on: pd.DataFrame = None,
) -> None:
    # "\n" everywhere: pandas would end its rows with os.linesep, "\r\n" on
    # Windows, among the section lines written here with "\n"
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("# Notes" + PAD + "\n")
        f.write(f"# {note}" + PAD + "\n")
        f.write("#" + PAD + "\n")

        f.write("* Global_Settings" + PAD + "\n")
        labels = {label for _, fields in GLOBAL_GROUPS for label, _, _ in fields}
        df_global.loc[df_global["Label"].isin(labels), ["Label", "Value"]].to_csv(f, index=False, lineterminator="\n")
        f.write(PAD + "\n")

        f.write("* Bank_Naming" + PAD + "\n")
        df_banks.to_csv(f, index=False, lineterminator="\n")
        f.write(PAD + "\n")

        f.write("* Button_Settings" + PAD + "\n")
        df_buttons.to_csv(f, index=False, lineterminator="\n")

        if df_long_press is not None:
            f.write(PAD + "\n")
            f.write("* LongPress_Settings" + PAD + "\n")
            df_long_press.to_csv(f, index=False, lineterminator="\n")

        if df_double_press is not None:
            f.write(PAD + "\n")
            f.write("* DoublePress_Settings" + PAD + "\n")
            df_double_press.to_csv(f, index=False, lineterminator="\n")

        if df_expression is not None:
            f.write(PAD + "\n")
            f.write("* Expression_Settings" + PAD + "\n")
            df_expression.to_csv(f, index=False, lineterminator="\n")

        if df_bank_enter is not None:
            f.write(PAD + "\n")
            f.write("* BankEnter_Settings" + PAD + "\n")
            df_bank_enter.to_csv(f, index=False, lineterminator="\n")

        if df_sysex is not None:
            f.write(PAD + "\n")
            f.write("* SysEx_Strings" + PAD + "\n")
            df_sysex.to_csv(f, index=False, lineterminator="\n")

        if df_bank_switch is not None:
            f.write(PAD + "\n")
            f.write("* BankSwitch_Settings" + PAD + "\n")
            df_bank_switch.to_csv(f, index=False, lineterminator="\n")

        if df_setlist is not None:
            f.write(PAD + "\n")
            f.write("* Setlist" + PAD + "\n")
            df_setlist.to_csv(f, index=False, lineterminator="\n")

        if df_bank_expression is not None:
            f.write(PAD + "\n")
            f.write("* BankExpression_Settings" + PAD + "\n")
            df_bank_expression.to_csv(f, index=False, lineterminator="\n")

        if df_combos is not None and len(df_combos):
            f.write(PAD + "\n")
            f.write("* Combo_Settings" + PAD + "\n")
            df_combos.to_csv(f, index=False, lineterminator="\n")

        if df_midi_map is not None and len(df_midi_map):
            f.write(PAD + "\n")
            f.write("* MidiMap_Settings" + PAD + "\n")
            df_midi_map.to_csv(f, index=False, lineterminator="\n")

        if df_preset_names is not None and len(df_preset_names):
            f.write(PAD + "\n")
            f.write("* Preset_Names" + PAD + "\n")
            df_preset_names.to_csv(f, index=False, lineterminator="\n")

        if df_channel_ports is not None and len(df_channel_ports):
            f.write(PAD + "\n")
            f.write("* Channel_Ports" + PAD + "\n")
            df_channel_ports.to_csv(f, index=False, lineterminator="\n")

        if df_power_on is not None and len(df_power_on):
            f.write(PAD + "\n")
            f.write("* PowerOn_Settings" + PAD + "\n")
            df_power_on.to_csv(f, index=False, lineterminator="\n")
