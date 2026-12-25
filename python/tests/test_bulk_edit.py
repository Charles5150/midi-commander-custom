"""Many banks at once, lib/bulkEdit.py (#209): a button copied to a range of
banks, counting its programs up, and a command replaced everywhere."""
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib.bulkEdit import copy_enter_to_banks, copy_to_banks, enter_has_program, has_program, replace_commands, replace_everywhere  # noqa: E402
from lib.channelPorts import channel_ports, commands_by_channel  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.slotIO import pack_sections  # noqa: E402

DEMO = os.path.join(ROOT, "demo-all-features.csv")


@pytest.fixture(scope="module")
def demo():
    return read_config_csv(DEMO)


def row(sections, name, bank, button):
    df = sections[name]
    hit = df[(df["Bank_Number"].astype(str) == str(bank)) & (df["Button_Identifier"].astype(str).str.upper() == button)]
    return None if hit.empty else hit.iloc[0]


def test_copy_to_banks(demo):
    out, banks = copy_to_banks(demo, 3, "3", 1, 5)
    assert banks == [1, 2, 4, 5]
    for b in banks:
        r = row(out, "Button_Settings", b, "3")
        assert (r["Label"], r["A_CommandType"], r["A_Channel_(PC/CC/Note/PB)"], r["A_Number_(PC/CC/Note)"]) == (
            row(demo, "Button_Settings", 3, "3")["Label"], "PC", "5", "7")
    # The other buttons of those banks, and the sections given, are left alone
    assert row(out, "Button_Settings", 1, "2")["A_Number_(PC/CC/Note)"] == "2"
    assert row(demo, "Button_Settings", 1, "3")["A_CommandType"] == "CC"
    # The long press comes along: the source's, not the one the bank had
    source = row(demo, "LongPress_Settings", 3, "3")
    copied = row(out, "LongPress_Settings", 1, "3")
    assert (source is None and copied is None) or str(copied["A_CommandType"]) == str(source["A_CommandType"])
    pack_sections(out)


def test_copying_a_global_button_keeps_the_one_it_follows(demo):
    # Bank 30 holds the global buttons: the copy went over its TAP, and every
    # button that follows it did nothing
    out, banks = copy_to_banks(demo, 13, "D", 28, 31)
    assert banks == [28, 29, 31]
    assert row(out, "Button_Settings", 30, "D")["Label"] == "TAP"
    assert row(out, "Button_Settings", 31, "D")["Global"] == "Y"
    with pytest.raises(ValueError, match="bank 30 holds the one it follows"):
        copy_to_banks(demo, 13, "D", 30, 30)
    # One of its own goes there as anywhere
    assert copy_to_banks(demo, 13, "A", 30, 30)[1] == [30]
    # And with no bank set aside there is none to keep
    loose = {**demo, "Global_Settings": demo["Global_Settings"].copy()}
    g = loose["Global_Settings"]
    g.loc[g["Label"] == "Global_Bank", "Value"] = "Off"
    assert copy_to_banks(loose, 13, "D", 30, 30)[1] == [30]


def test_copy_counting_up(demo):
    out, banks = copy_to_banks(demo, 3, "3", 8, 4, count_up=True)
    assert banks == [4, 5, 6, 7, 8]
    assert [row(out, "Button_Settings", b, "3")["A_Number_(PC/CC/Note)"] for b in banks] == ["8", "9", "10", "11", "12"]
    # Below the source bank it counts down
    out, _ = copy_to_banks(demo, 3, "3", 0, 2, count_up=True)
    assert [row(out, "Button_Settings", b, "3")["A_Number_(PC/CC/Note)"] for b in (0, 1, 2)] == ["4", "5", "6"]
    # Only programs count: a CC stays as it is
    out, _ = copy_to_banks(demo, 11, "1", 12, 13, count_up=True)
    r = row(out, "Button_Settings", 13, "1")
    assert (r["A_CommandType"], r["A_Number_(PC/CC/Note)"], r["B_CommandType"], r["B_Number_(PC/CC/Note)"]) == ("PC", "7", "CC", "50")


def test_copy_refused(demo):
    with pytest.raises(ValueError, match="only bank 3"):
        copy_to_banks(demo, 3, "3", 3, 3)
    assert has_program(demo, 3, "1") and not has_program(demo, 1, "1")


def test_count_up_limit(demo):
    out, _ = copy_to_banks(demo, 3, "4", 4, 31, count_up=True)
    assert row(out, "Button_Settings", 31, "4")["A_Number_(PC/CC/Note)"] == "70"
    raised, _ = replace_commands(demo, "PC", 16, 42, new_number=120)
    with pytest.raises(ValueError, match="pass 127"):
        copy_to_banks(raised, 3, "4", 4, 31, count_up=True)


def enter(sections, bank):
    df = sections["BankEnter_Settings"]
    hit = df[df["Bank_Number"].astype(str) == str(bank)]
    assert len(hit) == 1
    return hit.iloc[0]


def test_copy_an_enter_list(demo):
    sections = dict(demo)
    df = demo["BankEnter_Settings"].copy().astype(object)
    at = df.index[df["Bank_Number"].astype(str) == "11"][0]
    for col in [c for c in df.columns if c != "Bank_Number"]:
        df.at[at, col] = float("nan")
    for slot, kind, number in (("A", "PC", "20"), ("B", "Leave", ""), ("C", "PC", "0")):
        df.at[at, f"{slot}_CommandType"] = kind
        df.at[at, f"{slot}_Number_(PC/CC/Note)"] = number
    sections["BankEnter_Settings"] = df
    assert enter_has_program(sections, 11)

    out, banks = copy_enter_to_banks(sections, 11, 13, 10)
    assert banks == [10, 12, 13]
    for b in banks:
        r = enter(out, b)
        assert (r["A_Number_(PC/CC/Note)"], r["B_CommandType"], r["C_CommandType"]) == ("20", "Leave", "PC")
    assert enter(out, 14).equals(enter(sections, 14))
    assert out["Button_Settings"] is sections["Button_Settings"]
    pack_sections(out)

    out, _ = copy_enter_to_banks(sections, 11, 12, 13, count_up=True)
    assert [enter(out, b)["A_Number_(PC/CC/Note)"] for b in (11, 12, 13)] == ["20", "21", "22"]
    with pytest.raises(ValueError, match="pass 127"):
        copy_enter_to_banks(sections, 11, 10, 10, count_up=True)
    with pytest.raises(ValueError, match="only bank 11"):
        copy_enter_to_banks(sections, 11, 11, 11)
    df = df.copy()
    df.at[at, "A_CommandType"] = df.at[at, "B_CommandType"] = df.at[at, "C_CommandType"] = float("nan")
    with pytest.raises(ValueError, match="sends nothing"):
        copy_enter_to_banks({**sections, "BankEnter_Settings": df}, 11, 12, 13)


def test_replace_a_command(demo):
    out, n = replace_commands(demo, "CC", 1, 1, new_number=100)
    assert n >= 1
    assert row(out, "Button_Settings", 1, "1")["A_Number_(PC/CC/Note)"] == "100"
    assert row(demo, "Button_Settings", 1, "1")["A_Number_(PC/CC/Note)"] == "1"
    # A PC with the same number is not a CC
    assert row(out, "Button_Settings", 3, "2")["A_Number_(PC/CC/Note)"] == "1"
    again, m = replace_commands(out, "CC", 1, 1, new_number=100)
    assert m == 0
    pack_sections(out)


def test_move_a_channel(demo):
    out, n = replace_commands(demo, "Any", 2, None, new_channel=9)
    b11 = row(out, "Button_Settings", 11, "D")
    assert [b11[f"{p}_Channel_(PC/CC/Note/PB)"] for p in "ACE"] == ["9", "9", "9"]
    mm = out["MidiMap_Settings"]
    assert "2" not in set(mm["Out_Channel"].astype(str)) and "9" in set(mm["Out_Channel"].astype(str))
    ex = out["Expression_Settings"]
    assert list(ex["Channel"].astype(str)) == ["Global", "9"]
    assert n >= 5
    _, none_left = replace_commands(out, "Any", 2, None, new_channel=9)
    assert none_left == 0
    pack_sections(out)


def test_an_empty_channel_is_channel_1(demo):
    sections = dict(demo)
    df = sections["Button_Settings"].copy()
    idx = df[(df["Bank_Number"] == "1") & (df["Button_Identifier"] == "1")].index[0]
    df.at[idx, "A_Channel_(PC/CC/Note/PB)"] = float("nan")
    sections["Button_Settings"] = df
    out, _ = replace_commands(sections, "CC", 1, 1, new_channel=4)
    assert row(out, "Button_Settings", 1, "1")["A_Channel_(PC/CC/Note/PB)"] == "4"


CH, NUM, ON, MODE = "Channel_(PC/CC/Note/PB)", "Number_(PC/CC/Note)", "OnValue_(CC/PB)", "KeyMode_(Key)"


def with_list(demo, *commands):
    """The demo with bank 1 button 1's pressed list these commands, A first."""
    sections = dict(demo)
    df = sections["Button_Settings"].copy().astype(object)
    idx = df[(df["Bank_Number"] == "1") & (df["Button_Identifier"] == "1")].index[0]
    for slot, fields in zip("ABCDEFGHIJ", list(commands) + [{}] * 10):
        for c in df.columns:
            if c.startswith(slot + "_"):
                df.at[idx, c] = fields.get(c[2:], float("nan"))
    sections["Button_Settings"] = df
    return sections


def cells(sections, *names):
    r = row(sections, "Button_Settings", 1, "1")
    return [str(r[n[0] + "_" + n[1]]) for n in names]


def test_what_names_the_channel_moves_with_it(demo):
    sections = with_list(
        demo,
        {"CommandType": "If", MODE: "Program is", CH: "7", ON: "12"},
        {"CommandType": "PC", CH: "7", NUM: "13"},
        {"CommandType": "Chan", CH: "6-8"},
        {"CommandType": "CC", CH: "1", NUM: "20", ON: "127"},
        {"CommandType": "Exp", CH: "7", NUM: "11", ON: "1", MODE: "CC"},
        {"CommandType": "Exp", CH: "7", NUM: "1/4", ON: "2", MODE: "Loop"},
        {"CommandType": "If", MODE: "Value =", CH: "7", NUM: "1", ON: "12"})
    out, n = replace_commands(sections, "Any", 7, None, new_channel=3)
    assert n == 4
    # Not the channel of a loop or of a test on a value, which use none
    assert cells(out, *((s, CH) for s in "ABCDEFG")) == ["3", "3", "3 6 8", "1", "3", "7", "7"]
    pack_sections(out)
    assert replace_commands(out, "Any", 7, None, new_channel=3)[1] == 0


def test_what_names_the_channel_is_of_a_type_too(demo):
    sections = with_list(
        demo,
        {"CommandType": "If", MODE: "Program is not", ON: "12"},
        {"CommandType": "PC", NUM: "12"},
        {"CommandType": "Chan", CH: "7 8"},
        {"CommandType": "CC", NUM: "20", ON: "127"},
        {"CommandType": "Exp", CH: "7", NUM: "20", ON: "1"},
        {"CommandType": "Exp", NUM: "20", ON: "1"},
        {"CommandType": "Chan", CH: "7", MODE: "USB"})
    out, n = replace_commands(sections, "PC", 7, None, new_channel=3)
    assert n == 0
    out, n = replace_commands(sections, "CC", 7, 21, new_channel=3)
    assert n == 0
    out, n = replace_commands(sections, "CC", 7, 20, new_channel=3)
    assert n == 2 and cells(out, ("C", CH), ("E", CH), ("F", CH), ("G", CH)) == ["3 8", "3", "nan", "7"]
    # The program an If looks for is that of the PC; an empty channel is 1
    out, n = replace_commands(sections, "PC", None, 12, new_number=40)
    assert cells(out, ("A", ON), ("B", NUM)) == ["40", "40"]
    out, _ = replace_commands(sections, "PC", 1, 12, new_channel=5)
    assert cells(out, ("A", CH), ("B", CH)) == ["5", "5"]


def with_ports(sections, **ports):
    """The sections with these outputs by channel, ch5="DIN"."""
    rows = [[c[2:], p] for c, p in ports.items()]
    return {**sections, "Channel_Ports": pd.DataFrame(rows, columns=["Channel", "Port"])}


def outputs(sections):
    return channel_ports(sections["Channel_Ports"])


def test_the_output_moves_with_its_channel(demo):
    used = commands_by_channel(demo)
    assert used[5] and used[2] and not used[14]
    sections = with_ports(demo, ch5="DIN", ch10="USB", ch14="Both")
    out, n, said = replace_everywhere(sections, "Any", 5, None, new_channel=14)
    assert n and outputs(out) == {10: "USB", 14: "DIN"}
    assert list(out["Channel_Ports"]["Channel"]) == ["10", "14"]
    assert said == "The output moved too: channel 14 goes to DIN alone"
    assert outputs(sections) == {5: "DIN", 10: "USB"}           # those given are left alone
    pack_sections(out)
    # And back
    back, _, _ = replace_everywhere(out, "Any", 14, None, new_channel=5)
    assert outputs(back) == {5: "DIN", 10: "USB"}


@pytest.mark.parametrize("ports, args, words", [
    # Some stay on the old channel
    ({"ch1": "DIN"}, ("PC", 1, None, 14), "channel 1 goes to DIN alone; channel 14 goes to both USB and DIN"),
    # Another device is on the new one
    ({"ch5": "DIN"}, ("Any", 5, None, 2), "channel 5 goes to DIN alone; channel 2 goes to both USB and DIN"),
    # The new one has an output of its own
    ({"ch14": "USB"}, ("Any", 5, None, 14), "channel 5 goes to both USB and DIN; channel 14 goes to USB alone"),
    ({"ch5": "DIN", "ch14": "USB"}, ("Any", 5, None, 14), "channel 5 goes to DIN alone; channel 14 goes to USB alone"),
])
def test_an_output_that_cannot_move_is_said(demo, ports, args, words):
    sections = with_ports(demo, **ports)
    kind, channel, number, new = args
    out, n, said = replace_everywhere(sections, kind, channel, number, new_channel=new)
    assert n and out["Channel_Ports"] is sections["Channel_Ports"]
    assert said == "Output by channel, in the Global tab, was left as it is: " + words


def test_outputs_with_nothing_to_say(demo):
    for ports, args in (
            ({}, ("Any", 5, None, 14, None)),                           # none set
            ({"ch5": "DIN", "ch14": "DIN"}, ("Any", 5, None, 14, None)),    # the same one
            ({"ch5": "DIN"}, ("PC", 5, 7, None, 8)),                    # only the number changes
            ({"ch5": "DIN"}, ("Any", 5, None, 5, None)),                # to where it was
            ({"ch5": "DIN"}, ("Any", 13, None, 14, None))):             # none there
        sections = with_ports(demo, **ports)
        out, _, said = replace_everywhere(sections, *args)
        assert (said, outputs(out)) == ("", outputs(sections)), args
    # A command with a Chan of its own does not follow the channel's output,
    # and with a Global_Channel every one goes out there
    sections = with_ports(with_list(demo, {"CommandType": "Chan", MODE: "USB"},
                                    {"CommandType": "CC", CH: "13", NUM: "20", ON: "127"}), ch13="DIN")
    assert replace_everywhere(sections, "Any", 13, None, 14)[1:] == (1, "")
    df = demo["Global_Settings"].copy()
    df.loc[df["Label"] == "Global_Channel", "Value"] = "3"
    assert replace_everywhere(with_ports({**demo, "Global_Settings": df}, ch5="DIN"), "Any", 5, None, 14)[2] == ""


def test_a_listen_follows_the_cc_of_its_list(demo):
    sections = with_list(
        demo,
        {"CommandType": "CC", CH: "7", NUM: "20", ON: "127"},
        {"CommandType": "Listen", NUM: "20", ON: "1", MODE: "Steady"},
        {"CommandType": "Listen", NUM: "20", ON: "2", MODE: "Slow"},
        {"CommandType": "Listen", NUM: "30", ON: "1"})
    out, n = replace_commands(sections, "CC", 7, 20, new_number=21)
    assert n == 3
    assert cells(out, *((s, NUM) for s in "ABCD")) == ["21", "21", "21", "30"]
    pack_sections(out)
    # On another channel, or with only the channel changed, it stays
    assert replace_commands(sections, "CC", 8, 20, new_number=21)[1] == 0
    out, n = replace_commands(sections, "CC", 7, 20, new_channel=3)
    assert n == 1 and cells(out, ("B", NUM)) == ["20"]


@pytest.mark.parametrize("args, message", [
    (("Any", None, None, 3, None), "say what to look for"),
    (("CC", 1, 7, None, None), "say what to change"),
    (("PB", 1, 7, 2, None), "no number"),
    (("Any", 1, 7, 2, None), "no number"),
    (("CC", 17, 7, 2, None), "1-16"),
    (("CC", 1, 128, 2, None), "0-127"),
    (("Sysex", 1, None, 2, None), "type must be"),
])
def test_replace_refused(demo, args, message):
    with pytest.raises(ValueError, match=message):
        replace_commands(demo, *args)
