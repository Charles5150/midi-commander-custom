/*
 * switch_router.c
 *
 *  Created on: 8 Jul 2021
 *      Author: D Harvie
 */
#include "main.h"
#include "midi_defines.h"
#include "midi_cmds.h"
#include "flash_midi_settings.h"
#include "display.h"
#include "kemper.h"
#include "gt1000.h"
#include "usbd_hid_custom.h"
#include "usbd_midi_if.h"
#include "tempo.h"
#include "display.h"
#include "state_store.h"
#include "leds.h"
#include "sleep.h"
#include "expression.h"
#include "switch_router.h"
#include "editor.h"
#include "latency.h"
#include "record.h"
#include <string.h>

void update_leds_on_bank_change(void);
static void fire_bank_enter_cmds(uint8_t bank);
static void fire_bank_leave_cmds(uint8_t bank);
static void toggle_page(uint8_t target);
static void settle_pending_presses(void);
static inline bool cmd_is_leave(const uint8_t *pRom);
static void apply_scene(uint8_t mask, uint8_t states);
static void save_scene(uint8_t target);
static void save_tempo(void);
static void release_group(uint8_t i);
uint8_t sw_button_is_toggle(uint8_t bank, uint8_t sw);
static bool switch_down(GPIO_TypeDef *port, uint16_t pin);

// Command lists and the pauses inside them, see run_cmd_list further down
#define PENDING_OWNER_BANK_SW	(0x40)	// a bank switch's momentary list, Down's and then Up's
#define PENDING_OWNER_NONE	(0xFF)	// a list with no button to release
#define PENDING_OWNER_COMBO	(MIDI_NUM_SWITCHES)	// the list of a combination of two
#define LIST_SKIP_BANK		(0x01)	// bank change commands are ignored in this list
#define LIST_UP_AFTER		(0x02)	// the release pass follows the press pass
#define LIST_KEY_WAITED		(0x04)	// resumed at a Key whose delay is already over
#define LIST_NO_BUTTON		(0x08)	// Button commands are passed over, see run_button_cmd
#define LIST_SKIP_CC_OFF	(0x20)	// a short tap omits CC Off
#define LIST_SKIP_PLAIN_CC_ON	(0x40)	// restoring a toggle must not replay a plain CC
#define LIST_FORCE_PC		(0x10)	// its PCs go out even when Skip_Same_PC would drop them
/*
 * A list being run. A Macro command runs another button's list in place, so
 * one is a stack of these: the frame at the top is the list running now, the
 * ones below are what it goes back to. MACRO_DEPTH frames is how deep macros
 * may call each other; a list that is already on the stack is never called
 * again, so a macro cannot go round for ever.
 */
#define MACRO_DEPTH		(4)
typedef struct {
	uint8_t *base;	// first command of the list
	uint8_t first;	// first command of the part that fired, for the release pass
	uint8_t next;	// the command to run when this frame is come back to
} frame_t;
static bool run_cmd_list(uint8_t *base, uint8_t first, uint8_t start, uint8_t toggle, uint8_t owner, uint8_t flags, bool allow_wait);
static bool run_list_stack(frame_t *st, uint8_t depth, uint8_t toggle, uint8_t owner, uint8_t flags, bool allow_wait);
static void run_list_up(uint8_t *base, uint8_t first, uint8_t toggle, uint8_t flags);
static void run_button_cmd(const uint8_t *pRom);
static void link_push(uint8_t status, uint8_t number, uint8_t value);
static uint8_t bank_switch_led(uint8_t which, uint8_t pressed);
static uint8_t *bank_switch_rom(uint8_t list, uint8_t unused, uint8_t cmd);
static bool pending_defer_release(uint8_t owner, uint8_t flags);
static void pending_flush_owner(uint8_t owner);
static bool pending_any(void);
static void pending_clear(void);
static void ramp_stop_all(void);
static void ramp_stop(uint8_t channel, uint8_t cc);
static void lfo_stop(uint8_t channel, uint8_t cc);
static void lfo_stop_all(void);
static void lfo_restart_all(void);
static void seq_stop(uint8_t channel, uint8_t number);
static void seq_stop_all(void);

/*
 * Creating some constant arrays for the switches that can be scanned and handled
 * in a loop to simplify code and reduce duplication;
 */
typedef struct {
	uint32_t switch_toggle_state; // Bit per bank (0..MIDI_NUM_BANKS-1)
	uint32_t led_cmd_toggle;
	// Long press: a second command set fired when the button is held
	uint32_t long_toggle_state;   // Toggle state of the long press commands, bit per bank
	uint32_t long_cmd_present;    // Bit per bank: this button has long press commands
	uint32_t long_cmd_toggle;     // Bit per bank: any long press command is a toggle
	// Double press: a third command set fired by two presses in quick succession
	uint32_t double_toggle_state; // Toggle state of the double press commands, bit per bank
	uint32_t double_cmd_present;  // Bit per bank: this button has double press commands
	uint32_t double_cmd_toggle;   // Bit per bank: any double press command is a toggle
	// Tap LED: bit per bank, the button holds a Tap command in Tap / Clock mode
	uint32_t tap_blink;
	uint32_t clock_blink;
	uint32_t rec_blink;		// a Record command: flashes while recording
	// How a Listen asked the LED to show the on state, bit per bank, the
	// LISTEN_ looks split over two masks. A press puts it back to steady.
	uint32_t listen_look_lo;
	uint32_t listen_look_hi;
	uint32_t press_tick;         // HAL tick when the button went down
	uint32_t release_tick;       // HAL tick when a possible first press of a double ended
	uint8_t press_state;         // PRESS_IDLE / PRESS_PENDING / PRESS_SHORT / PRESS_LONG
	uint8_t press_bank;          // Bank showing when its list fired, whose release it sends
	bool instant_fired;          // Its short list went out at once, still telling it apart
	bool reloaded;               // The press sent the lit button's list again, see button_reloads
	// Auto-repeat of the CCInc / PCInc commands marked Repeat while held
	uint8_t *repeat_list;        // List that fired and holds such commands, NULL for none
	uint8_t repeat_first;        // First command of the part of it that fired (a cycle state)
	uint32_t repeat_tick;        // HAL tick of the last firing
	uint16_t repeat_interval;    // ms until the next one
} sw_t;

#define PRESS_IDLE		(0)  // Released
#define PRESS_PENDING	(1)  // Down, waiting to see if it becomes a long press or half a double
#define PRESS_SHORT		(2)  // Short press commands fired, waiting for release
#define PRESS_LONG		(3)  // Long press commands fired, waiting for release
#define PRESS_WAIT_SECOND	(4)  // Released after a tap, waiting to see if a second press follows
#define PRESS_DOUBLE	(5)  // Double press commands fired, waiting for release
#define PRESS_COMBO_WAIT	(6)  // Down, waiting to see if the other switch of a combination follows
#define PRESS_COMBO		(7)  // Half of a combination that fired, waiting for release
#define PRESS_LOCKED	(8)  // Down while the switches are locked: nothing, until released

typedef struct {
	uint32_t systick_timout;
	uint8_t *pRomCmd;
	uint8_t channel;	// the channel a Chan command forced, 0 for none
	uint8_t outputs_off;	// and the outputs it turned off
} delayed_cmd_t;

#define SW_PORTA_MASK (SW_1_Pin | SW_2_Pin | SW_E_Pin | SW_D_Pin | SW_C_Pin)
#define SW_PORTB_MASK (SW_A_Pin | SW_3_Pin | SW_4_Pin | SW_5_Pin)
#define SW_PORTC_MASK (SW_B_Pin)

volatile uint16_t port_A_previous_state = SW_PORTA_MASK; // All pins will be high un-pressed
volatile uint16_t port_A_switches_changed = 0;
volatile uint16_t port_B_previous_state = SW_PORTB_MASK; // All pins will be high un-pressed
volatile uint16_t port_B_switches_changed = 0;
volatile uint16_t port_C_previous_state = SW_PORTC_MASK; // All pins will be high un-pressed
volatile uint16_t port_C_switches_changed = 0;

volatile uint8_t debounce_counter = 0;

/*
 * Take a switch's change off its port's flags. sw_scan() sets them from
 * SysTick, and a plain &= is a load and a store: a SysTick landing between the
 * two lost whatever it had just set, another switch's press or release.
 */
static void clear_changed(volatile uint16_t *flags, uint16_t pins){
	uint32_t primask = __get_PRIMASK();
	__disable_irq();
	*flags &= (uint16_t)~pins;
	__set_PRIMASK(primask);
}

extern uint8_t f_sys_config_complete;

/*
 * Safe mode: a footswitch held at power on starts the pedal without sending
 * anything, for the configuration that mutes the amp or hangs the rig the
 * moment it starts. Until the pedal is powered off no bank enter or leave
 * list runs, the saved bank and toggles are not brought back, the Kemper mode
 * stays off and the expression pedals keep their position to themselves until
 * they move. The buttons, the bank switches and the on-pedal editor all work,
 * the editor even with Edit_Lock on, so the configuration can be put right.
 */
static bool safe_mode = false;

uint8_t switch_current_page = 0;

// Where each switch is read, kept in flash apart from the state below
typedef struct {
	GPIO_TypeDef *port;
	volatile uint16_t *changed;
	uint16_t pin;
} sw_pins_t;

static const sw_pins_t sw_pins[MIDI_NUM_SWITCHES] = {
	{ SW_1_GPIO_Port, &port_A_switches_changed, SW_1_Pin },
	{ SW_2_GPIO_Port, &port_A_switches_changed, SW_2_Pin },
	{ SW_3_GPIO_Port, &port_B_switches_changed, SW_3_Pin },
	{ SW_4_GPIO_Port, &port_B_switches_changed, SW_4_Pin },
	{ SW_A_GPIO_Port, &port_B_switches_changed, SW_A_Pin },
	{ SW_B_GPIO_Port, &port_C_switches_changed, SW_B_Pin },
	{ SW_C_GPIO_Port, &port_A_switches_changed, SW_C_Pin },
	{ SW_D_GPIO_Port, &port_A_switches_changed, SW_D_Pin },
};

// press_bank starts at 0xFF, see sw_init()
sw_t a_sw_obj[MIDI_NUM_SWITCHES];

#define MAX_DELAYED_CMDS (32)

delayed_cmd_t delayed_cmds[MAX_DELAYED_CMDS];


/*
 * This scans the switch ports each ms for changes in the systick interrupt context.
 * We can't use port interrupts, as some of the pins are on non-interrupt pins.
 *
 * Switch changes are then handled in the main loop, which reads what the scan
 * saw (switch_down), not the pin. A switch whose change the main loop has not
 * taken yet keeps the state it changed to: when a flash erase stalls the loop,
 * a foot already off the switch again is still a press when the loop gets to
 * it, and the release the change after.
 */
void sw_scan(void){

	if(!f_sys_config_complete){
		return;
	}

	if(debounce_counter){
		debounce_counter--;
		return;
	}

	/* PORTA input pins */
	uint16_t current_port_A = GPIOA->IDR & SW_PORTA_MASK;
	current_port_A = (uint16_t)((current_port_A & ~port_A_switches_changed) | (port_A_previous_state & port_A_switches_changed));
	port_A_switches_changed |= current_port_A  ^ port_A_previous_state;
	port_A_previous_state = current_port_A;

	/* PORTB input pins */
	uint16_t current_port_B = GPIOB->IDR & SW_PORTB_MASK;
	current_port_B = (uint16_t)((current_port_B & ~port_B_switches_changed) | (port_B_previous_state & port_B_switches_changed));
	port_B_switches_changed |= current_port_B  ^ port_B_previous_state;
	port_B_previous_state = current_port_B;

	/* PORTC input pins */
	uint16_t current_port_C = GPIOC->IDR & SW_PORTC_MASK;
	current_port_C = (uint16_t)((current_port_C & ~port_C_switches_changed) | (port_C_previous_state & port_C_switches_changed));
	port_C_switches_changed |= current_port_C  ^ port_C_previous_state;
	port_C_previous_state = current_port_C;

	if(port_A_switches_changed | port_B_switches_changed | port_C_switches_changed){
		latency_mark(latency_now());
		sleep_note_activity();
		display_skip_banner();
		debounce_counter = 10; // 10ms debounce delay
		return;
	}

}

/*
 * Global buttons. One bank, named by GLOBAL_SETTINGS_GLOBAL_BANK, is set
 * aside to hold the buttons that should be the same wherever you are: the
 * tuner, panic, tap tempo. A button of any other bank marked BUTTON_GLOBAL
 * takes everything from the same button of that bank - its three command
 * lists, its label, its light and its on and off state - so the thing is
 * stored once and a change to it is a change in every bank that follows it.
 *
 * The bank set aside is an ordinary bank otherwise: you can stand on it, and
 * it is where its buttons are edited. A button of it is never redirected, so
 * there is nothing to go round in circles.
 */
static uint8_t global_bank(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_GLOBAL_BANK];
	// Stored as the bank plus one, so 0 and erased flash both mean "none"
	return (v >= 1 && v <= MIDI_NUM_BANKS) ? (uint8_t)(v - 1) : GLOBAL_BANK_NONE;
}

// The bank a button's commands, label, light and state really come from
static uint8_t button_bank(uint8_t bank, uint8_t sw){
	uint8_t g = global_bank();
	if(g == GLOBAL_BANK_NONE || bank == g || bank >= MIDI_NUM_BANKS) return bank;
	uint8_t v = pButtonLedModes[bank * MIDI_NUM_SWITCHES + sw];
	if(v == 0xFF) return bank;	// erased flash: not global
	return (v & BUTTON_GLOBAL) ? g : bank;
}

// The same for a button of the bank now showing
static inline uint8_t sw_bank(uint8_t sw){
	return button_bank(switch_current_page, sw);
}

static inline uint8_t get_sw_toggle_state(sw_t *sw){
	return (sw->switch_toggle_state >> sw_bank((uint8_t)(sw - a_sw_obj))) & 1U;
}

static inline void toggle_sw_state(sw_t *sw){
	uint32_t bit = 1UL << sw_bank((uint8_t)(sw - a_sw_obj));
	sw->switch_toggle_state ^= bit;
	// The press is the pedal's word now, until the device reports again
	sw->listen_look_lo &= ~bit;
	sw->listen_look_hi &= ~bit;
	state_store_mark_dirty();
	if(sw->led_cmd_toggle & (1UL << switch_current_page)){
		display_request_refresh();
	}
}


static uint8_t key_press_count[256] = {0};
static uint8_t mod_press_count[8] = {0};

static void update_keyboard_state(uint8_t mod_byte, uint8_t key_code, uint8_t is_pressed) {
    // Modifiers
    for(int i=0; i<8; i++) {
        if((mod_byte >> i) & 1) {
            if(is_pressed) {
                if(mod_press_count[i] < 255) mod_press_count[i]++;
            } else {
                if(mod_press_count[i] > 0) mod_press_count[i]--;
            }
        }
    }
    
    // Key Code
    if(key_code != 0) {
       if(is_pressed) {
            if(key_press_count[key_code] < 255) key_press_count[key_code]++;
       } else {
            if(key_press_count[key_code] > 0) key_press_count[key_code]--;
       }
    }
    
    // Build Report: [report id][modifiers][reserved][6 key codes]
    uint8_t report[9] = {HID_REPORT_ID_KEYBOARD, 0};

    // Mod Byte
    for(int i=0; i<8; i++) {
        if(mod_press_count[i] > 0) report[1] |= (1<<i);
    }

    // Keys (max 6)
    int k = 0;
    for(int i=0; i<256 && k < 6; i++) {
        if(key_press_count[i] > 0) {
            report[3+k] = i;
            k++;
        }
    }

    HID_SendReport_FS(report, sizeof(report));
}

// Press and let go of a key, for an expression pedal scrolling with the arrows
void sw_tap_key(uint8_t key_code){
    update_keyboard_state(0, key_code, 1);
    update_keyboard_state(0, key_code, 0);
}

// The mouse: the buttons held, and wheel notches up (+) or down (-)
static uint8_t mouse_buttons;

static void send_mouse(int8_t notches){
    uint8_t report[3] = {HID_REPORT_ID_MOUSE, mouse_buttons, (uint8_t)notches};
    HID_SendReport_FS(report, sizeof(report));
}

// An expression pedal scrolling, with whatever buttons are held: a drag
void sw_mouse_wheel(int8_t notches){
    send_mouse(notches);
}

// Consumer control (media keys): one usage at a time, 0 releases it, and the
// mouse buttons with it. The usages above MEDIA_MOUSE are mouse buttons.
static void send_media_usage(uint16_t usage){
    if(usage > MEDIA_MOUSE){
        mouse_buttons |= (uint8_t)(1U << ((usage - MEDIA_MOUSE - 1U) & 7U));
        send_mouse(0);
        return;
    }
    if(!usage && mouse_buttons){
        mouse_buttons = 0;
        send_mouse(0);
    }
    uint8_t report[3] = {HID_REPORT_ID_CONSUMER, usage & 0xFF, (usage >> 8) & 0x03};
    HID_SendReport_FS(report, sizeof(report));
}

// Let go of every key and media key the pedal holds on the computer
static void release_all_keys(void){
    bool held = false;
    for(int i=0; i<8; i++){
        if(mod_press_count[i]) held = true;
        mod_press_count[i] = 0;
    }
    for(int i=0; i<256; i++){
        if(key_press_count[i]) held = true;
        key_press_count[i] = 0;
    }
    if(held) update_keyboard_state(0, 0, 0);
    send_media_usage(0);
}

static inline uint16_t media_usage_from_rom(const uint8_t *pRom){
    return pRom[1] | ((pRom[2] & 0x03) << 8);
}

/*
 * Relative CC ("CCInc"): every press moves a value by a step and sends it.
 * The value has to live in RAM, indexed by which command slot it came from,
 * so it survives repeated presses but resets at power on to the configured
 * start value. 0xFF marks a slot that has not been used yet.
 */
#define CCINC_SLOTS (3 * MIDI_NUM_BANKS * MIDI_NUM_SWITCHES * MIDI_NUM_COMMANDS_PER_SWITCH)
static uint8_t ccinc_value[CCINC_SLOTS];

/*
 * An NRPN or RPN command (see CMD_PARAM_MODE), or a SysEx Value, right above
 * the CC or CCInc being sent, set only while it sends: the CC's value then
 * goes out as that parameter, or in that SysEx string.
 */
static const uint8_t *cc_param = NULL;
static inline bool cmd_is_sysex_value(const uint8_t *pRom);

static void ccinc_reset(void){
	for(uint32_t i=0; i<CCINC_SLOTS; i++) ccinc_value[i] = 0xFF;
}

// Unique slot index for a command, whichever of the button's lists it came from
static int32_t button_command_index(const uint8_t *pRom){
	int32_t per_set = MIDI_NUM_BANKS * MIDI_NUM_SWITCHES * MIDI_NUM_COMMANDS_PER_SWITCH;
	if(pRom >= pSwitchCmds && pRom < pSwitchCmds + per_set * MIDI_ROM_CMD_SIZE){
		return (pRom - pSwitchCmds) / MIDI_ROM_CMD_SIZE;
	}
	if(pRom >= pLongPressCmds && pRom < pLongPressCmds + per_set * MIDI_ROM_CMD_SIZE){
		return per_set + (pRom - pLongPressCmds) / MIDI_ROM_CMD_SIZE;
	}
	if(pRom >= pDoublePressCmds && pRom < pDoublePressCmds + per_set * MIDI_ROM_CMD_SIZE){
		return 2 * per_set + (pRom - pDoublePressCmds) / MIDI_ROM_CMD_SIZE;
	}
	return -1; // e.g. a bank-enter command: no stored value, always starts fresh
}

// A repeat (repeat true) that cannot move any further sends nothing
static void send_ccinc(uint8_t *pRom, bool repeat){
	uint8_t channel = pRom[0] & 0x0F;
	uint8_t cc = pRom[1] & 0x7F;
	uint8_t wrap = (pRom[1] & 0x80) != 0;
	uint8_t step = (pRom[2] & 0x7F) ? (pRom[2] & 0x7F) : 1;
	uint8_t down = (pRom[3] & 0x80) != 0;
	uint8_t start = pRom[3] & 0x7F;

	int32_t slot = button_command_index(pRom);
	uint8_t current = start;
	if(slot >= 0){
		if(ccinc_value[slot] == 0xFF) ccinc_value[slot] = start;
		current = ccinc_value[slot];
	}

	int16_t next = (int16_t)current + (down ? -(int16_t)step : (int16_t)step);
	if(next > 127) next = wrap ? (int16_t)(next - 128) : 127;
	if(next < 0)   next = wrap ? (int16_t)(next + 128) : 0;
	if(repeat && next == current) return;

	if(slot >= 0) ccinc_value[slot] = (uint8_t)next;
	if(cmd_is_sysex_value(cc_param)){
		sw_send_sysex(cc_param[1], (uint8_t)next);
		return;
	}
	midiCmd_send_cc(channel, cc, (uint8_t)next);
	display_show_cc(cc, (uint8_t)next);
}

/*
 * Relative Program Change ("next / previous preset"): moves from the program
 * last sent on the channel, whoever sent it: a PC command, a bank being
 * entered, or the host over USB. Nothing sent yet counts as program 0. Kept by
 * the channel on the wire, so it follows the host with Global_Channel. Shared
 * by every button, so a Next and a Previous button work as a pair.
 */
static uint8_t pc_current[16] = { [0 ... 15] = 0xFF };
// The program before it, for PC Back: one more than the program, 0 for none
static uint8_t pc_previous[16];

void sw_note_program(uint8_t channel, uint8_t program){
	channel &= 0x0F;
	program &= 0x7F;
	uint8_t was = pc_current[channel];
	if(was != program){
		pc_previous[channel] = (uint8_t)(was + 1);	// none (0xFF) becomes 0
		pc_current[channel] = program;
	}
}

/*
 * Skip_Same_PC: a PC whose channel is already on that program, and on the bank
 * it selects as far as the Bank Select last sent there goes, is not sent again,
 * so re-entering a bank or a scene does not reload the preset and cut the
 * sound. A PC marked Force goes out all the same.
 */
static bool force_pc = false;	// the list running is a reload, see button_reloads

static bool pc_already_on(const uint8_t *pRom){
	uint8_t g = pGlobalSettings[GLOBAL_SETTINGS_USB_THRU];
	if(g == 0xFF || !(g & PC_SKIP_SAME) || pRom[2] == PC_FORCE || force_pc) return false;
	uint8_t channel = midiCmd_channel(pRom[0]);
	if(pc_current[channel] != (pRom[1] & 0x7F)) return false;
	if(pRom[2] < 0x80 && midiCmd_cc_sent(channel, MIDI_PC_BANK_SELECT_MSB) != pRom[2]) return false;
	if(pRom[3] < 0x80 && midiCmd_cc_sent(channel, MIDI_PC_BANK_SELECT_LSB) != pRom[3]) return false;
	return true;
}

static void send_pc_relative(const uint8_t *pRom, bool repeat){
	uint8_t channel = midiCmd_channel(pRom[0]);	// the channel it goes out on
	int16_t step = pRom[1] & 0x7F;
	int16_t top = pRom[3] & 0x7F;
	bool wrap = (pRom[3] & 0x80) != 0;
	int16_t current = (pc_current[channel] <= 127) ? pc_current[channel] : 0;

	bool down = pRom[2] == PC_REL_DOWN || pRom[2] == PC_REL_DOWN_REPEAT;
	int16_t next = current + (down ? -step : step);
	if(!step){	// PC Back
		next = pc_previous[channel] - 1;
		if(next < 0) return;	// nothing to go back to yet
	} else if(wrap){
		next %= top + 1;
		if(next < 0) next += top + 1;
	} else {
		if(next > top) next = top;
		if(next < 0) next = 0;
	}
	if(repeat && next == current) return;

	uint8_t pc[4] = { CMD_PC_NIBBLE | channel, (uint8_t)next, 0x80, 0xFF }; // no Bank Select
	midiCmd_send_pc_command_from_rom(pc);
	sw_note_program(channel, (uint8_t)next);
	display_show_program((uint8_t)next);
}

// A Tap command that steps the tempo up or down
static bool tap_is_step(const uint8_t *pRom){
	uint8_t mode = pRom[0] & 0x0F;
	return mode == TAP_MODE_UP || mode == TAP_MODE_DOWN;
}

/*
 * Tap command: tap the tempo, start or stop the clock, set the tempo to a
 * fixed BPM, or step it up or down. The new tempo shows on the display; the
 * running clock and the free beat pick it up at once. Or record, play back
 * or erase a run of presses, see record.c.
 */
static uint16_t scale_from, scale_to;	// a Tap Scale's tempo before and after it

static void send_tap(const uint8_t *pRom, uint8_t toggleState){
	uint16_t bpm = tempo_get_bpm();
	uint8_t step = pRom[2] & 0x7F;
	uint32_t pct = (uint32_t)((pRom[2] & 0x7F) | ((pRom[3] & 0x7F) << 7));
	switch(pRom[0] & 0x0F){
	case TAP_MODE_SCALE:
		if(pct == 0) return;
		if(!midiCmd_get_cmd_toggle((uint8_t *)pRom) || toggleState){
			scale_from = bpm;
			tempo_set_bpm((uint16_t)((bpm * pct + 50) / 100));
			scale_to = tempo_get_bpm();
		} else {
			// Back where it was, unless the tempo moved since: then undo the scale
			tempo_set_bpm(bpm == scale_to ? scale_from : (uint16_t)((bpm * 100 + pct / 2) / pct));
		}
		break;
	case TAP_MODE_RECORD:	record_toggle(); return;
	case TAP_MODE_PLAYBACK:	record_playback_toggle(); return;
	case TAP_MODE_ERASE:	record_erase(); return;
	case TAP_MODE_OUT:		return;	// with no CC below it, nothing to tap
	case TAP_MODE_SAVE:		save_tempo(); return;
	case TAP_MODE_CLOCK:
		tempo_clock_toggle();
		break;
	case TAP_MODE_SET:
		tempo_set_bpm((uint16_t)((pRom[2] & 0x7F) | ((pRom[3] & 0x7F) << 7)));
		break;
	case TAP_MODE_UP:
		tempo_set_bpm((uint16_t)(bpm + (step ? step : 1)));
		break;
	case TAP_MODE_DOWN:
		step = step ? step : 1;
		tempo_set_bpm(bpm > step ? (uint16_t)(bpm - step) : 0);	// clamped to the minimum
		break;
	default:
		tempo_tap();
		break;
	}
	display_show_tempo();
}

/*
 * A stored SysEx payload, wrapped in F0 ... F7 and sent to USB and DIN. A
 * SYSEX_VALUE byte takes the value; SYSEX_VALUE | n, the last byte, the Roland
 * checksum of the bytes from the n-th on: what brings their sum to a multiple
 * of 128.
 */
void sw_send_sysex(uint8_t index, uint8_t value){
	if(index >= SYSEX_STRING_COUNT) return;
	const uint8_t *entry = pSysExStrings + index * SYSEX_STRING_STRIDE;
	uint8_t len = entry[0];
	if(len == 0 || len > SYSEX_STRING_MAX) return; // empty or erased flash

	uint8_t msg[SYSEX_STRING_MAX + 2];
	msg[0] = SYSEX_START;
	for(uint8_t i=0; i<len; i++){
		uint8_t b = entry[1+i];
		if(b == SYSEX_VALUE) b = value & 0x7F;
		else if(b > SYSEX_VALUE){
			uint8_t sum = 0;
			for(uint8_t k = b & 0x7F; k < i; k++) sum += msg[1+k];
			b = (uint8_t)(-sum) & 0x7F;
		}
		msg[1+i] = b;
	}
	msg[1+len] = SYSEX_END;

	midiCmd_send_sysex(msg, len + 2);
}

// A SysEx command whose string takes the values of the CC below it
static inline bool cmd_is_sysex_value(const uint8_t *pRom){
	return pRom != NULL && pRom[0] == (CMD_SYSEX_NIBBLE | SYSEX_MODE_VALUE);
}

static void send_stored_sysex(const uint8_t *pRom){
	if(pRom[0] & 0x0F) return;	// a SysEx Value sends through the command below
	sw_send_sysex(pRom[1], pRom[2]);
}

/*
 * The three command lists of a button. A global button's page is the bank set
 * aside for them, so everything that reads a list - a press, the LED feedback,
 * a Macro, the table sw_led_init builds - follows it without knowing about it.
 */
uint8_t* get_rom_pointer(uint8_t page, uint8_t sw, uint8_t cmd){
	page = button_bank(page, sw);
	return pSwitchCmds + (MIDI_ROM_KEY_STRIDE * sw) + (MIDI_ROM_CMD_SIZE * cmd) + (MIDI_ROM_KEY_STRIDE * 8 * page);
}

static uint8_t* get_long_rom_pointer(uint8_t page, uint8_t sw, uint8_t cmd){
	page = button_bank(page, sw);
	return pLongPressCmds + (MIDI_ROM_KEY_STRIDE * sw) + (MIDI_ROM_CMD_SIZE * cmd) + (MIDI_ROM_KEY_STRIDE * 8 * page);
}

static uint8_t* get_double_rom_pointer(uint8_t page, uint8_t sw, uint8_t cmd){
	page = button_bank(page, sw);
	return pDoublePressCmds + (MIDI_ROM_KEY_STRIDE * sw) + (MIDI_ROM_CMD_SIZE * cmd) + (MIDI_ROM_KEY_STRIDE * 8 * page);
}

/*
 * A button's lists whose toggle is on in a bank: set 0 is the short press
 * list, 1 the long and 2 the double. NULL when that list has no toggle or it
 * is off. What these left running, an LFO, a sequence or a pedal's target, is
 * what a power cycle or a bank change sets up again.
 */
#define LIST_SETS 3
static uint8_t* toggled_list(uint8_t bank, uint8_t sw, uint8_t set){
	sw_t *s = &a_sw_obj[sw];
	uint32_t has = 1UL << bank, on = 1UL << button_bank(bank, sw);
	switch(set){
	case 0:	return ((s->led_cmd_toggle & has) && (s->switch_toggle_state & on)) ? get_rom_pointer(bank, sw, 0) : NULL;
	case 1:	return ((s->long_cmd_toggle & has) && (s->long_toggle_state & on)) ? get_long_rom_pointer(bank, sw, 0) : NULL;
	default: return ((s->double_cmd_toggle & has) && (s->double_toggle_state & on)) ? get_double_rom_pointer(bank, sw, 0) : NULL;
	}
}

/*
 * Whether a command does anything at all, which is what tells a button it has
 * long press or double press commands. The empty command type counts when its
 * low nibble names one of the commands that share it (Wait, Exp, MMC, Song and
 * the rest), so a long press that only sends one of those still fires.
 */
static inline uint8_t cmd_is_present(const uint8_t *pRom){
	uint8_t t = *pRom & 0xF0;
	// A Listen only says how the list's state is reported: it fires nothing
	if(t == CMD_NO_CMD_NIBBLE) return (*pRom & 0x0F) != 0 && (*pRom & 0x0F) != CMD_LISTEN_MODE;
	return t != 0xF0; // 0xF0 = erased flash
}

// Listen: the CC a device reports the list's state on, see feedback_list_state
static inline bool cmd_is_listen(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_LISTEN_MODE;
}

/*
 * Cycle buttons. Cycle commands split a button's short press list into states:
 * the commands before the first Cycle are state 1, those after it state 2, and
 * so on. Each press sends the next state's commands, back to state 1 after the
 * last, and the display shows the label of the state last sent. A button starts
 * before its first state, so its first press sends state 1. Every button of
 * every bank keeps its place while the pedal is on; a change of configuration
 * or a power cycle starts them all again.
 */
#define CYCLE_NONE	(0xFF)	// nothing sent yet
static uint8_t cycle_pos[CFG_BUTTONS];	// all CYCLE_NONE from sw_init()

static inline bool cmd_is_cycle(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_CYCLE_MODE;
}

// Number of states of a list, 1 for a list without Cycle commands
static uint8_t cycle_states(const uint8_t *base){
	uint8_t n = 1;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		if(cmd_is_cycle(base + j * MIDI_ROM_CMD_SIZE)) n++;
	}
	return n;
}

// The Cycle command opening a state, or 0xFF for state 0 (or one past the last)
static uint8_t cycle_marker(const uint8_t *base, uint8_t state){
	if(state == 0) return 0xFF;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		if(cmd_is_cycle(base + j * MIDI_ROM_CMD_SIZE) && --state == 0) return j;
	}
	return 0xFF;
}

// First command of a state
static uint8_t cycle_first(const uint8_t *base, uint8_t state){
	uint8_t marker = cycle_marker(base, state);
	return (marker == 0xFF) ? 0 : (uint8_t)(marker + 1);
}

/*
 * Move a button of a bank to a state and return the first command of that
 * state; 0 for a button that does not cycle. to is CYCLE_NEXT (a press), or
 * as a Button command's cycle action has it (1.51): BUTTON_CYCLE_BACK,
 * BUTTON_CYCLE_RESET (before the first, as it starts) or a state from 0, the
 * last one when past it.
 */
#define CYCLE_NEXT	(0xFE)
static __attribute__((noinline)) uint8_t cycle_move(uint8_t bank, uint8_t i, uint8_t to){
	const uint8_t *base = get_rom_pointer(bank, i, 0);
	uint8_t n = cycle_states(base);
	if(n == 1) return 0;
	uint8_t *pos = &cycle_pos[button_bank(bank, i) * MIDI_NUM_SWITCHES + i];
	uint8_t p = *pos;
	if(to == CYCLE_NEXT) to = (p == CYCLE_NONE || p + 1 >= n) ? 0 : (uint8_t)(p + 1);
	else if(to == BUTTON_CYCLE_BACK) to = (p == CYCLE_NONE || p == 0) ? (uint8_t)(n - 1) : (uint8_t)(p - 1);
	else if(to == BUTTON_CYCLE_RESET) to = CYCLE_NONE;
	else if(to >= n) to = (uint8_t)(n - 1);
	*pos = to;
	display_request_refresh();
	return cycle_first(base, to);
}

// First command of the state a button of a bank last sent
static uint8_t cycle_current_first(uint8_t bank, uint8_t i){
	uint8_t pos = cycle_pos[button_bank(bank, i) * MIDI_NUM_SWITCHES + i];
	if(pos == CYCLE_NONE) return 0;
	return cycle_first(get_rom_pointer(bank, i, 0), pos);
}

/*
 * Reveal: while a Bank command in BANK_MODE_REVEAL is held, every button shows
 * the label of its long press in place of its own, and a dash if it has none.
 */
static bool reveal = false;

static void set_reveal(bool on){
	reveal = on;
	display_request_refresh();
}

static const uint8_t *direct_label(uint8_t sw);

/*
 * Lock: a Bank command in BANK_MODE_LOCK locks every switch, Bank Up and Down
 * too, so nothing goes out when the pedal is stepped on between songs or
 * carried. Only a combination or a button whose list holds a Lock still
 * answers, and its Lock unlocks. The info line says LOCKED. It is not kept:
 * a power cycle or another configuration starts unlocked.
 */
static bool locked = false;

bool sw_locked(void){
	return locked;
}

static void set_locked(bool on){
	locked = on;
	display_request_refresh();	// the info line under the readout
	display_show_message(on ? "LOCKED" : "UNLOCKED");
}

static bool list_has_lock(const uint8_t *base){
	for(uint8_t c=0; base && c<MIDI_NUM_COMMANDS_PER_SWITCH; c++){
		if(base[c * MIDI_ROM_CMD_SIZE] == (CMD_BANK_NIBBLE | BANK_MODE_LOCK)) return true;
	}
	return false;
}

// Whether a button of the bank showing still answers while locked
static bool lock_passes(uint8_t sw){
	uint8_t bank = switch_current_page;
	return list_has_lock(get_rom_pointer(bank, sw, 0)) || list_has_lock(get_long_rom_pointer(bank, sw, 0))
			|| (flash_settings_double_stored() && list_has_lock(get_double_rom_pointer(bank, sw, 0)));
}

const uint8_t *sw_button_label(uint8_t bank, uint8_t sw){
	if(sw_preview_bank() != 0xFF && (sw_preview_bank() & PREVIEW_DIRECT)) return direct_label(sw);
	uint8_t shown = bank;
	bank = button_bank(bank, sw);	// a global button shows the stored label
	uint16_t k = (uint16_t)(bank * MIDI_NUM_SWITCHES + sw);
	if(reveal){
		static const uint8_t none[BUTTON_LABEL_LEN] = {'-', ' ', ' ', ' '};
		const uint8_t *all = flash_settings_long_labels();
		const uint8_t *l = all ? all + k * BUTTON_LABEL_LEN : NULL;
		return (l && l[0] != 0xFF && l[0] != ' ') ? l : none;
	}
	const uint8_t *own = pButtonLabels + k * BUTTON_LABEL_LEN;
	// Follow the same bank (including global buttons) for the label and its source.
	const uint8_t *on = flash_settings_on_labels();
	if(on){
		const uint8_t *sources = on + (EXT2_LABEL_SOURCES_OFF - EXT2_ON_LABELS_OFF);
		on += k * BUTTON_LABEL_LEN;
		if(on[0] != 0xFF && on[0] != ' '){
			uint8_t source = (sources[k / 4] >> (2 * (k % 4))) & 3;
			switch(source){
			case 1: if(switch_down(SW_E_GPIO_Port, SW_E_Pin)) return on; break;
			case 2: if(switch_down(SW_5_GPIO_Port, SW_5_Pin)) return on; break;
			default:	// erased or zero: the original toggle label
				if(sw_button_is_toggle(shown, sw) && sw_get_toggle_state(shown, sw)) return on;
			}
		}
	}
	uint8_t pos = cycle_pos[k];
	if(pos == CYCLE_NONE) return own;
	const uint8_t *base = get_rom_pointer(bank, sw, 0);
	uint8_t marker = cycle_marker(base, pos);
	if(marker == 0xFF) return own;
	uint8_t index = base[marker * MIDI_ROM_CMD_SIZE + 1];
	if(index >= CYCLE_LABEL_COUNT) return own;	// CYCLE_NO_LABEL
	return pCycleLabels + index * BUTTON_LABEL_LEN;
}

uint8_t sw_bank_jump_step(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_BANK_JUMP_STEP];
	if(v > 0 && v < MIDI_NUM_BANKS) return v;
	return v == BANK_JUMP_DISABLED ? 0 : 8;
}

// A bank change requested by a command is applied only once the whole command
// list has run, so the remaining commands still come from the bank the button
// belongs to.
static uint8_t pending_bank = 0xFF;
// A configuration switch asked for by a Bank command: a slot, CONFIG_NEXT, or
// 0xFF for none. Applied once every button is released, see handle_switches.
static uint8_t pending_config = 0xFF;
// A Page command waiting for its list to finish: the bank holding the page, or
// 0xFF for none. See toggle_page().
static uint8_t pending_page = 0xFF;
/*
 * Flags for the list of a button pressed by a scene or by its exclusive group
 * rather than by a foot: LIST_SKIP_BANK while one is running, so such a button
 * cannot change the bank halfway through and leave the rest acting on another.
 */
static uint8_t trigger_flags = 0;
/*
 * Second page of a bank: another bank shown in its place while the bank stays
 * the one the song is in. page_home is that bank while a page is shown, 0xFF
 * otherwise.
 */
static uint8_t page_home = 0xFF;
/*
 * The bank left by the last bank change, whoever asked for it: a button, the
 * computer or a command. A Bank command in Back mode returns to it, so a
 * detour to a utility bank costs one button there. 0xFF until the first
 * change, and a Back command then does nothing.
 */
static uint8_t previous_bank = 0xFF;

// Commands stored for "entering this bank"
static uint8_t* get_bank_enter_pointer(uint8_t bank, uint8_t cmd){
	return pBankEnterCmds + (MIDI_ROM_KEY_STRIDE * bank) + (MIDI_ROM_CMD_SIZE * cmd);
}

static inline bool cmd_is_exp(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_EXP_MODE;
}

// The 14 bit value the MMC and Song commands carry in their last two bytes
static inline uint16_t cmd_value14(const uint8_t *pRom){
	return (uint16_t)(pRom[2] & 0x7F) | ((uint16_t)(pRom[3] & 0x7F) << 7);
}

/*
 * Exp: point an expression pedal somewhere else. A toggling one does it while
 * its button is on and gives the pedal back its own target when switched off.
 */
static const uint8_t *exp_label(const uint8_t *cmd){
	int32_t slot = button_command_index(cmd);
	if(slot < 0) return NULL;
	// Short, long and double lists share one label per bank and switch.
	uint32_t button = ((uint32_t)slot / MIDI_NUM_COMMANDS_PER_SWITCH) % (MIDI_NUM_BANKS * MIDI_NUM_SWITCHES);
	return pButtonLabels + button * BUTTON_LABEL_LEN;
}

/*
 * Setting (1.52): the USB thru, an output or the LEDs' brightness changed live,
 * and the display says how it is now, "DIN OFF". From 1.54 also the thru's
 * channel and transposition, "THRU CH2", "TRANS +12". A toggling one puts the
 * configured way back when switched off.
 */
static void run_setting(const uint8_t *pRom, uint8_t toggleState){
	static const char names[3][5] = {"THRU", "DIN", "USB"};
	uint8_t which = pRom[1] & 0x7F;
	uint8_t value = ((pRom[1] & 0x80) && !toggleState) ? SETTING_CONFIGURED : pRom[2];
	char msg[10];
	if(which == SETTING_LEDS){
		snprintf(msg, sizeof(msg), "LEDS %u%%", leds_set_brightness(value));
		update_leds_on_bank_change();	// the levels of the LEDs lit already
	}
	else if(which < SETTING_LEDS) snprintf(msg, sizeof(msg), "%s %s", names[which], midiCmd_setting(which, value) ? "ON" : "OFF");
	else if(which == SETTING_THRU_CHANNEL){
		uint8_t ch = midiCmd_setting(which, value);
		if(ch) snprintf(msg, sizeof(msg), "THRU CH%u", ch);
		else strcpy(msg, "THRU CH -");
	}
	else if(which <= SETTING_TRANSPOSE_BY){
		midiCmd_setting(which, value);
		int8_t t = midiCmd_transpose();	// no %+d in this printf
		snprintf(msg, sizeof(msg), "TRANS %c%d", t > 0 ? '+' : ' ', t);
	}
	else return;
	display_show_message(msg);
}

static const uint16_t lfo_div_ticks[LFO_DIV_COUNT] = LFO_DIV_TICKS;

static void send_exp(const uint8_t *pRom, uint8_t toggleState){
	uint8_t pedal = pRom[1] & 0x7F;
	bool off = (pRom[1] & 0x80) && !toggleState;
	if(pRom[2] == EXP_TARGET_LOOP){
		expression_loop(pedal, off ? 0 : lfo_div_ticks[pRom[3] < LFO_DIV_COUNT ? pRom[3] : LFO_DIV_COUNT - 1]);
	}
	else if(off){
		expression_set_target(pedal, EXP_TARGET_RESET, 0, NULL);
	} else {
		expression_set_target(pedal, pRom[2], pRom[3], exp_label(pRom));
	}
}

static inline bool cmd_is_exp_add(const uint8_t *pRom){
	return cmd_is_exp(pRom) && pRom[2] == EXP_TARGET_ADD;
}

/*
 * Exp in Add mode, with the CC command right below it: the pedal sends that
 * CC too, its Off value at the heel and its On value at the toe, an Off left
 * empty counting as 0. A toggling one stops when switched off.
 */
static void exp_add(const uint8_t *add, const uint8_t *cc, uint8_t toggleState){
	uint8_t heel = (cc[3] <= 127) ? cc[3] : 0;
	bool on = !(add[1] & 0x80) || toggleState;
	expression_add_cc(add[1] & 0x7F, cc[0] & 0x0F, cc[1] & 0x7F, heel, cc[2] & 0x7F, on);
}

/*
 * What Exp commands have done lasts until the bank changes, and then the
 * pedals start from the new bank's own targets, overridden by the toggling
 * Exp commands of its buttons that are on, in any of their three lists. So
 * the pedals always match the LEDs, however the bank was left.
 */
// The Exp commands of a list, as if it ran switched on; only the toggling
// ones when toggling_only
static void exp_cmds_of_list(const uint8_t *list, bool toggling_only){
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		const uint8_t *pRom = list + j * MIDI_ROM_CMD_SIZE;
		if(cmd_is_cycle(pRom) || cmd_is_leave(pRom)) break;
		if(!cmd_is_exp(pRom) || (toggling_only && !(pRom[1] & 0x80)) || pRom[2] == EXP_TARGET_LOOP) continue;
		if(!cmd_is_exp_add(pRom)){
			send_exp(pRom, MIDI_CONTROL_ON);
		} else if(j + 1 < MIDI_NUM_COMMANDS_PER_SWITCH
				&& (pRom[MIDI_ROM_CMD_SIZE] & 0xF0) == CMD_CC_NIBBLE){
			exp_add(pRom, pRom + MIDI_ROM_CMD_SIZE, MIDI_CONTROL_ON);
		}
	}
}

static void exp_targets_for_bank(void){
	expression_clear_targets();
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		for(uint8_t set=0; set<LIST_SETS; set++){
			uint8_t *list = toggled_list(switch_current_page, i, set);
			if(list != NULL) exp_cmds_of_list(list, true);
		}
	}
}

// The bank the song is in: the one shown, or the one whose page is shown
static uint8_t home_bank(void){
	return (page_home != 0xFF) ? page_home : switch_current_page;
}

/*
 * Bank preview (Bank_Preview): the bank switches only step through the banks
 * on the display, and nothing is sent until one of the eight buttons confirms
 * the bank shown, so brushing a bank switch mid-song cannot change the patch.
 * The confirming press does nothing else. Stepping back to the bank you are
 * in, or no button for Bank_Preview seconds, drops the preview.
 */
static uint8_t preview_bank = 0xFF;
static uint32_t preview_tick = 0;
static uint8_t preview_from;		// the place in the setlist it began at
static uint8_t preview_held = 0;	// buttons whose press confirmed, until let go

static uint32_t bank_preview_ms(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_BANK_PREVIEW];
	if(v == 0 || v > BANK_PREVIEW_MAX_S) return 0;
	return (uint32_t)v * 1000;
}

static void preview_end(void){
	if(preview_bank == 0xFF) return;
	preview_bank = 0xFF;
	display_preview(0xFF);
}

uint8_t sw_preview_bank(void){
	return preview_bank;
}

/*
 * Bank Direct: a Bank command in BANK_MODE_DIRECT turns the buttons into a
 * bank chooser, through the preview. Buttons 1-4 show the four groups of
 * eight banks, then the eight buttons the names of the group's banks, and the
 * second press goes there. A-D on the first step, or DIRECT_WAIT_MS with no
 * press, drop it.
 */
#define DIRECT_WAIT_MS	(10000)

static void direct_show(uint8_t value){
	preview_bank = value;
	preview_tick = HAL_GetTick();
	display_preview(value);
}

static const uint8_t *direct_label(uint8_t sw){
	static uint8_t text[8];	// the first BUTTON_LABEL_LEN are shown
	uint8_t group = preview_bank & 0x7F;
	if(!group){
		if(sw >= 4) return (const uint8_t *)"-   ";
		snprintf((char *)text, sizeof(text), "%u+  ", sw * DIRECT_GROUP);
		return text;
	}
	uint8_t bank = (uint8_t)((group - 1) * DIRECT_GROUP + sw);
	const uint8_t *name = pBankStrings + 12 * bank;
	if(name[0] != 0xFF && name[0] != ' ') return name;
	snprintf((char *)text, sizeof(text), "%u   ", bank);
	return text;
}

// Each ASCII label character carries one button setting in its high bit.
static bool button_label_flag(uint8_t bank, uint8_t sw, uint8_t character){
	uint8_t c = pButtonLabels[(bank * MIDI_NUM_SWITCHES + sw) * BUTTON_LABEL_LEN + character];
	return c != 0xFF && (c & LABEL_OPTION_BIT);
}

/*
 * Reset on bank change: a button whose label carries LABEL_RESET_BIT goes back
 * to off, its long and double press toggles too, and a cycle button back to
 * before its first state, as the bank it belongs to is left. Nothing is sent:
 * the bank you go to sets the device up with its own commands. A global button
 * so marked starts again on every bank change.
 */
static void reset_bank_buttons(uint8_t bank){
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		uint8_t b = button_bank(bank, i);
		if(!button_label_flag(b, i, 0)) continue;
		uint32_t keep = ~(1UL << b);
		a_sw_obj[i].switch_toggle_state &= keep;
		a_sw_obj[i].long_toggle_state &= keep;
		a_sw_obj[i].double_toggle_state &= keep;
		a_sw_obj[i].listen_look_lo &= keep;
		a_sw_obj[i].listen_look_hi &= keep;
		cycle_pos[b * MIDI_NUM_SWITCHES + i] = CYCLE_NONE;
	}
}

static void goto_bank(uint8_t bank){
	preview_end();	// however the bank changes, a bank being chosen is dropped
	if(bank >= MIDI_NUM_BANKS) return;
	if(page_home == 0xFF && bank == switch_current_page) return;
	if(bank == page_home){
		toggle_page(0xFF);	// back from its page: the bank itself is not left
		return;
	}
	settle_pending_presses();
	previous_bank = home_bank();
	if(page_home != 0xFF){
		// Leaving the bank from its page leaves the page first
		fire_bank_leave_cmds(switch_current_page);
		reset_bank_buttons(switch_current_page);
		switch_current_page = page_home;
		page_home = 0xFF;
	}
	fire_bank_leave_cmds(switch_current_page);
	reset_bank_buttons(switch_current_page);
	tempo_tapout_stop_all();	// a page keeps them, a bank change does not
	switch_current_page = bank;
	exp_targets_for_bank();
	update_leds_on_bank_change();
	display_setBankName(switch_current_page);
	state_store_mark_dirty();
	fire_bank_enter_cmds(bank);
}

static void show_page(uint8_t bank){
	switch_current_page = bank;
	update_leds_on_bank_change();
	display_showPage(bank);
	state_store_mark_dirty();
}

// Show the target directly. The home bank stays active while its pages run
// their own leave/enter commands, so expression overrides survive each step.
static void change_to_page(uint8_t target){
	if(target >= MIDI_NUM_BANKS || target == switch_current_page) return;
	settle_pending_presses();
	uint8_t home = home_bank();
	if(switch_current_page != home) fire_bank_leave_cmds(switch_current_page);
	page_home = target == home ? 0xFF : home;
	show_page(target);
	if(target != home) fire_bank_enter_cmds(target);
}

static void toggle_page(uint8_t target){
	change_to_page(page_home != 0xFF ? page_home : target);
}

// Requested from interrupt context; applied at the top of handle_switches.
static volatile uint8_t requested_bank = 0xFF;
static volatile uint8_t requested_song = 0xFF;
static volatile bool bank_asked;	// from the request until its change is done

bool sw_bank_asked(void){
	return bank_asked;
}

// A title that came with an earlier request is not this one's
static void bank_ask(void){
	display_host_settle();
	bank_asked = true;
}

void sw_request_bank(uint8_t bank){
	if(bank >= MIDI_NUM_BANKS) return;
	requested_bank = bank;
	bank_ask();
}

void sw_request_song(uint8_t index){
	requested_song = index;
	bank_ask();
}

// Lists the MIDI map asks for from the USB interrupt, run by handle_switches:
// the bank, the button and which of its lists as a Macro names them, and on
#define LIST_REQUESTS	(8)
static volatile uint8_t list_req[LIST_REQUESTS][3];
static volatile uint8_t list_req_in = 0, list_req_out = 0;

void sw_request_list(uint8_t bank, uint8_t which, bool on){
	uint8_t next = (uint8_t)((list_req_in + 1) % LIST_REQUESTS);
	if(next == list_req_out) return;	// full: a host sending faster than lists run
	list_req[list_req_in][0] = bank;
	list_req[list_req_in][1] = which;
	list_req[list_req_in][2] = on;
	list_req_in = next;
}

/*
 * Setlist: when enabled, relative bank moves follow a stored order instead of
 * the bank numbers. The list ends at the first entry that is not a valid bank,
 * so erased flash (0xFF) is simply an empty list. Absolute jumps (GoTo, bank
 * change from MIDI) are unaffected.
 *
 * A configuration holds up to SETLIST_COUNT of them (1.33), one a show; a
 * Bank command in BANK_MODE_SETLIST picks the one followed, which the pedal
 * remembers through power off (state_store.c) until the configuration changes.
 */
static uint8_t setlist_active;
static uint8_t setlist_at;	// the place in it last stepped to, see setlist_find
static bool setlist_notice;	// show which, once the bank change is through

static const uint8_t *setlist_banks(uint8_t which){
	const uint8_t *l = flash_settings_setlist(which);
	return l ? l : flash_settings_setlist(0);
}

static uint8_t setlist_count(const uint8_t *l){
	uint8_t n = 0;
	while(n < SETLIST_MAX && l[n] < MIDI_NUM_BANKS) n++;
	return n;
}

static uint8_t setlist_len(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_SETLIST_MODE];
	if(v != 1 && v != SETLIST_SHOWN) return 0;
	return setlist_count(setlist_banks(setlist_active));
}

uint8_t sw_setlist_active(void){
	return setlist_active;
}

void sw_setlist_restore(uint8_t which){
	setlist_active = (which < SETLIST_COUNT) ? which : 0;
}

/*
 * Follow setlist `which`, or the next one holding songs for SETLIST_NEXT,
 * from its first song. A list with no songs is not taken: it says so.
 */
static void setlist_select(uint8_t which){
	if(which == SETLIST_NEXT){
		which = 0xFF;
		for(uint8_t k=1; k<=SETLIST_COUNT; k++){
			uint8_t s = (uint8_t)((setlist_active + k) % SETLIST_COUNT);
			if(flash_settings_setlist(s) && setlist_count(flash_settings_setlist(s))){ which = s; break; }
		}
	}
	const uint8_t *l = (which < SETLIST_COUNT) ? flash_settings_setlist(which) : NULL;
	if(!l || !setlist_count(l)){
		display_show_message("NO SONGS");
		return;
	}
	setlist_active = which;
	setlist_at = 0;
	pending_bank = l[0];
	setlist_notice = true;
	state_store_mark_dirty();
}

// Where a bank is in the setlist, -1 for nowhere: the place the pedal is at
// when it is that bank's, as a song can be played twice, or the first
static int16_t setlist_find(const uint8_t *l, uint8_t n, uint8_t bank){
	if(setlist_at < n && l[setlist_at] == bank) return setlist_at;
	for(uint8_t i=0; i<n; i++) if(l[i] == bank) return i;
	return -1;
}

static uint8_t setlist_step(uint8_t n, uint8_t from, int16_t delta){
	const uint8_t *l = setlist_banks(setlist_active);
	int16_t j = setlist_find(l, n, from);
	// Off the list: Up enters at the start, Down at the end
	if(j < 0) j = (delta >= 0) ? 0 : n - 1;
	else j += delta;
	while(j < 0) j += n;
	while(j >= n) j -= n;
	setlist_at = (uint8_t)j;
	display_request_refresh();	// the place, when the bank is the same
	return l[j];
}

// A bank's place in the setlist followed, counted from 1; 0 when it has none
static uint8_t setlist_place(uint8_t bank){
	return (uint8_t)(setlist_find(setlist_banks(setlist_active), setlist_len(), bank) + 1);
}

/*
 * Where the song is in the setlist, for the display (Setlist_Display): its
 * place counted from 1 and the bank after it, 0xFF after the last song.
 * 0 when not shown or not in the list.
 */
uint8_t sw_setlist_place(uint8_t *count, uint8_t *next){
	if(pGlobalSettings[GLOBAL_SETTINGS_SETLIST_MODE] != SETLIST_SHOWN) return 0;
	const uint8_t *l = setlist_banks(setlist_active);
	uint8_t n = setlist_len(), at = setlist_place(home_bank());
	*count = n;
	*next = (at < n) ? l[at] : 0xFF;
	return at;
}

// Step through the banks from a bank, wrapping around at both ends
static uint8_t bank_step_from(uint8_t from, int16_t delta){
	uint8_t n = setlist_len();
	if(n) return setlist_step(n, from, delta);

	int16_t b = (int16_t)from + delta;
	while(b < 0) b += MIDI_NUM_BANKS;
	while(b >= MIDI_NUM_BANKS) b -= MIDI_NUM_BANKS;
	return (uint8_t)b;
}

// ... from the bank the song is in
static uint8_t bank_step(int16_t delta){
	return bank_step_from(home_bank(), delta);
}

static uint32_t long_press_threshold_ms(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_LONG_PRESS];
	if(v == 0 || v == 0xFF) return 500;
	return (uint32_t)v * 10;
}

// How long after a tap a second press still makes it a double press
static uint32_t double_press_window_ms(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_DOUBLE_PRESS];
	if(v == 0 || v == 0xFF) return 300;
	return (uint32_t)v * 10;
}

static inline uint8_t sanitize_led_mode(uint8_t mode){
	// Erased flash (0xFF) or any unknown value falls back to Normal
	return (mode <= LED_MODE_ALWAYS_ON) ? mode : LED_MODE_NORMAL;
}

// 0=Normal, 1=Reverse, 2=AlwaysOn(Blink), read from the per-button LED mode table
uint8_t get_button_led_mode(uint8_t sw){
	uint8_t v = pButtonLedModes[sw_bank(sw) * MIDI_NUM_SWITCHES + sw];
	if(v == 0xFF) return LED_MODE_NORMAL;
	return sanitize_led_mode(v & LED_MODE_MASK);
}

// Exclusive group of a button of the current bank, 0 for none. Shares the
// LED mode byte, whose top bits older configurations always left at zero.
static uint8_t get_button_group(uint8_t sw){
	uint8_t v = pButtonLedModes[sw_bank(sw) * MIDI_NUM_SWITCHES + sw];
	if(v == 0xFF) return 0;
	return (v >> BUTTON_GROUP_SHIFT) & BUTTON_GROUP_MASK;
}

// Whether a button of the current bank asks its LED to flash at the tempo,
// as a Tap button's does. Shares the LED mode byte, in a bit older
// configurations always left at zero.
static bool get_button_tempo_flash(uint8_t sw){
	uint8_t v = pButtonLedModes[sw_bank(sw) * MIDI_NUM_SWITCHES + sw];
	if(v == 0xFF) return false;
	return (v & BUTTON_TEMPO_FLASH) != 0;
}

uint8_t get_bank_down_led_mode(){ // SW_E is Bank Down
	return sanitize_led_mode(pGlobalSettings[GLOBAL_SETTINGS_BANK_DOWN_LED]);
}

uint8_t get_bank_up_led_mode(){ // SW_5 is Bank Up
	return sanitize_led_mode(pGlobalSettings[GLOBAL_SETTINGS_BANK_UP_LED]);
}

// Helper to determine LED state based on Mode and Press state
// pressed: 1 if button is held down (physically)
// mode: 0=Normal, 1=Reverse, 2=AlwaysOn
// Brightness level (0..LEDS_LEVELS) an LED should have given whether its
// button is active and its light mode. "Lit at rest" (Reverse/AlwaysOn while
// inactive) uses the rest brightness so it can be dimmer than an active LED.
uint8_t calculate_led_state(uint8_t pressed, uint8_t mode){
	uint32_t tick = HAL_GetTick();
	uint8_t blink_on = ((tick % 200) < 100) ? 1 : 0; // 50% duty, 200ms period

	if(mode == 2){ // AlwaysOn: lit at rest, blinks while active
		return pressed ? (blink_on ? leds_level_active() : 0) : leds_level_rest();
	} else if (mode == 1){ // Reverse: lit at rest, off while active
		return pressed ? 0 : leds_level_rest();
	} else { // Normal
		return pressed ? leds_level_active() : 0;
	}
}

static uint8_t listen_look(const sw_t *sw, uint8_t b){
	return (uint8_t)(((sw->listen_look_lo >> b) & 1U) | (((sw->listen_look_hi >> b) & 1U) << 1));
}

static void set_listen_look(sw_t *sw, uint8_t b, uint8_t look){
	uint32_t bit = 1UL << b;
	sw->listen_look_lo = (look & 1U) ? (sw->listen_look_lo | bit) : (sw->listen_look_lo & ~bit);
	sw->listen_look_hi = (look & 2U) ? (sw->listen_look_hi | bit) : (sw->listen_look_hi & ~bit);
}

// Brightness of a toggle button's LED: its light mode, unless a Listen
// reported a state that blinks or is dimmed
static uint8_t toggle_led_level(uint8_t i, uint8_t active){
	uint8_t look = active ? listen_look(&a_sw_obj[i], sw_bank(i)) : LISTEN_STEADY;
	uint32_t tick = HAL_GetTick();
	switch(look){
	case LISTEN_SLOW:	return ((tick % 1000) < 500) ? leds_level_active() : 0;
	case LISTEN_FAST:	return ((tick % 250) < 125) ? leds_level_active() : 0;
	case LISTEN_DIM:	return leds_level_rest();
	default:			return calculate_led_state(active, get_button_led_mode(i));
	}
}

// Note a Tap command in any of a button's lists, for the beat flash
static void note_tap_cmd(sw_t *sw, uint8_t page, const uint8_t *pCmd){
	if((pCmd[0] & 0xF0) != CMD_TAP_NIBBLE) return;
	switch(pCmd[0] & 0x0F){
	case TAP_MODE_TAP:   sw->tap_blink |= (1UL<<page); break;
	case TAP_MODE_CLOCK: sw->clock_blink |= (1UL<<page); break;
	case TAP_MODE_RECORD: sw->rec_blink |= (1UL<<page); break;
	default: break;	// setting the tempo is no reason to flash
	}
}

static void tap_led_task(void);

/*
 * The numbers some toggle CC or Note command, in any bank and list, carries:
 * an incoming message with another number cannot change anything, and the
 * LED_Feedback lets it go without looking through every command. Built with
 * the LED table, so a new configuration or an edit on the pedal updates it.
 */
static uint32_t feedback_numbers[128 / 32];
// Some list holds a Listen, which is heard whether LED_Feedback is on or not
static bool listen_present = false;

static void feedback_numbers_clear(void){
	for(uint8_t k=0; k<128 / 32; k++) feedback_numbers[k] = 0;
	listen_present = false;
}

static void feedback_numbers_note(const uint8_t *pRom){
	uint8_t type = pRom[0] & 0xF0;
	bool listen = cmd_is_listen(pRom);
	if(((type == CMD_CC_NIBBLE || type == CMD_NOTE_NIBBLE) && (pRom[1] & 0x80)) || listen){
		uint8_t n = pRom[1] & 0x7F;
		feedback_numbers[n / 32] |= 1UL << (n % 32);
	}
	if(listen) listen_present = true;
}

static inline bool feedback_numbers_has(uint8_t n){
	n &= 0x7F;
	return (feedback_numbers[n / 32] >> (n % 32)) & 1U;
}

void sw_led_init(void){
	feedback_numbers_clear();
	// Scan all commands in flash, and build the table of whether the LED should toggle with the switch, or be momentary
	for(int page=0; page<MIDI_NUM_BANKS; page++){
		for(int sw=0; sw<8; sw++){
			// Clear the toggle bit
			a_sw_obj[sw].led_cmd_toggle &= ~(1UL<<page);
			a_sw_obj[sw].tap_blink &= ~(1UL<<page);
			a_sw_obj[sw].clock_blink &= ~(1UL<<page);
			a_sw_obj[sw].rec_blink &= ~(1UL<<page);

			for(int cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
				uint8_t *pCmd = get_rom_pointer(page, sw, cmd);
				if(midiCmd_get_cmd_toggle(pCmd)){
					a_sw_obj[sw].led_cmd_toggle |= (1UL<<page);
				}
				feedback_numbers_note(pCmd);
				note_tap_cmd(&a_sw_obj[sw], page, pCmd);
			}

			// Same for the long press command set
			a_sw_obj[sw].long_cmd_present &= ~(1UL<<page);
			a_sw_obj[sw].long_cmd_toggle &= ~(1UL<<page);
			for(int cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
				uint8_t *pCmd = get_long_rom_pointer(page, sw, cmd);
				feedback_numbers_note(pCmd);
				note_tap_cmd(&a_sw_obj[sw], page, pCmd);
				if(cmd_is_present(pCmd)){
					a_sw_obj[sw].long_cmd_present |= (1UL<<page);
					if(midiCmd_get_cmd_toggle(pCmd)){
						a_sw_obj[sw].long_cmd_toggle |= (1UL<<page);
					}
				}
			}

			// And the double press set, which lives in the extension area and
			// only counts when the tools wrote it for this configuration
			a_sw_obj[sw].double_cmd_present &= ~(1UL<<page);
			a_sw_obj[sw].double_cmd_toggle &= ~(1UL<<page);
			if(flash_settings_double_stored()){
				for(int cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
					uint8_t *pCmd = get_double_rom_pointer(page, sw, cmd);
					feedback_numbers_note(pCmd);
					note_tap_cmd(&a_sw_obj[sw], page, pCmd);
					if(cmd_is_present(pCmd)){
						a_sw_obj[sw].double_cmd_present |= (1UL<<page);
						if(midiCmd_get_cmd_toggle(pCmd)){
							a_sw_obj[sw].double_cmd_toggle |= (1UL<<page);
						}
					}
				}
			}
			a_sw_obj[sw].press_state = PRESS_IDLE;
		}
	}
	// The bank switches' lists, which follow the host as the buttons do
	for(uint8_t l=0; l<BANK_SWITCH_LISTS; l++){
		for(uint8_t cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
			feedback_numbers_note(bank_switch_rom(l, 0, cmd));
		}
	}

	ccinc_reset();
	pending_clear();

	// Init all delayed cmds to off
	for(int i=0; i<MAX_DELAYED_CMDS; i++){
		delayed_cmds[i].systick_timout = UINT32_MAX;
	}

	// Init all the LEDs based on current page (0) and settings
	update_leds_on_bank_change();
}


/*
 * Functions for the command duration, i.e. delay until switching a cmd/note/pb off.
 */
int get_available_delayed_cmd_slot(void){
	for(int i=0; i<MAX_DELAYED_CMDS; i++){
		if(delayed_cmds[i].systick_timout == UINT32_MAX){
			return i;
		}
	}

	return -1;
}

void handle_delayed_cmds(void){
	for(int i=0; i<MAX_DELAYED_CMDS; i++){
		uint32_t due = delayed_cmds[i].systick_timout;
		if(due != UINT32_MAX && (int32_t)(HAL_GetTick() - due) > 0){	// safe across the tick wrapping
			uint8_t* pRom = delayed_cmds[i].pRomCmd;
			// The Off goes where the On went, whatever Chan command sent it
			midiCmd_force_channel(delayed_cmds[i].channel);
			midiCmd_limit_outputs(delayed_cmds[i].outputs_off);
			switch(*pRom & 0xF0){
			case CMD_PB_NIBBLE:
				midiCmd_send_pb_command_from_rom(pRom, MIDI_CONTROL_OFF);
				break;
			case CMD_NOTE_NIBBLE:
				midiCmd_send_note_command_from_rom(pRom, MIDI_CONTROL_OFF);
				break;
			case CMD_KEY_NIBBLE:
				update_keyboard_state(pRom[1], pRom[2], 0); // Release
				break;
			case CMD_MEDIA_NIBBLE:
				send_media_usage(0); // Release
				break;
			default:
				break;
			}
			midiCmd_force_channel(0);
			midiCmd_limit_outputs(0);
			delayed_cmds[i].systick_timout = UINT32_MAX;
		}
	}
}

// Sets the cmd point to switch off and the delay timeout into the delayed cmds table
void set_cmd_duration_delay(uint8_t *pRom){
	int slot = get_available_delayed_cmd_slot();
	if(slot >= 0){
		delayed_cmds[slot].pRomCmd = pRom;
		delayed_cmds[slot].channel = midiCmd_forced_channel();
		delayed_cmds[slot].outputs_off = midiCmd_outputs_off();
		uint32_t due = HAL_GetTick() + midiCmd_get_delay(pRom);
		delayed_cmds[slot].systick_timout = due - (due == UINT32_MAX);	// that one means free
	}
}

static int8_t send_cc_rom(uint8_t *pRom, uint8_t on_off){
	if(cc_param == NULL) return midiCmd_send_cc_command_from_rom(pRom, on_off);
	uint8_t value = on_off ? pRom[2] : pRom[3];
	if(value > 0x7F) return 0;	// no Off value
	if(cmd_is_sysex_value(cc_param)){
		sw_send_sysex(cc_param[1], value);
		return 0;
	}
	return midiCmd_send_param(pRom[0], cc_param, value);
}

// Channel Pressure, a command of its own that behaves like a CC
static int8_t send_pressure(const uint8_t *pRom, uint8_t on_off){
	uint8_t value = on_off ? pRom[2] : pRom[3];
	if(value > 0x7F) return 0;
	return midiCmd_send_pressure(pRom[1], value);
}

static inline bool cmd_is_param(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_PARAM_MODE;
}

// An NRPN or RPN, which reaches the CC right below it, unlike Channel Pressure
static inline bool cmd_is_nrpn(const uint8_t *pRom){
	return cmd_is_param(pRom) && PARAM_KIND(pRom) < PARAM_PRESSURE;
}

void handle_cmd_sw_down(uint8_t *pRom, uint8_t toggleState){
	/*
	 * Assume success by default since this was the behavior before adding this status.
	 */
	int8_t status = 0;

	switch(*pRom & 0xF0){
	case CMD_PC_NIBBLE:
		if(PC_IS_RELATIVE(pRom[2])){
			send_pc_relative(pRom, false);
		} else if(!pc_already_on(pRom)){
			status = midiCmd_send_pc_command_from_rom(pRom);
			sw_note_program(midiCmd_channel(pRom[0]), pRom[1]);
		}
		break;
	case CMD_CC_NIBBLE:
		if(midiCmd_get_cmd_toggle(pRom)){
			status = send_cc_rom(pRom, toggleState);
			if(status == 0 && !cc_param && (toggleState || pRom[3] <= 0x7F)){	// only what went out
				link_push(0xB0 | midiCmd_channel(pRom[0]), pRom[1], toggleState ? pRom[2] : pRom[3]);
			}
		} else {
			// Not toggling, so set command and either set a duration or not
			status = send_cc_rom(pRom, MIDI_CONTROL_ON);
		}
		break;
	case CMD_PB_NIBBLE:
		if(midiCmd_get_cmd_toggle(pRom)){
			status = midiCmd_send_pb_command_from_rom(pRom, toggleState);
		} else {
			// Not toggling, so set command and either set a duration or not
			status = midiCmd_send_pb_command_from_rom(pRom, MIDI_CONTROL_ON);
			if(midiCmd_get_delay(pRom) != 0){
				set_cmd_duration_delay(pRom);
			}
		}
		break;
	case CMD_NOTE_NIBBLE:
		if(midiCmd_get_cmd_toggle(pRom)){
			status = midiCmd_send_note_command_from_rom(pRom, toggleState);
			if(status == 0){
				link_push((toggleState ? 0x90 : 0x80) | midiCmd_channel(pRom[0]), pRom[1], toggleState ? pRom[2] : 0);
			}
		} else {
			// Not toggling, so set command and either set a duration or not
			status = midiCmd_send_note_command_from_rom(pRom, MIDI_CONTROL_ON);
			if(midiCmd_get_delay(pRom) != 0){
				set_cmd_duration_delay(pRom);
			}
		}
		break;
	case CMD_KEY_NIBBLE:
    {
        // Key Mode Logic
        // Mode is stored in the lower nibble of Byte 0
        uint8_t key_mode = pRom[0] & 0x0F;
        uint32_t delay_val = midiCmd_get_delay(pRom);

		if(midiCmd_get_cmd_toggle(pRom)){
			// Toggle Logic (Valid for Normal Mode 0 only mostly?)
			update_keyboard_state(pRom[1], pRom[2], toggleState);
		} else {
            // Momentary / Manual Logic based on Mode
            // Down and Up wait their Duration first, in run_list_stack
            if (key_mode == 1) { // Down Only
                update_keyboard_state(pRom[1], pRom[2], 1); // Press
            } 
            else if (key_mode == 2) { // Up Only
                update_keyboard_state(pRom[1], pRom[2], 0); // Release
            }
            else { // Mode 0: Normal Momentary (Pulse)
                // Immediate Press
			    update_keyboard_state(pRom[1], pRom[2], 1); 
                // Auto Release after Duration
			    if(delay_val != 0){
				    set_cmd_duration_delay(pRom);
			    }
            }
		}
    }
		break;
	case CMD_MEDIA_NIBBLE:
		if(midiCmd_get_cmd_toggle(pRom)){
			// Hold: press on one press, release on the next
			send_media_usage(toggleState ? media_usage_from_rom(pRom) : 0);
		} else {
			send_media_usage(media_usage_from_rom(pRom));
			if(midiCmd_get_delay(pRom) != 0){
				set_cmd_duration_delay(pRom); // auto release
			}
		}
		break;
	case CMD_CCINC_NIBBLE:
		send_ccinc(pRom, false);
		break;
	case CMD_TAP_NIBBLE:
		send_tap(pRom, toggleState);
		break;
	case CMD_SYSEX_NIBBLE:
		send_stored_sysex(pRom);
		break;
	case CMD_BANK_NIBBLE:
		// Applied after the command list finishes (see pending_bank)
		switch(*pRom & 0x0F){
		case 1:  pending_bank = bank_step(+(int16_t)pRom[1]); break;
		case 2:  pending_bank = bank_step(-(int16_t)pRom[1]); break;
		case BANK_MODE_CONFIG:      pending_config = (pRom[1] < CONFIG_SLOTS) ? pRom[1] : 0xFF; break;
		case BANK_MODE_NEXT_CONFIG: pending_config = CONFIG_NEXT; break;
		case BANK_MODE_PAGE:        pending_page = pRom[1] & 0x7F; break;
		case BANK_MODE_BACK:        pending_bank = previous_bank; break;
		case BANK_MODE_REVEAL:      set_reveal(true); break;
		case BANK_MODE_DIRECT:      direct_show(PREVIEW_DIRECT); break;
		case BANK_MODE_LOCK:        set_locked(!locked); break;
		case BANK_MODE_GIG:         display_gig_toggle(); break;
		case BANK_MODE_SETLIST:     setlist_select(pRom[1]); break;
		case BANK_MODE_SETTING:     run_setting(pRom, toggleState); break;
		case BANK_MODE_TIMER:       display_timer(pRom); break;
		default: pending_bank = (pRom[1] < MIDI_NUM_BANKS) ? pRom[1] : 0xFF; break;
		}
		break;
	case CMD_START_NIBBLE:
		status = midiCmd_send_realtime(0xFA, 0);
		break;
	case CMD_STOP_NIBBLE:
		status = midiCmd_send_realtime(0xFC, 0);
		break;
	case CMD_PANIC_NIBBLE:
		ramp_stop_all();	// or a ramp, LFO, sequence or loop would bring the sound back
		lfo_stop_all();
		expression_loop(0, 0);
		expression_loop(1, 0);
		seq_stop_all();
		tempo_tapout_stop_all();
		status = midiCmd_send_panic();
		break;
	case CMD_SCENE_NIBBLE:
		if(*pRom & SCENE_SAVE) save_scene(pRom[2]);
		else apply_scene(pRom[1], pRom[2]);
		break;
	case CMD_NO_CMD_NIBBLE:
		switch(*pRom & 0x0F){
		case CMD_EXP_MODE:
			send_exp(pRom, toggleState);
			break;
		case CMD_MMC_MODE:
			status = midiCmd_send_mmc(pRom[1], cmd_value14(pRom));
			break;
		case CMD_SONG_MODE:
			if(pRom[1] == SONG_POSITION){
				status = midiCmd_send_song_position(cmd_value14(pRom));
			} else {
				status = midiCmd_send_song_select(cmd_value14(pRom) & 0x7F);
			}
			break;
		case CMD_PARAM_MODE:
			if(PARAM_KIND(pRom) == PARAM_PRESSURE){
				status = send_pressure(pRom, midiCmd_get_cmd_toggle(pRom) ? toggleState : MIDI_CONTROL_ON);
			}
			break;
		default:
			break;
		}
		break;
	default:
		break;
	}

	/*
	 * A full transmit buffer used to call Error(), which disables interrupts
	 * and spins forever: the pedal froze until it was power cycled. Dropping
	 * the message is the right answer for a MIDI stream, so the status is
	 * deliberately ignored here.
	 */
	(void)status;
}

void handle_cmd_sw_up(uint8_t *pRom, uint8_t toggleState){
	/*
	 * Assume success by default since this was the behavior before adding this status.
	 */
	int8_t status = 0;

	switch(*pRom & 0xF0){
	case CMD_PC_NIBBLE:
		break;
	case CMD_CC_NIBBLE:
		if(!midiCmd_get_cmd_toggle(pRom)){
			status = send_cc_rom(pRom, MIDI_CONTROL_OFF);
		}
		break;
	case CMD_NO_CMD_NIBBLE:
		if(cmd_is_param(pRom) && PARAM_KIND(pRom) == PARAM_PRESSURE && !midiCmd_get_cmd_toggle(pRom)){
			status = send_pressure(pRom, MIDI_CONTROL_OFF);
		}
		break;
	case CMD_PB_NIBBLE:
		if(!midiCmd_get_cmd_toggle(pRom)) {
			if(midiCmd_get_delay(pRom) == 0) {
				// No cmd duration delay, so immediately release
				status = midiCmd_send_pb_command_from_rom(pRom, MIDI_CONTROL_OFF);
			}
		}
		break;
	case CMD_NOTE_NIBBLE:
		if(!midiCmd_get_cmd_toggle(pRom)) {
			if(midiCmd_get_delay(pRom) == 0) {
				// No cmd duration delay, so immediately release
				status = midiCmd_send_note_command_from_rom(pRom, MIDI_CONTROL_OFF);
			}
		}
		break;
	case CMD_KEY_NIBBLE:
		if(!midiCmd_get_cmd_toggle(pRom)) {
			if(midiCmd_get_delay(pRom) == 0) {
				// No cmd duration delay, so immediately release
				update_keyboard_state(pRom[1], pRom[2], 0); // Release
			}
		}
		break;
	case CMD_MEDIA_NIBBLE:
		if(!midiCmd_get_cmd_toggle(pRom) && midiCmd_get_delay(pRom) == 0) {
			send_media_usage(0); // Release
		}
		break;
	case CMD_BANK_NIBBLE:
		if(*pRom == (CMD_BANK_NIBBLE | BANK_MODE_REVEAL)) set_reveal(false);
		// Page while held (1.49): let go, back from the page, if still on it
		if(*pRom == (CMD_BANK_NIBBLE | BANK_MODE_PAGE) && pRom[2] && page_home != 0xFF) change_to_page(page_home);
		break;
	case CMD_START_NIBBLE:
		break;
	case CMD_STOP_NIBBLE:
		break;
	default:
		break;
	}

	/*
	 * A full transmit buffer used to call Error(), which disables interrupts
	 * and spins forever: the pedal froze until it was power cycled. Dropping
	 * the message is the right answer for a MIDI stream, so the status is
	 * deliberately ignored here.
	 */
	(void)status;
}

void set_led(uint8_t sw_no, uint8_t level){
	leds_set(sw_no, level);
}

// The button that goes back from a page stays lit while the page is shown
static uint8_t page_led_on(uint8_t i){
	if(page_home == 0xFF) return 0;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		const uint8_t *pRom = get_rom_pointer(switch_current_page, i, j);
		if(pRom[0] == (CMD_BANK_NIBBLE | BANK_MODE_PAGE)) return 1;
	}
	return 0;
}

void update_leds_on_bank_change(void){
	if(sleep_is_asleep()) return;	// dark until it wakes, which lights them again
	for(int i=0; i<8; i++){
		if(a_sw_obj[i].led_cmd_toggle & (1UL<<switch_current_page)){
			set_led(i, toggle_led_level(i, get_sw_toggle_state(&a_sw_obj[i])));
		} else {
			// Update based on mode (assuming released state)
			uint8_t mode = get_button_led_mode(i);
			// For update, we assume Not Pressed. 
			// If AlwaysOn -> ON. If Reverse -> ON. Normal -> OFF.
			uint8_t state = calculate_led_state(page_led_on(i), mode);
			set_led(i, state);
		}
	}
	
	// Also update Bank LEDs initial state
	leds_set(LED_ID_BANK_DOWN, bank_switch_led(BANK_SWITCH_DOWN, 0));
	leds_set(LED_ID_BANK_UP, bank_switch_led(BANK_SWITCH_UP, 0));
}

/*
 * Commands sent once when a bank is entered, typically a Program Change that
 * selects the patch for that bank. They are one-shot: no release is sent, and
 * Bank commands are ignored so entering a bank cannot chain into another one.
 */
static void fire_bank_enter_cmds(uint8_t bank){
	if(bank >= MIDI_NUM_BANKS || safe_mode) return;
	run_cmd_list(get_bank_enter_pointer(bank, 0), 0, 0, MIDI_CONTROL_ON,
			PENDING_OWNER_NONE, LIST_SKIP_BANK, true);
}

static inline bool cmd_is_leave(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_LEAVE_MODE;
}

/*
 * Commands sent on leaving a bank: those below a Leave command in its enter
 * list. They go out just before the next bank's enter commands, straight
 * through: a pause among them is skipped, so the two lists never overlap. A
 * pause at the top of the next bank's enter list spaces them out instead.
 */
static void fire_bank_leave_cmds(uint8_t bank){
	if(bank >= MIDI_NUM_BANKS || safe_mode) return;
	uint8_t *base = get_bank_enter_pointer(bank, 0);
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		if(cmd_is_leave(base + j * MIDI_ROM_CMD_SIZE)){
			run_cmd_list(base, 0, (uint8_t)(j + 1), MIDI_CONTROL_ON,
					PENDING_OWNER_NONE, LIST_SKIP_BANK, false);
			return;
		}
	}
}

/*
 * Power on (1.47). Once the pedal is up, and after the wait the configuration
 * sets so slower gear has finished booting, it sends its power on list and
 * then, if asked, what it came back to: the enter list of its bank, and the
 * lists of the toggles that are on, so the gear matches what the LEDs say.
 * Bank commands are skipped, as in an enter list, and a Wait holds back only
 * the rest of the list it is in. Not in safe mode, nor after the watchdog
 * restarted the pedal: the gear never went off then.
 */
static bool power_on_waiting = false;
static uint32_t power_on_due;

void sw_power_on_start(bool restarted){
	const uint8_t *p = flash_settings_power_on();
	if(p == NULL || safe_mode || restarted) return;
	power_on_due = HAL_GetTick() + (p[0] == 0xFF ? 0U : p[0] * 100U);
	power_on_waiting = true;
}

static void power_on_task(void){
	if(!power_on_waiting || (int32_t)(HAL_GetTick() - power_on_due) < 0) return;
	power_on_waiting = false;
	const uint8_t *p = flash_settings_power_on();
	if(p == NULL) return;	// the slot changed meanwhile
	uint8_t bank = home_bank();
	run_cmd_list(flash_settings_power_list(), 0, 0, MIDI_CONTROL_ON, PENDING_OWNER_NONE, LIST_SKIP_BANK, true);
	if(p[1] != POWER_ON_RESEND_BANK && p[1] != POWER_ON_RESEND_TOGGLES) return;
	fire_bank_enter_cmds(bank);
	if(p[1] != POWER_ON_RESEND_TOGGLES) return;
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		for(uint8_t set=0; set<LIST_SETS; set++){
			uint8_t *on = toggled_list(bank, i, set);
			if(on != NULL) run_cmd_list(on, 0, 0, MIDI_CONTROL_ON, PENDING_OWNER_NONE, LIST_SKIP_BANK, true);
		}
	}
}

static void apply_pending_bank(void){
	if(pending_page != 0xFF){
		uint8_t target = pending_page;
		pending_page = 0xFF;
		if(pending_bank == 0xFF) toggle_page(target);	// a bank change wins
	}
	if(pending_bank != 0xFF){
		uint8_t target = pending_bank;
		pending_bank = 0xFF;
		goto_bank(target);
	}
	if(setlist_notice){
		setlist_notice = false;
		display_show_setlist(setlist_active, flash_settings_setlist_name(setlist_active));
	}
}

/*
 * Wait: a command that pauses the rest of its list instead of sending
 * anything, for the device that drops a CC arriving right behind a Program
 * Change. The pedal cannot stop and count: a button held down, the expression
 * pedal and the display all have to keep working, so a list that reaches a
 * Wait stops there and pending_task picks up the rest once the time is up.
 *
 * A button released while its list is still waiting has its release pass held
 * back until the list finishes, so nothing is switched off before it has been
 * sent. Pressing the same button again runs whatever is left at once: a new
 * press always starts from a finished list.
 *
 * A Wait on the grid waits for a beat instead, the next one or the first of
 * the next bar (tempo_grid_wait): the list runs on the main loop pass that
 * sees the beat counter reach it, or when its clock goes, or a beat late at
 * most should the clock stall. A count-in (Wait Count) waits a whole bar at
 * least, and the display counts its beats down (sw_count_in).
 */
#define PENDING_LISTS		(4)

typedef struct {
	frame_t frames[MACRO_DEPTH];	// the list, and the macros it was called from
	uint8_t depth;		// frames in use, 1 for a list with no macro running
	uint32_t due;		// HAL tick when the rest of it runs
	uint8_t toggle;		// toggle state the list was fired with
	uint8_t owner;		// button waiting to be released, or PENDING_OWNER_NONE
	uint8_t flags;
	uint8_t grid;		// waiting for a beat: GRID_OWN or GRID_HOST, else GRID_NONE
	uint32_t beat;		// the beat it waits for
	bool release_pending;	// the button was let go while the list was waiting
	bool active;
} pending_list_t;

#define GRID_NONE	(0)
#define GRID_OWN	(1)		// the pedal's beat
#define GRID_HOST	(2)		// the host's
#define GRID_COUNT	(4)		// a count-in: the display counts the beats down

static pending_list_t pending_lists[PENDING_LISTS];

static inline bool cmd_is_wait(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_WAIT_MODE;
}

// A Key command in Down or Up mode waits its Duration before it presses or
// releases the key: a Wait of its own, right above it
static uint32_t key_wait_ms(uint8_t *pRom){
	if((pRom[0] & 0xF0) != CMD_KEY_NIBBLE || midiCmd_get_cmd_toggle(pRom)) return 0;
	uint8_t mode = pRom[0] & 0x0F;
	return (mode == 1 || mode == 2) ? midiCmd_get_delay(pRom) : 0;
}

static pending_list_t *pending_schedule(const frame_t *st, uint8_t depth, uint8_t next, uint8_t toggle,
		uint8_t owner, uint8_t flags, uint32_t ms){
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		pending_list_t *p = &pending_lists[i];
		if(p->active) continue;
		for(uint8_t f=0; f<depth; f++) p->frames[f] = st[f];
		p->frames[depth - 1].next = next;
		p->depth = depth;
		p->due = HAL_GetTick() + ms;
		p->toggle = toggle;
		p->owner = owner;
		p->flags = flags;
		p->grid = GRID_NONE;
		p->release_pending = false;
		p->active = true;
		return p;
	}
	return NULL;	// every slot busy: the rest of the list runs without pausing
}

// Whether the beat a list waits for has come, or its clock has gone
static bool pending_on_beat(const pending_list_t *p){
	uint8_t grid = p->grid & (GRID_OWN | GRID_HOST);
	if(grid == GRID_NONE) return false;
	if(tempo_external_present() != (grid == GRID_HOST)) return true;
	uint32_t beat, ms;
	tempo_beat_now(&beat, &ms);
	return (int32_t)(beat - p->beat) >= 0;
}

uint8_t sw_count_in(void){
	uint32_t beat, ms, left = 0;
	tempo_beat_now(&beat, &ms);
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		const pending_list_t *p = &pending_lists[i];
		if(!p->active || !(p->grid & GRID_COUNT)) continue;
		int32_t l = (int32_t)(p->beat - beat);
		if(l > 0 && (!left || (uint32_t)l < left)) left = (uint32_t)l;
	}
	return (uint8_t)(left > 99 ? 99 : left);
}

static bool pending_defer_release(uint8_t owner, uint8_t flags){
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		if(pending_lists[i].active && pending_lists[i].owner == owner){
			pending_lists[i].release_pending = true;
			pending_lists[i].flags |= flags;
			return true;
		}
	}
	return false;
}

// Run what is left of a button's list now, pauses collapsed, so a new press
// never overlaps the previous one
static void pending_flush_owner(uint8_t owner){
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		pending_list_t *p = &pending_lists[i];
		if(!p->active || p->owner != owner) continue;
		pending_list_t run = *p;
		p->active = false;
		run_list_stack(run.frames, run.depth, run.toggle, run.owner, run.flags, false);
		if(run.release_pending){
			run_list_up(run.frames[0].base, run.frames[0].first, run.toggle, run.flags);
		}
	}
}

static bool pending_any(void){
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		if(pending_lists[i].active) return true;
	}
	return false;
}

static void pending_clear(void){
	for(uint8_t i=0; i<PENDING_LISTS; i++) pending_lists[i].active = false;
}

static void pending_task(void){
	uint32_t now = HAL_GetTick();
	for(uint8_t i=0; i<PENDING_LISTS; i++){
		pending_list_t *p = &pending_lists[i];
		if(!p->active || ((int32_t)(now - p->due) < 0 && !pending_on_beat(p))) continue;
		pending_list_t run = *p;
		p->active = false;	// free the slot: the rest of the list may need it
		if(run_list_stack(run.frames, run.depth, run.toggle, run.owner, run.flags, true)){
			if(run.release_pending){
				run_list_up(run.frames[0].base, run.frames[0].first, run.toggle, run.flags);
			}
		} else if(run.release_pending){
			pending_defer_release(run.owner, 0);	// another Wait: the release waits too
		}
	}
}

/*
 * Ramp: a command that sends nothing itself but turns the CC command right
 * below it into a ramp. Instead of jumping to its value, the CC walks there
 * over the ramp's time: on the way to On when the button is pressed (or a
 * toggle switched on), on the way to Off when it is released (or switched
 * off). Like a Wait, the pedal does not stop while it runs; ramp_task sends
 * the steps from the main loop.
 *
 * A ramp starts from the other end of the command, Off on the way to On and
 * the other way round, so a swell always sounds the same. A ramp started on a
 * channel and CC already ramping starts where that one got to instead, so
 * pressing again halfway turns it round without a jump. With FROM_CURRENT
 * (1.65) it always starts from the last value sent on the CC, by a pedal, say.
 */
#define RAMP_SLOTS		(8)
#define RAMP_STEP_MS	(5)	// at most one message per ramp this often

typedef struct {
	uint32_t start;		// HAL tick the ramp started
	uint32_t ms;		// its whole time
	uint32_t last_tick;	// when the last step went out
	uint8_t channel;
	uint8_t cc;
	uint8_t from;
	uint8_t to;
	uint8_t value;		// last value sent
	bool active;
} ramp_t;

static ramp_t ramps[RAMP_SLOTS];

static inline bool cmd_is_ramp(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_RAMP_MODE;
}

// Where the CC a Ramp or LFO command moves is now, if the command starts from
// there and the pedal has sent it before; 0xFF otherwise
static uint8_t cc_current(const uint8_t *mod, uint8_t channel, uint8_t cc){
	return (mod[1] & FROM_CURRENT) ? midiCmd_cc_sent(midiCmd_channel(channel), cc) : 0xFF;
}

static uint32_t ramp_time_ms(const uint8_t *pRom){
	return ((uint32_t)pRom[2] | ((uint32_t)pRom[3] << 8)) * 10;
}

static void ramp_stop_all(void){
	for(uint8_t i=0; i<RAMP_SLOTS; i++) ramps[i].active = false;
}

static void ramp_stop(uint8_t channel, uint8_t cc){
	for(uint8_t i=0; i<RAMP_SLOTS; i++){
		if(ramps[i].channel == channel && ramps[i].cc == cc) ramps[i].active = false;
	}
}

static uint8_t ramp_value_at(const ramp_t *r, uint32_t now){
	uint32_t elapsed = now - r->start;
	if(elapsed >= r->ms) return r->to;
	int32_t span = (int32_t)r->to - (int32_t)r->from;
	int32_t step = (span * (int32_t)elapsed * 2 + (span >= 0 ? (int32_t)r->ms : -(int32_t)r->ms))
			/ (2 * (int32_t)r->ms);	// rounded to the nearest value
	return (uint8_t)((int32_t)r->from + step);
}

/*
 * The CC command pRom, on its way to On (on = 1) or Off, as the Ramp `ramp`.
 * Off above 127 means the command has no off value: nothing to ramp to, and
 * on the way to On such a command starts from 0.
 */
static void ramp_cc(const uint8_t *ramp, const uint8_t *pRom, uint8_t on){
	uint32_t ms = ramp_time_ms(ramp);
	uint8_t channel = pRom[0] & 0x0F;
	uint8_t cc = pRom[1] & 0x7F;
	bool has_off = pRom[3] <= 0x7F;
	if(!on && !has_off) return;
	lfo_stop(channel, cc);	// the ramp takes over the CC
	uint8_t to = on ? (pRom[2] & 0x7F) : pRom[3];
	uint8_t from = on ? (has_off ? pRom[3] : 0) : (pRom[2] & 0x7F);

	uint32_t now = HAL_GetTick();
	ramp_t *r = NULL;
	bool running = false;
	for(uint8_t i=0; i<RAMP_SLOTS; i++){
		if(ramps[i].channel != channel || ramps[i].cc != cc) continue;
		if(ramps[i].active){
			r = &ramps[i];
			running = true;
			from = r->value;	// carry on from where it got to
			break;
		}
		if(!on && (pRom[2] & CC_RANDOM)) from = ramps[i].value;	// back from the random value it reached
	}
	for(uint8_t i=0; r == NULL && i<RAMP_SLOTS; i++){
		if(!ramps[i].active) r = &ramps[i];
	}
	uint8_t current = cc_current(ramp, channel, cc);
	if(current <= 0x7F) from = current;

	if(r == NULL || ms == 0 || from == to){
		// No time, nowhere to go or every slot busy: straight to the value
		if(r != NULL){
			r->active = false;
			r->channel = channel;	// so a Random CC knows where it went
			r->cc = cc;
			r->value = to;
		}
		midiCmd_send_cc(channel, cc, to);
		return;
	}

	r->start = now;
	r->ms = ms;
	r->last_tick = now;
	r->channel = channel;
	r->cc = cc;
	r->from = from;
	r->to = to;
	r->value = from;
	r->active = true;
	if(!running) midiCmd_send_cc(channel, cc, from);	// the device may be elsewhere
}

static void ramp_task(void){
	uint32_t now = HAL_GetTick();
	for(uint8_t i=0; i<RAMP_SLOTS; i++){
		ramp_t *r = &ramps[i];
		if(!r->active) continue;
		bool done = (now - r->start) >= r->ms;
		if(!done && (now - r->last_tick) < RAMP_STEP_MS) continue;
		uint8_t v = ramp_value_at(r, now);
		if(v != r->value){
			midiCmd_send_cc(r->channel, r->cc, v);
			r->value = v;
			r->last_tick = now;
		}
		if(done) r->active = false;
	}
}

/*
 * LFO: like a Ramp, a command that sends nothing itself but turns the CC
 * command right below it into an LFO: while the button is held (or the toggle
 * is on) the CC swings between its Off and On values by itself, one cycle per
 * note division of the tempo, and on release (or switched off) it stops and
 * the CC gets its Off value as usual. A CC with no Off value swings from 0.
 *
 * The LFO is locked to the beat the tap LED shows, the host's clock while it
 * is followed: every cycle starts on a beat, counted from the beat of the
 * press, so a new tap or tempo is followed straight away. The shapes start
 * from the bottom (Sine, Triangle, Saw up), the top (Saw down, Square) or a
 * random value, which changes once a cycle.
 *
 * An LFO keeps running when the bank changes, like any CC the button left on,
 * and the toggled ones start again after a power cycle.
 *
 * With FROM_CURRENT (1.65) it glides from the last value sent on the CC into
 * its swing over the first half cycle's time, still on the beat.
 *
 * An expression pedal sent to Speed changes the division of every LFO and
 * sequence while it is there (see sw_set_mod_speed). The cycle carries on from
 * where it is, only faster or slower, so the sound does not jump; the offset
 * keeps the cycle's place once the division has changed under it.
 */
#define LFO_SLOTS		(8)
#define LFO_STEP_MS		(5)		// at most one message per LFO this often
#define LFO_SHAPE_MAX	(1000)	// full swing of a shape

typedef struct {
	uint32_t start_beat;	// beat the LFO started on
	uint32_t last_tick;		// when the last step went out
	uint32_t last_pos;		// position in the cycle at the last step
	uint32_t offset;		// added to the position, in thousandths of a 24th
	uint16_t div;			// cycle length in use, in 24ths of a beat
	uint16_t own;			// and the one the LFO command gives
	uint8_t channel;
	uint8_t cc;
	uint8_t lo;				// value at the bottom of the shape
	uint8_t hi;				// and at the top
	uint8_t shape;
	uint8_t value;			// last value sent
	uint16_t random;		// the Random shape's value for this cycle
	uint16_t from;			// and the last one, where Smooth glides from
	uint16_t glide_ms;		// time to glide into the swing, 0 once there
	uint32_t glide_start;	// HAL tick the glide started
	uint8_t glide_from;		// and the value it started from
	bool active;
} lfo_t;

static lfo_t lfos[LFO_SLOTS];

// The division an expression pedal on Speed has chosen, MOD_SPEED_OWN for none
static uint8_t mod_speed = MOD_SPEED_OWN;

static uint16_t speed_div(uint16_t own){
	return mod_speed < LFO_DIV_COUNT ? lfo_div_ticks[mod_speed] : own;
}

/*
 * Where something locked to the beat is in a cycle of `period` 24ths of a
 * beat, in thousandths of a 24th, counted from the beat it started on.
 */
static uint32_t beat_pos(uint32_t start_beat, uint32_t period, uint32_t offset){
	uint32_t beat, ms;
	tempo_beat_now(&beat, &ms);
	if(ms > 60000) ms = 60000;
	uint32_t frac = ms * tempo_get_bpm() * 2 / 5;	// ms * bpm * 24000 / 60000
	if(frac > 23999) frac = 23999;	// a late beat: wait for it at the end
	uint32_t pos = ((beat - start_beat) % period) * 24000 + frac;
	return (pos + offset) % (period * 1000);
}

/*
 * A cycle of `was` 24ths, now at pos, becoming one of `period`: starts it
 * again from this beat and returns the offset that keeps it as far through.
 */
static uint32_t beat_rescale(uint32_t *start_beat, uint32_t pos, uint32_t was, uint32_t period){
	// pos * period / was, split so it never needs 64 bits
	uint32_t target = pos / was * period + pos % was * period / was;
	uint32_t ms;
	tempo_beat_now(start_beat, &ms);
	uint32_t now = beat_pos(*start_beat, period, 0);
	return (target + period * 1000 - now) % (period * 1000);
}

// sin^2 over half a cycle, the bottom-to-top half of the Sine shape
static const uint16_t lfo_sine[33] = {
	0, 2, 10, 22, 38, 59, 84, 113, 146, 183, 222, 264, 309, 355, 402, 451,
	500, 549, 598, 645, 691, 736, 778, 817, 854, 887, 916, 941, 962, 978, 990, 998, 1000
};

static uint32_t rand_next(void){
	static uint32_t x = 2463534242UL;
	x ^= x << 13;
	x ^= x >> 17;
	x ^= x << 5;
	return x;
}

static uint16_t lfo_rand(void){
	return (uint16_t)(rand_next() % (LFO_SHAPE_MAX + 1));
}

// A value from lo to hi, both included, whichever way round they come (1.56)
static uint8_t rand_between(uint8_t lo, uint8_t hi){
	if(lo > hi){ uint8_t t = lo; lo = hi; hi = t; }
	return (uint8_t)(lo + rand_next() % (uint32_t)(hi - lo + 1));
}

// A Random CC (1.56) going on: a copy of it whose On value is a random one
// between its Off (0 when it has none) and On values
static uint8_t *cc_random(const uint8_t *pRom, uint8_t *buf){
	for(uint8_t i=0; i<MIDI_ROM_CMD_SIZE; i++) buf[i] = pRom[i];
	buf[2] = rand_between(pRom[3] <= 0x7F ? pRom[3] : 0, pRom[2] & 0x7F);
	return buf;
}

static inline bool cmd_is_lfo(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_LFO_MODE;
}

static inline bool cmd_is_tapout(const uint8_t *pRom){
	return pRom[0] == (CMD_TAP_NIBBLE | TAP_MODE_OUT);
}

// Where the LFO is in its cycle, in thousandths of a clock (24th of a beat)
static uint32_t lfo_pos(const lfo_t *l){
	return beat_pos(l->start_beat, l->div, l->offset);
}

// The bottom-to-top half of the Sine shape at h, 0-511
static uint16_t lfo_ease(uint32_t h){
	uint32_t i = h >> 4, f = h & 15;
	return (uint16_t)(lfo_sine[i] + ((lfo_sine[i + 1] - lfo_sine[i]) * f + 8) / 16);
}

// The shape at pos, 0 at the bottom to LFO_SHAPE_MAX at the top
static uint16_t lfo_shape_at(const lfo_t *l, uint32_t pos){
	uint32_t period = (uint32_t)l->div * 1000;
	uint32_t x = pos * 1024 / period;	// 0-1023 through the cycle
	switch(l->shape){
	case LFO_SHAPE_SINE:
		return lfo_ease(x < 512 ? x : 1023 - x);	// mirrored halves
	case LFO_SHAPE_SMOOTH:	// from the last random value to this cycle's, eased
		return (uint16_t)((int32_t)l->from
			+ ((int32_t)l->random - (int32_t)l->from) * lfo_ease(x >> 1) / LFO_SHAPE_MAX);
	case LFO_SHAPE_TRIANGLE:
		return (uint16_t)((x < 512 ? x : 1023 - x) * LFO_SHAPE_MAX / 511);
	case LFO_SHAPE_SAW_UP:
		return (uint16_t)(x * LFO_SHAPE_MAX / 1023);
	case LFO_SHAPE_SAW_DOWN:
		return (uint16_t)(LFO_SHAPE_MAX - x * LFO_SHAPE_MAX / 1023);
	case LFO_SHAPE_SQUARE:
		return x < 512 ? LFO_SHAPE_MAX : 0;
	case LFO_SHAPE_RANDOM:
	default:
		return l->random;
	}
}

static uint8_t lfo_value(const lfo_t *l, uint32_t pos){
	int32_t span = (int32_t)l->hi - (int32_t)l->lo;
	int32_t v = span * lfo_shape_at(l, pos);
	v = (v + (v >= 0 ? LFO_SHAPE_MAX / 2 : -LFO_SHAPE_MAX / 2)) / LFO_SHAPE_MAX;
	return (uint8_t)((int32_t)l->lo + v);
}

static void lfo_send(lfo_t *l, uint32_t pos){
	int32_t v = lfo_value(l, pos);
	if(l->glide_ms){
		uint32_t t = HAL_GetTick() - l->glide_start;
		if(t >= l->glide_ms) l->glide_ms = 0;
		else v = l->glide_from + (v - l->glide_from) * (int32_t)t / l->glide_ms;
	}
	if(v != l->value){
		midiCmd_send_cc(l->channel, l->cc, (uint8_t)v);
		l->value = (uint8_t)v;
	}
	l->last_pos = pos;
	l->last_tick = HAL_GetTick();
}

// The CC command pRom as an LFO, with the division and shape of the LFO lfo
static void lfo_start(const uint8_t *lfo, const uint8_t *pRom){
	uint8_t channel = pRom[0] & 0x0F;
	uint8_t cc = pRom[1] & 0x7F;
	lfo_t *l = NULL;
	for(uint8_t i=0; i<LFO_SLOTS; i++){
		if(lfos[i].active && lfos[i].channel == channel && lfos[i].cc == cc){
			l = &lfos[i];	// the same CC again: start over
			break;
		}
	}
	for(uint8_t i=0; l == NULL && i<LFO_SLOTS; i++){
		if(!lfos[i].active) l = &lfos[i];
	}
	if(l == NULL){
		// Every slot busy: an ordinary CC
		midiCmd_send_cc(channel, cc, pRom[2] & 0x7F);
		return;
	}
	ramp_stop(channel, cc);

	uint32_t ms;
	tempo_beat_now(&l->start_beat, &ms);
	l->own = lfo_div_ticks[lfo[2] < LFO_DIV_COUNT ? lfo[2] : LFO_DIV_COUNT - 1];
	l->div = speed_div(l->own);
	l->offset = 0;
	l->channel = channel;
	l->cc = cc;
	l->hi = pRom[2] & 0x7F;
	l->lo = pRom[3] <= 0x7F ? pRom[3] : 0;
	l->shape = lfo[3] < LFO_SHAPE_COUNT ? lfo[3] : LFO_SHAPE_SINE;
	l->from = lfo_rand();
	l->random = lfo_rand();
	l->value = 0xFF;	// the first value always goes out
	l->glide_from = cc_current(lfo, channel, cc);
	l->glide_start = HAL_GetTick();
	// half a cycle: div / 2 24ths of a beat of 60000 / bpm ms
	l->glide_ms = l->glide_from <= 0x7F ? (uint16_t)(l->div * 1250U / tempo_get_bpm()) : 0;
	l->active = true;
	lfo_send(l, lfo_pos(l));
}

static void lfo_stop(uint8_t channel, uint8_t cc){
	for(uint8_t i=0; i<LFO_SLOTS; i++){
		if(lfos[i].channel == channel && lfos[i].cc == cc) lfos[i].active = false;
	}
}

static void lfo_stop_all(void){
	for(uint8_t i=0; i<LFO_SLOTS; i++) lfos[i].active = false;
}

static void lfo_task(void){
	uint32_t now = HAL_GetTick();
	for(uint8_t i=0; i<LFO_SLOTS; i++){
		lfo_t *l = &lfos[i];
		if(!l->active || (now - l->last_tick) < LFO_STEP_MS) continue;
		uint32_t pos = lfo_pos(l);
		if(pos < l->last_pos){	// a new cycle
			l->from = l->random;
			l->random = lfo_rand();
		}
		lfo_send(l, pos);
	}
}

/*
 * After a power cycle: the LFOs of the toggle buttons that are on, in every
 * bank and in any of their three lists, run again, so the sound matches the
 * LEDs. A global button is looked at once, in the global bank.
 */
static void lfo_restart_all(void){
	lfo_stop_all();
	for(uint8_t b=0; b<MIDI_NUM_BANKS; b++){
		for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
			if(button_bank(b, i) != b) continue;
			for(uint8_t set=0; set<LIST_SETS; set++){
				uint8_t *list = toggled_list(b, i, set);
				if(list == NULL) continue;
				const uint8_t *prev = NULL;
				for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
					uint8_t *pRom = list + j * MIDI_ROM_CMD_SIZE;
					if(cmd_is_cycle(pRom)) break;
					if(prev && (*pRom & 0xF0) == CMD_CC_NIBBLE && midiCmd_get_cmd_toggle(pRom)){
						lfo_start(prev, pRom);
					}
					prev = cmd_is_lfo(pRom) ? pRom : NULL;
				}
			}
		}
	}
}

/*
 * Seq: a step sequencer. A run of Seq commands above a CC or Note command
 * plays that command one step at a time while the button is held, or while
 * its toggle is on: a CC gets each step as its value, and a Note plays each
 * step as a note, with the velocity the command carries. A step of SEQ_REST
 * sends nothing, so a sequence has rests as well as notes.
 *
 * Like the LFO it is locked to the beat the tap LED shows, the host's clock
 * while it is followed: the first step starts on the beat of the press, so a
 * new tap or tempo is followed straight away, and the sequence runs round and
 * round until the button lets it go. Then a CC gets its Off value as usual and
 * a sounding note is let go.
 */
#define SEQ_SLOTS		(4)

typedef struct {
	uint32_t start_beat;	// beat the sequence started on
	uint32_t offset;		// added to the position, as the LFO's
	uint16_t div;			// how long a step lasts, in 24ths of a beat
	uint16_t own;			// and how long the Seq command makes it
	uint8_t steps[SEQ_MAX_STEPS];
	uint8_t count;			// steps in the sequence
	uint8_t at;				// step last sent, 0xFF before the first
	uint8_t channel;
	uint8_t number;			// the CC number, or the note command's own note
	uint8_t velocity;		// of the notes a Note sequence plays
	uint8_t sounding;		// note left on by the last step, 0xFF for none
	bool note;
	bool active;
} seq_t;

static seq_t seqs[SEQ_SLOTS];

// An LFO or a sequence running, which a flash erase would be heard in
bool sw_modulating(void){
	for(uint8_t i=0; i<LFO_SLOTS; i++) if(lfos[i].active) return true;
	for(uint8_t i=0; i<SEQ_SLOTS; i++) if(seqs[i].active) return true;
	return false;
}

// The commands a sequence can play, one step at a time
static inline bool cmd_takes_steps(const uint8_t *pRom){
	uint8_t type = pRom[0] & 0xF0;
	return type == CMD_CC_NIBBLE || type == CMD_NOTE_NIBBLE;
}

static inline bool cmd_is_seq(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_SEQ_MODE;
}

// The step a sequence is on now
static uint8_t seq_step_now(const seq_t *s){
	uint32_t span = (uint32_t)s->div * s->count;	// the whole sequence, in 24ths
	uint32_t pos = beat_pos(s->start_beat, span, s->offset);
	return (uint8_t)(pos / ((uint32_t)s->div * 1000));
}

static void seq_note(const seq_t *s, uint8_t note, uint8_t velocity, uint8_t on){
	uint8_t rom[MIDI_ROM_CMD_SIZE] = {(uint8_t)(CMD_NOTE_NIBBLE | s->channel), note, velocity, 0};
	midiCmd_send_note_command_from_rom(rom, on);
}

static void seq_send(seq_t *s, uint8_t step){
	uint8_t value = s->steps[step];
	if(s->note){
		if(s->sounding <= 0x7F){
			seq_note(s, s->sounding, 0, 0);	// the step before is over
			s->sounding = SEQ_NO_STEP;
		}
		if(value <= 0x7F){
			seq_note(s, value, s->velocity, 1);
			s->sounding = value;
		}
	} else if(value <= 0x7F){
		midiCmd_send_cc(s->channel, s->number, value);
	}
	s->at = step;
}

static void seq_release(seq_t *s){
	if(s->note && s->sounding <= 0x7F) seq_note(s, s->sounding, 0, 0);
	s->sounding = SEQ_NO_STEP;
	s->active = false;
}

// The CC or Note command pRom as a sequence, from the run of `cmds` Seq
// commands starting at `seq`
static void seq_start(const uint8_t *seq, uint8_t cmds, const uint8_t *pRom){
	bool note = (pRom[0] & 0xF0) == CMD_NOTE_NIBBLE;
	uint8_t channel = pRom[0] & 0x0F;
	uint8_t number = pRom[1] & 0x7F;
	seq_t *s = NULL;
	for(uint8_t i=0; i<SEQ_SLOTS; i++){
		if(seqs[i].active && seqs[i].channel == channel && seqs[i].number == number){
			s = &seqs[i];	// the same command again: start over
			break;
		}
	}
	for(uint8_t i=0; s == NULL && i<SEQ_SLOTS; i++){
		if(!seqs[i].active) s = &seqs[i];
	}
	if(s == NULL){
		// Every slot busy: the command as it stands
		if(note) midiCmd_send_note_command_from_rom((uint8_t*)pRom, 1);
		else midiCmd_send_cc(channel, number, pRom[2] & 0x7F);
		return;
	}

	uint8_t count = 0;
	for(uint8_t i=0; i<cmds && count<SEQ_MAX_STEPS; i++){
		const uint8_t *cmd = seq + i * MIDI_ROM_CMD_SIZE;
		bool done = false;
		for(uint8_t b=2; b<=3 && count<SEQ_MAX_STEPS; b++){
			if(cmd[b] == SEQ_NO_STEP){	// the sequence ends here
				done = true;
				break;
			}
			s->steps[count++] = cmd[b];
		}
		if(done) break;
	}
	if(count == 0) return;	// a run with no steps plays nothing

	if(!note){
		ramp_stop(channel, number);	// the sequence takes over the CC
		lfo_stop(channel, number);
	}
	uint32_t ms;
	tempo_beat_now(&s->start_beat, &ms);
	s->own = lfo_div_ticks[(seq[1] & 0x0F) < LFO_DIV_COUNT ? (seq[1] & 0x0F) : LFO_DIV_COUNT - 1];
	s->div = speed_div(s->own);
	s->offset = 0;
	s->count = count;
	s->at = 0xFF;
	s->channel = channel;
	s->number = number;
	s->velocity = pRom[2] & 0x7F;
	s->sounding = SEQ_NO_STEP;
	s->note = note;
	s->active = true;
	seq_send(s, seq_step_now(s));
}

static void seq_stop(uint8_t channel, uint8_t number){
	for(uint8_t i=0; i<SEQ_SLOTS; i++){
		if(seqs[i].active && seqs[i].channel == channel && seqs[i].number == number){
			seq_release(&seqs[i]);
		}
	}
}

static void seq_stop_all(void){
	for(uint8_t i=0; i<SEQ_SLOTS; i++){
		if(seqs[i].active) seq_release(&seqs[i]);
	}
}

/*
 * After a power cycle: the sequences of the toggle buttons that are on, in
 * every bank and in any of their three lists, run again, so the sound matches
 * the LEDs. A global button is looked at once, in the global bank.
 */
static void seq_restart_all(void){
	seq_stop_all();
	for(uint8_t b=0; b<MIDI_NUM_BANKS; b++){
		for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
			if(button_bank(b, i) != b) continue;
			for(uint8_t set=0; set<LIST_SETS; set++){
				uint8_t *list = toggled_list(b, i, set);
				if(list == NULL) continue;
				const uint8_t *run = NULL;
				uint8_t cmds = 0;
				for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
					uint8_t *pRom = list + j * MIDI_ROM_CMD_SIZE;
					if(cmd_is_cycle(pRom)) break;
					if(cmd_is_seq(pRom)){
						if(run == NULL) run = pRom;
						cmds++;
						continue;
					}
					if(run && cmd_takes_steps(pRom) && midiCmd_get_cmd_toggle(pRom)){
						seq_start(run, cmds, pRom);
					}
					run = NULL;
					cmds = 0;
				}
			}
		}
	}
}

static void seq_task(void){
	for(uint8_t i=0; i<SEQ_SLOTS; i++){
		seq_t *s = &seqs[i];
		if(!s->active) continue;
		uint8_t step = seq_step_now(s);
		if(step != s->at) seq_send(s, step);
	}
}

static const char *const speed_names[LFO_DIV_COUNT] = {
	"1/16T", "1/16", "1/8T", "1/8", "1/4T", "1/8.", "1/4",
	"1/2T", "1/4.", "1/2", "1/2.", "1/1", "2/1", "4/1"
};

/*
 * An expression pedal on Speed: every LFO and sequence, running or started
 * from now on, goes at division `index` (one of the LFO_DIV_ ones), or back
 * to its own with MOD_SPEED_OWN. Each carries on from where it is in its
 * cycle, so a sweep of the pedal speeds the sound up without a jump.
 */
void sw_set_mod_speed(uint8_t index){
	if(index >= LFO_DIV_COUNT) index = MOD_SPEED_OWN;
	if(index == mod_speed) return;
	mod_speed = index;
	for(uint8_t i=0; i<LFO_SLOTS; i++){
		lfo_t *l = &lfos[i];
		uint16_t div = speed_div(l->own);
		if(!l->active || div == l->div) continue;
		l->offset = beat_rescale(&l->start_beat, lfo_pos(l), l->div, div);
		l->div = div;
		l->last_pos = lfo_pos(l);
	}
	for(uint8_t i=0; i<SEQ_SLOTS; i++){
		seq_t *s = &seqs[i];
		uint16_t div = speed_div(s->own);
		if(!s->active || div == s->div) continue;
		uint32_t span = (uint32_t)s->div * s->count;
		s->offset = beat_rescale(&s->start_beat, beat_pos(s->start_beat, span, s->offset),
				span, (uint32_t)div * s->count);
		s->div = div;
	}
	if(index < LFO_DIV_COUNT){
		char msg[9] = "Sp ";
		strcpy(msg + 3, speed_names[index]);
		display_show_message(msg);
	}
}

static inline bool cmd_is_chan(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_CHAN_MODE;
}

// The channels a Chan command names, one bit each, bit 0 being channel 1
static uint16_t chan_mask(const uint8_t *pRom){
	uint16_t mask = (uint16_t)(pRom[2] & 0x7F) | ((uint16_t)(pRom[3] & 0x7F) << 7);
	if(pRom[1] & CHAN_15_BIT) mask |= 1U << 14;
	if(pRom[1] & CHAN_16_BIT) mask |= 1U << 15;
	return mask;
}

/*
 * The pedal's own values, 0-127 each. A Var command changes one, an If command
 * looks at one, and they all start at zero when the pedal powers on: they are
 * what a button remembers within a gig, not part of the configuration.
 */
static uint8_t var_value[VAR_COUNT] = {0};

uint8_t sw_get_value(uint8_t which){
	return which < VAR_COUNT ? var_value[which] : 0;
}

// What a Var shows or a Use puts in, for a list of `bank`: a stored value, or
// the bank's number or its place in the setlist (a page has its bank's)
static uint8_t var_source(const uint8_t *pRom, uint8_t bank){
	if(!(pRom[1] & VAR_USE_PLACE)) return var_value[pRom[1] & 0x07];
	if(!(pRom[1] & 1)) return bank;
	return setlist_place(bank == switch_current_page ? home_bank() : bank);
}

uint8_t sw_get_program(uint8_t channel){
	return pc_current[channel & 0x0F];
}

uint8_t sw_button_value(uint8_t bank, uint8_t sw, uint8_t *value){
	for(uint8_t c=0; c<MIDI_NUM_COMMANDS_PER_SWITCH; c++){
		const uint8_t *p = get_rom_pointer(bank, sw, c);
		switch(p[0] & 0xF0){
		case CMD_PC_NIBBLE:
			*value = PC_IS_RELATIVE(p[2]) ? pc_current[midiCmd_channel(p[0])] : (uint8_t)(p[1] & 0x7F);
			return LIVE_PROGRAM;
		case CMD_CCINC_NIBBLE: {
			// Before the first press, the value it starts from
			int32_t slot = button_command_index(p);
			*value = (slot >= 0 && ccinc_value[slot] != 0xFF) ? ccinc_value[slot] : (uint8_t)(p[3] & 0x7F);
			return LIVE_NUMBER;
		}
		case CMD_NO_CMD_NIBBLE:
			if((p[0] & 0x0F) == CMD_VAR_MODE){
				*value = var_source(p, bank);
				return LIVE_NUMBER;
			}
			break;
		}
	}
	return LIVE_NONE;
}

static inline bool cmd_is_var(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_VAR_MODE;
}

static inline bool cmd_is_if(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_IF_MODE;
}

// A Var in Use mode: puts a value into the command below, changes none
static inline bool cmd_is_use(const uint8_t *pRom){
	return cmd_is_var(pRom) && ((pRom[1] >> 4) & 0x03) == VAR_USE;
}

// The bank whose list is being let go, when the pedal may have left it since:
// a note a Use took from the bank gets its Off on the same number. 0xFF: the
// bank showing
static uint8_t up_bank = 0xFF;

// The command below a Use, copied into `buf` with the value put in: the copy,
// or the command itself when there is no Use above it
static __attribute__((noinline)) uint8_t *use_value(const uint8_t *use, uint8_t *pRom, uint8_t *buf){
	if(use == NULL) return pRom;
	for(uint8_t k=0; k<MIDI_ROM_CMD_SIZE; k++) buf[k] = pRom[k];
	int16_t v = (int16_t)(var_source(use, up_bank != 0xFF ? up_bank : switch_current_page) + (use[2] & 0x7F) - VAR_USE_ZERO);
	if(v < 0) v = 0;
	if(v > 127) v = 127;
	uint8_t at = use[3] & 0x03;
	if(at == 0) at = 1;
	buf[at] = (uint8_t)((buf[at] & 0x80) | v);
	return buf;
}

// One Var command: set, add or take away, round and round within its top
static void run_var(const uint8_t *pRom){
	uint8_t which = pRom[1] & 0x07;
	uint8_t mode = (uint8_t)((pRom[1] >> 4) & 0x03);
	uint16_t amount = pRom[2] & 0x7F;
	if(mode == VAR_ADD && (pRom[1] & VAR_RANDOM)){
		// Tempo: where the tempo is from byte 2's BPM (0) to byte 3's (127)
		int32_t lo = TEMPO_EXP_BPM(amount), hi = TEMPO_EXP_BPM(pRom[3] & 0x7F);
		bool down = hi < lo;
		if(down){ int32_t t = lo; lo = hi; hi = t; }
		int32_t v = hi > lo ? (((int32_t)tempo_get_bpm() - lo) * 127 + (hi - lo) / 2) / (hi - lo) : 0;
		if(v < 0) v = 0;
		if(v > 127) v = 127;
		var_value[which] = (uint8_t)(down ? 127 - v : v);
		return;
	}
	uint16_t span = (uint16_t)((pRom[3] & 0x7F) ? (pRom[3] & 0x7F) : 127) + 1;
	uint16_t now = var_value[which];
	if(now >= span) now = (uint16_t)(span - 1);
	switch(mode){
	case VAR_ADD:	now = (uint16_t)((now + amount) % span); break;
	case VAR_SUB:	now = (uint16_t)((now + span - (amount % span)) % span); break;
	default:	now = (amount < span) ? amount : (uint16_t)(span - 1); break;
	}
	if(mode == VAR_SET && (pRom[1] & VAR_RANDOM)) now = rand_between((uint8_t)amount, (uint8_t)(span - 1));
	var_value[which] = (uint8_t)now;
}

// Whether the command an If command guards goes out. The tests come in pairs,
// the odd one the opposite of the even one before it. A test it does not know
// lets the command through, so a configuration written by newer tools still
// plays.
static bool if_holds(const uint8_t *pRom){
	uint8_t test = pRom[1] & 0x7F;
	uint8_t what = pRom[2] & 0x7F;
	uint8_t value = pRom[3] & 0x7F;
	bool holds;
	switch(test & ~1U){
	case IF_BUTTON_ON:	// and IF_BUTTON_OFF
		holds = what < MIDI_NUM_SWITCHES && get_sw_toggle_state(&a_sw_obj[what]) != 0;
		break;
	case IF_VALUE_EQ:	holds = sw_get_value(what) == value; break;	// and IF_VALUE_NE
	case IF_VALUE_LT:	holds = sw_get_value(what) < value; break;	// and IF_VALUE_GE
	case IF_BANK:		holds = switch_current_page == value; break;	// and IF_NOT_BANK
	case IF_BANK_UP_HELD:	// and IF_BANK_UP_RELEASED
		holds = switch_down(SW_5_GPIO_Port, SW_5_Pin);
		break;
	case IF_BANK_DOWN_HELD:	// and IF_BANK_DOWN_RELEASED
		holds = switch_down(SW_E_GPIO_Port, SW_E_Pin);
		break;
	case IF_PROGRAM:	// and IF_NOT_PROGRAM: the program last sent on that channel
		holds = pc_current[midiCmd_channel(what)] == value;
		break;
	default:		return true;
	}
	return holds != (test & 1);
}

/*
 * Macro: a command that runs another button's list in place, so a sequence
 * wanted in many banks is stored once and called with four bytes wherever it
 * is needed. Byte 1 is the bank, byte 2 the button in its low nibble and which
 * of its lists in the high one.
 */
static inline bool cmd_is_macro(const uint8_t *pRom){
	return (pRom[0] & 0xF0) == CMD_NO_CMD_NIBBLE && (pRom[0] & 0x0F) == CMD_MACRO_MODE;
}

// The list a Macro command names, or NULL when there is none to run
static uint8_t *macro_list(const uint8_t *pRom){
	uint8_t bank = pRom[1] & 0x7F;
	uint8_t sw = pRom[2] & 0x07;
	if(bank >= MIDI_NUM_BANKS) return NULL;
	switch((pRom[2] >> 4) & 0x03){
	case MACRO_LIST_LONG:	return get_long_rom_pointer(bank, sw, 0);
	case MACRO_LIST_DOUBLE:	return flash_settings_double_stored()
			? get_double_rom_pointer(bank, sw, 0) : NULL;
	default:				return get_rom_pointer(bank, sw, 0);
	}
}

// Whether a list is already running, which is what stops a macro calling
// itself, or two macros calling each other, round and round
static bool macro_on_stack(const frame_t *st, uint8_t depth, const uint8_t *base){
	for(uint8_t i=0; i<depth; i++){
		if(st[i].base == base) return true;
	}
	return false;
}

/*
 * One command, sent once on every channel the Chan command above it named,
 * and only to the outputs it leaves on. Without one, or when it names no
 * channel at all, the command goes out once on its own channel.
 */
static void send_on_channels(const uint8_t *chan, uint8_t *pRom, uint8_t toggle, bool up){
	uint16_t mask = chan ? chan_mask(chan) : 0;
	midiCmd_limit_outputs(chan ? chan[1] : 0);	// USB or DIN alone, if it says so
	if(mask == 0){
		if(up) handle_cmd_sw_up(pRom, toggle);
		else handle_cmd_sw_down(pRom, toggle);
		midiCmd_limit_outputs(0);
		return;
	}
	for(uint8_t ch=0; ch<16; ch++){
		if(!(mask & (1U << ch))) continue;
		midiCmd_force_channel(ch + 1);
		if(up) handle_cmd_sw_up(pRom, toggle);
		else handle_cmd_sw_down(pRom, toggle);
	}
	midiCmd_force_channel(0);
	midiCmd_limit_outputs(0);
}

/*
 * One command list, from command `start` on, up to the end of the list or the
 * next Cycle command. `first` is where the part of the list that fired begins,
 * the state of a cycle button, which is where its release pass starts. Returns
 * false when it stopped at a Wait and left the rest to pending_task.
 */
static bool run_cmd_list(uint8_t *base, uint8_t first, uint8_t start, uint8_t toggle,
		uint8_t owner, uint8_t flags, bool allow_wait){
	frame_t st[MACRO_DEPTH];
	st[0].base = base;
	st[0].first = first;
	st[0].next = start;
	return run_list_stack(st, 1, toggle, owner, flags, allow_wait);
}

/*
 * The same, resumed: `st` holds the list to carry on with and the macros it
 * was called from, innermost last, each frame saying where to pick up.
 */
static bool run_list_stack(frame_t *st, uint8_t depth, uint8_t toggle,
		uint8_t owner, uint8_t flags, bool allow_wait){
	bool key_waited = flags & LIST_KEY_WAITED;	// the Key it resumes at goes now
	flags &= (uint8_t)~LIST_KEY_WAITED;
  while(depth > 0){
	frame_t *f = &st[depth - 1];
	uint8_t *base = f->base;
	const uint8_t *ramp = NULL;	// a Ramp just above the command, NULL for none
	const uint8_t *lfo = NULL;	// an LFO just above the command
	const uint8_t *tapout = NULL;	// a Tap Out just above the command
	const uint8_t *chan = NULL;	// a Chan just above the command
	const uint8_t *add = NULL;	// an Exp in Add mode just above the command
	const uint8_t *nrpn = NULL;	// an NRPN or RPN just above the command
	const uint8_t *seq = NULL;	// the first of a run of Seq commands above it
	uint8_t seq_cmds = 0;
	const uint8_t *use = NULL;	// a Var in Use mode above the command
	uint8_t use_buf[MIDI_ROM_CMD_SIZE];
	bool skip = false;		// an If above said no to the command coming
	bool called = false;	// a Macro sent us off to another list
	for(uint8_t j=f->next; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		uint8_t *pRom = base + j * MIDI_ROM_CMD_SIZE;
		if(cmd_is_cycle(pRom)) break;	// the next state
		if(cmd_is_leave(pRom)) break;	// a bank's commands on leaving it
		if(cmd_is_listen(pRom)) continue;	// sends nothing, and stands in no one's way
		if((flags & LIST_SKIP_BANK) && (*pRom & 0xF0) == CMD_BANK_NIBBLE){
			skip = false;	// it is skipped anyway, If or no If
			continue;
		}
		const uint8_t *ramp_cmd = ramp;
		const uint8_t *lfo_cmd = lfo;
		const uint8_t *tapout_cmd = tapout;
		const uint8_t *chan_cmd = chan;
		const uint8_t *add_cmd = add;
		const uint8_t *nrpn_cmd = nrpn;
		const uint8_t *seq_run = seq;
		uint8_t seq_run_cmds = seq_cmds;
		ramp = NULL;	// a Ramp, LFO, Tap Out, Chan, Add or NRPN only reaches the command right below it
		lfo = NULL;
		tapout = NULL;
		chan = NULL;
		add = NULL;
		nrpn = NULL;
		if(cmd_is_ramp(pRom)){
			ramp = ramp_time_ms(pRom) ? pRom : NULL;
			continue;
		}
		if(cmd_is_lfo(pRom)){
			lfo = pRom;
			continue;
		}
		if(cmd_is_tapout(pRom)){
			tapout = pRom;
			continue;
		}
		if(cmd_is_chan(pRom)){
			chan = pRom;
			continue;
		}
		if(cmd_is_exp_add(pRom)){
			add = pRom;
			continue;
		}
		if(cmd_is_nrpn(pRom) || cmd_is_sysex_value(pRom)){
			nrpn = pRom;
			continue;
		}
		if(cmd_is_seq(pRom)){
			if(seq == NULL) seq = pRom;	// a run of them holds the steps
			seq_cmds++;
			continue;
		}
		seq = NULL;	// and the run only reaches the command right below it
		seq_cmds = 0;
		if(cmd_is_if(pRom) || cmd_is_use(pRom)){
			if(cmd_is_use(pRom)) use = pRom;
			else if(!if_holds(pRom)) skip = true;
			ramp = ramp_cmd;	// an If passes on what was above it, either way round
			lfo = lfo_cmd;
			tapout = tapout_cmd;
			chan = chan_cmd;
			add = add_cmd;
			nrpn = nrpn_cmd;
			seq = seq_run;
			seq_cmds = seq_run_cmds;
			continue;
		}
		const uint8_t *use_cmd = use;
		use = NULL;
		if(skip){	// the command an If held back, its modifiers dropped with it
			skip = false;
			continue;
		}
		if(cmd_is_macro(pRom) && pRom[3]){
			if(!(flags & LIST_NO_BUTTON)) run_button_cmd(pRom);
			continue;
		}
		if(cmd_is_macro(pRom)){
			uint8_t *target = macro_list(pRom);
			// Nothing to call, too deep, or a list already running: passed over
			if(target == NULL || depth >= MACRO_DEPTH || macro_on_stack(st, depth, target)){
				continue;
			}
			f->next = (uint8_t)(j + 1);	// where this list carries on after it
			st[depth].base = target;
			st[depth].first = 0;
			st[depth].next = 0;
			depth++;
			called = true;
			break;
		}
		if(cmd_is_var(pRom)){
			run_var(pRom);
			continue;
		}
		if(cmd_is_wait(pRom)){
			uint32_t ms = (uint32_t)pRom[2] * 10;
			uint32_t beat = 0;
			bool host = false;
			if(pRom[3]) ms = tempo_grid_wait(pRom[3], &beat, &host, pRom[2] != 0);
			pending_list_t *p;
			if(allow_wait && ms &&
					(p = pending_schedule(st, depth, (uint8_t)(j + 1), toggle, owner, flags, ms))){
				if(pRom[3]){
					p->grid = (host ? GRID_HOST : GRID_OWN) | (pRom[2] ? GRID_COUNT : 0);
					p->beat = beat;
				}
				return false;
			}
			continue;
		}
		uint32_t key_ms = key_wait_ms(pRom);
		if(key_ms && !key_waited && allow_wait &&
				pending_schedule(st, depth, j, toggle, owner, flags | LIST_KEY_WAITED, key_ms)){
			return false;
		}
		if(key_ms) key_waited = false;
		if((flags & LIST_SKIP_PLAIN_CC_ON) && (*pRom & 0xF0) == CMD_CC_NIBBLE && !midiCmd_get_cmd_toggle(pRom)) continue;
		uint8_t rnd_buf[MIDI_ROM_CMD_SIZE];
		if((*pRom & 0xF0) == CMD_CC_NIBBLE && (pRom[2] & CC_RANDOM) && (!midiCmd_get_cmd_toggle(pRom) || toggle)){
			pRom = cc_random(pRom, rnd_buf);	// switched off it goes back to Off as ever
		}
		if(add_cmd && (*pRom & 0xF0) == CMD_CC_NIBBLE){
			exp_add(add_cmd, pRom, toggle);	// the pedal sends it, not the press
			continue;
		}
		if(ramp_cmd && (*pRom & 0xF0) == CMD_CC_NIBBLE){
			ramp_cc(ramp_cmd, pRom, midiCmd_get_cmd_toggle(pRom) ? toggle : MIDI_CONTROL_ON);
			continue;
		}
		if(lfo_cmd && (*pRom & 0xF0) == CMD_CC_NIBBLE){
			if(!midiCmd_get_cmd_toggle(pRom) || toggle){
				lfo_start(lfo_cmd, pRom);
				continue;
			}
			lfo_stop(pRom[0] & 0x0F, pRom[1] & 0x7F);	// switched off: then its Off value
		}
		if(tapout_cmd && (*pRom & 0xF0) == CMD_CC_NIBBLE){
			if(!midiCmd_get_cmd_toggle(pRom) || toggle){
				tempo_tapout_start(pRom[0] & 0x0F, pRom[1] & 0x7F, pRom[2] & 0x7F, tapout_cmd[2] & 0x7F,
					tapout_cmd[3] ? lfo_div_ticks[tapout_cmd[3] <= LFO_DIV_COUNT ? tapout_cmd[3] - 1 : LFO_DIV_COUNT - 1] : 0);
				continue;
			}
			tempo_tapout_stop(pRom[0] & 0x0F, pRom[1] & 0x7F);	// switched off: then its Off value
		}
		if(seq_run && cmd_takes_steps(pRom)){
			if(!midiCmd_get_cmd_toggle(pRom) || toggle){
				seq_start(seq_run, seq_run_cmds, pRom);
				continue;
			}
			seq_stop(pRom[0] & 0x0F, pRom[1] & 0x7F);	// switched off: then its Off value
		}
		cc_param = nrpn_cmd;
		force_pc = (flags & LIST_FORCE_PC) != 0;
		send_on_channels(chan_cmd, use_value(use_cmd, pRom, use_buf), toggle, false);
		force_pc = false;
		cc_param = NULL;
	}

	if(!called) depth--;	// this list is finished: back to the one that called it
  }

	if(flags & LIST_SKIP_BANK){
		pending_bank = 0xFF;	// nothing in this list may change the bank
		pending_page = 0xFF;
	} else {
		apply_pending_bank();
	}
	if(flags & LIST_UP_AFTER) run_list_up(st[0].base, st[0].first, toggle, flags);
	return true;
}

// The release pass of a list. Pauses belong to the press, so this one runs
// straight through.
static void run_list_up(uint8_t *base, uint8_t first, uint8_t toggle, uint8_t flags){
	frame_t st[MACRO_DEPTH];
	st[0].base = base;
	st[0].first = first;
	st[0].next = first;
	uint8_t depth = 1;
  while(depth > 0){
	frame_t *f = &st[depth - 1];
	base = f->base;
	const uint8_t *ramp = NULL;
	bool lfo = false;
	bool tapout = false;
	bool seq = false;
	bool add = false;
	bool skip = false;
	bool called = false;
	const uint8_t *chan = NULL;
	const uint8_t *nrpn = NULL;
	const uint8_t *use = NULL;
	uint8_t use_buf[MIDI_ROM_CMD_SIZE];
	for(uint8_t j=f->next; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		uint8_t *pRom = base + j * MIDI_ROM_CMD_SIZE;
		if(cmd_is_cycle(pRom)) break;
		if(cmd_is_listen(pRom)) continue;
		if(cmd_is_use(pRom)){
			use = pRom;
			continue;
		}
		if(cmd_is_macro(pRom) && pRom[3] && !skip) continue;	// all done on the press
		if(cmd_is_macro(pRom) && !skip){
			uint8_t *target = macro_list(pRom);
			if(target == NULL || depth >= MACRO_DEPTH || macro_on_stack(st, depth, target)){
				continue;
			}
			f->next = (uint8_t)(j + 1);
			st[depth].base = target;
			st[depth].first = 0;
			st[depth].next = 0;
			depth++;
			called = true;
			break;
		}
		if(cmd_is_if(pRom)){
			if(!if_holds(pRom)) skip = true;	// asked again, now on the release
			continue;
		}
		if(skip && !cmd_is_ramp(pRom) && !cmd_is_lfo(pRom) && !cmd_is_tapout(pRom)
				&& !cmd_is_chan(pRom) && !cmd_is_seq(pRom) && !cmd_is_exp_add(pRom)
				&& !cmd_is_nrpn(pRom) && !cmd_is_sysex_value(pRom)){
			skip = false;		// the command it held back, and no Off for it
			ramp = NULL; lfo = false; tapout = false; seq = false; add = false; chan = NULL; nrpn = NULL;
			use = NULL;
			continue;
		}
		const uint8_t *ramp_cmd = ramp;
		bool lfo_above = lfo;
		bool tapout_above = tapout;
		bool seq_above = seq;
		bool add_above = add;
		const uint8_t *chan_cmd = chan;
		const uint8_t *nrpn_cmd = nrpn;
		ramp = (cmd_is_ramp(pRom) && ramp_time_ms(pRom)) ? pRom : NULL;
		lfo = cmd_is_lfo(pRom);
		tapout = cmd_is_tapout(pRom);
		seq = cmd_is_seq(pRom);
		add = cmd_is_exp_add(pRom);
		chan = cmd_is_chan(pRom) ? pRom : NULL;
		nrpn = (cmd_is_nrpn(pRom) || cmd_is_sysex_value(pRom)) ? pRom : NULL;
		const uint8_t *use_cmd = use;	// a Use reaches past the modifiers to the command
		if(!(ramp || lfo || tapout || seq || add || chan || nrpn)) use = NULL;
		if(add_above && (*pRom & 0xF0) == CMD_CC_NIBBLE) continue;	// the pedal's, no Off
		if(tapout_above && (*pRom & 0xF0) == CMD_CC_NIBBLE) continue;	// its taps go on
		if(lfo_above && (*pRom & 0xF0) == CMD_CC_NIBBLE && !midiCmd_get_cmd_toggle(pRom)){
			lfo_stop(pRom[0] & 0x0F, pRom[1] & 0x7F);	// released: then its Off value
		}
		if(seq_above && cmd_takes_steps(pRom) && !midiCmd_get_cmd_toggle(pRom)){
			seq_stop(pRom[0] & 0x0F, pRom[1] & 0x7F);	// released: then its Off value
		}
		if((flags & LIST_SKIP_CC_OFF) && (*pRom & 0xF0) == CMD_CC_NIBBLE) continue;
		if((flags & LIST_SKIP_BANK) && (*pRom & 0xF0) == CMD_BANK_NIBBLE) continue;
		if(ramp_cmd && (*pRom & 0xF0) == CMD_CC_NIBBLE){
			// A momentary CC ramps back to Off; a toggle one moves on the press only
			if(!midiCmd_get_cmd_toggle(pRom)) ramp_cc(ramp_cmd, pRom, MIDI_CONTROL_OFF);
			continue;
		}
		cc_param = nrpn_cmd;
		send_on_channels(chan_cmd, use_value(use_cmd, pRom, use_buf), toggle, true);
		cc_param = NULL;
	}

	if(!called) depth--;
  }
}

/*
 * Auto-repeat. A CCInc or PCInc command marked Repeat fires again while its
 * button is held: after REPEAT_DELAY_MS, then every REPEAT_START_MS, each gap
 * a quarter shorter than the last down to REPEAT_MIN_MS. Only the marked
 * commands of the list that fired repeat, straight away, whatever pauses the
 * list holds. Holding a button with long press commands makes a long press,
 * so its short list cannot repeat, but its long list can.
 */
#define REPEAT_DELAY_MS		(500U)
#define REPEAT_START_MS		(200U)
#define REPEAT_MIN_MS		(50U)

static bool cmd_repeats(const uint8_t *pRom){
	switch(pRom[0] & 0xF0){
	case CMD_CCINC_NIBBLE:
		return (pRom[2] & CCINC_REPEAT_BIT) != 0;
	case CMD_TAP_NIBBLE:
		return tap_is_step(pRom) && (pRom[2] & TAP_REPEAT_BIT) != 0;
	case CMD_PC_NIBBLE:
		return pRom[2] == PC_REL_UP_REPEAT || pRom[2] == PC_REL_DOWN_REPEAT;
	default:
		return false;
	}
}

// Called as a list fires: remember it if the part that fired, from command
// `first` to the next Cycle, has anything to repeat
static void repeat_arm(sw_t *sw, uint8_t *base, uint8_t first){
	sw->repeat_list = NULL;
	for(uint8_t j=first; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		if(cmd_is_cycle(base + j * MIDI_ROM_CMD_SIZE)) return;
		if(cmd_repeats(base + j * MIDI_ROM_CMD_SIZE)){
			sw->repeat_list = base;
			sw->repeat_first = first;
			sw->repeat_tick = HAL_GetTick();
			sw->repeat_interval = REPEAT_DELAY_MS;
			return;
		}
	}
}

static void repeat_task(sw_t *sw, uint32_t now){
	if(sw->repeat_list == NULL) return;
	if(sw->press_state != PRESS_SHORT && sw->press_state != PRESS_LONG &&
			sw->press_state != PRESS_DOUBLE){
		sw->repeat_list = NULL;	// released, or never held
		return;
	}
	// Signed: the list may have fired, and set repeat_tick, a tick after
	// handle_switches read now, which unsigned would take for a long wait
	if((int32_t)(now - sw->repeat_tick) < (int32_t)sw->repeat_interval) return;
	// Step the clock by the interval, not to now, so the main loop's pace
	// does not stretch every gap; after a long stall, start again from now
	sw->repeat_tick += sw->repeat_interval;
	if((now - sw->repeat_tick) >= sw->repeat_interval) sw->repeat_tick = now;
	if(sw->repeat_interval == REPEAT_DELAY_MS){
		sw->repeat_interval = REPEAT_START_MS;
	} else {
		uint16_t next = (uint16_t)(sw->repeat_interval * 3 / 4);
		sw->repeat_interval = (next > REPEAT_MIN_MS) ? next : REPEAT_MIN_MS;
	}
	for(uint8_t j=sw->repeat_first; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		uint8_t *pRom = sw->repeat_list + j * MIDI_ROM_CMD_SIZE;
		if(cmd_is_cycle(pRom)) break;
		if(!cmd_repeats(pRom)) continue;
		if((pRom[0] & 0xF0) == CMD_CCINC_NIBBLE){
			// A SysEx Value right above it takes its values, as on the press
			cc_param = (j > 0 && cmd_is_sysex_value(pRom - MIDI_ROM_CMD_SIZE)) ? pRom - MIDI_ROM_CMD_SIZE : NULL;
			send_ccinc(pRom, true);
			cc_param = NULL;
		} else if((pRom[0] & 0xF0) == CMD_TAP_NIBBLE){
			send_tap(pRom, MIDI_CONTROL_ON);
		} else {
			send_pc_relative(pRom, true);
		}
	}
}

// LED of a momentary (non toggle) button following the physical press
static void set_momentary_led(uint8_t i, uint8_t pressed){
	if(!(a_sw_obj[i].led_cmd_toggle & (1UL<<switch_current_page))){
		if(page_led_on(i)) pressed = 1;
		uint8_t mode = get_button_led_mode(i);
		uint8_t state = calculate_led_state(pressed, mode);
		set_led(i, state);
	}
}

/*
 * Exclusive groups: a toggle button of a group about to be switched on first
 * switches off every other button of its group in the current bank, each
 * pressed as if by foot so its off commands, LED and display cell follow.
 * They go first so that, when the group's buttons drive the same parameter,
 * the button just pressed is the one the device ends up on. Only switching
 * on triggers this, so the buttons switched off cannot cascade, and pressing
 * the lit button of a group switches it off like any toggle.
 */
static void release_group(uint8_t i){
	uint8_t group = get_button_group(i);
	if(group == 0) return;
	if(!sw_button_is_toggle(switch_current_page, i)) return;
	if(get_sw_toggle_state(&a_sw_obj[i])) return;	// switching off
	uint8_t saved_bank = pending_bank;	// the calling list's, applied when it ends
	uint8_t saved_page = pending_page;
	uint8_t saved_flags = trigger_flags;
	trigger_flags = LIST_SKIP_BANK;
	for(uint8_t j=0; j<MIDI_NUM_SWITCHES; j++){
		if(j == i || get_button_group(j) != group) continue;
		if(!sw_button_is_toggle(switch_current_page, j)) continue;
		if(get_sw_toggle_state(&a_sw_obj[j])) sw_trigger_button(j);
	}
	trigger_flags = saved_flags;
	pending_bank = saved_bank;
	pending_page = saved_page;
}

/*
 * Reload when lit: a toggle button whose label carries LABEL_RELOAD_BIT,
 * pressed while it is on, stays on and sends its list again, its PCs even
 * where Skip_Same_PC would drop them, so the device goes back to the preset
 * as it was stored. Only a press by foot does: a scene, an exclusive group or
 * a momentary hold switching it off presses it with sw_trigger_button, which
 * still switches it off. A cycle button has its own next state to go to.
 */
static bool exact_press = false;	// sw_trigger_button's: on or off, never a reload

static bool single_state_toggle(uint8_t i){
	if(!sw_button_is_toggle(switch_current_page, i)) return false;
	return cycle_states(get_rom_pointer(switch_current_page, i, 0)) == 1;
}

static bool button_reloads(uint8_t i){
	if(exact_press || !get_sw_toggle_state(&a_sw_obj[i])) return false;
	if(!button_label_flag(sw_bank(i), i, 2)) return false;
	return single_state_toggle(i);
}

static void fire_short_down(uint8_t i){
	sw_t *sw = &a_sw_obj[i];
	uint8_t flags = trigger_flags;
	pending_flush_owner(i);
	sw->reloaded = button_reloads(i);
	if(sw->reloaded){
		flags |= LIST_FORCE_PC;
	} else {
		release_group(i);
		toggle_sw_state(sw);
	}

	// Either toggle the LED, or set it if not toggling
	if(sw->led_cmd_toggle & (1UL<<switch_current_page)){
		uint8_t mode = get_button_led_mode(i);
		uint8_t active = get_sw_toggle_state(sw);
		uint8_t state = calculate_led_state(active, mode);
		set_led(i, state);
	} else {
		set_momentary_led(i, 1);
	}

	uint8_t first = cycle_move(switch_current_page, i, CYCLE_NEXT);
	sw->press_bank = switch_current_page;
	repeat_arm(sw, get_rom_pointer(switch_current_page, i, 0), first);
	run_cmd_list(get_rom_pointer(switch_current_page, i, 0), first, first, get_sw_toggle_state(sw), i, flags, true);
}

/*
 * Momentary hold: a toggle button with BUTTON_MOMENTARY_HOLD latches on a tap
 * and works as a momentary switch when held. Its press toggles at once, as
 * always; held past the long press threshold, its release presses it once
 * more, so it goes back to where it was: on only while held, or off only while
 * held if it was on. A button with a long press list uses the hold for that
 * list instead, and a cycle button has no state to go back to.
 */
static bool button_momentary_hold(uint8_t i){
	uint8_t v = pButtonLedModes[sw_bank(i) * MIDI_NUM_SWITCHES + i];
	if(v == 0xFF || !(v & BUTTON_MOMENTARY_HOLD)) return false;
	return single_state_toggle(i);
}

/*
 * A release sends the up list of the bank the press fired in, so a note or a
 * momentary CC held while the bank changes, or the press that changes it, is
 * let go, and nothing is sent from the new bank's button in the same place.
 */
static uint8_t release_bank(sw_t *sw){
	return (sw->press_bank < MIDI_NUM_BANKS) ? sw->press_bank : switch_current_page;
}

// The release pass of a button's list, for the bank its press fired in
static void release_list(uint8_t *base, uint8_t first, uint8_t toggle, uint8_t flags, uint8_t bank){
	up_bank = bank;
	run_list_up(base, first, toggle, flags);
	up_bank = 0xFF;
}

/*
 * Instant press: a button with a long or double press list sends its short
 * list as it goes down, not on release or after the double press window.
 * Held, its long list goes out as well; a second tap in time sends its
 * double list. Kept in bit 7 of the label's second character (see
 * LABEL_INSTANT_BIT).
 */
static bool button_instant(uint8_t i){
	return button_label_flag(sw_bank(i), i, 1);
}

// A press that may still become a long or double one begins
static void pending_begin(uint8_t i, uint32_t now){
	sw_t *sw = &a_sw_obj[i];
	sw->instant_fired = false;
	if(button_instant(i)){
		latency_begin();
		fire_short_down(i);
		latency_end();
		sw->instant_fired = true;
	}
	sw->press_tick = now;
	sw->press_state = PRESS_PENDING;
	set_momentary_led(i, 1);
}

static bool button_off_after_hold(uint8_t bank, uint8_t i){
	return button_label_flag(button_bank(bank, i), i, 3);
}

static void fire_short_up(uint8_t i, bool held){
	sw_t *sw = &a_sw_obj[i];
	uint8_t bank = release_bank(sw);
	set_momentary_led(i, 0);
	uint8_t flags = !held && button_off_after_hold(bank, i) ? LIST_SKIP_CC_OFF : 0;
	if(pending_defer_release(i, flags)) return;	// still waiting: released once it finishes
	uint8_t toggleState = (sw->switch_toggle_state >> button_bank(bank, i)) & 1;
	release_list(get_rom_pointer(bank, i, 0), cycle_current_first(bank, i), toggleState, flags, bank);
}

static void fire_short_tap(uint8_t i){
	fire_short_down(i);
	fire_short_up(i, false);
}

/*
 * A press still telling a short from a long or double press belongs to the
 * bank it was made in. Before the bank or page changes it is settled there as
 * a short press: a tap waiting for its second goes down and up, a press still
 * held goes down, and its release sends that bank's up list. A bank change in
 * its list is dropped, as the bank is changing already.
 */
static void settle_pending_presses(void){
	uint8_t saved_bank = pending_bank;
	uint8_t saved_page = pending_page;
	uint8_t saved_flags = trigger_flags;
	trigger_flags = LIST_SKIP_BANK;
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		sw_t *sw = &a_sw_obj[i];
		if(sw->press_state == PRESS_WAIT_SECOND){
			sw->press_state = PRESS_IDLE;
			if(sw->instant_fired) continue;
			fire_short_tap(i);
		} else if(sw->press_state == PRESS_PENDING || sw->press_state == PRESS_COMBO_WAIT){
			if(!(sw->press_state == PRESS_PENDING && sw->instant_fired)) fire_short_down(i);
			sw->press_state = PRESS_SHORT;
		}
	}
	trigger_flags = saved_flags;
	pending_bank = saved_bank;
	pending_page = saved_page;
}

static void fire_long_down(uint8_t i){
	sw_t *sw = &a_sw_obj[i];
	pending_flush_owner(i);
	sw->long_toggle_state ^= (1UL << sw_bank(i));
	state_store_mark_dirty();
	uint8_t toggleState = (sw->long_toggle_state >> sw_bank(i)) & 1;
	sw->press_bank = switch_current_page;
	repeat_arm(sw, get_long_rom_pointer(switch_current_page, i, 0), 0);
	run_cmd_list(get_long_rom_pointer(switch_current_page, i, 0), 0, 0, toggleState, i, 0, true);
}

static void fire_long_up(uint8_t i){
	sw_t *sw = &a_sw_obj[i];
	set_momentary_led(i, 0);
	if(pending_defer_release(i, 0)) return;
	uint8_t bank = release_bank(sw);
	uint8_t toggleState = (sw->long_toggle_state >> button_bank(bank, i)) & 1;
	release_list(get_long_rom_pointer(bank, i, 0), 0, toggleState, 0, bank);
}

// Press tracking for the two bank switches, so they can tell a short press
// (step one bank) from a long press (jump Bank_Jump_Step banks).
typedef struct {
	uint32_t press_tick;
	uint8_t state;		// PRESS_IDLE / PRESS_PENDING / PRESS_LONG
} bank_press_t;

static bank_press_t bank_down_press = { .state = PRESS_IDLE };
static bank_press_t bank_up_press = { .state = PRESS_IDLE };

// Two switch combinations, see combo_press()
static uint16_t combo_toggle = 0;		// bit per combination
static uint8_t combo_held = 0xFF;		// the combination fired and still down
static uint8_t *combo_held_list = NULL;

static uint8_t bank_switch_mode(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_BANK_SWITCH_MODE];
	return (v <= BANK_SWITCH_PAGE_MIDI) ? v : BANK_SWITCH_BANK_ONLY;
}

/*
 * Commands for one of the bank switches. Fired as a tap, the down list then
 * the up list, so toggles flip once per press. Each list keeps its own toggle
 * state. Bank commands are ignored here: the switch's own bank change, or the
 * mode that suppresses it, is what decides where you end up.
 */
static uint8_t bank_switch_toggle[BANK_SWITCH_LISTS];

static uint8_t *bank_switch_rom(uint8_t list, uint8_t unused, uint8_t cmd){
	(void)unused;
	return pBankSwitchCmds + list * MIDI_ROM_KEY_STRIDE + cmd * MIDI_ROM_CMD_SIZE;
}

// True when a bank switch's list holds a toggle
static bool bank_list_has_toggle(uint8_t list){
	for(uint8_t cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
		if(midiCmd_get_cmd_toggle(bank_switch_rom(list, 0, cmd))) return true;
	}
	return false;
}

/*
 * At MIDI only a bank switch is a button like the others: with a toggle in
 * its short list, its LED stays lit and its cell inverted while the toggle is
 * on (before 1.36, neither ever showed it). The long list, as a button's, has
 * no light of its own.
 */
bool sw_bank_switch_lit(uint8_t which){
	if(bank_switch_mode() != BANK_SWITCH_MIDI_ONLY || !bank_switch_toggle[which * 2]) return false;
	return bank_list_has_toggle((uint8_t)(which * 2));
}

static uint8_t bank_switch_led(uint8_t which, uint8_t pressed){
	uint8_t mode = which ? get_bank_up_led_mode() : get_bank_down_led_mode();
	return calculate_led_state(pressed || sw_bank_switch_lit(which), mode);
}

// A bank switch's toggle changed, by a press or from the host
static void bank_switch_flipped(uint8_t list){
	bank_switch_toggle[list] ^= 1;
	if(list & 1) return;
	uint8_t which = list / 2;
	if(!sleep_is_asleep()){
		leds_set(which ? LED_ID_BANK_UP : LED_ID_BANK_DOWN, bank_switch_led(which, 0));
	}
	display_request_refresh();
}

static void fire_bank_switch_cmds(uint8_t which, bool long_press){
	uint8_t mode = bank_switch_mode();
	if(mode == BANK_SWITCH_BANK_ONLY || mode == BANK_SWITCH_PAGE_ONLY) return;

	uint8_t list = (uint8_t)(which * 2 + (long_press ? 1 : 0));
	if(list >= BANK_SWITCH_LISTS) return;

	bank_switch_flipped(list);
	uint8_t toggle = bank_switch_toggle[list];

	run_cmd_list(bank_switch_rom(list, 0, 0), 0, 0, toggle, PENDING_OWNER_NONE, LIST_SKIP_BANK | LIST_UP_AFTER, true);
}

/*
 * Momentary when held (1.42), at MIDI only, for a bank switch with no long
 * list: its short list goes down as it is pressed and up as it is let go, so
 * a CC that is not a toggle sends On while held and Off on release. A toggle
 * flips on the press, as always, and held past the long press threshold its
 * release flips it back: on only while held. Kept as a cleared bit, Down in
 * bit 0 and Up in bit 1, of the byte after the two labels, so erased flash
 * is none.
 */
static bool bank_switch_hold(uint8_t which){
	if(bank_switch_mode() != BANK_SWITCH_MIDI_ONLY) return false;
	const uint8_t *t = flash_settings_bank_switch_labels();
	if(!t || (t[BANK_SW_HOLD_BYTE] & (1U << which))) return false;
	for(uint8_t cmd=0; cmd<MIDI_NUM_COMMANDS_PER_SWITCH; cmd++){
		if(cmd_is_present(bank_switch_rom((uint8_t)(which * 2 + 1), 0, cmd))) return false;
	}
	return true;
}

static void bank_switch_hold_down(uint8_t which){
	uint8_t list = (uint8_t)(which * 2);
	pending_flush_owner(PENDING_OWNER_BANK_SW + which);
	bank_switch_flipped(list);
	run_cmd_list(bank_switch_rom(list, 0, 0), 0, 0, bank_switch_toggle[list], PENDING_OWNER_BANK_SW + which, LIST_SKIP_BANK, true);
}

static void bank_switch_hold_up(uint8_t which, bool held){
	uint8_t list = (uint8_t)(which * 2);
	bool back = held && bank_list_has_toggle(list);
	if(back) pending_flush_owner(PENDING_OWNER_BANK_SW + which);
	// Still at a Wait: let go once the rest has gone out, as a button is
	if(pending_defer_release(PENDING_OWNER_BANK_SW + which, 0)) return;
	run_list_up(bank_switch_rom(list, 0, 0), 0, bank_switch_toggle[list], LIST_SKIP_BANK);
	if(back) fire_bank_switch_cmds(which, false);	// back as it was
}

static void bank_switch_goto(uint8_t target, bool as_page){
	if(as_page){
		preview_end();
		change_to_page(target);
	} else goto_bank(target);
}

// A bank switch pressed: step delta banks, or only preview the bank there
static void bank_switch_press(uint8_t which, int16_t delta, bool long_press){
	// A disabled jump still runs the long list, even on a page or in bank preview.
	uint8_t mode = bank_switch_mode();
	if(delta == 0 || mode == BANK_SWITCH_MIDI_ONLY){
		fire_bank_switch_cmds(which, long_press);
		return;
	}
	bool as_page = mode >= BANK_SWITCH_PAGE_ONLY;
	uint8_t current = as_page ? switch_current_page : home_bank();
	if(!bank_preview_ms()){
		bank_switch_goto(bank_step_from(current, delta), as_page);
		fire_bank_switch_cmds(which, long_press);
		return;
	}
	uint8_t from = (preview_bank < MIDI_NUM_BANKS) ? preview_bank : current;
	if(from != preview_bank) preview_from = setlist_at;
	uint8_t to = bank_step_from(from, delta);
	if(to == current){
		preview_end();	// back where you are: nothing to confirm
		return;
	}
	preview_bank = to;
	preview_tick = HAL_GetTick();
	display_preview(to);
}

/*
 * While a bank is previewed, the first button to go down confirms it. That
 * press, and its release, are the preview's: the button does nothing. A
 * button already down when the preview began is left to finish its press.
 */
static void preview_switches(uint32_t now){
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		sw_t *sw = &a_sw_obj[i];
		if(!(*sw_pins[i].changed & sw_pins[i].pin)) continue;
		bool down = switch_down(sw_pins[i].port, sw_pins[i].pin);
		if(preview_held & (1U << i)){
			clear_changed(sw_pins[i].changed, sw_pins[i].pin);
			if(!down) preview_held &= (uint8_t)~(1U << i);
			continue;
		}
		if(preview_bank == 0xFF || !down || sw->press_state != PRESS_IDLE) continue;
		clear_changed(sw_pins[i].changed, sw_pins[i].pin);
		preview_held |= (uint8_t)(1U << i);
		uint8_t target = preview_bank;
		if(target & PREVIEW_DIRECT){
			uint8_t group = target & 0x7F;
			if(!group){
				// The group: 1-4, anything else drops the chooser
				if(i < 4) direct_show((uint8_t)(PREVIEW_DIRECT | (i + 1)));
				else preview_end();
				continue;
			}
			target = (uint8_t)((group - 1) * DIRECT_GROUP + i);
		}
		latency_begin();
		bank_switch_goto(target, !(preview_bank & PREVIEW_DIRECT) && bank_switch_mode() >= BANK_SWITCH_PAGE_ONLY);
		latency_end();
	}
	uint32_t wait = (preview_bank & PREVIEW_DIRECT) ? DIRECT_WAIT_MS : bank_preview_ms();
	if(preview_bank != 0xFF && (now - preview_tick) >= wait){
		if(preview_bank < MIDI_NUM_BANKS) setlist_at = preview_from;
		preview_end();
	}
}

static void handle_bank_switch(bank_press_t *bp, GPIO_TypeDef *port, uint16_t pin,
		volatile uint16_t *pChanged, uint8_t led_id, uint8_t led_mode,
		int16_t direction, uint32_t now, uint8_t which){
	// Held past the threshold: jump by the configured step, once per press
	if(bp->state == PRESS_PENDING && (now - bp->press_tick) >= long_press_threshold_ms()){
		bp->state = PRESS_LONG;
		bank_switch_press(which, direction * (int16_t)sw_bank_jump_step(), true);
	}

	// Keep blinking LED modes alive while the switch is held
	if(led_mode == LED_MODE_ALWAYS_ON && bp->state != PRESS_IDLE){
		leds_set(led_id, calculate_led_state(1, led_mode));
	}

	if(!(*pChanged & pin)) return;
	clear_changed(pChanged, pin);
	display_request_refresh();	// Shift labels follow both edges, before the long-press threshold

	if(switch_down(port, pin)){
		if(locked){
			display_show_message("LOCKED");
			return;
		}
		// Pressed: wait to see whether this becomes a long press
		bp->press_tick = now;
		bp->state = PRESS_PENDING;
		if(bank_switch_hold(which)){
			bp->state = PRESS_SHORT;
			latency_begin();
			bank_switch_hold_down(which);
			latency_end();
		}
		leds_set(led_id, calculate_led_state(1, led_mode));
	} else {
		// Released: a press that never reached the threshold steps one bank
		if(bp->state == PRESS_PENDING){
			latency_begin();
			bank_switch_press(which, direction, false);
			latency_end();
		} else if(bp->state == PRESS_SHORT){
			bank_switch_hold_up(which, (now - bp->press_tick) >= long_press_threshold_ms());
		}
		bp->state = PRESS_IDLE;
		leds_set(led_id, bank_switch_led(which, 0));
	}
}

/*
 * Configuration switching.
 *
 * Every configuration pointer moves at once, so this must not happen while a
 * button's command lists are still being read: the release would run the new
 * configuration's list. It is therefore applied from handle_switches once all
 * switches are up.
 */
static bool all_switches_released(void){
	if(pending_any()) return false;	// a list is still running out its pauses
	for(int i=0; i<MIDI_NUM_SWITCHES; i++){
		if(a_sw_obj[i].press_state != PRESS_IDLE) return false;
	}
	return bank_down_press.state == PRESS_IDLE && bank_up_press.state == PRESS_IDLE;
}

// Send now every release still waiting on a timer, so no note is left hanging
static void flush_delayed_cmds(void){
	for(int i=0; i<MAX_DELAYED_CMDS; i++){
		if(delayed_cmds[i].systick_timout != UINT32_MAX){
			delayed_cmds[i].systick_timout = HAL_GetTick() - 1;
		}
	}
	handle_delayed_cmds();
}

/*
 * Before the configuration under the pedal changes (a switch, an editor save):
 * the timed releases go now, while their commands still read right, no key
 * stays held on the computer and no ramp keeps moving a CC.
 */
void sw_release_all(void){
	flush_delayed_cmds();
	release_all_keys();
	ramp_stop_all();
}

static void switch_config(uint8_t target){
	preview_end();
	// The tools are writing a slot, perhaps the one we would switch to
	if(flash_settings_uploading()){
		display_show_message("UPLOAD");
		return;
	}
	uint8_t from = flash_settings_active_slot();
	uint8_t slot = target;

	if(target == CONFIG_NEXT){
		slot = 0xFF;
		for(uint8_t k=1; k<CONFIG_SLOTS; k++){
			uint8_t s = (uint8_t)((from + k) % CONFIG_SLOTS);
			if(flash_settings_slot_valid(s)){ slot = s; break; }
		}
		if(slot == 0xFF){
			display_show_message("NO CFG");
			return;
		}
	}
	if(slot >= CONFIG_SLOTS || slot == from) return;
	if(!flash_settings_slot_valid(slot)){
		char msg[9];
		snprintf(msg, sizeof(msg), "NO CFG %u", (unsigned)(slot + 1));
		display_show_message(msg);
		return;
	}

	if(page_home != 0xFF) fire_bank_leave_cmds(switch_current_page);
	fire_bank_leave_cmds(home_bank());
	sw_release_all();
	pending_clear();	// their commands live in the configuration we are leaving
	flash_settings_select(slot);

	// A different configuration starts from its first bank with nothing on
	switch_current_page = 0;
	page_home = 0xFF;
	previous_bank = 0xFF;	// the bank left belongs to the other configuration
	for(int i=0; i<MIDI_NUM_SWITCHES; i++){
		a_sw_obj[i].switch_toggle_state = 0;
		a_sw_obj[i].long_toggle_state = 0;
		a_sw_obj[i].double_toggle_state = 0;
		a_sw_obj[i].listen_look_lo = 0;
		a_sw_obj[i].listen_look_hi = 0;
	}
	memset(cycle_pos, CYCLE_NONE, sizeof(cycle_pos));
	memset(bank_switch_toggle, 0, sizeof(bank_switch_toggle));
	combo_toggle = 0;
	combo_held = 0xFF;
	locked = false;		// the new one may hold no Lock to undo it
	setlist_active = 0;	// its shows are others
	setlist_at = 0;
	pending_bank = 0xFF;
	pending_page = 0xFF;

	// Rebuild everything derived from the configuration
	leds_init();
	sw_led_init();
	expression_init();
	expression_clear_targets();
	lfo_stop_all();
	seq_stop_all();
	tempo_tapout_stop_all();
	kemper_reset();		// nothing carried over from the amp that was there
	gt1000_reset();

	display_gig_from_settings();
	display_setBankName(0);
	display_show_config(slot);
	state_store_mark_dirty();
	fire_bank_enter_cmds(0);
}

void sw_trigger_button(uint8_t sw){
	if(sw >= MIDI_NUM_SWITCHES || editor_is_open()) return;	// the editor sends nothing
	// A quick tap: the down list, then the up list, exactly like a foot press
	bool saved = exact_press;
	exact_press = true;
	fire_short_tap(sw);
	exact_press = saved;
}

/*
 * Scene: put the toggle buttons of the current bank into a chosen state in one
 * press. Every affected button that is not already where it should be is
 * pressed, exactly as if by foot, so its own commands, LED and display cell
 * follow. Buttons already in the wanted state are left alone, so recalling the
 * same scene twice sends nothing the second time. Non-toggle buttons have no
 * state to set and are skipped.
 *
 * A scene pressing a button whose own list holds a scene is ignored rather
 * than recursing. The buttons it presses cannot change the bank, and a bank
 * change the scene's own button had queued waits for that button's list to end.
 */
static void apply_scene(uint8_t mask, uint8_t states){
	static bool applying = false;
	if(applying) return;
	applying = true;

	uint8_t saved_bank = pending_bank;
	uint8_t saved_page = pending_page;
	uint8_t saved_flags = trigger_flags;
	trigger_flags = LIST_SKIP_BANK;

	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		if(!(mask & (1U << i))) continue;
		if(!sw_button_is_toggle(switch_current_page, i)) continue;
		uint8_t want = (states >> i) & 1U;
		if(get_sw_toggle_state(&a_sw_obj[i]) != want){
			sw_trigger_button(i);
		}
	}

	trigger_flags = saved_flags;
	pending_bank = saved_bank;
	pending_page = saved_page;
	applying = false;
}

/*
 * Scene Save: set up a scene with the feet. The first scene in the chosen list
 * of a button of this bank takes the states its buttons are in now, written
 * to flash as the on-pedal editor does, and the display says so.
 */
static void save_scene(uint8_t target){
	const uint8_t names[3] = {0, switch_current_page, target};	// as a Macro names a list
	uint8_t *p = macro_list(names);
	if(p == NULL) return;

	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++, p += MIDI_ROM_CMD_SIZE){
		if(*p != CMD_SCENE_NIBBLE) continue;
		uint8_t states = 0;
		for(uint8_t k=0; k<MIDI_NUM_SWITCHES; k++){
			if(get_sw_toggle_state(&a_sw_obj[k])) states |= (uint8_t)(1U << k);
		}
		states &= p[1];
		if(flash_settings_patch(p + 2, &states, 1)) display_show_saved();
		return;
	}
}

/*
 * Tap Save: keep the tempo tapped at rehearsal for the next time this bank is
 * entered. The first Tap Set among the commands it sends on entering takes the
 * tempo now, written to flash as Scene Save does; without one, the first empty
 * command among them becomes one. The display says which it was.
 */
static void save_tempo(void){
	uint8_t *base = get_bank_enter_pointer(switch_current_page, 0);
	uint8_t *dst = NULL;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++){
		uint8_t *p = base + j * MIDI_ROM_CMD_SIZE;
		if(cmd_is_leave(p)) break;	// the commands below go out on leaving
		if(p[0] == (CMD_TAP_NIBBLE | TAP_MODE_SET)){ dst = p; break; }
		if(dst == NULL && !(p[0] | p[1] | p[2] | p[3])) dst = p;
	}
	uint16_t bpm = tempo_get_bpm();
	const uint8_t cmd[MIDI_ROM_CMD_SIZE] = {CMD_TAP_NIBBLE | TAP_MODE_SET, 0,
			(uint8_t)(bpm & 0x7F), (uint8_t)(bpm >> 7)};
	display_show_tempo_saved(dst != NULL && flash_settings_patch(dst, cmd, MIDI_ROM_CMD_SIZE) ? bpm : 0);
}

/*
 * Button: work another button, of this bank or any other, as a foot would, see
 * BUTTON_ACT_ in midi_defines.h. A press of a button of the bank showing goes
 * through its exclusive group, and one of a cycle button sends its next state;
 * the cycle actions move a cycle button to another state (1.51).
 * The list it sends cannot change the bank, nor work buttons of its own: a
 * Button in it is passed over, even after a Wait, so buttons cannot press each
 * other round and round.
 */
static void run_button_cmd(const uint8_t *pRom){
	uint8_t action = pRom[3];
	uint8_t bank = pRom[1] & 0x7F;
	uint8_t i = pRom[2] & 0x07;
	uint8_t which = (pRom[2] >> 4) & 0x03;
	if(bank == BUTTON_THIS_BANK) bank = switch_current_page;
	bool cycle = (action & BUTTON_ACT_CYCLE) != 0;
	if(bank >= MIDI_NUM_BANKS || (cycle ? which != MACRO_LIST_SHORT : action > BUTTON_ACT_SET_OFF)) return;

	sw_t *sw = &a_sw_obj[i];
	uint8_t *base;
	uint32_t *state;
	uint32_t toggles;
	switch(which){
	case MACRO_LIST_LONG:
		base = get_long_rom_pointer(bank, i, 0);
		state = &sw->long_toggle_state;
		toggles = sw->long_cmd_toggle;
		break;
	case MACRO_LIST_DOUBLE:
		if(!flash_settings_double_stored()) return;
		base = get_double_rom_pointer(bank, i, 0);
		state = &sw->double_toggle_state;
		toggles = sw->double_cmd_toggle;
		break;
	default:
		base = get_rom_pointer(bank, i, 0);
		state = &sw->switch_toggle_state;
		toggles = sw->led_cmd_toggle;
		break;
	}
	uint32_t bit = 1UL << button_bank(bank, i);
	bool on = (*state & bit) != 0;
	// A cycle action on a button that does not cycle presses it, or does nothing
	if(!cycle && action != BUTTON_ACT_PRESS){
		if(!(toggles & (1UL << bank))) return;	// no state to set
		bool want = (action == BUTTON_ACT_ON || action == BUTTON_ACT_SET_ON);
		if(on == want) return;
	}
	bool here = (bank == switch_current_page);
	bool send = cycle ? !(action & BUTTON_CYCLE_QUIET) : (action <= BUTTON_ACT_OFF);

	uint8_t saved_bank = pending_bank;	// the calling list's, applied when it ends
	uint8_t saved_page = pending_page;
	uint8_t first = 0;
	if(which == MACRO_LIST_SHORT){
		if(here && send) release_group(i);
		if(send || cycle) first = cycle_move(bank, i, cycle ? (action & 0x0F) : CYCLE_NEXT);
		// The button's word now, not what a device last reported
		sw->listen_look_lo &= ~bit;
		sw->listen_look_hi &= ~bit;
	}
	if(!cycle) *state ^= bit;	// the cycle actions leave the toggle
	state_store_mark_dirty();
	if(here){
		if(!sleep_is_asleep()) update_leds_on_bank_change();
		display_request_refresh();
	}
	if(send){
		run_cmd_list(base, first, first, (*state & bit) ? 1 : 0, PENDING_OWNER_NONE,
				LIST_SKIP_BANK | LIST_UP_AFTER | LIST_NO_BUTTON, true);
	}
	pending_bank = saved_bank;
	pending_page = saved_page;
}

/*
 * Virtual pedal. The configurator presses and releases switches over SysEx so
 * a configuration can be tried without a foot on the pedal. A virtual press
 * does not bypass anything: it marks the switch as held and raises the same
 * change flag the switch scan raises, so short, long and double presses, the
 * bank switches and the LEDs all behave exactly as with a real press.
 *
 * The USB interrupt only queues the request; handle_switches applies it. A
 * virtual press left down (the configurator closed mid-press) lets go by
 * itself after VIRTUAL_MAX_HOLD_MS. A switch box on an expression jack holds
 * its switches through the same queue, with sw_virtual_hold, and those stay
 * down as long as the box's switch does, as a foot on the pedal would.
 */
#define VIRTUAL_QUEUE_LEN		(16)
#define VIRTUAL_MAX_HOLD_MS		(10000U)

#define VIRTUAL_DOWN			(0x80)
#define VIRTUAL_NO_LIMIT		(0x40)

static uint8_t virtual_queue[VIRTUAL_QUEUE_LEN];	// id | VIRTUAL_DOWN | VIRTUAL_NO_LIMIT
static uint32_t virtual_when[VIRTUAL_QUEUE_LEN];	// when it came, for latency.c
static volatile uint8_t virtual_head = 0;	// written by the USB interrupt only
static volatile uint8_t virtual_tail = 0;	// written by the main loop only
static uint16_t virtual_down = 0;			// bit per virtual switch id
static uint16_t virtual_lasting = 0;		// held without VIRTUAL_MAX_HOLD_MS
static uint32_t virtual_tick[SW_VIRTUAL_COUNT];

static void virtual_queue_add(uint8_t id, uint8_t flags){
	if(id >= SW_VIRTUAL_COUNT) return;
	uint8_t next = (uint8_t)((virtual_head + 1) % VIRTUAL_QUEUE_LEN);
	if(next == virtual_tail) return;
	virtual_queue[virtual_head] = id | flags;
	virtual_when[virtual_head] = latency_now();
	virtual_head = next;
}

void sw_virtual_press(uint8_t id, uint8_t down){
	virtual_queue_add(id, down ? VIRTUAL_DOWN : 0);
}

void sw_virtual_hold(uint8_t id, uint8_t down){
	virtual_queue_add(id, (uint8_t)(VIRTUAL_NO_LIMIT | (down ? VIRTUAL_DOWN : 0)));
}

// A recording playing back, from the main loop: kept from the USB interrupt
void sw_play_switch(uint8_t id, bool down){
	__disable_irq();
	virtual_queue_add(id, (uint8_t)(VIRTUAL_NO_LIMIT | (down ? VIRTUAL_DOWN : 0)));
	__enable_irq();
}

uint32_t sw_long_press_ms(void){
	return long_press_threshold_ms();
}

static void virtual_pin(uint8_t id, GPIO_TypeDef **port, uint16_t *pin, volatile uint16_t **changed){
	if(id < MIDI_NUM_SWITCHES){
		*port = sw_pins[id].port;
		*pin = sw_pins[id].pin;
		*changed = sw_pins[id].changed;
	} else if(id == SW_VIRTUAL_BANK_DOWN){
		*port = SW_E_GPIO_Port;
		*pin = SW_E_Pin;
		*changed = &port_A_switches_changed;
	} else {
		*port = SW_5_GPIO_Port;
		*pin = SW_5_Pin;
		*changed = &port_B_switches_changed;
	}
}

static void virtual_set(uint8_t id, bool down, bool lasting){
	uint16_t bit = (uint16_t)(1U << id);
	if(down){
		// The last press decides: a box taking over a configurator's press
		// holds it, and the other way round it lets go in time
		if(lasting) virtual_lasting |= bit;
		else virtual_lasting &= (uint16_t)~bit;
		virtual_tick[id] = HAL_GetTick();
	}
	if(((virtual_down & bit) != 0) == down) return;
	if(down) virtual_down |= bit;
	else virtual_down &= (uint16_t)~bit;
	GPIO_TypeDef *port;
	uint16_t pin;
	volatile uint16_t *changed;
	virtual_pin(id, &port, &pin, &changed);
	__disable_irq();	// the switch scan sets these flags from SysTick
	*changed |= pin;
	__enable_irq();
	sleep_note_activity();
	display_skip_banner();
}

static void virtual_task(void){
	// One change per switch per pass: a press and its release arriving
	// together (a host sending CC 127 then 0) must not cancel out before the
	// switch loop has seen the press, so the release waits for the next pass.
	uint16_t touched = 0;
	while(virtual_tail != virtual_head){
		uint8_t e = virtual_queue[virtual_tail];
		uint8_t id = e & (uint8_t)~(VIRTUAL_DOWN | VIRTUAL_NO_LIMIT);
		uint16_t bit = (uint16_t)(1U << id);
		if(touched & bit) break;
		touched |= bit;
		latency_mark(virtual_when[virtual_tail]);
		virtual_tail = (uint8_t)((virtual_tail + 1) % VIRTUAL_QUEUE_LEN);
		virtual_set(id, (e & VIRTUAL_DOWN) != 0, (e & VIRTUAL_NO_LIMIT) != 0);
	}
	uint32_t now = HAL_GetTick();
	for(uint8_t id=0; id<SW_VIRTUAL_COUNT; id++){
		uint16_t bit = (uint16_t)(1U << id);
		if((virtual_down & bit) && !(virtual_lasting & bit) && (now - virtual_tick[id]) >= VIRTUAL_MAX_HOLD_MS){
			virtual_set(id, false, false);
		}
	}
}

// A switch is down when a foot holds it or a virtual press does
static bool switch_down(GPIO_TypeDef *port, uint16_t pin){
	uint16_t seen = port == GPIOA ? port_A_previous_state
			: port == GPIOB ? port_B_previous_state : port_C_previous_state;
	if(!(seen & pin)) return true;
	if(!virtual_down) return false;
	for(uint8_t id=0; id<SW_VIRTUAL_COUNT; id++){
		GPIO_TypeDef *p;
		uint16_t n;
		volatile uint16_t *c;
		virtual_pin(id, &p, &n, &c);
		if(p == port && n == pin) return (virtual_down >> id) & 1U;
	}
	return false;
}

/*
 * LED feedback (LED_Feedback): a CC or a note arriving over USB puts the
 * toggle buttons that send it into the state it describes, so their LEDs and
 * display cells follow a DAW or an amp editor. Only the state changes: nothing
 * is sent, so a host echoing our own messages back cannot cause a loop.
 *
 * Every bank is updated, not only the current one, and the long press list
 * too, so the next press sends the opposite of what the host last reported.
 * The USB interrupt only queues the message; it is applied here, in the main
 * loop, where the switch state is owned. The queue holds a whole mixer
 * snapshot from a DAW, a CC for every number and more; a full one drops
 * messages. Before 0.64 it held 32, and a longer burst lost the rest.
 */
#define FEEDBACK_QUEUE_LEN		(160)
#define FEEDBACK_PER_PASS		(4)

// The fourth byte is not MIDI: FEEDBACK_ANY_CHANNEL means the channel does not
// have to match, which is how the Kemper's answers come in, having no channel
// of their own; FEEDBACK_LINK that the pedal sent it itself (Link_Toggles).
#define FEEDBACK_ANY_CHANNEL	(1)
#define FEEDBACK_LINK			(2)
static uint8_t feedback_queue[FEEDBACK_QUEUE_LEN][4];
static volatile uint8_t feedback_head = 0;	// written by the USB interrupt only
static volatile uint8_t feedback_tail = 0;	// written by the main loop only

static void feedback_push(const uint8_t *data, uint8_t any_channel){
	uint8_t next = (uint8_t)((feedback_head + 1) % FEEDBACK_QUEUE_LEN);
	if(next == feedback_tail) return;
	feedback_queue[feedback_head][0] = data[0];
	feedback_queue[feedback_head][1] = data[1] & 0x7F;
	feedback_queue[feedback_head][2] = data[2] & 0x7F;
	feedback_queue[feedback_head][3] = any_channel;
	feedback_head = next;
}

static inline bool led_feedback_on(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_LED_FEEDBACK];
	return v != 0xFF && (v & LED_FEEDBACK_HOST);
}

static inline bool link_toggles_on(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_LED_FEEDBACK];
	return v != 0xFF && (v & LED_FEEDBACK_LINK);
}

void sw_feedback_message(const uint8_t *data){
	if(!led_feedback_on() && !listen_present) return;
	feedback_push(data, 0);
}

void sw_feedback_any_channel(const uint8_t *data){
	feedback_push(data, FEEDBACK_ANY_CHANNEL);
}

/*
 * Linked toggles (Link_Toggles): what a toggle button sends is taken as if the
 * device had sent it back, so every other toggle button sending the same CC
 * or note on the same channel, in any bank, follows it by the same rules as
 * LED_Feedback. The delay pedal is on a different switch in every song and
 * its LED stays true. Only the state changes, nothing is sent, so linked
 * buttons cannot set each other off. The messages come from the main loop
 * only, so they have a queue of their own; a full one drops them.
 */
#define LINK_QUEUE_LEN		(16)
static uint8_t link_queue[LINK_QUEUE_LEN][4];
static uint8_t link_head = 0;
static uint8_t link_tail = 0;

static void link_push(uint8_t status, uint8_t number, uint8_t value){
	if(!link_toggles_on()) return;
	uint8_t next = (uint8_t)((link_head + 1) % LINK_QUEUE_LEN);
	if(next == link_tail) return;
	link_queue[link_head][0] = status;
	link_queue[link_head][1] = number & 0x7F;
	link_queue[link_head][2] = value & 0x7F;
	link_queue[link_head][3] = FEEDBACK_LINK;
	link_head = next;
}

/*
 * What an incoming message says about one command: 1 on, 0 off, -1 nothing.
 * A CC is on when its value is nearer the command's OnValue than its OffValue;
 * a command without an OffValue only recognises its OnValue. A Note On with a
 * velocity turns a note command on, a Note Off or velocity 0 turns it off.
 */
static int8_t feedback_state_for(const uint8_t *pRom, const uint8_t *msg){
	// The number first: it rules out nearly every command, and costs least
	if((pRom[1] & 0x7F) != msg[1]) return -1;
	uint8_t type = pRom[0] & 0xF0;
	if(type != CMD_CC_NIBBLE && type != CMD_NOTE_NIBBLE) return -1;
	if(!(pRom[1] & 0x80)) return -1;	// not a toggle
	// the global channel moves it too; msg[3] may say the channel does not count
	if(msg[3] != FEEDBACK_ANY_CHANNEL && midiCmd_channel(pRom[0]) != (msg[0] & 0x0F)) return -1;

	uint8_t value = msg[2];
	switch(msg[0] & 0xF0){
	case 0xB0:
		if(type != CMD_CC_NIBBLE) return -1;
		{
			uint8_t on = pRom[2] & 0x7F;
			if(pRom[3] > 0x7F) return (value == on) ? 1 : -1;
			uint8_t off = pRom[3];
			uint8_t d_on  = (value > on)  ? value - on  : on - value;
			uint8_t d_off = (value > off) ? value - off : off - value;
			return (d_on <= d_off) ? 1 : 0;
		}
	case 0x90:
		if(type != CMD_NOTE_NIBBLE) return -1;
		return (value > 0) ? 1 : 0;
	case 0x80:
		if(type != CMD_NOTE_NIBBLE) return -1;
		return 0;
	default:
		return -1;
	}
}

/*
 * What an incoming CC says to a Listen command: 0 off, 1 plus the Listen's
 * LED look for on, -1 nothing. The value counts as whichever of the Listen's
 * On and Off it is nearer, so a device reporting 1 for on, or 0 for on and
 * 127 for off, is understood; how near goes to *dist. `channel` is the
 * list's, 0xFF when it has none to go by.
 */
static int8_t listen_state_for(const uint8_t *pRom, const uint8_t *msg, uint8_t channel, uint8_t *dist){
	if(!cmd_is_listen(pRom) || (pRom[1] & 0x7F) != msg[1]) return -1;
	if((msg[0] & 0xF0) != 0xB0) return -1;
	if(msg[3] != FEEDBACK_ANY_CHANNEL && channel != 0xFF && channel != (msg[0] & 0x0F)) return -1;
	uint8_t value = msg[2];
	uint8_t on = pRom[2] & 0x7F;
	uint8_t off = pRom[3] & 0x7F;
	uint8_t d_on  = (value > on)  ? value - on  : on - value;
	uint8_t d_off = (value > off) ? value - off : off - value;
	if(d_on <= d_off){
		*dist = d_on;
		return (int8_t)(1 + LISTEN_LOOK(pRom));
	}
	*dist = d_off;
	return 0;
}

// The channel of a list's first toggling command, which is where its Listen
// is heard, or 0xFF when the first has no channel of its own (a Key)
static uint8_t listen_channel(const uint8_t *pRom){
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++, pRom += MIDI_ROM_CMD_SIZE){
		uint8_t type = pRom[0] & 0xF0;
		if(!midiCmd_get_cmd_toggle((uint8_t *)pRom)) continue;
		if(type == CMD_CC_NIBBLE || type == CMD_NOTE_NIBBLE || type == CMD_PB_NIBBLE){
			return midiCmd_channel(pRom[0]);
		}
		return 0xFF;
	}
	return 0xFF;
}

/*
 * The state one command list asks for: 0 off, 1 plus an LED look on, or -1.
 * A list with a Listen follows that alone: the CC it sends coming back, or
 * any other, changes nothing. Of its Listens on the CC that came, the one
 * with the value nearest wins, the last on a tie. The others follow what they
 * send, the last matching command winning, when LED_Feedback is on or the
 * message is one of the Kemper's answers.
 */
static int8_t feedback_list_state(uint8_t *(*rom)(uint8_t, uint8_t, uint8_t),
		uint8_t bank, uint8_t sw, const uint8_t *msg){
	int8_t want = -1;
	const uint8_t *base = rom(bank, sw, 0);	// the commands of a list follow each other
	const uint8_t *pRom = base;
	bool listens = false;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++, pRom += MIDI_ROM_CMD_SIZE){
		if(cmd_is_listen(pRom)){
			listens = true;
			break;
		}
	}
	if(listens){
		if(msg[3] == FEEDBACK_LINK) return -1;	// it goes by what the device says
		uint8_t channel = listen_channel(base);
		uint8_t best = 0xFF;
		pRom = base;
		for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++, pRom += MIDI_ROM_CMD_SIZE){
			uint8_t d;
			int8_t s = listen_state_for(pRom, msg, channel, &d);
			if(s >= 0 && d <= best){
				best = d;
				want = s;
			}
		}
		return want;
	}
	if(!led_feedback_on() && !msg[3]) return -1;
	pRom = base;
	for(uint8_t j=0; j<MIDI_NUM_COMMANDS_PER_SWITCH; j++, pRom += MIDI_ROM_CMD_SIZE){
		int8_t s = feedback_state_for(pRom, msg);
		if(s >= 0) want = s;
	}
	return want;
}

static void feedback_apply(const uint8_t *msg){
	bool changed = false;
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		sw_t *sw = &a_sw_obj[i];
		for(uint8_t b=0; b<MIDI_NUM_BANKS; b++){
			uint32_t bit = 1UL << b;
			// A global button keeps its state in the bank it is stored in, so
			// the banks following it are passed over and it is dealt with once
			if(button_bank(b, i) != b) continue;

			if(sw->led_cmd_toggle & bit){
				int8_t want = feedback_list_state(get_rom_pointer, b, i, msg);
				bool on = want >= 1;
				uint8_t look = on ? (uint8_t)(want - 1) : LISTEN_STEADY;
				bool flip = want >= 0 && ((sw->switch_toggle_state & bit) != 0) != on;
				if(flip || (want >= 0 && listen_look(sw, b) != look)){
					if(flip){
						sw->switch_toggle_state ^= bit;
						changed = true;
					}
					set_listen_look(sw, b, look);
					if(b == sw_bank(i)){
						if(!sleep_is_asleep()){
							set_led(i, toggle_led_level(i, on));
						}
						if(flip) display_request_refresh();
					}
				}
			}

			if(sw->long_cmd_toggle & bit){
				int8_t want = feedback_list_state(get_long_rom_pointer, b, i, msg);
				if(want >= 0 && ((sw->long_toggle_state & bit) != 0) != (want >= 1)){
					sw->long_toggle_state ^= bit;
					changed = true;
				}
			}

			if(sw->double_cmd_toggle & bit){
				int8_t want = feedback_list_state(get_double_rom_pointer, b, i, msg);
				if(want >= 0 && ((sw->double_toggle_state & bit) != 0) != (want >= 1)){
					sw->double_toggle_state ^= bit;
					changed = true;
				}
			}
		}
	}
	for(uint8_t l=0; l<BANK_SWITCH_LISTS; l++){
		int8_t want = feedback_list_state(bank_switch_rom, l, 0, msg);
		if(want >= 0 && bank_switch_toggle[l] != (want >= 1)) bank_switch_flipped(l);
	}
	if(changed){
		state_store_mark_dirty();
	}
}

/*
 * Double press: the button's third command list, with its own toggle state.
 * Like the long press list it has no LED of its own.
 */
static void fire_double_down(uint8_t i){
	sw_t *sw = &a_sw_obj[i];
	pending_flush_owner(i);
	sw->double_toggle_state ^= (1UL << sw_bank(i));
	state_store_mark_dirty();
	uint8_t toggleState = (sw->double_toggle_state >> sw_bank(i)) & 1;
	sw->press_bank = switch_current_page;
	repeat_arm(sw, get_double_rom_pointer(switch_current_page, i, 0), 0);
	run_cmd_list(get_double_rom_pointer(switch_current_page, i, 0), 0, 0, toggleState, i, 0, true);
}

static void fire_double_up(uint8_t i){
	sw_t *sw = &a_sw_obj[i];
	uint8_t bank = release_bank(sw);
	uint8_t toggleState = (sw->double_toggle_state >> button_bank(bank, i)) & 1;
	if(pending_defer_release(i, 0)) return;
	release_list(get_double_rom_pointer(bank, i, 0), 0, toggleState, 0, bank);
}

/*
 * Two switches pressed together. A combination names a pair of switches and
 * the list it runs, any button's, as a Macro does. It counts in one bank or
 * in every bank; a combination of the bank showing wins over one of every
 * bank for the same pair.
 *
 * A switch that belongs to a combination here does not fire at once: it waits
 * combo_window_ms() for the other one. If that comes in time, the pair runs
 * the combination's list and neither switch sends its own. If not, the press
 * carries on as it would have, into a short, long or double press, the wait
 * counted in. Switches in no combination, and every switch in a bank with
 * none, answer at once as before. The list runs with a toggle state of the
 * combination's own and its release pass goes out when the first of the two
 * switches lets go.
 */
static uint32_t combo_window_ms(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_COMBO];
	if(v == 0 || v == 0xFF) return 80;
	return (uint32_t)v * 10;
}

// Whether combination n is a valid one that counts in the bank showing
static uint8_t *combo_list(uint8_t n);

// Locked, only a combination whose list holds a Lock counts
static bool combo_here(uint8_t n){
	const uint8_t *c = pCombos + n * COMBO_STRIDE;
	uint8_t a = c[0] & 0x0F, b = c[0] >> 4;
	if(c[0] == COMBO_UNUSED || a >= MIDI_NUM_SWITCHES || b >= MIDI_NUM_SWITCHES || a == b) return false;
	if(c[1] != COMBO_EVERY_BANK && c[1] != (uint8_t)(switch_current_page + 1U)) return false;
	return !locked || list_has_lock(combo_list(n));
}

static bool combo_has(uint8_t n, uint8_t sw){
	uint8_t pair = pCombos[n * COMBO_STRIDE];
	return (pair & 0x0F) == sw || (pair >> 4) == sw;
}

// Whether a switch has to wait for a partner in the bank showing
static bool combo_member(uint8_t sw){
	for(uint8_t n=0; n<COMBO_COUNT; n++){
		if(combo_here(n) && combo_has(n, sw)) return true;
	}
	return false;
}

// The combination two switches make in the bank showing, or 0xFF
static uint8_t combo_find(uint8_t i, uint8_t j){
	uint8_t found = 0xFF;
	for(uint8_t n=0; n<COMBO_COUNT; n++){
		if(!combo_here(n) || !combo_has(n, i) || !combo_has(n, j)) continue;
		if(pCombos[n * COMBO_STRIDE + 1] != COMBO_EVERY_BANK) return n;	// this bank's own
		if(found == 0xFF) found = n;
	}
	return found;
}

static uint8_t *combo_list(uint8_t n){
	const uint8_t *c = pCombos + n * COMBO_STRIDE;
	uint8_t bank = c[2], sw = c[3] & 0x07;
	if(bank >= MIDI_NUM_BANKS) return NULL;
	switch((c[3] >> 4) & 0x03){
	case MACRO_LIST_LONG:	return get_long_rom_pointer(bank, sw, 0);
	case MACRO_LIST_DOUBLE:	return flash_settings_double_stored()
			? get_double_rom_pointer(bank, sw, 0) : NULL;
	default:				return get_rom_pointer(bank, sw, 0);
	}
}

static void fire_combo_down(uint8_t n, uint8_t i, uint8_t j){
	a_sw_obj[i].press_state = PRESS_COMBO;
	a_sw_obj[j].press_state = PRESS_COMBO;
	set_momentary_led(i, 1);
	set_momentary_led(j, 1);
	pending_flush_owner(PENDING_OWNER_COMBO);
	combo_toggle ^= (uint16_t)(1U << n);
	combo_held = n;
	combo_held_list = combo_list(n);
	if(combo_held_list == NULL) return;
	run_cmd_list(combo_held_list, 0, 0, (combo_toggle >> n) & 1U, PENDING_OWNER_COMBO, 0, true);
}

static void fire_combo_up(void){
	uint8_t n = combo_held;
	combo_held = 0xFF;
	if(n == 0xFF || combo_held_list == NULL) return;
	if(pending_defer_release(PENDING_OWNER_COMBO, 0)) return;
	run_list_up(combo_held_list, 0, (combo_toggle >> n) & 1U, 0);
}

// A switch of a combination going down: the pair fires if its partner is
// already waiting, or it starts waiting itself
static void combo_press(uint8_t i, uint32_t now){
	for(uint8_t j=0; j<MIDI_NUM_SWITCHES; j++){
		if(j == i || a_sw_obj[j].press_state != PRESS_COMBO_WAIT) continue;
		uint8_t n = combo_find(i, j);
		if(n != 0xFF){
			fire_combo_down(n, i, j);
			return;
		}
	}
	a_sw_obj[i].press_tick = now;
	a_sw_obj[i].press_state = PRESS_COMBO_WAIT;
}

// Most of what a host sends matches no toggle anywhere and is passed over
// at once; only the others count towards the pass's share
static void feedback_task(void){
	uint8_t n = 0;
	while(n < FEEDBACK_PER_PASS && feedback_tail != feedback_head){
		const uint8_t *msg = feedback_queue[feedback_tail];
		if(feedback_numbers_has(msg[1])){
			feedback_apply(msg);
			n++;
		}
		feedback_tail = (uint8_t)((feedback_tail + 1) % FEEDBACK_QUEUE_LEN);
	}
	while(link_tail != link_head){
		feedback_apply(link_queue[link_tail]);
		link_tail = (uint8_t)((link_tail + 1) % LINK_QUEUE_LEN);
	}
}

/*
 * Editing on the pedal. Bank Down and Bank Up held together for two seconds
 * open the editor, and held again close it. While it is open the switches are
 * its own, so nothing is sent by mistake, and the two bank ones step the bank
 * it is looking at. Returns true when the editor has taken this pass.
 */
static uint32_t both_banks_since = 0;
#define BOTH_BANKS_DONE		(0xFFFFFFFFU)

static bool editor_switches(uint32_t now){
	bool both = switch_down(SW_E_GPIO_Port, SW_E_Pin) && switch_down(SW_5_GPIO_Port, SW_5_Pin);

	if(both){
		if(both_banks_since == 0){
			both_banks_since = now;
		} else if(both_banks_since != BOTH_BANKS_DONE && (now - both_banks_since) >= EDITOR_HOLD_MS){
			both_banks_since = BOTH_BANKS_DONE;	// once per hold
			if(editor_is_open()){
				editor_close();
			} else if((pGlobalSettings[GLOBAL_SETTINGS_EDIT_LOCK] != 1 || safe_mode) && !locked){
				preview_end();
				preview_held = 0;	// the editor takes the releases now
				editor_open();
			}
		}
		// Both down is the gesture, not a bank change: drop what it left behind
		clear_changed(&port_A_switches_changed, SW_E_Pin);
		clear_changed(&port_B_switches_changed, SW_5_Pin);
		bank_down_press.state = PRESS_IDLE;
		bank_up_press.state = PRESS_IDLE;
	} else {
		both_banks_since = 0;
	}

	if(!editor_is_open()) return false;

	for(int i=0; i<8; i++){
		if(*sw_pins[i].changed & sw_pins[i].pin){
			clear_changed(sw_pins[i].changed, sw_pins[i].pin);
			editor_press((uint8_t)i, switch_down(sw_pins[i].port, sw_pins[i].pin));
		}
	}
	if(port_A_switches_changed & SW_E_Pin){
		clear_changed(&port_A_switches_changed, SW_E_Pin);
		if(switch_down(SW_E_GPIO_Port, SW_E_Pin)) editor_press(SW_VIRTUAL_BANK_DOWN, true);
	}
	if(port_B_switches_changed & SW_5_Pin){
		clear_changed(&port_B_switches_changed, SW_5_Pin);
		if(switch_down(SW_5_GPIO_Port, SW_5_Pin)) editor_press(SW_VIRTUAL_BANK_UP, true);
	}

	editor_task();
	return true;
}

/*
 * The self-test (SELF_TEST from the configurator). While it is on the ten
 * switches only count their presses, so they can be tried without anything
 * sent or a toggle changed, and the LEDs are the configurator's to light. A
 * press within BOUNCE_MS of the release before is a bounce, the mark of a
 * tired switch, and not a press. The configurator asks again and again; a
 * pedal it stops asking goes back to normal by itself.
 */
#define TEST_HOLD_MS	(3000U)
#define BOUNCE_MS		(50U)

static volatile uint32_t test_since;
static volatile uint8_t test_on;
static volatile uint16_t test_leds;
static uint8_t test_count[SW_VIRTUAL_COUNT][2];	// presses, bounces
static uint32_t test_up_at[SW_VIRTUAL_COUNT];

uint8_t sw_self_test(uint8_t on, uint16_t leds, uint8_t *out){
	if(on && !test_on){
		memset(test_count, 0, sizeof(test_count));
	}
	// Off is left to the main loop, which gives the LEDs back
	test_since = HAL_GetTick() - (on ? 0 : TEST_HOLD_MS);
	test_leds = leds;
	if(on) test_on = 1;
	uint16_t down = 0;
	for(uint8_t id=0; id<SW_VIRTUAL_COUNT; id++){
		GPIO_TypeDef *port;
		uint16_t pin;
		volatile uint16_t *changed;
		virtual_pin(id, &port, &pin, &changed);
		if(switch_down(port, pin)) down |= (uint16_t)(1U << id);
	}
	memcpy(out, test_count, sizeof(test_count));
	out[2 * SW_VIRTUAL_COUNT] = down & 0x7F;
	out[2 * SW_VIRTUAL_COUNT + 1] = (uint8_t)(down >> 7);
	return 2 * SW_VIRTUAL_COUNT + 2;
}

static bool test_switches(uint32_t now){
	if(!test_on) return false;
	if(now - test_since >= TEST_HOLD_MS){
		test_on = 0;
		update_leds_on_bank_change();
		return false;
	}
	for(uint8_t id=0; id<SW_VIRTUAL_COUNT; id++){
		GPIO_TypeDef *port;
		uint16_t pin;
		volatile uint16_t *changed;
		virtual_pin(id, &port, &pin, &changed);
		if(*changed & pin){
			clear_changed(changed, pin);
			if(switch_down(port, pin)){
				uint8_t *n = &test_count[id][now - test_up_at[id] < BOUNCE_MS];
				*n = (uint8_t)((*n + 1) & 0x7F);	// sent as 7 bits, counted on by the configurator
			} else {
				test_up_at[id] = now;
			}
		}
		leds_set(id, (test_leds >> id) & 1 ? LEDS_LEVELS : 0);
	}
	return true;
}

/*
 * Silent_Wake: asleep, a press only wakes the pedal. It is taken here, before
 * anything else sees it, and so is its release, whenever that comes. A
 * switch found going down awake is no longer owed one, whatever happened to
 * its release on the way (the editor gesture takes the bank switches' own).
 */
static uint16_t wake_eaten;

__attribute__((noinline)) static void wake_switches(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_BANNER];
	bool eat = sleep_is_asleep() && v != 0xFF && (v & SILENT_WAKE);
	if(!eat && !wake_eaten) return;
	for(uint8_t id=0; id<SW_VIRTUAL_COUNT; id++){
		GPIO_TypeDef *port;
		uint16_t pin;
		volatile uint16_t *changed;
		virtual_pin(id, &port, &pin, &changed);
		if(!(*changed & pin)) continue;
		uint16_t bit = (uint16_t)(1U << id);
		bool down = switch_down(port, pin);
		if(down ? !eat : !(wake_eaten & bit)){
			wake_eaten &= (uint16_t)~bit;
			continue;
		}
		clear_changed(changed, pin);
		if(down) wake_eaten |= bit;
		else wake_eaten &= (uint16_t)~bit;
	}
}

// Each as a tap, the press pass then the release pass, as a bank switch's
static void requested_lists(void){
	while(list_req_out != list_req_in){
		uint8_t rom[4] = {0, list_req[list_req_out][0], list_req[list_req_out][1], 0};
		uint8_t on = list_req[list_req_out][2];
		list_req_out = (uint8_t)((list_req_out + 1) % LIST_REQUESTS);
		uint8_t *base = macro_list(rom);
		if(base) run_cmd_list(base, 0, 0, on ? MIDI_CONTROL_ON : MIDI_CONTROL_OFF,
				PENDING_OWNER_NONE, LIST_UP_AFTER, true);
	}
}

void handle_switches(void){
	virtual_task();
	latency_take_mark();	// the switch changes this pass handles
	power_on_task();

	// A bank change asked for from interrupt context (incoming MIDI)
	if(requested_bank != 0xFF){
		uint8_t target = requested_bank;
		requested_bank = 0xFF;
		goto_bank(target);
	}
	if(requested_song != 0xFF){
		uint8_t index = requested_song;
		requested_song = 0xFF;
		uint8_t n = setlist_len();
		if(!n){
			if(index < MIDI_NUM_BANKS) goto_bank(index);
		} else if(index < n){
			setlist_at = index;
			display_request_refresh();
			goto_bank(setlist_banks(setlist_active)[index]);
		}
	}
	if(bank_asked){
		// Unless another came in meanwhile, whose title is still to be kept
		__disable_irq();
		if(requested_bank == 0xFF && requested_song == 0xFF){
			bank_asked = false;
			display_host_settle();
		}
		__enable_irq();
	}

	requested_lists();

	// A configuration switch waits until every button is up
	if(pending_config != 0xFF && all_switches_released()){
		uint8_t target = pending_config;
		pending_config = 0xFF;
		switch_config(target);
		return;
	}

	feedback_task();
	record_task();	// recorded presses, played back as virtual ones
	pending_task();	// lists left half way by a Wait
	ramp_task();	// CC ramps under way
	lfo_task();		// and LFOs
	seq_task();		// and step sequences

	uint32_t now = HAL_GetTick();
	if(test_switches(now)) return;		// the self-test has them
	wake_switches();
	if(editor_switches(now)) return;	// the editor has the switches
	preview_switches(now);

	// The Command switches
	for(int i=0; i<8; i++){
		sw_t *sw = &a_sw_obj[i];

		uint32_t bit = 1UL << switch_current_page;
		bool has_long = (sw->long_cmd_present & bit) != 0;
		bool has_double = (sw->double_cmd_present & bit) != 0;

		// No partner in time: the press carries on as if it had just begun,
		// with the wait counted in towards a long press
		if(sw->press_state == PRESS_COMBO_WAIT && (now - sw->press_tick) >= combo_window_ms()){
			if(locked && !lock_passes(i)){
				sw->press_state = PRESS_LOCKED;	// half of a Lock combination alone
			} else if(has_long || has_double){
				uint32_t began = sw->press_tick;
				pending_begin(i, now);
				sw->press_tick = began;
			} else {
				fire_short_down(i);
				sw->press_state = PRESS_SHORT;
			}
		}

		// A pending press becomes a long press once held past the threshold.
		// A button with no long press commands, pending only because of its
		// double press, is simply a short press being held.
		// One whose short list went out at once adds its long list, unless
		// that list changed the bank.
		if(sw->press_state == PRESS_PENDING && (now - sw->press_tick) >= long_press_threshold_ms()){
			if(has_long && !(sw->instant_fired && sw->press_bank != switch_current_page)){
				fire_long_down(i);
				sw->press_state = PRESS_LONG;
			} else {
				if(!sw->instant_fired) fire_short_down(i);
				sw->press_state = PRESS_SHORT;
			}
		}

		// No second press in time: the tap was a single short press
		if(sw->press_state == PRESS_WAIT_SECOND && (now - sw->release_tick) >= double_press_window_ms()){
			sw->press_state = PRESS_IDLE;
			if(!sw->instant_fired){
				fire_short_tap(i);
			}
		}

		if(*sw_pins[i].changed & sw_pins[i].pin){
			clear_changed(sw_pins[i].changed, sw_pins[i].pin);

			if(switch_down(sw_pins[i].port, sw_pins[i].pin)){
				// Switch Down
				record_switch_down((uint8_t)i, sw->press_state == PRESS_WAIT_SECOND);
				display_gig_press();	// the labels, for a moment
				if(locked && !lock_passes(i) && !combo_member(i)){
					sw->press_state = PRESS_LOCKED;	// does nothing until let go
					display_show_message("LOCKED");
				} else if(sw->press_state == PRESS_WAIT_SECOND){
					// The second press of a double press
					set_momentary_led(i, 1);
					latency_begin();
					fire_double_down(i);
					latency_end();
					sw->press_state = PRESS_DOUBLE;
				} else if(combo_member(i)){
					// Maybe half of a combination: wait for the other switch
					combo_press(i, now);
				} else if(has_long || has_double){
					// Can't tell yet whether this is a short, long or double press
					pending_begin(i, now);
				} else {
					sw->press_tick = now;
					latency_begin();
					fire_short_down(i);
					latency_end();
					sw->press_state = PRESS_SHORT;
				}
			} else {
				// Switch up
				record_switch_up((uint8_t)i, sw->press_state == PRESS_LONG ? REC_HOLD_LONG
						: (sw->press_state == PRESS_PENDING && has_long) ? REC_HOLD_SHORT : REC_HOLD_FREE);
				uint8_t next = PRESS_IDLE;
				switch(sw->press_state){
				case PRESS_COMBO_WAIT:	// let go before its partner came: a tap
					if(locked && !lock_passes(i)) break;
					sw->instant_fired = false;
					// fall through
				case PRESS_PENDING:
					if(sw->instant_fired) fire_short_up(i, false);	// went down at once
					if(has_double){
						// Maybe the first half of a double press: wait for a second one
						set_momentary_led(i, 0);
						sw->release_tick = now;
						next = PRESS_WAIT_SECOND;
					} else if(!sw->instant_fired){
						// Released before the threshold: it was a short press
						fire_short_tap(i);
					}
					break;
				case PRESS_SHORT: {
					bool held = (now - sw->press_tick) >= long_press_threshold_ms();
					fire_short_up(i, held);
					// Not after a bank change: the button now there is another one
					if(sw->press_bank == switch_current_page && button_momentary_hold(i) && !sw->reloaded
							&& held){
						uint8_t saved_flags = trigger_flags;
						if(button_off_after_hold(sw->press_bank, i)) trigger_flags |= LIST_SKIP_PLAIN_CC_ON;
						sw_trigger_button(i);	// held: back to the state before the press
						trigger_flags = saved_flags;
					}
					break;
				}
				case PRESS_LONG:
					fire_long_up(i);
					if(sw->instant_fired) fire_short_up(i, true);
					break;
				case PRESS_DOUBLE:
					set_momentary_led(i, 0);
					fire_double_up(i);
					break;
				case PRESS_COMBO:
					set_momentary_led(i, 0);
					fire_combo_up();	// the first of the two to let go ends it
					break;
				default:
					break;
				}
				sw->press_state = next;
			}
		}

		repeat_task(sw, now);
	}

	handle_delayed_cmds();
	
	// Continuous Blink Update Loop for AlwaysOn Buttons, and for the looks a
	// Listen gave a toggle button that is on. Asleep, everything stays dark.
	bool awake = !sleep_is_asleep();
	for(int i=0; awake && i<8; i++){
		if((a_sw_obj[i].led_cmd_toggle & (1UL<<switch_current_page))
				&& listen_look(&a_sw_obj[i], sw_bank(i)) != LISTEN_STEADY
				&& get_sw_toggle_state(&a_sw_obj[i])){
			set_led(i, toggle_led_level(i, 1));
			continue;
		}
		uint8_t mode = get_button_led_mode(i);
		if(mode == 2){ // AlwaysOn (Blink)
			uint8_t is_active = 0;
			if(a_sw_obj[i].led_cmd_toggle & (1UL<<switch_current_page)){
				// Toggle Mode: Active if toggle state is ON
				is_active = get_sw_toggle_state(&a_sw_obj[i]);
			} else {
				// Momentary Mode: Active if physically pressed
				if(switch_down(sw_pins[i].port, sw_pins[i].pin)){
					is_active = 1;
				}
			}
			uint8_t state = calculate_led_state(is_active, mode);
			set_led(i, state);
		}
	}
	
	tap_led_task();

	// Bank LEDs Update - Handle Blink
	// We need to continuously update them if they are in Blink mode
	uint8_t bank_down_mode = get_bank_down_led_mode();
	uint8_t bank_up_mode = get_bank_up_led_mode();
	
	// We need to check switch state for Bank buttons
	// Since port_X_switches_changed only tells us about changes, we need to read pins for continuous blink
	// SW_E is Bank Down, SW_5 is Bank Up
	
	// Bank Down Switch State
	uint8_t sw_e_down = switch_down(SW_E_GPIO_Port, SW_E_Pin);
	// Only update loop if blink is needed or change happened?
	// To support Blink, we should update if mode is 2 and sw is down
	if(bank_down_mode == 2 && (sw_e_down || sw_bank_switch_lit(BANK_SWITCH_DOWN)) && awake) {
		uint8_t state = calculate_led_state(1, bank_down_mode);
		leds_set(LED_ID_BANK_DOWN, state);
	}

	// Bank Up Switch State
	uint8_t sw_5_down = switch_down(SW_5_GPIO_Port, SW_5_Pin);
	if(bank_up_mode == 2 && (sw_5_down || sw_bank_switch_lit(BANK_SWITCH_UP)) && awake) {
		uint8_t state = calculate_led_state(1, bank_up_mode);
		leds_set(LED_ID_BANK_UP, state);
	}


	// The bank change switches: a short press steps one bank, a long press
	// jumps Bank_Jump_Step banks. Both wrap around.
	handle_bank_switch(&bank_down_press, SW_E_GPIO_Port, SW_E_Pin, &port_A_switches_changed,
			LED_ID_BANK_DOWN, bank_down_mode, -1, now, BANK_SWITCH_DOWN);
	handle_bank_switch(&bank_up_press, SW_5_GPIO_Port, SW_5_Pin, &port_B_switches_changed,
			LED_ID_BANK_UP, bank_up_mode, +1, now, BANK_SWITCH_UP);
}

/*
 * Tap LED: the buttons of this bank holding a Tap command flash at the start
 * of every beat, those in Clock mode only while the clock runs, and so does
 * any button whose LED mode byte asks for it. The flash is an overlay on top
 * of whatever the LED shows, so nothing else is disturbed.
 */
static void tap_led_task(void){
	uint16_t mask = 0;
	if(!sleep_is_asleep() && tempo_beat_flash()){
		uint32_t bit = 1UL << switch_current_page;
		bool clock = tempo_clock_running();
		bool rec = record_active();
		for(int i=0; i<8; i++){
			if((a_sw_obj[i].tap_blink & bit) || get_button_tempo_flash(i)
					|| (clock && (a_sw_obj[i].clock_blink & bit))
					|| (rec && (a_sw_obj[i].rec_blink & bit))){
				mask |= (uint16_t)(1U << i);
			}
		}
	}
	leds_set_flash(mask);
}

void set_all_leds(uint8_t state){
	leds_set_all(state ? leds_level_active() : 0);
}

uint8_t sw_get_current_page(void){
	return switch_current_page;
}

uint8_t sw_get_home_bank(void){
	return home_bank();
}

uint8_t sw_button_is_toggle(uint8_t bank, uint8_t sw){
	if(sw >= MIDI_NUM_SWITCHES || bank >= MIDI_NUM_BANKS) return 0;
	return (a_sw_obj[sw].led_cmd_toggle >> bank) & 1;
}

uint8_t sw_get_toggle_state(uint8_t bank, uint8_t sw){
	if(sw >= MIDI_NUM_SWITCHES || bank >= MIDI_NUM_BANKS) return 0;
	return (a_sw_obj[sw].switch_toggle_state >> button_bank(bank, sw)) & 1;
}

void sw_get_toggle_states(uint32_t out[8]){
	for(int i=0; i<8; i++){
		out[i] = a_sw_obj[i].switch_toggle_state;
	}
}

void sw_get_long_toggle_states(uint32_t out[8]){
	for(int i=0; i<8; i++){
		out[i] = a_sw_obj[i].long_toggle_state;
	}
}

void sw_get_double_toggle_states(uint32_t out[8]){
	for(int i=0; i<8; i++){
		out[i] = a_sw_obj[i].double_toggle_state;
	}
}

// Called once at boot, before anything else here
void sw_init(void){
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++) a_sw_obj[i].press_bank = 0xFF;
	memset(cycle_pos, CYCLE_NONE, sizeof(cycle_pos));
}

// Called once at boot, before the switches are scanned
bool sw_check_safe_mode(void){
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		if(!HAL_GPIO_ReadPin(sw_pins[i].port, sw_pins[i].pin)){
			safe_mode = true;
		}
	}
	if(safe_mode){
		// Start the scan from the switches as they are, so the one held is
		// never a press; letting go of it finds it idle and does nothing
		port_A_previous_state = GPIOA->IDR & SW_PORTA_MASK;
		port_B_previous_state = GPIOB->IDR & SW_PORTB_MASK;
		port_C_previous_state = GPIOC->IDR & SW_PORTC_MASK;
	}
	return safe_mode;
}

bool sw_safe_mode(void){
	return safe_mode;
}

void sw_restore_state(uint8_t page, const uint32_t toggles[8], const uint32_t long_toggles[8],
		const uint32_t double_toggles[8]){
	if(page < MIDI_NUM_BANKS){
		switch_current_page = page;
		page_home = 0xFF;
	}
	for(int i=0; i<8; i++){
		a_sw_obj[i].switch_toggle_state = toggles[i];
		a_sw_obj[i].long_toggle_state = long_toggles[i];
		a_sw_obj[i].double_toggle_state = double_toggles[i];
		a_sw_obj[i].listen_look_lo = 0;
		a_sw_obj[i].listen_look_hi = 0;
	}
	exp_targets_for_bank();
	// The bank's enter list is not sent again, but where it points the pedals is
	exp_cmds_of_list(get_bank_enter_pointer(switch_current_page, 0), false);
	lfo_restart_all();
	seq_restart_all();
	update_leds_on_bank_change();
}

