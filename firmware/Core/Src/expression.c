/*
 * expression.c
 *
 * Expression pedal sampling and MIDI forwarding.
 *
 * Each pedal is read through ADC1 with the pin switched to pull-down between
 * readings (prevents crosstalk and charge-up between the two inputs), passed
 * through an adaptive EMA filter and a small hysteresis, then mapped to a
 * 7-bit CC through the per-pedal calibration stored in the configuration:
 *
 *   min/max ADC   calibrated end points (heel / toe)
 *   middle points the readings at a quarter, half and three quarters of the
 *                 travel (1.41), for a pedal that does not rise evenly: the
 *                 travel is read in a straight line from one to the next
 *   curve         0 linear, 1 log (fast at the start), 2 exp (slow at the start)
 *   invert        swap heel and toe
 *   channel       0 = global MIDI channel, 1-16 = fixed channel
 *   out min/max   the values sent at the heel and at the toe
 *
 * The CC numbers come from the global settings (Exp1_CC / Exp2_CC). A bank can
 * give a pedal another CC, channel and output range, or silence it (see
 * pedal_target), and an Exp command on a button can change it again until the
 * next bank change (see expression_set_target).
 *
 * Instead of its own 7-bit CC a pedal can send Pitch Bend, or a 14-bit CC pair
 * (MSB on its CC, LSB on CC + 32), for finer steps than 0-127 (see
 * send_kind). A pedal sent to another CC by its bank or an Exp command sends
 * that CC: 14-bit when the pedal is set to 14-bit CC and the CC has an LSB
 * partner, 7-bit otherwise.
 *
 * A pedal can also act as a switch: crossing up through the toe threshold, or
 * back down through the heel threshold, taps a button of the current bank. Each
 * direction re-arms only once the pedal has moved back out of the threshold by
 * a margin, so resting on the edge does not retrigger.
 *
 * And it can send up to three more CCs at the same time, each with its own
 * range, which can run the other way: delay mix up while the reverb goes down
 * (see expression_add_cc). They follow the pedal's curve with 7 bits, whatever
 * its Output, and keep going when the pedal's own target is silenced.
 *
 * Optionally it sends where it is as a bank is entered, after the bank's enter
 * commands, instead of waiting for the next movement: a preset change on the
 * amp then takes the volume from the pedal, not from the preset. See
 * process_pedal.
 *
 * Or no MIDI at all: a pedal on Speed sets how fast every LFO and sequence
 * goes, heel slowest and toe fastest through the note divisions, the output
 * range narrowing them (see speed_index). Its own Output, a bank or an Exp
 * command can put it there.
 *
 * And a pedal can switch a wah on and off by itself (auto-engage): leaving the
 * heel switches its button on, resting at the heel for a moment switches it
 * off. See auto_engage.
 *
 * Or scroll, for lyrics, a score or a teleprompter: a mouse wheel, or the
 * arrow keys, going as fast as the pedal is pressed. See scroll.
 *
 * The display can show where a pedal is while it moves, the value it sends
 * as a number or a bar in the info line, for a moment (1.29).
 *
 * Or the jack holds no pedal at all but a small box of switches, each putting
 * the jack at its own level, and each level holds down a switch of the pedal.
 * See switch_box.
 *
 * Or its travel is cut into 2 to 8 zones, and entering one taps a switch: a
 * delay time, a harmony or a scene picked with the foot (1.31). See zones.
 *
 * When a bank, an Exp command or a button leaves a CC at a value the pedal
 * does not stand at, the pedal can pick it up from there instead of jumping
 * to where the foot is. See takeover.
 */

#include "expression.h"

#include <stdbool.h>
#include "display.h"
#include "flash_midi_settings.h"
#include "midi_cmds.h"
#include "midi_defines.h"
#include "main.h"
#include "switch_router.h"
#include "sleep.h"
#include "usbd_hid_custom.h"
#include "tempo.h"
#include <stdio.h>

// --- Configuration ---
#define ENABLE_EXP_PEDAL_1     (1U)
#define ENABLE_EXP_PEDAL_2     (1U)

// Adaptive filter: strong smoothing when still, fast response when moving
#define EXP_ADAPTIVE_MIN_ALPHA (5U)   // 0-100
#define EXP_ADAPTIVE_MAX_ALPHA (90U)  // 0-100
#define EXP_FAST_MOVE_THRESHOLD (50U) // ADC counts

#define EXP_HYSTERESIS         (16U)  // ADC counts
// Finer steps need a smaller dead band; the averaging and the EMA keep a pedal
// at rest quiet with it
#define EXP_HYSTERESIS_FINE    (4U)
// How long a pin is left analog before it is sampled: what the busy wait
// before 0.64 came to, so the pedals read as they always have
#define EXP_SETTLE_MS          (12U)

// Defaults used when the calibration table is blank or invalid
#define EXP_DEFAULT_MIN        (80U)
#define EXP_DEFAULT_MAX        (3900U)
// --- End Configuration ---

#define EXP_PEDAL_COUNT        (2U)
/*
 * The filter keeps fractions of a count, and rounds. In whole counts its
 * division always rounded down, and a pedal moved slowly towards the toe
 * settled up to 19 counts short of it: half a step on most pedals, but several where middle
 * points make a short stretch of readings cover a quarter of the travel.
 */
#define EMA_SHIFT              (6U)
#define EMA_ONE                (1U << EMA_SHIFT)
#define ADC_FULL_SCALE         (4095U)

extern uint8_t f_sys_config_complete;

static const uint32_t kExpChannels[EXP_PEDAL_COUNT] = {ADC_CHANNEL_7, ADC_CHANNEL_8};
static const uint8_t kEnabled[EXP_PEDAL_COUNT] = {ENABLE_EXP_PEDAL_1, ENABLE_EXP_PEDAL_2};

#define SWITCH_MARGIN     (8U)    // 7-bit units the pedal must back off to re-arm
/*
 * How far the pedal must move, in 7-bit units, before it counts as somebody
 * playing rather than ADC noise. A connected pedal sitting still was measured
 * drifting one unit either side of its resting value, several times a minute,
 * which was enough to hold off idle sleep for ever. The CC itself is still
 * sent on every change; only the activity marker is filtered.
 */
#define EXP_ACTIVITY_MOVE (4U)
#define TOE_DEFAULT       (120U)
#define HEEL_DEFAULT      (7U)
#define NO_BUTTON         (0xFFU)
#define AUTO_OFF_DEFAULT_MS (500U)
#define AUTO_OFF_UNIT_MS    (10U)   // byte 14 counts in these

typedef struct {
  uint16_t min_adc;
  uint16_t max_adc;
  uint16_t mid[EXP_POINTS]; // middle points, rising between the two; mid[0] 0 when none
  uint8_t curve;
  uint8_t invert;
  uint8_t channel;      // 0 = global
  uint8_t cc_number;
  uint8_t toe_button;   // NO_BUTTON when unused
  uint8_t heel_button;
  uint8_t toe_level;
  uint8_t heel_level;
  uint8_t out_min;      // value sent at the heel
  uint8_t out_max;      // value sent at the toe
  uint8_t auto_button;  // auto-engage button, NO_BUTTON when unused
  uint16_t auto_off_ms; // rest at the heel before switching it off
  uint8_t out_mode;     // EXP_OUT_CC ... EXP_OUT_SWITCHES or EXP_OUT_SYSEX
  uint8_t sysex;        // EXP_OUT_SYSEX: the stored string it sends
  uint8_t box[EXP_BOX_SWITCHES]; // EXP_OUT_SWITCHES: the switch each level holds down, NO_BUTTON for none
  uint8_t zones;        // EXP_OUT_ZONES: how many, 2-8
  uint8_t zone[EXP_ZONES_MAX]; // and the switch entering each taps, NO_BUTTON for none
} exp_cal_t;

// What a pedal sends at the moment
typedef enum { SEND_CC7, SEND_CC14, SEND_PB, SEND_SPEED, SEND_SCROLL, SEND_SYSEX, SEND_TEMPO } send_kind_t;

typedef struct {
  exp_cal_t cal;
  uint8_t last_sent_midi;    // 7-bit view of the last value sent, 0xFF before the first
  uint16_t last_sent_value;  // the last value sent, in the resolution of target_kind
  uint8_t activity_ref;      // value the last real movement settled on
  bool activity_ref_set;
  uint32_t last_stable_adc;
  uint32_t ema_adc_value;    // in 1/EMA_ONE of a count, see process_pedal
  bool initialised;
  bool toe_armed;       // false while sitting past the threshold
  bool heel_armed;
  bool switches_primed; // toe/heel armed from a real reading yet
  uint8_t target_cc;      // CC in use (EXP_TARGET_OFF when silent), 0xFF before the first reading
  uint8_t target_channel;
  uint8_t target_min;
  uint8_t target_max;
  uint8_t target_kind;   // send_kind_t
  bool auto_primed;      // auto-engage has seen a first reading
  bool auto_at_heel;     // at or below the heel level
  bool auto_off_done;    // this rest at the heel has been dealt with
  uint32_t auto_heel_tick; // when the pedal came to rest at the heel
  uint8_t bank;          // home bank at the last reading, 0xFF before the first
  uint32_t scroll_acc;   // way scrolled since the last step, see scroll
  uint32_t scroll_tick;
  uint8_t box_down;      // switch box: the level held down, 0 for none
  uint8_t box_seen;      // the level of the last reading
  bool pickup;           // taking a value over, see takeover
  uint16_t pickup_value; // the value it takes over, in the resolution of target_kind
  uint16_t pickup_from;  // the pedal's own value when it started
  uint8_t zone;          // zones: the zone it is in, 0xFF before the first reading
  uint8_t zone_seen;     // the zone of the last reading
  bool zone_again;       // a bank was entered: tap the zone's switch again
} exp_pedal_t;

static exp_pedal_t pedals[EXP_PEDAL_COUNT];

// Safe mode: the first reading after boot is taken as already sent
static bool quiet_start[EXP_PEDAL_COUNT];

// Set by Exp commands: a CC (or EXP_TARGET_OFF) and channel that win over the
// bank's. Kept by expression_init, which runs at boot after the saved button
// states have set them.
typedef struct {
  bool active;
  uint8_t cc;
  uint8_t channel;      // 1-16, 0 = keep the pedal's own
  const uint8_t *label;
} exp_override_t;

static exp_override_t overrides[EXP_PEDAL_COUNT];

// The CCs Exp commands in Add mode give a pedal on top of its own
typedef struct {
  bool used;
  uint8_t cc;
  uint8_t channel;      // 0-15
  uint8_t heel;         // value at the heel
  uint8_t toe;          // and at the toe
  uint8_t last;         // last value sent, 0xFF: not yet, take the next as sent
} exp_extra_t;

static exp_extra_t extras[EXP_PEDAL_COUNT][EXP_EXTRA_CCS];
// Pedals held by SET_PEDAL, at a position 0-16383 through their travel
static volatile bool virtual_held[EXP_PEDAL_COUNT];
static volatile uint16_t virtual_pos[EXP_PEDAL_COUNT];
// The pedal setting the speed of the LFOs and sequences, EXP_PEDAL_COUNT for none
/*
 * Loops (1.55): a reading of the pedal for every clock of the stretch, taken
 * from the beat after the Exp command, then given back in place of the
 * pedal's own, the clock it is at round the stretch, so the loop keeps time
 * as the tempo changes. Everything after the reading goes on as if the foot
 * moved: the curve, the target, the added CCs, the switches.
 */
typedef struct {
  uint32_t start;	// the beat it begins on
  uint16_t len;		// clocks long, 0 for none
  uint16_t rec;		// clocks recorded so far, len once it plays
  uint16_t adc[EXP_LOOP_MAX];
} exp_loop_t;
static exp_loop_t loops[EXP_PEDAL_COUNT];
static uint32_t speed_pedal = EXP_PEDAL_COUNT;
// The pedal whose pin is settling, and since when; EXP_PEDAL_COUNT for none
static uint32_t settling = EXP_PEDAL_COUNT;
static uint32_t settle_tick = 0U;

// --- Pin handling -----------------------------------------------------------
// PA7 (EXP1) -> ADC12_IN7, PB0 (EXP2) -> ADC12_IN8
static void set_pin_analog(uint32_t channel) {
    if (channel == ADC_CHANNEL_7) {
        GPIOA->CRL &= ~(0xF << 28);         // PA7: MODE=00 CNF=00 (analog)
    } else if (channel == ADC_CHANNEL_8) {
        GPIOB->CRL &= ~(0xF << 0);          // PB0
    }
}

static void set_pin_pulldown(uint32_t channel) {
    if (channel == ADC_CHANNEL_7) {
        GPIOA->CRL &= ~(0xF << 28);
        GPIOA->CRL |=  (0x8 << 28);         // Input with pull-up/down
        GPIOA->BRR = GPIO_PIN_7;            // ODR=0 -> pull down, atomic against TIM2
    } else if (channel == ADC_CHANNEL_8) {
        GPIOB->CRL &= ~(0xF << 0);
        GPIOB->CRL |=  (0x8 << 0);
        GPIOB->BRR = GPIO_PIN_0;
    }
}

/*
 * A reading is taken in two steps, so nothing waits for it. The pin, held
 * down between readings so an empty jack reads as zero, goes analog first,
 * and the samples are taken EXP_SETTLE_MS later, when it has recovered. The
 * main loop runs meanwhile: the wait used to be a busy loop, 11.7 ms per
 * pedal on every pass, and every press waited behind it.
 */
static void begin_adc_channel(uint32_t channel)
{
  set_pin_analog(channel);
}

static uint32_t read_adc_channel(uint32_t channel)
{
  uint32_t value;
  adc_sample(channel, &value);	// the first after the switch is thrown away

  uint32_t accumulator = 0;
  for (uint32_t i = 0; i < 16; i++) {
      if (adc_sample(channel, &value)) {
          accumulator += value;
      }
  }
  adc_stop();

  set_pin_pulldown(channel);
  return accumulator / 16;
}

// --- Calibration ------------------------------------------------------------
static void load_calibration(uint32_t i)
{
  exp_cal_t *c = &pedals[i].cal;
  const uint8_t *p = pExpSettings + i * EXP_SETTINGS_STRIDE;

  uint16_t min_adc = p[0] | (p[1] << 8);
  uint16_t max_adc = p[2] | (p[3] << 8);
  if (min_adc > ADC_FULL_SCALE || max_adc > ADC_FULL_SCALE || min_adc + 100 > max_adc) {
      min_adc = EXP_DEFAULT_MIN;   // blank flash or nonsense: use defaults
      max_adc = EXP_DEFAULT_MAX;
  }
  c->min_adc = min_adc;
  c->max_adc = max_adc;

  // Middle points, used only when they rise from the heel's to the toe's
  const uint8_t *m = flash_settings_exp_points((uint8_t)i);
  uint16_t prev = min_adc;
  c->mid[0] = 0;
  for (uint32_t k = 0; m && k <= EXP_POINTS; k++) {
      uint16_t v = (k < EXP_POINTS) ? (uint16_t)(m[2 * k] | (m[2 * k + 1] << 8)) : max_adc;
      if (v <= prev) {
          c->mid[0] = 0;
          break;
      }
      if (k < EXP_POINTS) c->mid[k] = v;
      prev = v;
  }
  c->curve = (p[4] <= EXP_CURVE_EXP) ? p[4] : EXP_CURVE_LINEAR;
  c->invert = (p[5] == 1);
  c->channel = (p[6] >= 1 && p[6] <= 16) ? p[6] : 0;

  uint8_t cc = pGlobalSettings[GLOBAL_SETTINGS_EXP1_CC + i];
  c->cc_number = (cc != 0 && cc <= 127) ? cc : (i == 0 ? 11U : 4U);

  // Switch behaviour: a button index per direction, plus the levels
  c->toe_button  = (p[7] < MIDI_NUM_SWITCHES) ? p[7] : NO_BUTTON;
  c->heel_button = (p[8] < MIDI_NUM_SWITCHES) ? p[8] : NO_BUTTON;
  c->toe_level  = (p[9]  <= 127) ? p[9]  : TOE_DEFAULT;
  c->heel_level = (p[10] <= 127) ? p[10] : HEEL_DEFAULT;
  if(c->toe_level == 0) c->toe_level = TOE_DEFAULT;

  // Output range; zeros after byte 10 were written by older tools
  c->out_min = (p[11] <= 127) ? p[11] : 0U;
  c->out_max = (p[12] <= 127) ? p[12] : 127U;
  if(p[11] == 0 && p[12] == 0) c->out_max = 127U;

  // Auto-engage: button + 1, so the zeros older tools wrote here mean none
  c->auto_button = (p[13] >= 1 && p[13] <= MIDI_NUM_SWITCHES) ? p[13] - 1U : NO_BUTTON;
  c->auto_off_ms = (p[14] != 0 && p[14] != 0xFF) ? p[14] * AUTO_OFF_UNIT_MS : AUTO_OFF_DEFAULT_MS;

  c->out_mode = (p[15] >= EXP_OUT_PITCHBEND && p[15] <= EXP_OUT_TEMPO) ? p[15] : EXP_OUT_CC;
  if ((p[15] & 0xF0U) == EXP_OUT_SYSEX) {
      c->out_mode = EXP_OUT_SYSEX;
      c->sysex = p[15] & 0x0FU;
  }

  // A box of switches: what each of its levels holds down, and nothing else
  for (uint32_t k = 0; k < EXP_BOX_SWITCHES; k++) {
      c->box[k] = (c->out_mode == EXP_OUT_SWITCHES && p[7 + k] < SW_VIRTUAL_COUNT) ? p[7 + k] : NO_BUTTON;
  }
  // Zones: what entering each taps
  c->zones = p[15] & 0x0FU;
  if ((p[15] & 0xF0U) == EXP_OUT_ZONES && c->zones >= 2U && c->zones <= EXP_ZONES_MAX) {
      c->out_mode = EXP_OUT_ZONES;
      for (uint32_t k = 0; k < EXP_ZONES_MAX; k++) {
          c->zone[k] = (k < c->zones && p[7 + k] < MIDI_NUM_SWITCHES) ? p[7 + k] : NO_BUTTON;
      }
  }
  if (c->out_mode == EXP_OUT_SWITCHES || c->out_mode == EXP_OUT_ZONES) {
      c->toe_button = NO_BUTTON;
      c->heel_button = NO_BUTTON;
      c->auto_button = NO_BUTTON;
  }
}

/*
 * How far through the calibrated travel a reading is, 0..full (a multiple
 * of 4): in a straight line from the heel's reading to the toe's, or from
 * one middle point to the next, each a quarter of the way on.
 */
static uint32_t travel(const exp_cal_t *c, uint32_t sample, uint32_t full)
{
  uint32_t lo = c->min_adc, hi = c->max_adc, base = 0U, step = full;
  if (c->mid[0]) {
      step = full / 4U;
      uint32_t k = 0;
      while (k < EXP_POINTS && sample >= c->mid[k]) lo = c->mid[k++];
      if (k < EXP_POINTS) hi = c->mid[k];
      base = k * step;
  }
  return base + ((sample - lo) * step) / (hi - lo);
}

// And back: where a pedal a position 0..16383 through its travel reads
static uint32_t travel_to_adc(const exp_cal_t *c, uint32_t pos)
{
  if (!c->mid[0]) return c->min_adc + pos * (uint32_t)(c->max_adc - c->min_adc) / 16383U;
  uint32_t k = pos >> 12;
  uint32_t lo = k ? c->mid[k - 1U] : c->min_adc;
  uint32_t hi = (k < EXP_POINTS) ? c->mid[k] : c->max_adc;
  return lo + (pos - (k << 12)) * (hi - lo) / ((k < EXP_POINTS) ? 4096U : 4095U);
}

static uint8_t adc_to_midi(const exp_cal_t *c, uint32_t sample)
{
  if (sample <= c->min_adc) return c->invert ? 127U : 0U;
  if (sample >= c->max_adc) return c->invert ? 0U : 127U;

  // Position in the calibrated range, 0..1024
  uint32_t n = travel(c, sample, 1024U);
  if (c->invert) n = 1024U - n;

  uint32_t v;
  switch (c->curve) {
  case EXP_CURVE_EXP:       // slow start: n^2
      v = (n * n * 127U) / (1024U * 1024U);
      break;
  case EXP_CURVE_LOG: {     // fast start: 1 - (1-n)^2
      uint32_t m = 1024U - n;
      v = 127U - (m * m * 127U) / (1024U * 1024U);
      break;
  }
  default:                  // linear
      v = (n * 127U) / 1024U;
      break;
  }
  return (uint8_t)(v > 127U ? 127U : v);
}

/*
 * The same with 14 bits, 0..16383, for Pitch Bend and 14-bit CCs.
 */
static uint16_t adc_to_fine(const exp_cal_t *c, uint32_t sample)
{
  if (sample <= c->min_adc) return c->invert ? 16383U : 0U;
  if (sample >= c->max_adc) return c->invert ? 0U : 16383U;

  uint32_t n = travel(c, sample, 16384U);   // 0..16384
  if (c->invert) n = 16384U - n;

  uint32_t v;
  switch (c->curve) {
  case EXP_CURVE_EXP:
      v = (n * n) >> 14;
      break;
  case EXP_CURVE_LOG: {
      uint32_t m = 16384U - n;
      v = 16384U - ((m * m) >> 14);
      break;
  }
  default:
      v = n;
      break;
  }
  return (uint16_t)(v > 16383U ? 16383U : v);
}

// A 7-bit range end in 14 bits: 64 is the middle (8192) and 127 the top
static int32_t fine_end(uint8_t v)
{
  return (v >= 127U) ? 16383 : (int32_t)v << 7;
}

static uint16_t scale_fine(uint16_t v, uint8_t lo, uint8_t hi)
{
  if (lo == 0U && hi == 127U) return v;
  int32_t flo = fine_end(lo);
  int32_t span = fine_end(hi) - flo;
  int32_t num = (int32_t)v * span;
  num += (num >= 0) ? 8191 : -8191;
  return (uint16_t)(flo + num / 16383);
}

/*
 * Map a 7-bit pedal position into [lo, hi]. hi may be below lo, which turns
 * the pedal round. The ends map exactly, the rest is rounded.
 */
static uint8_t scale_output(uint8_t v, uint8_t lo, uint8_t hi)
{
  if (lo == 0U && hi == 127U) return v;
  int32_t span = (int32_t)hi - (int32_t)lo;
  int32_t num = (int32_t)v * span;
  num += (num >= 0) ? 63 : -63;
  return (uint8_t)((int32_t)lo + num / 127);
}

static uint8_t midi_channel(const exp_cal_t *c)
{
  if (c->channel) return c->channel - 1;
  uint8_t v = pGlobalSettings[GLOBAL_SETTINGS_CHANNEL];
  return (v <= 15U) ? v : 0U;	// erased flash is channel 1, not 16
}

// Targets that send no MIDI but set something: Speed, Wheel, Arrows, Tempo
static bool mode_target(uint8_t cc)
{
  return cc == EXP_TARGET_SPEED || cc == EXP_TARGET_WHEEL || cc == EXP_TARGET_ARROWS
      || cc == EXP_TARGET_TEMPO;
}

/*
 * Where a pedal sends in the current bank. A bank can give each pedal its own
 * CC, channel and output range, or turn it off; erased flash keeps the pedal's
 * own settings. Returns false when the pedal is silent in this bank. Its toe
 * and heel switches are not affected.
 */
static bool pedal_target(uint32_t i, uint8_t *cc, uint8_t *channel,
                         uint8_t *lo, uint8_t *hi, bool *own)
{
  const exp_cal_t *c = &pedals[i].cal;
  uint8_t page = sw_get_home_bank();	// a page keeps its bank's pedals
  const uint8_t *b = pBankExpSettings + page * CFG_BANK_EXP_STRIDE + i * 2U;
  const uint8_t *r = pBankExpRange + page * CFG_BANK_EXP_RANGE_STRIDE + i * 2U;
  *cc = (c->out_mode == EXP_OUT_SPEED) ? EXP_TARGET_SPEED
      : (c->out_mode == EXP_OUT_TEMPO) ? EXP_TARGET_TEMPO
      : (c->out_mode == EXP_OUT_WHEEL || c->out_mode == EXP_OUT_ARROWS)
        ? EXP_TARGET_WHEEL + c->out_mode - EXP_OUT_WHEEL : c->cc_number;
  *channel = midi_channel(c);
  *lo = (r[0] <= 127U) ? r[0] : c->out_min;
  *hi = (r[1] <= 127U) ? r[1] : c->out_max;
  bool enabled = (b[0] != EXP_TARGET_OFF);
  *own = true;
  if ((b[0] <= 127U || mode_target(b[0])) && b[0] != *cc) {
      *cc = b[0];
      *own = false;
  }
  if (b[1] >= 1U && b[1] <= 16U) *channel = b[1] - 1U;

  // An Exp command wins over the bank, even over a pedal the bank silenced;
  // the output range stays the bank's
  const exp_override_t *o = &overrides[i];
  if (o->active) {
      if (o->cc == EXP_TARGET_OFF) return false;
      *own = (o->cc == c->cc_number);
      *cc = o->cc;
      if (o->channel >= 1U && o->channel <= 16U) *channel = o->channel - 1U;
      return true;
  }
  return enabled;
}

/*
 * What goes out: Pitch Bend and SysEx replace the pedal's own CC only, and a
 * 14-bit CC needs a CC below 32, whose LSB partner is CC + 32.
 */
static send_kind_t send_kind(const exp_cal_t *c, uint8_t cc, bool own)
{
  if (cc == EXP_TARGET_SPEED) return SEND_SPEED;
  if (cc == EXP_TARGET_TEMPO) return SEND_TEMPO;
  if (cc == EXP_TARGET_WHEEL || cc == EXP_TARGET_ARROWS) return SEND_SCROLL;
  if (c->out_mode == EXP_OUT_PITCHBEND && own) return SEND_PB;
  if (c->out_mode == EXP_OUT_SYSEX && own) return SEND_SYSEX;
  if (c->out_mode == EXP_OUT_CC14 && cc < 32U) return SEND_CC14;
  return SEND_CC7;
}

/*
 * Exp commands. The pedal switches over on its next movement, like on a bank
 * change: the new target is not sent the position it was left at, so a pedal
 * moved from the wah to the volume does not jump the volume.
 */
void expression_set_target(uint8_t pedal, uint8_t cc, uint8_t channel, const uint8_t *label)
{
  if (pedal >= EXP_PEDAL_COUNT) return;
  exp_override_t *o = &overrides[pedal];
  if (cc > EXP_TARGET_OFF && !mode_target(cc)) {	// Reset, or nothing it knows
      o->active = false;
      return;
  }
  o->active = true;
  o->label = label;
  o->cc = cc;
  o->channel = (channel <= 16U) ? channel : 0U;
}

/*
 * Speed: a position in the output range picks a note division, heel the
 * slowest (4 bars) and toe the fastest (a 1/16 triplet), each taking an equal
 * share of 0-127, so a range of 37 to 100 sweeps from 1/2 to 1/8.
 */
static uint8_t speed_index(uint8_t v)
{
  return (uint8_t)(LFO_DIV_COUNT - 1U - (uint32_t)v * LFO_DIV_COUNT / 128U);
}

/*
 * Tempo (1.60): the output range read as BPM, TEMPO_EXP_BPM of each end, and
 * every whole BPM in between, from the 14-bit position. The pedal's value is
 * the BPM, so it sets the tempo only when its own BPM changes: a pedal
 * settling, or standing still, leaves a tapped tempo alone.
 */
static uint16_t pedal_bpm(uint16_t v)
{
  if (v > (127U << 7)) v = 127U << 7;	// the top of 14 bits is 127, not a bit past
  return (uint16_t)(TEMPO_EXP_BPM(0U) + ((v + 32U) >> 6));
}

static void speed_release(uint32_t i)
{
  if (speed_pedal != i) return;
  speed_pedal = EXP_PEDAL_COUNT;
  sw_set_mod_speed(MOD_SPEED_OWN);
}

/*
 * Scroll: the pedal's distance from its heel value is how fast it goes,
 * squared, so the first part of the travel crawls through a page of lyrics (a
 * step every few seconds) and the toe runs at SCROLL_TOP_RATE steps a second.
 * A step is a notch of the mouse wheel, or a tap of the Down arrow key. A
 * range whose toe value is below its heel value goes up instead. Nothing moves
 * within SCROLL_DEAD of the heel. It goes on while the pedal stands still, so
 * it counts as activity.
 *
 * macOS speeds a wheel up by how often it turns: below 8 notches a second it
 * barely moves, above it races, so on a Mac the arrow keys are the ones that
 * follow the pedal.
 */
#define SCROLL_DEAD      (3U)
#define SCROLL_TOP_RATE  (20U)
#define SCROLL_STEP      (127U * 127U * 1000U / SCROLL_TOP_RATE)
#define KEY_DOWN_ARROW   (0x51U)
#define KEY_UP_ARROW     (0x52U)

static void scroll(exp_pedal_t *p, uint8_t cc, uint8_t v, uint8_t lo, uint8_t hi)
{
  uint32_t now = HAL_GetTick();
  uint32_t dt = now - p->scroll_tick;
  p->scroll_tick = now;
  uint32_t speed = (v > lo) ? v - lo : lo - v;
  if (speed < SCROLL_DEAD || dt > 200U) {
      p->scroll_acc = 0;
      return;
  }
  p->scroll_acc += speed * speed * dt;
  uint32_t steps = p->scroll_acc / SCROLL_STEP;
  if (steps == 0U) return;
  p->scroll_acc -= steps * SCROLL_STEP;
  if (cc == EXP_TARGET_ARROWS) {
      sw_tap_key(hi < lo ? KEY_UP_ARROW : KEY_DOWN_ARROW);
  } else {
      sw_mouse_wheel((int8_t)(hi < lo ? steps : -steps));
  }
  sleep_note_activity();
}

void expression_set_virtual(uint8_t pedal, bool hold, uint16_t position)
{
  if (pedal >= EXP_PEDAL_COUNT) return;
  virtual_pos[pedal] = (position > 16383U) ? 16383U : position;
  virtual_held[pedal] = hold;
}

static void loop_message(uint32_t pedal, const char *what)
{
  char msg[10];
  snprintf(msg, sizeof(msg), "EXP%u %s", (unsigned)pedal + 1U, what);
  display_show_message(msg);
}

void expression_loop(uint8_t pedal, uint16_t len)
{
  if (pedal >= EXP_PEDAL_COUNT) return;
  exp_loop_t *l = &loops[pedal];
  uint32_t ms;
  tempo_beat_now(&l->start, &ms);
  l->start++;
  l->rec = 0;
  l->len = (len > EXP_LOOP_MAX) ? EXP_LOOP_MAX : len;
  loop_message(pedal, len ? "REC" : "LIVE");
}

// How many clocks into the loop, or -1 before its first beat
static int32_t loop_clock(const exp_loop_t *l)
{
  uint32_t beat, ms;
  tempo_beat_now(&beat, &ms);
  int32_t beats = (int32_t)(beat - l->start);
  if (beats < 0) return -1;
  uint32_t f = (ms > 60000U ? 60000U : ms) * tempo_get_bpm() / 2500U;	// ms * bpm * 24 / 60000
  return beats * 24 + (int32_t)(f > 23U ? 23U : f);
}

void expression_clear_targets(void)
{
  for (uint32_t i = 0; i < EXP_PEDAL_COUNT; i++) {
      overrides[i].active = false;
      for (uint32_t k = 0; k < EXP_EXTRA_CCS; k++) extras[i][k].used = false;
  }
}

/*
 * Exp commands in Add mode. Like a bank change, a CC added is not sent the
 * position the pedal is at: it follows from the next movement. The same CC
 * and channel added again takes the new range; a fourth is not added.
 */
void expression_add_cc(uint8_t pedal, uint8_t channel, uint8_t cc,
                       uint8_t heel, uint8_t toe, bool on)
{
  if (pedal >= EXP_PEDAL_COUNT) return;
  exp_extra_t *free_slot = NULL;
  for (uint32_t k = 0; k < EXP_EXTRA_CCS; k++) {
      exp_extra_t *e = &extras[pedal][k];
      if (e->used && e->cc == cc && e->channel == channel) {
          if (!on) e->used = false;
          e->heel = heel;
          e->toe = toe;
          return;
      }
      if (!e->used && free_slot == NULL) free_slot = e;
  }
  if (!on || free_slot == NULL) return;
  free_slot->used = true;
  free_slot->cc = cc;
  free_slot->channel = channel;
  free_slot->heel = heel;
  free_slot->toe = toe;
  free_slot->last = 0xFFU;
}

static void send_extras(uint32_t i, uint8_t midi_value)
{
  for (uint32_t k = 0; k < EXP_EXTRA_CCS; k++) {
      exp_extra_t *e = &extras[i][k];
      if (!e->used) continue;
      uint8_t v = scale_output(midi_value, e->heel, e->toe);
      if (e->last == 0xFFU) e->last = v;
      if (v == e->last) continue;
      if (midiCmd_send_cc(e->channel, e->cc, v) != ERROR_BUFFERS_FULL) e->last = v;
  }
}

/*
 * A box of switches on the jack, wired as a pedal would be: a chain of four
 * equal resistors across the two outer contacts, and each switch connecting
 * the middle contact to a joint of the chain. Switch 1 puts the jack a quarter
 * of the way from the heel to the toe, switch 2 halfway and switch 3 three
 * quarters; nothing pressed reads as the heel, held there by a resistor from
 * the middle contact. The levels are counted in the calibrated travel, so
 * Calibrate with switch 3 held for the toe and nothing for the heel takes a
 * box whose supply is not the pedal's own. Above the last level, and for a
 * pedal at the toe, nothing is pressed.
 *
 * A level held holds the switch down, through the same queue as the virtual
 * pedal's presses, so a long press, a double press or a Bank Up held to jump
 * work as from the foot. A level must read the same twice running before it
 * counts, so a contact bouncing or a level passed on the way to another
 * presses nothing. Going straight from one level to another lets the first
 * switch go before the second goes down.
 */
#define BOX_BAND (1024U / (EXP_BOX_SWITCHES + 1U))

static void box_press(uint8_t id, bool down)
{
  __disable_irq();	// the USB interrupt queues virtual presses too
  sw_virtual_hold(id, down);
  __enable_irq();
}

static void box_release(exp_pedal_t *p)
{
  if (p->box_down != 0U && p->cal.box[p->box_down - 1U] != NO_BUTTON) {
      box_press(p->cal.box[p->box_down - 1U], false);
  }
  p->box_down = 0;
}

static void switch_box(exp_pedal_t *p, uint32_t sample)
{
  const exp_cal_t *c = &p->cal;
  uint32_t n = 0;
  if (sample >= c->max_adc) n = 1024U;
  else if (sample > c->min_adc) n = ((sample - c->min_adc) * 1024U) / (c->max_adc - c->min_adc);
  if (c->invert) n = 1024U - n;

  // Nearest level, a band of a quarter of the travel round each
  uint8_t level = (uint8_t)((n + BOX_BAND / 2U) / BOX_BAND);
  if (level > EXP_BOX_SWITCHES) level = 0;

  bool steady = (level == p->box_seen);
  p->box_seen = level;
  if (!steady || level == p->box_down) return;

  box_release(p);
  if (level != 0U && c->box[level - 1U] != NO_BUTTON) {
      box_press(c->box[level - 1U], true);
  }
  p->box_down = level;
}

// Send on entering a bank, among the global flags, which older firmware leaves
// alone; read each time, so the on-pedal editor changes it at once
static bool sends_on_bank(uint32_t i)
{
  uint8_t flags = pGlobalSettings[GLOBAL_SETTINGS_LED_FEEDBACK];
  return flags != 0xFFU && (flags & EXP_SEND_ON_BANK(i));
}

/*
 * Zones: the travel, as the pedal's curve gives it, cut into equal parts, and
 * the foot moving into one taps its switch in the current bank, as the toe
 * and heel switches do: a Program Change picking one of four delay times, or
 * a scene. Nothing else is sent.
 *
 * A zone counts once the pedal is ZONE_MARGIN into it, so resting on an edge
 * does not go back and forth, and once two readings running agree, so a
 * sweep from heel to toe taps the last zone only, not each on the way. The
 * first reading taps nothing: the pedal is where it was left. With Send on
 * entering a bank, entering one taps the zone the pedal is in, after the
 * bank's enter commands.
 */
#define ZONE_MARGIN (3)

static uint8_t zone_of(const exp_cal_t *c, int32_t v)
{
  if (v < 0) v = 0;
  if (v > 127) v = 127;
  return (uint8_t)((uint32_t)v * c->zones / 128U);
}

static void zones(exp_pedal_t *p, uint32_t i, uint8_t v)
{
  const exp_cal_t *c = &p->cal;
  uint8_t z = zone_of(c, v);
  if (p->zone != 0xFFU && z != p->zone
      && zone_of(c, (int32_t)v - ZONE_MARGIN) != zone_of(c, (int32_t)v + ZONE_MARGIN)) {
      z = p->zone;   // not far enough in yet
  }

  uint8_t bank = sw_get_home_bank();
  if (bank != p->bank) {
      if (p->bank != 0xFFU && sends_on_bank(i)) p->zone_again = true;
      p->bank = bank;
  }

  bool steady = (z == p->zone_seen);
  p->zone_seen = z;
  if (!steady) return;
  if (p->zone == 0xFFU) {
      p->zone = z;
      p->zone_again = false;
      return;
  }
  if (z == p->zone && !p->zone_again) return;
  p->zone = z;
  p->zone_again = false;
  if (c->zone[z] != NO_BUTTON) sw_trigger_button(c->zone[z]);
}

/*
 * Takeover, set per pedal (Takeover): what happens when the pedal's CC holds a
 * value other than the one the pedal last sent it. A bank or an Exp command
 * moved the pedal to a CC it left elsewhere, or a button sent that CC. The
 * value it holds is the last the pedal sent it (see midiCmd_cc_sent); a CC
 * the pedal has not sent since power on has none, and the pedal takes it as
 * ever.
 *
 *   Jump      the pedal sends where the foot is, from its next movement
 *   Catch-up  it sends nothing until the foot reaches the value, or crosses
 *             it, and follows the foot from there. A value past the ends of the
 *             pedal's own range counts as the end nearest to it: the foot
 *             would never get there
 *   Scaled    it goes from the value to the end the foot heads for, the
 *             travel left shared out, and is the foot's own again at that end
 *
 * Only 7-bit and 14-bit CCs; Pitch Bend, Speed and the wheel always jump, and
 * so does a pedal sending its position on entering a bank. Returns false while
 * nothing is to be sent, and puts what is in *send.
 */
static bool takeover(exp_pedal_t *p, uint32_t i, send_kind_t kind, uint8_t cc,
                     uint8_t channel, uint8_t lo, uint8_t hi, uint16_t out, uint16_t *send)
{
  uint8_t mode = flash_settings_exp_takeover((uint8_t)i);
  if (mode == EXP_TAKEOVER_JUMP || (kind != SEND_CC7 && kind != SEND_CC14)) {
      p->pickup = false;
      return true;
  }
  bool seven = (kind == SEND_CC7);
  if (!p->pickup) {
      uint8_t had = midiCmd_cc_sent(midiCmd_channel(channel), cc);
      if (mode == EXP_TAKEOVER_CATCH && had != 0xFFU) {
          uint8_t low = (lo < hi) ? lo : hi, high = (lo < hi) ? hi : lo;
          if (had < low) had = low;
          else if (had > high) had = high;
      }
      if (had == 0xFFU || p->last_sent_midi == 0xFFU || had == p->last_sent_midi) return true;
      p->pickup = true;
      p->pickup_value = seven ? had : (uint16_t)had << 7;
      p->pickup_from = out;
  }
  int32_t v = p->pickup_value, from = p->pickup_from, o = out;

  if (mode == EXP_TAKEOVER_CATCH) {
      // Within a step of 7 bits is there: v is known no finer with 14, and the
      // foot may settle a little short of an end
      int32_t near = seven ? 1 : 127;
      if ((o - v <= near && v - o <= near) || from == v || (o > v) != (from > v)) {
          p->pickup = false;
          return true;
      }
      return false;
  }

  if (o == from) {
      *send = (uint16_t)v;
      return true;
  }
  int32_t a = seven ? lo : fine_end(lo);
  int32_t b = seven ? hi : fine_end(hi);
  int32_t end = (o > from) ? (a > b ? a : b) : (a < b ? a : b);
  int32_t s = v + (o - from) * (end - v) / (end - from);
  if (o == end || s == o) p->pickup = false;
  *send = (uint16_t)s;
  return true;
}

// --- Public API --------------------------------------------------------------
void expression_init(void)
{
  speed_pedal = EXP_PEDAL_COUNT;
  sw_set_mod_speed(MOD_SPEED_OWN);
  for (uint32_t i = 0; i < EXP_PEDAL_COUNT; i++) {
    box_release(&pedals[i]);	// with the switches of the configuration left
    // Everything else at zero: no reading yet, sending a CC, nothing armed until
    // the first real one, see process_pedal
    exp_pedal_t *p = &pedals[i];
    memset(p, 0, sizeof(*p));
    load_calibration(i);
    p->zone = p->zone_seen = 0xFFU;
    p->last_sent_midi = 0xFFU;
    p->last_sent_value = 0xFFFFU;
    p->target_cc = p->target_channel = p->target_min = p->target_max = 0xFFU;
    p->bank = 0xFFU;
    loops[i].len = 0;
    set_pin_pulldown(kExpChannels[i]);   // never leave the pin floating
  }
  settling = EXP_PEDAL_COUNT;
}

void expression_quiet_start(void)
{
  for (uint32_t i = 0; i < EXP_PEDAL_COUNT; i++) quiet_start[i] = true;
}

uint16_t expression_get_raw(uint8_t pedal)
{
  if (pedal >= EXP_PEDAL_COUNT) return 0;
  return (uint16_t)((pedals[pedal].ema_adc_value + EMA_ONE / 2U) >> EMA_SHIFT);
}

uint8_t expression_get_midi(uint8_t pedal)
{
  if (pedal >= EXP_PEDAL_COUNT) return 0;
  uint8_t v = pedals[pedal].last_sent_midi;
  return (v == 0xFFU) ? 0 : (v & 0x7FU);
}

/*
 * Auto-engage, like the auto-engage wahs of Fractal and Line 6: moving the
 * pedal up from the heel switches its button on, and resting at or below the
 * heel level for auto_off_ms switches it off. The button must be a toggle in
 * the current bank; it is pressed as if by foot, so its own on and off
 * commands, LED and display cell follow, and it can still be pressed by hand.
 *
 * Both work on edges, not levels: the button is only switched on as the pedal
 * leaves the heel and only switched off once per rest at the heel, so a wah
 * switched off by hand with the pedal up, or on by hand at the heel, stays as
 * it was left. Nothing fires on the first reading.
 *
 * While an Exp command has the pedal somewhere else it leaves the button
 * alone: the pedal is not driving the wah then. It only follows the edges, so
 * getting the pedal back does not fire anything either. So does a page: its
 * buttons are another bank's, and the wah belongs to the bank of the song.
 */
static void auto_engage(exp_pedal_t *p, bool redirected, uint8_t midi_value)
{
  const exp_cal_t *c = &p->cal;
  if (c->auto_button == NO_BUTTON) return;

  bool at_heel = (midi_value <= c->heel_level);
  uint32_t now = HAL_GetTick();
  if (!p->auto_primed) {
      p->auto_primed = true;
      p->auto_at_heel = at_heel;
      p->auto_off_done = false;
      p->auto_heel_tick = now;
      return;
  }

  uint8_t page = sw_get_current_page();
  if (redirected || page != sw_get_home_bank()) {
      p->auto_at_heel = at_heel;
      p->auto_off_done = true;
      return;
  }

  bool usable = sw_button_is_toggle(page, c->auto_button);
  bool on = usable && sw_get_toggle_state(page, c->auto_button);

  if (!at_heel) {
      if (p->auto_at_heel && usable && !on) {
          sw_trigger_button(c->auto_button);
      }
      p->auto_at_heel = false;
      return;
  }

  if (!p->auto_at_heel) {
      p->auto_at_heel = true;
      p->auto_off_done = false;
      p->auto_heel_tick = now;
  }
  if (!p->auto_off_done && now - p->auto_heel_tick >= c->auto_off_ms) {
      p->auto_off_done = true;
      if (on) sw_trigger_button(c->auto_button);
  }
}

static void process_pedal(uint32_t i)
{
  exp_pedal_t *p = &pedals[i];
  uint32_t raw_avg = read_adc_channel(kExpChannels[i]);
  if (virtual_held[i]) {
      // Where a real pedal at that position would read
      raw_avg = travel_to_adc(&p->cal, virtual_pos[i]);
  }
  exp_loop_t *l = &loops[i];
  bool looping = false;
  if (l->len) {
      int32_t t = loop_clock(l);
      if (t >= 0) {
          if (l->rec < l->len) {
              while (l->rec < l->len && l->rec <= (uint32_t)t) l->adc[l->rec++] = (uint16_t)raw_avg;
              if (l->rec == l->len) loop_message(i, "LOOP");
          }
          if (l->rec == l->len) {
              raw_avg = l->adc[(uint32_t)t % l->len];
              looping = true;
          }
      }
  }

  if (!p->initialised) {
      p->ema_adc_value = raw_avg << EMA_SHIFT;
      p->initialised = true;
  }

  // Adaptive EMA: big jumps track fast, small ones are smoothed hard
  uint32_t ema = (p->ema_adc_value + EMA_ONE / 2U) >> EMA_SHIFT;
  uint32_t diff_raw = (raw_avg > ema) ? raw_avg - ema : ema - raw_avg;
  uint32_t alpha = (diff_raw > EXP_FAST_MOVE_THRESHOLD) ? EXP_ADAPTIVE_MAX_ALPHA
                                                        : EXP_ADAPTIVE_MIN_ALPHA;
  p->ema_adc_value = (alpha * (raw_avg << EMA_SHIFT) + (100U - alpha) * p->ema_adc_value + 50U) / 100U;

  if (p->cal.out_mode == EXP_OUT_SWITCHES) {
      switch_box(p, raw_avg);
      return;
  }

  // Hysteresis, released at the calibrated end points so they are always reached
  uint32_t filtered = (p->ema_adc_value + EMA_ONE / 2U) >> EMA_SHIFT;
  uint32_t diff = (filtered > p->last_stable_adc) ? filtered - p->last_stable_adc
                                                  : p->last_stable_adc - filtered;
  bool at_end = (filtered <= p->cal.min_adc) || (filtered >= p->cal.max_adc);
  bool coarse = (p->cal.out_mode == EXP_OUT_CC || p->cal.out_mode >= EXP_OUT_SPEED);
  // With middle points a few readings can cover many steps: the fine band
  uint32_t hysteresis = (coarse && !p->cal.mid[0]) ? EXP_HYSTERESIS : EXP_HYSTERESIS_FINE;
  if (diff >= hysteresis || at_end) {
      p->last_stable_adc = filtered;
  } else {
      filtered = p->last_stable_adc;
  }

  // Pedal position, 0 at the heel and 127 at the toe. The switches and the
  // activity marker follow it; the value sent is scaled into the output range.
  uint8_t midi_value = adc_to_midi(&p->cal, filtered);
  uint16_t fine_value = adc_to_fine(&p->cal, filtered);

  // Only a real move counts as activity; noise must not hold off sleep
  if (!p->activity_ref_set) {
      p->activity_ref = midi_value;
      p->activity_ref_set = true;
  } else {
      uint8_t moved = (midi_value > p->activity_ref)
                    ? (uint8_t)(midi_value - p->activity_ref)
                    : (uint8_t)(p->activity_ref - midi_value);
      if (moved >= EXP_ACTIVITY_MOVE) {
          p->activity_ref = midi_value;
          sleep_note_activity();
      }
  }

  if (p->cal.out_mode == EXP_OUT_ZONES) {
      zones(p, i, midi_value);
      return;
  }

  // The wah goes on before the first position reaches it
  auto_engage(p, overrides[i].active, midi_value);

  // A bank change can move the pedal to another CC, channel or range, or
  // silence it, or put it on Speed. The new target is not sent the old
  // position: it follows the next movement, unless the pedal sends on
  // entering a bank (below). Leaving Speed gives the LFOs and
  // sequences their own speed back.
  uint8_t cc, channel, lo, hi;
  bool own;
  bool enabled = pedal_target(i, &cc, &channel, &lo, &hi, &own);
  send_kind_t kind = send_kind(&p->cal, cc, own);
  bool seven = (kind == SEND_CC7 || kind == SEND_SPEED || kind == SEND_SCROLL || kind == SEND_SYSEX);
  uint16_t out_value = seven ? scale_output(midi_value, lo, hi)
                             : scale_fine(fine_value, lo, hi);
  if (kind == SEND_TEMPO) out_value = pedal_bpm(out_value);
  uint8_t out_midi = seven ? (uint8_t)out_value : (uint8_t)(out_value >> 7);
  uint8_t target = enabled ? cc : EXP_TARGET_OFF;
  if (target != p->target_cc || channel != p->target_channel
      || lo != p->target_min || hi != p->target_max || kind != p->target_kind) {
      if (target != EXP_TARGET_SPEED) speed_release(i);
      if (p->target_cc != 0xFFU || quiet_start[i]) {
          p->last_sent_value = out_value;
          p->last_sent_midi = out_midi;
      }
      p->pickup = false;
      p->target_cc = target;
      p->target_channel = channel;
      p->target_min = lo;
      p->target_max = hi;
      p->target_kind = kind;
  }

  quiet_start[i] = false;

  if (enabled && kind == SEND_SCROLL) scroll(p, cc, (uint8_t)out_value, lo, hi);

  // Send on entering a bank: whatever the target, and to the added CCs too,
  // so a preset the enter commands called up takes the pedal's position. A
  // page keeps its bank, so turning one sends nothing.
  uint8_t bank = sw_get_home_bank();
  bool forced = false;
  if (bank != p->bank) {
      if (p->bank != 0xFFU && sends_on_bank(i)) {
          p->last_sent_value = 0xFFFFU;
          for (uint32_t k = 0; k < EXP_EXTRA_CCS; k++) extras[i][k].last = 0x80U;
          forced = true;
      }
      p->bank = bank;
  }

  uint16_t send_value = out_value;
  bool hold = false;
  if (forced) p->pickup = false;
  else if (enabled) hold = !takeover(p, i, kind, cc, channel, lo, hi, out_value, &send_value);

  if (p->last_sent_value != out_value && !hold) {
      int8_t sent = 0;
      if (enabled && kind != SEND_SCROLL) { // else silent in this bank, or a wheel
          if (kind == SEND_SPEED) {
              speed_pedal = i;
              sw_set_mod_speed(speed_index((uint8_t)out_value));
          }
          else if (kind == SEND_TEMPO) {
              tempo_set_bpm(out_value);
              tempo_show();	// as BPM+ does
          }
          else if (kind == SEND_PB) sent = midiCmd_send_pb(channel, out_value);
          else if (kind == SEND_CC14) sent = midiCmd_send_cc14(channel, cc, send_value);
          else if (kind == SEND_SYSEX) sw_send_sysex(p->cal.sysex, (uint8_t)send_value);
          else sent = midiCmd_send_cc(channel, cc, (uint8_t)send_value);
      }
      if (sent != ERROR_BUFFERS_FULL) {
          uint8_t was = p->last_sent_midi;
          p->last_sent_value = out_value;
          p->last_sent_midi = seven ? (uint8_t)send_value : (uint8_t)(send_value >> 7);
          // Show where it went, when the foot moved it (not on entering a bank)
          uint8_t show = flash_settings_exp_display((uint8_t)i);
          if (show != EXP_DISPLAY_OFF && enabled && kind != SEND_SCROLL && kind != SEND_TEMPO && !forced && !looping
              && was != 0xFFU && was != p->last_sent_midi) {
              display_show_pedal((uint8_t)i, p->last_sent_midi, show,
                                 overrides[i].active ? overrides[i].label : NULL);
          }
      }
  }
  send_extras(i, midi_value);

  /*
   * Arm the toe and heel switches from where the pedal actually is, and never
   * fire on that first reading. They used to start armed as if the pedal sat
   * at the heel, so a pedal resting past the toe threshold, typically an
   * inverted pedal left at rest or unplugged, pressed its toe button the
   * moment the pedals were initialised: at boot on batteries, and whenever a
   * configuration was switched. A switch now only fires on a real crossing.
   */
  if (!p->switches_primed) {
      p->toe_armed  = (midi_value + SWITCH_MARGIN < p->cal.toe_level);
      p->heel_armed = (midi_value > p->cal.heel_level + SWITCH_MARGIN);
      p->switches_primed = true;
      return;
  }

  // Toe: fires on the way up, re-arms once the pedal backs off by the margin
  if (p->cal.toe_button != NO_BUTTON) {
      if (p->toe_armed && midi_value >= p->cal.toe_level) {
          p->toe_armed = false;
          sw_trigger_button(p->cal.toe_button);
      } else if (!p->toe_armed && midi_value + SWITCH_MARGIN < p->cal.toe_level) {
          p->toe_armed = true;
      }
  }

  // Heel: fires on the way down
  if (p->cal.heel_button != NO_BUTTON) {
      if (p->heel_armed && midi_value <= p->cal.heel_level) {
          p->heel_armed = false;
          sw_trigger_button(p->cal.heel_button);
      } else if (!p->heel_armed && midi_value > p->cal.heel_level + SWITCH_MARGIN) {
          p->heel_armed = true;
      }
  }
}

void expression_task(void)
{
  if (!f_sys_config_complete) return;

  uint32_t now = HAL_GetTick();
  if (settling < EXP_PEDAL_COUNT) {
    if (now - settle_tick < EXP_SETTLE_MS) return;
    process_pedal(settling);
  }

  // The next enabled pedal starts settling, in turn
  uint32_t next = (settling < EXP_PEDAL_COUNT) ? settling + 1U : 0U;
  settling = EXP_PEDAL_COUNT;
  for (uint32_t n = 0; n < EXP_PEDAL_COUNT; n++, next++) {
    uint32_t i = next % EXP_PEDAL_COUNT;
    if (kEnabled[i]) {
      begin_adc_channel(kExpChannels[i]);
      settling = i;
      settle_tick = now;
      return;
    }
  }
}
