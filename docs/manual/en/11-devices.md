# Templates and devices

**English** · [Español](../es/11-devices.md)

The pedal talks to a computer over USB and to the rest of your gear through its MIDI OUT socket. Everything a button sends goes out of both; what arrives over USB can change bank, light LEDs, press switches, set the tempo or go on to the DIN output.

![Where MIDI goes in and out](../images/midi-routes-en.svg)

Ready-made configurations under `python/templates/` put a device's main controls under your feet with nothing, or next to nothing, to set up on the device: the Fractal [FM3](#fractal-audio-fm3-template), [FM9](#fractal-audio-fm9-template) and [AM4](#fractal-audio-am4-template), the [Fender Tone Master Pro](#fender-tone-master-pro-template), the Line 6 [HX Stomp](#line-6-hx-stomp-template), [Helix](#line-6-helix-template), [Helix Stadium](#line-6-helix-stadium-template) and [POD Go](#line-6-pod-go-template), the Neural DSP [Quad Cortex](#neural-dsp-quad-cortex-template) and [Nano Cortex](#neural-dsp-nano-cortex-template), the [Eventide H90](#eventide-h90-template), the Strymon [TimeLine](#timeline), [BigSky](#bigsky), [Volante](#volante) and [Iridium](#iridium), the Meris [Enzo X, LVX and MercuryX](#meris-templates), the [Hotone Ampero II](#hotone-ampero-ii-template), the IK Multimedia [TONEX Pedal and TONEX Board](#ik-multimedia-tonex-templates), the [Valeton GP-200](#valeton-gp-200-template), the [Sonicake Pocket Master and Smart Box](#sonicake-pocket-master-and-smart-box-template), the Boss [RC-600](#boss-rc-600-template) and [GX-100 and GX-10](#boss-gx-100-and-gx-10-template), the [Universal Audio UAFX](#universal-audio-uafx-template) pedals and the [Kemper Player](#kemper-profiler-player-template), and on the computer [MainStage](#apple-mainstage), [Gig Performer](#gig-performer), [Cantabile](#cantabile), [Ableton Live](#ableton-live), [Neural DSP's plugins](#neural-dsp-plugins), the [irio pro](#irio-pro) guitar rig app and any DAW that takes a [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig); a [page turner](#page-turner-forscore-onsong-mobilesheets) for forScore, OnSong and MobileSheets and [Zoom](#zoom) for video calls, as a USB keyboard; [OBS Studio](#obs-studio-scenes-recording-and-streaming), its LEDs lit by OBS; and, for no device in particular, [ten momentary switches](#ten-momentary-switches). To use one, open it with **Open a CSV File…** in the configurator and press **Write to pedal**, or from a terminal:

```bash
.venv/bin/python python/CSV_to_Flash.py python/templates/FM3.csv
```

Each is built by a script from the device's own MIDI map, so a different channel or CC is a constant to change and the script to run again, as each section says. Or change the buttons in the configurator like any other configuration. For more than one device, see [Your rig](#your-rig-several-devices-at-once).

The same MIDI maps are in `python/lib/devices.json`, which both configurators read: **Device** on a command picks one of them by name, and a CC already written shows its name, as [The configurator](03-the-configurator.md#from-a-devices-midi-map) explains. Below them, **More devices** offers 589 more from [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi), kept in `python/lib/openmidi.json` and not checked against their manuals. A device that has neither is a few lines in `devices.json`.

## Your rig: several devices at once

Most boards have more than one device: a modeler and a delay, an amp and a looper, a program on the computer and a pedal on the floor. **Start from Your Rig…** in the desktop configurator's File menu, and **Your rig** in [the browser](14-in-the-browser.md#opening-a-configuration), make one configuration for up to four of them from their templates. Pick the main device first, then the others, each with the MIDI channel it is set to:

- **The main device's template is the configuration**: its presets in the banks, its looper and its footswitches, with everything it sends moved to its channel.
- **Each of the others brings the bank of its template that controls it**, its footswitches, its looper or its tracks, on its own channel, and with its name on the info line. It goes into a bank the main template leaves empty, or else in place of the main device's last preset bank. When the main template follows a setlist, the bank goes at the end of it, so Bank Up and Down reach it. A Pocket Master's tuner, on A and B together, needs one more free bank; without one it is left out, and the wizard says so.
- **Changes preset with the banks**, ticked, makes another device follow the main one: entering a bank that loads the main device's program 5 loads its program 5 as well. Save on each device the sound each song needs under the same number. Main templates that load no program on entering, such as the Kemper Player's, have nothing to follow, and the wizard says so.
- **Two devices cannot share a channel**: everything goes out of both USB and DIN, so the channel is what tells them apart.

When it is made, the configurator lists what to set on each device: its channel and what its template needs, that the DIN devices are chained from one's MIDI THRU to the next one's MIDI IN, and which devices listen on every channel out of the box, as the Ampero II and the GP-200 do, and need a channel of their own. The result is a new configuration, to change as you like and save under your own name. One device on channel 1 opens its template as it comes.

From a terminal, [Rig.py](13-command-line-tools.md#rig-a-configuration-for-your-devices) makes the same.

## Fractal Audio FM3 template

**`python/templates/FM3.csv`** is ready to flash for a Fractal Audio FM3 driven over the DIN output, and should suit an Axe-Fx III too, which is set up the same way; the [FM9](#fractal-audio-fm9-template) and [AM4](#fractal-audio-am4-template) have their own. Connect the pedal's MIDI OUT to the FM3's MIDI IN and power the pedal over USB.

| Banks | Buttons |
|---|---|
| 0–29, `P000`–`P029` | Entering the bank loads the FM3 preset with the same number. 1 2 3 4 A B are scenes 1–6, C latches the tuner, D taps the tempo |
| 30, `LOOP` | Looper: Record, Play/Stop, Undo, Once, Reverse, Half Speed, then tuner and tap |
| 31, `FX` | Engages and bypasses Drive 1, Compressor 1, Phaser 1, Chorus 1, Delay 1, Reverb 1, Wah 1 and Pitch 1 |

Bank Up / Down step through the presets, and a long press jumps ten. The scene buttons are an exclusive group, so the LED and the display show the scene last picked; pressing the lit one again darkens it without sending anything. The expression pedals are External 1 and 2, to attach to any parameter as a modifier.

The FM3 comes with no MIDI CC assigned, so on the FM3, under **SETUP > MIDI/Remote**, set its MIDI channel to 1 and assign:

| Page | Function | CC |
|---|---|---|
| Other | Tempo Tap | 14 |
| Other | Tuner | 15 |
| Other | Scene Select | 34 |
| External | External 1, External 2 | 16, 17 |
| Looper | Record, Play, Undo, Once, Reverse, Half Speed | 20–25 |
| Bypass | Drive 1, Compressor 1, Phaser 1, Chorus 1, Delay 1, Reverb 1, Wah 1, Pitch 1 | 40–47 |

To use other numbers, or another channel, change the constants at the top of `python/make_fm3_template.py` and run it again, or edit the buttons in the configurator. Presets above 29, or in the FM3's banks B to D, take a Program Change with `BankSelect_(PC)` set to 128 times the FM3 bank and `BankSelectHighByte_(PC)` to `Y`, so that CC#0 carries the bank.

## Fractal Audio FM9 template

**`python/templates/FM9.csv`** is the FM3 template for an FM9 (owner's manual for firmware 3): the same banks and buttons, and the same CCs, so the table above is what to assign under **SETUP > MIDI/Remote**, and an FM3 and an FM9 can share a setup. Two differences:

- Entering bank 0–29 sends CC#0 0 before the Program Change, as the FM9 has 512 presets in four banks of 128, CC#0 0–3. To play presets from another of them, change `PRESET_BANK` at the top of `python/make_fm9_template.py` and run it again.
- The FM9 has eight scenes: 1 2 3 4 A B are scenes 1–6, and a long press of A or B picks scene 7 or 8.

The configurator's **Device** menu lists it as the FM9, but a configuration opened from a file is named as an FM3, since the numbers are the same. Tried on the pedal and the simulated pedal: every button sends what the tables say. Not yet tried with an FM9.

## Fractal Audio AM4 template

**`python/templates/AM4.csv`** is ready to flash for a Fractal Audio AM4 (owner's manual 1.0.2). The AM4 has four blocks to a preset, four scenes, and no looper. Connect the pedal's MIDI OUT to the AM4's MIDI IN.

| Banks | Buttons |
|---|---|
| 0–25, `BK A`–`BK Z` | The AM4's banks: 1 2 3 4 load presets A1–A4 to Z4, Program Changes 0–103, and A B C D are scenes 1–4. Both are exclusive groups, so the lit buttons are the preset and the scene playing |
| 31, `FX` | FX 1–4 on and off, the Amp block's channel A or B, the tuner and tap |

The AM4 comes with no MIDI CC assigned either: under **SETUP > MIDI/Remote**, set its channel to 1 and assign Tap Tempo 14, Tuner 15, External 1 and 2 16 and 17, Scene Select 34, FX 1–4 Bypass 40–43 and Amp Channel 48, the FM3 template's numbers where the function is the same. FX 1–4 are the slots, whatever block is in each, so the labels `FX1`–`FX4` are worth renaming after what your presets put there. Tried on the pedal and the simulated pedal: every button sends what the tables say. Not yet tried with an AM4.

## Line 6 HX Stomp template

**`python/templates/HX_Stomp.csv`** is ready to flash for a Line 6 HX Stomp driven over the DIN output. Connect the pedal's MIDI OUT to the HX Stomp's MIDI IN and power the pedal over USB.

| Banks | Buttons |
|---|---|
| 0–29, `01A`–`10C` | Entering the bank loads the HX Stomp preset with the same name, 01A to 10C. 1 2 3 are snapshots 1–3, 4 opens and closes the tuner, A B C press FS1–FS3 and D taps the tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play/Stop, Half Speed, Play Once, Undo, Reverse, then tap |
| 31, `FS` | FS1–FS5, previous and next snapshot, and the tuner |

Bank Up / Down step through the presets, and a long press jumps ten. The snapshot buttons are an exclusive group, so the LED and the display show the snapshot last picked; pressing the lit one again darkens it without sending anything. FS1–FS5 act as if you stepped on the HX Stomp's footswitch in Stomp mode, so they switch whatever is assigned to it, and the expression pedals move the HX Stomp's EXP 1 and EXP 2 controllers.

The HX Stomp has a fixed MIDI map, so it needs no assignments: under **Global Settings > MIDI/Tempo**, set the MIDI Base Channel to 1 and turn MIDI PC Receive on. The template sends:

| Function | CC | Values |
|---|---|---|
| EXP 1, EXP 2 | 1, 2 | the pedals |
| FS1–FS5 | 49–53 | 127 and 0, each one a press |
| Looper Record / Overdub | 60 | 127 records, 0 overdubs |
| Looper Play / Stop, Play Once, Undo | 61, 62, 63 | |
| Tap Tempo | 64 | 127, on the press only |
| Looper Reverse, Half Speed | 65, 66 | |
| Tuner | 68 | |
| Snapshot | 69 | 0–2 snapshots 1–3, 8 next, 9 previous |

To use another channel, change `CHANNEL` at the top of `python/make_hx_stomp_template.py` and run it again, or edit the buttons in the configurator. Presets above 10C take a Program Change with the preset number, 0 to 125.

## Line 6 Helix template

**`python/templates/Helix.csv`** is ready to flash for a Line 6 Helix Floor or Helix LT, which share a MIDI map (owner's manuals, firmware 3.80). Connect the pedal's MIDI OUT to the Helix's MIDI IN.

| Banks | Buttons |
|---|---|
| 0–29, `01A`–`08B` | Entering the bank loads the preset with the same name, 01A to 08B, from the setlist the Helix is on. 1 2 3 4 A B are snapshots 1–6, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play / Stop, Half Speed, Play Once, Undo, Reverse, then tap |
| 31, `FS` | FS1–FS4 on the top row and FS7–FS10 on the bottom one, as laid out on the Helix |

The snapshot buttons are an exclusive group, as on the HX Stomp. The footswitch buttons act as if you stepped on the Helix's own, in whatever mode it is in. Under **Global Settings > MIDI/Tempo**, set the MIDI Base Channel to 1 and MIDI PC Receive on. The template sends:

| Function | CC | Values |
|---|---|---|
| EXP 1, EXP 2 | 1, 2 | the pedals |
| FS1–FS5, FS7–FS11 | 49–53, 54–58 | 127 and 0, each one a press; FS6 is MODE |
| Looper Record / Overdub | 60 | 127 records, 0 overdubs |
| Looper Play / Stop, Play Once, Undo | 61, 62, 63 | |
| Tap Tempo | 64 | 127, on the press only |
| Looper Reverse, Half Speed | 65, 66 | |
| Tuner | 68 | |
| Snapshot | 69 | 0–5 snapshots 1–6; 6 and 7 are snapshots 7 and 8, 8 next, 9 previous |

Not used by the template but in the device dictionary: FS5 and FS11, the EXP toe switch (59), the Looper block (67), the MODE switch (71), the previous and next preset (72 with 0 and 127), and EXP 3 (3, Helix Floor only). A setlist is CC#32 before the Program Change, 0 for FACTORY 1: set `BankSelect_(PC)` on the banks' enter lists.

## Line 6 Helix Stadium template

**`python/templates/Helix_Stadium.csv`** is ready to flash for a Line 6 Helix Stadium or Stadium XL, from the MIDI page of its manual. Its map is not the Helix's: there is no CC that presses a footswitch, and the tuner and the looper have other numbers. Connect the pedal's MIDI OUT to the Stadium's MIDI IN.

| Banks | Buttons |
|---|---|
| 0–29, `1A`–`8B` | Entering the bank loads the user preset of the same name, with CC#32 1 before the Program Change. 1 2 3 4 A B are snapshots 1–6, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | The Looper block on and off, Record, Overdub, Play / Stop, Play Once, Undo, Half Speed and Reverse; a long press on Undo clears the loop |
| 31, `MODE` | The footswitch mode, Stomp A, Stomp B, Preset or Snapshot, as an exclusive group; then previous and next preset, previous and next snapshot |

The Stadium has two MIDI channels, under **Global Settings > MIDI**: the template sends on the Global MIDI Channel, 1. The CCs you learn to blocks go on the other one, Bypass/Ctrl, 2 at first, for any button in the configurator. The template sends:

| Function | CC | Values |
|---|---|---|
| Bank Select before each preset | 32 | 1: User Presets 1A–32D; 2, 3 and 4 the next 128 each |
| EXP 1, EXP 2 | 1, 2 | the pedals |
| A top panel button | 9 | 34 opens and closes the tuner, 12 and 13 the previous and next preset |
| Footswitch mode | 37 | 0 Stomp A, 1 Stomp B, 2 Preset, 3 Snapshot |
| Looper Clear, Undo / Redo | 52, 53 | 127, on the press only |
| Looper Half Speed, Reverse | 54, 55 | 127 on, 0 off |
| Looper Record / Overdub | 58 | 127 records, 0 overdubs |
| Looper Play / Stop | 59 | 127 plays, 0 stops |
| Looper Play Once | 60 | 127, on the press only |
| Looper block | 62 | 127 on, 0 off |
| Tap Tempo | 64 | 127, on the press only |
| Snapshot | 69 | 0–7 snapshots 1–8, 8 next, 9 previous |

To load another folder, change `FOLDER` at the top of `python/make_helix_stadium_template.py` and run it again.

## Line 6 POD Go template

**`python/templates/POD_Go.csv`** is for a Line 6 POD Go or POD Go Wireless, from its owner's manual (firmware 2.50). The POD Go takes MIDI over its USB port only, and that port is a device, like the pedal's: two devices cannot talk to each other over USB. Put a USB MIDI host box between them, one with a DIN input: the pedal's MIDI OUT into the box, the box's USB A socket to the POD Go. Through a computer, routing the pedal's USB port to the POD Go's, works as well.

| Banks | Buttons |
|---|---|
| 0–29, `01A`–`08B` | Entering the bank loads the preset of the same name. 1 2 3 4 are snapshots 1–4, A and B press FS1 and FS2, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play / Stop, Half Speed, Play Once, Undo, Reverse, then tap |
| 31, `FS` | FS1–FS8; FS7 and FS8 are the switches on the POD Go's EXP 2 jack |

Under **Global Settings > MIDI/Tempo**, set the MIDI Channel to 1 and Tx/Rx MIDI PC on. The CCs are the HX Stomp's, above, with FS1–FS8 on 49–56 and snapshots 1–4 on CC 69 with 0–3.

## Neural DSP Quad Cortex template

**`python/templates/Quad_Cortex.csv`** is ready to flash for a Neural DSP Quad Cortex driven over the DIN output. Connect the pedal's MIDI OUT to the Quad Cortex's MIDI IN and power the pedal over USB.

| Banks | Buttons |
|---|---|
| 0–29, `P000`–`P029` | Entering the bank loads the preset with the same number from the My Presets setlist. 1 2 3 4 A B are scenes A–F, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | Looper X: Record / Overdub, Play / Stop, Undo / Redo, the Looper X view, One Shot, Half Speed, Reverse, then tap |
| 31, `FS` | Footswitches A–H, as laid out on the Quad Cortex: A–D on the bottom row, E–H on the top one |

Bank Up / Down step through the presets, and a long press jumps ten. The scene buttons are an exclusive group, so the LED and the display show the scene last picked; pressing the lit one again darkens it without sending anything. The footswitch buttons act as if you stepped on the Quad Cortex's own, so they switch whatever is assigned to it in the mode it is in, and the expression pedals move its Expression Pedal 1 and 2. Button 4 of the looper bank opens the Looper X view on one press and closes it on the next; One Shot, Half Speed and Reverse light while they are on, counted from when the looper was opened.

The Quad Cortex has a fixed MIDI map, so it needs no assignments: under **Settings > Device > MIDI**, set its MIDI Channel to 1, or OMNI. The template sends, from the Quad Cortex manual (CorOS 4.2.0):

| Function | CC | Values |
|---|---|---|
| Bank Select before each preset | 0, 32 | 0 and 1: presets 0–127 of My Presets |
| Expression Pedal 1, 2 | 1, 2 | the pedals |
| Footswitches A–H | 35–42 | 127 and 0, each one a press |
| Scene | 43 | 0–5, scenes A–F |
| Tap Tempo | 44 | 127, on the press only |
| Tuner | 45 | 127 opens, 0 closes |
| Looper X view | 48 | 127 opens, 0 closes |
| Looper X One Shot, Half Speed, Reverse | 50, 51, 55 | 127, each one a switch |
| Looper X Record / Overdub, Play / Stop, Undo / Redo | 53, 54, 56 | 127, on the press only |

To use another channel, or another setlist, change `CHANNEL` or `SETLIST` at the top of `python/make_quad_cortex_template.py` and run it again: `SETLIST` is the Bank Select LSB, 0 for Factory Presets, 1 for My Presets and 2 to 12 for the user setlists. Scenes G and H are CC 43 with 6 and 7, for any button in the configurator.

The **Quad Cortex Mini** has the same MIDI map, on 3.5 mm TRS MIDI Type A sockets instead of DIN ones: it takes the same template through a DIN to TRS Type A adapter. With four footswitches, the template's footswitches A–D are the Mini's Page I and E–H its Page II.

## Neural DSP Nano Cortex template

**`python/templates/Nano_Cortex.csv`** is ready to flash for a Neural DSP Nano Cortex with NanOS 2.1 or later, from its manual's incoming CCs; NanOS 2.0 answered Program Changes only.

The Nano Cortex takes MIDI on its EXP/MIDI jack, a TRS MIDI Type A input. The pedal's MIDI OUT is a DIN socket, so it needs a **DIN to TRS Type A** adapter or cable: tip from DIN pin 5, ring from pin 4, sleeve from pin 2. Two things leave the Nano Cortex deaf to any controller, and are what is behind the "my controller sends nothing" threads on the Neural DSP forum:

- the jack set to Expression Pedal. Set it to MIDI in the app's settings; the jack then takes no expression pedal, and the pedal's own move the Nano Cortex's expression over MIDI instead;
- a Type B adapter, which has tip and ring the other way round. Type A and Type B adapters look the same: check which one you have.

If it still hears nothing, try the pedal's USB into a computer and a MIDI monitor first, to see what the pedal sends, then a short cable and adapter on the DIN output.

| Banks | Buttons |
|---|---|
| 0–30, `P01`–`P31` | Entering the bank loads presets 1 to 31, Program Change 0 to 30. 1 switches the capture, 2 3 4 A B the FX slots 1–5, C opens and closes the tuner, D taps the tempo |
| 31, `SLOT` | Every slot on and off: Gate, Capture, Cab and FX 1–5 |

Set the Nano Cortex's MIDI channel to 1. The template sends:

| Function | CC | Values |
|---|---|---|
| Expression | 1 | both pedals |
| Gate, Capture, Cab | 34, 35, 36 | 127 on, 0 off |
| FX slots 1–5 | 37–41 | 127 on, 0 off |
| Tap Tempo | 42 | 127, on the press only |
| Tuner | 43 | 127 opens, 0 closes |

The slot buttons light from what the pedal last sent, not from the preset: a preset that loads with a slot off leaves its button lit until pressed. Presets 32 to 64 are Program Changes 31 to 63, for any button in the configurator.

## Eventide H90 template

**`python/templates/H90.csv`** is ready to flash for an Eventide H90 driven over the DIN output. Connect the pedal's MIDI OUT to the H90's MIDI IN and power the pedal over USB.

| Banks | Buttons |
|---|---|
| 0–30, `P001`–`P031` | Entering the bank loads Program 1 to 31 of the current Playlist. 1 and 2 switch Preset A and Preset B on and off, 3 the whole Program, 4 A B are HotSwitches 1–3, C opens and closes the tuner, D taps the tempo |
| 31, `PERF` | PERFORM 1–6, the Program's Performance Parameters, then tuner and tap |

The H90 switches each of these on a value of 64 or more, whatever state it is in, so every press sends 127 and the LED only takes turns: it can be out of step with the H90 after a Program loads. The expression pedals move the Program's HotKnob and its output gain.

The H90 comes with no MIDI CC mapped, so under **System > MIDI**, set its MIDI channel to 1, then under **Global Control** map:

| Global Control | CC |
|---|---|
| P HotKnob, P Out Gain | 16, 17 (the expression pedals) |
| P Act/Byp, A Act/Byp, B Act/Byp | 20, 21, 22 |
| HS1, HS2, HS3 | 23, 24, 25 |
| Tuner, Tap Tempo | 26, 27 |
| PERFORM 1–6 | 40–45 |

The H90 counts Program Changes from 1 by default, so the template's first, PC 0, is what the H90 shows as PC 1. If each bank loads the Program next to the one its name says, change **PC Offset** in System > MIDI. To use other numbers, change the constants at the top of `python/make_h90_template.py` and run it again.

## Strymon templates

Four templates for Strymon's MIDI pedals, each on the pedal's own MIDI map, so nothing is assigned on it. Each loads a preset per bank, the first 30 or so; the Strymon counts its presets in MIDI banks of 128, so a preset above 127 takes a Program Change with `BankSelect_(PC)` set to 128 times the MIDI bank and `BankSelectHighByte_(PC)` to `Y`, which sends CC#0 with the bank as the manuals ask.

A Strymon loads a preset engaged, so its bypass button is lit while it is **bypassed**. Tap is Remote Tap, CC 93, sent on the press only.

### TimeLine

**`python/templates/TimeLine.csv`**, from the TimeLine manual, rev H. Connect the pedal's MIDI OUT to the TimeLine's MIDI IN and, in its Globals, set MIDI Channel to 1 and turn MIDI Continuous Controllers and MIDI Patch Change on.

| Banks | Buttons |
|---|---|
| 0–29, `00A`–`14B` | Entering the bank loads the preset of the same name. 1 bypasses, 2 switches Infinite Repeats, D taps the tempo |
| 30, `LOOP` | The looper: Record, Play, Stop, Undo, Redo, Reverse, Half Speed, then tap |
| 31, `FS` | The TimeLine's A and B footswitches, the looper's Pre/Post, bypass, infinite repeats and tap |

| Function | CC | Values |
|---|---|---|
| Bypass | 102 | 0 bypasses, 127 engages |
| Infinite Repeats | 97 | 127 on, 0 off |
| Looper Stop, Play, Record, Undo, Redo | 85, 86, 87, 89, 90 | any value |
| Looper Reverse, Half Speed, Pre/Post | 94, 95, 96 | any value switches it |
| A and B footswitches | 80, 82 | 0 on the press, 127 on the release, the manual's "down=0 up=127" |
| Expression pedal 1, 2 | 100, 14 | the TimeLine's expression, and Mix |

### BigSky

**`python/templates/BigSky.csv`**, from the BigSky manual, rev D. Set up as the TimeLine.

| Banks | Buttons |
|---|---|
| 0–30, `00A`–`10A` | Entering the bank loads the preset of the same name. 1 bypasses, 2 holds the reverb while pressed, 3 latches the hold, D taps the tempo |
| 31, `FS` | The BigSky's A, B and C footswitches, bypass, hold and tap |

The hold is the BigSky's Press/Hold switch, CC 97: whether it holds infinite or freezes is the preset's own setting. The A, B and C footswitches are CC 80, 82 and 81, sent as the TimeLine's; bypass is CC 102, and the expression pedals are the BigSky's expression, CC 100, and Mix, CC 15.

### Volante

**`python/templates/Volante.csv`**, from the Volante manual, rev E. Connect the pedal's MIDI OUT to the Volante's MIDI IN; the Volante listens on channel 1 out of the box.

| Banks | Buttons |
|---|---|
| 0–29, `P000`–`P029` | Entering the bank loads the preset of the same number, 0 to 7 being the eight on the Volante's buttons. 1 bypasses, 2 reverses, 3 pauses with the ramp, 4 holds the echo, oscillating, while pressed, D taps the tempo |
| 30, `SOS` | The SOS looper: SOS mode on and off, Record / Splice / Clear, Exit, reverse, pause, then tap |
| 31, `HEAD` | The four playback heads, echo and reverb on and off, then tap |

| Function | CC | Values |
|---|---|---|
| Playback heads 1–4 | 21–24 | 127 on, 0 off |
| SOS mode, Pause (ramp), Reverse, Infinite Hold | 41, 43, 44, 45 | 127 on, 0 off |
| SOS Record / Splice / Clear, Exit SOS Looper | 49, 50 | any value |
| Echo, Reverb | 78, 79 | 127 on, 0 off |
| Bypass | 102 | 0 bypasses, 127 on |
| Expression pedal 1, 2 | 100, 12 | the Volante's expression, and Echo Level |

The heads, echo and reverb buttons start dark whatever the preset has on.

### Iridium

**`python/templates/Iridium.csv`**, from the Iridium manual, rev D. The Iridium has no DIN socket: its MIDI goes into the EXP jack, through Strymon's MIDI EXP cable or any TRS MIDI adapter from the pedal's MIDI OUT. Set the jack to Digital mode first: power the Iridium up holding FAV and turn LEVEL until the ON LED is blue. It listens on channel 1 out of the box.

| Banks | Buttons |
|---|---|
| 0–31, `P000`–`P031` | Entering the bank loads the preset of the same number, 0 being the one on FAV. 1 2 3 choose the amp, Round, Chime or Punch, A B C the room, small, medium or large, and D bypasses |

The amp and room buttons are two exclusive groups, so the LEDs show the choice last made; they start dark, as the preset's own choice is not known. Amp is CC 19 with 1 to 3, room size CC 18 with 1 to 3, bypass CC 102. The expression pedals are the Iridium's volume pedal, CC 7, and Drive, CC 13.

## Meris templates

**`python/templates/Enzo_X.csv`**, **`LVX.csv`** and **`MercuryX.csv`**, for the Meris X pedals, from their manuals (v1.5.1, the MercuryX's v1.5), on their own MIDI map, so nothing is assigned on them. Connect the pedal's MIDI OUT to the Meris's MIDI IN and, in its Globals, set MIDI CHANNEL to 1.

| Banks | Buttons |
|---|---|
| 0–16, `P01`–`P97` | Six presets a bank, two of the Meris's banks of three: 1, 2, 3 on top and A, B, C below, each a Program Change; bank 16 has presets 97–99 and, on A, B and C, the three favorites (`FAV1`–`FAV3`, PC 100–102). 4 bypasses, and held opens the tuner. D taps the tempo; on the MercuryX, which takes no tap over MIDI, D is the Hold Modifier, held while pressed |
| 31, `CTL` | Bypass, the Hold Modifier while pressed, the tuner and tap; on the LVX, the looper's Record / Overdub, Play / Stop, FX1 and FX2 on A, B, C and 4 |

Banks 17–30 are empty: Bank Down from bank 0 goes straight to `CTL`.

| Function | CC | Values |
|---|---|---|
| Bypass | 14 | 0 bypasses, 127 enables |
| Tap | 99 | 127, on the press only (Enzo X and LVX) |
| Tuner | 117 | 127, each press opens or closes it |
| Hold Modifier | 118 | 127 on the press, 0 on the release, as the manuals ask |
| LVX looper: Record / Overdub, Play / Stop, FX1, FX2 | 100–103 | 127 |
| Expression pedal 1, 2 | 4, and 60 on the Enzo X or 1 | the Meris's expression, and Mix |

The bypass button is lit while the Meris is **bypassed**, and starts dark, taking the Meris to be enabled: if it was bypassed, the first press enables it. The preset buttons only flash: the Meris's screen shows which preset is on. Tried in the simulated pedal; not yet tried with a Meris.

The Meris pedals answer no request for their preset or its state that is documented, so there is no two way with them as with a Kemper or a GT-1000.

## Hotone Ampero II template

**`python/templates/Ampero_II.csv`** is ready to flash for a Hotone Ampero II, from its MIDI Control Information List (firmware V1.0.2). Connect the pedal's MIDI OUT to the Ampero II's MIDI IN; out of the box it listens on every channel, Omni, from MIDI IN and USB alike.

| Banks | Buttons |
|---|---|
| 0–29, `01-1`–`08-2` | Entering the bank loads the patch of the same name. 1 2 3 4 are scenes 1–4, A and B the effect slots on FS1 and FS2, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | The looper: its menu, Record / Overdub, Play / Stop, Undo / Redo, Clear, Half Speed and Reverse, lit while on, then tap |
| 31, `FS` | The drum machine's menu and Play / Stop, the tuner, bypass, lit while bypassed, and the effect slots on FS1–FS4 |

| Function | CC | Values |
|---|---|---|
| Patch Volume, Expression Pedal (EXP 3) | 7, 11 | the expression pedals; volume goes 0–100 |
| Scene | 25 | 1–4 |
| Drum Machine menu, Play / Stop | 36, 37 | 127 on, 0 off |
| Tuner, Looper menu | 60, 62 | 127 on, 0 off |
| Looper Rec / Overdub, Undo / Redo, Clear | 63, 67, 68 | 127, on the press only |
| Looper Play / Stop | 64 | 127 plays, 0 stops |
| Looper Speed, Playback | 65, 66 | 0 half speed, reverse; 127 back to normal |
| Tap Tempo | 76 | 127, on the press only |
| Engage / Bypass | 78 | 0 analog bypass, 2 engages |
| FS 1–4 Effect Slot | 79–82 | 127, then 0 |

A patch above 128 takes a Program Change with `BankSelect_(PC)` set to 128 and `BankSelectHighByte_(PC)` to `Y`, 256 above 256, which sends CC#0 1 or 2. The Ampero II Stomp and Stage have maps of their own, three and five patches to a bank and five scenes, so the patch names would not match.

## IK Multimedia TONEX templates

The TONEX Pedal and the TONEX Board have MIDI maps of their own, from their user manuals. The TONEX ONE+ has the Pedal's CCs on a 3.5 mm TRS MIDI Type A socket, through a DIN to TRS Type A adapter, with 20 presets; the TONEX ONE and the TONEX Plug have no MIDI.

### TONEX Pedal

**`python/templates/TONEX_Pedal.csv`** is ready to flash for a TONEX Pedal (manual 1.6.22). Connect the pedal's MIDI OUT to its MIDI IN and set its MIDI CH to 1.

| Banks | Buttons |
|---|---|
| 0–30, `00A`–`10A` | Entering the bank loads the preset of the same name, Program Change 0 to 30. 1 bypasses the preset, lit while bypassed; 2 3 4 A B switch the noise gate, compressor, modulation, delay and reverb; C opens and closes the tuner, D taps the tempo |
| 31, `NAV` | Bank down and up, preset down and up, bypass, tuner and tap |

| Function | CC | Values |
|---|---|---|
| Expression, Gain | 11, 102 | the pedals |
| Preset on / bypass | 12 | 127 on, 0 bypassed |
| Gate, Compressor, Modulation, Delay, Reverb | 14, 18, 32, 2, 75 | 127 on, 0 off |
| Tuner | 9 | 127 opens, 0 closes |
| Tap Tempo | 10 | 127, on the press only |
| Preset down, up; bank down, up | 86, 87, 89, 90 | 127, on the press only |

No Bank Select goes before the Program Changes: the TONEX Pedal starts on its first 128 presets, 00A to 42B, and its CC#32, which a Bank Select would send, switches the modulation. Presets from 42C up take CC#0 1 first, a CC command on the button before the Program Change.

### TONEX Board

**`python/templates/TONEX_Board.csv`** is ready to flash for a TONEX Board (manual 1.1.0). Connect the pedal's MIDI OUT to its MIDI IN and set its MIDI channel to 1.

| Banks | Buttons |
|---|---|
| 0–30, `01A`–`11A` | Entering the bank loads the preset of the same name from setlist 01, with CC#0 0 before the Program Change. 1 2 3 are scenes A–C, 4 opens and closes the tuner, A B C press footswitches A–C, D taps the tempo |
| 31, `MODE` | The mode, Preset, Scene or Stomp, as an exclusive group; the tuner; the previous and next mode; tap |

| Function | CC | Values |
|---|---|---|
| Setlist, before each preset | 0 | 0–11, setlists 01–12 |
| Footswitches A, B, C | 35, 36, 37 | 127, each one a press |
| Scene | 39 | 0–2, scenes A–C |
| Tuner | 41 | 127 opens, 0 closes |
| Mode | 43 | 0 Preset, 1 Scene, 2 Stomp |
| Previous, next mode | 44 | 0, 127 |
| Tap Tempo | 45 | 127, on the press only |

The Board has no CC for an expression pedal, so the template sets both pedals to `Speed`, which sends nothing: plug expression pedals into the Board itself. To use another setlist, change `SETLIST` at the top of `python/make_tonex_board_template.py` and run it again.

## Valeton GP-200 template

**`python/templates/GP-200.csv`** is ready to flash for a Valeton GP-200, from its MIDI Control Information List (firmware V1.7.4). Connect the pedal's MIDI OUT to the GP-200's MIDI IN; out of the box it listens on every channel, Omni, from MIDI IN and USB alike.

| Banks | Buttons |
|---|---|
| 0–29, `01A`–`08B` | Entering the bank loads patch 01-A to 08-B. 1 2 3 4 A B switch the distortion, amp, modulation, delay, reverb and wah modules, C opens and closes the tuner, D taps the tempo |
| 30, `LOOP` | The looper on and off, Record, Play / Stop, Auto Record, Half Speed and Reverse, lit while on, Delete, then tap |
| 31, `CTRL` | CTRL 1–8 |

| Function | CC | Values |
|---|---|---|
| Bank Select before each patch | 0 | 1: patches 01-A to 32-D; 0 for 33-A to 64-D |
| Patch Volume, EXP 1 | 7, 11 | the pedals, 0–100 |
| DST, AMP, MOD, DLY, RVB, WAH | 49, 50, 54, 55, 56, 57 | 127 on, 0 off |
| Tuner, Looper | 58, 59 | 127 on, 0 off |
| Looper Record, Auto Record, Delete | 60, 61, 65 | 127, on the press only |
| Looper Play / Stop | 62 | 127 plays, 0 stops |
| Looper Speed, Direction | 63, 64 | 0 half speed, reverse; 127 back to normal |
| CTRL 1–4, 5–8 | 69–72, 76–79 | 127 and 0 |
| Tap Tempo | 75 | 127, on the press only |

The Bank Select's values are the other way round from what one would think, 1 for the first 128 patches; the template sends it with every patch. The GP-200LT has the same map, without CTRL 5–8, on 3.5 mm TRS MIDI sockets: check in its manual which TRS type its adapter is.

## Sonicake Pocket Master and Smart Box template

**`python/templates/Sonicake_Pocket_Master.csv`** plays a Sonicake Pocket Master or Smart Box from its stock MIDI map, on channel 1, in bank 0, `PMSB`. Connect the pedal's MIDI OUT to the unit's MIDI IN.

| Buttons | What they do |
|---|---|
| A B C D, 1 2 3 4 | Presets P01–P08, as CC 1 with the preset's number. They are a group, so the lit one is the preset you are on, and pressing it lit loads it again |
| Long press | The button's module on or off, CC 44–51 at 127 and 0: FX1, DRV, AMP and IR on A–D, EQ, FX2, DLY and RVB on 1–4 |
| A and B together | The tuner, CC 58 |
| Expression pedals | 1 is the Smart Box's expression, CC 11, which the Pocket Master's MIDI list does not have; 2 is the preset volume, CC 7, from 0 to 100 |

Contributed by geppo1988, from his fork's device maps; not tried here, as there is no Sonicake at hand. To put it in a bank of your own configuration, save bank 0 as a [song](04-banks.md#songs-a-bank-in-a-file-of-its-own) and load it there.

## Boss RC-600 template

**`python/templates/RC-600.csv`** is ready to flash for a Boss RC-600 Loop Station. Connect the pedal's MIDI OUT to the RC-600's MIDI IN; it listens on channel 1 out of the box (MENU > MIDI > RX CH CTL).

| Banks | Buttons |
|---|---|
| 0–30, `M001`–`M031` | Entering the bank recalls memory 01 to 31. 1 2 3 record and play tracks 1–3, 4 undoes and redoes, A starts every track, B stops them, C clears the current track, D taps the tempo |
| 31, `TRKS` | Tracks 4–6, then the same undo, start, stop, clear and tap |

Memories and start / stop need nothing: a Program Change 0 to 98 recalls memory 01 to 99, and MIDI Start and Stop start and stop the tracks as the memory's ALL START and ALL STOP settings say. The rest has no MIDI CC out of the box: set these up under **MEMORY > ASSIGN**, each ASSIGN with SW ON, SOURCE MODE MOMENT, and ACT LOW 0 and ACT HIGH 127:

| SOURCE | TARGET |
|---|---|
| MIDI CC#80, 81, 82 | TRK1 REC/PLY, TRK2 REC/PLY, TRK3 REC/PLY |
| MIDI CC#86, 87, 88 | TRK4 REC/PLY, TRK5 REC/PLY, TRK6 REC/PLY |
| MIDI CC#83, 84, 85 | CUR.TRK UN/RED, CUR.TRK CLEAR, TAP TEMPO |
| MIDI CC#70, 71 | the expression pedals: LOOP LEVEL, or a track's level |

The RC-600 keeps the ASSIGN settings in each memory, so they have to be in, and written to, every memory the template recalls. Every button sends 127 on the press and 0 on the release.

## Kemper Profiler Player template

**`python/templates/Kemper_Player.csv`** is ready to flash for a Kemper Profiler Player. The Player has no DIN sockets: plug the pedal's USB into the Player's USB A socket, where the Player acts as host and powers it. That is the link whose Active Sensing, a byte every 300 ms, stalls the stock firmware; this one reads and drains everything that arrives, so the link never backs up.

| Banks | Buttons |
|---|---|
| 0–9, `BK01`–`BK10` | The Player's ten banks of five rigs. Entering the bank preselects it, 1 2 3 4 A load rigs 1–5 of it, B and C press the Player's effect buttons I and II, and D taps the tempo |
| 10, `FX` | Modules A, B, DLY and REV, then the four effect buttons I to IIII |
| 11, `TOOL` | Tuner, rotary speed, delay infinity, freeze, all effects at once, delay and reverb again but keeping their tails, and tap |

Only those twelve banks are in use, so the template turns `Setlist_Mode` on and Bank Up / Down walk them and skip the empty ones; a long press jumps five. The rig buttons are an exclusive group, so the LED and the display show the rig last picked and pressing the lit one again sends nothing. Entering a bank only preselects it on the Player: the rig changes when you press one of the five, which is what keeps the sound from jumping about while you walk the banks with your foot.

The Player has a fixed MIDI map, so it needs no assignments: it listens on all sixteen channels unless **System Settings > MIDI In Channel** says otherwise. The template sends:

| Function | CC | Values |
|---|---|---|
| Wah pedal, Volume pedal | 1, 7 | the two expression pedals |
| All modules at once | 16 | 127 inverts every module |
| Module A, module B | 17, 18 | 127 and 0 |
| Delay, reverb | 26, 28 | 127 and 0, tails cut |
| Delay, reverb keeping the tails | 27, 29 | 127 and 0 |
| Tap Tempo | 30 | 127, on the press only |
| Tuner | 31 | 127 opens it, 0 closes it |
| Rotary speed, delay infinity, freeze | 33, 34, 35 | 127, and each press flips it |
| Bank preselect | 47 | 0–9, sent when you enter one of the ten rig banks |
| Rigs 1–5 of the bank | 50–54 | 1, which is what loads the rig |
| Effect buttons I–IIII | 75–78 | 127 and 0 |

To use another channel, change `CHANNEL` at the top of `python/make_kemper_player_template.py` and run it again, or edit the buttons in the configurator. The fifty rigs also answer to a plain Program Change: the Player's manual numbers them 1 to 50, which is `Number` 0 to 49 here.

## Fender Tone Master Pro template

**`python/templates/Tone_Master_Pro.csv`** is ready to flash for a Fender Tone Master Pro, from the MIDI CC chart of its owner's manual for firmware 1.8, the release in which Fender corrected that chart. Connect the pedal's MIDI OUT to its MIDI IN; out of the box it listens on every channel, and since firmware 1.7 it takes MIDI over USB as well (**Global Settings > I/O > MIDI**).

| Banks | Buttons |
|---|---|
| 0–29, `P001`–`P030` | Entering the bank loads preset 1 to 30, CC#0 0 then a Program Change. 1 2 3 4 A B switch effects footswitches FS1–FS6, C the tuner, D taps the tempo |
| 30, `LOOP` | The looper: REC/DUB, PLAY/STOP, 1-SHOT, UNDO, 1/2 SPEED, REVERSE, volume down and up |
| 31, `CTRL` | FS7 and FS8, Amp Control 1 and 2, the previous and next song, the tuner and tap |

| Function | CC | Values |
|---|---|---|
| Preset bank, before each preset | 0 | 0–3: presets 1–128, 129–256, 257–384, 385–504 |
| Expression pedals 1 and 2 | 1, 2 | the two pedals |
| Effects FS1–FS4, FS5–FS8 | 21–24, 26–29 | 127 on, 0 off; there is no CC 25 |
| Tap Tempo | 64 | 127, on the press only |
| Amp Control 1, 2 | 66, 67 | 127 on, 0 off |
| Tuner | 68 | 127 on, 0 off |
| Next song, previous song | 69, 70 | 127, on the press only |
| Looper | 103–110 | 127, on the press only |

What a footswitch does is the preset's own: an effect on and off, a scene, a parameter. Turning a scene's footswitch off goes back to the preset as saved. The Tone Master Pro reports nothing back, so the lights show what the pedal pressed. To use another bank of presets, change `PRESET_BANK` at the top of `python/make_tone_master_pro_template.py` and run it again. Tried on the pedal and the simulated pedal: every button sends what the tables say. Not yet tried with a Tone Master Pro.

## Boss GX-100 and GX-10 template

**`python/templates/GX-100.csv`** plays a Boss GX-100's user memories U01-1 to U30-4. Connect the pedal's MIDI OUT to the GX-100's MIDI IN and set its **RX CHANNEL** to 1 (**MENU > MIDI > MIDI SETTING**), with **PROGRAM MAP** on FIX, which puts the memories in order: CC#0 0 and a Program Change 0–127 are U01-1 to U32-4.

| Banks | Buttons |
|---|---|
| 0–29, `U01`–`U30` | 1 2 3 4 load the bank's four memories, CC#0 0 then a Program Change, an exclusive group so the lit one is the memory playing. A B C switch three effects, D the tuner |

The GX answers no CC until an ASSIGN takes it as its SOURCE, so, as on the [RC-600](#boss-rc-600-template), set these in each memory you play, under **MENU > CONTROL/ASSIGN**, with SW ON, SOURCE MODE MOMENT, ACT LOW 0 and ACT HIGH 127: the pedal sends 127 and 0 itself, on and off

| SOURCE | TARGET |
|---|---|
| CC#80, 81, 82 | the ON/OFF of the three effects for A, B and C |
| CC#83 | TUNER ON/OFF |
| CC#70, 71 | the expression pedals, a wah or the volume, for instance |

Tap tempo and the looper are only for the GX's own switches: no ASSIGN target reaches them. The **GX-10** takes the same CCs but has no MIDI socket: its MIDI is on USB only, so it needs a USB MIDI host box between them, as the [POD Go](#line-6-pod-go-template) does. Its banks hold three memories, not four, so buttons 1–4 of bank 0 load U01-1, U01-2, U01-3 and U02-1, and so on: rename the labels to match, or use only buttons 1–3. The Program Change map of both is in the MIDI implementation of the GX-100; the order of the FIX map was not checked on a GX. Tried on the pedal and the simulated pedal: every button sends what the tables say. Not yet tried with a GX.

## Universal Audio UAFX template

**`python/templates/UAFX.csv`** is for the UAFX pedals with two footswitches, the amps (Dream '65, Ruby '63, Lion '68, Woodrow '55, Enigmatic '82, Anti 1992, Knuckles '92, OX Stomp) and Golden, Starlight, Astra, Galaxy '74, Del-Verb and Max, which take MIDI over USB since UAFX 2.0. A UAFX pedal is a USB device, as this pedal is, so a USB MIDI host box goes between them. MIDI is off on the UAFX until its channels are set in the **UAFX Control** app, one for **MIDI Program Change** and another for **MIDI CC**: set both to 1. A Program Change loads whatever preset the app has in that slot, so give each preset you want its slot there too (**•••** next to the preset, **Assign to PC Slot**).

| Banks | Buttons |
|---|---|
| 0–29, `P001`–`P117` | 1 2 3 4 load the presets in the first 120 Program Change slots, Program Changes 0–119, an exclusive group. A and B are the left and right footswitches, D bypasses the pedal |

| Function | CC | Values |
|---|---|---|
| Left, right footswitch | 12, 13 | 1 as the button goes down, 0 as it comes up, as a foot on the pedal would |
| Bypass | 19 | 0 bypasses, lit; 1 turns the pedal on again |

These are the CCs the UAFX pedals share; Universal Audio still calls their CC control a beta, and firmware 2.0.2 fixed how bypass, Program Change and CC go together, so update the pedal first. The knobs have CCs too, but each pedal its own, so the expression pedals send nothing here (`Speed`): point one at a knob's CC in the configurator, or pick the pedal under **More devices** in the **Device** menu for its whole map. **Store preset**, in the same menu, is the pedal's STORE switch, held while your foot is down: keep the button down until the preset's LED blinks fast. Max, Galaxy '74 and Del-Verb have no presets, so on those only A, B and D do anything. Tried on the pedal and the simulated pedal: every button sends what the tables say. Not yet tried with a UAFX pedal.

## Ten momentary switches

**`python/templates/Jam_Momentary.csv`** turns the pedal into ten plain momentary switches, for a synth, a DAW's MIDI Learn or a jam where nothing should latch, change bank or remember anything. Each switch sends its own CC on channel 3, 127 as it goes down and 0 as it comes up: 1 2 3 4 send CC 30–33, A B C D CC 34–37, Bank Down CC 38 and Bank Up CC 39.

- Every bank holds the same ten, so a stray press can never change what a switch sends.
- Bank Down and Bank Up never change bank (`Bank_Switch_Mode` `MIDI only`) and are momentary too (`Momentary_Hold`, firmware 1.42 or later); the screen shows all ten.
- Everything goes out on channel 3 (`Global_Channel`), the expression pedals included, on CC 11 and 4.
- `Edit_Lock` keeps the two bank switches held together from opening the editor on the pedal, and nothing is remembered through power off.

Contributed by Johnny Marnell.

## Templates for programs on the computer

Templates for the programs that play live from a computer, with the pedal on its USB: four for MainStage, Gig Performer, Cantabile and Ableton Live, one for [Neural DSP's plugins](#neural-dsp-plugins), one for the [Loopy Pro](#loopy-pro) looper, one for the [irio pro](#irio-pro) guitar rig app, another, [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig), for the transport of nearly any DAW, three for the players of songs and backing tracks, [MultiTracks Playback](#multitracks-playback), [Camelot Pro](#camelot-pro) and [AbleSet](#ableset), and one for [Logic Pro's Live Loops](#logic-pro-live-loops). They lean on what works without learning anything: a Program Change where the program answers one, and its own keyboard shortcuts, which the pedal types as a USB keyboard would. The shortcuts go to the window in front, so keep the program there on stage. What a program has no shortcut for goes out as a CC, to learn once; the expression pedals send CC 11 and CC 1, expression and the modulation wheel, which most instruments answer as they are.

In the tables, Ctrl, Shift and Cmd are the keys the pedal holds with the key; the Key command's modifiers are listed in [Keyboard keys](06-commands.md#keyboard-keys).

### Apple MainStage

**`python/templates/MainStage.csv`**. MainStage answers Program Changes from any controller out of the box and gives each patch a number; **Reset Program Change Numbers**, Option-Shift-Command-R, numbers them in the order of the Patch List.

| Banks | Buttons |
|---|---|
| 0–30, `P000`–`P030` | Entering the bank selects the patch with that program number, and the info line shows its name. 1 and 2 the previous and next patch, the Program Change a step down or up, 3 and 4 the first patch of the previous and next set (← →), A play / stop (Space), B recording (Ctrl+R), C the tuner (Cmd+T), D tap tempo (Ctrl+T) |
| 31, `CTRL` | Panic (Ctrl+P), master mute (Ctrl+M), previous and next patch, and FX1–FX4, CC 20–23, 127 on and 0 off, to assign to screen controls with **Assign & Map** |

The previous and next patch are Program Changes, not MainStage's arrow keys, so the pedal knows which patch is on: with the patches numbered in the order of the Patch List, a step up is the next patch, across sets too. 3 and 4 are still keys, so after them the info line shows the patch the pedal last selected until the next Program Change.

**The patches' names.** The info line is `$N`, the [preset name](09-the-display.md#preset-names) of the program the pedal or the computer selected last, or its number without one. `MainStage_Names.py` reads them from your concert into the configuration, each patch's name under its Program Change number, cut to the 8 characters the pedal keeps:

```bash
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"My Concert.concert"                                  # list them
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"My Concert.concert" --csv python/templates/MainStage.csv -o my-mainstage.csv
```

It only reads the concert. A patch without a Program Change, on a Bank Select or with the number of another is left out, and said so; the names of other programs in the CSV are kept, `--replace` drops them. Run it again when the concert changes. Tried with a two patch concert on the pedal: `Plexi` and `Fortin C` showed as button 2 stepped and as Program Changes came in from the computer over USB.

### Gig Performer

**`python/templates/Gig_Performer.csv`**. Gig Performer gives each rackspace a Program Change out of the box, from 0 in their order. In the Setlist view a Program Change picks a song part instead, so there each bank calls the part that has its number; and sorting the rackspaces renumbers them, unless you give their variations a fixed number (double click on the variation).

| Banks | Buttons |
|---|---|
| 0–31, `R000`–`R031` | Entering the bank selects the rackspace with that number. 1 and 2 the song part above and below in the Setlist view (↑ ↓), 3 play / stop, 4 panic, A and B FX1 and FX2, C the tuner (Shift+T), D tap tempo |

Learn the CCs once under **Options > Global MIDI**, with **Momentary** ticked, since each press sends 127 and its release 0: Tap Tempo CC 20, Play/Stop CC 21 and Panic CC 22. FX1 and FX2, CC 24 and 25, 127 on and 0 off, are for widgets.

### Cantabile

**`python/templates/Cantabile.csv`**, for Cantabile on Windows.

| Banks | Buttons |
|---|---|
| 0–31, `S000`–`S031` | Entering the bank loads the song of the set list with that program number. 1 and 2 the previous and next state (Shift+T, T), 3 play / stop, 4 panic, A B C FX1–FX3, D tap tempo |

Cantabile answers Program Changes through a binding: add one in the background rack from the pedal's MIDI input, on Program Change, to the set list, loading the song by its program number. Bind the rest the same way, with **Learn Binding**: tap tempo CC 20, play / stop CC 21 and panic CC 22, each 127 on the press and 0 on the release. FX1–FX3, CC 24–26, 127 on and 0 off, are for plugin parameters.

### Ableton Live

**`python/templates/Ableton_Live.csv`**. Live answers no Program Change, so two banks work on its keyboard shortcuts and mapped CCs, and three show Session view through [a script in Live](09-the-display.md#session-view-on-the-buttons). A setlist keeps Bank Up and Bank Down on the five.

| Banks | Buttons |
|---|---|
| 0, `LIVE` | The Session View and the transport: 1 and 2 the scene above and below (↑ ↓), 3 launches the scene selected (Enter), 4 the metronome (O, Live 12), A play / stop (Space), B continue (Shift+Space), C record (F9), D tap tempo |
| 1, `FX` | FX1–FX8, CC 21–28, 127 on and 0 off |
| 2, `CLIP` | Eight clips, named and lit as they are in Live |
| 3, `SCEN` | Eight scenes, the same |
| 4, `LOPR` | Four Loopers: 1–4 record, play and overdub, A–D stop and, held, clear |

The last three do nothing without the script; take them out of the setlist if you do not use it.

Map the CCs once in MIDI Map mode, **Cmd+M** (Ctrl+M on Windows): click the Tap button and press D, click a parameter and press an FX button, then leave the mode. The pedal's MIDI input needs **Remote** on in Settings > Link, Tempo & MIDI.

### Neural DSP plugins

**`python/templates/Neural_DSP.csv`**, for Neural DSP's plugins, the Archetypes, Fortin, Parallax and the rest, in their standalone app or in a DAW. They have no MIDI numbers of their own: a preset or a control answers whatever message it was taught with MIDI Learn. The template is a plan to teach once, sixteen presets, four effects and two pedals, in two setlists, one for Ableton Live and one for everything else, as Live passes the plugin no CC to learn and Logic Pro recalls no preset with a Program Change.

| Banks | Buttons |
|---|---|
| 0–3, `ND1`–`ND4`, setlist 1 `NEURAL` | 1–4 presets 1–16, CC 30–45, 127, lit while it is the preset playing; A–D DRIV, MOD, DLY and REV, CC 20–23, 127 on and 0 off |
| 4–7, `AL1`–`AL4`, setlist 2 `ABLETON` | 1–4 presets 1–16, Program Change 0–15; A–D the same four effects, notes 36–39 at velocity 127, lit while pressed |

**C and D together** go on to the other setlist, from its first bank; the pedal remembers which when switched off. The preset buttons are an exclusive group that reloads when lit, so pressing the preset playing loads it again. Pedal 1 sends CC 11, for a wah or a whammy, and pedal 2 CC 7, for the volume.

**Teaching it.** In the plugin, right-click the preset box and choose **Enable MIDI Learn**, press a preset button, then right-click again and choose **Disable MIDI Learn**; the preset box is the current preset, so pick each preset first and teach it its button. An effect is the same: right-click its on/off switch, or a wah's or whammy's control and move the pedal. The MIDI port icon at the bottom left opens the list of what is learnt, where a mapping can be added by hand with **+** and the lot saved as a MIDI mapping preset for the other plugins. The labels DRIV, MOD, DLY and REV are only a suggestion: rename them in the configurator after what each one switches in your plugin.

**In a DAW** the plugin hears the pedal through a MIDI track:

- **Logic Pro**: put the plugin on a Software Instrument track, not an Audio track, or MIDI does not reach it, and use setlist 1, as Logic gives the plugin no Program Change.
- **Ableton Live**: a MIDI track with the pedal as its input and the plugin's track as its output, with **Monitor** on, or the plugin hears nothing. Use setlist 2. MIDI Learn is unreliable in Live: add the mappings by hand with **+** instead, the presets as Program Changes and the effects as notes. Neural names notes an octave higher than the pedal's configurator, so note 36, C2 there, is C3 in the plugin. The plugin toggles an effect on each note, so its button lights only while pressed. The expression pedals' CCs do not reach the plugin either: map the wah to pedal 1 with Live's own MIDI Map mode, on the plugin's parameters shown with **Configure**.
- **Pro Tools, Cubase, REAPER, Studio One**: a MIDI track from the pedal to the plugin (Pro Tools: its output the plugin, channel 1; REAPER: input all MIDI inputs, all channels, record armed with monitoring on), and setlist 1.

Each press of an effect in setlist 1 sends 127 to switch it on and 0 to switch it off, which a plugin's switch follows when taught by MIDI Learn. Tried on the pedal and the simulated pedal: the CCs, the Program Changes and the notes of each button, the preset lit, and C and D going over to the other setlist and back. Not yet tried with a plugin itself. Made by `python/make_neural_dsp_template.py`; what Neural DSP says about MIDI is in [Controlling plugins with MIDI](https://neuraldsp.com/getting-started/controlling-plugins-with-midi), and the DAW notes come from [Morningstar's guide](https://help.morningstar.io/en/article/neural-dsp-plugins-j5vw9y/).

### Mackie Control: Logic Pro, REAPER, Cubase, Studio One, Bitwig

**`python/templates/Mackie_Control.csv`** makes the pedal the transport of a Mackie Control, the control surface that Logic Pro, REAPER, Cubase, Studio One, Bitwig Studio and most other DAWs know out of the box. Nothing to learn: each button sends the Mackie Control's own note on channel 1, 127 on the press and let go on the release, as its buttons do, and the DAW lights the pedal's LEDs by sending the same notes back.

| Banks | Buttons |
|---|---|
| 0, `MCU` | 1 rewind, 2 fast forward, 3 stop, 4 play, A record, B cycle, C the click, D undo |
| 1, `MRKR` | 1 and 2 the previous and next marker, 3 a new marker, 4 save, A autopunch (Drop), B Replace, C and D the track above and below (cursor up and down) |

Play, record, cycle, the click, autopunch and Replace light while they are on in the DAW, however they were switched; the other buttons light while pressed. A setlist keeps the two banks on Bank Up and Bank Down. The pedals send CC 11 and CC 1, which a Mackie Control does not use.

**In the DAW**, add a Mackie Control and give it the pedal as its MIDI input and output:

- **Logic Pro**: Logic Pro > Control Surfaces > Setup, then New > Install, **Mackie Designs Mackie Control**, Add, and pick the pedal for its Output Port and Input Port. Logic finds a real one by asking it, which the pedal does not answer, so add it by hand.
- **REAPER**: Settings > Control/OSC/web > Add, **Mackie Control Universal**, the pedal for MIDI input and output.
- **Cubase**: Studio > Studio Setup, + > **Mackie Control**, the pedal for MIDI input and output.
- **Studio One**: Settings > External Devices > Add, **Mackie > Control**, the pedal for Receive From and Send To.
- **Bitwig Studio**: Settings > Controllers > Add Controller, **Mackie > Mackie Control**, the pedal for its ports.

The marker buttons press two Mackie buttons at once, as on the surface: Marker held with Rewind or Fast Forward goes to the previous or next marker, and Marker with Nudge makes one, as Logic Pro gives them; other DAWs may do something else with the pair. The track above and below are the cursor keys, which select the track in Logic's main window.

<details><summary>Under the hood</summary>

`LED_Feedback` only follows toggle commands, and a Mackie Control button has to be momentary. So a button whose light the DAW reports holds three commands: the momentary `Note`, which goes out; an `If` testing value 1 below 0, which never holds; and behind it the same note as a toggle, held back by the `If` and so never sent, which the LED follows. The configurators say it in the button's sentence: "Its light follows note A#6 (channel 1) from the computer." The release goes out as a Note Off, which MIDI reads as the Note On at velocity 0 a Mackie Control sends. The notes are the Mackie Control's MIDI map, measured on the surface and [published by its owner](https://www.rncbc.org/drupal/files/Mackie%20Control%20MIDI%20Map.pdf); what they do in Logic is Apple's [Control Surfaces Support Guide](https://support.apple.com/guide/logicpro-css/ctls7222788e/mac). The template sets the global channel to 1, as every command goes out on the global channel when one is set. It is a whole configuration, kept out of [Your rig](#your-rig-several-devices-at-once), whose devices change channel.

</details>

Tried on the pedal and the simulated pedal: the notes of each press and release, the two of the marker buttons together, and the LEDs lit and darkened by notes sent from the computer as a DAW sends them. Not yet tried with a DAW itself. Made by `python/make_mackie_control_template.py`.

### Loopy Pro

**`python/templates/Loopy_Pro.csv`** puts eight clips of Loopy Pro, the iPad and Mac looper, under your feet, with undo, the pages and the clock. Loopy answers only what MIDI Learn taught it, so each button is a CC on channel 1 to bind once, 127 on the press and 0 on the release; Loopy lights the clip buttons by sending their CCs back.

| Banks | Buttons |
|---|---|
| 0, `LP1` | 1–4 record, play and overdub clips 1–4, CC 20–23; A–D stop them, CC 30–33, and held clear them, CC 40–43 |
| 1, `LP2` | The same for clips 5–8: CC 24–27, 34–37 and 44–47 |
| 2, `CTRL` | 1 undo, 2 redo, 3 and 4 the previous and next page, A stop all, B tap tempo, C the metronome, D pause the clock, CC 50–57 |

A setlist keeps the three banks on Bank Up and Bank Down. The pedals send CC 11 and CC 7, to bind to a clip's or a colour's volume with **Adjust Parameter** if you like.

**Teaching Loopy.** Open **Control Settings** from Loopy's main menu, or MIDI Learn, press the button and choose its action. Every binding is a plain **On** trigger:

| CC | Action in Loopy |
|---|---|
| 20–27 | **Record** on clip 1–8, **If Clip Has Audio**: Play If Stopped/Overdub If Playing |
| 30–37 | **Play/Stop** on clip 1–8, Action Stop |
| 40–47 | **Clear Clip** on clip 1–8 |
| 50, 51 | **Undo**, **Redo** |
| 52, 53 | **Switch Page**, target **Previous Page** and **Next Page**, Action Switch, which stops one page's loops and starts the other's, as scenes |
| 54 | **Play/Stop** on **All Clips**, Action Stop |
| 55, 56, 57 | **Tap Tempo**, **Toggle Metronome**, **Toggle Clock Pause** |

A tap on an empty clip starts recording, the next one closes the loop and plays it, then each tap overdubs or stops overdubbing.

**The gestures are the pedal's.** Loopy can tell a tap from a hold or a double tap on the same CC, but then it either fires the tap as well or, with **Defer Other Actions**, waits up to half a second to know which it was, too late for a looper. So no Loopy binding here uses its hold or double tap: the record buttons have no long press and send the moment they go down, and the stop buttons, which can wait, have the pedal's own long press, a tap stopping the clip on the release and a hold of half a second clearing it. The long presses are labelled `CL1` to `CL8`, which a button with a [`Reveal`](05-buttons.md#labels-for-the-long-press) command shows while held.

**The lights.** Loopy sends each binding's CC back on its channel with the state of what it controls, the clip's recording or playing state for a Record binding, on by default for most controllers (**Feedback Enabled** under the device in Control Settings). The template turns on `LED_Feedback`, so the record buttons, the metronome and the pause are lit or dark as Loopy has them, whatever changed them; a press turns its light over at once, and what Loopy sends back puts it right. The other buttons light while pressed.

<details><summary>Under the hood</summary>

`LED_Feedback` only follows toggle commands, and Loopy's bindings want a momentary press. So each lit button holds three commands, as in the [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig) template: the momentary `CC`, which goes out; an `If` testing value 1 below 0, which never holds; and behind it the same CC as a toggle, never sent, which the LED follows. The record buttons have **Press at once** on. Loopy's triggers, feedback and actions are in [its manual](https://loopypro.com/manual/), under Controlling Loopy Pro and Actions, and its gestures in the [MIDI Bindings tech note](https://wiki.loopypro.com/Tech_Note:MIDI_Bindings). The template is a whole configuration, kept out of [Your rig](#your-rig-several-devices-at-once), which does not carry `LED_Feedback`.

</details>

Tried on the pedal and the simulated pedal: each button's CC on the press and release, the record buttons at once, the stop buttons on the release and the clear held, and the LEDs lit and darkened by CCs sent from the computer as Loopy sends them. Not yet tried with Loopy Pro itself. Made by `python/make_loopy_pro_template.py`.

### irio pro

**`python/templates/irio_Pro.csv`**, for irio pro, the guitar rig app for iPhone, iPad and Apple Silicon Mac, with its NAM amps, eight scenes a preset and four-track looper. The pedal plugs straight into the iPad or the Mac over USB. irio pro has no MIDI numbers of its own: each pad and knob of its perform page answers whatever it was taught with MIDI Learn, which comes with **Pro Complete** or its trial. The template is a plan to teach once, every command a CC on channel 1:

| Banks | Buttons |
|---|---|
| 0, `SCNS` | 1–4 and A–D scenes 1–8, CC 20–27, 127, lit while it is the scene playing |
| 1, `FX` | 1–4 four stomps, CC 30–33, 127 on and 0 off; A LOOP RECORD, B LOOP PLAY, C LOOP OVERDUB, CC 40–42; D tap tempo, CC 43 |
| 2, `PRST` | 1 and 2 the preset before and after, CC 50–51; 3 the tuner, CC 52, 127 on and 0 off; 4 tap tempo, CC 43; A–D presets 1–4, CC 60–63, lit while it is the preset playing |

A setlist keeps the three banks on Bank Up and Bank Down. The scene and preset buttons are exclusive groups that send again when lit, so pressing the scene playing sends it again. The looper, tap and preset before and after buttons send 127 the moment the switch goes down and nothing on the release, so a pad that fires on any message fires once. Pedal 1 sends CC 11, for a wah or whammy knob, and pedal 2 CC 7, for the volume.

**Teaching it.** On the perform page, put each scene, stomp, looper and preset on a pad, turn on MIDI Learn, touch the pad or knob and press its button on the pedal, or move the expression pedal for a knob. The looper's LOOP RECORD, LOOP PLAY and LOOP OVERDUB pads, separate for foot controllers since irio pro 1.4.1, are the ones for A, B and C of bank 1. The labels FX1 to FX4 are only a suggestion: rename them in the configurator after what each one switches.

**The lights** show what the pedal pressed: irio pro sends nothing back that is known, so a scene or a stomp changed on the screen leaves the pedal's light where it was, until the next press.

Tried on the pedal and the simulated pedal: each button's CC on the press and nothing on the release, the scene and preset lit, the stomps and the tuner on and off, and Bank Up going round the three banks. Not yet tried with irio pro itself. Made by `python/make_irio_pro_template.py`; what irio pro does is on [its site](https://iriopro.com/) and [its App Store page](https://apps.apple.com/us/app/id6791682190).

### MultiTracks Playback

**`python/templates/MultiTracks_Playback.csv`**, for Playback, MultiTracks.com's app for backing tracks on iPad, iPhone and Mac. Playback has no MIDI numbers of its own: each control answers what its MIDI Mapping taught it. It takes buttons best as notes, a Note On with a velocity from 1 to 126, and ignores the Note Off, so each button is a note on channel 1 at velocity 100, held while the foot is down.

| Banks | Buttons |
|---|---|
| 0, `MTP` | 1 and 2 the song before and after, 3 and 4 the section before and after, A play / pause, B JUMP to the song or section highlighted, C the pad player on and off, D tap tempo: notes 36–43 |
| 1, `MIX` | 1 back to the start of the song, 2 fade out and in, 3 and 4 the click's and the guide's mute, A–D four stems' mutes: notes 44–51 |

A setlist keeps the two banks on Bank Up and Bank Down. The pedals send CC 11 and CC 7.

**Teaching it.** In Playback, tap **Edit**, then **MIDI Mapping** at the bottom right, tap a control on the screen and press its button on the pedal; Playback shows the channel and the note it heard. The song and section before and after are Playback's **Highlight Previous / Next Song** and **Highlight Previous / Next Song Section**, which only highlight: JUMP, **Select (Jump to)**, goes there, so a song can be lined up while another plays. The transport and the pad player stay mapped across setlists; the click, guide and stem mutes belong to the setlist they were mapped in, so map them again in another. The labels STM1 to STM4 are only a suggestion: rename them after the stems you mute.

**The lights** show the press: Playback sends nothing back that is known, so the buttons light while the foot is down.

Tried on the pedal and the simulated pedal: each button's note on the press and its Note Off on the release, at velocity 100. Not yet tried with Playback itself. Made by `python/make_multitracks_template.py`; what Playback maps is in MultiTracks' [MIDI Mapping Controls Explained](https://helpcenter.multitracks.com/en/articles/8280193-midi-mapping-controls-explained), and what it takes in [MIDI Mapping Troubleshooting](https://helpcenter.multitracks.com/en/articles/8107531-midi-mapping-troubleshooting).

### Camelot Pro

**`python/templates/Camelot_Pro.csv`**, for Camelot Pro, Audio Modeling's live host for Mac, Windows and iPad. Camelot answers a Program Change with a scene of the song playing, and CC 32 with a song of the setlist, once each is switched on; the rest are Camelot's remote functions, each given its CC once.

| Banks | Buttons |
|---|---|
| 0, `CAM` | 1 and 2 the scene before and after, 3 and 4 the song before and after, A play / pause, B stop, C tap tempo, D panic: CC 20–27, 127 on the press and 0 on the release |
| 1, `SCNS` | 1–4 and A–D scenes 1–8 of the song playing, Program Change 0–7 |
| 2, `SONG` | 1–4 and A–D songs 1–8 of the setlist, CC 32 with the song's number, 1–8, lit while it is the song the pedal chose |

A setlist keeps the three banks on Bank Up and Bank Down. The pedals send CC 11 and CC 7, for **Main Out Master level** or a layer's level if you like.

**Setting it up.** In Camelot, **Settings > Remote Control > MIDI > From/By**, add the pedal with **+**, **Create Custom**, then **Edit** from its "three dots" menu and pick the pedal as its **Controller MIDI Port**. In the list of functions:

| Function | Set to |
|---|---|
| **Select Scene with Program Change** | **Enable remote** on, channel 1 or ANY |
| **Select Song with CC32** | **Enable remote** on, channel 1 |
| **Previous Scene**, **Next Scene** | Control Change, channel 1, CC 20 and 21, value = 127 |
| **Previous Song**, **Next Song** | CC 22 and 23, value = 127 |
| **Play/Pause**, **Stop**, **Tap Tempo**, **Panic** | CC 24, 25, 26 and 27, value = 127 |

**Learn** fills the same in from a press. Scene 1 is the scene numbered 1 in the song, and a scene the song does not have is let go by; Next Scene on the song's last one goes on to the next song's first. A song is the one with that number in Camelot's **Songs** view.

Tried on the pedal and the simulated pedal: each button's CC, Program Change and CC 32, and the song lit. Not yet tried with Camelot itself. Made by `python/make_camelot_template.py`; what Camelot does with each message is in Audio Modeling's Camelot Tutorial 10, Remote Control.

### Logic Pro Live Loops

**`python/templates/Logic_Live_Loops.csv`**, for the Live Loops grid of Logic Pro on the Mac. Nothing to learn for bank 0: its buttons are Logic's own key commands for the grid, from the U.S. default set, which the pedal types as a USB keyboard to the Logic window in front. Bank 1's scenes are CCs to assign once.

| Banks | Buttons |
|---|---|
| 0, `LOOP` | 1 and 2 the scene before and after (Option+← →), 3 trigger the cells or scene selected (Return), 4 queue them (Option+Return), A play / stop (Space), B stop all cells (Cmd+Return), C record (R), D performance recording on and off (Ctrl+P) |
| 1, `SCNS` | 1–4 and A–D scenes 1–8, CC 110–117, 127 on the press, lit while it is the scene the pedal triggered |

A setlist keeps the two banks on Bank Up and Bank Down. The pedals send CC 11 and CC 7.

**Assigning the scenes.** Click a scene's trigger at the bottom of the grid, choose **Logic Pro > Control Surfaces > Learn Assignment** (Command-L), press its button in bank 1, then click the next scene's trigger and press the next button; Command-L again ends it. A key command can be given a pedal button the same way, in the Key Commands window (Option-K) with **Learn New Assignment**.

Return triggers what is selected, so 1 and 2 pick a scene and 3 starts it, at the grid's quantize start, and 4 queues it to start with playback. Option+arrow and Return are Live Loops grid commands: they act while the grid has the focus, so click it once; with the Tracks area in front, Return goes to the beginning instead.

Tried on the simulated pedal: each key and its modifiers, and the CCs of the scenes; on the pedal, the scenes' CCs. The keys were not typed on the pedal, which would have typed them into the computer. Not yet tried with Logic itself. Made by `python/make_logic_live_loops_template.py`; the key commands and Learn Assignment are in the [Logic Pro User Guide](https://support.apple.com/guide/logicpro/control-live-loops-with-other-devices-lgcp00c0b301/mac), Control Live Loops with other devices and Key commands for Live Loops Grid.

### AbleSet

For [AbleSet](https://ableset.com/), the setlist player for Ableton Live: songs and sections, play, the loop and Go under your feet, with the LEDs lit by AbleSet and the song's and section's names on the display. Two parts work together, as for [OBS](#obs-studio-scenes-recording-and-streaming): **`python/templates/AbleSet.csv`**, loaded on the pedal, and `AbleSet_Bridge.py`, a small program on the computer that talks to AbleSet over OSC. AbleSet Standard or Pro takes OSC out of the box; nothing to set in it.

| Banks | Buttons |
|---|---|
| 0, `ABLE` | 1 and 2 the song before and after, 3 and 4 the section before and after, A PLAY play / pause, B STOP, C LOOP the loop on and off, D GO |
| 1, `SONG` | 1–4 and A–D songs 1–8 of the setlist |

- **PLAY** is lit while Live plays and **LOOP** while the loop is on, whatever switched them, and the song playing's button is lit in bank 1.
- **GO** does what AbleSet's Go does: at the end of a song it goes to the next, stopped it plays, in a loop it leaves the loop, and with a song or section queued it jumps there at once.
- **The display** says the song and the section on its top line, *Lights Out / Chorus*, moving along when it is longer than fits.

A setlist keeps the two banks on Bank Up and Bank Down. The pedals send CC 11 and CC 7.

**To set it up**, load the template on the pedal, open AbleSet, and start the bridge on the computer the pedal is plugged into:

```bash
.venv/bin/python python/AbleSet_Bridge.py
```

It says *Connected to AbleSet* and lights the buttons as AbleSet is. Leave it running; Ctrl+C stops it and darkens the LEDs. If AbleSet is not open, or closes, the display says *no AbleSet* and the bridge asks again until it answers. The options are in [AbleSet_Bridge](13-command-line-tools.md#ableset_bridge-ableset-from-the-pedal).

**Without the bridge**, the same CCs can be mapped in AbleSet itself: **Settings > Edit MIDI Mapping**, **Add New Mapping** under the pedal, press a button and pick its function. The buttons then light only while they are on in the pedal, and nothing shows on the display. Use one or the other: with both, each press acts twice.

<details><summary>Under the hood</summary>

Every button is a CC on channel 1: the song before and after 20 and 21, the section before and after 22 and 23, PLAY 24, STOP 25, LOOP 26, GO 27, and songs 1 to 8 30 to 37. The bridge sends AbleSet the OSC commands `/setlist/jumpBySongs`, `/setlist/jumpBySections`, `/global/playPause`, `/global/stop`, `/loop/toggle`, `/setlist/go` and `/setlist/jumpToSong` on port 39051, and asks with `/subscribe` for its values on port 39061 (`--listen`): `/global/isPlaying` and `/setlist/loopEnabled` come back as CCs 24 and 26, which light PLAY and LOOP through `LED_Feedback`, on in the template; `/setlist/songs` and `/setlist/activeSongName` as 127 for the song playing's button and 0 for the others; and the song and `/setlist/activeSectionName` as [text from the computer](09-the-display.md#text-from-the-computer). PLAY and LOOP are toggles on the pedal, and each press toggles AbleSet whatever value it sends; the song buttons are an [exclusive group](05-buttons.md#exclusive-groups), whose 0s the bridge lets go by. AbleSet sends a heartbeat every two seconds; after five without a word the bridge darkens the LEDs and subscribes again. Its OSC is a page of Python, so it needs nothing beyond the tools' own requirements. The commands and values are in [AbleSet's OSC documentation](https://ableset.com/docs/osc). The template is a whole configuration, kept out of [Your rig](#your-rig-several-devices-at-once).

</details>

Tried on the pedal with a stand-in AbleSet speaking its OSC on the computer: the command of every button, PLAY, LOOP and the songs lit and darkened by AbleSet's values, a song the setlist does not have relighting the one playing, the names on the display, and the bridge subscribing again after a silence; and on the simulated pedal, the CCs and the exclusive group. Not yet tried with AbleSet itself. Made by `python/make_ableset_template.py`.

## Turning pages and video calls

Two templates that need no MIDI at all: the pedal types keys as a USB keyboard would, so they work with an iPad, a Mac or a Windows computer and any app that takes a keyboard. The keys go to the app in front. Each key is a 50 ms tap (`Duration` 5), so a foot resting on a switch turns one page, not a run of them; only Zoom's push-to-talk is held for as long as the foot is. Both are whole configurations, kept out of [Your rig](#your-rig-several-devices-at-once).

### Page turner: forScore, OnSong, MobileSheets

**`python/templates/Page_Turner.csv`** turns the pages of a score or a chord chart with the feet.

| Banks | Buttons |
|---|---|
| 0, `PAGE` | 1 and 2 the page before and after (← →), 3 and 4 the song before and after in the set list (F1, F2), A and B up and down (↑ ↓), C start / stop autoscroll (F3), D the metronome (F4) |

The arrows turn the page in forScore with nothing to set up: [by default](https://forscore.co/?p=1641) it turns pages on the arrow keys, Space, Return and Page Up / Page Down. F1–F4 type nothing and do nothing until an app is told what they are for, so assign them once:

- **forScore**: Tools > Settings > **Page Turners & Shortcuts**, pick the action and press the switch.
- **MobileSheets**: Settings > Touch & Pedal Settings > **Pedal Actions**: tap **Keys**, press the switch, then pick the action, such as Go to Next Song or Start or Stop automatic scrolling. Do the same for the arrows if they do not turn the page yet.
- **OnSong**: its pedal settings give each key an action; the arrows navigate the song and the set.

### Zoom

**`python/templates/Zoom.csv`** puts a video call under the feet, with [Zoom's own shortcuts](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0067050). macOS and Windows use different ones, so there is a bank for each: pick yours with Bank Up and Bank Down.

| Banks | Buttons |
|---|---|
| 0, `ZOOM` macOS | 1 mute / unmute (Cmd+Shift+A), 2 start / stop the video (Cmd+Shift+V), 3 raise / lower the hand (Option+Y), 4 share the screen (Cmd+Shift+S), A push-to-talk (Space, held), B the chat (Cmd+Shift+H), C and D the computer's volume down and up |
| 1, `ZOOM` Windows | 1 mute / unmute (Alt+A), 2 the video (Alt+V), 3 the hand (Alt+Y), 4 share the screen (Alt+S), A push-to-talk (Space, held), B the chat (Alt+H), C and D the volume |

Zoom answers these while its meeting window is in front. To have them work from any app, tick **Enable Global Shortcut** next to each one in Zoom's Settings > Keyboard Shortcuts. Push-to-talk unmutes you while A is held, with Zoom muted; Zoom lists it for macOS and, with its setting on, the web app. On Windows, sharing the screen with Alt+S needs the meeting's toolbar to have the focus, as Zoom notes.

Tried on the simulated pedal: each key and its modifiers, a tap let go after 50 ms with the foot still down, and Space held until the foot rises. Not yet tried with the apps themselves. Made by `python/make_page_turner_template.py` and `python/make_zoom_template.py`.

## OBS Studio: scenes, recording and streaming

For recording or streaming while you play: the pedal picks OBS Studio's scenes, starts and stops the recording and the stream, mutes the microphone and saves the replay buffer, and its LEDs show what OBS is doing, whether it was changed from the pedal, from OBS's window or by a hotkey. Two parts work together: **`python/templates/OBS.csv`**, loaded on the pedal, and `OBS_Bridge.py`, a small program on the computer that talks to OBS over its WebSocket server, built into OBS 28 and later.

| Banks | Buttons |
|---|---|
| 0, `OBS` | 1–4 the first four scenes, A REC record, B LIVE stream, C MIC mute the microphone, D SAVE save the replay buffer |
| 1, `OBS2` | 1–4 scenes five to eight, A PAUS pause the recording, B RPLY the replay buffer on and off, C VCAM the virtual camera, D DESK mute the desktop audio |

- **The scenes** are the first eight of OBS's **Scenes** dock, top first. The program scene's button is lit, and its name shows on the display, right of the bank's name.
- **REC, LIVE, PAUS, RPLY and VCAM** are lit while they are on in OBS. REC's label turns to `*REC` and LIVE's to `*AIR`.
- **MIC and DESK** are lit while that input is muted, and say `MUTE`.
- **SAVE** saves the last seconds the replay buffer holds, and the display says *Replay saved*; the replay buffer has to be on, from OBS or RPLY.

A setlist keeps the two banks on Bank Up and Bank Down. The pedals send CC 11 and CC 1, which OBS does not use.

**To set it up:**

1. In OBS, Tools > **WebSocket Server Settings**: tick **Enable WebSocket server**. **Show Connect Info** gives the password, if **Enable Authentication** is ticked.
2. Load `python/templates/OBS.csv` on the pedal, from either configurator.
3. Start the bridge on the computer OBS runs on, with the pedal plugged in:

```bash
.venv/bin/python python/OBS_Bridge.py --password <OBS's password>
```

It says *Connected to OBS* and lights the buttons as OBS is. Leave it running while you record or stream; Ctrl+C stops it and darkens the LEDs. If OBS is not open yet, or closes, the display says *no OBS* and the bridge waits for it. The options are in [OBS_Bridge](13-command-line-tools.md#obs_bridge-obs-studio-from-the-pedal): which scenes the buttons pick, by name, the inputs MIC and DESK mute, and OBS on another computer.

<details><summary>Under the hood</summary>

Every button is a CC on channel 1: the scenes 30 to 37, REC 21, LIVE 22, MIC 23, SAVE 24, RPLY 25, VCAM 26, PAUS 27 and DESK 28, 127 for on and 0 for off. The bridge turns them into obs-websocket 5 requests (`SetCurrentProgramScene`, `StartRecord`, `SetInputMute` and so on), and OBS's events into the same CCs back to the pedal, which lights the buttons through `LED_Feedback`, on in the template, as it does for a DAW. The scene name goes as [text from the computer](09-the-display.md#text-from-the-computer) on the info line. The scene buttons are an [exclusive group](05-buttons.md#exclusive-groups) with [Reload when lit](05-buttons.md#reload-when-lit), so the one pressed lights at once and pressing the lit one keeps it lit; the bridge ignores their off values. When OBS refuses a request, a recording that cannot start for instance, the bridge sends the LED back to what OBS has, and prints why. It needs nothing beyond the tools' own requirements: its WebSocket client is a page of Python. The protocol is [obs-websocket's](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md). The template is a whole configuration, kept out of [Your rig](#your-rig-several-devices-at-once).

</details>

Tried on the pedal with a stand-in OBS speaking obs-websocket 5 on the computer: the requests of every button, the LEDs and the scene name following OBS's events, a refused request darkening its LED again, a password, and the LEDs dark when the bridge stops; and on the simulated pedal, the exclusive group and Reload when lit. Not yet tried with OBS itself. Made by `python/make_obs_template.py`.

## Two way with a Kemper

Everything above sends one way: the pedal tells the amp what to do and hopes it listened. A Kemper Profiler can also be asked about itself, and then the pedal shows what the amp is really doing, however it got there.

**To turn it on**, tick **Talk to a Kemper** in the configurator's **Global** tab (`Kemper_Mode` `Y` in the CSV), or start from the [Kemper Player template](#kemper-profiler-player-template), which has it on. The on-pedal editor offers it as `TWO WAY`, set to `Kemper`.

Three things come back and are worth seeing from the floor:

- **The rig you are on**, in the small line beside the bank name, and there it stays, bank after bank, until the rig changes. Eleven characters fit; a longer name, up to 32, [scrolls across once](09-the-display.md#text-from-the-computer) when the rig changes and whenever a bank is entered. The pedal asks for it every second, so it is right even when the rig was changed on the amp itself.
- **Which effect modules are running.** A module switching on or off is turned into the Control Change that switches that module — 17 and 18 for stomps A and B, 19, 20, 22 and 24 for C, D, X and MOD, 26 and 28 for delay and reverb, and 27 and 29 which keep their tails — and handed to the same machinery as [`LED_Feedback`](12-configuration-file.md#global_settings). Any toggle button that sends one of those ends up lit or dark like the amp, in every bank, whether the module was switched with your foot, on the amp's own buttons or from a third place. Nothing is sent back because of it, so the two cannot chase each other, and the channel does not have to match: the amp's answers carry none.
- **The tuner.** While the amp's tuner is up, the pedal's display is a tuner: the note in letters twice the large size, and under it a scale with a needle, left of the middle when flat and right when sharp, with an arrow on that side pointing the way to turn. In tune, the note is boxed in and the needle filled in. The button LEDs show it too, to be read from across the stage: a column of two, 1 and A when far flat, 2 and B when a little flat, 3 and C a little sharp, 4 and D far sharp, and all eight lit once in tune; with no note heard they are dark, and when the tuner closes they light as before. The tuner is up however it was opened, with your foot or on the amp, and a button that sends CC 31, the Player template's `TUNR`, is lit while it is. When it closes the bank screen is back as it was; if the amp stops answering for three seconds, the pedal closes its tuner too.

**Which Kempers.** The answers come in over USB. On a **Profiler Player** that is the very socket the pedal is already plugged into: the Player is the host, powers the pedal and speaks MIDI over it, so nothing else is needed. A Profiler head or Stage would have to reach the pedal's own MIDI input, which the hardware does not have, so there the pedal keeps talking one way as before.

<details><summary>Under the hood</summary>

The pedal sends the amp the message that asks it to report what it is doing from now on, and repeats it every five seconds, which is what tells the amp somebody is still on the other end. Six of the eight modules the amp reports by itself; the delay and the reverb it does not, so the pedal asks for those two every second, and for the rig name every second too. It asks for all eight when it starts and again whenever the rig changes. The beacon asks for the tuner's readings only while the tuner is up, so they are not on the wire the rest of the time. Safe mode keeps `Kemper_Mode` off, so no beacon and no questions go out.

</details>

*Firmware 0.55 or later; the tuner, 1.07 or later, on the LEDs too, 1.50 or later.*

### Tried without an amp

The conversation was tested against `python/Kemper_Sim.py`, a Kemper of make believe that answers over the same USB link a Player would use: it replies to what the pedal asks and lets you change the rig, switch a module or tune a string to watch the pedal follow.

```bash
.venv/bin/python python/Kemper_Sim.py
kemper> rig Brit Crunch DLX
kemper> dly
kemper> tune A -1500
kemper> sweep E
kemper> tuner
```

`tune` opens the tuner and has it hear a note, off by the number given, 0 being in tune and about 3400 the end of the scale; `sweep` brings a string up to pitch from flat, and `tuner` closes it again, as CC 31 from the pedal does.

It has not been tried against a real Kemper yet. The numbers it speaks — the maker's `00 20 33`, the functions, the module pages, the tuner's and the beacon — are the ones the Profiler's MIDI documentation and the open controllers that talk to one use, and a test checks the firmware's list against the tools', so if an amp ever disagrees the fix will be in that table of numbers and nowhere else.


## Two way with a GT-1000

A Boss GT-1000 or GT-1000CORE can be asked about itself too. Roland units are read as one big table of addresses, and the pedal reads three corners of it.

**To turn it on**, tick **Talk to a GT-1000** in the configurator's **Global** tab (`GT1000_Mode` `Y` in the CSV); the on-pedal editor offers it as `TWO WAY`, set to `GT-1000`. The pedal talks to one unit at a time, so `Kemper_Mode` and `GT1000_Mode` cannot both be on.

What comes back:

- **The patch you are on**, in the small line beside the bank name, as with a Kemper's rig: eleven characters fit and the rest of the sixteen scroll. The pedal asks for the patch number every second, so a patch changed on the unit itself shows up within a second, and a letter of the name edited on the unit at once.
- **Which effects are on, by the ASSIGNs you already have.** A GT-1000 switches an effect from a Control Change only through an ASSIGN, which you set up on the unit: source `CC#80`, target `DELAY 1` `ON OFF`, say. The pedal reads the sixteen ASSIGNs of each patch it lands on, and for every one that is on, comes from a CC (1–31 or 64–95) and switches an effect on and off, it follows that effect: on or off, it is handed to the LED feedback as that CC, 127 or 0, so any toggle button sending it ends up lit or dark like the unit, in every bank, whether the effect was switched with your foot, on the unit or from a third place. Nothing is sent back because of it, and the channel does not have to match. The effects it knows are COMP, OD/DS 1 and 2, PREAMP 1 and 2, NS 1 and 2, EQ 1–4, DELAY 1–4, MASTER DELAY, CHORUS, FX1–FX4, REVERB and PEDAL FX.

So set the GT-1000 up first, an ASSIGN per effect you want on the floor, and give the pedal's buttons the same CCs as toggles. A patch with different ASSIGNs is followed with its own, as it is entered.

**How to connect it.** The answers come in over USB, and the GT-1000's USB, like the pedal's, is a device, not a host: the two cannot be plugged into each other. They have to meet on something that is a host to both and passes MIDI between them: a computer running a MIDI router, or a USB MIDI host box such as a CME H2MIDI Pro or an iConnectivity mioXM, with the pedal's port routed to the GT-1000's and back. What the pedal asks goes out on its DIN output as well, so a DIN cable to the unit's MIDI IN can carry the questions while the answers come back over the host.

<details><summary>Under the hood</summary>

Roland's messages are RQ1, which asks for a stretch of the address space, and DT1, which carries one, from the unit's MIDI Implementation. The pedal asks for the patch number every second, and when it changes, for the name and the sixteen ASSIGNs, and then for the switch of each effect an ASSIGN switches, again every second. It also writes 1 to the address `7F 00 00 01` every five seconds: no Roland document mentions it, but it is what the unit's editor does, and it makes the unit report what is changed on it the moment it is changed. Without it the pedal still catches up within a second. A message with a wrong checksum is ignored. Safe mode keeps `GT1000_Mode` off, so no questions go out.

</details>

*Firmware 1.09 or later.*

### Tried without a GT-1000

The conversation was tested on the pedal against `python/GT1000_Sim.py`, a GT-1000 of make believe on the computer, which answers what the pedal asks in Roland's own messages and lets you change the patch, set an ASSIGN or switch an effect to watch the pedal follow.

```bash
.venv/bin/python python/GT1000_Sim.py
gt1000> patch 12 Lead Boost
gt1000> assign 1 DELAY 1 81
gt1000> fx DELAY 1
```

It has not been tried against a real GT-1000 yet. The addresses, the ASSIGN layout and the target numbers are the ones in Roland's MIDI Implementation for the GT-1000 (version 4.01), and a test checks the firmware's table against the tools', so if a unit ever disagrees the fix will be in that table and nowhere else.

## Two way with a Fractal

A Fractal Axe-Fx III, FM3, FM9 or AM4 can be asked about itself over USB, and a small program on the computer, `Fractal_Bridge.py`, does the asking: the pedal shows the scenes and effects by name, and its LEDs what is really on, whether it was changed with your foot, on the unit or in its editor. The Fractal and the pedal both go to the computer over USB, and there is nothing to assign on the Fractal. With no computer on stage, use the [FM3](#fractal-audio-fm3-template), [FM9](#fractal-audio-fm9-template) or [AM4](#fractal-audio-am4-template) template instead, which only sends.

The bridge works with its own template, **`python/templates/Fractal_Bridge.csv`**:

| Banks | Buttons |
|---|---|
| 0, `SCEN` | Scenes 1–8, each with the first five letters of its name; one without a name says `SC1`–`SC8`. The AM4 has four |
| 1, `FX`, and 2, `FX2` | On and off, the effects the preset has, sixteen at most, each with its name: `DRV1` Drive 1, `DLY1` Delay 1. They change with the preset. A button with nothing to switch says `-` |
| 3, `CTRL` | 1 and 2 the preset before and after, 3 the tuner, 4 tap tempo; A B C D the looper's Record, Play, Undo and Once, lit as the looper is |

The preset's and the scene's names show on the top line, `Plexi 50W / Rhythm`. The expression pedals send CC 16 and 17 on channel 1, which the bridge passes on: assign them as **External 1** and **External 2** under **SETUP > MIDI/Remote** to use them.

**To set it up:**

1. Connect the Fractal and the pedal to the computer over USB. On Windows the Fractal needs Fractal Audio's own USB driver.
2. Load `python/templates/Fractal_Bridge.csv` on the pedal, from either configurator.
3. Start the bridge:

```bash
.venv/bin/python python/Fractal_Bridge.py
```

It says *Connected to FM3*, or whichever it finds. Leave it running while you play; Ctrl+C stops it, darkens the LEDs and gives the buttons their own labels back. If the Fractal is off, the display says *no Fractal* and the bridge waits for it. The options are in [Fractal_Bridge](13-command-line-tools.md#fractal_bridge-a-fractal-from-the-pedal): the effects the FX banks switch, in your order, and the tuner's note on the display.

**Without a Fractal**, `--simulate` puts a made-up FM3 with three presets in its place, to see what it does on your pedal.

<details><summary>Under the hood</summary>

The buttons send CCs on channel 16, the scenes 30 to 37, the effects 40 to 55 and `CTRL` 20 to 27, and entering a bank sends CC 19 with its number, so the bridge knows which names to write. What the pedal sends on any other channel goes to the Fractal as it is, so banks of your own can be added to the template. The bridge talks to the unit in the SysEx of Fractal's [MIDI for Third-Party Devices](https://www.fractalaudio.com/downloads/misc/Axe-Fx%20III%20MIDI%20for%203rd%20Party%20Devices.pdf). The unit does not say when something changes, so the bridge asks about eight times a second, one question at a time: a change made on the unit shows in half a second or so, and one made with your foot at once. `LED_Feedback`, on in the template, lights the buttons, and the names go as [button labels](09-the-display.md#button-labels) and [text from the computer](09-the-display.md#text-from-the-computer). The template is a whole configuration, kept out of [Your rig](#your-rig-several-devices-at-once).

</details>

Tried on the simulated pedal, which runs the pedal's own firmware, with the made-up FM3: the names, the LEDs following the unit and the pedal, presets and the looper. Not yet tried with a real Fractal; Fractal only documents these messages for the Axe-Fx III, and the FM3, FM9 and AM4 are reported to answer the same ones. If you have one, [say how it goes](https://github.com/Charles5150/midi-commander-custom/issues). Made by `python/make_fractal_bridge_template.py`.

## Following a MOD Dwarf

A MOD Dwarf can light the pedal's LEDs too, with nothing more than `LED_Feedback` (**Follow the computer** in the configurator's **Global** tab): when the Dwarf sends back the CC of a control the pedal switches, the toggle buttons that send it are lit or dark like the Dwarf, however the control was changed. Only USB comes in, as the pedal has no MIDI IN socket. A Dwarf that reports on another CC, or with other values, is followed with a [`Listen`](06-commands.md#listening-on-another-cc) command on the button.

A user has it working ([discussion #83](https://github.com/Charles5150/midi-commander-custom/discussions/83)), though it has not been tried here:

- **Connection**: the pedal plugs straight into the Dwarf's USB-A host port, with no computer in between. The computer is only needed to flash and configure the pedal.
- **On the pedal**: **Follow the computer** on, and CC toggle buttons. No `Listen` command was needed.
- **On the Dwarf**: **Enable MIDI feedback**, under *Web GUI → Settings → Advanced → MIDI Controllers*. This comes with the Starless custom image (release 17); the official MOD firmware does not have it.
- **Both ways**: with a modified build of Starless 17 that lets a Dwarf footswitch and a MIDI switch share the same control, the two stay in step whichever one is pressed, LEDs included.

## Three USB ports

With `USB_Ports` at 3 the pedal shows up on the computer as three USB MIDI ports instead of one:

| Port | Name on macOS | What it is |
|---|---|---|
| 1 | `MIDI Commander Custom Pedal` | The pedal, as with one port. |
| 2 | `MIDI Commander Custom DIN` | Straight to the MIDI OUT socket. |
| 3 | `MIDI Commander Custom Config` | The pedal again, for a second program. |

**Port 2** makes the pedal a USB MIDI interface for the gear on its DIN output. Whatever a program sends there goes out of the MIDI OUT socket as it came, clock and SysEx included, and the pedal itself never sees it: it does not change bank, press switches or follow that clock, and `USB_MIDI_Thru`, `RealTime_Passthrough` and the MIDI map do not apply. So a DAW can play the synth behind the pedal on port 2 and talk to the pedal on port 1, each on its own. Nothing comes back on port 2, as the pedal has no MIDI IN socket.

**Port 3** is the same pedal as port 1: what the pedal sends goes out on both, and it listens to both alike. A configurator gets its answers on the port it asked on. It is there for a second program: on Windows only one program at a time can open a port, so while a DAW holds port 1 the configurator, the [browser page](14-in-the-browser.md) or the [command line tools](13-command-line-tools.md) use port 3. The tools choose it by themselves when it is there, and never port 2. Leave port 3 off in the DAW, or it hears everything twice.

The ports change the next time the pedal starts; flashing a configuration restarts it. A DAW set up with one port needs its port choosing again, as the names change, which is why one port stays the default. With three ports the pedal also gives a USB serial number of its own, so macOS and Windows set it up as a new device instead of keeping the one port they remember; the one port entry stays in Audio MIDI Setup, offline, for when you go back. Switching configuration on the pedal (`NextConfig`) keeps the ports it started with.

Windows numbers the ports instead of naming them, `MIDIOUT2 (MIDI Commander Custom)` and so on, and older Linux kernels call them `MIDI 1` to `MIDI 3`; the tools know those names too, but three ports have only been tried on macOS so far.

Needs firmware 1.04 (bit 1 of global byte 6, beside `USB_MIDI_Thru` in bit 0).


## In order on the DIN output

What comes in over USB and goes on to the MIDI OUT socket, through `USB_MIDI_Thru`, `RealTime_Passthrough`, the MIDI map or port 2, goes out in the order it came, and the pedal's own messages do not cut into it:

- **Start, Continue and Stop** go out after what came before them: a Song Position or a Song Select sent just before a Continue or a Start reaches the device first, and it starts where it was told. The clock is the one message that may jump the queue, as MIDI allows.
- **A SysEx goes out whole.** A long one, a preset dump, comes in over USB in pieces; until its `F7` goes out, a press, an expression pedal or a request to an amp waits for it on the DIN output, and follows straight after. USB has them at once. A SysEx the computer leaves unfinished lets them go after a second.
- **Nothing is dropped** when the MIDI map makes more messages than came in.

Needs firmware 1.19; before, a Continue could reach the device before its Song Position, a press in the middle of a dump spoilt it, and a USB packet full of mapped messages lost its last one.


## Without cables: Bluetooth MIDI

The pedal has no radio, but a Bluetooth MIDI adapter takes its place with no firmware or configuration to change. Two ways, each with its own adapter:

- **On the MIDI OUT socket**, a CME WIDI Master or a similar adapter that plugs into a DIN socket. The pedal still needs its USB for power, from a USB charger or a power bank, so the pedal and adapter together have no cable to the computer or the iPad. The adapter takes its power from the MIDI OUT socket, which works when the socket gives it some; if its light stays off, the WIDI Jack, the same adapter with a USB-C socket for power, does the job. The WIDI Master's second plug, its MIDI OUT, stays unplugged, as the pedal has no MIDI IN. The adapter carries what the pedal sends, one way only.
- **On the USB socket**, a CME WIDI Uhost with a 5 V supply on its power socket, a charger or a power bank, which in turn powers the pedal. The pedal sees a USB host and works as it does on a computer, in both directions: clock and LED feedback from the iPad, the Kemper's or the GT-1000's answers through a computer, even the configurator.

To pair, on a Mac open **Audio MIDI Setup**, **Window › Show MIDI Studio**, the Bluetooth button, and **Connect** next to the adapter. On an iPad, connect from the Bluetooth MIDI settings of the app that will use it, AUM, Loopy Pro or GarageBand, or from CME's WIDI app; Bluetooth MIDI devices do not show in the iPad's own Bluetooth settings. Two WIDI adapters pair with each other by themselves, so a WIDI Master on the pedal and another on an amp's MIDI IN is a MIDI cable without the cable.

Bluetooth adds a few milliseconds, which feet do not notice, more on a stage crowded with radio. The clock has the hardest time: a delay or looper that follows the pedal's clock over Bluetooth may wander a little, and a cable is better there.

None of this has been tried with the pedal yet. If you use one, an [issue](https://github.com/Charles5150/midi-commander-custom/issues) saying what works is welcome.


## Translating what comes in

A DAW, a sequencer or a keyboard on USB rarely speaks the language of the old pedal on the DIN cable: the DAW changes scene with a Program Change, the delay wants two CCs; the keyboard's mod wheel is CC 1, the amp's volume CC 11 and the other way round. The **MIDI map** puts the pedal in the middle and translates.

Each entry says **when**, a message arriving over USB, and what it **becomes**:

- **When**: its type, `Note`, `CC`, `PC`, `Pressure` (Channel Pressure) or `PitchBend`; its channel or any; its number (the note, the CC, the program) or any; and a range of values, 0 to 127 unless narrowed. A `Note Off` counts as a note of velocity 0, a PC's value is its program, and a pitch bend's is its upper seven bits. A note's release, a `Note Off` or a velocity 0, reaches every entry for its note whatever its range, so a velocity split lets go of the note it played (firmware 1.12 or later).
- **Becomes** another message on the DIN output: another type, channel or number, empty for the same, and the value range scaled onto another. From 127 to 0 turns it round, one value alone sends that value every time, and nothing keeps the value as it came. A note's release becomes a `Note Off` of the note the entry plays, whatever the range; a `CC`, `Pressure` or `PitchBend` the bottom of the range; and a `PC` nothing, its program chosen on the press. A PC made with no number takes the value as its program, so `CC 20` becomes `PC` of its value.
- Or it **runs a button's list**, named by bank, button and short, long or double press, as a [`Macro`](06-commands.md#macros) does. The list runs as a press would, with its commands on USB and DIN; a `Note Off`, a velocity 0 or a value below 64 runs it with its toggles off, so a pad held down holds a toggle on.
- Or **Nothing**, which only stops the message.

Every entry that matches acts, so one message can make several: two entries on the same PC send two CCs. A message some entry matched goes no further as it came, unless one of them has **also as it came** ticked; what the entries make goes out whether `USB_MIDI_Thru` is on or not, and a message no entry matches goes on through the thru as ever. Up to 32 entries per configuration.

The map works alongside everything else the pedal listens for. [`Remote_Mode`](12-configuration-file.md#usb-midi) comes first, and a message pressing a switch goes no further; bank selection by PC or CC, `LED_Feedback` and following the host's programs still see a message the map translated.

**In the configurator** it is the **MIDI Map** tab, each entry with its **When** and **Becomes**; the web configurator has it too.

**In the demo**, a PC on channel 15 becomes CC 20 = 127 and CC 21 = the program on channel 2, the mod wheel on channel 14 becomes CC 11 on channel 1 turned round and also goes on as it came, note 36 on channel 14 holds the global bank's tuner on while it is down, and the pitch bend on channel 14 becomes CC 4.

### MidiMap_Settings

A row per entry. Empty cells take the default shown.

| Column | Values | Meaning |
|---|---|---|
| `In_Type` | `Note`, `CC`, `PC`, `Pressure`, `PitchBend` | The message it matches. A row without one is left out. |
| `In_Channel` | `Any`, 1–16 | Default any. |
| `In_Number` | `Any`, 0–127 | The note, CC or program. `Pressure` and `PitchBend` have none: leave it empty. |
| `In_Min`, `In_Max` | 0–127 | The values it matches. Default 0 and 127. |
| `Out_Type` | `Note`, `CC`, `PC`, `Pressure`, `PitchBend`, `Run`, `Nothing` | What it becomes. Default the same type. |
| `Out_Channel` | `Same`, 1–16 | Default the same. |
| `Out_Number` | `Same`, 0–127 | Default the same; a `Note` or `CC` made from a `Pressure` or `PitchBend` needs one. |
| `Out_Min`, `Out_Max` | 0–127 | `In_Min`..`In_Max` scaled onto these. Both empty: the value as it came; one alone: always that value. |
| `Run_Bank`, `Run_Button`, `Run_List` | 0–31, `1`–`D`, `Short` / `Long` / `Double` | The list an `Out_Type` of `Run` runs. |
| `Keep` | Y / N | Also as it came. |

<details><summary>Under the hood</summary>

The pages of a slot were full, so the map lives in a second extension area, two flash pages per slot above the power on banner's page, which the tools see as the configuration going on after the double press area. It starts with the marker `EXT2` and counts only when that is there. An entry is 12 bytes, described in `flash_midi_settings.h`. The map is looked up in the USB interrupt, as the thru is; a list to run is queued there, eight at most, and run by the main loop.

</details>

*Firmware 0.90 or later; older firmware gets everything else and the tools say the map was left out.*

---

[← Editing on the pedal](10-editing-on-the-pedal.md) · [Contents](README.md) · [The configuration file →](12-configuration-file.md)
