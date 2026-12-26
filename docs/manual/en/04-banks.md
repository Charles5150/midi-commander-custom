# Banks

**English** · [Español](../es/04-banks.md)

The pedal holds 32 banks of eight buttons, numbered 0 to 31. A bank is usually a song, or a patch, or a set of controls you want under your feet together. This chapter covers:

- how you move between banks: Bank Up and Bank Down, a setlist, a preview before you commit, and buttons that jump;
- what a bank does when you get there and when you leave: the commands it sends on entry and on leaving;
- second pages, which double the buttons of a song;
- the four complete configurations one pedal can hold, and how to switch between them.

## Bank names

Each bank has a name the display shows in large capitals, 4 characters (a lowercase letter shows as its capital), and an info line beside it in small ones, 8 characters: `S01` and `song 1`, `FX` and `led mode`. Set them in the configurator's **Banks** tab.

### `Bank_Naming`

One row per bank, `Bank_Number` 0–31: `Bank_Name_Large` (4 characters, big font) and `Bank_Info_Small` (8 characters, small font), either of which can hold [live values](09-the-display.md#live-values). Rows may be missing: a configuration that only defines the first few banks, including one written for the 8 bank firmware, flashes unchanged and leaves the rest empty.

An optional `Notes` column holds a note for the bank, shown in the web configurator's [Stage view](14-in-the-browser.md#stage); the pedal never gets it. A line break in it is written `\n`, a backslash `\\`. Only the web configurator edits it, under **Notes for the Stage view** in its Banks tab; the desktop configurator keeps it but has no field for it.

## Bank Up and Bank Down

The two switches on the right step through the banks. A short press on **Bank Up** or **Bank Down** moves one bank, and acts when you let go. Held past `Long_Press_ms` (500 ms unless set), it jumps several banks at once, as soon as that time is reached; how many is **Long press jumps** in the configurator's **Global** tab, `Bank_Jump_Step` in the CSV, 0 to 31, with a default of 8. Set it to 0 to stay on the current bank or page when held (firmware 1.46). In `Bank+MIDI` and `Page+MIDI` the switch still runs its Long list once at the threshold, including when bank preview is enabled. Both wrap around, from 31 to 0 and from 0 to 31.

What they do can be changed with **Bank switches** in the **Global** tab, `Bank_Switch_Mode`:

| `Bank_Switch_Mode` | What Bank Up / Down do |
|---|---|
| `Bank` | Change bank, and nothing else. The default. |
| `Bank+MIDI` | Change bank, and also send their own commands (see [What the bank switches send](#what-the-bank-switches-send)). |
| `MIDI only` | Send their own commands and never change bank, which turns the pedal into a plain ten switch controller. |
| `Page` | Step through bank numbers or the active setlist as pages. Expression assignments stay active. |
| `Page+MIDI` | Step through the same pages and also run the switch’s short or long command list. |

`Page` and `Page+MIDI` need firmware 1.46; older firmware takes them as `Bank`. Contributed by owmo-dev.

Held together for two seconds, Bank Down and Bank Up open the [editor on the pedal](10-editing-on-the-pedal.md) instead, unless **Lock on-pedal editing** (`Edit_Lock`) in the **Global** tab turns that off; see [Locking the editor](10-editing-on-the-pedal.md#locking-the-editor).

## Setlist

For a gig you rarely want banks 12, 13, 14 in number order: you want tonight's songs, in tonight's order, wherever they live. A setlist makes Bank Up and Bank Down walk that order instead of the bank numbers.

![Bank Up with and without a setlist](../images/setlist-en.svg)

In the configurator, put the banks in order in the **Setlist** tab, one drop-down per position, and tick **Follow the setlist** in the **Global** tab (in the browser, above the list too).

To change the order, each position has four buttons: **↑** and **↓** move its song, **+** makes room for one above it, where you then pick the bank, and **×** takes it out and brings the rest up. In the browser you can also drag a song by its position number, with the mouse or a finger; Escape leaves it where it was. Each move is one step to undo. An empty row between two songs is skipped.

- Bank Up / Down, their long press and relative `Bank` commands follow the list, and wrap round at both ends. A long press jumps `Bank_Jump_Step` entries of the list.
- From a bank that is not in the list, Up enters it at its first entry and Down at its last.
- A bank may appear more than once, for a song played again as the encore: the pedal knows which of its places you are at, and goes on from there. Reached another way, by a `GoTo`, or after switching the pedal off, it counts as its first place. Before firmware 1.68 it always did, so Bank Up never got past the second one.
- A `GoTo` and a bank change from incoming MIDI still go to the exact bank asked for, unless the computer [picks a song by its place](#picking-a-song-from-the-computer).
- The list only counts while **Follow the setlist** is on, so you can keep one stored and switch it off.
- With no computer around, the [editor on the pedal](10-editing-on-the-pedal.md#reordering-the-setlist) moves, adds and takes out songs (firmware 1.23).

### Where you are in it

On stage, the display can tell you where you are in the set. Tick **… and show the place** under **Follow the setlist** and, in a bank of the list, the info line shows the song's place and the name of the next one: `3/12>INTR` is the third song of twelve, and `INTR` comes next. The last song shows `12/12 END`. The bank's name stays where it is, on the left.

- A bank that is not in the list keeps its own info line.
- On a [second page](#second-page), the place is that of the bank the page belongs to.
- A text from the computer in the info line, the bar and beat of a running clock (`Beat_Counter`) and the readouts such as the tempo still show over it.

### Several setlists

The long set for the club, the short one for the festival, the acoustic one: a configuration holds up to four setlists, and you pick tonight's from the floor. In the **Setlist** tab, **Setlist 1** to **Setlist 4** choose the one you edit, and **Name** gives it up to eight characters to show.

The pedal follows setlist 1 until a `Bank` command with the action **Setlist** picks another:

- **Setlist** `1` to `4` follows that one, from its first song: the pedal goes to that song's bank, and the display shows `SETLIST 2` and the name for a moment.
- **Setlist** `Next` goes on to the next setlist that has songs, and from the last back to the first.
- A setlist with no songs is not taken: the info line says `NO SONGS` and the pedal stays where it was.

The pedal remembers the setlist it follows when switched off, whatever `Remember_State` says, as it remembers the configuration, and goes back to setlist 1 when you change to another configuration. The [editor on the pedal](10-editing-on-the-pedal.md#reordering-the-setlist) reorders the one it follows.

In the demo, A and B pressed together go on to the next setlist: the 10 songs of `FULL SET`, or the 4 of `ACOUSTIC`.

*Firmware 1.33 or later.*

### Importing a setlist

The night's running order usually lives in another app already: BandHelper, OnSong, AbleSet, a spreadsheet, an email. **Import setlist…** in the **Setlist** tab, in the desktop configurator and in the browser, reads it into the setlist shown, replacing it; the other three are kept. It reads:

- a CSV, with commas, semicolons or tabs, or Excel's **Unicode Text**, whose header has a `Title`, `Song` or `Name` column, and maybe a `Tempo` or `BPM` one; without such a header, the first column is the song, or the second when the first only counts them, 1, 2, 3;
- an HTML song list, as OnSong exports one: the cells of its Title column;
- a text file, one song a line. A leading number, `1.`, `01 -` or `3)`, and a length or tempo at the end, `4:05` or `120 BPM`, in either order, are taken off; lines saying only `Set 2`, `Encore` or `Break` are skipped. Lines numbered `1 Heroes`, `2 Jump` lose their numbers only when every line counts up from 1, starting again or not after a line such as `Set 2`, so `99 Luftballons` keeps its own.

Each song goes to the bank that carries its name: the bank whose info line, or large name, starts the song's title, comparing letters and digits only, case and accents ignored. `Sweet Ch` or `SWEE` carries *Sweet Child O' Mine*; the longest such name wins. A large name that its info line goes on with, `COME` over `Come Tog`, is that song's alone, so *Come As You Are* does not go there. A song no bank carries takes the first free bank, one with no name and no commands on its buttons or on entering it, and names it: the large name from the initials of a title of three words or more, or else its first four letters, and the info line the title cut to eight characters. When that would read as another song's, it is shortened another way: with *Somebody to Love* in `Somebody`, *Somebody Told Me* gets `SomeTold`, and each is found in its own bank the next time. With its tempo in the file, the song's BPM becomes the tempo the bank sets on entering, a `Tap` `Set`, changing the one there is or taking the first empty command. The setlist takes the file's name when it has none.

Before replacing anything, the configurator says how many songs it found in a bank, which went to new banks, and what did not fit: no free bank left, more than 32 songs, two songs in a bank whose name starts both, or **Follow the setlist** still off. The new banks have names but nothing on their buttons yet; [Load song](#songs-a-bank-in-a-file-of-its-own) fills one from a song file. When none of the songs has a bank and none is free, nothing is imported and the setlist stays as it was. `Setlist_Import.py` does the same from the command line; see [Setlist_Import](13-command-line-tools.md#setlist_import-a-setlist-from-another-app).

### Picking a song from the computer

A DAW playing the backing tracks, or a show control, can tell the pedal which song comes next. With **Change bank from MIDI** in the **Global** tab at `PC` or `CC`, the number it sends is a bank, so moving a song in the setlist means changing the session too. At `Song PC` or `Song CC` it is the song's place in the setlist the pedal follows: 0 is the first song, 4 the fifth, wherever those songs live and however the list was reordered, on the computer or on the pedal.

- `Song PC` listens for a Program Change, `Song CC` for the Control Change set in **… with CC number**, whose value is the place; **… listening on channel** works as for the other modes.
- A place past the last song is ignored: the pedal stays where it is.
- With **Follow the setlist** off, the number is the bank, as with `PC` and `CC`.
- The song is entered as from Bank Up, its enter commands and all.

*Firmware 1.38 or later; older firmware ignores these two modes.*

### The song's MIDI for BandHelper and OnSong

BandHelper and OnSong can send MIDI as a song loads, so turning the page on the iPad can also take the pedal to the song. **Song MIDI…** in the **Setlist** tab, in the desktop configurator and in the browser, writes out what each song sends, in hex, ready to paste:

- a song in a bank sends the change to that bank, as **Change bank from MIDI** in the **Global** tab says: `B0 20 0C` is CC 32 with value 12 for bank 12, `C0 03` Program Change 3 for `Song PC`'s fourth song. With `Song PC` or `Song CC` the number is the song's place in the setlist shown, so the pedal must be following that one. The song's title goes behind it, when it says more than the bank's own name: `B0 20 0C F0 7D 48 02 00 ... F7` enters bank 12 and writes the title across its top line until the bank changes again;
- a song no bank carries sends only its title to the display, the SysEx [`Send_Text`](13-command-line-tools.md#send_text-write-on-the-display) sends, until the bank changes: `F0 7D 48 02 00 48 65 72 6F 65 73 F7` writes `HEROES`. The pedal stays on the bank it was on.

The songs are the setlist's, titled by their banks' names, or, with **From a setlist file…**, those of a setlist exported from BandHelper, OnSong or AbleSet, each found in a bank by its name as [Importing a setlist](#importing-a-setlist) finds them; their full titles then go to the display, up to 32 characters, scrolling once when they do not fit. The window lists them one a line, `//` and the song, then its bytes; **Copy**, in the browser, copies one line, and **Save…** or **Download** writes them all to a text file.

- **BandHelper**: in **Repertoire > MIDI/OSC Presets**, a preset whose **Raw MIDI** field holds the song's line, `//` comment and all; attach it to the song, and have **Settings > App Control** send MIDI on **Song Selection**.
- **OnSong**: in the song's MIDI, under **Send**, an event per message, in the line's order: a **Program** or **Control** event with the channel and numbers the line gives, then a **SysEx** event with the bytes of the title, from `F0` to `F7`.

The bank goes first and the title behind it: a title sent before the change is the old bank's, and goes with it. *Bank and title together need firmware 1.64 or later; older firmware changes bank and shows the bank's own name.* `Song_MIDI.py` does the same from the command line; see [Song_MIDI](13-command-line-tools.md#song_midi-for-bandhelper-and-onsong).

### In the CSV

`Setlist_Mode` `Y` in `Global_Settings` turns it on, `N` (the default) off, and `Setlist_Display` `Y` shows the place in it (firmware 0.94). The `Setlist` section is optional: rows of `Position` and `Bank_Number` (0–31). Up to 32 entries, ordered by `Position`, so rows may be in any order and positions may skip numbers; invalid bank numbers are dropped.

With several setlists, a `List` column says which, 1–4, empty being 1, and a `Name` column names the setlist on any one of its rows. Both are left out when only the first setlist is used, so a CSV written before 1.33 reads as it always did.

`Bank_Change_Mode` `Song PC` or `Song CC` in `Global_Settings` picks a song by its place.

```
Position,Bank_Number,List,Name
1,0,1,FULL SET
2,12,1,
1,12,2,ACOUSTIC
2,13,2,
```

<details><summary>Under the hood</summary>

Setlist 1 is where the only one always was, in the slot. Setlists 2 to 4 take 32 bytes each in the second extension area, from byte 2464, and then the four names 8 bytes each, from byte 2560; erased flash is no song and no name, which is all a configuration written before 1.33 holds there. The `Setlist` action is low nibble 11 of the `Bank` command, with the setlist 0–3 in byte 1, or `0x7F` for `Next`; firmware before 1.33 takes it as `GoTo` bank 0. The setlist followed is saved in the byte after the marker of each entry of the journal where the pedal keeps its bank, toggles and configuration.

</details>

## Songs: a bank in a file of its own

A song set up once can go into any set. **Save song** writes one bank to a small file, and **Load song** puts a song file into a bank of any configuration, yours or a bandmate's. A set is then built from a library of songs instead of copying banks by hand.

The file holds the bank's name and info line, its buttons with their labels, LED modes and flags and their short, long and double press commands, the commands sent on entering and leaving it, its tempo among them, its expression pedal settings and the [combinations](05-buttons.md#two-switches-together) that count only in it. And what those point at elsewhere:

- **Lists in other banks.** A [`Macro`](06-commands.md#macros), a [`Button`](06-commands.md#pressing-another-button) or a combination that runs a button of another bank takes that button's list along, and so on for the lists that one runs. Loading puts each in the same place, when that place is empty or holds the same. If it holds something else, everything the song runs in that bank goes to a bank of the configuration that is empty and that nothing goes to, the highest, and the song's commands follow it. With no such bank the song does not load.
- **SysEx strings.** Each string the song sends keeps its number when that string is free or holds the same bytes here, and otherwise takes another one: the same bytes, an empty one, or one only the bank being replaced sent. With all 16 in use the song does not load.
- **Program names.** The [names](09-the-display.md#preset-names) of the programs it sends go in where the configuration has none for them; a program already named otherwise keeps its name.

A command that names the song's own bank is made to name the one it goes into. A `Bank` command going to another bank, or an `If` asking for one, is kept as it is: those numbers mean whatever is in that bank here. The configurator lists them before loading, with anything else that moved, and asks before it replaces the bank. A song that would leave the configuration unable to be written, too many combinations or cycle labels, does not load, and says why. Loading does not add the bank to the [setlist](#setlist); put it there yourself.

In the configurator, **Save song…** and **Load song…** are in the [Buttons tab](03-the-configurator.md#buttons), beside **Copy bank**, and work on the bank shown. In the browser they are beside the bank's name. From the command line, [Song](13-command-line-tools.md#song-a-bank-as-a-file).

A song file is a configuration CSV with only the bank's rows, and the rows it runs in other banks: it can be read and changed in a spreadsheet. Its name is the bank's name and info line, as `S01_song_1.song.csv`.

## Many banks at once

Song banks are nearly alike, and a common change, a new pedal in the loop or a device moved to another channel, would otherwise mean going bank by bank and missing one. Two tools do it in one go, in the configurator and in the browser, and **Undo** takes each back as a single step.

**Copy to banks…**, beside the button being edited, makes that button the same in a range of banks, the same switch each time: its label, LED mode, group and flags, and its short, long and double press lists. The button in the other banks is replaced, the rest of each bank is left alone, and the bank it comes from is skipped if it is in the range. A button marked [Global](05-buttons.md#global-buttons) also skips the bank set aside, which holds the one it follows. With **Count its programs up, one a bank**, every Program Change it sends goes one program higher a bank at a time, counted from the bank it comes from: a button sending PC 10 in bank 3, copied to banks 4 to 8, sends PC 11 in bank 4 and PC 15 in bank 8, one preset per song. A copy that would take a program past 127 is refused.

**Replace commands…**, under **Edit**, changes every command that matches, everywhere in the configuration: what each bank and press sends, the commands on entering a bank, the global buttons, the power on list, the bank switches, the MIDI map's messages out and the expression pedals' channel and CC where one is written. **Find** a type (or any type), a channel (or any) and a number (or any), and **Change to** a new channel, a new number or both:

- CC 64 on channel 3 to CC 65: type CC, channel 3, number 64, new number 65.
- The amp moved from channel 2 to channel 5: any type, channel 2, new channel 5.

A command with no channel written is on channel 1. Only commands that go out on a channel are looked at (PC, CC, Note, PB, Pressure, CCInc and PCInc), and those that name one: an `If` on the program last sent on it counts as a PC, an `Exp` that points a pedal at a CC on a channel of its own as a CC, and a `Chan` list changes its channel when the command below it is one looked for. A `Listen` changes its number with a CC of its own list on that same number. Bank, Macro, SysEx and the rest are left as they are. It says how many commands it changed, or that none matches.

A device's [output by channel](06-commands.md#a-whole-channel-to-one-output) goes with it: with the amp's channel 2 set to DIN alone, moving it to channel 5 sets channel 5 to DIN alone and channel 2 back to both. That is done when no command is left on the old channel and the new one had neither commands nor an output of its own. If not, the outputs are left as they are, since changing them would change another device's too, and the result says where each channel goes, to set them by hand.

## Bank preview

In the middle of a song, a foot that brushes Bank Up changes the patch, and the song with it. With the bank preview on, Bank Up and Bank Down only *show* the bank they would go to and send nothing; one of the eight buttons takes you there.

![Bank preview in three steps](../images/bank-preview-en.svg)

Turn it on with **Preview banks** in the **Global** tab, `Bank_Preview` in the CSV: the number of seconds a preview waits for you, 1 to 60. 0 is off, the default. On the pedal's own editor it is `PREVIEW`.

- A press, or a long press, on Bank Up / Down moves the bank shown as it would have moved the bank itself, setlist included. The display shows that bank's name inverted, white with black letters, over its button labels.
- Navigating the preview sends no MIDI. With **Long press jumps** at 0, a hold keeps the preview in place and runs the switch's Long list in `Bank+MIDI` and `Page+MIDI`.
- The first of the eight buttons to go down confirms it. The pedal goes there as Bank Up / Down would have, the leave and enter commands included, and that press does nothing else, nor does its release. A button that was already down when the preview began finishes its own press as usual.
- The bank switches' own commands (`Bank+MIDI` / `Page+MIDI`) are not sent when you confirm either.
- Stepping back to the bank you are in drops the preview, and so does leaving it alone for the seconds set: the display goes back to the bank you are in, and nothing has changed.
- A bank change from MIDI, a configuration switch or the editor opening drop it too.
- Tempo readouts and texts from the computer wait until the preview is over.
- In **Page** and **Page+MIDI**, confirming a preview opens the selected page. **MIDI only** skips preview.

*Firmware 0.66 or later.*

## Buttons that change bank

Any button can move you between banks with a `Bank` command, alongside whatever else it sends. In the configurator choose `Bank` as the command type and an **Action**:

| Action | What it does |
|---|---|
| `GoTo` | Jumps to the bank given, 0–31. One bank full of `GoTo` buttons makes an index of your songs. |
| `Up`, `Down` | Moves that many banks, 1–31, wrapping around, and following the setlist while it is on. |
| `Back` | Returns to the bank you came from, see below. |
| `Page` | Shows another bank as this one's [second page](#second-page). |
| `PageHold` | The same page only while the switch is held; see [Only while held](#only-while-held). |
| `Config`, `NextConfig` | Switches to another [configuration](#four-configurations). |
| `Reveal` | While held, every button shows the label of its long press; see [Labels for the long press](05-buttons.md#labels-for-the-long-press). |
| `Direct` | Two presses choose any bank: its group of eight, then the bank; see [Any bank in two presses](#any-bank-in-two-presses). |
| `Lock` | Locks every switch, or unlocks them; see [Locking the switches](05-buttons.md#locking-the-switches). |
| `GigView` | The gig view on the display, on or off; see [Gig view](09-the-display.md#gig-view). |
| `Setlist` | Follows another setlist, 1–4 or `Next`, from its first song; see [Several setlists](#several-setlists). |

The change happens after the button's remaining commands have been sent, so a button can send MIDI and then move to another bank. In the CSV it is `CommandType` `Bank`, with the action in `KeyMode` and the bank or the number of banks in `OnValue`; nothing else in the command is used.

### Back to the bank you came from

A utility bank — a tuner, a set of solo boosts — is most useful one button away and one button back, wherever you were. `Back` returns to the bank the last bank change left, whoever made it: a button, a `Bank` command, the setlist, Bank Up / Down or the computer. It takes no value.

- Going back is itself a bank change, so it records the bank you left: a `Back` button in each of two banks flips between them.
- Showing a second page is not a bank change, so `Back` on a page returns to the bank the page's bank was reached from, not to the page's own bank. Leaving a bank from its page counts as leaving the bank.
- The pedal forgets where you came from when the configuration changes and after a power cycle, so a `Back` pressed before any bank change does nothing.

The demo's bank 10 button B, PREV, is one.

*Firmware 0.49 or later.*

<details><summary>Under the hood</summary>

Stored as low nibble 6 of the `Bank` command. Firmware before 0.49 takes it as `GoTo` bank 0.

</details>

## Any bank in two presses

With the setlist changed on the fly, or a song called from the floor, stepping bank by bank takes too long. A `Direct` button turns the eight buttons into a bank chooser for two presses:

1. Press it, and the display shows `BANK` with the four groups of eight banks on buttons 1–4: `0+`, `8+`, `16+`, `24+`.
2. Press the group's button, and the eight buttons show the names of its eight banks, the bank you are in inverted.
3. Press the button under the bank's name, and the pedal goes there, as a `GoTo` would, the leave and enter commands included.

Bank 21, for example, is 3 (`16+`) then B, the sixth of that group.

- Nothing is sent while you choose, and the two presses do nothing else, nor do their releases. Buttons A–D on the first step drop the chooser.
- Ten seconds with no press drop it too, and the display goes back to the bank you are in, as does picking the bank you are in.
- Bank Up / Down, a bank change from MIDI or a configuration switch leave it and do what they always do.
- Banks with no name show their number.
- It works through the [bank preview](#bank-preview), whether that is on or not, so texts from the computer and tempo readouts wait until you are done.

It is most at hand on a long press: in the demo, holding 3 on HOME (bank 0) opens it, and a short press of 3 still goes to bank 3.

*Firmware 0.92 or later.*

<details><summary>Under the hood</summary>

Stored as low nibble 8 of the `Bank` command, with no value. Firmware before 0.92 takes it as `GoTo` bank 0.

</details>

## Second page

Eight buttons are not always enough for a song. A `Page` button shows another bank in place of the current one, as its second page: that bank's eight buttons, labels, names, LED modes and press types take over the switches, like a shift key. Pressing a `Page` button again, on the page, goes back.

Set it up with a `Bank` command, **Action** `Page`, naming the page's bank. On the page, put a `Page` button on the same switch naming the first bank, so the same switch goes there and back; a button holding `Page` stays lit while the page is shown.

The page is a bank like any other and could be used on its own, but reached this way it belongs to the bank it came from:

- Nothing of the bank is sent again on coming back: its enter commands went out when you entered it.
- The page's enter commands go out when it is shown, and its leave commands when you go back, so a page can switch something on the device and off again. Leave them empty for a page that only changes the switches.
- In **Page** and **Page+MIDI**, Bank Up / Down step from the displayed page and wrap in either direction. In **Bank** and **Bank+MIDI**, the switches step from the home bank. Relative `Bank` commands also step from the home bank.
- The expression pedals keep the bank's `BankExpression_Settings` and whatever `Exp` commands set. Their toe and heel buttons press the button of the page shown; auto-engage waits until you are back on the bank.
- Text the computer wrote until the bank changes stays on the display.
- After a power cycle with `Remember_State`, the pedal comes back on the bank, not on its page. Each page keeps its own toggle states, like any bank.
- `GoTo`, a bank change from incoming MIDI or a configuration switch leave the page too, sending its leave commands and then the bank's. One that goes to the bank itself only goes back, like the `Page` button: the bank's commands are not sent again.

In the demo, song 1 (bank 12) has PG 2 on D, which shows bank 31.

*Firmware 0.47 or later.*

### Only while held

**Action** `PageHold` works like a shift key that springs back: the page shows while you hold the switch, and letting go returns to the bank. Meanwhile your other foot, or the same one across two switches, plays the page's buttons. A quick tap shows the page and goes straight back, so nothing on it is pressed.

- The page needs no button to go back: the release does it. If something else has left the page by then, a `GoTo` on the page for instance, the release does nothing.
- Give that button no long or double press: holding it would turn into the long press, and the page would only show once the press is settled.
- Holding one switch while pressing another with the same foot is awkward. It is easiest on the end switches, or on a switch you can reach with your heel.

In the CSV it is `KeyMode` `PageHold`, with the page's bank in `OnValue`. *Firmware 1.49 or later; an older one takes it as `Page`.*

## Commands on entering and leaving a bank

Most rigs want the same thing every time you reach a song: its patch. Each bank can send up to ten commands of its own as you enter it, typically a Program Change, so no button is spent on it, and more as you leave it, to switch off what it switched on.

Edit them in the configurator's **Bank Enter** tab. The list takes the same commands as a button.

- The commands are sent once when the bank is entered, whatever took you there: the bank switches, a `Bank` command or an incoming MIDI message. No release is sent.
- `Bank` commands are ignored here, so entering a bank cannot chain into another one.

### The same list in many banks

**Copy to banks…**, in the **Bank Enter** tab or under **On entering this bank** in the browser, puts the bank's whole list, the part after a `Leave` included, in every bank of a range, in place of what they had. Each bank can still load its own patch:

- With **Count its programs up, one a bank**, each `PC` goes one program higher a bank at a time, as when [copying a button](#many-banks-at-once).
- Or the pedal does the counting: a `Value` with **Value** `Bank` and **Do** `Use` above the `PC` sends the bank's own number, so the lists are all alike, and still right after the banks are reordered. See [The bank as a value](06-commands.md#values-and-conditions). *Firmware 1.63 or later.*

### Commands on leaving a bank

A `Leave` command, which takes no fields, splits the list in two: the commands above it are sent on entering the bank, those below it on leaving it. A bank that switches a delay on as it is entered, for instance, has `CC 59 127`, `Leave`, `CC 59 0`, and the delay goes off again whichever way you leave.

- The leaving commands go out just before those of the bank being entered, whatever took you there, a bank switch, a `Bank` command or incoming MIDI, and also when you change configuration, before the new one's first bank is entered.
- They are sent straight through: a `Wait` among them is skipped, so the two lists never overlap. A `Wait` at the top of the next bank's list is how to space them out.
- The ten slots are shared by both parts and the `Leave` takes one of them. The tools refuse a second `Leave`, or one anywhere else than a bank's list.

The demo's bank 11 sends CC 59 127 as it is entered and CC 59 0 as it is left.

*Firmware 0.40 or later for `Leave`.*

<details><summary>Under the hood</summary>

Like `Wait`, a `Leave` is marked by the low nibble of the empty command type, 4, so the layout is unchanged. Firmware before 0.40 sends both parts on entering.

</details>

### `BankEnter_Settings`

Optional; one row per bank with the same ten command slots as a button, minus the button columns.

## At power on

When the pedal starts it sends nothing by itself: it does not send the enter list of the bank it starts on, and with `Remember_State` it brings the bank and the toggles back without sending them, so the LEDs can say the delay is on while the delay is off. Three settings, under **Power** in the configurator's Global tab, make it set the gear up instead:

- **Power on list**, a command list of its own, sent once when the pedal starts: the patch to load, a tuner to turn off, whatever the gear needs before the first song. It takes the same commands as a button.
- **Send again at power on** (`Power_On_Resend`): `Bank` sends the enter list of the bank the pedal starts on, bank 0 or, with `Remember_State`, the one it was left on; `Bank+Toggles` also sends the lists of the toggles that come back on, short, long and double press, so the gear matches what the LEDs say. `Off`, the default, sends neither.
- **Power on messages after** (`Power_On_Delay_ms`), 0 to 25,000 ms in tenths of a second: how long the pedal waits before any of this, so slower gear has finished booting and the computer has opened the pedal's port. Gear that starts with the pedal on the same power strip may take several seconds.

The power on list goes first, then the bank's enter list, then the toggles, button by button. A `Wait` holds back only the rest of the list it is in; the others go on. `Bank` commands are skipped, as in an enter list, and none of it is sent in [safe mode](10-editing-on-the-pedal.md#safe-mode) or after the watchdog [restarted the pedal](01-what-it-does.md), as the gear never went off then. Writing a configuration restarts the pedal, so it sends them then too.

*Firmware 1.47 or later; older firmware ignores the settings.*

<details><summary>Under the hood</summary>

The wait and the choice are bytes 12 and 13 of the second extension area, where older firmware does not look, and the list follows the pedals' middle points there, padded to 48 bytes. Erased flash is no wait, nothing sent again and an empty list.

</details>

### `PowerOn_Settings`

Optional; one row whose `List` is `Power_On`, then the same ten command slots as a button. The two settings are in `Global_Settings`.

## What the bank switches send

Bank Up and Bank Down can send MIDI of their own, for a device that wants to hear about it — a looper's next track, a DAW's next marker — or, with the bank change switched off, to be two more footswitches. Each switch has a list for a short press and one for a long press.

Edit the short and long lists in **Bank Switch**. They run in **Bank+MIDI**, **Page+MIDI** and **MIDI only**. See [Bank Up and Bank Down](#bank-up-and-bank-down).

- The lists are the same in every bank, because the switches are navigation and should behave the same wherever you are.
- Each list fires as a tap, press then release, so a `Toggle` command flips once per press and keeps its own state.
- **Momentary when held.** With `MIDI only`, tick **Momentary when held** on a switch's short press (`Momentary_Hold` `Y`) and its short list goes out as the switch goes down, and is let go as it comes up, as the other eight switches do: a CC that is not a toggle sends its On value while the switch is held and its Off value on release, and a toggle flips on the press, so a tap latches it and a press held past the long press time sends it back on release, on only while held. Not with a long press list for that switch, which the hold is then for; and not when the switches change bank (firmware 1.42 or later). Let go while the list is at a `Wait`, it is released once the rest has gone out, as on a button (firmware 1.68).
- **A toggle that shows.** With `MIDI only`, a switch whose short press list holds a toggle is a toggle button like the others: its LED stays lit while the toggle is on, following its **Bank Up LED** or **Bank Down LED** mode, and so does its cell on the screen, inverted. With `LED_Feedback` on, the computer sending its CC or note puts it in the state that describes, as it does the buttons', and with `Link_Toggles` a button sending the same follows it, and the other way round; a `Listen` command works there too. Its state is not kept through power off, and goes back to off when the configuration changes (firmware 1.36 or later; before, the LED went out on release and nothing that came in changed the state).
- All modes ignore `Bank` commands in the bank switches’ lists, including `Page`. To alternate between a main page and an expression page, put just those two banks in the active setlist, enable **Follow the setlist** and select **Page** or **Page+MIDI**. Each page can run its own enter and leave commands.
- **On the screen.** With `MIDI only`, give the short press of either switch a label and the screen shows all ten switches: five cells to a row, laid out like the pedal, **1 2 3 4** and Bank Up on top, **A B C D** and Bank Down below, the labels in smaller letters so four characters still fit. A switch left without a label shows `UP` or `DN`. One label each, like the lists, in every bank; with no label at all, or with the switches changing bank, the screen is the usual eight cells (firmware 1.08 or later).

*Firmware 0.17 or later.*

### `BankSwitch_Settings`

Optional; four rows, one per switch and press length: `Switch` `Down` or `Up`, `Press` `Short` or `Long`, `Label`, then the same ten command slots as a button. Rows may be missing or in any order. `Label` is up to 4 characters, and only the `Short` rows take one: it is the switch's label on the screen with `MIDI only`. `Momentary_Hold` `Y`, on a `Short` row only, makes that switch [momentary when held](#what-the-bank-switches-send) with `MIDI only`; empty or `N` otherwise (firmware 1.42).

## Four configurations

One pedal can hold four complete configurations, one per band or venue for instance, each with its own 32 banks and settings. The configurator's **Slot** selector chooses which one **Read from the pedal** and **Write to pedal** act on; writing one never touches the others.

To switch between them from the pedal, give a button a `Bank` command with **Action** `Config`, naming the slot, 1 to 4, or `NextConfig`, which moves to the next slot that holds a configuration, wrapping round.

- The switch waits until every switch is released, and sends any timed release still pending, so nothing is left hanging.
- The new configuration starts from bank 0 with every toggle off, and the display shows its number and name full screen.
- Asking for an empty slot, or for the next one when no other holds a configuration, shows a short notice instead.
- While a tool is writing a slot, and for 10 seconds after its last write, a switch is refused and the display says `UPLOAD`: the upload goes on into the slot it started on (firmware 0.79 or later).
- The pedal comes back on the active slot after a power cycle, whatever `Remember_State` says; the bank and toggles are only restored when the configuration being started asks for them.
- A slot holds a configuration when its `ConfigName` is sixteen printable characters, which the tools always write.

*Firmware 0.24 or later.*

---

[← The configurator](03-the-configurator.md) · [Contents](README.md) · [Buttons →](05-buttons.md)
