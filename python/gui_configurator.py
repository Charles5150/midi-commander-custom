"""GUI configurator for the Midi Commander custom firmware.

Edits the sectioned configuration CSV (see lib/configCsv.py), reads the
configuration back from the device and flashes it. Every field with a bounded
set of values is a drop-down or a check box; numeric fields only accept
numbers inside their valid range.
"""

import contextlib
import datetime
import os
import re
import subprocess
import tempfile
import threading
import time
import traceback
import sys
import webbrowser
from tkinter import filedialog, messagebox

import tkinter as tk

import customtkinter as ctk
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from lib.cmdBinaryPacker import (  # noqa: E402
    EXP_TARGETS, FROM_MODES, LFO_DIVISIONS, LFO_SHAPES, MEDIA_KEYS, RAMP_MAX_MS,
    MMC_COMMANDS, MMC_LOCATE_MAX, SONG_MODES, SONG_POSITION_MAX,
    TEMPO_EXP_MIN, TEMPO_EXP_MAX, VAR_MODES, VAR_RANDOM, VAR_TEMPO, VAR_TEMPO_FROM, VAR_TEMPO_TO, VAR_USE, VAR_USE_INTO, VAR_USE_PLACES, VAR_USE_ZERO, VAR_COUNT, VAR_DEFAULT_TOP, IF_BUTTONS, IF_PROGRAM_NAMES, IF_TESTS, IF_BUTTON_TESTS, IF_VALUE_TESTS, IF_BANK_TESTS,
    SETTING_CONFIGURED_NAME, SETTING_KINDS, SETTING_LEDS, SETTING_STATES, SETTING_THRU_CHANNEL, SETTING_TRANSPOSE, TIMER_MODES,
    SCENE_BUTTONS, SCENE_MODES, MACRO_LISTS, LISTEN_LOOKS, BUTTON_ACTIONS, BUTTON_STATE_ACTIONS, BUTTON_STATE_MAX, CHAN_OUTPUTS, WAIT_BAR_MAX, NRPN_KINDS, NRPN_MAX, SYSEX_MODES, button_mode, command_type, pack_row,
)
from lib.cheatSheet import cheat_sheet  # noqa: E402
from lib.blankConfig import blank_sections  # noqa: E402
from lib.configCsv import read_config_csv, read_whole_config, write_config_csv  # noqa: E402
from lib.configDiff import config_sections, diff  # noqa: E402
from lib.displayText import display_text  # noqa: E402
from lib.flashLayout import GLOBAL_DEFAULTS, NUM_BANKS, BUTTON_IDS, PRESET_NAME_COUNT, PRESET_NAME_LEN  # noqa: E402
from lib.configPacker import (  # noqa: E402
    BANK_ENTER_SECTION,
    BANK_SWITCH_SECTION,
    BANK_SWITCH_LISTS,
    SYSEX_SECTION,
    SYSEX_STRING_COUNT,
    empty_bank_enter_settings,
    empty_bank_switch_settings,
    SETLIST_SECTION,
    SETLIST_MAX,
    BANK_EXPRESSION_SECTION,
    BANK_EXP_COLUMNS,
    empty_bank_expression_settings,
    empty_setlist,
    setlist_frame,
    setlists,
    empty_sysex_strings,
    COMBO_SECTION,
    COMBO_COUNT,
    COMBO_COLUMNS,
    empty_combos,
    MIDI_MAP_SECTION,
    MIDI_MAP_COUNT,
    MIDI_MAP_COLUMNS,
    MIDI_MAP_OUT_TYPES,
    MIDI_MAP_TYPES,
    empty_midi_map,
    PRESET_NAMES_SECTION,
    PRESET_NAME_COLUMNS,
    empty_preset_names,
    POWER_ON_SECTION,
    empty_power_on_settings,
    parse_sysex_bytes,
    sysex_problem,
    EXP_OUTPUT_CHOICES,
    SYSEX_VALUE,
)
from lib.configPacker import (  # noqa: E402
    EXPRESSION_SECTION,
    LONG_PRESS_SECTION,
    DOUBLE_PRESS_SECTION,
    empty_expression_settings,
    empty_long_press_settings,
    empty_double_press_settings,
)
from lib.midiDevice import (  # noqa: E402
    LED_LEVELS, SCREEN_HEIGHT, SCREEN_VISIBLE_WIDTH, VIRTUAL_SWITCHES, DeviceNotFound, DeviceTimeout,
    BANNER_TEXT_MAX, MidiCommander, banner_sysex, screen_rows, version_at_least,
)
from lib import bankClipboard as bank_clipboard  # noqa: E402
from lib import bankReorder as bank_reorder  # noqa: E402
from lib import bankSelect as bank_select  # noqa: E402
from lib import bulkEdit as bulk_edit  # noqa: E402
from lib import deviceDictionary as device_dict  # noqa: E402
from lib import midiLearn as midi_learn  # noqa: E402
from lib import pedalCheck as pedal_check  # noqa: E402
from lib import selfTest as self_test  # noqa: E402
from lib import rigWizard as rig_wizard  # noqa: E402
from lib import songFile as song_file  # noqa: E402
from lib import setlistEdit as setlist_edit  # noqa: E402
from lib import setlistImport as setlist_import  # noqa: E402
from lib import midiMonitor as midi_monitor  # noqa: E402
from lib import appFonts  # noqa: E402
from lib import buttonWords as button_words  # noqa: E402
from lib.firmwareUpdate import UpdateError, check_image  # noqa: E402
from lib import firmwareRelease as firmware_release  # noqa: E402
from lib.slotIO import pack_sections  # noqa: E402
from lib.firmwareNeeds import ADVICE, TOO_OLD  # noqa: E402
from lib.slotHistory import KEEP, NAME as NAME_OF_KEPT, history_dir, versions  # noqa: E402
from lib.undoHistory import Undo  # noqa: E402
import lib.channelPorts as channelPorts  # noqa: E402

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# --- Look -------------------------------------------------------------------
# The web configurator's: a light desk to edit on, IBM Plex Sans and Plex Mono,
# one blue for what is chosen and what acts, and a dark variant when the
# computer is set to dark. Each colour is (light, dark), as customtkinter takes
# them. Buttons are quiet, a field with an edge; the few that act on the pedal
# or the configuration are filled, with ON_ACCENT text.
BG = ("#EEF1F4", "#141B22")             # the desk
SIDEBAR_BG = ("#E3E8ED", "#10161C")
CARD = ("#FFFFFF", "#1C252E")
CARD_EDGE = ("#D3D9DF", "#2E3A46")      # a hairline
CARD_RAISED = ("#FFFFFF", "#1C252E")
FIELD = ("#F7F9FA", "#222C36")
FIELD_HOVER = ("#E8EDF1", "#2A3540")
FIELD_BUTTON = ("#E3E8ED", "#2E3A46")   # an option menu's arrow
FIELD_BUTTON_HOVER = ("#D3D9DF", "#3A4754")
LINE_STRONG = ("#B9C2CB", "#44525F")
SEGMENT_BG = ("#E3E8ED", "#10161C")
SEGMENT_ON = ("#FFFFFF", "#2E3A46")
ACCENT = ("#2F5FD0", "#7097F2")
ACCENT_HOVER = ("#264FB0", "#86A8F5")
ACCENT_SOFT = ("#EAF0FC", "#233150")
ON_ACCENT = ("#FFFFFF", "#0E1626")
DANGER = ("#B3261E", "#FF8A80")
DANGER_HOVER = ("#951F19", "#FFA59D")
SUCCESS = ("#2E8A57", "#5CC27D")
SUCCESS_HOVER = ("#256F46", "#78D093")
TEXT = ("#18212B", "#E6EBF0")           # ink
MUTED = ("#56636F", "#9AA8B5")
DISABLED = ("#9AA5AF", "#56636F")
WARN = ("#A35A00", "#F0A63A")
WARN_HOVER = ("#874A00", "#F4B65C")

# One colour for each kind of message, wherever it shows
MSG = {
    "cc": ("#1F7A8C", "#4FB3C6"),
    "pc": ("#6B4FBB", "#A592FF"),
    "note": ("#C4621D", "#F08A4B"),
    "sysex": ("#5A6270", "#9AA3B0"),
    "bank": ("#2F5FD0", "#7097F2"),
    "other": ("#8C96A0", "#6E7B88"),
}



def shade(color):
    """A (light, dark) colour as plain Tk takes it, for the look in use."""
    if isinstance(color, (tuple, list)):
        return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]
    return color


# The Play tabs, Virtual Pedal and Monitor, are a dark stage in either look,
# to be read from a stand, as the web configurator's Live pedal and Stage
STAGE_BG = "#24211D"
STAGE_SURFACE = "#2F2B26"
STAGE_LINE = "#3A352F"
STAGE_TEXT = "#F3EEE4"
STAGE_MUTED = "#B9B1A3"
STAGE_FAINT = "#8E8678"
AMBER = "#F0A63A"
AMBER_HOVER = "#F4B65C"
STAGE_WARN = "#FF8A6B"

appFonts.load()
SANS = appFonts.family("sans")
MONO_FAMILY = appFonts.family("mono") or ("Menlo" if sys.platform == "darwin" else "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono")
FONT_TITLE = (SANS, 19, "bold")
FONT_HEADING = (SANS, 15, "bold")
FONT_BODY = (SANS, 13)
FONT_SMALL = (SANS, 12)
FONT_SECTION = (SANS, 12, "bold")
FONT_MONO = (MONO_FAMILY, 12)
STAGE_FONT = appFonts.family("stage") or SANS
STAGE_DISPLAY = appFonts.family("stage-display") or SANS

# The stage's widgets, by kind
STAGE_BUTTON = dict(fg_color=STAGE_SURFACE, hover_color=STAGE_LINE, border_color=STAGE_LINE, border_width=1,
                    text_color=STAGE_TEXT, text_color_disabled=STAGE_FAINT, font=(STAGE_FONT, 13))
STAGE_PRIMARY = dict(fg_color=AMBER, hover_color=AMBER_HOVER, border_width=0, text_color=STAGE_BG,
                     text_color_disabled="#6B5A3E", font=(STAGE_FONT, 13, "bold"))
STAGE_OPTION = dict(fg_color=STAGE_SURFACE, button_color=STAGE_LINE, button_hover_color="#4A443C",
                    text_color=STAGE_TEXT, dropdown_fg_color=STAGE_SURFACE, dropdown_text_color=STAGE_TEXT,
                    dropdown_hover_color=STAGE_LINE, font=(STAGE_FONT, 13))
STAGE_CHECK = dict(text_color=STAGE_TEXT, fg_color=AMBER, hover_color=AMBER_HOVER, border_color=STAGE_FAINT,
                   checkmark_color=STAGE_BG, font=(STAGE_FONT, 13))


def _draw_without_flush(cls):
    """customtkinter's option menus and scrollbars end each draw with
    update_idletasks(), which lays out and redraws the whole window there and
    then. Filling a tab of two hundred menus, or the first redraw of a full
    scrollable frame, took half a minute; Tk draws them anyway as soon as the
    main loop runs again."""
    draw = cls._draw

    def _draw(self, *args, **kwargs):
        self._canvas.update_idletasks = lambda: None
        try:
            return draw(self, *args, **kwargs)
        finally:
            del self._canvas.update_idletasks

    cls._draw = _draw


_draw_without_flush(ctk.CTkOptionMenu)
_draw_without_flush(ctk.CTkScrollbar)


def _apply_theme():
    t = ctk.ThemeManager.theme

    def both(widget, **kw):
        for key, color in kw.items():
            t[widget][key] = list(color) if isinstance(color, tuple) else [color, color]

    both("CTk", fg_color=BG)
    both("CTkToplevel", fg_color=BG)
    both("CTkFrame", fg_color=CARD, top_fg_color=CARD, border_color=CARD_EDGE)
    both("CTkScrollableFrame", label_fg_color=CARD)
    both("CTkButton", fg_color=FIELD, hover_color=FIELD_HOVER, text_color=TEXT,
         text_color_disabled=DISABLED, border_color=LINE_STRONG)
    t["CTkButton"]["border_width"] = 1
    both("CTkOptionMenu", fg_color=FIELD, button_color=FIELD_BUTTON,
         button_hover_color=FIELD_BUTTON_HOVER, text_color=TEXT, text_color_disabled=DISABLED)
    both("CTkComboBox", fg_color=FIELD, border_color=LINE_STRONG, button_color=FIELD_BUTTON,
         button_hover_color=FIELD_BUTTON_HOVER, text_color=TEXT)
    both("CTkEntry", fg_color=FIELD, border_color=LINE_STRONG, text_color=TEXT, placeholder_text_color=MUTED)
    both("CTkTextbox", fg_color=FIELD, border_color=LINE_STRONG, text_color=TEXT)
    both("CTkCheckBox", fg_color=ACCENT, hover_color=ACCENT_HOVER, border_color=LINE_STRONG,
         checkmark_color=ON_ACCENT, text_color=TEXT)
    both("CTkSwitch", progress_color=ACCENT, text_color=TEXT)
    both("CTkSegmentedButton", fg_color=SEGMENT_BG, selected_color=SEGMENT_ON, selected_hover_color=SEGMENT_ON,
         unselected_color=SEGMENT_BG, unselected_hover_color=FIELD_HOVER, text_color=TEXT)
    both("CTkScrollbar", button_color=LINE_STRONG, button_hover_color=MUTED)
    both("CTkSlider", button_color=ACCENT, button_hover_color=ACCENT_HOVER, progress_color=ACCENT, fg_color=LINE_STRONG)
    both("CTkLabel", text_color=TEXT)
    both("CTkProgressBar", fg_color=FIELD_BUTTON, progress_color=ACCENT, border_color=FIELD_BUTTON)
    both("DropdownMenu", fg_color=CARD, hover_color=FIELD_HOVER, text_color=TEXT)
    # Every widget's text in Plex Sans, where no font is given
    if SANS:      # loading the theme kept only this platform's entry
        t["CTkFont"]["family"] = SANS


_apply_theme()


class Help(ctk.CTkFrame):
    """A one line summary, with the full explanation behind a small "?" toggle."""

    def __init__(self, master, summary, details=None, wraplength=780, stage=False):
        super().__init__(master, fg_color="transparent")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(anchor="w", fill="x")
        muted = STAGE_MUTED if stage else MUTED
        body, small = ((STAGE_FONT, 13), (STAGE_FONT, 12)) if stage else (FONT_BODY, FONT_SMALL)
        ctk.CTkLabel(row, text=summary, text_color=muted, font=body, justify="left",
                     wraplength=wraplength).pack(side="left")
        self.details = None
        if details:
            self.details = ctk.CTkLabel(self, text=details, text_color=muted, font=small,
                                        justify="left", wraplength=wraplength)
            look = dict(STAGE_BUTTON, font=(STAGE_FONT, 12, "bold")) if stage else dict(fg_color=FIELD, hover_color=FIELD_HOVER, font=FONT_SECTION)
            self.toggle = ctk.CTkButton(row, text="?", width=22, height=22, corner_radius=11,
                                        command=self._toggle, **look)
            self.toggle.pack(side="left", padx=8)

    def _toggle(self):
        if self.details.winfo_ismapped():
            self.details.pack_forget()
        else:
            self.details.pack(anchor="w", pady=(4, 0))

# Loaded at start: the demo covers every feature, so it doubles as the
# reference for how anything is configured.
DEFAULT_CSV = os.path.join(HERE, "demo-all-features.csv")
# Configurations made here, in no file until saved
RIG_NAME, NEW_NAME = MADE_HERE = ("rig.csv", "new.csv")
TEMPLATES_DIR = os.path.join(HERE, "templates")
# Files that ship with the tools. They open as a starting point: saving one
# asks where to put the copy, so the originals are never overwritten.
REFERENCE_CSVS = (DEFAULT_CSV, os.path.join(HERE, "MeloConfig_10_Cmds - RC-600.csv"))


def is_reference_csv(path):
    """True for the demo, the sample and the templates that come with the
    tools, and for the previous versions of the slots kept before a write."""
    real = os.path.realpath(path)
    return (real in {os.path.realpath(p) for p in REFERENCE_CSVS}
            or os.path.dirname(real) in (os.path.realpath(TEMPLATES_DIR), os.path.realpath(history_dir())))

# --- Value sets -------------------------------------------------------------
# Shared with the web configurator: see lib/configSchema.py
from lib.configSchema import (  # noqa: E402
    BANK_MODES, BANKS, BUTTON_GROUPS, CCINC_DIRECTIONS, PCINC_DIRECTIONS, CHANNELS, CMD_FIELDS, SETLIST_CHOICES,
    COMMAND_SPECS, COMMAND_TYPES, CONFIG_SLOT_NAMES, ENTER_COMMAND_TYPES, GLOBAL_FIELDS, GLOBAL_GROUPS, KEY_MODES,
    KEY_NAMES, LABEL_SOURCES, LED_MODES, MODIFIERS, NO_COMMAND, OFF_FIELD, SHORT_COMMAND_TYPES, SLOTS, TAP_MODES, THIS_BANK,
    WAIT_MODES,
)
# MIDI Machine Control actions, and which of the two song messages to send
MMC_ACTIONS = list(MMC_COMMANDS.keys())
# A scene leaves a button alone, or switches it on or off
SCENE_STATES = ["-", "On", "Off"]
BANK_SWITCH_CHOICES = [f"{sw} / {pr}" for sw, pr in BANK_SWITCH_LISTS]
# Which configuration slot Read and Flash use; "Active" lets the pedal decide
SLOT_TARGETS = ["Active"] + CONFIG_SLOT_NAMES
MEDIA_NAMES = list(MEDIA_KEYS.keys())

# The tabs in three groups: what the switches do, how the pedal behaves, playing it
TAB_SECTIONS = (
    ("Edit", ("Buttons", "Banks", "Bank Enter", "Bank Switch", "Combos", "Setlist", "Expression")),
    ("Settings", ("Global", "SysEx", "MIDI Map", "Presets")),
    ("Play", ("Virtual Pedal", "Monitor")),
)

BOLD = (SANS, 13, "bold")
MONO = FONT_MONO

# --- MIDI monitor -----------------------------------------------------------
MONITOR_POLL_MS = 50
MONITOR_PORTS_EVERY = 5     # look for inputs plugged in or gone on every fifth poll (250 ms)
MONITOR_ALL_PORTS = "All inputs"
MONITOR_HEADING = f"{'time':>9} {'since':>9}  {'port':<22}  {'chan':<5}  {'message':<38}  bytes"

# Virtual pedal, drawn like the pedal: five switches a row, 1-4 and Bank Up on
# top with their LEDs below, A-D and Bank Down underneath with their LEDs above,
# and the display between the rows, in the middle of the pedal.
PEDAL_ROWS = [["1", "2", "3", "4", "UP"], ["A", "B", "C", "D", "DOWN"]]
PEDAL_CAPTIONS = {"UP": "BANK \u25b2", "DOWN": "BANK \u25bc"}
PEDAL_COL_X = [110, 270, 430, 590, 750]
PEDAL_W, PEDAL_H = 860, 590
PEDAL_TOP_SWITCH_Y, PEDAL_TOP_LED_Y = 95, 168
PEDAL_BOT_LED_Y, PEDAL_BOT_SWITCH_Y = 422, 495
PEDAL_SCREEN_ZOOM = 3
PEDAL_SCREEN_CENTER = (PEDAL_W // 2, (PEDAL_TOP_LED_Y + PEDAL_BOT_LED_Y) // 2)
SWEEP_W, SWEEP_H = 240, 64       # the calibration sweep plot
PEDAL_BG = STAGE_BG             # the tab behind the pedal
PEDAL_BODY = "#1A1815"
PEDAL_BODY_EDGE = STAGE_LINE
PEDAL_RING = STAGE_LINE
PEDAL_NUT = STAGE_FAINT
PEDAL_CAP = "#E9E2D0"          # the stage's tape colour
PEDAL_CAP_DOWN = "#A39D8E"
PEDAL_NUT_DOWN = "#5E584E"
PEDAL_LED_OFF = (0x33, 0x2E, 0x28)
PEDAL_LED_ON = (0xFF, 0x5A, 0x43)
PEDAL_PIXEL_ON = "#eef6ff"
PEDAL_PIXEL_OFF = "#040506"
LIVE_LOST_S = 2         # with no answer for this long, the live view gives the pedal up
PEDAL_STATE_EVERY = 2   # poll the pedal state on every second live view tick (120 ms)


def blend(a, b, t) -> str:
    rgb = [round(x + (y - x) * max(0.0, min(1.0, t))) for x, y in zip(a, b)]
    return "#%02x%02x%02x" % tuple(rgb)


def led_color(level) -> str:
    """Screen colour for an LED at a PWM level 0..LED_LEVELS."""
    return blend(PEDAL_LED_OFF, PEDAL_LED_ON, level / LED_LEVELS)


def hex_rgb(color: str):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def clean(val) -> str:
    """CSV cell -> clean string: NaN/None -> '', '5.0' -> '5'."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val).strip()
    if s.lower() == "nan":
        return ""
    if s.endswith(".0") and s[:-2].lstrip("-").isdigit():
        s = s[:-2]
    return s


def clean_name(val) -> str:
    """A name's cell -> string, as written: clean() makes "2.0" the number 2,
    and a name set to the right with spaces keeps them."""
    text = clean(val)
    return str(val).rstrip() if text else ""


def to_int(val, default=0) -> int:
    try:
        return int(float(clean(val)))
    except ValueError:
        return default


def is_yes(val) -> bool:
    return clean(val).upper().startswith("Y")


# --- Validated widgets ------------------------------------------------------
class IntEntry(ctk.CTkEntry):
    """Entry that only accepts integers and clamps them to [lo, hi] on focus out."""

    def __init__(self, master, lo: int, hi: int, value="", width=60):
        vcmd = (master.register(self._validate), "%P")
        super().__init__(master, width=width, validate="key", validatecommand=vcmd)
        self.lo, self.hi = lo, hi
        value = clean(value)
        if value:
            self.insert(0, str(max(lo, min(hi, to_int(value)))))
        self.bind("<FocusOut>", lambda _e: self.value())

    def _validate(self, text: str) -> bool:
        if text == "":
            return True
        if text == "-":
            return self.lo < 0
        try:
            int(text)
        except ValueError:
            return False
        return True

    def value(self) -> str:
        text = self.get().strip()
        if text in ("", "-"):
            return ""
        clamped = str(max(self.lo, min(self.hi, int(text))))
        if clamped != text:
            self.delete(0, "end")
            self.insert(0, clamped)
        return clamped


class TextEntry(ctk.CTkEntry):
    """Entry limited to max_len characters.

    With display=True the text goes on the pedal's display, and on focus out
    it turns into what the display can draw (see display_text): Canción shows
    as Cancion before it is saved, not only on the pedal.
    """

    def __init__(self, master, max_len: int, value="", width=150, display=False):
        vcmd = (master.register(lambda t: len(t) <= max_len), "%P")
        super().__init__(master, width=width, validate="key", validatecommand=vcmd)
        self.max_len, self.display = max_len, display
        value = (display_text(clean_name(value)) if display else clean(value))[:max_len]
        if value:
            self.insert(0, value)
        if display:
            self.bind("<FocusOut>", lambda _e: self.value())

    def value(self) -> str:
        text = self.get()
        if self.display:
            shown = display_text(text)[:self.max_len]
            if shown != text:
                self.delete(0, "end")
                self.insert(0, shown)
            text = shown
        return text


class Check(ctk.CTkCheckBox):
    def __init__(self, master, text="", checked=False, width=20):
        super().__init__(master, text=text, width=width)
        if checked:
            self.select()

    def value(self) -> str:
        return "Y" if self.get() == 1 else "N"


class Option(ctk.CTkOptionMenu):
    def __init__(self, master, values, value=None, width=90, command=None):
        super().__init__(master, values=values, width=width, command=command)
        value = clean(value)
        self.set(value if value in values else values[0])

    def value(self) -> str:
        return self.get()


class Combo(ctk.CTkComboBox):
    def __init__(self, master, values, value="", width=100):
        super().__init__(master, values=values, width=width)
        self.set(clean(value))

    def value(self) -> str:
        return self.get().strip()


# --- MIDI learn -------------------------------------------------------------
LEARN_SECONDS = 15
LEARN_POLL_MS = 40


class LearnSession:
    """One command listening for the MIDI it should send; one at a time."""

    editor = None
    listener = None
    root = None
    deadline = 0
    # Counts the sessions, so a poll left over from a stopped one does nothing
    session = 0

    @classmethod
    def toggle(cls, editor):
        was = cls.editor
        cls.stop()
        if was is editor:
            return
        try:
            cls.listener = midi_learn.Listener()
        except Exception as e:
            messagebox.showerror("MIDI learn", f"Cannot open the MIDI inputs: {e}")
            return
        if not cls.listener.ports:
            cls.listener.close()
            cls.listener = None
            messagebox.showinfo("MIDI learn", "The computer has no MIDI input to listen to.")
            return
        cls.editor = editor
        cls.root = editor.frame.winfo_toplevel()
        cls.deadline = LEARN_SECONDS * 1000
        cls.session += 1
        editor.learning(True)
        cls.root.after(LEARN_POLL_MS, cls._poll, cls.session)

    @classmethod
    def stop(cls):
        if cls.listener is not None:
            cls.listener.close()
            cls.listener = None
        if cls.editor is not None:
            editor, cls.editor = cls.editor, None
            editor.learning(False)

    @classmethod
    def _poll(cls, session):
        editor = cls.editor
        if session != cls.session or editor is None or cls.listener is None:
            return
        if not editor.frame.winfo_exists():
            cls.editor = None
            cls.stop()
            return
        got = cls.listener.poll()
        if got is not None:
            cls.stop()
            editor.learn(*got)
            return
        cls.deadline -= LEARN_POLL_MS
        if cls.deadline <= 0:
            cls.stop()
            editor.learned_text("nothing arrived")
            return
        cls.root.after(LEARN_POLL_MS, cls._poll, session)


# --- Slot editor ------------------------------------------------------------
class DeviceContext:
    """Which device is on each channel, for the names the editors show: what
    the configuration's commands point to (deviceDictionary.guess), or what
    was picked from the dictionary in this session."""
    here = {}           # {channel: device}
    chosen = {}         # {channel: device} picked
    global_channel = None

    @classmethod
    def update(cls, sections: dict):
        settings = sections.get("Global_Settings")
        cls.global_channel = None
        if settings is not None:
            rows = settings[settings["Label"] == "Global_Channel"]
            if len(rows):
                cls.global_channel = to_int(rows["Value"].iloc[0], None)
        cls.here = device_dict.guess(
            device_dict.config_commands({k: v for k, v in sections.items() if v is not None}), cls.chosen)

    @classmethod
    def channel(cls, text) -> int:
        """The channel a command goes out on: Global_Channel, when set, carries them all."""
        return cls.global_channel or to_int(text, None) or 1

    @classmethod
    def pick(cls, channel: int, device: str):
        cls.chosen[channel] = device
        cls.here[channel] = device

    @classmethod
    def forget(cls):
        cls.here, cls.chosen = {}, {}


NAMED_TYPES = ("CC", "PC", "Note")


# --- The pedal's buttons as tiles ---------------------------------------------
# A command type's kind, for its colour (MSG): the same as the web configurator's
KIND_OF = {"CC": "cc", "CCInc": "cc", "Listen": "cc", "PC": "pc", "Note": "note", "SysEx": "sysex", "Bank": "bank"}
KIND_NAMES = (("cc", "Control Change"), ("pc", "Program Change"), ("note", "Note"), ("sysex", "SysEx"),
              ("bank", "Bank"), ("other", "Other"))


def kind_of(cmd_type) -> str:
    cmd_type = clean(cmd_type)
    return KIND_OF.get(cmd_type, "other") if cmd_type else "none"


def with_command_columns(df):
    """`df` with every command column it lacks, as empty cells, added at once.
    As objects: a column of numbers would not take the text typed into it."""
    missing = [f"{slot}_{field}" for slot in SLOTS for field in CMD_FIELDS if f"{slot}_{field}" not in df.columns]
    if not missing:
        return df
    empty = pd.DataFrame(float("nan"), index=df.index, columns=missing, dtype=object)
    return pd.concat([df, empty], axis=1).copy()


def tile_summary(row) -> str:
    """The first command in a few characters, "CC 6 +2" with two more after it."""
    get = lambda col: clean(row.get(col)) if row is not None else ""  # noqa: E731
    kind = get("A_CommandType")
    if not kind:
        return ""
    n, on, mode = get("A_Number_(PC/CC/Note)"), get("A_OnValue_(CC/PB)"), get("A_KeyMode_(Key)")
    main = {"PC": n, "CC": n, "Note": n, "CCInc": n, "Listen": n, "Bank": f"{mode} {on}".strip(), "Tap": mode,
            "Key": on, "Media": on, "Wait": mode, "MMC": mode}.get(kind, "")
    more = sum(1 for slot in "BCDEFGHIJ" if get(f"{slot}_CommandType"))
    return f"{kind} {main}".strip() + (f" +{more}" if more else "")


class PedalTile(ctk.CTkFrame):
    """One of the pedal's buttons on the Buttons tab: its identifier, its label,
    its first command, and a bar in the colour of what that command sends.
    Clicked anywhere, or invoke(), it runs `command`."""

    def __init__(self, master, btn_id, label, summary, kind, command):
        super().__init__(master, width=132, height=86, corner_radius=8, border_width=1,
                         fg_color=CARD, border_color=CARD_EDGE)
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.command = command
        self.chosen = False
        self.id_label = ctk.CTkLabel(self, text=btn_id, font=FONT_SMALL, text_color=MUTED, height=16, anchor="w")
        self.id_label.place(x=12, y=7)
        self.name = ctk.CTkLabel(self, text=label or " ", font=(SANS, 17, "bold"), height=24, anchor="w")
        self.name.place(x=12, y=24)
        self.sum = ctk.CTkLabel(self, text=summary, font=(MONO_FAMILY, 11), text_color=MUTED, height=16, anchor="w")
        self.sum.place(x=12, y=50)
        if kind != "none":
            ctk.CTkFrame(self, height=3, width=108, corner_radius=2, fg_color=MSG[kind]).place(x=12, y=72)
        for w in (self, self.id_label, self.name, self.sum):
            w.bind("<Button-1>", lambda _e: self.invoke())
            w.bind("<Enter>", lambda _e: self._hover(True))
            w.bind("<Leave>", lambda _e: self._hover(False))
        self.configure(cursor="hand2")

    def invoke(self):
        self.command()

    def _hover(self, on):
        if not self.chosen:
            self.configure(fg_color=FIELD if on else CARD)

    def set_chosen(self, chosen):
        self.chosen = chosen
        self.configure(fg_color=ACCENT_SOFT if chosen else CARD, border_color=ACCENT if chosen else CARD_EDGE,
                       border_width=2 if chosen else 1)


def same_command(a: dict, b: dict) -> bool:
    """Whether two commands' fields, written differently, go to the pedal alike."""
    def packed(fields):
        labels = []
        return pack_row({f"A_{f}": v for f, v in fields.items()}, labels, leave=True), labels
    try:
        return packed(a) == packed(b)
    except Exception:  # noqa: BLE001 - what does not pack is shown put right, and saved so
        return False


class SlotEditor:
    """One row of the button editor: command type plus the fields it needs."""

    def __init__(self, parent, slot: str, initial: dict, types=COMMAND_TYPES):
        self.slot = slot
        self.initial = initial
        self.widgets = {}

        self.frame = ctk.CTkFrame(parent, fg_color="transparent", height=36)
        self.frame.pack(fill="x", padx=6, pady=1, anchor="w")

        # The letter in the colour of what the command sends, as on the tiles
        self.letter = ctk.CTkLabel(self.frame, text=slot, width=24, font=BOLD)
        self.letter.pack(side="left", padx=(0, 4))
        # On: unticked, the command stays here and in the CSV but is not sent
        self.on_box = Check(self.frame, text="On", checked=not is_yes(initial.get(OFF_FIELD)), width=20)
        self.on_box.configure(command=lambda: self._color_letter(self.type_menu.get()))
        self.on_box.pack(side="left", padx=(0, 4))
        cmd_type = clean(initial.get("CommandType"))
        try:
            cmd_type = command_type(cmd_type)   # a hand written "cc" is the CC command
        except ValueError:
            pass                                # shown as written; packing says what is wrong
        cmd_type = cmd_type or NO_COMMAND
        self.type_menu = Option(
            self.frame, types, cmd_type, width=80, command=self._chosen
        )
        self.type_menu.pack(side="left", padx=4)
        self.learn_button = ctk.CTkButton(
            self.frame, text="Learn", width=52, fg_color=FIELD, hover_color=FIELD_HOVER,
            command=lambda: LearnSession.toggle(self),
        )
        self.learn_button.pack(side="left", padx=(0, 4))
        if any(t in types for t in NAMED_TYPES):
            self.device_button = ctk.CTkButton(
                self.frame, text="Device", width=58, fg_color=FIELD, hover_color=FIELD_HOVER,
                command=lambda: self._device_menu(types),
            )
            self.device_button.pack(side="left", padx=(0, 4))

        # A frame with no children keeps its configured size instead of
        # shrinking, so give it a small one for slots without parameters.
        self.params = ctk.CTkFrame(self.frame, fg_color="transparent", width=10, height=30)
        self.params.pack(side="left")
        self._rebuild(self.type_menu.get())
        self._opened = {f: str(initial.get(f)) if clean(initial.get(f)) else "" for f in CMD_FIELDS}
        self._first = self.values()
        self._as_opened = same_command(self._opened, self._first)

    # MIDI learn ------------------------------------------------------------
    def learning(self, on: bool):
        if self.learn_button.winfo_exists():
            self.learn_button.configure(
                text="Stop" if on else "Learn",
                fg_color=WARN if on else FIELD,
                hover_color=WARN_HOVER if on else FIELD_HOVER,
                text_color=ON_ACCENT if on else TEXT,
            )
        if on:
            self.learned_text(f"listening, {LEARN_SECONDS} s")
        elif getattr(self, "learn_note", None) is not None and self.learn_note.winfo_exists():
            self.learn_note.destroy()

    def learned_text(self, text: str):
        """A note on what learn heard, shown in the slot until it is rebuilt."""
        if getattr(self, "learn_note", None) is not None and self.learn_note.winfo_exists():
            self.learn_note.destroy()
        self.learn_note = ctk.CTkLabel(self.params, text=f"({text})", text_color=MUTED)
        self.learn_note.pack(side="left", padx=8)

    def learn(self, port: str, msg):
        """Fill the command from a message that arrived on `port`."""
        fields = midi_learn.learned_fields(msg, self.values())
        cmd_type = fields["CommandType"]
        if cmd_type not in self.type_menu.cget("values"):
            self.learned_text(f"{midi_learn.describe(msg)}: not a command for this list")
            return
        self.initial = fields
        self.type_menu.set(cmd_type)
        self._rebuild(cmd_type)
        # The fields show the type and channel; say what arrived and where from
        self.learned_text(f"{midi_learn.describe(msg, channel=False)} from {port}")

    # Device dictionary -----------------------------------------------------
    def _device_menu(self, types):
        """Every device's commands, the device on this channel first; the
        community devices, many more, by maker below them."""
        menu = tk.Menu(self.frame, tearoff=0)
        here = DeviceContext.here.get(DeviceContext.channel(self.values().get("Channel_(PC/CC/Note/PB)")))
        # The community devices in use show with the hand-checked ones
        used = [device_dict.find(n) for n in sorted(set(DeviceContext.here.values()))]
        used = [d for d in used if d is not None and d.get("community")]
        for d in sorted(device_dict.DEVICES + used, key=lambda d: d["name"] != here):
            self._device_cascade(menu, d, types, d["name"] if d.get("community") else f"{d['maker']} {d['name']}")
        community = device_dict.community()
        if community:
            more = tk.Menu(menu, tearoff=0)
            makers = {}
            for d in community:
                makers.setdefault(d["maker"], []).append(d)
            for maker, found in makers.items():
                sub = tk.Menu(more, tearoff=0)
                for d in found:
                    self._device_cascade(sub, d, types, d["model"])
                more.add_cascade(label=maker, menu=sub)
            menu.add_separator()
            menu.add_cascade(label=f"More devices, from OpenMIDI ({len(community)}, unchecked)", menu=more)
        b = self.device_button
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def _device_cascade(self, menu, d, types, label):
        entries = [e for e in d["commands"] if e["type"] in types]
        if not entries:
            return
        sub = tk.Menu(menu, tearoff=0)
        for e in entries:
            sub.add_command(label=e["name"], command=lambda d=d, e=e: self.pick(d, e))
        menu.add_cascade(label=label, menu=sub)

    def pick(self, device: dict, entry: dict):
        """Fill the command from the dictionary: the type, number and values;
        the channel stays, or on a new command is the one the device is on."""
        values = self.values()
        old_type = values["CommandType"]
        values.update(device_dict.fields(entry))
        if old_type not in NAMED_TYPES:
            known = [ch for ch, name in DeviceContext.here.items() if name == device["name"]]
            values["Channel_(PC/CC/Note/PB)"] = (str(known[0]) if known
                                                 else values.get("Channel_(PC/CC/Note/PB)") or "1")
        if entry["type"] == "PC" and old_type != "PC":
            values["Number_(PC/CC/Note)"] = "0"
        DeviceContext.pick(DeviceContext.channel(values["Channel_(PC/CC/Note/PB)"]), device["name"])
        self.initial = values
        self.type_menu.set(entry["type"])
        self._rebuild(entry["type"])

    def device_text(self) -> str:
        """"HX Stomp: FS4" for the command as the fields have it, or ""."""
        v = self.values()
        if v["CommandType"] not in NAMED_TYPES:
            return ""
        return device_dict.describe(
            DeviceContext.here, DeviceContext.channel(v["Channel_(PC/CC/Note/PB)"]), v["CommandType"],
            v["Number_(PC/CC/Note)"], v["OnValue_(CC/PB)"], v["Toggle_(CC/PB/Note)"])

    def _show_name(self, *_):
        if getattr(self, "name_label", None) is not None and self.name_label.winfo_exists():
            self.name_label.configure(text=self.device_text())

    def _name_label(self):
        """The device's name for the command, kept up to date as it is edited."""
        self.name_label = ctk.CTkLabel(self.params, text="", text_color=SUCCESS)
        self.name_label.pack(side="left", padx=8)
        for key in ("number", "on"):
            if key in self.widgets:
                self.widgets[key].bind("<KeyRelease>", self._show_name, add="+")
        if "channel" in self.widgets:
            self.widgets["channel"].configure(command=self._show_name)
        if "toggle" in self.widgets:
            self.widgets["toggle"].configure(command=self._show_name)
        self._show_name()

    def _show_bank_note(self, *_):
        said = bank_select.note(self.values())
        self.bank_note.configure(text=f"({said})" if said else "")

    # Small builders --------------------------------------------------------
    def _label(self, text):
        ctk.CTkLabel(self.params, text=text).pack(side="left", padx=(8, 2))

    def _channel(self):
        self._label("Ch")
        w = Option(self.params, CHANNELS, self.initial.get("Channel_(PC/CC/Note/PB)"), width=60)
        w.pack(side="left")
        self.widgets["channel"] = w

    def _int(self, key, label, field, lo, hi, width=55):
        self._label(label)
        w = IntEntry(self.params, lo, hi, self.initial.get(field), width=width)
        w.pack(side="left")
        self.widgets[key] = w

    def _from_option(self):
        """Where a Ramp or an LFO starts: the command's own value, or where the CC is."""
        self._label("From")
        now = clean(self.initial.get("OffValue_(CC)")).title()
        w = Option(self.params, FROM_MODES, now if now in FROM_MODES else FROM_MODES[0], width=85)
        w.pack(side="left")
        self.widgets["from"] = w

    def _check(self, key, text, field):
        w = Check(self.params, text=text, checked=is_yes(self.initial.get(field)), width=20)
        w.pack(side="left", padx=(10, 0))
        self.widgets[key] = w

    def _remode(self, cmd_type: str, mode: str):
        """A menu that changes the fields shown: keep the choice across the rebuild."""
        if cmd_type == "If" and "ifbutton" in self.widgets and mode in ("Button on", "Button off"):
            self.initial["Number_(PC/CC/Note)"] = self.widgets["ifbutton"].value()
        if "channel" in self.widgets:
            self.initial["Channel_(PC/CC/Note/PB)"] = self.widgets["channel"].value()
        if cmd_type == "Value":
            # Use takes other fields: its own defaults when crossing over
            self.initial["Number_(PC/CC/Note)"] = self.widgets["varwhich"].value()
            own = (VAR_MODES[VAR_USE], VAR_MODES[VAR_TEMPO])  # fields of their own
            was = clean(self.initial.get("KeyMode_(Key)")) or VAR_MODES[0]
            if mode != was and (mode in own or was in own):
                self.initial["OnValue_(CC/PB)"] = ""
                self.initial["OffValue_(CC)"] = ""
        if cmd_type == "Setting" and mode != clean(self.initial.get("KeyMode_(Key)")):
            self.initial["OnValue_(CC/PB)"] = ""  # each setting takes values of its own
        if cmd_type == "Exp" and "Loop" in (mode, clean(self.initial.get("KeyMode_(Key)"))):
            self.initial["Number_(PC/CC/Note)"] = ""  # a CC or a loop's length
        if cmd_type == "Tap" and "Out" in (mode, clean(self.initial.get("KeyMode_(Key)"))) \
                and mode != clean(self.initial.get("KeyMode_(Key)")):
            self.initial["OnValue_(CC/PB)"] = ""  # a count of taps
            self.initial["Number_(PC/CC/Note)"] = ""  # how often they go
        if cmd_type == "Tap" and mode == "Scale" != clean(self.initial.get("KeyMode_(Key)")):
            self.initial["OnValue_(CC/PB)"] = ""  # a percent, not a tempo
            self.initial["Toggle_(CC/PB/Note)"] = "Y"  # the next press puts the tempo back
        self.initial = dict(self.initial, **{"KeyMode_(Key)": mode})
        self._rebuild(cmd_type)

    def _button_action(self, action: str):
        """Button's action changed: Go To and Set To show the state."""
        w = self.widgets
        bank = w["buttonbank"].value()
        self.initial["OnValue_(CC/PB)"] = "" if bank == THIS_BANK else bank
        self.initial["Number_(PC/CC/Note)"] = w["buttonsw"].value()
        which = w["buttonlist"].value()
        self._remode("Button", action + ("" if which == MACRO_LISTS[0] else f" {which}"))

    def is_off(self) -> bool:
        return self.on_box.get() != 1

    def _color_letter(self, cmd_type: str):
        kind = kind_of("" if cmd_type == NO_COMMAND else cmd_type)
        self.letter.configure(text_color=MUTED if kind == "none" or self.is_off() else MSG[kind])

    def _chosen(self, cmd_type: str):
        """Another type picked: its empty fields begin as a new command's do."""
        self.initial = dict(self.initial)
        for f in COMMAND_SPECS.get(cmd_type, {}).get("fields", []):
            if "start" in f and not clean(self.initial.get(f["col"])):
                self.initial[f["col"]] = f["start"]
        self._rebuild(cmd_type)

    def _rebuild(self, cmd_type: str):
        self._color_letter(cmd_type)
        for w in self.params.winfo_children():
            w.destroy()
        self.widgets = {}
        self.name_label = None
        self._build(cmd_type)
        if cmd_type in NAMED_TYPES:
            self._name_label()

    def _build(self, cmd_type: str):

        if cmd_type == "PC":
            self._channel()
            self._int("number", "Program", "Number_(PC/CC/Note)", 0, 127)
            self._int("bank", "BankSel", "BankSelect_(PC)", 0, 16383, width=65)
            self._check("bank_msb", "Send bank MSB", "BankSelectHighByte_(PC)")
            self._check("force", "Force", "KeyMode_(Key)")
            # What goes out of a bank above 127 with no MSB (#283)
            self.bank_note = ctk.CTkLabel(self.params, text="", text_color=WARN)
            self.bank_note.pack(side="left", padx=(8, 0))
            self.widgets["bank"].bind("<KeyRelease>", self._show_bank_note, add="+")
            for key in ("bank_msb", "force"):
                self.widgets[key].configure(command=self._show_bank_note)
            self._show_bank_note()
        elif cmd_type == "CC":
            self._channel()
            self._int("number", "CC#", "Number_(PC/CC/Note)", 0, 127)
            self._int("on", "On", "OnValue_(CC/PB)", 0, 127)
            # Empty, or 128 and above in a CSV, is a CC with no off message
            off = clean(self.initial.get("OffValue_(CC)"))
            if off and to_int(off) > 127:
                self.initial = dict(self.initial, **{"OffValue_(CC)": ""})
            self._int("off", "Off", "OffValue_(CC)", 0, 127)
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
            random = clean(self.initial.get("KeyMode_(Key)")).upper() in ("Y", "YES", "RANDOM")
            w = Check(self.params, text="Random", checked=random, width=20)
            w.pack(side="left", padx=(10, 0))
            self.widgets["ccrandom"] = w
            ctk.CTkLabel(self.params, text="(Random: from Off to On; firmware 1.56)",
                         text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "Pressure":
            self._channel()
            self._int("on", "On", "OnValue_(CC/PB)", 0, 127)
            off = clean(self.initial.get("OffValue_(CC)"))
            if off and to_int(off) > 127:
                self.initial = dict(self.initial, **{"OffValue_(CC)": ""})
            self._int("off", "Off", "OffValue_(CC)", 0, 127)
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
            ctk.CTkLabel(self.params, text="(Channel Pressure)",
                         text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "NRPN":
            w = Option(self.params, NRPN_KINDS, clean(self.initial.get("KeyMode_(Key)")) or NRPN_KINDS[0], width=110)
            w.pack(side="left")
            self.widgets["nrpnkind"] = w
            self._int("number", "Param", "Number_(PC/CC/Note)", 0, NRPN_MAX, width=65)
            ctk.CTkLabel(self.params, text="(the CC below sends its values to this parameter)",
                         text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "Note":
            self._channel()
            self._int("number", "Note", "Number_(PC/CC/Note)", 0, 127)
            self._int("velocity", "Vel", "Velocity_(Note)", 0, 127)
            self._int("duration", "Dur", "Duration_(Note/PB)", 0, 127)
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
        elif cmd_type == "PB":
            self._channel()
            self._int("on", "Bend", "OnValue_(CC/PB)", -8192, 8191, width=65)
            self._int("duration", "Dur", "Duration_(Note/PB)", 0, 127)
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
        elif cmd_type == "Key":
            mask = to_int(self.initial.get("Number_(PC/CC/Note)"))
            for name, bit in MODIFIERS:
                w = Check(self.params, text=name, checked=bool(mask & bit), width=20)
                w.pack(side="left", padx=(6, 0))
                self.widgets[f"mod_{bit}"] = w
            self._label("Key")
            w = Combo(self.params, KEY_NAMES, self.initial.get("OnValue_(CC/PB)"), width=85)
            w.pack(side="left")
            self.widgets["key"] = w
            self._label("Mode")
            w = Option(self.params, KEY_MODES, self.initial.get("KeyMode_(Key)"), width=78)
            w.pack(side="left")
            self.widgets["keymode"] = w
            self._int("duration", "Dur", "Duration_(Note/PB)", 0, 127, width=50)
            self._check("toggle", "Hold", "Toggle_(CC/PB/Note)")
        elif cmd_type == "CCInc":
            self._channel()
            self._int("number", "CC#", "Number_(PC/CC/Note)", 0, 127)
            self._label("Dir")
            w = Option(self.params, CCINC_DIRECTIONS, self.initial.get("KeyMode_(Key)"), width=110)
            w.pack(side="left")
            self.widgets["ccincdir"] = w
            self._int("step", "Step", "OffValue_(CC)", 1, 127, width=50)
            self._int("on", "Start", "OnValue_(CC/PB)", 0, 127, width=55)
            self._check("toggle", "Wrap", "Toggle_(CC/PB/Note)")
        elif cmd_type == "PCInc":
            self._channel()
            self._label("Dir")
            w = Option(self.params, PCINC_DIRECTIONS, self.initial.get("KeyMode_(Key)"), width=110,
                       command=lambda v: self._remode("PCInc", v))
            w.pack(side="left")
            self.widgets["ccincdir"] = w
            if w.get() == "Back":
                ctk.CTkLabel(
                    self.params,
                    text="(the preset the channel was on before; pressed again, forward again)",
                    text_color=MUTED,
                ).pack(side="left", padx=8)
            else:
                self._int("step", "Step", "OffValue_(CC)", 1, 127, width=50)
                self._label("Last")
                w = IntEntry(self.params, 0, 127, clean(self.initial.get("Number_(PC/CC/Note)")) or "127", width=50)
                w.pack(side="left")
                self.widgets["number"] = w
                self._check("toggle", "Wrap", "Toggle_(CC/PB/Note)")
        elif cmd_type == "Tap":
            self._label("Action")
            w = Option(self.params, TAP_MODES, self.initial.get("KeyMode_(Key)"), width=110,
                       command=lambda v: self._remode("Tap", v))
            w.pack(side="left")
            self.widgets["tapmode"] = w
            mode = w.get()
            if mode == "Set":
                self._label("BPM")
                v = IntEntry(self.params, 30, 300, self.initial.get("OnValue_(CC/PB)") or "120", width=55)
                v.pack(side="left")
                self.widgets["bpm"] = v
            elif mode.startswith(("Up", "Down")):
                self._label("Step")
                v = IntEntry(self.params, 1, 127, self.initial.get("OffValue_(CC)") or "1", width=50)
                v.pack(side="left")
                self.widgets["step"] = v
            elif mode == "Out":
                self._label("Taps")
                v = IntEntry(self.params, 0, 127, self.initial.get("OnValue_(CC/PB)") or "4", width=50)
                v.pack(side="left")
                self.widgets["bpm"] = v
                self._label("Every")
                d = clean(self.initial.get("Number_(PC/CC/Note)"))
                n = Option(self.params, LFO_DIVISIONS, d if d in LFO_DIVISIONS else "1/4", width=70)
                n.pack(side="left")
                self.widgets["tapdiv"] = n
                ctk.CTkLabel(self.params, text="(taps the CC below; 0 taps: all the time; Every needs firmware 1.59)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Scale":
                self._label("Percent")
                v = IntEntry(self.params, 10, 400, self.initial.get("OnValue_(CC/PB)") or "200", width=55)
                v.pack(side="left")
                self.widgets["bpm"] = v
                self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
                ctk.CTkLabel(self.params, text="(200 doubles the tempo, 50 halves it; a toggle puts it back; firmware 1.58)",
                             text_color=MUTED).pack(side="left", padx=8)
            else:
                ctk.CTkLabel(
                    self.params,
                    text="(Tap sets the tempo, Clock starts/stops the MIDI clock)",
                    text_color=MUTED,
                ).pack(side="left", padx=8)
        elif cmd_type == "SysEx":
            mode = "Value" if clean(self.initial.get("KeyMode_(Key)")).lower() == "value" else "Send"
            m = Option(self.params, SYSEX_MODES, mode, width=75, command=lambda v: self._remode("SysEx", v))
            m.pack(side="left")
            self.widgets["sysexmode"] = m
            self._label("String")
            w = Option(self.params, [str(i) for i in range(SYSEX_STRING_COUNT)],
                       self.initial.get("Number_(PC/CC/Note)"), width=70)
            w.pack(side="left")
            self.widgets["sysexindex"] = w
            if mode == "Send":
                self._int("sysexvalue", "Value", "OnValue_(CC/PB)", 0, 127, width=50)
            hint = ("(the CC or CCInc below sends its values through it, at VV)" if mode == "Value"
                    else "(edit the bytes in the SysEx tab; Value goes where they say VV)")
            ctk.CTkLabel(self.params, text=hint, text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "Bank":
            self._label("Action")
            w = Option(self.params, BANK_MODES, self.initial.get("KeyMode_(Key)"), width=80,
                       command=lambda v: self._remode("Bank", v))
            w.pack(side="left")
            self.widgets["bankmode"] = w
            mode = w.get()
            v = None
            if mode in ("GoTo", "Page", "PageHold"):
                self._label("Bank")
                v = Option(self.params, BANKS, self.initial.get("OnValue_(CC/PB)"), width=70)
            elif mode == "Config":
                self._label("Slot")
                v = Option(self.params, CONFIG_SLOT_NAMES, self.initial.get("OnValue_(CC/PB)") or "1", width=60)
            elif mode == "NextConfig":
                ctk.CTkLabel(self.params, text="(next slot holding a configuration)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Back":
                ctk.CTkLabel(self.params, text="(the bank you came from)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Reveal":
                ctk.CTkLabel(self.params, text="(while held: the long press labels)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Direct":
                ctk.CTkLabel(self.params, text="(two presses: the group, then the bank)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Lock":
                ctk.CTkLabel(self.params, text="(locks the switches, or unlocks)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "GigView":
                ctk.CTkLabel(self.params, text="(the gig view on the display, on or off)",
                             text_color=MUTED).pack(side="left", padx=8)
            elif mode == "Setlist":
                self._label("Setlist")
                v = Option(self.params, SETLIST_CHOICES, self.initial.get("OnValue_(CC/PB)") or "1", width=70)
                ctk.CTkLabel(self.params, text="(followed from its first song; Next, the next with songs)",
                             text_color=MUTED).pack(side="right", padx=8)
            else:
                self._label("Banks")
                v = IntEntry(self.params, 1, 31, self.initial.get("OnValue_(CC/PB)") or "8", width=55)
            if v is not None:
                v.pack(side="left")
                self.widgets["bankvalue"] = v
        elif cmd_type == "MMC":
            self._label("Action")
            w = Option(self.params, MMC_ACTIONS, self.initial.get("KeyMode_(Key)") or "Play",
                       width=115, command=lambda v: self._remode("MMC", v))
            w.pack(side="left")
            self.widgets["mmcaction"] = w
            if w.get() == "Locate":
                self._label("At (s)")
                v = IntEntry(self.params, 0, MMC_LOCATE_MAX,
                             clean(self.initial.get("OnValue_(CC/PB)")) or "0", width=60)
                v.pack(side="left")
                self.widgets["mmcvalue"] = v
            ctk.CTkLabel(self.params, text="(MIDI Machine Control, to every device)",
                         text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "Song":
            self._label("Send")
            w = Option(self.params, SONG_MODES, self.initial.get("KeyMode_(Key)") or "Select",
                       width=90, command=lambda v: self._remode("Song", v))
            w.pack(side="left")
            self.widgets["songmode"] = w
            position = w.get() == "Position"
            self._label("Beat" if position else "Song")
            v = IntEntry(self.params, 0, SONG_POSITION_MAX if position else 127,
                         clean(self.initial.get("OnValue_(CC/PB)")) or "0", width=60)
            v.pack(side="left")
            self.widgets["songvalue"] = v
            ctk.CTkLabel(
                self.params,
                text="(sixteenth notes from the start)" if position else "(song number)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Media":
            self._label("Key")
            w = Option(self.params, MEDIA_NAMES, self.initial.get("OnValue_(CC/PB)"), width=130)
            w.pack(side="left")
            self.widgets["media"] = w
            self._int("duration", "Dur", "Duration_(Note/PB)", 0, 127, width=50)
            self._check("toggle", "Hold", "Toggle_(CC/PB/Note)")
        elif cmd_type == "Scene":
            mode = clean(self.initial.get("KeyMode_(Key)")) or SCENE_MODES[0]
            w = Option(self.params, SCENE_MODES, mode, width=100,
                       command=lambda m: self._remode("Scene", m))
            w.pack(side="left")
            self.widgets["scenemode"] = w
            if w.value() != SCENE_MODES[0]:
                self._label("Button")
                w = Option(self.params, list(SCENE_BUTTONS),
                           clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=50)
                w.pack(side="left")
                self.widgets["scenebutton"] = w
                ctk.CTkLabel(
                    self.params,
                    text="(the toggles now go into its first scene)",
                    text_color=MUTED,
                ).pack(side="left", padx=8)
                return
            text = clean(self.initial.get("OnValue_(CC/PB)"))
            names = {"+": "On", "-": "Off"}
            for i, button in enumerate("1234ABCD"):
                ch = text[i] if i < len(text) else "."
                self._label(button)
                w = Option(self.params, SCENE_STATES, names.get(ch, SCENE_STATES[0]), width=62)
                w.pack(side="left")
                self.widgets[f"scene_{i}"] = w
        elif cmd_type == "Wait":
            mode = clean(self.initial.get("KeyMode_(Key)")) or "Time"
            w = Option(self.params, WAIT_MODES, mode, width=75,
                       command=lambda m: self._remode("Wait", m))
            w.pack(side="left")
            self.widgets["waitmode"] = w
            if w.value() == "Time":
                self._int("duration", "ms", "Duration_(Note/PB)", 0, 2550, width=65)
                hint = "(pauses the commands below it, in steps of 10 ms)"
            elif w.value() in ("Bar", "Count"):
                self._int("waitbeats", "Beats", "Number_(PC/CC/Note)", 1, WAIT_BAR_MAX, width=45)
                if not clean(self.initial.get("Number_(PC/CC/Note)")):
                    self.widgets["waitbeats"].insert(0, "4")
                if w.value() == "Bar":
                    hint = "(the commands below wait for the next bar)"
                else:
                    hint = "(a count-in: a whole bar at least, counted down on the display)"
            else:
                hint = "(the commands below wait for the next beat)"
            ctk.CTkLabel(self.params, text=hint, text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "Cycle":
            self._label("Label")
            w = TextEntry(self.params, 4, self.initial.get("OnValue_(CC/PB)"), width=70, display=True)
            w.pack(side="left")
            self.widgets["cyclelabel"] = w
            ctk.CTkLabel(
                self.params,
                text="(the commands below are the next state; empty = the button's label)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Leave":
            ctk.CTkLabel(
                self.params,
                text="(the commands below are sent on leaving the bank instead)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Chan":
            self._label("Channels")
            w = TextEntry(self.params, 47, clean(self.initial.get("Channel_(PC/CC/Note/PB)")), width=110)
            w.pack(side="left")
            self.widgets["chanlist"] = w
            self._label("Output")
            w = Option(self.params, list(CHAN_OUTPUTS), clean(self.initial.get("KeyMode_(Key)")) or "Both", width=75)
            w.pack(side="left")
            self.widgets["chanout"] = w
            ctk.CTkLabel(
                self.params,
                text="(\"1 2 3\" or \"1-3\"; empty: its own)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Ramp":
            self._int("duration", "ms", "Duration_(Note/PB)", 0, RAMP_MAX_MS, width=75)
            self._from_option()
            ctk.CTkLabel(
                self.params,
                text="(the CC right below walks to its value over this time;\nCurrent: from the last value sent, firmware 1.65)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "LFO":
            self._label("Every")
            w = Option(self.params, LFO_DIVISIONS, clean(self.initial.get("OnValue_(CC/PB)")) or "1/4", width=70)
            w.pack(side="left")
            self.widgets["lfodiv"] = w
            self._label("Shape")
            w = Option(self.params, LFO_SHAPES, clean(self.initial.get("KeyMode_(Key)")) or "Sine", width=90)
            w.pack(side="left")
            self.widgets["lfoshape"] = w
            self._from_option()
            ctk.CTkLabel(
                self.params,
                text="(the CC right below swings between Off and On, in time;\nCurrent: gliding in from the last value sent, firmware 1.65)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Seq":
            self._label("Steps")
            w = TextEntry(self.params, 15, clean(self.initial.get("OnValue_(CC/PB)")), width=90)
            w.pack(side="left")
            self.widgets["seqsteps"] = w
            self._label("Every")
            w = Option(self.params, LFO_DIVISIONS, clean(self.initial.get("KeyMode_(Key)")) or "1/8", width=70)
            w.pack(side="left")
            self.widgets["seqdiv"] = w
            ctk.CTkLabel(
                self.params,
                text="(two steps, \"100 -\"; one Seq after another makes a longer sequence)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Value":
            self._label("Value")
            using = clean(self.initial.get("KeyMode_(Key)")) == VAR_MODES[VAR_USE]
            w = Option(self.params, [str(i) for i in range(1, VAR_COUNT + 1)] + (VAR_USE_PLACES if using else []),
                       clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=75 if using else 50)
            w.pack(side="left")
            self.widgets["varwhich"] = w
            self._label("Do")
            w = Option(self.params, VAR_MODES, clean(self.initial.get("KeyMode_(Key)")) or VAR_MODES[0], width=65,
                       command=lambda v: self._remode("Value", v))
            w.pack(side="left")
            self.widgets["varmode"] = w
            if w.get() == VAR_MODES[VAR_USE]:
                self._int("varamount", "Plus", "OnValue_(CC/PB)", -VAR_USE_ZERO, VAR_USE_ZERO - 1)
                self._label("Into")
                into = clean(self.initial.get("OffValue_(CC)"))
                w = Option(self.params, VAR_USE_INTO, into if into in VAR_USE_INTO else VAR_USE_INTO[0], width=80)
                hint = ("(into the command right below: Number is the program, CC or note, "
                        "Value the On value, velocity or SysEx VV; firmware 1.53.\n"
                        "Bank: the number of this bank; Setlist: the song's place, from 1; firmware 1.63)")
            elif w.get() == VAR_MODES[VAR_TEMPO]:
                if not clean(self.initial.get("OnValue_(CC/PB)")):
                    self.initial["OnValue_(CC/PB)"] = str(VAR_TEMPO_FROM)
                self._int("varamount", "0 at BPM", "OnValue_(CC/PB)", TEMPO_EXP_MIN, TEMPO_EXP_MAX)
                self._label("127 at")
                w = IntEntry(self.params, TEMPO_EXP_MIN, TEMPO_EXP_MAX,
                             clean(self.initial.get("OffValue_(CC)")) or str(VAR_TEMPO_TO), width=55)
                hint = "(BPM, in steps of 2; a Use and a CC below send it; firmware 1.61)"
            elif w.get() == VAR_MODES[VAR_RANDOM]:
                self._int("varamount", "From", "OnValue_(CC/PB)", 0, 127)
                self._label("To")
                w = IntEntry(self.params, 0, 127,
                             clean(self.initial.get("OffValue_(CC)")) or str(VAR_DEFAULT_TOP), width=55)
                hint = "(a random value, from and to both included; firmware 1.56)"
            else:
                self._int("varamount", "By", "OnValue_(CC/PB)", 0, 127)
                self._label("Top")
                w = IntEntry(self.params, 0, 127,
                             clean(self.initial.get("OffValue_(CC)")) or str(VAR_DEFAULT_TOP), width=55)
                hint = "(the pedal's own values, all zero at power on; past the top it starts again)"
            w.pack(side="left")
            self.widgets["vartop"] = w
            ctk.CTkLabel(self.params, text=hint, text_color=MUTED).pack(side="left", padx=8)
        elif cmd_type == "If":
            self._label("Only if")
            w = Option(self.params, IF_TESTS, clean(self.initial.get("KeyMode_(Key)")) or IF_TESTS[0],
                       width=115, command=lambda v: self._remode("If", v))
            w.pack(side="left")
            self.widgets["iftest"] = w
            test = IF_TESTS.index(w.get()) if w.get() in IF_TESTS else 0
            if test in IF_BUTTON_TESTS:
                self._label("Button")
                b = Option(self.params, IF_BUTTONS,
                           clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=115)
                b.pack(side="left")
                self.widgets["ifbutton"] = b
            elif test in IF_VALUE_TESTS:
                self._label("Value")
                b = Option(self.params, [str(i) for i in range(1, VAR_COUNT + 1)],
                           clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=50)
                b.pack(side="left")
                self.widgets["ifwhich"] = b
                self._int("ifvalue", "Is", "OnValue_(CC/PB)", 0, 127)
            elif test in IF_BANK_TESTS:
                self._int("ifvalue", "Bank", "OnValue_(CC/PB)", 0, 31)
            elif w.get() in IF_PROGRAM_NAMES:
                self._channel()
                self._int("ifvalue", "Program", "OnValue_(CC/PB)", 0, 127)
            ctk.CTkLabel(
                self.params,
                text="(the command right below only goes out then; another If asks for both)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Macro":
            self._int("macrobank", "Bank", "OnValue_(CC/PB)", 0, 31)
            self._label("Button")
            w = Option(self.params, list(SCENE_BUTTONS),
                       clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=50)
            w.pack(side="left")
            self.widgets["macrobutton"] = w
            self._label("List")
            w = Option(self.params, MACRO_LISTS,
                       clean(self.initial.get("KeyMode_(Key)")) or MACRO_LISTS[0], width=80)
            w.pack(side="left")
            self.widgets["macrolist"] = w
            ctk.CTkLabel(
                self.params,
                text="(that button's list is run here, so a sequence used in many banks is stored once)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Button":
            try:
                action, which = button_mode(self.initial.get("KeyMode_(Key)", ""))
            except ValueError:
                action, which = 0, 0
            self._label("Bank")
            bank = clean(self.initial.get("OnValue_(CC/PB)"))
            w = Option(self.params, [THIS_BANK] + [str(b) for b in range(32)],
                       bank if bank else THIS_BANK, width=90)
            w.pack(side="left")
            self.widgets["buttonbank"] = w
            self._label("Button")
            w = Option(self.params, list(SCENE_BUTTONS),
                       clean(self.initial.get("Number_(PC/CC/Note)")) or "1", width=50)
            w.pack(side="left")
            self.widgets["buttonsw"] = w
            self._label("List")
            w = Option(self.params, MACRO_LISTS, MACRO_LISTS[which], width=80)
            w.pack(side="left")
            self.widgets["buttonlist"] = w
            self._label("Do")
            w = Option(self.params, BUTTON_ACTIONS, BUTTON_ACTIONS[action], width=80,
                       command=self._button_action)
            w.pack(side="left")
            self.widgets["buttonaction"] = w
            if BUTTON_ACTIONS[action] in BUTTON_STATE_ACTIONS:
                self._int("buttonstate", "State", "OffValue_(CC)", 1, BUTTON_STATE_MAX, width=40)
            ctk.CTkLabel(
                self.params,
                text="(as a foot would; Set sends nothing; Back to Reset: a cycle button's states)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Listen":
            self._int("number", "CC", "Number_(PC/CC/Note)", 0, 127)
            self._int("on", "On", "OnValue_(CC/PB)", 0, 127)
            self._int("off", "Off", "OffValue_(CC)", 0, 127)
            self._label("LED")
            w = Option(self.params, LISTEN_LOOKS,
                       clean(self.initial.get("KeyMode_(Key)")) or LISTEN_LOOKS[0], width=75)
            w.pack(side="left")
            self.widgets["listenlook"] = w
            ctk.CTkLabel(
                self.params,
                text="(the CC the device reports on; empty: 127/0. LED: how On shows)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Setting":
            self._label("Change")
            w = Option(self.params, SETTING_KINDS, self.initial.get("KeyMode_(Key)"), width=85,
                       command=lambda v: self._remode("Setting", v))
            w.pack(side="left")
            self.widgets["settingkind"] = w
            value = clean(self.initial.get("OnValue_(CC/PB)"))
            kind = SETTING_KINDS.index(w.get()) if w.get() in SETTING_KINDS else 0
            if kind == SETTING_LEDS:
                self._label("%")
                v = Combo(self.params, ["10", "25", "50", "100", SETTING_CONFIGURED_NAME],
                          value if value and value not in SETTING_STATES[:2] else "25", width=110)
            elif kind == SETTING_THRU_CHANNEL:
                self._label("Channel")
                v = Combo(self.params, [str(c) for c in range(1, 17)] + [SETTING_CONFIGURED_NAME],
                          value if value and value not in SETTING_STATES[:2] else "1", width=110)
            elif kind >= SETTING_TRANSPOSE:
                self._label("Semitones")
                v = Combo(self.params, ["-12", "12", "0", SETTING_CONFIGURED_NAME],
                          value if value and value not in SETTING_STATES[:2] else "12", width=110)
            else:
                self._label("To")
                v = Option(self.params, SETTING_STATES, value if value in SETTING_STATES else "On", width=100)
            v.pack(side="left")
            self.widgets["settingvalue"] = v
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
            ctk.CTkLabel(
                self.params,
                text="(live, until power off; a toggle puts the configured way back when off)",
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Timer":
            self._label("Do")
            w = Option(self.params, TIMER_MODES, clean(self.initial.get("KeyMode_(Key)")) or TIMER_MODES[0], width=95,
                       command=lambda v: self._remode("Timer", v))
            w.pack(side="left")
            self.widgets["timermode"] = w
            if w.get() == "Countdown":
                for key, label, col, top, default in (("timermin", "Min", "OnValue_(CC/PB)", 99, "5"),
                                                      ("timersec", "Sec", "OffValue_(CC)", 59, "0")):
                    self._label(label)
                    v = IntEntry(self.params, 0, top, clean(self.initial.get(col)) or default, width=45)
                    v.pack(side="left")
                    self.widgets[key] = v
            ctk.CTkLabel(
                self.params,
                text=("(back to its start, stopped)" if w.get() == "Reset"
                      else "(starts it, or stops it where it is; $S in a label or an info line shows it)"),
                text_color=MUTED,
            ).pack(side="left", padx=8)
        elif cmd_type == "Exp":
            self._label("Pedal")
            w = Option(self.params, ["1", "2"], self.initial.get("OnValue_(CC/PB)"), width=50)
            w.pack(side="left")
            self.widgets["exppedal"] = w
            self._label("To")
            w = Option(self.params, EXP_TARGETS, self.initial.get("KeyMode_(Key)"), width=65,
                       command=lambda v: self._remode("Exp", v))
            w.pack(side="left")
            self.widgets["exptarget"] = w
            if w.get() == "CC":
                self._int("number", "CC#", "Number_(PC/CC/Note)", 0, 127)
                self._label("Ch")
                c = Option(self.params, ["Own"] + CHANNELS,
                           self.initial.get("Channel_(PC/CC/Note/PB)"), width=65)
                c.pack(side="left")
                self.widgets["channel"] = c
            if w.get() == "Loop":
                self._label("Length")
                d = clean(self.initial.get("Number_(PC/CC/Note)"))
                n = Option(self.params, LFO_DIVISIONS, d if d in LFO_DIVISIONS else "1/1", width=65)
                n.pack(side="left")
                self.widgets["exploop"] = n
            self._check("toggle", "Toggle", "Toggle_(CC/PB/Note)")
            hint = ("(also sends the CC below: Off at the heel, On at the toe)" if w.get() == "Add"
                    else "(records the pedal from the next beat, then plays it back in time)" if w.get() == "Loop"
                    else "(scrolls on the computer, faster towards the toe)" if w.get() in ("Wheel", "Arrows")
                    else "(until the bank changes; a toggle gives it back when off)")
            ctk.CTkLabel(
                self.params,
                text=hint,
                text_color=MUTED,
            ).pack(side="left", padx=8)
        # Start, Stop, Panic and (none) have no parameters

    # Read back ------------------------------------------------------------
    def cells(self) -> dict:
        """values(), for the configuration: while the command is as it was
        opened, its cells as they were written, so that looking at a button
        whose "128" shows as an empty Off is no change to save or undo."""
        now = self.values()
        return dict(self._opened) if self._as_opened and now == self._first else now

    def values(self) -> dict:
        """Return every per-slot CSV field for this slot ('' = empty cell)."""
        out = {f: "" for f in CMD_FIELDS}
        out["Toggle_(CC/PB/Note)"] = "N"
        cmd_type = self.type_menu.get()
        out["CommandType"] = "" if cmd_type == NO_COMMAND else cmd_type
        w = self.widgets

        if "channel" in w:
            out["Channel_(PC/CC/Note/PB)"] = w["channel"].value()
        if "number" in w:
            out["Number_(PC/CC/Note)"] = w["number"].value()
        if "on" in w:
            out["OnValue_(CC/PB)"] = w["on"].value()
        if "off" in w:
            out["OffValue_(CC)"] = w["off"].value()
        if "bank" in w:
            out["BankSelect_(PC)"] = w["bank"].value()
        if "bank_msb" in w:
            out["BankSelectHighByte_(PC)"] = w["bank_msb"].value()
        if "force" in w:
            out["KeyMode_(Key)"] = w["force"].value()
        if "ccrandom" in w:
            out["KeyMode_(Key)"] = "Y" if w["ccrandom"].get() == 1 else ""
        if "velocity" in w:
            out["Velocity_(Note)"] = w["velocity"].value()
        if "duration" in w:
            out["Duration_(Note/PB)"] = w["duration"].value()
        if "toggle" in w:
            out["Toggle_(CC/PB/Note)"] = w["toggle"].value()
        if cmd_type == "Key":
            mask = sum(bit for _, bit in MODIFIERS if w[f"mod_{bit}"].get() == 1)
            out["Number_(PC/CC/Note)"] = str(mask)
            out["OnValue_(CC/PB)"] = w["key"].value()
            out["KeyMode_(Key)"] = w["keymode"].value()
        if cmd_type == "Media":
            out["OnValue_(CC/PB)"] = w["media"].value()
        if cmd_type == "Bank":
            out["KeyMode_(Key)"] = w["bankmode"].value()
            out["OnValue_(CC/PB)"] = w["bankvalue"].value() if "bankvalue" in w else ""
        if cmd_type in ("CCInc", "PCInc"):
            out["KeyMode_(Key)"] = w["ccincdir"].value()
            if "step" in w:
                out["OffValue_(CC)"] = w["step"].value()
        if cmd_type == "SysEx":
            out["Number_(PC/CC/Note)"] = w["sysexindex"].value()
            mode = w["sysexmode"].value()
            out["KeyMode_(Key)"] = "" if mode == "Send" else mode
            out["OnValue_(CC/PB)"] = w["sysexvalue"].value() if "sysexvalue" in w else ""
        if cmd_type == "Tap":
            out["KeyMode_(Key)"] = w["tapmode"].value()
            if "bpm" in w:
                out["OnValue_(CC/PB)"] = w["bpm"].value()
            if "step" in w:
                out["OffValue_(CC)"] = w["step"].value()
            if "tapdiv" in w:
                div = w["tapdiv"].value()
                out["Number_(PC/CC/Note)"] = "" if div == "1/4" else div
        if cmd_type == "MMC":
            out["KeyMode_(Key)"] = w["mmcaction"].value()
            out["OnValue_(CC/PB)"] = w["mmcvalue"].value() if "mmcvalue" in w else ""
        if cmd_type == "Song":
            out["KeyMode_(Key)"] = w["songmode"].value()
            out["OnValue_(CC/PB)"] = w["songvalue"].value()
        if cmd_type == "Chan":
            out["Channel_(PC/CC/Note/PB)"] = w["chanlist"].value().strip()
            out["KeyMode_(Key)"] = "" if w["chanout"].value() == "Both" else w["chanout"].value()
        if cmd_type == "Wait":
            mode = w["waitmode"].value()
            out["KeyMode_(Key)"] = "" if mode == "Time" else mode
            if mode in ("Bar", "Count"):
                out["Number_(PC/CC/Note)"] = w["waitbeats"].value()
        if cmd_type == "Cycle":
            out["OnValue_(CC/PB)"] = w["cyclelabel"].value().strip()
        if cmd_type in ("Ramp", "LFO"):
            out["OffValue_(CC)"] = "" if w["from"].value() == FROM_MODES[0] else w["from"].value()
        if cmd_type == "LFO":
            out["OnValue_(CC/PB)"] = w["lfodiv"].value()
            out["KeyMode_(Key)"] = w["lfoshape"].value()
        if cmd_type == "Seq":
            out["OnValue_(CC/PB)"] = w["seqsteps"].value().strip()
            out["KeyMode_(Key)"] = w["seqdiv"].value()
        if cmd_type == "Setting":
            out["KeyMode_(Key)"] = w["settingkind"].value()
            out["OnValue_(CC/PB)"] = w["settingvalue"].value()
        if cmd_type == "Timer":
            out["KeyMode_(Key)"] = w["timermode"].value()
            if "timermin" in w:
                out["OnValue_(CC/PB)"] = w["timermin"].value()
                out["OffValue_(CC)"] = w["timersec"].value()
        if cmd_type == "Exp":
            out["OnValue_(CC/PB)"] = w["exppedal"].value()
            out["KeyMode_(Key)"] = w["exptarget"].value()
            if "exploop" in w:
                out["Number_(PC/CC/Note)"] = w["exploop"].value()
            if out["Channel_(PC/CC/Note/PB)"] == "Own":
                out["Channel_(PC/CC/Note/PB)"] = ""
        if cmd_type == "Value":
            out["Number_(PC/CC/Note)"] = w["varwhich"].value()
            out["KeyMode_(Key)"] = w["varmode"].value()
            out["OnValue_(CC/PB)"] = w["varamount"].value()
            out["OffValue_(CC)"] = w["vartop"].value()
        if cmd_type == "If":
            out["KeyMode_(Key)"] = w["iftest"].value()
            if "ifbutton" in w:
                out["Number_(PC/CC/Note)"] = w["ifbutton"].value()
            if "ifwhich" in w:
                out["Number_(PC/CC/Note)"] = w["ifwhich"].value()
            if "ifvalue" in w:
                out["OnValue_(CC/PB)"] = w["ifvalue"].value()
        if cmd_type == "NRPN":
            kind = w["nrpnkind"].value()
            out["KeyMode_(Key)"] = "" if kind == NRPN_KINDS[0] else kind
        if cmd_type == "Listen":
            look = w["listenlook"].value()
            out["KeyMode_(Key)"] = "" if look == LISTEN_LOOKS[0] else look
        if cmd_type == "Macro":
            out["OnValue_(CC/PB)"] = w["macrobank"].value()
            out["Number_(PC/CC/Note)"] = w["macrobutton"].value()
            out["KeyMode_(Key)"] = w["macrolist"].value()
        if cmd_type == "Button":
            bank = w["buttonbank"].value()
            out["OnValue_(CC/PB)"] = "" if bank == THIS_BANK else bank
            out["Number_(PC/CC/Note)"] = w["buttonsw"].value()
            which = w["buttonlist"].value()
            mode = w["buttonaction"].value() + ("" if which == MACRO_LISTS[0] else f" {which}")
            out["KeyMode_(Key)"] = "" if mode == BUTTON_ACTIONS[0] else mode
            if "buttonstate" in w:
                out["OffValue_(CC)"] = w["buttonstate"].value()
        if cmd_type == "Scene" and w["scenemode"].value() != SCENE_MODES[0]:
            out["KeyMode_(Key)"] = w["scenemode"].value()
            out["Number_(PC/CC/Note)"] = w["scenebutton"].value()
        elif cmd_type == "Scene":
            code = {"On": "+", "Off": "-"}
            out["OnValue_(CC/PB)"] = "".join(code.get(w[f"scene_{i}"].value(), ".") for i in range(8))
        out[OFF_FIELD] = "Y" if self.is_off() else ""
        return out


# --- Main window ------------------------------------------------------------
class MidiCommanderGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("MIDI Commander Configurator")
        self.geometry("1200x720")

        self.df_global = None
        self.df_banks = None
        self.df_buttons = None
        self.df_long = None
        self.df_double = None
        self.df_exp = None
        self.df_enter = None
        self.enter_editors = []
        self.df_sysex = None
        self.df_bank_switch = None
        self.df_setlist = None
        self.df_combos = None
        self.combo_widgets = []
        self.df_midi_map = None
        self.midi_map_widgets = []
        self.df_preset_names = None
        self.preset_name_widgets = {}  # program -> TextEntry
        self.df_channel_ports = None
        self.channel_port_widgets = {}  # channel -> Option
        self.df_power_on = None
        self.power_on_editors = []
        self.df_bank_exp = None
        self.bank_exp_widgets = {}  # df index -> {column: widget}
        self.setlist_widgets = []
        self.bank_switch_editors = []
        self.bank_switch_row = None
        self.bank_switch_label = None
        self.sysex_widgets = {}
        self.current_csv_path = None  # where Save writes; None asks
        self.loaded_name = None       # the file shown, a reference file included
        self.saved_text = None        # the configuration as last loaded or saved
        self.on_pedal = None          # a slot as last read or written (#207): (slot, its sections packed)
        self.not_on_pedal = None      # what the configuration changes from it: lines, None when not known
        self._counted_text = None     # the configuration not_on_pedal was counted for
        self.undo = Undo()            # the configuration after each change, as _config_text gives it
        self.live = None            # MidiCommander while the live pedal view is on
        self.live_poll = None       # its next round, as after gives it
        self.live_silent = None     # since when the pedal does not answer it
        self.pedal_supported = False  # the connected firmware answers PRESS_BUTTON/GET_STATE
        self.pedal_version = None     # what the connected pedal runs
        self.newest = None            # the latest release, once read: version, name, url (#215)
        self.newest_read = None       # None, "reading", "read"
        self.update_offered = False   # once per session
        self.pedal_tick = 0
        self.calibrating = {}       # pedal index -> the raw readings of the sweep so far
        self.exp_widgets = {}       # pedal index -> dict of widgets
        self.press_mode = "Short press"
        self.editing_button = None  # (row_index, btn_id) of the button being edited
        self.bank_clipboard = None  # a copied bank, see lib/bankClipboard.py
        self.button_clipboard = None  # a copied button, see lib/bankReorder.py

        self.global_widgets = {}  # df index -> widget with .value()
        self.bank_widgets = {}  # df index -> (large, small)
        self.slot_editors = []
        self.held_editors = []
        self.long_label_entry = None
        self.editing_row = None
        self.light_mode = None
        self.label_entry = None
        self.on_label_entry = None
        self.on_label_source = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header: the configuration on the left, the pedal on the right. The
        # rest of what the side bar held is in the menu bar (_build_menus).
        head = ctk.CTkFrame(self, corner_radius=0, fg_color=CARD, border_width=0)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(1, weight=1)
        self.header = head
        self.title_label = ctk.CTkLabel(head, text="Midi Commander", font=FONT_TITLE)
        self.title_label.grid(row=0, column=0, padx=(20, 18), pady=12, sticky="w")
        file_box = ctk.CTkFrame(head, fg_color="transparent")
        file_box.grid(row=0, column=1, sticky="w")
        self.lbl_file = ctk.CTkLabel(file_box, text="No configuration open", font=FONT_BODY, anchor="w")
        self.lbl_file.pack(anchor="w")
        # Under the name, when there is something to say: unsaved, and not on the pedal
        self.states_box = ctk.CTkFrame(file_box, fg_color="transparent", height=1)
        self.lbl_state = ctk.CTkLabel(self.states_box, text="", font=FONT_SMALL, text_color=WARN, anchor="w",
                                      height=18)
        self.lbl_pedal = ctk.CTkLabel(self.states_box, text="", font=FONT_SMALL, text_color=ACCENT, anchor="w",
                                      height=18, cursor="hand2")
        self.lbl_pedal.bind("<Button-1>", lambda _e: self.show_not_on_pedal())
        pedal_box = ctk.CTkFrame(head, fg_color="transparent")
        pedal_box.grid(row=0, column=2, padx=(0, 20), sticky="e")
        # Configuration slot used by Read from the pedal and Write to pedal
        self.slot_label = ctk.CTkLabel(pedal_box, text="Slot", font=FONT_BODY, text_color=MUTED)
        self.slot_label.pack(side="left", padx=(0, 6))
        self.slot_selector = ctk.CTkOptionMenu(pedal_box, values=SLOT_TARGETS, width=96)
        self.slot_selector.set("Active")
        self.slot_selector.pack(side="left", padx=(0, 10))
        self.btn_read = ctk.CTkButton(pedal_box, text="Read from the pedal", command=self.read_device, height=34)
        self.btn_read.pack(side="left", padx=(0, 8))
        self.btn_write = ctk.CTkButton(pedal_box, text="Write to pedal", command=self.flash_device, height=34, border_width=0,
                                       fg_color=ACCENT, text_color=ON_ACCENT, hover_color=ACCENT_HOVER,
                                       font=(SANS, 13, "bold"))
        self.btn_write.pack(side="left")
        self.header_line = ctk.CTkFrame(self, height=1, corner_radius=0, fg_color=CARD_EDGE)
        self.header_line.grid(row=0, column=0, sticky="sew")
        self.stage_on = False

        # The tabs in groups, as in the web configurator: what the switches do,
        # how the pedal behaves, playing it
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.grid(row=1, column=0, padx=16, pady=(12, 0), sticky="ew")
        self.section_bar = ctk.CTkSegmentedButton(nav, values=[name for name, _ in TAB_SECTIONS],
                                                  command=self._show_section, font=FONT_SECTION, height=32)
        self.section_bar.pack(side="left")
        self.page_bar = ctk.CTkSegmentedButton(nav, values=["Buttons"], command=self._show_page, height=32)
        self.page_bar.pack(side="left", padx=(16, 0))
        self.last_page = {name: pages[0] for name, pages in TAB_SECTIONS}

        self.tabview = ctk.CTkTabview(self, width=900, fg_color=CARD, border_width=1, border_color=CARD_EDGE)
        self.tabview.grid(row=2, column=0, padx=16, pady=(0, 16), sticky="nsew")
        for name in (page for _, pages in TAB_SECTIONS for page in pages):
            self.tabview.add(name)
        # Its own row of tabs gives way to the two above; set() still works,
        # and follows them
        self.tabview._segmented_button.grid_forget()
        set_tab = self.tabview.set

        def set_and_follow(name):
            set_tab(name)
            self._follow_tab(name)
        self.tabview.set = set_and_follow
        self._follow_tab(self.tabview.get())
        self._build_menus()
        self.after(1500, self._watch_unsaved)

        self.global_scroll = ctk.CTkScrollableFrame(self.tabview.tab("Global"))
        self.global_scroll.pack(fill="both", expand=True)

        Help(
            self.tabview.tab("Banks"),
            "Each bank's name, and where the expression pedals send while it is selected.",
            "Pedal CC and channel: Default keeps the pedal's own (Expression and Global tabs), "
            "a number replaces it in this bank, Off silences the pedal here while its toe and "
            "heel switches keep working, Speed makes it set how fast the LFOs and Seqs go, Tempo "
            "makes it set the tempo, and Wheel and Arrows make it scroll on the computer. Min "
            "and Max, the values sent at the heel and at the toe (in BPM on Tempo), are left empty to "
            "keep the pedal's own range. After a bank change the pedal sends to the new target as soon as "
            "it moves.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        Help(
            self.tabview.tab("Banks"),
            "The arrows move a bank up or down the list; Move takes it to any place.",
            "The banks in between shift one place to make room, and everything that names a bank "
            "by number follows it: Bank GoTo and Page commands, If bank tests, Macros, the setlist, "
            "the global buttons bank and the combinations. A host that changes banks by number "
            "(Change bank from MIDI in the Global tab) is outside the configuration and has to be told.",
        ).pack(anchor="w", padx=10, pady=(0, 6))
        move = ctk.CTkFrame(self.tabview.tab("Banks"), fg_color="transparent")
        move.pack(fill="x", padx=10, pady=(0, 6))
        banks = [str(b) for b in range(NUM_BANKS)]
        ctk.CTkLabel(move, text="Move bank").pack(side="left")
        self.move_from = ctk.CTkOptionMenu(move, values=banks, width=70)
        self.move_from.pack(side="left", padx=6)
        ctk.CTkLabel(move, text="to place").pack(side="left")
        self.move_to = ctk.CTkOptionMenu(move, values=banks, width=70)
        self.move_to.pack(side="left", padx=6)
        ctk.CTkButton(move, text="Move", width=70, command=self.move_bank_to,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=6)
        self.bank_scroll = ctk.CTkScrollableFrame(self.tabview.tab("Banks"))
        self.bank_scroll.pack(fill="both", expand=True)

        self._setup_button_tab()
        self._setup_expression_tab()
        self._setup_pedal_tab()
        self._setup_monitor_tab()
        self._setup_bank_enter_tab()
        self._setup_sysex_tab()
        self._setup_bank_switch_tab()
        self._setup_setlist_tab()
        self._setup_combo_tab()
        self._setup_midi_map_tab()
        self._setup_preset_names_tab()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if os.path.exists(DEFAULT_CSV):
            self.load_csv(DEFAULT_CSV)

    # --- Button tab layout ----------------------------------------------------
    def _setup_button_tab(self):
        tab = self.tabview.tab("Buttons")
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(tab, height=40, fg_color="transparent")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=5)
        ctk.CTkLabel(top, text="Bank:").pack(side="left", padx=10)
        self.bank_selector = ctk.CTkOptionMenu(top, command=self.on_bank_change, width=80)
        self.bank_selector.pack(side="left", padx=10)
        ctk.CTkButton(top, text="Copy bank", width=100, command=self.copy_bank,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=(20, 6))
        self.paste_bank_button = ctk.CTkButton(
            top, text="Paste bank", width=160, command=self.paste_bank, state="disabled",
            fg_color=FIELD, hover_color=FIELD_HOVER
        )
        self.paste_bank_button.pack(side="left", padx=6)
        ctk.CTkButton(top, text="Save song…", width=100, command=self.save_song,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=(20, 6))
        ctk.CTkButton(top, text="Load song…", width=100, command=self.load_song,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=6)
        ctk.CTkButton(top, text="Copy button", width=100, command=self.copy_button,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=(20, 6))
        self.paste_button_button = ctk.CTkButton(
            top, text="Paste button", width=170, command=self.paste_button, state="disabled",
            fg_color=FIELD, hover_color=FIELD_HOVER
        )
        self.paste_button_button.pack(side="left", padx=6)
        ctk.CTkButton(top, text="Copy to banks\u2026", width=120, command=self.copy_to_banks,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=6)

        # The eight buttons laid out as on the pedal: 1-4 on top, A-D below
        pedal = ctk.CTkFrame(tab, fg_color="transparent")
        pedal.grid(row=1, column=0, columnspan=2, sticky="w", padx=5, pady=(4, 4))
        self.button_matrix = ctk.CTkFrame(pedal, fg_color="transparent")
        self.button_matrix.pack(anchor="w")
        self.button_widgets = {}
        legend = ctk.CTkFrame(pedal, fg_color="transparent")
        legend.pack(anchor="w", pady=(2, 0))
        for kind, name in KIND_NAMES:
            ctk.CTkFrame(legend, width=14, height=3, corner_radius=2, fg_color=MSG[kind]).pack(side="left", padx=(0, 5))
            ctk.CTkLabel(legend, text=name, font=FONT_SMALL, text_color=MUTED, height=18).pack(side="left", padx=(0, 14))

        self.cmd_editor = ctk.CTkScrollableFrame(tab, fg_color=CARD_RAISED, corner_radius=10)
        self.cmd_editor.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)
        ctk.CTkLabel(self.cmd_editor, text="Select a button to edit", font=FONT_HEADING, text_color=MUTED).pack(
            pady=10
        )

    # --- Loading ----------------------------------------------------------------
    def load_csv(self, path=None):
        if path is None:
            if not self._may_discard("Load another file"):
                return
            path = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
            if not path:
                return
        try:
            data = read_whole_config(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to load {os.path.basename(path)}: {e}")
            return

        self._load(data)
        self.current_csv_path = None if is_reference_csv(path) else path
        self.loaded_name = os.path.basename(path)
        self._show_file()
        self.saved_text = self._config_text()
        self.undo.reset(self.saved_text)
        self._show_undo()

    def _load(self, data):
        with self._out_of_view():
            self._fill(data)

    @contextlib.contextmanager
    def _out_of_view(self):
        """The window's contents taken out of it while the tabs are filled.

        On macOS, Tk redraws everything on show again for each widget that
        appears in a scrollable frame, on a hidden tab too: with thousands of
        them, opening a configuration took some seven seconds (#253). With
        nothing on show there is nothing to redraw, until all is in place."""
        if self.tk.call("tk", "windowingsystem") != "aqua" or not self.winfo_viewable():
            yield
            return
        shown = self.grid_slaves()
        for w in shown:
            tk.Grid.grid_remove(w)      # keeps its place for grid_configure
        try:
            yield
            self.update_idletasks()     # the new widgets appear here
        finally:
            for w in shown:
                tk.Grid.grid_configure(w)

    def _fill(self, data):
        self.editing_row = None
        self.slot_editors = []
        DeviceContext.forget()
        self._show_file()
        # Before the Global tab, which shows them
        self.df_channel_ports = data.get(channelPorts.SECTION)
        self.df_power_on = (data[POWER_ON_SECTION].astype(object).reset_index(drop=True)
                            if POWER_ON_SECTION in data and len(data[POWER_ON_SECTION])
                            else empty_power_on_settings())
        self.df_power_on = with_command_columns(self.df_power_on)

        if "Global_Settings" in data:
            self.df_global = data["Global_Settings"].astype(object).reset_index(drop=True)
            self.df_global["Label"] = self.df_global["Label"].astype(str).str.strip()
            labels = self.df_global["Label"].tolist()
            missing = [{"Label": l, "Value": v} for l, v in GLOBAL_DEFAULTS.items() if l not in labels]
            if missing:
                self.df_global = pd.concat(
                    [self.df_global, pd.DataFrame(missing)], ignore_index=True
                )
            self.populate_global()

        self.df_bank_exp = self._pad_bank_exp(
            data[BANK_EXPRESSION_SECTION].astype(object).reset_index(drop=True)
            if BANK_EXPRESSION_SECTION in data else empty_bank_expression_settings()
        )

        if "Bank_Naming" in data:
            self.df_banks = self._pad_banks(
                data["Bank_Naming"].astype(object).reset_index(drop=True)
            )
            self.populate_banks()

        if "Button_Settings" in data:
            self.df_buttons = data["Button_Settings"].astype(object).reset_index(drop=True)
            df = self.df_buttons
            if "Label" not in df.columns:
                df.insert(2, "Label", "")
            if "Light_Mode" not in df.columns:
                df["Light_Mode"] = "Normal"
            else:
                df["Light_Mode"] = df["Light_Mode"].fillna("Normal")
            if "Group" not in df.columns:
                df.insert(df.columns.get_loc("Light_Mode") + 1, "Group", "")
            else:
                df["Group"] = df["Group"].fillna("")
            if "Momentary_Hold" not in df.columns:
                df.insert(df.columns.get_loc("Group") + 1, "Momentary_Hold", "")
            else:
                df["Momentary_Hold"] = df["Momentary_Hold"].fillna("")
            if "Tempo_Flash" not in df.columns:
                df.insert(df.columns.get_loc("Momentary_Hold") + 1, "Tempo_Flash", "")
            else:
                df["Tempo_Flash"] = df["Tempo_Flash"].fillna("")
            if "Global" not in df.columns:
                df.insert(df.columns.get_loc("Tempo_Flash") + 1, "Global", "")
            else:
                df["Global"] = df["Global"].fillna("")
            if "Reset_On_Bank" not in df.columns:
                df.insert(df.columns.get_loc("Global") + 1, "Reset_On_Bank", "")
            else:
                df["Reset_On_Bank"] = df["Reset_On_Bank"].fillna("")
            if "Instant_Press" not in df.columns:
                df.insert(df.columns.get_loc("Reset_On_Bank") + 1, "Instant_Press", "")
            else:
                df["Instant_Press"] = df["Instant_Press"].fillna("")
            if "Reload_When_Lit" not in df.columns:
                df.insert(df.columns.get_loc("Instant_Press") + 1, "Reload_When_Lit", "")
            else:
                df["Reload_When_Lit"] = df["Reload_When_Lit"].fillna("")
            self.df_buttons = with_command_columns(df)

            # Long press command sets: optional section, one row per button
            if LONG_PRESS_SECTION in data:
                self.df_long = data[LONG_PRESS_SECTION].astype(object).reset_index(drop=True)
            else:
                self.df_long = empty_long_press_settings()
            self.df_long = with_command_columns(self.df_long)

            # Double press command sets: optional section, same shape
            if DOUBLE_PRESS_SECTION in data:
                self.df_double = data[DOUBLE_PRESS_SECTION].astype(object).reset_index(drop=True)
            else:
                self.df_double = empty_double_press_settings()
            self.df_double = with_command_columns(self.df_double)

            self.df_exp = (
                data[EXPRESSION_SECTION].astype(object).reset_index(drop=True)
                if EXPRESSION_SECTION in data
                else empty_expression_settings()
            )
            for col, default in (("Out_Min", "0"), ("Out_Max", "127"), ("Auto_Button", "None"), ("Auto_Off_ms", "500"),
                                 ("Output", "CC"), ("Send_On_Bank", "N"), ("Takeover", "Jump"), ("Display", "Off"),
                                 ("Box_1", "None"), ("Box_2", "None"), ("Box_3", "None"), ("Zones", ""),
                                 ("Middle_Points", "")):
                if col not in self.df_exp.columns:
                    self.df_exp[col] = default
            self.populate_expression()

            self.df_enter = (
                data[BANK_ENTER_SECTION].astype(object).reset_index(drop=True)
                if BANK_ENTER_SECTION in data
                else empty_bank_enter_settings()
            )
            self.df_bank_switch = (
                data[BANK_SWITCH_SECTION].astype(object).reset_index(drop=True)
                if BANK_SWITCH_SECTION in data
                else empty_bank_switch_settings()
            )
            if "Label" not in self.df_bank_switch.columns:     # a CSV from before 1.08
                self.df_bank_switch.insert(2, "Label", "")
            if "Momentary_Hold" not in self.df_bank_switch.columns:     # and before 1.42
                self.df_bank_switch.insert(3, "Momentary_Hold",
                                           ["N" if clean(p) == "Short" else "" for p in self.df_bank_switch["Press"]])
            self.df_bank_switch = with_command_columns(self.df_bank_switch)
            self.df_setlist = (
                data[SETLIST_SECTION].astype(object).reset_index(drop=True)
                if SETLIST_SECTION in data
                else empty_setlist()
            )
            self.populate_setlist()
            self.df_combos = (
                data[COMBO_SECTION].astype(object).reset_index(drop=True)
                if COMBO_SECTION in data
                else empty_combos()
            )
            self.populate_combos()
            self.df_midi_map = (
                data[MIDI_MAP_SECTION].astype(object).reset_index(drop=True)
                if MIDI_MAP_SECTION in data
                else empty_midi_map()
            )
            self.populate_midi_map()
            self.df_preset_names = (
                data[PRESET_NAMES_SECTION].astype(object).reset_index(drop=True)
                if PRESET_NAMES_SECTION in data
                else empty_preset_names()
            )
            self.populate_preset_names()
            self.df_sysex = (
                data[SYSEX_SECTION].astype(object).reset_index(drop=True)
                if SYSEX_SECTION in data
                else empty_sysex_strings()
            )
            self.populate_sysex()

            self.df_enter = with_command_columns(self.df_enter)

            self.df_buttons = self._pad_buttons(self.df_buttons, with_extras=True)
            self.df_long = self._pad_buttons(self.df_long, with_extras=False, long_label=True)
            self.df_double = self._pad_buttons(self.df_double, with_extras=False)

            banks = [str(b) for b in range(NUM_BANKS)]
            self.bank_selector.configure(values=banks)
            self.bank_selector.set(banks[0])
            self.on_bank_change(banks[0])

            # Show the first bank's and switch's commands straight away. The
            # editors of a previous file must not be applied to this one.
            self.enter_editors = []
            self.enter_bank_selector.set(banks[0])
            self._on_enter_bank_change(banks[0])
            self.bank_switch_editors = []
            self.bank_switch_row = None
            self.bank_switch_selector.set(BANK_SWITCH_CHOICES[0])
            self._on_bank_switch_change(BANK_SWITCH_CHOICES[0])

    # --- What the button does, in a sentence ------------------------------------
    def _editor_row(self, press="Short") -> dict:
        """A list of the editor as it holds it, not yet applied: the row's cells
        as strings. `press` "Short" or "Double" is the pressed list on show,
        "Long" the held one."""
        attr = {"Long": "df_long", "Double": "df_double"}.get(press)
        if attr:
            df, idx = getattr(self, attr), self._press_row_found(attr, self.editing_row)
        else:
            df, idx = self.df_buttons, self.editing_row
        row = {col: clean(v) for col, v in df.loc[idx].items()} if idx is not None else {}
        for editor in (self.held_editors if press == "Long" else self.slot_editors):
            for field, val in editor.cells().items():
                row[f"{editor.slot}_{field}"] = clean(val)
        for col, widget in (("Group", self.group), ("Momentary_Hold", self.momentary_hold),
                            ("Off_After_Hold", self.off_after_hold)):
            if widget is not None:
                row[col] = widget.value()
        return row

    def _say_button(self):
        """Says what each list on show does; looks again while the editor is open."""
        label = getattr(self, "says_label", None)
        try:
            if label is None or not label.winfo_exists():
                return
        except tk.TclError:
            return
        pressed = "Double" if self.press_mode == "Double press" else "Short"
        empty = {"Short": "Pressed, it does nothing yet.",
                 "Long": "Held, it does nothing yet: a list when held is optional.",
                 "Double": "Pressed twice, it does nothing yet: a list for two presses is optional."}
        shared = self._shared_rows()
        for press, label, box in ((pressed, self.says_label, self._says_box),
                                  ("Long", self.held_says_label, self._held_says_box)):
            try:
                row = shared[press] if shared else self._editor_row(press)
                text = button_words.describe(row, press, *self._says_context)
            except Exception:  # noqa: BLE001 - a half-typed command says nothing yet
                text = ""
            if shared:
                text = f"{shared['says']} {text or empty[press]}"
            if label.cget("text") != (text or empty[press]):
                label.configure(text=text or empty[press], text_color=TEXT if text else MUTED)
                box.configure(fg_color=ACCENT_SOFT if text else "transparent")
        self.after(700, self._say_button)

    def _shared_rows(self):
        """When the button is Global, {press: its row in Global_Bank}, the one the
        pedal takes in its place, and "says", which it is; None when it is its own."""
        bank, own = self._global_value("Global_Bank"), self.df_buttons.loc[self.editing_row]
        if self.button_global.value() != "Y" or not bank.isdigit() or bank == clean(own["Bank_Number"]):
            return None
        button = clean(own["Button_Identifier"]).upper()
        rows = {"says": f"Global: it is button {button} of bank {bank}."}
        for press, df in (("Short", self.df_buttons), ("Long", self.df_long), ("Double", self.df_double)):
            match = df[(df["Bank_Number"].map(clean) == bank) & (df["Button_Identifier"].map(clean).str.upper() == button)]
            rows[press] = {col: clean(v) for col, v in match.iloc[0].items()} if len(match) else {}
        return rows

    def _words_devices(self) -> dict:
        try:
            return device_dict.guess(device_dict.config_commands(self._sections_for_words()), {})
        except Exception:  # noqa: BLE001
            return {}

    def _sections_for_words(self) -> dict:
        return {name: df for name, df in (("Global_Settings", self.df_global), ("Button_Settings", self.df_buttons),
                                          ("LongPress_Settings", self.df_long), ("DoublePress_Settings", self.df_double),
                                          ("Expression_Settings", self.df_exp)) if df is not None}

    def _global_value(self, label) -> str:
        df = self.df_global
        if df is None or "Label" not in df.columns:
            return ""
        hit = df[df["Label"].map(clean) == label]
        return clean(hit.iloc[0].get("Value")) if len(hit) else ""

    def _preset_names(self) -> dict:
        df = self.df_preset_names
        if df is None or "Program" not in df.columns:
            return {}
        return {clean(r.get("Program")): clean_name(r.get("Name")) for _, r in df.iterrows() if clean(r.get("Name"))}

    def _bank_titles(self) -> dict:
        df = self.df_banks
        if df is None or "Bank_Number" not in df.columns:
            return {}
        return {clean(r.get("Bank_Number")): (clean_name(r.get("Bank_Name_Large")), clean_name(r.get("Bank_Info_Small")))
                for _, r in df.iterrows()}

    # --- Header, tabs and menus --------------------------------------------------
    def _follow_tab(self, name):
        """The section and page bars show the tab on show."""
        for section, pages in TAB_SECTIONS:
            if name in pages:
                self.last_page[section] = name
                self.section_bar.set(section)
                self.page_bar.configure(values=list(pages))
                self.page_bar.set(name)
                self._stage_look(section == "Play")
                return

    def _stage_look(self, on):
        """The whole window a dark stage while a Play tab is open, as on the web."""
        if on == self.stage_on:
            return
        self.stage_on = on
        if on:
            self.configure(fg_color=STAGE_BG)
            self.header.configure(fg_color=STAGE_BG)
            self.header_line.configure(fg_color=STAGE_LINE)
            self.title_label.configure(text_color=STAGE_TEXT, font=(STAGE_DISPLAY, 22, "bold"))
            self.lbl_file.configure(text_color=STAGE_MUTED)
            self.slot_label.configure(text_color=STAGE_FAINT)
            self.slot_selector.configure(**STAGE_OPTION)
            self.btn_read.configure(**STAGE_BUTTON)
            self.btn_write.configure(**STAGE_PRIMARY)
            for bar in (self.section_bar, self.page_bar):
                bar.configure(fg_color=STAGE_SURFACE, selected_color=STAGE_LINE, selected_hover_color=STAGE_LINE,
                              unselected_color=STAGE_SURFACE, unselected_hover_color=STAGE_LINE, text_color=STAGE_TEXT)
            self.tabview.configure(fg_color=STAGE_BG, border_color=STAGE_LINE)
        else:
            self.configure(fg_color=BG)
            self.header.configure(fg_color=CARD)
            self.header_line.configure(fg_color=CARD_EDGE)
            self.title_label.configure(text_color=TEXT, font=FONT_TITLE)
            self.lbl_file.configure(text_color=TEXT)
            self.slot_label.configure(text_color=MUTED)
            self.slot_selector.configure(fg_color=FIELD, button_color=FIELD_BUTTON, button_hover_color=FIELD_BUTTON_HOVER,
                                         text_color=TEXT, dropdown_fg_color=CARD, dropdown_text_color=TEXT,
                                         dropdown_hover_color=FIELD_HOVER, font=FONT_BODY)
            self.btn_read.configure(fg_color=FIELD, hover_color=FIELD_HOVER, border_color=LINE_STRONG, border_width=1,
                                    text_color=TEXT, text_color_disabled=DISABLED, font=FONT_BODY)
            self.btn_write.configure(fg_color=ACCENT, hover_color=ACCENT_HOVER, border_width=0, text_color=ON_ACCENT,
                                     font=(SANS, 13, "bold"))
            for bar in (self.section_bar, self.page_bar):
                bar.configure(fg_color=SEGMENT_BG, selected_color=SEGMENT_ON, selected_hover_color=SEGMENT_ON,
                              unselected_color=SEGMENT_BG, unselected_hover_color=FIELD_HOVER, text_color=TEXT)
            self.tabview.configure(fg_color=CARD, border_color=CARD_EDGE)

    def _show_section(self, section):
        self.tabview.set(self.last_page[section])

    def _show_page(self, name):
        self.tabview.set(name)

    def _build_menus(self):
        """The menu bar: what the side bar held, with the usual shortcuts."""
        mod = "Command" if sys.platform == "darwin" else "Control"
        key = "Cmd" if sys.platform == "darwin" else "Ctrl"
        bar = tk.Menu(self)
        file = tk.Menu(bar, tearoff=0)
        file.add_command(label="Open a CSV File\u2026", accelerator=f"{key}+O", command=self.load_csv)
        file.add_command(label="Start from Your Rig\u2026", command=self.rig_wizard)
        file.add_command(label="Start Empty", command=self.start_empty)
        file.add_separator()
        file.add_command(label="Save", accelerator=f"{key}+S", command=self.save_csv)
        file.add_command(label="Save As\u2026", accelerator=f"{key}+Shift+S", command=self.save_csv_as)
        file.add_separator()
        file.add_command(label="Print a Cheat Sheet\u2026", accelerator=f"{key}+P", command=self.cheat_sheet)
        bar.add_cascade(label="File", menu=file)
        edit = tk.Menu(bar, tearoff=0)
        edit.add_command(label="Undo", accelerator=f"{key}+Z", command=self.undo_change, state="disabled")
        edit.add_command(label="Redo", accelerator=f"{key}+Shift+Z", command=self.redo_change, state="disabled")
        edit.add_separator()
        edit.add_command(label="Replace Commands\u2026", command=self.replace_commands)
        bar.add_cascade(label="Edit", menu=edit)
        self.edit_menu = edit
        pedal = tk.Menu(bar, tearoff=0)
        pedal.add_command(label="Read from the Pedal", accelerator=f"{key}+R", command=self.read_device)
        pedal.add_command(label="Write to Pedal", accelerator=f"{key}+W" if sys.platform != "darwin" else f"{key}+Shift+W",
                          command=self.flash_device)
        pedal.add_separator()
        pedal.add_command(label="Back Up All Slots\u2026", command=self.backup_slots)
        pedal.add_command(label="Restore a Backup\u2026", command=self.restore_slots)
        pedal.add_command(label="Previous Versions of the Slots\u2026", command=self.previous_versions)
        pedal.add_separator()
        pedal.add_command(label="Update Firmware\u2026", command=self.update_firmware)
        pedal.add_command(label="Banner Text\u2026", command=self.banner_text)
        bar.add_cascade(label="Pedal", menu=pedal)
        self.configure(menu=bar)
        self.menubar = bar
        for keys, command in ((f"<{mod}-o>", self.load_csv), (f"<{mod}-s>", self.save_csv),
                              (f"<{mod}-S>", self.save_csv_as), (f"<{mod}-p>", self.cheat_sheet),
                              (f"<{mod}-r>", self.read_device),
                              (f"<{mod}-W>" if sys.platform == "darwin" else f"<{mod}-w>", self.flash_device),
                              (f"<{mod}-z>", self.undo_change), (f"<{mod}-Z>", self.redo_change),
                              *(() if sys.platform == "darwin" else ((f"<{mod}-y>", self.redo_change),))):
            self.bind_all(keys, lambda _e, c=command: (c(), "break")[1])

    def _watch_unsaved(self):
        """Unsaved changes in the header, looked at every second or so; each
        change seen is a step to undo."""
        try:
            if self.winfo_exists():
                self._note_change()
                self.after(1200, self._watch_unsaved)
        except tk.TclError:
            pass

    def _note_change(self):
        text = self._config_text()
        if text is not None and self.undo.current is not None:
            self.undo.note(text)
        self.lbl_state.configure(
            text="Unsaved changes" if self.saved_text is not None and text != self.saved_text else "")
        if text != self._counted_text:
            self._recount(text)
        self._show_states()
        self._show_undo()
        self._show_setlist_off()

    def _show_setlist_off(self):
        """In the Setlist tab, that the setlists do nothing while Global has them off."""
        off = True
        if self.df_global is not None:
            on = self.df_global.loc[self.df_global["Label"] == "Setlist_Mode", "Value"]
            off = not on.astype(str).str.strip().str.upper().str.startswith("Y").any()
        text = ("Follow the setlist is off in the Global tab: Bank Up and Bank Down go through every bank "
                "by its number, whatever is in the setlists.") if off else ""
        if self.setlist_off.cget("text") != text:
            self.setlist_off.configure(text=text)

    # --- What the pedal holds (#207) ----------------------------------------------
    @staticmethod
    def _packed(text):
        """The configuration in a CSV's text as the pedal holds it once written."""
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(text)
            return config_sections(read_config_csv(tmp))
        finally:
            os.remove(tmp)

    def _pedal_holds(self, slot, text=None):
        """The slot was read or written with the configuration open, or `text`."""
        text = self._config_text() if text is None else text
        try:
            self.on_pedal = (slot, self._packed(text))
        except Exception:  # noqa: BLE001 - what the pedal holds is then not known
            self.on_pedal = None
        self._recount(self._config_text())

    def _pedal_erased(self, said):
        """After a tool that writes slots failed, or wrote others' contents:
        from the erase on, what the slot last read or written holds is not known."""
        if "Erasing Flash Settings" in said:
            self.on_pedal = None
            self._recount(self._config_text())

    def _recount(self, text):
        """The changes on screen since the slot was read or written, in the header."""
        self._counted_text = text
        if self.on_pedal is None or text is None:
            self.not_on_pedal = None
        else:
            try:
                self.not_on_pedal = diff(self.on_pedal[1], self._packed(text))
            except Exception:  # noqa: BLE001 - one that does not pack keeps the last count
                pass
        n = len(self.not_on_pedal or [])
        self.lbl_pedal.configure(text=f"{n} change{'' if n == 1 else 's'} not on the pedal" if n else "")
        self._show_states()

    def _show_states(self):
        shown = [lbl for lbl in (self.lbl_state, self.lbl_pedal) if lbl.cget("text")]
        if shown == getattr(self, "_states_shown", None):
            return          # as it is: no repacking every second
        self._states_shown = shown
        for lbl in (self.lbl_state, self.lbl_pedal):
            if lbl not in shown:
                lbl.pack_forget()
        for lbl in shown:
            lbl.pack_forget()
            lbl.pack(side="left", padx=(0, 14))
        if shown:
            self.states_box.pack(anchor="w")
        else:
            self.states_box.pack_forget()

    def show_not_on_pedal(self):
        if not self.on_pedal or not self.not_on_pedal:
            return
        slot, lines = self.on_pedal[0], self.not_on_pedal
        where = "The active slot" if slot == "Active" else f"Slot {slot}"
        shown = lines[:self.CHANGES_SHOWN]
        if len(lines) > len(shown):
            shown.append(f"… and {len(lines) - len(shown)} more")
        n = len(lines)
        if messagebox.askyesno(
                "Not on the pedal yet",
                f"{where} holds the configuration as it was last read or written. Writing it again "
                f"changes {'this' if n == 1 else f'these {n} things'}:\n\n"
                + "\n".join(f"• {c}" for c in shown) + "\n\nWrite to the pedal now?"):
            if slot in SLOT_TARGETS:
                self.slot_selector.set(slot)
            self.flash_device()

    def _show_undo(self):
        if getattr(self, "edit_menu", None) is not None:
            self.edit_menu.entryconfigure("Undo", state="normal" if self.undo.can_undo else "disabled")
            self.edit_menu.entryconfigure("Redo", state="normal" if self.undo.can_redo else "disabled")

    # --- Undo and redo (#210) ----------------------------------------------------
    def undo_change(self):
        self._undo_redo(back=True)

    def redo_change(self):
        self._undo_redo(back=False)

    def _undo_redo(self, back):
        """The configuration as it was before the last change, or after the
        one undone, with the same bank, button and page on show."""
        if self.df_global is None or self.undo.current is None:
            return
        self._note_change()     # what was typed a moment ago counts first
        text = self.undo.undo() if back else self.undo.redo()
        if text is None:
            self.bell()
            return
        self._restore_text(text)
        self._note_change()

    def _restore_text(self, text):
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(text)
            self._load_in_place(read_config_csv(tmp))
        finally:
            os.remove(tmp)
        # As loaded, written the way it is saved: the step it is, not a new one
        now = self._config_text()
        if now is not None:
            self.undo.current = now

    def _load_in_place(self, sections):
        """Sections shown with the same bank, button and page on show."""
        bank = self.bank_selector.get()
        button = self.editing_button[1] if self.editing_button is not None else None
        page = self.tabview.get()
        enter = self.enter_bank_selector.get()
        self._load(sections)
        self.bank_selector.set(bank)
        self.on_bank_change(bank)
        self.enter_bank_selector.set(enter)
        self._on_enter_bank_change(enter)
        if button is not None:
            rows = self.df_buttons[(self.df_buttons["Bank_Number"].map(clean) == clean(bank))
                                   & (self.df_buttons["Button_Identifier"].map(clean).str.upper() == button)]
            if len(rows):
                self.load_button_commands(rows.index[0], button)
        self.tabview.set(page)

    # --- Many banks at once (#209), lib/bulkEdit.py ----------------------------------
    def _apply_bulk(self, sections):
        """A change made to the whole configuration shown, as one step to undo."""
        self._note_change()             # what was typed a moment ago is a step of its own
        chosen = dict(DeviceContext.chosen)
        self._load_in_place(sections)
        DeviceContext.chosen.update(chosen)
        DeviceContext.update(sections)
        self._show_file()
        self._note_change()

    def _dialog(self, title, text):
        win = ctk.CTkToplevel(self)
        win.title(title)
        win.transient(self)
        ctk.CTkLabel(win, text=text, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=440).pack(
            padx=16, pady=(14, 8), anchor="w")
        body = ctk.CTkFrame(win, fg_color="transparent")
        body.pack(padx=16, pady=4, fill="x")
        return win, body

    def _dialog_buttons(self, win, ok_text, ok):
        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(padx=16, pady=(8, 14), fill="x")
        ctk.CTkButton(buttons, text=ok_text, width=100, command=ok).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=100, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=win.destroy).pack(side="left")
        win.grab_set()

    def _bank_range(self, body, bank, programs):
        """(first, last, count up), the fields both Copy to banks dialogs have."""
        banks = [str(b) for b in range(NUM_BANKS)]
        first = ctk.CTkOptionMenu(body, values=banks, width=70)
        first.set(str(min(int(bank) + 1, NUM_BANKS - 1)))
        first.grid(row=0, column=0)
        ctk.CTkLabel(body, text="to").grid(row=0, column=1, padx=8)
        last = ctk.CTkOptionMenu(body, values=banks, width=70)
        last.set(str(NUM_BANKS - 1))
        last.grid(row=0, column=2)
        count_up = ctk.CTkCheckBox(body, text="Count its programs up, one a bank", font=FONT_SMALL)
        count_up.grid(row=1, column=0, columnspan=3, pady=(10, 2), sticky="w")
        if not programs:
            count_up.configure(state="disabled")
        return first, last, count_up

    def copy_enter_to_banks(self):
        """What the bank shown sends on entering and leaving it, the same in a range of banks."""
        if self.df_enter is None:
            return
        self.apply_bank_enter_changes()
        bank = clean(self.enter_bank_selector.get())
        sections = self._sections()
        win, body = self._dialog(
            "Copy the enter list to banks",
            f"What bank {bank} sends on entering and on leaving it replaces that of every bank from:")
        first, last, count_up = self._bank_range(body, bank, bulk_edit.enter_has_program(sections, bank))
        ctk.CTkLabel(
            body, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=440,
            text="Or let the pedal count: a Value on Use, Bank above a PC sends the bank's own number "
                 "(firmware 1.63).",
        ).grid(row=2, column=0, columnspan=3, sticky="w")

        def copy():
            try:
                done, targets = bulk_edit.copy_enter_to_banks(sections, bank, first.get(), last.get(),
                                                              bool(count_up.get()))
            except ValueError as e:
                messagebox.showerror("Copy to banks", f"The enter list was not copied: {e}.", parent=win)
                return
            win.destroy()
            self._apply_bulk(done)
            self.bulk_said = f"Enter list copied to banks {targets[0]}-{targets[-1]}" if len(targets) > 1 \
                else f"Enter list copied to bank {targets[0]}"

        self._dialog_buttons(win, "Copy", copy)
        win.first, win.last, win.count_up, win.ok = first, last, count_up, copy     # for the tests
        self.bulk_window = win

    def copy_to_banks(self):
        """The button being edited made the same in a range of banks."""
        if self.df_buttons is None or self.editing_button is None:
            messagebox.showinfo("Copy to banks", "Select the button to copy first.")
            return
        self.apply_button_changes(silent=True)
        row = self.df_buttons.loc[self.editing_button[0]]
        bank, btn = clean(row["Bank_Number"]), clean(row["Button_Identifier"]).upper()
        sections = self._sections()
        win, body = self._dialog(
            f"Copy button {btn} to banks",
            f"Button {btn} of bank {bank}, its label, LED mode and flags and its short, long and double "
            f"press lists, replaces button {btn} of every bank from:")
        programs = bulk_edit.has_program(sections, bank, btn)
        first, last, count_up = self._bank_range(body, bank, programs)
        ctk.CTkLabel(
            body, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=440,
            text=f"Each program goes up one a bank at a time, counted from bank {bank}: a PC 10 here "
                 f"sends PC 11 in bank {int(bank) + 1}." if programs else
                 "It sends no Program Change, so there is nothing to count up.",
        ).grid(row=2, column=0, columnspan=3, sticky="w")

        def copy():
            try:
                done, targets = bulk_edit.copy_to_banks(sections, bank, btn, first.get(), last.get(),
                                                        bool(count_up.get()))
            except ValueError as e:
                messagebox.showerror("Copy to banks", f"Button {btn} was not copied: {e}.", parent=win)
                return
            win.destroy()
            self._apply_bulk(done)
            self.bulk_said = f"Button {btn} copied to banks {targets[0]}-{targets[-1]}" if len(targets) > 1 \
                else f"Button {btn} copied to bank {targets[0]}"

        self._dialog_buttons(win, "Copy", copy)
        win.first, win.last, win.count_up, win.ok = first, last, count_up, copy     # for the tests
        self.bulk_window = win

    def replace_commands(self):
        """Every command of a type, channel and number changed to another, everywhere."""
        if self.df_buttons is None:
            return
        self.apply_button_changes(silent=True)
        sections = self._sections()
        win, body = self._dialog(
            "Replace Commands",
            "Every command that matches, in every bank and press, on entering a bank, in the global "
            "buttons, the power on list, the MIDI map's messages out and the expression pedals, is changed.")
        channels = [str(c) for c in range(1, 17)]
        ctk.CTkLabel(body, text="Find").grid(row=0, column=0, padx=(0, 8), pady=4, sticky="w")
        kind = ctk.CTkOptionMenu(body, values=["Any type"] + bulk_edit.KINDS[1:], width=110)
        kind.grid(row=0, column=1, pady=4)
        channel = ctk.CTkOptionMenu(body, values=["Any channel"] + channels, width=120)
        channel.grid(row=0, column=2, padx=8, pady=4)
        number = ctk.CTkEntry(body, width=70, placeholder_text="Any")
        number.grid(row=0, column=3, pady=4)
        ctk.CTkLabel(body, text="Change to").grid(row=1, column=0, padx=(0, 8), pady=4, sticky="w")
        new_channel = ctk.CTkOptionMenu(body, values=["Keep channel"] + channels, width=120)
        new_channel.grid(row=1, column=2, padx=8, pady=4)
        new_number = ctk.CTkEntry(body, width=70, placeholder_text="Keep")
        new_number.grid(row=1, column=3, pady=4)

        def numbered(value):
            on = value in bulk_edit.NUMBERED
            for e in (number, new_number):
                if not on:
                    e.delete(0, "end")
                e.configure(state="normal" if on else "disabled")
        kind.configure(command=numbered)
        numbered(kind.get())
        ctk.CTkLabel(
            win, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=440,
            text="To move a device to another channel: Any type, its channel, and the new channel. Its "
                 "output by channel moves too when nothing else uses either channel. An "
                 "empty channel in a command is channel 1. Undo takes it all back.",
        ).pack(padx=16, pady=(4, 0), anchor="w")

        def opt(text):
            text = text.strip()
            if not text:
                return None
            if not text.isdigit():
                raise ValueError(f"{text!r} is not a number")
            return int(text)

        def replace():
            try:
                done, changed, outputs = bulk_edit.replace_everywhere(
                    sections, "Any" if kind.get() == "Any type" else kind.get(),
                    None if channel.get() == "Any channel" else int(channel.get()), opt(number.get()),
                    None if new_channel.get() == "Keep channel" else int(new_channel.get()), opt(new_number.get()))
            except ValueError as e:
                messagebox.showerror("Replace Commands", f"Nothing was replaced: {e}.", parent=win)
                return
            if not changed:
                messagebox.showinfo("Replace Commands", "No command matches.", parent=win)
                return
            win.destroy()
            self._apply_bulk(done)
            self.bulk_said = f"{changed} command{'s' if changed != 1 else ''} changed"
            messagebox.showinfo("Replace Commands", self.bulk_said + "." + (f"\n\n{outputs}." if outputs else ""))

        self._dialog_buttons(win, "Replace", replace)
        win.kind, win.channel, win.number, win.new_channel, win.new_number, win.ok = (
            kind, channel, number, new_channel, new_number, replace)     # for the tests
        self.bulk_window = win

    def _show_file(self):
        if hasattr(self, "lbl_file"):
            if self.current_csv_path:
                name = os.path.basename(self.current_csv_path)
            elif self.loaded_name in MADE_HERE:
                name = f"{self.loaded_name}  (not saved to a file yet)"
            elif self.loaded_name:
                name = f"{self.loaded_name}  (comes with the tools: Save asks where to keep your copy)"
            else:
                name = "No configuration open"
            self.lbl_file.configure(text=name)

    def _pad_bank_exp(self, df):
        """One BankExpression_Settings row per bank, in order, blanks as ''."""
        rows = {clean(r.get("Bank_Number")): r for _, r in df.iterrows()}
        out = []
        for b in range(NUM_BANKS):
            r = rows.get(str(b))
            row = {"Bank_Number": str(b)}
            for col in BANK_EXP_COLUMNS[1:]:
                row[col] = clean(r.get(col)) if r is not None else ""
            out.append(row)
        return pd.DataFrame(out, columns=BANK_EXP_COLUMNS)

    def _pad_banks(self, df):
        """Ensure one Bank_Naming row per bank, in order, keeping the
        notes the web configurator's Stage view shows, when there are any."""
        rows = {clean(r["Bank_Number"]): r for _, r in df.iterrows()}
        notes = "Notes" in df.columns
        out = []
        for b in range(NUM_BANKS):
            r = rows.get(str(b))
            row = {
                "Bank_Number": str(b),
                "Bank_Name_Large": clean_name(r["Bank_Name_Large"]) if r is not None else "",
                "Bank_Info_Small": clean_name(r["Bank_Info_Small"]) if r is not None else "",
            }
            if notes:
                row["Notes"] = clean_name(r["Notes"]) if r is not None else ""
            out.append(row)
        return pd.DataFrame(out)

    def _pad_buttons(self, df, with_extras, long_label=False):
        """Ensure one row per bank/button, in order, keeping existing values."""
        rows = {
            (clean(r["Bank_Number"]), clean(r["Button_Identifier"]).upper()): r
            for _, r in df.iterrows()
        }
        columns = ["Bank_Number", "Button_Identifier"]
        if with_extras:
            columns += ["Label", "On_Label", "On_Label_Source"]
        if long_label:
            columns += ["Long_Label"]
        for slot in SLOTS:
            columns += [f"{slot}_{f}" for f in CMD_FIELDS]
        if with_extras:
            columns += ["Light_Mode", "Group", "Momentary_Hold", "Tempo_Flash", "Global",
                        "Reset_On_Bank", "Instant_Press", "Reload_When_Lit", "Off_After_Hold"]

        out = []
        for b in range(NUM_BANKS):
            for btn in BUTTON_IDS:
                src = rows.get((str(b), btn))
                row = {c: float("nan") for c in columns}
                row["Bank_Number"], row["Button_Identifier"] = str(b), btn
                if long_label:
                    row["Long_Label"] = ""
                if with_extras:
                    row["Label"] = ""
                    row["On_Label"] = ""
                    row["On_Label_Source"] = ""
                    row["Light_Mode"] = "Normal"
                    row["Group"] = ""
                    row["Momentary_Hold"] = ""
                    row["Tempo_Flash"] = ""
                    row["Global"] = ""
                    row["Reset_On_Bank"] = ""
                    row["Instant_Press"] = ""
                    row["Reload_When_Lit"] = ""
                    row["Off_After_Hold"] = ""
                if src is not None:
                    for c in columns:
                        if c in src.index and c not in ("Bank_Number", "Button_Identifier"):
                            row[c] = src[c]
                out.append(row)
        # object, or pandas makes a column no button uses float64 and then
        # refuses the first text typed into it
        return pd.DataFrame(out, columns=columns).astype(object)

    # --- Global tab ---------------------------------------------------------------
    def populate_global(self):
        for w in self.global_scroll.winfo_children():
            w.destroy()
        self.global_widgets = {}

        by_label = {str(r["Label"]): (idx, r["Value"]) for idx, r in self.df_global.iterrows()}
        for title, items in GLOBAL_GROUPS:
            present = [item for item in items if item[0] in by_label]
            if not present:
                continue
            card = ctk.CTkFrame(self.global_scroll, fg_color=CARD_RAISED, corner_radius=10)
            card.pack(fill="x", padx=8, pady=(4, 10))
            card.grid_columnconfigure(1, minsize=200)   # hints line up from card to card
            card.grid_columnconfigure(2, weight=1)
            ctk.CTkLabel(card, text=title, font=FONT_HEADING).grid(
                row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(12, 4))
            for i, (label, name, hint) in enumerate(present, start=1):
                idx, value = by_label[label]
                ctk.CTkLabel(card, text=name, font=FONT_BODY, anchor="w", width=200).grid(
                    row=i, column=0, sticky="w", padx=(16, 8), pady=4)
                w = self._global_widget(card, label, value)
                w.grid(row=i, column=1, sticky="w", padx=8, pady=4)
                detail = f"{hint}  \u00b7  {label}" if hint else label
                ctk.CTkLabel(card, text=detail, font=FONT_SMALL, text_color=MUTED, anchor="w").grid(
                    row=i, column=2, sticky="w", padx=(8, 16))
                self.global_widgets[idx] = w
            ctk.CTkFrame(card, height=8, fg_color="transparent").grid(row=len(present) + 1, column=0)
            if title == "Power":
                self._power_on_card()
        self._channel_ports_card()

    def _power_on_card(self):
        """The list sent once at power on (firmware 1.47), in the Global tab."""
        self.power_on_editors = []
        if self.df_power_on is None:
            return
        card = ctk.CTkFrame(self.global_scroll, fg_color=CARD_RAISED, corner_radius=10)
        card.pack(fill="x", padx=8, pady=(4, 10))
        ctk.CTkLabel(card, text="Power on list", font=FONT_HEADING).pack(anchor="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(card, text="Sent once when the pedal starts, after the wait set above, followed by what "
                     "Send again at power on asks for: a patch to load, a tuner to turn off, the gear set up "
                     "before the first song. Bank commands are skipped, and a Wait holds back only the rest of "
                     "this list. Not in safe mode. Needs firmware 1.47.  \u00b7  " + POWER_ON_SECTION,
                     font=FONT_SMALL, text_color=MUTED, anchor="w", wraplength=760,
                     justify="left").pack(anchor="w", padx=16, pady=(0, 6))
        self.power_on_table = ctk.CTkFrame(card, fg_color="transparent")
        self.power_on_table.pack(fill="x", padx=10, pady=(0, 10))
        self._fill_power_on()

    def _fill_power_on(self):
        """The power on list's editors, showing df_power_on as it is now."""
        for w in self.power_on_table.winfo_children():
            w.destroy()
        self.power_on_editors = []
        current = self.df_power_on.iloc[0]
        for slot in SLOTS:
            initial = {f: current.get(f"{slot}_{f}") for f in CMD_FIELDS}
            self.power_on_editors.append(SlotEditor(self.power_on_table, slot, initial))

    def apply_power_on_changes(self):
        if not self.power_on_editors or self.df_power_on is None:
            return
        row = self.df_power_on.index[0]
        for editor in self.power_on_editors:
            for field, val in editor.cells().items():
                self.df_power_on.at[row, f"{editor.slot}_{field}"] = val if val != "" else float("nan")

    def _channel_ports_card(self):
        """The output each channel goes to, in the Global tab."""
        ports = {}
        if self.df_channel_ports is not None:
            for _, r in self.df_channel_ports.iterrows():
                try:
                    ports[clean(r.get("Channel"))] = channelPorts.port_name(r.get("Port"))
                except ValueError:
                    pass
        card = ctk.CTkFrame(self.global_scroll, fg_color=CARD_RAISED, corner_radius=10)
        card.pack(fill="x", padx=8, pady=(4, 10))
        ctk.CTkLabel(card, text="Output by channel", font=FONT_HEADING).grid(
            row=0, column=0, columnspan=8, sticky="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(card, text="Where each channel's commands go when the configuration is written to the "
                     "pedal: every PC, CC, note, bend, pressure, CCInc and PCInc on that channel gets a Chan "
                     "above it with that output, unless it has a Chan of its own. Needs firmware 0.84.  \u00b7  "
                     + channelPorts.SECTION, font=FONT_SMALL, text_color=MUTED, anchor="w", wraplength=760,
                     justify="left").grid(row=1, column=0, columnspan=8, sticky="w", padx=16, pady=(0, 6))
        self.channel_port_widgets = {}
        for ch in range(1, 17):
            r, c = 2 + (ch - 1) // 4, (ch - 1) % 4
            ctk.CTkLabel(card, text=f"Channel {ch}", font=FONT_BODY, anchor="e", width=80).grid(
                row=r, column=2 * c, sticky="e", padx=(16 if c == 0 else 8, 4), pady=4)
            w = Option(card, channelPorts.PORTS, ports.get(str(ch), "Both"), width=80)
            w.grid(row=r, column=2 * c + 1, sticky="w", pady=4)
            self.channel_port_widgets[ch] = w
        ctk.CTkFrame(card, height=8, fg_color="transparent").grid(row=7, column=0)

    def apply_channel_ports_changes(self):
        if not self.channel_port_widgets:
            return
        rows = [{"Channel": str(ch), "Port": w.value()}
                for ch, w in sorted(self.channel_port_widgets.items()) if w.value() != "Both"]
        self.df_channel_ports = pd.DataFrame(rows, columns=channelPorts.COLUMNS)

    def _global_widget(self, parent, label, value):
        spec = GLOBAL_FIELDS.get(label, {"kind": "text", "max": 64})
        kind = spec["kind"]
        if kind == "choice":
            width = max(80, 10 * max(len(o) for o in spec["options"]) + 30)
            return Option(parent, spec["options"], value, width=width)
        if kind == "check":
            return Check(parent, text="", checked=is_yes(value))
        if kind == "int":
            return IntEntry(parent, spec["lo"], spec["hi"], value, width=70)
        return TextEntry(parent, spec["max"], value, width=180, display=spec.get("display", False))

    # --- Bank tab -------------------------------------------------------------------
    def populate_banks(self):
        for w in self.bank_scroll.winfo_children():
            w.destroy()
        self.bank_widgets = {}
        self.bank_exp_widgets = {}

        for col, text in enumerate(("", "BANK", "NAME \u00b7 4 LARGE", "INFO \u00b7 8 SMALL",
                                    "PEDAL 1 CC", "CHANNEL", "MIN", "MAX",
                                    "PEDAL 2 CC", "CHANNEL", "MIN", "MAX")):
            ctk.CTkLabel(self.bank_scroll, text=text, font=FONT_SECTION, text_color=MUTED).grid(
                row=0, column=col, padx=(10, 16), pady=(8, 6), sticky="w")

        for row, (idx, r) in enumerate(self.df_banks.iterrows(), start=1):
            arrows = ctk.CTkFrame(self.bank_scroll, fg_color="transparent")
            arrows.grid(row=row, column=0, padx=(5, 0), pady=2)
            bank = row - 1
            for text, step in (("\u2191", -1), ("\u2193", 1)):
                to = bank + step
                ctk.CTkButton(arrows, text=text, width=26, height=26, fg_color=FIELD,
                              hover_color=FIELD_HOVER, state="normal" if 0 <= to < NUM_BANKS else "disabled",
                              command=lambda b=bank, t=to: self.move_bank(b, t)).pack(side="left", padx=1)
            ctk.CTkLabel(self.bank_scroll, text=clean(r["Bank_Number"])).grid(
                row=row, column=1, padx=5, pady=2
            )
            large = TextEntry(self.bank_scroll, 4, r["Bank_Name_Large"], width=100, display=True)
            large.grid(row=row, column=2, padx=5, pady=2)
            small = TextEntry(self.bank_scroll, 8, r["Bank_Info_Small"], width=150, display=True)
            small.grid(row=row, column=3, padx=5, pady=2)
            self.bank_widgets[idx] = (large, small)

            # Where the expression pedals send in this bank
            if self.df_bank_exp is not None and row - 1 < len(self.df_bank_exp):
                e = self.df_bank_exp.iloc[row - 1]
                widgets = {}
                for col, field in enumerate(BANK_EXP_COLUMNS[1:], start=4):
                    kind = field.split("_")[1]
                    if kind == "CC":
                        w = Combo(self.bank_scroll, ["Default", "Off", "Speed", "Tempo", "Wheel", "Arrows"], clean(e.get(field)) or "Default", width=100)
                    elif kind == "Channel":
                        w = Option(self.bank_scroll, ["Default"] + CHANNELS, clean(e.get(field)) or "Default", width=100)
                    else:  # output range, empty keeps the pedal's own
                        w = IntEntry(self.bank_scroll, 0, 284, e.get(field), width=50)  # BPM on Tempo
                    w.grid(row=row, column=col, padx=(16 if kind == "CC" else 5, 5), pady=2)
                    widgets[field] = w
                self.bank_exp_widgets[self.df_bank_exp.index[row - 1]] = widgets

    # --- Button tab -------------------------------------------------------------
    def on_bank_change(self, bank_val):
        self.apply_button_changes(silent=True)
        self._draw_tiles(bank_val)

    def _draw_tiles(self, bank_val=None):
        """The bank's eight tiles, as the configuration holds them now."""
        if self.df_buttons is None:
            return
        bank_val = self.bank_selector.get() if bank_val is None else bank_val
        for w in self.button_matrix.winfo_children():
            w.destroy()
        self.button_widgets = {}

        rows = self.df_buttons[
            self.df_buttons["Bank_Number"].map(clean) == clean(bank_val)
        ]
        for idx, row_data in rows.iterrows():
            btn_id = clean(row_data["Button_Identifier"]).upper()
            if btn_id not in BUTTON_IDS:
                continue
            pos = BUTTON_IDS.index(btn_id)
            label = clean_name(row_data.get("Label"))
            b = PedalTile(self.button_matrix, btn_id, label, tile_summary(row_data), kind_of(row_data.get("A_CommandType")),
                          command=lambda rid=idx, bid=btn_id: self.load_button_commands(rid, bid))
            b.grid(row=pos // 4, column=pos % 4, padx=(0, 8), pady=(0, 8))
            self.button_widgets[btn_id] = b

        # Keep the highlight when the button being edited belongs to this bank
        editing = None
        if self.editing_button is not None and self.editing_row in rows.index:
            editing = self.editing_button[1]
        self._highlight_button(editing)

    def _highlight_button(self, btn_id):
        for bid, b in self.button_widgets.items():
            b.set_chosen(bid == btn_id)

    # --- Copy and paste a whole bank -------------------------------------------------
    def copy_bank(self):
        if self.df_buttons is None:
            return
        # Take whatever is still in the editors along with it
        self.apply_button_changes(silent=True)
        self.apply_bank_enter_changes()
        self.apply_bank_changes()
        bank = self.bank_selector.get()
        self.bank_clipboard = bank_clipboard.copy_bank(
            self.df_buttons, self.df_long, self.df_enter, bank, df_double=self.df_double,
            df_bank_exp=self.df_bank_exp)
        self.paste_bank_button.configure(state="normal", text=f"Paste bank {clean(bank)} here",
                                         fg_color=ACCENT, text_color=ON_ACCENT, hover_color=ACCENT_HOVER)

    def paste_bank(self):
        if not self.bank_clipboard or self.df_buttons is None:
            return
        target = clean(self.bank_selector.get())
        source = self.bank_clipboard["bank"]
        if target == source:
            return
        if not messagebox.askyesno(
            "Paste bank",
            f"Replace everything in bank {target} with bank {source}?\n\n"
            "Labels, LED modes, short, long and double press commands, the commands sent on "
            "entering the bank and its expression pedal settings are all replaced. The bank name is kept.",
        ):
            return
        self.apply_button_changes(silent=True)
        self.apply_bank_enter_changes()
        self.df_buttons, self.df_long, self.df_enter = bank_clipboard.paste_bank(
            self.df_buttons, self.df_long, self.df_enter, self.bank_clipboard, target
        )
        self.df_double = bank_clipboard.paste_double(self.df_double, self.bank_clipboard, target)
        self.apply_bank_changes()
        self.df_bank_exp = bank_clipboard.paste_bank_expression(self.df_bank_exp, self.bank_clipboard, target)
        self.populate_banks()
        self._drop_editors()
        self.on_bank_change(target)
        if self.enter_bank_selector.get():
            self._on_enter_bank_change(self.enter_bank_selector.get())

    # --- A bank as a song file, lib/songFile.py ------------------------------------
    def _sections(self):
        """The configuration as edited, as read_config_csv gives it."""
        self._collect()
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            self._write_csv(tmp)
            return read_config_csv(tmp)
        finally:
            os.remove(tmp)

    def save_song(self, path=None):
        if self.df_buttons is None:
            return
        bank = clean(self.bank_selector.get())
        sections = self._sections()
        try:
            text = song_file.save_song(sections, bank)
        except ValueError as e:
            messagebox.showerror("Save song", f"Bank {bank} cannot be saved as a song.\n\n{e}")
            return
        path = path or filedialog.asksaveasfilename(
            title=f"Save bank {bank} as a song", defaultextension=".csv",
            initialfile=song_file.file_name(sections, bank), filetypes=[("Song files", "*.song.csv"), ("CSV Files", "*.csv")])
        if not path:
            return
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def load_song(self, path=None, ask=True):
        if self.df_buttons is None:
            return
        bank = clean(self.bank_selector.get())
        path = path or filedialog.askopenfilename(
            title=f"Load a song into bank {bank}", filetypes=[("Song files", "*.song.csv"), ("CSV Files", "*.csv")])
        if not path:
            return
        try:
            loaded, notes = song_file.load_song(self._sections(), read_config_csv(path), bank)
        except (OSError, ValueError, KeyError) as e:
            messagebox.showerror("Load song", f"{os.path.basename(path)} does not go into bank {bank}: {e}.")
            return
        said = "".join(f"\n• {n[0].upper()}{n[1:]}." for n in notes)
        if ask and not messagebox.askyesno(
                "Load song", f"Replace everything in bank {bank}, its name included, with {os.path.basename(path)}?"
                + (f"\n{said}" if said else "")):
            return
        chosen = dict(DeviceContext.chosen)
        self._load(loaded)
        DeviceContext.chosen.update(chosen)
        DeviceContext.update(loaded)
        self.bank_selector.set(bank)
        self.on_bank_change(bank)
        self._show_file()

    # --- A configuration for the devices on a board ----------------------------------
    def start_empty(self):
        """Every bank and button blank, for a device with no template."""
        if not self._may_discard("Start Empty"):
            return
        self._load(blank_sections())
        self.current_csv_path = None
        self.loaded_name = NEW_NAME
        self._show_file()
        self.saved_text = self._config_text()
        self.undo.reset(self.saved_text)
        self._show_undo()

    def rig_wizard(self):
        """Up to four devices, each on its channel, made into a configuration
        from their templates (lib/rigWizard.py)."""
        if not self._may_discard("Your Rig"):
            return
        names = rig_wizard.templates(TEMPLATES_DIR)
        by_title = {rig_wizard.title(n): n for n in names}
        titles = sorted(by_title, key=str.lower)
        win = ctk.CTkToplevel(self)
        win.title("Your Rig")
        win.transient(self)
        ctk.CTkLabel(
            win, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=480,
            text="The main device first, then up to three more, each on the MIDI channel it is set to. The "
                 "main device's template makes the configuration; each of the others brings its footswitches "
                 "or looper in a bank of its own. Everything goes out of both USB and DIN, so each device "
                 "needs a channel of its own.",
        ).pack(padx=16, pady=(14, 8), anchor="w")
        grid = ctk.CTkFrame(win, fg_color="transparent")
        grid.pack(padx=16, pady=4, fill="x")
        rows = []
        for i in range(rig_wizard.MAX_DEVICES):
            ctk.CTkLabel(grid, text="Main device" if i == 0 else f"Device {i + 1}", font=FONT_BODY).grid(
                row=i, column=0, padx=(0, 8), pady=3, sticky="w")
            device = ctk.CTkOptionMenu(grid, values=titles if i == 0 else ["\u2014"] + titles, width=170)
            device.set(titles[0] if i == 0 else "\u2014")
            device.grid(row=i, column=1, pady=3)
            channel = ctk.CTkOptionMenu(grid, values=[str(c) for c in range(1, 17)], width=64)
            channel.set(str(i + 1))
            channel.grid(row=i, column=2, padx=8, pady=3)
            follow = ctk.CTkCheckBox(grid, text="changes preset with the banks", font=FONT_SMALL) if i else None
            if follow:
                follow.select()
                follow.grid(row=i, column=3, pady=3, sticky="w")
            rows.append((device, channel, follow))

        def make():
            parts = [{"template": by_title[d.get()], "sections": rig_wizard.load_template(by_title[d.get()], TEMPLATES_DIR),
                      "channel": c.get(), "follow": bool(f and f.get())}
                     for d, c, f in rows if d.get() in by_title]
            try:
                sections, notes = rig_wizard.build_rig(parts)
            except (OSError, ValueError, KeyError) as e:
                messagebox.showerror("Your Rig", str(e), parent=win)
                return
            win.destroy()
            self.make_rig(sections, notes, parts)

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(padx=16, pady=(8, 14), fill="x")
        ctk.CTkButton(buttons, text="Make it", width=100, command=make).pack(side="right")
        ctk.CTkButton(buttons, text="Cancel", width=100, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=win.destroy).pack(side="left")
        win.grab_set()
        win.rows, win.make = rows, make     # for the tests
        self.rig_window = win

    def make_rig(self, sections, notes, parts, show=True):
        """Open what the rig wizard made, and say what to set on the devices."""
        self._load(sections)
        self.current_csv_path = None
        one = len(parts) == 1 and str(parts[0]["channel"]) == "1"
        self.loaded_name = f"{parts[0]['template']}.csv" if one else RIG_NAME
        self._show_file()
        # A template as it comes is saved; a rig made of it is new
        self.saved_text = self._config_text() if one else ""
        self.undo.reset(self._config_text())
        self._show_undo()
        if show:
            messagebox.showinfo("Your Rig", "Set up on the devices:\n"
                                + "".join(f"\n\u2022 {n[0].upper()}{n[1:]}." for n in notes))

    def _drop_editors(self):
        """Forget the open editors, whose rows were just replaced or renumbered.

        Called before refreshing, or they would write the old values back.
        """
        self.editing_row = None
        self.editing_button = None
        self.slot_editors = []
        self.held_editors = []
        for w in self.cmd_editor.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.cmd_editor, text="Select a button to edit", font=FONT_HEADING, text_color=MUTED).pack(pady=10)
        self.enter_editors = []
        self.bank_switch_editors = []

    # --- Move a bank to another place ------------------------------------------------
    def move_bank_to(self):
        self.move_bank(int(self.move_from.get()), int(self.move_to.get()))

    def move_bank(self, src, dst):
        if self.df_buttons is None or src == dst:
            return
        self._collect()
        frames = {
            "global": self.df_global, "banks": self.df_banks, "buttons": self.df_buttons,
            "long": self.df_long, "double": self.df_double, "enter": self.df_enter,
            "bank_switch": self.df_bank_switch, "power_on": self.df_power_on, "setlist": self.df_setlist,
            "bank_exp": self.df_bank_exp, "combos": self.df_combos, "midi_map": self.df_midi_map,
        }
        moved = bank_reorder.move_bank(frames, src, dst)
        self.df_midi_map = moved.get("midi_map")
        power_on_changed = not moved["power_on"].equals(self.df_power_on)
        self.df_power_on = moved["power_on"]
        if power_on_changed:                # or its editors would write the old banks back
            self._fill_power_on()
        (self.df_global, self.df_banks, self.df_buttons, self.df_long, self.df_double, self.df_enter,
         self.df_bank_switch, self.df_setlist, self.df_bank_exp, self.df_combos) = (
            moved["global"], moved["banks"], moved["buttons"], moved["long"], moved["double"],
            moved["enter"], moved["bank_switch"], moved["setlist"], moved["bank_exp"], moved["combos"])
        mapping = bank_reorder.move_map(src, dst)
        # A copied bank or button keeps pointing at where it was copied from
        if self.bank_clipboard:
            self.bank_clipboard = None
            self.paste_bank_button.configure(state="disabled", text="Paste bank",
                                             fg_color=FIELD, hover_color=FIELD_HOVER)
        if self.button_clipboard:
            self.button_clipboard = None
            self.paste_button_button.configure(state="disabled", text="Paste button",
                                               fg_color=FIELD, hover_color=FIELD_HOVER)
        self._drop_editors()
        self._refresh_after_move()
        self.populate_midi_map()
        shown = str(mapping[int(clean(self.bank_selector.get()) or 0)])
        self.bank_selector.set(shown)
        self.on_bank_change(shown)
        enter = str(mapping[int(clean(self.enter_bank_selector.get()) or 0)])
        self.enter_bank_selector.set(enter)
        self._on_enter_bank_change(enter)
        self.bank_switch_row = None
        self._on_bank_switch_change(self.bank_switch_selector.get())
        self.move_from.set(str(dst))
        self.move_to.set(str(dst))

    def _refresh_after_move(self):
        """Show the moved frames in the widgets already there.

        Rebuilding the Banks tab takes seconds, and a move changes values only.
        """
        def put(w, value):
            value = clean_name(value) if isinstance(w, TextEntry) else clean(value)
            if isinstance(w, ctk.CTkOptionMenu):
                values = w.cget("values")
                w.set(value if value in values else values[0])
            elif isinstance(w, ctk.CTkComboBox):
                w.set(value)
            else:
                w.delete(0, "end")
                if value:
                    w.insert(0, value)

        for idx, (large, small) in self.bank_widgets.items():
            put(large, self.df_banks.at[idx, "Bank_Name_Large"])
            put(small, self.df_banks.at[idx, "Bank_Info_Small"])
        for idx, widgets in self.bank_exp_widgets.items():
            for field, w in widgets.items():
                value = clean(self.df_bank_exp.at[idx, field])
                if isinstance(w, ctk.CTkComboBox) and not value:
                    value = "Default"
                elif isinstance(w, ctk.CTkOptionMenu) and not value:
                    value = "Default"
                put(w, value)
        for idx, w in self.global_widgets.items():
            if clean(self.df_global.at[idx, "Label"]) in ("Global_Bank", "Clock_Off_Banks"):
                put(w, self.df_global.at[idx, "Value"])

        # The bank names in the choices moved with the banks
        choices = self._bank_choices()
        try:
            self.setlist_lists = setlists(self.df_setlist)
        except ValueError:
            pass
        if self.setlist_widgets:
            self._show_setlist()
        banks = choices[1:]
        rows = [r for _, r in self.df_combos.iterrows() if clean(r.get("Switches"))] if self.df_combos is not None else []
        for i, widgets in enumerate(self.combo_widgets):
            widgets["scope"].configure(values=["All banks"] + banks)
            widgets["bank"].configure(values=banks)
            if i >= len(rows):
                continue
            scope = clean(rows[i].get("Bank"))
            try:
                put(widgets["scope"], banks[int(float(scope))] if scope and scope.upper() != "ALL" else "All banks")
                put(widgets["bank"], banks[int(float(clean(rows[i].get("Run_Bank"))))])
            except (ValueError, IndexError):
                pass

    # --- Copy and paste one button ------------------------------------------------
    def copy_button(self):
        if self.df_buttons is None or self.editing_button is None:
            messagebox.showinfo("Copy button", "Select the button to copy first.")
            return
        self.apply_button_changes(silent=True)
        row = self.df_buttons.loc[self.editing_button[0]]
        bank, btn = clean(row["Bank_Number"]), clean(row["Button_Identifier"]).upper()
        self.button_clipboard = bank_reorder.copy_button(self.df_buttons, self.df_long, self.df_double, bank, btn)
        self.paste_button_button.configure(state="normal", text=f"Paste button {bank}/{btn} here",
                                           fg_color=ACCENT, text_color=ON_ACCENT, hover_color=ACCENT_HOVER)

    def paste_button(self):
        if not self.button_clipboard or self.df_buttons is None:
            return
        if self.editing_button is None:
            messagebox.showinfo("Paste button", "Select the button to paste over first.")
            return
        self.apply_button_changes(silent=True)
        row = self.df_buttons.loc[self.editing_button[0]]
        bank, btn = clean(row["Bank_Number"]), clean(row["Button_Identifier"]).upper()
        clip = self.button_clipboard
        if (clip["bank"], clip["button"]) == (bank, btn):
            return
        if not messagebox.askyesno(
            "Paste button",
            f"Replace button {btn} of bank {bank} with button {clip['button']} of bank {clip['bank']}?\n\n"
            "Its label, LED mode, flags and its short, long and double press commands are all replaced.",
        ):
            return
        self.df_buttons, self.df_long, self.df_double = bank_reorder.paste_button(
            self.df_buttons, self.df_long, self.df_double, clip, bank, btn)
        self._drop_editors()
        self.on_bank_change(bank)
        for idx, r in self.df_buttons.iterrows():
            if clean(r["Bank_Number"]) == bank and clean(r["Button_Identifier"]).upper() == btn:
                self.load_button_commands(idx, btn)
                break

    def _long_row_index(self, row_index):
        """Index in df_long of the button at df_buttons row_index (created if missing)."""
        return self._press_row_index("df_long", row_index)

    def _double_row_index(self, row_index):
        """Index in df_double of the button at df_buttons row_index (created if missing)."""
        return self._press_row_index("df_double", row_index)

    def _press_row_found(self, attr, row_index):
        """Index in df_long or df_double of the button at df_buttons row_index, or None."""
        frame = getattr(self, attr)
        short = self.df_buttons.loc[row_index]
        bank, btn = clean(short["Bank_Number"]), clean(short["Button_Identifier"]).upper()
        match = frame[
            (frame["Bank_Number"].map(clean) == bank)
            & (frame["Button_Identifier"].map(clean).str.upper() == btn)
        ]
        return match.index[0] if len(match) else None

    def _press_row_index(self, attr, row_index):
        found = self._press_row_found(attr, row_index)
        if found is not None:
            return found
        frame = getattr(self, attr)
        short = self.df_buttons.loc[row_index]
        bank, btn = clean(short["Bank_Number"]), clean(short["Button_Identifier"]).upper()
        new_row = {c: float("nan") for c in frame.columns}
        new_row["Bank_Number"], new_row["Button_Identifier"] = bank, btn
        frame = pd.concat([frame, pd.DataFrame([new_row])], ignore_index=True)
        setattr(self, attr, frame)
        return frame.index[-1]

    def _set_press_mode(self, mode):
        if self.editing_button is None:
            return
        self.apply_button_changes(silent=True)
        self.slot_editors = []  # already applied; don't apply them again under the new mode
        self.held_editors = []
        self.press_mode = mode
        self.load_button_commands(*self.editing_button)

    def _command_sections(self) -> dict:
        """The frames holding command lists, for the device names."""
        return {"Global_Settings": self.df_global, "Button_Settings": self.df_buttons,
                "LongPress_Settings": self.df_long, "DoublePress_Settings": self.df_double,
                "BankEnter_Settings": self.df_enter, "BankSwitch_Settings": self.df_bank_switch,
                POWER_ON_SECTION: self.df_power_on}

    def load_button_commands(self, row_index, btn_id):
        self.apply_button_changes(silent=True)
        DeviceContext.update(self._command_sections())

        for w in self.cmd_editor.winfo_children():
            w.destroy()
        self.slot_editors = []
        self.editing_row = row_index
        self.editing_button = (row_index, btn_id)
        self._highlight_button(clean(btn_id).upper())
        self.label_entry = None
        self.on_label_entry = None
        self.on_label_source = None
        self.light_mode = None
        self.group = None
        self.momentary_hold = None
        self.off_after_hold = None
        self.tempo_flash = None
        self.button_global = None
        self.reset_on_bank = None
        self.instant_press = None
        self.reload_when_lit = None
        self.held_editors = []
        self.long_label_entry = None
        twice = self.press_mode == "Double press"
        current = self.df_buttons.loc[row_index]
        long_idx = self._press_row_found("df_long", row_index)
        held = self.df_long.loc[long_idx] if long_idx is not None else {}
        double_idx = self._press_row_found("df_double", row_index) if twice else None
        pressed = (self.df_double.loc[double_idx] if double_idx is not None else {}) if twice else current

        def check(parent, col, text, pad=12):
            box = Check(parent, text=text, checked=is_yes(current.get(col)))
            box.pack(side="left", padx=(pad, 0))
            return box

        def says_box():
            """What a list does, in a sentence, said again as it changes."""
            box = ctk.CTkFrame(self.cmd_editor, fg_color=ACCENT_SOFT, corner_radius=6)
            box.pack(anchor="w", fill="x", padx=10, pady=(0, 8))
            ctk.CTkFrame(box, width=3, height=10, corner_radius=0, fg_color=ACCENT).pack(side="left", fill="y")
            label = ctk.CTkLabel(box, text="", font=FONT_BODY, justify="left", anchor="w", wraplength=860)
            label.pack(side="left", padx=12, pady=8, fill="x")
            return box, label

        def part(title):
            """One of the editor's three parts (#208), read top to bottom."""
            ctk.CTkFrame(self.cmd_editor, height=1, fg_color=CARD_EDGE).pack(fill="x", padx=10, pady=(10, 8))
            ctk.CTkLabel(self.cmd_editor, text=title, font=BOLD).pack(anchor="w", padx=10, pady=(0, 6))

        shown = clean_name(current.get("Label"))
        heading = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        heading.pack(anchor="w", padx=10, pady=(6, 4))
        self._editor_heading = heading
        ctk.CTkLabel(heading, text=f"Bank {self.bank_selector.get()}, button {btn_id}", font=FONT_HEADING).pack(side="left")
        if shown:
            ctk.CTkLabel(heading, text=shown, font=FONT_HEADING, text_color=MUTED).pack(side="left", padx=(10, 0))
        self.button_global = check(heading, "Global", "Global", pad=20)

        # When pressed: once, or twice within Double_Press_ms
        part("When pressed")
        mode_frame = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        mode_frame.pack(anchor="w", padx=10, pady=(0, 8))
        self.mode_switch = ctk.CTkSegmentedButton(
            mode_frame, values=["Once", "Twice"],
            command=lambda v: self._set_press_mode("Double press" if v == "Twice" else "Short press"),
        )
        self.mode_switch.set("Twice" if twice else "Once")
        self.mode_switch.pack(side="left")
        if not twice:
            self.instant_press = check(mode_frame, "Instant_Press", "Press at once", pad=16)
        ctk.CTkLabel(
            mode_frame,
            text=("sent in order A to J on two presses within Double_Press_ms; a single press then waits that long"
                  if twice else "sent in order A to J when the button is pressed"),
            text_color=MUTED,
        ).pack(side="left", padx=12)
        self._says_box, self.says_label = says_box()
        table = ctk.CTkFrame(self.cmd_editor)
        table.pack(fill="x", padx=10, pady=(0, 5))
        for slot in SLOTS:
            initial = {f: pressed.get(f"{slot}_{f}") for f in CMD_FIELDS}
            self.slot_editors.append(SlotEditor(table, slot, initial, COMMAND_TYPES if twice else SHORT_COMMAND_TYPES))

        # When held: past Long_Press_ms
        part("When held")
        self._held_says_box, self.held_says_label = says_box()
        hold_frame = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        hold_frame.pack(anchor="w", padx=10, pady=(0, 8))
        self.momentary_hold = check(hold_frame, "Momentary_Hold", "Momentary when held", pad=0)
        self.off_after_hold = check(hold_frame, "Off_After_Hold", "Send Off only after a hold")
        ctk.CTkLabel(hold_frame, text="the list below is sent in order A to J when held past Long_Press_ms",
                     text_color=MUTED).pack(side="left", padx=12)
        table = ctk.CTkFrame(self.cmd_editor)
        table.pack(fill="x", padx=10, pady=(0, 5))
        for slot in SLOTS:
            initial = {f: held.get(f"{slot}_{f}") for f in CMD_FIELDS}
            self.held_editors.append(SlotEditor(table, slot, initial, COMMAND_TYPES))

        # Light and label: how the button shows on the pedal
        part("Light and label")
        light_frame = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        light_frame.pack(anchor="w", padx=10, pady=(0, 8))
        ctk.CTkLabel(light_frame, text="Label:", font=BOLD).pack(side="left")
        self.label_entry = TextEntry(light_frame, 4, current.get("Label"), width=70, display=True)
        self.label_entry.pack(side="left", padx=(8, 20))
        ctk.CTkLabel(light_frame, text="When on:", font=BOLD).pack(side="left")
        self.on_label_entry = TextEntry(light_frame, 4, current.get("On_Label"), width=70, display=True)
        self.on_label_entry.pack(side="left", padx=(8, 20))
        ctk.CTkLabel(light_frame, text="Label source:", font=BOLD).pack(side="left")
        self.on_label_source = Option(light_frame, LABEL_SOURCES, current.get("On_Label_Source"), width=155)
        self.on_label_source.pack(side="left", padx=(8, 20))
        ctk.CTkLabel(light_frame, text="While held:", font=BOLD).pack(side="left")
        self.long_label_entry = TextEntry(light_frame, 4, held.get("Long_Label"), width=70, display=True)
        self.long_label_entry.pack(side="left", padx=(8, 20))
        light_frame = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        light_frame.pack(anchor="w", padx=10, pady=(0, 8))
        ctk.CTkLabel(light_frame, text="LED light mode:", font=BOLD).pack(side="left")
        self.light_mode = Option(light_frame, LED_MODES, current.get("Light_Mode"), width=110)
        self.light_mode.pack(side="left", padx=8)
        ctk.CTkLabel(light_frame, text="Exclusive group:", font=BOLD).pack(side="left", padx=(12, 0))
        group = clean(current.get("Group"))
        group = str(int(float(group))) if group not in ("", "0") else "None"
        self.group = Option(light_frame, BUTTON_GROUPS, group, width=80)
        self.group.pack(side="left", padx=8)
        flags_frame = ctk.CTkFrame(self.cmd_editor, fg_color="transparent")
        flags_frame.pack(anchor="w", padx=10, pady=(0, 8))
        self.tempo_flash = check(flags_frame, "Tempo_Flash", "Flash at the tempo", pad=0)
        self.reload_when_lit = check(flags_frame, "Reload_When_Lit", "Reload when lit")
        self.reset_on_bank = check(flags_frame, "Reset_On_Bank", "Reset on bank change")
        # The options' details behind one ?: a paragraph each would push the
        # command slots out of sight
        Help(
            self.cmd_editor,
            "What the options do: Global, Press at once, Momentary when held, While held, Exclusive "
            "group, Flash at the tempo and Reset on bank change.",
            "\n\n".join((
                "Global: this button takes everything from the same button of the bank set aside for "
                "them in Global settings. Its three command lists, its label, its light and its on "
                "and off state come from there, so the tuner or the tap is written once and is the "
                "same wherever you are. Whatever is written on this button in this bank is left alone "
                "and unused; the bank set aside is where it is edited.",
                "Press at once: the list goes out as the button goes down, without waiting to see "
                "whether it is held or pressed twice; those lists still go out after it.",
                "Momentary when held: a tap latches the button, holding it past Long_Press_ms makes "
                "it momentary. Held, it goes back to where it was when you let go: on only while "
                "held, or off only while held if it was on. For toggle buttons without a list when "
                "held (which would take the hold) and without Cycle commands. Send Off only after a "
                "hold applies independently to non-toggle CCs in the list when pressed. A tap sends On "
                "once. Holding for Long_Press_ms adds Off on release.",
                "While held: the label shown in place of the button's own while a Bank command set to "
                "Reveal is held.",
                "Exclusive group: switching this button on switches off the others of its group in "
                "this bank. They are pressed for you, so they send their off commands and their LEDs "
                "go out, like the radio buttons of an amp's channels. Pressing the lit one switches "
                "it off as usual, or, with Reload when lit, sends its commands again and stays on: "
                "the preset comes back as stored. Only buttons with a toggle command take part.",
                "Flash at the tempo: this button's LED blinks on every beat, as a Tap button's does. "
                "The beat is the host's clock while it is followed, the pedal's clock while it runs, "
                "and otherwise the tempo running freely from the last tap. The flash sits on top of "
                "the LED, which goes on showing whatever it shows.",
                "Reset on bank change: this button goes back to off when you leave its bank. Without "
                "it a button is still on when you come back, as you left it: mark the boost and leave "
                "the noise gate unmarked, and only the boost starts off again. Its long and double "
                "press toggles go back off too, and a cycle button starts again from its first state. "
                "Nothing is sent: the bank you go to sets up your rig.",
            )),
            wraplength=720,
        ).pack(anchor="w", padx=10, pady=(0, 8))

        self._says_context = (self._words_devices(), self._global_value("Global_Channel"),
                              self._preset_names(), self._bank_titles())
        self._say_button()

        if not twice:
            Help(
                self.cmd_editor,
                "Cycle: one button, several states.",
                "Each Cycle command starts a new state: the commands above the first one are "
                "state 1, those below it state 2, and so on. Every press sends the next state, "
                "back to the first after the last, and the display shows the label of the state "
                "just sent (the button's own label for state 1, or for a Cycle left without one). "
                "Needs firmware 0.38.",
                wraplength=720,
            ).pack(anchor="w", padx=10, pady=(0, 4))

        Help(
            self.cmd_editor,
            "What Learn, Dur, Bend, BankSel and Hold mean.",
            "Learn = press it, then move a knob or press a button on a device the computer hears: "
            "the first PC, CC, Note or Pitch Bend that arrives sets the command's type, channel and "
            "number (and its value, if it had none). Press Stop, or wait 15 s, to give up.\n"
            "Dur = duration in 10 ms steps (0-127). Bend = -8192..8191. BankSel = MIDI Bank Select "
            "sent before a PC (0..16383). Hold = the key (or media key) stays pressed until the next press.",
            wraplength=720,
        ).pack(anchor="w", padx=10)

        ctk.CTkButton(
            self.cmd_editor,
            text="Apply Changes to Memory",
            command=self.apply_button_changes,
            fg_color=SUCCESS, text_color=ON_ACCENT,
            hover_color=SUCCESS_HOVER,
        ).pack(anchor="w", padx=10, pady=12)

    def apply_button_changes(self, silent=False):
        """Copy the editor widgets back into df_buttons."""
        if self.editing_row is None or not self.slot_editors:
            return
        idx = self.editing_row

        def write_list(attr, editors, extra=None):
            """An optional list (#208): its row made only once it holds something."""
            values = {f"{e.slot}_{field}": val for e in editors for field, val in e.cells().items()}
            values.update(extra or {})
            row = self._press_row_found(attr, idx)
            if row is None:
                if not any(clean(v) for k, v in values.items() if k.endswith("CommandType") or k == "Long_Label"):
                    return
                row = self._press_row_index(attr, idx)
            df = getattr(self, attr)
            for col, val in values.items():
                df.at[row, col] = val if val != "" else float("nan")

        if self.press_mode == "Double press":
            write_list("df_double", self.slot_editors)
        else:
            for editor in self.slot_editors:
                for field, val in editor.cells().items():
                    self.df_buttons.at[idx, f"{editor.slot}_{field}"] = val if val != "" else float("nan")
        if self.held_editors:
            label = self.long_label_entry.value().strip() if self.long_label_entry is not None else ""
            write_list("df_long", self.held_editors, {"Long_Label": label})
        if self.light_mode is not None:
            self.df_buttons.at[idx, "Light_Mode"] = self.light_mode.value()
        if self.group is not None:
            g = self.group.value()
            self.df_buttons.at[idx, "Group"] = "" if g == "None" else g
        for col, widget in (("Momentary_Hold", self.momentary_hold), ("Off_After_Hold", self.off_after_hold),
                            ("Tempo_Flash", self.tempo_flash), ("Global", self.button_global),
                            ("Reset_On_Bank", self.reset_on_bank), ("Instant_Press", self.instant_press),
                            ("Reload_When_Lit", self.reload_when_lit)):
            if widget is not None:
                self.df_buttons.at[idx, col] = "Y" if widget.value() == "Y" else ""
        if self.label_entry is not None:
            self.df_buttons.at[idx, "Label"] = self.label_entry.value().strip()
        if self.on_label_entry is not None:
            self.df_buttons.at[idx, "On_Label"] = self.on_label_entry.value().strip()
            source = self.on_label_source.value()
            # Preserve both spellings of the default when just viewing a device dump or an old CSV.
            current = clean(self.df_buttons.at[idx, "On_Label_Source"]) or LABEL_SOURCES[0]
            if source != current:
                self.df_buttons.at[idx, "On_Label_Source"] = "" if source == LABEL_SOURCES[0] else source

        if not silent:
            self._draw_tiles()
            messagebox.showinfo(
                "Info", "Changes applied to memory (don't forget to Save!)"
            )

    # --- Expression tab -----------------------------------------------------------
    def _setup_expression_tab(self):
        tab = self.tabview.tab("Expression")
        # Scrolls: two pedals' worth of settings is taller than a 768-line screen (#206)
        self.exp_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.exp_frame.pack(fill="both", expand=True, padx=10, pady=10)

    def populate_expression(self):
        for w in self.exp_frame.winfo_children():
            w.destroy()
        self.exp_widgets = {}
        self.calibrating = {}

        Help(
            self.exp_frame,
            "To calibrate: connect, press Calibrate, sweep the pedal from heel to toe and back a "
            "couple of times, then press Done.",
        ).pack(anchor="w", pady=(0, 6))

        top = ctk.CTkFrame(self.exp_frame, fg_color="transparent")
        top.pack(anchor="w", pady=(0, 8))
        self.btn_live = ctk.CTkButton(top, text="Connect live view", width=150, command=self._live_toggle)
        self.btn_live.pack(side="left")
        self.lbl_live = ctk.CTkLabel(top, text="not connected", text_color=MUTED)
        self.lbl_live.pack(side="left", padx=10)

        for i, r in self.df_exp.iterrows():
            box = ctk.CTkFrame(self.exp_frame)
            box.pack(fill="x", pady=4)
            w = {}
            head = ctk.CTkFrame(box, fg_color="transparent")
            head.pack(fill="x", padx=8, pady=(6, 2))
            ctk.CTkLabel(head, text=f"Pedal {clean(r['Pedal'])}", font=BOLD).pack(side="left")
            w["raw"] = ctk.CTkLabel(head, text="raw --", width=90, anchor="w")
            w["raw"].pack(side="left", padx=(20, 4))
            w["bar"] = ctk.CTkProgressBar(head, width=260)
            w["bar"].set(0)
            w["bar"].pack(side="left", padx=4)
            w["cc"] = ctk.CTkLabel(head, text="CC --", width=60, anchor="w")
            w["cc"].pack(side="left", padx=4)
            w["cal"] = ctk.CTkButton(head, text="Calibrate", width=90, state="disabled", fg_color=FIELD, hover_color=FIELD_HOVER,
                                     command=lambda i=i: self._calibrate_toggle(i))
            w["cal"].pack(side="left", padx=(10, 0))

            # The sweep as it is read and what it says about the pedal, shown
            # from the first Calibrate on (lib/pedalCheck.py)
            w["sweep"] = ctk.CTkFrame(box, fg_color="transparent")
            w["plot"] = tk.Canvas(w["sweep"], width=SWEEP_W, height=SWEEP_H, bg=shade(FIELD), highlightthickness=0)
            w["plot"].pack(side="left", padx=(0, 10))
            w["verdict"] = ctk.CTkLabel(w["sweep"], text="", anchor="w", justify="left", wraplength=420)
            w["verdict"].pack(side="left", fill="x", expand=True)
            w["head"] = head

            row = ctk.CTkFrame(box, fg_color="transparent")
            row.pack(fill="x", padx=8, pady=(2, 8))
            ctk.CTkLabel(row, text="Min ADC").pack(side="left")
            w["min"] = IntEntry(row, 0, 4095, r.get("Min_ADC"), width=65)
            w["min"].pack(side="left", padx=(4, 12))
            ctk.CTkLabel(row, text="Max ADC").pack(side="left")
            w["max"] = IntEntry(row, 0, 4095, r.get("Max_ADC"), width=65)
            w["max"].pack(side="left", padx=(4, 12))
            ctk.CTkLabel(row, text="Curve").pack(side="left")
            w["curve"] = Option(row, ["Linear", "Log", "Exp"], r.get("Curve"), width=85)
            w["curve"].pack(side="left", padx=(4, 12))
            w["invert"] = Check(row, text="Invert", checked=is_yes(r.get("Invert")), width=20)
            w["invert"].pack(side="left", padx=(0, 12))
            ctk.CTkLabel(row, text="Channel").pack(side="left")
            w["channel"] = Option(row, ["Global"] + CHANNELS, r.get("Channel"), width=80)
            w["channel"].pack(side="left", padx=4)

            # Middle points (firmware 1.41): for a pedal that does not rise evenly
            mid = ctk.CTkFrame(box, fg_color="transparent")
            mid.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(mid, text="Middle points, the readings at \u00bc, \u00bd and \u00be of the way").pack(side="left")
            w["middle"] = TextEntry(mid, 20, r.get("Middle_Points"), width=140)
            w["middle"].pack(side="left", padx=(6, 6))
            w["take"] = ctk.CTkButton(mid, text="Take", width=60, state="disabled", fg_color=FIELD,
                                      hover_color=FIELD_HOVER, command=lambda i=i: self._take_point(i))
            w["take"].pack(side="left")
            ctk.CTkButton(mid, text="Clear", width=60, fg_color=FIELD, hover_color=FIELD_HOVER,
                          command=lambda e=w["middle"]: e.delete(0, "end")).pack(side="left", padx=(6, 0))

            sw = ctk.CTkFrame(box, fg_color="transparent")
            sw.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(sw, text="Acts as a switch:").pack(side="left")
            ctk.CTkLabel(sw, text="toe taps").pack(side="left", padx=(10, 2))
            w["toe_button"] = Option(sw, ["None"] + BUTTON_IDS, r.get("Toe_Button"), width=75)
            w["toe_button"].pack(side="left")
            ctk.CTkLabel(sw, text="above").pack(side="left", padx=(6, 2))
            w["toe_level"] = IntEntry(sw, 1, 127, r.get("Toe_Level") or "120", width=55)
            w["toe_level"].pack(side="left")
            ctk.CTkLabel(sw, text="| heel taps").pack(side="left", padx=(14, 2))
            w["heel_button"] = Option(sw, ["None"] + BUTTON_IDS, r.get("Heel_Button"), width=75)
            w["heel_button"].pack(side="left")
            ctk.CTkLabel(sw, text="below").pack(side="left", padx=(6, 2))
            w["heel_level"] = IntEntry(sw, 0, 127, r.get("Heel_Level") or "7", width=55)
            w["heel_level"].pack(side="left")

            out = ctk.CTkFrame(box, fg_color="transparent")
            out.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(out, text="Sends from").pack(side="left")
            w["out_min"] = IntEntry(out, 0, 284, clean(r.get("Out_Min")) or "0", width=55)
            w["out_min"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(out, text="at the heel to").pack(side="left", padx=(6, 2))
            w["out_max"] = IntEntry(out, 0, 284, clean(r.get("Out_Max")) or "127", width=55)
            w["out_max"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(out, text="at the toe, as").pack(side="left", padx=(6, 2))
            w["output"] = Option(out, EXP_OUTPUT_CHOICES,
                                 clean(r.get("Output")) or "CC", width=100)
            w["output"].pack(side="left", padx=(6, 2))
            w["send_on_bank"] = Check(out, text="Send on entering a bank", checked=is_yes(r.get("Send_On_Bank")), width=20)
            w["send_on_bank"].pack(side="left", padx=(14, 2))

            take = ctk.CTkFrame(box, fg_color="transparent")
            take.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(take, text="A CC left at another value: the pedal").pack(side="left")
            w["takeover"] = Option(take, ["Jump", "CatchUp", "Scaled"], clean(r.get("Takeover")) or "Jump", width=100)
            w["takeover"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(take, text="Jump: to the foot. CatchUp: waits for the foot. Scaled: from it to the end").pack(
                side="left", padx=(6, 2))

            show = ctk.CTkFrame(box, fg_color="transparent")
            show.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(show, text="While it moves, the display shows the value").pack(side="left")
            w["display"] = Option(show, ["Off", "Number", "Bar", "Bar+Label"], clean(r.get("Display")) or "Off", width=100)
            w["display"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(show, text="in the info line, for a moment").pack(side="left", padx=(6, 2))

            auto = ctk.CTkFrame(box, fg_color="transparent")
            auto.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(auto, text="Auto-engage: leaving the heel switches on").pack(side="left")
            w["auto_button"] = Option(auto, ["None"] + BUTTON_IDS, clean(r.get("Auto_Button")) or "None", width=75)
            w["auto_button"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(auto, text=", off after resting at the heel for").pack(side="left", padx=(6, 2))
            w["auto_off"] = IntEntry(auto, 10, 2540, clean(r.get("Auto_Off_ms")) or "500", width=65)
            w["auto_off"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(auto, text="ms").pack(side="left", padx=(2, 2))

            box_row = ctk.CTkFrame(box, fg_color="transparent")
            box_row.pack(fill="x", padx=8, pady=(0, 8))
            ctk.CTkLabel(box_row, text="Sending Switches, a box on the jack: its switch").pack(side="left")
            for k in range(3):
                ctk.CTkLabel(box_row, text=f"{k + 1} holds" if k == 0 else f", {k + 1}").pack(side="left", padx=(6, 2))
                w[f"box_{k + 1}"] = Option(box_row, ["None"] + BUTTON_IDS + ["Down", "Up"],
                                           clean(r.get(f"Box_{k + 1}")) or "None", width=75)
                w[f"box_{k + 1}"].pack(side="left")

            zone_row = ctk.CTkFrame(box, fg_color="transparent")
            zone_row.pack(fill="x", padx=8, pady=(0, 8))
            zones = (clean(r.get("Zones")) or "").replace(",", " ").split()
            ctk.CTkLabel(zone_row, text="Sending Zones,").pack(side="left")
            w["zones"] = Option(zone_row, [str(n) for n in range(2, 9)],
                                str(len(zones)) if 2 <= len(zones) <= 8 else "4", width=55)
            w["zones"].pack(side="left", padx=(6, 2))
            ctk.CTkLabel(zone_row, text="of them, heel first, tap").pack(side="left", padx=(6, 2))
            for k in range(8):
                w[f"zone_{k + 1}"] = Option(zone_row, ["None"] + BUTTON_IDS,
                                            zones[k] if k < len(zones) else "None", width=62)
                w[f"zone_{k + 1}"].pack(side="left", padx=(0, 2))

            self.exp_widgets[i] = w

        Help(
            self.exp_frame,
            "How curves, channels and the toe and heel switches work.",
            "Curve: Linear = proportional, Log = fast at the start, Exp = slow at the start. "
            "Middle points straighten out a pedal that does not rise evenly: after calibrating, hold the "
            "pedal a quarter of the way down and press Take, then halfway and three quarters, and "
            "write to the pedal. Linear then goes up evenly with the foot. Clear takes them out. "
            "Channel Global = MIDI channel from the Global tab. CC numbers are set in the Global tab.\n"
            "The pedal sends values between the two ends of its range, e.g. 40 to 127 so a volume "
            "never drops to silence; the heel value can be the higher one. A bank can set its own "
            "range in the Banks tab.\n"
            "As CC the pedal sends 0-127. PitchBend sends Pitch Bend instead of its CC, and CC14 a "
            "14-bit CC pair, the CC and CC + 32 (CC below 32 only), both with 16384 steps; the range "
            "still counts in 0-127, so 64 is the middle of the bend. A bank or an Exp button sending "
            "the pedal to another CC sends that CC.\n"
            "Speed sends nothing: the pedal sets how fast every LFO and Seq goes, the heel slowest "
            "(4/1) and the toe fastest (1/16T), each note division taking an equal share of 0-127, "
            "so 37 to 127 sweeps from 1/2 up. Moving it off Speed gives each its own speed back.\n"
            "Tempo sends nothing either: the pedal sets the tempo, and the range is in BPM, 30 to 284, "
            "so 90 to 140 goes from 90 BPM at the heel to 140 at the toe, every BPM in between. The "
            "clock, Tap Out and the LFOs follow it; a clock coming in wins over it.\n"
            "Wheel and Arrows send no MIDI either: the pedal scrolls on the computer, for lyrics, a "
            "score or a teleprompter, as a mouse wheel or by tapping the Down arrow key. At the heel "
            "it stands still, and it goes faster the further the pedal goes, up to 20 steps a second "
            "at the toe. A range whose toe value is below its heel value scrolls up, and a smaller "
            "range caps the speed. On a Mac use Arrows: macOS speeds a wheel up by itself.\n"
            "As a switch, reaching the toe or returning to the heel taps a button of the current "
            "bank, sending whatever that button is configured to send. Each direction re-arms only "
            "after the pedal moves back past the level, so resting on the edge does not retrigger.\n"
            "Auto-engage, for a wah: moving the pedal up past the heel level switches a toggle "
            "button of the current bank on, and resting at or below it for the time given switches "
            "it off again. The button can still be pressed by hand.\n"
            "Send on entering a bank: as a bank is entered, after its enter commands, the pedal sends "
            "where it is, so a preset called up takes the volume from the pedal, not from the "
            "preset. Leave it off for a jack with no pedal in it, which would send its heel value.\n"
            "Zones: the travel is cut into 2 to 8 equal zones, and moving the pedal into one taps the "
            "button set for it, heel first, in the current bank: one of four delay times, harmonies "
            "or scenes picked with the foot. Nothing else is sent; a zone counts once the pedal is "
            "a little way into it, and a quick sweep taps only the zone it stops in. With Send on "
            "entering a bank, a bank entered taps the zone the pedal is in.\n"
            "Switches: the jack holds a box of up to three switches instead of a pedal, and each "
            "holds down a switch of the pedal, 1-4, A-D or Bank Down and Up, as if by foot. The "
            "manual shows how to wire one.",
        ).pack(anchor="w", pady=(6, 0))
        self._live_shown()

    def _live_toggle(self):
        if self.live is not None:
            self._live_disconnect()
            return
        try:
            self.live = MidiCommander().__enter__()
            version = self.live.get_version()
        except (DeviceNotFound, DeviceTimeout) as e:
            self._live_disconnect()
            messagebox.showerror("Live view", f"Could not connect to the pedal: {e}")
            return
        self.pedal_supported = version_at_least(version, 0, 27)
        self.pedal_version = version
        self.live_silent = None
        self._live_shown()
        self._pedal_connection_changed(version)
        self._live_poll()
        self._read_newest()
        self._offer_update()

    def _live_shown(self, off="not connected"):
        """The connection in the Expression tab, which is made again with each
        configuration shown; off is what it says without one."""
        if not hasattr(self, "lbl_live") or not self.lbl_live.winfo_exists():
            return
        on = self.live is not None
        self.lbl_live.configure(text=f"connected, firmware {self.pedal_version}" if on else off)
        self.btn_live.configure(text="Disconnect" if on else "Connect live view")
        look = (dict(state="normal", fg_color=ACCENT, text_color=ON_ACCENT, hover_color=ACCENT_HOVER) if on
                else dict(state="disabled", fg_color=FIELD, text_color=TEXT, hover_color=FIELD_HOVER))
        for w in self.exp_widgets.values():
            w["cal"].configure(text="Calibrate", **look)
            w["take"].configure(**look)

    def _live_disconnect(self, why="not connected"):
        if self.live_poll is not None:
            self.after_cancel(self.live_poll)
            self.live_poll = None
        if self.live is not None:
            try:
                self.live.__exit__(None, None, None)
            except Exception:  # noqa: BLE001
                pass
            self.live = None
        self.pedal_version = None
        self.calibrating = {}
        self._live_shown(why)
        self.pedal_supported = False
        if hasattr(self, "pedal_widgets"):
            self._pedal_connection_changed(None, why)

    def _live_poll(self):
        self.live_poll = None
        if self.live is None:
            return
        try:
            self._live_round()
        except DeviceTimeout:
            self.live_silent = self.live_silent or time.monotonic()
            if time.monotonic() - self.live_silent > LIVE_LOST_S:
                self._live_disconnect("the pedal stopped answering")
                return
        except Exception:  # noqa: BLE001 - whatever the MIDI port of a pedal unplugged raises
            traceback.print_exc()
            self._live_disconnect("the connection to the pedal was lost")
            return
        self.live_poll = self.after(60, self._live_poll)

    def _live_round(self):
        """One reading of the pedal and what shows it. DeviceTimeout when it
        does not answer: nothing more is asked, each question holds the window."""
        readings = self.live.get_pedals()
        self.live_silent = None
        if readings:
            for i, (raw, cc) in enumerate(readings):
                w = self.exp_widgets.get(i)
                if not w:
                    continue
                w["raw"].configure(text=f"raw {raw}")
                w["last_raw"] = raw
                w["bar"].set(raw / 4095)
                w["cc"].configure(text=f"CC {cc}")
                if i in self.calibrating:
                    seen = self.calibrating[i]
                    seen.append(raw)
                    w["cal"].configure(text=f"Done ({min(seen)}-{max(seen)})")
                    self._sweep_draw(w, seen)
        if self.self_test is not None:
            self._self_test_step(readings)
        # The virtual pedal's view of the display, labels and LEDs
        self.pedal_tick += 1
        if self.pedal_supported and self.pedal_tick % PEDAL_STATE_EVERY == 0:
            try:
                state = self.live.get_state(timeout=0.3)
                self._pedal_show(state)
                # Fetch the screen only when the pedal has redrawn it
                if state["frame"] is not None and (state["frame"], state["asleep"]) != self.pedal_frame:
                    screen = None if state["asleep"] else self.live.get_screen(timeout=0.3)
                    self._pedal_draw_screen(screen)
                    self.pedal_frame = (state["frame"], state["asleep"])
            except (DeviceTimeout, ValueError):
                pass

    # --- Virtual Pedal tab --------------------------------------------------------
    def _setup_pedal_tab(self):
        tab = self.tabview.tab("Virtual Pedal")
        # Scrolls: the pedal and the self-test, on a small screen (#206)
        frame = ctk.CTkScrollableFrame(tab, fg_color=STAGE_BG, scrollbar_button_color=STAGE_LINE,
                                       scrollbar_button_hover_color=STAGE_FAINT)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(anchor="w", pady=(0, 6))
        self.btn_pedal_live = ctk.CTkButton(top, text="Connect", width=150, command=self._live_toggle, **STAGE_PRIMARY)
        self.btn_pedal_live.pack(side="left")
        self.lbl_pedal_live = ctk.CTkLabel(top, text="not connected", text_color=STAGE_MUTED, font=(STAGE_FONT, 13))
        self.lbl_pedal_live.pack(side="left", padx=10)

        Help(
            frame,
            "Click a switch to tap it, hold it for a long press, click twice quickly for a double press.",
            "The display and the LEDs are the pedal's own, read back as they are. The press goes "
            "through the same path as a foot. A switch held here lets go by itself after 10 seconds.",
            stage=True,
        ).pack(anchor="w", pady=(0, 8))

        c = tk.Canvas(frame, width=PEDAL_W, height=PEDAL_H, bg=PEDAL_BG, highlightthickness=0)
        c.pack(anchor="w")
        # The eight values a Value command keeps, under the pedal
        self.lbl_pedal_values = ctk.CTkLabel(frame, text="", text_color=STAGE_MUTED, font=(MONO_FAMILY, 12))
        self.lbl_pedal_values.pack(anchor="w", pady=(6, 0))
        self.pedal_canvas = c

        # The hardware self-test (firmware 1.40, lib/selfTest.py)
        self.self_test = None
        test = ctk.CTkFrame(frame, fg_color="transparent")
        test.pack(anchor="w", fill="x", pady=(10, 0))
        self.btn_self_test = ctk.CTkButton(test, text="Start the self-test", width=170, state="disabled",
                                           command=self._self_test_toggle, **STAGE_BUTTON)
        self.btn_self_test.pack(side="left", anchor="n")
        Help(
            test,
            "Before a gig: the switches only count, nothing is sent and no toggle changes.",
            "Press each switch a few times as on stage, watch every LED light in turn, and sweep each "
            "expression pedal slowly, stopping here and there. A switch that bounces (fires twice from "
            "one press), one stuck down or a pot that jumps is named when you stop. Needs firmware 1.40.",
            stage=True,
        ).pack(side="left", padx=10, anchor="n")
        self.lbl_self_test = ctk.CTkLabel(frame, text="", text_color=STAGE_MUTED, justify="left", anchor="w",
                                          wraplength=PEDAL_W, font=(STAGE_FONT, 13))
        self.lbl_self_test.pack(anchor="w", pady=(6, 0))
        self._pedal_rounded_rect(8, 8, PEDAL_W - 8, PEDAL_H - 8, 26, fill=PEDAL_BODY, outline=PEDAL_BODY_EDGE, width=2)

        # The display, in its window
        cx, cy = PEDAL_SCREEN_CENTER
        sw, sh = SCREEN_VISIBLE_WIDTH * PEDAL_SCREEN_ZOOM, SCREEN_HEIGHT * PEDAL_SCREEN_ZOOM
        self._pedal_rounded_rect(cx - sw // 2 - 10, cy - sh // 2 - 10, cx + sw // 2 + 10, cy + sh // 2 + 10, 8,
                                 fill="#0b0b0c", outline=STAGE_LINE, width=2)
        self.pedal_screen_base = tk.PhotoImage(width=SCREEN_VISIBLE_WIDTH, height=SCREEN_HEIGHT)
        self.pedal_screen_image = None
        self.pedal_screen_item = c.create_image(cx, cy)
        self.pedal_screen_note = c.create_text(cx, cy, text="not connected", fill=STAGE_FAINT,
                                               font=(STAGE_FONT, 14))
        self._pedal_draw_screen(None)

        self.pedal_widgets = {}
        self.pedal_shown = {}
        self.pedal_frame = None
        for r, row in enumerate(PEDAL_ROWS):
            switch_y = PEDAL_TOP_SWITCH_Y if r == 0 else PEDAL_BOT_SWITCH_Y
            led_y = PEDAL_TOP_LED_Y if r == 0 else PEDAL_BOT_LED_Y
            caption_y = switch_y - 62 if r == 0 else switch_y + 62
            for col, name in enumerate(row):
                sid = VIRTUAL_SWITCHES.index(name)
                x = PEDAL_COL_X[col]
                tag = f"sw{sid}"
                c.create_oval(x - 46, switch_y - 46, x + 46, switch_y + 46, fill=PEDAL_RING, outline="#14120F",
                              width=2, tags=tag)
                nut = c.create_oval(x - 36, switch_y - 36, x + 36, switch_y + 36, fill=PEDAL_NUT,
                                    outline=STAGE_LINE, tags=tag)
                cap = c.create_oval(x - 25, switch_y - 25, x + 25, switch_y + 25, fill=PEDAL_CAP,
                                    outline="#F7F2E6", tags=tag)
                c.create_text(x, caption_y, text=PEDAL_CAPTIONS.get(name, name), fill=STAGE_MUTED,
                              font=(STAGE_DISPLAY, 15, "bold"))
                glow = c.create_oval(x - 17, led_y - 17, x + 17, led_y + 17, fill=PEDAL_BODY, outline="")
                c.create_oval(x - 10, led_y - 10, x + 10, led_y + 10, fill="#14120F", outline=STAGE_LINE)
                lens = c.create_oval(x - 7, led_y - 7, x + 7, led_y + 7, fill=led_color(0), outline="")
                c.tag_bind(tag, "<ButtonPress-1>", lambda _e, i=sid: self._pedal_press(i, True))
                c.tag_bind(tag, "<ButtonRelease-1>", lambda _e, i=sid: self._pedal_press(i, False))
                c.tag_bind(tag, "<Enter>", lambda _e: self.pedal_canvas.configure(cursor="hand2"))
                c.tag_bind(tag, "<Leave>", lambda _e: self.pedal_canvas.configure(cursor=""))
                self.pedal_widgets[sid] = {"nut": nut, "cap": cap, "glow": glow, "lens": lens}

    def _pedal_rounded_rect(self, x1, y1, x2, y2, r, **kw):
        points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                  x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.pedal_canvas.create_polygon(points, smooth=True, **kw)

    def _pedal_draw_screen(self, buffer):
        """Show the pedal's screen buffer pixel for pixel; None shows it dark."""
        if buffer is None:
            rows = [[False] * SCREEN_VISIBLE_WIDTH for _ in range(SCREEN_HEIGHT)]
        else:
            rows = screen_rows(buffer)
        data = " ".join(
            "{" + " ".join(PEDAL_PIXEL_ON if lit else PEDAL_PIXEL_OFF for lit in row) + "}" for row in rows
        )
        self.pedal_screen_base.put(data, to=(0, 0))
        self.pedal_screen_image = self.pedal_screen_base.zoom(PEDAL_SCREEN_ZOOM)
        self.pedal_canvas.itemconfigure(self.pedal_screen_item, image=self.pedal_screen_image)

    def _pedal_connection_changed(self, version, off="not connected"):
        """Reflect the shared live connection in the Virtual Pedal tab."""
        if not hasattr(self, "lbl_pedal_live") or not self.lbl_pedal_live.winfo_exists():
            return
        self.pedal_frame = None
        self.pedal_shown = {}
        self.lbl_pedal_values.configure(text="")
        if self.self_test is not None and version is None:
            self.self_test = None
            self.btn_self_test.configure(text="Start the self-test", **STAGE_BUTTON)
            self.lbl_self_test.configure(text="")
        self.btn_self_test.configure(state="normal" if version and version_at_least(version, 1, 40) else "disabled")
        if version is None:
            self.lbl_pedal_live.configure(text=off, text_color=STAGE_MUTED if off == "not connected" else STAGE_WARN)
            self.btn_pedal_live.configure(text="Connect")
            self._pedal_draw_screen(None)
            self.pedal_canvas.itemconfigure(self.pedal_screen_note, text="not connected", state="normal")
            for w in self.pedal_widgets.values():
                self._pedal_led(w, 0)
                self._pedal_cap(w, False)
            return
        self.btn_pedal_live.configure(text="Disconnect")
        if self.pedal_supported:
            self.lbl_pedal_live.configure(text=f"connected, firmware {version}", text_color=STAGE_MUTED)
            self.pedal_canvas.itemconfigure(self.pedal_screen_note, state="hidden")
        else:
            self.lbl_pedal_live.configure(
                text=f"firmware {version} has no virtual pedal: update to 0.27 or later",
                text_color=WARN)
            self.pedal_canvas.itemconfigure(self.pedal_screen_note, text="firmware 0.27 needed")

    def _self_test_toggle(self):
        if self.self_test is None:
            if self.live is None:
                return
            self.self_test = self_test.Tally()
            self.self_test_start = time.monotonic()
            self.btn_self_test.configure(text="Stop and check", **STAGE_PRIMARY)
            self.lbl_self_test.configure(text="Press each switch a few times.", text_color=STAGE_MUTED)
            return
        tally, self.self_test = self.self_test, None
        if self.live is not None:
            try:
                self.live.self_test(False, timeout=0.3)
            except DeviceTimeout:
                pass                    # it ends by itself in 3 s
        self.btn_self_test.configure(text="Start the self-test", **STAGE_BUTTON)
        found = tally.report()
        clean = found == ["Every switch pressed cleanly, with no bounce."]
        self.lbl_self_test.configure(text="\n".join(found), text_color=STAGE_TEXT if clean else STAGE_WARN)

    def _self_test_step(self, readings):
        """One round of the self-test, from the live poll."""
        try:
            answer = self.live.self_test(True, self_test.led_mask(time.monotonic() - self.self_test_start),
                                         timeout=0.3)
        except (DeviceTimeout, ValueError):
            return
        self.self_test.add(answer)
        if readings:
            self.self_test.add_pedals(readings)
        t = self.self_test
        self.lbl_self_test.configure(text="   ".join(
            f"{self_test.switch_name(i)}: {t.presses[i]}" + (f" ({t.bounces[i]} bounced)" if t.bounces[i] else "")
            for i in range(len(t.presses))), text_color=WARN if any(t.bounces) else MUTED)

    def _pedal_cap(self, w, down):
        self.pedal_canvas.itemconfigure(w["cap"], fill=PEDAL_CAP_DOWN if down else PEDAL_CAP)
        self.pedal_canvas.itemconfigure(w["nut"], fill=PEDAL_NUT_DOWN if down else PEDAL_NUT)

    def _pedal_led(self, w, level):
        t = level / LED_LEVELS
        self.pedal_canvas.itemconfigure(w["lens"], fill=led_color(level))
        self.pedal_canvas.itemconfigure(w["glow"], fill=blend(hex_rgb(PEDAL_BODY), PEDAL_LED_ON, 0.35 * t))

    def _pedal_press(self, sid, down):
        if self.live is None or not self.pedal_supported:
            return
        self._pedal_cap(self.pedal_widgets[sid], down)
        try:
            self.live.press_button(sid, down, timeout=0.5)
        except DeviceTimeout:
            self.lbl_pedal_live.configure(text="the pedal did not answer", text_color=STAGE_WARN)
            self.pedal_shown["note"] = None     # said again as it is once it answers

    def _pedal_show(self, state):
        """Paint the LEDs the pedal reports, touching only what changed."""
        for sid, w in self.pedal_widgets.items():
            level = 0 if state.get("asleep") else state["leds"][sid]
            if self.pedal_shown.get(sid) != level:
                self.pedal_shown[sid] = level
                self._pedal_led(w, level)
        values = state.get("values")
        shown = ("values  " + "   ".join(f"{i + 1}:{v}" for i, v in enumerate(values))) if values else ""
        if self.pedal_shown.get("values") != shown:
            self.pedal_shown["values"] = shown
            self.lbl_pedal_values.configure(text=shown)
        note = "asleep: the display and LEDs are off" if state.get("asleep") else ""
        if self.pedal_shown.get("note") != note:
            self.pedal_shown["note"] = note
            text = f"connected, firmware {self.pedal_version}"
            self.lbl_pedal_live.configure(text=f"{text}  \u2014  {note}" if note else text, text_color=STAGE_MUTED)

    def _calibrate_toggle(self, i):
        w = self.exp_widgets[i]
        if i not in self.calibrating:
            self.calibrating[i] = []
            w["cal"].configure(text="Done", fg_color=WARN, text_color=ON_ACCENT)
            w["sweep"].pack(fill="x", padx=8, pady=(2, 4), after=w["head"])
            w["verdict"].configure(text="Sweep the pedal slowly from heel to toe and back, a couple of times.",
                                   text_color=MUTED)
            self._sweep_draw(w, [])
            return
        seen = self.calibrating.pop(i)
        w["cal"].configure(text="Calibrate", fg_color=ACCENT, text_color=ON_ACCENT)
        warnings = pedal_check.check(seen)
        w["verdict"].configure(text="\n".join(warnings) or "The pedal looks right: it sweeps evenly over its whole travel.",
                               text_color=WARN if warnings else MUTED)
        lo, hi = (min(seen), max(seen)) if seen else (0, 0)
        if hi - lo < pedal_check.STUCK:
            return
        margin = max(20, (hi - lo) * 3 // 100)  # keep the end points reachable
        for key, val in (("min", lo + margin), ("max", hi - margin)):
            w[key].delete(0, "end")
            w[key].insert(0, str(val))

    def _take_point(self, i):
        """The pedal's reading now as its next middle point; a fourth starts again."""
        w = self.exp_widgets[i]
        raw = w.get("last_raw")
        if raw is None:
            return
        points = w["middle"].get().replace(",", " ").split()
        points = (points if len(points) < 3 else []) + [str(raw)]
        w["middle"].delete(0, "end")
        w["middle"].insert(0, " ".join(points))

    def _sweep_draw(self, w, seen):
        """The raw readings of a calibration sweep, the newest at the right."""
        c = w["plot"]
        c.delete("all")
        for frac in (0.25, 0.5, 0.75):
            y = SWEEP_H - 2 - frac * (SWEEP_H - 4)
            c.create_line(0, y, SWEEP_W, y, fill=shade(CARD_EDGE))
        shown = seen[-SWEEP_W // 2 :]
        if len(shown) > 1:
            pts = []
            for x, raw in enumerate(shown):
                pts += [x * 2, SWEEP_H - 2 - raw * (SWEEP_H - 4) / 4095]
            c.create_line(*pts, fill=shade(ACCENT), width=2)

    def _on_close(self):
        if not self._may_discard("Quit"):
            return
        # The MIDI ports are left open: closing an input now and then hangs in
        # CoreMIDI, and with it the window. The process ends with os._exit
        # (see the end of this file) and the system closes them.
        LearnSession.listener = None
        LearnSession.stop()
        self.monitor = None
        self.live = None
        self._live_disconnect()
        self.destroy()

    # --- Monitor tab ---------------------------------------------------------------
    def _setup_monitor_tab(self):
        tab = self.tabview.tab("Monitor")
        frame = ctk.CTkFrame(tab, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.monitor = None           # midi_monitor.Monitor while listening
        self.monitor_entries = midi_monitor.History()
        self.monitor_filter = midi_monitor.Filter()
        self.monitor_last = None      # the last entry shown, for the time since it
        self.monitor_shown = 0

        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x", pady=(0, 6))
        self.btn_monitor = ctk.CTkButton(top, text="Start", width=110, command=self._monitor_toggle, **STAGE_PRIMARY)
        self.btn_monitor.pack(side="left")
        ctk.CTkButton(top, text="Clear", width=80, command=self._monitor_clear, **STAGE_BUTTON).pack(side="left", padx=8)
        self.lbl_monitor = ctk.CTkLabel(top, text="not listening", text_color=STAGE_MUTED, font=(STAGE_FONT, 13))
        self.lbl_monitor.pack(side="left", padx=6)

        Help(
            frame,
            "Every MIDI message arriving at the computer, from the pedal and every other input.",
            "Each row has the time since Start, the time since the row above, the port, the "
            "channel, a plain reading and the raw bytes in hex. The filters work on what has "
            "already arrived too, over the last 2000 messages. Clock and the pedal's replies to "
            "the configurator's own questions (many a second while the Virtual Pedal is "
            "connected) start hidden. Scroll up to stop following; scroll to the bottom to follow again.",
            stage=True,
        ).pack(anchor="w", pady=(0, 6))

        filters = ctk.CTkFrame(frame, fg_color="transparent")
        filters.pack(fill="x", pady=(0, 6))
        self.monitor_kinds = {}
        for k in midi_monitor.KINDS:
            box = ctk.CTkCheckBox(filters, text=k, width=20, command=self._monitor_filter_changed, **STAGE_CHECK)
            if k in self.monitor_filter.kinds:
                box.select()
            box.pack(side="left", padx=(0, 10))
            self.monitor_kinds[k] = box
        choose = ctk.CTkFrame(frame, fg_color="transparent")
        choose.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(choose, text="Channel", text_color=STAGE_MUTED, font=(STAGE_FONT, 13)).pack(side="left")
        self.monitor_channel = ctk.CTkOptionMenu(choose, values=["Any"] + CHANNELS, width=80,
                                                 command=lambda _v: self._monitor_filter_changed(), **STAGE_OPTION)
        self.monitor_channel.pack(side="left", padx=(6, 16))
        ctk.CTkLabel(choose, text="Port", text_color=STAGE_MUTED, font=(STAGE_FONT, 13)).pack(side="left")
        self.monitor_port = ctk.CTkOptionMenu(choose, values=[MONITOR_ALL_PORTS], width=240,
                                              command=lambda _v: self._monitor_filter_changed(), **STAGE_OPTION)
        self.monitor_port.pack(side="left", padx=6)

        head = ctk.CTkLabel(frame, text=MONITOR_HEADING, font=MONO, text_color=STAGE_FAINT, anchor="w")
        head.pack(fill="x", padx=(6, 0))
        self.monitor_text = ctk.CTkTextbox(frame, font=MONO, wrap="none", fg_color=STAGE_SURFACE, text_color=STAGE_TEXT,
                                           border_color=STAGE_LINE, border_width=1, scrollbar_button_color=STAGE_LINE,
                                           scrollbar_button_hover_color=STAGE_FAINT)
        self.monitor_text.pack(fill="both", expand=True)
        self.monitor_text.configure(state="disabled")

    def _monitor_toggle(self):
        if self.monitor is not None:
            self._monitor_stop()
            return
        try:
            mon = midi_monitor.Monitor()
        except Exception as e:
            messagebox.showerror("MIDI monitor", f"Cannot open the MIDI inputs: {e}")
            return
        if not mon.ports:
            mon.close()
            messagebox.showinfo("MIDI monitor", "The computer has no MIDI input to listen to.")
            return
        self.monitor = mon
        self.monitor_tick = 0
        self._monitor_clear()
        self.monitor_port.configure(values=[MONITOR_ALL_PORTS] + mon.names)
        if self.monitor_port.get() not in mon.names:
            self.monitor_port.set(MONITOR_ALL_PORTS)
            self._monitor_filter_changed()
        self.btn_monitor.configure(text="Stop", **STAGE_BUTTON)
        self.after(MONITOR_POLL_MS, self._monitor_poll, mon)

    def _monitor_stop(self):
        if getattr(self, "monitor", None) is None:
            return
        mon, self.monitor = self.monitor, None
        mon.close()
        self.btn_monitor.configure(text="Start", **STAGE_PRIMARY)
        self._monitor_status()

    def _monitor_clear(self):
        self.monitor_entries.clear()
        self.monitor_last = None
        self.monitor_shown = 0
        if self.monitor is not None:
            self.monitor.start = self.monitor.clock()
            self.monitor.drain()
        self.monitor_text.configure(state="normal")
        self.monitor_text.delete("1.0", "end")
        self.monitor_text.configure(state="disabled")
        self._monitor_status()

    def _monitor_status(self):
        if self.monitor is None:
            text = "not listening"
        else:
            n = len(self.monitor.names)
            text = f"listening to {n} input{'s' if n != 1 else ''}"
        total = len(self.monitor_entries)
        if total:
            text += f"  \u2014  {total} message{'s' if total != 1 else ''}, {self.monitor_shown} shown"
        self.lbl_monitor.configure(text=text)

    def _monitor_filter_changed(self):
        channel = self.monitor_channel.get()
        port = self.monitor_port.get()
        self.monitor_filter = midi_monitor.Filter(
            kinds=frozenset(k for k, box in self.monitor_kinds.items() if box.get()),
            channel=None if channel == "Any" else int(channel),
            port=None if port == MONITOR_ALL_PORTS else port,
        )
        # Draw again from what has arrived, under the new filter
        self.monitor_last = None
        self.monitor_shown = 0
        self.monitor_text.configure(state="normal")
        self.monitor_text.delete("1.0", "end")
        self.monitor_text.configure(state="disabled")
        self._monitor_show(list(self.monitor_entries), follow=True)

    def _monitor_show(self, entries, follow):
        rows = []
        for e in entries:
            if self.monitor_filter.passes(e):
                rows.append(midi_monitor.line(e, self.monitor_last))
                self.monitor_last = e
        if rows:
            box = self.monitor_text
            box.configure(state="normal")
            box.insert("end", "\n".join(rows) + "\n")
            self.monitor_shown += len(rows)
            # Only the last rows are kept on screen
            extra = self.monitor_shown - midi_monitor.KEEP
            if extra > 0:
                box.delete("1.0", f"{extra + 1}.0")
                self.monitor_shown -= extra
            box.configure(state="disabled")
            if follow:
                box.see("end")
        self._monitor_status()

    def _monitor_poll(self, mon):
        if mon is not self.monitor:
            return
        got = mon.drain()
        if got:
            self.monitor_entries.extend(got)
            # Follow the new rows unless the user has scrolled back
            follow = self.monitor_text.yview()[1] >= 0.999
            self._monitor_show(got, follow)
        self.monitor_tick += 1
        if self.monitor_tick % MONITOR_PORTS_EVERY == 0 and mon.refresh():
            # A port chosen stays chosen while it is away
            chosen = self.monitor_port.get()
            names = mon.names + ([chosen] if chosen not in [MONITOR_ALL_PORTS] + mon.names else [])
            self.monitor_port.configure(values=[MONITOR_ALL_PORTS] + names)
            self._monitor_status()
        self.after(MONITOR_POLL_MS, self._monitor_poll, mon)

    # --- Bank Enter tab -----------------------------------------------------------
    def _setup_bank_enter_tab(self):
        tab = self.tabview.tab("Bank Enter")
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 4))
        Help(
            top,
            "Commands sent once whenever a bank is entered, typically a Program Change for its patch.",
            "From any source: the bank switches, a Bank command or an incoming MIDI message. "
            "No release is sent, and Bank commands are ignored here. "
            "A Leave command splits the list: the commands below it are sent on leaving the bank "
            "instead, just before the next bank's, for instance to switch off what the bank "
            "switched on. They go out without pauses; a Wait at the top of the next bank's list "
            "spaces the two out.",
        ).pack(anchor="w")

        sel = ctk.CTkFrame(tab, fg_color="transparent")
        sel.pack(fill="x", padx=10)
        ctk.CTkLabel(sel, text="Bank:").pack(side="left")
        self.enter_bank_selector = ctk.CTkOptionMenu(
            sel, values=[str(i) for i in range(NUM_BANKS)], width=80,
            command=self._on_enter_bank_change,
        )
        self.enter_bank_selector.pack(side="left", padx=8)
        ctk.CTkButton(sel, text="Copy to banks\u2026", width=120, command=self.copy_enter_to_banks,
                      fg_color=FIELD, hover_color=FIELD_HOVER).pack(side="left", padx=8)

        self.enter_frame = ctk.CTkScrollableFrame(tab)
        self.enter_frame.pack(fill="both", expand=True, padx=10, pady=8)

    def _on_enter_bank_change(self, bank):
        self.apply_bank_enter_changes()
        DeviceContext.update(self._command_sections())
        for w in self.enter_frame.winfo_children():
            w.destroy()
        self.enter_editors = []
        if self.df_enter is None:
            return
        match = self.df_enter[self.df_enter["Bank_Number"].map(clean) == clean(bank)]
        if not len(match):
            return
        self.enter_row = match.index[0]
        current = self.df_enter.loc[self.enter_row]
        table = ctk.CTkFrame(self.enter_frame)
        table.pack(fill="x")
        for slot in SLOTS:
            initial = {f: current.get(f"{slot}_{f}") for f in CMD_FIELDS}
            self.enter_editors.append(SlotEditor(table, slot, initial, types=ENTER_COMMAND_TYPES))

    def apply_bank_enter_changes(self):
        if not self.enter_editors or self.df_enter is None:
            return
        for editor in self.enter_editors:
            for field, val in editor.cells().items():
                self.df_enter.at[self.enter_row, f"{editor.slot}_{field}"] = (
                    val if val != "" else float("nan")
                )

    # --- Bank Switch tab -----------------------------------------------------------
    def _setup_bank_switch_tab(self):
        tab = self.tabview.tab("Bank Switch")
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 4))
        Help(
            top,
            "Commands sent by the Bank Down and Bank Up switches, the same in every bank.",
            "Global → Bank switches sets the mode. Bank steps through banks. Bank+MIDI also runs "
            "this list. MIDI only runs the list as a tap, or on press and release with Momentary when held. "
            "Page steps through banks as pages in bank or setlist order. "
            "Page+MIDI also runs this list. All modes ignore Bank commands in these lists. With MIDI only, a label on the "
            "short press puts the switch on the screen, five cells to a row.",
        ).pack(anchor="w")

        sel = ctk.CTkFrame(tab, fg_color="transparent")
        sel.pack(fill="x", padx=10)
        ctk.CTkLabel(sel, text="Switch:").pack(side="left")
        self.bank_switch_selector = ctk.CTkOptionMenu(
            sel, values=BANK_SWITCH_CHOICES, width=170,
            command=self._on_bank_switch_change,
        )
        self.bank_switch_selector.pack(side="left", padx=8)

        self.bank_switch_frame = ctk.CTkScrollableFrame(tab)
        self.bank_switch_frame.pack(fill="both", expand=True, padx=10, pady=8)

    def _on_bank_switch_change(self, choice):
        self.apply_bank_switch_changes()
        DeviceContext.update(self._command_sections())
        for w in self.bank_switch_frame.winfo_children():
            w.destroy()
        self.bank_switch_editors = []
        if self.df_bank_switch is None:
            return
        switch, press = [p.strip() for p in choice.split("/")]
        df = self.df_bank_switch
        match = df[(df["Switch"].map(clean) == switch) & (df["Press"].map(clean) == press)]
        if not len(match):
            return
        self.bank_switch_row = match.index[0]
        current = df.loc[self.bank_switch_row]
        self.bank_switch_label = None
        self.bank_switch_hold = None
        if press == "Short":
            label_frame = ctk.CTkFrame(self.bank_switch_frame, fg_color="transparent")
            label_frame.pack(anchor="w", pady=(0, 8))
            ctk.CTkLabel(label_frame, text="Label:", font=BOLD).pack(side="left")
            self.bank_switch_label = TextEntry(label_frame, 4, current.get("Label"), width=70, display=True)
            self.bank_switch_label.pack(side="left", padx=(8, 12))
            ctk.CTkLabel(label_frame, text="on the screen when Bank switches is MIDI only",
                         text_color=MUTED).pack(side="left")
            hold_frame = ctk.CTkFrame(self.bank_switch_frame, fg_color="transparent")
            hold_frame.pack(anchor="w", pady=(0, 8))
            self.bank_switch_hold = Check(hold_frame, text="Momentary when held",
                                          checked=is_yes(current.get("Momentary_Hold")))
            self.bank_switch_hold.pack(side="left")
            ctk.CTkLabel(hold_frame, text="with MIDI only and no long press list: sent as it is pressed, "
                         "Off on release; a toggle held goes back as it was",
                         text_color=MUTED).pack(side="left", padx=(12, 0))
        table = ctk.CTkFrame(self.bank_switch_frame)
        table.pack(fill="x")
        for slot in SLOTS:
            initial = {f: current.get(f"{slot}_{f}") for f in CMD_FIELDS}
            self.bank_switch_editors.append(SlotEditor(table, slot, initial))

    def apply_bank_switch_changes(self):
        if not self.bank_switch_editors or self.df_bank_switch is None:
            return
        if self.bank_switch_row is None:
            return
        if self.bank_switch_label is not None:
            self.df_bank_switch.at[self.bank_switch_row, "Label"] = self.bank_switch_label.value().strip()
        if self.bank_switch_hold is not None:
            self.df_bank_switch.at[self.bank_switch_row, "Momentary_Hold"] = self.bank_switch_hold.value()
        for editor in self.bank_switch_editors:
            for field, val in editor.cells().items():
                self.df_bank_switch.at[self.bank_switch_row, f"{editor.slot}_{field}"] = (
                    val if val != "" else float("nan")
                )

    # --- Setlist tab ---------------------------------------------------------------
    def _setup_setlist_tab(self):
        tab = self.tabview.tab("Setlist")
        Help(
            tab,
            "The order Bank Up and Bank Down follow when Follow the setlist is on in the Global tab.",
            "Relative Bank commands follow it too; GoTo still jumps to an exact bank. From a bank "
            "that is not in the list, Up enters at the first entry and Down at the last. Up to 32 "
            "entries; an empty row between two songs is skipped. The arrows move a song, + makes "
            "room for one above it and × takes it out. Up to four setlists, one for each show: "
            "the pedal follows the first until a Bank command with the action Setlist picks another, "
            "and shows its name as it does.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        # Nothing while it is on, see _show_setlist_off
        self.setlist_off = ctk.CTkLabel(tab, text="", font=FONT_SMALL, text_color=WARN, anchor="w", height=24)
        self.setlist_off.pack(anchor="w", padx=10)
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(0, 6))
        self.setlist_lists = setlists(None)
        self.setlist_shown = 1
        self.setlist_choice = ctk.CTkSegmentedButton(
            top, values=[f"Setlist {n}" for n in self.setlist_lists], command=self._pick_setlist)
        self.setlist_choice.set("Setlist 1")
        self.setlist_choice.pack(side="left")
        ctk.CTkLabel(top, text="Name").pack(side="left", padx=(16, 6))
        self.setlist_name = ctk.CTkEntry(top, width=110, placeholder_text="8 characters")
        self.setlist_name.pack(side="left")
        ctk.CTkButton(top, text="Song MIDI…", width=110, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=self.song_midi).pack(side="right", padx=(8, 0))
        ctk.CTkButton(top, text="Import setlist…", width=130, command=self.import_setlist).pack(side="right")
        self.setlist_frame = ctk.CTkScrollableFrame(tab)
        self.setlist_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def import_setlist(self, path=None, ask=True, new_banks=True, tempo=True):
        """A setlist exported from BandHelper, OnSong, AbleSet or a text file,
        into the setlist shown (lib/setlistImport.py)."""
        if self.df_buttons is None:
            return
        path = path or filedialog.askopenfilename(
            title=f"Import a setlist into setlist {self.setlist_shown}",
            filetypes=[("Setlists", "*.csv *.txt *.tsv *.html *.htm"), ("All files", "*")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                songs = setlist_import.read_songs(f.read(), os.path.basename(path))
            self._keep_setlist()
            self.df_setlist = setlist_frame(self.setlist_lists)
            name = self.setlist_lists[self.setlist_shown][0] or os.path.splitext(os.path.basename(path))[0]
            loaded, places, notes = setlist_import.import_setlist(
                self._sections(), songs, self.setlist_shown, name, new_banks=new_banks, tempo=tempo)
        except (OSError, ValueError) as e:
            messagebox.showerror("Import setlist", f"{os.path.basename(path)} cannot be imported: {e}.")
            return
        found = sum(1 for p in places if p[2] == "found")
        new = [f"{p[1]} {p[0].title}" for p in places if p[2] == "new"]
        said = f"{len(songs)} songs: {found} found in a bank by name"
        if new:
            said += f", {len(new)} in free banks named after them ({', '.join(new[:6])}{'…' if len(new) > 6 else ''})"
        said += "." + "".join(f"\n• {n[0].upper()}{n[1:]}." for n in notes)
        if ask and not messagebox.askyesno(
                "Import setlist", f"Replace setlist {self.setlist_shown} with {os.path.basename(path)}?\n\n{said}"):
            return
        shown = self.setlist_shown
        chosen = dict(DeviceContext.chosen)
        self._load(loaded)
        DeviceContext.chosen.update(chosen)
        DeviceContext.update(loaded)
        self.setlist_shown = shown
        self._show_setlist()
        self._show_file()

    def song_midi(self, path=None):
        """The MIDI BandHelper or OnSong sends as each song of the setlist
        shown loads, or of a setlist export at path, in hex to paste (#238)."""
        if self.df_buttons is None:
            return None
        self._keep_setlist()
        self.df_setlist = setlist_frame(self.setlist_lists)
        which = self.setlist_shown
        win = ctk.CTkToplevel(self)
        win.title(f"Song MIDI, Setlist {which}")
        win.transient(self)
        ctk.CTkLabel(
            win, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=640,
            text="Paste a song's line into BandHelper (a MIDI preset's Raw MIDI field) or OnSong "
                 "(the song's MIDI: a Program or Control event for the bank, then a SysEx one for the title), "
                 "so loading the song takes the pedal to its bank and writes its title on the display. "
                 "Bank and title together need firmware 1.64; before it, the bank's own name shows.",
        ).pack(padx=16, pady=(14, 4), anchor="w")
        said = ctk.CTkLabel(win, font=FONT_SMALL, justify="left", wraplength=640, text="")
        said.pack(padx=16, pady=4, anchor="w")
        box = ctk.CTkTextbox(win, font=MONO, wrap="word", width=660, height=340)
        box.pack(padx=16, pady=4, fill="both", expand=True)
        win.song_midi_text = ""

        def show(source):
            try:
                if source:
                    with open(source, "rb") as f:
                        songs = setlist_import.read_songs(f.read(), os.path.basename(source))
                    banks, where = None, f"The songs of {os.path.basename(source)}, each found in a bank by its name."
                else:
                    songs, banks = setlist_import.setlist_songs(self._sections(), which)
                    where = f"The songs of setlist {which}, titled by their banks' names."
                    if not songs:
                        said.configure(text=f"Setlist {which} has no songs: pick a setlist file, "
                                            "or put songs in it first.")
                        return
                if not songs:
                    raise ValueError(f"no songs in {os.path.basename(source)}")
                rows, notes = setlist_import.song_midi(self._sections(), songs, which, banks=banks)
            except (OSError, ValueError) as e:
                messagebox.showerror("Song MIDI", f"{e}.", parent=win)
                return
            win.song_midi_text = setlist_import.midi_text(rows)
            said.configure(text=where + "".join(f"\n• {n[0].upper()}{n[1:]}." for n in notes))
            box.configure(state="normal")
            box.delete("1.0", "end")
            box.insert("1.0", win.song_midi_text)
            box.configure(state="disabled")

        def from_file():
            source = filedialog.askopenfilename(
                parent=win, title="A setlist export, with the songs' full titles",
                filetypes=[("Setlists", "*.csv *.txt *.tsv *.html *.htm"), ("All files", "*")])
            if source:
                show(source)

        def save():
            out = filedialog.asksaveasfilename(parent=win, defaultextension=".txt",
                                               initialfile=f"setlist-{which}-midi.txt")
            if out:
                with open(out, "w", encoding="utf-8") as f:
                    f.write(win.song_midi_text)

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(padx=16, pady=(4, 14), fill="x")
        ctk.CTkButton(buttons, text="Close", width=90, command=win.destroy).pack(side="right")
        ctk.CTkButton(buttons, text="Save…", width=90, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=save).pack(side="right", padx=8)
        ctk.CTkButton(buttons, text="From a setlist file…", width=150, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=from_file).pack(side="left")
        show(path)
        return win

    def _pick_setlist(self, value):
        self._keep_setlist()
        self.setlist_shown = int(value.split()[-1])
        self._show_setlist()

    def _bank_choices(self):
        names = {}
        if self.df_banks is not None:
            for _, r in self.df_banks.iterrows():
                names[clean(r.get("Bank_Number"))] = clean_name(r.get("Bank_Name_Large"))
        return [NO_COMMAND] + [f"{b} {names.get(str(b), '')}".strip() for b in range(NUM_BANKS)]

    def populate_setlist(self):
        try:
            self.setlist_lists = setlists(self.df_setlist)
        except ValueError:
            self.setlist_lists = setlists(None)
        if not self.setlist_widgets:
            self._build_setlist()       # once: another configuration goes into the same rows
        self._show_setlist()

    def _build_setlist(self):
        choices = self._bank_choices()
        self.setlist_info = []
        self.setlist_moves = []         # each position's buttons, by what they do
        for i in range(SETLIST_MAX):
            line = ctk.CTkFrame(self.setlist_frame, fg_color="transparent")
            line.pack(fill="x", pady=2)
            ctk.CTkLabel(line, text=f"{i + 1:>2}", width=28, font=BOLD).pack(side="left")
            w = Option(line, choices, NO_COMMAND, width=200, command=lambda _v: self._setlist_picked())
            w.pack(side="left", padx=6)
            self.setlist_widgets.append(w)
            moves = {}
            for what, text in (("up", "↑"), ("down", "↓"), ("insert", "+"), ("remove", "×")):
                moves[what] = ctk.CTkButton(line, text=text, width=30, fg_color=FIELD, hover_color=FIELD_HOVER,
                                            command=lambda what=what, n=i: self.move_song(n, what))
                moves[what].pack(side="left", padx=1)
            self.setlist_moves.append(moves)
            # The song beside its bank: the bank's info line
            info = ctk.CTkLabel(line, text="", text_color=MUTED, anchor="w")
            info.pack(side="left", padx=10)
            self.setlist_info.append(info)

    def _setlist_picked(self):
        for i in range(SETLIST_MAX):
            self._setlist_song(i)
        self._show_moves()

    def move_song(self, i, what):
        """The song at position i one up or down, out, or an empty position
        made for one above it: one step to undo (lib/setlistEdit.py)."""
        rows = [w.value() for w in self.setlist_widgets]
        if not setlist_edit.can(rows, i, NO_COMMAND)[what]:
            return
        self._note_change()             # what was changed a moment ago is a step of its own
        if what == "insert":
            rows = setlist_edit.insert(rows, i, NO_COMMAND)
        elif what == "remove":
            rows = setlist_edit.remove(rows, i, NO_COMMAND)
        else:
            rows = setlist_edit.move(rows, i, i - 1 if what == "up" else i + 1)
        for w, value in zip(self.setlist_widgets, rows):
            if w.get() != value:
                w.set(value)
        self._setlist_picked()
        self._note_change()

    def _show_moves(self):
        """The buttons of each position that can do something there, live."""
        rows = [w.value() for w in self.setlist_widgets]
        for i, moves in enumerate(self.setlist_moves):
            for what, on in setlist_edit.can(rows, i, NO_COMMAND).items():
                state = "normal" if on else "disabled"
                if moves[what].cget("state") != state:
                    moves[what].configure(state=state)

    def _setlist_song(self, i):
        """Position i's info line, from the bank it holds; empty positions dimmed."""
        bank = self.setlist_widgets[i].get().split(" ")[0]
        info = self._bank_titles().get(bank, ("", ""))[1] if bank.isdigit() else ""
        self.setlist_info[i].configure(text=info)
        self.setlist_widgets[i].configure(text_color=TEXT if bank.isdigit() else MUTED)

    def _show_setlist(self):
        """The setlist picked, into the rows and the name."""
        choices = self._bank_choices()
        name, banks = self.setlist_lists[self.setlist_shown]
        self.setlist_choice.set(f"Setlist {self.setlist_shown}")
        self.setlist_name.delete(0, "end")
        self.setlist_name.insert(0, name)
        for i, w in enumerate(self.setlist_widgets):
            w.configure(values=choices)
            w.set(choices[banks[i] + 1] if i < len(banks) else NO_COMMAND)
            self._setlist_song(i)
        self._show_moves()

    def _keep_setlist(self):
        """The rows and the name, into the setlist picked."""
        banks = []
        for w in self.setlist_widgets:
            v = w.value()
            if v == NO_COMMAND:
                continue                # an empty row is skipped, the songs after it stay
            try:
                banks.append(int(v.split()[0]))
            except (ValueError, IndexError):
                break
        self.setlist_lists[self.setlist_shown] = (self.setlist_name.get().strip(), banks)

    def apply_setlist_changes(self):
        if not self.setlist_widgets:
            return
        self._keep_setlist()
        self.df_setlist = setlist_frame(self.setlist_lists)

    # --- Combos tab ----------------------------------------------------------------
    COMBO_LISTS = ["Short", "Long", "Double"]

    def _setup_combo_tab(self):
        tab = self.tabview.tab("Combos")
        Help(
            tab,
            "Two switches pressed together run a list of their own, instead of what either does alone.",
            "A combination runs any button's short, long or double press list, as a Macro does, so "
            "its commands live on a button of a bank you keep spare. It counts in one bank or in "
            "all of them; one for the bank showing wins over one for all banks. A switch that belongs "
            "to a combination waits for the other one, Two switches together within in the Global "
            "tab, 80 ms unless changed, and carries on as a normal press if it does not come. Up to "
            f"{COMBO_COUNT} combinations.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        self.combo_frame = ctk.CTkScrollableFrame(tab)
        self.combo_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def populate_combos(self):
        for w in self.combo_frame.winfo_children():
            w.destroy()
        self.combo_widgets = []
        banks = self._bank_choices()[1:]
        scopes = ["All banks"] + banks
        switches = [NO_COMMAND] + list(BUTTON_IDS)
        for col, text in enumerate(("", "SWITCHES", "", "", "IN", "RUNS BANK", "BUTTON", "LIST")):
            ctk.CTkLabel(self.combo_frame, text=text, font=FONT_SECTION, text_color=MUTED).grid(
                row=0, column=col, padx=6, pady=(8, 6), sticky="w")
        rows = []
        if self.df_combos is not None:
            rows = [r for _, r in self.df_combos.iterrows() if clean(r.get("Switches"))]
        for i in range(COMBO_COUNT):
            r = rows[i] if i < len(rows) else {}
            names = clean(r.get("Switches")).upper().replace("+", " ").split()
            first, second = (names + [NO_COMMAND, NO_COMMAND])[:2]
            scope = clean(r.get("Bank"))
            try:
                scope = banks[int(float(scope))] if scope and scope.upper() != "ALL" else scopes[0]
            except (ValueError, IndexError):
                scope = scopes[0]
            try:
                run_bank = banks[int(float(clean(r.get("Run_Bank"))))]
            except (ValueError, IndexError):
                run_bank = banks[0]
            ctk.CTkLabel(self.combo_frame, text=f"{i + 1:>2}", width=28, font=BOLD).grid(row=i + 1, column=0)
            widgets = {
                "first": Option(self.combo_frame, switches, first, width=80),
                "second": Option(self.combo_frame, switches, second, width=80),
                "scope": Option(self.combo_frame, scopes, scope, width=150),
                "bank": Option(self.combo_frame, banks, run_bank, width=150),
                "button": Option(self.combo_frame, list(BUTTON_IDS), clean(r.get("Run_Button")).upper(), width=70),
                "list": Option(self.combo_frame, self.COMBO_LISTS, clean(r.get("Run_List")).title(), width=90),
            }
            widgets["first"].grid(row=i + 1, column=1, padx=4, pady=2)
            ctk.CTkLabel(self.combo_frame, text="+").grid(row=i + 1, column=2)
            widgets["second"].grid(row=i + 1, column=3, padx=4, pady=2)
            for col, key in enumerate(("scope", "bank", "button", "list"), start=4):
                widgets[key].grid(row=i + 1, column=col, padx=4, pady=2)
            self.combo_widgets.append(widgets)

    def apply_combo_changes(self):
        if not self.combo_widgets:
            return
        rows = []
        for w in self.combo_widgets:
            first, second = w["first"].value(), w["second"].value()
            if NO_COMMAND in (first, second):
                continue
            scope = w["scope"].value()
            rows.append({
                "Switches": f"{first}+{second}",
                "Bank": "All" if scope == "All banks" else scope.split()[0],
                "Run_Bank": w["bank"].value().split()[0],
                "Run_Button": w["button"].value(),
                "Run_List": w["list"].value(),
            })
        self.df_combos = pd.DataFrame(rows, columns=COMBO_COLUMNS)

    # --- MIDI Map tab --------------------------------------------------------------
    MIDI_MAP_IN = list(MIDI_MAP_TYPES)
    MIDI_MAP_OUT = list(MIDI_MAP_OUT_TYPES)

    def _setup_midi_map_tab(self):
        tab = self.tabview.tab("MIDI Map")
        Help(
            tab,
            "What a computer sends over USB, turned into what the device on the DIN output wants.",
            "Each entry matches a message by type, channel, number and a range of values, and sends "
            "another in its place on the DIN output: another type, channel or number, the value "
            "range scaled onto another (from 127 to 0 turns it round, one value alone sends that "
            "value always). Or it runs a button's list, as a Macro does, on USB and DIN like a press; "
            "a Note Off or a value below 64 runs it with its toggles off. Nothing only stops the "
            "message. Every entry that matches acts, so one message can make several. A message an "
            "entry took goes on as it came only if one of them says so, and what the entries make "
            "goes out whether USB thru is on or not. Empty: any channel, any number, the same. "
            f"Up to {MIDI_MAP_COUNT} entries; needs firmware 0.90.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        self.midi_map_frame = ctk.CTkScrollableFrame(tab)
        self.midi_map_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(anchor="w", padx=10, pady=(0, 10))
        self.midi_map_add = ctk.CTkButton(bar, text="Add an entry", width=120, command=self._add_midi_map_row)
        self.midi_map_add.pack(side="left")

    def populate_midi_map(self):
        for w in self.midi_map_frame.winfo_children():
            w.destroy()
        self.midi_map_widgets = []
        if self.df_midi_map is not None:
            for _, r in self.df_midi_map.iterrows():
                if clean(r.get("In_Type")):
                    self._midi_map_row(r)
        self.midi_map_add.configure(state="normal" if len(self.midi_map_widgets) < MIDI_MAP_COUNT else "disabled")

    def _midi_map_row(self, r):
        """Two lines per entry, what it matches and what it becomes, each field
        with its name beside it, so the tab fits the window."""
        i = len(self.midi_map_widgets) + 1
        box = ctk.CTkFrame(self.midi_map_frame, fg_color="transparent")
        box.pack(fill="x", pady=(6, 4))
        lines = [ctk.CTkFrame(box, fg_color="transparent") for _ in range(2)]
        for line in lines:
            line.pack(fill="x", anchor="w")
        channels = [str(c) for c in range(1, 17)]
        pick = lambda names, text: next((n for n in names if n.upper() == clean(text).upper()), names[0])
        in_type = pick(self.MIDI_MAP_IN, r.get("In_Type"))
        out_type = pick(self.MIDI_MAP_OUT, clean(r.get("Out_Type")) or in_type)
        one, two = lines
        # The second line shows the message's fields or the list's, by its type
        message = ctk.CTkFrame(two, fg_color="transparent")
        run = ctk.CTkFrame(two, fg_color="transparent")
        w = {
            "In_Type": Option(one, self.MIDI_MAP_IN, in_type, width=100),
            "In_Channel": Option(one, ["Any"] + channels, clean(r.get("In_Channel")) or "Any", width=70),
            "In_Number": IntEntry(one, 0, 127, r.get("In_Number"), width=50),
            "In_Min": IntEntry(one, 0, 127, r.get("In_Min"), width=45),
            "In_Max": IntEntry(one, 0, 127, r.get("In_Max"), width=45),
            "Out_Type": Option(two, self.MIDI_MAP_OUT, out_type, width=100),
            "Out_Channel": Option(message, ["Same"] + channels, clean(r.get("Out_Channel")) or "Same", width=70),
            "Out_Number": IntEntry(message, 0, 127, r.get("Out_Number"), width=50),
            "Out_Min": IntEntry(message, 0, 127, r.get("Out_Min"), width=45),
            "Out_Max": IntEntry(message, 0, 127, r.get("Out_Max"), width=45),
            "Run_Bank": IntEntry(run, 0, 31, r.get("Run_Bank"), width=45),
            "Run_Button": Option(run, list(BUTTON_IDS), clean(r.get("Run_Button")).upper(), width=60),
            "Run_List": Option(run, self.COMBO_LISTS, clean(r.get("Run_List")).title(), width=85),
            "Keep": Check(two, text="also as it came", checked=is_yes(r.get("Keep"))),
        }
        ctk.CTkLabel(one, text=f"{i:>2}  When", width=80, anchor="w", font=BOLD).pack(side="left")
        ctk.CTkLabel(two, text="    Becomes", width=80, anchor="w", font=BOLD).pack(side="left")
        layout = [("", "In_Type"), ("ch", "In_Channel"), ("number", "In_Number"), ("values", "In_Min"),
                  ("to", "In_Max"), ("", "Out_Type"), ("ch", "Out_Channel"), ("number", "Out_Number"),
                  ("values", "Out_Min"), ("to", "Out_Max"), ("bank", "Run_Bank"),
                  ("button", "Run_Button"), ("list", "Run_List")]
        for text, key in layout:
            if text:
                ctk.CTkLabel(w[key].master, text=text, text_color=MUTED).pack(side="left", padx=(8, 3))
            w[key].pack(side="left", padx=(0, 2))
        ctk.CTkButton(one, text="Remove", width=70, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=lambda: self._remove_midi_map_row(w)).pack(side="left", padx=(16, 0))

        def show(kind):
            message.pack_forget()
            run.pack_forget()
            w["Keep"].pack_forget()
            if kind == "Run":
                run.pack(side="left")
            elif kind != "Nothing":
                message.pack(side="left")
            w["Keep"].pack(side="left", padx=(12, 0))

        def picked(kind):
            if kind == "Run" and not w["Run_Bank"].value():
                w["Run_Bank"].insert(0, "0")    # a Run needs a bank, and an entry that was not one has none
            show(kind)

        w["Out_Type"].configure(command=picked)
        show(out_type)
        self.midi_map_widgets.append(w)

    def _add_midi_map_row(self):
        self.apply_midi_map_changes()
        rows = [] if self.df_midi_map is None else self.df_midi_map.to_dict("records")
        rows.append({"In_Type": "PC", "Out_Type": "CC", "Out_Number": "0", "Keep": "N"})
        self.df_midi_map = pd.DataFrame(rows, columns=MIDI_MAP_COLUMNS).astype(object)
        self.populate_midi_map()

    def _remove_midi_map_row(self, widgets):
        self.midi_map_widgets.remove(widgets)
        self.apply_midi_map_changes()
        self.populate_midi_map()

    def apply_midi_map_changes(self):
        rows = [{k: v.value() for k, v in w.items()} for w in self.midi_map_widgets]
        if self.midi_map_widgets or self.df_midi_map is not None:
            self.df_midi_map = pd.DataFrame(rows, columns=MIDI_MAP_COLUMNS)

    # --- SysEx tab -----------------------------------------------------------------
    # --- Preset names tab ------------------------------------------------------------
    def _setup_preset_names_tab(self):
        tab = self.tabview.tab("Presets")
        Help(
            tab,
            "A name for each program of your device, up to 8 characters.",
            "A label, a bank name or an info line with $N shows the name of the program it stands "
            "for in place of its number: $N on a PCInc button shows the preset you are on, on a PC "
            "button the one it selects. A program with no name shows its number. Needs firmware 1.20.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        self.preset_names_frame = ctk.CTkScrollableFrame(tab)
        self.preset_names_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def populate_preset_names(self):
        for w in self.preset_names_frame.winfo_children():
            w.destroy()
        self.preset_name_widgets = {}
        names = {}
        if self.df_preset_names is not None:
            names = {clean(r.get("Program")): clean_name(r.get("Name")) for _, r in self.df_preset_names.iterrows()}
        columns = 4
        rows = (PRESET_NAME_COUNT + columns - 1) // columns
        for p in range(PRESET_NAME_COUNT):
            r, c = p % rows, p // rows   # down the columns, as a list reads
            ctk.CTkLabel(self.preset_names_frame, text=f"{p:>3}", width=30, font=BOLD).grid(
                row=r, column=2 * c, padx=(10 if c else 0, 4), pady=2, sticky="e")
            entry = TextEntry(self.preset_names_frame, PRESET_NAME_LEN, names.get(str(p), ""), width=110, display=True)
            entry.grid(row=r, column=2 * c + 1, pady=2, sticky="w")
            self.preset_name_widgets[p] = entry

    def apply_preset_names_changes(self):
        if not self.preset_name_widgets:
            return
        rows = [{"Program": str(p), "Name": w.value().strip()}
                for p, w in sorted(self.preset_name_widgets.items()) if w.value().strip()]
        self.df_preset_names = pd.DataFrame(rows, columns=PRESET_NAME_COLUMNS)

    def _setup_sysex_tab(self):
        tab = self.tabview.tab("SysEx")
        Help(
            tab,
            "SysEx messages a SysEx command can send, in hexadecimal as the device manual shows them. "
            "VV is where a value goes, and CS, last, a Roland checksum.",
            "A leading F0 and trailing F7 are optional and added when sending. Up to 23 data bytes, "
            "each 00-7F. A line that cannot be parsed is stored empty and nothing is sent.",
        ).pack(anchor="w", padx=10, pady=(10, 6))
        self.sysex_frame = ctk.CTkScrollableFrame(tab)
        self.sysex_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def populate_sysex(self):
        for w in self.sysex_frame.winfo_children():
            w.destroy()
        self.sysex_widgets = {}
        rows = {clean(r.get("Index")): r for _, r in self.df_sysex.iterrows()}
        for i in range(SYSEX_STRING_COUNT):
            line = ctk.CTkFrame(self.sysex_frame, fg_color="transparent")
            line.pack(fill="x", pady=2)
            ctk.CTkLabel(line, text=f"{i:>2}", width=24, font=BOLD).pack(side="left")
            src = rows.get(str(i))
            entry = TextEntry(line, 80, clean(src.get("Bytes")) if src is not None else "", width=520)
            entry.configure(font=FONT_MONO)       # the bytes line up, as in the device's manual
            entry.pack(side="left", padx=6)
            status = ctk.CTkLabel(line, text="", text_color=MUTED, width=160, anchor="w", justify="left",
                                  wraplength=360)
            status.pack(side="left")
            self.sysex_widgets[i] = (entry, status)
            entry.bind("<KeyRelease>", lambda _e, n=i: self._sysex_status(n))
            self._sysex_status(i)

    def _sysex_status(self, i):
        entry, status = self.sysex_widgets[i]
        text = entry.value().strip()
        if not text:
            status.configure(text="", text_color=MUTED)
            return
        problem = sysex_problem(text)
        if problem:
            status.configure(text=problem, text_color=WARN)
            return
        data = parse_sysex_bytes(text)
        extras = (["a value"] if SYSEX_VALUE in data else []) + (["checksum"] if data[-1] > SYSEX_VALUE else [])
        status.configure(text=f"{len(data)} bytes" + "".join(f", {e}" for e in extras), text_color=MUTED)

    def apply_sysex_changes(self):
        if self.df_sysex is None:
            return
        rows = [{"Index": str(i), "Bytes": w[0].value().strip()}
                for i, w in sorted(self.sysex_widgets.items())]
        if rows:
            self.df_sysex = pd.DataFrame(rows)

    # --- Saving / device -----------------------------------------------------------
    def _collect(self):
        """Pull every tab's widgets into the DataFrames."""
        self.apply_button_changes(silent=True)
        self.apply_bank_enter_changes()
        self.apply_bank_switch_changes()
        self.apply_setlist_changes()
        self.apply_combo_changes()
        self.apply_midi_map_changes()
        self.apply_preset_names_changes()
        self.apply_channel_ports_changes()
        self.apply_power_on_changes()
        self.apply_sysex_changes()
        for idx, w in self.global_widgets.items():
            self.df_global.at[idx, "Value"] = w.value()
        self.apply_bank_changes()
        for i, w in self.exp_widgets.items():
            self.df_exp.at[i, "Min_ADC"] = w["min"].value() or "80"
            self.df_exp.at[i, "Max_ADC"] = w["max"].value() or "3900"
            self.df_exp.at[i, "Curve"] = w["curve"].value()
            self.df_exp.at[i, "Invert"] = w["invert"].value()
            self.df_exp.at[i, "Channel"] = w["channel"].value()
            self.df_exp.at[i, "Toe_Button"] = w["toe_button"].value()
            self.df_exp.at[i, "Heel_Button"] = w["heel_button"].value()
            self.df_exp.at[i, "Toe_Level"] = w["toe_level"].value() or "120"
            self.df_exp.at[i, "Heel_Level"] = w["heel_level"].value() or "7"
            self.df_exp.at[i, "Out_Min"] = w["out_min"].value() or "0"
            self.df_exp.at[i, "Out_Max"] = w["out_max"].value() or "127"
            self.df_exp.at[i, "Auto_Button"] = w["auto_button"].value()
            self.df_exp.at[i, "Auto_Off_ms"] = w["auto_off"].value() or "500"
            self.df_exp.at[i, "Output"] = w["output"].value()
            self.df_exp.at[i, "Send_On_Bank"] = w["send_on_bank"].value()
            self.df_exp.at[i, "Takeover"] = w["takeover"].value()
            self.df_exp.at[i, "Display"] = w["display"].value()
            self.df_exp.at[i, "Middle_Points"] = " ".join(w["middle"].value().replace(",", " ").split())
            for k in range(1, 4):
                self.df_exp.at[i, f"Box_{k}"] = w[f"box_{k}"].value()
            if w["output"].value() == "Zones":
                self.df_exp.at[i, "Zones"] = " ".join(w[f"zone_{k + 1}"].value()
                                                      for k in range(int(w["zones"].value())))

    def apply_bank_changes(self):
        """Bank names and per bank expression settings back into their frames."""
        for idx, (large, small) in self.bank_widgets.items():
            self.df_banks.at[idx, "Bank_Name_Large"] = large.value()
            self.df_banks.at[idx, "Bank_Info_Small"] = small.value()

        def cc(text):
            text = text.strip()
            if text.lower() in ("", "default"):
                return ""
            for word in ("Off", "Speed", "Tempo", "Wheel", "Arrows"):
                if text.lower() == word.lower():
                    return word
            try:
                return str(max(0, min(127, int(float(text)))))
            except ValueError:
                return ""

        def channel(text):
            return "" if text in ("", "Default") else text

        for idx, widgets in self.bank_exp_widgets.items():
            for field, w in widgets.items():
                kind = field.split("_")[1]
                text = w.value()
                if kind == "CC":
                    text = cc(text)
                elif kind == "Channel":
                    text = channel(text)
                self.df_bank_exp.at[idx, field] = text

    def _write_csv(self, path):
        write_config_csv(
            path,
            self.df_global,
            self.df_banks,
            self.df_buttons,
            df_long_press=self.df_long,
            df_double_press=self.df_double,
            df_expression=self.df_exp,
            df_bank_enter=self.df_enter,
            df_sysex=self.df_sysex,
            df_bank_switch=self.df_bank_switch,
            df_setlist=self.df_setlist,
            df_bank_expression=self.df_bank_exp,
            df_combos=self.df_combos,
            df_midi_map=self.df_midi_map,
            df_preset_names=self.df_preset_names,
            df_channel_ports=self.df_channel_ports,
            df_power_on=self.df_power_on,
        )

    def _config_text(self):
        """The configuration as it would be saved now, to tell whether it changed."""
        if self.df_global is None:
            return None
        self._collect()
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            self._write_csv(tmp)
            with open(tmp, encoding="utf-8") as f:
                return f.read()
        finally:
            os.remove(tmp)

    def _unsaved(self):
        return self.saved_text is not None and self._config_text() != self.saved_text

    def _may_discard(self, action):
        """True when there are no unsaved changes, or the user lets them go."""
        if not self._unsaved():
            return True
        return messagebox.askyesno(
            action, "The configuration has changes that are not saved. Discard them?")

    def _ask_save_path(self):
        initial = self.loaded_name or "my_config.csv"
        if not self.current_csv_path and self.loaded_name:
            initial = "my_" + self.loaded_name
        return filedialog.asksaveasfilename(
            title="Save configuration as", defaultextension=".csv",
            initialfile=initial, filetypes=[("CSV Files", "*.csv")])

    def save_csv(self, path=None):
        path = path or self.current_csv_path or self._ask_save_path()
        if not path:
            return False
        if is_reference_csv(path):
            messagebox.showerror(
                "Save", f"{os.path.basename(path)} comes with the tools and is kept as it is. "
                "Choose another name or folder.")
            return False
        try:
            self._collect()
            self._write_csv(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Could not save CSV: {e}")
            return False
        self.current_csv_path = path
        self.loaded_name = os.path.basename(path)
        self._show_file()
        self.saved_text = self._config_text()
        problem = self._pack_problem(path)
        if problem:
            messagebox.showwarning(
                "CSV Saved", f"Saved, but it cannot be flashed until this is fixed:\n\n{problem}")
        else:
            messagebox.showinfo("Success", "CSV Saved Successfully!")
        return True

    def cheat_sheet(self):
        """The configuration as a page to print, opened in the browser."""
        if self.df_global is None:
            messagebox.showwarning("Warning", "Please load a CSV file first.")
            return
        self._collect()
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            self._write_csv(tmp)
            page = cheat_sheet(read_config_csv(tmp), DeviceContext.chosen)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cheat Sheet", f"No cheat sheet: the configuration has a mistake.\n\n{e}")
            return
        finally:
            os.remove(tmp)
        name = re.sub(r"[^\w-]+", "_", os.path.splitext(self.loaded_name or "configuration")[0])
        out = os.path.join(tempfile.gettempdir(), f"{name}-cheat-sheet.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        webbrowser.open("file://" + out)

    @staticmethod
    def _pack_problem(path):
        """What stops the CSV at ``path`` from being packed, or None."""
        try:
            pack_sections(read_config_csv(path))
        except ValueError as e:
            return str(e)
        return None

    # Lines of changes shown before a write; the rest are counted
    CHANGES_SHOWN = 20

    def _changes_on_pedal(self, path):
        """What writing the CSV at ``path`` changes in the slot, read from the
        pedal: Diff_Config.py's lines, or why the pedal could not be read.
        Before them, what the pedal's firmware is too old for (#257)."""
        try:
            # The reading is kept, so the write can be undone (#214)
            p = self._run_tool("Diff_Config.py", path, "--keep", history_dir(), *self._slot_args())
        except Exception as e:  # noqa: BLE001
            return f"Could not compare with the pedal: {e}"
        said = p.stderr.splitlines()
        start = next((i for i, line in enumerate(said) if line.startswith(TOO_OLD)), None)
        if start is not None:
            end = said.index(ADVICE, start)
            old = [said[start]] + [f"\u2022 {line[2:]}" for line in said[start + 1:end]] + [ADVICE]
            return "\n".join(old) + "\n\n" + self._change_lines(p, path)
        return self._change_lines(p, path)

    def _change_lines(self, p, path):
        lines = p.stdout.strip().splitlines()
        if p.returncode not in (0, 1) or not lines:
            return "Could not read the pedal to say what changes. " + " ".join(lines)
        if len(lines) == 1:
            return lines[0]
        head, changes = lines[0].replace(path, "these settings"), lines[1:-1]
        if len(changes) > self.CHANGES_SHOWN:
            more = len(changes) - self.CHANGES_SHOWN
            changes = changes[:self.CHANGES_SHOWN] + [f"… and {more} more"]
        return "\n".join([head] + [f"• {c}" for c in changes] + [lines[-1]])

    def save_csv_as(self):
        path = self._ask_save_path()
        if path:
            self.save_csv(path)

    def _slot_args(self):
        """--slot for the device tools, unless the pedal's active slot is wanted."""
        choice = self.slot_selector.get()
        return [] if choice == "Active" else ["--slot", choice]

    def _run_tool(self, script, *args):
        self._live_disconnect()
        cmd = [sys.executable, os.path.join(HERE, script), *args]
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        return subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo)

    def read_device(self):
        save_path = filedialog.asksaveasfilename(
            title="Save device configuration as",
            defaultextension=".csv",
            initialfile="device_config.csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not save_path:
            return
        try:
            p = self._run_tool("Flash_to_CSV.py", save_path, *self._slot_args())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run read script: {e}")
            return
        if p.returncode != 0:
            detail = (p.stdout + "\n" + p.stderr).strip()
            messagebox.showerror("Read Error", detail or f"Exit code {p.returncode}")
            return
        self.load_csv(save_path)
        self._pedal_holds(self.slot_selector.get())
        messagebox.showinfo("Read Complete", p.stdout.strip().splitlines()[-1])

    def backup_slots(self):
        parent = filedialog.askdirectory(title="Folder to put the backup in")
        if not parent:
            return
        folder = os.path.join(parent, datetime.datetime.now().strftime("midi-commander-backup-%Y%m%d-%H%M%S"))
        try:
            p = self._run_tool("Backup_Slots.py", "backup", folder)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run backup script: {e}")
            return
        detail = (p.stdout + "\n" + p.stderr).strip()
        if p.returncode != 0:
            messagebox.showerror("Backup Error", detail or f"Exit code {p.returncode}")
            return
        saved = [l.strip() for l in p.stdout.splitlines() if l.strip().startswith("saved ")]
        messagebox.showinfo("Backup Complete", "\n".join(saved + ["", p.stdout.strip().splitlines()[-1]]))

    def restore_slots(self):
        folder = filedialog.askdirectory(title="Backup folder to restore")
        if not folder:
            return
        found = sorted(n for n in os.listdir(folder) if re.match(r"^slot[1-4]\.csv$", n, re.IGNORECASE))
        if not found:
            messagebox.showwarning("Restore", "That folder holds no slot1.csv to slot4.csv.")
            return
        if not messagebox.askyesno(
            "Restore Backup",
            "Write these files to the matching slots of the pedal, replacing what they hold?\n\n"
            + "\n".join(found)
            + "\n\nSlots with no file are left as they are. The pedal restarts at the end.",
        ):
            return
        try:
            p = self._run_tool("Backup_Slots.py", "restore", folder, "--yes")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run restore script: {e}")
            return
        self._pedal_erased(p.stdout)
        if p.returncode != 0:
            detail = (p.stdout + "\n" + p.stderr).strip()
            messagebox.showerror("Restore Error", detail[-1500:] or f"Exit code {p.returncode}")
            return
        lines = [l.strip() for l in p.stdout.strip().splitlines()]
        left_out = list(dict.fromkeys(l for l in lines if l.startswith("WARNING: ")))
        if left_out:        # an older firmware than the backup's: not all of it went in
            messagebox.showwarning("Restore Complete", "\n\n".join([lines[-1]] + left_out))
        else:
            messagebox.showinfo("Restore Complete", lines[-1])

    def previous_versions(self):
        """What the slots held before the last writes, as kept by each write:
        open one, or write it back to its slot (#214)."""
        found = versions()
        win = ctk.CTkToplevel(self)
        win.title("Previous Versions of the Slots")
        win.transient(self)
        ctk.CTkLabel(
            win, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=520,
            text=f"Before each write the configurator keeps what the slot held, the last {KEEP} "
                 "of each slot. Write one back to undo a write, or open it to look first.",
        ).pack(padx=16, pady=(14, 8), anchor="w")
        rows = ctk.CTkScrollableFrame(win, width=520, height=min(320, 44 * max(1, len(found))),
                                      fg_color=CARD_RAISED, corner_radius=10)
        rows.pack(padx=16, pady=4, fill="both", expand=True)
        rows.grid_columnconfigure(1, weight=1)
        if not found:
            ctk.CTkLabel(rows, text_color=MUTED, text="None yet: the first write to the pedal keeps one.").grid(
                row=0, column=0, padx=10, pady=10, sticky="w")

        def use(version, write):
            if not self._may_discard("Previous Versions"):
                return
            win.destroy()
            self.load_csv(version["path"])
            if write:
                self.slot_selector.set(CONFIG_SLOT_NAMES[version["slot"]])
                self.flash_device()

        for i, v in enumerate(found):
            ctk.CTkLabel(rows, text=f"Slot {v['slot'] + 1}", font=FONT_HEADING).grid(
                row=i, column=0, padx=(10, 8), pady=4, sticky="w")
            ctk.CTkLabel(rows, text=f"{v['name'] or 'Unnamed'}   {v['when']:%d %b %Y, %H:%M}", anchor="w").grid(
                row=i, column=1, pady=4, sticky="w")
            ctk.CTkButton(rows, text="Open", width=70, fg_color=FIELD, hover_color=FIELD_HOVER,
                          command=lambda v=v: use(v, False)).grid(row=i, column=2, padx=4, pady=4)
            ctk.CTkButton(rows, text=f"Write Back to Slot {v['slot'] + 1}", width=150,
                          command=lambda v=v: use(v, True)).grid(row=i, column=3, padx=(4, 10), pady=4)

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(padx=16, pady=(8, 14), fill="x")
        ctk.CTkButton(buttons, text="Close", width=100, command=win.destroy).pack(side="right")

        def show_folder():
            folder = history_dir()
            os.makedirs(folder, exist_ok=True)
            if sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            elif os.name == "nt":
                os.startfile(folder)  # noqa: S606
            else:
                subprocess.Popen(["xdg-open", folder])

        ctk.CTkButton(buttons, text="Show the Folder", width=130, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=show_folder).pack(side="left")
        win.grab_set()

    def _read_newest(self):
        """Start reading the latest release in the background, once."""
        if self.newest_read is not None:
            return
        self.newest_read = "reading"

        def work():
            try:
                self.newest = firmware_release.latest_release()
            except firmware_release.ReleaseError:
                self.newest = None
            self.newest_read = "read"
        threading.Thread(target=work, daemon=True).start()

    def _offer_update(self, tries=40):
        """Once a pedal is connected, and once per session: offer the newest
        firmware when the pedal runs an older one."""
        if self.newest_read != "read":
            if tries:
                self.after(250, self._offer_update, tries - 1)
            return
        if (self.update_offered or self.live is None or not self.newest
                or not firmware_release.version_behind(self.pedal_version, self.newest["version"])):
            return
        self.update_offered = True
        if messagebox.askyesno(
            "Newer Firmware",
            f"Firmware {self.newest['version']} is out; the pedal runs {self.pedal_version}.\n\n"
            "Update it now? It is downloaded from the project's releases on GitHub, the "
            "configurations stay, and it takes about half a minute.",
        ):
            self.update_firmware(self.newest)

    def update_firmware(self, release=None):
        """Flash the newest release, downloaded, or a .dfu file chosen."""
        if release is None:
            if self.newest_read != "read":
                try:
                    self.newest = firmware_release.latest_release()
                except firmware_release.ReleaseError:
                    self.newest = None
                self.newest_read = "read"
            if self.newest:
                runs = f"; the pedal runs {self.pedal_version}" if self.pedal_version else ""
                choice = messagebox.askyesnocancel(
                    "Update Firmware",
                    f"The newest firmware is {self.newest['version']}{runs}.\n\n"
                    "Yes downloads it from the project's releases on GitHub and flashes it; "
                    "No lets you choose a .dfu file instead.",
                )
                if choice is None:
                    return
                if choice:
                    release = self.newest
        if release is not None:
            try:
                path = str(firmware_release.download(release, tempfile.mkdtemp(prefix="midi-commander-")))
                check_image(path)
            except (firmware_release.ReleaseError, UpdateError, OSError) as e:
                messagebox.showerror("Update Firmware", f"{release['name']} could not be downloaded:\n{e}")
                return
        else:
            path = filedialog.askopenfilename(
                title="Firmware to flash",
                filetypes=[("DFU images", "*.dfu"), ("All files", "*.*")],
            )
            if not path:
                return
            try:
                size = check_image(path)
            except UpdateError as e:
                messagebox.showerror("Update Firmware", f"Not flashing {os.path.basename(path)}:\n{e}")
                return
            if not messagebox.askyesno(
                "Update Firmware",
                f"Flash {os.path.basename(path)} ({size} bytes) to the pedal?\n\n"
                "With firmware 0.58 or later on it the pedal restarts in DFU mode by itself; "
                "older firmware needs Bank Down and D held while switching it on first. "
                "The configuration is left as it is. This takes about half a minute.",
            ):
                return
        try:
            p = self._run_tool("Update_Firmware.py", path, "--yes")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run update script: {e}")
            return
        detail = (p.stdout + "\n" + p.stderr).strip()
        if p.returncode != 0:
            messagebox.showerror("Update Error", detail[-1500:] or f"Exit code {p.returncode}")
            return
        messagebox.showinfo("Update Complete", p.stdout.strip().splitlines()[-1])

    def banner_text(self):
        """The power on banner's own text, which the pedal keeps outside the
        configurations (firmware 0.63): read it, then edit, clear or keep it."""
        try:
            p = self._run_tool("Send_Text.py", "--banner")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run Send_Text.py: {e}")
            return
        if p.returncode != 0:
            messagebox.showerror("Banner Text", (p.stdout + p.stderr).strip() or f"Exit code {p.returncode}")
            return
        current = p.stdout.rstrip("\n")
        if current.startswith("(no text"):
            current = ""

        win = ctk.CTkToplevel(self)
        win.title("Banner Text")
        win.transient(self)
        ctk.CTkLabel(
            win, font=FONT_SMALL, text_color=MUTED, justify="left", wraplength=460,
            text=f"Up to {BANNER_TEXT_MAX} characters: a band, a show, a phone number in case the "
                 "pedal is lost. It crosses the display at power on when Boot_Banner is on, in "
                 "place of the configuration's name, and it belongs to the pedal: it stays "
                 "whatever configuration is loaded and through firmware updates. Empty shows "
                 "the name again.",
        ).pack(padx=16, pady=(14, 8), anchor="w")
        entry = ctk.CTkEntry(win, width=460)
        entry.insert(0, current)
        entry.pack(padx=16, pady=4)
        count = ctk.CTkLabel(win, font=FONT_SMALL, text_color=MUTED)
        count.pack(padx=16, anchor="e")

        def update_count(*_):
            n = len(entry.get().rstrip())
            count.configure(text=f"{n} / {BANNER_TEXT_MAX}", text_color=DANGER if n > BANNER_TEXT_MAX else MUTED)

        entry.bind("<KeyRelease>", update_count)
        update_count()

        def store(text):
            try:
                banner_sysex(text)
            except ValueError as e:
                messagebox.showerror("Banner Text", str(e), parent=win)
                return
            q = self._run_tool("Send_Text.py", "--banner", text)
            if q.returncode != 0:
                messagebox.showerror("Banner Text", (q.stdout + q.stderr).strip(), parent=win)
                return
            win.destroy()
            messagebox.showinfo("Banner Text", f"The pedal now holds:\n{q.stdout.strip()}")

        buttons = ctk.CTkFrame(win, fg_color="transparent")
        buttons.pack(padx=16, pady=(8, 14), fill="x")
        ctk.CTkButton(buttons, text="Store", width=100, command=lambda: store(entry.get())).pack(side="right")
        ctk.CTkButton(buttons, text="Clear", width=100, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=lambda: store("")).pack(side="right", padx=8)
        ctk.CTkButton(buttons, text="Cancel", width=100, fg_color=FIELD, hover_color=FIELD_HOVER,
                      command=win.destroy).pack(side="left")
        win.grab_set()
        entry.focus_set()

    def flash_device(self):
        if self.df_global is None:
            messagebox.showwarning("Warning", "Please load a CSV file first.")
            return
        self._collect()
        fd, tmp = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            self._write_csv(tmp)
        except Exception as e:  # noqa: BLE001
            os.remove(tmp)
            messagebox.showerror("Error", f"Could not save CSV before flashing: {e}")
            return

        # Packed here first, so a mistake in the configuration is shown as
        # such and not as a problem with the MIDI port
        problem = self._pack_problem(tmp)
        if problem:
            os.remove(tmp)
            messagebox.showerror("Flash Device", f"Nothing was flashed: the configuration has a mistake.\n\n{problem}")
            return

        changes = self._changes_on_pedal(tmp)
        cut = bank_select.warning(read_config_csv(tmp))
        if cut:
            changes = "\n".join(cut).replace("\n- ", "\n\u2022 ") + "\n\n" + changes
        with open(tmp, encoding="utf-8") as f:
            sent = f.read()      # what goes to the pedal
        if self.current_csv_path:
            question = (f"Save the current settings to {os.path.basename(self.current_csv_path)} "
                        "and flash them?")
        elif self.loaded_name and NAME_OF_KEPT.match(self.loaded_name):
            question = ("Flash the current settings? They are not saved to a file: "
                        f"{self.loaded_name} is a previous version of a slot and stays as it is.")
        elif self.loaded_name in MADE_HERE:
            question = "Flash the current settings? They are not saved to a file."
        else:
            question = ("Flash the current settings? They are not saved to a file: "
                        f"{self.loaded_name or 'this file'} comes with the tools and stays as it is.")
        if not messagebox.askyesno("Flash Device", f"{changes}\n\n{question}"):
            os.remove(tmp)
            return

        path = tmp
        if self.current_csv_path:
            try:
                self._write_csv(self.current_csv_path)
            except Exception as e:  # noqa: BLE001
                os.remove(tmp)
                messagebox.showerror("Error", f"Could not save CSV before flashing: {e}")
                return
            self.saved_text = self._config_text()

        try:
            p = self._run_tool("CSV_to_Flash.py", path, "--yes", *self._slot_args())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Error", f"Failed to run flash script: {e}")
            return
        finally:
            if tmp:
                os.remove(tmp)

        if p.returncode == 0:
            if "WARNING: " in p.stdout:      # part of it is not on the pedal: what is, is not known
                self.on_pedal = None
                self._recount(self._config_text())
            else:
                self._pedal_holds(self.slot_selector.get(), sent)
            messagebox.showinfo(
                "Flash Success", "Flash Complete!\nSettings have been written to the device."
            )
            return

        self._pedal_erased(p.stdout)
        with open(os.path.join(HERE, "flash_error.log"), "w", encoding="utf-8") as f:
            f.write(f"Output:\n{p.stdout}\n\nError:\n{p.stderr}")

        out = (p.stdout + p.stderr).lower()
        if p.returncode == 2:
            msg = "The configuration has a mistake:\n\n" + p.stdout.strip().removeprefix("ERROR: ")
        elif "no matching midi device" in out or "no midi" in out:
            msg = "Midi Commander not found or disconnected.\nPlease check the USB connection."
        elif "stopped responding" in out:
            msg = "The device stopped responding while flashing. Power cycle it and try again."
        elif "could not write its flash" in out or "could not erase its flash" in out:
            msg = ("The pedal could not write its flash, so the slot is incomplete. "
                   "Flash it again; if it keeps failing, switch the pedal off and on first.")
        elif "in the middle of the write" in out:
            msg = ("The pedal was unplugged, or stopped answering, in the middle of the write, so the "
                   "slot is incomplete. Switch the pedal off and on and flash it again. What the slot "
                   "held before is in Previous Versions of the Slots.")
        else:
            msg = (
                "Failed to access MIDI device.\n\nMost likely, the device is being used by "
                "another application (DAW, Chrome, etc).\n\nPlease close other MIDI "
                "applications and try again."
            )
        msg += f"\n\n(Technical details: exit code {p.returncode})"
        if p.stderr.strip():
            msg += f"\nError: {p.stderr.strip()[:200]}"
        messagebox.showerror("Flash Error", msg)


if __name__ == "__main__":
    app = MidiCommanderGUI()
    app.mainloop()
    sys.stdout.flush()
    os._exit(0)
