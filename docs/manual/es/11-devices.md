# Plantillas y equipos

[English](../en/11-devices.md) · **Español**

La pedalera habla con un ordenador por USB y con el resto de tu equipo por su toma MIDI OUT. Todo lo que envía un botón sale por las dos; lo que llega por USB puede cambiar de banco, encender LED, pisar pulsadores, fijar el tempo o seguir hacia la salida DIN.

![Por dónde entra y sale el MIDI](../images/midi-routes-es.svg)

Hay configuraciones listas en `python/templates/` que ponen los controles principales de un equipo bajo tus pies sin tener que configurar nada, o casi nada, en el equipo: las Fractal [FM3](#plantilla-para-fractal-audio-fm3), [FM9](#plantilla-para-fractal-audio-fm9) y [AM4](#plantilla-para-fractal-audio-am4), la [Fender Tone Master Pro](#plantilla-para-fender-tone-master-pro), las Line 6 [HX Stomp](#plantilla-para-line-6-hx-stomp), [Helix](#plantilla-para-line-6-helix), [Helix Stadium](#plantilla-para-line-6-helix-stadium) y [POD Go](#plantilla-para-line-6-pod-go), los Neural DSP [Quad Cortex](#plantilla-para-neural-dsp-quad-cortex) y [Nano Cortex](#plantilla-para-neural-dsp-nano-cortex), el [Eventide H90](#plantilla-para-eventide-h90), los Strymon [TimeLine](#timeline), [BigSky](#bigsky), [Volante](#volante) e [Iridium](#iridium), los Meris [Enzo X, LVX y MercuryX](#plantillas-para-meris), el [Hotone Ampero II](#plantilla-para-hotone-ampero-ii), las IK Multimedia [TONEX Pedal y TONEX Board](#plantillas-para-ik-multimedia-tonex), la [Valeton GP-200](#plantilla-para-valeton-gp-200), la [Sonicake Pocket Master y Smart Box](#plantilla-para-sonicake-pocket-master-y-smart-box), las Boss [RC-600](#plantilla-para-boss-rc-600) y [GX-100 y GX-10](#plantilla-para-boss-gx-100-y-gx-10), los pedales [Universal Audio UAFX](#plantilla-para-universal-audio-uafx) y el [Kemper Player](#plantilla-para-kemper-profiler-player), y en el ordenador [MainStage](#apple-mainstage), [Gig Performer](#gig-performer), [Cantabile](#cantabile), [Ableton Live](#ableton-live), los [plugins de Neural DSP](#plugins-de-neural-dsp), la app de rack de guitarra [irio pro](#irio-pro) y cualquier DAW que acepte un [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig); un [pasapáginas](#pasar-página-forscore-onsong-mobilesheets) para forScore, OnSong y MobileSheets y [Zoom](#zoom) para videollamadas, como teclado USB; [OBS Studio](#obs-studio-escenas-grabación-y-emisión), con los LED encendidos por OBS; y, para ningún aparato en concreto, [diez pulsadores momentáneos](#diez-pulsadores-momentáneos). Para usar una, ábrela con **Open a CSV File…** en el configurador y pulsa **Write to pedal**, o desde un terminal:

```bash
.venv/bin/python python/CSV_to_Flash.py python/templates/FM3.csv
```

Cada una la genera un script a partir del mapa MIDI del propio equipo, así que otro canal u otro CC es cambiar una constante y volver a ejecutar el script, como explica cada apartado. O cambia los botones en el configurador como en cualquier otra configuración. Para más de un aparato, mira [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez).

Los mismos mapas MIDI están en `python/lib/devices.json`, que leen los dos configuradores: **Device** en un comando elige uno de ellos por su nombre, y un CC ya escrito muestra su nombre, como explica [El configurador](03-the-configurator.md#desde-el-mapa-midi-de-un-equipo). Debajo, **More devices** ofrece 589 más de [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi), guardados en `python/lib/openmidi.json` y sin comprobar con sus manuales. Un equipo que no está en ninguno de los dos son unas pocas líneas en `devices.json`.

## Tu equipo: varios aparatos a la vez

Casi todos los equipos tienen más de un aparato: un modelador y un delay, un ampli y un looper, un programa en el ordenador y un pedal en el suelo. **Start from Your Rig…** en el menú File del configurador de escritorio, y **Your rig** en [el navegador](14-in-the-browser.md#abrir-una-configuración), hacen una configuración para hasta cuatro de ellos a partir de sus plantillas. Elige primero el aparato principal y luego los demás, cada uno con el canal MIDI que tiene puesto:

- **La plantilla del aparato principal es la configuración**: sus presets en los bancos, su looper y sus pulsadores, con todo lo que envía pasado a su canal.
- **Cada uno de los demás trae el banco de su plantilla que lo controla**, sus pulsadores, su looper o sus pistas, en su propio canal y con su nombre en la línea de información. Va a un banco que la plantilla principal deja vacío o, si no hay ninguno, en lugar del último banco de presets del aparato principal. Si la plantilla principal sigue un setlist, el banco se añade al final, para que Bank Up y Down lleguen a él. El afinador de un Pocket Master, en A y B a la vez, necesita otro banco libre; si no lo hay se queda fuera, y el asistente lo dice.
- **Changes preset with the banks** (cambia de preset con los bancos), marcado, hace que otro aparato siga al principal: entrar en un banco que carga el programa 5 del aparato principal carga también su programa 5. Guarda en cada aparato el sonido que necesita cada canción con el mismo número. Las plantillas principales que no cargan ningún programa al entrar, como la del Kemper Player, no tienen nada que seguir, y el asistente lo dice.
- **Dos aparatos no pueden compartir canal**: todo sale por USB y por DIN a la vez, así que el canal es lo que los distingue.

Al terminar, el configurador dice qué poner en cada aparato: su canal y lo que necesita su plantilla, que los aparatos DIN se encadenan del MIDI THRU de uno al MIDI IN del siguiente, y qué aparatos escuchan todos los canales de fábrica, como el Ampero II y la GP-200, y necesitan uno propio. El resultado es una configuración nueva, para cambiarla a tu gusto y guardarla con tu nombre. Un solo aparato en el canal 1 abre su plantilla tal cual.

Desde un terminal, [Rig.py](13-command-line-tools.md#rig-una-configuración-para-tus-aparatos) hace lo mismo.

## Plantilla para Fractal Audio FM3

**`python/templates/FM3.csv`** está lista para grabar y manejar una Fractal Audio FM3 por la salida DIN, y debería valer también para una Axe-Fx III, que se configura igual; la [FM9](#plantilla-para-fractal-audio-fm9) y la [AM4](#plantilla-para-fractal-audio-am4) tienen la suya. Conecta el MIDI OUT de la pedalera al MIDI IN de la FM3 y alimenta la pedalera por USB.

| Bancos | Botones |
|---|---|
| 0–29, `P000`–`P029` | Al entrar en el banco se carga el preset de la FM3 con el mismo número. 1 2 3 4 A B son las escenas 1–6, C enclava el afinador y D marca el tap tempo |
| 30, `LOOP` | Looper: Record, Play/Stop, Undo, Once, Reverse, Half Speed, y luego afinador y tap |
| 31, `FX` | Activa y desactiva Drive 1, Compressor 1, Phaser 1, Chorus 1, Delay 1, Reverb 1, Wah 1 y Pitch 1 |

Bank Up / Down recorren los presets, y una pulsación larga salta diez. Los botones de escena forman un grupo exclusivo, así que el LED y la pantalla muestran la última escena elegida; pisar otra vez la que está encendida la apaga sin enviar nada. Los pedales de expresión son External 1 y 2, para asignarlos como modificador a cualquier parámetro.

La FM3 viene sin ningún CC MIDI asignado, así que en la FM3, en **SETUP > MIDI/Remote**, pon su canal MIDI en 1 y asigna:

| Página | Función | CC |
|---|---|---|
| Other | Tempo Tap | 14 |
| Other | Tuner | 15 |
| Other | Scene Select | 34 |
| External | External 1, External 2 | 16, 17 |
| Looper | Record, Play, Undo, Once, Reverse, Half Speed | 20–25 |
| Bypass | Drive 1, Compressor 1, Phaser 1, Chorus 1, Delay 1, Reverb 1, Wah 1, Pitch 1 | 40–47 |

Para usar otros números, u otro canal, cambia las constantes al principio de `python/make_fm3_template.py` y vuelve a ejecutarlo, o edita los botones en el configurador. Los presets por encima del 29, o de los bancos B a D de la FM3, necesitan un Program Change con `BankSelect_(PC)` a 128 veces el banco de la FM3 y `BankSelectHighByte_(PC)` a `Y`, para que el CC#0 lleve el banco.

## Plantilla para Fractal Audio FM9

**`python/templates/FM9.csv`** es la plantilla de la FM3 para una FM9 (manual para el firmware 3): los mismos bancos y botones, y los mismos CC, así que la tabla de arriba es lo que hay que asignar en **SETUP > MIDI/Remote**, y una FM3 y una FM9 pueden compartir configuración. Dos diferencias:

- Al entrar en los bancos 0–29 se envía un CC#0 0 antes del Program Change, porque la FM9 tiene 512 presets en cuatro bancos de 128, CC#0 0–3. Para tocar los presets de otro, cambia `PRESET_BANK` al principio de `python/make_fm9_template.py` y vuelve a ejecutarlo.
- La FM9 tiene ocho escenas: 1 2 3 4 A B son las escenas 1–6, y una pulsación larga de A o B elige la escena 7 u 8.

El menú **Device** del configurador la lista como FM9, pero una configuración abierta de un archivo sale nombrada como FM3, porque los números son los mismos. Probada en la pedalera y en la pedalera simulada: cada botón envía lo que dicen las tablas. Aún no probada con una FM9.

## Plantilla para Fractal Audio AM4

**`python/templates/AM4.csv`** está lista para grabar y manejar una Fractal Audio AM4 (manual 1.0.2). La AM4 tiene cuatro bloques por preset, cuatro escenas y no tiene looper. Conecta el MIDI OUT de la pedalera al MIDI IN de la AM4.

| Bancos | Botones |
|---|---|
| 0–25, `BK A`–`BK Z` | Los bancos de la AM4: 1 2 3 4 cargan los presets A1–A4 a Z4, Program Change 0–103, y A B C D son las escenas 1–4. Los dos son grupos exclusivos, así que los botones encendidos son el preset y la escena que suenan |
| 31, `FX` | FX 1–4 activados y desactivados, el canal A o B del bloque de ampli, el afinador y el tap |

La AM4 tampoco trae ningún CC MIDI asignado: en **SETUP > MIDI/Remote**, pon su canal en 1 y asigna Tap Tempo 14, Tuner 15, External 1 y 2 16 y 17, Scene Select 34, FX 1–4 Bypass 40–43 y Amp Channel 48, los números de la plantilla de la FM3 donde la función es la misma. FX 1–4 son las posiciones, con el bloque que haya en cada una, así que conviene renombrar las etiquetas `FX1`–`FX4` según lo que pongan ahí tus presets. Probada en la pedalera y en la pedalera simulada: cada botón envía lo que dicen las tablas. Aún no probada con una AM4.

## Plantilla para Line 6 HX Stomp

**`python/templates/HX_Stomp.csv`** está lista para grabar y manejar una Line 6 HX Stomp por la salida DIN. Conecta el MIDI OUT de la pedalera al MIDI IN de la HX Stomp y alimenta la pedalera por USB.

| Bancos | Botones |
|---|---|
| 0–29, `01A`–`10C` | Al entrar en el banco se carga el preset de la HX Stomp con el mismo nombre, de 01A a 10C. 1 2 3 son los snapshots 1–3, 4 abre y cierra el afinador, A B C pisan FS1–FS3 y D marca el tap tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play/Stop, Half Speed, Play Once, Undo, Reverse, y luego tap |
| 31, `FS` | FS1–FS5, snapshot anterior y siguiente, y el afinador |

Bank Up / Down recorren los presets, y una pulsación larga salta diez. Los botones de snapshot forman un grupo exclusivo, así que el LED y la pantalla muestran el último snapshot elegido; pisar otra vez el que está encendido lo apaga sin enviar nada. FS1–FS5 funcionan como si pisaras el pulsador de la HX Stomp en modo Stomp, así que activan lo que tenga asignado, y los pedales de expresión mueven los controladores EXP 1 y EXP 2 de la HX Stomp.

La HX Stomp tiene un mapa MIDI fijo, así que no hay que asignar nada: en **Global Settings > MIDI/Tempo**, pon el MIDI Base Channel en 1 y activa MIDI PC Receive. La plantilla envía:

| Función | CC | Valores |
|---|---|---|
| EXP 1, EXP 2 | 1, 2 | los pedales |
| FS1–FS5 | 49–53 | 127 y 0, cada uno una pisada |
| Looper Record / Overdub | 60 | 127 graba, 0 sobregraba |
| Looper Play / Stop, Play Once, Undo | 61, 62, 63 | |
| Tap Tempo | 64 | 127, solo al pisar |
| Looper Reverse, Half Speed | 65, 66 | |
| Tuner | 68 | |
| Snapshot | 69 | 0–2 snapshots 1–3, 8 siguiente, 9 anterior |

Para usar otro canal, cambia `CHANNEL` al principio de `python/make_hx_stomp_template.py` y vuelve a ejecutarlo, o edita los botones en el configurador. Los presets por encima de 10C necesitan un Program Change con el número del preset, de 0 a 125.

## Plantilla para Line 6 Helix

**`python/templates/Helix.csv`** está lista para grabar y manejar una Line 6 Helix Floor o Helix LT, que comparten mapa MIDI (manuales de usuario, firmware 3.80). Conecta el MIDI OUT de la pedalera al MIDI IN de la Helix.

| Bancos | Botones |
|---|---|
| 0–29, `01A`–`08B` | Al entrar en el banco se carga el preset con el mismo nombre, de 01A a 08B, del setlist en que esté la Helix. 1 2 3 4 A B son los snapshots 1–6, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play / Stop, Half Speed, Play Once, Undo, Reverse, y luego tap |
| 31, `FS` | FS1–FS4 en la fila de arriba y FS7–FS10 en la de abajo, colocados como en la Helix |

Los botones de snapshot forman un grupo exclusivo, como en la HX Stomp. Los botones de pulsador actúan como si pisaras los de la Helix, en el modo en que esté. En **Global Settings > MIDI/Tempo**, pon el MIDI Base Channel en 1 y activa MIDI PC Receive. La plantilla envía:

| Función | CC | Valores |
|---|---|---|
| EXP 1, EXP 2 | 1, 2 | los pedales |
| FS1–FS5, FS7–FS11 | 49–53, 54–58 | 127 y 0, cada uno una pisada; FS6 es MODE |
| Looper Record / Overdub | 60 | 127 graba, 0 sobregraba |
| Looper Play / Stop, Play Once, Undo | 61, 62, 63 | |
| Tap Tempo | 64 | 127, solo al pisar |
| Looper Reverse, Half Speed | 65, 66 | |
| Tuner | 68 | |
| Snapshot | 69 | 0–5 snapshots 1–6; 6 y 7 son los snapshots 7 y 8, 8 siguiente, 9 anterior |

La plantilla no los usa pero están en el diccionario de equipos: FS5 y FS11, el interruptor de punta del EXP (59), el bloque Looper (67), el pulsador MODE (71), el preset anterior y el siguiente (72 con 0 y 127) y EXP 3 (3, solo Helix Floor). Un setlist es un CC#32 antes del Program Change, 0 para FACTORY 1: pon `BankSelect_(PC)` en las listas de entrada de los bancos.

## Plantilla para Line 6 Helix Stadium

**`python/templates/Helix_Stadium.csv`** está lista para grabar y manejar una Line 6 Helix Stadium o Stadium XL, según la página MIDI de su manual. Su mapa no es el de la Helix: no hay ningún CC que pise un pulsador, y el afinador y el looper tienen otros números. Conecta el MIDI OUT de la pedalera al MIDI IN de la Stadium.

| Bancos | Botones |
|---|---|
| 0–29, `1A`–`8B` | Al entrar en el banco se carga el preset de usuario con el mismo nombre, con un CC#32 1 antes del Program Change. 1 2 3 4 A B son los snapshots 1–6, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | El bloque Looper encendido y apagado, Record, Overdub, Play / Stop, Play Once, Undo, Half Speed y Reverse; una pulsación larga en Undo borra el loop |
| 31, `MODE` | El modo de los pulsadores, Stomp A, Stomp B, Preset o Snapshot, como grupo exclusivo; después preset anterior y siguiente, snapshot anterior y siguiente |

La Stadium tiene dos canales MIDI, en **Global Settings > MIDI**: la plantilla envía por el Global MIDI Channel, el 1. Los CC que aprendas en los bloques van por el otro, Bypass/Ctrl, el 2 de fábrica, para cualquier botón en el configurador. La plantilla envía:

| Función | CC | Valores |
|---|---|---|
| Bank Select antes de cada preset | 32 | 1: User Presets 1A–32D; 2, 3 y 4 los 128 siguientes cada uno |
| EXP 1, EXP 2 | 1, 2 | los pedales |
| Un botón del panel superior | 9 | 34 abre y cierra el afinador, 12 y 13 el preset anterior y el siguiente |
| Modo de los pulsadores | 37 | 0 Stomp A, 1 Stomp B, 2 Preset, 3 Snapshot |
| Looper Clear, Undo / Redo | 52, 53 | 127, solo al pisar |
| Looper Half Speed, Reverse | 54, 55 | 127 activa, 0 desactiva |
| Looper Record / Overdub | 58 | 127 graba, 0 sobregraba |
| Looper Play / Stop | 59 | 127 reproduce, 0 para |
| Looper Play Once | 60 | 127, solo al pisar |
| Bloque Looper | 62 | 127 encendido, 0 apagado |
| Tap Tempo | 64 | 127, solo al pisar |
| Snapshot | 69 | 0–7 snapshots 1–8, 8 siguiente, 9 anterior |

Para cargar otra carpeta, cambia `FOLDER` al principio de `python/make_helix_stadium_template.py` y vuelve a ejecutarlo.

## Plantilla para Line 6 POD Go

**`python/templates/POD_Go.csv`** es para una Line 6 POD Go o POD Go Wireless, según su manual de usuario (firmware 2.50). La POD Go solo recibe MIDI por su puerto USB, y ese puerto es de dispositivo, como el de la pedalera: dos dispositivos no pueden hablar entre sí por USB. Pon entre ellas una caja USB MIDI host con entrada DIN: el MIDI OUT de la pedalera a la caja, y la toma USB A de la caja a la POD Go. También funciona a través de un ordenador, que lleve el puerto USB de la pedalera al de la POD Go.

| Bancos | Botones |
|---|---|
| 0–29, `01A`–`08B` | Al entrar en el banco se carga el preset con el mismo nombre. 1 2 3 4 son los snapshots 1–4, A y B pisan FS1 y FS2, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | Looper: Record, Overdub, Play / Stop, Half Speed, Play Once, Undo, Reverse, y luego tap |
| 31, `FS` | FS1–FS8; FS7 y FS8 son los pulsadores de la toma EXP 2 de la POD Go |

En **Global Settings > MIDI/Tempo**, pon el MIDI Channel en 1 y activa Tx/Rx MIDI PC. Los CC son los de la HX Stomp, más arriba, con FS1–FS8 en 49–56 y los snapshots 1–4 en el CC 69 con 0–3.

## Plantilla para Neural DSP Quad Cortex

**`python/templates/Quad_Cortex.csv`** está lista para grabar y manejar un Neural DSP Quad Cortex por la salida DIN. Conecta el MIDI OUT de la pedalera al MIDI IN del Quad Cortex y alimenta la pedalera por USB.

| Bancos | Botones |
|---|---|
| 0–29, `P000`–`P029` | Al entrar en el banco se carga el preset con el mismo número del setlist My Presets. 1 2 3 4 A B son las escenas A–F, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | Looper X: Record / Overdub, Play / Stop, Undo / Redo, la vista del Looper X, One Shot, Half Speed, Reverse y tap |
| 31, `FS` | Los pulsadores A–H, colocados como en el Quad Cortex: A–D en la fila de abajo, E–H en la de arriba |

Bank Up / Down recorren los presets, y una pulsación larga salta diez. Los botones de escena forman un grupo exclusivo, así que el LED y la pantalla muestran la última escena elegida; pisar otra vez la que está encendida la apaga sin enviar nada. Los botones de pulsador actúan como si pisaras los del Quad Cortex, así que conmutan lo que tengan asignado en el modo en que esté, y los pedales de expresión mueven su Expression Pedal 1 y 2. El botón 4 del banco del looper abre la vista del Looper X con una pulsación y la cierra con la siguiente; One Shot, Half Speed y Reverse se encienden mientras están activos, contando desde que se abrió el looper.

El Quad Cortex tiene un mapa MIDI fijo, así que no hay que asignar nada: en **Settings > Device > MIDI**, pon su MIDI Channel en 1, u OMNI. La plantilla envía, según el manual del Quad Cortex (CorOS 4.2.0):

| Función | CC | Valores |
|---|---|---|
| Bank Select antes de cada preset | 0, 32 | 0 y 1: presets 0–127 de My Presets |
| Expression Pedal 1, 2 | 1, 2 | los pedales |
| Pulsadores A–H | 35–42 | 127 y 0, cada uno una pisada |
| Escena | 43 | 0–5, escenas A–F |
| Tap Tempo | 44 | 127, solo al pisar |
| Afinador | 45 | 127 abre, 0 cierra |
| Vista del Looper X | 48 | 127 abre, 0 cierra |
| Looper X One Shot, Half Speed, Reverse | 50, 51, 55 | 127, cada uno un cambio |
| Looper X Record / Overdub, Play / Stop, Undo / Redo | 53, 54, 56 | 127, solo al pisar |

Para usar otro canal, u otro setlist, cambia `CHANNEL` o `SETLIST` al principio de `python/make_quad_cortex_template.py` y vuelve a ejecutarlo: `SETLIST` es el LSB del Bank Select, 0 para Factory Presets, 1 para My Presets y de 2 a 12 para los setlists del usuario. Las escenas G y H son el CC 43 con 6 y 7, para cualquier botón en el configurador.

El **Quad Cortex Mini** tiene el mismo mapa MIDI, con tomas TRS MIDI de 3,5 mm de tipo A en vez de DIN: le sirve la misma plantilla con un adaptador de DIN a TRS tipo A. Como tiene cuatro pulsadores, los pulsadores A–D de la plantilla son la Page I del Mini y E–H su Page II.

## Plantilla para Neural DSP Nano Cortex

**`python/templates/Nano_Cortex.csv`** está lista para grabar y manejar un Neural DSP Nano Cortex con NanOS 2.1 o posterior, según los CC de entrada de su manual; NanOS 2.0 solo atendía Program Changes.

El Nano Cortex recibe MIDI por su toma EXP/MIDI, una entrada TRS MIDI de tipo A. El MIDI OUT de la pedalera es una toma DIN, así que hace falta un adaptador o cable **de DIN a TRS tipo A**: la punta desde el pin 5 del DIN, el anillo desde el pin 4 y la malla desde el pin 2. Dos cosas dejan al Nano Cortex sordo a cualquier controlador, y son lo que hay detrás de los hilos del foro de Neural DSP en que "el controlador no envía nada":

- la toma puesta en Expression Pedal. Ponla en MIDI en los ajustes de la app; la toma deja entonces de admitir un pedal de expresión, y los de la pedalera mueven la expresión del Nano Cortex por MIDI;
- un adaptador de tipo B, que lleva la punta y el anillo al revés. Los de tipo A y tipo B parecen iguales: comprueba cuál tienes.

Si aun así no oye nada, conecta primero el USB de la pedalera a un ordenador con un monitor MIDI para ver lo que envía, y luego prueba con un cable y un adaptador cortos en la salida DIN.

| Bancos | Botones |
|---|---|
| 0–30, `P01`–`P31` | Al entrar en el banco se cargan los presets 1 a 31, Program Change 0 a 30. 1 conmuta la captura, 2 3 4 A B los slots de efecto FX 1–5, C abre y cierra el afinador, D marca el tap tempo |
| 31, `SLOT` | Todos los slots encendidos y apagados: Gate, Capture, Cab y FX 1–5 |

Pon el canal MIDI del Nano Cortex en 1. La plantilla envía:

| Función | CC | Valores |
|---|---|---|
| Expresión | 1 | los dos pedales |
| Gate, Capture, Cab | 34, 35, 36 | 127 encendido, 0 apagado |
| Slots FX 1–5 | 37–41 | 127 encendido, 0 apagado |
| Tap Tempo | 42 | 127, solo al pisar |
| Afinador | 43 | 127 abre, 0 cierra |

Los botones de los slots se encienden según lo último que envió la pedalera, no según el preset: un preset que se carga con un slot apagado deja su botón encendido hasta que lo pises. Los presets 32 a 64 son los Program Change 31 a 63, para cualquier botón en el configurador.

## Plantilla para Eventide H90

**`python/templates/H90.csv`** está lista para grabar y manejar un Eventide H90 por la salida DIN. Conecta el MIDI OUT de la pedalera al MIDI IN del H90 y alimenta la pedalera por USB.

| Bancos | Botones |
|---|---|
| 0–30, `P001`–`P031` | Al entrar en el banco se carga el Program 1 a 31 de la Playlist actual. 1 y 2 activan y desactivan el Preset A y el Preset B, 3 el Program entero, 4 A B son los HotSwitches 1–3, C abre y cierra el afinador, D marca el tap tempo |
| 31, `PERF` | PERFORM 1–6, los Performance Parameters del Program, y afinador y tap |

El H90 cambia cada uno de estos con un valor de 64 o más, esté como esté, así que cada pulsación envía 127 y el LED solo se va alternando: puede quedar desfasado del H90 tras cargar un Program. Los pedales de expresión mueven el HotKnob del Program y su ganancia de salida.

El H90 viene sin ningún CC MIDI asignado, así que en **System > MIDI** pon su canal MIDI en 1 y, en **Global Control**, asigna:

| Global Control | CC |
|---|---|
| P HotKnob, P Out Gain | 16, 17 (los pedales de expresión) |
| P Act/Byp, A Act/Byp, B Act/Byp | 20, 21, 22 |
| HS1, HS2, HS3 | 23, 24, 25 |
| Tuner, Tap Tempo | 26, 27 |
| PERFORM 1–6 | 40–45 |

El H90 cuenta los Program Change desde 1 de fábrica, así que el primero de la plantilla, el PC 0, es el que el H90 muestra como PC 1. Si cada banco carga el Program de al lado del que dice su nombre, cambia **PC Offset** en System > MIDI. Para usar otros números, cambia las constantes al principio de `python/make_h90_template.py` y vuelve a ejecutarlo.

## Plantillas para Strymon

Cuatro plantillas para los pedales MIDI de Strymon, cada una con el mapa MIDI propio del pedal, así que no hay que asignar nada en él. Cada una carga un preset por banco, los 30 primeros más o menos; el Strymon cuenta sus presets en bancos MIDI de 128, así que un preset por encima del 127 lleva un Program Change con `BankSelect_(PC)` a 128 por el banco MIDI y `BankSelectHighByte_(PC)` a `Y`, que envía el CC#0 con el banco, como piden los manuales.

Un Strymon carga los presets activos, así que su botón de bypass se enciende mientras está **en bypass**. El tap es el Remote Tap, CC 93, enviado solo al pisar.

### TimeLine

**`python/templates/TimeLine.csv`**, según el manual del TimeLine, rev H. Conecta el MIDI OUT de la pedalera al MIDI IN del TimeLine y, en sus Globals, pon MIDI Channel en 1 y activa MIDI Continuous Controllers y MIDI Patch Change.

| Bancos | Botones |
|---|---|
| 0–29, `00A`–`14B` | Al entrar en el banco se carga el preset con el mismo nombre. 1 pone el bypass, 2 activa Infinite Repeats, D marca el tap tempo |
| 30, `LOOP` | El looper: Record, Play, Stop, Undo, Redo, Reverse, Half Speed y tap |
| 31, `FS` | Los pulsadores A y B del TimeLine, el Pre/Post del looper, bypass, repeticiones infinitas y tap |

| Función | CC | Valores |
|---|---|---|
| Bypass | 102 | 0 bypass, 127 activo |
| Infinite Repeats | 97 | 127 activo, 0 apagado |
| Looper Stop, Play, Record, Undo, Redo | 85, 86, 87, 89, 90 | cualquier valor |
| Looper Reverse, Half Speed, Pre/Post | 94, 95, 96 | cualquier valor lo cambia |
| Pulsadores A y B | 80, 82 | 0 al pisar, 127 al soltar, el "down=0 up=127" del manual |
| Pedal de expresión 1, 2 | 100, 14 | la expresión del TimeLine, y Mix |

### BigSky

**`python/templates/BigSky.csv`**, según el manual del BigSky, rev D. Se prepara como el TimeLine.

| Bancos | Botones |
|---|---|
| 0–30, `00A`–`10A` | Al entrar en el banco se carga el preset con el mismo nombre. 1 pone el bypass, 2 sostiene la reverb mientras está pisado, 3 la deja sostenida, D marca el tap tempo |
| 31, `FS` | Los pulsadores A, B y C del BigSky, bypass, sostenido y tap |

El sostenido es el Press/Hold switch del BigSky, CC 97: que sea infinito o congele depende del ajuste del preset. Los pulsadores A, B y C son los CC 80, 82 y 81, enviados como los del TimeLine; el bypass es el CC 102, y los pedales de expresión son la expresión del BigSky, CC 100, y Mix, CC 15.

### Volante

**`python/templates/Volante.csv`**, según el manual del Volante, rev E. Conecta el MIDI OUT de la pedalera al MIDI IN del Volante; de fábrica escucha en el canal 1.

| Bancos | Botones |
|---|---|
| 0–29, `P000`–`P029` | Al entrar en el banco se carga el preset con el mismo número; del 0 al 7 son los ocho de los botones del Volante. 1 pone el bypass, 2 invierte, 3 pausa con rampa, 4 sostiene el eco, oscilando, mientras está pisado, D marca el tap tempo |
| 30, `SOS` | El looper SOS: activar y desactivar el modo SOS, Record / Splice / Clear, Exit, invertir, pausa y tap |
| 31, `HEAD` | Las cuatro cabezas de reproducción, eco y reverb activos o no, y tap |

| Función | CC | Valores |
|---|---|---|
| Cabezas de reproducción 1–4 | 21–24 | 127 activa, 0 apagada |
| SOS mode, Pause (ramp), Reverse, Infinite Hold | 41, 43, 44, 45 | 127 activo, 0 apagado |
| SOS Record / Splice / Clear, Exit SOS Looper | 49, 50 | cualquier valor |
| Echo, Reverb | 78, 79 | 127 activo, 0 apagado |
| Bypass | 102 | 0 bypass, 127 activo |
| Pedal de expresión 1, 2 | 100, 12 | la expresión del Volante, y Echo Level |

Los botones de cabezas, eco y reverb empiezan apagados, tenga el preset lo que tenga activo.

### Iridium

**`python/templates/Iridium.csv`**, según el manual del Iridium, rev D. El Iridium no tiene conector DIN: su MIDI entra por la toma EXP, con el cable MIDI EXP de Strymon o cualquier adaptador MIDI TRS desde el MIDI OUT de la pedalera. Pon antes la toma en modo Digital: enciende el Iridium con FAV pisado y gira LEVEL hasta que el LED ON se ponga azul. De fábrica escucha en el canal 1.

| Bancos | Botones |
|---|---|
| 0–31, `P000`–`P031` | Al entrar en el banco se carga el preset con el mismo número; el 0 es el de FAV. 1 2 3 eligen el ampli, Round, Chime o Punch, A B C la sala, pequeña, mediana o grande, y D pone el bypass |

Los botones de ampli y de sala forman dos grupos exclusivos, así que los LED muestran la última elección; empiezan apagados, porque no se sabe la del preset. El ampli es el CC 19 con 1 a 3, el tamaño de sala el CC 18 con 1 a 3, el bypass el CC 102. Los pedales de expresión son el pedal de volumen del Iridium, CC 7, y Drive, CC 13.

## Plantillas para Meris

**`python/templates/Enzo_X.csv`**, **`LVX.csv`** y **`MercuryX.csv`**, para los Meris X, según sus manuales (v1.5.1, el del MercuryX v1.5), con su propio mapa MIDI, así que no hay que asignar nada en ellos. Conecta el MIDI OUT de la pedalera al MIDI IN del Meris y, en sus Globals, pon MIDI CHANNEL en 1.

| Bancos | Botones |
|---|---|
| 0–16, `P01`–`P97` | Seis presets por banco, dos de los bancos de tres del Meris: 1, 2, 3 arriba y A, B, C abajo, cada uno un Program Change; el banco 16 tiene los presets 97–99 y, en A, B y C, los tres favoritos (`FAV1`–`FAV3`, PC 100–102). 4 hace bypass y, mantenido, abre el afinador. D marca el tempo; en el MercuryX, que no admite tap por MIDI, D es el Hold Modifier, mientras se pisa |
| 31, `CTL` | Bypass, el Hold Modifier mientras se pisa, el afinador y tap; en el LVX, Record / Overdub, Play / Stop, FX1 y FX2 del looper en A, B, C y 4 |

Los bancos 17–30 están vacíos: Bank Down desde el banco 0 va directo a `CTL`.

| Función | CC | Valores |
|---|---|---|
| Bypass | 14 | 0 hace bypass, 127 lo activa |
| Tap | 99 | 127, solo al pisar (Enzo X y LVX) |
| Afinador | 117 | 127, cada pisada lo abre o lo cierra |
| Hold Modifier | 118 | 127 al pisar, 0 al soltar, como piden los manuales |
| Looper del LVX: Record / Overdub, Play / Stop, FX1, FX2 | 100–103 | 127 |
| Pedal de expresión 1, 2 | 4, y 60 en el Enzo X o 1 | la expresión del Meris, y Mix |

El botón de bypass se enciende mientras el Meris está **en bypass**, y empieza apagado, dando el Meris por activado: si estaba en bypass, la primera pisada lo activa. Los botones de preset solo parpadean: la pantalla del Meris dice qué preset suena. Probadas en la pedalera simulada; todavía no con un Meris.

Los Meris no responden a ninguna petición documentada de su preset o su estado, así que con ellos no hay diálogo en las dos direcciones como con un Kemper o una GT-1000.

## Plantilla para Hotone Ampero II

**`python/templates/Ampero_II.csv`** está lista para grabar y manejar un Hotone Ampero II, según su MIDI Control Information List (firmware V1.0.2). Conecta el MIDI OUT de la pedalera al MIDI IN del Ampero II; de fábrica escucha en todos los canales, Omni, tanto por MIDI IN como por USB.

| Bancos | Botones |
|---|---|
| 0–29, `01-1`–`08-2` | Al entrar en el banco se carga el patch con el mismo nombre. 1 2 3 4 son las escenas 1–4, A y B los slots de efecto de FS1 y FS2, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | El looper: su menú, Record / Overdub, Play / Stop, Undo / Redo, Clear, Half Speed y Reverse, encendidos mientras están activos, y tap |
| 31, `FS` | El menú de la caja de ritmos y su Play / Stop, el afinador, el bypass, encendido mientras está en bypass, y los slots de efecto de FS1–FS4 |

| Función | CC | Valores |
|---|---|---|
| Patch Volume, Expression Pedal (EXP 3) | 7, 11 | los pedales de expresión; el volumen va de 0 a 100 |
| Escena | 25 | 1–4 |
| Menú de la caja de ritmos, Play / Stop | 36, 37 | 127 activo, 0 apagado |
| Afinador, menú del looper | 60, 62 | 127 activo, 0 apagado |
| Looper Rec / Overdub, Undo / Redo, Clear | 63, 67, 68 | 127, solo al pisar |
| Looper Play / Stop | 64 | 127 reproduce, 0 para |
| Looper Speed, Playback | 65, 66 | 0 media velocidad, al revés; 127 vuelve a lo normal |
| Tap Tempo | 76 | 127, solo al pisar |
| Engage / Bypass | 78 | 0 bypass analógico, 2 activo |
| FS 1–4 Effect Slot | 79–82 | 127, luego 0 |

Un patch por encima del 128 lleva un Program Change con `BankSelect_(PC)` a 128 y `BankSelectHighByte_(PC)` a `Y`, 256 por encima del 256, que envía el CC#0 con 1 o 2. El Ampero II Stomp y el Stage tienen mapas propios, con tres y cinco patches por banco y cinco escenas, así que los nombres de los patches no coincidirían.

## Plantillas para IK Multimedia TONEX

La TONEX Pedal y la TONEX Board tienen cada una su mapa MIDI, según sus manuales de usuario. La TONEX ONE+ tiene los CC de la Pedal en una toma TRS MIDI de 3,5 mm de tipo A, con un adaptador de DIN a TRS tipo A, y 20 presets; la TONEX ONE y la TONEX Plug no tienen MIDI.

### TONEX Pedal

**`python/templates/TONEX_Pedal.csv`** está lista para grabar y manejar una TONEX Pedal (manual 1.6.22). Conecta el MIDI OUT de la pedalera a su MIDI IN y pon su MIDI CH en 1.

| Bancos | Botones |
|---|---|
| 0–30, `00A`–`10A` | Al entrar en el banco se carga el preset con el mismo nombre, Program Change 0 a 30. 1 pone el preset en bypass, encendido mientras lo está; 2 3 4 A B conmutan la puerta de ruido, el compresor, la modulación, el delay y la reverb; C abre y cierra el afinador, D marca el tap tempo |
| 31, `NAV` | Banco anterior y siguiente, preset anterior y siguiente, bypass, afinador y tap |

| Función | CC | Valores |
|---|---|---|
| Expresión, Gain | 11, 102 | los pedales |
| Preset encendido / bypass | 12 | 127 encendido, 0 en bypass |
| Gate, Compressor, Modulation, Delay, Reverb | 14, 18, 32, 2, 75 | 127 encendido, 0 apagado |
| Afinador | 9 | 127 abre, 0 cierra |
| Tap Tempo | 10 | 127, solo al pisar |
| Preset anterior, siguiente; banco anterior, siguiente | 86, 87, 89, 90 | 127, solo al pisar |

No va ningún Bank Select antes de los Program Change: la TONEX Pedal arranca en sus primeros 128 presets, de 00A a 42B, y su CC#32, que enviaría un Bank Select, conmuta la modulación. Los presets desde 42C necesitan antes un CC#0 1, un comando CC en el botón antes del Program Change.

### TONEX Board

**`python/templates/TONEX_Board.csv`** está lista para grabar y manejar una TONEX Board (manual 1.1.0). Conecta el MIDI OUT de la pedalera a su MIDI IN y pon su canal MIDI en 1.

| Bancos | Botones |
|---|---|
| 0–30, `01A`–`11A` | Al entrar en el banco se carga el preset con el mismo nombre del setlist 01, con un CC#0 0 antes del Program Change. 1 2 3 son las escenas A–C, 4 abre y cierra el afinador, A B C pisan los pulsadores A–C, D marca el tap tempo |
| 31, `MODE` | El modo, Preset, Scene o Stomp, como grupo exclusivo; el afinador; el modo anterior y el siguiente; tap |

| Función | CC | Valores |
|---|---|---|
| Setlist, antes de cada preset | 0 | 0–11, setlists 01–12 |
| Pulsadores A, B, C | 35, 36, 37 | 127, cada uno una pisada |
| Escena | 39 | 0–2, escenas A–C |
| Afinador | 41 | 127 abre, 0 cierra |
| Modo | 43 | 0 Preset, 1 Scene, 2 Stomp |
| Modo anterior, siguiente | 44 | 0, 127 |
| Tap Tempo | 45 | 127, solo al pisar |

La Board no tiene ningún CC para un pedal de expresión, así que la plantilla pone los dos pedales en `Speed`, que no envía nada: conecta los pedales de expresión a la propia Board. Para usar otro setlist, cambia `SETLIST` al principio de `python/make_tonex_board_template.py` y vuelve a ejecutarlo.

## Plantilla para Valeton GP-200

**`python/templates/GP-200.csv`** está lista para grabar y manejar una Valeton GP-200, según su MIDI Control Information List (firmware V1.7.4). Conecta el MIDI OUT de la pedalera al MIDI IN de la GP-200; de fábrica escucha en todos los canales, Omni, tanto por MIDI IN como por USB.

| Bancos | Botones |
|---|---|
| 0–29, `01A`–`08B` | Al entrar en el banco se carga el patch 01-A a 08-B. 1 2 3 4 A B conmutan los módulos de distorsión, ampli, modulación, delay, reverb y wah, C abre y cierra el afinador, D marca el tap tempo |
| 30, `LOOP` | El looper encendido y apagado, Record, Play / Stop, Auto Record, Half Speed y Reverse, encendidos mientras están activos, Delete, y luego tap |
| 31, `CTRL` | CTRL 1–8 |

| Función | CC | Valores |
|---|---|---|
| Bank Select antes de cada patch | 0 | 1: patches 01-A a 32-D; 0 para 33-A a 64-D |
| Patch Volume, EXP 1 | 7, 11 | los pedales, 0–100 |
| DST, AMP, MOD, DLY, RVB, WAH | 49, 50, 54, 55, 56, 57 | 127 encendido, 0 apagado |
| Afinador, Looper | 58, 59 | 127 encendido, 0 apagado |
| Looper Record, Auto Record, Delete | 60, 61, 65 | 127, solo al pisar |
| Looper Play / Stop | 62 | 127 reproduce, 0 para |
| Looper Speed, Direction | 63, 64 | 0 media velocidad, al revés; 127 vuelve a lo normal |
| CTRL 1–4, 5–8 | 69–72, 76–79 | 127 y 0 |
| Tap Tempo | 75 | 127, solo al pisar |

Los valores del Bank Select van al revés de lo que se esperaría, 1 para los primeros 128 patches; la plantilla lo envía con cada patch. La GP-200LT tiene el mismo mapa, sin CTRL 5–8, con tomas MIDI TRS de 3,5 mm: mira en su manual de qué tipo TRS es su adaptador.

## Plantilla para Sonicake Pocket Master y Smart Box

**`python/templates/Sonicake_Pocket_Master.csv`** maneja una Sonicake Pocket Master o Smart Box con su mapa MIDI de fábrica, por el canal 1, en el banco 0, `PMSB`. Conecta la MIDI OUT de la pedalera a la MIDI IN del aparato.

| Botones | Qué hacen |
|---|---|
| A B C D, 1 2 3 4 | Los presets P01–P08, como CC 1 con el número del preset. Forman un grupo, así que el encendido es el preset en el que estás, y pisarlo encendido lo vuelve a cargar |
| Pulsación larga | Enciende o apaga el módulo del botón, CC 44–51 a 127 y 0: FX1, DRV, AMP e IR en A–D, EQ, FX2, DLY y RVB en 1–4 |
| A y B a la vez | El afinador, CC 58 |
| Pedales de expresión | El 1 es la expresión de la Smart Box, CC 11, que no está en la lista MIDI de la Pocket Master; el 2, el volumen del preset, CC 7, de 0 a 100 |

Aportada por geppo1988, de los mapas de dispositivos de su fork; sin probar aquí, porque no tenemos una Sonicake a mano. Para ponerla en un banco de tu propia configuración, guarda el banco 0 como [canción](04-banks.md#canciones-un-banco-en-un-archivo-propio) y cárgala allí.

## Plantilla para Boss RC-600

**`python/templates/RC-600.csv`** está lista para grabar y manejar una Boss RC-600 Loop Station. Conecta el MIDI OUT de la pedalera al MIDI IN de la RC-600; de fábrica escucha en el canal 1 (MENU > MIDI > RX CH CTL).

| Bancos | Botones |
|---|---|
| 0–30, `M001`–`M031` | Al entrar en el banco se recupera la memoria 01 a 31. 1 2 3 graban y reproducen las pistas 1–3, 4 deshace y rehace, A arranca todas las pistas, B las para, C borra la pista actual, D marca el tap tempo |
| 31, `TRKS` | Las pistas 4–6, y los mismos deshacer, arrancar, parar, borrar y tap |

Las memorias y el arranque y la parada no necesitan nada: un Program Change del 0 al 98 recupera la memoria 01 a 99, y MIDI Start y Stop arrancan y paran las pistas según los ajustes ALL START y ALL STOP de la memoria. El resto no tiene CC MIDI de fábrica: prepáralo en **MEMORY > ASSIGN**, cada ASSIGN con SW ON, SOURCE MODE MOMENT, y ACT LOW 0 y ACT HIGH 127:

| SOURCE | TARGET |
|---|---|
| MIDI CC#80, 81, 82 | TRK1 REC/PLY, TRK2 REC/PLY, TRK3 REC/PLY |
| MIDI CC#86, 87, 88 | TRK4 REC/PLY, TRK5 REC/PLY, TRK6 REC/PLY |
| MIDI CC#83, 84, 85 | CUR.TRK UN/RED, CUR.TRK CLEAR, TAP TEMPO |
| MIDI CC#70, 71 | los pedales de expresión: LOOP LEVEL, o el nivel de una pista |

La RC-600 guarda los ajustes de ASSIGN en cada memoria, así que tienen que estar, y escritos, en cada memoria que recupera la plantilla. Todos los botones envían 127 al pisar y 0 al soltar.

## Plantilla para Kemper Profiler Player

**`python/templates/Kemper_Player.csv`** está lista para grabar y manejar un Kemper Profiler Player. El Player no tiene tomas DIN: conecta el USB de la pedalera a la toma USB A del Player, que hace de ordenador y la alimenta. Ese es el enlace cuyo Active Sensing, un byte cada 300 ms, atasca el firmware de fábrica; este lo lee y lo vacía todo según llega, así que el enlace nunca se atasca.

| Bancos | Botones |
|---|---|
| 0–9, `BK01`–`BK10` | Los diez bancos de cinco rigs del Player. Al entrar en el banco se preselecciona, 1 2 3 4 A cargan sus rigs 1–5, B y C pisan los botones de efecto I y II del Player, y D marca el tap tempo |
| 10, `FX` | Módulos A, B, DLY y REV, y luego los cuatro botones de efecto I a IIII |
| 11, `TOOL` | Afinador, velocidad del rotary, delay infinity, freeze, todos los efectos a la vez, delay y reverb otra vez pero conservando sus colas, y tap |

Solo se usan esos doce bancos, así que la plantilla activa `Setlist_Mode` y Bank Up / Down los recorren saltándose los vacíos; una pulsación larga salta cinco. Los botones de rig forman un grupo exclusivo, así que el LED y la pantalla muestran el último rig elegido y pisar otra vez el que está encendido no envía nada. Entrar en un banco solo lo preselecciona en el Player: el rig cambia cuando pisas uno de los cinco, y eso es lo que evita que el sonido vaya dando saltos mientras recorres los bancos con el pie.

El Player tiene un mapa MIDI fijo, así que no hay que asignar nada: escucha en los dieciséis canales salvo que **System Settings > MIDI In Channel** diga otra cosa. La plantilla envía:

| Función | CC | Valores |
|---|---|---|
| Pedal de wah, pedal de volumen | 1, 7 | los dos pedales de expresión |
| Todos los módulos a la vez | 16 | 127 invierte todos los módulos |
| Módulo A, módulo B | 17, 18 | 127 y 0 |
| Delay, reverb | 26, 28 | 127 y 0, cortando las colas |
| Delay, reverb conservando las colas | 27, 29 | 127 y 0 |
| Tap Tempo | 30 | 127, solo al pisar |
| Afinador | 31 | 127 lo abre, 0 lo cierra |
| Velocidad del rotary, delay infinity, freeze | 33, 34, 35 | 127, y cada pisada lo cambia |
| Preselección de banco | 47 | 0–9, se envía al entrar en uno de los diez bancos de rigs |
| Rigs 1–5 del banco | 50–54 | 1, que es lo que carga el rig |
| Botones de efecto I–IIII | 75–78 | 127 y 0 |

Para usar otro canal, cambia `CHANNEL` al principio de `python/make_kemper_player_template.py` y vuelve a ejecutarlo, o edita los botones en el configurador. Los cincuenta rigs también responden a un Program Change normal: el manual del Player los numera del 1 al 50, que aquí es `Number` del 0 al 49.

## Plantilla para Fender Tone Master Pro

**`python/templates/Tone_Master_Pro.csv`** está lista para grabar y manejar una Fender Tone Master Pro, según la tabla de CC MIDI de su manual para el firmware 1.8, la versión en la que Fender corrigió esa tabla. Conecta el MIDI OUT de la pedalera a su MIDI IN; de fábrica escucha en todos los canales, y desde el firmware 1.7 también acepta MIDI por USB (**Global Settings > I/O > MIDI**).

| Bancos | Botones |
|---|---|
| 0–29, `P001`–`P030` | Al entrar en el banco se carga el preset 1 a 30, CC#0 0 y luego un Program Change. 1 2 3 4 A B accionan los pulsadores de efectos FS1–FS6, C el afinador y D marca el tap tempo |
| 30, `LOOP` | El looper: REC/DUB, PLAY/STOP, 1-SHOT, UNDO, 1/2 SPEED, REVERSE, bajar y subir el volumen |
| 31, `CTRL` | FS7 y FS8, Amp Control 1 y 2, la canción anterior y la siguiente, el afinador y el tap |

| Función | CC | Valores |
|---|---|---|
| Banco de presets, antes de cada preset | 0 | 0–3: presets 1–128, 129–256, 257–384, 385–504 |
| Pedales de expresión 1 y 2 | 1, 2 | los dos pedales |
| Effects FS1–FS4, FS5–FS8 | 21–24, 26–29 | 127 activa, 0 desactiva; no hay CC 25 |
| Tap Tempo | 64 | 127, solo al pisar |
| Amp Control 1, 2 | 66, 67 | 127 activa, 0 desactiva |
| Afinador | 68 | 127 activa, 0 desactiva |
| Canción siguiente, anterior | 69, 70 | 127, solo al pisar |
| Looper | 103–110 | 127, solo al pisar |

Lo que hace cada pulsador lo decide el preset: activar y desactivar un efecto, una escena, un parámetro. Apagar el pulsador de una escena vuelve al preset tal como se guardó. La Tone Master Pro no informa de nada, así que las luces muestran lo que pisó la pedalera. Para usar otro banco de presets, cambia `PRESET_BANK` al principio de `python/make_tone_master_pro_template.py` y vuelve a ejecutarlo. Probada en la pedalera y en la pedalera simulada: cada botón envía lo que dicen las tablas. Aún no probada con una Tone Master Pro.

## Plantilla para Boss GX-100 y GX-10

**`python/templates/GX-100.csv`** toca las memorias de usuario U01-1 a U30-4 de una Boss GX-100. Conecta el MIDI OUT de la pedalera al MIDI IN de la GX-100 y pon su **RX CHANNEL** en 1 (**MENU > MIDI > MIDI SETTING**), con **PROGRAM MAP** en FIX, que pone las memorias en orden: CC#0 0 y un Program Change 0–127 son U01-1 a U32-4.

| Bancos | Botones |
|---|---|
| 0–29, `U01`–`U30` | 1 2 3 4 cargan las cuatro memorias del banco, CC#0 0 y luego un Program Change, en un grupo exclusivo para que el encendido sea la memoria que suena. A B C activan y desactivan tres efectos, D el afinador |

La GX no atiende ningún CC hasta que un ASSIGN lo toma como SOURCE, así que, como en la [RC-600](#plantilla-para-boss-rc-600), pon estos en cada memoria que toques, en **MENU > CONTROL/ASSIGN**, con SW ON, SOURCE MODE MOMENT, ACT LOW 0 y ACT HIGH 127: la pedalera ya envía 127 y 0, activar y desactivar:

| SOURCE | TARGET |
|---|---|
| CC#80, 81, 82 | el ON/OFF de los tres efectos de A, B y C |
| CC#83 | TUNER ON/OFF |
| CC#70, 71 | los pedales de expresión, por ejemplo un wah o el volumen |

El tap tempo y el looper son solo para los pulsadores de la propia GX: ningún TARGET de ASSIGN llega a ellos. La **GX-10** acepta los mismos CC pero no tiene ninguna toma MIDI: su MIDI va solo por USB, así que necesita una caja USB MIDI host entre las dos, como la [POD Go](#plantilla-para-line-6-pod-go). Sus bancos tienen tres memorias, no cuatro, así que los botones 1–4 del banco 0 cargan U01-1, U01-2, U01-3 y U02-1, y así sucesivamente: cambia las etiquetas para que coincidan, o usa solo los botones 1–3. El mapa de Program Change de las dos está en la implementación MIDI de la GX-100; el orden del mapa FIX no se ha comprobado en una GX. Probada en la pedalera y en la pedalera simulada: cada botón envía lo que dicen las tablas. Aún no probada con una GX.

## Plantilla para Universal Audio UAFX

**`python/templates/UAFX.csv`** es para los pedales UAFX de dos pulsadores, los amplis (Dream '65, Ruby '63, Lion '68, Woodrow '55, Enigmatic '82, Anti 1992, Knuckles '92, OX Stomp) y Golden, Starlight, Astra, Galaxy '74, Del-Verb y Max, que aceptan MIDI por USB desde UAFX 2.0. Un pedal UAFX es un dispositivo USB, como esta pedalera, así que entre los dos va una caja USB MIDI host. El MIDI del UAFX está apagado hasta que se le ponen canales en la app **UAFX Control**, uno para **MIDI Program Change** y otro para **MIDI CC**: pon los dos en 1. Un Program Change carga el preset que la app tenga en esa ranura, así que dale también allí su ranura a cada preset que quieras (**•••** junto al preset, **Assign to PC Slot**).

| Bancos | Botones |
|---|---|
| 0–29, `P001`–`P117` | 1 2 3 4 cargan los presets de las 120 primeras ranuras de Program Change, Program Change 0–119, en un grupo exclusivo. A y B son los pulsadores izquierdo y derecho, D pone el pedal en bypass |

| Función | CC | Valores |
|---|---|---|
| Pulsador izquierdo, derecho | 12, 13 | 1 al bajar el botón, 0 al soltarlo, como haría un pie en el pedal |
| Bypass | 19 | 0 lo pone en bypass, encendido; 1 lo vuelve a activar |

Estos son los CC que comparten los pedales UAFX; Universal Audio aún llama beta a su control por CC, y el firmware 2.0.2 arregló cómo conviven bypass, Program Change y CC, así que actualiza antes el pedal. Los potenciómetros también tienen CC, pero cada pedal los suyos, así que aquí los pedales de expresión no envían nada (`Speed`): apunta uno al CC de un potenciómetro en el configurador, o elige el pedal en **More devices** del menú **Device** para tener su mapa entero. **Store preset**, en ese mismo menú, es el interruptor STORE del pedal, mantenido mientras pisas: deja el botón pisado hasta que el LED del preset parpadee rápido. Max, Galaxy '74 y Del-Verb no tienen presets, así que en esos solo hacen algo A, B y D. Probada en la pedalera y en la pedalera simulada: cada botón envía lo que dicen las tablas. Aún no probada con un pedal UAFX.

## Diez pulsadores momentáneos

**`python/templates/Jam_Momentary.csv`** convierte la pedalera en diez pulsadores momentáneos sin más, para un sintetizador, el MIDI Learn de un DAW o una jam en la que nada debe quedarse enganchado, cambiar de banco ni recordar nada. Cada pulsador envía su propio CC por el canal 3, 127 al pisar y 0 al soltar: 1 2 3 4 envían los CC 30–33, A B C D los CC 34–37, Bank Down el CC 38 y Bank Up el CC 39.

- Todos los bancos tienen los mismos diez, así que un pisotón despistado nunca cambia lo que envía un pulsador.
- Bank Down y Bank Up nunca cambian de banco (`Bank_Switch_Mode` `MIDI only`) y también son momentáneos (`Momentary_Hold`, firmware 1.42 o posterior); la pantalla muestra los diez.
- Todo sale por el canal 3 (`Global_Channel`), también los pedales de expresión, en los CC 11 y 4.
- `Edit_Lock` evita que los dos pulsadores de banco pisados a la vez abran el editor de la pedalera, y no se recuerda nada al apagarla.

Aportada por Johnny Marnell.

## Plantillas para programas del ordenador

Plantillas para los programas que tocan en directo desde un ordenador, con la pedalera en su USB: cuatro para MainStage, Gig Performer, Cantabile y Ableton Live, una para los [plugins de Neural DSP](#plugins-de-neural-dsp), otra para el looper [Loopy Pro](#loopy-pro), otra para la app de rack de guitarra [irio pro](#irio-pro), otra, [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig), para el transporte de casi cualquier DAW, tres para los reproductores de canciones y pistas de acompañamiento, [MultiTracks Playback](#multitracks-playback), [Camelot Pro](#camelot-pro) y [AbleSet](#ableset), y una para los [Live Loops de Logic Pro](#live-loops-de-logic-pro). Se apoyan en lo que funciona sin aprender nada: un Program Change donde el programa responde a uno, y sus propios atajos de teclado, que la pedalera teclea como lo haría un teclado USB. Los atajos van a la ventana que está delante, así que en el escenario deja el programa ahí. Lo que un programa no tiene como atajo sale como un CC, para aprenderlo una vez; los pedales de expresión envían los CC 11 y 1, expresión y rueda de modulación, a los que la mayoría de instrumentos responden tal cual.

En las tablas, Ctrl, Shift y Cmd son las teclas que la pedalera mantiene con la tecla; los modificadores del comando Key están en [Teclas del teclado](06-commands.md#teclas-del-teclado).

### Apple MainStage

**`python/templates/MainStage.csv`**. MainStage responde de fábrica a los Program Change de cualquier controlador y da a cada patch un número; **Reset Program Change Numbers**, Opción-Mayúsculas-Comando-R, los numera en el orden de la Patch List.

| Bancos | Botones |
|---|---|
| 0–30, `P000`–`P030` | Al entrar en el banco se selecciona el patch con ese número de programa, y la línea de información muestra su nombre. 1 y 2 el patch anterior y el siguiente, el Program Change un paso abajo o arriba, 3 y 4 el primer patch del set anterior y del siguiente (← →), A reproducir / parar (Espacio), B grabar (Ctrl+R), C el afinador (Cmd+T), D tap tempo (Ctrl+T) |
| 31, `CTRL` | Pánico (Ctrl+P), silencio general (Ctrl+M), patch anterior y siguiente, y FX1–FX4, CC 20–23, 127 activo y 0 apagado, para asignarlos a controles de pantalla con **Assign & Map** |

El patch anterior y el siguiente son Program Change, no las flechas de MainStage, para que la pedalera sepa qué patch está puesto: con los patches numerados en el orden de la Patch List, un paso arriba es el patch siguiente, también de un set a otro. 3 y 4 siguen siendo teclas, así que después de ellos la línea de información muestra el patch que seleccionó la pedalera por última vez hasta el siguiente Program Change.

**Los nombres de los patches.** La línea de información es `$N`, el [nombre de preset](09-the-display.md#nombres-de-preset) del programa que seleccionó por última vez la pedalera o el ordenador, o su número si no tiene. `MainStage_Names.py` los lee de tu concierto y los pone en la configuración, el nombre de cada patch bajo su número de Program Change, cortado a los 8 caracteres que guarda la pedalera:

```bash
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"Mi concierto.concert"                                  # listarlos
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"Mi concierto.concert" --csv python/templates/MainStage.csv -o mi-mainstage.csv
```

Solo lee el concierto. Un patch sin Program Change, con Bank Select o con el número de otro se queda fuera, y lo dice; los nombres de otros programas que ya tenga el CSV se conservan, y `--replace` los quita. Vuelve a ejecutarlo cuando cambie el concierto. Probado en la pedalera con un concierto de dos patches: `Plexi` y `Fortin C` aparecían al avanzar con el botón 2 y al llegar por USB Program Change desde el ordenador.

### Gig Performer

**`python/templates/Gig_Performer.csv`**. Gig Performer da de fábrica un Program Change a cada rackspace, desde 0 y en su orden. En la vista Setlist un Program Change elige una parte de canción, así que allí cada banco llama a la parte que tenga su número; y ordenar los rackspaces los vuelve a numerar, salvo que des un número fijo a sus variaciones (doble clic en la variación).

| Bancos | Botones |
|---|---|
| 0–31, `R000`–`R031` | Al entrar en el banco se selecciona el rackspace con ese número. 1 y 2 la parte de canción de arriba y de abajo en la vista Setlist (↑ ↓), 3 reproducir / parar, 4 pánico, A y B FX1 y FX2, C el afinador (Shift+T), D tap tempo |

Aprende los CC una vez en **Options > Global MIDI**, con **Momentary** marcado, porque cada pulsación envía 127 y al soltar 0: Tap Tempo CC 20, Play/Stop CC 21 y Panic CC 22. FX1 y FX2, CC 24 y 25, 127 activo y 0 apagado, son para widgets.

### Cantabile

**`python/templates/Cantabile.csv`**, para Cantabile en Windows.

| Bancos | Botones |
|---|---|
| 0–31, `S000`–`S031` | Al entrar en el banco se carga la canción del set list con ese número de programa. 1 y 2 el estado anterior y el siguiente (Shift+T, T), 3 reproducir / parar, 4 pánico, A B C FX1–FX3, D tap tempo |

Cantabile responde a los Program Change mediante un binding: añade uno en el background rack desde la entrada MIDI de la pedalera, con Program Change, al set list, cargando la canción por su número de programa. Asigna el resto igual, con **Learn Binding**: tap tempo CC 20, reproducir / parar CC 21 y pánico CC 22, cada uno 127 al pisar y 0 al soltar. FX1–FX3, CC 24–26, 127 activo y 0 apagado, son para parámetros de plugins.

### Ableton Live

**`python/templates/Ableton_Live.csv`**. Live no responde a los Program Change, así que dos bancos van con sus atajos de teclado y con CC asignados, y tres enseñan la vista Session mediante [un script en Live](09-the-display.md#la-vista-session-en-los-botones). Un setlist mantiene Bank Up y Bank Down en los cinco.

| Bancos | Botones |
|---|---|
| 0, `LIVE` | La vista Session y el transporte: 1 y 2 la escena de arriba y la de abajo (↑ ↓), 3 lanza la escena seleccionada (Enter), 4 el metrónomo (O, Live 12), A reproducir / parar (Espacio), B continuar (Shift+Espacio), C grabar (F9), D tap tempo |
| 1, `FX` | FX1–FX8, CC 21–28, 127 activo y 0 apagado |
| 2, `CLIP` | Ocho clips, con su nombre y encendidos como están en Live |
| 3, `SCEN` | Ocho escenas, igual |
| 4, `LOPR` | Cuatro Looper: 1–4 graban, reproducen y hacen overdub, A–D paran y, mantenidos, borran |

Los tres últimos no hacen nada sin el script; quítalos del setlist si no lo usas.

Asigna los CC una vez en el modo MIDI Map, **Cmd+M** (Ctrl+M en Windows): haz clic en el botón Tap y pisa D, haz clic en un parámetro y pisa un botón FX, y sal del modo. La entrada MIDI de la pedalera necesita **Remote** activado en Settings > Link, Tempo & MIDI.

### Plugins de Neural DSP

**`python/templates/Neural_DSP.csv`**, para los plugins de Neural DSP, los Archetype, Fortin, Parallax y demás, en su aplicación independiente o en un DAW. No tienen números MIDI propios: un preset o un control responde al mensaje que se le haya enseñado con MIDI Learn. La plantilla es un plan para enseñárselo una vez, dieciséis presets, cuatro efectos y dos pedales, en dos setlists, una para Ableton Live y otra para todo lo demás, porque Live no le pasa al plugin ningún CC que aprender y Logic Pro no recupera presets con un Program Change.

| Bancos | Botones |
|---|---|
| 0–3, `ND1`–`ND4`, setlist 1 `NEURAL` | 1–4 los presets 1–16, CC 30–45, 127, encendido mientras es el preset que suena; A–D DRIV, MOD, DLY y REV, CC 20–23, 127 al encender y 0 al apagar |
| 4–7, `AL1`–`AL4`, setlist 2 `ABLETON` | 1–4 los presets 1–16, Program Change 0–15; A–D los mismos cuatro efectos, notas 36–39 con velocidad 127, encendidos mientras se pisan |

**C y D a la vez** pasan a la otra setlist, desde su primer banco; la pedalera recuerda cuál al apagarla. Los botones de preset son un grupo exclusivo que recarga al estar encendido, así que pisar el preset que suena lo vuelve a cargar. El pedal 1 envía el CC 11, para un wah o un whammy, y el pedal 2 el CC 7, para el volumen.

**Enseñárselo.** En el plugin, haz clic derecho en el cuadro del preset y elige **Enable MIDI Learn**, pisa un botón de preset y vuelve a hacer clic derecho para elegir **Disable MIDI Learn**; el cuadro del preset es el preset actual, así que elige antes cada preset y enséñale su botón. Un efecto, igual: clic derecho en su interruptor, o en el control de un wah o un whammy, y mueve el pedal. El icono del puerto MIDI, abajo a la izquierda, abre la lista de lo aprendido, donde se puede añadir una asignación a mano con **+** y guardarlo todo como un preset de asignaciones MIDI para los demás plugins. Las etiquetas DRIV, MOD, DLY y REV son solo una sugerencia: cámbialas en el configurador por lo que cada una active en tu plugin.

**En un DAW** el plugin oye la pedalera a través de una pista MIDI:

- **Logic Pro**: pon el plugin en una pista de instrumento de software, no en una de audio, o el MIDI no le llega, y usa la setlist 1, porque Logic no le da al plugin ningún Program Change.
- **Ableton Live**: una pista MIDI con la pedalera de entrada y la pista del plugin de salida, con **Monitor** activado, o el plugin no oye nada. Usa la setlist 2. MIDI Learn no es fiable en Live: añade las asignaciones a mano con **+**, los presets como Program Change y los efectos como notas. Neural nombra las notas una octava más arriba que el configurador de la pedalera, así que la nota 36, C2 allí, es C3 en el plugin. El plugin cambia un efecto con cada nota, así que su botón solo se enciende mientras se pisa. Los CC de los pedales de expresión tampoco llegan al plugin: asigna el wah al pedal 1 con el modo MIDI Map del propio Live, sobre los parámetros del plugin que muestra **Configure**.
- **Pro Tools, Cubase, REAPER, Studio One**: una pista MIDI de la pedalera al plugin (Pro Tools: su salida el plugin, canal 1; REAPER: entrada todas las entradas MIDI, todos los canales, armada para grabar con la monitorización activada), y la setlist 1.

Cada pisada de un efecto en la setlist 1 envía 127 para encenderlo y 0 para apagarlo, que el interruptor de un plugin sigue cuando se le ha enseñado con MIDI Learn. Probado en la pedalera y en la simulada: los CC, los Program Change y las notas de cada botón, el preset encendido, y C y D pasando a la otra setlist y volviendo. Aún no probado con un plugin de verdad. Lo genera `python/make_neural_dsp_template.py`; lo que dice Neural DSP sobre MIDI está en [Controlling plugins with MIDI](https://neuraldsp.com/getting-started/controlling-plugins-with-midi), y las notas de cada DAW vienen de la [guía de Morningstar](https://help.morningstar.io/en/article/neural-dsp-plugins-j5vw9y/).

### Mackie Control: Logic Pro, REAPER, Cubase, Studio One, Bitwig

**`python/templates/Mackie_Control.csv`** convierte la pedalera en el transporte de un Mackie Control, la superficie de control que Logic Pro, REAPER, Cubase, Studio One, Bitwig Studio y casi todas las demás DAW conocen de fábrica. No hay nada que aprender: cada botón envía la nota del propio Mackie Control en el canal 1, 127 al pisar y soltada al levantar el pie, como hacen sus botones, y la DAW enciende los LED de la pedalera devolviéndole esas mismas notas.

| Bancos | Botones |
|---|---|
| 0, `MCU` | 1 rebobinar, 2 avanzar, 3 parar, 4 reproducir, A grabar, B ciclo, C el clic, D deshacer |
| 1, `MRKR` | 1 y 2 el marcador anterior y el siguiente, 3 un marcador nuevo, 4 guardar, A pinchado automático (Drop), B Replace, C y D la pista de arriba y la de abajo (cursor arriba y abajo) |

Reproducir, grabar, ciclo, el clic, el pinchado automático y Replace se encienden mientras están activos en la DAW, se activen desde donde se activen; los demás botones se encienden mientras los pisas. Un setlist mantiene los dos bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 1, que un Mackie Control no usa.

**En la DAW**, añade un Mackie Control y dale la pedalera como entrada y salida MIDI:

- **Logic Pro**: Logic Pro > Control Surfaces > Setup, luego New > Install, **Mackie Designs Mackie Control**, Add, y elige la pedalera en Output Port e Input Port. Logic encuentra uno de verdad preguntándole, y la pedalera no contesta, así que añádelo a mano.
- **REAPER**: Settings > Control/OSC/web > Add, **Mackie Control Universal**, la pedalera como entrada y salida MIDI.
- **Cubase**: Studio > Studio Setup, + > **Mackie Control**, la pedalera como entrada y salida MIDI.
- **Studio One**: Settings > External Devices > Add, **Mackie > Control**, la pedalera en Receive From y Send To.
- **Bitwig Studio**: Settings > Controllers > Add Controller, **Mackie > Mackie Control**, la pedalera en sus puertos.

Los botones de marcadores pulsan dos botones del Mackie a la vez, como en la superficie: Marker mantenido con Rewind o Fast Forward va al marcador anterior o al siguiente, y Marker con Nudge crea uno, tal como los da Logic Pro; otras DAW pueden hacer otra cosa con la pareja. La pista de arriba y la de abajo son las teclas de cursor, que seleccionan la pista en la ventana principal de Logic.

<details><summary>Por dentro</summary>

`LED_Feedback` solo sigue comandos toggle, y un botón de Mackie Control tiene que ser momentáneo. Así que un botón cuya luz da la DAW lleva tres comandos: la `Note` momentánea, que es la que sale; un `If` que pregunta si el valor 1 está por debajo de 0, que nunca se cumple; y detrás la misma nota como toggle, retenida por el `If` y por tanto nunca enviada, que es la que sigue el LED. Los configuradores lo dicen en la frase del botón: "Its light follows note A#6 (channel 1) from the computer." Al soltar sale un Note Off, que en MIDI equivale al Note On con velocidad 0 que envía un Mackie Control. Las notas son el mapa MIDI del Mackie Control, medido en la superficie y [publicado por su dueño](https://www.rncbc.org/drupal/files/Mackie%20Control%20MIDI%20Map.pdf); lo que hacen en Logic es la [Control Surfaces Support Guide](https://support.apple.com/guide/logicpro-css/ctls7222788e/mac) de Apple. La plantilla pone el canal global en 1, porque cuando hay uno todos los comandos salen por él. Es una configuración completa, que queda fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez), donde los aparatos cambian de canal.

</details>

Probada en la pedalera y en la simulada: las notas de cada pisada y de cada suelta, las dos de los botones de marcadores a la vez, y los LED encendidos y apagados por notas enviadas desde el ordenador como las envía una DAW. Todavía no probada con una DAW de verdad. La hace `python/make_mackie_control_template.py`.

### Loopy Pro

**`python/templates/Loopy_Pro.csv`** pone ocho clips de Loopy Pro, el looper del iPad y el Mac, bajo tus pies, con deshacer, las páginas y el reloj. Loopy solo responde a lo que le enseñó MIDI Learn, así que cada botón es un CC en el canal 1 que se asigna una vez, 127 al pisar y 0 al soltar; Loopy enciende los botones de los clips devolviéndoles sus CC.

| Bancos | Botones |
|---|---|
| 0, `LP1` | 1–4 graban, reproducen y sobregraban los clips 1–4, CC 20–23; A–D los paran, CC 30–33, y mantenidos los borran, CC 40–43 |
| 1, `LP2` | Lo mismo para los clips 5–8: CC 24–27, 34–37 y 44–47 |
| 2, `CTRL` | 1 deshacer, 2 rehacer, 3 y 4 la página anterior y la siguiente, A parar todo, B tap tempo, C el metrónomo, D pausar el reloj, CC 50–57 |

Un setlist mantiene los tres bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 7, para asignarlos al volumen de un clip o de un color con **Adjust Parameter** si quieres.

**Enseñárselo a Loopy.** Abre **Control Settings** desde el menú principal de Loopy, o MIDI Learn, pisa el botón y elige su acción. Todas las asignaciones son un disparador **On** sin más:

| CC | Acción en Loopy |
|---|---|
| 20–27 | **Record** en el clip 1–8, **If Clip Has Audio**: Play If Stopped/Overdub If Playing |
| 30–37 | **Play/Stop** en el clip 1–8, Action Stop |
| 40–47 | **Clear Clip** en el clip 1–8 |
| 50, 51 | **Undo**, **Redo** |
| 52, 53 | **Switch Page**, destino **Previous Page** y **Next Page**, Action Switch, que para los loops de una página y arranca los de la otra, como escenas |
| 54 | **Play/Stop** en **All Clips**, Action Stop |
| 55, 56, 57 | **Tap Tempo**, **Toggle Metronome**, **Toggle Clock Pause** |

Pisar un clip vacío empieza a grabar, la siguiente pisada cierra el loop y lo reproduce, y luego cada pisada sobregraba o deja de sobregrabar.

**Los gestos son de la pedalera.** Loopy distingue un toque de una pulsación larga o un doble toque en el mismo CC, pero entonces o dispara también el toque o, con **Defer Other Actions**, espera hasta medio segundo para saber cuál era, demasiado tarde para un looper. Así que ninguna asignación de Loopy usa aquí su pulsación larga ni su doble toque: los botones de grabar no tienen pulsación larga y envían en el momento en que bajan, y los de parar, que pueden esperar, llevan la pulsación larga de la propia pedalera: un toque para el clip al soltar y medio segundo mantenido lo borra. Las pulsaciones largas tienen las etiquetas `CL1` a `CL8`, que muestra un botón con un comando [`Reveal`](05-buttons.md#etiquetas-de-la-pulsación-larga) mientras se mantiene.

**Las luces.** Loopy devuelve el CC de cada asignación por su canal con el estado de lo que controla, el de grabación o reproducción del clip en una asignación Record, activado de fábrica para la mayoría de controladores (**Feedback Enabled** en el dispositivo, dentro de Control Settings). La plantilla activa `LED_Feedback`, así que los botones de grabar, el metrónomo y la pausa se encienden o se apagan según los tiene Loopy, los cambie quien los cambie; al pisar uno su luz cambia al momento, y lo que devuelve Loopy la corrige. Los demás botones se encienden mientras los pisas.

<details><summary>Por dentro</summary>

`LED_Feedback` solo sigue comandos toggle, y las asignaciones de Loopy quieren una pisada momentánea. Así que cada botón con luz lleva tres comandos, como en la plantilla [Mackie Control](#mackie-control-logic-pro-reaper-cubase-studio-one-bitwig): el `CC` momentáneo, que es el que sale; un `If` que pregunta si el valor 1 está por debajo de 0, que nunca se cumple; y detrás el mismo CC como toggle, nunca enviado, que es el que sigue el LED. Los botones de grabar tienen **Press at once** activado. Los disparadores, la respuesta y las acciones de Loopy están en [su manual](https://loopypro.com/manual/), en Controlling Loopy Pro y Actions, y sus gestos en la [nota técnica de MIDI Bindings](https://wiki.loopypro.com/Tech_Note:MIDI_Bindings). La plantilla es una configuración completa, que queda fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez), que no lleva `LED_Feedback`.

</details>

Probada en la pedalera y en la simulada: el CC de cada botón al pisar y al soltar, los de grabar al instante, los de parar al soltar y el borrado mantenido, y los LED encendidos y apagados por CC enviados desde el ordenador como los envía Loopy. Todavía no probada con Loopy Pro de verdad. La hace `python/make_loopy_pro_template.py`.

### irio pro

**`python/templates/irio_Pro.csv`**, para irio pro, la app de rack de guitarra para iPhone, iPad y Mac con Apple Silicon, con amplis NAM, ocho escenas por preset y un looper de cuatro pistas. La pedalera se conecta directamente al iPad o al Mac por USB. irio pro no tiene números MIDI propios: cada pad y cada knob de su página *perform* responde a lo que se le haya enseñado con MIDI Learn, que viene con **Pro Complete** o con su prueba. La plantilla es un plan para enseñárselo una vez, todo CC por el canal 1:

| Bancos | Botones |
|---|---|
| 0, `SCNS` | 1–4 y A–D las escenas 1–8, CC 20–27, 127, encendido mientras es la escena que suena |
| 1, `FX` | 1–4 cuatro stomps, CC 30–33, 127 al encender y 0 al apagar; A LOOP RECORD, B LOOP PLAY, C LOOP OVERDUB, CC 40–42; D tap tempo, CC 43 |
| 2, `PRST` | 1 y 2 el preset anterior y el siguiente, CC 50–51; 3 el afinador, CC 52, 127 al encender y 0 al apagar; 4 tap tempo, CC 43; A–D los presets 1–4, CC 60–63, encendido mientras es el preset que suena |

Una setlist deja los tres bancos en Bank Up y Bank Down. Los botones de escena y de preset son grupos exclusivos que vuelven a enviar cuando están encendidos, así que pisar la escena que suena la envía otra vez. Los del looper, el tap y el preset anterior y siguiente envían 127 en cuanto baja el pulsador y nada al soltarlo, así que un pad que se dispara con cualquier mensaje se dispara una sola vez. El pedal 1 envía el CC 11, para un knob de wah o whammy, y el pedal 2 el CC 7, para el volumen.

**Cómo enseñárselo.** En la página *perform*, pon en un pad cada escena, stomp, función del looper y preset, activa MIDI Learn, toca el pad o el knob y pisa su botón en la pedalera, o mueve el pedal de expresión para un knob. Los pads LOOP RECORD, LOOP PLAY y LOOP OVERDUB del looper, separados para controladores de pie desde irio pro 1.4.1, son los de A, B y C del banco 1. Las etiquetas FX1 a FX4 son solo una sugerencia: cámbialas en el configurador por lo que encienda cada una.

**Las luces** muestran lo que ha pisado la pedalera: no se conoce que irio pro devuelva nada, así que una escena o un stomp cambiados en la pantalla dejan la luz de la pedalera donde estaba, hasta la siguiente pisada.

Probado en la pedalera y en la simulada: el CC de cada botón al pisar y nada al soltar, la escena y el preset encendidos, los stomps y el afinador encendiéndose y apagándose, y Bank Up dando la vuelta a los tres bancos. Aún no probado con irio pro. Lo genera `python/make_irio_pro_template.py`; lo que hace irio pro está en [su web](https://iriopro.com/) y en [su página de la App Store](https://apps.apple.com/us/app/id6791682190).

### MultiTracks Playback

**`python/templates/MultiTracks_Playback.csv`**, para Playback, la app de pistas de acompañamiento de MultiTracks.com para iPad, iPhone y Mac. Playback no tiene números MIDI propios: cada control responde a lo que le haya enseñado su MIDI Mapping. Los botones los toma mejor como notas, un Note On con una velocidad de 1 a 126, y no hace caso del Note Off, así que cada botón es una nota en el canal 1 con velocidad 100, mantenida mientras el pie pisa.

| Bancos | Botones |
|---|---|
| 0, `MTP` | 1 y 2 la canción anterior y la siguiente, 3 y 4 la sección anterior y la siguiente, A reproducir / pausar, B JUMP a la canción o sección resaltada, C el reproductor de pads encendido y apagado, D tap tempo: notas 36–43 |
| 1, `MIX` | 1 volver al principio de la canción, 2 fundido de salida y de entrada, 3 y 4 silenciar el clic y la guía, A–D silenciar cuatro stems: notas 44–51 |

Una setlist deja los dos bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 7.

**Cómo enseñárselo.** En Playback, toca **Edit** y luego **MIDI Mapping**, abajo a la derecha, toca un control en la pantalla y pisa su botón en la pedalera; Playback muestra el canal y la nota que ha oído. La canción y la sección anterior y siguiente son **Highlight Previous / Next Song** y **Highlight Previous / Next Song Section** de Playback, que solo resaltan: JUMP, **Select (Jump to)**, va allí, así que se puede preparar una canción mientras suena otra. El transporte y el reproductor de pads siguen asignados de una setlist a otra; los silencios del clic, la guía y los stems pertenecen a la setlist en que se asignaron, así que asígnalos otra vez en otra. Las etiquetas STM1 a STM4 son solo una sugerencia: cámbialas por los stems que silencies.

**Las luces** muestran la pisada: no se conoce que Playback devuelva nada, así que los botones se encienden mientras el pie pisa.

Probado en la pedalera y en la simulada: la nota de cada botón al pisar y su Note Off al soltar, con velocidad 100. Aún no probado con Playback. Lo genera `python/make_multitracks_template.py`; lo que asigna Playback está en [MIDI Mapping Controls Explained](https://helpcenter.multitracks.com/en/articles/8280193-midi-mapping-controls-explained) de MultiTracks, y lo que acepta en [MIDI Mapping Troubleshooting](https://helpcenter.multitracks.com/en/articles/8107531-midi-mapping-troubleshooting).

### Camelot Pro

**`python/templates/Camelot_Pro.csv`**, para Camelot Pro, el host de directo de Audio Modeling para Mac, Windows e iPad. Camelot responde a un Program Change con una escena de la canción que suena, y al CC 32 con una canción de la setlist, una vez activado cada uno; lo demás son funciones remotas de Camelot, a cada una de las cuales se le da su CC una vez.

| Bancos | Botones |
|---|---|
| 0, `CAM` | 1 y 2 la escena anterior y la siguiente, 3 y 4 la canción anterior y la siguiente, A reproducir / pausar, B parar, C tap tempo, D pánico: CC 20–27, 127 al pisar y 0 al soltar |
| 1, `SCNS` | 1–4 y A–D las escenas 1–8 de la canción que suena, Program Change 0–7 |
| 2, `SONG` | 1–4 y A–D las canciones 1–8 de la setlist, CC 32 con el número de la canción, 1–8, encendido mientras es la canción que eligió la pedalera |

Una setlist deja los tres bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 7, para **Main Out Master level** o el nivel de una capa si quieres.

**Cómo configurarlo.** En Camelot, **Settings > Remote Control > MIDI > From/By**, añade la pedalera con **+**, **Create Custom**, luego **Edit** desde su menú de "tres puntos" y elige la pedalera como su **Controller MIDI Port**. En la lista de funciones:

| Función | Ajuste |
|---|---|
| **Select Scene with Program Change** | **Enable remote** activado, canal 1 o ANY |
| **Select Song with CC32** | **Enable remote** activado, canal 1 |
| **Previous Scene**, **Next Scene** | Control Change, canal 1, CC 20 y 21, value = 127 |
| **Previous Song**, **Next Song** | CC 22 y 23, value = 127 |
| **Play/Pause**, **Stop**, **Tap Tempo**, **Panic** | CC 24, 25, 26 y 27, value = 127 |

**Learn** rellena lo mismo a partir de una pisada. La escena 1 es la escena con el número 1 en la canción, y una escena que la canción no tiene se pasa por alto; Next Scene en la última de la canción pasa a la primera de la canción siguiente. Una canción es la que tiene ese número en la vista **Songs** de Camelot.

Probado en la pedalera y en la simulada: el CC, el Program Change y el CC 32 de cada botón, y la canción encendida. Aún no probado con Camelot. Lo genera `python/make_camelot_template.py`; lo que hace Camelot con cada mensaje está en el Camelot Tutorial 10, Remote Control, de Audio Modeling.

### Live Loops de Logic Pro

**`python/templates/Logic_Live_Loops.csv`**, para la cuadrícula de Live Loops de Logic Pro en el Mac. Nada que aprender en el banco 0: sus botones son los propios atajos de teclado de Logic para la cuadrícula, del juego por defecto de EE. UU., que la pedalera teclea como un teclado USB en la ventana de Logic que está delante. Las escenas del banco 1 son CC que se asignan una vez.

| Bancos | Botones |
|---|---|
| 0, `LOOP` | 1 y 2 la escena anterior y la siguiente (Option+← →), 3 dispara las celdas o la escena seleccionadas (Return), 4 las pone en cola (Option+Return), A reproducir / parar (Espacio), B parar todas las celdas (Cmd+Return), C grabar (R), D grabación de interpretación activada y desactivada (Ctrl+P) |
| 1, `SCNS` | 1–4 y A–D las escenas 1–8, CC 110–117, 127 al pisar, encendido mientras es la escena que disparó la pedalera |

Una setlist deja los dos bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 7.

**Cómo asignar las escenas.** Haz clic en el disparador de una escena, abajo en la cuadrícula, elige **Logic Pro > Control Surfaces > Learn Assignment** (Comando-L), pisa su botón en el banco 1, luego haz clic en el disparador de la escena siguiente y pisa el botón siguiente; Comando-L otra vez lo termina. A un atajo de teclado se le puede dar un botón de la pedalera de la misma forma, en la ventana Key Commands (Opción-K) con **Learn New Assignment**.

Return dispara lo seleccionado, así que 1 y 2 eligen una escena y 3 la arranca, en el inicio de cuantización de la cuadrícula, y 4 la pone en cola para que arranque con la reproducción. Option+flecha y Return son comandos de la cuadrícula de Live Loops: actúan mientras la cuadrícula tiene el foco, así que haz clic en ella una vez; con el área de pistas delante, Return va al principio.

Probado en la pedalera simulada: cada tecla con sus modificadores, y los CC de las escenas; en la pedalera, los CC de las escenas. Las teclas no se teclearon en la pedalera, que las habría escrito en el ordenador. Aún no probado con Logic. Lo genera `python/make_logic_live_loops_template.py`; los atajos de teclado y Learn Assignment están en el [Manual de uso de Logic Pro](https://support.apple.com/guide/logicpro/control-live-loops-with-other-devices-lgcp00c0b301/mac), en Control Live Loops with other devices y Key commands for Live Loops Grid.

### AbleSet

Para [AbleSet](https://ableset.com/), el reproductor de setlists para Ableton Live: canciones y secciones, reproducir, el loop y Go bajo tus pies, con los LED encendidos por AbleSet y los nombres de la canción y de la sección en la pantalla. Trabajan juntas dos partes, como con [OBS](#obs-studio-escenas-grabación-y-emisión): **`python/templates/AbleSet.csv`**, cargada en la pedalera, y `AbleSet_Bridge.py`, un programa pequeño en el ordenador que habla con AbleSet por OSC. AbleSet Standard o Pro acepta OSC de fábrica; no hay nada que configurar en él.

| Bancos | Botones |
|---|---|
| 0, `ABLE` | 1 y 2 la canción anterior y la siguiente, 3 y 4 la sección anterior y la siguiente, A PLAY reproducir / pausar, B STOP, C LOOP el loop activado y desactivado, D GO |
| 1, `SONG` | 1–4 y A–D las canciones 1–8 de la setlist |

- **PLAY** se enciende mientras Live reproduce y **LOOP** mientras el loop está activado, los active quien los active, y el botón de la canción que suena se enciende en el banco 1.
- **GO** hace lo que hace el Go de AbleSet: al final de una canción pasa a la siguiente, parado reproduce, en un loop sale del loop, y con una canción o sección en cola salta allí en el acto.
- **La pantalla** dice la canción y la sección en su línea de arriba, *Lights Out / Chorus*, desplazándose cuando no caben.

Una setlist deja los dos bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 7.

**Para ponerlo en marcha**, carga la plantilla en la pedalera, abre AbleSet y arranca el puente en el ordenador donde está enchufada la pedalera:

```bash
.venv/bin/python python/AbleSet_Bridge.py
```

Dice *Connected to AbleSet* y enciende los botones según esté AbleSet. Déjalo funcionando; Ctrl+C lo para y apaga los LED. Si AbleSet no está abierto, o se cierra, la pantalla dice *no AbleSet* y el puente vuelve a preguntar hasta que conteste. Las opciones están en [AbleSet_Bridge](13-command-line-tools.md#ableset_bridge-ableset-desde-la-pedalera).

**Sin el puente**, los mismos CC se pueden asignar en el propio AbleSet: **Settings > Edit MIDI Mapping**, **Add New Mapping** bajo la pedalera, pisa un botón y elige su función. Entonces los botones solo se encienden mientras están activados en la pedalera, y no sale nada en la pantalla. Usa una cosa o la otra: con las dos, cada pisada actúa dos veces.

<details><summary>Por dentro</summary>

Cada botón es un CC en el canal 1: la canción anterior y la siguiente 20 y 21, la sección anterior y la siguiente 22 y 23, PLAY 24, STOP 25, LOOP 26, GO 27, y las canciones 1 a 8 del 30 al 37. El puente envía a AbleSet los comandos OSC `/setlist/jumpBySongs`, `/setlist/jumpBySections`, `/global/playPause`, `/global/stop`, `/loop/toggle`, `/setlist/go` y `/setlist/jumpToSong` al puerto 39051, y le pide con `/subscribe` sus valores en el puerto 39061 (`--listen`): `/global/isPlaying` y `/setlist/loopEnabled` vuelven como los CC 24 y 26, que encienden PLAY y LOOP con `LED_Feedback`, activado en la plantilla; `/setlist/songs` y `/setlist/activeSongName` como 127 para el botón de la canción que suena y 0 para los demás; y la canción y `/setlist/activeSectionName` como [texto desde el ordenador](09-the-display.md#texto-desde-el-ordenador). PLAY y LOOP son toggles en la pedalera, y cada pisada cambia el estado de AbleSet, sea cual sea el valor que envíe; los botones de canción son un [grupo exclusivo](05-buttons.md#grupos-exclusivos), y el puente no hace caso de sus valores 0. AbleSet envía un latido cada dos segundos; tras cinco sin noticias, el puente apaga los LED y se vuelve a suscribir. Su OSC es una página de Python, así que no necesita nada aparte de los requisitos de las herramientas. Los comandos y los valores están en [la documentación OSC de AbleSet](https://ableset.com/docs/osc). La plantilla es una configuración completa, que queda fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez).

</details>

Probada en la pedalera con un AbleSet de pega que habla su OSC en el ordenador: el comando de cada botón, PLAY, LOOP y las canciones encendidos y apagados por los valores de AbleSet, una canción que la setlist no tiene volviendo a encender la que suena, los nombres en la pantalla, y el puente volviendo a suscribirse tras un silencio; y en la pedalera simulada, los CC y el grupo exclusivo. Todavía no probada con AbleSet de verdad. La hace `python/make_ableset_template.py`.

## Pasar página y videollamadas

Dos plantillas que no necesitan MIDI: la pedalera teclea como lo haría un teclado USB, así que funcionan con un iPad, un Mac o un ordenador con Windows y con cualquier app que acepte un teclado. Las teclas van a la app que está delante. Cada tecla es un toque de 50 ms (`Duration` 5), así que un pie apoyado en un pulsador pasa una página, no una tras otra; solo el pulsar para hablar de Zoom se mantiene mientras el pie lo pisa. Las dos son configuraciones completas, que quedan fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez).

### Pasar página: forScore, OnSong, MobileSheets

**`python/templates/Page_Turner.csv`** pasa las páginas de una partitura o de una hoja de acordes con los pies.

| Bancos | Botones |
|---|---|
| 0, `PAGE` | 1 y 2 la página anterior y la siguiente (← →), 3 y 4 la canción anterior y la siguiente del repertorio (F1, F2), A y B arriba y abajo (↑ ↓), C empezar / parar el autoscroll (F3), D el metrónomo (F4) |

Las flechas pasan página en forScore sin configurar nada: [por defecto](https://forscore.co/?p=1641) pasa páginas con las flechas, Espacio, Return y Re Pág / Av Pág. F1–F4 no escriben nada ni hacen nada hasta que una app sabe para qué son, así que asígnalas una vez:

- **forScore**: Tools > Settings > **Page Turners & Shortcuts**, elige la acción y pisa el pulsador.
- **MobileSheets**: Settings > Touch & Pedal Settings > **Pedal Actions**: toca **Keys**, pisa el pulsador y elige la acción, como Go to Next Song o Start or Stop automatic scrolling. Haz lo mismo con las flechas si todavía no pasan página.
- **OnSong**: sus ajustes de pedal dan una acción a cada tecla; las flechas recorren la canción y el repertorio.

### Zoom

**`python/templates/Zoom.csv`** pone una videollamada bajo los pies, con los [atajos del propio Zoom](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0067050). macOS y Windows usan atajos distintos, así que hay un banco para cada uno: elige el tuyo con Bank Up y Bank Down.

| Bancos | Botones |
|---|---|
| 0, `ZOOM` macOS | 1 silenciar / activar el micro (Cmd+Shift+A), 2 encender / apagar el vídeo (Cmd+Shift+V), 3 levantar / bajar la mano (Option+Y), 4 compartir pantalla (Cmd+Shift+S), A pulsar para hablar (Espacio, mantenido), B el chat (Cmd+Shift+H), C y D bajar y subir el volumen del ordenador |
| 1, `ZOOM` Windows | 1 silenciar / activar el micro (Alt+A), 2 el vídeo (Alt+V), 3 la mano (Alt+Y), 4 compartir pantalla (Alt+S), A pulsar para hablar (Espacio, mantenido), B el chat (Alt+H), C y D el volumen |

Zoom responde a estos atajos mientras la ventana de la reunión está delante. Para que funcionen desde cualquier app, marca **Enable Global Shortcut** junto a cada uno en Settings > Keyboard Shortcuts de Zoom. Pulsar para hablar te activa el micro mientras mantienes A, con Zoom silenciado; Zoom lo da para macOS y, con su ajuste activado, para la app web. En Windows, compartir pantalla con Alt+S necesita que la barra de la reunión tenga el foco, como avisa Zoom.

Probadas en la pedalera simulada: cada tecla con sus modificadores, un toque soltado a los 50 ms con el pie todavía pisando, y Espacio mantenido hasta que se levanta el pie. Todavía no probadas con las apps. Las hacen `python/make_page_turner_template.py` y `python/make_zoom_template.py`.

## OBS Studio: escenas, grabación y emisión

Para grabar o emitir mientras tocas: la pedalera elige las escenas de OBS Studio, empieza y para la grabación y la emisión, silencia el micro y guarda el búfer de repetición, y sus LED muestran lo que está haciendo OBS, se haya cambiado desde la pedalera, desde la ventana de OBS o con un atajo. Trabajan juntas dos partes: **`python/templates/OBS.csv`**, cargada en la pedalera, y `OBS_Bridge.py`, un programa pequeño en el ordenador que habla con OBS por su servidor WebSocket, que viene incluido desde OBS 28.

| Bancos | Botones |
|---|---|
| 0, `OBS` | 1–4 las cuatro primeras escenas, A REC grabar, B LIVE emitir, C MIC silenciar el micro, D SAVE guardar el búfer de repetición |
| 1, `OBS2` | 1–4 las escenas cinco a ocho, A PAUS pausar la grabación, B RPLY encender y apagar el búfer de repetición, C VCAM la cámara virtual, D DESK silenciar el audio del escritorio |

- **Las escenas** son las ocho primeras del panel **Escenas** de OBS, de arriba abajo. El botón de la escena en programa está encendido, y su nombre sale en la pantalla, a la derecha del nombre del banco.
- **REC, LIVE, PAUS, RPLY y VCAM** se encienden mientras están activos en OBS. La etiqueta de REC pasa a `*REC` y la de LIVE a `*AIR`.
- **MIC y DESK** se encienden mientras esa entrada está silenciada, y dicen `MUTE`.
- **SAVE** guarda los últimos segundos que tiene el búfer de repetición, y la pantalla dice *Replay saved*; el búfer de repetición tiene que estar encendido, desde OBS o con RPLY.

Un setlist mantiene los dos bancos en Bank Up y Bank Down. Los pedales envían los CC 11 y 1, que OBS no usa.

**Para ponerlo en marcha:**

1. En OBS, Herramientas > **Configuración del servidor WebSocket**: marca **Habilitar servidor WebSocket**. **Mostrar información de conexión** da la contraseña, si está marcado **Habilitar autenticación**.
2. Carga `python/templates/OBS.csv` en la pedalera, desde cualquiera de los dos configuradores.
3. Arranca el puente en el ordenador donde corre OBS, con la pedalera enchufada:

```bash
.venv/bin/python python/OBS_Bridge.py --password <la contraseña de OBS>
```

Dice *Connected to OBS* y enciende los botones según esté OBS. Déjalo funcionando mientras grabas o emites; Ctrl+C lo para y apaga los LED. Si OBS todavía no está abierto, o se cierra, la pantalla dice *no OBS* y el puente lo espera. Las opciones están en [OBS_Bridge](13-command-line-tools.md#obs_bridge-obs-studio-desde-la-pedalera): qué escenas eligen los botones, por su nombre, las entradas que silencian MIC y DESK, y OBS en otro ordenador.

<details><summary>Por dentro</summary>

Cada botón es un CC en el canal 1: las escenas del 30 al 37, REC 21, LIVE 22, MIC 23, SAVE 24, RPLY 25, VCAM 26, PAUS 27 y DESK 28, 127 para encendido y 0 para apagado. El puente los convierte en peticiones de obs-websocket 5 (`SetCurrentProgramScene`, `StartRecord`, `SetInputMute` y demás), y los eventos de OBS en esos mismos CC de vuelta a la pedalera, que enciende los botones con `LED_Feedback`, activado en la plantilla, como hace con una DAW. El nombre de la escena va como [texto desde el ordenador](09-the-display.md#texto-desde-el-ordenador) en la línea de información. Los botones de escena son un [grupo exclusivo](05-buttons.md#grupos-exclusivos) con [Reload when lit](05-buttons.md#recargar-al-pisarlo-encendido), así que el que pisas se enciende en el acto y pisar el encendido lo deja encendido; el puente no hace caso de sus valores de apagado. Cuando OBS rechaza una petición, por ejemplo una grabación que no puede empezar, el puente devuelve el LED a lo que tiene OBS, y escribe por qué. No necesita nada aparte de los requisitos de las herramientas: su cliente WebSocket es una página de Python. El protocolo es el de [obs-websocket](https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md). La plantilla es una configuración completa, que queda fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez).

</details>

Probada en la pedalera con un OBS de pega que habla obs-websocket 5 en el ordenador: las peticiones de cada botón, los LED y el nombre de la escena siguiendo los eventos de OBS, una petición rechazada que vuelve a apagar su LED, una contraseña, y los LED apagados al parar el puente; y en la pedalera simulada, el grupo exclusivo y Reload when lit. Todavía no probada con OBS de verdad. La hace `python/make_obs_template.py`.

## Kemper en las dos direcciones

Todo lo anterior va en una sola dirección: la pedalera le dice al ampli qué hacer y confía en que haya hecho caso. A un Kemper Profiler también se le puede preguntar por su estado, y entonces la pedalera muestra lo que el ampli está haciendo de verdad, llegue como llegue a ello.

**Para activarlo**, marca **Talk to a Kemper** en la pestaña **Global** del configurador (`Kemper_Mode` `Y` en el CSV), o parte de la [plantilla del Kemper Player](#plantilla-para-kemper-profiler-player), que lo trae activado. El editor de la pedalera lo ofrece como `TWO WAY`, en `Kemper`.

Vuelven tres cosas que merece la pena ver desde el suelo:

- **El rig en el que estás**, en la línea pequeña junto al nombre del banco, y ahí se queda, banco tras banco, hasta que cambia el rig. Caben once caracteres; un nombre más largo, de hasta 32, [se desplaza por la pantalla una vez](09-the-display.md#texto-desde-el-ordenador) cuando cambia el rig y cada vez que entras en un banco. La pedalera lo pregunta cada segundo, así que acierta aunque el rig se haya cambiado en el propio ampli.
- **Qué módulos de efecto están funcionando.** Un módulo que se enciende o se apaga se convierte en el Control Change que activa ese módulo —17 y 18 para los stomps A y B, 19, 20, 22 y 24 para C, D, X y MOD, 26 y 28 para delay y reverb, y 27 y 29, que conservan las colas— y se pasa al mismo mecanismo que [`LED_Feedback`](12-configuration-file.md#global_settings). Cualquier botón toggle que envíe uno de esos queda encendido o apagado igual que el ampli, en todos los bancos, tanto si el módulo se cambió con tu pie como con los botones del propio ampli o desde otro sitio. No se envía nada de vuelta por ello, así que los dos no pueden perseguirse, y el canal no tiene por qué coincidir: las respuestas del ampli no llevan canal.
- **El afinador.** Mientras el afinador del ampli está abierto, la pantalla de la pedalera es un afinador: la nota en letras del doble del tamaño grande y, debajo, una escala con una aguja, a la izquierda del centro cuando está baja y a la derecha cuando está alta, con una flecha en ese lado que indica hacia dónde girar. Afinada, la nota queda dentro de un recuadro y la aguja se rellena. Los LEDs de los botones también lo muestran, para leerlo desde el otro lado del escenario: una columna de dos, 1 y A cuando está muy baja, 2 y B un poco baja, 3 y C un poco alta, 4 y D muy alta, y los ocho encendidos cuando está afinada; sin nota se quedan apagados, y al cerrarse el afinador se encienden como estaban. El afinador está abierto lo abras como lo abras, con el pie o en el ampli, y un botón que envíe el CC 31, el `TUNR` de la plantilla del Player, está encendido mientras lo está. Al cerrarse vuelve la pantalla del banco tal como estaba; si el ampli deja de contestar durante tres segundos, la pedalera cierra también su afinador.

**Qué Kempers.** Las respuestas llegan por USB. En un **Profiler Player** es la misma toma a la que ya está conectada la pedalera: el Player hace de ordenador, alimenta la pedalera y habla MIDI por ahí, así que no hace falta nada más. Un Profiler en cabezal o un Stage tendrían que llegar a la entrada MIDI propia de la pedalera, que el hardware no tiene, así que ahí la pedalera sigue hablando en una sola dirección, como antes.

<details><summary>Por dentro</summary>

La pedalera envía al ampli el mensaje que le pide que informe de lo que hace a partir de ese momento, y lo repite cada cinco segundos, que es lo que le dice al ampli que sigue habiendo alguien al otro lado. De los ocho módulos, el ampli informa de seis por su cuenta; del delay y la reverb no, así que la pedalera pregunta por esos dos cada segundo, y por el nombre del rig también cada segundo. Pregunta por los ocho al arrancar y cada vez que cambia el rig. La baliza pide las lecturas del afinador solo mientras está abierto, así que el resto del tiempo no ocupan el cable. El modo seguro deja `Kemper_Mode` desactivado, así que no sale ni la baliza ni ninguna pregunta.

</details>

*Firmware 0.55 o posterior; el afinador, 1.07 o posterior, también en los LEDs, 1.50 o posterior.*

### Probado sin ampli

La conversación se probó contra `python/Kemper_Sim.py`, un Kemper de mentira que responde por el mismo enlace USB que usaría un Player: contesta a lo que pregunta la pedalera y te deja cambiar el rig, activar un módulo o afinar una cuerda para ver cómo lo sigue la pedalera.

```bash
.venv/bin/python python/Kemper_Sim.py
kemper> rig Brit Crunch DLX
kemper> dly
kemper> tune A -1500
kemper> sweep E
kemper> tuner
```

`tune` abre el afinador y le hace oír una nota, desviada en el número indicado, siendo 0 afinada y unos 3400 el final de la escala; `sweep` sube una cuerda hasta su nota desde abajo, y `tuner` lo cierra de nuevo, como hace el CC 31 desde la pedalera.

Todavía no se ha probado con un Kemper de verdad. Los números que usa —el `00 20 33` del fabricante, las funciones, las páginas de módulos, las del afinador y la baliza— son los de la documentación MIDI del Profiler y los de los controladores abiertos que hablan con él, y un test compara la lista del firmware con la de las herramientas, así que si algún ampli no está de acuerdo, el arreglo estará en esa tabla de números y en ningún otro sitio.


## GT-1000 en las dos direcciones

A una Boss GT-1000 o GT-1000CORE también se le puede preguntar por su estado. Los equipos Roland se leen como una gran tabla de direcciones, y la pedalera lee tres rincones de ella.

**Para activarlo**, marca **Talk to a GT-1000** en la pestaña **Global** del configurador (`GT1000_Mode` `Y` en el CSV); el editor de la pedalera lo ofrece como `TWO WAY`, en `GT-1000`. La pedalera habla con un solo equipo a la vez, así que `Kemper_Mode` y `GT1000_Mode` no pueden estar activados a la vez.

Lo que vuelve:

- **El patch en el que estás**, en la línea pequeña junto al nombre del banco, igual que el rig de un Kemper: caben once caracteres y el resto de los dieciséis se desplaza. La pedalera pregunta el número de patch cada segundo, así que un patch cambiado en la propia unidad aparece en menos de un segundo, y una letra del nombre editada en la unidad, al momento.
- **Qué efectos están encendidos, según los ASSIGN que ya tienes.** Una GT-1000 solo activa un efecto desde un Control Change a través de un ASSIGN, que configuras en la unidad: por ejemplo, fuente `CC#80`, destino `DELAY 1` `ON OFF`. La pedalera lee los dieciséis ASSIGN de cada patch al que llega y, por cada uno que esté activado, venga de un CC (1–31 o 64–95) y encienda y apague un efecto, sigue ese efecto: encendido o apagado, se pasa al LED feedback como ese CC, 127 o 0, así que cualquier botón toggle que lo envíe queda encendido o apagado igual que la unidad, en todos los bancos, tanto si el efecto se cambió con tu pie como en la unidad o desde otro sitio. No se envía nada de vuelta por ello, y el canal no tiene por qué coincidir. Los efectos que conoce son COMP, OD/DS 1 y 2, PREAMP 1 y 2, NS 1 y 2, EQ 1–4, DELAY 1–4, MASTER DELAY, CHORUS, FX1–FX4, REVERB y PEDAL FX.

Así que prepara primero la GT-1000, un ASSIGN por cada efecto que quieras en el suelo, y pon en los botones de la pedalera los mismos CC como toggle. Un patch con otros ASSIGN se sigue con los suyos, al entrar en él.

**Cómo conectarla.** Las respuestas llegan por USB, y el USB de la GT-1000, como el de la pedalera, es un dispositivo, no un host: no se pueden enchufar el uno al otro. Tienen que encontrarse en algo que haga de host para los dos y pase el MIDI entre ellos: un ordenador con un enrutador MIDI, o una caja host MIDI USB como una CME H2MIDI Pro o una iConnectivity mioXM, con el puerto de la pedalera enrutado al de la GT-1000 y de vuelta. Lo que pregunta la pedalera sale también por su salida DIN, así que un cable DIN a la MIDI IN de la unidad puede llevar las preguntas mientras las respuestas vuelven por el host.

<details><summary>Por dentro</summary>

Los mensajes de Roland son RQ1, que pide un tramo de las direcciones, y DT1, que lo lleva, según la MIDI Implementation de la unidad. La pedalera pregunta el número de patch cada segundo y, cuando cambia, el nombre y los dieciséis ASSIGN, y luego el interruptor de cada efecto que activa un ASSIGN, también cada segundo. Además escribe un 1 en la dirección `7F 00 00 01` cada cinco segundos: ningún documento de Roland la menciona, pero es lo que hace el editor de la unidad, y hace que la unidad informe de lo que se cambia en ella en el momento en que se cambia. Sin eso, la pedalera se pone al día igualmente en menos de un segundo. Un mensaje con la suma de comprobación mal se ignora. El modo seguro deja `GT1000_Mode` desactivado, así que no sale ninguna pregunta.

</details>

*Firmware 1.09 o posterior.*

### Probado sin GT-1000

La conversación se probó en la pedalera contra `python/GT1000_Sim.py`, una GT-1000 de mentira en el ordenador, que responde a lo que pregunta la pedalera con los propios mensajes de Roland y te deja cambiar el patch, configurar un ASSIGN o activar un efecto para ver cómo lo sigue la pedalera.

```bash
.venv/bin/python python/GT1000_Sim.py
gt1000> patch 12 Lead Boost
gt1000> assign 1 DELAY 1 81
gt1000> fx DELAY 1
```

Todavía no se ha probado con una GT-1000 de verdad. Las direcciones, la estructura de los ASSIGN y los números de destino son los de la MIDI Implementation de Roland para la GT-1000 (versión 4.01), y un test compara la tabla del firmware con la de las herramientas, así que si alguna unidad no está de acuerdo, el arreglo estará en esa tabla y en ningún otro sitio.

## En los dos sentidos con un Fractal

A un Fractal Axe-Fx III, FM3, FM9 o AM4 se le puede preguntar por USB cómo está, y de eso se encarga un programa pequeño en el ordenador, `Fractal_Bridge.py`: la pedalera muestra las escenas y los efectos por su nombre, y sus LED lo que está encendido de verdad, se haya cambiado con el pie, en el aparato o en su editor. El Fractal y la pedalera van los dos al ordenador por USB, y no hay nada que asignar en el Fractal. Sin ordenador en el escenario, usa la plantilla de la [FM3](#plantilla-para-fractal-audio-fm3), la [FM9](#plantilla-para-fractal-audio-fm9) o la [AM4](#plantilla-para-fractal-audio-am4), que solo envían.

El puente funciona con su propia plantilla, **`python/templates/Fractal_Bridge.csv`**:

| Bancos | Botones |
|---|---|
| 0, `SCEN` | Las escenas 1–8, cada una con las cinco primeras letras de su nombre; la que no tiene nombre dice `SC1`–`SC8`. La AM4 tiene cuatro |
| 1, `FX`, y 2, `FX2` | Encienden y apagan los efectos que tiene el preset, dieciséis como mucho, cada uno con su nombre: `DRV1` Drive 1, `DLY1` Delay 1. Cambian con el preset. Un botón sin nada que encender dice `-` |
| 3, `CTRL` | 1 y 2 el preset anterior y el siguiente, 3 el afinador, 4 el tap tempo; A B C D el Record, Play, Undo y Once del looper, encendidos según esté el looper |

Los nombres del preset y de la escena salen en la línea de arriba, `Plexi 50W / Rhythm`. Los pedales de expresión envían los CC 16 y 17 en el canal 1, que el puente deja pasar: para usarlos, asígnalos como **External 1** y **External 2** en **SETUP > MIDI/Remote**.

**Para ponerlo en marcha:**

1. Conecta el Fractal y la pedalera al ordenador por USB. En Windows, el Fractal necesita el controlador USB de Fractal Audio.
2. Carga `python/templates/Fractal_Bridge.csv` en la pedalera, desde cualquiera de los dos configuradores.
3. Arranca el puente:

```bash
.venv/bin/python python/Fractal_Bridge.py
```

Dice *Connected to FM3*, o el que encuentre. Déjalo funcionando mientras tocas; Ctrl+C lo para, apaga los LED y devuelve a los botones sus etiquetas. Si el Fractal está apagado, la pantalla dice *no Fractal* y el puente lo espera. Las opciones están en [Fractal_Bridge](13-command-line-tools.md#fractal_bridge-un-fractal-desde-la-pedalera): los efectos que encienden los bancos FX, en tu orden, y la nota del afinador en la pantalla.

**Sin un Fractal**, `--simulate` pone en su lugar una FM3 inventada con tres presets, para ver lo que hace en tu pedalera.

<details><summary>Por dentro</summary>

Los botones envían CC en el canal 16, las escenas del 30 al 37, los efectos del 40 al 55 y `CTRL` del 20 al 27, y al entrar en un banco sale el CC 19 con su número, para que el puente sepa qué nombres escribir. Lo que la pedalera envía en cualquier otro canal pasa al Fractal tal cual, así que puedes añadir bancos tuyos a la plantilla. El puente habla con el aparato con el SysEx del documento de Fractal [MIDI for Third-Party Devices](https://www.fractalaudio.com/downloads/misc/Axe-Fx%20III%20MIDI%20for%203rd%20Party%20Devices.pdf). El aparato no avisa cuando algo cambia, así que el puente pregunta unas ocho veces por segundo, de una en una: un cambio hecho en el aparato se ve en medio segundo más o menos, y uno hecho con el pie, en el acto. `LED_Feedback`, activado en la plantilla, enciende los botones, y los nombres van como [etiquetas de los botones](09-the-display.md#etiquetas-de-los-botones) y [texto desde el ordenador](09-the-display.md#texto-desde-el-ordenador). La plantilla es una configuración completa, que queda fuera de [Tu equipo](#tu-equipo-varios-aparatos-a-la-vez).

</details>

Probado en la pedalera simulada, que ejecuta el mismo firmware que la pedalera, con la FM3 inventada: los nombres, los LED siguiendo al aparato y a la pedalera, los presets y el looper. Todavía no probado con un Fractal de verdad; Fractal solo documenta estos mensajes para la Axe-Fx III, y se sabe por otros proyectos que la FM3, la FM9 y la AM4 contestan a los mismos. Si tienes uno, [cuenta qué tal va](https://github.com/Charles5150/midi-commander-custom/issues). La plantilla la hace `python/make_fractal_bridge_template.py`.

## Seguir a una MOD Dwarf

Una MOD Dwarf también puede encender los LEDs de la pedalera, con solo `LED_Feedback` (**Follow the computer** en la pestaña **Global** del configurador): cuando la Dwarf devuelve el CC de un control que la pedalera conmuta, los botones toggle que lo envían se encienden o se apagan como en la Dwarf, se haya cambiado el control como se haya cambiado. Solo entra por USB, porque la pedalera no tiene toma MIDI IN. Una Dwarf que informe en otro CC, o con otros valores, se sigue con un comando [`Listen`](06-commands.md#escuchar-otro-cc) en el botón.

Un usuario lo tiene funcionando ([discusión #83](https://github.com/Charles5150/midi-commander-custom/discussions/83)), aunque aquí no se ha probado:

- **Conexión**: la pedalera va directa al puerto USB-A host de la Dwarf, sin ordenador en medio. El ordenador solo hace falta para flashear y configurar la pedalera.
- **En la pedalera**: **Follow the computer** activado, y botones CC toggle. No hizo falta ningún comando `Listen`.
- **En la Dwarf**: **Enable MIDI feedback**, en *Web GUI → Settings → Advanced → MIDI Controllers*. Viene con la imagen personalizada Starless (release 17); el firmware oficial de MOD no lo tiene.
- **En los dos sentidos**: con una versión modificada de Starless 17 que deja compartir el mismo control a un pedal de la Dwarf y a un interruptor MIDI, las dos quedan sincronizadas se pulse la que se pulse, LEDs incluidos.

## Tres puertos USB

Con `USB_Ports` a 3 la pedalera aparece en el ordenador como tres puertos MIDI USB en vez de uno:

| Puerto | Nombre en macOS | Qué es |
|---|---|---|
| 1 | `MIDI Commander Custom Pedal` | La pedalera, como con un puerto. |
| 2 | `MIDI Commander Custom DIN` | Directo a la toma MIDI OUT. |
| 3 | `MIDI Commander Custom Config` | Otra vez la pedalera, para un segundo programa. |

**El puerto 2** convierte la pedalera en una interfaz MIDI USB para el equipo de su salida DIN. Lo que un programa manda ahí sale por la toma MIDI OUT tal como llegó, reloj y SysEx incluidos, y la pedalera no lo ve: no cambia de banco, no pisa pulsadores ni sigue ese reloj, y no se aplican `USB_MIDI_Thru`, `RealTime_Passthrough` ni el mapa MIDI. Así una DAW puede tocar el sinte que hay detrás de la pedalera por el puerto 2 y hablar con la pedalera por el puerto 1, cada cosa por su lado. Por el puerto 2 no vuelve nada, porque la pedalera no tiene toma MIDI IN.

**El puerto 3** es la misma pedalera que el puerto 1: lo que manda la pedalera sale por los dos, y escucha a los dos por igual. Un configurador recibe las respuestas por el puerto por el que preguntó. Está para un segundo programa: en Windows un puerto solo lo puede abrir un programa a la vez, así que mientras una DAW tiene el puerto 1, el configurador, la [página del navegador](14-in-the-browser.md) o las [herramientas de línea de comandos](13-command-line-tools.md) usan el 3. Las herramientas lo eligen solas cuando está, y nunca el puerto 2. Deja el puerto 3 desactivado en la DAW, o lo oirá todo dos veces.

Los puertos cambian la próxima vez que arranca la pedalera; flashear una configuración la reinicia. Una DAW configurada con un puerto necesita que vuelvas a elegírselo, porque cambian los nombres, y por eso un puerto sigue siendo lo normal. Con tres puertos la pedalera da además un número de serie USB propio, para que macOS y Windows la configuren como un aparato nuevo en vez de quedarse con el único puerto que recuerdan; la entrada de un puerto se queda en Configuración de Audio MIDI, desconectada, para cuando vuelvas. Cambiar de configuración en la pedalera (`NextConfig`) mantiene los puertos con los que arrancó.

Windows numera los puertos en vez de nombrarlos, `MIDIOUT2 (MIDI Commander Custom)` y así, y los núcleos de Linux antiguos los llaman `MIDI 1` a `MIDI 3`; las herramientas también conocen esos nombres, pero los tres puertos solo se han probado en macOS por ahora.

Necesita el firmware 1.04 (el bit 1 del byte global 6, junto a `USB_MIDI_Thru` en el bit 0).


## En orden por la salida DIN

Lo que llega por USB y sale por la toma MIDI OUT, ya sea por `USB_MIDI_Thru`, `RealTime_Passthrough`, el mapa MIDI o el puerto 2, sale en el orden en que llegó, y los mensajes de la propia pedalera no se meten en medio:

- **Start, Continue y Stop** salen detrás de lo que llegó antes que ellos: un Song Position o un Song Select mandado justo antes de un Continue o un Start llega primero al equipo, y este arranca donde se le dijo. El reloj es el único mensaje que puede adelantarse, como permite MIDI.
- **Un SysEx sale entero.** Uno largo, un volcado de presets, llega por USB a trozos; hasta que sale su `F7`, una pulsación, un pedal de expresión o una petición a un ampli lo esperan en la salida DIN, y salen justo detrás. Por USB salen al momento. Si el ordenador deja un SysEx sin terminar, los suelta al cabo de un segundo.
- **No se pierde nada** cuando el mapa MIDI genera más mensajes de los que llegaron.

Necesita el firmware 1.19; antes, un Continue podía llegar al equipo antes que su Song Position, una pulsación en medio de un volcado lo estropeaba, y un paquete USB lleno de mensajes traducidos perdía el último.


## Sin cables: Bluetooth MIDI

La pedalera no tiene radio, pero un adaptador Bluetooth MIDI hace sus veces sin tocar el firmware ni la configuración. Hay dos maneras, cada una con su adaptador:

- **En la toma MIDI OUT**, un CME WIDI Master u otro adaptador que se enchufe a una toma DIN. La pedalera sigue necesitando el USB para la alimentación, de un cargador USB o una batería externa, así que pedalera y adaptador no llevan cable hasta el ordenador o el iPad. El adaptador se alimenta de la toma MIDI OUT, lo que funciona cuando la toma le da corriente; si su luz no se enciende, sirve el WIDI Jack, el mismo adaptador con una toma USB-C para la alimentación. La segunda clavija del WIDI Master, su MIDI OUT, se queda sin enchufar, porque la pedalera no tiene MIDI IN. El adaptador lleva lo que la pedalera envía, solo en ese sentido.
- **En la toma USB**, un CME WIDI Uhost con 5 V en su toma de alimentación, de un cargador o una batería externa, que a su vez alimenta la pedalera. La pedalera ve un host USB y funciona como con un ordenador, en los dos sentidos: el reloj y el estado de los LED desde el iPad, las respuestas del Kemper o del GT-1000 a través de un ordenador, incluso el configurador.

Para emparejar, en un Mac abre **Configuración de Audio MIDI**, **Ventana › Mostrar estudio MIDI**, el botón de Bluetooth y **Conectar** junto al adaptador. En un iPad, conecta desde los ajustes de Bluetooth MIDI de la app que lo vaya a usar, AUM, Loopy Pro o GarageBand, o desde la app WIDI de CME; los dispositivos Bluetooth MIDI no aparecen en los ajustes de Bluetooth del propio iPad. Dos adaptadores WIDI se emparejan entre sí solos, así que un WIDI Master en la pedalera y otro en el MIDI IN de un ampli es un cable MIDI sin cable.

Bluetooth añade unos pocos milisegundos, que el pie no nota, y algo más en un escenario lleno de radio. Lo que peor lleva es el reloj: un delay o un looper que siga el reloj de la pedalera por Bluetooth puede bailar un poco, y ahí es mejor un cable.

Nada de esto se ha probado aún con la pedalera. Si usas alguno, una [incidencia](https://github.com/Charles5150/midi-commander-custom/issues) contando qué funciona será bienvenida.


## Traducir lo que llega

Un DAW, un secuenciador o un teclado conectados por USB rara vez hablan el idioma del pedal antiguo que cuelga del cable DIN: el DAW cambia de escena con un Program Change y el delay quiere dos CC; la rueda de modulación del teclado es el CC 1, y el volumen del ampli el CC 11 y al revés. El **mapa MIDI** pone la pedalera en medio y traduce.

Cada entrada dice **cuándo**, un mensaje que llega por USB, y en qué **se convierte**:

- **Cuándo**: su tipo, `Note`, `CC`, `PC`, `Pressure` (Channel Pressure) o `PitchBend`; su canal o cualquiera; su número (la nota, el CC, el programa) o cualquiera; y un rango de valores, de 0 a 127 si no se estrecha. Un `Note Off` cuenta como una nota de velocidad 0, el valor de un PC es su programa, y el de un pitch bend sus siete bits altos. La liberación de una nota, un `Note Off` o una velocidad 0, llega a todas las entradas de su nota sea cual sea su rango, así que un reparto por velocidad suelta la nota que tocó (firmware 1.12 o posterior).
- **Se convierte** en otro mensaje por la salida DIN: otro tipo, canal o número, vacío para el mismo, y el rango de valores llevado a otro. De 127 a 0 le da la vuelta, un solo valor envía siempre ese valor, y nada deja el valor como llegó. La liberación de una nota se convierte en un `Note Off` de la nota que toca la entrada, sea cual sea el rango; un `CC`, `Pressure` o `PitchBend`, en el valor de abajo del rango; y un `PC`, en nada, porque su programa se eligió al pulsar. Un PC hecho sin número toma el valor como programa, así que `CC 20` se convierte en el `PC` de su valor.
- O **ejecuta la lista de un botón**, indicada por banco, botón y pulsación corta, larga o doble, como hace un [`Macro`](06-commands.md#macros). La lista se ejecuta como la ejecutaría una pulsación, con sus comandos por USB y DIN; un `Note Off`, una velocidad 0 o un valor por debajo de 64 la ejecutan con sus toggles apagados, así que un pad pisado mantiene un toggle encendido.
- O **Nothing**, que solo detiene el mensaje.

Actúan todas las entradas que casan, así que un mensaje puede dar varios: dos entradas con el mismo PC envían dos CC. Un mensaje que ha casado con alguna entrada ya no sigue tal cual, salvo que una de ellas tenga marcado **also as it came**; lo que hacen las entradas sale tanto si `USB_MIDI_Thru` está activado como si no, y un mensaje que no casa con ninguna sigue por el thru como siempre. Hasta 32 entradas por configuración.

El mapa convive con todo lo demás que escucha la pedalera. [`Remote_Mode`](12-configuration-file.md#usb-midi) va primero, y un mensaje que pisa un pulsador no sigue; la selección de banco por PC o CC, `LED_Feedback` y el seguimiento de los programas del host siguen viendo un mensaje que el mapa ha traducido.

**En el configurador** es la pestaña **MIDI Map**, cada entrada con su **When** y su **Becomes**; el configurador web también la tiene.

**En el demo**, un PC en el canal 15 se convierte en CC 20 = 127 y CC 21 = el programa en el canal 2, la rueda de modulación en el canal 14 se convierte en el CC 11 del canal 1 dado la vuelta y además sigue tal cual, la nota 36 en el canal 14 mantiene encendido el afinador del banco global mientras está pisada, y el pitch bend del canal 14 se convierte en el CC 4.

### MidiMap_Settings

Una fila por entrada. Las celdas vacías toman el valor por defecto indicado.

| Columna | Valores | Significado |
|---|---|---|
| `In_Type` | `Note`, `CC`, `PC`, `Pressure`, `PitchBend` | El mensaje con el que casa. Una fila sin él se ignora. |
| `In_Channel` | `Any`, 1–16 | Por defecto cualquiera. |
| `In_Number` | `Any`, 0–127 | La nota, el CC o el programa. `Pressure` y `PitchBend` no tienen: déjalo vacío. |
| `In_Min`, `In_Max` | 0–127 | Los valores con los que casa. Por defecto 0 y 127. |
| `Out_Type` | `Note`, `CC`, `PC`, `Pressure`, `PitchBend`, `Run`, `Nothing` | En qué se convierte. Por defecto el mismo tipo. |
| `Out_Channel` | `Same`, 1–16 | Por defecto el mismo. |
| `Out_Number` | `Same`, 0–127 | Por defecto el mismo; un `Note` o `CC` hecho a partir de un `Pressure` o `PitchBend` necesita uno. |
| `Out_Min`, `Out_Max` | 0–127 | `In_Min`..`In_Max` llevado a estos. Los dos vacíos: el valor como llegó; solo uno: siempre ese valor. |
| `Run_Bank`, `Run_Button`, `Run_List` | 0–31, `1`–`D`, `Short` / `Long` / `Double` | La lista que ejecuta un `Out_Type` `Run`. |
| `Keep` | Y / N | Además tal cual llegó. |

<details><summary>Por dentro</summary>

Las páginas de un slot estaban llenas, así que el mapa vive en una segunda zona de extensión, dos páginas de flash por slot por encima de la página del banner de arranque, que las herramientas ven como la configuración que sigue tras la zona de doble pulsación. Empieza con la marca `EXT2` y solo cuenta si está. Una entrada ocupa 12 bytes, descritos en `flash_midi_settings.h`. El mapa se consulta en la interrupción USB, igual que el thru; una lista a ejecutar se pone en cola allí, ocho como mucho, y la ejecuta el bucle principal.

</details>

*Firmware 0.90 o posterior; un firmware anterior recibe todo lo demás y las herramientas avisan de que el mapa se ha quedado fuera.*

---

[← Editar en la pedalera](10-editing-on-the-pedal.md) · [Índice](README.md) · [El archivo de configuración →](12-configuration-file.md)
