# The configuration file

**English** · [Español](../es/12-configuration-file.md)

A configuration is a CSV with several sections, each introduced by a line starting with `*` and the section name. Lines starting with `#` are comments; a `#` anywhere else is part of the data, so a bank can be called `F#m`. The configurator reads and writes this format, and you can also edit it in a spreadsheet.

| Section | What it holds | Described in |
|---|---|---|
| `Global_Settings` | The settings of the whole pedal | [below](#global_settings) |
| `Bank_Naming` | Each bank's name and info line, and an optional note for Stage | [Banks](04-banks.md#bank_naming) |
| `Button_Settings` | Each button's label, light, options and short press commands | [Buttons](05-buttons.md#button_settings), [Commands](06-commands.md) |
| `LongPress_Settings`, `DoublePress_Settings` | The long and double press commands | [Buttons](05-buttons.md#longpress_settings) |
| `Combo_Settings` | Two switches pressed together | [Buttons](05-buttons.md#combo_settings) |
| `SysEx_Strings` | Sixteen stored SysEx messages | [Commands](06-commands.md#sysex_strings) |
| `BankEnter_Settings` | What each bank sends on entry and leaving | [Banks](04-banks.md#bankenter_settings) |
| `BankSwitch_Settings` | What Bank Up and Bank Down send | [Banks](04-banks.md#bankswitch_settings) |
| `PowerOn_Settings` | What the pedal sends once when it starts | [Banks](04-banks.md#poweron_settings) |
| `Setlist` | The order Bank Up / Down follow, up to four setlists | [Banks](04-banks.md#setlist) |
| `Expression_Settings`, `BankExpression_Settings` | The two expression pedals, and per bank | [Expression pedals](08-expression.md) |
| `MidiMap_Settings` | What comes in over USB, translated | [Templates and devices](11-devices.md#midimap_settings) |
| `Preset_Names` | Names for programs 0–127, for `$N` in a label | [The display](09-the-display.md#preset-names) |
| `Channel_Ports` | The output each MIDI channel goes to, USB, DIN or both | [Commands](06-commands.md#a-whole-channel-to-one-output) |

The file can be saved as UTF-8, with or without the mark Excel's **CSV UTF-8** puts at its start, or as the Windows-1252 of Excel's plain **CSV** on Windows, or as its **Unicode Text**. The columns can be apart by commas, or by the semicolons or tabs a spreadsheet writes in many countries; the tools always save commas. The display only draws the letters, digits and signs of plain ASCII, so in the configuration's name, the bank names, the labels and the cycle labels a letter with an accent goes as the plain letter, `Canción` as `Cancion` and `Ñu` as `Nu`, curly quotes and dashes as their plain forms, and anything else, such as `€`, as `?`. The configurator shows the text that way on leaving the field. In a name or a label `NA`, `None` or `Default` are words like any other; only `nan` counts as empty.

A file written by hand packs as written or says what is wrong and where. `CommandType` is read in any case, so `cc` is `CC`, and a command column left out of the file is empty. Anything the pedal cannot do stops the packing with the place and the reason, such as `Button_Settings bank 2 button 3, command D (CC): Channel must be 1-16, not '17'`: an unknown `CommandType`, a channel outside 1-16, a PC, CC or note number, a value or a velocity outside 0-127 (programs count from 0, so a device's 128 is 127), a `Duration` outside 0-127 in the commands that count it in steps of 10 ms, a key, an action or an option whose name is not known, a Pitch Bend outside -8192 to 8191, a CC `OffValue` outside 0-127 and not 128, a `SysEx` number above 15, or a global setting that does not fit. A column that takes `Y` or `N` also takes `TRUE` and `FALSE`, as spreadsheets write them, and `1` and `0`. The configurator checks the same on **Save**, and writes nothing until it is fixed; `CSV_to_Flash.py` prints it and exits with code 2.

## The demo configuration

**`python/demo-all-features.csv`** is the reference: a configuration that uses every feature, with one bank per feature and button labels that say what each one does. Load it in the configurator to see how anything is set up, or flash it to try the whole firmware on the pedal.

| Bank | What it shows |
|---|---|
| 0 | An index of `Bank` commands jumping to the other banks |
| 1 | A looper layout: CC toggles, the four track buttons as an exclusive group, and a long press on one button |
| 2 | The three LED modes side by side, and momentary versus toggle |
| 3 | Program Changes, with and without Bank Select, a patch selected on entry, and PC on DIN alone with CC on USB alone (hold P 0) |
| 4 | Keyboard keys: plain, with modifiers, held, and a Down/Up combination |
| 5 | Media keys; held, the same buttons drive a recorder instead, as MMC, Song Select and Song Position |
| 6 | Tap tempo, clock start/stop (hold CLK for CC 21 after a count-in), transport, BPM up/down (hold SYNC for 120 BPM), TREM, a tremolo on CC 14 that follows the tempo (hold it for CC 21 on the next bar), and a four note arpeggio held on STRT, whose speed pedal 1 sets from `1/2` to `1/16` (`Speed`); with the clock running, the display counts bars of 4 (`Beat_Counter`) |
| 7 | Relative CC, up and down, with and without wrapping, VOL+ and VOL- repeating while held, and two CC ramps: a toggle swell and a momentary rise |
| 8 | Stored SysEx messages, including an empty entry that sends nothing, and on long presses one with a value and a Roland checksum (SX64, SX/T, SX+), a WAH on D that pedal 1 switches on and off by itself, VOL on C, which turns pedal 1 into a volume pedal (CC 7) while it is on, and P2 X on B, which silences pedal 2 while it is on |
| 9 | Notes and pitch bend, with durations and toggles; held, UP and DOWN set the bend range (RPN 0), BLIP sends Channel Pressure and HOLD toggles an NRPN |
| 10 | Bank navigation from buttons, absolute and relative; B, PREV, goes back to the bank you came from |
| 11 | Several commands chained on one button, short versus long press, and a cycle button stepping through four amp channels (D), and a boost that latches on a tap and is momentary when held (4). Entering the bank sends CC 59 127 and leaving it CC 59 0; holding A mutes channels 1, 2 and 3 with one CC |
| 12–29 | A setlist: each bank selects its patch on entry and has looper controls, REC and PLAY linked with bank 1's and each other's (`Link_Toggles`). On song 1 (bank 12), D is PG 2, which shows bank 31 as its second page; on the other songs D is a global button, the tap from bank 30 |
| 30 | The bank set aside for the global buttons (`Global_Bank`): the tap on D, a mute toggle on C and HOME on A. Also the lists the five combinations run: a tuner toggle on B (CC 68), which 3+4 run, and the looper's clear on 4 (CC 5), which 3+4 run on song 1; LOCK on 3, which B+C run, GIG on 2, which 3+C run, and SET on 1, which A+B run: the next [setlist](04-banks.md#several-setlists), `FULL SET` or `ACOUSTIC` |
| 31 | Song 1's second page: seven toggles, FX1 to FX7 on CC 60–66, and BACK on D. Entering the page sends CC 70 127 and going back CC 70 0 |

Both expression pedals are configured, one linear and one logarithmic and inverted, with the toe and heel acting as switches. Pedal 1 auto-engages button D, the WAH in bank 8 (and TRK4 in bank 1), switching it off after 600 ms at the heel. Pedal 2 sends a 14-bit CC pair, CC 4 and 36. CC 102–111 on channel 16 press the ten switches from the computer. Switches 3 and 4 pressed together toggle the tuner in every bank, except on song 1, where the same pair clears the looper. Bank 2 turns pedal 1 into a modulation wheel held between 20 and 100, and bank 7 silences it and makes pedal 2 a volume on channel 2 that never drops below 40, CC 7 and 39. Pedal 1 [picks a CC up](08-expression.md#picking-up-a-cc-without-a-jump) with `CatchUp` and shows a bar as it moves, pedal 2 with `Scaled` and shows the number. B+C [lock the switches](05-buttons.md#locking-the-switches), 3+C turn the [gig view](09-the-display.md#gig-view) on and off, and A+B step from the `FULL SET` setlist to the second one, `ACOUSTIC`. The display marks MIDI coming in (`MIDI_Monitor` `Mark`) and shows the banner at power on (`Boot_Banner` `Normal`). Regenerate the file with `python3 python/make_demo_config.py` after adding a feature, so it keeps covering everything.

(`python/MeloConfig_10_Cmds - RC-600.csv` is a real-world configuration for a Boss RC-600. The original project's Google Sheets template is no longer online, and it predated several columns anyway; start from one of the CSVs instead.)

## Global_Settings

The settings of the whole pedal, as `Label,Value` rows. In the configurator they are the **Global** tab, in the same groups as below: each setting is shown there by the name in the second column, with its CSV label in small print underneath.

### Configuration

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `ConfigName` | Configuration name | up to 16 chars | Shown on the display at boot. |
| `Boot_Banner` | Banner at power on | Off / Slow / Normal / Fast | At power on, the `ConfigName`, or the pedal's [own text](09-the-display.md#the-banners-own-text) when it has one, and the firmware version cross the display once in large letters, right to left, in place of the name under the boot animation: about 37, 74 or 110 pixels a second, some four seconds for a full name at Normal. The pedal works all along: any switch, or a press from the computer, ends it at once and does what it always does, and the bank screen comes back underneath with whatever changed meanwhile. Safe mode shows over it. Default Off. Needs firmware 0.62 (global byte 46); older firmware shows the name as before. |
| `Gig_View` | Gig view | Y / N | Start with the [gig view](09-the-display.md#gig-view): the song's name and its info line in large letters in place of the labels, which a press brings back for three seconds. A `Bank` command with the action `GigView` turns it on and off. Default N. Needs firmware 1.32 (bit 2 of global byte 46, with the banner's speed); older firmware shows no banner when it is on. |
| `MIDI_Monitor` | MIDI monitor | Off / Mark / In / All | What the display shows of MIDI ([MIDI monitor](09-the-display.md#midi-monitor)): `Mark` a mark in the top right corner as MIDI comes in over USB, `In` also the last message received for two seconds, `All` the last message received or sent. Clock and active sensing are left out. Default Off. Needs firmware 1.35 (bits 3-4 of global byte 46, with the banner's speed); firmware older than 1.32 shows no banner when it is on. |
| `MIDI_Channel` | MIDI channel | 1–16 | Channel used by the expression pedals (unless a pedal sets its own). Buttons use the channel of each command. Channel 1 when never set. |
| `Global_Channel` | Global channel | Off / 1–16 | Move the whole configuration to one channel: every message goes out on it instead of the channel stored in each command, pedals included. Off leaves each command on its own. A `Chan` command names its channels on purpose, so it is left alone. Default Off. |
| `Exp1_CC`, `Exp2_CC` | Expression pedal 1 CC, Expression pedal 2 CC | 1–127 | CC number sent by each expression pedal. Defaults 11 and 4. |

### Presses

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `Long_Press_ms` | Long press after | 100–2500 | Hold time that turns a press into a long press, on the command buttons and on Bank Up / Down. Default 500. |
| `Double_Press_ms` | Double press within | 100–1000 | Time the second press of a double press may take. A button with double press commands in the current bank waits this long after a tap before sending its short press. Default 300. |
| `Combo_ms` | Two switches together within | 20–250 | How long a switch of a [combination](05-buttons.md#combo_settings) waits for the other one. Only switches that belong to a combination in the current bank wait, and only this long, before doing what they do alone. Default 80, which one foot on two switches comfortably makes. |
| `Remember_State` | Remember state | Y / N | Power up in the last bank with all toggles as they were, those of the long and double press lists too. |
| `Edit_Lock` | Lock on-pedal editing | Y / N | Stop the two bank switches held together opening the [on-pedal editor](10-editing-on-the-pedal.md), for a pedal that must not change under anybody's foot. It can only be unlocked from here, or for one session by starting in [safe mode](10-editing-on-the-pedal.md#safe-mode). Default N. |

### LEDs

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `LED_Brightness` | Brightness | 1–100 | Brightness of a lit LED, in percent. Default 100. Configurations written before 0.9 read as 100. |
| `LED_Rest_Brightness` | Brightness at rest | 1–100 | Brightness of LEDs lit at rest by the Reverse and AlwaysOn modes. Default 100; set it lower to tell an active button from an idle one. |
| `Bank_Up_LED_Mode`, `Bank_Down_LED_Mode` | Bank Up LED, Bank Down LED | Normal / Reverse / AlwaysOn | LED behaviour of the bank buttons (see [LED modes](05-buttons.md#led-modes)). |
| `LED_Feedback` | Follow the computer | Y / N | A Control Change, Note On or Note Off arriving over USB puts every toggle button whose `CC` or `Note` command has the same channel and number into the state it describes: its LED, its display cell and what its next press sends follow. Every bank is updated, and the long press list too. A CC counts as on when its value is nearer the command's `OnValue` than its `OffValue`; a command without an `OffValue` only reacts to its `OnValue`. A Note On with a velocity is on, a Note Off or velocity 0 is off. Only the state changes: nothing is sent, so a host that echoes the pedal's messages back causes no loop. While asleep the state is kept and the LEDs come back right on waking. A list with a [`Listen`](06-commands.md#listening-on-another-cc) command follows that instead, on or off. Default N. |
| `Link_Toggles` | Link toggles | Y / N | Whenever a toggle button sends a `CC` or a `Note`, every other toggle button sending the same CC or note on the same channel, in any bank, takes the state that message describes, by the rules of `LED_Feedback`: its LED, its display cell and what its next press sends. Buttons are linked by what they send, nothing to mark. Nothing more is sent, so they cannot set each other off; a list with a `Listen` goes by the device instead. See [Linked toggles](05-buttons.md#linked-toggles). Default N. Needs firmware 0.77 (bit 1 of global byte 35, beside `LED_Feedback` in bit 0). |

### Banks

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `Bank_Switch_Mode` | Bank switches | Bank / Bank+MIDI / MIDI only / Page / Page+MIDI | What the Bank Up / Down switches do. `Bank` is the original behaviour, they only change bank. `Bank+MIDI` also sends their commands from `BankSwitch_Settings`. `MIDI only` stops them changing bank, leaving a ten switch controller, and a `Label` on their short press rows in `BankSwitch_Settings` puts them on the screen too (1.08). Default `Bank`. `Page` steps through banks as pages in bank or setlist order. `Page+MIDI` also runs the switch’s commands. |
| `Bank_Jump_Step` | Long press jumps | 0–31 (0 disables the jump) | Banks skipped by a long press on Bank Up / Down. Default 8. |
| `Bank_Preview` | Preview banks | 0–60 | Bank Up / Down only preview the bank. A press, or a long press, moves a candidate as it would move the bank, setlist included, and the display shows that bank's name inverted, white with black letters, over its button labels; nothing is sent, neither the bank's commands nor the bank switch's own. The first of the eight buttons to go down confirms it: the pedal goes there, the bank left sending its leave list and the bank entered its enter list, and that press does nothing else, nor does its release. The bank switches' own commands from `BankSwitch_Settings` are not sent with a preview on. Stepping back to the bank you are in drops the preview, and so does leaving it this many seconds without a button, the bank you are in coming back on the display. A bank change from MIDI, or the editor opening, drops it too. Tempo readouts and texts from the computer wait until it is over. With `Bank_Switch_Mode` at `MIDI only` the bank switches do not change bank, so there is nothing to preview. In `Page` and `Page+MIDI`, confirming opens the selected page. 0 is off, the default. Needs firmware 0.66 (global byte 47). |
| `Setlist_Mode` | Follow the setlist | Y / N | Bank Up / Down, and relative `Bank` commands, follow the order in the `Setlist` section instead of the bank numbers. From a bank that is not in the list, Up enters at its first entry and Down at its last. `GoTo` and bank selection from incoming MIDI still go to the exact bank. Default N. |
| `Setlist_Display` | … and show the place | Y / N | With `Setlist_Mode` on, a bank of the setlist shows its place and the next song's name in the info line, `3/12>INTR`, and the last `12/12 END`. Firmware 0.94; older firmware takes it as the setlist off. Default N. |
| `Bank_Change_Mode` | Change bank from MIDI | Off / PC / CC / Song PC / Song CC | Let an incoming Program Change, or Control Change, select a bank; with `Song PC` / `Song CC`, the song at that place in the setlist (1.38, see [Picking a song from the computer](04-banks.md#picking-a-song-from-the-computer)). |
| `Bank_Change_Channel` | … listening on channel | Any / 1–16 | Channel the pedal listens on for those messages. |
| `Bank_Change_CC` | … with CC number | 0–127 | CC number that selects a bank, when the mode is CC. Its value is the bank, or the song's place with Song CC. |
| `Global_Bank` | Global buttons bank | Off / 0–31 | The bank set aside for the global buttons: a button marked `Global` in any other bank takes its command lists, its label, its light and its state from the same button of this one. See [Global buttons](05-buttons.md#global-buttons). Default Off, nothing redirected. |

### USB MIDI

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `USB_MIDI_Thru` | USB to DIN thru | Y / N | Forward every other MIDI message received over USB (notes, CC, PC, pitch bend, system common, other devices' SysEx) to the DIN output. A message the [MIDI map](11-devices.md#translating-what-comes-in) takes goes out as it says instead. |
| `RealTime_Passthrough` | Clock and transport thru | Y / N | Forward MIDI Clock, Start, Continue and Stop received over USB to the DIN output. |
| `USB_Ports` | USB MIDI ports | 1 / 3 | 3 shows the pedal as three USB MIDI ports, from its next start: the pedal, one going straight to the DIN output, and the pedal again for a second program. See [Three USB ports](11-devices.md#three-usb-ports). Default 1. Needs firmware 1.04 (bit 1 of global byte 6). |
| `Skip_Same_PC` | Don't resend the same PC | Y / N | A Program Change whose channel is already on that program, and on its Bank Select when it has one, is not sent again, so the device does not reload the preset and cut the sound; a PC with Force always is. See [Not reloading the preset you are on](06-commands.md#not-reloading-the-preset-you-are-on). Default N. Needs firmware 1.27 (bit 2 of global byte 6). |
| `Clock_Follow` | Follow the host's clock | Y / N | Measure MIDI clock arriving over USB, over two beats, and adopt its tempo; the display shows it as `EXT` and a tempo for 1.5 seconds when the clock is picked up or its tempo changes by two BPM or more. While that clock keeps arriving the pedal sends no clock of its own: with `RealTime_Passthrough` on the host's clock already reaches the DIN output, and with it off the pedal re-clocks the DIN output at the host's tempo. Half a second without a clock counts as stopped, and the pedal's own clock, if running, continues at the adopted tempo. Default N. |
| `Beat_Counter` | Bar and beat on the display | Off / 1–15 | While a clock runs, the pedal's own or the host's followed by `Clock_Follow` from its Start to its Stop, the bank's info line shows the bar, the beat and the tempo, `12.3 120`, in bars of this many beats. Off leaves the info line alone. See [Bar and beat on the display](07-tempo.md#bar-and-beat-on-the-display). Default Off. Needs firmware 0.88 (the top four bits of global byte 35). |
| `Clock_Output` | Clock goes to | Both / USB / DIN | Where the pedal's clock, and its Start and Stop, go out. See [Where the clock goes](07-tempo.md#where-the-clock-goes). Default Both. Needs firmware 1.39 (byte 6 of the second extension area). |
| `Clock_Burst` | Clock only for | 0–32 | Beats of clock after a Start and after each change of tempo, then quiet, for a delay that wobbles under a steady clock; 0 sends the clock all along. Default 0. Needs firmware 1.39 (byte 7 of the second extension area). |
| `Clock_Off_Banks` | No clock in banks | banks, as `3 5-7` | Banks the clock does not go out in; it keeps running and goes out again in the others. Empty by default. Needs firmware 1.39 (bytes 8–11 of the second extension area, a bit per bank). |
| `Remote_Mode` | Press from the computer | Off / CC / Note | Let the computer press the switches. Ten numbers in a row from `Remote_First` stand for 1, 2, 3, 4, A, B, C, D, Bank Down and Bank Up. A CC of 64 or more, or a Note On, holds the switch down; a CC below 64, a Note Off or a Note On with velocity 0 lets it go. The press goes through the same path as a foot, so a hold becomes a long press, two quick taps a double press, and Bank Up / Down follow `Bank_Switch_Mode` and the setlist. A host that only sends the press, never the release, leaves the switch down until it lets go by itself after 10 seconds, so send both. Messages used this way go no further: not to the DIN output, nor to `LED_Feedback` or bank selection. Default Off. |
| `Remote_Channel` | … listening on channel | Any / 1–16 | Channel the pedal listens on for those messages. Keep it apart from the channels the buttons send on if `LED_Feedback` is on. |
| `Remote_First` | … from number | 0–118 | CC or note number for switch 1; the other nine follow. Default 102, so CC 102–111, numbers no device uses by convention. |
| `Kemper_Mode` | Talk to a Kemper | Y / N | Talk to a Kemper Profiler both ways: the pedal asks the amp to report itself and follows what comes back, the rig you are on written beside the bank name and the effect modules lighting the buttons that switch them. See [Two way with a Kemper](11-devices.md#two-way-with-a-kemper). Default N, on in the Kemper Player template. |
| `GT1000_Mode` | Talk to a GT-1000 | Y / N | Talk to a Boss GT-1000 or GT-1000CORE both ways: the patch name written beside the bank name, and the effects its ASSIGNs switch from a CC lighting the buttons that send that CC. Cannot be on together with `Kemper_Mode`. See [Two way with a GT-1000](11-devices.md#two-way-with-a-gt-1000). Default N. |

### Power

| Label | In the configurator | Values | What it does |
|---|---|---|---|
| `Sleep_After_Min` | Sleep after | 0–60 | Minutes of inactivity before the display and LEDs go out. 0 turns it off. A press or a moved expression pedal wakes it and still does what it was asked to. |
| `Silent_Wake` | Silent wake | Y / N | Asleep, a press only wakes the pedal: nothing goes out as it goes down or comes up. A moved expression pedal still sends. Default N. Needs firmware 1.43 (bit 5 of global byte 46, with the banner's speed). |
| `Power_On_Resend` | Send again at power on | Off / Bank / Bank+Toggles | After the power on list, the enter list of the bank the pedal starts on, and with `Bank+Toggles` the lists of the toggles that come back on, so the gear matches the LEDs. See [At power on](04-banks.md#at-power-on). Default Off. Needs firmware 1.47. |
| `Power_On_Delay_ms` | Power on messages after | 0–25000 | Milliseconds the pedal waits after starting before the power on list and what it sends again, in tenths of a second. Default 0. Needs firmware 1.47. |

---

[← Templates and devices](11-devices.md) · [Contents](README.md) · [Command line tools →](13-command-line-tools.md)
