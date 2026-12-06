"""A command turned off without deleting it (#216): an Off cell of Y keeps the
command in the CSV and sends it to the pedal as nothing."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib.buttonWords import describe  # noqa: E402
from lib.cheatSheet import cheat_sheet  # noqa: E402
from lib.cmdBinaryPacker import pack_row  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.configDiff import config_sections, diff  # noqa: E402
from lib.configSchema import CMD_FIELDS  # noqa: E402
from lib.slotIO import pack_sections  # noqa: E402

DEMO = os.path.join(ROOT, "demo-all-features.csv")

PC = {"A_CommandType": "PC", "A_Channel_(PC/CC/Note/PB)": "2", "A_Number_(PC/CC/Note)": "5",
      "B_CommandType": "CC", "B_Channel_(PC/CC/Note/PB)": "1", "B_Number_(PC/CC/Note)": "20",
      "B_OnValue_(CC/PB)": "127"}


def test_off_is_a_command_field():
    assert CMD_FIELDS[-1] == "Off"


def test_packed_as_nothing():
    on = pack_row(PC)
    off = pack_row({**PC, "A_Off": "Y"})
    assert off[:4] == [0, 0, 0, 0]
    assert off[4:] == on[4:]
    # Empty, N or a column left out is on
    assert pack_row({**PC, "A_Off": ""}) == on
    assert pack_row({**PC, "A_Off": "N"}) == on


def test_an_off_command_is_not_checked():
    """A command kept off can hold what would not pack, as it is not sent."""
    broken = {**PC, "A_Channel_(PC/CC/Note/PB)": "40"}
    with pytest.raises(ValueError):
        pack_row(broken)
    assert pack_row({**broken, "A_Off": "Y"})[:4] == [0, 0, 0, 0]


def test_a_bad_off_cell_is_said():
    with pytest.raises(ValueError, match="command A .*Off"):
        pack_row({**PC, "A_Off": "maybe"})


def test_said_in_words_without_it():
    assert describe(PC)
    words = describe({**PC, "A_Off": "Y"})
    assert words == describe({k: v for k, v in PC.items() if not k.startswith("A_")})
    assert describe({**PC, "A_Off": "Y", "B_Off": "Y"}) == ""


def demo():
    return read_config_csv(DEMO)


def first_command(sections):
    df = sections["Button_Settings"]
    i = df.index[df["A_CommandType"].astype(str).str.strip() != ""][0]
    return df, i


def test_the_whole_configuration():
    sections = demo()
    df, i = first_command(sections)
    df.loc[i, "A_Off"] = "Y"
    config, image = pack_sections(sections)
    plain, _ = pack_sections(demo())
    assert config != plain
    # The pedal holds none there, as if it were deleted
    gone = demo()
    df2, _ = first_command(gone)
    for f in CMD_FIELDS:
        df2.loc[i, f"A_{f}"] = ""
    assert pack_sections(gone)[0] == config


def test_left_off_the_cheat_sheet():
    sections = demo()
    df, i = first_command(sections)
    gone = demo()
    df2, _ = first_command(gone)
    for f in CMD_FIELDS:
        df2.loc[i, f"A_{f}"] = ""
    df.loc[i, "A_Off"] = "Y"
    assert cheat_sheet(sections) == cheat_sheet(gone)


def test_diff_says_what_the_pedal_loses():
    sections = demo()
    df, i = first_command(sections)
    kind = df.loc[i, "A_CommandType"]
    df.loc[i, "A_Off"] = "Y"
    lines = diff(config_sections(demo()), config_sections(sections))
    assert len(lines) == 1 and f"A: {kind}" in lines[0] and lines[0].endswith("removed"), lines


def test_diff_with_the_pedal_sees_none():
    """Against what the pedal holds, a command turned off is the same as none."""
    sections = demo()
    df, i = first_command(sections)
    df.loc[i, "A_Off"] = "Y"
    gone = demo()
    df2, _ = first_command(gone)
    for f in CMD_FIELDS:
        df2.loc[i, f"A_{f}"] = ""
    assert diff(config_sections(sections), config_sections(gone)) == []
