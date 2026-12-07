/*
 * midi_cmds.h
 *
 *  Created on: Jul 6, 2021
 *      Author: D Harvie
 */

#ifndef INC_MIDI_CMDS_H_
#define INC_MIDI_CMDS_H_

#include <stdint.h>
#include <stdbool.h>

#define ERROR_BUFFERS_FULL (-1)

//void sendMidiCC(uint8_t channel, uint8_t controller_number, uint8_t controller_value);

int8_t midiCmd_send_pc_command_from_rom(uint8_t *pRom);
int8_t midiCmd_send_cc_command_from_rom(uint8_t *pRom, uint8_t on_off);
int8_t midiCmd_send_cc(uint8_t channel, uint8_t cc_number, uint8_t value);
int8_t midiCmd_send_cc14(uint8_t channel, uint8_t cc_number, uint16_t value);
int8_t midiCmd_send_pb(uint8_t channel, uint16_t value);
int8_t midiCmd_send_param(uint8_t channel, const uint8_t *param, uint8_t value);	// NRPN / RPN, see CMD_PARAM_MODE
int8_t midiCmd_send_pressure(uint8_t channel, uint8_t value);
int8_t midiCmd_send_note_command_from_rom(uint8_t *pRom, uint8_t on_off);
int8_t midiCmd_send_pb_command_from_rom(uint8_t *pRom, uint8_t on_off);
int8_t midiCmd_send_realtime(uint8_t b, uint8_t off);	// Start 0xFA or Stop 0xFC
int8_t midiCmd_send_clock_command(uint8_t off);	// off: CHAN_NO_USB | CHAN_NO_DIN
int8_t midiCmd_send_song_select(uint8_t song);
int8_t midiCmd_send_song_position(uint16_t beats);
int8_t midiCmd_send_mmc(uint8_t command, uint16_t seconds);
int8_t midiCmd_send_panic(void);
void midiCmd_send_byte_serial(uint8_t byteMessage);
void midiCmd_send_bytes_serial(const uint8_t *data, uint8_t len);	// DIN only, whatever the outputs
void midiCmd_send_thru(const uint8_t *data, uint8_t len);	// from USB on to DIN, in order
void midiCmd_din_task(void);	// lets go of a SysEx passing through left open
void midiCmd_send_sysex(uint8_t *msg, uint8_t len);	// F0 to F7, to the outputs that are on

void midiCmd_force_channel(uint8_t channel);	// 1-16 while a Chan command sends, 0 to stop forcing
uint8_t midiCmd_forced_channel(void);	// the channel being forced, 0 for none
void midiCmd_limit_outputs(uint8_t off);	// CHAN_NO_USB | CHAN_NO_DIN while a Chan command sends, 0 after
uint8_t midiCmd_outputs_off(void);	// the outputs a Chan command turned off
bool midiCmd_thru_on(void);	// USB to DIN thru, as configured or as a Setting command left it
uint8_t midiCmd_setting(uint8_t which, uint8_t value);	// SETTING_USB_THRU, _DIN_OUT or _USB_OUT: 1 if on after; _THRU_CHANNEL: the channel, 0 as it comes; _TRANSPOSE(_BY): 0
uint8_t midiCmd_thru_channel(void);	// 1-16, the thru's channel from a Setting, 0 as it comes
int8_t midiCmd_transpose(void);	// semitones the thru moves its notes
uint8_t midiCmd_channel(uint8_t stored);	// the channel a command really goes out on
uint8_t midiCmd_cc_sent(uint8_t channel, uint8_t cc);	// the last value sent on CC cc, channel 0-15; 0xFF none yet
uint8_t midiCmd_get_cmd_toggle(uint8_t *pRom);
uint32_t midiCmd_get_delay(uint8_t *pRom);

#endif /* INC_MIDI_CMDS_H_ */
