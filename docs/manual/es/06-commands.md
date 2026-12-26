# Comandos

[English](../en/06-commands.md) · **Español**

Lo que puede enviar un botón. Cada lista —la pulsación corta, larga y doble de un botón, los comandos de un banco al entrar y al salir, y los de los pulsadores de banco— admite hasta diez comandos, que se envían en orden, de arriba abajo.

![Una lista de comandos con una pausa, una rampa, una condición y una macro](../images/command-list-es.svg)

En el configurador, una lista son diez casillas, de la A a la J. Elige el tipo de comando de una casilla y solo aparecen los campos que ese tipo usa. En el CSV, cada casilla es un grupo de columnas con el prefijo `A_` a `J_`; la tabla [Campos de un comando](#campos-de-un-comando), al final de este capítulo, las recoge todas. Cuándo envía un comando su «off» —al soltar, pasado un tiempo o en la siguiente pulsación— se explica en [Botones](05-buttons.md#toggles-y-cuándo-se-envía-el-off).

### Apagar un comando

Un comando se puede guardar sin enviarlo: desmarca **On** junto a su letra, en los dos configuradores. Se queda en su casilla con todos sus campos, en gris, y en el CSV, donde su columna `Off` vale `Y`; vuelve a marcar **On** y queda como estaba. Mientras tanto la pedalera no recibe nada en esa casilla, como si estuviera vacía, así que un banco copiado para otra canción, o un equipo en el que un pedal sustituye a otro, calla un Program Change o un CC sin perderlo. Un comando apagado tampoco se comprueba: uno que no se podría empaquetar, con canal 17 por ejemplo, se escribe como nada hasta que se vuelve a encender. La frase bajo el botón, la chuleta y `Diff_Config` lo dejan fuera, como la pedalera.

## Todos los comandos de un vistazo

| `CommandType` | Qué hace | Dónde |
|---|---|---|
| `PC` | Program Change, con Bank Select opcional | [Program Change](#program-change) |
| `CC` | Control Change | [Control Change](#control-change) |
| `Note` | Note On, y Note Off para soltarla | [Notas](#notas) |
| `PB` | Pitch Bend | [Pitch Bend](#pitch-bend) |
| `NRPN` | Convierte el CC de abajo en un NRPN o un RPN | [NRPN y RPN](#nrpn-y-rpn) |
| `Pressure` | Channel Pressure | [Channel Pressure](#channel-pressure) |
| `SysEx` | Uno de los dieciséis mensajes SysEx guardados | [SysEx propio](#sysex-propio) |
| `Start`, `Stop` | MIDI Start y Stop | [Start y Stop](#start-y-stop) |
| `MMC` | El transporte de una grabadora o un DAW | [Controlar una grabadora o un secuenciador](#controlar-una-grabadora-o-un-secuenciador) |
| `Song` | Song Select o Song Position | [Song Select y Song Position](#song-select-y-song-position) |
| `Panic` | All Sound Off y All Notes Off en todas partes | [Panic](#panic) |
| `CCInc` | Un CC que sube o baja un paso en cada pulsación | [CC relativo](#cc-relativo) |
| `PCInc` | El preset siguiente o el anterior, o volver al de antes | [Preset siguiente y anterior](#preset-siguiente-y-anterior) |
| `Key` | Una tecla del teclado del ordenador | [Teclas del teclado](#teclas-del-teclado) |
| `Media` | Una tecla multimedia: play, siguiente, volumen…, o un clic de ratón | [Teclas multimedia](#teclas-multimedia) |
| `Chan` | Envía el comando de abajo por varios canales, o solo por USB o por DIN | [Un canal, o varios](#un-canal-o-varios), [USB, DIN o las dos](#usb-din-o-las-dos) |
| `Wait` | Una pausa en la lista, o hasta el siguiente tiempo o compás, o tras una cuenta atrás | [Pausas](#pausas), [A tiempo](#a-tiempo) |
| `Ramp` | Convierte el CC de abajo en un paseo lento hasta su valor | [Rampas de CC](#rampas-de-cc) |
| `Exp` | Cambia lo que envía un pedal de expresión | [Cambiar el destino de un pedal de expresión](#cambiar-el-destino-de-un-pedal-de-expresión) |
| `Value` | Fija o cuenta uno de los ocho valores de la pedalera, o pone uno en el comando de abajo | [Valores y condiciones](#valores-y-condiciones) |
| `If` | Retiene el comando de abajo si no se cumple una condición | [Valores y condiciones](#valores-y-condiciones) |
| `Macro` | Ejecuta la lista de otro botón en su sitio | [Macros](#macros) |
| `Button` | Pulsa otro botón, o lo enciende o apaga, con su LED | [Pulsar otro botón](#pulsar-otro-botón) |
| `Listen` | El CC en el que un equipo informa del estado del botón | [Escuchar otro CC](#escuchar-otro-cc) |
| `Setting` | Apaga o enciende el thru USB o una salida, baja el brillo de los LEDs, o pasa el thru a otro canal o lo transpone, hasta apagar la pedalera | [Cambiar un ajuste en directo](#cambiar-un-ajuste-en-directo) |
| `Timer` | Un cronómetro o una cuenta atrás en la pantalla: lo arranca, lo para o lo devuelve al principio | [Cronómetro y cuenta atrás](#cronómetro-y-cuenta-atrás) |
| `Tap` | Tap tempo, el reloj MIDI, fijar, retocar o guardar el tempo, marcar el CC de tap de un aparato, grabar pulsaciones que se repiten en su tiempo | [Tempo](07-tempo.md#tap-tempo), [Grabar una serie de pulsaciones](07-tempo.md#grabar-una-serie-de-pulsaciones) |
| `LFO` | Hace oscilar a tempo el CC de abajo | [Tempo](07-tempo.md#lfo-sincronizado-al-tempo) |
| `Seq` | Toca el CC o la nota de abajo como una secuencia por pasos | [Tempo](07-tempo.md#secuenciador-por-pasos) |
| `Bank` | Cambia de banco, vuelve atrás, enseña una segunda página, elige un setlist o cambia de configuración; también enseña las etiquetas de la pulsación larga, elige un banco en dos pulsaciones, bloquea los pulsadores o enciende y apaga la vista de directo | [Bancos](04-banks.md#botones-que-cambian-de-banco) |
| `Scene` | Pone los toggles del banco en una combinación elegida, o con `Save` los guarda en una | [Botones](05-buttons.md#escenas) |
| `Cycle` | Divide una lista corta en estados, uno por pulsación (solo pulsación corta) | [Botones](05-buttons.md#botones-de-ciclo) |
| `Leave` | Divide la lista de un banco en entrada y salida (solo en la lista de entrada de un banco) | [Bancos](04-banks.md#comandos-al-salir-de-un-banco) |
| vacío | Ningún comando | |

## Enviar MIDI

Todo lo de este grupo sale a la vez por USB y por la salida DIN, salvo que un [`Chan`](#usb-din-o-las-dos) encima elija una.

### Program Change

Elige un patch. `Channel` es el canal MIDI, 1–16, y `Number` el programa, 0–127.

Para equipos con más de 128 patches, `BankSelect` antepone un Bank Select al Program Change, 0–16383: sale como CC#32, el byte bajo, antes del PC. Con `BankSelectHighByte` a `Y` sale también CC#0, el byte alto, así que el valor es 128 veces el byte alto más el bajo. La [plantilla del FM3](11-devices.md#plantilla-para-fractal-audio-fm3) lo usa para llegar a los bancos B a D del FM3.

Por encima de 127, el byte bajo solo es otro banco: con `BankSelectHighByte` desactivado, 300 sale como 44. Los configuradores lo dicen junto al comando, `only 44 is sent: tick Send bank MSB for 300`, y los enumeran todos antes de escribir en la pedalera, igual que [CSV_to_Flash](13-command-line-tools.md). Es un aviso, no un error: se escribe igualmente, por si el equipo usa solo la parte baja.

Si dejas `BankSelect` vacío no se envía ningún Bank Select; un `0` explícito sí envía uno.

<details><summary>Por dentro</summary>

Hasta las herramientas del firmware 0.17, un Bank Select vacío se empaquetaba como 0, así que cada Program Change enviaba un Bank Select LSB de 0 que nadie había pedido, y eso cambia de banco en los equipos que lo escuchan. Fue un arreglo de las herramientas: una configuración escrita con herramientas antiguas hay que volver a escribirla para quitárselo.

</details>

#### No recargar el preset en el que estás

Muchos modeladores, un Helix, un Kemper, un Axe-Fx, recargan el preset cuando les llega el Program Change en el que ya están, y el sonido se corta un instante. Basta con volver a un banco cuya lista de entrada elige el mismo patch, o pisar un botón que lo envía otra vez. Con `Skip_Same_PC` activado (en la pestaña Global, **Don't resend the same PC**), un Program Change no se envía cuando su canal ya está en ese programa, ni su Bank Select: el programa elegido por última vez en el canal, por un comando PC, la lista de entrada de un banco, un botón de preset siguiente o anterior o el ordenador por USB, y el Bank Select enviado por última vez en él, si el comando lleva uno.

Cuando sí quieres recargar el preset, para descartar los cambios que le has hecho en el equipo, marca **Force** en ese PC (`KeyMode` `Y`): sale siempre. Force no va con `BankSelectHighByte`.

Si también cambias de preset en el propio equipo, con sus pulsadores o su panel, la pedalera no se entera: un PC al programa que envió la última vez se quedaría sin salir. En ese caso deja `Skip_Same_PC` desactivado, o pon Force en los botones que importan.

En la demo `Skip_Same_PC` está activado: el banco 3 elige el programa 0 al entrar, y no otra vez cuando vuelves a él; P 1 envía el programa 1 una vez por mucho que lo pises, y P 0 lleva Force, así que recarga el programa 0 en cada pulsación.

<details><summary>Por dentro</summary>

Necesita el firmware 1.27. `Skip_Same_PC` es el bit 2 del byte global 6, junto a `USB_MIDI_Thru` y `USB_Ports`; Force es el byte del MSB del Bank Select del PC a `0x85`, que significa sin MSB como cualquier byte desde `0x80`, así que un firmware anterior a la 1.27 lo envía como un PC normal. No se recuerda nada al apagar, así que el primer PC de cada canal sale siempre.

</details>

### Control Change

`Channel` es el canal, `Number` el controlador, `OnValue` el valor que se envía al pisar, 0–127, y `OffValue` el que se envía al soltar, o al apagar un toggle. Con `Toggle` a `Y`, el botón alterna entre los dos en pulsaciones sucesivas, y su LED indica en cuál está. Un CC no usa `Duration`. Deja `OffValue` vacío para un CC sin valor de apagado, que solo envía `OnValue`.

#### Un valor al azar

Una mezcla de delay o un filtro que cae en un sitio nuevo en cada pisada. Marca **Random** en un `CC` (`KeyMode` `Y`): al encenderse envía un valor al azar entre su `OffValue` y su `OnValue`, ambos incluidos, uno nuevo cada vez; al apagarse, al soltar o al apagar un toggle, envía `OffValue` como siempre. Sin `OffValue`, el rango empieza en 0 y al soltar no sale nada, así que el valor se queda donde cayó.

Debajo de un [`Ramp`](#rampas-de-cc) se desliza hasta el valor al azar, y al apagarse vuelve despacio a `OffValue` desde donde haya llegado: mantén el botón y el sonido se va, suéltalo y vuelve poco a poco. Un [`Value`](#valores-y-condiciones) también se puede fijar al azar.

<details><summary>Por dentro</summary>

Random es el bit alto del byte de `OnValue` del CC, que el valor de un CC nunca usa. El firmware anterior no lo conoce y envía ese byte tal cual, fuera de rango: actualiza la pedalera antes de usarlo.

</details>

*Firmware 1.56 o posterior.*

### Notas

`Channel` es el canal, `Number` la nota y `Velocity` su velocidad, 0–127; vacía es 0, que casi todos los instrumentos toman como silencio, así que los configuradores empiezan una nota nueva en 100. La nota se suelta con un Note Off al soltar el botón; pasado `Duration` si lo pones, en pasos de 10 ms hasta 1,27 s, aunque el botón siga pisado; o en la siguiente pulsación con `Toggle`.

### Pitch Bend

`Channel` es el canal y `OnValue` la inflexión, de −8192 a 8191. Vuelve al centro al soltar; pasado `Duration` si lo pones; o en la siguiente pulsación con `Toggle`, igual que una nota.

### NRPN y RPN

Algunos sintes, efectos y plugins guardan la mayoría de sus parámetros más allá de los 128 CC, detrás de NRPN (Non-Registered Parameter Numbers), y todo sinte tiene unos cuantos RPN (Registered), como su rango de pitch bend. `CommandType` `NRPN` convierte en uno el comando `CC` que tiene justo debajo: `Number` es el parámetro, 0–16383, tal como lo da el manual del equipo, y el CC pone el resto, su `Channel`, su `OnValue` y `OffValue` y su `Toggle`. El `Number` del propio CC no se usa.

| `KeyMode` | Envía |
|---|---|
| `NRPN`, o vacío | Un NRPN |
| `RPN` | Un RPN: 0 es el rango de pitch bend en semitonos, 1 la afinación fina, 2 la gruesa |
| `NRPN 14-bit`, `RPN 14-bit` | Lo mismo, y además la mitad baja del valor en el CC 38, para un equipo que lee 14 bits: 0 sigue siendo 0 y 127 pasa a 16383 |

- Un manual que da el parámetro como dos números, MSB y LSB, quiere decir MSB × 128 + LSB: MSB 3, LSB 10 es 394.
- Cada valor sale como el parámetro (CC 99 y 98, o 101 y 100 para un RPN), el valor en Data Entry (CC 6) y después el RPN nulo (CC 101 y 100 a 127), para que un Data Entry suelto más tarde no cambie el parámetro por error.
- Funciona como lo haría el CC: un valor al pisar, el `OffValue` al soltar o al apagar un toggle, nada si `OffValue` está vacío. El canal global y un `If` encima funcionan como siempre.
- Como un `Ramp`, un `NRPN` solo llega al comando que tiene justo debajo, así que un `Chan`, `Ramp`, `LFO` o `Seq` no pueden ir también sobre ese CC.

En la demo, mantener UP y DOWN en el banco 9 pone el rango de pitch bend en 12 y en 2 semitonos (RPN 0), y mantener HOLD alterna el NRPN 1000 entre arriba y abajo en 14 bits.

<details><summary>Por dentro</summary>

Se guarda en el nibble bajo del tipo de comando vacío, 15, con el tipo en los bits 4–6 del byte 1 (1 para RPN, 2 para 14 bits) y el parámetro en los bytes 2 (los 7 bits bajos) y 3 (los 7 altos). El firmware anterior a 0.86 lo ignora y envía el CC de debajo como un CC normal, así que actualiza antes el firmware.

</details>

*Firmware 0.86 o posterior.*

### Channel Pressure

El aftertouch de todo el canal, que muchos sintes llevan al vibrato, al filtro o al volumen. `CommandType` `Pressure` se comporta como un CC sin número: `Channel`, `OnValue` al pisar (127 si está vacío), `OffValue` al soltar o al apagar un toggle (vacío no envía nada) y `Toggle`. Un `Chan` encima funciona como con cualquier comando, y **Learn** en el configurador lo coge de un teclado.

En la demo, mantener BLIP en el banco 9 envía una presión de 100 mientras lo mantienes.

<details><summary>Por dentro</summary>

El mismo nibble bajo 15, tipo 4 en los bits 4–6 del byte 1, cuyo nibble bajo es el canal y el bit alto el toggle; los bytes 2 y 3 son los valores On y Off. El firmware anterior a 0.86 lo ignora.

</details>

*Firmware 0.86 o posterior.*

### Start y Stop

`Start` y `Stop` no llevan campos: envían MIDI Start (0xFA) y Stop (0xFC), para arrancar y parar una caja de ritmos o un secuenciador. Para el reloj MIDI propio de la pedalera, mira [Tap tempo](07-tempo.md#tap-tempo).

### SysEx propio

Para un equipo que solo se controla por SysEx. `CommandType` `SysEx` envía uno de los dieciséis mensajes guardados en la sección [`SysEx_Strings`](#sysex_strings) de la configuración; `Number` dice cuál, de 0 a 15.

*Firmware 0.13 o posterior.*

#### Un valor dentro del mensaje, y el checksum de Roland

Los equipos que reciben casi todos sus parámetros solo por SysEx, un Boss Katana, un Valeton GP-5, un Zoom, necesitan el valor dentro del mensaje, y los de Roland y Boss además un checksum detrás que cambia con el valor. Escribe `VV` en la cadena donde va el valor y `CS` como último byte, y la pedalera rellena los dos al enviar:

```
41 00 00 00 00 33 12 60 00 06 39 VV CS
```

- El `OnValue` de un comando `SysEx` es su valor, 0–127 (vacío es 0).
- Con `KeyMode` `Value`, el comando `SysEx` toma en cambio los valores del comando `CC` o `CCInc` que tiene justo debajo, como un [NRPN](#nrpn-y-rpn): el `OnValue` del CC al pulsar y su `OffValue` al soltar o cuando un toggle se apaga, y los pasos de un `CCInc`, también al repetir mientras lo mantienes. El número y el canal del CC no se usan, y no sale ningún CC.
- Un pedal de expresión puede barrerlo: pon su **Output** en `SysEx` y el número de la cadena, mira [Pedales de expresión](08-expression.md#un-parámetro-por-sysex).
- `CS` es el checksum de Roland: la suma de los bytes de dirección y datos, los que van después del byte de comando `12` (DT1, o `11`, RQ1), llevada a un múltiplo de 128. Así que la cadena tiene que empezar por `41`, el código de fabricante de Roland.

En la demo, el banco 8 envía la cadena 3 con pulsaciones largas: SX64 en el 1 con el valor 64, SX/T en el 2 alternando entre 127 y 0 a través de un CC, y SX+ en el 3 subiéndolo de 16 en 16 a través de un CCInc.

<details><summary>Por dentro</summary>

`VV` se guarda como el byte 0x80, y `CS` como 0x80 más la posición de la cadena donde empieza la suma, que calculan las herramientas al empaquetar; el firmware los rellena al enviar. Un comando `SysEx` guarda su valor en el byte 2, y `Value` es un nibble bajo de 1 en el byte 0. Un firmware anterior a la 1.30 envía 00 en lugar de `VV`, un checksum equivocado, y un comando `Value` como la cadena y el CC de debajo como un CC, así que actualiza antes el firmware.

</details>

*Firmware 1.30 o posterior.*

### SysEx_Strings

Los mensajes en sí, que se editan en la pestaña **SysEx** del configurador, que te enseña el número de bytes, o un aviso, mientras escribes.

- En el CSV la sección es opcional: dieciséis filas, cada una con un `Index`, 0–15, y sus `Bytes`.
- Escribe los bytes en hexadecimal tal como vienen en el manual del equipo, separados por espacios o comas, con o sin `0x` delante.
- El `F0` inicial y el `F7` final son opcionales: se añaden al enviar.
- Hasta 23 bytes de datos, cada uno entre `00` y `7F`, o `VV` donde va un valor y `CS`, al final, un checksum de Roland: mira [Un valor dentro del mensaje](#un-valor-dentro-del-mensaje-y-el-checksum-de-roland).
- Una línea que no se puede leer se guarda vacía, y un comando que apunte a ella no envía nada, en lugar de un mensaje mal formado.

### Controlar una grabadora o un secuenciador

El transporte de un DAW, una grabadora de disco duro o una caja de ritmos, con el pie. `CommandType` `MMC` envía un mensaje MIDI Machine Control a todos los equipos de la línea.

`KeyMode` es la acción:

| `KeyMode` | Qué hace |
|---|---|
| `Play` (o vacío), `Stop`, `Pause` | El transporte |
| `Record`, `RecordExit` | Un pulso de grabación, el pinchazo de entrada, y el de salida |
| `FastForward`, `Rewind` | Avanzar o rebobinar |
| `Locate` | Ir al tiempo de `OnValue`, en segundos desde el principio, hasta 16383 (4h33m) |
| `DeferredPlay`, `Chase`, `Eject`, `Reset` | El resto del juego MMC |

Un `Locate` sale como un código de tiempo de horas, minutos y segundos con los frames a cero, así que `3725` es 1:02:05. Aquí el MMC va en un solo sentido: no vuelve nada, y la pedalera no sigue la posición de la grabadora.

<details><summary>Por dentro</summary>

Se guarda como un `Wait`, por el nibble bajo del tipo de comando vacío, 7, con el byte de comando MMC en el byte 1 y los segundos en los bytes 2 y 3. El firmware anterior lo ignora.

</details>

*Firmware 0.50 o posterior.*

### Song Select y Song Position

Para elegir lo que toca una caja de ritmos o un secuenciador hardware. `CommandType` `Song`:

- `KeyMode` `Select` envía un Song Select (0xF3) con el número de canción en `OnValue`, 0–127: la canción, el patrón o la secuencia que hay que tocar.
- `KeyMode` `Position` envía en su lugar un Song Position Pointer (0xF2); `OnValue` es desde dónde empezar dentro de la canción, contado en semicorcheas: 16 por compás de 4/4, 0 para el principio. Normalmente el equipo espera ahí al siguiente Start o Continue.

Ninguno de los dos mensajes va por un canal MIDI, así que no hay `Channel` que poner. Pon un `Select` en los comandos de entrada de un banco y la grabadora seguirá tu setlist.

<details><summary>Por dentro</summary>

Se guarda por el nibble bajo del tipo de comando vacío, 8: el byte 1 dice qué mensaje, y los bytes 2 y 3 el valor. El firmware anterior ignora los dos, igual que un `MMC`.

</details>

*Firmware 0.50 o posterior.*

### Panic

Para la nota colgada o el sonido desbocado en mitad de un concierto. `CommandType` `Panic` no lleva campos y envía All Sound Off (CC 120) y All Notes Off (CC 123) por los dieciséis canales.

No reinicia los toggles ni los controladores, pero sí para todas las [rampas de CC](#rampas-de-cc), todos los [LFO](07-tempo.md#lfo-sincronizado-al-tempo) y [secuencias](07-tempo.md#secuenciador-por-pasos), y todos los [Tap Out](07-tempo.md#marcar-el-tempo-de-un-aparato). Una pulsación larga es buen sitio para él, porque ahí no se pisa sin querer; la demo lo pone en una pulsación larga de STOP en el banco del tempo.

<details><summary>Por dentro</summary>

Los 32 mensajes salen empaquetados en dos paquetes USB.

</details>

*Firmware 0.21 o posterior.*

## Mover valores paso a paso

### CC relativo

Para ajustar un parámetro con el pie: un botón que sube o baja un CC un paso en cada pulsación, en lugar de enviar un valor fijo. `CommandType` `CCInc`:

| Campo | Significado |
|---|---|
| `Number` | El CC |
| `OnValue` | El valor del que parte al encender |
| `OffValue` | El paso |
| `KeyMode` | La dirección: `Up` o `Down`, o `Up Repeat` o `Down Repeat` para que siga mientras lo mantienes (mira [Repetir mientras se mantiene](#repetir-mientras-se-mantiene)) |
| `Toggle` | `Y` para dar la vuelta al pasar de los extremos, en lugar de quedarse en 0 y 127 |

El valor en curso vive en memoria, uno por casilla, esté en la lista de pulsación corta, larga o doble, y vuelve al valor inicial al apagar la pedalera. Antes del firmware 0.82, un `CCInc` en una lista de pulsación doble volvía a su primer valor en cada pulsación.

*Firmware 0.13 o posterior.*

### Preset siguiente y anterior

Un botón que sube o baja el Program Change desde donde esté el equipo. `CommandType` `PCInc` envía un Program Change un paso más allá del último programa elegido en su canal: lo último que se haya enviado por ese canal, desde cualquier comando PC, desde los comandos de un banco al entrar o desde el ordenador por USB. Así el botón siempre avanza desde donde está realmente el equipo; antes de que se haya enviado nada, cuenta como programa 0.

| Campo | Significado |
|---|---|
| `Channel` | El canal |
| `KeyMode` | La dirección: `Up` o `Down`, o `Up Repeat` o `Down Repeat` para que siga mientras lo mantienes |
| `OffValue` | El paso; 1 si está vacío |
| `Number` | El último programa del rango, de 0 a 127; 127 si está vacío. Un Line 6 HX Stomp, por ejemplo, va de 0 a 125 |
| `Toggle` | `Y` para dar la vuelta en los extremos, en lugar de pararse ahí |

- El último programa es compartido, así que un botón Siguiente y uno Anterior funcionan como pareja.
- No se conserva al apagar y encender.
- No se envía Bank Select.
- El programa nuevo aparece un momento en la pantalla, con su [nombre de preset](09-the-display.md#nombres-de-preset) si lo tiene, si no como `PC 6`. Una etiqueta `$N` lo deja ahí ([Valores en vivo](09-the-display.md#valores-en-vivo)).

La demo pone PREV y NEXT en C y D del banco de program change, que envía PC 0 al entrar.

#### Volver al preset de antes

`KeyMode` `Back` envía el programa en el que estaba el canal antes del último, lo enviara el comando, el banco o el ordenador que fuera, y los dos se intercambian: pisado otra vez, vuelve hacia delante. Del preset 3 al 9 del solo, `Back` lleva al 3; otra vez `Back`, al 9. Mientras no hayan salido dos programas distintos por el canal no envía nada. El paso, el último programa y la vuelta no cuentan.

Mantener pisado un pulsador para el preset del solo y, al soltarlo, volver al que tenías, fuera cual fuera: dale al botón un toggle con **Momentary when held** ([Enclavar o momentáneo](05-buttons.md#enclavar-o-momentáneo)), y luego `If` `Button on` ese mismo botón encima de un `PC` para el solo, e `If` `Button off` encima de un `PCInc` `Back`. Mantenido, suena el preset del solo hasta que lo sueltas; un toque lo deja puesto y el siguiente vuelve. El toggle puede ser un CC que el equipo ignore, o el boost del solo.

Un `If` también puede preguntar en qué programa está un canal: mira [Valores y condiciones](#valores-y-condiciones).

<details><summary>Por dentro</summary>

Se guarda como un PC cuyo byte de Bank Select MSB, donde 0x80 o más ya significaba «ninguno», lleva 0x81 para subir o 0x82 para bajar; el paso va en el byte 1 y el último programa en el byte 3, con su bit alto para dar la vuelta. `Back` es un paso de 0, que las herramientas no escriben en ningún otro caso; un firmware anterior lo toma como un paso de 1 hacia arriba.

</details>

*Firmware 0.31 o posterior; `Back`, 1.48 o posterior.*

### Repetir mientras se mantiene

Como una tecla del ordenador: mantienes el botón pisado y sigue. Con `KeyMode` `Up Repeat` o `Down Repeat`, un comando `CCInc` o `PCInc`, o un `Tap` que mueve el tempo, se dispara una vez al pisar, otra a los medio segundo, luego cada 200 ms, cada intervalo una cuarta parte más corto que el anterior, hasta llegar a uno cada 50 ms. Con un paso de 2, un valor de CC recorre todo su rango en unos tres segundos, y un toque sigue moviéndolo un solo paso.

- Solo vuelven a dispararse los comandos de la lista que repiten, y se saltan cualquier `Wait`.
- Una repetición que ha llegado a un extremo y no puede moverse más no envía nada, así que un botón mantenido no se queda reenviando 127.
- Mantener pisado un botón que tiene comandos de pulsación larga es una pulsación larga, así que su lista corta no puede repetir. Su lista larga sí puede, y también una lista doble mientras mantienes la segunda pisada.

<details><summary>Por dentro</summary>

Se guarda como el bit alto del byte del paso en `CCInc`, y como las marcas 0x83 para subir y 0x84 para bajar, en lugar de 0x81 y 0x82, en `PCInc`. El firmware anterior ignora la repetición en `CCInc`, pero envía un `PCInc` que repite como un Program Change normal y equivocado, así que actualiza antes el firmware.

</details>

*Firmware 0.35 o posterior.*

## Teclas del ordenador

Estas llegan al ordenador por USB como las de un teclado, no como MIDI, así que funcionan en cualquier programa sin mapear nada.

### Teclas del teclado

`CommandType` `Key` pulsa una tecla del teclado del ordenador: para pasar página en una partitura, arrancar una grabación o cualquier cosa que tenga atajo en un programa.

| Campo | Significado |
|---|---|
| `OnValue` | La tecla: un solo carácter (`a`, `7`) o una de `enter`, `esc`, `tab`, `space`, `backspace`, `minus`, `equal`, `leftbr`, `rightbr`, `backslash`, `semicolon`, `quote`, `grave`, `comma`, `dot`, `slash`, `f1`–`f12`, las flechas `up`, `down`, `left`, `right`, y `home`, `end`, `pageup`, `pagedown`, `delete`. Vacía: solo los modificadores |
| `Number` | Los modificadores, sumados: 1 Ctrl, 2 Shift, 4 Alt, 8 Cmd/Win; 3 es Ctrl+Shift |
| `KeyMode` | `Normal` pulsa y suelta la tecla, mantenida `Duration` si lo pones. `Down` la pulsa y la deja pulsada, también al levantar el pie (sin `Duration`, desde el firmware 1.68), `Up` la suelta, las dos tras esperar `Duration`, así que un botón puede montar una combinación en varias casillas. La espera retiene los comandos de debajo, como un [`Wait`](#pausas), y el resto de la pedalera sigue funcionando |
| `Toggle` | `Y` mantiene la tecla hasta la siguiente pulsación |

### Teclas multimedia

`CommandType` `Media` envía una de las teclas que mandan los botones multimedia de un teclado, así que funciona en cualquier reproductor o DAW.

- `OnValue` es una de `play_pause`, `play`, `pause`, `stop`, `next`, `prev`, `record`, `fast_forward`, `rewind`, `eject`, `mute`, `vol_up`, `vol_down`, o un número de uso en bruto (`0xE9`).
- La tecla se pulsa al pisar y se suelta al soltar; se mantiene `Duration` si lo pones; o hasta la siguiente pulsación con `Toggle`.
- `Number` y `Channel` no se usan.

*Firmware 0.10 o posterior.*

**Clics de ratón.** `OnValue` también puede ser `left_click`, `right_click`, `middle_click`, `mouse_back` o `mouse_forward`: un botón del ratón en vez de una tecla, para una app de partituras que pasa página con un clic, OBS, una presentación, o atrás y adelante en el navegador. El clic va donde esté el puntero; la pedalera no lo mueve. El botón se pulsa y se suelta como una tecla multimedia, así que con `Toggle` se queda pulsado hasta la siguiente pulsación, para arrastrar, y mientras está pulsado un pedal de expresión en [`Wheel`](08-expression.md#hacer-scroll-en-el-ordenador) sigue haciendo scroll. Al soltar un botón se sueltan todos los botones y teclas multimedia que tenga pulsados la pedalera. Un firmware anterior los envía como teclas multimedia desconocidas, que el ordenador ignora. *Firmware 1.45 o posterior.*

## Canales

### Un canal, o varios

Dos ajustes resuelven un equipo que no está en el canal para el que se escribió la configuración.

**Todo por un canal.** `Global_Channel`, en los [ajustes globales](12-configuration-file.md#global_settings), lo mueve todo: mientras tenga un canal, todos los mensajes de la pedalera salen por él, lleve cada comando el que lleve, pedales de expresión incluidos. Una configuración escrita para el canal 1 controla entonces un equipo que escucha en el 9 sin tocar un solo comando.

**Un comando por varios canales.** `CommandType` `Chan` va al revés, para un solo comando: nombra canales en `Channel`, como `1 2 3` o `1-3`, y el comando que tiene justo debajo se envía una vez por cada uno. Una pulsación silencia tres equipos, o tres amplis cambian de patch a la vez.

- Nombrar canales es a propósito, así que un `Chan` gana al canal global: un `Chan 3` encima de un comando lo deja en el canal 3 aunque el resto de la configuración se mueva.
- Igual que un `Ramp`, un `Chan` solo llega al comando que tiene justo debajo. Un comando vacío o apagado entre los dos lo corta.
- Sus canales no pasan a un `Ramp`, `LFO` o `Seq` que tenga debajo: esos mandan por el canal del propio CC, o por el canal global. Las salidas que elige tampoco pasan; pon el `Chan` en su lugar, como se explica más abajo.
- También cuenta al soltar, así que un CC momentáneo se apaga en todos los canales en los que se encendió.

En la demo, mantener A en el banco 11 silencia los canales 1, 2 y 3 con un solo CC.

<details><summary>Por dentro</summary>

`Chan` se guarda por el nibble bajo del tipo de comando vacío, 9, con los dieciséis canales como un bit cada uno: el byte 2 para los canales 1–7, el byte 3 para el 8–14 y los dos bits bajos del byte 1 para el 15 y el 16. El canal global es el byte 41 de los ajustes globales, y 0 significa desactivado. El firmware anterior ignora tanto el `Chan` como el ajuste.

</details>

*Firmware 0.51 o posterior.*

### USB, DIN o las dos

Cada mensaje sale a la vez por USB y por la salida DIN. Con un ordenador por USB y un ampli por el cable DIN, eso es un mensaje de más: el ordenador recibe el Program Change del ampli, el ampli las notas que eran para el ordenador, y un DAW que reenvía su MIDI al ampli se lo manda todo por segunda vez.

El mismo comando `Chan` elige la salida del comando que tiene justo debajo, con `KeyMode`:

| `KeyMode` | El comando sale por |
|---|---|
| `Both`, o vacío | USB y DIN, como siempre |
| `USB` | solo USB |
| `DIN` | solo la salida DIN |

`Channel` puede quedarse vacío: el comando conserva entonces su propio canal y solo cambia la salida. Con canales, el comando sale por cada uno de ellos, y solo por esa salida.

- También cuenta al soltar, y para la `Duration` de una nota o una inflexión: el Off sale por donde salió el On.
- Todo lo que envía la pedalera puede ir a una sola salida así: PC, CC, notas, inflexiones, SysEx, MMC, Song, Start, Stop y Panic.
- Un `Ramp`, `LFO`, `Seq` o `Exp` encima del comando ocupa el sitio que tomaría el `Chan`, así que el CC que mueven sale por las dos.
- El MIDI que llega del ordenador y se reenvía a DIN, y el reloj MIDI, salen como siempre.

En la demo, mantener P 0 en el banco 3 pasa el ampli al programa 10 por DIN y se lo cuenta al ordenador con el CC 70 por USB.

<details><summary>Por dentro</summary>

Los bits 2 y 3 del byte 1 del comando `Chan`: 0x04 apaga el USB y 0x08 la salida DIN. Un `Chan` sin canales solo elige la salida. El firmware anterior a la 0.84 ignora los bits y envía ese comando por las dos salidas.

</details>

*Firmware 0.84 o posterior.*

#### Todo un canal a una salida

En la mayoría de equipos la salida va con el aparato: el canal 3 es el ampli por el cable DIN, el canal 10 el ordenador por USB. En vez de un `Chan` encima de cada comando, se dice una vez: **Output by channel**, al final de la pestaña Global de los configuradores, elige `Both`, `USB` o `DIN` para cada uno de los dieciséis canales. Al grabar la configuración en la pedalera, las herramientas ponen un `Chan` con esa salida, y sin canales, encima de cada comando de ese canal: `PC`, `CC`, `Note`, `PB`, `Pressure`, `CCInc` y `PCInc`, en todas las listas, las de los botones, las de los bancos, las de los pulsadores de banco y la [lista de encendido](04-banks.md#al-encender).

- Un comando con un `Chan` propio lo conserva, así que un comando puede seguir yendo por su lado: un `Chan` con `Both` lo envía por las dos.
- Con [`Global_Channel`](#un-canal-o-varios) puesto, todos los comandos salen por ese canal, así que vale la salida de ese canal.
- Un comando que mueve un `Ramp`, `LFO`, `Seq`, `Tap`, `Exp`, `NRPN` o un `SysEx` que toma su valor tiene ese comando en el sitio del `Chan`, y sale por las dos, como arriba.
- Cada `Chan` es un comando: una lista que pasaría de sus diez comandos no se graba, y el configurador dice cuál es; dale a uno de sus comandos un `Chan` propio, o haz sitio.
- La pedalera no guarda la tabla, solo los `Chan` que salieron de ella: una configuración leída de la pedalera los trae escritos, y la tabla vacía. Los pedales de expresión, el mapa MIDI y el reloj no cambian.

En el CSV es la sección `Channel_Ports`, una fila por cada canal que no va por las dos:

```
* Channel_Ports
Channel,Port
3,DIN
10,USB
```

Solo las herramientas; el firmware no cambia, los `Chan` funcionan desde la 0.84.

## Dar forma a una lista

Estos no envían nada por sí mismos: cambian cuándo, si o cómo salen los comandos que tienen alrededor.

### Pausas

Para el equipo que se pierde un Control Change que llega justo detrás de un Program Change, o una ristra de mensajes que el otro lado no puede tragar de golpe. `CommandType` `Wait` pausa los comandos que le siguen en la lista; `Duration` es la pausa en milisegundos, en pasos de 10, hasta 2550.

- La pedalera no se queda parada contando: el resto de la lista se retoma cuando pasa el tiempo, y mientras tanto los demás botones, los pedales de expresión y la pantalla siguen funcionando.
- Si sueltas un botón mientras su lista aún está esperando, su suelta —el Note Off o el off momentáneo— se retiene hasta que la lista termina, así que nada se apaga antes de haberse enviado.
- Si vuelves a pisar el mismo botón, primero se envía lo que quedaba, sin sus pausas.
- Las pausas funcionan en todas las listas: pulsación corta, larga y doble, los comandos de entrada de un banco y los pulsadores de banco.
- Puede haber cuatro listas esperando a la vez, más de las que un pie puede empezar; a partir de ahí las pausas se saltan en vez de ponerse en cola.

<details><summary>Por dentro</summary>

El firmware anterior envía el resto de la lista sin pausa.

</details>

*Firmware 0.30 o posterior.*

### A tiempo

Para el looper, el freeze del delay o la pista de acompañamiento que tiene que arrancar justo en el primer tiempo y no cuantiza por su cuenta. `CommandType` `Wait` con `KeyMode` `Beat` retiene los comandos de debajo hasta el siguiente tiempo; con `KeyMode` `Bar`, hasta el primer tiempo del siguiente compás, siendo `Number` los tiempos que tiene un compás: vacío para 4, 3 para 3/4, 8 para dos compases de 4/4. Pisa cuando quieras en el compás de antes y el looper arranca en el uno.

Con `KeyMode` `Count` es una cuenta atrás: como `Bar`, pero nunca a menos de un compás entero, y la pantalla cuenta los tiempos hacia atrás en letra grande donde estaba el nombre del banco, `IN 4`, `IN 3`, `IN 2`, `IN 1`, y la lista sale en el uno. Si pisas en el primer tiempo de un compás, la cuenta es ese compás; si pisas más tarde, es lo que queda de ese compás más el siguiente, así que de `IN 6` a `IN 1` en el tercer tiempo de un 4/4. `Number` son los tiempos de un compás, como en `Bar`. También cuenta sin reloj en marcha, con el pulso que marca el LED de tap: marca el tempo, mantén el botón y toca en el uno. Sale tanto si [`Beat_Counter`](07-tempo.md#compás-y-tiempo-en-la-pantalla) está activado como si no.

- El tiempo es el que marca el LED de tap: el reloj del ordenador mientras la pedalera [lo sigue](07-tempo.md#seguir-el-reloj-del-ordenador), su propio reloj mientras corre y, si no, el tempo que sigue corriendo desde el último tap.
- Los compases se cuentan desde el primer tiempo tras un Start, del ordenador o de la propia pedalera. Con el reloj del ordenador, un Continue sigue desde el último Song Position que mandó el ordenador, así que los compases siguen cuadrando con la canción. Sin reloj en marcha, el primer tap de un tempo nuevo es el primer tiempo de un compás.
- Una pisada hasta 40 ms después de un tiempo que empieza compás (o de cualquier tiempo, con `Beat`) cuenta como hecha en él, y la lista sale en el acto, en vez de un compás entero después.
- Todo lo demás es como en una pausa: la pedalera sigue funcionando mientras espera, la suelta se retiene hasta que la lista ha salido, y volver a pisar el mismo botón envía en el acto lo que quedaba.
- Si el reloj se para mientras una lista espera, la lista sale: en el acto si desaparece el reloj del ordenador, o como mucho un tiempo tarde si se atasca.

En la demo, mantener TREM en el banco 6 envía el CC 21, la grabación de un looper, en el primer tiempo del siguiente compás; mantener CLK lo envía tras una cuenta atrás de un compás de 4.

<details><summary>Por dentro</summary>

Un `Wait` a tiempo guarda los tiempos en el byte 3, 1 para `Beat`, y 0 en el byte 2, su tiempo, o 1 para `Count`. El firmware anterior a la 0.85 lo lee como una pausa de cero y envía la lista en el acto; de la 0.85 a la 0.87 toman un `Count` por un `Bar`. El editor de la pedalera lo muestra por su nombre y no lo toca.

</details>

*Firmware 0.85 o posterior; `Count` 0.88 o posterior.*

### Rampas de CC

Un swell de volumen o un barrido lento de filtro con una sola pulsación. `CommandType` `Ramp` convierte en rampa el comando `CC` que tiene justo debajo: en lugar de saltar a su valor, el CC va llegando a él a lo largo de `Duration` milisegundos, en pasos de 10, hasta 655350, casi 11 minutos.

- Al pisar va hacia `OnValue`; al soltar, o con la pulsación que apaga un toggle, vuelve hacia `OffValue`.
- Arranca desde el otro extremo del comando, `OffValue` al subir y `OnValue` al bajar, así que un swell suena igual cada vez.
- Con **From** (`OffValue`) en `Current` arranca desde el último valor que la pedalera envió en ese canal y CC, con un pedal de expresión u otro botón: el volumen sigue desde donde lo dejó el pie, a la ida y a la vuelta. Si aún no se ha enviado nada ahí desde que se encendió, arranca desde su extremo habitual. *Firmware 1.65 o posterior*; uno anterior arranca desde el extremo habitual.
- Un CC sin valor de apagado arranca desde 0, y al soltar se queda donde haya llegado.
- Si empiezas una rampa en un canal y CC que todavía está en rampa, sigue desde donde iba esa, así que volver a pisar un toggle a mitad de camino le da la vuelta sin salto.
- La pedalera no se para mientras corre una rampa: los pulsadores, los pedales de expresión y otras rampas siguen funcionando. Un `Wait` debajo del CC puede retener el resto de la lista hasta que la rampa termine.
- Siempre acaba en el valor exacto.
- Puede haber ocho rampas a la vez; a partir de ahí, un CC salta directamente a su valor.
- `Panic` para todas las rampas.
- Un CC [Random](#un-valor-al-azar) se desliza hasta su valor al azar, y vuelve desde donde haya llegado.
- Un `Ramp` encima de algo que no sea un CC se ignora.

<details><summary>Por dentro</summary>

Una rampa envía como mucho un mensaje cada 5 ms, y solo cuando cambia el valor. El firmware anterior ignora el `Ramp` y envía el CC como siempre.

</details>

*Firmware 0.34 o posterior.*

### Cambiar el destino de un pedal de expresión

Un mismo pedal como wah, luego como volumen, luego como un parámetro. `CommandType` `Exp` cambia lo que envía un pedal de expresión.

| Campo | Significado |
|---|---|
| `OnValue` | El pedal, 1 o 2 |
| `KeyMode` | `CC` lo manda al CC de `Number`, por `Channel` o, si lo dejas vacío, por el canal propio del pedal. `Off` lo silencia. `Own` le devuelve lo que envía en este banco. `Speed` hace que marque la [velocidad de los LFO y las secuencias](08-expression.md#velocidad-de-los-lfo-y-las-secuencias) (firmware 0.70). `Add` hace que envíe además [otro CC](#un-pedal-a-varios-cc) (firmware 0.83). `Wheel` y `Arrows` hacen que haga [scroll en el ordenador](08-expression.md#hacer-scroll-en-el-ordenador) (firmware 0.95). `Loop` [graba cómo se mueve y lo repite](#repetir-un-movimiento-del-pedal) (firmware 1.55) |
| `Toggle` | `Y`: solo mientras el botón está encendido |

- Dura hasta otro `Exp` para el mismo pedal, o hasta un cambio de banco.
- Manda sobre los [`BankExpression_Settings`](08-expression.md#bankexpression_settings) del banco, incluso sobre un banco que silencia el pedal, aunque el rango de salida sigue siendo el del banco.
- Como toggle, apagar el botón devuelve al pedal su destino propio: un botón con `Exp 1 CC 7` como toggle convierte el pedal de wah en pedal de volumen y vuelta, y el LED te dice en cuál estás.
- El pedal cambia en su siguiente movimiento, igual que en un cambio de banco, así que el volumen no salta a donde se quedó el wah.
- Al entrar en un banco, los pedales parten de los destinos propios de ese banco, y luego vuelve a aplicarse cualquier `Exp` de tipo toggle que esté encendido en un botón del banco, así que los pedales siempre coinciden con los LED, también después de apagar y encender la pedalera.
- Mientras un `Exp` tiene un pedal en otro sitio, su [auto-engage](08-expression.md#auto-engage) deja en paz su botón.

<details><summary>Por dentro</summary>

Como `Wait`, un `Exp` se marca por el nibble bajo del tipo de comando vacío, 5; el byte 1 es el pedal con el bit de toggle, el byte 2 el CC, 0x80 para Off, 0x81 para Own, 0x82 para Speed, 0x83 para Add, 0x84 para Wheel, 0x85 para Arrows o 0x86 para Loop, y el byte 3 el canal, 0 para el propio del pedal, o en Loop la duración, un índice en las divisiones del LFO. El firmware anterior lo ignora.

</details>

*Firmware 0.42 o posterior.*

#### Un pedal a varios CC

Un solo movimiento del pie que mueve varias cosas: la mezcla del delay sube mientras baja la de la reverb, volumen y wah a la vez, o pasar de un sonido a otro. Un `Exp` con `KeyMode` `Add` va justo encima de un `CC`, como un [`Ramp`](#rampas-de-cc) o un `LFO`, y convierte ese `CC` en una cosa más que envía el pedal:

| Campo | Significado |
|---|---|
| `OnValue` del `Exp` | El pedal, 1 o 2 |
| `Toggle` del `Exp` | `Y`: solo mientras el botón está encendido |
| `Channel` y `Number` del `CC` | Adónde va |
| `OffValue` del `CC` | Lo que envía con el pedal en el talón; vacío es 0 |
| `OnValue` del `CC` | Y en la punta |

- El `CC` no se envía al pulsar: lo envía el pedal a partir de entonces, además de lo que ya enviaba.
- Un `OffValue` mayor que el `OnValue` lo hace ir al revés: baja mientras el pedal sube.
- Hasta tres por pedal. El mismo CC y canal añadido otra vez toma el nuevo rango.
- Siguen funcionando cuando el destino propio del pedal está en `Off`, así que un `Exp` `Off` encima de ellos deja el pedal enviando solo estos.
- Siguen la curva del pedal con 7 bits, sea cual sea su `Output`.
- Como cualquier `Exp`, duran hasta el cambio de banco, empiezan con el siguiente movimiento del pedal para que nada salte, y uno de tipo toggle se para al apagar su botón.
- Si los pones en la [lista de entrada](04-banks.md) de un banco, son de ese banco; se vuelven a poner al apagar y encender la pedalera en él, aunque el resto de la lista de entrada no se vuelve a enviar.

Un fundido cruzado en el pedal 1, en la lista de entrada del banco 2:

| | CommandType | OnValue | Channel | Number | OnValue | OffValue |
|---|---|---|---|---|---|---|
| A | `Exp` `Add` | 1 | | | | |
| B | `CC` | | 1 | 30 | 127 | 0 |
| C | `Exp` `Add` | 1 | | | | |
| D | `CC` | | 1 | 31 | 0 | 127 |

El CC 30 sube de 0 a 127 mientras el CC 31 baja de 127 a 0, y el pedal sigue enviando también su propio CC.

*Firmware 0.83 o posterior.*

#### Repetir un movimiento del pedal

Un wah que no para de mecerse, un filtro que se abre a lo largo de dos compases, un swell de volumen en cada tiempo, con los dos pies libres. Un `Exp` con `KeyMode` `Loop` graba cómo se mueve el pedal y luego lo repite una y otra vez, a tempo:

| Campo | Significado |
|---|---|
| `OnValue` | El pedal, 1 o 2 |
| `Number` | Cuánto dura el bucle, una división de nota como la de un LFO: de `1/16T` a `4/1`, siendo `1/1` un compás de 4/4, `2/1` dos y `4/1` cuatro. Vacío para `1/1` |
| `Toggle` | `Y`: el bucle suena mientras el botón está encendido, y al apagarlo el pedal vuelve a tu pie |

- La grabación empieza en el siguiente tiempo y dura lo indicado; mientras, mueve el pedal como quieres que vaya. Lo que tocas se oye como siempre mientras graba.
- Después el pedal lo repite solo, una y otra vez, como si lo hiciera tu pie: con su curva, su destino, los CC de un `Exp` `Add`, sus interruptores de punta y talón y su auto-engage. Mientras, tu pie no cuenta.
- El bucle sigue el tempo: un nuevo tap o el reloj del ordenador lo aceleran o lo frenan, como a los LFO.
- Cada pulsación graba de nuevo; como toggle, la pulsación que apaga el botón para el bucle. Un `Panic` también lo para.
- La pantalla dice `EXP1 REC` al pulsar, `EXP1 LOOP` cuando empieza a repetir y `EXP1 LIVE` cuando para.
- Sigue tras un cambio de banco, como un LFO. Entrar en un banco, o encender la pedalera, nunca empieza uno: solo graba una pulsación.
- Un bucle por pedal, de hasta cuatro compases, una lectura cada 24ª parte de un tiempo. No se guarda al apagar.

Puedes probarlo sin un pedal en el jack: el pedal virtual de los configuradores se graba como un pie.

*Firmware 1.55 o posterior*; el firmware anterior lo ignora.

### Valores y condiciones

Un botón que hace cosas distintas según otro —una capa de shift sin necesidad de otro banco—, o un contador que recorre una serie de patches pulsación a pulsación.

**Valores.** La pedalera guarda ocho valores propios, de 0 a 127 cada uno, todos a cero al encenderla. `CommandType` `Value` cambia uno:

| Campo | Significado |
|---|---|
| `Number` | Qué valor, de 1 a 8 |
| `KeyMode` | `Set` lo fija a `OnValue` (también si está vacío), `Add` le suma esa cantidad y `Sub` se la resta |
| `OnValue` | La cantidad |
| `OffValue` | Hasta dónde llega como máximo; 127 si está vacío. Si al sumar lo pasa, vuelve a empezar en cero; si al restar baja de cero, vuelve a empezar desde él |

Así, `Add 1` con un máximo de 2 cuenta 0, 1, 2, 0, 1… en pulsaciones sucesivas. `KeyMode` `Random` lo fija a un valor al azar entre `OnValue` y `OffValue` (127 si está vacío), ambos incluidos: `Random` de 0 a 3 encima de un `Use` y un `PC` carga uno de cuatro patches al azar (firmware 1.56; el anterior lo toma como `Set`). `KeyMode` `Tempo` lo fija según el tempo: 0 a `OnValue` BPM y 127 a `OffValue` BPM, en proporción entre medias y quieto en 0 o en 127 fuera de ellas; un `Use` y un `CC` debajo lo envían, para un delay con entrada de CV ([el tempo como valor de un CC](07-tempo.md#el-tempo-como-valor-de-un-cc); firmware 1.61). Los valores no forman parte de la configuración y no se guardan: son lo que un botón recuerda durante un bolo, y las herramientas los informan junto con el resto del estado de la pedalera.

**Usar un valor.** Con `KeyMode` `Use`, un comando `Value` no cambia nada, sino que pone su valor en el comando que tiene justo debajo, cuando ese comando sale:

| Campo | Significado |
|---|---|
| `Number` | Qué valor, de 1 a 8, o `Bank` o `Setlist`, más abajo |
| `OnValue` | Cuánto sumarle, de −64 a 63; vacío es 0. La suma se queda entre 0 y 127 |
| `OffValue` | Dónde va: `Number` (por defecto) es el programa de un `PC`, el controlador de un `CC` o la nota; `Value`, el `OnValue` de un `CC`, la velocidad de una nota o el `VV` de un comando `SysEx`; `Off`, el `OffValue` de un `CC` |

Así, un botón cuenta con `Add 1` y un máximo de 3, y otro envía el `PC` 10, 11, 12 o 13 con `Value 1, Use, 10` encima de un `PC`: la guitarra que tienes en la mano, o la canción, elige el patch que carga una pulsación, sin una cadena de `If`. Una nota momentánea manda su note off en la misma nota, calculada otra vez al soltar; una con `Duration`, en la nota con la que sonó (antes del firmware 1.68, esa podía quedarse sonando). Un `Chan` o un `If` pueden ir encima o debajo del `Use`; un comando movido por un `Ramp`, `LFO`, `Seq` o `Exp` `Add` conserva sus propios valores. *Firmware 1.53 o posterior*; el firmware anterior toma `Use` como `Set`, y cambia el valor en su lugar.

**El banco como valor.** Con `Bank` en `Number` (**Value** en el configurador), un `Use` pone el número del banco en el que está el comando, de 0 a 31, en vez de un valor guardado; con `Setlist`, el puesto de la canción en el setlist, contado desde 1. Así, una sola lista, `Value Bank, Use` encima de un `PC`, carga el programa 5 en el banco 5 y el 6 en el banco 6, y [se copia tal cual a todos los bancos](04-banks.md#la-misma-lista-en-muchos-bancos). `OnValue` lo desplaza: 10 envía el programa 15 en el banco 5, y −1 con `Setlist` envía el programa 0 en la primera canción.

- `Setlist` es el puesto en el setlist que se está siguiendo: 0 si la pedalera no sigue ninguno o si el banco no está en él. Un banco que está dos veces cuenta en su primer puesto.
- En una lista de una [página](04-banks.md#segunda-página), `Bank` es el número de la propia página y `Setlist`, el puesto del banco desde el que se abrió.
- Una nota mantenida mientras cambia el banco se suelta en el mismo número con el que sonó.
- La suma se queda entre 0 y 127, y solo un `Use` admite `Bank` y `Setlist`.

*Firmware 1.63 o posterior*; el firmware anterior pone el valor 1 con `Bank` y el valor 2 con `Setlist`.

**Condiciones.** `CommandType` `If` retiene el comando que tiene justo debajo salvo que se cumpla su condición. `KeyMode` es la condición:

| `KeyMode` | Pregunta por | Comparado con |
|---|---|---|
| `Button on`, `Button off` | El estado de toggle de un botón del banco actual | `Number`: el botón, `1`–`4` o `A`–`D` |
| `Button on`, `Button off` | Si el pulsador de banco está pisado (on) o suelto (off) al ejecutarse el comando | `Number`: `Bank Up` o `Bank Down` |
| `Value =`, `Value <>`, `Value <`, `Value >=` | El valor de `Number`, de 1 a 8 | `OnValue` |
| `Bank is`, `Bank is not` | En qué banco está la pedalera | `OnValue`: el número de banco |
| `Program is`, `Program is not` | El último programa enviado por `Channel`, desde un `PC`, un `PCInc`, un banco al entrar o el ordenador por USB | `OnValue`: el programa, 0–127 |

Para usar Bank Up como modificador, pon **Long press jumps** en 0 y deja vacía su lista Long. Elige **Button on → Bank Up** encima del comando alternativo y **Button off → Bank Up** encima del comando normal. La condición sigue al pulsador de inmediato. Si el comando alternativo envía un valor Off, suelta primero su botón y después Bank Up para enviar el Off correspondiente. Un toque corto en Bank Up sigue cambiando de banco. La pantalla puede decir qué hace cada botón mientras tanto; mira [Etiquetas para un Shift](05-buttons.md#etiquetas-para-un-shift). Firmware 1.46; un firmware anterior da la condición siempre por cumplida.

Con `Program is`, un mismo botón global hace cosas distintas según el patch: en el preset limpio del equipo envía el boost, en el de solista el delay. Antes de que se haya enviado nada por el canal no hay programa actual, así que `Program is` no se cumple y `Program is not` sí. Firmware 1.48; un firmware anterior da la condición siempre por cumplida.

- Un `If` solo llega al comando que tiene justo debajo, con los comandos `Chan`, `Ramp`, `LFO` o `Seq` que le correspondan.
- Un `If` debajo de otro exige los dos, así que puedes pedir dos condiciones a la vez.
- Dos `If` con condiciones opuestas, cada uno encima de su propio comando, son un «o esto o aquello» en un solo botón: con el toggle BOST de la pedalera encendido, un botón envía un CC; apagado, envía otro.
- El estado de toggle de un botón es suyo: sigue cambiando en cada pulsación, y su LED con él, deje pasar algo o no el `If` que hay encima de su comando.
- La condición se vuelve a comprobar al soltar el botón, así que a un comando momentáneo que se retuvo tampoco se le envía su valor de apagado, y una condición que se cumplió mientras el botón estaba pisado no deja un equipo encendido para siempre.

El banco 11 de la demo tiene las dos cosas: mantenido, NUDG pregunta por BOST, y mantenido, ALL5 va rotando entre tres program changes.

<details><summary>Por dentro</summary>

Los dos comandos se marcan por el nibble bajo del tipo de comando vacío, 11 para `Value` y 12 para `If`, así que la disposición no cambia. `Use` es el modo 3 en los bits 4–5 del byte 1; el byte 2 guarda lo que se suma más 64, y el byte 3 qué byte del comando de abajo recibe el valor, de 1 a 3; con el bit 3 del byte 1 puesto toma el banco en vez de un valor, o su puesto en el setlist si también está puesto el bit 0. `Random` es un `Set` y `Tempo` un `Add` con el bit 6 del byte 1 puesto; en `Tempo` los bytes 2 y 3 guardan cada BPM como (BPM − 30) / 2. El firmware anterior ignora un `Value` y, lo que importa más, ignora un `If` y envía de todas formas el comando de debajo.

</details>

*Firmware 0.54 o posterior.*

### Macros

Una lista de comandos que se guarda una vez y se llama desde muchos botones. `CommandType` `Macro` ejecuta la lista de comandos de otro botón en su sitio, justo donde está:

| Campo | Significado |
|---|---|
| `OnValue` | El banco en el que está ese botón, de 0 a 31 |
| `Number` | El botón, `1`–`4` o `A`–`D` |
| `KeyMode` | Cuál de sus listas ejecutar: `Short`, `Long` o `Double` |

Así, los diez comandos que dejan el equipo de toda la banda en su sitio se guardan una sola vez, en un botón de un banco reservado para ellos, y cada banco que los necesite gasta un comando en lugar de diez. Es la única función que devuelve espacio de configuración en lugar de gastarlo: cuatro bytes allí donde se use en lugar de cuarenta, y eso importa, porque el bloque de configuración está casi lleno.

Cómo se ejecuta la lista llamada:

- Como si sus comandos estuvieran escritos donde está el `Macro`, con el estado de toggle del botón que la llamó, tanto al soltar como al pisar, así que a un comando momentáneo dentro de una macro se le sigue enviando su valor de apagado al soltar.
- Un `Wait` dentro de ella pausa todo, y quien la llamó sigue donde se quedó cuando termina la pausa.
- Un `If` encima de un `Macro` la retiene entera, y así un botón puede ejecutar una lista guardada u otra. Cualquier otra cosa encima —`Chan`, `Ramp`, `LFO`, `Seq`— pertenece al comando que tiene justo debajo y no entra en la macro.
- Una macro puede llamar a otra, hasta cuatro listas de profundidad contando la del propio botón, y nunca se vuelve a llamar a una lista que ya está en marcha. Una macro que se nombra a sí misma, o dos que se nombran entre sí, envían lo que pueden y paran en vez de dar vueltas para siempre: la llamada que sería la quinta, o la que cerraría el círculo, se salta y el resto de la lista sigue.
- Las macros funcionan en las listas corta, larga y doble de un botón, en los comandos de un banco al entrar y al salir, y en las listas de los pulsadores de banco.

Dos cosas miran solo la lista propia del botón y no siguen a una macro hasta otra: `LED_Feedback` y las respuestas del Kemper, que encienden un botón comparando los comandos que tiene escritos, y la repetición automática de un `CCInc` o `PCInc` mantenido. Esas ponlas en el propio botón, no en una macro.

En la demo, mantener 2 en HOME ejecuta la lista guardada en el botón WAIT del banco 11, pausa incluida.

<details><summary>Por dentro</summary>

`Macro` se marca por el nibble bajo del tipo de comando vacío, 13, con el banco en el byte 1, el botón y la lista en el byte 2 y un 0 en el byte 3, así que la disposición no cambia. El firmware anterior lo ignora y no envía nada en su lugar.

</details>

*Firmware 0.56 o posterior.*

### Pulsar otro botón

`CommandType` `Button` acciona otro botón como lo haría tu pie: su toggle cambia, su LED y su sitio en la pantalla lo siguen, y se envía su propia lista. El botón de la intro de una canción enciende el delay y lo ilumina; un cambio de preset devuelve un botón a apagado sin enviar nada.

| Campo | Significado |
|---|---|
| `OnValue` | El banco de ese botón, de 0 a 31, o vacío, o `This bank`, para el banco que se esté viendo |
| `Number` | El botón, `1`–`4` o `A`–`D` |
| `KeyMode` | Qué hacer, `Press` si está vacío, seguido de `Long` o `Double` para accionar esa lista en vez de la de pulsación corta: `On Long`, `Set Off Double` |
| `OffValue` | Para `Go To` y `Set To`, el estado, de 1 a 10 (1 si está vacío) |

| `KeyMode` | Qué hace |
|---|---|
| `Press` | Pisar y soltar, igual que con el pie: el toggle cambia y se envía la lista |
| `On`, `Off` | Lo mismo, pero solo si el botón no está ya encendido (o apagado), así que pisar dos veces no envía nada la segunda |
| `Set On`, `Set Off` | Cambian el toggle y el LED y no se envía nada: para cuando el aparato ya está donde el botón debería decir |
| `Back`, `Go To`, `Set To`, `Reset` | Llevan un [botón de ciclo](05-buttons.md#botones-de-ciclo) a otro de sus estados, mira [más abajo](#mover-un-botón-de-ciclo) |

Cómo funciona:

- Un botón del banco que se ve se enciende o se apaga en el acto. Uno de otro banco guarda su nuevo estado y lo enseña cuando llegas allí.
- Pulsar un botón de un [grupo exclusivo](05-buttons.md#grupos-exclusivos) del banco que se ve suelta antes a los demás de su grupo, como con el pie, y un [botón de ciclo](05-buttons.md#botones-de-ciclo) envía su siguiente estado.
- `On`, `Off`, `Set On` y `Set Off` solo llegan a una lista con toggle: un botón momentáneo no tiene estado que poner, y se deja como está. `Press` sirve para cualquiera.
- La lista que envía no puede cambiar de banco: sus comandos `Bank` se saltan. Tampoco puede accionar otros botones a su vez: un `Button` dentro de ella también se salta, incluso después de un `Wait`, así que dos botones no pueden pulsarse el uno al otro sin fin.
- No es una [`Macro`](#macros): una macro ejecuta una lista con el toggle del botón que la llama, y solo ilumina a ese; un `Button` acciona el otro botón, con su propio estado. Y a diferencia de una [`Scene`](05-buttons.md#escenas), llega a cualquier banco y a cualquiera de las tres listas de un botón.

En la demo, mantener WAIT en el banco 11 enciende TGLS, a su lado, y FX4 en la segunda página de la primera canción (banco 31), cada uno solo si está apagado.

<details><summary>Por dentro</summary>

`Button` es un `Macro` cuyo byte 3, antes siempre 0, no lo es: 1 `Press`, 2 `On`, 3 `Off`, 4 `Set On`, 5 `Set Off`. El byte 1 es el banco, 0x7F para el que se esté viendo, y el byte 2 el botón en su nibble bajo y la lista en el alto, como en una macro. El firmware anterior lo toma por un `Macro` y ejecuta la lista de ese botón en su sitio.

Las acciones de ciclo ponen el bit 6 del byte 3 (0x40), con el estado desde 0 en su nibble bajo, 0x0F para `Back` o 0x0E para `Reset`, y el bit 5 (0x20) cuando solo mueven el botón: `Back` 0x4F, `Go To` de 0x40 a 0x49, `Set To` de 0x60 a 0x69, `Reset` 0x6E. El firmware anterior a 1.51 las ignora.

</details>

*Firmware 0.73 o posterior.*

#### Mover un botón de ciclo

Un [botón de ciclo](05-buttons.md#botones-de-ciclo) solo avanza, y da la vuelta: una pulsación de más en el escenario y tienes que recorrer otra vez todos sus estados. Otros cuatro `KeyMode` de `Button` lo mueven, desde otro botón o desde su propia pulsación larga:

| `KeyMode` | Qué hace |
|---|---|
| `Back` | Envía el estado anterior al que tiene, el último desde el primero, y se queda ahí |
| `Go To` | Envía el estado de `OffValue`, y se queda ahí |
| `Set To` | Lo pone en el estado de `OffValue` sin enviar nada: la pantalla muestra la etiqueta de ese estado, y la siguiente pulsación envía el siguiente |
| `Reset` | Lo devuelve a antes de su primer estado sin enviar nada, así que su siguiente pulsación envía el estado 1 |

- Accionan la lista de pulsación corta, que es donde están los estados: las herramientas las rechazan seguidas de `Long` o `Double`.
- Un estado más allá del último es el último.
- Su toggle se queda como está, y su grupo exclusivo, si está en uno, actúa como con `Press`.
- En un botón que no es de ciclo, `Back` y `Go To` envían su lista, y `Set To` y `Reset` no hacen nada.
- Canción a canción: el banco de una canción cuya lista de entrada lleva un `Reset` (o un `Go To 1`) empieza desde arriba el botón de canales del ampli, lo dejara donde lo dejara la canción anterior.

Pongamos que el D del banco 11 recorre los cuatro canales de un ampli: una pulsación larga en D con `Button`, `Number` `D` y `KeyMode` `Back` lo devuelve un canal atrás cuando te has pasado, y el botón C con `Go To` y `OffValue` `1` va directo al canal limpio.

*Firmware 1.51 o posterior.*

### Escuchar otro CC

`LED_Feedback` enciende un botón toggle cuando le vuelve el CC que envía. Muchos equipos no funcionan así: la pedalera envía un CC para activar un bloque y el equipo informa del bloque en otro, o informa con 1 de que está encendido cuando el botón envía 127. `CommandType` `Listen`, en cualquier punto de la lista del botón, dice lo que el equipo informa de verdad:

| Campo | Significado |
|---|---|
| `Number` | El CC en el que informa el equipo |
| `OnValue` | El valor que envía para encendido; 127 si está vacío |
| `OffValue` | El valor que envía para apagado; 0 si está vacío |
| `KeyMode` | Cómo muestra el LED el encendido: `Steady` (o vacío) fijo, `Slow` parpadeo lento, `Fast` parpadeo rápido o `Dim` tenue |

Un valor que llega cuenta como el de los dos al que esté más cerca, así que también se entiende un equipo que informa 0 para encendido y 127 para apagado, y uno que envía 100 para encendido con un `OnValue` de 127 sigue encendiendo el botón.

- El toggle de la lista sigue entonces solo a ese CC: el CC que envía el botón, si vuelve, no cambia nada.
- Se escucha en el canal del primer comando toggle de la lista, canal global incluido, y en cualquier canal para las respuestas del Kemper, que no llevan canal.
- Funciona tanto si `LED_Feedback` está activado como si no. Si está apagado, solo los botones con un `Listen` siguen lo que llega.
- Como `LED_Feedback`, solo cambia el estado, en todos los bancos: el LED, la casilla de la pantalla y lo que enviará la siguiente pulsación. No se envía nada, así que no hay bucle.
- Un `Listen` no envía nada y no estorba a nadie: puede ir entre un `Chan`, `Ramp`, `LFO`, `Seq` o `If` y el comando al que afectan. Funciona en las listas de pulsación corta, larga y doble; solo la corta tiene LED.
- Varios `Listen` en una lista escuchan varios CC, y cuenta el último que llegó.

#### Un estado para cada valor

Un looper o un DAW informan de algo más que encendido y apagado: grabando, sobregrabando, reproduciendo, parado. Varios `Listen` en el **mismo CC** dan a cada estado su propio aspecto: de todos sus `OnValue` y `OffValue`, gana el más cercano al valor que llegó, y con él el aspecto del LED. Tres comandos cubren un looper que informa 0 parado, 1 grabando, 2 sobregrabando y 3 reproduciendo:

| `Number` | `OnValue` | `OffValue` | `KeyMode` |
|---|---|---|---|
| 23 | 1 | 0 | `Fast` |
| 23 | 2 | 0 | `Slow` |
| 23 | 3 | 0 | `Steady` |

- El LED parpadea rápido (cuatro veces por segundo) mientras graba, despacio (una vez por segundo) mientras sobregraba, queda encendido mientras reproduce y se apaga con el 0.
- `Dim` lo enciende a [`LED_Rest_Brightness`](12-configuration-file.md#global_settings), el nivel de un LED Reverse o AlwaysOn en reposo, 100 % salvo que lo bajes: para un estado como «hay un loop, parado» en un botón cuyo LED, si no, está apagado.
- El aspecto se guarda por banco, como el estado, y se ve al volver al banco.
- Pulsar el botón devuelve su LED a su propio modo de luz hasta que el equipo vuelve a informar, que suele ser al instante.
- El aspecto es solo para el LED; la casilla de la pantalla y la siguiente pulsación ven encendido o apagado.

En el configurador, **Learn** en una casilla `Listen` la rellena desde el equipo: activa el bloque en el propio equipo y se toman el CC y el valor que informa; la lista **LED** de al lado elige el aspecto. En la demo, PLAY del banco 1 envía el CC 2 y sigue al CC 22, que vale 1 mientras el looper reproduce, y REC sigue al CC 23, parpadeando rápido con 1, grabando, y despacio con 2, sobregrabando.

*El aspecto necesita el firmware 0.72 o posterior; los anteriores muestran todos los estados fijos.*

<details><summary>Por dentro</summary>

`Listen` se marca por el nibble bajo del tipo de comando vacío, 14, con el CC en el byte 1, el valor de encendido en el byte 2 y el de apagado en el byte 3, así que la disposición no cambia. El firmware anterior lo ignora, y el botón sigue al CC que envía, con `LED_Feedback` activado, como antes. El aspecto ocupa los bits altos de los bytes 2 (bit bajo) y 3 (bit alto), que los valores dejan libres: 0 fijo, 1 lento, 2 rápido, 3 tenue. Los firmwares 0.69 a 0.71 los descartan.

</details>

*Firmware 0.69 o posterior.*

## Cambiar un ajuste en directo

Un comando `Setting` cambia desde un botón uno de los ajustes globales de la pedalera, en directo: no se escribe nada, y al encenderla vuelve a estar como dice la configuración. `KeyMode` dice qué ajuste, y `OnValue` cómo dejarlo:

| `KeyMode` | `OnValue` | Qué hace |
|---|---|---|
| `USB Thru` | `On` u `Off` | Pasa a la salida DIN lo que entra por USB, o deja de pasarlo, como haría `USB_MIDI_Thru` |
| `DIN Out` | `On` u `Off` | Off silencia todo lo que la pedalera envía por sí misma por la salida DIN |
| `USB Out` | `On` u `Off` | Lo mismo por USB |
| `LEDs` | 1–100 | El brillo de un LED encendido, en porcentaje |
| `Thru Channel` | 1–16 | Envía por ese canal cada mensaje de canal que pasa el thru USB, entre por el canal que entre |
| `Transpose` | −48 a 48 | Mueve esos semitonos las notas que pasa el thru USB: `12` una octava arriba, `-12` una octava abajo, `0` tal como llegan |
| `Transpose By` | −48 a 48 | Suma esos semitonos a la transposición que haya: un botón con `12` y otro con `-12` son octava arriba y abajo, como en un teclado |

`Configured`, en `OnValue`, deja ese ajuste como lo tiene la configuración. Con `Toggle` activado, el botón lo alterna: la primera pulsación lo cambia, la siguiente lo deja como en la configuración, y el LED del botón muestra cuál de los dos está puesto.

- La pantalla dice un momento cómo ha quedado el ajuste: `THRU OFF`, `DIN OFF`, `LEDS 20%`, `THRU CH3`, `TRANS +12`.
- Una salida apagada es como si cada comando llevara encima un [`Chan`](#usb-din-o-las-dos) que lo enviara solo por la otra: PC, CC, notas, SysEx, Start y Stop, los pedales de expresión, todo lo que la pedalera envía por sí misma. El MIDI que pasa desde USB y el reloj MIDI salen como siempre: el thru tiene su propio `Setting`, y el reloj su `Clock_Output`.
- También cuenta para los comandos que lo siguen en la misma lista: un `Setting` `DIN Out` `Off` al principio de una lista, y otro con `On` al final, envían solo por USB los comandos que hay entre ellos.
- Con los LEDs atenuados, los que están encendidos en reposo por `Reverse` y `AlwaysOn` nunca brillan más que uno encendido.

Dos usos: un toggle `LEDs` `20` para un escenario a oscuras, y un toggle `USB Thru` `Off` para que el MIDI que reproduce el DAW no llegue al ampli durante una canción.

**Un teclado o una guitarra MIDI a través de la pedalera.** Con `USB_MIDI_Thru` activado, lo que un ordenador o un iPad toca en la pedalera por USB sigue hacia la salida DIN. `Thru Channel` y `Transpose` lo cambian por el camino, así que un teclado o una guitarra MIDI en el canal 1 toca un synth u otro, una octava arriba o abajo, desde los pulsadores:

- `Thru Channel` cambia el canal de todos los mensajes de canal que pasa el thru: notas, CC, Program Change, pitch bend, presión. `Configured`, o el toggle apagado, vuelve a enviar cada uno por su propio canal.
- `Transpose` mueve las notas y su presión por tecla; nada más. Una transposición va de −48 a 48 semitonos, y `Transpose By` se para ahí. Una nota que se sale de 0–127 no se envía.
- Una nota se apaga donde se encendió: si una nota está sonando cuando cambian el canal o la transposición, su Note Off va al canal y a la nota a los que fue su Note On, y no se queda nada sonando.
- Pon un `Thru Channel` en la [lista de entrada](04-banks.md#comandos-al-entrar-y-al-salir-de-un-banco) de un banco y cada banco toca su propio synth.
- Solo lo que pasa por el thru: los mensajes del [mapa MIDI](11-devices.md#traducir-lo-que-llega) y los de la propia pedalera salen tal cual. Para las notas de la pedalera, un [`Value` en Use](#valores-y-condiciones) las mueve con un valor guardado.
- La pedalera no tiene entrada DIN: el teclado o la guitarra le llegan a través de un ordenador o un iPad, por USB.

<details><summary>Por dentro</summary>

Un comando `Bank` de modo 12 (byte 0 0x4C). El byte 1 es el ajuste, 0 `USB Thru`, 1 `DIN Out`, 2 `USB Out`, 3 `LEDs`, con el toggle en su bit alto; el byte 2 es 1 para encendido, 0 para apagado, el porcentaje, o 0x7F para `Configured`. Desde el firmware 1.54, el ajuste 4 `Thru Channel` lleva el canal 1–16 en el byte 2, y el 5 `Transpose` y el 6 `Transpose By` los semitonos más 64. El firmware anterior no hace nada con él.

</details>

*Firmware 1.52 o posterior; `Thru Channel` y `Transpose`, 1.54.*

## Cronómetro y cuenta atrás

*Necesita firmware 1.66 o posterior.*

Un comando `Timer` lleva en la pantalla de la pedalera el tiempo del concierto o de una canción, o una cuenta atrás hasta el cambio de grupo. No envía MIDI. `KeyMode` dice qué hace:

| `KeyMode` | Qué hace |
|---|---|
| `Stopwatch` | Cronómetro: empieza a contar desde 0:00; otra pulsación lo para donde está, y otra más lo hace seguir desde ahí |
| `Countdown` | Lo mismo, pero hacia atrás desde los minutos de `OnValue` (0–99) y los segundos de `OffValue` (0–59) |
| `Reset` | Vuelve al principio, parado: 0:00, o el tiempo entero de la cuenta atrás |

- **Para tenerlo a la vista**, escribe `$S` en la etiqueta del botón o en la línea de información del banco, `SET $S`; mira [Valores en vivo](09-the-display.md#valores-en-vivo). En la [vista de directo](09-the-display.md#vista-de-directo) la línea de información sale en letras grandes. En un banco sin `$S`, cada pulsación muestra el tiempo un momento. El sitio en el setlist y el compás y tiempo, si están activados, ocupan la línea de información: en esos bancos pon el `$S` en una etiqueta.
- **Todo en un botón**: `Stopwatch` al pisar, `Reset` en su [pulsación larga](05-buttons.md#longpress_settings) y `$S` como etiqueta.
- Al llegar a 0:00 la cuenta atrás se para y la pantalla dice `TIME UP` durante cinco segundos. Si la pisas otra vez, empieza desde arriba.
- El tiempo se ve como `3:21`, y a partir de 100 minutos en horas y minutos, `1H40`.
- Hay un solo temporizador, y sigue contando aunque cambies de banco o de configuración. Un `Countdown` desde otro tiempo, o un `Stopwatch` cuando hay una cuenta atrás, ocupa su lugar y empieza desde su propio principio.
- Para medir cada canción por separado, pon un `Reset` y luego un `Stopwatch` en la [lista de entrada](04-banks.md#comandos-al-entrar-y-al-salir-de-un-banco) de su banco.
- Al apagar la pedalera se pierde el tiempo.

## Campos de un comando

La referencia: cada columna de una casilla de comando en el CSV, y qué hace con ella cada tipo de comando. Un ✓ marca los tipos de comando que dan nombre a la columna.

| Campo | PC | CC | Note | PB | Key | Significado |
|---|---|---|---|---|---|---|
| `CommandType` | | | | | | `PC`, `PCInc`, `CC`, `CCInc`, `Note`, `PB`, `Key`, `Media`, `Bank`, `SysEx`, `Tap`, `Start`, `Stop`, `MMC`, `Song`, `Panic`, `Scene`, `Wait`, `Ramp`, `LFO`, `Seq`, `Exp`, `Chan`, `Value`, `If`, `Macro`, `Button`, `Listen`, `NRPN`, `Pressure`, `Setting`, `Timer`, `Cycle` (solo pulsación corta), `Leave` (solo en la lista de entrada de un banco), o vacío para ninguno |
| `Channel_(PC/CC/Note/PB)` | ✓ | ✓ | ✓ | ✓ | | Canal MIDI 1–16. Exp: vacío para el propio del pedal. Chan: la lista de canales, `1 2 3` o `1-3`. If `Program is`: el canal al que mira |
| `Number_(PC/CC/Note)` | ✓ | ✓ | ✓ | | ✓ | PC: programa 0–127. CC y CCInc: número de controlador. PCInc: el último programa; 127 si está vacío. Note: número de nota. Key: máscara de modificadores. SysEx: la cadena, 0–15. Exp: el CC que envía el pedal, o en `Loop` la duración, de `1/16T` a `4/1`, vacío para `1/1`. Tap `Out`: cada cuánto marca, de `1/16T` a `4/1`, vacío para `1/4`. Value: cuál de los ocho, 1–8. If: el botón al que mira, `1`–`4` o `A`–`D`, o el valor, 1–8. Macro y Button: el botón, `1`–`4` o `A`–`D`. Listen: el CC que escucha. NRPN: el parámetro, 0–16383. Wait `Bar` y `Count`: los tiempos de un compás, 1–32, vacío para 4. Scene `Save`: el botón cuya escena guarda. |
| `OnValue_(CC/PB)` | | ✓ | | ✓ | ✓ | CC: valor al pisar (0–127). CCInc: el valor del que parte; 0 si está vacío. PB: −8192..8191. SysEx: el valor donde la cadena tiene `VV`, 0–127. Key: nombre de la tecla. Media: nombre de la tecla multimedia, o un clic de ratón. Cycle: la etiqueta del estado, hasta 4 caracteres. Exp: el pedal, 1 o 2. MMC `Locate`: adónde ir, en segundos. Song: el número de canción 0–127, o la posición en semicorcheas. LFO: la duración de un ciclo, `1/16T` `1/16` `1/8T` `1/8` `1/4T` `1/8.` `1/4` `1/2T` `1/4.` `1/2` `1/2.` `1/1` `2/1` `4/1` (vacío es `1/4`). Seq: sus dos pasos, un valor 0–127 o `-` para uno en silencio, `100 -`. Value: la cantidad; en `Tempo`, los BPM que dan 0. If: con qué se compara el valor, el banco o el programa. Bank: el banco, o cuántos moverse; para `Config`, la ranura 1–4; para `Setlist`, el setlist 1–4 o `Next`. Tap `Set`: los BPM, 30–300; 120 si está vacío. Tap `Out`: los taps; 4 si está vacío, 0 para todo el rato. Macro: el banco en el que está el botón. Button: lo mismo, o vacío para el banco que se vea. Listen: el valor que significa encendido; 127 si está vacío. Pressure: el valor al pisar; 127 si está vacío. Setting: `On`, `Off` o `Configured`, o para `LEDs` el porcentaje, 1–100, para `Thru Channel` el canal, 1–16, para `Transpose` y `Transpose By` los semitonos, −48 a 48. Timer `Countdown`: los minutos, 0–99 |
| `OffValue_(CC)` | | ✓ | | | | CC: valor al soltar / al apagar el toggle (0–127); vacío, ninguno. CCInc, PCInc y Tap `Up` / `Down`: el paso; 1 si está vacío. Value: hasta dónde llega como máximo; 127 si está vacío; en `Tempo`, los BPM que dan 127. Listen: el valor que significa apagado; 0 si está vacío. Ramp y LFO: desde dónde arrancan, `Fixed` o `Current` (vacío, `Fixed`). Pressure: como un CC. Timer `Countdown`: los segundos, 0–59 |
| `BankSelect_(PC)` | ✓ | | | | | 0–16383, enviado como CC#32 (LSB) antes del PC |
| `BankSelectHighByte_(PC)` | ✓ | | | | | Y: envía también CC#0 (MSB) |
| `Toggle_(CC/PB/Note)` | | ✓ | ✓ | ✓ | ✓ | Y: alterna on / off en pulsaciones sucesivas. Key / Media: mantener hasta la siguiente pulsación. Setting: la siguiente pulsación lo deja como en la configuración |
| `Velocity_(Note)` | | | ✓ | | | 0–127 |
| `Duration_(Note/PB)` | | | ✓ | ✓ | ✓ | En pasos de 10 ms, 0–127 (máx. 1,27 s). Media: igual que Key. Wait: la pausa en milisegundos, hasta 2550. Ramp: su tiempo en milisegundos, hasta 655350 |
| `KeyMode_(Key)` | | | | | ✓ | Normal / Down / Up. PC: `Y` para Force, enviado aunque `Skip_Same_PC` esté activado. CC: `Y` para Random. CCInc: Up / Down / Up Repeat / Down Repeat. PCInc: lo mismo, o Back. SysEx: Send / Value (vacío es Send). Tap: Tap / Clock / Set / Up / Down / Up Repeat / Down Repeat / Record / Playback / Erase / Out / Save / Scale. Listen: Steady / Slow / Fast / Dim. Exp: CC / Off / Own / Speed / Add / Wheel / Arrows. LFO: Sine / Triangle / SawUp / SawDown / Square / Random / Smooth (vacío es Sine). Seq: cuánto dura un paso, las mismas divisiones que el LFO (vacío es `1/8`), leído del primer comando de la serie. MMC: Play / Stop / Record / RecordExit / Pause / FastForward / Rewind / Locate / DeferredPlay / Chase / Eject / Reset (vacío es Play). Song: Select / Position. Value: Set / Add / Sub / Use / Random / Tempo (vacío es Set). If: Button on / Button off / Value = / Value <> / Value < / Value >= / Bank is / Bank is not / Program is / Program is not. Bank: GoTo / Up / Down / Back / Page / PageHold / Config / NextConfig / Reveal / Direct / Lock / GigView / Setlist. Macro: Short / Long / Double. Button: Press / On / Off / Set On / Set Off, y detrás Long o Double para esas listas, o Back / Go To / Set To / Reset para un botón de ciclo (`OffValue` es el estado para Go To y Set To). Wait: Time / Beat / Bar / Count (vacío para Time). NRPN: NRPN / RPN / NRPN 14-bit / RPN 14-bit (vacío para NRPN). Chan: Both / USB / DIN (vacío para Both). Scene: `Recall` (o vacío) o `Save`, `Save Long`, `Save Double`. Setting: USB Thru / DIN Out / USB Out / LEDs / Thru Channel / Transpose / Transpose By. Timer: Stopwatch / Countdown / Reset (vacío, Stopwatch). |
| `Off` | | | | | | Y: el comando está [apagado](#apagar-un-comando), se guarda aquí y se envía como nada. Vacío, o sin la columna, está encendido |

---

[← Botones](05-buttons.md) · [Índice](README.md) · [Tempo, reloj, LFO y secuenciador →](07-tempo.md)
