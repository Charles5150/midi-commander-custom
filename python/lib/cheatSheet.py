"""A configuration as a page to print: for the floor, the band or the tech.

One block per bank in use, its eight switches laid out as on the pedal, 1 2 3
4 above and A B C D below, each with its label and what its short, long and
double presses send, in words; a command a known device answers to is named
as the device names it ("HX Stomp: FS4"). Then the setlist in its order with
each song's tempo, the expression pedals, the bank switches and the
combinations.

The banks' notes, those of the Stage view, are in the page too, hidden until
its Bank notes box is ticked: with long lyrics they add pages (#284).

The configuration is packed and read back first, as diff does, so the page
shows what the pedal would hold. Plain HTML with its own style, light, for
paper: Cheat_Sheet.py writes it to a file, the configurators open it in the
browser, whose Print makes the PDF.
"""

import re
from html import escape

import lib.deviceDictionary as devices
from lib.cmdBinaryPacker import cell_text
from lib.configDiff import command_text, config_sections
from lib.configPacker import setlists
from lib.configSchema import CMD_FIELDS, MODIFIERS, NO_COMMAND, SLOTS
from lib.flashLayout import BUTTON_IDS, LABEL_SOURCES

ROWS = (BUTTON_IDS[:4], BUTTON_IDS[4:])     # the pedal's top row, then the bottom one
CHANNEL = "Channel_(PC/CC/Note/PB)"
ON_A_CHANNEL = ("PC", "CC", "Note", "PB", "Pressure", "CCInc", "PCInc")
SENDS = ON_A_CHANNEL + ("SysEx", "MMC", "Song", "Start", "Stop", "Panic")     # what a Chan's output is for
PRESSES = (("Button_Settings", "Press"), ("LongPress_Settings", "Long"), ("DoublePress_Settings", "Double"))

STYLE = """
@page { size: A4; margin: 12mm; }
* { box-sizing: border-box; }
body { margin: 16px; background: #fff; color: #111; font: 10pt/1.3 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
h1 { font-size: 16pt; margin: 0 0 2px; }
h2 { font-size: 12pt; margin: 18px 0 6px; border-bottom: 1px solid #999; }
h3 { font-size: 11pt; margin: 0 0 4px; }
.sub { color: #555; margin: 0 0 10px; }
.print { float: right; font: inherit; padding: 4px 12px; }
.bank { break-inside: avoid; margin: 0 0 12px; }
.bank h3 small { font-weight: normal; color: #555; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; }
.sw { border: 1px solid #888; border-radius: 4px; padding: 3px 5px; min-height: 3.2em; overflow-wrap: anywhere; }
.sw b { font-family: Menlo, Consolas, monospace; font-size: 11pt; }
.sw .id { float: right; color: #888; font-size: 8pt; }
.sw p { margin: 1px 0; font-size: 8.5pt; }
.sw p i { color: #555; font-style: normal; }
.sw.empty { border-style: dashed; color: #aaa; }
.note { font-size: 8.5pt; margin: 3px 0 0; }
.pick { float: right; padding: 4px 12px; }
.notes { display: none; white-space: pre-wrap; overflow-wrap: anywhere; font-size: 9.5pt; margin: 0 0 5px; }
.with-notes .notes { display: block; }
body:not(.with-notes) .only-notes { display: none; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; }
th, td { text-align: left; padding: 2px 6px; border-bottom: 1px solid #ddd; vertical-align: top; }
th { font-weight: 600; }
@media print { body { margin: 0; } .print, .pick { display: none; } }
"""


def _yes(text) -> bool:
    return str(text or "").upper().startswith("Y")


def bank_notes(sections: dict) -> dict:
    """{bank number: its note}, line breaks and all, from the Notes column that
    only the CSV has: \\n for a line break and \\\\ for a backslash, as the
    Stage view writes them."""
    df = sections.get("Bank_Naming")
    if df is None or "Notes" not in df.columns:
        return {}
    notes = {}
    for _, row in df.iterrows():
        text = "" if row["Notes"] != row["Notes"] else str(row["Notes"] or "")
        text = re.sub(r"\\([n\\])", lambda m: "\n" if m[1] == "n" else "\\", text).rstrip().lstrip("\n")
        if text:
            notes[cell_text(row["Bank_Number"])] = text
    return notes


class _Sheet:
    def __init__(self, sections: dict, chosen=None, notes=False):
        self.s = config_sections(sections)
        self.notes, self.with_notes = bank_notes(sections), notes
        self.devices = devices.guess(devices.config_commands(sections), chosen)
        self.settings = {r["Label"]: r.get("Value", "") for r in self.s.get("Global_Settings", [])}
        self.names = {r["Bank_Number"]: (r.get("Bank_Name_Large", ""), r.get("Bank_Info_Small", ""))
                      for r in self.s.get("Bank_Naming", [])}
        self.presets = {r["Program"]: r.get("Name", "") for r in self.s.get("Preset_Names", []) if r.get("Name")}
        self.rows = {name: {(r["Bank_Number"], r["Button_Identifier"]): r for r in self.s.get(name, [])}
                     for name, _ in PRESSES}
        self.enter = {r["Bank_Number"]: r for r in self.s.get("BankEnter_Settings", [])}

    def bank_name(self, number: str) -> str:
        name, info = self.names.get(str(number), ("", ""))
        return " ".join(t for t in (str(number), name, info and f"({info})") if t)

    def home(self, bank: str, button: str) -> tuple:
        """Where a button's lists, label and options are: the same button of
        Global_Bank when it is marked Global, as the pedal looks them up."""
        shared = self.settings.get("Global_Bank", "")
        own = self.rows["Button_Settings"].get((bank, button), {})
        return (shared if shared.isdigit() and _yes(own.get("Global")) else bank, button)

    def channel(self, own: str) -> str:
        """The channel it goes out on: Global_Channel, when set, whatever its own."""
        everything = self.settings.get("Global_Channel", "")
        return everything if everything.isdigit() else own

    # --- commands in words -------------------------------------------------------
    def words(self, cmd: dict, chans: str = "") -> str:
        kind = cmd.get("CommandType", "")
        # A Chan above it beats its own channel and the global one
        channel = chans or self.channel(cmd.get(CHANNEL, ""))
        if cmd.get(CHANNEL):
            cmd = {**cmd, CHANNEL: channel}
        named = devices.describe({} if " " in channel else self.devices, channel, kind, cmd.get("Number_(PC/CC/Note)"),
                                 cmd.get("OnValue_(CC/PB)"), cmd.get("Toggle_(CC/PB/Note)"))
        number, on, mode = cmd.get("Number_(PC/CC/Note)", ""), cmd.get("OnValue_(CC/PB)", ""), cmd.get("KeyMode_(Key)", "")
        if kind == "PC":
            preset = self.presets.get(number)
            text = f"Program {number}" + (f" {preset}" if preset else "") + (f", ch {channel}" if channel else "")
            return f"{named} ({text})" if named else text
        if named:
            return named
        if kind == "Bank" and mode in ("GoTo", "Page", "PageHold"):
            word = {"GoTo": "go to", "Page": "page"}.get(mode, "page while held")
            return f"Bank {word} {self.bank_name(on)}"
        if kind == "Bank" and mode in ("Up", "Down"):
            return f"Bank {mode.lower()} {on or 1}"
        if kind == "Bank":
            return f"Bank {mode}"
        if kind == "Key":
            bits = int(number) if number.isdigit() else 0
            keys = [n for n, b in MODIFIERS if bits & b] + ([on] if on else [])
            held = " (held)" if _yes(cmd.get("Toggle_(CC/PB/Note)")) else ""
            return f"Key {'+'.join(keys)}" + ("" if mode in ("", "Normal") else f" {mode.lower()}") + held
        if kind == "Media":
            return f"Media {on.replace('_', ' ')}" + (" (held)" if _yes(cmd.get("Toggle_(CC/PB/Note)")) else "")
        if kind == "Tap" and mode == "Set":
            return f"Tempo {on} BPM"
        if kind == "Tap" and mode in ("", "Tap"):
            return "Tap tempo"
        return command_text(cmd)

    def commands(self, row: dict, split: str = "") -> list:
        """The words of a row's commands A-J; a Cycle or Leave in the list
        starts a new part, as "then LABEL:" or "on leaving:". A Chan is said
        with the command it reaches, the one right below it or past an If, a
        Listen or a Value put to use."""
        out, chans, output = [], "", ""
        for slot in SLOTS:
            cmd = {f: (row or {}).get(f"{slot}_{f}", "") for f in CMD_FIELDS}
            kind = cmd["CommandType"]
            if not kind or kind == NO_COMMAND or _yes(cmd["Off"]):   # turned off: not sent
                chans = output = ""
                continue
            if kind == "Chan":
                chans, output = cmd[CHANNEL], cmd["KeyMode_(Key)"]
                continue
            if kind == "Cycle":
                out.append(f"then {cmd['OnValue_(CC/PB)'] or (row or {}).get('Label', '')}:")
            elif kind == "Leave":
                out.append("on leaving:")
            else:
                out.append(self.words(cmd, chans if kind in ON_A_CHANNEL else "")
                           + (f" ({output} only)" if output in ("USB", "DIN") and kind in SENDS else ""))
            if kind not in ("If", "Listen") and (kind, cmd["KeyMode_(Key)"]) != ("Value", "Use"):
                chans = output = ""
        text = "; ".join(out).replace(":; ", ": ")
        return [text] if text else []

    def tempo(self, bank: str) -> str:
        """The tempo a bank sets on entering, from its Tap Set."""
        row = self.enter.get(bank, {})
        for slot in SLOTS:
            if row.get(f"{slot}_CommandType") == "Leave":
                break
            if (row.get(f"{slot}_CommandType") == "Tap" and row.get(f"{slot}_KeyMode_(Key)") == "Set"
                    and not _yes(row.get(f"{slot}_Off"))):
                return row.get(f"{slot}_OnValue_(CC/PB)", "")
        return ""

    # --- the page ------------------------------------------------------------------
    def switch(self, bank: str, button: str) -> str:
        home = self.home(bank, button)
        short = self.rows["Button_Settings"].get(home, {})
        label = short.get("Label", "")
        long_label = self.rows["LongPress_Settings"].get(home, {}).get("Long_Label", "")
        lines = []
        for name, press in PRESSES:
            for text in self.commands(self.rows[name].get(home)):
                lines.append(f"<p><i>{press}:</i> {escape(text)}</p>")
        flags = [f"global, from bank {home[0]}"] if home[0] != bank else []
        if _yes(short.get("Momentary_Hold")):
            flags.append("momentary when held")
        if short.get("On_Label", ""):
            source = short.get("On_Label_Source")
            when = f"while {source}" if source in LABEL_SOURCES[1:] else "when on"
            flags.append(f"{short['On_Label']} {when}")
        if short.get("Group", "") not in ("", "None", "0"):
            flags.append(f"group {short['Group']}")
        if flags:
            lines.append(f"<p><i>{escape(', '.join(flags))}</i></p>")
        title = escape(label) + (f" / {escape(long_label)}" if long_label else "")
        empty = "" if label or lines else " empty"
        return (f'<div class="sw{empty}"><span class="id">{button}</span><b>{title or "&nbsp;"}</b>'
                + "".join(lines) + "</div>")

    def used(self, bank: str) -> bool:
        if self.commands(self.enter.get(bank)) or self.bank_pedals(bank):
            return True
        return any(self.rows["Button_Settings"].get((bank, b), {}).get("Label") or
                   any(self.commands(self.rows[name].get((bank, b))) for name, _ in PRESSES)
                   for b in BUTTON_IDS)

    def bank(self, bank: str) -> str:
        name, info = self.names.get(bank, ("", ""))
        note = self.notes.get(bank, "")
        used = self.used(bank)
        out = [f'<section class="bank{"" if used else " only-notes"}">'
               f'<h3>Bank {bank} {escape(name)} <small>{escape(info)}</small></h3>']
        if note:
            out.append(f'<p class="notes">{escape(note)}</p>')
        if not used:
            return "\n".join(out + ["</section>"])
        out.append('<div class="grid">')
        out += [self.switch(bank, b) for row in ROWS for b in row]
        out.append("</div>")
        for text in self.commands(self.enter.get(bank)):
            out.append(f'<p class="note"><i>On entering:</i> {escape(text)}</p>')
        pedals = self.bank_pedals(bank)
        if pedals:
            out.append(f'<p class="note"><i>Pedals here:</i> {escape(pedals)}</p>')
        out.append("</section>")
        return "\n".join(out)

    def bank_pedals(self, bank: str) -> str:
        row = next((r for r in self.s.get("BankExpression_Settings", []) if r["Bank_Number"] == bank), {})
        parts = []
        for p in ("1", "2"):
            cc = row.get(f"Exp{p}_CC", "")
            if not cc:
                continue
            text = f"pedal {p} " + (f"CC {cc}" if cc.isdigit() else cc.lower())
            if row.get(f"Exp{p}_Channel"):
                text += f" ch {self.channel(row[f'Exp{p}_Channel'])}"
            low, high = row.get(f"Exp{p}_Min", ""), row.get(f"Exp{p}_Max", "")
            if low or high:
                text += f", {low or 'min'} to {high or 'max'}"
            parts.append(text)
        return "; ".join(parts)

    def setlist(self) -> str:
        lists = {n: v for n, v in setlists(self.s.get("Setlist", [])).items() if v[1]}
        out = []
        for n, (title, banks) in lists.items():
            rows = []
            for i, bank in enumerate(map(str, banks), 1):
                name, info = self.names.get(bank, ("", ""))
                tempo = self.tempo(bank)
                rows.append(f"<tr><td>{i}</td><td>{escape(name)}</td><td>{escape(info)}</td><td>{bank}</td>"
                            f"<td>{tempo and tempo + ' BPM'}</td></tr>")
            head = "Setlist" if list(lists) == [1] else f"Setlist {n}"
            out.append(f"<h2>{head}{escape(': ' + title) if title else ''}</h2><table><tr><th>#</th><th>Song</th>"
                       "<th>Info</th><th>Bank</th><th>Tempo</th></tr>" + "".join(rows) + "</table>")
        return "".join(out)

    def pedals(self) -> str:
        rows = []
        for r in self.s.get("Expression_Settings", []):
            p = r["Pedal"]
            output = r.get("Output", "CC") or "CC"
            channel = r.get("Channel", "")
            channel = self.channel(self.settings.get("MIDI_Channel", "") if channel in ("", "Global") else channel)
            if output in ("CC", "CC14"):
                cc = self.settings.get(f"Exp{p}_CC", "")
                what = f"{output} {cc}, ch {channel}"
                named = devices.describe(self.devices, channel, "CC", cc)
                if named:
                    what = f"{named} ({what})"
            else:
                what = f"{output}, ch {channel}" if output == "PitchBend" else output
            if output == "Switches":
                holds = [f"switch {k} holds {'Bank ' + sw if sw in ('Down', 'Up') else sw}" for k in (1, 2, 3)
                         if (sw := r.get(f"Box_{k}", "")) not in ("", "None")]
                rows.append(f"<tr><td>Pedal {p}</td><td>a box of switches</td><td>{escape(', '.join(holds))}</td></tr>")
                continue
            if output == "Zones":
                zones = (r.get("Zones", "") or "").replace(",", " ").replace("/", " ").split()
                what = f"{len(zones)} zones, heel first"
                taps = [f"zone {k} presses {sw}" for k, sw in enumerate(zones, 1) if sw.upper() != "NONE"]
                rows.append(f"<tr><td>Pedal {p}</td><td>{escape(what)}</td><td>{escape(', '.join(taps))}</td></tr>")
                continue
            what += f", {r.get('Out_Min', '0') or '0'} to {r.get('Out_Max', '127') or '127'}"
            taps = [f"{where} taps press {r[col]}" for col, where in (("Toe_Button", "toe"), ("Heel_Button", "heel"))
                    if r.get(col, "") not in ("", "None")]
            if r.get("Auto_Button", "") not in ("", "None"):
                taps.append(f"moving it presses {r['Auto_Button']}")
            rows.append(f"<tr><td>Pedal {p}</td><td>{escape(what)}</td><td>{escape(', '.join(taps))}</td></tr>")
        return "<h2>Expression pedals</h2><table>" + "".join(rows) + "</table>" if rows else ""

    def others(self) -> str:
        rows = [("At power on", text) for r in self.s.get("PowerOn_Settings", []) for text in self.commands(r)]
        mode = self.settings.get("Bank_Switch_Mode", "Bank")
        for r in self.s.get("BankSwitch_Settings", []):
            text = " ".join(self.commands(r))
            if text and mode not in ("Bank", "Page"):
                label = f" {r['Label']}" if r.get("Label") else ""
                rows.append((f"Bank {r['Switch'].lower()}, {r['Press'].lower()} press{label}", text))
        for r in self.s.get("Combo_Settings", []):
            where = "every bank" if r.get("Bank", "") in ("", "All") else f"bank {r['Bank']}"
            run = (r.get("Run_Bank", ""), r.get("Run_Button", ""))
            label = self.rows["Button_Settings"].get(self.home(*run), {}).get("Label", "")
            press = r.get("Run_List", "") or "Short"
            rows.append((f"{r['Switches']} together, in {where}",
                         f"bank {run[0]} button {run[1]}" + (f" {label}" if label else "")
                         + ("" if press == "Short" else f", its {press.lower()} press")))
        if not rows:
            return ""
        return ("<h2>Power on, bank switches and combinations</h2><table>"
                + "".join(f"<tr><td>{escape(a)}</td><td>{escape(b)}</td></tr>" for a, b in rows) + "</table>")

    def page(self) -> str:
        name = self.settings.get("ConfigName", "") or "Configuration"
        facts = [f"MIDI channel {self.settings.get('MIDI_Channel', '1')}"]
        if self.settings.get("Global_Channel", "").isdigit():
            facts.append(f"everything on channel {self.settings['Global_Channel']}")
        facts.append(f"long press {self.settings.get('Long_Press_ms', '500')} ms")
        if self.devices:
            facts.append(", ".join(f"{d} on channel {ch}" for ch, d in sorted(self.devices.items())))
        banks = [str(b) for b in range(len(self.names))]
        pick, shown = "", ""
        if self.notes:
            checked, shown = (" checked", ' class="with-notes"') if self.with_notes else ("", "")
            pick = (f'<label class="pick"><input type="checkbox" autocomplete="off"{checked} '
                    """onchange="document.body.classList.toggle('with-notes', this.checked)"> Bank notes</label>""")
        body = [f'<button class="print" onclick="print()">Print</button>{pick}<h1>{escape(name)}</h1>',
                f'<p class="sub">{escape("; ".join(facts))}</p>',
                self.setlist(), self.pedals(), self.others(), "<h2>Banks</h2>"]
        body += [self.bank(b) for b in banks if self.used(b) or b in self.notes]
        return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                f"<title>{escape(name)} cheat sheet</title><style>{STYLE}</style></head>\n<body{shown}>\n"
                + "\n".join(b for b in body if b) + "\n</body></html>\n")


def cheat_sheet(sections: dict, chosen=None, notes=False) -> str:
    """The page for a configuration's sections, as read_config_csv gives them;
    chosen: {channel: device} picked in a configurator, as guess takes it.
    notes: the banks' notes shown from the start, not only once ticked in the page.
    Raises ValueError for one the pedal would not take."""
    return _Sheet(sections, chosen, notes).page()
