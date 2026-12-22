/*
 * flash_midi_settings.h
 *
 *  Created on: 12 Jul 2021
 *      Author: D Harvie
 */

#ifndef INC_FLASH_MIDI_SETTINGS_H_
#define INC_FLASH_MIDI_SETTINGS_H_

#include "main.h"
#include <stdbool.h>

extern uint8_t *pSwitchCmds;
extern uint8_t *pGlobalSettings;
extern uint8_t *pBankStrings;
extern uint8_t *pButtonLedModes;
extern uint8_t *pButtonLabels;
extern uint8_t *pLongPressCmds;	// Second command set per button, same layout as pSwitchCmds
extern uint8_t *pDoublePressCmds;	// Third command set per button, in the slot's extension area
extern uint8_t *pExpSettings;	// Expression pedal calibration, EXP_SETTINGS_STRIDE bytes per pedal
extern uint8_t *pBankEnterCmds;	// Commands sent when a bank is entered, same shape as one button's list per bank
extern uint8_t *pSysExStrings;	// Table of stored SysEx payloads: [length][up to SYSEX_STRING_MAX data bytes]
extern uint8_t *pBankSwitchCmds;	// Command lists for the Bank Down/Up switches
extern uint8_t *pSetlist;		// Bank numbers in setlist order, 0xFF ends the list
extern uint8_t *pBankExpSettings;	// Expression pedal CC and channel per bank, CFG_BANK_EXP_STRIDE bytes per bank
extern uint8_t *pBankExpRange;	// Expression pedal output range per bank, CFG_BANK_EXP_RANGE_STRIDE bytes per bank
extern uint8_t *pCycleLabels;	// Labels of the states of cycle buttons, BUTTON_LABEL_LEN chars each
extern uint8_t *pCombos;		// Two switch combinations, COMBO_STRIDE bytes each

/*
 * Four command lists, one per switch and press length, in this order:
 *   0 Down short   1 Down long   2 Up short   3 Up long
 * They are global rather than per bank: the switches are navigation, so the
 * same thing should happen wherever you are.
 */
#define BANK_SWITCH_DOWN	(0)
#define BANK_SWITCH_UP		(1)
#define BANK_SWITCH_LISTS	(4)

#define SYSEX_STRING_COUNT	(16)
#define SYSEX_STRING_MAX	(23)	// data bytes, F0 and F7 are added when sending
#define SYSEX_STRING_STRIDE	(SYSEX_STRING_MAX + 1)

/*
 * Per pedal:
 *   [0..1] min ADC (LE)        [2..3] max ADC (LE)
 *   [4]    curve               [5]    invert
 *   [6]    channel (0 = global, 1-16)
 *   [7]    button triggered when the pedal reaches the toe (0-7, 0xFF none)
 *   [8]    button triggered when it returns to the heel (0-7, 0xFF none)
 *   [9]    toe threshold, as a 7-bit value    [10] heel threshold
 *   [11]   lowest value sent (0-127)          [12] highest value sent
 *   [13]   auto-engage button + 1 (0 none)    [14] auto-engage rest, 10 ms units
 *   [15]   what it sends: EXP_OUT_CC, EXP_OUT_PITCHBEND, EXP_OUT_CC14, EXP_OUT_SPEED,
 *          EXP_OUT_WHEEL, EXP_OUT_ARROWS, EXP_OUT_SWITCHES or EXP_OUT_TEMPO, or EXP_OUT_SYSEX
 *          plus the number of the stored SysEx string it sends (1.30), or
 *          EXP_OUT_ZONES plus the number of zones, 2-8 (1.31)
 *   Blank flash (0xFF) means "not set" everywhere. The tools used to write
 *   zeros after byte 10, so a range of 0 to 0 means the full range too.
 *
 *   With EXP_OUT_SWITCHES the jack holds a box of switches, not a pedal, and
 *   [7..9] say what the box's switches 1 to 3 press: 0-7 the command
 *   switches, SW_VIRTUAL_BANK_DOWN or SW_VIRTUAL_BANK_UP, 0xFF nothing. The
 *   toe, heel and auto-engage switches do not apply.
 *
 *   With EXP_OUT_ZONES the travel is cut into 2 to 8 equal zones, and
 *   [7..14] say what entering zone 1 (the heel) to 8 taps: 0-7 the command
 *   switches, 0xFF nothing. Nothing else is sent, and the toe, heel and
 *   auto-engage switches do not apply.
 */
#define EXP_SETTINGS_STRIDE		(16)
#define EXP_CURVE_LINEAR		(0)
#define EXP_CURVE_LOG			(1)
#define EXP_CURVE_EXP			(2)
#define EXP_OUT_CC				(0)	// a 7-bit CC; also blank flash
#define EXP_OUT_PITCHBEND		(1)	// 14-bit Pitch Bend
#define EXP_OUT_CC14			(2)	// 14-bit CC pair: MSB on the CC, LSB on CC + 32
#define EXP_OUT_SPEED			(3)	// no MIDI: the speed of the LFOs and sequences
#define EXP_OUT_WHEEL			(4)	// no MIDI: a mouse wheel turning as fast as the pedal says
#define EXP_OUT_ARROWS			(5)	// no MIDI: the Down (or Up) arrow key, repeated as fast
#define EXP_OUT_SWITCHES		(6)	// no MIDI: a box of up to three switches on the jack (1.10)
#define EXP_OUT_TEMPO			(7)	// no MIDI: the tempo, the range read as BPM (1.60)
#define EXP_OUT_SYSEX			(0x10)	// + 0-15: that stored SysEx string, the value in it (1.30)
#define EXP_OUT_ZONES			(0x20)	// + 2-8: the travel cut into zones, each tapping a switch (1.31)
#define EXP_BOX_SWITCHES		(3)
#define EXP_ZONES_MAX			(8)

#define MIDI_NUM_BANKS			(32)
#define MIDI_NUM_SWITCHES		(8)

// Button labels shown on the display, BUTTON_LABEL_LEN ASCII chars per
// button indexed by (bank * 8 + switch), space padded. Follows the LED table.
// The characters are ASCII, so bit 7 is free, and that of the first one says
// the button goes back to off, and a cycle button to its start, when the bank
// changes. Older configurations always left it at zero; erased flash (0xFF)
// is an empty label and no reset. That of the second one (1.17) makes the
// button's short list go out as it is pressed, even with a long or double
// press list (instant press); erased flash is not. That of the third one
// (1.28) makes the lit toggle button send its list again when pressed, and
// stay on, rather than switch off (reload when lit); erased flash is not.
#define BUTTON_LABEL_LEN		(4)
#define LABEL_RESET_BIT			(0x80)
#define LABEL_INSTANT_BIT		(0x80)
#define LABEL_RELOAD_BIT		(0x80)
// In the fourth character, the flag means CC Off only after a hold.
#define LABEL_OPTION_BIT		(0x80)

// Button LED modes, one byte per button indexed by (bank * 8 + switch).
// Bits 0-1: 0 = Normal, 1 = Reverse, 2 = AlwaysOn. Bit 2: flash at the tempo,
// like a Tap button's LED. Bit 3: global, this button takes everything from
// the same button of the global bank. Bits 4-6: exclusive group, 0 for none.
// Bit 7: momentary when held (a toggle button held past the long press
// threshold goes back to its previous state on release). Erased flash (0xFF)
// reads as Normal with no group, not global, no tempo flash and no momentary
// hold.
#define LED_MODE_NORMAL		(0)
#define LED_MODE_REVERSE	(1)
#define LED_MODE_ALWAYS_ON	(2)
#define LED_MODE_MASK		(0x03)
#define BUTTON_TEMPO_FLASH	(0x04)
#define BUTTON_GLOBAL		(0x08)
#define BUTTON_GROUP_SHIFT	(4)
#define BUTTON_GROUP_MASK	(0x07)
#define BUTTON_MOMENTARY_HOLD	(0x80)


// Number of flash pages reserved for the settings. Pages are 2 kB on the
// STM32F103RE (FLASH_PAGE_SIZE). SLOT_PAGES in python/lib/flashLayout.py,
// which test_roundtrip checks.
#define FLASH_SETTINGS_NO_PAGES	(12)
#define FLASH_SETTINGS_SIZE		(FLASH_SETTINGS_NO_PAGES * FLASH_PAGE_SIZE)

/*
 * Configuration slots. Slot 0 keeps the address the configuration always had,
 * so a pedal that never uses the others behaves exactly as before. The state
 * journal follows it, then slots 1-3, then the power on banner's own text.
 * Nothing goes above 256 kB.
 *
 *   0x08020000  slot 0     12 pages
 *   0x08026000  journal     4 pages
 *   0x08028000  slot 1     12 pages
 *   0x0802E000  slot 2     12 pages
 *   0x08034000  slot 3     12 pages
 *   0x0803A000  banner      1 page
 *   0x0803A800  second extension areas, 2 pages per slot (FLASH_EXT2_ADDR)
 *   0x0803E800  page patch copy 1 page (PATCH_COPY_ADDR)
 *   0x0803F000  page patch log  1 page (PATCH_LOG_ADDR)
 *   0x0803F800  recordings  1 page (FLASH_RECORD_ADDR, see record.c)
 *   0x08040000  end
 *
 * The slots are full to the last byte and so are the global bytes, so newer
 * settings go in the second extension area, which the tools see as the
 * configuration going on after the double press area. With no global byte
 * left to say the tools wrote it, it starts with a marker of its own.
 */
#define CONFIG_SLOTS			(4)
#define FLASH_STATE_PAGES		(4)
#define FLASH_SETTINGS_OFFSET	(1024U * 128U)
#define FLASH_SLOT0_ADDR		(FLASH_BASE + FLASH_SETTINGS_OFFSET)
#define FLASH_STATE_ADDR		(FLASH_SLOT0_ADDR + FLASH_SETTINGS_SIZE)
#define FLASH_SLOTN_ADDR(n)		(FLASH_STATE_ADDR + FLASH_STATE_PAGES * FLASH_PAGE_SIZE + ((n) - 1U) * FLASH_SETTINGS_SIZE)
#define FLASH_BANNER_ADDR		(FLASH_SLOTN_ADDR(CONFIG_SLOTS))

/*
 * Extension area. The double press commands did not fit in the 12 pages of a
 * slot, and slot 0 cannot grow without moving the journal and every other
 * slot. Each slot therefore gets FLASH_DOUBLE_PAGES more pages in the gap
 * between the end of the firmware and slot 0. Nothing above 256 kB is used:
 * pedals exist whose chip reports 256 kB.
 *
 *   0x08003000  firmware, at most 76 kB (the linker scripts enforce it)
 *   0x08016000  slot 0 double press    5 pages
 *   0x08018800  slot 1 double press
 *   0x0801B000  slot 2 double press
 *   0x0801D800  slot 3 double press
 *   0x08020000  slot 0
 *
 * The stock firmware ended at 0x08015E8A, so the area starts out erased on a
 * pedal that ran it. Older firmware or tools may still have left something
 * there, so the firmware only reads a slot's area when its global setting
 * GLOBAL_SETTINGS_DOUBLE_STORED says the tools wrote it.
 *
 * To the tools it is simply the continuation of the configuration: offsets
 * from CFG_DOUBLE_CMDS_OFF (the end of the slot's pages) map to it.
 */
#define CFG_PAGE_SIZE			(2048)
#define FLASH_DOUBLE_PAGES		(5)
#define FLASH_EXT_OFFSET		(1024U * 88U)
#define FLASH_EXT_ADDR(n)		(FLASH_BASE + FLASH_EXT_OFFSET + (n) * FLASH_DOUBLE_PAGES * FLASH_PAGE_SIZE)

#define MIDI_ROM_CMD_SIZE	(4)
#define MIDI_NUM_COMMANDS_PER_SWITCH (10)
#define MIDI_ROM_KEY_STRIDE	(MIDI_NUM_COMMANDS_PER_SWITCH*MIDI_ROM_CMD_SIZE)

/*
 * Configuration layout. Every offset is derived from these sizes, so changing
 * the bank count moves everything consistently. Must match the offsets in
 * python/lib/binaryUnpacker.py.
 *
 *   GLOBAL       global settings + config name
 *   BANK_STRINGS 4 char large name + 8 char small name per bank
 *   CMDS         banks x switches x commands x 4 bytes
 *   LED_MODES    one byte per button
 *   LABELS       BUTTON_LABEL_LEN chars per button
 *   LONG_CMDS    second command set, same size as CMDS
 *   EXP          two pedal calibration records
 *   BANK_ENTER   one command list per bank, sent on entering it
 *   SYSEX        stored SysEx payloads
 *   BANK_SWITCH  the Bank Down/Up command lists
 *   SETLIST      bank numbers in setlist order
 *   BANK_EXP     expression pedal CC and channel per bank
 *   BANK_EXP_RANGE  expression pedal output range per bank
 *   CYCLE_LABELS labels of the states of cycle buttons
 *   COMBOS       two switch combinations
 * After the slot's pages come the double press commands (CFG_DOUBLE_CMDS_OFF)
 * and then the second extension area (CFG_EXT2_OFF), both stored elsewhere.
 */
#define CFG_BUTTONS			(MIDI_NUM_BANKS * MIDI_NUM_SWITCHES)
/*
 * 0..15   individual settings
 * 16..31  ConfigName
 * 32..47  room for new settings; the first is the idle sleep timeout
 */
#define CFG_GLOBAL_SIZE		(48)
#define CFG_BANK_STRING_SIZE	(12)
#define CFG_BANK_STRINGS_SIZE	(MIDI_NUM_BANKS * CFG_BANK_STRING_SIZE)
#define CFG_CMDS_SIZE		(CFG_BUTTONS * MIDI_ROM_KEY_STRIDE)
#define CFG_LED_MODES_SIZE	(CFG_BUTTONS)
#define CFG_LABELS_SIZE		(CFG_BUTTONS * BUTTON_LABEL_LEN)
#define CFG_EXP_SIZE		(2 * EXP_SETTINGS_STRIDE)

#define CFG_BANK_STRINGS_OFF	(CFG_GLOBAL_SIZE)
#define CFG_CMDS_OFF		(CFG_BANK_STRINGS_OFF + CFG_BANK_STRINGS_SIZE)
#define CFG_LED_MODES_OFF	(CFG_CMDS_OFF + CFG_CMDS_SIZE)
#define CFG_LABELS_OFF		(CFG_LED_MODES_OFF + CFG_LED_MODES_SIZE)
#define CFG_LONG_CMDS_OFF	(CFG_LABELS_OFF + CFG_LABELS_SIZE)
#define CFG_EXP_OFF			(CFG_LONG_CMDS_OFF + CFG_CMDS_SIZE)
#define CFG_BANK_ENTER_SIZE	(MIDI_NUM_BANKS * MIDI_ROM_KEY_STRIDE)
#define CFG_BANK_ENTER_OFF	(CFG_EXP_OFF + CFG_EXP_SIZE)
#define CFG_SYSEX_SIZE		(SYSEX_STRING_COUNT * SYSEX_STRING_STRIDE)
#define CFG_SYSEX_OFF		(CFG_BANK_ENTER_OFF + CFG_BANK_ENTER_SIZE)
#define CFG_BANK_SWITCH_SIZE	(BANK_SWITCH_LISTS * MIDI_ROM_KEY_STRIDE)
#define CFG_BANK_SWITCH_OFF	(CFG_SYSEX_OFF + CFG_SYSEX_SIZE)
#define SETLIST_MAX		(32)
#define CFG_SETLIST_SIZE	(SETLIST_MAX)
#define CFG_SETLIST_OFF		(CFG_BANK_SWITCH_OFF + CFG_BANK_SWITCH_SIZE)
/*
 * Expression pedals per bank: [pedal 1 CC, pedal 1 channel, pedal 2 CC, pedal 2
 * channel]. CC 0-127 replaces the pedal's CC in that bank, EXP_TARGET_OFF
 * silences it there, EXP_TARGET_SPEED makes it set the speed of the LFOs
 * and sequences, EXP_TARGET_TEMPO the tempo (1.60), and EXP_TARGET_WHEEL and
 * EXP_TARGET_ARROWS make it scroll;
 * channel 1-16 replaces its channel. Erased flash (0xFF),
 * which is all a configuration written before 0.28 holds here, keeps the
 * pedal's own settings.
 */
#define CFG_BANK_EXP_STRIDE	(4)
#define CFG_BANK_EXP_SIZE	(MIDI_NUM_BANKS * CFG_BANK_EXP_STRIDE)
#define CFG_BANK_EXP_OFF	(CFG_SETLIST_OFF + CFG_SETLIST_SIZE)
/*
 * Expression pedal output range per bank: [pedal 1 lowest, pedal 1 highest,
 * pedal 2 lowest, pedal 2 highest], 0-127 each. Erased flash (0xFF), which is
 * all a configuration written before 0.33 holds here, keeps the pedal's own.
 */
#define CFG_BANK_EXP_RANGE_STRIDE	(4)
#define CFG_BANK_EXP_RANGE_SIZE	(MIDI_NUM_BANKS * CFG_BANK_EXP_RANGE_STRIDE)
#define CFG_BANK_EXP_RANGE_OFF	(CFG_BANK_EXP_OFF + CFG_BANK_EXP_SIZE)
/*
 * Labels of the states of cycle buttons, BUTTON_LABEL_LEN chars each, space
 * padded. A Cycle command names its state's label by its index in this table,
 * so the tools store a label used in many places only once. Erased flash,
 * which is all a configuration written before 0.38 holds here, is never read:
 * such a configuration has no Cycle commands.
 */
#define CYCLE_LABEL_COUNT	(48)
#define CFG_CYCLE_LABELS_SIZE	(CYCLE_LABEL_COUNT * BUTTON_LABEL_LEN)
#define CFG_CYCLE_LABELS_OFF	(CFG_BANK_EXP_RANGE_OFF + CFG_BANK_EXP_RANGE_SIZE)
/*
 * Two switches pressed together. Each entry names a pair of the command
 * switches and the list the pair runs, which is any button's list, as a Macro
 * names one, so an entry costs four bytes rather than ten commands:
 *   [0] first switch 0-7 in the low nibble, second in the high one; 0xFF unused
 *   [1] the bank it counts in plus one, 0 for every bank
 *   [2] bank of the list it runs, 0-31
 *   [3] button of it 0-7 in the low nibble, which list (MACRO_LIST_) in the high
 * Erased flash, which is all a configuration written before 0.59 holds here,
 * is no entry at all. They take the last bytes a slot had free.
 */
#define COMBO_COUNT			(12)
#define COMBO_STRIDE		(4)
#define COMBO_EVERY_BANK	(0)
#define COMBO_UNUSED		(0xFF)
#define CFG_COMBOS_SIZE		(COMBO_COUNT * COMBO_STRIDE)
#define CFG_COMBOS_OFF		(CFG_CYCLE_LABELS_OFF + CFG_CYCLE_LABELS_SIZE)
#define CFG_TOTAL_SIZE		(CFG_COMBOS_OFF + CFG_COMBOS_SIZE)
// Double press commands, same size as CMDS, stored in the extension area
#define CFG_DOUBLE_CMDS_OFF	(FLASH_SETTINGS_NO_PAGES * CFG_PAGE_SIZE)
#define CFG_DOUBLE_CMDS_SIZE	(CFG_CMDS_SIZE)
#define FLASH_IMAGE_SIZE		(CFG_DOUBLE_CMDS_OFF + FLASH_DOUBLE_PAGES * CFG_PAGE_SIZE)

/*
 * Second extension area (0.90), in the free pages above the banner: two pages
 * per slot. To the tools it goes on after the double press area. It counts
 * only when it starts with EXT2_MARKER, which the tools write with it, so
 * nothing an older firmware or tool left there is ever read.
 *
 *   0x0803A800  slot 0    2 pages
 *   0x0803B800  slot 1
 *   0x0803C800  slot 2
 *   0x0803D800  slot 3
 *   0x0803E800  page patch copy and log, then the recordings (see above)
 *
 *   [0..3]    EXT2_MARKER
 *   [4]       how each pedal takes over a value it does not hold (1.18), two
 *             bits per pedal, pedal 1 in the low ones: EXP_TAKEOVER_
 *   [5]       what the display shows while each pedal moves (1.29), two bits
 *             per pedal, pedal 1 in the low ones: EXP_DISPLAY_
 *   [6]       where the pedal's clock goes (1.39): 0xFF both outputs, or
 *             0xFF with the bit of CHAN_NO_USB or CHAN_NO_DIN cleared
 *   [7]       beats of clock after a Start or a tempo change, then quiet
 *             (1.39), 1-CLOCK_BURST_MAX; anything else sends it all along
 *   [8..11]   banks the clock goes out in (1.39), a bit per bank, bank 0 in
 *             the low bit of [8]; erased flash is every bank
 *   [12]      power on (1.47): tenths of a second the pedal waits before
 *             sending its power on list; erased flash is no wait
 *   [13]      what it sends again after that list (1.47): POWER_ON_RESEND_;
 *             anything else, erased flash too, is nothing
 *   [14..15]  0xFF
 *   [16..]    the MIDI map, MIDI_MAP_COUNT entries of MIDI_MAP_STRIDE bytes
 *   [400..]   long press labels, BUTTON_LABEL_LEN chars per button, as the
 *             labels in the slot; erased flash is no label
 *   [1424..]  the labels of Bank Down and Bank Up (1.08), then a byte whose
 *             cleared bit 0 (Down) or 1 (Up) makes that switch momentary when
 *             held at MIDI only (1.42), then 0xFF to 16 bytes; erased flash is
 *             no label and neither held
 *   [1440..]  preset names (1.20), PRESET_NAME_LEN chars per program 0-127,
 *             space padded, for $N in a label; erased flash or spaces is no
 *             name, and the program's number shows instead
 *   [2464..]  setlists 2 to 4 (1.33), SETLIST_MAX bank numbers each, as the
 *             first one in the slot; erased flash is an empty list
 *   [2560..]  the names of setlists 1 to 4, SETLIST_NAME_LEN chars each, space
 *             padded; erased flash or spaces is no name
 *   [2592..]  labels shown while a button's toggle is on (1.37),
 *             BUTTON_LABEL_LEN chars per button, as the labels in the slot;
 *             erased flash or spaces is no label, and the button's own shows
 *   [3616..]  the middle points of each pedal (1.41): the readings a quarter,
 *             half and three quarters of the way from its lowest reading,
 *             three 16-bit numbers (LE), pedal 1 first, then 0xFF to 16
 *             bytes; erased flash, or readings not rising between the end
 *             points, is none, and the pedal is read in a straight line
 *   [3632..]  the power on list (1.47), one command list as a bank's enter
 *             list, then 0xFF to 48 bytes; erased flash sends nothing
 *   [3680..]  On_Label source (1.62): two bits per button, low pair first.
 *             1 Bank Down held, 2 Bank Up held, 3 (erased) or 0 toggle state.
 */
#define FLASH_EXT2_PAGES		(2)
#define FLASH_EXT2_ADDR(n)		(FLASH_BANNER_ADDR + FLASH_PAGE_SIZE + (n) * FLASH_EXT2_PAGES * FLASH_PAGE_SIZE)
#define CFG_EXT2_OFF			(FLASH_IMAGE_SIZE)
// Where flash_settings_patch() stages a page first, and notes where it goes
#define PATCH_COPY_ADDR			(FLASH_EXT2_ADDR(CONFIG_SLOTS))
#define PATCH_LOG_ADDR			(PATCH_COPY_ADDR + FLASH_PAGE_SIZE)
// The runs of presses recorded on the pedal (1.24), see record.c
#define FLASH_RECORD_ADDR		(PATCH_LOG_ADDR + FLASH_PAGE_SIZE)
#define FLASH_IMAGE2_SIZE		(CFG_EXT2_OFF + FLASH_EXT2_PAGES * CFG_PAGE_SIZE)
#define EXT2_MARKER				(0x32545845U)	// "EXT2", little endian
#define EXT2_TAKEOVER_OFF		(4)
#define EXP_TAKEOVER_JUMP		(0)	// to where the foot is; also erased flash (3)
#define EXP_TAKEOVER_CATCH		(1)	// nothing until the foot crosses the value
#define EXP_TAKEOVER_SCALE		(2)	// from the value to the end it heads for
#define EXT2_EXP_DISPLAY_OFF	(5)
#define EXP_DISPLAY_OFF			(0)	// nothing; an erased display byte also turns both pedals off
#define EXP_DISPLAY_NUMBER		(1)	// "EXP1 64" in the info line, for a moment
#define EXP_DISPLAY_BAR			(2)	// a bar there instead
#define EXP_DISPLAY_DETAILS		(3)	// the assigning button's label and a bar
#define EXT2_CLOCK_OUT_OFF		(6)
#define CLOCK_BURST_MAX			(32)	// [7]
#define EXT2_MAP_OFF			(16)
#define EXT2_LONG_LABELS_OFF	(EXT2_MAP_OFF + MIDI_MAP_COUNT * MIDI_MAP_STRIDE)
#define EXT2_BANK_SW_LABELS_OFF	(EXT2_LONG_LABELS_OFF + CFG_BUTTONS * BUTTON_LABEL_LEN)
#define EXT2_BANK_SW_LABELS_SIZE	(16)
#define BANK_SW_HOLD_BYTE		(2 * BUTTON_LABEL_LEN)
#define PRESET_NAME_LEN			(8)
#define PRESET_NAME_COUNT		(128)
#define EXT2_PRESET_NAMES_OFF	(EXT2_BANK_SW_LABELS_OFF + EXT2_BANK_SW_LABELS_SIZE)
#define SETLIST_COUNT			(4)
#define SETLIST_NAME_LEN		(8)
#define EXT2_SETLISTS_OFF		(EXT2_PRESET_NAMES_OFF + PRESET_NAME_COUNT * PRESET_NAME_LEN)
#define EXT2_SETLIST_NAMES_OFF	(EXT2_SETLISTS_OFF + (SETLIST_COUNT - 1) * SETLIST_MAX)
#define EXT2_ON_LABELS_OFF		(EXT2_SETLIST_NAMES_OFF + SETLIST_COUNT * SETLIST_NAME_LEN)
#define EXT2_EXP_POINTS_OFF		(EXT2_ON_LABELS_OFF + CFG_BUTTONS * BUTTON_LABEL_LEN)
#define EXP_POINTS				(3)
#define EXT2_EXP_POINTS_SIZE	(16)
#define EXT2_POWER_ON_OFF		(12)
#define POWER_ON_RESEND_BANK	(1)	// the enter list of the bank it starts on
#define POWER_ON_RESEND_TOGGLES	(2)	// and the lists of the toggles that are on
#define EXT2_POWER_LIST_OFF		(EXT2_EXP_POINTS_OFF + EXT2_EXP_POINTS_SIZE)
#define EXT2_POWER_LIST_SIZE	(48)
#define EXT2_LABEL_SOURCES_OFF	(EXT2_POWER_LIST_OFF + EXT2_POWER_LIST_SIZE)
#define EXT2_SIZE				(EXT2_LABEL_SOURCES_OFF + CFG_BUTTONS / 4)

/*
 * MIDI map: what a message arriving over USB turns into. Every entry that
 * matches a message acts on it, so one message can become several.
 *   [0] type it matches: a status 0x90 (Note On, and Note Off as velocity 0),
 *       0xB0, 0xC0, 0xD0 or 0xE0; MIDI_MAP_UNUSED ends nothing, it is skipped
 *   [1] channel 1-16, 0 any
 *   [2] number (note, CC, program) 0-127, 0xFF any
 *   [3] [4] lowest and highest value it matches: velocity, CC value,
 *       program, pressure, the pitch bend's upper 7 bits
 *   [5] what it becomes: a status as in [0] (Note On), MIDI_MAP_RUN or
 *       MIDI_MAP_NOTHING
 *   [6] channel 1-16, 0 the same; for MIDI_MAP_RUN the bank of the list
 *   [7] number 0-127, 0xFF the same; for MIDI_MAP_RUN the button in the low
 *       nibble and which list (MACRO_LIST_) in the high one. A Program Change
 *       made with the same number takes the value as its program.
 *   [8] [9] the value range [3]..[4] is scaled to; 0xFF 0xFF keeps the value
 *   [10] MIDI_MAP_KEEP: the message also goes on as it came
 * A message some entry matched goes on through the USB thru only when one of
 * them keeps it.
 */
#define MIDI_MAP_COUNT		(32)
#define MIDI_MAP_STRIDE		(12)
#define MIDI_MAP_UNUSED		(0xFF)
#define MIDI_MAP_ANY		(0xFF)
#define MIDI_MAP_NOTHING	(0x00)
#define MIDI_MAP_RUN		(0x01)
#define MIDI_MAP_KEEP		(0x01)

// The active slot's MIDI map, or NULL when its tools wrote none
const uint8_t *flash_settings_midi_map(void);
// The active slot's long press labels, or NULL when its tools wrote none
const uint8_t *flash_settings_long_labels(void);
// The active slot's labels while a toggle is on (1.37), or NULL
const uint8_t *flash_settings_on_labels(void);
// The active slot's Bank Down and Bank Up labels, in that order, or NULL
const uint8_t *flash_settings_bank_switch_labels(void);
// The active slot's preset names, or NULL
const uint8_t *flash_settings_preset_names(void);
// Setlist 0-3 of the active slot, SETLIST_MAX banks ended by one that is not
// a bank, or NULL when its tools wrote none; and its name, or NULL
const uint8_t *flash_settings_setlist(uint8_t n);
const uint8_t *flash_settings_setlist_name(uint8_t n);
// How pedal 0 or 1 takes over a value it does not hold: EXP_TAKEOVER_
uint8_t flash_settings_exp_takeover(uint8_t pedal);
// What the display shows while pedal 0 or 1 moves: EXP_DISPLAY_
uint8_t flash_settings_exp_display(uint8_t pedal);
// The middle points of pedal 0 or 1 (1.41): EXP_POINTS 16-bit readings, or NULL
const uint8_t *flash_settings_exp_points(uint8_t pedal);
// The pedal's clock settings (1.39), from EXT2_CLOCK_OUT_OFF on, or NULL
const uint8_t *flash_settings_clock(void);
// The power on settings (1.47), from EXT2_POWER_ON_OFF on, and the power on
// list; NULL when the tools wrote none
const uint8_t *flash_settings_power_on(void);
uint8_t *flash_settings_power_list(void);

// Erase and write act on the target slot, see flash_settings_set_target()
bool flash_settings_erase(void);
bool flash_settings_write(uint8_t* data, uint32_t offset);
// Change a few bytes of the running configuration in place, for the on-pedal
// editor: the page they live in is rewritten around them. False if the
// address is outside the active configuration or the write failed.
bool flash_settings_patch(uint8_t *dst, const uint8_t *data, uint8_t len);
// At power on: finish a page patch a power cut left halfway
void flash_settings_recover(void);
// Around an erase or a write: interrupts off, and the time the processor
// stood still given back to the tick and the clock after
uint32_t flash_hold(void);
void flash_release(uint32_t start);

// True from the first erase or write of the tools until the pedal restarts or
// flash_settings_upload_end(); idle when none came for ms
bool flash_settings_uploading(void);
bool flash_settings_upload_idle(uint32_t ms);
void flash_settings_upload_end(void);

// Point every configuration pointer at a slot; it becomes active, and the
// target too unless a tool chose one
bool flash_settings_select(uint8_t slot);
uint8_t flash_settings_active_slot(void);
// The slot the tools erase, write and read; follows the active one until a
// tool chooses one, then stays there until the pedal restarts
void flash_settings_set_target(uint8_t slot);
uint8_t flash_settings_target_slot(void);
const uint8_t *flash_settings_target_base(void);
// 16 bytes of the target slot's image at a tools offset, or NULL out of range
const uint8_t *flash_settings_target_ptr(uint32_t offset);
// True when the active slot's double press area was written by the tools
bool flash_settings_double_stored(void);
// True when a slot holds a configuration (see the .c file for the test)
bool flash_settings_slot_valid(uint8_t slot);
uint8_t flash_settings_valid_mask(void);

#endif /* INC_FLASH_MIDI_SETTINGS_H_ */
