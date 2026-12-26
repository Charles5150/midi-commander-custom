# Pedales de expresión

[English](../en/08-expression.md) · **Español**

Se pueden conectar dos pedales de expresión a los jacks de 6,3 mm de la pedalera. Cada uno envía un CC por su propio canal, con los extremos calibrados y una curva de respuesta. Además, cada uno puede servir de par de pulsadores extra, encender y apagar un wah por sí solo y enviar algo distinto en cada banco. Un jack también puede llevar una [caja de hasta tres pulsadores](#una-caja-de-pulsadores-en-el-jack) en lugar de un pedal.

## Conectar y calibrar

Todo lo de los pedales está en la pestaña **Expression** del configurador, con un panel por pedal.

1. Conecta la pedalera por USB y pulsa **Connect live view**. Muestra la posición del pedal y el CC que se envía, leídos de la pedalera en tiempo real.
2. Pulsa **Calibrate**, mueve el pedal despacio de talón a punta y vuelta un par de veces, y pulsa **Done**.
3. Los extremos se rellenan con un pequeño margen, para que siempre se lleguen a alcanzar 0 y 127.

Mientras lo mueves, una gráfica junto al pedal dibuja el valor en bruto según se lee, y al pulsar **Done** el configurador dice qué le parece el recorrido y qué cambiar:

| Lo que ve | Lo que significa |
|---|---|
| El jack no lee nada | No hay nada enchufado, o el cable es de guitarra (TS) en vez de estéreo (TRS), o el pedal lleva la punta y el anillo al revés. Los extremos se quedan como estaban. |
| El jack se queda arriba | El cableado del pedal no coincide: pon su interruptor de polaridad al revés, si lo tiene. |
| Un salto, del 0 % al 85 % por ejemplo, sin pasar por medio | El fallo clásico de polaridad: pon el interruptor de polaridad del pedal (TRS / tip-ring) al revés. Un recorrido demasiado rápido se ve igual, así que prueba antes más despacio. |
| Solo usa una parte pequeña del rango del jack | Funciona tras calibrar, a pasos más gruesos; revisa la rueda de mínimo o el interruptor de polaridad del pedal. |
| Casi todo el recorrido envía valores bajos | Un potenciómetro logarítmico (de audio): pon **Curve** en **Log** para igualarlo. **Exp** para el caso contrario. Si ninguna basta, dale [puntos intermedios](#un-pedal-que-no-sube-por-igual). |

Si no ve nada de esto, dice que el pedal parece estar bien.

**Si un pedal no genera ningún CC**, abre la pestaña Expression y pulsa **Connect live view**:

- si el valor en bruto no sigue al pedal, el problema es el cable o el jack;
- si lo sigue pero no llega ningún CC a tu monitor MIDI, revisa el canal y el número de CC, y los ajustes propios del banco (mira [Otro destino en cada banco](#otro-destino-en-cada-banco)).

El configurador web también calibra, con un **Calibrate…** guiado en su pestaña Expression, que además calcula las **Readings at ¼ ½ ¾** para un pedal que no sube por igual; mira [En el navegador](14-in-the-browser.md#calibrar-un-pedal-de-expresión).

*Calibración: firmware 0.8 o posterior.*

<details><summary>Por dentro</summary>

Los dos jacks se leen con el ADC uno detrás de otro. Entre lectura y lectura cada pin se lleva a masa, para evitar diafonía entre las dos entradas y para que un jack vacío lea cero; cada lectura se toma 12 ms después de soltar su pin, mientras el resto de la pedalera sigue a lo suyo. Las lecturas se suavizan con un filtro adaptativo y una pequeña histéresis, para que un pedal en reposo no baile. Con puntos intermedios, el recorrido entre dos de ellos es una línea recta, y la histéresis es la más fina que usa la salida de 14 bits, porque entonces unas pocas lecturas pueden abarcar muchos pasos. Solo se envía un CC cuando cambia su valor de 7 bits.

</details>

### Un pedal que no sube por igual

Algunos pedales envían casi todo su rango en la primera parte del recorrido: uno que se midió enviaba 94 de 127 a un cuarto del recorrido, y 120 a la mitad. Ninguna curva arregla eso. Los puntos intermedios sí: le dices a la pedalera qué lee el pedal a un cuarto, a la mitad y a tres cuartos del recorrido, y sube por igual de uno al siguiente.

1. Calibra primero, como arriba, y deja **Curve** en **Linear**.
2. Con la vista en directo conectada, deja el pedal a un cuarto del recorrido y pulsa **Take** junto a **Middle points**. Luego a la mitad, y a tres cuartos, pulsando **Take** cada vez.
3. Pulsa **Write to pedal**, que escribe la configuración y reinicia la pedalera. A un cuarto del recorrido envía ahora unos 32, a la mitad unos 64.

Las tres lecturas aparecen en la casilla, como `2900 3670 3820`, y también se pueden escribir ahí; **Clear** las quita, y el pedal vuelve a ir en línea recta. Un cuarto **Take** empieza otra vez por el primero. Se guardan en el orden en que las lee el jack, así que un pedal que se lee desde la punta funciona igual. **Curve**, **Invert** y el rango de salida se siguen aplicando encima.

*Puntos intermedios: firmware 1.41 o posterior.*

## Qué envía cada pedal

| Ajuste | En el CSV | Qué hace |
|---|---|---|
| **Expression pedal 1 CC**, **2 CC** (pestaña Global) | `Exp1_CC`, `Exp2_CC` | El CC que envía cada pedal. Por defecto 11 y 4. |
| Canal | `Channel` | 1–16, o Global para usar **MIDI channel** (`MIDI_Channel`) de la pestaña Global. El canal que dé un banco al pedal, o un comando `Exp`, gana a este, y `Global_Channel`, si está puesto, a todos. |
| Curva | `Curve` | Linear, Log o Exp. Log va rápida al principio del recorrido y Exp va lenta al principio. |
| Invertir | `Invert` | Intercambia talón y punta. |

## Rango de salida

Un pedal puede enviar solo parte del rango: de 40 a 127 para un pedal de volumen que nunca llega al silencio, por ejemplo, o de 127 a 0 para darle la vuelta sin tocar Invert.

Pon el **output range** (rango de salida) en la pestaña Expression (`Out_Min` y `Out_Max`, por defecto 0 y 127).

- El recorrido del pedal, después de la curva y de Invert, se reparte entre `Out_Min` en el talón y `Out_Max` en la punta.
- Los extremos se alcanzan siempre exactamente.
- `Toe_Level` y `Heel_Level` siguen refiriéndose a la posición del pedal, de 0 a 127, envíe lo que envíe.
- Un banco puede cambiar cualquiera de los dos extremos; mira [Otro destino en cada banco](#otro-destino-en-cada-banco).

*Firmware 0.33 o posterior; un firmware anterior ignora el rango.*

<details><summary>Por dentro</summary>

Se guarda en dos bytes que estaban reservados en el registro de cada pedal, los bytes 11 y 12, donde las herramientas antiguas escribían ceros: el firmware 0.33 lee 0 y 0 como el rango completo, así que las configuraciones antiguas no cambian.

</details>

## Pitch Bend y CC de 14 bits

Un pedal puede enviar Pitch Bend, para un whammy, o una pareja de CC de 14 bits, con 16384 pasos en lugar de 128, para barridos sin escalones en sintes y plugins que los entienden.

Elige qué envía con **Sends** en la pestaña Expression (`Output`: `CC`, `PitchBend` o `CC14`; por defecto CC).

- **PitchBend** envía Pitch Bend por el canal del pedal en lugar de su CC.
- **CC14** envía una pareja de CC de 14 bits: los 7 bits altos en su CC y los 7 bajos en ese CC más 32, como los empareja el estándar MIDI. Así, el CC 4 sale como CC 4 y CC 36, primero el byte alto.
- Los dos tienen 16384 pasos en lugar de 128, y el pedal envía cada paso fino que es capaz de medir: su banda muerta contra el ruido es cuatro veces más estrecha en estos modos, y un pedal en reposo sigue sin enviar nada.
- `Out_Min` y `Out_Max` siguen contando de 0 a 127, y cada uno se toma como sus 7 bits altos, así que 64 es el centro del bend: de 64 a 127 solo sube, desde el talón en reposo, y 127 es el tope.
- La curva, Invert y los niveles de punta y talón funcionan igual que antes.
- Un banco o un comando `Exp` que lleva el pedal a otro CC envía ese CC: como pareja cuando `Output` es `CC14` y el CC es menor de 32, que es lo que necesita un CC de 14 bits, y con 7 bits en cualquier otro caso. Así, un pedal de Pitch Bend puede seguir siendo un pedal de volumen en otro banco. Un CC de 14 bits por encima de 31 también sale con 7 bits.

El pedal 2 de la demo envía una pareja de CC de 14 bits, CC 4 y 36.

*Firmware 0.44 o posterior; un firmware anterior ignora el ajuste y envía el CC.*

## Un parámetro por SysEx

Para un equipo que recibe un parámetro solo por SysEx, como le pasa a un Boss Katana con muchos de los suyos, el pedal puede enviar uno de los [mensajes SysEx](06-commands.md#un-valor-dentro-del-mensaje-y-el-checksum-de-roland) guardados con su posición dentro. Escribe el mensaje con `VV` donde va el valor, y `CS` al final para un checksum de Roland, y pon el **Sends** del pedal en **SysEx** y el número del mensaje (`Output` `SysEx 3`, 0–15).

- El valor es el que llevaría un CC, 0–127, después de la curva, el rango de salida e Invert, y solo sale cuando cambia, como un CC.
- Como el Pitch Bend, sustituye solo al CC propio del pedal: un banco o un comando `Exp` que lleva el pedal a otro CC envía ese CC.
- **Shows it moving** funciona igual que con un CC. Takeover no: el valor siempre salta a donde está el pedal.

*Firmware 1.30 o posterior. Un firmware anterior envía en su lugar el CC del pedal.*

## Velocidad de los LFO y las secuencias

Un pedal puede no enviar nada de MIDI y marcar en cambio la velocidad de la modulación de la propia pedalera: todos los [LFO](07-tempo.md#lfo-sincronizado-al-tempo) y [secuencias por pasos](07-tempo.md#secuenciador-por-pasos) en marcha lo siguen, un trémolo que pasa de lento a rápido bajo tu pie, siempre a tempo.

Se pone ahí de tres maneras:

- **Sends** `Speed` en la pestaña Expression (`Output`), para siempre;
- `Speed` como CC del pedal en un banco, en la pestaña Banks (`Exp1_CC` o `Exp2_CC` en [BankExpression_Settings](#bankexpression_settings)), para ese banco;
- un [comando `Exp`](06-commands.md#cambiar-el-destino-de-un-pedal-de-expresión) con `KeyMode` `Speed`, desde un botón.

Cómo se comporta:

- El talón es lo más lento y la punta lo más rápido, y cada posición intermedia es una división de nota, de cuatro compases a un tresillo de semicorchea, así que la velocidad nunca se sale de tempo.
- El rango de salida lo acota: cada división ocupa su parte de 0–127, como en la tabla de abajo, así que `Out_Min` 37 y `Out_Max` 118 van de una blanca en el talón a una semicorchea en la punta.
- Todos los LFO y secuencias van a la división del pedal, los que ya suenan y los que arrancan mientras el pedal está en Speed, sea cual sea la división de su propio comando. Cada uno sigue desde donde está en su ciclo, solo que más rápido o más lento, así que el sonido no salta.
- El pedal toma el control en su primer movimiento, como en cualquier cambio de destino. Llevarlo a otro sitio, con un cambio de banco o un `Exp`, devuelve a cada LFO y secuencia su propia división.
- La pantalla enseña la división un momento, `Sp 1/8`.
- La curva, Invert, los pulsadores de punta y talón y el auto-engage funcionan igual que antes.

| Rango del pedal | División |
|---|---|
| 0–9 | `4/1` |
| 10–18 | `2/1` |
| 19–27 | `1/1` |
| 28–36 | `1/2.` |
| 37–45 | `1/2` |
| 46–54 | `1/4.` |
| 55–63 | `1/2T` |
| 64–73 | `1/4` |
| 74–82 | `1/8.` |
| 83–91 | `1/4T` |
| 92–100 | `1/8` |
| 101–109 | `1/8T` |
| 110–118 | `1/16` |
| 119–127 | `1/16T` |

En el banco 6 de la demo, el pedal 1 marca la velocidad de TREM y del arpegio que suena al mantener STRT, de `1/2` a `1/16`.

*Firmware 0.70 o posterior; un firmware anterior envía en su lugar el CC propio del pedal.*

<details><summary>Por dentro</summary>

Se guarda en el byte 15 del registro de cada pedal: 0 para CC, 1 para Pitch Bend, 2 para CC de 14 bits, 3 para Speed, 4 para Wheel, 5 para Arrows, 6 para Switches, 7 para [Tempo](#el-tempo-bajo-el-pie), 0x10 más n para el mensaje SysEx n y 0x20 más el número de zonas para Zones, donde las herramientas antiguas escribían un cero.

</details>

## El tempo bajo el pie

Un pedal puede no enviar MIDI y marcar el tempo: del talón a la punta va de un BPM a otro, para un ritardando al final de un tema, un accelerando, o un tempo encontrado de oído sin marcarlo con tap. El reloj, el [Tap Out](07-tempo.md#marcar-el-tempo-de-un-aparato), los LFO y las secuencias lo siguen, como siguen un tap.

Se pone de una de estas dos maneras:

- **Sends** `Tempo` en la pestaña Expression (`Output`), para siempre;
- `Tempo` como CC del pedal en un banco, en la pestaña Banks (`Exp1_CC` o `Exp2_CC` en [BankExpression_Settings](#bankexpression_settings)), para ese banco: un tema que frena al final.

Cómo se comporta:

- El rango de salida va en BPM: `Out_Min` es el tempo en el talón y `Out_Max` en la punta, de 30 a 284, y el pedal pasa por todos los BPM intermedios. 90 y 140 van de 90 BPM en el talón a 140 en la punta. El rango toma BPM pares; uno impar se redondea hacia arriba.
- El rango de un banco también va en BPM donde el pedal está en Tempo: cuando el banco dice `Tempo`, o deja un pedal que envía `Tempo`. Así un mismo pedal puede ir de 60 a 90 BPM en el banco de una balada y de 120 a 180 en el de un tema rápido.
- Solo marca el tempo cuando se mueve, y solo de BPM en BPM: un pedal quieto respeta el tempo que hayas marcado con tap o retocado con BPM+, hasta que el pie lo vuelva a mover.
- La pantalla muestra el tempo nuevo un momento, `112 BPM`, como BPM+.
- Mientras `Clock_Follow` sigue el reloj del ordenador, manda el tempo del ordenador.
- Al salir de Tempo, con un cambio de banco, el tempo se queda donde lo dejó el pedal.
- Curve, Invert, los pulsadores de punta y talón y el auto-engage funcionan como siempre. El Takeover no: el tempo siempre salta al pedal.
- Ningún [comando `Exp`](06-commands.md#cambiar-el-destino-de-un-pedal-de-expresión) pone un pedal en Tempo: un comando no tiene sitio para un rango propio en BPM. Un banco sí.

*Firmware 1.60 o posterior. Un firmware anterior envía el CC propio del pedal.*

<details><summary>Por dentro</summary>

El byte 15 del registro del pedal es 7; en un banco, el byte del CC del pedal es 0x87. Un extremo del rango de un pedal en Tempo se guarda como (BPM − 30) / 2, 0–127, así que 0–127 cubre de 30 a 284 BPM, y el firmware saca el BPM de la posición de 14 bits. El CSV y los dos configuradores lo escriben y lo leen en BPM.

</details>

## Hacer scroll en el ordenador

Un pedal puede ir pasando la letra, una partitura o un teleprompter en el ordenador sin usar las manos: cuanto más lo pisas, más rápido va la página, y al volver al talón se para. No envía MIDI; el pedal teclea en el ordenador como los [comandos de teclado](06-commands.md).

Hace scroll de una de dos maneras:

- `Arrows` pulsa la flecha abajo. Va a la ventana que está delante, como un teclado. **La que hay que usar en un Mac.**
- `Wheel` gira una rueda de ratón. Va a la ventana que hay bajo el puntero, aunque haya otra delante. Bien en Windows. macOS acelera la rueda según lo seguido que gira, así que allí apenas se mueve por debajo de la mitad y se dispara pasada la mitad.

Se pone igual que Speed:

- **Sends** `Wheel` o `Arrows` en la pestaña Expression (`Output`), para siempre;
- `Wheel` o `Arrows` como CC del pedal en un banco, en la pestaña Banks, para ese banco: un banco para la letra de cada canción;
- un [comando `Exp`](06-commands.md#cambiar-el-destino-de-un-pedal-de-expresión) con `KeyMode` `Wheel` o `Arrows`, desde un botón: con toggle, enciende y apaga el scroll.

Cómo se comporta:

- En el talón no se mueve nada. A partir de ahí acelera poco a poco, así que el primer tramo va despacio: a un cuarto del recorrido da un paso por segundo, a la mitad cinco y en la punta veinte.
- Sigue mientras el pedal está quieto: déjalo donde lo pida la canción.
- Un rango con el valor de punta por debajo del de talón hace scroll hacia arriba, con la flecha arriba o la rueda al revés. `Out_Min` 127 y `Out_Max` 0 suben a toda velocidad.
- Un rango más corto limita la velocidad: `Out_Min` 0 y `Out_Max` 64 llegan a cinco pasos por segundo en la punta.
- En un Mac con desplazamiento natural (lo normal), `Wheel` sube donde en otros baja; dale la vuelta al rango.
- La curva, Invert, los pulsadores de punta y talón y el auto-engage funcionan igual que antes, y el scroll no deja que la pedalera se duerma.

En el banco 5 de la demo, una doble pulsación en PLAY pone el pedal 1 en `Arrows`, y otra le devuelve su CC.

*Firmware 0.95 o posterior; un firmware anterior envía en su lugar el CC propio del pedal.*

<details><summary>Por dentro</summary>

Output 4 es Wheel y 5 Arrows; en un banco o un comando `Exp`, 0x84 y 0x85. La rueda es un tercer informe del teclado USB de la pedalera, un ratón que solo tiene rueda (informe 3). Sale un paso cada 806450 / d² ms, siendo d lo lejos que está el pedal de su valor de talón, 0–127, y nada por debajo de 3.

</details>

## Pulsadores de punta y talón

Un pedal puede darte dos pulsadores más sin dejar de enviar su CC: llegar a la punta pulsa un botón y volver al talón pulsa otro.

En la pestaña Expression, elige un botón de **toe** (punta) y el nivel que debe alcanzar el pedal para pulsarlo (`Toe_Button`, `Toe_Level`, por defecto 120), y un botón de **heel** (talón) y el nivel al que debe bajar (`Heel_Button`, `Heel_Level`, por defecto 7).

- El pedal pulsa un botón del **banco actual**, que envía lo que tenga configurado, estado de toggle y LED incluidos.
- Cada dirección solo se rearma cuando el pedal vuelve a pasar su nivel con cierto margen, así que quedarse justo en el borde no lo vuelve a disparar.
- Los niveles se refieren a la posición del pedal, sea cual sea su rango de salida.
- Un pedal silenciado en un banco sigue funcionando como pulsador: sus botones de punta y talón siguen funcionando.

*Firmware 0.15 o posterior.*

## Zonas: un pedal por tramos

Los pulsadores de punta y talón le dan al pedal dos puntos; las zonas le dan hasta ocho. Pon su **Sends** en **Zones** (`Output` `Zones`), di cuántas, de 2 a 8, y qué botón pulsa al entrar en cada una, empezando por el talón (`Zones`, por ejemplo `1 2 3 4`). Mueve el pedal y cada zona en la que te paras pulsa su botón: uno de cuatro tiempos de delay, un intervalo de armonía, una escena, un preset, elegidos con el pie en lugar de con cuatro pulsadores.

- Las zonas son partes iguales del recorrido, tal como lo da la **Curve** del pedal: la primera empieza en el talón y la última llega a la punta.
- El pedal pulsa un botón del **banco actual**, y envía lo que envíe ese botón, igual que los pulsadores de punta y talón. Dales a los botones pulsaciones simples (un Program Change, un CC con un solo valor, una escena): un toggle se encendería y apagaría al entrar y salir.
- Una zona cuenta cuando el pedal ha entrado un poco en ella, así que un pie apoyado en un borde no pulsa de un lado a otro (si llega ahí desde más lejos, pulsa una de las dos; antes del firmware 1.68, ninguna); y cuando se lee igual dos veces, con unos 25 ms entre una y otra, así que un barrido rápido del talón a la punta pulsa la zona en la que se para, no cada una por la que pasa.
- Donde está el pedal al encender, o después de escribir una configuración, no pulsa nada: una zona se pulsa cuando el pie entra en ella.
- Una zona en **None** no pulsa nada, para dejar libre una parte del recorrido.
- Con **Send on entering a bank** (`Send_On_Bank`), al entrar en un banco se pulsa la zona en la que está el pedal, después de los comandos de entrada del banco, así que un banco de delays empieza en el tiempo que tienes bajo el pie.
- El pedal no envía nada más: ningún CC, y no se aplican sus pulsadores de punta y talón, el auto-engage, el destino de un banco ni los comandos `Exp`.

En un hilo del foro de Morningstar los músicos piden justo esto, [comandos según la posición del pedal](https://forum.morningstar.io/t/any-approach-to-send-midi-commands-based-on-expression-pedal-position-range/8567).

*Firmware 1.31 o posterior. Probado en la pedalera simulada, que ejecuta el propio firmware de la pedalera, con el pedal movido desde el ordenador.*

<details><summary>Por dentro</summary>

La posición del pedal, de 0 a 127 después de la curva, se corta en zonas iguales: zona = posición × zonas / 128. Un paso a otra zona solo cuenta cuando ni la posición 3 por debajo ni la 3 por encima siguen en la zona en la que estaba, y cuando dos lecturas seguidas coinciden. Se guarda en el registro de calibración del jack: `Output` 0x20 más el número de zonas, y los bytes 7 a 14, que un pedal usa para sus pulsadores, su rango y el auto-engage, guardan lo que pulsan las zonas 1 a 8: 0–7 para 1–D y 0xFF para ninguna. Un firmware anterior toma ese registro por el de un pedal de CC.

</details>

## Una caja de pulsadores en el jack

Un jack no necesita un pedal: una cajita de hasta tres pulsadores enchufada en su lugar le da a la pedalera tres pulsadores más, sin tocar nada por dentro. Pon el **Sends** del jack en **Switches** (`Output` `Switches`) y elige qué mantiene pulsado cada pulsador de la caja: **1**–**4**, **A**–**D**, o Bank **Down** o **Up** (`Box_1`, `Box_2`, `Box_3`).

- Un pulsador de la caja es un pulsador de la pedalera bajo otro pie: mientras lo mantienes, mantiene ese pulsador pisado, así que sus listas de pulsación corta y larga, la doble pulsación, el momentáneo al mantener y el salto de un Bank Up mantenido funcionan igual que desde la propia pedalera, en el **banco actual**. Sigue pisado mientras lo esté el de la caja: un boost, un freeze o una nota mantenidos durante toda una estrofa se mantienen (antes de 1.15 se soltaba a los 10 segundos, como una pulsación desde el ordenador).
- El jack no envía MIDI propio, y sus pulsadores de punta y talón y el auto-engage no se aplican.
- Un pulsador en **None** no hace nada.

**Cómo montar la caja.** Se cablea como un pedal de expresión, así que va en el mismo jack con el mismo cable:

- cuatro resistencias iguales, por ejemplo de 10 kΩ, en cadena entre los dos contactos a los que van los extremos del potenciómetro de un pedal;
- cada pulsador entre el tercer contacto, al que va el cursor del pedal, y una unión de la cadena: el pulsador 1 a la unión más cercana al extremo del talón, el 2 a la del medio y el 3 a la más cercana al extremo de la punta;
- y una resistencia de 100 kΩ del contacto del cursor al extremo del talón, para que sin nada pulsado el jack lea como un pedal en el talón.

Así el pulsador 1 pone el jack a un cuarto del recorrido entre talón y punta, el 2 a la mitad y el 3 a tres cuartos, y la pedalera toma el nivel más cercano. Los niveles cuentan sobre el recorrido calibrado, así que **calibra** el jack también con la caja: nada pulsado para el talón y luego el pulsador 3 mantenido para la punta. Una lectura por encima de tres cuartos, como un pedal en la punta, no pulsa nada.

Un nivel tiene que leerse igual dos veces seguidas, con unos 25 ms entre ellas, para contar, así que un contacto que rebota no pulsa nada; pasar de un pulsador a otro suelta el primero antes de pisar el segundo. Pulsar dos a la vez no está contemplado: el jack lee entonces algo intermedio.

Para probar el ajuste con un pedal de expresión, llévalo rápido a un cuarto, a la mitad o a tres cuartos de su recorrido: si lo mueves despacio, mantiene pulsado cada nivel por el que pasa.

*Firmware 1.10 o posterior. Probado con un pedal de expresión y con el pedal movido desde el ordenador; todavía no con una caja.*

<details><summary>Por dentro</summary>

El jack se lee como para un pedal, cada 24 ms más o menos con los dos jacks en uso, y la media de 16 muestras se sitúa en el recorrido calibrado, de 0 a 1024. El más cercano de 0, 256, 512 y 768 es el nivel, y una lectura por encima de 896 es el nivel 0. Un nivel mantenido es una pulsación del pulsador por la misma cola que las del pedal virtual (`sw_virtual_hold`), así que el escaneo de pulsadores lo ve como un pie; a diferencia de una pulsación desde el ordenador, no tiene el límite de 10 segundos. Se guarda en el registro de calibración del jack: `Output` 6, y los bytes 7 a 9, que un pedal usa para sus pulsadores de punta y talón, guardan lo que pulsan los de la caja: 0–7 para 1–D, 8 para Bank Down, 9 para Bank Up y 0xFF para ninguno.

</details>

## Auto-engage

Un wah que se enciende y se apaga solo, como en los equipos de Fractal y Line 6: sin tener que pisar el wah antes de usarlo.

Pon los comandos de encendido y apagado del wah en un botón toggle y elige ese botón en **Auto-engage**, en la pestaña Expression (`Auto_Button`), junto con cuánto tiempo tiene que quedarse el pedal en el talón antes de que se apague (`Auto_Off_ms`, de 10 a 2540, por defecto 500).

- Subir el pedal por encima de `Heel_Level` enciende el botón, justo antes de que se envíe el primer valor del pedal.
- Quedarse en `Heel_Level` o por debajo durante `Auto_Off_ms` lo apaga.
- El botón se pulsa como si lo pisaras, así que sus comandos, su LED y su casilla de la pantalla lo siguen.
- Lo puedes seguir pisando a mano: las dos direcciones solo actúan en el momento en que el pedal sale del talón o lleva ahí el tiempo suficiente, así que un wah que apagas a mano con el pedal arriba, o que enciendes a mano en el talón, se queda como lo dejaste.
- El botón es el mismo en todos los bancos, y no pasa nada en un banco donde no sea un toggle, así que pon el wah en el mismo botón en los bancos que lo necesiten.
- También funciona cuando un banco silencia el pedal.
- Mientras un comando `Exp` tiene el pedal en otro destino, el auto-engage no toca su botón, y tampoco mientras se ve una [página](04-banks.md#segunda-página): sus botones son de otro banco.

En la demo, el pedal 1 activa solo el botón D, el WAH del banco 8 (y TRK4 en el banco 1), y lo apaga tras 600 ms en el talón.

*Firmware 0.41 o posterior.*

<details><summary>Por dentro</summary>

Se guarda en los bytes 13 y 14 del registro de cada pedal: el botón más uno y el retardo en pasos de 10 ms, donde las herramientas antiguas escribían ceros, que significan sin auto-engage.

</details>

## Otro destino en cada banco

El mismo pedal puede ser un wah en un banco y un volumen en otro, o quedarse callado donde no hace falta.

En la pestaña **Banks** del configurador, cada banco tiene por pedal un CC y un canal, cada uno en `Default` para mantener los del propio pedal, u `Off` en el CC para silenciar el pedal en ese banco; y el valor más bajo y el más alto que envía ahí, que se dejan vacíos para mantener el rango del propio pedal.

- Una casilla vacía mantiene el ajuste del propio pedal; cada extremo del rango se toma por separado.
- Un pedal silenciado sigue funcionando como pulsador: sus botones de punta y talón siguen funcionando.
- Tras un cambio de banco, el pedal no se envía a su nuevo CC, canal o rango en la posición en la que esté parado; sigue al siguiente movimiento, salvo que [envíe al entrar en un banco](#enviar-la-posición-al-entrar-en-un-banco), o [recoja el CC](#recoger-un-cc-sin-saltos) donde se dejó.
- Un [comando `Exp`](06-commands.md#cambiar-el-destino-de-un-pedal-de-expresión) en un botón puede volver a cambiar el destino hasta el siguiente cambio de banco.
- Un `Exp` en modo `Add` hace que un pedal envíe [varios CC a la vez](06-commands.md#un-pedal-a-varios-cc), cada uno con su rango y su sentido.

En la demo, el banco 2 convierte el pedal 1 en una rueda de modulación entre 20 y 100, y el banco 7 lo silencia y hace del pedal 2 un volumen por el canal 2 que nunca baja de 40, CC 7 y 39.

*Firmware 0.28 o posterior; el rango por banco necesita la 0.33.*

<details><summary>Por dentro</summary>

Las configuraciones escritas antes de la 0.28 no tienen nada guardado aquí y se comportan como si todas las casillas estuvieran vacías, y las escritas antes de la 0.33 no tienen rango aquí. El CC y el canal son cuatro bytes por banco después del setlist; la flash borrada (`0xFF`) mantiene los del propio pedal y `0x80` lo silencia. El rango es una tabla propia a continuación, de cuatro bytes por banco, así que su formato no cambia.

</details>

## Enviar la posición al entrar en un banco

Cambias de preset en el ampli y su volumen salta a lo que guardaba el preset, mientras tu pedal de volumen está en otra posición; los dos no vuelven a coincidir hasta que mueves el pedal. Marcando **Send on entering a bank** para un pedal en la pestaña Expression (`Send_On_Bank` `Y`), el pedal envía dónde está en cuanto se entra en un banco, como en las controladoras de Morningstar y Fractal, así que el preset nuevo toma el volumen de tu pie.

- Sale después de los [comandos de entrada](04-banks.md#comandos-al-entrar-y-al-salir-de-un-banco) del banco, así que un Program Change enviado ahí llega antes al aparato.
- Va a lo que el pedal envíe en el banco nuevo: su propio CC, el del banco, el de un `Exp` de la lista de entrada, y los CC que le dé un `Exp` en modo `Add`. En `Speed`, los LFO y las secuencias toman su velocidad al momento.
- Se envía aunque el banco nuevo tenga el mismo destino que el anterior.
- No sale nada en un banco que silencia el pedal, y pasar de página no envía nada, porque una página se queda con los pedales de su banco.
- Déjalo apagado en un jack sin pedal: el jack vacío se lee como el talón, y su valor de talón saldría en cada cambio de banco.
- Sin él, como siempre, el pedal sigue a su siguiente movimiento.

En la pedalera los ajustes son `EXP1SEND` y `EXP2SEND` en el [editor](10-editing-on-the-pedal.md). La demo los deja apagados, porque sus jacks pueden estar vacíos.

*Firmware 0.87 o posterior.*

<details><summary>Por dentro</summary>

Como los bytes globales y los registros de los pedales están todos ocupados, se guarda en los bits 2 y 3 del byte global 35, junto a `LED_Feedback` y `Link_Toggles`, para los pedales 1 y 2. El firmware anterior deja esos bits en paz y espera a que se mueva el pedal.

</details>

## Recoger un CC sin saltos

Tu pedal es el wah en una canción y el volumen en la siguiente. Dejaste el volumen a un tercio, llevaste el wah a la punta y ahora el volumen vuelve al pedal: al primer toque lo manda de un tercio a la punta de golpe. **Takes a CC over** en la pestaña Expression del navegador, **A CC left at another value: the pedal** en el configurador de escritorio (`Takeover`), dice qué hace el pedal cuando el CC que envía tiene un valor distinto de donde está el pie:

- **Jump**, como siempre: el pedal envía dónde está el pie desde su siguiente movimiento.
- **CatchUp**: no envía nada hasta que el pie llega al valor en que se dejó el CC, o lo pasa, y a partir de ahí sigue al pie. No salta nada, pero el pedal no hace nada hasta llegar.
- **Scaled**: sigue desde el valor en que se dejó el CC hacia el extremo al que va el pie, repartiendo el recorrido que queda, y vuelve a ser el del pie en ese extremo. Responde al momento, algo más o algo menos de lo que se movió el pie.

Cuenta cualquier cosa que haya dejado el CC en otro valor: un banco o una página que le dé al pedal otro CC, un [comando `Exp`](06-commands.md#cambiar-el-destino-de-un-pedal-de-expresión), o un botón que envíe el mismo CC, como un mute que manda el CC 7 a 0.

- El valor de un CC es el último que le envió la propia pedalera, en ese canal, desde que se encendió. Un CC que la pedalera aún no ha enviado no tiene ninguno, y el pedal salta al pie.
- Lo que llega por USB no cuenta: un ordenador que devolviera tarde lo que envía la pedalera dejaría un valor viejo, y un pedal que esperase a un valor que ya quedó atrás esperaría para siempre.
- Solo CC de 7 y de 14 bits; Pitch Bend, Speed y el scroll siempre saltan. Los CC que le da al pedal un `Exp` en modo `Add` lo siguen como siempre.
- [Enviar la posición al entrar en un banco](#enviar-la-posición-al-entrar-en-un-banco) manda: la posición sale al entrar en el banco.

En la demo el pedal 1 recoge (CatchUp) y el pedal 2 escala (Scaled): VOL en el banco 8 pasa el pedal 1 del wah al CC 7 y lo devuelve, y KNOB lleva el pedal 2 a los CC 7 y 39 en el canal 2.

*Firmware 1.18 o posterior.*

<details><summary>Por dentro</summary>

Se guarda en el byte 4 de la cabecera de la segunda área de extensión, dos bits por pedal, el pedal 1 en los bajos: 0 Jump, 1 CatchUp, 2 Scaled, y 3, flash borrada, Jump. Las herramientas escriben el área para él aunque nada más la necesite. El firmware anterior no lee ese byte y salta. Los valores enviados se guardan en RAM, un byte por CC y canal, y se pierden al apagar la pedalera.

</details>

## Su valor en la pantalla

Al ajustar un volumen o un wah con el pie oyes el resultado pero no el número, y no distingues un pedal muerto o mal calibrado de uno que simplemente está en el talón. **Shows it moving** en la pestaña Expression del navegador, **While it moves, the display shows the value** en el configurador de escritorio (`Display`), pone en la pantalla lo que envía el pedal mientras se mueve, en lugar de la línea de información del banco:

- **Off**, como siempre: no se muestra nada.
- **Number**: `EXP1 64`, el valor que se acaba de enviar.
- **Bar**: el número del pedal y una barra que se llena del talón a la punta.
- **Bar+Label** muestra la etiqueta de cuatro caracteres (`Label`) del botón junto a la barra al mover el pedal después de que un comando `Exp` haya seleccionado su destino. Al cambiar de página se conservan el destino y su etiqueta. Con el destino predeterminado o un botón sin etiqueta se muestra `EXP1` o `EXP2`. Firmware 1.46; un firmware anterior no muestra nada.

Se va 1,5 segundos después de que el pedal se pare, como la lectura del tempo, y vuelve la línea de información del banco. Pueden mostrarse los dos pedales; la línea es del último que se movió.

- Muestra el valor enviado, de 0 a 127, después de la curva, el rango de salida y la inversión: el número que recibe el aparato. Un CC de 14 bits o el Pitch Bend muestran sus 7 bits altos.
- Al entrar en un banco con [Enviar la posición al entrar en un banco](#enviar-la-posición-al-entrar-en-un-banco) la posición se envía sin mostrarse, y lo mismo un pedal en Wheel o Arrows, o en un banco que lo silencia. Speed muestra el valor que fija la velocidad.
- Mientras el pedal [recoge un CC](#recoger-un-cc-sin-saltos) no se envía nada, y no se muestra nada.
- Viene apagado, así que no tapa un valor `$`, el lugar en el setlist ni el rig de un Kemper en la línea de información si no lo pides.

En la demo el pedal 1 muestra una barra y el pedal 2 un número.

*Firmware 1.29 o posterior.*

<details><summary>Por dentro</summary>

Se guarda en el byte 5 de la cabecera de la segunda área de extensión, dos bits por pedal, el pedal 1 en los bajos: 0 Off, 1 Number, 2 Bar y 3 Bar+Label. Un byte borrado (`0xFF`) desactiva ambas lecturas. Las herramientas escriben el área para él aunque nada más la necesite. El firmware anterior no lee ese byte y no muestra nada. El valor se dibuja desde el bucle principal en cuanto ha salido la pantalla anterior, así que un barrido rápido muestra su último valor y nunca espera a la pantalla.

</details>

## En el CSV

### Expression_Settings

Opcional; dos filas, `Pedal` 1 y 2.

| Columna | Valores | Significado |
|---|---|---|
| `Min_ADC`, `Max_ADC` | 0–4095 | Lecturas calibradas de talón y punta, la primera al menos 100 por debajo de la segunda. Con un pedal que lee más alto en el talón, primero la más baja, y `Invert` activado. Por defecto 80 y 3900. |
| `Middle_Points` | Tres lecturas, 0–4095 | Lo que lee el pedal a un cuarto, a la mitad y a tres cuartos del recorrido, separadas por espacios: `2900 3670 3820`. Todas distintas, y entre `Min_ADC` y `Max_ADC`. Vacío si no hay. Mira [Un pedal que no sube por igual](#un-pedal-que-no-sube-por-igual). Firmware 1.41. |
| `Curve` | Linear / Log / Exp | Log va rápida al principio del recorrido y Exp va lenta al principio. |
| `Invert` | Y / N | Intercambia talón y punta. |
| `Channel` | Global o 1–16 | Global usa `MIDI_Channel`. |
| `Toe_Button` | None o 1–4, A–D | Botón que se pulsa cuando el pedal llega a la punta. |
| `Toe_Level` | 1–127 | Valor que tiene que alcanzar el pedal para eso. Por defecto 120. |
| `Heel_Button` | None o 1–4, A–D | Botón que se pulsa cuando el pedal vuelve al talón. |
| `Heel_Level` | 0–127 | Valor al que tiene que bajar para eso. Por defecto 7. |
| `Out_Min`, `Out_Max` | 0–127 | Valores que se envían en el talón y en la punta. Por defecto 0 y 127. Con `Output` Tempo, el [tempo](#el-tempo-bajo-el-pie) en cada uno, 30–284 BPM. |
| `Auto_Button` | None o 1–4, A–D | Botón que se enciende cuando el pedal sale del talón y se apaga tras quedarse ahí (auto-engage). |
| `Auto_Off_ms` | 10–2540 | Cuánto tiempo tiene que quedarse el pedal en el talón antes de que se apague ese botón. Por defecto 500. |
| `Output` | CC, PitchBend, CC14, Speed, Tempo, Wheel, Arrows, Switches, Zones o SysEx 0–15 | Qué envía el pedal: su CC con 7 bits, Pitch Bend, una pareja de CC de 14 bits, [un mensaje SysEx guardado](#un-parámetro-por-sysex) con su valor dentro, nada más que la [velocidad de los LFO y las secuencias](#velocidad-de-los-lfo-y-las-secuencias) o [el tempo](#el-tempo-bajo-el-pie) (firmware 1.60), o [scroll en el ordenador](#hacer-scroll-en-el-ordenador); Switches para una [caja de pulsadores](#una-caja-de-pulsadores-en-el-jack) en el jack; Zones para [pulsar un botón en cada zona](#zonas-un-pedal-por-tramos). Por defecto CC. |
| `Send_On_Bank` | Y / N | Enviar la posición del pedal al entrar en un banco, después de sus comandos de entrada. Por defecto N. Firmware 0.87. |
| `Takeover` | Jump, CatchUp o Scaled | Qué hace el pedal con un CC que se dejó en un valor distinto del del pie: saltar al pie, esperar a que el pie llegue a él, o seguir desde él. Por defecto Jump. Firmware 1.18. |
| `Display` | Off, Number, Bar o Bar+Label | Lectura del pedal. Bar+Label añade a la barra la etiqueta del botón que asignó el destino. Por defecto Off. |
| `Box_1`, `Box_2`, `Box_3` | None, 1–4, A–D, Down o Up | Con `Output` Switches, el pulsador que mantiene pisado cada pulsador de la caja. Por defecto None. Firmware 1.10. |
| `Zones` | De 2 a 8 entre None, 1–4, A–D | Con `Output` Zones, el botón que pulsa la entrada en cada zona, empezando por el talón, separados por espacios: `1 2 None 4`. Firmware 1.31. |

### BankExpression_Settings

Opcional; una fila por `Bank_Number` (0–31); pueden faltar filas o venir en cualquier orden.

| Columna | Valores | Significado |
|---|---|---|
| `Exp1_CC`, `Exp2_CC` | vacío, 0–127, Off, Speed, Tempo, Wheel o Arrows | El CC que envía el pedal mientras este banco está seleccionado. Vacío mantiene `Exp1_CC` / `Exp2_CC` de `Global_Settings`; Off silencia el pedal en este banco; Speed hace que marque la [velocidad de los LFO y las secuencias](#velocidad-de-los-lfo-y-las-secuencias), guardado como 0x82 (firmware 0.70); Wheel y Arrows hacen que haga [scroll en el ordenador](#hacer-scroll-en-el-ordenador), 0x84 y 0x85 (firmware 0.95); Tempo hace que marque [el tempo](#el-tempo-bajo-el-pie), 0x87 (firmware 1.60), con Min y Max en BPM. |
| `Exp1_Channel`, `Exp2_Channel` | vacío o 1–16 | Canal de ese pedal en este banco. Vacío mantiene el `Channel` del pedal de `Expression_Settings`. |
| `Exp1_Min`, `Exp1_Max`, `Exp2_Min`, `Exp2_Max` | vacío o 0–127 | Valores que envía el pedal en el talón y en la punta en este banco. Vacío mantiene su `Out_Min` / `Out_Max` de `Expression_Settings`; cada extremo se toma por separado. Firmware 0.33 o posterior. Donde el pedal está en [Tempo](#el-tempo-bajo-el-pie) en este banco, BPM, 30–284. |

---

[← Tempo, reloj, LFO y secuenciador](07-tempo.md) · [Índice](README.md) · [La pantalla →](09-the-display.md)
