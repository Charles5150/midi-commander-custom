# El configurador

[English](../en/03-the-configurator.md) · **Español**

El configurador, `python/gui_configurator.py`, es donde se monta una configuración: edita un CSV de configuración y lo intercambia con la pedalera por MIDI USB, sin drivers especiales. Ábrelo con el lanzador de la carpeta del repositorio, **Start Configurator.command** en macOS, **Start Configurator.bat** en Windows o `start-configurator.sh` en Linux, que además prepara las herramientas de Python la primera vez (mira [Primeros pasos](02-getting-started.md#2-instala-las-herramientas-de-python)), o desde la raíz del repositorio:

```bash
.venv/bin/python python/gui_configurator.py
```

<img src="../../images/gui_workflow.png" width="500">

Arriba está la cabecera: el nombre del archivo abierto, con **Unsaved changes** debajo mientras haya cambios sin guardar y, después de leer o escribir un slot, **N changes not on the pedal** mientras lo que hay en pantalla no sea lo que tiene ese slot: un clic los lista y ofrece escribirlos. Después de restaurar una copia o de una escritura que falla a medias no muestra nada, hasta que se vuelve a leer o escribir un slot. A la derecha están el **Slot** de la pedalera, **Read from the pedal** y **Write to pedal**. Lo demás que hace el configurador con los archivos y con la pedalera está en la barra de menús, **File**, **Edit** y **Pedal**. Bajo la cabecera las pestañas van en tres grupos, como en [el navegador](14-in-the-browser.md#la-página): **Edit**, lo que hacen los pulsadores (Buttons, Banks, Bank Enter, Bank Switch, Combos, Setlist y Expression); **Settings**, cómo se comporta la pedalera (Global, SysEx, MIDI Map y Presets); y **Play**, la pedalera en pantalla (Virtual Pedal y Monitor), que convierte la ventana en un escenario oscuro para leerla desde un atril. Cada grupo vuelve a la última pestaña que tenía abierta. Este capítulo recorre las pestañas en el orden en que se suele montar una configuración. Cada pestaña empieza con un resumen de una línea; la **?** de al lado abre los detalles.

La ventana es clara, u oscura si el ordenador está en modo oscuro, con IBM Plex Sans, las fuentes que vienen con las herramientas.

El programa está en inglés, así que aquí los nombres de botones, pestañas y campos van tal como los verás en pantalla.

## La cabecera y la barra de menús

Los atajos se dan como en macOS; en Windows y Linux Ctrl ocupa el lugar de Cmd.

**File** (archivo)

- **Open a CSV File…** (Cmd+O) abre un archivo de configuración; cualquier otro CSV se rechaza, y lo que está abierto se queda. También abre los de versiones anteriores y los del proyecto original de harvie256, con lo que les falte en su valor por defecto. Al arrancar se carga `python/demo-all-features.csv`, así que tienes todas las funciones a la vista desde el principio.
- **Start from Your Rig…** hace una configuración para los aparatos de tu equipo, hasta cuatro, cada uno en su canal MIDI, a partir de sus plantillas, y luego dice qué poner en cada aparato; mira [Tu equipo](11-devices.md#tu-equipo-varios-aparatos-a-la-vez).
- **Start Empty** empieza una configuración sin nada en los botones y con los ajustes en sus valores habituales.
- **Save** (Cmd+S) guarda los ajustes actuales en el archivo abierto, y **Save As…** (Cmd+Shift+S) en uno nuevo, que desde entonces pasa a ser el archivo abierto.
- La demo, el ejemplo y las [plantillas](11-devices.md) vienen con las herramientas y nunca se sobrescriben: al abrirlos son un punto de partida, y el primer **Save** pregunta dónde guardar tu copia.
- Abrir otro archivo o cerrar el configurador con cambios sin guardar pregunta antes.
- **Print a Cheat Sheet…** (Cmd+P) abre la configuración en el navegador como una página para imprimir, para el suelo, la banda o el técnico: un bloque por cada banco en uso con sus ocho pulsadores colocados como en la pedalera, sus etiquetas y lo que envía cada pulsación en palabras, con los nombres propios de un equipo conocido (`HX Stomp: Snapshot 1`); después el setlist en su orden con el tempo de cada canción, los pedales de expresión, la lista de encendido, los pulsadores de banco y las combinaciones. El **Imprimir** del navegador la pasa a papel o a PDF. Enseña los ajustes tal como están, guardados o no, y una configuración con un error no da ninguna. Mira [Cheat_Sheet](13-command-line-tools.md#cheat_sheet-una-página-para-imprimir). **Bank notes**, arriba en la página, añade las notas de la vista Stage.

**Edit** (editar)

- **Undo** (Cmd+Z) deshace el último cambio, y **Redo** (Cmd+Shift+Z; Ctrl+Z y Ctrl+Y en Windows y Linux) lo rehace: un campo, un comando, un banco pegado o movido, una canción cargada. Abrir un botón o una pestaña para mirarlos no es un cambio. El configurador mira si hay cambios cada segundo, más o menos, así que lo que se escribe en ese rato es un solo paso. El banco, el botón y la pestaña que se ven se quedan donde estaban. Deshace hasta 100 cambios; abrir otro archivo empieza de nuevo, y guardar no, así que deshacer más allá de un guardado vuelve a mostrar **Unsaved changes**.
- **Replace Commands…** cambia todos los comandos de un tipo, canal y número por otro, o mueve un canal, en toda la configuración; mira [Muchos bancos a la vez](04-banks.md#muchos-bancos-a-la-vez).

**Pedal** (pedalera), y la cabecera

- **Slot**, en la cabecera, elige cuál de las cuatro [ranuras de configuración](04-banks.md#cuatro-configuraciones) usan la lectura y la escritura. `Active` es la que está usando la pedalera. Escribir una ranura nunca toca las demás.
- **Read from the pedal** (Cmd+R) trae esa configuración de la pedalera conectada a un CSV que eliges, y lo carga.
- **Write to pedal** (Cmd+Shift+W, Ctrl+W en Windows y Linux), el único botón relleno, guarda el CSV, lo envía a la pedalera y la reinicia. Antes lee la ranura, unos 7 segundos, y lista lo que va a cambiar en ella al escribir, una línea por cambio, las 20 primeras y cuántas más, como hace [Diff_Config](13-command-line-tools.md#diff_config-qué-cambia); o dice que la ranura está vacía, que ya tiene exactamente esto o que no se pudo leer. Si el firmware de la pedalera es demasiado antiguo para una parte de la configuración, lo dice antes que nada: qué, el firmware que necesita y dónde, como `Timer needs 1.66: Bank 3 MIX, button A`. [Actualiza el firmware](02-getting-started.md#actualizar-el-firmware-más-adelante) o escríbela igualmente: la pedalera ignora esas partes o las toma por otra cosa. No se guarda ni se escribe nada hasta que dices que sí. Con la demo o una plantilla abierta escribe los ajustes tal como están sin guardarlos en ningún archivo. Escribir la ranura que la pedalera está usando la pone en pausa: suelta todo lo que tenga pulsado, muestra **RECEIVING CONFIGURATION** y no envía nada hasta el reinicio del final. Si la carga se corta a medias, la pedalera se reinicia sola 10 segundos después; vuelve entonces a escribir la ranura (firmware 0.79 o posterior).
- **Back Up All Slots…** lee cada ranura que tenga una configuración a una carpeta nueva con fecha, un CSV por ranura.
- **Restore a Backup…** vuelve a escribir una carpeta así, cada archivo en su ranura, después de enseñarte qué ranuras va a sustituir. Lo que tienen esas ranuras se guarda antes, en las versiones anteriores de aquí abajo, así que una restauración también se puede deshacer. Mira [Copias de seguridad](13-command-line-tools.md#copias-de-seguridad).
- **Previous Versions of the Slots…** deshace una escritura o una restauración. Cada **Write to pedal** guarda lo que tenía la ranura, tal como la leyó para listar los cambios, y **Restore a Backup…** lo que tenía cada ranura que sustituye, en `Midi Commander/Previous versions` dentro de tu carpeta de usuario: un CSV con fecha, `slot1-20261206-165834-DEMO_ALL.csv`, los cinco últimos de cada ranura, y ninguno si la ranura tenía lo mismo que el último guardado. La ventana los lista, del más reciente al más antiguo, con la ranura, el nombre de la configuración y cuándo. **Write Back to Slot N** abre uno y lo escribe en su ranura, enseñando antes lo que cambia, así que la ranura queda como estaba antes de la escritura; esa escritura guarda a su vez lo que sustituye. **Open** lo abre para mirarlo, o para guardarlo como un archivo propio; **Show the Folder** abre la carpeta. Una escritura equivocada antes de un concierto ya no hace perder un setlist.
- **Update Firmware…** flashea el firmware más nuevo, descargado de la última release en GitHub, o un archivo `.dfu` que elijas, sin mantener nada pisado con el firmware 0.58 o posterior. Cuando la vista en directo se conecta a una pedalera con un firmware más antiguo que el de la última release, el configurador ofrece él mismo la actualización, una vez por sesión. Mira [Primeros pasos](02-getting-started.md#actualizar-el-firmware-más-adelante).
- **Banner Text…** lee de la pedalera el [texto propio del banner](09-the-display.md#el-texto-propio-del-banner), y lo guarda, lo borra o lo deja como está.

## Buttons

Donde se ponen los comandos de cada botón. Mira [Botones](05-buttons.md) y [Comandos](06-commands.md).

1. Elige un banco y luego un botón de los ocho, colocados como en la pedalera: del 1 al 4 arriba, de la A a la D abajo. Cada uno enseña su etiqueta, su primer comando y una barra del color de lo que envía ese comando: Control Change, Program Change, nota, SysEx, banco u otra cosa, como dice la leyenda de debajo. El que estás editando sale recuadrado.
2. El editor se lee de arriba abajo en tres partes, con **Global** junto al nombre del botón. **When pressed** (al pisar) tiene la lista que envía una pulsación; **Once / Twice** (una vez / dos veces) la cambia por la que envían dos pulsaciones rápidas, y **Press at once** está al lado. **When held** (al mantener) tiene la lista que sale cuando el botón se mantiene más de **Long press after**, con **Momentary when held** y **Send Off only after a hold**. **Light and label** (luz y etiqueta) tiene la **label** (etiqueta), la de **when on** (encendido; mira [Una etiqueta para cuando está encendido](05-buttons.md#una-etiqueta-para-cuando-está-encendido)) y su **Label source** (cuándo se ve; mira [Etiquetas para un Shift](05-buttons.md#etiquetas-para-un-shift)), la de **while held** (al mantener; mira [Reveal](05-buttons.md#etiquetas-de-la-pulsación-larga)), el **LED light mode** (modo del LED) y el **exclusive group** (grupo exclusivo), y **Flash at the tempo**, **Reload when lit** y **Reset on bank change**.
3. Encima de cada lista, una frase dice qué hace, y vuelve a decirlo según la cambias: "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the next press. Lighting it switches off the others of group 1." Nombra el control de un equipo, un preset o un banco cuando los conoce, y dice cuándo sale el apagado: en la pulsación siguiente, al soltar o tras mantener. Un comando detrás de un `If` se dice con su condición: "loads program 10 (channel 1) if value 1 = 0". Una lista vacía lo dice; las de dos veces y al mantener son opcionales, y una vacía no añade nada al archivo.
4. Cada lista tiene diez casillas de comando, de la A a la J, cada letra del color de lo que envía su comando. Elige el tipo de comando de una casilla y solo aparecen los campos que usa ese tipo. Desmarca **On**, junto a la letra de una casilla, para guardar su comando sin enviarlo; mira [Apagar un comando](06-commands.md#apagar-un-comando).

Lo que editas se guarda en memoria solo al cambiar de botón, de banco o de pestaña, y antes de guardar o de escribir en la pedalera, así que el botón **Apply Changes to Memory** de debajo de las casillas es opcional.

**Copy bank** y **Paste bank** copian un banco entero sobre otro: etiquetas, modos de LED, grupos, los comandos de pulsación corta, larga y doble con las etiquetas de la pulsación larga, los comandos que se envían al entrar en el banco y sus ajustes de los pedales de expresión. El destino queda idéntico al origen, así que lo que tuviera y el origen no, desaparece. Su nombre se conserva, porque una copia suele ser el principio de una variante. Pegar pide confirmación antes.

**Copy button** y **Paste button** hacen lo mismo con un solo botón: elige el botón que quieres copiar, pulsa **Copy button**, elige el que quieres sustituir, en el mismo banco o en otro, y pulsa **Paste button**. Su etiqueta, modo de LED, grupo, las seis casillas de marcar y sus comandos de pulsación corta, larga y doble pasan a ser los del botón copiado. Pegar pide confirmación antes.

**Copy to banks…** deja el botón que se está editando igual en un rango de bancos, y si quieres sube sus programas uno por banco; mira [Muchos bancos a la vez](04-banks.md#muchos-bancos-a-la-vez).

**Save song…** guarda el banco que se ve en un archivo propio, con lo que ejecuta en otros bancos, sus cadenas SysEx y los nombres de sus programas, y **Load song…** pone un archivo de canción en el banco que se ve, de esta configuración o de cualquier otra. Al cargar, lista lo que se ha movido o conviene revisar y pregunta antes de reemplazar el banco, nombre incluido. Mira [Canciones](04-banks.md#canciones-un-banco-en-un-archivo-propio).

### Aprender por MIDI

En vez de buscar qué CC envía un mando, deja que el configurador lo oiga. Pulsa **Learn** junto al tipo de comando de una casilla (el botón se pone naranja y dice **Stop**) y mueve el mando o pulsa el botón en el aparato. El primer Program Change, Control Change, nota, Pitch Bend o Channel Pressure que llegue rellena la casilla: su tipo, canal y número, y su valor si la casilla no tenía, así que un botón aprendido de un aparato que envía 127 envía 127. La casilla dice qué ha llegado y por qué puerto.

El configurador escucha todas las entradas MIDI del ordenador: un aparato conectado por USB, el puerto virtual de un DAW o la propia pedalera, cuyas pulsaciones también se pueden aprender. El reloj, el SysEx y parecidos se ignoran. Una casilla que ya es `CCInc` conserva su tipo y toma el canal y el número de CC, una `PCInc` conserva su tipo y toma solo el canal de un Program Change, y un [`Listen`](06-commands.md#escuchar-otro-cc) toma el CC y el valor que informa el equipo. Pulsa **Stop**, o espera 15 segundos, para dejarlo; aprender otra casilla para la primera. También funciona en las pestañas Bank Enter y Bank Switch.

### Desde el mapa MIDI de un equipo

O elige el comando por su nombre. **Device**, junto a **Learn**, abre un menú con los equipos para los que hay [plantilla](11-devices.md), cada uno con su mapa MIDI: **Line 6 HX Stomp > FS4**, **Eventide H90 > Perform 3**, **Strymon TimeLine > Looper record**. Lo elegido rellena el tipo, el número, los valores y el toggle como los quiere ese equipo; el canal se queda como estaba o, en una casilla vacía, pasa a ser el canal en que ya está ese equipo en esta configuración. Para el FM3, el H90 y la RC-600, que vienen sin ningún CC asignado, los números son los que usan sus plantillas y hay que asignarlos igual en el equipo.

Debajo, **More devices, from OpenMIDI** reúne 589 más, por fabricante: amplificadores, pedales, sintetizadores y modeladores de [OpenMIDI](https://github.com/Morningstar-Engineering/openmidi), los mapas MIDI que apuntan los usuarios de Morningstar, **Fender > Tone Master Pro > Looper PLAY/STOP**, **Boss > Katana > FX1 SW Toggle**. Están como los escribieron quienes los aportaron y aquí no se han comprobado, así que contrasta un número con el manual del equipo cuando no haga lo que dice su nombre. Un CC cuyos valores van desde 0 hacia arriba se elige como un toggle entre los dos extremos, y uno cuyos valores son todos 64 o más, o uno solo, como una pulsación que envía el más alto. Un equipo de la comunidad elegido una vez se suma a los de arriba, así que el siguiente comando para él está a un menú de distancia. Los equipos que tienen plantilla no están en él: los suyos son los mapas comprobados.

Un CC o un Program Change ya escrito muestra además, en verde, el nombre que le da el equipo: **HX Stomp: Snapshot 2**. El equipo de un canal es el que se eligió en él o, si no, aquel con plantilla cuyo mapa tiene la mayoría de los CC que la configuración envía por ese canal, al menos tres y cuatro de cada cinco; una configuración hecha a partir de una plantilla sale con nombres desde el principio. Un equipo de la comunidad nunca se adivina, porque cientos de mapas encajarían con casi cualquier cosa: elígelo una vez en ese canal. Los nombres siguen al número y al valor según se escriben.

<img src="../../images/gui_button_config.png" width="500">

## Banks

El nombre de 4 caracteres y la línea de información de 8 de cada banco, y adónde envían los pedales de expresión mientras está elegido. Mira [Bank_Naming](04-banks.md#bank_naming) y [BankExpression_Settings](08-expression.md#bankexpression_settings).

Para cada pedal:

- un CC y un canal, cada uno en `Default` para mantener los del propio pedal, `Off` en el CC para silenciar el pedal en ese banco, `Speed` para que marque la [velocidad de los LFO y las secuencias](08-expression.md#velocidad-de-los-lfo-y-las-secuencias), `Tempo` para que marque [el tempo](08-expression.md#el-tempo-bajo-el-pie), o `Wheel` o `Arrows` para que haga [scroll en el ordenador](08-expression.md#hacer-scroll-en-el-ordenador);
- el valor más bajo y el más alto que envía ahí, en BPM en Tempo, vacíos para mantener el rango del propio pedal.

### Mover un banco

Las flechas al principio de cada fila suben o bajan un banco un puesto. **Move bank … to place …** lleva un banco a cualquier sitio de una vez: mover el banco 12 al puesto 3 lo pone en el 3 y baja un puesto los bancos del 3 al 11, como al arrastrar una fila en una lista.

Todo lo que es del banco se va con él: su nombre, sus botones con sus tres listas de comandos, sus comandos al entrar y al salir y los ajustes de los pedales de expresión. Y todo lo que nombra un banco por su número se renumera para seguirlo, así que la configuración se comporta igual que antes:

- los comandos `Bank` en modo `GoTo` y `Page` (`Up`, `Down` y `Back` son relativos y se quedan como están);
- los comandos `If` que miran `Bank is` o `Bank is not`;
- los comandos `Macro`, que nombran el banco de la lista que ejecutan, y los `Button` que nombran un banco;
- los mismos comandos en la [lista de encendido](04-banks.md#al-encender);
- el [setlist](04-banks.md#setlist), el [banco de los botones globales](05-buttons.md#botones-globales), los [bancos sin reloj](07-tempo.md#adónde-va-el-reloj) y las [combinaciones](05-buttons.md#dos-pulsadores-a-la-vez).

Un host que cambia de banco por número, con **Change bank from MIDI** (`Bank_Change_Mode`) en la pestaña Global, está fuera de la configuración: si nombra un banco que has movido, cámbialo también allí.

## Bank Enter

Los comandos que envía cada banco cuando llegas a él y, debajo de un comando `Leave`, cuando sales. Mira [BankEnter_Settings](04-banks.md#bankenter_settings).

## Bank Switch

Las listas de comandos de los pulsadores Bank Down y Bank Up, una por pulsador y duración de pulsación, una **Label** para cada pulsador en su pulsación corta, que sale en la pantalla con `MIDI only`, y ahí también **Momentary when held**. Solo salen cuando lo dice **Bank switches** (`Bank_Switch_Mode`) en la pestaña Global. Mira [BankSwitch_Settings](04-banks.md#bankswitch_settings).

<img src="../../images/gui_bank_switch.png" width="500">

## Combos

Dos pulsadores pisados a la vez, una combinación por fila: los dos pulsadores, el banco en el que cuenta o todos los bancos, y la lista que ejecuta, indicada por banco, botón y pulsación corta, larga o doble. Cuánto espera un pulsador al otro es **Two switches together within** en la pestaña Global. Mira [Combo_Settings](05-buttons.md#combo_settings).

## MIDI Map

Lo que llega por USB traducido para el equipo de la salida DIN, cada entrada en dos líneas: **When**, el tipo, canal, número y valores que casan, y **Becomes**, el mensaje que envía en su lugar o la lista de botón que ejecuta. Los campos de la segunda línea siguen a su tipo. **Add an entry** y **Remove** las añaden y las quitan, hasta 32. Mira [Traducir lo que llega](11-devices.md#traducir-lo-que-llega).

## Presets

Un nombre para cada programa 0–127, de hasta 8 caracteres, en cuatro columnas. Una etiqueta, un nombre de banco o una línea de información con `$N` muestra el nombre en lugar del número. Mira [Nombres de preset](09-the-display.md#nombres-de-preset).

## Setlist

El orden que siguen Bank Up / Down cuando **Follow the setlist** (`Setlist_Mode`) está activado: un desplegable por posición, con cada banco por número y nombre. La lista termina en la primera fila vacía. Mientras **Follow the setlist** está desactivado, una línea lo dice. **Setlist 1** a **Setlist 4**, encima, eligen cuál de los cuatro editas, y **Name** le pone nombre. **Import setlist…** lee uno exportado de BandHelper, OnSong, AbleSet o un archivo de texto; mira [Importar un setlist](04-banks.md#importar-un-setlist). **Song MIDI…** escribe lo que BandHelper u OnSong deberían enviar al cargar cada canción; mira [El MIDI de las canciones](04-banks.md#el-midi-de-las-canciones-para-bandhelper-y-onsong). Mira [Setlist](04-banks.md#setlist).

## Expression

Todo sobre los dos pedales de expresión, pedal a pedal: extremos, curva de respuesta, invertir, canal, los interruptores de punta y talón, el rango de salida y el auto-engage. Mira [Pedales de expresión](08-expression.md).

- **Output**, qué envía: un CC, Pitch Bend o un CC de 14 bits, la [velocidad de los LFO y las secuencias](08-expression.md#velocidad-de-los-lfo-y-las-secuencias), `Wheel` o `Arrows` para [hacer scroll en el ordenador](08-expression.md#hacer-scroll-en-el-ordenador), `Switches` para [una caja de pulsadores](08-expression.md#una-caja-de-pulsadores-en-el-jack), `Zones` para [un pedal por tramos](08-expression.md#zonas-un-pedal-por-tramos), o una [cadena SysEx](08-expression.md#un-parámetro-por-sysex). Las dos últimas filas del pedal ponen los tres pulsadores de la caja y los botones de las zonas.
- **Send on entering a bank**; mira [Enviar la posición al entrar en un banco](08-expression.md#enviar-la-posición-al-entrar-en-un-banco).
- Cómo recoge un CC que se quedó en otro valor, `Jump`, `CatchUp` o `Scaled`; mira [Recoger un CC sin saltos](08-expression.md#recoger-un-cc-sin-saltos).
- Su valor en la pantalla mientras se mueve, `Off`, `Number`, `Bar` o `Bar+Label`; mira [Su valor en la pantalla](08-expression.md#su-valor-en-la-pantalla).

**Connect live view** enseña la posición del pedal y el CC que se está enviando, leídos de la pedalera en tiempo real.

Para calibrar un pedal:

1. Pulsa **Calibrate**.
2. Recorre el pedal despacio del talón a la punta y vuelta, un par de veces.
3. Pulsa **Done**.

Los extremos se rellenan con un pequeño margen, para que siempre se llegue a 0 y a 127. Una gráfica dibuja el recorrido mientras lo haces, y **Done** avisa si el cable, el interruptor de polaridad o el potenciómetro no están bien, y dice qué cambiar: mira [Conectar y calibrar](08-expression.md#conectar-y-calibrar).

## SysEx

Los dieciséis mensajes SysEx guardados, con el número de bytes, o un aviso cuando una línea no se puede leer, según escribes. Mira [SysEx_Strings](06-commands.md#sysex_strings).

## Global

Los ajustes de toda la pedalera, en grupos: Configuration, Presses, LEDs, Banks, USB MIDI y Power. Cada ajuste tiene un nombre claro, una pista corta y, en letra pequeña, su etiqueta en el CSV, que es el nombre que usa la [referencia](12-configuration-file.md#global_settings). Los ajustes con pocas opciones son desplegables o casillas, y los números se quedan dentro de su rango válido. En Power, la **Power on list** guarda los comandos que se envían una vez al arrancar la pedalera; mira [Al encender](04-banks.md#al-encender).

## Virtual Pedal

La pedalera tal como está ahora mismo, para probar una configuración sin ponerte encima.

- Está dibujada como la pedalera: cinco pulsadores por fila, con Bank Up y Bank Down a la derecha.
- Cada LED sale con su brillo real, incluidos los que parpadean y los atenuados.
- Entre las filas está la pantalla de la pedalera, copiada píxel a píxel, así que los avisos superpuestos y las celdas de toggle invertidas se ven exactamente como en la pedalera.

Pulsa **Connect**, y luego haz clic en un pulsador para darle un toque, mantén el botón del ratón para una pulsación larga, o haz doble clic rápido para una doble. La pulsación sigue exactamente el mismo camino que un pie, así que las pulsaciones largas y dobles, los pulsadores de banco y todo lo que envían se comportan como en la pedalera. Un pulsador que mantienes aquí se suelta solo a los 10 segundos. Debajo de la pedalera están los ocho valores que guardan los comandos `Value`.

Comparte la conexión con la pestaña Expression.

*Necesita el firmware 0.27 o posterior.*

<img src="../../images/gui_virtual_pedal.png" width="500">

### El autotest del hardware

Un pulsador se gasta poco a poco: tras un año o dos de pisotones, alguno empieza a disparar dos veces con una sola pisada de vez en cuando, y en el escenario eso es un delay que se enciende y se apaga en el acto. **Start the self-test**, debajo de la pedalera, lo descubre en casa. Mientras dura, los pulsadores solo cuentan sus pisadas: no se envía nada y ningún toggle cambia, así que el equipo puede seguir conectado.

- Pisa cada uno de los diez pulsadores unas cuantas veces, como en un concierto. Su cuenta va saliendo.
- Mira los LEDs: se encienden uno tras otro, luego todos a la vez, y vuelta a empezar. Uno que se queda apagado es un LED muerto.
- Barre cada pedal de expresión despacio, de talón a punta y vuelta, parándote aquí y allá.

**Stop and check** dice lo que ha encontrado: un pulsador que ha rebotado, pisado otra vez a menos de 50 ms de soltarlo, cosa que un pulsador sano nunca hace; uno que ha estado abajo todo el rato; un pedal de expresión cuya lectura ha saltado y ha vuelto en el acto, un potenciómetro que rasca o un cable flojo; y los pulsadores que no se han pisado. Un rebote o dos en unas decenas de pisadas hay que vigilarlo; uno cada pocas pisadas quiere decir que hay que cambiar el pulsador. El configurador web tiene la misma prueba en su pestaña Live pedal, y `Self_Test.py` en la línea de comandos.

La pedalera vuelve a la normalidad sola tres segundos después de que el configurador deje de preguntar, así que un cable que se suelta a mitad no deja nada colgado. Los pedales de expresión siguen enviando mientras se barren, como al calibrarlos.

*Necesita el firmware 1.40 o posterior.*

## Monitor

Todos los mensajes MIDI que llegan al ordenador, según llegan: lo que envía la pedalera y lo que trae cualquier otra entrada, un aparato USB o el puerto virtual de un DAW. Para averiguar qué envía de verdad un aparato, y para ver de un vistazo que un botón envía lo que querías. También oye una entrada que se enchufa mientras escucha, o la pedalera cuando vuelve de reiniciarse, sin volver a pulsar **Start**.

Pulsa **Start** y cada mensaje ocupa una fila:

- el tiempo desde Start, y desde la fila de arriba, en segundos con milésimas, así que se puede cronometrar un `Wait`, una `Ramp` o el paso de un `LFO`;
- el puerto por el que ha llegado y su canal;
- una lectura en claro, como `CC 7 Volume = 100`, `Note On 60 (C4) velocity 90`, `MMC Play` o `Kemper`;
- sus bytes tal cual, en hexadecimal.

Las casillas enseñan u ocultan cada tipo de mensaje: notas, CC, PC, Pitch Bend y presión, SysEx, mensajes de sistema (Start, Stop, Song Select…), reloj, y las respuestas de la pedalera al propio configurador. El reloj, 24 por pulso, y esas respuestas, muchas por segundo mientras la Virtual Pedal está conectada, empiezan ocultos. **Channel** y **Port** afinan más. Los filtros también se aplican a lo que ya ha llegado, sobre los últimos 2000 mensajes, así que un mensaje que tapaba un filtro no se pierde. El reloj y las respuestas de la pedalera se cuentan aparte, 2000 de cada, así que no echan a los demás.

La lista sigue los mensajes nuevos mientras está al final; si subes, se queda donde estás. **Clear** la vacía y vuelve a contar el tiempo desde cero, y **Stop** cierra las entradas.

Ve lo que llega al ordenador: lo que el ordenador envía a la pedalera no vuelve a él.

<img src="../../images/gui_monitor.png" width="500">

---

[← Primeros pasos](02-getting-started.md) · [Índice](README.md) · [Bancos →](04-banks.md)
