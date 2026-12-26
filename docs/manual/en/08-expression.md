# Expression pedals

**English** · [Español](../es/08-expression.md)

Two expression pedals plug into the pedal's 1/4" jacks. Each sends a CC on its own channel, with calibrated end points and a response curve; each can also be a pair of extra footswitches, switch a wah on and off by itself, and send something different in every bank. A jack can also take a [box of up to three switches](#a-box-of-switches-on-the-jack) instead of a pedal.

## Connecting and calibrating

Everything about the pedals is in the configurator's **Expression** tab, one panel per pedal.

1. Connect the pedal over USB and press **Connect live view**. It shows the pedal's position and the CC being sent, read from the pedal in real time.
2. Press **Calibrate**, sweep the pedal slowly from heel to toe and back a couple of times, and press **Done**.
3. The end points are filled in with a small margin, so 0 and 127 are always reached.

While you sweep, a graph next to the pedal draws the raw value as it is read, and on **Done** the configurator says what it makes of the sweep, and what to change:

| What it sees | What it means |
|---|---|
| The jack reads nothing | Nothing is plugged in, or the cable is a guitar (TS) cable instead of a stereo (TRS) one, or the pedal is wired with tip and ring the other way round. The end points are left as they were. |
| The jack stays at the top | The pedal's wiring does not match: set its polarity switch the other way, if it has one. |
| A jump, from 0 % to 85 % say, without passing in between | The classic polarity fault: set the pedal's polarity switch (TRS / tip-ring) the other way. A sweep that is too quick looks the same, so try again slower first. |
| Only a small part of the jack's range is used | It works after calibrating, in coarser steps; check the pedal's minimum knob or polarity switch. |
| Most of the travel sends low values | A logarithmic (audio taper) pot: set **Curve** to **Log** to even it out. **Exp** for the opposite. When neither is enough, give it [middle points](#a-pedal-that-does-not-rise-evenly). |

When none of these shows, it says the pedal looks right.

**If a pedal produces no CC**, open the Expression tab and press **Connect live view**:

- if the raw value does not follow the pedal, the problem is the cable or the jack;
- if it does but no CC reaches your MIDI monitor, check the channel and CC number, and the bank's own settings (see [A different target in each bank](#a-different-target-in-each-bank)).

The web configurator calibrates too, with a guided **Calibrate…** in its Expression tab, which also works out the **Readings at ¼ ½ ¾** for a pedal that does not rise evenly; see [In the browser](14-in-the-browser.md#calibrating-an-expression-pedal).

*Calibration: firmware 0.8 or later.*

<details><summary>Under the hood</summary>

The two jacks are read through the ADC one after the other. Between readings each pin is pulled down, to prevent crosstalk between the two inputs and so an empty jack reads as zero; a reading is taken 12 ms after its pin is let go, while the rest of the pedal carries on. Readings are smoothed with an adaptive filter and a small hysteresis, so a resting pedal does not chatter. With middle points the travel between two of them is a straight line, and the hysteresis is the finer one 14-bit output uses, since a few readings may then cover many steps. A CC is sent only when its 7-bit value changes.

</details>

### A pedal that does not rise evenly

Some pedals send most of their range in the first part of the travel: one measured sent 94 of 127 a quarter of the way down, and 120 halfway. No curve fixes that. Middle points do: you tell the pedal what it reads a quarter, half and three quarters of the way, and it goes up evenly from one to the next.

1. Calibrate first, as above, and leave **Curve** on **Linear**.
2. With the live view connected, hold the pedal a quarter of the way down and press **Take** next to **Middle points**. Then halfway, and three quarters of the way, pressing **Take** each time.
3. Press **Write to pedal**, which writes the configuration and restarts the pedal. A quarter of the way down now sends about 32, halfway about 64.

The three readings show in the box, as `2900 3670 3820`, and can be typed there too; **Clear** takes them out, and the pedal goes back to a straight line. A fourth **Take** starts again from the first. They are in the order the jack reads them, so a pedal read toe first works the same. **Curve**, **Invert** and the output range still apply on top.

*Middle points: firmware 1.41 or later.*

## What each pedal sends

| Setting | In the CSV | What it does |
|---|---|---|
| **Expression pedal 1 CC**, **2 CC** (Global tab) | `Exp1_CC`, `Exp2_CC` | The CC each pedal sends. Defaults 11 and 4. |
| Channel | `Channel` | 1–16, or Global to use **MIDI channel** (`MIDI_Channel`) from the Global tab. A bank's channel for the pedal, or an `Exp` command's, wins over this one, and `Global_Channel`, when set, over all of them. |
| Curve | `Curve` | Linear, Log or Exp. Log is fast at the start of the travel, Exp is slow at the start. |
| Invert | `Invert` | Swap heel and toe. |

## Output range

A pedal can send only part of the range: 40 to 127 for a volume pedal that never goes silent, for instance, or 127 to 0 to turn it round without touching Invert.

Set the **output range** in the Expression tab (`Out_Min` and `Out_Max`, defaults 0 and 127).

- The pedal's travel, after the curve and Invert, is spread between `Out_Min` at the heel and `Out_Max` at the toe.
- The ends are always reached exactly.
- `Toe_Level` and `Heel_Level` still refer to the pedal's position, 0 to 127, whatever it sends.
- A bank can override either end; see [A different target in each bank](#a-different-target-in-each-bank).

*Firmware 0.33 or later; older firmware ignores the range.*

<details><summary>Under the hood</summary>

Stored in two bytes that were reserved in each pedal's record, bytes 11 and 12, where older tools wrote zeros: firmware 0.33 reads 0 and 0 as the full range, so older configurations are unchanged.

</details>

## Pitch Bend and 14-bit CC

A pedal can send Pitch Bend, for a whammy, or a 14-bit CC pair, with 16384 steps instead of 128, for sweeps without zipper noise on synths and plugins that read them.

Choose what it sends with **Sends** in the Expression tab (`Output`: `CC`, `PitchBend` or `CC14`; default CC).

- **PitchBend** sends Pitch Bend on the pedal's channel instead of its CC.
- **CC14** sends a 14-bit CC pair: the high 7 bits on its CC and the low 7 bits on that CC plus 32, as the MIDI standard pairs them. So CC 4 goes out as CC 4 and CC 36, the high byte first.
- Both have 16384 steps instead of 128, and the pedal sends every finer step it can measure: its dead band against noise is four times narrower in these modes, and a pedal at rest still sends nothing.
- `Out_Min` and `Out_Max` keep counting from 0 to 127, and each is taken as its top 7 bits, so 64 is the middle of the bend: 64 to 127 bends up only, from the heel at rest, and 127 is the very top.
- Curve, Invert and the toe and heel levels work as before.
- A bank or an `Exp` command that sends the pedal to another CC sends that CC: as a pair when `Output` is `CC14` and the CC is below 32, which a 14-bit CC needs, and with 7 bits otherwise. So a Pitch Bend pedal can still be a volume pedal in another bank. A 14-bit CC above 31 goes out with 7 bits too.

The demo's pedal 2 sends a 14-bit CC pair, CC 4 and 36.

*Firmware 0.44 or later; older firmware ignores the setting and sends the CC.*

## A SysEx parameter

For gear that takes a parameter only by SysEx, as a Boss Katana does many of its own, the pedal can send one of the stored [SysEx messages](06-commands.md#a-value-in-the-message-and-the-roland-checksum) with its position in it. Write the message with `VV` where the value goes, and `CS` last for a Roland checksum, and set the pedal's **Sends** to **SysEx** and the message's number (`Output` `SysEx 3`, 0–15).

- The value is the one a CC would carry, 0–127, after the curve, the output range and Invert, and it goes out only when it changes, as a CC would.
- Like Pitch Bend, it replaces the pedal's own CC only: a bank or an `Exp` command that sends the pedal to another CC sends that CC.
- **Shows it moving** works as for a CC. Takeover does not: the value always jumps to the pedal.

*Firmware 1.30 or later. Older firmware sends the pedal's CC instead.*

## Speed of the LFOs and sequences

A pedal can send no MIDI at all and set instead how fast the pedal's own modulation goes: every running [LFO](07-tempo.md#tempo-synced-lfo) and [step sequence](07-tempo.md#step-sequencer) follows it, a tremolo sweeping from slow to fast under your foot, always in time with the tempo.

Put it there in any of three ways:

- **Sends** `Speed` in the Expression tab (`Output`), for good;
- `Speed` as the pedal's CC in a bank, in the Banks tab (`Exp1_CC` or `Exp2_CC` in [BankExpression_Settings](#bankexpression_settings)), for that bank;
- an [`Exp` command](06-commands.md#changing-an-expression-pedals-target) with `KeyMode` `Speed`, from a button.

How it behaves:

- The heel is the slowest and the toe the fastest, and every position in between is a note division, from four bars to a sixteenth triplet, so the speed is never out of time.
- The output range narrows it: each division takes its share of 0–127, as in the table below, so `Out_Min` 37 and `Out_Max` 118 sweep from a half note at the heel to a sixteenth at the toe.
- Every LFO and sequence goes at the pedal's division, running or started while the pedal is on Speed, whatever division its own command gives. Each carries on from where it is in its cycle, only faster or slower, so the sound does not jump.
- The pedal takes over on its first movement, as on any change of target. Moving it elsewhere, by a bank change or an `Exp`, gives every LFO and sequence its own division back.
- The display shows the division for a moment, `Sp 1/8`.
- Curve, Invert, the toe and heel switches and auto-engage work as before.

| Pedal range | Division |
|---|---|
| 0–9 | `4/1` |
| 10–18 | `2/1` |
| 19–27 | `1/1` |
| 28–36 | `1/2.` |
| 37–45 | `1/2` |
| 46–54 | `1/4.` |
| 55–63 | `1/2T` |
| 64–73 | `1/4` |
| 74–82 | `1/8.` |
| 83–91 | `1/4T` |
| 92–100 | `1/8` |
| 101–109 | `1/8T` |
| 110–118 | `1/16` |
| 119–127 | `1/16T` |

In the demo's bank 6, pedal 1 sets the speed of TREM and of the arpeggio held on STRT, from `1/2` to `1/16`.

*Firmware 0.70 or later; older firmware sends the pedal's own CC instead.*

<details><summary>Under the hood</summary>

Stored in byte 15 of each pedal's record, 0 for CC, 1 for Pitch Bend, 2 for 14-bit CC, 3 for Speed, 4 for Wheel, 5 for Arrows, 6 for Switches, 7 for [Tempo](#the-tempo-under-your-foot), 0x10 plus n for SysEx message n and 0x20 plus the number of zones for Zones, where older tools wrote a zero.

</details>

## The tempo under your foot

A pedal can send no MIDI and set the tempo instead: heel to toe goes from one BPM to another, for a ritardando at the end of a song, an accelerando, or a tempo found by ear without tapping. The clock, [Tap Out](07-tempo.md#tapping-a-devices-tempo), the LFOs and the sequences follow it, as they follow a tap.

Put it there in either of two ways:

- **Sends** `Tempo` in the Expression tab (`Output`), for good;
- `Tempo` as the pedal's CC in a bank, in the Banks tab (`Exp1_CC` or `Exp2_CC` in [BankExpression_Settings](#bankexpression_settings)), for that bank: a song that slows down at the end.

How it behaves:

- The output range is in BPM: `Out_Min` is the tempo at the heel and `Out_Max` at the toe, 30 to 284, and the pedal goes through every BPM in between. 90 and 140 go from 90 BPM at the heel to 140 at the toe. The range takes even BPMs; an odd one is rounded up.
- A bank's range is in BPM too where the pedal is on Tempo there: when the bank says `Tempo`, or keeps a pedal that sends `Tempo`. So one pedal can sweep 60 to 90 BPM in a ballad's bank and 120 to 180 in a fast one's.
- It sets the tempo only when it moves, and only by a whole BPM: a pedal standing still leaves a tempo you tapped or nudged with BPM+ alone, until the foot moves it again.
- The display shows the new tempo for a moment, `112 BPM`, as BPM+ does.
- While `Clock_Follow` is following the host's clock, the host's tempo wins.
- Leaving Tempo, by a bank change, leaves the tempo where the pedal put it.
- Curve, Invert, the toe and heel switches and auto-engage work as before. Takeover does not: the tempo always jumps to the pedal.
- No [`Exp` command](06-commands.md#changing-an-expression-pedals-target) puts a pedal on Tempo: a command has no room for a range of its own in BPM. A bank does.

*Firmware 1.60 or later. Older firmware sends the pedal's own CC instead.*

<details><summary>Under the hood</summary>

Byte 15 of the pedal's record is 7; in a bank, the pedal's CC byte is 0x87. A range end of a pedal on Tempo is stored as (BPM − 30) / 2, 0–127, so 0–127 covers 30 to 284 BPM, and the firmware takes the BPM from the 14-bit position. The CSV and both configurators write and read it in BPM.

</details>

## Scrolling on the computer

A pedal can scroll lyrics, a score or a teleprompter on the computer, hands free: the further you press it, the faster the page goes, and back at the heel it stops. No MIDI is sent; the pedal types on the computer as the [keyboard commands](06-commands.md) do.

It scrolls in one of two ways:

- `Arrows` taps the Down arrow key. It goes to the window in front, as a keyboard would. **The one to use on a Mac.**
- `Wheel` turns a mouse wheel. It goes to the window under the mouse pointer, even if another one is in front. Good on Windows. macOS speeds a wheel up by how often it turns, so there it crawls below half way and races past it.

Put it there as Speed is put:

- **Sends** `Wheel` or `Arrows` in the Expression tab (`Output`), for good;
- `Wheel` or `Arrows` as the pedal's CC in a bank, in the Banks tab, for that bank: a bank for each song's lyrics;
- an [`Exp` command](06-commands.md#changing-an-expression-pedals-target) with `KeyMode` `Wheel` or `Arrows`, from a button: a toggle turns scrolling on and off.

How it behaves:

- At the heel nothing moves. From there it speeds up gently, so the first part of the travel crawls: a quarter of the way is about one step a second, half way five, and the toe twenty.
- It keeps going while the pedal stands still: leave it where the song needs it.
- A range whose toe value is below its heel value scrolls up, with the Up arrow or the wheel the other way. `Out_Min` 127 and `Out_Max` 0 scroll up at full speed.
- A smaller range caps the speed: `Out_Min` 0 and `Out_Max` 64 go up to five steps a second at the toe.
- On a Mac with natural scrolling (the default), `Wheel` goes up where it would go down elsewhere; turn the range round.
- Curve, Invert, the toe and heel switches and auto-engage work as before, and scrolling keeps the pedal from falling asleep.

In the demo's bank 5, a double press on PLAY turns pedal 1 to `Arrows`, and another gives it back its CC.

*Firmware 0.95 or later; older firmware sends the pedal's own CC instead.*

<details><summary>Under the hood</summary>

Output 4 is Wheel and 5 Arrows; in a bank or an `Exp` command, 0x84 and 0x85. The wheel is a third report on the pedal's USB keyboard, a mouse with only a wheel (report 3). A step comes every 806450 / d² ms, d being how far the pedal is from its heel value, 0–127, with nothing below 3.

</details>

## Toe and heel switches

A pedal can give you two more footswitches while it keeps sending its CC: reaching the toe taps one button, returning to the heel taps another.

In the Expression tab, name a **toe** button and the level the pedal must reach for it (`Toe_Button`, `Toe_Level`, default 120), and a **heel** button and the level it must fall to (`Heel_Button`, `Heel_Level`, default 7).

- The pedal taps a button of the **current bank**, sending whatever that button is configured to send, including its toggle state and LED.
- Each direction re-arms only after the pedal moves back past its level by a margin, so resting on the edge does not retrigger.
- The levels refer to the pedal's position, whatever its output range.
- A pedal silenced in a bank still acts as a switch: its toe and heel buttons keep working.

*Firmware 0.15 or later.*

## Zones: a stepped pedal

The toe and heel switches give a pedal two points; zones give it up to eight. Set its **Sends** to **Zones** (`Output` `Zones`), say how many, 2 to 8, and which button entering each taps, heel first (`Zones`, such as `1 2 3 4`). Sweep the pedal and each zone you stop in taps its button: one of four delay times, a harmony interval, a scene, a preset, picked with the foot instead of four switches.

- The zones are equal parts of the travel, as the pedal's **Curve** gives it: the first is from the heel, the last runs to the toe.
- The pedal taps a button of the **current bank**, sending whatever that button sends, as the toe and heel switches do. Give the buttons plain presses (a Program Change, a CC with one value, a scene): a toggle would switch on and off as you go in and out.
- A zone counts once the pedal is a little way into it, so a foot resting on an edge does not tap back and forth (moved there from further away, it taps one of the two; before firmware 1.68, none); and once it reads the same twice, some 25 ms apart, so a quick sweep from heel to toe taps the zone it stops in, not each one it passes.
- Where the pedal is at power on, or after a configuration is written, taps nothing: a zone is tapped when the foot moves into it.
- A zone left at **None** taps nothing, for a part of the travel kept free.
- With **Send on entering a bank** (`Send_On_Bank`), entering a bank taps the zone the pedal is in, after the bank's enter commands, so a bank of delays starts on the time under your foot.
- The pedal sends nothing else: no CC, and its toe and heel switches, auto-engage, a bank's target and `Exp` commands do not apply.

On a Morningstar forum thread players ask for exactly this, [commands by expression position](https://forum.morningstar.io/t/any-approach-to-send-midi-commands-based-on-expression-pedal-position-range/8567).

*Firmware 1.31 or later. Tried in the simulated pedal, which runs the pedal's own firmware, with the pedal moved from the computer.*

<details><summary>Under the hood</summary>

The pedal's position, 0 to 127 after the curve, is cut into equal zones: zone = position × zones / 128. A move to another zone counts only when neither the position 3 below nor the one 3 above is still in the zone it was in, and when two readings running agree. Stored in the jack's calibration record: `Output` 0x20 plus the number of zones, and bytes 7 to 14, which a pedal uses for its switches, range and auto-engage, hold what zones 1 to 8 tap, 0–7 for 1–D, 0xFF for none. Older firmware takes such a record for a CC pedal.

</details>

## A box of switches on the jack

A jack needs no pedal in it: a small box of up to three footswitches plugged in instead gives the pedal three more switches, with nothing changed inside it. Set the jack's **Sends** to **Switches** (`Output` `Switches`) and say what each of the box's switches holds down: **1**–**4**, **A**–**D**, or Bank **Down** or **Up** (`Box_1`, `Box_2`, `Box_3`).

- A box switch is the pedal's own switch under another foot: held, it holds that switch down, so its short and long press lists, a double press, a momentary hold and a Bank Up held to jump all work as from the pedal itself, in the **current bank**. It stays down as long as the box's switch does: a boost, a freeze or a note held for a whole verse holds (before 1.15 it let go after 10 seconds, as a press from the computer does).
- The jack sends no MIDI of its own, and its toe and heel switches and auto-engage do not apply.
- A switch left at **None** does nothing.

**Building the box.** It is wired as an expression pedal is, so it plugs into the same jack with the same cable:

- four equal resistors, 10 kΩ say, in a chain between the two contacts the ends of a pedal's potentiometer go to;
- each switch between the third contact, the one a pedal's wiper goes to, and a joint of the chain: switch 1 to the joint nearest the heel end, switch 2 to the middle one, switch 3 to the one nearest the toe end;
- and a resistor of 100 kΩ from the wiper contact to the heel end, so that with nothing pressed the jack reads as a pedal at the heel.

Switch 1 then puts the jack a quarter of the way from heel to toe, switch 2 halfway and switch 3 three quarters, and the pedal takes the nearest level. The levels count in the calibrated travel, so **Calibrate** the jack with the box too: nothing pressed for the heel, then switch 3 held for the toe. A reading above three quarters, such as a pedal at the toe, presses nothing.

A level must read the same twice running, some 25 ms apart, before it counts, so a contact bouncing presses nothing; going from one switch to another lets the first go before the second goes down. Pressing two at once is not supported: the jack then reads somewhere in between.

To try the setting with an expression pedal instead, move it quickly to a quarter, a half or three quarters of its travel: moved slowly, it holds down each level it passes on the way.

*Firmware 1.10 or later. Tried with an expression pedal and with the pedal moved from the computer; not yet with a box.*

<details><summary>Under the hood</summary>

The jack is read as for a pedal, every 24 ms or so with both jacks in use, and the average of 16 samples is placed in the calibrated travel, 0 to 1024. The nearest of 0, 256, 512 and 768 is the level, and a reading above 896 is level 0. A level held is a press of the switch through the same queue as the virtual pedal's presses (`sw_virtual_hold`), so the switch scan sees it as a foot; unlike a press from the computer, it has no 10 second limit. Stored in the jack's calibration record: `Output` 6, and bytes 7 to 9, which a pedal uses for its toe and heel switches, hold what the box's switches press, 0–7 for 1–D, 8 for Bank Down, 9 for Bank Up, 0xFF for none.

</details>

## Auto-engage

A wah that switches itself on and off, as on Fractal and Line 6 units: no stomping on the wah before using it.

Put the wah's on and off commands on a toggle button and name that button under **Auto-engage** in the Expression tab (`Auto_Button`), with how long the pedal must rest at the heel before it goes off (`Auto_Off_ms`, 10 to 2540, default 500).

- Moving the pedal up past `Heel_Level` switches the button on, just before the pedal's first value is sent.
- Resting at or below `Heel_Level` for `Auto_Off_ms` switches it off.
- The button is pressed as if by foot, so its commands, LED and display cell follow.
- It can still be pressed by hand: both directions act only on the moment the pedal leaves the heel or has rested there long enough, so a wah switched off by hand with the pedal up, or on by hand at the heel, stays as it was left.
- The button is the same in every bank, and nothing happens in a bank where it is not a toggle, so put the wah on the same button in the banks that need it.
- It works when a bank silences the pedal too.
- While an `Exp` command has the pedal somewhere else, auto-engage leaves its button alone, and so it does while a [page](04-banks.md#second-page) is shown: its buttons are another bank's.

In the demo, pedal 1 auto-engages button D, the WAH in bank 8 (and TRK4 in bank 1), switching it off after 600 ms at the heel.

*Firmware 0.41 or later.*

<details><summary>Under the hood</summary>

Stored in bytes 13 and 14 of each pedal's record, the button plus one and the delay in 10 ms steps, where older tools wrote zeros, which mean no auto-engage.

</details>

## A different target in each bank

The same pedal can be a wah in one bank and a volume in another, or be silent where it is not needed.

In the configurator's **Banks** tab each bank has, per pedal, a CC and a channel, each `Default` to keep the pedal's own, or `Off` for the CC to silence the pedal in that bank, and the lowest and highest value it sends there, left empty to keep the pedal's own range.

- An empty cell keeps the pedal's own setting; each end of the range is taken on its own.
- A silenced pedal still acts as a switch: its toe and heel buttons keep working.
- After a bank change the pedal is not sent to its new CC, channel or range at the position it happens to rest in; it follows the next movement, unless it [sends on entering a bank](#sending-the-position-on-entering-a-bank), or [picks the CC up](#picking-up-a-cc-without-a-jump) where it was left.
- An [`Exp` command](06-commands.md#changing-an-expression-pedals-target) on a button can change the target again until the next bank change.
- An `Exp` in `Add` mode makes a pedal send [several CCs at once](06-commands.md#one-pedal-to-several-ccs), each with its own range and direction.

In the demo, bank 2 turns pedal 1 into a modulation wheel held between 20 and 100, and bank 7 silences it and makes pedal 2 a volume on channel 2 that never drops below 40, CC 7 and 39.

*Firmware 0.28 or later; the per bank range needs 0.33.*

<details><summary>Under the hood</summary>

Configurations written before 0.28 have nothing stored here and behave as if every cell were empty, and those written before 0.33 have no range here. The CC and channel are four bytes per bank after the setlist, erased flash (`0xFF`) keeping the pedal's own and `0x80` silencing it; the range is a table of its own after them, four bytes per bank, so their layout is unchanged.

</details>

## Sending the position on entering a bank

Change preset on the amp and its volume jumps to what the preset saved, while your volume pedal sits somewhere else; the two only agree again once you move the pedal. With **Send on entering a bank** ticked for a pedal in the Expression tab (`Send_On_Bank` `Y`), the pedal sends where it is as soon as a bank is entered, as on Morningstar and Fractal controllers, so the new preset takes the volume from your foot.

- It goes out after the bank's [enter commands](04-banks.md#commands-on-entering-and-leaving-a-bank), so a Program Change sent there reaches the device first.
- It goes to whatever the pedal sends in the new bank: its own CC, the bank's, an `Exp` command's from the enter list, and the CCs an `Exp` in `Add` mode gives it. On `Speed`, the LFOs and sequences take its speed at once.
- It is sent even when the new bank has the same target as the old one.
- Nothing goes out in a bank that silences the pedal, and turning a page sends nothing, as a page keeps its bank's pedals.
- Leave it off for a jack with no pedal in it: the empty jack reads as the heel, and its heel value would go out on every bank change.
- Without it, as before, the pedal follows its next movement.

On the pedal the settings are `EXP1SEND` and `EXP2SEND` in the [editor](10-editing-on-the-pedal.md). The demo leaves both off, as its jacks may be empty.

*Firmware 0.87 or later.*

<details><summary>Under the hood</summary>

The global bytes and the pedals' records being all taken, it is kept in bits 2 and 3 of global byte 35, beside `LED_Feedback` and `Link_Toggles`, for pedals 1 and 2. Older firmware leaves those bits alone and waits for the pedal to move.

</details>

## Picking up a CC without a jump

Your pedal is the wah in one song and the volume in the next. You left the volume at a third, swept the wah to the toe, and now the volume is back on the pedal: the first touch sends it from a third to the toe at once. **Takes a CC over** in the Expression tab of the browser, **A CC left at another value: the pedal** in the desktop configurator (`Takeover`), says what the pedal does when the CC it sends holds a value other than where the foot is:

- **Jump**, as before: the pedal sends where the foot is from its next movement.
- **CatchUp**: it sends nothing until the foot reaches the value the CC was left at, or goes past it, and follows the foot from there. Nothing jumps, but the pedal does nothing until it gets there.
- **Scaled**: it goes on from the value the CC was left at towards the end the foot heads for, sharing out the travel left, and is the foot's own again at that end. It answers at once, a little more or less than the foot moved.

It counts whatever left the CC at another value: a bank or a page that gives the pedal another CC, an [`Exp` command](06-commands.md#changing-an-expression-pedals-target), or a button that sends the same CC, as a mute sending CC 7 at 0.

- The value a CC holds is the last one the pedal itself sent it, on that channel, since it was switched on. A CC the pedal has not sent yet has none, and the pedal jumps to the foot.
- What comes in over USB does not count: a host echoing the pedal back late would leave an old value, and a pedal catching up with a value already behind it would wait for ever.
- 7-bit and 14-bit CCs only; Pitch Bend, Speed and scrolling always jump. The CCs an `Exp` in `Add` mode gives the pedal follow it as ever.
- [Sending the position on entering a bank](#sending-the-position-on-entering-a-bank) wins: the position goes out as the bank is entered.

In the demo pedal 1 catches up and pedal 2 is scaled: VOL in bank 8 takes pedal 1 from the wah to CC 7 and back, and KNOB moves pedal 2 to CC 7 and 39 on channel 2.

*Firmware 1.18 or later.*

<details><summary>Under the hood</summary>

It is kept in byte 4 of the second extension area's header, two bits per pedal, pedal 1 in the low ones: 0 Jump, 1 CatchUp, 2 Scaled, and 3, erased flash, Jump. The tools write the area for it even when nothing else needs it. Older firmware does not read the byte and jumps. The values sent are kept in RAM, a byte per CC and channel, and are lost when the pedal is switched off.

</details>

## Its value on the display

Setting a volume or a wah by foot, you hear the result but not the number, and you can't tell a pedal that is dead or badly calibrated from one that is just at the heel. **Shows it moving** in the Expression tab of the browser, **While it moves, the display shows the value** in the desktop configurator (`Display`), puts what the pedal sends on the display while it moves, in place of the bank's info line:

- **Off**, as before: nothing shows.
- **Number**: `EXP1 64`, the value just sent.
- **Bar**: the pedal's number and a bar that fills from the heel to the toe.
- **Bar+Label** shows the button’s four-character `Label` beside the bar when the pedal moves after an `Exp` command selects its target. Changing pages keeps the assignment and its label. With the default target or an unnamed button, the bar reads `EXP1` or `EXP2`. Firmware 1.46; older firmware shows nothing for it.

It goes 1.5 seconds after the pedal stops, like the tempo readout, and the bank's info line comes back. Both pedals can show; the one that moved last has the line.

- It shows the value sent, 0 to 127, after the curve, the output range and inversion: the number the device receives. A 14-bit CC or Pitch Bend shows its upper 7 bits.
- Entering a bank with [Send on entering a bank](#sending-the-position-on-entering-a-bank) sends the position without showing it, and so does a pedal on Wheel or Arrows, or in a bank that silences it. Speed shows the value that sets the speed.
- While the pedal [catches up with a CC](#picking-up-a-cc-without-a-jump) nothing is sent, and nothing shows.
- It is off by default, so it does not cover a `$` value, the setlist's place or a Kemper's rig in the info line unless you ask for it.

In the demo pedal 1 shows a bar and pedal 2 a number.

*Firmware 1.29 or later.*

<details><summary>Under the hood</summary>

It is kept in byte 5 of the second extension area's header, two bits per pedal, pedal 1 in the low ones: 0 Off, 1 Number, 2 Bar, and 3 Bar+Label. An erased byte (`0xFF`) means both displays are off. The tools write the area for it even when nothing else needs it. Older firmware does not read the byte and shows nothing. The value is drawn from the main loop once the last screen has gone out, so a fast sweep shows its latest value and never waits for the display.

</details>

## In the CSV

### Expression_Settings

Optional; two rows, `Pedal` 1 and 2.

| Column | Values | Meaning |
|---|---|---|
| `Min_ADC`, `Max_ADC` | 0–4095 | Calibrated heel and toe readings, the first at least 100 below the second. For a pedal that reads higher at the heel, the lower one first and `Invert` on. Defaults 80 and 3900. |
| `Middle_Points` | Three readings, 0–4095 | What the pedal reads a quarter, half and three quarters of the way, apart by spaces: `2900 3670 3820`. All different, and between `Min_ADC` and `Max_ADC`. Empty for none. See [A pedal that does not rise evenly](#a-pedal-that-does-not-rise-evenly). Firmware 1.41. |
| `Curve` | Linear / Log / Exp | Log is fast at the start of the travel, Exp is slow at the start. |
| `Invert` | Y / N | Swap heel and toe. |
| `Channel` | Global or 1–16 | Global uses `MIDI_Channel`. |
| `Toe_Button` | None or 1–4, A–D | Button tapped when the pedal reaches the toe. |
| `Toe_Level` | 1–127 | Value the pedal must reach for that. Default 120. |
| `Heel_Button` | None or 1–4, A–D | Button tapped when the pedal returns to the heel. |
| `Heel_Level` | 0–127 | Value it must fall to for that. Default 7. |
| `Out_Min`, `Out_Max` | 0–127 | Values sent at the heel and at the toe. Defaults 0 and 127. With `Output` Tempo, the [tempo](#the-tempo-under-your-foot) at each, 30–284 BPM. |
| `Auto_Button` | None or 1–4, A–D | Button switched on as the pedal leaves the heel and off after resting there (auto-engage). |
| `Auto_Off_ms` | 10–2540 | How long the pedal must rest at the heel before that button goes off. Default 500. |
| `Output` | CC, PitchBend, CC14, Speed, Tempo, Wheel, Arrows, Switches, Zones or SysEx 0–15 | What the pedal sends: its CC with 7 bits, Pitch Bend, a 14-bit CC pair, [a stored SysEx message](#a-sysex-parameter) with its value in it, nothing but the [speed of the LFOs and sequences](#speed-of-the-lfos-and-sequences) or [the tempo](#the-tempo-under-your-foot) (firmware 1.60), or [scrolling on the computer](#scrolling-on-the-computer); Switches for a [box of switches](#a-box-of-switches-on-the-jack) in the jack; Zones to [tap a button in each zone](#zones-a-stepped-pedal). Default CC. |
| `Send_On_Bank` | Y / N | Send the pedal's position as a bank is entered, after its enter commands. Default N. Firmware 0.87. |
| `Takeover` | Jump, CatchUp or Scaled | What the pedal does with a CC left at another value than the foot's: jump to the foot, wait for the foot to reach it, or go on from it. Default Jump. Firmware 1.18. |
| `Display` | Off, Number, Bar or Bar+Label | Pedal readout. Bar+Label adds the assigning button’s label to the bar. Default Off. |
| `Box_1`, `Box_2`, `Box_3` | None, 1–4, A–D, Down or Up | With `Output` Switches, the switch each of the box's switches holds down. Default None. Firmware 1.10. |
| `Zones` | 2 to 8 of None, 1–4, A–D | With `Output` Zones, the button entering each zone taps, heel first, apart by spaces: `1 2 None 4`. Firmware 1.31. |

### BankExpression_Settings

Optional; one row per `Bank_Number` (0–31), rows may be missing or in any order.

| Column | Values | Meaning |
|---|---|---|
| `Exp1_CC`, `Exp2_CC` | empty, 0–127, Off, Speed, Tempo, Wheel or Arrows | CC the pedal sends while this bank is selected. Empty keeps `Exp1_CC` / `Exp2_CC` from `Global_Settings`; Off silences the pedal in this bank; Speed makes it set the [speed of the LFOs and sequences](#speed-of-the-lfos-and-sequences), stored as 0x82 (firmware 0.70); Tempo makes it set [the tempo](#the-tempo-under-your-foot), 0x87 (firmware 1.60), with Min and Max in BPM; Wheel and Arrows make it [scroll on the computer](#scrolling-on-the-computer), 0x84 and 0x85 (firmware 0.95). |
| `Exp1_Channel`, `Exp2_Channel` | empty or 1–16 | Channel for that pedal in this bank. Empty keeps the pedal's `Channel` from `Expression_Settings`. |
| `Exp1_Min`, `Exp1_Max`, `Exp2_Min`, `Exp2_Max` | empty or 0–127 | Values the pedal sends at the heel and at the toe in this bank. Empty keeps its `Out_Min` / `Out_Max` from `Expression_Settings`; each end is taken on its own. Firmware 0.33 or later. Where the pedal is on [Tempo](#the-tempo-under-your-foot) in this bank, BPM, 30–284. |

---

[← Tempo, clock, LFO and sequencer](07-tempo.md) · [Contents](README.md) · [The display →](09-the-display.md)
