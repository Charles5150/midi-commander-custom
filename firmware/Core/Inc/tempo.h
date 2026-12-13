/*
 * tempo.h
 *
 * Tap tempo and MIDI clock generation.
 *
 * A Tap command records the time of each press; the tempo is the average of
 * the last few intervals. When the clock is running, 24 MIDI clock bytes per
 * quarter note are emitted to both USB and the DIN output, or only one of them
 * (Clock_Output), only in the banks it is on in (Clock_Off_Banks), and with a
 * burst (Clock_Burst) only for so many beats after a Start or a tempo set.
 * The beat, for the LEDs, the LFOs and the grid, goes on all the same.
 *
 * The clock is generated from the SysTick handler with fractional
 * accumulation, so the average tempo is exact even though the tick is 1 ms:
 * a tick is emitted whenever the accumulated time passes the interval, and
 * the remainder carries over. Jitter is therefore under a millisecond and
 * does not drift.
 */

#ifndef INC_TEMPO_H_
#define INC_TEMPO_H_

#include <stdint.h>
#include <stdbool.h>

#define TEMPO_BPM_MIN	(30)
#define TEMPO_BPM_MAX	(300)

void tempo_init(void);

// Register a tap. Returns the tempo in BPM known after this tap, or 0 if
// there is not enough information yet.
uint16_t tempo_tap(void);

void tempo_set_bpm(uint16_t bpm);
uint16_t tempo_get_bpm(void);

// Clock transport. Starting sends MIDI Start, stopping sends MIDI Stop.
void tempo_clock_start(void);
void tempo_clock_stop(void);
void tempo_clock_toggle(void);
bool tempo_clock_running(void);
// The pedal's clock running, or a clock from the host in the last half second
bool tempo_keeping_time(void);

// Called from SysTick every millisecond.
void tempo_tick_1ms(void);

// Called from the main loop: emits the clock bytes the tick asked for.
void tempo_task(void);

/*
 * True during the short flash at the start of each beat, for the tap LED.
 * The beat is the host's while its clock is followed, the pedal's clock while
 * it runs, and otherwise the tempo running freely from the last tap.
 */
bool tempo_beat_flash(void);

// The same beat, for the LFOs: how many beats so far (from any start, it only
// counts up) and how long ago the last one was.
void tempo_beat_now(uint32_t *beat, uint32_t *ms_since);

/*
 * A Wait on the grid: the beat that begins the next stretch of `beats` beats,
 * counted from the first beat of the bar (see tempo.c), and whether it is the
 * host's beat. Returns 0 when the press is on such a beat already, a moment
 * late at most, or else how long to wait before giving up on the beat, should
 * the clock stall: a beat more than it ought to take. A count-in never goes
 * at once: it waits for the first such beat a whole stretch away at least.
 */
uint32_t tempo_grid_wait(uint8_t beats, uint32_t *target, bool *ext, bool count);

/*
 * Where the running clock is, in bars of `per_bar` beats counted from its
 * Start: the pedal's clock, or the host's between its Start or Continue and
 * its Stop. False with no clock running, or before its first beat.
 */
bool tempo_bar_beat(uint8_t per_bar, uint32_t *bar, uint8_t *beat);

// The same, in clocks (24ths of a beat) from the first beat of the run
bool tempo_song_clock(uint32_t *clocks);

/*
 * Following an external clock (Clock_Follow). The USB receive path reports
 * every clock byte and Start/Continue; the tempo is measured over two beats.
 * While that clock keeps arriving the pedal adopts its tempo and does not
 * emit a clock of its own on top of it. If it stops, the internal clock, if
 * running, carries on at the adopted tempo.
 */
void tempo_external_clock(void);			// interrupt context, 0xF8
void tempo_external_transport(uint8_t b);	// interrupt context, 0xFA / 0xFB / 0xFC
void tempo_external_position(uint16_t sixteenths);	// interrupt context, 0xF2
bool tempo_external_present(void);

/*
 * Tap out: a device's tap CC sent on the beat, or every `div` clocks (24ths
 * of a beat, 0 for a beat), `count` times after it starts and after every
 * change of tempo, or all the time with count 0. Started again for the same
 * CC it starts over; stopped by a bank change.
 */
void tempo_tapout_start(uint8_t channel, uint8_t cc, uint8_t value, uint8_t count, uint8_t div);
void tempo_tapout_stop(uint8_t channel, uint8_t cc);
void tempo_tapout_stop_all(void);

// True once each time the display should show a changed external tempo, or
// one tempo_show asked for (an expression pedal moving it).
void tempo_show(void);
bool tempo_take_display_update(void);

#endif /* INC_TEMPO_H_ */
