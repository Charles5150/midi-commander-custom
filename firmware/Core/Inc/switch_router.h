/*
 * switch_router.h
 *
 *  Created on: 8 Jul 2021
 *      Author: D Harvie
 */

#ifndef INC_SWITCH_ROUTER_H_
#define INC_SWITCH_ROUTER_H_

#include <stdint.h>
#include <stdbool.h>

void handle_switches(void);
void sw_led_init(void);
void sw_release_all(void);
void sw_tap_key(uint8_t key_code);
void sw_mouse_wheel(int8_t notches);
void update_leds_on_bank_change(void);
void set_all_leds(uint8_t state);

// Current bank and per-button toggle bitmasks, for persisting/restoring state
uint8_t sw_get_current_page(void);
// The bank the song is in: the one shown, or the one whose page is shown
uint8_t sw_get_home_bank(void);
uint8_t sw_bank_jump_step(void);
uint8_t sw_preview_bank(void);	// the bank previewed, 0xFF when none
// sw_preview_bank while a bank is chosen with two presses (Bank Direct): alone
// while the group is chosen, then | 1 + the group of eight banks picked
#define PREVIEW_DIRECT	(0x80)
#define DIRECT_GROUP	(8)	// banks per group
uint8_t sw_setlist_place(uint8_t *count, uint8_t *next);	// place in the setlist shown, 0 for none
uint8_t sw_setlist_active(void);	// the setlist followed, 0-3 (1.33)
void sw_setlist_restore(uint8_t which);	// at power on, the one saved
bool sw_locked(void);	// the switches are locked, see BANK_MODE_LOCK
uint8_t sw_count_in(void);	// beats before a count-in (Wait Count) goes, 0 for none
bool sw_bank_switch_lit(uint8_t which);	// Bank Down (0) or Up (1)'s toggle on, at MIDI only
void sw_get_toggle_states(uint32_t out[8]);
void sw_get_long_toggle_states(uint32_t out[8]);
void sw_get_double_toggle_states(uint32_t out[8]);
void sw_restore_state(uint8_t page, const uint32_t toggles[8], const uint32_t long_toggles[8],
		const uint32_t double_toggles[8]);

// Safe mode: true if a footswitch was held at power on, which is then not
// taken as a press. Checked once at boot; sw_safe_mode tells from then on.
void sw_init(void);
bool sw_check_safe_mode(void);
// At power on, after the state is restored: the power on list and what it
// sends again go out once the configuration's wait is over (1.47)
void sw_power_on_start(bool restarted);
bool sw_safe_mode(void);

// The self-test (see switch_router.c): on 1 keeps it going, 0 ends it, leds
// the ten LEDs lit, bit 0 button 1. Writes each switch's presses and bounces
// and the switches down (two 7-bit bytes) to out; returns their number.
uint8_t sw_self_test(uint8_t on, uint16_t leds, uint8_t *out);

// Act as if a button of the current bank was tapped: used by the expression
// pedals when they cross a threshold. Must be called from the main loop.
void sw_trigger_button(uint8_t sw);
// An expression pedal on Speed: the division every LFO and Seq goes at, an
// index into LFO_DIV_TICKS, or MOD_SPEED_OWN to give each its own back
#define MOD_SPEED_OWN	(0xFF)
void sw_set_mod_speed(uint8_t index);
bool sw_modulating(void);	// an LFO or a sequence is running
void sw_play_switch(uint8_t id, bool down);	// a recording pressing a switch (record.c)
uint32_t sw_long_press_ms(void);

// Ask for a bank change from outside the main loop (e.g. an incoming MIDI
// message handled in the USB interrupt). Applied by handle_switches.
void sw_request_bank(uint8_t bank);
// The same for the song at place `index` (from 0) of the setlist followed;
// with no setlist followed, bank `index`. Past the last song it is ignored.
void sw_request_song(uint8_t index);
// One of the two is still to be applied, or being applied
bool sw_bank_asked(void);
// The same for a list, as a Macro names it (bank, button | list << 4), run as
// a tap with its toggles on or off. Up to eight wait; more are dropped.
void sw_request_list(uint8_t bank, uint8_t which, bool on);

// LED_Feedback: queue an incoming CC, Note On or Note Off (the three MIDI
// bytes) from the USB interrupt. handle_switches applies it to the toggle
// buttons whose command matches, without sending anything.
void sw_feedback_message(const uint8_t *data);

// The same, for a state read back from an amp that has no MIDI channel of its
// own (the Kemper): the command that sends this CC or note is matched whatever
// channel it carries, and LED_Feedback does not have to be on.
void sw_feedback_any_channel(const uint8_t *data);

// Remember the program last selected on a channel (0-15), whether by a PC
// command or by one arriving over USB, for the relative Program Change
// command to move from. A single byte store, safe from the USB interrupt.
void sw_note_program(uint8_t channel, uint8_t program);

// Virtual pedal: press (down) or release a switch from the USB interrupt, as
// SysEx PRESS_BUTTON does. 0-7 are the command switches, 8 Bank Down, 9 Bank
// Up. Applied by handle_switches exactly like a foot on the switch.
#define SW_VIRTUAL_BANK_DOWN	(8)
#define SW_VIRTUAL_BANK_UP		(9)
#define SW_VIRTUAL_COUNT		(10)
void sw_virtual_press(uint8_t id, uint8_t down);
// The same, for a switch box on an expression jack: no time limit on a hold,
// which lasts until the box lets go. Main loop only.
void sw_virtual_hold(uint8_t id, uint8_t down);

// Per button/bank queries used by the display
uint8_t sw_button_is_toggle(uint8_t bank, uint8_t sw);
uint8_t sw_get_toggle_state(uint8_t bank, uint8_t sw);
// The BUTTON_LABEL_LEN chars a button shows: its own label, or for a cycle
// button the label of the state it last sent
const uint8_t *sw_button_label(uint8_t bank, uint8_t sw);
// One of the eight values a Var command keeps and an If command looks at
uint8_t sw_get_value(uint8_t which);
// The program last selected on a channel (0-15), 0xFF before any
uint8_t sw_get_program(uint8_t channel);
// What $V and $N in a button's label show: the value of the first CCInc, PC,
// PCInc or Value command of its short list into *value, and which kind it is.
// A program nothing has selected yet is 0xFF.
#define LIVE_NONE		(0)
#define LIVE_NUMBER		(1)
#define LIVE_PROGRAM	(2)
uint8_t sw_button_value(uint8_t bank, uint8_t sw, uint8_t *value);
// Stored SysEx string `index` with `value` in its value bytes and its Roland
// checksum worked out; nothing for an empty string
void sw_send_sysex(uint8_t index, uint8_t value);

#endif /* INC_SWITCH_ROUTER_H_ */
