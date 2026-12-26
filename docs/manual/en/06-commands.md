# Commands

**English** · [Español](../es/06-commands.md)

What a button can send. Every list — a button's short, long and double press, a bank's commands on entering and leaving, and the bank switches' — holds up to ten commands, sent in order, top to bottom.

![A command list with a pause, a ramp, a condition and a macro](../images/command-list-en.svg)

In the configurator a list is ten slots, A to J. Choose a slot's command type and only the fields that type uses appear. In the CSV each slot is a group of columns, prefixed `A_` to `J_`; the [Command fields](#command-fields) table at the end of this chapter lists them all. When a command sends its "off" — on release, after a time or on the next press — is explained in [Buttons](05-buttons.md#toggles-and-when-the-off-is-sent).

### Turning a command off

A command can be kept without being sent: untick **On** beside its letter, in both configurators. It stays in its slot with all its fields, greyed out, and in the CSV, where its `Off` column holds `Y`; tick **On** again and it is back as it was. Meanwhile the pedal gets nothing in that slot, as if it were empty, so a bank copied for a new song, or a rig where one pedal stands in for another, silences a Program Change or a CC without losing it. A command turned off is not checked either: one that would not pack, a channel 17 say, is written as nothing until it is turned back on. The sentence under the button, the cheat sheet and `Diff_Config` leave it out, as the pedal does.

## Every command at a glance

| `CommandType` | What it does | Where |
|---|---|---|
| `PC` | Program Change, with an optional Bank Select | [Program Change](#program-change) |
| `CC` | Control Change | [Control Change](#control-change) |
| `Note` | Note On, and Note Off to let it go | [Notes](#notes) |
| `PB` | Pitch Bend | [Pitch Bend](#pitch-bend) |
| `NRPN` | Turns the CC below into an NRPN or RPN | [NRPN and RPN](#nrpn-and-rpn) |
| `Pressure` | Channel Pressure | [Channel Pressure](#channel-pressure) |
| `SysEx` | One of sixteen stored SysEx messages | [Custom SysEx](#custom-sysex) |
| `Start`, `Stop` | MIDI Start and Stop | [Start and Stop](#start-and-stop) |
| `MMC` | The transport of a recorder or a DAW | [Driving a recorder or a sequencer](#driving-a-recorder-or-a-sequencer) |
| `Song` | Song Select or Song Position | [Song Select and Song Position](#song-select-and-song-position) |
| `Panic` | All Sound Off and All Notes Off everywhere | [Panic](#panic) |
| `CCInc` | A CC that moves up or down a step on each press | [Relative CC](#relative-cc) |
| `PCInc` | The next or previous preset, or back to the one before | [Next and previous preset](#next-and-previous-preset) |
| `Key` | A key of a computer keyboard | [Keyboard keys](#keyboard-keys) |
| `Media` | A media key: play, next, volume…, or a mouse click | [Media keys](#media-keys) |
| `Chan` | Sends the command below on several channels, or on USB or DIN alone | [One channel, or several](#one-channel-or-several), [USB, DIN or both](#usb-din-or-both) |
| `Wait` | A pause in the list, or until the next beat or bar, or after a count-in | [Pauses](#pauses), [On the beat](#on-the-beat) |
| `Ramp` | Turns the CC below into a slow walk to its value | [CC ramps](#cc-ramps) |
| `Exp` | Changes what an expression pedal sends | [Changing an expression pedal's target](#changing-an-expression-pedals-target) |
| `Value` | Sets or counts one of the pedal's eight values, or puts one into the command below | [Values and conditions](#values-and-conditions) |
| `If` | Holds back the command below unless a test holds | [Values and conditions](#values-and-conditions) |
| `Macro` | Runs another button's list in place | [Macros](#macros) |
| `Button` | Presses another button, or sets it on or off, LED and all | [Pressing another button](#pressing-another-button) |
| `Listen` | The CC a device reports the button's state on | [Listening on another CC](#listening-on-another-cc) |
| `Setting` | Turns the USB thru or an output off or on, dims the LEDs, or puts the thru on another channel or transposes it, until power off | [Changing a setting live](#changing-a-setting-live) |
| `Timer` | A stopwatch or a countdown on the display: starts it, stops it, or puts it back to its start | [Stopwatch and countdown](#stopwatch-and-countdown) |
| `Tap` | Tap tempo, the MIDI clock, setting, nudging or saving the tempo, tapping a device's tap CC, recording presses to play back on their beats | [Tempo](07-tempo.md#tap-tempo), [Recording a run of presses](07-tempo.md#recording-a-run-of-presses) |
| `LFO` | Makes the CC below swing in time | [Tempo](07-tempo.md#tempo-synced-lfo) |
| `Seq` | Plays the CC or note below as a step sequence | [Tempo](07-tempo.md#step-sequencer) |
| `Bank` | Changes bank, goes back, shows a second page, picks a setlist or switches configuration; also shows the long press labels, picks a bank in two presses, locks the switches or turns the gig view on and off | [Banks](04-banks.md#buttons-that-change-bank) |
| `Scene` | Puts the bank's toggles into a chosen combination, or with `Save` stores them into one | [Buttons](05-buttons.md#scenes) |
| `Cycle` | Splits a short press list into states, one per press (short press only) | [Buttons](05-buttons.md#cycle-buttons) |
| `Leave` | Splits a bank's list into entering and leaving (a bank's enter list only) | [Banks](04-banks.md#commands-on-leaving-a-bank) |
| empty | No command | |

## Sending MIDI

Everything in this group goes out over USB and the DIN output at once, unless a [`Chan`](#usb-din-or-both) above it picks one.

### Program Change

Selects a patch. `Channel` is the MIDI channel, 1–16, and `Number` the program, 0–127.

For devices with more than 128 patches, `BankSelect` puts a Bank Select in front of the Program Change, 0–16383: it goes out as CC#32, the low byte, before the PC. With `BankSelectHighByte` set to `Y`, CC#0, the high byte, goes out too, so the value is 128 times the high byte plus the low one. The [FM3 template](11-devices.md#fractal-audio-fm3-template) uses it to reach the FM3's banks B to D.

Above 127, the low byte alone is another bank: with `BankSelectHighByte` off, 300 goes out as 44. The configurators say so beside the command, `only 44 is sent: tick Send bank MSB for 300`, and list every one before writing to the pedal, as [CSV_to_Flash](13-command-line-tools.md) does. It is a warning, not a mistake: it is written all the same, for a device that takes the low part alone.

Leave `BankSelect` empty and no Bank Select is sent at all; an explicit `0` sends one.

<details><summary>Under the hood</summary>

Until the tools of firmware 0.17, an empty Bank Select was packed as a 0, so every Program Change sent an unwanted Bank Select LSB of 0, which selects a bank on devices that listen to it. It was a tooling fix: a configuration flashed with older tools has to be flashed again to lose it.

</details>

#### Not reloading the preset you are on

Many modelers, a Helix, a Kemper, an Axe-Fx, reload a preset when they receive the Program Change they are already on, and the sound drops out for a moment. Coming back to a bank whose enter list selects the same patch, or pressing a button that sends it again, is enough. With `Skip_Same_PC` on (in the Global tab, **Don't resend the same PC**), a Program Change is not sent when its channel is already on that program, nor its Bank Select: the program last selected on the channel, by a PC command, a bank's enter list, a next or previous preset button or the computer over USB, and the Bank Select last sent on it, when the command has one.

When you do want the preset reloaded, to drop the changes made to it on the device, tick **Force** on that PC (`KeyMode` `Y`): it always goes out. Force does not go with `BankSelectHighByte`.

If you also change presets on the device itself, its own footswitches or front panel, the pedal does not know: a PC to the program it last sent would then be left out. Leave `Skip_Same_PC` off in that case, or put Force on the buttons that matter.

In the demo `Skip_Same_PC` is on: bank 3 selects program 0 as it is entered, and not again when you come back to it; P 1 sends program 1 once however often it is pressed, and P 0 has Force, so it reloads program 0 at every press.

<details><summary>Under the hood</summary>

Needs firmware 1.27. `Skip_Same_PC` is bit 2 of global byte 6, beside `USB_MIDI_Thru` and `USB_Ports`; Force is the PC's Bank Select MSB byte set to `0x85`, which says no MSB as any byte from `0x80` does, so firmware before 1.27 sends it as a plain PC. Nothing is remembered across a power cycle, so the first PC on a channel always goes out.

</details>

### Control Change

`Channel` is the channel, `Number` the controller, `OnValue` the value sent on the press, 0–127, and `OffValue` the value sent on the release, or when a toggle is switched off. With `Toggle` set to `Y` the button alternates between the two on successive presses, and its LED shows which. A CC ignores `Duration`. Leave `OffValue` empty for a CC that has no off value and only ever sends `OnValue`.

#### A random value

A delay mix or a filter that lands somewhere new on every press. Tick **Random** on a `CC` (`KeyMode` `Y`): going on, it sends a random value from its `OffValue` to its `OnValue`, both included, a new one each time; going off, on the release or when a toggle is switched off, it sends `OffValue` as ever. With no `OffValue` the range starts at 0 and nothing goes out on the release, so the value stays where it landed.

Under a [`Ramp`](#cc-ramps) it glides to the random value instead, and on the way off glides back to `OffValue` from wherever it got to: hold the button and the sound wanders off, let go and it slowly comes back. A [`Value`](#values-and-conditions) can be set at random too.

<details><summary>Under the hood</summary>

Random is the top bit of the CC's `OnValue` byte, which a CC's value never uses. Older firmware does not know it and sends that byte as it is, out of range: update the pedal before using it.

</details>

*Firmware 1.56 or later.*

### Notes

`Channel` is the channel, `Number` the note and `Velocity` its velocity, 0–127; empty is 0, which most instruments take as silence, so the configurators start a new note at 100. The note is let go with a Note Off on the release, after `Duration` if one is set, in steps of 10 ms up to 1.27 s even if the button is still held, or on the next press with `Toggle`.

### Pitch Bend

`Channel` is the channel and `OnValue` the bend, −8192 to 8191. The bend goes back to the centre on the release, after `Duration` if one is set, or on the next press with `Toggle`, in the same way as a note.

### NRPN and RPN

Some synths, effects and plugins keep most of their parameters beyond the 128 CCs, behind NRPNs (Non-Registered Parameter Numbers), and every synth has a few RPNs (Registered), such as its pitch bend range. `CommandType` `NRPN` turns the `CC` command right below it into one: `Number` is the parameter, 0–16383, as the device's manual lists it, and the CC keeps the rest, its `Channel`, its `OnValue` and `OffValue` and its `Toggle`. The CC's own `Number` is not used.

| `KeyMode` | Sends |
|---|---|
| `NRPN`, or empty | An NRPN |
| `RPN` | An RPN: 0 is the pitch bend range in semitones, 1 fine tuning, 2 coarse tuning |
| `NRPN 14-bit`, `RPN 14-bit` | The same, with the value's low half on CC 38 as well, for a device that reads 14 bits: 0 stays 0 and 127 becomes 16383 |

- A manual that gives the parameter as two numbers, MSB and LSB, means MSB × 128 + LSB: MSB 3, LSB 10 is 394.
- Each value goes out as the parameter (CC 99 and 98, or 101 and 100 for an RPN), the value on Data Entry (CC 6), and then the null RPN (CC 101 and 100 at 127), so that a stray Data Entry later cannot change the parameter by mistake.
- It works as the CC would: a value on the press, the `OffValue` on the release or when a toggle goes off, nothing when `OffValue` is empty. The global channel and an `If` above work as usual.
- Like a `Ramp`, an `NRPN` only reaches the command right below it, so a `Chan`, `Ramp`, `LFO` or `Seq` cannot also sit on that CC.

In the demo, holding UP and DOWN in bank 9 sets the bend range to 12 and to 2 semitones (RPN 0), and holding HOLD toggles NRPN 1000 between its top and bottom in 14 bits.

<details><summary>Under the hood</summary>

Stored by the low nibble of the empty command type, 15, with the kind in bits 4–6 of byte 1 (1 for RPN, 2 for 14 bits) and the parameter in bytes 2 (low 7 bits) and 3 (high 7 bits). Firmware before 0.86 ignores it and sends the CC below as a plain CC, so update the firmware first.

</details>

*Firmware 0.86 or later.*

### Channel Pressure

Aftertouch for the whole channel, which many synths route to vibrato, the filter or the volume. `CommandType` `Pressure` behaves like a CC without a number: `Channel`, `OnValue` sent on the press (127 when empty), `OffValue` on the release or when a toggle goes off (empty sends nothing), and `Toggle`. A `Chan` above it works as it does for any command, and **Learn** in the configurator picks it up from a keyboard.

In the demo, holding BLIP in bank 9 sends a pressure of 100 while held.

<details><summary>Under the hood</summary>

The same low nibble 15, kind 4 in bits 4–6 of byte 1, whose low nibble is the channel and top bit the toggle; bytes 2 and 3 are the On and Off values. Firmware before 0.86 ignores it.

</details>

*Firmware 0.86 or later.*

### Start and Stop

`Start` and `Stop` take no fields: they send MIDI Start (0xFA) and Stop (0xFC), to set a drum machine or a sequencer going and stop it again. For the pedal's own MIDI clock, see [Tap tempo](07-tempo.md#tap-tempo).

### Custom SysEx

For a device that is only controllable through SysEx. `CommandType` `SysEx` sends one of the sixteen messages stored in the configuration's [`SysEx_Strings`](#sysex_strings); `Number` says which, 0 to 15.

*Firmware 0.13 or later.*

#### A value in the message, and the Roland checksum

Gear that takes most of its parameters only by SysEx, a Boss Katana, a Valeton GP-5, a Zoom, needs the value inside the message, and Roland and Boss gear a checksum after it that changes with the value. Write `VV` in the string where the value goes and `CS` as its last byte, and the pedal fills both in as it sends:

```
41 00 00 00 00 33 12 60 00 06 39 VV CS
```

- A `SysEx` command's `OnValue` is its value, 0–127 (empty for 0).
- With `KeyMode` `Value`, the `SysEx` command takes the values of the `CC` or `CCInc` command right below it instead, like an [NRPN](#nrpn-and-rpn): the CC's `OnValue` on the press and its `OffValue` on the release or when a toggle goes off, a `CCInc`'s steps, held repeats included. The CC's own number and channel are not used, and no CC goes out.
- An expression pedal can sweep it: set its **Output** to `SysEx` and the string's number, see [Expression pedals](08-expression.md#a-sysex-parameter).
- `CS` is the Roland checksum: the sum of the address and data bytes, the bytes after the command byte `12` (DT1, or `11`, RQ1), brought to a multiple of 128. So the string must start `41`, Roland's maker ID.

In the demo, bank 8 sends string 3 on long presses: SX64 on 1 with the value 64, SX/T on 2 toggling between 127 and 0 through a CC, and SX+ on 3 stepping it up 16 at a time through a CCInc.

<details><summary>Under the hood</summary>

`VV` is stored as the byte 0x80, and `CS` as 0x80 plus the place in the string where the sum starts, which the tools work out when packing; the firmware fills them in when it sends. A `SysEx` command keeps its value in byte 2, and `Value` is a low nibble of 1 in byte 0. Firmware before 1.30 sends 00 for `VV`, a wrong checksum, and a `Value` command as the string and the CC below as a CC, so update the firmware first.

</details>

*Firmware 1.30 or later.*

### SysEx_Strings

The messages themselves, edited in the configurator's **SysEx** tab, which shows the byte count, or a warning, as you type.

- In the CSV the section is optional: sixteen rows, each with an `Index`, 0–15, and its `Bytes`.
- Write the bytes in hexadecimal as the device's manual shows them, separated by spaces or commas, with or without a `0x` in front.
- The leading `F0` and trailing `F7` are optional: they are added when sending.
- Up to 23 data bytes, each `00`–`7F`, or `VV` where a value goes and `CS`, last, a Roland checksum: see [A value in the message](#a-value-in-the-message-and-the-roland-checksum).
- A line that cannot be read is stored empty, and a command that points at it sends nothing, rather than a malformed message.

### Driving a recorder or a sequencer

The transport of a DAW, a hard disk recorder or a drum machine, from your foot. `CommandType` `MMC` sends a MIDI Machine Control message to every device on the wire.

`KeyMode` is the action:

| `KeyMode` | What it does |
|---|---|
| `Play` (or empty), `Stop`, `Pause` | The transport |
| `Record`, `RecordExit` | A record strobe, the punch in, and the punch out |
| `FastForward`, `Rewind` | Wind forward or back |
| `Locate` | Go to the time in `OnValue`, in seconds from the start, up to 16383 (4h33m) |
| `DeferredPlay`, `Chase`, `Eject`, `Reset` | The rest of the MMC set |

A `Locate` goes out as a timecode of hours, minutes and seconds with the frames at zero, so `3725` is 1:02:05. MMC is one way here: nothing comes back, and the pedal does not follow a recorder's position.

<details><summary>Under the hood</summary>

Stored like a `Wait`, by the low nibble of the empty command type, 7, with the MMC command byte in byte 1 and the seconds in bytes 2 and 3. Older firmware ignores it.

</details>

*Firmware 0.50 or later.*

### Song Select and Song Position

To pick what a drum machine or a hardware sequencer plays. `CommandType` `Song`:

- `KeyMode` `Select` sends a Song Select (0xF3) with the song number in `OnValue`, 0–127: the song, pattern or sequence to play.
- `KeyMode` `Position` sends a Song Position Pointer (0xF2) instead, `OnValue` being where in the song to start, counted in sixteenth notes: 16 to a 4/4 bar, 0 for the top. A device usually waits there for the next Start or Continue.

Neither message belongs to a MIDI channel, so there is no `Channel` to set. Put a `Select` in a bank's commands on entry and the recorder follows your setlist.

<details><summary>Under the hood</summary>

Stored by the low nibble of the empty command type, 8: byte 1 says which message, bytes 2 and 3 the value. Older firmware ignores both, as it does an `MMC`.

</details>

*Firmware 0.50 or later.*

### Panic

For the stuck note or runaway sound in the middle of a set. `CommandType` `Panic` takes no fields and sends All Sound Off (CC 120) and All Notes Off (CC 123) on all sixteen channels.

It does not reset toggle states or controllers, but it does stop every [CC ramp](#cc-ramps), every [LFO](07-tempo.md#tempo-synced-lfo) and [step sequence](07-tempo.md#step-sequencer), and every [Tap Out](07-tempo.md#tapping-a-devices-tempo). A long press is a good place for it, where it cannot be hit by accident; the demo puts it on a long press of STOP in the tempo bank.

<details><summary>Under the hood</summary>

The 32 messages go out packed into two USB packets.

</details>

*Firmware 0.21 or later.*

## Stepping values

### Relative CC

For setting a parameter with your foot: a button that nudges a CC up or down a step on each press, instead of sending a fixed value. `CommandType` `CCInc`:

| Field | Meaning |
|---|---|
| `Number` | The CC |
| `OnValue` | The value it starts from at power on |
| `OffValue` | The step |
| `KeyMode` | The direction: `Up` or `Down`, or `Up Repeat` or `Down Repeat` to keep going while held (see [Repeat while held](#repeat-while-held)) |
| `Toggle` | `Y` to wrap round past the ends instead of stopping at 0 and 127 |

The running value lives in memory, one per command slot, whether in the short, long or double press list, and goes back to the start value when the pedal is switched off. Before firmware 0.82 a `CCInc` in a double press list started from its first value on every press.

*Firmware 0.13 or later.*

### Next and previous preset

A button that steps the Program Change up or down from wherever the device is. `CommandType` `PCInc` sends a Program Change one step on from the program last selected on its channel: whatever was sent last on the channel, by any PC command, by the commands of a bank being entered, or by the computer over USB. So the button always moves on from where the device really is; before anything has been sent it counts as program 0.

| Field | Meaning |
|---|---|
| `Channel` | The channel |
| `KeyMode` | The direction: `Up` or `Down`, or `Up Repeat` or `Down Repeat` to keep going while held |
| `OffValue` | The step, 1 when empty |
| `Number` | The last program of the range, 0 to 127, 127 when empty; a Line 6 HX Stomp, for instance, has 0 to 125 |
| `Toggle` | `Y` to wrap round at the ends instead of stopping there |

- The last program is shared, so a Next and a Previous button work as a pair.
- It is not kept across a power cycle.
- No Bank Select is sent.
- The new program shows on the display for a moment, by its [preset name](09-the-display.md#preset-names) when it has one, otherwise as `PC 6`. A label `$N` keeps it there ([Live values](09-the-display.md#live-values)).

The demo puts PREV and NEXT on C and D of the program change bank, which sends PC 0 when entered.

#### Back to the preset before

`KeyMode` `Back` sends the program the channel was on before the last one, whichever command or bank or computer sent them, and the two then swap places: pressed again, it goes forward again. From preset 3 to the solo's preset 9 and Back is 3; Back again is 9. Before two different programs have gone out on the channel it sends nothing. Step, last program and wrap do not count.

Hold a switch for the solo's preset and let go to come back to the one you were on, whichever it was: give the button a toggle with **Momentary when held** ([Latch or momentary](05-buttons.md#latch-or-momentary)), then `If` `Button on` that same button above a `PC` for the solo, and `If` `Button off` it above a `PCInc` `Back`. Held, it plays the solo's preset until you let go; a tap latches it, and the next tap goes back. The toggle can be a CC the device ignores, or the solo's boost.

An `If` can also ask which program a channel is on: see [Values and conditions](#values-and-conditions).

<details><summary>Under the hood</summary>

Stored as a PC whose Bank Select MSB byte, where 0x80 and above already meant none, holds 0x81 for up or 0x82 for down; the step is in byte 1 and the last program in byte 3, with its top bit for wrapping. `Back` is a step of 0, which the tools never write otherwise; older firmware takes it as a step of 1 up.

</details>

*Firmware 0.31 or later; `Back` 1.48 or later.*

### Repeat while held

Like a key on a computer keyboard: hold the button and it keeps going. With `KeyMode` `Up Repeat` or `Down Repeat`, a `CCInc` or `PCInc` command, or a `Tap` stepping the tempo, fires once on the press, again after half a second, then every 200 ms, each gap a quarter shorter than the one before, down to one every 50 ms. A CC value can cross its whole range in about three seconds with a step of 2, while a tap still moves it a single step.

- Only the repeating commands of the list fire again, and they skip any `Wait`.
- A repeat that has hit an end and cannot move any further sends nothing, so a held button does not keep resending 127.
- Holding a button that has long press commands makes a long press, so its short list cannot repeat. Its long press list can, and so can a double press list while the second press is held.

<details><summary>Under the hood</summary>

Stored as the top bit of the step byte for `CCInc`, and as the markers 0x83 for up and 0x84 for down, in place of 0x81 and 0x82, for `PCInc`. Older firmware ignores the repeat on `CCInc`, but sends a repeating `PCInc` as an ordinary, wrong, Program Change, so update the firmware first.

</details>

*Firmware 0.35 or later.*

## Computer keys

These go to the computer over USB as a keyboard would, not as MIDI, so they work in any program without MIDI mapping.

### Keyboard keys

`CommandType` `Key` presses a key of a computer keyboard: to turn a page in a score, start a recording, or anything a program has a shortcut for.

| Field | Meaning |
|---|---|
| `OnValue` | The key: a single character (`a`, `7`) or one of `enter`, `esc`, `tab`, `space`, `backspace`, `minus`, `equal`, `leftbr`, `rightbr`, `backslash`, `semicolon`, `quote`, `grave`, `comma`, `dot`, `slash`, `f1`–`f12`, the arrows `up`, `down`, `left`, `right`, and `home`, `end`, `pageup`, `pagedown`, `delete`. Empty: the modifiers alone |
| `Number` | The modifiers, added up: 1 Ctrl, 2 Shift, 4 Alt, 8 Cmd/Win, so 3 is Ctrl+Shift |
| `KeyMode` | `Normal` taps the key, held for `Duration` if set. `Down` presses it and leaves it pressed, also when the foot rises (with no `Duration`, from firmware 1.68), `Up` releases it, both after waiting `Duration`, so one button can build a combination across several slots. The wait holds back the commands below it, like a [`Wait`](#pauses), while the rest of the pedal keeps going |
| `Toggle` | `Y` holds the key until the next press |

### Media keys

`CommandType` `Media` sends one of the keys a keyboard's media buttons send, so it works in any player or DAW.

- `OnValue` is one of `play_pause`, `play`, `pause`, `stop`, `next`, `prev`, `record`, `fast_forward`, `rewind`, `eject`, `mute`, `vol_up`, `vol_down`, or a raw usage number (`0xE9`).
- The key is pressed on the press and released on the release; held for `Duration` if one is set; or held until the next press with `Toggle`.
- `Number` and `Channel` are not used.

*Firmware 0.10 or later.*

**Mouse clicks.** `OnValue` can also be `left_click`, `right_click`, `middle_click`, `mouse_back` or `mouse_forward`: a mouse button instead of a key, for a sheet-music app that turns the page with a click, OBS, a presentation, or the browser's back and forward. The click goes where the pointer is; the pedal does not move it. The button is pressed and released as a media key is, so with `Toggle` it stays held until the next press, a drag, and while it is held an expression pedal on [`Wheel`](08-expression.md#scrolling-on-the-computer) still scrolls. Letting go of one button lets go of every button and media key the pedal holds. Older firmware sends them as unknown media keys, which the computer ignores. *Firmware 1.45 or later.*

## Channels

### One channel, or several

Two settings cover a rig that does not live on the channel the configuration was written for.

**Everything on one channel.** `Global_Channel`, in the [global settings](12-configuration-file.md#global_settings), moves everything: while it is set to a channel, every message the pedal sends goes out on it, whatever each command stores, the expression pedals included. A configuration written for channel 1 then drives a device listening on channel 9 without touching a single command.

**One command on several channels.** `CommandType` `Chan` goes the other way, for one command: it names channels in `Channel`, as `1 2 3` or `1-3`, and the command right below it is sent once on each of them. One press mutes three devices, or three amps change patch together.

- Naming channels is on purpose, so a `Chan` beats the global channel: a `Chan 3` above a command keeps it on channel 3 while the rest of the configuration moves.
- Like a `Ramp`, a `Chan` only reaches the command directly below it. An empty command, or one turned off, in between stops it.
- Its channels do not reach a `Ramp`, `LFO` or `Seq` below it: those send on the CC's own channel, or on the global channel. The outputs it picks are not passed on either; put the `Chan` in their place, as below.
- It counts for the release too, so a momentary CC goes off on every channel it went on.

In the demo, holding A in bank 11 mutes channels 1, 2 and 3 with one CC.

<details><summary>Under the hood</summary>

`Chan` is stored by the low nibble of the empty command type, 9, with the sixteen channels as a bit each: byte 2 for channels 1–7, byte 3 for 8–14 and the two low bits of byte 1 for 15 and 16. The global channel is byte 41 of the global settings, 0 meaning off. Older firmware ignores both a `Chan` and the setting.

</details>

*Firmware 0.51 or later.*

### USB, DIN or both

Every message goes out on USB and on the DIN output at once. With a computer on USB and an amp on the DIN cable, that is one message too many: the computer gets the amp's Program Change, the amp gets the notes meant for the computer, and a DAW that passes its MIDI through to the amp sends it all a second time.

The same `Chan` command picks the output of the command right below it, with `KeyMode`:

| `KeyMode` | The command goes out on |
|---|---|
| `Both`, or empty | USB and DIN, as always |
| `USB` | USB alone |
| `DIN` | the DIN output alone |

`Channel` may stay empty: the command then keeps its own channel and only the output changes. With channels in it, the command goes out on each of them, on that output alone.

- It counts for the release too, and for a note's or a bend's `Duration`: the Off goes where the On went.
- Everything the pedal sends can be sent to one output this way: PC, CC, notes, bends, SysEx, MMC, Song, Start, Stop and Panic.
- A `Ramp`, `LFO`, `Seq` or `Exp` above the command sits in the place the `Chan` would take, so the CC they drive goes out on both.
- MIDI coming from the computer and passed through to DIN, and the MIDI clock, go out as ever.

In the demo, holding P 0 in bank 3 changes the amp to program 10 on DIN, and tells the computer with CC 70 on USB.

<details><summary>Under the hood</summary>

Bits 2 and 3 of the `Chan` command's byte 1: 0x04 turns USB off, 0x08 the DIN output. A `Chan` naming no channel only chooses the output. Firmware before 0.84 ignores the bits and sends such a command on both outputs.

</details>

*Firmware 0.84 or later.*

#### A whole channel to one output

In most rigs the output follows the device: channel 3 is the amp on the DIN cable, channel 10 the computer on USB. Rather than a `Chan` above every command, say it once: **Output by channel**, at the end of the configurators' Global tab, picks `Both`, `USB` or `DIN` for each of the sixteen channels. When the configuration is written to the pedal, the tools put a `Chan` with that output, and no channel, above every command on such a channel: `PC`, `CC`, `Note`, `PB`, `Pressure`, `CCInc` and `PCInc`, in every list, the buttons', the banks', the bank switches' and the [power on list](04-banks.md#at-power-on)'s.

- A command with a `Chan` of its own keeps it, so one command can still go its own way: a `Chan` with `Both` sends it on both.
- With [`Global_Channel`](#one-channel-or-several) set, every command goes out on that channel, so its output is what applies.
- A command driven by a `Ramp`, `LFO`, `Seq`, `Tap`, `Exp`, `NRPN` or a `SysEx` taking its value has that command in the place of the `Chan`, and goes out on both, as above.
- Each `Chan` is a command: a list that would go past its ten commands is not written, and the configurator says which one; give one of its commands a `Chan` of its own, or make room.
- The pedal does not keep the table, only the `Chan` commands it made: a configuration read back from the pedal has them written out, and the table empty. The expression pedals, the MIDI map and the clock are not changed.

In the CSV it is the `Channel_Ports` section, one row for each channel not on both:

```
* Channel_Ports
Channel,Port
3,DIN
10,USB
```

The tools only; the firmware needs no change, the `Chan` commands work on 0.84 or later.

## Shaping a list

These send nothing themselves: they change when, whether or how the commands around them go out.

### Pauses

For the device that drops a Control Change arriving right behind a Program Change, or a chain the other end cannot swallow at once. `CommandType` `Wait` pauses the commands that follow it in the list; `Duration` is the pause in milliseconds, in steps of 10, up to 2550.

- The pedal does not stop to count: the rest of the list is picked up once the time is up, and meanwhile other buttons, the expression pedals and the display keep working.
- A button released while its list is still waiting has its release, the note off or the momentary off, held back until the list finishes, so nothing is switched off before it has been sent.
- Pressing the same button again first sends whatever was left, without its pauses.
- Pauses work in every list: short, long and double press, a bank's commands on entry, and the bank switches.
- Four lists can be waiting at once, which is more than a foot can start; beyond that the pauses are skipped rather than queued.

<details><summary>Under the hood</summary>

Older firmware sends the rest of the list without pausing.

</details>

*Firmware 0.30 or later.*

### On the beat

For the looper, the delay freeze or the backing track that has to start exactly on the downbeat, and has no quantize of its own. `CommandType` `Wait` with `KeyMode` `Beat` holds the commands below it back until the next beat; with `KeyMode` `Bar`, until the first beat of the next bar, `Number` being how many beats a bar has: empty for 4, 3 for 3/4, 8 for two bars of 4/4. Press any time in the bar before, and the looper starts on the one.

With `KeyMode` `Count` it is a count-in: like `Bar`, but never less than a whole bar away, and the display counts the beats down in large type where the bank's name was, `IN 4`, `IN 3`, `IN 2`, `IN 1`, then the list goes on the one. Pressed on the first beat of a bar, the count is that bar; pressed later in the bar, it is the rest of that bar and the next, so `IN 6` to `IN 1` on the third beat of 4/4. `Number` is the beats in a bar, as for `Bar`. It counts with no clock running too, on the beat the tap LED flashes, so tap the tempo in, hold the button and play on the one. It shows whether or not [`Beat_Counter`](07-tempo.md#bar-and-beat-on-the-display) is on.

- The beat is the one the tap LED shows: the host's clock while the pedal [follows it](07-tempo.md#following-the-hosts-clock), the pedal's own clock while it runs, and otherwise the tempo running on from the last tap.
- Bars are counted from the first beat after a Start, the host's or the pedal's own. With the host's clock, a Continue picks up from the last Song Position the host sent, so bars stay in step with the song. With no clock running, the first tap of a new tempo is the first beat of a bar.
- A press up to 40 ms after a beat that begins a bar (or any beat, for `Beat`) counts as on it, and the list goes at once, rather than a whole bar later.
- Everything else is as with a pause: the pedal keeps going while it waits, a release is held back until the list has gone, and pressing the same button again sends what was left at once.
- Should the clock stop while a list waits, the list goes: at once when the host's clock goes away, or a beat late at most should it stall.

In the demo, holding TREM in bank 6 sends CC 21, a looper's record, on the first beat of the next bar; holding CLK sends it after a count-in of a bar of 4.

<details><summary>Under the hood</summary>

A `Wait` on the beat keeps the beats in byte 3, 1 for `Beat`, and 0 in byte 2, its time, or 1 for `Count`. Firmware before 0.85 reads it as a pause of no time and sends the list at once; 0.85 to 0.87 take a `Count` for a `Bar`. The on-pedal editor shows it by name and leaves it alone.

</details>

*Firmware 0.85 or later; `Count` 0.88 or later.*

### CC ramps

A volume swell or a slow filter sweep from a single press. `CommandType` `Ramp` turns the `CC` command right below it into a ramp: instead of jumping to its value, the CC walks there over `Duration` milliseconds, in steps of 10, up to 655350, almost 11 minutes.

- On the press it walks to `OnValue`; on the release, or on the press that switches a toggle off, it walks back to `OffValue`.
- It starts from the command's other end, `OffValue` on the way up and `OnValue` on the way down, so a swell sounds the same every time.
- With **From** (`OffValue`) on `Current` it starts from the last value the pedal sent on that channel and CC instead, by an expression pedal or another button: the volume goes on from where your foot left it, on the way up and on the way back. With nothing sent there yet since power on, it starts from its usual end. *Firmware 1.65 or later*; older firmware starts from the usual end.
- A CC with no off value starts from 0, and stays where it got to on the release.
- Starting a ramp on a channel and CC that is still ramping picks up from where that one got to, so pressing a toggle again halfway turns it round without a jump.
- The pedal does not stop while a ramp runs: switches, expression pedals and other ramps keep working. A `Wait` below the CC can hold the rest of the list back until the ramp has finished.
- It always ends on the exact value.
- Eight ramps can run at once; beyond that a CC goes straight to its value.
- `Panic` stops every ramp.
- A [Random](#a-random-value) CC glides to its random value, and back from where it got to.
- A `Ramp` above anything but a CC is ignored.

<details><summary>Under the hood</summary>

A ramp sends a message at most every 5 ms, and only when the value changes. Older firmware ignores the `Ramp` and sends the CC as usual.

</details>

*Firmware 0.34 or later.*

### Changing an expression pedal's target

One pedal as the wah, then the volume, then a parameter. `CommandType` `Exp` changes what an expression pedal sends.

| Field | Meaning |
|---|---|
| `OnValue` | The pedal, 1 or 2 |
| `KeyMode` | `CC` sends it to the CC in `Number`, on `Channel` or, left empty, on the pedal's own channel. `Off` silences it. `Own` gives it back what it sends in this bank. `Speed` makes it set the [speed of the LFOs and sequences](08-expression.md#speed-of-the-lfos-and-sequences) (firmware 0.70). `Add` makes it send [one more CC](#one-pedal-to-several-ccs) as well (firmware 0.83). `Wheel` and `Arrows` make it [scroll on the computer](08-expression.md#scrolling-on-the-computer) (firmware 0.95). `Loop` [records how it moves and loops it](#looping-a-pedal-movement) (firmware 1.55) |
| `Toggle` | `Y`: only while the button is on |

- It lasts until another `Exp` for the same pedal, or a bank change.
- It wins over the bank's [`BankExpression_Settings`](08-expression.md#bankexpression_settings), even over a bank that silences the pedal, while the output range stays the bank's.
- As a toggle, switching the button off gives the pedal back its own target: a button with `Exp 1 CC 7` as a toggle turns the wah pedal into a volume pedal and back, with the LED showing which.
- The pedal switches over on its next movement, as on a bank change, so the volume does not jump to where the wah was left.
- On entering a bank the pedals start from that bank's own targets, and then any toggling `Exp` on a button of the bank that is on takes effect again, so the pedals always match the LEDs, also after switching the pedal off and on.
- While an `Exp` has a pedal somewhere else, its [auto-engage](08-expression.md#auto-engage) leaves its button alone.

<details><summary>Under the hood</summary>

Like `Wait`, an `Exp` is marked by the low nibble of the empty command type, 5; byte 1 is the pedal with the toggle bit, byte 2 the CC, 0x80 for Off, 0x81 for Own, 0x82 for Speed, 0x83 for Add, 0x84 for Wheel, 0x85 for Arrows or 0x86 for Loop, and byte 3 the channel, 0 for the pedal's own, or for Loop the length, an index into the LFO's divisions. Older firmware ignores it.

</details>

*Firmware 0.42 or later.*

#### One pedal to several CCs

One sweep of the foot moving several things: the delay mix up while the reverb mix comes down, volume and wah together, a morph from one sound to another. An `Exp` with `KeyMode` `Add` goes right above a `CC`, like a [`Ramp`](#cc-ramps) or an `LFO`, and turns that `CC` into one more thing the pedal sends:

| Field | Meaning |
|---|---|
| `OnValue` of the `Exp` | The pedal, 1 or 2 |
| `Toggle` of the `Exp` | `Y`: only while the button is on |
| `Channel` and `Number` of the `CC` | Where it goes |
| `OffValue` of the `CC` | What it sends with the pedal at the heel; empty is 0 |
| `OnValue` of the `CC` | And at the toe |

- The `CC` is not sent by the press: the pedal sends it from then on, besides whatever it sent already.
- An `OffValue` above the `OnValue` runs it the other way, down as the pedal goes up.
- Up to three per pedal. The same CC and channel added again takes the new range.
- They keep going when the pedal's own target is `Off`, so an `Exp` `Off` above them leaves the pedal sending only these.
- They follow the pedal's curve with 7 bits, whatever its `Output`.
- Like any `Exp`, they last until the bank changes, start with the next movement of the pedal so nothing jumps, and a toggling one stops when its button goes off.
- Put them in a bank's [enter list](04-banks.md) and they belong to that bank; they are set again after switching the pedal off and on in it, although the rest of the enter list is not sent again.

A crossfade on pedal 1, in bank 2's enter list:

| | CommandType | OnValue | Channel | Number | OnValue | OffValue |
|---|---|---|---|---|---|---|
| A | `Exp` `Add` | 1 | | | | |
| B | `CC` | | 1 | 30 | 127 | 0 |
| C | `Exp` `Add` | 1 | | | | |
| D | `CC` | | 1 | 31 | 0 | 127 |

CC 30 goes up from 0 to 127 as CC 31 comes down from 127 to 0, and the pedal still sends its own CC too.

*Firmware 0.83 or later.*

#### Looping a pedal movement

A wah that keeps rocking, a filter that opens over two bars, a volume swell on every beat, while both feet are free. An `Exp` with `KeyMode` `Loop` records how the pedal moves and then plays it back round and round, in time:

| Field | Meaning |
|---|---|
| `OnValue` | The pedal, 1 or 2 |
| `Number` | How long the loop is, a note division as an LFO's: `1/16T` to `4/1`, `1/1` being a bar of 4/4, `2/1` two and `4/1` four. Empty for `1/1` |
| `Toggle` | `Y`: the loop plays while the button is on, and switching it off gives the pedal back to the foot |

- Recording starts on the next beat and lasts the length; move the pedal meanwhile as you want it to go. What you play is heard as usual while it records.
- Then the pedal plays it back by itself, round and round, as if your foot did it: through its curve, its target, an `Exp` `Add`'s CCs, its toe and heel switches and its auto-engage. Your foot is ignored meanwhile.
- The loop keeps the beat: a new tap or the computer's clock speeds it up or slows it down, as it does the LFOs.
- Each press records anew; as a toggle, the press that switches the button off stops the loop instead. A `Panic` stops it too.
- The display says `EXP1 REC` on the press, `EXP1 LOOP` when it starts playing back, and `EXP1 LIVE` when it stops.
- It goes on through a bank change, as an LFO does. Entering a bank, or switching the pedal on, never starts one: only a press records.
- One loop per pedal, up to four bars, a reading every 24th of a beat. Nothing is kept across a power cycle.

You can try it without a pedal on the jack: the configurators' virtual pedal is recorded like a foot.

*Firmware 1.55 or later*; older firmware ignores it.

### Values and conditions

One button that does different things depending on another — a shift layer without a second bank — or a counter that walks a set of patches one press at a time.

**Values.** The pedal keeps eight values of its own, 0 to 127 each, all zero when it is switched on. `CommandType` `Value` changes one:

| Field | Meaning |
|---|---|
| `Number` | Which value, 1 to 8 |
| `KeyMode` | `Set` it to `OnValue` (also when empty), `Add` that much, or `Sub`tract it |
| `OnValue` | The amount |
| `OffValue` | The highest it goes, 127 when empty. Adding past it starts again at zero; taking away past zero starts again at it |

So `Add 1` with a top of 2 counts 0, 1, 2, 0, 1… on successive presses. `KeyMode` `Random` sets it to a random value from `OnValue` to `OffValue` (127 when empty), both included: `Random` 0 to 3 above a `Use` and a `PC` loads one of four patches at random (firmware 1.56; older firmware takes it as `Set`). `KeyMode` `Tempo` sets it from the tempo: 0 at `OnValue` BPM, 127 at `OffValue` BPM, in proportion between them and held at 0 or 127 outside; a `Use` and a `CC` below send it, for a delay with a CV input ([the tempo as a CC value](07-tempo.md#the-tempo-as-a-cc-value); firmware 1.61). The values are not part of the configuration and are not saved: they are what a button remembers within a gig, and the tools report them with the rest of the pedal's state.

**Using a value.** With `KeyMode` `Use`, a `Value` command changes nothing, but puts its value into the command right below it, as that command goes out:

| Field | Meaning |
|---|---|
| `Number` | Which value, 1 to 8, or `Bank` or `Setlist`, below |
| `OnValue` | What to add to it, −64 to 63; empty is 0. The sum stays within 0–127 |
| `OffValue` | Where it goes: `Number` (the default) is a `PC`'s program, a `CC`'s controller or a note; `Value` a `CC`'s `OnValue`, a note's velocity or a `SysEx` command's `VV`; `Off` a `CC`'s `OffValue` |

So one button counts with `Add 1` and a top of 3, and another sends `PC` 10, 11, 12 or 13 with `Value 1, Use, 10` above a `PC`: which guitar is in hand, or which song, chooses the patch a press loads, with no chain of `If`s. A momentary note sends its note off on the same note, worked out again on the release; one with a `Duration`, on the note it was played with (before firmware 1.68 that one could stay on). A `Chan` or an `If` may stand above or below the `Use`; a command moved by a `Ramp`, `LFO`, `Seq` or `Exp` `Add` keeps its own values. *Firmware 1.53 or later*; older firmware takes `Use` as `Set`, which changes the value instead.

**The bank as a value.** With `Bank` in `Number` (**Value** in the configurator), a `Use` puts in the number of the bank the command is in, 0 to 31, instead of a stored value; with `Setlist`, the song's place in the setlist, counted from 1. So one list, `Value Bank, Use` above a `PC`, loads program 5 in bank 5 and program 6 in bank 6, and [copies as it is to every bank](04-banks.md#the-same-list-in-many-banks). `OnValue` moves it: 10 sends program 15 in bank 5, and −1 with `Setlist` sends program 0 for the first song.

- `Setlist` is the place in the setlist being followed: 0 when the pedal does not follow one, or when the bank is not in it. A bank that is in it twice counts at its first place.
- In a list of a [page](04-banks.md#second-page), `Bank` is the page's own number and `Setlist` the place of the bank it was opened from.
- A note held while the bank changes is let go on the number it was played with.
- The sum stays within 0–127, and only a `Use` takes `Bank` and `Setlist`.

*Firmware 1.63 or later*; older firmware puts in value 1 for `Bank` and value 2 for `Setlist`.

**Conditions.** `CommandType` `If` holds back the command right below it unless its test holds. `KeyMode` is the test:

| `KeyMode` | Asks | Compared with |
|---|---|---|
| `Button on`, `Button off` | The toggle state of a button of the current bank | `Number`: the button, `1`–`4` or `A`–`D` |
| `Button on`, `Button off` | Whether the bank switch is physically held (on) or released (off) when the command runs | `Number`: `Bank Up` or `Bank Down` |
| `Value =`, `Value <>`, `Value <`, `Value >=` | The value in `Number`, 1 to 8 | `OnValue` |
| `Bank is`, `Bank is not` | Which bank the pedal is on | `OnValue`: the bank number |
| `Program is`, `Program is not` | The program last sent on `Channel`, by a `PC`, a `PCInc`, a bank being entered or the computer over USB | `OnValue`: the program, 0–127 |

To use Bank Up as Shift, set **Long press jumps** to 0 and leave its Long list empty. Choose **Button on → Bank Up** above the alternate command and **Button off → Bank Up** above the normal command. The condition follows the switch immediately. If the alternate command sends an Off value, release its button before lifting Bank Up to send the matching Off. A quick tap of Bank Up still navigates normally. The display can show what each button does meanwhile; see [Labels for a shift](05-buttons.md#labels-for-a-shift). Firmware 1.46; older firmware takes the test as always true.

With `Program is`, one global button does different things by patch: on the device's clean preset it sends the boost, on the lead preset the delay. Before anything has been sent on the channel no program is current, so `Program is` does not hold and `Program is not` does. Firmware 1.48; older firmware takes the test as always true.

- An `If` reaches only the command right below it, with whatever `Chan`, `Ramp`, `LFO` or `Seq` commands belong to that one.
- An `If` under another asks for both, so two tests can be required at once.
- Two `If` commands with opposite tests, each above a command of its own, are a one button either-or: hold the pedal's BOST toggle on and a button sends one CC, off and it sends another.
- A button's toggle state is its own: it still turns over on every press, and its LED with it, whether or not the `If` above its command let anything out.
- The test is made again when the button is let go, so a momentary command that was held back is not sent its off value either, and a test that became true while the button was down does not leave a device switched on for ever.

The demo's bank 11 has both: held, NUDG asks about BOST, and held, ALL5 counts round three program changes.

<details><summary>Under the hood</summary>

The two commands are marked by the low nibble of the empty command type, 11 for `Value` and 12 for `If`, so the layout is unchanged. `Use` is mode 3 in bits 4–5 of byte 1, byte 2 holds what to add plus 64 and byte 3 which byte of the command below takes the value, 1–3; bit 3 of byte 1 set takes the bank instead of a value, or its place in the setlist with bit 0 set too. `Random` is a `Set` and `Tempo` an `Add` with bit 6 of byte 1 set; for `Tempo` bytes 2 and 3 hold each BPM as (BPM − 30) / 2. Older firmware ignores a `Value` and, more to the point, ignores an `If` and sends the command below it anyway.

</details>

*Firmware 0.54 or later.*

### Macros

A command list stored once and called from many buttons. `CommandType` `Macro` runs another button's command list in place, where it stands:

| Field | Meaning |
|---|---|
| `OnValue` | The bank that button is in, 0 to 31 |
| `Number` | The button, `1`–`4` or `A`–`D` |
| `KeyMode` | Which of its lists to run: `Short`, `Long` or `Double` |

So the ten commands that put the whole band's rig where it belongs are stored once, on a button of a bank set aside for them, and every bank that wants them spends one command instead of ten. It is the one feature that gives configuration room back rather than taking it: four bytes wherever it is used instead of forty, which matters, the configuration block being all but full.

How the called list runs:

- As if its commands were written where the `Macro` stands, with the toggle state of the button that called it, on the release as well as on the press, so a momentary command inside a macro is still sent its off value when you let go.
- A `Wait` inside it pauses the whole thing, and the caller carries on where it left off once the pause is over.
- An `If` above a `Macro` holds back the whole of it, which is how one button runs one stored list or another. Anything else above it — `Chan`, `Ramp`, `LFO`, `Seq` — belongs to the command right below it and does not reach inside a macro.
- A macro can call a macro, up to four lists deep counting the button's own, and a list already running is never called again. A macro that names itself, or two that name each other, send what they can and stop rather than going round for ever: the call that would have been the fifth, or the one that would have gone round, is passed over and the rest of the list carries on.
- Macros work in a button's short, long and double press lists, in a bank's commands on entering and leaving it, and in the bank switches' lists.

Two things look only at the button's own list and do not follow a macro into another: `LED_Feedback` and the Kemper's answers, which light a button by matching the commands written on it, and the auto-repeat of a held `CCInc` or `PCInc`. Put those on the button itself rather than in a macro.

In the demo, holding 2 on HOME runs the list stored on bank 11's WAIT button, pause and all.

<details><summary>Under the hood</summary>

`Macro` is marked by the low nibble of the empty command type, 13, with the bank in byte 1, the button and list in byte 2 and 0 in byte 3, so the layout is unchanged. Older firmware ignores it and sends nothing in its place.

</details>

*Firmware 0.56 or later.*

### Pressing another button

`CommandType` `Button` works another button as your foot would: its toggle switches, its LED and its place on the display follow, and its own list is sent. A song's intro button switches the delay on and lights it; a preset change puts a button back to off without sending anything.

| Field | Meaning |
|---|---|
| `OnValue` | The bank that button is in, 0 to 31, or empty, or `This bank`, for whichever bank is showing |
| `Number` | The button, `1`–`4` or `A`–`D` |
| `KeyMode` | What to do, `Press` when empty, followed by `Long` or `Double` to work that list instead of the short press one: `On Long`, `Set Off Double` |
| `OffValue` | For `Go To` and `Set To`, the state, 1 to 10 (1 when empty) |

| `KeyMode` | What it does |
|---|---|
| `Press` | A press and release, exactly as by foot: the toggle switches and the list is sent |
| `On`, `Off` | The same, only when the button is not already on (or off), so pressing twice sends nothing the second time |
| `Set On`, `Set Off` | The toggle and the LED change and nothing is sent: for when the device already is where the button should say |
| `Back`, `Go To`, `Set To`, `Reset` | Move a [cycle button](05-buttons.md#cycle-buttons) to another of its states, see [below](#moving-a-cycle-button) |

How it goes:

- A button of the bank showing lights or darkens at once. One of another bank keeps its new state, and shows it when you get there.
- A press of a button in an [exclusive group](05-buttons.md#exclusive-groups) of the bank showing lets the others of its group go first, as by foot, and a [cycle button](05-buttons.md#cycle-buttons) sends its next state.
- `On`, `Off`, `Set On` and `Set Off` only reach a list with a toggle: a momentary button has no state to set, and is left alone. `Press` works on any.
- The list it sends cannot change the bank: its `Bank` commands are passed over. Nor can it work other buttons in turn: a `Button` inside it is passed over too, even after a `Wait`, so two buttons cannot press each other round and round.
- It is not a [`Macro`](#macros): a macro runs a list with the calling button's toggle, and lights nothing but the caller; a `Button` works the other button, with its own state. And unlike a [`Scene`](05-buttons.md#scenes) it reaches any bank, and any of a button's three lists.

In the demo, holding WAIT in bank 11 switches TGLS beside it on, and FX4 on the first song's second page (bank 31), each only if it is off.

<details><summary>Under the hood</summary>

`Button` is a `Macro` whose byte 3, always 0 before, is not: 1 `Press`, 2 `On`, 3 `Off`, 4 `Set On`, 5 `Set Off`. Byte 1 is the bank, 0x7F for the bank showing, and byte 2 the button in its low nibble and the list in the high one, as for a macro. Older firmware takes it for a `Macro` and runs that button's list in place.

The cycle actions set bit 6 of byte 3 (0x40), with the state from 0 in its low nibble, 0x0F for `Back` or 0x0E for `Reset`, and bit 5 (0x20) when it only moves the button: `Back` 0x4F, `Go To` 0x40 to 0x49, `Set To` 0x60 to 0x69, `Reset` 0x6E. Firmware before 1.51 ignores them.

</details>

*Firmware 0.73 or later.*

#### Moving a cycle button

A [cycle button](05-buttons.md#cycle-buttons) only goes forward, round and round: one press too many on stage and you go round all its states again. Four more `KeyMode`s of `Button` move it, from another button or from its own long press:

| `KeyMode` | What it does |
|---|---|
| `Back` | Sends the state before the one it is on, the last one from the first, and stays there |
| `Go To` | Sends the state in `OffValue`, and stays there |
| `Set To` | Puts it at the state in `OffValue` and sends nothing: the display shows that state's label, and the next press sends the one after |
| `Reset` | Puts it back before its first state and sends nothing, so its next press sends state 1 |

- They work the short press list, where the states are: the tools refuse them followed by `Long` or `Double`.
- A state past the last one is the last one.
- Its toggle is left as it is, and its exclusive group, when it is in one, as `Press` has it.
- On a button that does not cycle, `Back` and `Go To` send its list, and `Set To` and `Reset` do nothing.
- Song by song: a song's bank whose enter list holds a `Reset` (or a `Go To 1`) starts the amp's channel button from the top, whatever the last song left it on.

Say bank 11's D steps through the four channels of an amp: a long press on D with `Button`, `Number` `D`, `KeyMode` `Back` takes it back one channel when you went one too far, and button C with `Go To` and `OffValue` `1` goes straight to the clean channel.

*Firmware 1.51 or later.*

### Listening on another CC

`LED_Feedback` lights a toggle button when the CC it sends comes back. Many devices do not work that way: the pedal sends one CC to switch a block and the device reports the block on another, or reports 1 for on where the button sends 127. `CommandType` `Listen`, anywhere in the button's list, names what the device really reports:

| Field | Meaning |
|---|---|
| `Number` | The CC the device reports on |
| `OnValue` | The value it sends for on, 127 when empty |
| `OffValue` | The value it sends for off, 0 when empty |
| `KeyMode` | How the LED shows on: `Steady` (or empty), `Slow` blink, `Fast` blink or `Dim` |

A value arriving counts as whichever of the two it is nearer, so a device that reports 0 for on and 127 for off is understood too, and one that sends 100 for on with an `OnValue` of 127 still lights the button.

- The list's toggle then follows that CC alone: the CC the button sends, coming back, changes nothing.
- It is heard on the channel of the list's first toggling command, the global channel included, and on any channel for the Kemper's answers, which carry none.
- It works whether `LED_Feedback` is on or not. With it off, only the buttons with a `Listen` follow what arrives.
- Like `LED_Feedback`, it changes the state only, in every bank: the LED, the display cell and what the next press sends. Nothing is sent, so there is no loop.
- A `Listen` sends nothing and stands in no one's way: it can sit between a `Chan`, `Ramp`, `LFO`, `Seq` or `If` and the command they reach. It works in the short, long and double press lists; only the short press list has an LED.
- Several `Listen` commands in one list listen on several CCs, the last one that arrived counting.

#### A state for every value

A looper or a DAW reports more than on and off: recording, overdubbing, playing, stopped. Several `Listen` commands on the **same CC** give each state its own look: of all their `OnValue` and `OffValue`, the one nearest the value that arrived wins, and with it the LED's look. Three commands cover a looper that reports 0 stopped, 1 recording, 2 overdubbing and 3 playing:

| `Number` | `OnValue` | `OffValue` | `KeyMode` |
|---|---|---|---|
| 23 | 1 | 0 | `Fast` |
| 23 | 2 | 0 | `Slow` |
| 23 | 3 | 0 | `Steady` |

- The LED blinks fast (four times a second) while it records, slowly (once a second) while it overdubs, is lit while it plays and goes out at 0.
- `Dim` lights it at [`LED_Rest_Brightness`](12-configuration-file.md#global_settings), the level of a Reverse or AlwaysOn LED at rest, 100 % unless set lower: for a state such as "there is a loop, stopped" on a button whose LED is otherwise out.
- The look is kept per bank, like the state, and shown on coming back to the bank.
- Pressing the button puts its LED back to its own light mode until the device reports again, which it usually does straight away.
- The look is only for the LED; the display cell and the next press see on or off.

In the configurator, **Learn** on a `Listen` slot fills it from the device: switch the block on at the device itself and the CC and the value it reports are taken; the **LED** list beside it picks the look. In the demo, bank 1's PLAY sends CC 2 and follows CC 22, 1 while the looper plays, and REC follows CC 23, blinking fast at 1, recording, and slowly at 2, overdubbing.

*The look needs firmware 0.72 or later; older firmware shows every state as steady.*

<details><summary>Under the hood</summary>

`Listen` is marked by the low nibble of the empty command type, 14, with the CC in byte 1, the value for on in byte 2 and for off in byte 3, so the layout is unchanged. Older firmware ignores it, and the button follows the CC it sends, with `LED_Feedback` on, as before. The look takes the top bits of bytes 2 (low bit) and 3 (high bit), which the values leave free: 0 steady, 1 slow, 2 fast, 3 dim. Firmware 0.69 to 0.71 masks them off.

</details>

*Firmware 0.69 or later.*

## Changing a setting live

A `Setting` command changes one of the pedal's global settings from a button, live: nothing is written, and at power on the pedal is as configured again. `KeyMode` says which setting, `OnValue` what to make it:

| `KeyMode` | `OnValue` | What it does |
|---|---|---|
| `USB Thru` | `On` or `Off` | Passes what comes in over USB on to the DIN output, or stops it, as `USB_MIDI_Thru` would |
| `DIN Out` | `On` or `Off` | Off mutes everything the pedal sends itself on the DIN output |
| `USB Out` | `On` or `Off` | The same for USB |
| `LEDs` | 1–100 | The brightness of a lit LED, in percent |
| `Thru Channel` | 1–16 | Sends every channel message the USB thru passes on out on that channel, whatever channel it came in on |
| `Transpose` | −48 to 48 | Moves the notes the USB thru passes on by that many semitones: `12` an octave up, `-12` an octave down, `0` as they come |
| `Transpose By` | −48 to 48 | Adds that many semitones to the transposition there is: a `12` button and a `-12` button are octave up and down, as on a keyboard |

`Configured`, in `OnValue`, puts that setting back as the configuration has it. With `Toggle` on, the button switches it: the first press sets it, the next puts it back as configured, and the button's LED shows which.

- The display says how the setting is now for a moment: `THRU OFF`, `DIN OFF`, `LEDS 20%`, `THRU CH3`, `TRANS +12`.
- An output turned off is as if every command had a [`Chan`](#usb-din-or-both) above it sending to the other output alone: PC, CC, notes, SysEx, Start and Stop, the expression pedals, everything the pedal sends itself. MIDI passed through from USB and the MIDI clock go out as ever: the thru has a `Setting` of its own, and the clock its `Clock_Output`.
- It counts for the commands after it in the same list too: a `Setting` `DIN Out` `Off` at the top of a list, and one with `On` at the bottom, send the commands between them on USB alone.
- With the LEDs dimmed, LEDs lit at rest by `Reverse` and `AlwaysOn` are never brighter than a lit one.

Two uses: a `LEDs` `20` toggle for a dark stage, and a `USB Thru` `Off` toggle to keep the DAW's playback MIDI from the amp during a song.

**A keyboard or a MIDI guitar through the pedal.** With `USB_MIDI_Thru` on, what a computer or an iPad plays into the pedal over USB goes on to the DIN output. `Thru Channel` and `Transpose` change it on the way, so a keyboard or a MIDI guitar on channel 1 plays one synth or another, an octave up or down, from the pedal's switches:

- `Thru Channel` changes the channel of every channel message the thru passes on: notes, CC, Program Change, pitch bend, pressure. `Configured`, or the toggle switched off, sends each on its own channel again.
- `Transpose` moves the notes and their key pressure; nothing else. A transposition goes from −48 to 48 semitones, and `Transpose By` stops there. A note moved past 0–127 is not sent.
- A note goes off where it went on: a note held while the channel or the transposition changes gets its Note Off on the channel and note its Note On went to, so nothing is left sounding.
- Put a `Thru Channel` in a bank's [enter list](04-banks.md#commands-on-entering-and-leaving-a-bank) and each bank plays its own synth.
- Only what passes through: the [MIDI map](11-devices.md#translating-what-comes-in)'s messages and the pedal's own go out as they are. For the pedal's own notes, a [`Value` in Use](#values-and-conditions) moves them by a stored value.
- The pedal has no DIN input: the keyboard or the guitar reaches it through a computer or an iPad, over USB.

<details><summary>Under the hood</summary>

A `Bank` command of mode 12 (byte 0 0x4C). Byte 1 is the setting, 0 `USB Thru`, 1 `DIN Out`, 2 `USB Out`, 3 `LEDs`, with the toggle in its top bit; byte 2 is 1 for on, 0 for off, the percent, or 0x7F for `Configured`. From firmware 1.54, setting 4 `Thru Channel` has the channel 1–16 in byte 2, and 5 `Transpose` and 6 `Transpose By` the semitones plus 64. Older firmware does nothing with it.

</details>

*Firmware 1.52 or later; `Thru Channel` and `Transpose`, 1.54.*

## Stopwatch and countdown

*Needs firmware 1.66 or later.*

A `Timer` command keeps the time of the set or of a song, or counts down to the changeover, on the pedal's display. It sends no MIDI. `KeyMode` says what it does:

| `KeyMode` | What it does |
|---|---|
| `Stopwatch` | Starts counting up from 0:00; pressed again it stops where it is, and again it goes on from there |
| `Countdown` | The same, counting down from the minutes in `OnValue` (0–99) and the seconds in `OffValue` (0–59) |
| `Reset` | Back to the start, stopped: 0:00, or the countdown's whole time |

- **To have it on show**, write `$S` in the button's label, or in the bank's info line, `SET $S`; see [Live values](09-the-display.md#live-values). In the [gig view](09-the-display.md#gig-view) the info line is in large letters. In a bank without a `$S`, a press shows the time for a moment. The place in the setlist and the bar and beat, when on, take the info line's place: in those banks put the `$S` in a label.
- **One button for all of it**: `Stopwatch` as its press, `Reset` as its [long press](05-buttons.md#longpress_settings), and `$S` as its label.
- At 0:00 a countdown stops and the display says `TIME UP` for five seconds. Pressed again, it starts from the top.
- The time shows as `3:21`, and from 100 minutes on as hours and minutes, `1H40`.
- There is one timer, and it goes on through bank and configuration changes. A `Countdown` from another time, or a `Stopwatch` while a countdown is on, takes its place and starts from its own beginning.
- To time each song by itself, put a `Reset` and then a `Stopwatch` in its bank's [enter list](04-banks.md#commands-on-entering-and-leaving-a-bank).
- Turning the pedal off loses the time.

## Command fields

The reference: every column of a command slot in the CSV, and what each command type does with it. A ✓ marks the command types the column is named after.

| Field | PC | CC | Note | PB | Key | Meaning |
|---|---|---|---|---|---|---|
| `CommandType` | | | | | | `PC`, `PCInc`, `CC`, `CCInc`, `Note`, `PB`, `Key`, `Media`, `Bank`, `SysEx`, `Tap`, `Start`, `Stop`, `MMC`, `Song`, `Panic`, `Scene`, `Wait`, `Ramp`, `LFO`, `Seq`, `Exp`, `Chan`, `Value`, `If`, `Macro`, `Button`, `Listen`, `NRPN`, `Pressure`, `Setting`, `Timer`, `Cycle` (short press only), `Leave` (a bank's enter list only), or empty for none |
| `Channel_(PC/CC/Note/PB)` | ✓ | ✓ | ✓ | ✓ | | MIDI channel 1–16. Exp: empty for the pedal's own. Chan: the list of channels, `1 2 3` or `1-3`. If `Program is`: the channel it looks at |
| `Number_(PC/CC/Note)` | ✓ | ✓ | ✓ | | ✓ | PC: program 0–127. CC and CCInc: controller number. PCInc: the last program, 127 when empty. Note: note number. Key: modifier mask. SysEx: the string, 0–15. Exp: the CC the pedal sends, or for `Loop` the length, `1/16T` to `4/1`, empty for `1/1`. Tap `Out`: how often it taps, `1/16T` to `4/1`, empty for `1/4`. Value: which of the eight, 1–8. If: the button it looks at, `1`–`4` or `A`–`D`, or the value, 1–8. Macro and Button: the button, `1`–`4` or `A`–`D`. Listen: the CC it listens on. NRPN: the parameter, 0–16383. Wait `Bar` and `Count`: the beats in a bar, 1–32, empty for 4. Scene `Save`: the button whose scene it stores. |
| `OnValue_(CC/PB)` | | ✓ | | ✓ | ✓ | CC: value on press (0–127). CCInc: the value it starts from, 0 when empty. PB: −8192..8191. SysEx: the value where the string has `VV`, 0–127. Key: key name. Media: media key name, or a mouse click. Cycle: the state's label, up to 4 characters. Exp: the pedal, 1 or 2. MMC `Locate`: where to go, in seconds. Song: the song number 0–127, or the position in sixteenth notes. LFO: the length of a cycle, `1/16T` `1/16` `1/8T` `1/8` `1/4T` `1/8.` `1/4` `1/2T` `1/4.` `1/2` `1/2.` `1/1` `2/1` `4/1` (empty for `1/4`). Seq: its two steps, a value 0–127 or `-` for a silent one, `100 -`. Value: the amount; for `Tempo` the BPM that gives 0. If: what the value is compared with, the bank, or the program. Bank: the bank, or how many to move; for `Config`, the slot 1–4; for `Setlist`, the setlist 1–4 or `Next`. Tap `Set`: the BPM, 30–300, 120 when empty. Tap `Out`: the taps, 4 when empty, 0 for all the time. Macro: the bank the button is in. Button: the same, or empty for the bank showing. Listen: the value meaning on, 127 when empty. Pressure: the value on press, 127 when empty. Setting: `On`, `Off` or `Configured`, or for `LEDs` the percent, 1–100, for `Thru Channel` the channel, 1–16, for `Transpose` and `Transpose By` the semitones, −48 to 48. Timer `Countdown`: the minutes, 0–99 |
| `OffValue_(CC)` | | ✓ | | | | CC: value on release / toggle off (0–127), empty for none. CCInc, PCInc and Tap `Up` / `Down`: the step, 1 when empty. Value: the highest it goes, 127 when empty; for `Tempo` the BPM that gives 127. Listen: the value meaning off, 0 when empty. Ramp and LFO: where they start, `Fixed` or `Current` (empty for `Fixed`). Pressure: as a CC. Timer `Countdown`: the seconds, 0–59 |
| `BankSelect_(PC)` | ✓ | | | | | 0–16383, sent as CC#32 (LSB) before the PC |
| `BankSelectHighByte_(PC)` | ✓ | | | | | Y: also send CC#0 (MSB) |
| `Toggle_(CC/PB/Note)` | | ✓ | ✓ | ✓ | ✓ | Y: alternate on / off on successive presses. Key / Media: hold until the next press. Setting: the next press puts it back as configured |
| `Velocity_(Note)` | | | ✓ | | | 0–127 |
| `Duration_(Note/PB)` | | | ✓ | ✓ | ✓ | In 10 ms steps, 0–127 (max 1.27 s). Media: same as Key. Wait: the pause in milliseconds, up to 2550. Ramp: its time in milliseconds, up to 655350 |
| `KeyMode_(Key)` | | | | | ✓ | Normal / Down / Up. PC: `Y` for Force, sent even with `Skip_Same_PC` on. CC: `Y` for Random. CCInc: Up / Down / Up Repeat / Down Repeat. PCInc: the same, or Back. SysEx: Send / Value (empty for Send). Tap: Tap / Clock / Set / Up / Down / Up Repeat / Down Repeat / Record / Playback / Erase / Out / Save / Scale. Listen: Steady / Slow / Fast / Dim. Exp: CC / Off / Own / Speed / Add / Wheel / Arrows. LFO: Sine / Triangle / SawUp / SawDown / Square / Random / Smooth (empty for Sine). Seq: how long a step lasts, the same note divisions as the LFO (empty for `1/8`), read from the first command of the run. MMC: Play / Stop / Record / RecordExit / Pause / FastForward / Rewind / Locate / DeferredPlay / Chase / Eject / Reset (empty for Play). Song: Select / Position. Value: Set / Add / Sub / Use / Random / Tempo (empty for Set). If: Button on / Button off / Value = / Value <> / Value < / Value >= / Bank is / Bank is not / Program is / Program is not. Bank: GoTo / Up / Down / Back / Page / PageHold / Config / NextConfig / Reveal / Direct / Lock / GigView / Setlist. Macro: Short / Long / Double. Button: Press / On / Off / Set On / Set Off, then Long or Double for those lists, or Back / Go To / Set To / Reset for a cycle button (`OffValue` the state for Go To and Set To). Wait: Time / Beat / Bar / Count (empty for Time). NRPN: NRPN / RPN / NRPN 14-bit / RPN 14-bit (empty for NRPN). Chan: Both / USB / DIN (empty for Both). Scene: `Recall` (or empty) or `Save`, `Save Long`, `Save Double`. Setting: USB Thru / DIN Out / USB Out / LEDs / Thru Channel / Transpose / Transpose By. Timer: Stopwatch / Countdown / Reset (empty for Stopwatch). |
| `Off` | | | | | | Y: the command is [turned off](#turning-a-command-off), kept here and sent as nothing. Empty, or no column at all, is on |

---

[← Buttons](05-buttons.md) · [Contents](README.md) · [Tempo, clock, LFO and sequencer →](07-tempo.md)
