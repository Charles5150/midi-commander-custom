# Command line tools

**English** · [Español](../es/13-command-line-tools.md)

Everything the configurator does can also be done from a terminal, which is handy for scripts, backups and a quick flash before a gig. Run the tools from the repository root, with the pedal connected over USB in normal mode, not DFU mode. The examples use the environment the [launcher](02-getting-started.md#2-install-the-python-tools) makes, `.venv/bin/python`; on Windows write `.venv\Scripts\python` and `python\CSV_to_Flash.py`.

The tools find the pedal by its USB MIDI name, `MIDI Commander Custom`, and check its firmware version before doing anything. With [three USB ports](11-devices.md#three-usb-ports) they use the third, `Config`, and never the DIN one.

## Choosing a configuration slot

`CSV_to_Flash.py`, `Flash_to_CSV.py` and `Diff_Config.py` act on one of the pedal's four [configuration slots](04-banks.md#four-configurations):

- `--slot 1` to `--slot 4` chooses the slot;
- left out, they use the slot the pedal is running.

Reading an empty slot is reported rather than producing a CSV. Firmware older than 0.24 has a single configuration, and the tools refuse any slot but 1 on it.

## CSV_to_Flash: send a configuration to the pedal

```bash
.venv/bin/python python/CSV_to_Flash.py my-config.csv
.venv/bin/python python/CSV_to_Flash.py --slot 2 my-config.csv
```

It checks the CSV, says how big the configuration is and asks `Continue? (y/N)` before writing anything; `--yes` or `-y` skips the question. If the pedal runs a firmware too old for something in it, it lists what and where, with the firmware each needs, and asks `Write it anyway? (y/N)`; with `--yes` it says so and writes. Then it writes the slot and restarts the pedal. It ends with 0 when the slot is written, 1 when the question is answered no, no pedal is found or the slot cannot be chosen, 2 when the CSV has a mistake, 3 when the pedal stops answering before anything is written, and 4 when a write fails or the pedal goes away in the middle of it, leaving the slot incomplete: write it again.

## Flash_to_CSV: read a configuration back

```bash
.venv/bin/python python/Flash_to_CSV.py current-config.csv
.venv/bin/python python/Flash_to_CSV.py --slot 3 slot3.csv
```

It writes what the pedal holds into a CSV you can open in the configurator, including any change made with the [on-pedal editor](10-editing-on-the-pedal.md). If the file cannot be written, it says why and ends with 2, as `Backup_Slots.py backup` does.

## Diff_Config: what changes

```bash
.venv/bin/python python/Diff_Config.py my-config.csv
.venv/bin/python python/Diff_Config.py --slot 2 my-config.csv
.venv/bin/python python/Diff_Config.py old.csv new.csv
```

Given one CSV, it reads the slot from the pedal and says what writing the CSV there would change; given two, what changes from the first to the second. Nothing is written. With `--keep FOLDER` it also keeps the slot as read in that folder, as a dated CSV, the last five of each slot, as the configurator does before each write so it can be [undone](03-the-configurator.md#the-header-and-the-menu-bar). One line per change, in plain words, then how many:

```text
Slot 1 holds "DEMO ALL". Writing my-config.csv to it changes:
Global: Don't resend the same PC: on -> off
Bank 1 LOOP, button 4, long press: A CC: CC#: 5 -> 21, Toggle: off -> on
Bank 5 MEDI, button 2: B: CC Ch 2, CC# 7, On 127 added
3 changes
```

It catches the wrong slot or an old file before a gig, and shows what a configuration someone sent you does differently from yours. Both sides are packed as the pedal holds them first, so only what reaches the pedal counts: not the order of the CSV's columns, its comments, or a field the command does not use. A command that moves to another letter shows as changed in both. Reading the slot takes about 7 seconds. It ends with 0 when nothing changes, 1 when something does, 2 when a CSV has a mistake and 3 when the pedal could not be read, as `diff` does. Both configurators show the same list before they write: see [Write to pedal](03-the-configurator.md#the-header-and-the-menu-bar) and [Write to pedal](14-in-the-browser.md#saving-and-writing).

## Cheat_Sheet: a page to print

```bash
.venv/bin/python python/Cheat_Sheet.py my-config.csv
.venv/bin/python python/Cheat_Sheet.py my-config.csv --open
.venv/bin/python python/Cheat_Sheet.py my-config.csv -o sheet.html --device 2="Tone Master Pro"
```

Writes the configuration as a page to print, `my-config.html` beside the CSV unless `-o` names another: the four-character labels say little to the band or the tech. One block per bank in use, its switches laid out as on the pedal, 1–4 above and A–D below, each with its label, its long press label, and what its short, long and double presses send in words; a command a known device answers to goes by the device's own name, as `HX Stomp: Snapshot 1`. A [global button](05-buttons.md#global-buttons) shows what it takes from the bank set aside, marked `global, from bank 30`. Below a bank, what entering it sends and where its pedals point. Before the banks, the setlist in its order with each song's tempo, from a **Tap Set** in its bank's enter list, the expression pedals, the power on list, the bank switches and the combinations. `--open` opens it in the browser, whose **Print** makes paper or a PDF of it. The device on a channel is found from the commands, as the configurators do; `--device CHANNEL=NAME` names one they cannot find, any name in their **Device** menu, and can be given more than once. It is packed first, as the pedal holds it, and a configuration with a mistake makes no page and ends with 2. Both configurators make the same page: **Print a Cheat Sheet…** in the [File menu](03-the-configurator.md#the-header-and-the-menu-bar) and **Print a cheat sheet** [in the browser](14-in-the-browser.md#saving-and-writing).

The banks' notes of the browser's [Stage view](14-in-the-browser.md), key, capo, cues or lyrics, are printed too when **Bank notes**, at the top of the page, is ticked: under each bank's name, with their line breaks, and a bank with nothing but a note as well. The box is there when the configuration has a note, and starts unticked, as long lyrics add pages. `--notes` ticks it from the start.

With a [`Global_Channel`](06-commands.md#one-channel-or-several) set, everything is shown on it, as it goes out. A command under a `Chan` shows the channels and the output the `Chan` picks, as `CC Ch 1 2 3` or `(DIN only)`.

## Song: a bank as a file

```bash
.venv/bin/python python/Song.py save my-config.csv 12
.venv/bin/python python/Song.py load other-config.csv S01_song_1.song.csv 5 -o other-with-song.csv
```

**save** writes bank 12 as a [song file](04-banks.md#songs-a-bank-in-a-file-of-its-own), named after the bank unless `-o` names another, with the lists it runs in other banks, its SysEx strings and the names of its programs. **load** puts the song into bank 5 of the configuration and writes the result to the file `-o` names, leaving the configuration given as it was; then it lists what moved or needs a look, as the configurators do before loading. A song that does not fit says why and ends with 2, writing nothing.

## Rig: a configuration for your devices

```bash
.venv/bin/python python/Rig.py HX_Stomp:1 TimeLine:2 BigSky:3 -o my-rig.csv
.venv/bin/python python/Rig.py --list
```

Makes a configuration for the devices on your board, as **Start from Your Rig…** in the desktop configurator and **Start from your rig…** in the browser do: each device as its template is named and the MIDI channel it is set to, the main one first, up to four; see [Your rig](11-devices.md#your-rig-several-devices-at-once). The others change preset with the main one unless `--no-follow` is given. Then it lists what to set on each device. `--list` gives the template names. A device or channel with a mistake, two devices on one channel, or a rig with no bank left ends with 2, writing nothing.

## MainStage_Names: a concert's patch names

```bash
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"My Concert.concert" --csv my-config.csv
```

Puts the names of a MainStage concert's patches into the configuration's [preset names](09-the-display.md#preset-names), each under its Program Change number, so `$N` shows the patch; without `--csv` it only lists them. `-o` writes another file, `--replace` drops the names of other programs. See [Apple MainStage](11-devices.md#apple-mainstage). A folder that is not a concert ends with 2.

## Setlist_Import: a setlist from another app

```bash
.venv/bin/python python/Setlist_Import.py friday.csv --csv my-config.csv --list 2
```

Puts a setlist exported from BandHelper, OnSong, AbleSet or a spreadsheet, or a text file with a song a line, into setlist `--list` (1 when not given) of the configuration, as **Import setlist…** does in the configurators: each song in the bank carrying its name, or in a free bank named after it, and its tempo as the bank's; see [Importing a setlist](04-banks.md#importing-a-setlist). Without `--csv` it only lists the songs read. `-o` writes another file, `--name` names the setlist (the file's name otherwise), `--no-new-banks` leaves out the songs no bank carries, and `--no-tempo` leaves the banks' tempo alone. A file with no songs ends with 2.

## Song_MIDI: for BandHelper and OnSong

```bash
.venv/bin/python python/Song_MIDI.py friday.csv --csv my-config.csv -o friday-midi.txt
```

Writes what BandHelper or OnSong should send as each song loads, in hex, as **Song MIDI…** does in the configurators: the change to the song's bank, by the configuration's **Change bank from MIDI**, with its title behind it (firmware 1.64), or only the title of a song no bank carries; see [The song's MIDI for BandHelper and OnSong](04-banks.md#the-songs-midi-for-bandhelper-and-onsong). Without a setlist file it takes the songs of setlist `--list` (1 when not given); without `--csv` only titles. It prints the messages, or writes them to `-o`, and says on the error output what it could not place. The configuration is only read. Nothing to read ends with 2.

## import_openmidi: the community devices

```bash
git clone --depth 1 https://github.com/Morningstar-Engineering/openmidi
.venv/bin/python python/import_openmidi.py openmidi
```

Rebuilds `python/lib/openmidi.json`, the devices under **More devices** in the configurators, from a clone of [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi). The devices `devices.json` already has are left out.

## Backups

`Backup_Slots.py` copies all four slots to a folder in one go, and puts them back.

```bash
.venv/bin/python python/Backup_Slots.py backup my-backup
.venv/bin/python python/Backup_Slots.py restore my-backup
```

**backup** reads every slot that holds a configuration into the folder:

- `slot1.csv` to `slot4.csv`, each an ordinary configuration that can be opened in the configurator or flashed on its own;
- `backup.txt`, with the date, the firmware and the name in each slot.

With no folder given, it makes one named after the date and time. In a folder that already holds a backup, the files of the slots saved are replaced, and that of a slot that is empty now is renamed, `slot3-earlier.csv`, so restoring does not write it.

**restore** puts a backup folder back:

1. It checks every file before touching the pedal.
2. It lists the slots it will overwrite and asks first; `--yes` or `-y` skips the question.
3. It writes each file to its slot, and restarts the pedal once at the end.

Slots with no file in the folder are left as they are. A restored backup gives the same bytes it was read from, except that settings a configuration from older firmware never had are written with the value the pedal was already using for them.

## Send_Text: write on the display

```bash
.venv/bin/python python/Send_Text.py "Sweet Child"
.venv/bin/python python/Send_Text.py --banner "The Band  612 345 678"
.venv/bin/python python/Send_Text.py --button A DLY
```

Puts a text on the pedal's top line, or prints the SysEx bytes for a host to send with `--hex`; with `--banner` it reads, stores or clears the banner's own text, and with `--button` it writes a button's label (firmware 1.34). See [Text from the computer](09-the-display.md#text-from-the-computer), [Button labels](09-the-display.md#button-labels) and [The banner's own text](09-the-display.md#the-banners-own-text).

## Link_Clock: in time with an Ableton Link session

```bash
.venv/bin/pip install aalink                   # once: Ableton Link for Python
.venv/bin/python python/Link_Clock.py
.venv/bin/python python/Link_Clock.py --quantum 3 --stats 10
```

Joins the Ableton Link session on the network and sends the pedal MIDI clock at the session's tempo, 24 clocks a beat, until Ctrl+C. Turn on `Clock_Follow` on the pedal; see [From an Ableton Link session](07-tempo.md#from-an-ableton-link-session).

- **Bars.** The first clock goes out on a sixteenth, after a Song Position that puts the pedal's bar where the session's is: `--quantum`, 4 by default, is the bar's length, and should be the session's.
- **Play and stop.** With Start Stop Sync on in the apps, the session's play sends a Start on its next bar, where Link apps start, and its stop sends a Stop at once, even when the timeline jumps with it, as when another app joins; joining a session that is playing sends a Continue. `--no-transport` sends the clock alone. On the way out a playing pedal gets a Stop.
- **Where to.** The pedal's own port by default; `--port` takes part of another output's name, from `--list`, such as a virtual port for a DAW.
- **How steady.** `--stats 10` says every 10 seconds how far the clocks went out from where the tempo puts them. On a Mac it was about 0.5 to 1 ms on average, now and then 2 to 4 ms; the pedal measures the tempo over two beats, so that does not move it.

`aalink` is GPL-3.0, so it is not among the tools' requirements: install it apart, as above. Without it `Link_Clock` says how.

## OBS_Bridge: OBS Studio from the pedal

```bash
.venv/bin/python python/OBS_Bridge.py --password <OBS's password>
.venv/bin/python python/OBS_Bridge.py --scenes "Camera,Screen,Be right back" --mic "Mic"
```

Connects to OBS Studio's WebSocket server and to the pedal, with the [OBS template](11-devices.md#obs-studio-scenes-recording-and-streaming) on it, until Ctrl+C: the buttons pick scenes, record, stream and mute, and OBS's changes light them and put the scene's name on the display.

- **Password.** `--password`, or `OBS_WEBSOCKET_PASSWORD` in the environment, as OBS's Tools > WebSocket Server Settings > Show Connect Info gives it. None when authentication is off. A wrong one stops the bridge and says so.
- **Scenes.** The buttons pick the first eight scenes of OBS's Scenes dock, top first; `--scenes` names them instead, separated by commas, in the order of buttons 1–4 and then 1–4 of the next bank. A button with no scene relights the program scene's.
- **Inputs.** MIC mutes `Mic/Aux` and DESK `Desktop Audio`, OBS's own names for them; `--mic` and `--desktop` name others, as the Audio Mixer lists them.
- **Where.** `--host` and `--port` (4455 by default) reach OBS on another computer; the pedal is plugged into the one the bridge runs on. `--place` puts the scene's name elsewhere on the display (`info` by default, right of the bank's name), and `--channel` follows a template moved to another channel. `--midi` takes part of another port's name, from `--list`.
- **When OBS goes.** If OBS is not open, or closes, the display says *no OBS*, the LEDs go dark, and the bridge tries again every three seconds.

## AbleSet_Bridge: AbleSet from the pedal

```bash
.venv/bin/python python/AbleSet_Bridge.py
.venv/bin/python python/AbleSet_Bridge.py --host 192.168.1.20
```

Talks OSC to AbleSet and MIDI to the pedal, with the [AbleSet template](11-devices.md#ableset) on it, until Ctrl+C: the buttons go to songs and sections, play, stop, loop and Go, and AbleSet's state lights PLAY, LOOP and the song playing and puts the song's and section's names on the display.

- **Where.** `--host` reaches AbleSet on another computer, and `--port` another OSC port than AbleSet's 39051; the pedal is plugged into the one the bridge runs on. AbleSet sends its state to port 39061 of that computer; `--listen` picks another when that one is taken.
- **The display.** `--place` puts the song and section elsewhere (`small` by default, the whole top line in small letters), and `--channel` follows a template moved to another channel. `--midi` takes part of another port's name, from `--list`.
- **When AbleSet goes.** If AbleSet is not open, or stops answering for five seconds, the display says *no AbleSet*, the LEDs go dark, and the bridge asks again every five seconds. The buttons' commands still go out meanwhile.

## Fractal_Bridge: a Fractal from the pedal

```bash
.venv/bin/python python/Fractal_Bridge.py
.venv/bin/python python/Fractal_Bridge.py --effects "Drive 1,Drive 2,Delay 1,Reverb 1"
.venv/bin/python python/Fractal_Bridge.py --simulate
```

Talks to an Axe-Fx III, FM3, FM9 or AM4 and to the pedal, both on the computer over USB, with the [bridge's template](11-devices.md#two-way-with-a-fractal) on the pedal, until Ctrl+C: the scenes and the preset's effects by name on the buttons and lit as they are, the preset and the scene on the display, the looper, the tuner and tap.

- **Effects.** The FX banks switch the effects each preset has, drives and wah first, the amp and cab last. `--effects` fixes them, up to sixteen, by the names the Fractal gives them or their labels, `Drive 1` or `DRV1`, in the order of the buttons; one the preset does not have leaves its button at `-`.
- **The tuner.** The tuner button works over USB, but the unit only sends the note on its MIDI Out jack, with **Send Realtime SysEx** on in its settings. With that jack going into a MIDI interface, `--tuner` takes part of the interface's port name, and the display shows the note and the cents, `E -12`, while the tuner is on.
- **Ports and channels.** The Fractal's port is found by its name; `--device` takes part of another, from `--list`. `--device-channel` is the unit's MIDI channel, 1 by default, which the preset buttons use, `--channel` follows a template moved to another channel than 16, and `--midi` and `--place` are as in [OBS_Bridge](#obs_bridge-obs-studio-from-the-pedal), with the names on the whole top line, `small`, by default.
- **When the Fractal goes.** After three seconds without an answer the LEDs go dark, the display says *no Fractal*, and the bridge looks for it again every three seconds.

## Kemper_Sim: a Kemper to try Kemper_Mode without one

```bash
.venv/bin/python python/Kemper_Sim.py
kemper> rig Brit Crunch DLX
kemper> dly
```

It answers the pedal as a Kemper Profiler would, over the same USB link a Player uses. At its prompt:

| Command | What it does |
|---|---|
| `rig <name>` | names the rig the pedal shows |
| `a`, `b`, `c`, `d` | switches Stomp A, B, C or D on or off |
| `x`, `mod`, `dly`, `rev` | the same for the other modules |
| `tuner` | switches the tuner on or off |
| `tune <note> [offset]` | the tuner hears a note, `E` or a note number, in tune or off by the offset |
| `sweep <note>` | the tuner hears the note come up from flat into tune |
| `show` | what the amp is supposed to be doing |
| `quit` | ends it |

See [Two way with a Kemper](11-devices.md#two-way-with-a-kemper).

## GT1000_Sim: a GT-1000 to try GT1000_Mode without one

```bash
.venv/bin/python python/GT1000_Sim.py
gt1000> patch 12 Lead Boost
gt1000> fx DELAY 1
```

It answers the pedal as a Boss GT-1000 would, in Roland's RQ1 and DT1 messages. It starts on a patch whose ASSIGNs 1–4 switch OD/DS 1, DELAY 1, REVERB and CHORUS with CC 80–83, and a CC from the pedal switches the effect as the unit would. At its prompt:

| Command | What it does |
|---|---|
| `patch <n> [name]` | goes to patch n, naming it |
| `assign <n> <effect> <cc>` | ASSIGN n (1–16) switches that effect when that CC comes in |
| `fx <effect>` | switches an effect on or off, as its switch on the unit would |
| `show` | what the unit is supposed to be doing |
| `quit` | ends it |

See [Two way with a GT-1000](11-devices.md#two-way-with-a-gt-1000).

## Update_Firmware: update the firmware

```bash
.venv/bin/python python/Update_Firmware.py midi-commander-custom-<version>.dfu
```

`--newest` in place of the file downloads the latest release's `.dfu` from GitHub. Checks the `.dfu` file, asks before flashing (`--yes` skips the question), puts the pedal in DFU mode, flashes it and starts it again, with nothing held on firmware 0.58 or later. See [Updating the firmware later](02-getting-started.md#updating-the-firmware-later).

## Stress_Test, Latency_Test and Endurance_Test: check the pedal

```bash
.venv/bin/python python/Stress_Test.py      # work the pedal hard for a minute and check it is still sound
.venv/bin/python python/Latency_Test.py     # how long a press takes to leave as MIDI, quiet and under load
.venv/bin/python python/Endurance_Test.py   # an hour at a gig's pace, checking nothing drifts
```

All three need the demo configuration, `python/demo-all-features.csv`, on the pedal, and no foot. Run `Endurance_Test.py` the day before a gig, after updating the firmware: it plays for an hour (`--minutes` for longer), a line every two minutes or so, and says at the end whether any round went wrong and how much of its stack the pedal has never had to use. They are described in [CONTRIBUTING](../../../CONTRIBUTING.md#tests).

## Self_Test: the switches, LEDs and expression jacks

```bash
.venv/bin/python python/Self_Test.py              # until Ctrl+C
.venv/bin/python python/Self_Test.py --seconds 60
```

The [hardware self-test](03-the-configurator.md#the-hardware-self-test) of the configurators, in the terminal: press each switch a few times, watch the LEDs light in turn and sweep the expression pedals slowly. Each press prints its switch's count; at the end it says which switch bounced, was stuck down or was not pressed, and whether an expression pedal jumped. Nothing is sent while it runs. Needs firmware 1.40 or later.

## Watching what the pedal sends

Any MIDI monitor shows it: MIDI Monitor on macOS, MIDI-OX on Windows, or `aseqdump -p 'MIDI Commander Custom'` on Linux.

<details><summary>Under the hood</summary>

The tools exchange the configuration as SysEx messages under manufacturer ID `0x7D`:

| Command | Number |
|---|---|
| erase | 52 |
| write a 16-byte chunk | 54 |
| read a chunk | 56 |
| version | 58 |
| reset | 60 |
| pedal readings | 62 |
| select a slot | 64 |
| press a switch | 66 |
| the pedal's state | 68 |
| the pedal's screen | 70 |
| put text on the display | 72 |
| restart in DFU mode, with the check bytes `44 46` | 74 |
| the banner's own text | 76 |
| the latency of the last presses | 78 |
| hold an expression pedal at a position | 80 |
| write a button's label | 82 |
| the hardware self-test: keep it going, with the LEDs to light, or end it | 84 |

The numbers are decimal: 72 is the `48` of [Text from the computer](09-the-display.md#text-from-the-computer). Each is answered with its number plus one. An erase or a write that the flash could not take is answered with one more byte, `01`, from firmware 0.71 on, and the tools stop and say so; a message of the wrong length is ignored.

The read-back commands need firmware 0.2 or later; the tools tell you if the pedal is older.

</details>

---

[← The configuration file](12-configuration-file.md) · [Contents](README.md) · [In the browser →](14-in-the-browser.md)
