/*
 * display.h
 *
 *  Created on: 8 Jul 2021
 *      Author: D Harvie
 */

#ifndef INC_DISPLAY_H_
#define INC_DISPLAY_H_

#include <stdint.h>
#include <stdbool.h>

void display_init(void);
// The configuration's name at boot, or its banner if it has one turned on
void display_setConfigName(void);
// Move the power on banner along; the boot's waits call it, then display_task
void display_banner_task(void);
// A switch moved: the banner ends at its next step. Safe from SysTick.
void display_skip_banner(void);

// Draw the bank name and the 2x4 grid of button labels for a bank
void display_setBankName(uint8_t bankNumber);
// A page of the bank: redraw as another bank, keeping what the computer wrote
void display_showPage(uint8_t bankNumber);

// A bank stepped to but not confirmed yet (Bank_Preview); 0xFF ends it
void display_preview(uint8_t bankNumber);

// Show the current tempo (and whether the clock runs) for a moment, then
// fall back to the bank screen.
void display_show_tempo(void);
// Briefly show a relative CC and the value it was just sent, e.g. "CC7=69"
void display_show_cc(uint8_t cc, uint8_t value);
// Full screen notice after switching configuration: its number and name
void display_show_config(uint8_t slot);
// The setlist now followed, 0-3, and its name (NULL or spaces for none)
void display_show_setlist(uint8_t which, const uint8_t *name);
void display_show_safe_mode(void);
// After the watchdog restarted the pedal, see restart_state.c
void display_show_restarted(void);
void display_show_saved(void);
void display_show_tempo_saved(uint16_t bpm);
// The running configuration is being rewritten by the tools
void display_show_upload(void);
// A short message in the bank's info line, for a moment (8 characters fit)
void display_show_message(const char *msg);
// A Timer command (1.66), its four bytes; the time shows for a moment unless
// the bank has it on show already
void display_timer(const uint8_t *pRom);
// An expression pedal's value (0-127) for a moment, as a number or a bar
// (1.29); drawn from the main loop when the screen is free, so a pedal
// swept fast only shows its latest value
void display_show_pedal(uint8_t pedal, uint8_t value, uint8_t mode, const uint8_t *label);
// A relative Program Change's program for a moment: its preset name, or PC n
void display_show_program(uint8_t program);

/*
 * Text sent by the host over SysEx, called from the USB interrupt. place is
 * one of the DISPLAY_TEXT_ values, how one of the TEXT_KEEP_ ones. An empty
 * text takes that place back to what the bank shows. Returns 0 for a place or
 * how it does not know.
 */
#define DISPLAY_TEXT_INFO	(0)	// the small line right of the bank name, 11 chars
#define DISPLAY_TEXT_NAME	(1)	// the large bank name, 4 chars
#define DISPLAY_TEXT_LINE_LARGE	(2)	// the whole top line, 11 large chars
#define DISPLAY_TEXT_LINE_SMALL	(3)	// the whole top line, 18 small chars
#define DISPLAY_TEXT_MAX	(32)	// kept whatever the place; more than fits scrolls
#define DISPLAY_TEXT_PLACES	(4)
#define TEXT_KEEP_BANK		(0)	// until the bank changes
#define TEXT_KEEP_ALWAYS	(1)	// until the host changes it
#define TEXT_KEEP_MOMENT	(2)	// for a moment, like the tempo readout
uint8_t display_host_text(uint8_t place, uint8_t how, const uint8_t *text, uint8_t len);

/*
 * A button's label from the host over SysEx, called from the USB interrupt:
 * button 0-7, DISPLAY_LABEL_BANK_DOWN or _UP, or DISPLAY_LABEL_ALL; how
 * TEXT_KEEP_BANK or TEXT_KEEP_ALWAYS. An empty label gives the button back
 * its own. Returns 0 for a button or how it does not know.
 */
#define DISPLAY_LABEL_BANK_DOWN	(8)
#define DISPLAY_LABEL_BANK_UP	(9)
#define DISPLAY_LABEL_ALL	(0x7F)
uint8_t display_host_label(uint8_t button, uint8_t how, const uint8_t *text, uint8_t len);
// The bank change asked for over MIDI is done, or a newer one takes its place:
// what came with it (TEXT_KEEP_BANK, sw_bank_asked) now lasts until the next
void display_host_settle(void);

/*
 * The on-pedal editor's screen: a title and up to DISPLAY_EDIT_ROWS lines of
 * small text, with one of them inverted as the cursor. While it is up nothing
 * else draws, so the bank screen, the tempo readout and the host's text wait
 * their turn; display_editor_end() gives the screen back.
 */
#define DISPLAY_EDIT_ROWS	(5)
#define DISPLAY_EDIT_COLS	(18)
void display_editor(const char *title, const char lines[][DISPLAY_EDIT_COLS + 1],
		uint8_t count, uint8_t cursor);
void display_editor_end(void);

/*
 * The amp's tuner, drawn full screen from what it reports (kemper.c): the note
 * in large letters and a needle showing how far off it is. Called from the
 * USB interrupt; the main loop draws. Off gives the bank screen back.
 */
void display_tuner(bool on);
void display_tuner_note(uint8_t note);		// a MIDI note number
void display_tuner_deviance(uint16_t value);	// 0 to 16383, 8192 in tune

/*
 * The gig view (1.32): the song's name and its info line in large letters,
 * to read standing, in place of the button labels. A press of one of the
 * eight buttons brings the labels back for a moment; entering a bank keeps
 * the gig view, to show the new song. Gig_View has it on from power on, and a
 * Bank command with the action GigView turns it on or off.
 */
void display_gig_from_settings(void);	// as the configuration has it
void display_gig_toggle(void);
void display_gig_press(void);		// one of the eight buttons went down

/*
 * MIDI_Monitor (1.35): a message received over USB, from the USB interrupt,
 * or one the pedal sent; its status byte and the data bytes after it, or the
 * F0 of a SysEx. The display lights its mark and shows the latest message as
 * MIDI_Monitor says.
 */
void display_midi_in(const uint8_t *data, uint8_t len);
void display_midi_out(const uint8_t *data, uint8_t len);

// Ask for the current bank screen to be redrawn from the main loop
// (e.g. after a toggle state changed), without blocking the caller.
void display_request_refresh(void);
void display_task(void);

#endif /* INC_DISPLAY_H_ */
