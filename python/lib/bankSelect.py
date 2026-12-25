"""A Program Change's bank above 127 with no MSB to carry it (#283).

A bank of 0-16383 goes out as two CCs, the high part (CC 0) only when asked
for. Without it only the low seven bits do: bank 300 is sent as 44, and the
device lands on another bank. It packs all the same, as some devices take the
low part alone, so this is a warning and never an error.

It looks at the sections as they are written, not as packed: packing is what
drops the high part.
"""

from lib.cmdBinaryPacker import cell_text, command_type, safe_int
from lib.configSchema import BS, BSH, MODE, SLOTS

PRESSES = (("Button_Settings", ""), ("LongPress_Settings", ", long press"), ("DoublePress_Settings", ", double press"))
SHOWN = 10          # places said


def _text(value) -> str:
    text = cell_text(value)
    return "" if text.lower() in ("nan", "none") else text


def _sent(cmd):
    """(bank asked for, bank sent, is it Force that keeps the MSB out) of a PC
    whose bank is cut, or None. Read as cmdBinaryPacker.cmd_pc does."""
    try:
        if command_type(cmd.get("CommandType")) != "PC":
            return None
    except ValueError:
        return None             # packing says what is wrong with it
    if not _text(cmd.get(BS)) or "Y" in _text(cmd.get(BSH)):
        return None
    bank = safe_int(cmd[BS])
    if bank <= 127:
        return None
    return bank, bank & 0x7F, _text(cmd.get(MODE)).upper() in ("Y", "FORCE")


def note(cmd: dict) -> str:
    """What to say beside a command in an editor, or ""."""
    found = _sent(cmd)
    if not found:
        return ""
    bank, sent, force = found
    return (f"only {sent} is sent: Force goes without the MSB that {bank} needs" if force
            else f"only {sent} is sent: tick Send bank MSB for {bank}")


def _lists(sections):
    """(row, where it is) for every command list of the configuration."""
    def rows(name):
        df = sections.get(name)
        return [] if df is None else [r for _, r in df.iterrows()]

    def bank(row):
        text = _text(row.get("Bank_Number"))
        return names.get(text, f"Bank {text}")

    names = {}
    for r in rows("Bank_Naming"):
        n = _text(r.get("Bank_Number"))
        names[n] = f"Bank {n} {_text(r.get('Bank_Name_Large'))}".rstrip()
    for section, press in PRESSES:
        for r in rows(section):
            yield r, f"{bank(r)}, button {_text(r.get('Button_Identifier'))}{press}"
    for r in rows("BankEnter_Settings"):
        yield r, f"{bank(r)}, on entering"
    for r in rows("BankSwitch_Settings"):
        yield r, f"Bank {_text(r.get('Switch'))} switch, {_text(r.get('Press')).lower()} press"
    for r in rows("PowerOn_Settings"):
        yield r, "At power on"


def warning(sections: dict) -> list:
    """The lines to say before writing sections as read_config_csv gives them:
    what it is about, "- Bank 3 MIX, button A: 300 goes out as 44" for the
    first SHOWN, and what to do. [] when no bank is cut. A command turned off
    is not sent, so it is not looked at."""
    lines = []
    for row, where in _lists(sections):
        for slot in SLOTS:
            if _text(row.get(f"{slot}_Off")).upper().startswith("Y"):
                continue
            found = _sent({f: row.get(f"{slot}_{f}") for f in ("CommandType", BS, BSH, MODE)})
            if found:
                bank, sent, force = found
                lines.append(f"- {where}: {bank} goes out as {sent}"
                             + (", as Force goes without the MSB" if force else ""))
    if not lines:
        return []
    lines = list(dict.fromkeys(lines))
    if len(lines) > SHOWN:
        lines = lines[:SHOWN] + [f"- and {len(lines) - SHOWN} more"]
    return (["Program Changes with a bank above 127 that send only its low part:"] + lines
            + ["Tick Send bank MSB on them for the whole bank, unless the device wants the low part alone."])
