# Herramientas de línea de comandos

[English](../en/13-command-line-tools.md) · **Español**

Todo lo que hace el configurador se puede hacer también desde un terminal, que viene bien para scripts, copias de seguridad y un flasheo rápido antes de un bolo. Ejecuta las herramientas desde la raíz del repositorio, con la pedalera conectada por USB en modo normal, no en modo DFU. Los ejemplos usan el entorno que crea el [lanzador](02-getting-started.md#2-instala-las-herramientas-de-python), `.venv/bin/python`; en Windows escribe `.venv\Scripts\python` y `python\CSV_to_Flash.py`.

Las herramientas encuentran la pedalera por su nombre MIDI USB, `MIDI Commander Custom`, y comprueban la versión de su firmware antes de hacer nada. Con [tres puertos USB](11-devices.md#tres-puertos-usb) usan el tercero, `Config`, y nunca el del DIN.

## Elegir una ranura de configuración

`CSV_to_Flash.py`, `Flash_to_CSV.py` y `Diff_Config.py` trabajan sobre una de las cuatro [ranuras de configuración](04-banks.md#cuatro-configuraciones) de la pedalera:

- `--slot 1` a `--slot 4` elige la ranura;
- si no lo pones, usan la ranura que está usando la pedalera.

Si lees una ranura vacía, te lo dicen en lugar de sacar un CSV. El firmware anterior a la 0.24 tiene una sola configuración, y con él las herramientas rechazan cualquier ranura que no sea la 1.

## CSV_to_Flash: enviar una configuración a la pedalera

```bash
.venv/bin/python python/CSV_to_Flash.py my-config.csv
.venv/bin/python python/CSV_to_Flash.py --slot 2 my-config.csv
```

Comprueba el CSV, dice cuánto ocupa la configuración y pregunta `Continue? (y/N)` antes de escribir nada; `--yes` o `-y` se salta la pregunta. Si el firmware de la pedalera es demasiado antiguo para algo de ella, lista qué y dónde, con el firmware que necesita cada cosa, y pregunta `Write it anyway? (y/N)`; con `--yes` lo dice y escribe. Luego escribe la ranura y reinicia la pedalera. Termina con 0 cuando la ranura queda escrita, 1 cuando a la pregunta se responde que no, no encuentra la pedalera o no puede elegir la ranura, 2 cuando el CSV tiene un error, 3 cuando la pedalera deja de contestar antes de escribir nada, y 4 cuando falla una escritura o la pedalera desaparece a mitad de ella y la ranura queda incompleta: escríbela otra vez.

## Flash_to_CSV: leer una configuración de vuelta

```bash
.venv/bin/python python/Flash_to_CSV.py current-config.csv
.venv/bin/python python/Flash_to_CSV.py --slot 3 slot3.csv
```

Escribe lo que tiene la pedalera en un CSV que puedes abrir en el configurador, incluido cualquier cambio hecho con el [editor de la pedalera](10-editing-on-the-pedal.md). Si no puede escribir el archivo, dice por qué y termina con 2, igual que `Backup_Slots.py backup`.

## Diff_Config: qué cambia

```bash
.venv/bin/python python/Diff_Config.py my-config.csv
.venv/bin/python python/Diff_Config.py --slot 2 my-config.csv
.venv/bin/python python/Diff_Config.py old.csv new.csv
```

Con un CSV, lee la ranura de la pedalera y dice qué cambiaría escribir ahí el CSV; con dos, qué cambia del primero al segundo. No escribe nada. Con `--keep CARPETA` además guarda la ranura tal como la leyó en esa carpeta, como un CSV con fecha, los cinco últimos de cada ranura, como hace el configurador antes de cada escritura para poder [deshacerla](03-the-configurator.md#la-cabecera-y-la-barra-de-menús). Una línea por cambio, en palabras normales, y al final cuántos:

```text
Slot 1 holds "DEMO ALL". Writing my-config.csv to it changes:
Global: Don't resend the same PC: on -> off
Bank 1 LOOP, button 4, long press: A CC: CC#: 5 -> 21, Toggle: off -> on
Bank 5 MEDI, button 2: B: CC Ch 2, CC# 7, On 127 added
3 changes
```

Así pillas la ranura equivocada o un archivo viejo antes de un concierto, y ves qué hace distinto de la tuya una configuración que te han pasado. Los dos lados se empaquetan primero tal como los guarda la pedalera, así que solo cuenta lo que llega a ella: no el orden de las columnas del CSV, sus comentarios ni un campo que el comando no usa. Un comando que pasa a otra letra aparece como cambiado en las dos. Leer la ranura tarda unos 7 segundos. Termina con 0 si no cambia nada, 1 si cambia algo, 2 si un CSV tiene un error y 3 si no se pudo leer la pedalera, como `diff`. Los dos configuradores enseñan la misma lista antes de escribir: mira [Write to pedal](03-the-configurator.md#la-cabecera-y-la-barra-de-menús) y [Write to pedal](14-in-the-browser.md#guardar-y-escribir).

## Cheat_Sheet: una página para imprimir

```bash
.venv/bin/python python/Cheat_Sheet.py mi-config.csv
.venv/bin/python python/Cheat_Sheet.py mi-config.csv --open
.venv/bin/python python/Cheat_Sheet.py mi-config.csv -o hoja.html --device 2="Tone Master Pro"
```

Escribe la configuración como una página para imprimir, `mi-config.html` junto al CSV salvo que `-o` diga otra: las etiquetas de cuatro caracteres dicen poco a la banda o al técnico. Un bloque por cada banco en uso, con sus pulsadores colocados como en la pedalera, 1–4 arriba y A–D abajo, cada uno con su etiqueta, su etiqueta de pulsación larga y lo que envían sus pulsaciones corta, larga y doble en palabras; un comando que entiende un equipo conocido va con el nombre que le da el equipo, como `HX Stomp: Snapshot 1`. Un [botón global](05-buttons.md#botones-globales) muestra lo que toma del banco reservado, con la nota `global, from bank 30`. Debajo de un banco, lo que envía al entrar y adónde apuntan sus pedales. Antes de los bancos, el setlist en su orden con el tempo de cada canción, sacado de un **Tap Set** en la lista de entrada de su banco, los pedales de expresión, la lista de encendido, los pulsadores de banco y las combinaciones. `--open` la abre en el navegador, cuyo **Imprimir** la pasa a papel o a PDF. El equipo de cada canal se deduce de los comandos, como hacen los configuradores; `--device CANAL=NOMBRE` indica uno que no encuentran, cualquier nombre de su menú **Device**, y puede repetirse. Antes se empaqueta tal como lo guarda la pedalera, y una configuración con un error no da página y termina con 2. Los dos configuradores hacen la misma página: **Print a Cheat Sheet…** en el [menú File](03-the-configurator.md#la-cabecera-y-la-barra-de-menús) y **Print a cheat sheet** [en el navegador](14-in-the-browser.md#guardar-y-escribir).

Las notas de cada banco de la [vista Stage](14-in-the-browser.md) del navegador, tono, cejilla, avisos o letra, también se imprimen si se marca **Bank notes**, arriba en la página: bajo el nombre de cada banco, con sus saltos de línea, y también los bancos que solo tienen una nota. La casilla sale cuando la configuración tiene alguna nota, y empieza sin marcar, porque una letra larga añade páginas. `--notes` la marca desde el principio.

Con un [`Global_Channel`](06-commands.md#un-canal-o-varios) puesto, todo aparece en ese canal, tal como sale. Un comando con un `Chan` encima muestra los canales y la salida que elige el `Chan`, como `CC Ch 1 2 3` o `(DIN only)`.

## Song: un banco como archivo

```bash
.venv/bin/python python/Song.py save mi-config.csv 12
.venv/bin/python python/Song.py load otra-config.csv S01_song_1.song.csv 5 -o otra-con-cancion.csv
```

**save** guarda el banco 12 como [archivo de canción](04-banks.md#canciones-un-banco-en-un-archivo-propio), con el nombre del banco salvo que `-o` diga otro, junto con las listas que ejecuta en otros bancos, sus cadenas SysEx y los nombres de sus programas. **load** pone la canción en el banco 5 de la configuración y escribe el resultado en el archivo que diga `-o`, sin tocar la configuración de partida; después lista lo que se ha movido o conviene revisar, como hacen los configuradores antes de cargar. Una canción que no cabe dice por qué y termina con 2, sin escribir nada.

## Rig: una configuración para tus aparatos

```bash
.venv/bin/python python/Rig.py HX_Stomp:1 TimeLine:2 BigSky:3 -o mi-equipo.csv
.venv/bin/python python/Rig.py --list
```

Hace una configuración para los aparatos de tu equipo, como **Start from Your Rig…** en el configurador de escritorio y **Start from your rig…** en el navegador: cada aparato con el nombre de su plantilla y el canal MIDI que tiene puesto, primero el principal, hasta cuatro; mira [Tu equipo](11-devices.md#tu-equipo-varios-aparatos-a-la-vez). Los demás cambian de preset con el principal salvo que se dé `--no-follow`. Luego dice qué poner en cada aparato. `--list` da los nombres de las plantillas. Un aparato o un canal con un error, dos aparatos en el mismo canal o un equipo sin bancos libres termina con 2 y no escribe nada.

## MainStage_Names: los nombres de los patches de un concierto

```bash
.venv/bin/python python/MainStage_Names.py ~/Music/MainStage/"Mi concierto.concert" --csv mi-config.csv
```

Pone los nombres de los patches de un concierto de MainStage en los [nombres de preset](09-the-display.md#nombres-de-preset) de la configuración, cada uno bajo su número de Program Change, para que `$N` muestre el patch; sin `--csv` solo los lista. `-o` escribe otro archivo y `--replace` quita los nombres de otros programas. Ver [Apple MainStage](11-devices.md#apple-mainstage). Una carpeta que no es un concierto termina con 2.

## Setlist_Import: un setlist de otra app

```bash
.venv/bin/python python/Setlist_Import.py viernes.csv --csv mi-config.csv --list 2
```

Pone un setlist exportado de BandHelper, OnSong, AbleSet o una hoja de cálculo, o un archivo de texto con una canción por línea, en el setlist `--list` (el 1 si no se indica) de la configuración, como hace **Import setlist…** en los configuradores: cada canción en el banco que lleva su nombre, o en un banco libre con su nombre, y su tempo como el del banco; mira [Importar un setlist](04-banks.md#importar-un-setlist). Sin `--csv` solo lista las canciones leídas. `-o` escribe otro archivo, `--name` da nombre al setlist (si no, el del archivo), `--no-new-banks` deja fuera las canciones que ningún banco lleva y `--no-tempo` no toca el tempo de los bancos. Un archivo sin canciones termina con 2.

## Song_MIDI: para BandHelper y OnSong

```bash
.venv/bin/python python/Song_MIDI.py viernes.csv --csv mi-config.csv -o viernes-midi.txt
```

Escribe lo que BandHelper u OnSong deberían enviar al cargar cada canción, en hexadecimal, como hace **Song MIDI…** en los configuradores: el cambio al banco de la canción, según el **Change bank from MIDI** de la configuración, con su título detrás (firmware 1.64), o solo el título de una canción que ningún banco lleva; mira [El MIDI de las canciones para BandHelper y OnSong](04-banks.md#el-midi-de-las-canciones-para-bandhelper-y-onsong). Sin archivo de setlist toma las canciones del setlist `--list` (el 1 si no se indica); sin `--csv`, solo títulos. Imprime los mensajes, o los escribe en `-o`, y dice por la salida de errores lo que no pudo colocar. La configuración solo se lee. Si no hay nada que leer termina con 2.

## import_openmidi: los equipos de la comunidad

```bash
git clone --depth 1 https://github.com/Morningstar-Engineering/openmidi
.venv/bin/python python/import_openmidi.py openmidi
```

Rehace `python/lib/openmidi.json`, los equipos de **More devices** en los configuradores, a partir de un clon de [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi). Los equipos que ya están en `devices.json` se dejan fuera.

## Copias de seguridad

`Backup_Slots.py` copia las cuatro ranuras a una carpeta de una vez, y las vuelve a poner.

```bash
.venv/bin/python python/Backup_Slots.py backup my-backup
.venv/bin/python python/Backup_Slots.py restore my-backup
```

**backup** lee a la carpeta cada ranura que tenga una configuración:

- `slot1.csv` a `slot4.csv`, cada uno una configuración normal que se puede abrir en el configurador o cargar por separado;
- `backup.txt`, con la fecha, el firmware y el nombre de cada ranura.

Si no le das carpeta, crea una con la fecha y la hora como nombre. En una carpeta que ya tiene una copia, los archivos de las ranuras guardadas se sustituyen, y el de una ranura que ahora está vacía cambia de nombre, `slot3-earlier.csv`, para que al restaurar no se escriba.

**restore** vuelve a poner una carpeta de copia:

1. Comprueba cada archivo antes de tocar la pedalera.
2. Enumera las ranuras que va a sobrescribir y pregunta antes; `--yes` o `-y` se salta la pregunta.
3. Escribe cada archivo en su ranura, y reinicia la pedalera una sola vez al final.

Las ranuras sin archivo en la carpeta se quedan como están. Una copia restaurada da los mismos bytes de los que se leyó, salvo que los ajustes que nunca tuvo una configuración de un firmware anterior se escriben con el valor que ya usaba la pedalera para ellos.

## Send_Text: escribir en la pantalla

```bash
.venv/bin/python python/Send_Text.py "Sweet Child"
.venv/bin/python python/Send_Text.py --banner "The Band  612 345 678"
.venv/bin/python python/Send_Text.py --button A DLY
```

Pone un texto en la línea de arriba de la pedalera, o con `--hex` imprime los bytes SysEx para que los envíe otro programa; con `--banner` lee, guarda o borra el texto propio del banner, y con `--button` escribe la etiqueta de un botón (firmware 1.34). Mira [Texto desde el ordenador](09-the-display.md#texto-desde-el-ordenador), [Etiquetas de los botones](09-the-display.md#etiquetas-de-los-botones) y [El texto propio del banner](09-the-display.md#el-texto-propio-del-banner).

## Link_Clock: a tempo con una sesión de Ableton Link

```bash
.venv/bin/pip install aalink                   # una vez: Ableton Link para Python
.venv/bin/python python/Link_Clock.py
.venv/bin/python python/Link_Clock.py --quantum 3 --stats 10
```

Se une a la sesión de Ableton Link de la red y envía a la pedalera reloj MIDI al tempo de la sesión, 24 pulsos de reloj por tiempo, hasta Ctrl+C. Activa `Clock_Follow` en la pedalera; mira [Desde una sesión de Ableton Link](07-tempo.md#desde-una-sesión-de-ableton-link).

- **Compases.** El primer pulso sale en una semicorchea, tras un Song Position que pone el compás de la pedalera donde está el de la sesión: `--quantum`, 4 por defecto, es la longitud del compás, y debe ser la de la sesión.
- **Play y stop.** Con el Start Stop Sync activado en las apps, el play de la sesión envía un Start en su siguiente compás, donde arrancan las apps de Link, y su stop envía un Stop en el acto, aunque la línea de tiempo salte a la vez, como cuando se une otra app; al unirse a una sesión que ya suena envía un Continue. `--no-transport` envía solo el reloj. Al salir, si la pedalera estaba sonando, recibe un Stop.
- **Adónde.** Al puerto propio de la pedalera por defecto; `--port` toma parte del nombre de otra salida, de `--list`, como un puerto virtual para un DAW.
- **Cómo de estable.** `--stats 10` dice cada 10 segundos cuánto se han desviado los pulsos de donde los pone el tempo. En un Mac fue de 0,5 a 1 ms de media, de vez en cuando 2 a 4 ms; la pedalera mide el tempo sobre dos tiempos, así que eso no lo mueve.

`aalink` es GPL-3.0, así que no está entre los requisitos de las herramientas: instálalo aparte, como arriba. Sin él, `Link_Clock` dice cómo.

## OBS_Bridge: OBS Studio desde la pedalera

```bash
.venv/bin/python python/OBS_Bridge.py --password <la contraseña de OBS>
.venv/bin/python python/OBS_Bridge.py --scenes "Camera,Screen,Be right back" --mic "Mic"
```

Se conecta al servidor WebSocket de OBS Studio y a la pedalera, con la [plantilla de OBS](11-devices.md#obs-studio-escenas-grabación-y-emisión) cargada, hasta Ctrl+C: los botones eligen escenas, graban, emiten y silencian, y los cambios de OBS los encienden y ponen el nombre de la escena en la pantalla.

- **Contraseña.** `--password`, o `OBS_WEBSOCKET_PASSWORD` en el entorno, tal como la da OBS en Herramientas > Configuración del servidor WebSocket > Mostrar información de conexión. Ninguna si la autenticación está desactivada. Con una equivocada el puente se para y lo dice.
- **Escenas.** Los botones eligen las ocho primeras escenas del panel Escenas de OBS, de arriba abajo; `--scenes` las nombra en su lugar, separadas por comas, en el orden de los botones 1–4 y luego 1–4 del banco siguiente. Un botón sin escena vuelve a encender el de la escena en programa.
- **Entradas.** MIC silencia `Mic/Aux` y DESK `Desktop Audio`, los nombres que les da OBS en inglés; `--mic` y `--desktop` nombran otras, tal como las lista el Mezclador de audio.
- **Dónde.** `--host` y `--port` (4455 por defecto) llegan a OBS en otro ordenador; la pedalera va enchufada al que ejecuta el puente. `--place` pone el nombre de la escena en otro sitio de la pantalla (`info` por defecto, a la derecha del nombre del banco), y `--channel` sigue a una plantilla pasada a otro canal. `--midi` toma parte del nombre de otro puerto, de `--list`.
- **Cuando OBS se va.** Si OBS no está abierto, o se cierra, la pantalla dice *no OBS*, los LED se apagan, y el puente lo vuelve a intentar cada tres segundos.

## AbleSet_Bridge: AbleSet desde la pedalera

```bash
.venv/bin/python python/AbleSet_Bridge.py
.venv/bin/python python/AbleSet_Bridge.py --host 192.168.1.20
```

Habla OSC con AbleSet y MIDI con la pedalera, con la [plantilla de AbleSet](11-devices.md#ableset) cargada, hasta Ctrl+C: los botones van a canciones y secciones, reproducen, paran, activan el loop y dan Go, y el estado de AbleSet enciende PLAY, LOOP y la canción que suena y pone los nombres de la canción y de la sección en la pantalla.

- **Dónde.** `--host` llega a AbleSet en otro ordenador, y `--port` a otro puerto OSC que no sea el 39051 de AbleSet; la pedalera va enchufada al que ejecuta el puente. AbleSet envía su estado al puerto 39061 de ese ordenador; `--listen` elige otro cuando ese está ocupado.
- **La pantalla.** `--place` pone la canción y la sección en otro sitio (`small` por defecto, toda la línea de arriba en letra pequeña), y `--channel` sigue a una plantilla pasada a otro canal. `--midi` toma parte del nombre de otro puerto, de `--list`.
- **Cuando AbleSet se va.** Si AbleSet no está abierto, o deja de contestar durante cinco segundos, la pantalla dice *no AbleSet*, los LED se apagan, y el puente vuelve a preguntar cada cinco segundos. Mientras tanto, los comandos de los botones siguen saliendo.

## Fractal_Bridge: un Fractal desde la pedalera

```bash
.venv/bin/python python/Fractal_Bridge.py
.venv/bin/python python/Fractal_Bridge.py --effects "Drive 1,Drive 2,Delay 1,Reverb 1"
.venv/bin/python python/Fractal_Bridge.py --simulate
```

Habla con una Axe-Fx III, FM3, FM9 o AM4 y con la pedalera, las dos conectadas al ordenador por USB, con la [plantilla del puente](11-devices.md#en-los-dos-sentidos-con-un-fractal) cargada en la pedalera, hasta Ctrl+C: las escenas y los efectos del preset por su nombre en los botones y encendidos según estén, el preset y la escena en la pantalla, el looper, el afinador y el tap.

- **Efectos.** Los bancos FX encienden y apagan los efectos que tiene cada preset, primero los drives y el wah, al final el ampli y la pantalla. `--effects` los fija, hasta dieciséis, con los nombres que les da el Fractal o con sus etiquetas, `Drive 1` o `DRV1`, en el orden de los botones; uno que el preset no tenga deja su botón en `-`.
- **El afinador.** El botón del afinador funciona por USB, pero el aparato solo envía la nota por su conector MIDI Out, con **Send Realtime SysEx** activado en sus ajustes. Con ese conector en una interfaz MIDI, `--tuner` toma parte del nombre del puerto de la interfaz, y la pantalla muestra la nota y las centésimas, `E -12`, mientras el afinador está encendido.
- **Puertos y canales.** El puerto del Fractal se encuentra por su nombre; `--device` toma parte de otro, de `--list`. `--device-channel` es el canal MIDI del aparato, 1 por defecto, que usan los botones de preset, `--channel` sigue a una plantilla pasada a un canal que no sea el 16, y `--midi` y `--place` son como en [OBS_Bridge](#obs_bridge-obs-studio-desde-la-pedalera), con los nombres en toda la línea de arriba, `small`, por defecto.
- **Cuando el Fractal se va.** Tras tres segundos sin respuesta los LED se apagan, la pantalla dice *no Fractal*, y el puente lo vuelve a buscar cada tres segundos.

## Kemper_Sim: un Kemper para probar Kemper_Mode sin tenerlo

```bash
.venv/bin/python python/Kemper_Sim.py
kemper> rig Brit Crunch DLX
kemper> dly
```

Responde a la pedalera como lo haría un Kemper Profiler, por la misma conexión USB que usa un Player. En su prompt:

| Comando | Qué hace |
|---|---|
| `rig <name>` | pone nombre al rig que enseña la pedalera |
| `a`, `b`, `c`, `d` | enciende o apaga el Stomp A, B, C o D |
| `x`, `mod`, `dly`, `rev` | lo mismo con los demás módulos |
| `tuner` | enciende o apaga el afinador |
| `tune <note> [offset]` | el afinador oye una nota, `E` o un número de nota, afinada o desviada en el offset |
| `sweep <note>` | el afinador oye la nota subir desde baja hasta afinada |
| `show` | lo que se supone que está haciendo el ampli |
| `quit` | termina |

Mira [Kemper en las dos direcciones](11-devices.md#kemper-en-las-dos-direcciones).

## GT1000_Sim: una GT-1000 para probar GT1000_Mode sin tenerla

```bash
.venv/bin/python python/GT1000_Sim.py
gt1000> patch 12 Lead Boost
gt1000> fx DELAY 1
```

Responde a la pedalera como lo haría una Boss GT-1000, con los mensajes RQ1 y DT1 de Roland. Arranca en un patch cuyos ASSIGN 1–4 activan OD/DS 1, DELAY 1, REVERB y CHORUS con los CC 80–83, y un CC de la pedalera activa el efecto como lo haría la unidad. En su prompt:

| Comando | Qué hace |
|---|---|
| `patch <n> [nombre]` | va al patch n y le pone nombre |
| `assign <n> <efecto> <cc>` | el ASSIGN n (1–16) activa ese efecto cuando llega ese CC |
| `fx <efecto>` | enciende o apaga un efecto, como su pulsador en la unidad |
| `show` | lo que se supone que está haciendo la unidad |
| `quit` | termina |

Mira [GT-1000 en las dos direcciones](11-devices.md#gt-1000-en-las-dos-direcciones).

## Update_Firmware: actualizar el firmware

```bash
.venv/bin/python python/Update_Firmware.py midi-commander-custom-<version>.dfu
```

`--newest` en lugar del archivo descarga de GitHub el `.dfu` de la última release. Comprueba el archivo `.dfu`, pregunta antes de flashear (`--yes` se salta la pregunta), pone la pedalera en modo DFU, la flashea y la vuelve a arrancar, sin mantener nada pisado con el firmware 0.58 o posterior. Mira [Actualizar el firmware más adelante](02-getting-started.md#actualizar-el-firmware-más-adelante).

## Stress_Test, Latency_Test y Endurance_Test: poner a prueba la pedalera

```bash
.venv/bin/python python/Stress_Test.py      # work the pedal hard for a minute and check it is still sound
.venv/bin/python python/Latency_Test.py     # how long a press takes to leave as MIDI, quiet and under load
.venv/bin/python python/Endurance_Test.py   # an hour at a gig's pace, checking nothing drifts
```

`Stress_Test.py` le da caña a la pedalera durante un minuto y comprueba que sigue en forma; `Latency_Test.py` mide cuánto tarda una pisada en salir como MIDI, en reposo y con carga; `Endurance_Test.py` la deja tocando sola una hora al ritmo de un concierto (`--minutes` para más), con una línea cada dos minutos más o menos, y al final dice si alguna ronda falló y cuánta pila no ha llegado a usar nunca la pedalera. Conviene pasarla la víspera de un concierto, después de actualizar el firmware. Las tres necesitan la configuración de demostración, `python/demo-all-features.csv`, en la pedalera, y ningún pie. Se describen en [CONTRIBUTING](../../../CONTRIBUTING.md#tests) (en inglés).

## Self_Test: los pulsadores, los LEDs y los jacks de expresión

```bash
.venv/bin/python python/Self_Test.py              # hasta Ctrl+C
.venv/bin/python python/Self_Test.py --seconds 60
```

El [autotest del hardware](03-the-configurator.md#el-autotest-del-hardware) de los configuradores, en la terminal: pisa cada pulsador unas cuantas veces, mira cómo se encienden los LEDs uno tras otro y barre despacio los pedales de expresión. Cada pisada escribe la cuenta de su pulsador; al final dice qué pulsador ha rebotado, se ha quedado abajo o no se ha pisado, y si algún pedal de expresión ha saltado. Mientras dura no se envía nada. Necesita el firmware 1.40 o posterior.

## Ver lo que envía la pedalera

Cualquier monitor MIDI lo enseña: MIDI Monitor en macOS, MIDI-OX en Windows, o `aseqdump -p 'MIDI Commander Custom'` en Linux.

<details><summary>Por dentro</summary>

Las herramientas intercambian la configuración como mensajes SysEx con el ID de fabricante `0x7D`:

| Comando | Número |
|---|---|
| borrar | 52 |
| escribir un bloque de 16 bytes | 54 |
| leer un bloque | 56 |
| versión | 58 |
| reiniciar | 60 |
| lecturas de los pedales | 62 |
| elegir una ranura | 64 |
| pisar un pulsador | 66 |
| el estado de la pedalera | 68 |
| la pantalla de la pedalera | 70 |
| poner texto en la pantalla | 72 |
| reiniciar en modo DFU, con los bytes de comprobación `44 46` | 74 |
| el texto propio del banner | 76 |
| la latencia de las últimas pisadas | 78 |
| mantener un pedal de expresión en una posición | 80 |
| escribir la etiqueta de un botón | 82 |
| el autotest del hardware: seguir, con los LEDs que encender, o terminar | 84 |

Los números están en decimal: 72 es el `48` de [Texto desde el ordenador](09-the-display.md#texto-desde-el-ordenador). Cada uno se contesta con su número más uno. Un borrado o una escritura que la flash no ha podido hacer se contesta con un byte más, `01`, desde el firmware 0.71, y las herramientas se detienen y lo dicen; un mensaje de longitud equivocada se ignora.

Los comandos de lectura necesitan el firmware 0.2 o posterior; las herramientas te avisan si la pedalera tiene uno anterior.

</details>

---

[← El archivo de configuración](12-configuration-file.md) · [Índice](README.md) · [En el navegador →](14-in-the-browser.md)
