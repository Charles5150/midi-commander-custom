"""A configuration with nothing in it yet, for a device with no template: every
bank and button there to fill in, the settings as the templates have them."""

import os
import tempfile

import pandas as pd

from lib.binaryUnpacker import CMD_FIELDS, SLOT_NAMES
from lib.configCsv import read_config_csv, write_sections
from lib.configPacker import (
    empty_bank_enter_settings, empty_bank_expression_settings, empty_bank_switch_settings,
    empty_double_press_settings, empty_expression_settings, empty_long_press_settings, empty_sysex_strings,
)
from lib.flashLayout import BUTTON_IDS, GLOBAL_DEFAULTS, NUM_BANKS

# Where the templates and the defaults differ
SETTINGS = {"LED_Rest_Brightness": "25", "Bank_Jump_Step": "10"}


def blank_button_rows():
    """One row per bank/button with every column present and empty."""
    columns = ["Bank_Number", "Button_Identifier", "Label"]
    for slot in SLOT_NAMES:
        columns += [f"{slot}_{f}" for f in CMD_FIELDS]
    columns += ["Light_Mode", "Group", "Momentary_Hold", "Tempo_Flash", "Global",
                "Reset_On_Bank", "Instant_Press", "Reload_When_Lit"]
    columns += [f"{slot}_KeyMode_(Key)" for slot in SLOT_NAMES]

    rows = []
    for bank in range(NUM_BANKS):
        for btn in BUTTON_IDS:
            row = {c: "" for c in columns}
            row.update(
                {
                    "Bank_Number": str(bank),
                    "Button_Identifier": btn,
                    "Label": "",
                    "Light_Mode": "Normal",
                }
            )
            for slot in SLOT_NAMES:
                row[f"{slot}_Toggle_(CC/PB/Note)"] = "N"
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def blank_sections(name="NEW") -> dict:
    """The sections of a blank configuration, as read_config_csv gives them."""
    settings = {**GLOBAL_DEFAULTS, **SETTINGS, "ConfigName": name}
    sections = {
        "Global_Settings": pd.DataFrame(settings.items(), columns=["Label", "Value"]),
        "Bank_Naming": pd.DataFrame(
            [{"Bank_Number": str(b), "Bank_Name_Large": "", "Bank_Info_Small": ""} for b in range(NUM_BANKS)]),
        "Button_Settings": blank_button_rows(),
        "LongPress_Settings": empty_long_press_settings(),
        "DoublePress_Settings": empty_double_press_settings(),
        "Expression_Settings": empty_expression_settings(),
        "BankEnter_Settings": empty_bank_enter_settings(),
        "SysEx_Strings": empty_sysex_strings(),
        "BankSwitch_Settings": empty_bank_switch_settings(),
        "BankExpression_Settings": empty_bank_expression_settings(),
    }
    # Through a CSV and back, as an opened file's
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "blank.csv")
        write_sections(path, sections, "")
        return read_config_csv(path)
