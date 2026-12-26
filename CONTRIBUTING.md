# Contributing

Bug reports, configuration questions and pull requests are welcome. Use the
[issue templates](https://github.com/Charles5150/midi-commander-custom/issues/new/choose)
for bugs and feature requests, and [Discussions](https://github.com/Charles5150/midi-commander-custom/discussions)
for questions.

## Repository layout

| Path | What it is |
|---|---|
| `firmware/` | STM32F103 firmware (HAL, USB MIDI + HID composite device) |
| `firmware/sim/` | The pedal's firmware built for WebAssembly, the web configurator's simulated pedal (see its [README](firmware/sim/README.md)) |
| `python/` | Configuration tools: GUI, `CSV_to_Flash.py`, `Flash_to_CSV.py`, `Backup_Slots.py`, `Update_Firmware.py`, `Diff_Config.py`, `Cheat_Sheet.py`, `Song.py`, `Rig.py`, the Kemper and GT-1000 simulators, the stress, endurance and latency tests, and packers and `slotIO.py` (reading and writing a slot) under `lib/` |
| `python/templates/` | The device templates, each written by its `python/make_*_template.py`, and `index.json`, the list the web configurator offers |
| `python/tests/` | Tests for the Python tools and the manual |
| `web/` | The web configurator, a static page, and its tests in `web/tests/` |
| `docs/manual/` | The user manual, `en/` and `es/` with the same chapters, and the pictures both share |
| `artifacts/` | Built firmware images, not tracked. Released ones are attached to GitHub releases |
| `tools/` | `bin_to_dfuse.py`, which packages the DFU image, `pack_fonts.py` for the display's fonts and `gui_screenshots.py` and `web_screenshots.mjs` for the manual's screenshots |
| `scripts/` | PlatformIO build hooks: `post_build_dfuse.py` packages the image, `dfu_upload.py` flashes it |

## Building the firmware

Install [PlatformIO](https://platformio.org/) (`pip install platformio` or the
VS Code extension), then:

```bash
platformio run -e midi_dfu      # DFU image, also writes artifacts/dfu/platformio-latest.dfu
platformio run -e midi_debug    # ST-Link image at 0x08000000, erases the DFU bootloader
```

The first build downloads the ARM toolchain. CI builds both environments on
every push and pull request.

The firmware has 76 KB of flash, 0x08003000 to 0x08016000, where the double
press areas and the configuration slots begin (see the DFU linker script), so
`.pio/build/midi_dfu/firmware.bin` must stay under 77,824 bytes. The
percentage PlatformIO prints counts the whole chip: look at the file. The
build links with `-flto`, which took the image from 77,700 bytes to 73,712
with the same code, and any flag that changes what the compiler generates
is worth a run of the stress and latency tests below.

`midi_dfu` also packages the binary as a DfuSe container through `scripts/post_build_dfuse.py` and `tools/bin_to_dfuse.py`, writing `artifacts/dfu/platformio-<timestamp>.dfu` and a stable `artifacts/dfu/platformio-latest.dfu`. Flash it as in [Getting started](docs/manual/en/02-getting-started.md#1-flash-the-firmware), or let PlatformIO do it:

```bash
platformio run -e midi_dfu -t upload
```

With the Python environment in `.venv` the upload goes through `Update_Firmware.py`, so a pedal on 0.58 or later needs nothing held and starts the new build by itself. Without it, `dfu-util` is run on its own and the pedal has to be in DFU mode already.

The raw binary can also be flashed directly: `dfu-util --alt 0 -s 0x08003000 --download .pio/build/midi_dfu/firmware.bin`.

Hardware notes (MCU, pinout, I²C addresses) are in `HardwareNotes.txt`. A dump of MeloAudio's original firmware and EEPROM used to be kept in `backup/`. It is MeloAudio's work, not under this project's licence, so it is no longer in the tree; git history still has it, at [0e618bb](https://github.com/Charles5150/midi-commander-custom/tree/0e618bb2de251e9625e15a399e0fd3c1e04c41a9/backup).

## Flashing

With firmware 0.58 or later already on the pedal, nothing has to be held:

```bash
platformio run -e midi_dfu -t upload     # builds, asks the pedal for DFU mode, flashes, restarts it
.venv/bin/python python/Update_Firmware.py artifacts/dfu/platformio-latest.dfu   # the same, without building
```

`firmware/Core/Src/dfu_entry.c` explains how. Keep its `APP_START` and the DFU
linker script's origin the same; a test checks it. Never write below
0x08003000: without an ST-Link, losing the bootloader is the one way to brick
the pedal.

On older firmware, or by hand:

1. Power the pedal on while holding **Bank Down** and **D**. The display stays
   dark and LED 3 lights up: this is the stock DFU bootloader.
2. `dfu-util -d 0483:df11 --alt 0 --download artifacts/dfu/platformio-latest.dfu`
3. Power cycle. The version shows on the display at boot.

The configuration lives in separate flash pages, so flashing firmware does not
touch it. When a release changes the configuration format the changelog says so;
re-flash the configuration with the updated tools in that case.

## Python tools

`./start-configurator.sh --check` (or a launcher) sets up `.venv` as a user's
machine does; by hand:

```bash
python3 -m venv .venv
.venv/bin/pip install -r python/requirements.txt
.venv/bin/python python/gui_configurator.py            # GUI
.venv/bin/python python/CSV_to_Flash.py config.csv     # flash a configuration
.venv/bin/python python/Flash_to_CSV.py dump.csv       # read it back
.venv/bin/python python/Backup_Slots.py backup my-backup  # every slot at once
.venv/bin/python -m unittest discover -s python/tests  # tests
```

On macOS with Homebrew Python you also need `brew install python-tk@3.12` (the
same version as the Python). On Windows the environment's Python is
`.venv\Scripts\python`. CI checks the launchers on Windows, macOS and Ubuntu.

## Tests

The Python tools have tests: round trips through the configuration packers, the errors a hand-written CSV gets, the display text, MIDI learn, the monitor and the web configurator's bridge, checks that the numbers the tools and the firmware share still agree, and that the manual's links resolve and its English and Spanish pages match:

```bash
.venv/bin/python -m unittest discover -s python/tests
```

One after another they take several minutes. With `pytest` and `pytest-xdist` installed in `.venv`, `.venv/bin/python -m pytest -n 4 python/tests` shares them out over four processes.

They also check that the demo and the templates are what their scripts write, so after changing `python/make_*.py` run it and commit its CSV. The desktop configurator has a test that opens it, shows every tab and saves each of those CSVs back from its fields, which must pack to the same bytes. It needs a display and opens the window for a minute or two, so it runs only when asked:

```bash
GUI_TEST=1 .venv/bin/python -m unittest python/tests/test_gui.py
```

With `pytest-xdist` installed, `GUI_TEST=1 .venv/bin/python -m pytest -n 4 python/tests/test_gui.py` opens four windows and shares the tests out between them.

The simulated pedal of the web configurator has tests of its own, which run the firmware built to WebAssembly (see [firmware/sim/README.md](firmware/sim/README.md) for what the build needs):

```bash
sh firmware/sim/build.sh
PYTHON=$PWD/.venv/bin/python node --test web/tests/*.test.mjs
```

GitHub Actions builds both firmware images and runs these tests on every push and pull request, side by side, the Python tests and the configurator's each split over two machines, the configurator's on a virtual display, a window per core, and on Windows, macOS and Ubuntu checks that the launcher sets up `.venv` and that, in it, the tools import, `CSV_to_Flash.py` starts and two of the test modules pass. A push that only changes the manual or the notes, `docs/` and `.md` files, runs just the check of the manual's links instead (`docs.yml`). A newer commit on the same branch or pull request cancels the run still going for the one before, so a commit of `main` followed at once by another may show as cancelled; before a release, let the build of the exact commit released finish.

**Before a release**, with the pedal on USB and the demo configuration (`python/demo-all-features.csv`) active, run the stress test as well. It needs nothing else, no foot and no DIN device, and takes about a minute:

```bash
.venv/bin/python python/Stress_Test.py
```

It plays the same sequence of presses and bank changes twice, over SysEx and through `Remote_Mode`: short, long and double presses, two switches together, scenes, a note held while the bank changes. The first time the line is quiet; the second time the pedal also gets MIDI clock, CCs and notes for `LED_Feedback` to look up, messages for the DIN output, texts over SysEx and a stream of state and screen reads, a few hundred messages a second. Both runs must send the same messages in the same order and leave the same banks and toggles, with no note or momentary CC left on and every SysEx answered. Then `LED_Feedback` gets a snapshot of 125 CCs in one go, and 150 bank changes arrive in bursts, some of them spaced to land as the previous screen finishes going out: every bank entered must be left again with its Bank Enter and Leave commands, and the pedal must end on the last bank asked for, with that bank's screen. Changes that arrive before the pedal has handled the one before are merged, the last one winning, as they always have been. The screen is checked in the pedal's buffer, so look at the panel itself when it finishes; the pedal is put back on the bank it started on. Last, the pedal's own MIDI clock, an LFO and a step sequence are started in bank 6 and the presses and bank changes go on for 15 seconds under the same flood, the pedal now sending on its own as well: it must keep answering, and from firmware 0.65 no press may take more than 5 ms from the switch to its first MIDI message. It exits with 1 when a check fails, and `--seed` repeats a run's random parts. Firmware 0.60 or later.

**Before a gig**, or after a change to timing, USB or flash, leave the endurance test running, an hour by default (`--minutes` for more):

```bash
.venv/bin/python python/Endurance_Test.py
```

It goes in rounds of about two minutes under the traffic a computer sends on a gig: a clock at 125 BPM, CCs and notes no button of the demo uses, a text now and then and the pedal's state read every second. Each round plays the stress test's sequence, which must send what it sent in the first round, in the same order, and leave the same banks and toggles; sweeps expression pedal 1 heel to toe and back twice in bank 2 from the computer, the CC going all the way up and down and its toe switch and auto-engage pressing what they pressed the first time; sets 120 BPM on the pedal's own clock and counts it for 10 seconds, within 0.5 %; and rests for a minute (`--rest`) before checking the pedal answers, has not been asleep or restarted and has stack to spare, and that every SysEx was answered. A restart by the watchdog would otherwise go unnoticed, since the pedal comes back as it was: from 1.05 `GET_STATE` ends with whether this start was the watchdog's, the seconds since start and the least stack the pedal has had left, the RAM above its variables being filled with a pattern at start and counted from the bottom (`firmware/Core/Src/health.c`); nothing is allocated at run time, so the stack is the one thing that can run short. Firmware 1.05 or later.

**Latency.** From 0.65 the pedal times its own presses: from the moment it sees a switch change, or a press from the computer arrives, to the moment the first MIDI message of that press is handed to USB, with the processor's cycle counter. SysEx `GET_LATENCY` (78) returns how many presses it timed, the slowest and the last 16, in microseconds. A press that waits on purpose, one with a long or double press list, is not timed, and a bank switch is timed from its release, which is when it acts. `Latency_Test.py` presses a toggle button and Bank Up forty times each over SysEx, first with the line quiet and then under the stress test's load with the pedal's clock, LFO and sequence running, and prints what the pedal measured next to the computer's own round trip for comparison; on a Mac that round trip alone is about 6 ms, in steps of about 5 ms, which is why the computer cannot time the pedal's part itself. On 0.65 a press takes about 0.25 ms and a bank change about 0.4 ms; the slowest are a press that lands while a screen is being drawn, about 2 ms more. Firmware 0.65 or later.

**Moving an expression pedal from the computer.** From 0.70, SysEx `SET_PEDAL` (80) holds pedal 0 or 1 at a position of its calibrated travel, 0 at the heel to 16383 at the toe in two 7-bit bytes, or gives it back to its jack: `F0 7D 50 <pedal> 1 <high> <low> F7` to hold, `F0 7D 50 <pedal> 0 0 0 F7` to let go. The pedal reads it as a real pedal at that position would, through the filter, the curve and the switches, and answers `SET_PEDAL` reply (81) with the pedal and hold. `MidiCommander.set_pedal(pedal, position)` takes a position from 0.0 to 1.0, or None. It lets a test sweep the pedals without a foot.

## Making changes

- Keep the flash layout in `firmware/Core/Inc/flash_midi_settings.h` and
  `python/lib/flashLayout.py` in sync, and add a round-trip test for any new
  field.
- Bump `FIRMWARE_VERSION` in `firmware/Core/Inc/main.h` when the SysEx
  protocol or the configuration format changes, and publish the image as a
  GitHub release.
- The display's fonts are pictures,
  `firmware/Middlewares/stm32-ssd1306-master/ssd1306/fonts/*.txt`. After a
  change run `tools/pack_fonts.py`, which packs them into `ssd1306_fonts.c`;
  a test checks the two agree.
- Describe user-visible changes in `CHANGELOG.md`, and in the user manual,
  `docs/manual/en/` and `docs/manual/es/`, both languages at once.
- After a visible change to the configurator, retake its screenshots in
  `docs/images` on a Mac with `.venv/bin/python tools/gui_screenshots.py`;
  the Virtual Pedal and Monitor ones need the pedal on USB with the demo.
  The web configurator's are retaken with `node tools/web_screenshots.mjs`,
  in headless Chrome on the simulated pedal, no pedal needed.
- A new template goes in `python/templates/index.json` as well, which lists
  them sorted by file name; a test checks it.
- The manual's pictures of the display are drawn from
  `docs/manual/screens/*.txt`. After changing one, run
  `python3 docs/manual/pictures.py`, which writes the English and Spanish
  SVGs in `docs/manual/images/`.
- `python/lib/openmidi.json` is made from a clone of
  [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi):
  `python3 python/import_openmidi.py <clone>`.
- If you can, say in the pull request what you verified on hardware.
