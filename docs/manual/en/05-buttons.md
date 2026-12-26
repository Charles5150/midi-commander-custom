# Buttons

**English** · [Español](../es/05-buttons.md)

Every button has three command lists, a short, a long and a double press, a label on the display, a light and a few options that change how it behaves.

![When the short, long, double press and combination lists go out](../images/press-types-en.svg)

In the configurator all of this is the **Buttons** tab: pick a bank, then a button from the eight laid out as on the pedal. The editor reads top to bottom in three parts: **When pressed**, the short press list, or with **Twice** the double press one; **When held**, the long press list; and **Light and label**, the labels, the LED, the group and the options that change how the button shows. Each list has ten command slots and a sentence over it that says what it does.

## Short, long and double press

A button can do three different things: one on a tap, another when held, a third on two quick taps. A delay on a tap, the tuner when held, and the looper on a double tap, all under one foot.

- **Short press.** The list every button has. A button with nothing else to wait for sends it the moment the switch goes down.
- **Long press.** A second list of up to ten commands, sent once the button has been held past **Long press after** (`Long_Press_ms`, 500 ms unless set, from 100 to 2500) in the Global tab. It goes out at that moment, while you are still holding. A button that has long press commands sends its short press when you let go instead, as long as that happens before the time is up.
- **Double press.** A third list, sent by two presses within **Double press within** (`Double_Press_ms`, 300 ms unless set, from 100 to 1000). It goes out as the second press goes down.

Only buttons that have double press commands in the current bank change behaviour: a single tap on them waits for that window before sending its short press, and holding them still gives the long press, or the short press when there is none. Buttons without long or double press commands react instantly, exactly as before.

A press still waiting to be told apart belongs to the bank it was made in. If the bank changes meanwhile, by Bank Up or Down, a button going to another bank or a message from the computer, it goes out there first as a short press: a tap, and then Bank Up inside the window, sends the tap's commands and moves on, and a press of the same button after the change is one of the new bank's. A button held down at that moment sends its short press then, and its release later, as if let go before the long press time (from firmware 1.11; before, the tap was lost, or went out as the new bank's button).

Long and double press commands each have their own toggle state, apart from the short press's. With `Remember_State` all three come back after a power cycle, and so does whatever a list left on was running: an LFO, a sequence, an expression pedal's target (a double press toggle from firmware 0.82; before, it came back off, and an LFO, sequence or pedal target of a long press list did not start again). Copy / Paste bank in the configurator carries all three lists.

*Double press: firmware 0.26 or later.*

<details><summary>Under the hood</summary>

`CSV_to_Flash.py` leaves the double press commands out, with a warning, when the pedal runs firmware older than 0.26.

</details>

## Press at once

A button with a long or double press list sends its short press late: on release, or once the double press window has gone by. To start a looper recording on the beat that delay is felt. Tick **Press at once** (`Instant_Press` `Y`) and the button sends its short press the moment it goes down, as a button with nothing else to wait for does:

- **Held,** past **Long press after**, its long press list goes out as well. Let go, and both lists' releases are sent, the long one's first.
- **Two taps** in time send its double press list on the second, which is not a short press then. The first tap's short press has gone out already, so a toggle in it is on by then: give the double press commands that work after it, as a looper's stop after its record.
- **A tap** is a short press, as it always was, only sooner.

A switch that is half of a [combination](#two-switches-together) in the current bank still waits `Combo_ms` for its partner first, and sends its short press when none came. In the demo's LOOP bank, REC is marked: it records at once, and a double tap stops.

*Firmware 1.17 or later. An older firmware ignores the box.*

## Two switches together

Pressing a pair of switches at once, 3 and 4 with one foot for instance, runs a list of its own instead of what either switch does alone, the way Boss and Morningstar controllers reach the tuner or the looper.

Set it up in the configurator's **Combos** tab, one row per combination, up to twelve: the two switches, the bank it counts in or all banks, and the list it runs. How long a switch waits for the other one is **Two switches together within** (`Combo_ms`) in the Global tab.

- **What it runs.** A combination has no commands of its own: it runs a list stored on a button, any button's short, long or double press, named the way a [`Macro`](06-commands.md#macros) names one. Keep those lists on a button of a bank you keep spare, the global bank for instance, where they can also be tried by pressing that button.
- **Which bank.** A combination counts in one bank or in all of them. A combination of the bank showing wins over an all-banks one for the same pair, which is how one bank gives a pair another job.
- **Timing.** A switch that belongs to a combination in the current bank does not fire at once: it waits `Combo_ms`, 80 ms unless changed, for the other one, which one foot on two switches comfortably makes. If the other comes in time, the pair runs the combination and neither switch sends its own. If it does not, the press carries on as it would have, into a short, long or double press, the wait counted in, and a tap let go inside the window is still a tap.
- **Everything else answers at once.** Switches in no combination, and every switch in a bank without any, answer at once as before.
- **Release.** The list runs on the press with a toggle state of the combination's own, and its release, the momentary offs, goes out when the first of the two switches lets go. Two combinations can be held at once, each with its own release (before firmware 1.68, the first one's was lost). `Wait`, `If`, `Macro` and the rest work in it as anywhere else.
- Two presses of the same switch are still a double press, not a combination, and the two bank switches keep their own gesture, the [on-pedal editor](10-editing-on-the-pedal.md).

In the demo, 3+4 toggles a tuner in every bank and clears the looper on song 1, B+C [locks the switches](#locking-the-switches), 3+C turns the [gig view](09-the-display.md#gig-view) on and off, and A+B goes to the [next setlist](04-banks.md#several-setlists).

*Firmware 0.59 or later.*

<details><summary>Under the hood</summary>

A combination costs four bytes rather than ten commands: there was no room left for a list of its own. The firmware reads the table from the last 48 bytes of the configuration slot; older firmware ignores it and the two switches do what they do alone.

</details>

### Locking the switches

Stepping over the pedal between songs, packing up, or someone leaning on it: a `Bank` command with the action `Lock` locks every switch, so none of that sends anything. Put it in a combination's list and the same pair unlocks:

1. On a spare button, the global bank's for instance, add a `Bank` command and choose **Lock**.
2. In the **Combos** tab, add a pair, B+C say, in all banks, running that button's short press.

Pressed together, the pair locks the pedal: `LOCKED` shows for a moment, then stays in the info line in place of the bank's own. Pressed together again, it unlocks, and `UNLOCKED` shows for a moment.

- **While locked** no switch does anything: no command, no light, no bank change, Bank Up and Down and their [editor gesture](10-editing-on-the-pedal.md) included. A press shows `LOCKED` for a moment, so the pedal does not look broken.
- **What still answers** is a combination, or a button, whose list holds a `Lock`. A button with a `Lock` in any of its lists answers whole: keep the command on a pair, or on a long press, which a stray foot rarely makes.
- **Presses from elsewhere count as presses.** Remote presses over MIDI (`Remote_Mode`), presses from the [page](14-in-the-browser.md) and a box of switches on an expression jack are locked like the switches themselves. What is not a press still goes through: a bank change or a [MIDI map](11-devices.md) entry from the computer, and the expression pedals.
- **It is not kept.** A power cycle, or a switch to another configuration, starts unlocked, so a slot that has no `Lock` can never leave you stuck.

The demo locks and unlocks with B+C, in every bank.

*Firmware 1.21 or later.*

<details><summary>Under the hood</summary>

Stored as low nibble 9 of the `Bank` command, with no value. Firmware before 1.21 takes it as `GoTo` bank 0, so update the firmware before using it.

</details>

## Toggles and when the "off" is sent

Most commands have an "on" and an "off": a CC's `OnValue` and `OffValue`, a note on and off. Whether a button is momentary, timed or a toggle decides when the off goes out:

| `Toggle` | `Duration` | What happens |
|---|---|---|
| N | 0 | On when pressed, off when released: momentary. |
| N | more than 0 | On when pressed, off automatically after the duration, even if still held. Notes, pitch bend and keys only; a CC ignores the duration. |
| Y | | The first press sends on, the next sends off, and so on. |

Toggle state is kept per button and per bank, and drives the LED and the display cell.

## The light and the label

Each button has a label of up to 4 characters on the display, in a grid laid out like the pedal; a button without one shows its identifier. Cells of toggle buttons are drawn inverted while they are on.

Its LED follows one of three modes, the **LED light mode** in the configurator:

- **Normal**: lit while the button is active, off otherwise.
- **Reverse**: lit at rest, off while active.
- **AlwaysOn**: lit at rest, blinking while active.

"Active" means physically pressed for a momentary button, or toggled on when any of the button's commands is a toggle. A lit LED uses **Brightness** (`LED_Brightness`) from the Global tab's LEDs group, and one lit at rest uses **Brightness at rest** (`LED_Rest_Brightness`), so an active button can stand out from an idle one. LEDs are dimmed by software PWM at 500 Hz, so there is no visible flicker.

**Flash at the tempo** (`Tempo_Flash`) makes any button's LED flash with the beat; see [Tap LED](07-tempo.md#tap-led).

## A label for when it is on

A toggle's inverted cell says it is on, not what that means. Give the button a second label, **Label when on** in the configurators (`On_Label` in the CSV), up to 4 characters, and its cell shows it while the toggle is on and its own label while it is off: `DLY` off, `DLY!` on, or `CLN` and `DIST` for a channel switch, `PLAY` and `STOP` for a looper. It changes whichever way the toggle does, from the foot, from the computer with `LED_Feedback`, from a [linked toggle](#linked-toggles) or a [scene](#scenes), and it can hold [live values](09-the-display.md#live-values) as the label does. A label [from the computer](09-the-display.md#button-labels) still goes before both. The demo's looper bank (LOOP) has one: REC shows `*REC` while it records.

*Firmware 1.37 or later. The labels live in the second extension area, after the setlists; older firmware shows the button's own label.*

## Labels for a shift

Bank Up or Bank Down can work as [a Shift](06-commands.md#values-and-conditions), the buttons sending something else while it is held. **Label source** (`On_Label_Source`) lets the display say what: it chooses when the button's second label, **Label when on**, shows.

- **Toggle state**: while the button's toggle is on, as above. The default.
- **Bank Down held** or **Bank Up held**: from the moment that switch goes down until you let go, without waiting for the long press. The toggle no longer brings it up.

For example, with a button that sends one thing alone and starts the looper with Bank Up held: **Label** `DLY`, **Label when on** `LOOP`, **Label source** `Bank Up held`. Each button on each page has its own source, and a [global button](#global-buttons) brings its own with its labels. A button whose second label is empty keeps its label.

It changes the text only: the `If` commands choose what is sent, and the LEDs do as before. Set **Long press jumps** to 0 so that holding the switch does not change the bank. While a [Reveal](#labels-for-the-long-press) button is held, the long press labels show instead.

*Firmware 1.62 or later, from Owen Moore's fork (owmo-dev), where it is 1.45.4. Older firmware shows the second label with the toggle, and an older configurator loses the sources when it reads a slot and writes it back. A pedal coming from that fork needs its configuration written again from its CSV: the sources are stored elsewhere here.*

## Labels for the long press

With three lists on a button, what the hold does is the easiest thing to forget on stage. Give each long press a label of its own, up to 4 characters, and a button with a `Bank` command whose **Action** is `Reveal`: while that button is held, every button shows the label of its long press in place of its own, a dash if it has none, and let go, the bank looks as before. The other buttons keep working meanwhile.

In the configurators the label is **While held**, under **Light and label** in each button's editor. In the CSV it is the `Long_Label` column of `LongPress_Settings`. The `Reveal` command fits well in a button's long press, leaving its short press free, as in the demo's bank 5 (MEDI), where holding MUTE shows what the others do when held: the MMC transport and the song commands.

*Firmware 0.91 or later. The labels live in the second extension area, beside the [MIDI map](11-devices.md#translating-what-comes-in); older firmware leaves them alone.*

## Latch or momentary

A toggle that latches on a tap and works as a momentary switch when held, like the boost on a Boss or Morningstar pedal: tap it on for the song, or hold it for a solo and it goes back off when you let go.

Tick **Momentary when held** (`Momentary_Hold` `Y`) on a button with a toggle command in its short press list.

- It toggles as soon as it is pressed, as always.
- Held past `Long_Press_ms` (500 ms unless set), it presses itself once more when released, so it goes back to where it was: on only while held if it was off, off only while held if it was on.
- A tap shorter than that latches as usual.
- The hold belongs to the long press list when the button has one, so the option does nothing on such a button, nor on a cycle button.
- In an exclusive group, holding a button switches the others off and they stay off.

The demo's bank 11 button 4, BOST, uses it.

*Firmware 0.39 or later; older firmware ignores the option and the button simply toggles.*

<details><summary>Under the hood</summary>

The option is bit 7 of the button's LED mode byte, which configurations have always left at zero, so the layout is unchanged.

</details>

## Off only after a hold

A plain CC button sends its On value as it goes down and its Off value as it comes up. For a device that latches on its own, or a looper that only wants the On, a tap should send the On and nothing more, while a press held for a moment still says when it ends.

Tick **Send Off only after a hold** (`Off_After_Hold` `Y`) on such a button. It works on the CC commands of its short press list that are not toggles: with On 127 and Off 0, a tap sends 127 once, and a press held at least `Long_Press_ms` sends 127 as it goes down and 0 as it comes up. Reaching the threshold sends nothing by itself. A CC with no Off value never sends one, held or not. The long and double press lists keep their usual timing.

With **Momentary when held** on the same button, a held press that puts the toggle back as it was does not send the plain CCs' On again.

*Firmware 1.46 or later; older firmware ignores the option and sends the Off on every release. Contributed by owmo-dev.*

<details><summary>Under the hood</summary>

The option is bit 7 of the label's fourth character, the way `Reset_On_Bank`, `Instant_Press` and `Reload_When_Lit` use the first three.

</details>

## Reset on bank change

Each bank keeps its buttons as you left them: go to the next song and come back, and what was on is still on. That suits a noise gate, but not a boost you only wanted for one solo.

Tick **Reset on bank change** (`Reset_On_Bank` `Y`) on the buttons that should start off again each time you leave their bank.

- When you leave the bank, whichever way, the button goes back to off. So do its long and double press toggles, and a cycle button goes back to before its first state, so its next press sends state 1.
- Nothing is sent as it goes off: the bank you go to sets up your rig with its own commands. When the button should also switch something off on the way out, put that in the bank's [leave commands](04-banks.md#commands-on-leaving-a-bank).
- Buttons without the box keep their state, as always.
- A second page is not a bank change: going to the page and back resets nothing.
- A global button so marked goes back to off on every bank change, since it belongs to every bank.
- Switching the pedal off and on is not a bank change either: with `Remember_State` it comes back as it was.

The demo's bank 11 button 4, BOST, uses it, while TGLS beside it keeps its state.

*Firmware 0.68 or later; older firmware ignores the option and the button keeps its state.*

<details><summary>Under the hood</summary>

The LED mode byte has no bit left, and the configuration has no byte to spare, so the option is bit 7 of the first character of the button's label. Labels are ASCII, so configurations have always left that bit at zero, and the layout is unchanged. The display, the on-pedal editor and the state the pedal reports all leave it out of the label.

</details>

## Exclusive groups

Like the channel buttons of an amp, or a choice between two delays: switching one button of a group on switches the others off.

Choose the **exclusive group** (`Group`, 1 to 4) beside the LED mode. Buttons of a bank in the same group are tied together:

- Switching one on switches off every other one of the group that is on, as if pressed by foot, so their off commands go out and their LEDs and display cells follow.
- They are switched off before the pressed button sends anything, so when the whole group drives one parameter, an amp channel CC for instance, the device ends up where the pressed button says.
- Pressing the lit button switches it off like any toggle, leaving the group all off, unless it has **Reload when lit** (see [Reload when lit](#reload-when-lit)).
- Only buttons with a toggle command take part, and only their short press.
- A button switched off by its group cannot change the bank: `Bank` commands in its list are passed over, so the pressed button always sends from the bank you pressed it in.
- Groups are per bank: group 1 in one bank has nothing to do with group 1 in another.
- A scene can switch on two buttons of a group, and the last one wins.

The demo groups the four track buttons of the looper bank, each with **Reload when lit**. Copy / Paste bank carries the groups.

*Firmware 0.32 or later.*

<details><summary>Under the hood</summary>

The group lives in the top bits of the button's LED mode byte, which configurations have always left at zero, so the layout is unchanged. Firmware before 0.32 reads a button with a group as `Normal` LED mode.

</details>

## Reload when lit

You tweak a knob on the amp in the middle of a song and want the preset back as it was stored. Pressing its lit button switched it off, or sent nothing, so you had to go to another preset and back. Tick **Reload when lit** (`Reload_When_Lit` `Y`) and pressing the button while it is lit sends its list again and leaves it lit:

- Its on commands go out as on the first press: a CC its on value, a PC its program.
- Its PCs go out even with **Don't resend the same PC** (`Skip_Same_PC`) on, as if each had **Force**: the point is to reload the preset (see [Not reloading the preset you are on](06-commands.md#not-reloading-the-preset-you-are-on)).
- It stays on: its LED, its display cell and its group do not change.
- Only a press by foot, or from the configurator's **Virtual Pedal** tab or the web configurator's **Live pedal**, reloads. A scene, its exclusive group, a momentary hold let go and the expression pedal's auto buttons still switch it off.
- Only buttons with a toggle command take part, since only they are lit or not, and not cycle buttons, which go on to their next state.

A preset button that lights is a toggle: a PC, and a CC with **Toggle** and **Off** left empty, so nothing goes out when it is switched off. Put the preset buttons of a bank in one exclusive group and give each **Reload when lit**: pressing another switches to that preset, pressing the lit one reloads it.

*Firmware 1.28 or later.*

<details><summary>Under the hood</summary>

Kept in bit 7 of the label's third character, free since labels are ASCII, as **Reset on bank change** is in the first's and **Press at once** in the second's, so a configuration takes no more room. Firmware before 1.28 ignores it, and the on-pedal editor keeps it when it changes the label.

</details>

## Scenes

One press puts the toggle buttons of the bank into a chosen combination, delay on and chorus off for instance.

A scene is a command, `CommandType` `Scene`, which the configurator shows as eight drop-downs, one per button. In the CSV, `OnValue` holds eight characters, one per button in the order `1234ABCD`: `+` to switch it on, `-` to switch it off, and `.` or anything else to leave it alone. So `+-+..-..` turns 1 and 3 on and 2 and B off.

- Each affected button that is not already in the wanted state is pressed as if by foot, so its own commands, LED and display cell follow.
- Buttons already there are not touched, so recalling the same scene twice sends nothing the second time.
- Buttons without a toggle command have no state and are skipped.
- A scene cannot trigger another scene.
- The buttons a scene presses cannot change the bank: `Bank` commands in their lists are passed over, so the whole scene lands in the bank showing. A `Bank` command in the scene's own list still works, once that list has finished.

A scene reaches only the bank showing and the buttons' short press lists. To work a button of another bank, a long or double press list, or to set a state without sending anything, use a [`Button`](06-commands.md#pressing-another-button) command per button.

The demo puts three on the long presses of the LED modes bank.

### Saving a scene with your feet

At soundcheck, set the sound with the toggles and keep it as a scene, with no computer. A `Scene` with `KeyMode` `Save` does not set the buttons: it stores their states as they are now into a scene of this bank, the first `Scene` in the list of the button `Number` names, its short press list, or with `Save Long` or `Save Double` its long or double press list. Only the buttons that scene covers are stored, each one on or off as it stands; the ones it leaves alone stay left alone. Nothing is pressed or sent, and the display says **SAVED SCENE** for three seconds.

The scene is written into the configuration in the pedal's flash, as the [on-pedal editor](10-editing-on-the-pedal.md) writes, so it is still there after a power cycle, and reading the slot back gives the scene as saved. Writing takes a few tens of milliseconds, during which a running clock or LFO holds still, so save between songs rather than in the middle of one. A button with no `Scene` in that list saves nothing.

The usual place is the same button: its long press recalls the scene and its double press saves it, or the other way round. In the demo's LED modes bank, holding A recalls a mix and a double press of A saves the toggles into it.

## Cycle buttons

One button steps through several states, each with its own commands and its own label on the display: the four channels of an amp on a single switch, one press each, round and round.

`CommandType` `Cycle` splits a button's short press commands into states. The commands above the first `Cycle` are state 1, those between it and the next `Cycle` state 2, and so on. For an amp with four channels on Program Changes 0 to 3, the button's commands are:

`PC 0`, `Cycle "CH B"`, `PC 1`, `Cycle "CH C"`, `PC 2`, `Cycle "CH D"`, `PC 3`, with `CH A` as the button's label.

- Each press sends the next state's commands, back to state 1 after the last one.
- The display cell shows the label of the state just sent: the `Cycle` command's `OnValue`, up to 4 characters, or the button's own `Label` for state 1 and for a `Cycle` left without one.
- A button starts before its first state, so its first press sends state 1.
- The `Cycle` commands take command slots too, so the ten slots hold five states of one command each.
- A state may hold several commands, pauses, ramps and repeating commands, which then repeat only while that state's press is held.
- Every cycle button of every bank keeps its place while the pedal is on, whatever banks you visit in between, unless it is marked [Reset on bank change](#reset-on-bank-change). A change of configuration, or switching the pedal off, starts them all from the beginning again.
- `Cycle` belongs in the short press list only: the tools refuse it in a long or double press, a bank's commands on entry or the Bank switches' lists.
- The labels are kept in a table of 48, each different label stored once however many buttons use it, and the tools refuse a configuration with more.
- Another button, or the long press of this one, can step it back, send a given state or put it back to the start: see [moving a cycle button](06-commands.md#moving-a-cycle-button) (firmware 1.51 or later).

The demo's bank 11 D steps through four amp channels.

*Firmware 0.38 or later; older firmware ignores the `Cycle` commands and sends every state at once.*

<details><summary>Under the hood</summary>

The label table sits at the end of the configuration. Like `Wait`, a `Cycle` is marked by the low nibble of the empty command type, 3, with byte 1 holding the label's place in the table, or 0x7F for none.

</details>

## Global buttons

A tuner, a panic, a tap tempo: the things that should be under the same foot all night. Without this they mean the same commands copied into all 32 banks, and a change means changing them 32 times.

Instead, set one bank aside for them with **Global buttons bank** (`Global_Bank`) in the Global tab, write those buttons there once, and in every other bank tick **Global** (`Global` `Y`) on the buttons that should follow it. On the pedal the setting is `GLOBBANK` in the [editor](10-editing-on-the-pedal.md), the bank number as the editor shows it or 0 for none.

- A global button takes everything from the same button of that bank: its short, long and double press lists, its label on the display, its light mode, its exclusive group and whether it is on. So the tuner is lit in every bank at once, and switching it off in one switches it off in all of them.
- What is written on the button in its own bank is left alone and never sent: a button cannot be global and be something of its own as well. The sentences in its editor say what it takes: "Global: it is button D of bank 30. Pressed, it taps the tempo."
- The bank set aside is an ordinary bank otherwise. You can stand on it, its own buttons work as they always did, and it is where the global buttons are edited, on the pedal or in the configurator. Its own buttons never follow anything, so nothing can go round in circles.
- `Global_Bank` set to `Off`, which is what every configuration written before this holds, redirects nothing and every button is its own again.
- Like the macros, it gives configuration room back rather than taking it: what it saves is the copies.

In the demo, bank 30 is set aside and holds the tap, and every song bank but the first takes its D from there; the first keeps its own, which is the way to its second page.

*Firmware 0.57 or later; older firmware ignores the flag and sends whatever is written on the button itself.*

<details><summary>Under the hood</summary>

The flag is bit 3 of the button's LED mode byte, which configurations have always left at zero, so the layout is unchanged.

</details>

## Linked toggles

The delay is on a different switch in every song, or on the same switch in banks that are otherwise different. Switch it on in one bank, go to another, and without this its button there still shows it off, and its first press sends the off the device already had.

Tick **Link toggles** (`Link_Toggles` `Y`) in the Global tab, and whenever a toggle button sends a `CC` or a `Note`, every other toggle button that sends the same CC or note on the same channel, in any bank, takes the state that message describes: its LED, its display cell and what its next press sends. On the pedal the setting is `LINKTOGL` in the [editor](10-editing-on-the-pedal.md).

- Nothing needs marking: buttons are linked by what they send. The rules are those of `LED_Feedback`, as though the device had sent the message back: a CC is on when its value is nearer the button's `OnValue` than its `OffValue`, a button without an `OffValue` only reacts to its `OnValue`, and a Note On is on and a Note Off off. A `CC` with no `OffValue` sends nothing on its way off, so it leaves the others as they are.
- It follows everything that sends from a toggle: a press, a long or double press, a scene, an exclusive group switching its others off, a `Button` command, a bank's enter list.
- Only the state changes; nothing more is sent, so linked buttons cannot set each other off, and a press sends exactly what it did before.
- A button whose list holds a [`Listen`](06-commands.md#listening-on-another-cc) goes by what the device reports and is not moved by the others. Its own press still moves them.
- Ramps, LFOs and sequences are not toggles, and move nothing.
- It works with `LED_Feedback` on or off. With both on, the pedal follows the computer and itself.

In the demo, REC and PLAY are in bank 1 and in every song, on CC 1 and CC 2: recording started in one song shows in all of them.

*Firmware 0.77 or later; older firmware ignores the setting.*

<details><summary>Under the hood</summary>

The global bytes are all taken, so the setting is bit 1 of byte 35, beside `LED_Feedback` in bit 0. Configurations have only ever written 0 or 1 there, so nothing changes for them. The firmware queues each CC or note a toggle sent and, on its next pass, applies it to every bank as it does a message from the computer.

</details>

## In the CSV

### Button_Settings

One row per button, 256 rows in bank order and, within a bank, in the order `1, 2, 3, 4, A, B, C, D` (top row of the pedal, then bottom row). Columns:

- `Bank_Number`, `Button_Identifier`
- `Label`: up to 4 characters shown on the display. Empty shows the button identifier. It can hold [live values](09-the-display.md#live-values), `$V` for the button's value or `$N` for a preset's name.
- `On_Label`: optional, up to 4 characters shown in place of `Label` when the selected source is active (see [A label for when it is on](#a-label-for-when-it-is-on)); empty, or the column left out, keeps `Label`. Kept in the second extension area.
- `On_Label_Source`: `Toggle state` (default if empty or missing), `Bank Down held` or `Bank Up held`. When `On_Label` shows; see [Labels for a shift](#labels-for-a-shift). Two bits per button in the second extension area.
- `Light_Mode`: Normal / Reverse / AlwaysOn.
- `Group`: empty, or an exclusive group 1–4 (see [Exclusive groups](#exclusive-groups)).
- `Momentary_Hold`: `Y` for a toggle button that is momentary when held (see [Latch or momentary](#latch-or-momentary)); empty or `N` otherwise.
- `Tempo_Flash`: `Y` for a button whose LED flashes with the beat (see [Tap LED](07-tempo.md#tap-led)); empty or `N` otherwise.
- `Global`: `Y` for a button that takes everything from the same button of `Global_Bank` (see [Global buttons](#global-buttons)); empty or `N` otherwise.
- `Reset_On_Bank`: `Y` for a button that goes back to off when its bank is left (see [Reset on bank change](#reset-on-bank-change)); empty or `N` otherwise.
- `Instant_Press`: `Y` for a button whose short press goes out as it is pressed even with a long or double press list (see [Press at once](#press-at-once)); empty or `N` otherwise. Kept in bit 7 of the label's second character.
- `Reload_When_Lit`: `Y` for a toggle button that, pressed while lit, sends its list again and stays lit (see [Reload when lit](#reload-when-lit)); empty or `N` otherwise. Kept in bit 7 of the label's third character.
- `Off_After_Hold`: `Y` for a button whose plain CCs send their Off value only after a press held past `Long_Press_ms` (see [Off only after a hold](#off-only-after-a-hold)); empty or `N` otherwise. Kept in bit 7 of the label's fourth character.
- Ten command slots, prefixed `A_` to `J_`, each with the fields in [Commands](06-commands.md#command-fields).

Rows are optional here and in `Bank_Naming`: a configuration that only defines the first few banks, including one written for the 8 bank firmware, flashes unchanged and leaves the rest empty. The configurator always shows all 32 banks and writes them all when you save.

### LED modes

`Light_Mode` is one of `Normal`, `Reverse` or `AlwaysOn`, as described under [The light and the label](#the-light-and-the-label).

### LongPress_Settings

Optional. `Bank_Number`, `Button_Identifier`, `Long_Label` (the [label of the long press](#labels-for-the-long-press), up to 4 characters, optional) and the ten command slots: the columns of `Button_Settings` without the label and the light, group and hold ones, which belong to the button. Rows may be missing or in any order; a button without a row has no long press commands and reacts instantly on press.

### DoublePress_Settings

Optional, and laid out exactly like `LongPress_Settings`: the third command list of each button, fired by two quick presses (see [Short, long and double press](#short-long-and-double-press)).

### Combo_Settings

Optional; one row per combination, up to twelve, in any order (see [Two switches together](#two-switches-together)).

| Column | Values | Meaning |
|---|---|---|
| `Switches` | two of 1–4, A–D, such as `3+4` | The pair. The order does not matter. |
| `Bank` | All / 0–31 | The bank it counts in, or `All` for every bank. A combination of the bank showing wins over an `All` one for the same pair. |
| `Run_Bank`, `Run_Button`, `Run_List` | 0–31, 1–4 or A–D, Short / Long / Double | The list it runs, any button's, as a [`Macro`](06-commands.md#macros) names it. |

---

[← Banks](04-banks.md) · [Contents](README.md) · [Commands →](06-commands.md)
