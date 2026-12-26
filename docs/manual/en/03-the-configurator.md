# The configurator

**English** · [Español](../es/03-the-configurator.md)

The configurator, `python/gui_configurator.py`, is where a configuration is built: it edits a configuration CSV and exchanges it with the pedal over USB MIDI, with no special driver. Open it with the launcher in the repository's folder, **Start Configurator.command** on macOS, **Start Configurator.bat** on Windows or `start-configurator.sh` on Linux, which also sets up the Python tools the first time (see [Getting started](02-getting-started.md#2-install-the-python-tools)), or from the repository root:

```bash
.venv/bin/python python/gui_configurator.py
```

<img src="../../images/gui_workflow.png" width="500">

At the top is the header: the name of the open file, with **Unsaved changes** under it while there are and, once a slot has been read or written, **N changes not on the pedal** while what is on screen differs from what that slot holds: a click lists them and offers to write them. After restoring a backup or a write that failed halfway it shows nothing, until a slot is read or written again. On the right are the pedal's **Slot**, **Read from the pedal** and **Write to pedal**. The rest of what the configurator does with files and with the pedal is in the menu bar, **File**, **Edit** and **Pedal**. Under the header the tabs are in three groups, as in [the browser](14-in-the-browser.md#the-page): **Edit**, what the switches do (Buttons, Banks, Bank Enter, Bank Switch, Combos, Setlist and Expression); **Settings**, how the pedal behaves (Global, SysEx, MIDI Map and Presets); and **Play**, the pedal on the screen (Virtual Pedal and Monitor), which turns the window into a dark stage to be read from a stand. Each group comes back on the tab last open in it. This chapter takes the tabs in the order a configuration is usually built. Each tab starts with a one line summary; the **?** next to it opens the details.

The window is light, or dark when the computer is set to dark, in IBM Plex Sans, the fonts coming with the tools.

## The header and the menu bar

The shortcuts are given as on macOS; on Windows and Linux Ctrl takes the place of Cmd.

**File**

- **Open a CSV File…** (Cmd+O) opens a configuration file; any other CSV is refused, and what is open stays. One from an older version, or from harvie256's original project, opens too, what it lacks at its default. `python/demo-all-features.csv` is loaded at start, so every feature is there to look at straight away.
- **Start from Your Rig…** makes a configuration for the devices on your board, up to four, each on its MIDI channel, from their templates, then lists what to set on each device; see [Your rig](11-devices.md#your-rig-several-devices-at-once).
- **Start Empty** begins a configuration with nothing on its buttons and the settings at their usual values.
- **Save** (Cmd+S) writes the current settings to the open file, and **Save As…** (Cmd+Shift+S) to a new one, which stays the open file from then on.
- The demo, the sample and the [templates](11-devices.md) come with the tools and are never overwritten: opened, they are a starting point, and the first **Save** asks where to keep your copy.
- Opening another file or closing the configurator with changes not saved asks first.
- **Print a Cheat Sheet…** (Cmd+P) opens the configuration in the browser as a page to print, for the floor, the band or the tech: one block per bank in use with its eight switches laid out as on the pedal, their labels and what each press sends in words, with a known device's own names (`HX Stomp: Snapshot 1`); then the setlist in its order with each song's tempo, the expression pedals, the power on list, the bank switches and the combinations. The browser's **Print** makes paper or a PDF of it. It shows the settings as they are now, saved or not, and a configuration with a mistake makes none. See [Cheat_Sheet](13-command-line-tools.md#cheat_sheet-a-page-to-print). **Bank notes**, at the top of the page, adds the notes of the Stage view.

**Edit**

- **Undo** (Cmd+Z) takes back the last change, and **Redo** (Cmd+Shift+Z; Ctrl+Z and Ctrl+Y on Windows and Linux) puts it back: a field, a command, a pasted or moved bank, a loaded song. Opening a button or a tab to look at it is no change. The configurator looks for changes every second or so, so what is typed in that time is one step. The bank, the button and the tab on show stay where they were. It goes back up to 100 changes; opening another file starts again, and saving does not, so undoing past a save brings **Unsaved changes** back.
- **Replace Commands…** changes every command of a type, channel and number to another, or moves a channel, everywhere in the configuration; see [Many banks at once](04-banks.md#many-banks-at-once).

**Pedal**, and the header

- **Slot**, in the header, chooses which of the four [configuration slots](04-banks.md#four-configurations) reading and writing use. `Active` means the one the pedal is running. Writing one slot never touches the others.
- **Read from the pedal** (Cmd+R) pulls that configuration from the connected pedal into a CSV you choose, and loads it.
- **Write to pedal** (Cmd+Shift+W, Ctrl+W on Windows and Linux), the one filled button, saves the CSV, sends it to the pedal and restarts the pedal. First it reads the slot, about 7 seconds, and lists what writing will change in it, one line each, the first 20 and how many more, as [Diff_Config](13-command-line-tools.md#diff_config-what-changes) does; or says the slot is empty, already holds exactly this, or could not be read. When the pedal runs a firmware too old for part of the configuration, it says that first: what, the firmware it needs and where, as `Timer needs 1.66: Bank 3 MIX, button A`. [Update the firmware](02-getting-started.md#updating-the-firmware-later), or write it anyway: the pedal ignores those or takes them for something else. Nothing is saved or written until you say yes. With the demo or a template open it writes the settings as they are without saving them anywhere. Writing the slot the pedal is running pauses it: it lets go of anything it holds, shows **RECEIVING CONFIGURATION**, and sends nothing until the restart at the end. If the upload stops halfway, the pedal restarts by itself 10 seconds later; write the slot again then (firmware 0.79 or later).
- **Back Up All Slots…** reads every slot that holds a configuration into a new dated folder, one CSV per slot.
- **Restore a Backup…** writes such a folder back, each file to its own slot, after showing which slots it will replace. What those slots hold is kept first, in the previous versions below, so a restore can be undone too. See [Backups](13-command-line-tools.md#backups).
- **Previous Versions of the Slots…** undoes a write or a restore. Each **Write to pedal** keeps what the slot held, as read to list the changes, and **Restore a Backup…** what each slot it replaces held, in `Midi Commander/Previous versions` in your home folder: a dated CSV, `slot1-20261206-165834-DEMO_ALL.csv`, the last five of each slot, and none when the slot held the same as the last one kept. The window lists them, newest first, with the slot, the configuration's name and when. **Write Back to Slot N** opens one and writes it to its slot, with the list of what that changes first, so the slot is as it was before the write; that write keeps what it replaces in turn. **Open** opens it to look at, or to save as a file of its own; **Show the Folder** opens the folder. One wrong write before a gig no longer loses a setlist.
- **Update Firmware…** flashes the newest firmware, downloaded from the latest release on GitHub, or a `.dfu` file you choose, with nothing held on firmware 0.58 or later. When the live view connects to a pedal with older firmware than the latest release, the configurator offers the update itself, once per session. See [Getting started](02-getting-started.md#updating-the-firmware-later).
- **Banner Text…** reads the [banner's own text](09-the-display.md#the-banners-own-text) from the pedal, and stores, clears or keeps it.

## Buttons

Where each button's commands are set. See [Buttons](05-buttons.md) and [Commands](06-commands.md).

1. Pick a bank, then a button from the eight laid out as on the pedal: 1 to 4 on top, A to D below. Each shows its label, its first command and a bar in the colour of what that command sends: Control Change, Program Change, Note, SysEx, Bank or something else, as the key under them says. The one being edited is outlined.
2. The editor reads top to bottom in three parts, with **Global** beside the button's name. **When pressed** holds the list a press sends; **Once / Twice** swaps it for the list two quick presses send, and **Press at once** is beside it. **When held** holds the list sent once the button is held past **Long press after**, with **Momentary when held** and **Send Off only after a hold**. **Light and label** holds the **label**, the label **when on** (see [A label for when it is on](05-buttons.md#a-label-for-when-it-is-on)) and its **Label source** (see [Labels for a shift](05-buttons.md#labels-for-a-shift)), the label **while held** (see [Reveal](05-buttons.md#labels-for-the-long-press)), the **LED light mode** and **exclusive group**, and **Flash at the tempo**, **Reload when lit** and **Reset on bank change**.
3. Each list has a sentence over it that says what it does, said again as you change it: "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the next press. Lighting it switches off the others of group 1." It names a device's control, a preset or a bank where it knows them, and says when an off goes out: on the next press, on release, or after a hold. A command behind an `If` is said with its condition: "loads program 10 (channel 1) if value 1 = 0". A list left empty says so; the twice and held lists are optional, and an empty one adds nothing to the file.
4. Each list has ten command slots, A to J, each letter in the colour of what its command sends. Choose a slot's command type and only the fields that type uses appear. Untick **On** beside a slot's letter to keep its command without sending it; see [Turning a command off](06-commands.md#turning-a-command-off).

Edits are kept in memory automatically when you switch button, bank or tab, and before saving or writing, so the **Apply Changes to Memory** button below the slots is optional.

**Copy bank** and **Paste bank** duplicate a whole bank onto another: labels, LED modes, groups, the short, long and double press commands with the long press labels, the commands sent on entering the bank, and its expression pedal settings. The target becomes identical to the source, so anything it had that the source does not is removed. Its name is kept, since a copy is usually the start of a variant. Pasting asks for confirmation first.

**Copy button** and **Paste button** do the same for a single button: pick the button to copy, press **Copy button**, pick the one to replace, in the same bank or another, and press **Paste button**. Its label, LED mode, group, all six boxes and its short, long and double press commands all become the copied button's. Pasting asks for confirmation first.

**Copy to banks…** makes the button being edited the same in a range of banks, optionally counting its programs up one a bank; see [Many banks at once](04-banks.md#many-banks-at-once).

**Save song…** writes the bank shown to a file of its own, with what it runs in other banks, its SysEx strings and the names of its programs, and **Load song…** puts a song file into the bank shown, of this configuration or any other. Loading lists what moved or needs a look and asks before it replaces the bank, its name included. See [Songs](04-banks.md#songs-a-bank-in-a-file-of-its-own).

### MIDI learn

Rather than look up which CC a knob sends, let the configurator hear it. Press **Learn** beside a slot's command type, the button turns orange and reads **Stop**, then move the knob or press the button on the device. The first Program Change, Control Change, Note, Pitch Bend or Channel Pressure that arrives fills the slot: its type, channel and number, and its value if the slot had none, so a button learned from a device that sends 127 sends 127. The slot says what arrived and from which port.

The configurator listens on every MIDI input the computer has: a device plugged in over USB, a DAW's virtual port, or the pedal itself, whose own presses can be learned too. Clock, SysEx and the like are passed over. A slot that is already a `CCInc` keeps its type and takes the channel and the CC number, a `PCInc` keeps its type and takes only the channel of a Program Change, and a [`Listen`](06-commands.md#listening-on-another-cc) takes the CC and the value the device reports. Press **Stop**, or wait 15 seconds, to give up; learning another slot stops the first. It also works in the Bank Enter and Bank Switch tabs.

### From a device's MIDI map

Or pick the command by name. **Device** beside **Learn** opens a menu of the devices the [templates](11-devices.md) are for, each with its MIDI map: **Line 6 HX Stomp > FS4**, **Eventide H90 > Perform 3**, **Strymon TimeLine > Looper record**. The pick fills the type, the number, the values and the toggle as that device wants them; the channel stays as it was, or on an empty slot becomes the channel the device is already on in this configuration. For the FM3, the H90 and the RC-600, which come with no CC assigned, the numbers are the ones their templates use and have to be assigned on the device the same way.

Below them, **More devices, from OpenMIDI** holds 589 more, by maker: amps, pedals, synths and modelers from [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi), the MIDI maps Morningstar's users write down, **Fender > Tone Master Pro > Looper PLAY/STOP**, **Boss > Katana > FX1 SW Toggle**. They are as their contributors wrote them and have not been checked here, so check a number against the device's manual when it does not do what its name says. A CC whose values run from 0 up is picked as a toggle between the two ends, and one whose values are all 64 or more, or one value, as a press that sends the top one. A community device picked once joins the devices above it, so the next command for it is one menu away. The devices that have a template are left out of it: theirs are the checked maps.

A CC or a Program Change already written also shows the device's name for it, in green: **HX Stomp: Snapshot 2**. The device on a channel is the one picked there, or else the one with a template whose map holds most of the CCs the configuration sends on that channel, at least three of them and four in five; a configuration made from a template is named from the start. A community device is never guessed, as hundreds of maps would match almost anything: pick it once on that channel. The names follow the number and value as they are typed.

<img src="../../images/gui_button_config.png" width="500">

## Banks

Each bank's 4 character name and 8 character info line, and where the expression pedals send while it is selected. See [Bank_Naming](04-banks.md#bank_naming) and [BankExpression_Settings](08-expression.md#bankexpression_settings).

For each pedal:

- a CC and a channel, each `Default` to keep the pedal's own, `Off` for the CC to silence the pedal in that bank, `Speed` for it to set the [speed of the LFOs and sequences](08-expression.md#speed-of-the-lfos-and-sequences), `Tempo` for it to set [the tempo](08-expression.md#the-tempo-under-your-foot), or `Wheel` or `Arrows` for it to [scroll on the computer](08-expression.md#scrolling-on-the-computer);
- the lowest and highest value it sends there, in BPM on Tempo, left empty to keep the pedal's own range.

### Moving a bank

The arrows at the start of each row move a bank one place up or down. **Move bank … to place …** takes a bank anywhere in one go: moving bank 12 to place 3 puts it at 3 and shifts banks 3 to 11 one place down, as dragging a row in a list would.

Everything the bank owns goes with it: its name, its buttons with all three command lists, its Bank Enter and leave commands and its expression pedal settings. And everything that names a bank by number is renumbered to follow it, so the configuration behaves exactly as before:

- `Bank` commands in `GoTo` and `Page` modes (`Up`, `Down` and `Back` are relative and stay as they are);
- `If` commands testing `Bank is` or `Bank is not`;
- `Macro` commands, which name the bank of the list they run, and `Button` commands naming a bank;
- the same commands in the [power on list](04-banks.md#at-power-on);
- the [setlist](04-banks.md#setlist), the [global buttons bank](05-buttons.md#global-buttons), the [banks with no clock](07-tempo.md#where-the-clock-goes) and the [combinations](05-buttons.md#two-switches-together).

A host that changes banks by number, with **Change bank from MIDI** (`Bank_Change_Mode`) in the Global tab, is outside the configuration: if it names a bank you moved, change it there too.

## Bank Enter

The commands each bank sends when you switch to it, and, below a `Leave` command, when you leave it. See [BankEnter_Settings](04-banks.md#bankenter_settings).

## Bank Switch

The command lists of the Bank Down and Bank Up switches, one per switch and press length, a **Label** for each switch on its short press, shown on the screen with `MIDI only`, and **Momentary when held** there too. They only go out when **Bank switches** (`Bank_Switch_Mode`) in the Global tab says so. See [BankSwitch_Settings](04-banks.md#bankswitch_settings).

<img src="../../images/gui_bank_switch.png" width="500">

## Combos

Two switches pressed together, one combination a row: the two switches, the bank it counts in or all banks, and the list it runs, named by bank, button and short, long or double press. How long a switch waits for the other one is **Two switches together within** in the Global tab. See [Combo_Settings](05-buttons.md#combo_settings).

## MIDI Map

What arrives over USB translated for the device on the DIN output, an entry in two lines: **When**, the type, channel, number and values it matches, and **Becomes**, the message it sends instead or the button's list it runs. The fields of the second line follow its type. **Add an entry** and **Remove** add and take them away, up to 32. See [Translating what comes in](11-devices.md#translating-what-comes-in).

## Presets

A name for each program 0–127, up to 8 characters, in four columns. A label, a bank name or an info line with `$N` shows the name in place of the number. See [Preset names](09-the-display.md#preset-names).

## Setlist

The order Bank Up / Down follow when **Follow the setlist** (`Setlist_Mode`) is on: one drop-down per position, listing every bank by number and name. The list ends at the first empty row. While **Follow the setlist** is off, a line says so. **Setlist 1** to **Setlist 4** above choose which of the four you edit, and **Name** names it. **Import setlist…** reads one exported from BandHelper, OnSong, AbleSet or a text file; see [Importing a setlist](04-banks.md#importing-a-setlist). **Song MIDI…** writes what BandHelper or OnSong should send as each song loads; see [The song's MIDI](04-banks.md#the-songs-midi-for-bandhelper-and-onsong). See [Setlist](04-banks.md#setlist).

## Expression

Everything about the two expression pedals, per pedal: end points, response curve, invert, channel, the toe and heel switches, the output range and auto-engage. See [Expression pedals](08-expression.md).

- **Output**, what it sends: a CC, Pitch Bend or a 14-bit CC, the [speed of the LFOs and sequences](08-expression.md#speed-of-the-lfos-and-sequences), `Wheel` or `Arrows` to [scroll on the computer](08-expression.md#scrolling-on-the-computer), `Switches` for [a box of switches](08-expression.md#a-box-of-switches-on-the-jack), `Zones` for [a stepped pedal](08-expression.md#zones-a-stepped-pedal), or a [SysEx string](08-expression.md#a-sysex-parameter). The last two rows of the pedal set the box's three switches and the zones' buttons.
- **Send on entering a bank**; see [Sending the position on entering a bank](08-expression.md#sending-the-position-on-entering-a-bank).
- How it takes over a CC left at another value, `Jump`, `CatchUp` or `Scaled`; see [Picking up a CC without a jump](08-expression.md#picking-up-a-cc-without-a-jump).
- Its value on the display while it moves, `Off`, `Number`, `Bar` or `Bar+Label`; see [Its value on the display](08-expression.md#its-value-on-the-display).

**Connect live view** shows the pedal position and the CC being sent, read from the pedal in real time.

To calibrate a pedal:

1. Press **Calibrate**.
2. Sweep the pedal slowly from heel to toe and back, a couple of times.
3. Press **Done**.

The end points are filled in with a small margin, so 0 and 127 are always reached. A graph draws the sweep as you go, and **Done** warns about a cable, a polarity switch or a pot that is not right, and says what to change: see [Connecting and calibrating](08-expression.md#connecting-and-calibrating).

## SysEx

The sixteen stored SysEx messages, with the byte count, or a warning when a line cannot be read, as you type. See [SysEx_Strings](06-commands.md#sysex_strings).

## Global

The settings of the whole pedal, in groups: Configuration, Presses, LEDs, Banks, USB MIDI and Power. Each setting has a plain name, a short hint and, in small print, its label in the CSV, which is the name the [reference](12-configuration-file.md#global_settings) uses. Settings with a few choices are drop-downs or check boxes, and numbers are held to their valid range. Under Power, the **Power on list** holds the commands sent once when the pedal starts; see [At power on](04-banks.md#at-power-on).

## Virtual Pedal

The pedal as it is right now, to try a configuration without standing on it.

- It is laid out like the pedal: five switches a row, with Bank Up and Bank Down at the right.
- Each LED shows at its real brightness, blinking and dimmed ones included.
- Between the rows is the pedal's screen, mirrored pixel for pixel, so overlays and inverted toggle cells show exactly as on the pedal.

Click **Connect**, then click a switch to tap it, hold the mouse button for a long press, or click twice quickly for a double press. The press goes through exactly the same path as a foot, so long and double presses, the bank switches and everything they send behave as on the pedal. A switch held here lets go by itself after 10 seconds. Under the pedal are the eight values that `Value` commands keep.

It shares the Expression tab's connection.

*Needs firmware 0.27 or later.*

<img src="../../images/gui_virtual_pedal.png" width="500">

### The hardware self-test

A footswitch wears out slowly: after a year or two of stomping one starts to fire twice from a single press now and then, and on stage that is a delay switched on and straight off again. **Start the self-test**, under the pedal, finds it at home. While it runs the switches only count their presses: nothing is sent and no toggle changes, so the rig can stay plugged in.

- Press each of the ten switches a few times, as you would on stage. Its count shows as you go.
- Watch the LEDs: they light one after the other, then all together, and round again. One that stays dark is a dead LED.
- Sweep each expression pedal slowly from heel to toe and back, stopping here and there.

**Stop and check** says what it found: a switch that bounced, pressed again within 50 ms of being let go, which a sound switch never does; one that was down the whole time; an expression pedal whose reading jumped and came straight back, a scratchy pot or a loose cable; and the switches not pressed. A bounce or two in a few dozen presses is worth watching; one in every few presses means the switch wants replacing. The web configurator has the same test in its Live pedal tab, and `Self_Test.py` on the command line.

The pedal goes back to normal by itself three seconds after the configurator stops asking, so a cable pulled out in the middle leaves nothing behind. The expression pedals still send while they are swept, as they do when calibrating.

*Needs firmware 1.40 or later.*

## Monitor

Every MIDI message arriving at the computer, as it arrives: what the pedal sends, and what any other input brings, a USB device, a DAW's virtual port. For working out what a device actually sends, and for seeing at a glance that a button sends what you meant. An input plugged in while it listens, or the pedal back from a restart, is heard too, with no need to press **Start** again.

Press **Start** and each message gets a row:

- the time since Start, and since the row above, in seconds to the millisecond, so a `Wait`, a `Ramp` or the step of an `LFO` can be timed;
- the port it came in on and its channel;
- a plain reading, such as `CC 7 Volume = 100`, `Note On 60 (C4) velocity 90`, `MMC Play` or `Kemper`;
- its raw bytes in hex.

The check boxes show or hide each kind of message: notes, CC, PC, Pitch Bend and pressure, SysEx, system messages (Start, Stop, Song Select…), clock, and the pedal's replies to the configurator itself. Clock, 24 a beat, and those replies, many a second while the Virtual Pedal is connected, start hidden. **Channel** and **Port** narrow it further. The filters work on what has already arrived too, over the last 2000 messages, so a message missed behind a filter is not lost. The clock and the pedal's replies are counted apart, 2000 of each, so they do not push the others out.

The list follows new messages while it is scrolled to the bottom; scroll up and it stays where you are. **Clear** empties it and starts the time again, and **Stop** closes the inputs.

It sees what reaches the computer: what the computer sends the pedal does not come back to it.

<img src="../../images/gui_monitor.png" width="500">

---

[← Getting started](02-getting-started.md) · [Contents](README.md) · [Banks →](04-banks.md)
