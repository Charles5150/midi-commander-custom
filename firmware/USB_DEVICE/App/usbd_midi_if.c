/*
 * The pedal's USB MIDI interface: incoming messages, and the SysEx commands
 * the configurator and the tools use (see midi_defines.h).
 */

#include "usbd_midi_if.h"
#include "tempo.h"
#include "stm32f1xx_hal.h"
#include "midi_defines.h"
#include "flash_midi_settings.h"
#include "midi_cmds.h"
#include "expression.h"
#include "switch_router.h"
#include "leds.h"
#include "sleep.h"
#include "dfu_entry.h"
#include "ssd1306.h"
#include "display.h"
#include "kemper.h"
#include "gt1000.h"
#include "banner_store.h"
#include "state_store.h"
#include "latency.h"
#include "midi_map.h"
#include "restart_state.h"
#include "health.h"
#include <string.h>


#define SYSEX_MAX_LENGTH 80	// the longest is the GET_STATE answer, 75 bytes
uint8_t sysex_rx_buffer[SYSEX_MAX_LENGTH];
uint8_t sysex_rx_counter = 0;
uint8_t sysex_tx_assembly_buffer[160];	// room for an 80 byte GET_SCREEN answer as USB MIDI events

uint8_t midi_msg_tx_buffer[SYSEX_MAX_LENGTH];

typedef struct {
	uint8_t start;
	uint8_t manuf_id;
	uint8_t msg_cmd;
	uint8_t start_parameters;

} MIDI_sysex_head_TypeDef;

USBD_MIDI_ItfTypeDef USBD_Interface_fops_FS =
{
  MIDI_DataRx,
  MIDI_DataTx
};

void abort_sysex_message(void){
	sysex_rx_counter = 0;
}

/*
 * With three ports (USB_Ports) the pedal is on cables 0 and 2 alike: what it
 * sends goes out on both, and an answer goes back on the cable its question
 * came in on. Cable 1 is the DIN output's own.
 */
uint8_t usb_ports = 1;
static uint8_t reply_cable = 0;		// the cable number in the high nibble

void usb_ports_latch(void){
	uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_USB_THRU];
	usb_ports = (v != 0xFF && (v & USB_THREE_PORTS)) ? 3 : 1;
}

// A SysEx message as USB MIDI events on cable 0, in the assembly buffer
static uint16_t sysex_pack(const uint8_t* buffer, uint8_t length){
	const uint8_t *buff_ptr = buffer;
	uint8_t *assembly_ptr = sysex_tx_assembly_buffer;

	while(buff_ptr < length + buffer){
		uint8_t data_to_go = length + buffer - buff_ptr;

		if(data_to_go > 3){
			assembly_ptr[0] = CIN_SYSEX_STARTS_OR_CONTINUES;
			memcpy(assembly_ptr+1, buff_ptr, 3);
			buff_ptr += 3;
			assembly_ptr += 4;
		} else if (data_to_go == 3) {
			assembly_ptr[0] = CIN_SYSEX_ENDS_WITH_FOLLOWING_THREE_BYTES;
			memcpy(assembly_ptr+1, buff_ptr, 3);
			buff_ptr += 3;
			assembly_ptr += 4;
		} else if (data_to_go == 2) {
			assembly_ptr[0] = CIN_SYSEX_ENDS_WITH_FOLLOWING_TWO_BYTES;
			memcpy(assembly_ptr+1, buff_ptr, 2);
			buff_ptr += 2;
			assembly_ptr += 3;
			*assembly_ptr++ = 0xFF;
		} else if (data_to_go == 1) {
			assembly_ptr[0] = CIN_SYSEX_ENDS_WITH_FOLLOWING_SINGLE_BYTE;
			memcpy(assembly_ptr+1, buff_ptr, 1);
			buff_ptr += 1;
			assembly_ptr += 2;
			*assembly_ptr++ = 0xFF;
			*assembly_ptr++ = 0xFF;
		}
	}
	return (uint16_t)(assembly_ptr - sysex_tx_assembly_buffer);
}

/*
 * The assembly buffer is shared by the main loop (stored SysEx, MMC, Kemper)
 * and the answers the USB interrupt sends, so it is filled and queued with
 * interrupts masked: an answer landing halfway would corrupt what goes out.
 */
void sysex_send_message(uint8_t* buffer, uint8_t length){
	uint32_t primask = __get_PRIMASK();
	__disable_irq();
	MIDI_DataTx(sysex_tx_assembly_buffer, sysex_pack(buffer, length));
	__set_PRIMASK(primask);
}

static void sysex_answer(uint8_t* buffer, uint8_t length){
	uint32_t primask = __get_PRIMASK();
	__disable_irq();
	uint16_t n = sysex_pack(buffer, length);
	for(uint16_t i = 0; i < n; i += 4) sysex_tx_assembly_buffer[i] |= reply_cable;
	USBD_MIDI_SendPacket(sysex_tx_assembly_buffer, n);
	__set_PRIMASK(primask);
}


/*
 * The answer to an erase or a write: F0 7D rsp F7 when it worked, as always,
 * and F0 7D rsp 01 F7 when the flash could not be written, for the tool to
 * report instead of the pedal stopping.
 */
static void sysex_flash_answer(uint8_t rsp, bool ok){
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = rsp;
	if(!ok) *(p++) = 1;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * An erase takes the CPU for most of a second, and the slot erased may be the
 * one the pedal is running, so it is left to the main loop: see
 * sysex_flash_task().
 */
static volatile bool erase_pending = false;
static volatile bool reset_pending = false;	// RESET, after the state is saved
static bool upload_paused = false;

#define UPLOAD_IDLE_MS 10000	// a tool that stops this long is gone

void sysex_erase_settings(uint8_t* data_packet_start){
	if(data_packet_start[0] != 0x42 || data_packet_start[1] != 0x24){
		return;
	}

	erase_pending = true;
}

bool sysex_upload_paused(void){
	return upload_paused;
}

/*
 * Erase for the tools, from the main loop. When the slot is the running one,
 * everything held is let go first and the pedal pauses, showing why, until the
 * tool restarts it: while the pages are rewritten the configuration is erased
 * flash and half written data, and the tables built from it are stale. A tool
 * that goes quiet halfway gets the restart anyway, after UPLOAD_IDLE_MS.
 */
void sysex_flash_task(void){
	if(erase_pending){
		if(flash_settings_target_slot() == flash_settings_active_slot() && !upload_paused){
			if(ssd1306_Busy()) return;	// the notice must go out before the erase
			sw_release_all();
			state_store_flush();	// the tool restarts the pedal: nothing pending is lost
			upload_paused = true;
			display_show_upload();
		}
		bool ok = flash_settings_erase();
		erase_pending = false;
		uint32_t primask = __get_PRIMASK();
		__disable_irq();	// the USB interrupt answers SysEx too
		sysex_flash_answer(SYSEX_RSP_ERASE_FLASH, ok);
		__set_PRIMASK(primask);
	}
	if(flash_settings_upload_idle(UPLOAD_IDLE_MS)){
		if(upload_paused) NVIC_SystemReset();
		flash_settings_upload_end();
	}
	if(reset_pending){
		state_store_flush();	// a bank or toggle changed just before is kept
		NVIC_SystemReset();
	}
}

void sysex_write_flash(uint8_t* data_packet_start){
	uint32_t flash_byte_offset = ( (data_packet_start[0] << 7) | data_packet_start[1]) * 16;

	uint8_t reassembled_array[16];
	data_packet_start += 2;
	for (int i=0; i<16; i++){
		if((data_packet_start[2*i] | data_packet_start[2*i + 1]) > 0x0F){
			return;	// not nibbles: a garbled message, never written
		}
		reassembled_array[i] = data_packet_start[2*i] << 4 | data_packet_start[2*i + 1];
	}

	sysex_flash_answer(SYSEX_RSP_WRITE_FLASH,
			flash_settings_write(reassembled_array, flash_byte_offset));
}

/*
 * Read back one 16 byte chunk of the settings area. The request carries the
 * chunk address as two 7-bit bytes (high, low). The response echoes the
 * address and returns the 16 bytes as 32 nibbles so every byte stays 7-bit
 * clean, mirroring the WRITE_FLASH encoding.
 */
void sysex_read_flash(uint8_t* data_packet_start){
	uint32_t flash_byte_offset = ( (data_packet_start[0] << 7) | data_packet_start[1]) * 16;

	// The slot's pages, then its extension area (double press commands)
	const uint8_t *src = flash_settings_target_ptr(flash_byte_offset);
	if(src == NULL){
		return; // Out of range, ignore silently
	}
	uint8_t *p = midi_msg_tx_buffer;

	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_READ_FLASH;
	*(p++) = data_packet_start[0];
	*(p++) = data_packet_start[1];
	for (int i=0; i<16; i++){
		*(p++) = src[i] >> 4;
		*(p++) = src[i] & 0x0F;
	}
	*(p++) = SYSEX_END;

	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * Choose which configuration slot the following erase, write and read act on.
 * 0x7F (or any out of range value) changes nothing and only reports. The
 * answer carries the target slot, the active one and which slots hold a
 * configuration, so the tools can check before erasing anything.
 */
void sysex_select_slot(uint8_t* data_packet_start){
	uint8_t slot = data_packet_start[0];
	if(slot < CONFIG_SLOTS){
		flash_settings_set_target(slot);
	}
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_SELECT_SLOT;
	*(p++) = flash_settings_target_slot();
	*(p++) = flash_settings_active_slot();
	*(p++) = flash_settings_valid_mask() & 0x7F;
	// Since 0.26: flash size the chip reports (kB, two 7-bit bytes) and bit 0
	// set: this firmware stores double press commands
	uint16_t flash_kb = *(uint16_t*)FLASHSIZE_BASE;
	*(p++) = (flash_kb >> 7) & 0x7F;
	*(p++) = flash_kb & 0x7F;
	*(p++) = 1;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

// The last presses' latency, see latency.c
void sysex_get_latency(uint8_t* data_packet_start){
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_GET_LATENCY;
	p += latency_report(p, data_packet_start[0] == 1);
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

// Virtual pedal: press or release a switch as if by foot
void sysex_press_button(uint8_t* data_packet_start){
	uint8_t id = data_packet_start[0];
	uint8_t down = data_packet_start[1] ? 1 : 0;
	sw_virtual_press(id, down);

	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_PRESS_BUTTON;
	*(p++) = id & 0x7F;
	*(p++) = down;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * What the pedal shows, for the configurator's virtual pedal: current bank and
 * slot, which toggle buttons are on, the bank's large name, the eight button
 * labels and the level of all ten LEDs (0-16), so blinking and dimmed LEDs show
 * as they really are, the eight stored values and last whether the pedal
 * started in safe mode, then how it is holding up (see health.c). 71 bytes
 * after the response code, 75 with F0 7D 45 and F7.
 */
void sysex_get_state(void){
	uint8_t bank = sw_get_current_page();
	uint8_t toggles = 0;
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		if(sw_button_is_toggle(bank, i) && sw_get_toggle_state(bank, i)){
			toggles |= (uint8_t)(1U << i);
		}
	}

	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_GET_STATE;
	*(p++) = bank & 0x7F;
	*(p++) = flash_settings_active_slot() & 0x7F;
	*(p++) = toggles & 0x7F;
	*(p++) = (toggles >> 7) & 0x01;
	for(uint8_t k=0; k<4; k++){
		*(p++) = pBankStrings[bank * CFG_BANK_STRING_SIZE + k] & 0x7F;
	}
	for(uint8_t i=0; i<MIDI_NUM_SWITCHES; i++){
		const uint8_t *label = sw_button_label(bank, i);	// a cycle button's current state
		for(uint8_t k=0; k<BUTTON_LABEL_LEN; k++){
			*(p++) = label[k] & 0x7F;
		}
	}
	for(uint8_t led=0; led<LEDS_COUNT; led++){
		*(p++) = leds_get(led) & 0x7F;
	}
	uint16_t frame = ssd1306_GetFrameCount();
	*(p++) = frame & 0x7F;
	*(p++) = (frame >> 7) & 0x7F;
	*(p++) = sleep_is_asleep() ? 1 : 0;
	for(uint8_t v=0; v<VAR_COUNT; v++){
		*(p++) = sw_get_value(v) & 0x7F;	// the eight stored values
	}
	*(p++) = sw_safe_mode() ? 1 : 0;
	*(p++) = sw_preview_bank() & 0x7F;	// 0x7F when no bank is previewed
	// Since 1.05, for long runs: started by the watchdog, seconds since
	// start (four 7-bit bytes, low first) and the least stack left (three)
	*(p++) = restart_state_by_watchdog() ? 1 : 0;
	uint32_t up = health_uptime_s(), stack = health_stack_free();
	for(uint8_t k=0; k<4; k++){
		*(p++) = (up >> (7 * k)) & 0x7F;
	}
	for(uint8_t k=0; k<3; k++){
		*(p++) = (stack >> (7 * k)) & 0x7F;
	}
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * One sixteenth of the screen buffer, for the configurator's virtual pedal,
 * which shows the display exactly as the pedal draws it. The buffer holds one
 * byte per column for every 8 rows (SSD1306_WIDTH columns x 8 pages); part n
 * is the left (even n) or right (odd n) half of page n/2. The bytes are packed
 * 7 in 8: a byte carrying the high bits of up to 7 bytes, then their low 7 bits.
 */
#define SCREEN_PARTS		((SSD1306_HEIGHT / 8) * 2)
#define SCREEN_PART_BYTES	(SSD1306_WIDTH / 2)

void sysex_get_screen(uint8_t* data_packet_start){
	uint8_t part = data_packet_start[0];
	if(part >= SCREEN_PARTS){
		return;
	}
	const uint8_t *src = ssd1306_GetBuffer() + (part / 2) * SSD1306_WIDTH + (part % 2) * SCREEN_PART_BYTES;

	static uint8_t out[3 + 1 + (SCREEN_PART_BYTES * 8 + 6) / 7 + 1];
	uint8_t *p = out;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_GET_SCREEN;
	*(p++) = part;
	for(uint8_t i=0; i<SCREEN_PART_BYTES; i+=7){
		uint8_t n = (SCREEN_PART_BYTES - i < 7) ? (SCREEN_PART_BYTES - i) : 7;
		uint8_t *high = p++;
		*high = 0;
		for(uint8_t k=0; k<n; k++){
			if(src[i + k] & 0x80) *high |= (uint8_t)(1U << k);
			*(p++) = src[i + k] & 0x7F;
		}
	}
	*(p++) = SYSEX_END;
	sysex_answer(out, p - out);
}

/*
 * Text from the host for the top line of the display: F0 7D 72 place how
 * text... F7. The text is everything between how and the end byte.
 */
void sysex_set_text(uint8_t* data_packet_start, uint8_t text_len){
	uint8_t place = data_packet_start[0];
	uint8_t how = data_packet_start[1];
	if(!display_host_text(place, how, data_packet_start + 2, text_len)){
		return;
	}

	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_SET_TEXT;
	*(p++) = place;
	*(p++) = how;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * A button's label from the host: F0 7D 82 button how label... F7, the label
 * everything between how and the end byte.
 */
void sysex_set_label(uint8_t* data_packet_start, uint8_t text_len){
	uint8_t button = data_packet_start[0];
	uint8_t how = data_packet_start[1];
	if(!display_host_label(button, how, data_packet_start + 2, text_len)){
		return;
	}

	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_SET_LABEL;
	*(p++) = button;
	*(p++) = how;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

void sysex_get_version(void){
	const char *version = FIRMWARE_VERSION;
	uint8_t *p = midi_msg_tx_buffer;

	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_GET_VERSION;
	while(*version && (p - midi_msg_tx_buffer) < (SYSEX_MAX_LENGTH - 1)){
		*(p++) = (uint8_t)(*version++) & 0x7F;
	}
	*(p++) = SYSEX_END;

	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

// Live expression pedal readings, for the calibration tool in the GUI
void sysex_get_pedals(void){
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_GET_PEDALS;
	for(uint8_t i=0; i<2; i++){
		uint16_t raw = expression_get_raw(i);
		*(p++) = (raw >> 7) & 0x7F;
		*(p++) = raw & 0x7F;
		*(p++) = expression_get_midi(i) & 0x7F;
	}
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * Answer first and restart in DFU from the main loop a moment later, so the
 * answer has left before the USB goes away. The check bytes keep a stray
 * message from doing it.
 */
void sysex_enter_dfu(uint8_t* data_packet_start){
	if(data_packet_start[0] != 0x44 || data_packet_start[1] != 0x46){
		return;
	}

	bool possible = dfu_entry_possible();

	midi_msg_tx_buffer[0] = SYSEX_START;
	midi_msg_tx_buffer[1] = MIDI_MANUF_ID;
	midi_msg_tx_buffer[2] = SYSEX_RSP_ENTER_DFU;
	midi_msg_tx_buffer[3] = possible ? 0 : 1;
	midi_msg_tx_buffer[4] = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, 5);

	if(possible){
		dfu_entry_request();
	}
}

/*
 * The power on banner's own text: F0 7D 76 1 text... F7 stores it (an empty
 * one clears it), F0 7D 76 0 F7 only asks. The answer says whether a store
 * was refused and gives the text the pedal now holds.
 */
void sysex_banner(uint8_t* data_packet_start, uint8_t text_len){
	uint8_t refused = 0;
	if(data_packet_start[0] == 1){
		refused = banner_store_set(data_packet_start + 1, text_len) ? 0 : 1;
	}

	const char *text = 0;
	uint8_t len = banner_store_get(&text);
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_BANNER;
	*(p++) = refused;
	for(uint8_t i=0; i<len; i++) *(p++) = (uint8_t)text[i];
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

/*
 * Move an expression pedal from the computer, for tests and the Virtual
 * Pedal: it reads as a real pedal at that position would, filters, curve,
 * switches and all, until given back to its jack.
 */
void sysex_set_pedal(uint8_t* data_packet_start){
	uint8_t pedal = data_packet_start[0];
	uint8_t hold = data_packet_start[1] ? 1 : 0;
	uint16_t position = ((uint16_t)(data_packet_start[2] & 0x7F) << 7) | (data_packet_start[3] & 0x7F);
	expression_set_virtual(pedal, hold, position);
	uint8_t *p = midi_msg_tx_buffer;
	*(p++) = SYSEX_START;
	*(p++) = MIDI_MANUF_ID;
	*(p++) = SYSEX_RSP_SET_PEDAL;
	*(p++) = pedal & 0x7F;
	*(p++) = hold;
	*(p++) = SYSEX_END;
	sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
}

void process_sysex_message(void){
	// Check start and end bytes
	if(sysex_rx_buffer[0] != SYSEX_START ||
			sysex_rx_buffer[sysex_rx_counter -1] != SYSEX_END){
		abort_sysex_message();
		return;
	}

	MIDI_sysex_head_TypeDef *pSysexHead = (MIDI_sysex_head_TypeDef*)sysex_rx_buffer;

	if(pSysexHead->manuf_id != MIDI_MANUF_ID){
		abort_sysex_message();
		return;
	}

	switch(pSysexHead->msg_cmd){
	/*
	 * Exact lengths for the two that write flash: a shorter message would
	 * take the rest of its fields from whatever an earlier one left in the
	 * buffer, and write that.
	 */
	case SYSEX_CMD_ERASE_FLASH:
		// F0 7D 52 42 24 F7
		if(sysex_rx_counter == 6){
			sysex_erase_settings(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_WRITE_FLASH:
		// F0 7D 54 hi lo, 16 bytes as 32 nibbles, F7
		if(sysex_rx_counter == 38){
			sysex_write_flash(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_READ_FLASH:
		// F0 7D 56 hi lo F7 = 6 bytes minimum
		if(sysex_rx_counter >= 6){
			sysex_read_flash(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_SELECT_SLOT:
		// F0 7D 64 slot F7 = 5 bytes
		if(sysex_rx_counter >= 5){
			sysex_select_slot(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_PRESS_BUTTON:
		// F0 7D 66 id down F7 = 6 bytes
		if(sysex_rx_counter >= 6){
			sysex_press_button(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_GET_STATE:
		sysex_get_state();
		break;
	case SYSEX_CMD_GET_SCREEN:
		// F0 7D 70 part F7 = 5 bytes
		if(sysex_rx_counter >= 5){
			sysex_get_screen(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_SET_TEXT:
		// F0 7D 72 place how F7 = 6 bytes, then the text
		if(sysex_rx_counter >= 6){
			sysex_set_text(&(pSysexHead->start_parameters), sysex_rx_counter - 6);
		}
		break;
	case SYSEX_CMD_SET_LABEL:
		// F0 7D 82 button how F7 = 6 bytes, then the label
		if(sysex_rx_counter >= 6){
			sysex_set_label(&(pSysexHead->start_parameters), sysex_rx_counter - 6);
		}
		break;
	case SYSEX_CMD_GET_VERSION:
		sysex_get_version();
		break;
	case SYSEX_CMD_GET_PEDALS:
		sysex_get_pedals();
		break;
	case SYSEX_CMD_RESET:
		reset_pending = true;	// from the main loop, which saves the state first
		break;
	case SYSEX_CMD_ENTER_DFU:
		// F0 7D 74 44 46 F7 = 6 bytes
		if(sysex_rx_counter >= 6){
			sysex_enter_dfu(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_GET_LATENCY:
		// F0 7D 78 clear F7 = 5 bytes
		if(sysex_rx_counter >= 5){
			sysex_get_latency(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_SET_PEDAL:
		// F0 7D 80 pedal hold hi lo F7 = 8 bytes
		if(sysex_rx_counter >= 8){
			sysex_set_pedal(&(pSysexHead->start_parameters));
		}
		break;
	case SYSEX_CMD_SELF_TEST:
		// F0 7D 84 on lo hi F7 = 7 bytes
		if(sysex_rx_counter >= 7){
			const uint8_t *in = &(pSysexHead->start_parameters);
			uint8_t *p = midi_msg_tx_buffer;
			*(p++) = SYSEX_START;
			*(p++) = MIDI_MANUF_ID;
			*(p++) = SYSEX_RSP_SELF_TEST;
			p += sw_self_test(in[0], (uint16_t)(in[1] | (in[2] << 7)), p);
			*(p++) = SYSEX_END;
			sysex_answer(midi_msg_tx_buffer, p - midi_msg_tx_buffer);
		}
		break;
	case SYSEX_CMD_BANNER:
		// F0 7D 76 write F7 = 5 bytes, then the text
		if(sysex_rx_counter >= 5){
			sysex_banner(&(pSysexHead->start_parameters), sysex_rx_counter - 5);
		}
		break;
	default:
		break;
	}

	sysex_rx_counter = 0;
}

/*
 * Number of MIDI bytes carried by a USB MIDI event, indexed by its Code
 * Index Number. Every event is 4 bytes on the wire (CIN/cable + up to 3
 * MIDI bytes, zero padded); this table says how many of those 3 are valid.
 */
static const uint8_t cin_data_length[16] = {
	0, 0, // 0x0, 0x1: reserved / cable events
	2,    // 0x2: two byte system common
	3,    // 0x3: three byte system common
	3,    // 0x4: SysEx starts or continues
	1,    // 0x5: single byte system common or SysEx end with one byte
	2,    // 0x6: SysEx end with two bytes
	3,    // 0x7: SysEx end with three bytes
	3, 3, 3, 3, // 0x8-0xB: note off, note on, poly pressure, control change
	2, 2, // 0xC, 0xD: program change, channel pressure
	3,    // 0xE: pitch bend
	1     // 0xF: single byte (realtime)
};

// Set while a SysEx from another manufacturer is passing through, so the
// remaining chunks are forwarded to DIN instead of accumulated.
static uint8_t sysex_foreign = 0;
// Set alongside sysex_foreign when the message must be dropped, not forwarded
// (our own SysEx that overflowed the receive buffer).
static uint8_t sysex_discard = 0;

/*
 * With three ports a SysEx can be coming in on cable 0 and on cable 2 at the
 * same time: the one not being added to waits here, swapped in when its cable
 * speaks again.
 */
static struct {
	uint8_t buffer[SYSEX_MAX_LENGTH];
	uint8_t counter, foreign, discard;
} sysex_other;
static uint8_t sysex_cable = 0;

static void swap8(uint8_t *a, uint8_t *b){
	uint8_t t = *a; *a = *b; *b = t;
}

static void sysex_use_cable(uint8_t cable){
	if(cable == sysex_cable) return;
	for(uint8_t i = 0; i < SYSEX_MAX_LENGTH; i++) swap8(&sysex_rx_buffer[i], &sysex_other.buffer[i]);
	swap8(&sysex_rx_counter, &sysex_other.counter);
	swap8(&sysex_foreign, &sysex_other.foreign);
	swap8(&sysex_discard, &sysex_other.discard);
	sysex_cable = cable;
}

static inline uint8_t usb_thru_enabled(void){
	return midiCmd_thru_on();	// a Setting command can change it live
}

/*
 * Bytes forwarded to DIN are collected per USB packet and handed to the
 * serial driver in one go. A 64 byte packet carries at most 16 events x 3
 * bytes.
 */
static uint8_t thru_buf[48];
static uint8_t thru_len = 0;

static void thru_flush(void){
	if(thru_len){
		midiCmd_send_thru(thru_buf, thru_len);
		thru_len = 0;
	}
}

// What the MIDI map makes goes out whether the thru is on or not, and can be
// more than a packet brought in
static void thru_add(const uint8_t *data, uint8_t len){
	if(thru_len + len > sizeof(thru_buf)) thru_flush();
	memcpy(thru_buf + thru_len, data, len);
	thru_len += len;
}

static void thru_push(const uint8_t *data, uint8_t len){
	if(usb_thru_enabled()) thru_add(data, len);
}

/*
 * Thru Channel and Transpose (1.54): a channel message the thru passes on goes
 * out on the channel a Setting chose, its note moved by the transposition. A
 * note played is remembered by the note coming in, so its Note Off, and its
 * key pressure, go to the note and channel its Note On went to, whatever the
 * Settings did in between. A note moved past 0-127 is not sent.
 */
static uint8_t thru_note[128];	// the note sent + 1, 0 none
static uint8_t thru_chan[128];	// channel in << 4 | channel out

static void thru_remapped(const uint8_t *data, uint8_t len){
	if(!usb_thru_enabled()) return;
	uint8_t m[3];
	memcpy(m, data, len);
	uint8_t kind = m[0] & 0xF0, in = m[0] & 0x0F;
	uint8_t out = midiCmd_thru_channel() ? midiCmd_thru_channel() - 1 : in;
	m[0] = kind | out;
	if(kind <= 0xA0){	// Note Off, Note On, key pressure
		uint8_t n = m[1] & 0x7F;
		bool on = (kind == 0x90 && m[2]);
		bool held = thru_note[n] && (thru_chan[n] >> 4) == in;
		if(held && !on){
			m[0] = kind | (thru_chan[n] & 0x0F);
			m[1] = thru_note[n] - 1;
			if(kind != 0xA0) thru_note[n] = 0;
		} else {
			int16_t t = n + midiCmd_transpose();
			if(t < 0 || t > 127) return;
			m[1] = (uint8_t)t;
			if(on){
				thru_note[n] = m[1] + 1;
				thru_chan[n] = (uint8_t)(in << 4) | out;
			}
		}
	}
	thru_add(m, len);
}

// A channel message: through the MIDI map, then on through the thru unless an
// entry took it
static void thru_channel(const uint8_t *data, uint8_t len){
	if(!midi_map_message(data, thru_add)) thru_remapped(data, len);
}

/*
 * Optionally let an incoming Program Change or Control Change select a bank,
 * or a song by its place in the setlist, so a DAW or another pedal can drive
 * this one. The bank switch itself is
 * deferred to the main loop; this runs in the USB interrupt.
 */
static void handle_bank_change_message(uint8_t cin, const uint8_t *data){
	uint8_t mode = pGlobalSettings[GLOBAL_SETTINGS_BANK_CHANGE_MODE];
	bool song = (mode == BANK_CHANGE_SONG_PC || mode == BANK_CHANGE_SONG_CC);
	bool by_pc = (mode == BANK_CHANGE_PC || mode == BANK_CHANGE_SONG_PC);
	if(!by_pc && mode != BANK_CHANGE_CC && mode != BANK_CHANGE_SONG_CC) return;

	uint8_t want_channel = pGlobalSettings[GLOBAL_SETTINGS_BANK_CHANGE_CHANNEL];
	uint8_t channel = (data[0] & 0x0F) + 1;
	if(want_channel >= 1 && want_channel <= 16 && channel != want_channel) return;

	uint8_t n;
	if(by_pc && cin == CIN_PROGRAM_CHANGE){
		n = data[1] & 0x7F;
	} else if(!by_pc && cin == CIN_CONTROL_CHANGE
			&& (data[1] & 0x7F) == (pGlobalSettings[GLOBAL_SETTINGS_BANK_CHANGE_CC] & 0x7F)){
		n = data[2] & 0x7F;
	} else {
		return;
	}
	// Song_PC / Song_CC: the n-th song of the setlist, wherever it was moved
	if(song) sw_request_song(n);
	else sw_request_bank(n);
}

/*
 * Remote press: a CC or a note in the range set by Remote_First presses one of
 * the ten switches, 1 2 3 4 A B C D, Bank Down, Bank Up, through the virtual
 * pedal, so the host drives the pedal's own logic, LEDs and display. A CC of
 * 64 or more, or a Note On, holds the switch down; a CC below 64, a Note Off
 * or a Note On with velocity 0 lets it go. A message used this way goes no
 * further: not to the DIN output, not to LED_Feedback nor bank selection.
 */
static bool handle_remote_message(uint8_t cin, const uint8_t *data){
	uint8_t mode = pGlobalSettings[GLOBAL_SETTINGS_REMOTE_MODE];
	bool down;
	if(mode == REMOTE_CC && cin == CIN_CONTROL_CHANGE){
		down = (data[2] & 0x7F) >= 64;
	} else if(mode == REMOTE_NOTE && cin == CIN_NOTE_ON){
		down = (data[2] & 0x7F) > 0;
	} else if(mode == REMOTE_NOTE && cin == CIN_NOTE_OFF){
		down = false;
	} else {
		return false;
	}

	uint8_t want_channel = pGlobalSettings[GLOBAL_SETTINGS_REMOTE_CHANNEL];
	uint8_t channel = (data[0] & 0x0F) + 1;
	if(want_channel >= 1 && want_channel <= 16 && channel != want_channel) return false;

	uint8_t first = pGlobalSettings[GLOBAL_SETTINGS_REMOTE_FIRST] & 0x7F;
	uint8_t number = data[1] & 0x7F;
	if(number < first || number - first >= SW_VIRTUAL_COUNT) return false;

	sw_virtual_press(number - first, down);
	return true;
}

static void handle_sysex_event(uint8_t cin, const uint8_t *data, uint8_t len){
	uint8_t is_end = (cin != CIN_SYSEX_STARTS_OR_CONTINUES);

	// A new F0: the message before it never ended, and is dropped
	if(len && data[0] == SYSEX_START && (sysex_rx_counter || sysex_foreign)){
		abort_sysex_message();
		sysex_foreign = 0;
		sysex_discard = 0;
	}

	if(sysex_rx_counter == 0 && !sysex_foreign){
		// First chunk of a new message: F0 <manufacturer> ...
		// Anything not addressed to us is forwarded (if enabled) or dropped.
		if(len < 2 || data[0] != SYSEX_START || data[1] != MIDI_MANUF_ID){
			sysex_foreign = !is_end;
			if(len && data[0] == SYSEX_START) display_midi_in(data, 1);	// not one of ours
			kemper_sysex_chunk(data, len, is_end);	// the amp reporting itself
			gt1000_sysex_chunk(data, len, is_end);
			thru_push(data, len);
			return;
		}
	}

	if(sysex_foreign){
		if(!sysex_discard){
			kemper_sysex_chunk(data, len, is_end);
			gt1000_sysex_chunk(data, len, is_end);
			thru_push(data, len);
		}
		if(is_end){
			sysex_foreign = 0;
			sysex_discard = 0;
		}
		return;
	}

	// Our own message: accumulate, guarding the buffer
	if(sysex_rx_counter + len > SYSEX_MAX_LENGTH){
		abort_sysex_message();
		// Swallow the rest of this message without forwarding it
		sysex_foreign = !is_end;
		sysex_discard = !is_end;
		return;
	}
	memcpy(sysex_rx_buffer + sysex_rx_counter, data, len);
	sysex_rx_counter += len;

	if(is_end){
		reply_cable = (uint8_t)(sysex_cable << 4);
		process_sysex_message();
	}
}

uint16_t MIDI_DataRx(uint8_t *msg, uint16_t length)
{
	// Walk the packet one 4 byte USB MIDI event at a time
	for(uint16_t i = 0; i + 4 <= length; i += 4){
		uint8_t cin = msg[i] & 0x0F;
		const uint8_t *data = msg + i + 1;
		uint8_t len = cin_data_length[cin];

		if(usb_ports == 3){
			uint8_t cable = msg[i] >> 4;
			if(cable == 1){
				// The DIN port: straight out, whatever it is
				if(len) thru_add(data, len);
				continue;
			}
			if(cable > 2) continue;
			sysex_use_cable(cable);
		}
		// What the display's MIDI monitor shows; a SysEx once, as it starts
		if(len && data[0] != SYSEX_START && data[0] != SYSEX_END) display_midi_in(data, len);

		switch(cin){
		case CIN_SYSEX_STARTS_OR_CONTINUES:
		case CIN_SYSEX_ENDS_WITH_FOLLOWING_TWO_BYTES:
		case CIN_SYSEX_ENDS_WITH_FOLLOWING_THREE_BYTES:
			handle_sysex_event(cin, data, len);
			break;

		case CIN_SYSEX_ENDS_WITH_FOLLOWING_SINGLE_BYTE:
			// Also used for single byte system common (e.g. F6 tune request)
			if(sysex_rx_counter != 0 || sysex_foreign || data[0] == SYSEX_END){
				handle_sysex_event(cin, data, len);
			} else {
				thru_push(data, len);
			}
			break;

		case CIN_SINGLE_BYTE:
			// Measure the host's clock when following it (Clock_Follow)
			if(data[0] == 0xF8){
				tempo_external_clock();
			} else if(data[0] == 0xFA || data[0] == 0xFB || data[0] == 0xFC){
				tempo_external_transport(data[0]);
			}
			// Realtime messages. Clock/Start/Continue/Stop pass when enabled,
			// after what came before them in the packet: a Song Position or a
			// Song Select reaches the device before the Continue or Start
			if(pGlobalSettings[GLOBAL_SETTINGS_REALTIME_PASS] == 1){	// erased flash is off
				uint8_t b = data[0];
				if(b == 0xF8 || b == 0xFA || b == 0xFB || b == 0xFC){
					thru_flush();
					midiCmd_send_thru(&b, 1);
				}
			}
			break;

		case CIN_PROGRAM_CHANGE:
		case CIN_CONTROL_CHANGE:
			if(handle_remote_message(cin, data)) break;
			// May select a bank before being forwarded to the DIN output
			handle_bank_change_message(cin, data);
			if(cin == CIN_CONTROL_CHANGE){
				sw_feedback_message(data);
			} else {
				sw_note_program(data[0], data[1]);	// next / previous preset follow the host
			}
			thru_channel(data, len);
			break;

		case CIN_NOTE_OFF:
		case CIN_NOTE_ON:
			if(handle_remote_message(cin, data)) break;
			// May set the LED of a toggle button that sends this note
			sw_feedback_message(data);
			thru_channel(data, len);
			break;

		case CIN_THREE_BYTE_SYSTEM_COMMON:
			// Song Position: where the host's Continue picks up, for its bars
			if(data[0] == 0xF2) tempo_external_position((uint16_t)(data[1] | (data[2] << 7)));
			thru_push(data, len);
			break;

		case CIN_CHANNEL_PRESSURE:
		case CIN_PITCHBEND_CHANGE:
			thru_channel(data, len);
			break;

		case CIN_TWO_BYTE_SYSTEM_COMMON:
			thru_push(data, len);
			break;

		case CIN_POLY_KEYPRESS:
			thru_remapped(data, len);
			break;

		default:
			// Reserved CINs or padding
			break;
		}
	}

	thru_flush();
	return 0;
}

uint16_t MIDI_DataTx(uint8_t *msg, uint16_t length)
{
  latency_sent();
  uint32_t primask = __get_PRIMASK();
  __disable_irq();
  USBD_MIDI_SendPacket(msg, length);
  if(usb_ports == 3){
	  // The same again on cable 2, a packet at a time
	  uint8_t copy[64];		// a full speed packet
	  for(uint16_t i = 0; i < length; i += sizeof(copy)){
		  uint16_t n = (length - i < sizeof(copy)) ? (length - i) : sizeof(copy);
		  memcpy(copy, msg + i, n);
		  for(uint16_t k = 0; k < n; k += 4) copy[k] = (copy[k] & 0x0F) | 0x20;
		  USBD_MIDI_SendPacket(copy, (uint8_t)n);
	  }
  }
  __set_PRIMASK(primask);
  return USBD_OK;
}
