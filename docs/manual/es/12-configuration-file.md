# El archivo de configuración

[English](../en/12-configuration-file.md) · **Español**

Una configuración es un CSV con varias secciones, cada una introducida por una línea que empieza por `*` y el nombre de la sección. Las líneas que empiezan por `#` son comentarios; un `#` en cualquier otro sitio forma parte de los datos, así que un banco puede llamarse `F#m`. El configurador lee y escribe este formato, y también lo puedes editar en una hoja de cálculo.

| Sección | Qué contiene | Se explica en |
|---|---|---|
| `Global_Settings` | Los ajustes de toda la pedalera | [más abajo](#global_settings) |
| `Bank_Naming` | El nombre y la línea de información de cada banco, y una nota opcional para Stage | [Bancos](04-banks.md#bank_naming) |
| `Button_Settings` | La etiqueta, la luz, las opciones y los comandos de pulsación corta de cada botón | [Botones](05-buttons.md#button_settings), [Comandos](06-commands.md) |
| `LongPress_Settings`, `DoublePress_Settings` | Los comandos de pulsación larga y doble | [Botones](05-buttons.md#longpress_settings) |
| `Combo_Settings` | Dos pulsadores pisados a la vez | [Botones](05-buttons.md#combo_settings) |
| `SysEx_Strings` | Dieciséis mensajes SysEx guardados | [Comandos](06-commands.md#sysex_strings) |
| `BankEnter_Settings` | Lo que envía cada banco al entrar y al salir | [Bancos](04-banks.md#bankenter_settings) |
| `BankSwitch_Settings` | Lo que envían Bank Up y Bank Down | [Bancos](04-banks.md#bankswitch_settings) |
| `PowerOn_Settings` | Lo que envía la pedalera una vez al arrancar | [Bancos](04-banks.md#poweron_settings) |
| `Setlist` | El orden que siguen Bank Up / Down, hasta cuatro setlists | [Bancos](04-banks.md#setlist) |
| `Expression_Settings`, `BankExpression_Settings` | Los dos pedales de expresión, y por banco | [Pedales de expresión](08-expression.md) |
| `MidiMap_Settings` | Lo que llega por USB, traducido | [Plantillas y equipos](11-devices.md#midimap_settings) |
| `Preset_Names` | Nombres para los programas 0–127, para `$N` en una etiqueta | [La pantalla](09-the-display.md#nombres-de-preset) |
| `Channel_Ports` | La salida de cada canal MIDI, USB, DIN o las dos | [Comandos](06-commands.md#todo-un-canal-a-una-salida) |

El archivo puede guardarse en UTF-8, con o sin la marca que pone al principio el **CSV UTF-8** de Excel, o en el Windows-1252 del **CSV** normal de Excel en Windows, o como su **Texto Unicode**. Las columnas pueden ir separadas por comas, o por los puntos y comas o tabuladores que escribe una hoja de cálculo en muchos países, España entre ellos; las herramientas guardan siempre comas. La pantalla solo dibuja las letras, cifras y signos del ASCII simple, así que en el nombre de la configuración, los nombres de banco, las etiquetas y las etiquetas de ciclo una letra con tilde va como la letra sin ella, `Canción` como `Cancion` y `Ñu` como `Nu`, las comillas tipográficas y las rayas como sus formas simples, y cualquier otra cosa, como `€`, como `?`. El configurador muestra el texto así al salir del campo. En un nombre o una etiqueta, `NA`, `None` o `Default` son palabras como cualquier otra; solo `nan` cuenta como vacío.

Un archivo escrito a mano se empaqueta tal como está escrito o dice qué está mal y dónde. `CommandType` se lee sin importar mayúsculas, así que `cc` es `CC`, y una columna de comando que falte en el archivo cuenta como vacía. Lo que la pedalera no puede hacer detiene el empaquetado con el sitio y el motivo, como `Button_Settings bank 2 button 3, command D (CC): Channel must be 1-16, not '17'`: un `CommandType` desconocido, un canal fuera de 1-16, un número de PC, CC o nota, un valor o una velocidad fuera de 0-127 (los programas se cuentan desde 0, así que el 128 de un equipo es el 127), un `Duration` fuera de 0-127 en los comandos que lo cuentan en pasos de 10 ms, una tecla, una acción o una opción cuyo nombre no se conoce, un Pitch Bend fuera de -8192 a 8191, un `OffValue` de CC fuera de 0-127 y distinto de 128, un número de `SysEx` por encima de 15, o un ajuste global que no cabe. Una columna que lleva `Y` o `N` acepta también `TRUE` y `FALSE`, como los escriben las hojas de cálculo, y `1` y `0`. El configurador comprueba lo mismo al pulsar **Save**, y no graba nada hasta que se corrige; `CSV_to_Flash.py` lo muestra y sale con el código 2.

## La configuración de demostración

**`python/demo-all-features.csv`** es la referencia: una configuración que usa todas las funciones, con un banco por función y etiquetas en los botones que dicen qué hace cada uno. Cárgala en el configurador para ver cómo está montada cualquier cosa, o flashéala para probar todo el firmware en la pedalera.

| Banco | Qué enseña |
|---|---|
| 0 | Un índice de comandos `Bank` que saltan a los demás bancos |
| 1 | Una distribución de looper: toggles de CC, los cuatro botones de pista como grupo exclusivo y una pulsación larga en un botón |
| 2 | Los tres modos de LED uno al lado del otro, y momentáneo frente a toggle |
| 3 | Program Change, con y sin Bank Select, un patch seleccionado al entrar, y PC solo por DIN con CC solo por USB (mantener P 0) |
| 4 | Teclas del teclado: sencillas, con modificadores, mantenidas y una combinación Down/Up |
| 5 | Teclas multimedia; si las mantienes, los mismos botones controlan una grabadora, con MMC, Song Select y Song Position |
| 6 | Tap tempo, arranque y parada del reloj (mantén CLK para el CC 21 tras una cuenta atrás), transporte, BPM arriba y abajo (mantén SYNC para 120 BPM), TREM, un trémolo en el CC 14 que sigue el tempo (mantenlo para el CC 21 en el siguiente compás), y un arpegio de cuatro notas manteniendo STRT, cuya velocidad marca el pedal 1 de `1/2` a `1/16` (`Speed`); con el reloj en marcha, la pantalla cuenta compases de 4 (`Beat_Counter`) |
| 7 | CC relativo, arriba y abajo, con y sin vuelta, VOL+ y VOL- que se repiten mientras se mantienen, y dos rampas de CC: un swell en toggle y una subida momentánea |
| 8 | Mensajes SysEx guardados, incluida una entrada vacía que no envía nada, y en pulsaciones largas uno con valor y checksum de Roland (SX64, SX/T, SX+); un WAH en D que el pedal 1 enciende y apaga solo; VOL en C, que convierte el pedal 1 en pedal de volumen (CC 7) mientras está encendido; y P2 X en B, que silencia el pedal 2 mientras está encendido |
| 9 | Notas y pitch bend, con duraciones y toggles; al mantenerlos, UP y DOWN fijan el rango de pitch bend (RPN 0), BLIP envía Channel Pressure y HOLD alterna un NRPN |
| 10 | Navegar entre bancos desde botones, absoluta y relativa; B, PREV, vuelve al banco de donde venías |
| 11 | Varios comandos encadenados en un botón, pulsación corta frente a larga, un botón de ciclo que recorre cuatro canales de ampli (D) y un boost que se enclava con un toque y es momentáneo si lo mantienes (4). Al entrar en el banco se envía CC 59 127 y al salir CC 59 0; mantener A silencia los canales 1, 2 y 3 con un solo CC |
| 12–29 | Un setlist: cada banco selecciona su patch al entrar y tiene controles de looper, con REC y PLAY enlazados con los del banco 1 y entre sí (`Link_Toggles`). En la canción 1 (banco 12), D es PG 2, que muestra el banco 31 como su segunda página; en las demás canciones D es un botón global, el tap del banco 30 |
| 30 | El banco reservado para los botones globales (`Global_Bank`): el tap en D, un toggle de mute en C y HOME en A. También las listas que ejecutan las cinco combinaciones: un toggle de afinador en B (CC 68), que ejecuta 3+4, y el borrado del looper en 4 (CC 5), que ejecuta 3+4 en la canción 1; LOCK en 3, que ejecutan B+C, GIG en 2, que ejecutan 3+C, y SET en 1, que ejecutan A+B: el siguiente [setlist](04-banks.md#varios-setlists), `FULL SET` o `ACOUSTIC` |
| 31 | La segunda página de la canción 1: siete toggles, FX1 a FX7 en los CC 60–66, y BACK en D. Al entrar en la página se envía CC 70 127 y al volver CC 70 0 |

Los dos pedales de expresión están configurados, uno lineal y otro logarítmico e invertido, con la punta y el talón funcionando como pulsadores. El pedal 1 activa solo el botón D, el WAH del banco 8 (y TRK4 en el banco 1), y lo apaga tras 600 ms en el talón. El pedal 2 envía una pareja de CC de 14 bits, CC 4 y 36. Los CC 102–111 por el canal 16 pulsan los diez pulsadores desde el ordenador. Los pulsadores 3 y 4 pisados a la vez activan y desactivan el afinador en todos los bancos, salvo en la canción 1, donde la misma pareja borra el looper. El banco 2 convierte el pedal 1 en una rueda de modulación entre 20 y 100, y el banco 7 lo silencia y hace del pedal 2 un volumen por el canal 2 que nunca baja de 40, CC 7 y 39. El pedal 1 [recoge un CC](08-expression.md#recoger-un-cc-sin-saltos) con `CatchUp` y enseña una barra mientras se mueve, y el pedal 2 con `Scaled` y enseña el número. B+C [bloquean los pulsadores](05-buttons.md#bloquear-los-pulsadores), 3+C encienden y apagan la [vista de directo](09-the-display.md#vista-de-directo), y A+B pasan del setlist `FULL SET` al segundo, `ACOUSTIC`. La pantalla marca el MIDI que entra (`MIDI_Monitor` `Mark`) y enseña el banner al encender (`Boot_Banner` `Normal`). Regenera el archivo con `python3 python/make_demo_config.py` después de añadir una función, para que siga cubriéndolo todo.

(`python/MeloConfig_10_Cmds - RC-600.csv` es una configuración real para una Boss RC-600. La plantilla de Google Sheets del proyecto original ya no está en línea, y además era anterior a varias columnas; empieza mejor por uno de los CSV.)

## Global_Settings

Los ajustes de toda la pedalera, como filas `Label,Value`. En el configurador son la pestaña **Global**, en los mismos grupos que aquí abajo: cada ajuste aparece ahí con el nombre de la segunda columna, y debajo, en letra pequeña, su etiqueta del CSV.

### Configuración

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `ConfigName` | Configuration name | hasta 16 caracteres | Se muestra en la pantalla al arrancar. |
| `Boot_Banner` | Banner at power on | Off / Slow / Normal / Fast | Al encender, el `ConfigName`, o el [texto propio](09-the-display.md#el-texto-propio-del-banner) de la pedalera si tiene uno, y la versión de firmware cruzan la pantalla una vez en letra grande, de derecha a izquierda, en lugar del nombre bajo la animación de arranque: a unos 37, 74 o 110 píxeles por segundo, unos cuatro segundos para un nombre completo en Normal. La pedalera funciona todo el rato: cualquier pulsador, o una pulsación desde el ordenador, lo corta en el acto y hace lo de siempre, y la pantalla del banco vuelve por debajo con lo que haya cambiado mientras tanto. El modo seguro se muestra encima. Por defecto Off. Necesita firmware 0.62 (byte global 46); un firmware anterior muestra el nombre como antes. |
| `Gig_View` | Gig view | Y / N | Arranca con la [vista de directo](09-the-display.md#vista-de-directo): el nombre de la canción y su línea de información en letras grandes en lugar de las etiquetas, que una pulsación devuelve durante tres segundos. Un comando `Bank` con la acción `GigView` la activa y desactiva. Por defecto N. Necesita el firmware 1.32 (bit 2 del byte global 46, junto a la velocidad del banner); un firmware anterior no muestra el banner cuando está activado. |
| `MIDI_Monitor` | MIDI monitor | Off / Mark / In / All | Lo que muestra la pantalla del MIDI ([Monitor MIDI](09-the-display.md#monitor-midi)): `Mark` una marca en la esquina de arriba a la derecha cuando entra MIDI por USB, `In` además el último mensaje recibido durante dos segundos, `All` el último mensaje recibido o enviado. Se dejan fuera el reloj y el active sensing. Por defecto Off. Necesita el firmware 1.35 (bits 3-4 del byte global 46, junto a la velocidad del banner); un firmware anterior a la 1.32 no muestra el banner cuando está activado. |
| `MIDI_Channel` | MIDI channel | 1–16 | Canal que usan los pedales de expresión (salvo que un pedal tenga el suyo). Los botones usan el canal de cada comando. Canal 1 si nunca se ha puesto. |
| `Global_Channel` | Global channel | Off / 1–16 | Lleva toda la configuración a un solo canal: todos los mensajes salen por él en lugar del canal guardado en cada comando, pedales incluidos. Off deja cada comando en el suyo. Un comando `Chan` nombra sus canales a propósito, así que no se toca. Por defecto Off. |
| `Exp1_CC`, `Exp2_CC` | Expression pedal 1 CC, Expression pedal 2 CC | 1–127 | Número de CC que envía cada pedal de expresión. Por defecto 11 y 4. |

### Pulsaciones

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `Long_Press_ms` | Long press after | 100–2500 | Tiempo que hay que mantener para que una pulsación sea larga, en los botones de comandos y en Bank Up / Down. Por defecto 500. |
| `Double_Press_ms` | Double press within | 100–1000 | Tiempo que puede tardar la segunda pulsación de una pulsación doble. Un botón con comandos de pulsación doble en el banco actual espera este tiempo tras un toque antes de enviar su pulsación corta. Por defecto 300. |
| `Combo_ms` | Two switches together within | 20–250 | Cuánto espera un pulsador de una [combinación](05-buttons.md#combo_settings) a que llegue el otro. Solo esperan los pulsadores que forman parte de una combinación en el banco actual, y solo este tiempo, antes de hacer lo que hacen por separado. Por defecto 80, que un pie sobre dos pulsadores consigue sin problema. |
| `Remember_State` | Remember state | Y / N | Arrancar en el último banco con todos los toggles como estaban, también los de las listas de pulsación larga y doble. |
| `Edit_Lock` | Lock on-pedal editing | Y / N | Impide que los dos pulsadores de banco mantenidos a la vez abran el [editor de la pedalera](10-editing-on-the-pedal.md), para una pedalera que no debe cambiar bajo el pie de nadie. Solo se puede desbloquear desde aquí, o durante una sesión arrancando en [modo seguro](10-editing-on-the-pedal.md#modo-seguro). Por defecto N. |

### LEDs

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `LED_Brightness` | Brightness | 1–100 | Brillo de un LED encendido, en porcentaje. Por defecto 100. Las configuraciones escritas antes de la 0.9 se leen como 100. |
| `LED_Rest_Brightness` | Brightness at rest | 1–100 | Brillo de los LEDs encendidos en reposo por los modos Reverse y AlwaysOn. Por defecto 100; bájalo para distinguir un botón activo de uno en reposo. |
| `Bank_Up_LED_Mode`, `Bank_Down_LED_Mode` | Bank Up LED, Bank Down LED | Normal / Reverse / AlwaysOn | Comportamiento del LED de los pulsadores de banco (mira [Modos de LED](05-buttons.md#modos-de-led)). |
| `LED_Feedback` | Follow the computer | Y / N | Un Control Change, Note On o Note Off que llega por USB pone en el estado que describe a todos los toggles cuyo comando `CC` o `Note` tenga el mismo canal y número: su LED, su casilla de la pantalla y lo que enviará su siguiente pulsación lo siguen. Se actualizan todos los bancos, y también la lista de pulsación larga. Un CC cuenta como «on» cuando su valor está más cerca del `OnValue` del comando que de su `OffValue`; un comando sin `OffValue` solo reacciona a su `OnValue`. Un Note On con velocidad es «on», y un Note Off o velocidad 0 es «off». Solo cambia el estado: no se envía nada, así que un ordenador que devuelve como eco los mensajes de la pedalera no provoca ningún bucle. Mientras duerme se guarda el estado, y los LEDs vuelven bien al despertar. Una lista con un comando [`Listen`](06-commands.md#escuchar-otro-cc) sigue a ese en su lugar, esté activado o no. Por defecto N. |
| `Link_Toggles` | Link toggles | Y / N | Cada vez que un botón toggle envía un `CC` o una `Note`, todos los demás botones toggle que envían ese mismo CC o nota por el mismo canal, en cualquier banco, toman el estado que dice ese mensaje, con las reglas de `LED_Feedback`: su LED, su casilla en la pantalla y lo que enviará su próxima pulsación. Los botones se enlazan por lo que envían, no hay que marcar nada. No se envía nada más, así que no pueden dispararse entre sí; una lista con un `Listen` va por lo que dice el aparato. Ver [Toggles enlazados](05-buttons.md#toggles-enlazados). Por defecto N. Necesita el firmware 0.77 (bit 1 del byte global 35, junto a `LED_Feedback` en el bit 0). |

### Bancos

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `Bank_Switch_Mode` | Bank switches | Bank / Bank+MIDI / MIDI only / Page / Page+MIDI | Qué hacen los pulsadores Bank Up / Down. `Bank` es el comportamiento original: solo cambian de banco. `Bank+MIDI` además envía sus comandos de `BankSwitch_Settings`. `MIDI only` hace que dejen de cambiar de banco, y queda una controladora de diez pulsadores, y una `Label` en sus filas de pulsación corta de `BankSwitch_Settings` los pone también en la pantalla (1.08). Por defecto `Bank`. `Page` recorre los bancos como páginas por número o en el orden del setlist. `Page+MIDI` también ejecuta los comandos del pulsador. |
| `Bank_Jump_Step` | Long press jumps | 0–31 (0 desactiva el salto) | Bancos que salta una pulsación larga en Bank Up / Down. Por defecto 8. |
| `Bank_Preview` | Preview banks | 0–60 | Bank Up / Down solo enseñan el banco. Una pulsación, o una pulsación larga, mueve un candidato igual que movería el banco, setlist incluido, y la pantalla muestra el nombre de ese banco invertido, blanco con letras negras, sobre las etiquetas de sus botones; no se envía nada, ni los comandos del banco ni los del propio pulsador de banco. El primero de los ocho botones que baja lo confirma: la pedalera va allí, el banco que dejas envía su lista de salida y el banco al que entras su lista de entrada, y esa pulsación no hace nada más, ni al pisar ni al soltar. Los comandos propios de los pulsadores de banco de `BankSwitch_Settings` no se envían con la vista previa activada. Volver al banco en el que estás quita la vista previa, y también dejarla ese número de segundos sin tocar un botón: vuelve a verse en pantalla el banco en el que estás. Un cambio de banco por MIDI, o abrir el editor, también la quitan. Los avisos del tempo y los textos del ordenador esperan a que termine. Con `Bank_Switch_Mode` en `MIDI only` los pulsadores de banco no cambian de banco, así que no hay nada que enseñar. En `Page` y `Page+MIDI`, confirmar abre la página seleccionada. 0 es desactivado, el valor por defecto. Necesita firmware 0.66 (byte global 47). |
| `Setlist_Mode` | Follow the setlist | Y / N | Bank Up / Down, y los comandos `Bank` relativos, siguen el orden de la sección `Setlist` en lugar de los números de banco. Desde un banco que no está en la lista, Up entra por su primera entrada y Down por la última. `GoTo` y la selección de banco por MIDI entrante siguen yendo al banco exacto. Por defecto N. |
| `Setlist_Display` | … and show the place | Y / N | Con `Setlist_Mode` activado, un banco del setlist muestra su puesto y el nombre de la canción siguiente en la línea de información, `3/12>INTR`, y el último `12/12 END`. Firmware 0.94; un firmware anterior lo toma como el setlist desactivado. Por defecto N. |
| `Bank_Change_Mode` | Change bank from MIDI | Off / PC / CC / Song PC / Song CC | Deja que un Program Change, o un Control Change, que llega elija un banco; con `Song PC` / `Song CC`, la canción de ese puesto del setlist (1.38, ver [Elegir una canción desde el ordenador](04-banks.md#elegir-una-canción-desde-el-ordenador)). |
| `Bank_Change_Channel` | … listening on channel | Any / 1–16 | Canal en el que la pedalera escucha esos mensajes. |
| `Bank_Change_CC` | … with CC number | 0–127 | Número de CC que elige un banco, cuando el modo es CC. Su valor es el banco, o el puesto de la canción con Song CC. |
| `Global_Bank` | Global buttons bank | Off / 0–31 | El banco reservado para los botones globales: un botón marcado `Global` en cualquier otro banco toma sus listas de comandos, su etiqueta, su luz y su estado del mismo botón de este. Mira [Botones globales](05-buttons.md#botones-globales). Por defecto Off, sin redirigir nada. |

### USB MIDI

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `USB_MIDI_Thru` | USB to DIN thru | Y / N | Reenvía a la salida DIN todos los demás mensajes MIDI que llegan por USB (notas, CC, PC, pitch bend, system common, SysEx de otros aparatos). Un mensaje que recoge el [mapa MIDI](11-devices.md#traducir-lo-que-llega) sale como este diga. |
| `RealTime_Passthrough` | Clock and transport thru | Y / N | Reenvía a la salida DIN el MIDI Clock, Start, Continue y Stop que llegan por USB. |
| `USB_Ports` | USB MIDI ports | 1 / 3 | Con 3 la pedalera aparece como tres puertos MIDI USB, desde su próximo arranque: la pedalera, uno que va directo a la salida DIN y otra vez la pedalera para un segundo programa. Ver [Tres puertos USB](11-devices.md#tres-puertos-usb). Por defecto 1. Necesita el firmware 1.04 (el bit 1 del byte global 6). |
| `Skip_Same_PC` | Don't resend the same PC | Y / N | Un Program Change cuyo canal ya está en ese programa, y en su Bank Select si lleva uno, no se vuelve a enviar, así que el equipo no recarga el preset ni corta el sonido; un PC con Force sale siempre. Ver [No recargar el preset en el que estás](06-commands.md#no-recargar-el-preset-en-el-que-estás). Por defecto N. Necesita el firmware 1.27 (el bit 2 del byte global 6). |
| `Clock_Follow` | Follow the host's clock | Y / N | Mide el reloj MIDI que llega por USB, durante dos tiempos, y adopta su tempo; la pantalla lo muestra como `EXT` y un tempo durante 1,5 segundos cuando engancha el reloj o su tempo cambia dos BPM o más. Mientras ese reloj sigue llegando, la pedalera no envía reloj propio: con `RealTime_Passthrough` activado el reloj del ordenador ya llega a la salida DIN, y con él desactivado la pedalera vuelve a generar el reloj en la salida DIN al tempo del ordenador. Medio segundo sin reloj cuenta como parado, y el reloj propio de la pedalera, si estaba en marcha, sigue al tempo adoptado. Por defecto N. |
| `Beat_Counter` | Bar and beat on the display | Off / 1–15 | Mientras corre un reloj, el propio de la pedalera o el del ordenador que sigue `Clock_Follow` entre su Start y su Stop, la línea de información del banco muestra el compás, el tiempo y el tempo, `12.3 120`, en compases de estos tiempos. Off deja la línea de información como está. Ver [Compás y tiempo en la pantalla](07-tempo.md#compás-y-tiempo-en-la-pantalla). Por defecto Off. Necesita el firmware 0.88 (los cuatro bits altos del byte global 35). |
| `Clock_Output` | Clock goes to | Both / USB / DIN | Por dónde salen el reloj de la pedalera y su Start y Stop. Mira [Adónde va el reloj](07-tempo.md#adónde-va-el-reloj). Por defecto, Both. Necesita el firmware 1.39 (byte 6 de la segunda área de extensión). |
| `Clock_Burst` | Clock only for | 0–32 | Tiempos de reloj después de un Start y de cada cambio de tempo, y luego silencio, para un delay que se tambalea con un reloj constante; 0 manda el reloj todo el rato. Por defecto, 0. Necesita el firmware 1.39 (byte 7 de la segunda área de extensión). |
| `Clock_Off_Banks` | No clock in banks | bancos, como `3 5-7` | Bancos en los que no sale el reloj; sigue en marcha y vuelve a salir en los demás. Vacío por defecto. Necesita el firmware 1.39 (bytes 8–11 de la segunda área de extensión, un bit por banco). |
| `Remote_Mode` | Press from the computer | Off / CC / Note | Deja que el ordenador pise los pulsadores. Diez números seguidos a partir de `Remote_First` corresponden a 1, 2, 3, 4, A, B, C, D, Bank Down y Bank Up. Un CC de 64 o más, o un Note On, mantiene el pulsador pisado; un CC por debajo de 64, un Note Off o un Note On con velocidad 0 lo suelta. La pulsación va por el mismo camino que la de un pie, así que mantener da una pulsación larga, dos toques rápidos una doble, y Bank Up / Down siguen `Bank_Switch_Mode` y el setlist. Un ordenador que solo envía la pulsación, nunca la suelta, deja el pulsador pisado hasta que se suelta solo pasados 10 segundos, así que envía las dos cosas. Los mensajes que se usan así no van más allá: ni a la salida DIN, ni a `LED_Feedback`, ni a la selección de banco. Por defecto Off. |
| `Remote_Channel` | … listening on channel | Any / 1–16 | Canal en el que la pedalera escucha esos mensajes. Mantenlo aparte de los canales por los que envían los botones si `LED_Feedback` está activado. |
| `Remote_First` | … from number | 0–118 | Número de CC o de nota del pulsador 1; los otros nueve van a continuación. Por defecto 102, o sea CC 102–111, números que por convención no usa ningún aparato. |
| `Kemper_Mode` | Talk to a Kemper | Y / N | Habla con un Kemper Profiler en las dos direcciones: la pedalera le pide al ampli que informe de sí mismo y sigue lo que le llega, con el rig en el que estás escrito junto al nombre del banco y los módulos de efectos encendiendo los botones que los activan. Mira [Kemper en las dos direcciones](11-devices.md#kemper-en-las-dos-direcciones). Por defecto N; activado en la plantilla del Kemper Player. |
| `GT1000_Mode` | Talk to a GT-1000 | Y / N | Habla con una Boss GT-1000 o GT-1000CORE en las dos direcciones: el nombre del patch escrito junto al nombre del banco, y los efectos que sus ASSIGN activan desde un CC encendiendo los botones que envían ese CC. No puede estar activado a la vez que `Kemper_Mode`. Mira [GT-1000 en las dos direcciones](11-devices.md#gt-1000-en-las-dos-direcciones). Por defecto N. |

### Alimentación

| Etiqueta | En el configurador | Valores | Qué hace |
|---|---|---|---|
| `Sleep_After_Min` | Sleep after | 0–60 | Minutos sin actividad antes de que se apaguen la pantalla y los LEDs. 0 lo desactiva. Una pulsación o un pedal de expresión que se mueve la despiertan, y además hace lo que se le pidió. |
| `Silent_Wake` | Silent wake | Y / N | Dormida, una pulsación solo despierta la pedalera: no sale nada ni al bajar ni al subir. Un pedal de expresión que se mueve sigue enviando. Por defecto N. Necesita el firmware 1.43 (bit 5 del byte global 46, junto a la velocidad del banner). |
| `Power_On_Resend` | Send again at power on | Off / Bank / Bank+Toggles | Después de la lista de encendido, la lista de entrada del banco en el que arranca la pedalera, y con `Bank+Toggles` las listas de los toggles que vuelven encendidos, para que el equipo coincida con los LEDs. Mira [Al encender](04-banks.md#al-encender). Por defecto Off. Necesita el firmware 1.47. |
| `Power_On_Delay_ms` | Power on messages after | 0–25000 | Milisegundos que espera la pedalera tras arrancar antes de la lista de encendido y de lo que reenvía, en décimas de segundo. Por defecto 0. Necesita el firmware 1.47. |

---

[← Plantillas y equipos](11-devices.md) · [Índice](README.md) · [Herramientas de línea de comandos →](13-command-line-tools.md)
