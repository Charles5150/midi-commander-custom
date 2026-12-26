# Botones

[English](../en/05-buttons.md) · **Español**

Cada botón tiene tres listas de comandos (pulsación corta, larga y doble), una etiqueta en la pantalla, una luz y unas cuantas opciones que cambian cómo se comporta.

![Cuándo salen las listas de pulsación corta, larga, doble y de combinación](../images/press-types-es.svg)

En el configurador todo esto está en la pestaña **Buttons**: eliges un banco y luego uno de los ocho botones, colocados como en la pedalera. El editor se lee de arriba abajo en tres partes: **When pressed** (al pisar), la lista de pulsación corta, o con **Twice** la de pulsación doble; **When held** (al mantener), la de pulsación larga; y **Light and label** (luz y etiqueta), las etiquetas, el LED, el grupo y las opciones que cambian cómo se ve el botón. Cada lista tiene diez casillas de comando y, encima, una frase que dice qué hace.

## Pulsación corta, larga y doble

Un botón puede hacer tres cosas distintas: una con un toque, otra si lo mantienes y una tercera con dos toques rápidos. Un delay con un toque, el afinador manteniendo y el looper con doble toque, todo bajo el mismo pie.

- **Pulsación corta.** La lista que tienen todos los botones. Un botón que no tiene nada más que esperar la envía en el instante en que el pulsador baja.
- **Pulsación larga.** Una segunda lista de hasta diez comandos, que sale cuando mantienes el botón más allá de **Long press after** (`Long_Press_ms`, 500 ms si no lo cambias, de 100 a 2500) en la pestaña Global. Sale en ese momento, con el pie todavía encima. Un botón que tiene comandos de pulsación larga envía su pulsación corta al soltarlo, siempre que lo sueltes antes de que se cumpla el tiempo.
- **Pulsación doble.** Una tercera lista, que sale con dos pulsaciones dentro de **Double press within** (`Double_Press_ms`, 300 ms si no lo cambias, de 100 a 1000). Sale en cuanto baja la segunda pulsación.

Solo cambian de comportamiento los botones que tienen comandos de pulsación doble en el banco actual: un toque simple en ellos espera esa ventana antes de enviar su pulsación corta, y mantenerlos sigue dando la pulsación larga, o la corta si no hay larga. Los botones sin comandos de pulsación larga ni doble responden al instante, exactamente como siempre.

Una pulsación que aún espera a saber qué es pertenece al banco en que se hizo. Si el banco cambia mientras tanto, con Bank Up o Down, un botón que va a otro banco o un mensaje del ordenador, sale antes allí como pulsación corta: un toque, y luego Bank Up dentro de la ventana, envía los comandos del toque y cambia de banco, y una pulsación del mismo botón después del cambio ya es del banco nuevo. Un botón que esté pisado en ese momento envía entonces su pulsación corta, y al soltarlo, su suelta, como si se hubiera soltado antes del tiempo de la larga (desde el firmware 1.11; antes, el toque se perdía o salía como el botón del banco nuevo).

Los comandos de pulsación larga y doble tienen cada uno su propio estado de toggle, aparte del de la pulsación corta. Con `Remember_State` los tres vuelven tras apagar y encender, y también lo que tenía en marcha una lista encendida: un LFO, una secuencia, el destino de un pedal de expresión (el toggle de la pulsación doble desde el firmware 0.82; antes volvía apagado, y el LFO, la secuencia o el destino de pedal de una lista de pulsación larga no arrancaban de nuevo). Copy / Paste bank en el configurador copia las tres listas.

*Pulsación doble: firmware 0.26 o posterior.*

<details><summary>Por dentro</summary>

`CSV_to_Flash.py` deja fuera los comandos de pulsación doble, con un aviso, cuando la pedalera lleva un firmware anterior a 0.26.

</details>

## Pulsación al instante

Un botón con lista de pulsación larga o doble envía tarde su pulsación corta: al soltarlo, o cuando ha pasado la ventana de la doble. Para empezar a grabar un looper a tiempo, ese retraso se nota. Marca **Press at once** (`Instant_Press` `Y`) y el botón envía su pulsación corta en cuanto baja, como un botón que no tiene nada más que esperar:

- **Si lo mantienes**, más allá de **Long press after**, sale también su lista de pulsación larga. Al soltarlo se envían las sueltas de las dos listas, primero la de la larga.
- **Dos toques** a tiempo envían su lista de pulsación doble con el segundo, que entonces no es pulsación corta. La pulsación corta del primer toque ya salió, así que un toggle suyo ya está encendido: pon en la doble comandos que tengan sentido después, como el stop de un looper tras su grabación.
- **Un toque** es una pulsación corta, como siempre, solo que antes.

Un pulsador que forma parte de una [combinación](#dos-pulsadores-a-la-vez) en el banco actual sigue esperando `Combo_ms` a su pareja, y envía su pulsación corta si no llega. En el banco LOOP de la demo, REC lo tiene marcado: graba al instante, y un doble toque para.

*Firmware 1.17 o posterior. Un firmware anterior no hace caso de la casilla.*

## Dos pulsadores a la vez

Pisar dos pulsadores a la vez, el 3 y el 4 con un solo pie por ejemplo, ejecuta una lista propia en lugar de lo que hace cada uno por separado, como hacen las controladoras de Boss y Morningstar para llegar al afinador o al looper.

Se configura en la pestaña **Combos** del configurador, una fila por combinación y hasta doce: los dos pulsadores, el banco en el que cuenta (o todos) y la lista que ejecuta. Cuánto espera un pulsador al otro es **Two switches together within** (`Combo_ms`) en la pestaña Global.

- **Qué ejecuta.** Una combinación no tiene comandos propios: ejecuta una lista guardada en un botón, la pulsación corta, larga o doble de cualquier botón, nombrada igual que la nombra un [`Macro`](06-commands.md#macros). Guarda esas listas en un botón de un banco que tengas libre, el banco global por ejemplo, donde además puedes probarlas pisando ese botón.
- **En qué banco.** Una combinación cuenta en un banco o en todos. Una combinación del banco que se ve gana a una de todos los bancos para la misma pareja; así es como un banco le da otro trabajo a una pareja.
- **Tiempos.** Un pulsador que forma parte de una combinación en el banco actual no dispara al momento: espera `Combo_ms`, 80 ms si no lo cambias, a que llegue el otro, cosa que un pie sobre dos pulsadores consigue sin problema. Si el otro llega a tiempo, la pareja ejecuta la combinación y ninguno de los dos envía lo suyo. Si no llega, la pulsación sigue como habría seguido, hacia una corta, larga o doble, contando ya la espera, y un toque que sueltas dentro de la ventana sigue siendo un toque.
- **Todo lo demás responde al instante.** Los pulsadores que no están en ninguna combinación, y todos los de un banco que no tenga ninguna, responden al momento, como siempre.
- **Al soltar.** La lista se ejecuta al pisar, con un estado de toggle propio de la combinación, y lo que va al soltar (los «off» momentáneos) sale cuando se levanta el primero de los dos pulsadores. Se pueden mantener dos combinaciones a la vez, cada una con lo suyo al soltar (antes del firmware 1.68, lo de la primera se perdía). `Wait`, `If`, `Macro` y los demás funcionan ahí como en cualquier otro sitio.
- Dos pulsaciones del mismo pulsador siguen siendo una pulsación doble, no una combinación, y los dos pulsadores de banco conservan su propio gesto, el [editor de la pedalera](10-editing-on-the-pedal.md).

En la demo, 3+4 activa y desactiva un afinador en todos los bancos y borra el looper en la canción 1, B+C [bloquea los pulsadores](#bloquear-los-pulsadores), 3+C enciende y apaga la [vista de directo](09-the-display.md#vista-de-directo), y A+B pasa al [siguiente setlist](04-banks.md#varios-setlists).

*Firmware 0.59 o posterior.*

<details><summary>Por dentro</summary>

Una combinación ocupa cuatro bytes en lugar de diez comandos: no quedaba sitio para una lista propia. El firmware lee la tabla de los últimos 48 bytes de la ranura de configuración; un firmware anterior la ignora y los dos pulsadores hacen lo que hacen por separado.

</details>

### Bloquear los pulsadores

Pasar por encima de la pedalera entre canciones, recoger, o que alguien se apoye en ella: un comando `Bank` con la acción `Lock` bloquea todos los pulsadores, para que nada de eso envíe nada. Ponlo en la lista de una combinación y la misma pareja desbloquea:

1. En un botón libre, uno del banco global por ejemplo, añade un comando `Bank` y elige **Lock**.
2. En la pestaña **Combos**, añade una pareja, B+C por ejemplo, en todos los bancos, que ejecute la pulsación corta de ese botón.

Pisada a la vez, la pareja bloquea la pedalera: `LOCKED` aparece un momento y luego se queda en la línea de info en lugar de la del banco. Pisada a la vez otra vez, desbloquea, y `UNLOCKED` aparece un momento.

- **Mientras está bloqueada** ningún pulsador hace nada: ni comandos, ni luces, ni cambio de banco, incluidos Bank Up y Down y su [gesto del editor](10-editing-on-the-pedal.md). Una pisada muestra `LOCKED` un momento, para que no parezca que la pedalera está rota.
- **Lo que sigue respondiendo** es una combinación, o un botón, cuya lista lleva un `Lock`. Un botón con un `Lock` en cualquiera de sus listas responde entero: deja el comando en una pareja, o en una pulsación larga, que un pie despistado rara vez hace.
- **Las pulsaciones de otros sitios cuentan como pulsaciones.** Las pulsaciones remotas por MIDI (`Remote_Mode`), las de la [página](14-in-the-browser.md) y una caja de pulsadores en una toma de expresión se bloquean igual que los propios pulsadores. Lo que no es una pulsación sigue pasando: un cambio de banco o una entrada del [mapa MIDI](11-devices.md) desde el ordenador, y los pedales de expresión.
- **No se guarda.** Al apagar y encender, o al cambiar a otra configuración, empieza desbloqueada, así que una ranura sin `Lock` nunca te deja atascado.

La demo bloquea y desbloquea con B+C, en todos los bancos.

*Firmware 1.21 o posterior.*

<details><summary>Por dentro</summary>

Se guarda como nibble bajo 9 del comando `Bank`, sin valor. Un firmware anterior a la 1.21 lo toma como `GoTo` al banco 0, así que actualiza el firmware antes de usarlo.

</details>

## Toggles, y cuándo se envía el «off»

La mayoría de los comandos tienen un «on» y un «off»: el `OnValue` y el `OffValue` de un CC, el note on y el note off de una nota. Que un botón sea momentáneo, temporizado o un toggle decide cuándo sale el «off»:

| `Toggle` | `Duration` | Qué pasa |
|---|---|---|
| N | 0 | «On» al pisar y «off» al soltar: momentáneo. |
| N | más de 0 | «On» al pisar y «off» automático pasado ese tiempo, aunque sigas pisando. Solo notas, pitch bend y teclas; un CC ignora la duración. |
| Y | | La primera pulsación envía «on», la siguiente «off», y así sucesivamente. |

El estado del toggle se guarda por botón y por banco, y es el que manda en el LED y en la casilla de la pantalla.

## Luz y etiqueta

Cada botón tiene una etiqueta de hasta 4 caracteres en la pantalla, en una rejilla colocada como la pedalera; un botón sin etiqueta muestra su identificador. Las casillas de los toggles se dibujan invertidas mientras están encendidos.

Su LED sigue uno de tres modos, el **LED light mode** del configurador:

- **Normal**: encendido mientras el botón está activo, apagado el resto del tiempo.
- **Reverse**: encendido en reposo, apagado mientras está activo.
- **AlwaysOn**: encendido en reposo, parpadeando mientras está activo.

«Activo» quiere decir pisado físicamente en un botón momentáneo, o encendido si alguno de los comandos del botón es un toggle. Un LED encendido usa **Brightness** (`LED_Brightness`) del grupo LEDs de la pestaña Global, y uno encendido en reposo usa **Brightness at rest** (`LED_Rest_Brightness`), para que un botón activo se distinga de uno en reposo. Los LEDs se atenúan por PWM por software a 500 Hz, así que no se nota ningún parpadeo.

**Flash at the tempo** (`Tempo_Flash`) hace que el LED de cualquier botón parpadee con el pulso; mira [LED del tap](07-tempo.md#led-del-tap).

## Una etiqueta para cuando está encendido

La casilla invertida de un toggle dice que está encendido, no lo que eso significa. Dale al botón una segunda etiqueta, **Label when on** en los configuradores (`On_Label` en el CSV), de hasta 4 caracteres, y su casilla la muestra mientras el toggle está encendido y su propia etiqueta mientras está apagado: `DLY` apagado y `DLY!` encendido, o `CLN` y `DIST` para cambiar de canal, `PLAY` y `STOP` para un looper. Cambia por donde cambie el toggle: con el pie, desde el ordenador con `LED_Feedback`, desde un [toggle enlazado](#toggles-enlazados) o una [escena](#escenas); y puede llevar [valores en vivo](09-the-display.md#valores-en-vivo), como la etiqueta. Una etiqueta [enviada desde el ordenador](09-the-display.md#etiquetas-de-los-botones) sigue yendo por delante de las dos. El banco del looper del demo (LOOP) tiene una: REC muestra `*REC` mientras graba.

*Firmware 1.37 o posterior. Las etiquetas van en la segunda zona de extensión, después de los setlists; un firmware anterior muestra la etiqueta propia del botón.*

## Etiquetas para un Shift

Bank Up o Bank Down pueden hacer de [Shift](06-commands.md#valores-y-condiciones): mientras lo mantienes, los botones envían otra cosa. Con **Label source** (`On_Label_Source`, el origen de la etiqueta) la pantalla dice cuál: elige cuándo se ve la segunda etiqueta del botón, **Label when on**.

- **Toggle state**: mientras el toggle del botón está encendido, como arriba. Es lo que hay por defecto.
- **Bank Down held** o **Bank Up held**: desde que pisas ese pulsador hasta que lo sueltas, sin esperar a la pulsación larga. El toggle ya no la muestra.

Por ejemplo, con un botón que por sí solo envía una cosa y con Bank Up pisado arranca el looper: **Label** `DLY`, **Label when on** `LOOP`, **Label source** `Bank Up held`. Cada botón de cada página tiene su origen, y un [botón global](#botones-globales) trae el suyo con sus etiquetas. Un botón con la segunda etiqueta vacía conserva la suya.

Solo cambia el texto: lo que se envía lo eligen los comandos `If`, y los LEDs siguen igual. Pon **Long press jumps** a 0 para que mantener el pulsador no cambie de banco. Mientras mantienes un botón con [Reveal](#etiquetas-de-la-pulsación-larga), se ven las etiquetas de la pulsación larga.

*Firmware 1.62 o posterior, del fork de Owen Moore (owmo-dev), donde es la 1.45.4. Un firmware anterior muestra la segunda etiqueta con el toggle, y un configurador anterior pierde los orígenes al leer una ranura y volver a escribirla. Una pedalera que venga de ese fork necesita que se le escriba otra vez la configuración desde su CSV: aquí los orígenes se guardan en otro sitio.*

## Etiquetas de la pulsación larga

Con tres listas en un botón, lo que hace al mantenerlo es lo primero que se olvida en directo. Dale a cada pulsación larga su propia etiqueta, de hasta 4 caracteres, y a un botón un comando `Bank` con **Action** `Reveal`: mientras mantienes ese botón, cada botón muestra la etiqueta de su pulsación larga en lugar de la suya, un guion si no tiene, y al soltarlo el banco queda como antes. Mientras tanto los demás botones siguen funcionando.

En los configuradores la etiqueta es **While held**, en **Light and label** del editor de cada botón. En el CSV es la columna `Long_Label` de `LongPress_Settings`. `Reveal` encaja bien en la pulsación larga de un botón, que deja libre su pulsación corta, como en el banco 5 del demo (MEDI), donde mantener MUTE enseña qué hacen los demás al mantenerlos: el transporte MMC y los comandos de canción.

*Firmware 0.91 o posterior. Las etiquetas van en la segunda área de extensión, junto al [mapa MIDI](11-devices.md#traducir-lo-que-llega); los firmwares anteriores no las tocan.*

## Enclavar o momentáneo

Un toggle que se enclava con un toque y funciona como momentáneo si lo mantienes, como el boost de un pedal de Boss o Morningstar: un toque y queda encendido toda la canción, o lo mantienes para un solo y se apaga al soltar.

Marca **Momentary when held** (`Momentary_Hold` `Y`) en un botón con un comando toggle en su lista de pulsación corta.

- Cambia de estado en cuanto lo pisas, como siempre.
- Si lo mantienes más allá de `Long_Press_ms` (500 ms si no lo cambias), al soltarlo se pulsa a sí mismo una vez más, así que vuelve a donde estaba: encendido solo mientras lo pisas si estaba apagado, apagado solo mientras lo pisas si estaba encendido.
- Un toque más corto que eso lo enclava como siempre.
- Mantenerlo es cosa de la lista de pulsación larga cuando el botón tiene una, así que la opción no hace nada en un botón así, ni en un botón de ciclo.
- En un grupo exclusivo, mantener un botón apaga los demás y se quedan apagados.

La usa el botón 4 del banco 11 de la demo, BOST.

*Firmware 0.39 o posterior; un firmware anterior ignora la opción y el botón simplemente alterna.*

<details><summary>Por dentro</summary>

La opción es el bit 7 del byte de modo de LED del botón, que las configuraciones siempre han dejado a cero, así que el formato no cambia.

</details>

## Off solo tras mantener

Un botón de CC normal envía su valor On al pisar y su valor Off al soltar. Para un aparato que ya se engancha solo, o un looper que solo quiere el On, un toque debería enviar el On y nada más, mientras que una pulsación mantenida un momento sigue avisando de cuándo acaba.

Marca **Send Off only after a hold** (`Off_After_Hold` `Y`) en ese botón. Actúa sobre los comandos CC de su lista de pulsación corta que no son toggle: con On 127 y Off 0, un toque envía 127 una sola vez, y una pulsación mantenida al menos `Long_Press_ms` envía 127 al pisar y 0 al soltar. Llegar al umbral no envía nada por sí solo. Un CC sin valor Off no lo envía nunca, mantenido o no. Las listas de pulsación larga y doble conservan sus tiempos habituales.

Con **Momentary when held** en el mismo botón, una pulsación mantenida que devuelve el toggle a como estaba no vuelve a enviar el On de los CC normales.

*Firmware 1.46 o posterior; un firmware anterior ignora la opción y envía el Off cada vez que se suelta. Aportado por owmo-dev.*

<details><summary>Por dentro</summary>

La opción es el bit 7 del cuarto carácter de la etiqueta, igual que `Reset_On_Bank`, `Instant_Press` y `Reload_When_Lit` usan los tres primeros.

</details>

## Reiniciar al cambiar de banco

Cada banco guarda sus botones como los dejaste: pasas a la siguiente canción, vuelves, y lo que estaba encendido sigue encendido. Eso le va bien a una puerta de ruido, pero no a un boost que solo querías para un solo.

Marca **Reset on bank change** (`Reset_On_Bank` `Y`) en los botones que deban volver a empezar apagados cada vez que sales de su banco.

- Al salir del banco, sea como sea, el botón vuelve a apagado. También sus toggles de pulsación larga y doble, y un botón de ciclo vuelve a antes de su primer estado, así que su siguiente pulsación envía el estado 1.
- Al apagarse no se envía nada: el banco al que vas prepara tu equipo con sus propios comandos. Si el botón también tiene que apagar algo al salir, ponlo en los [comandos al salir](04-banks.md#comandos-al-salir-de-un-banco) del banco.
- Los botones sin la casilla conservan su estado, como siempre.
- Una segunda página no es un cambio de banco: ir a la página y volver no reinicia nada.
- Un botón global con la marca vuelve a apagado en cada cambio de banco, porque es de todos los bancos.
- Apagar y encender la pedalera tampoco es un cambio de banco: con `Remember_State` vuelve como estaba.

La usa el botón 4 del banco 11 de la demo, BOST, mientras TGLS, a su lado, conserva su estado.

*Firmware 0.68 o posterior; un firmware anterior ignora la opción y el botón conserva su estado.*

<details><summary>Por dentro</summary>

Al byte de modo de LED no le queda ningún bit libre, y a la configuración no le sobra ningún byte, así que la opción es el bit 7 del primer carácter de la etiqueta del botón. Las etiquetas son ASCII, así que las configuraciones siempre han dejado ese bit a cero, y el formato no cambia. La pantalla, el editor de la pedalera y el estado que informa la pedalera lo dejan fuera de la etiqueta.

</details>

## Grupos exclusivos

Como los botones de canal de un ampli, o elegir entre dos delays: encender un botón del grupo apaga los demás.

Elige el **exclusive group** (`Group`, del 1 al 4) junto al modo del LED. Los botones de un banco en el mismo grupo quedan atados:

- Encender uno apaga cualquier otro del grupo que esté encendido, como si lo pisaras, así que salen sus comandos de «off» y su LED y su casilla de la pantalla lo siguen.
- Se apagan antes de que el botón pisado envíe nada, así que cuando todo el grupo controla un mismo parámetro, un CC de canal del ampli por ejemplo, el aparato acaba donde dice el botón pisado.
- Pisar el botón encendido lo apaga como cualquier toggle y deja el grupo entero apagado, salvo que tenga **Reload when lit** (mira [Recargar al pisarlo encendido](#recargar-al-pisarlo-encendido)).
- Solo participan los botones con un comando toggle, y solo su pulsación corta.
- Un botón al que apaga su grupo no puede cambiar de banco: los comandos `Bank` de su lista se saltan, así que el botón pisado siempre envía desde el banco en que lo pisaste.
- Los grupos son por banco: el grupo 1 de un banco no tiene nada que ver con el grupo 1 de otro.
- Una escena puede encender dos botones de un grupo, y gana el último.

La demo agrupa los cuatro botones de pista del banco del looper, cada uno con **Reload when lit**. Copy / Paste bank copia los grupos.

*Firmware 0.32 o posterior.*

<details><summary>Por dentro</summary>

El grupo vive en los bits altos del byte de modo de LED del botón, que las configuraciones siempre han dejado a cero, así que el formato no cambia. Un firmware anterior a 0.32 lee un botón con grupo como modo de LED `Normal`.

</details>

## Recargar al pisarlo encendido

Tocas un mando del ampli en mitad de una canción y quieres volver al preset tal como lo guardaste. Pisar su botón encendido lo apagaba, o no enviaba nada, así que tenías que ir a otro preset y volver. Marca **Reload when lit** (`Reload_When_Lit` `Y`) y pisar el botón mientras está encendido vuelve a enviar su lista y lo deja encendido:

- Salen sus comandos de «on» como en la primera pulsación: un CC su valor de «on», un PC su programa.
- Sus PC salen aunque **Don't resend the same PC** (`Skip_Same_PC`) esté activado, como si cada uno tuviera **Force**: se trata de recargar el preset (mira [No recargar el preset en el que estás](06-commands.md#no-recargar-el-preset-en-el-que-estás)).
- Sigue encendido: su LED, su casilla de la pantalla y su grupo no cambian.
- Solo recarga una pulsación con el pie, o desde la pestaña **Virtual Pedal** del configurador o la **Live pedal** del configurador web. Una escena, su grupo exclusivo, soltar un botón momentáneo al mantenerlo y los botones automáticos del pedal de expresión lo siguen apagando.
- Solo participan los botones con un comando toggle, porque solo ellos están encendidos o no, y no los botones de ciclo, que pasan a su siguiente estado.

Un botón de preset que se enciende es un toggle: un PC, y un CC con **Toggle** y el **Off** vacío, para que no salga nada al apagarlo. Pon los botones de preset de un banco en un grupo exclusivo y dale a cada uno **Reload when lit**: pisar otro cambia a ese preset, pisar el encendido lo recarga.

*Firmware 1.28 o posterior.*

<details><summary>Por dentro</summary>

Se guarda en el bit 7 del tercer carácter de la etiqueta, libre porque las etiquetas son ASCII, como **Reset on bank change** en el del primero y **Press at once** en el del segundo, así que la configuración no ocupa más. Un firmware anterior a 1.28 lo ignora, y el editor de la pedalera lo conserva cuando cambia la etiqueta.

</details>

## Escenas

Una pulsación pone los toggles del banco en la combinación que elijas, delay encendido y chorus apagado por ejemplo.

Una escena es un comando, `CommandType` `Scene`, que el configurador muestra como ocho desplegables, uno por botón. En el CSV, `OnValue` lleva ocho caracteres, uno por botón en el orden `1234ABCD`: `+` para encenderlo, `-` para apagarlo y `.` o cualquier otra cosa para dejarlo como está. Así, `+-+..-..` enciende el 1 y el 3 y apaga el 2 y el B.

- Cada botón afectado que no esté ya en el estado buscado se pulsa como si lo pisaras, así que sus propios comandos, su LED y su casilla de la pantalla lo siguen.
- Los que ya están así no se tocan, de modo que llamar dos veces a la misma escena no envía nada la segunda vez.
- Los botones sin comando toggle no tienen estado y se saltan.
- Una escena no puede disparar otra escena.
- Los botones que pulsa una escena no pueden cambiar de banco: los comandos `Bank` de sus listas se saltan, así que toda la escena se aplica en el banco que se ve. Un comando `Bank` en la lista de la propia escena sí funciona, cuando esa lista termina.

Una escena solo llega al banco que se ve y a las listas de pulsación corta. Para accionar un botón de otro banco, una lista larga o doble, o poner un estado sin enviar nada, usa un comando [`Button`](06-commands.md#pulsar-otro-botón) por botón.

La demo pone tres en las pulsaciones largas del banco de modos de LED.

### Guardar una escena con los pies

En la prueba de sonido, deja el sonido a punto con los toggles y guárdalo como escena, sin ordenador. Una `Scene` con `KeyMode` `Save` no mueve los botones: guarda su estado tal como está en una escena de este banco, la primera `Scene` de la lista del botón que diga `Number`, su pulsación corta, o con `Save Long` o `Save Double` su pulsación larga o doble. Solo se guardan los botones que esa escena abarca, cada uno encendido o apagado según esté; los que deja como están siguen igual. No se pulsa ni se envía nada, y la pantalla pone **SAVED SCENE** tres segundos.

La escena se escribe en la configuración de la flash de la pedalera, como escribe el [editor de la pedalera](10-editing-on-the-pedal.md), así que sigue ahí tras apagarla, y al leer el slot se ve la escena guardada. Escribir tarda unas decenas de milisegundos, en los que un reloj o un LFO en marcha se quedan quietos, así que guarda entre canciones y no en medio de una. Un botón sin `Scene` en esa lista no guarda nada.

Lo normal es usar el mismo botón: su pulsación larga recupera la escena y la doble la guarda, o al revés. En el banco de modos de LED de la demo, mantener A recupera una mezcla y una doble pulsación de A guarda en ella los toggles.

## Botones de ciclo

Un botón que pasa por varios estados, cada uno con sus comandos y su etiqueta en la pantalla: los cuatro canales de un ampli en un solo pulsador, una pulsación cada uno, y vuelta a empezar.

`CommandType` `Cycle` divide los comandos de pulsación corta de un botón en estados. Los comandos que hay encima del primer `Cycle` son el estado 1, los que hay entre ese y el siguiente `Cycle` el estado 2, y así sucesivamente. Para un ampli con cuatro canales en los Program Change 0 a 3, los comandos del botón son:

`PC 0`, `Cycle "CH B"`, `PC 1`, `Cycle "CH C"`, `PC 2`, `Cycle "CH D"`, `PC 3`, con `CH A` como etiqueta del botón.

- Cada pulsación envía los comandos del estado siguiente, y después del último vuelve al estado 1.
- La casilla de la pantalla muestra la etiqueta del estado que se acaba de enviar: el `OnValue` del comando `Cycle`, hasta 4 caracteres, o la `Label` del propio botón para el estado 1 y para un `Cycle` sin etiqueta.
- Un botón empieza antes de su primer estado, así que su primera pulsación envía el estado 1.
- Los comandos `Cycle` también ocupan casillas, así que en las diez casillas caben cinco estados de un comando cada uno.
- Un estado puede llevar varios comandos, pausas, rampas y comandos que se repiten, que entonces solo se repiten mientras se mantiene la pulsación de ese estado.
- Cada botón de ciclo de cada banco conserva su posición mientras la pedalera está encendida, pases por los bancos que pases entre medias, salvo que tenga la marca [Reiniciar al cambiar de banco](#reiniciar-al-cambiar-de-banco). Un cambio de configuración, o apagar la pedalera, los devuelve todos al principio.
- `Cycle` solo va en la lista de pulsación corta: las herramientas lo rechazan en una pulsación larga o doble, en los comandos de entrada de un banco o en las listas de los pulsadores de banco.
- Las etiquetas se guardan en una tabla de 48, y cada etiqueta distinta se guarda una sola vez, la usen cuantos botones la usen; las herramientas rechazan una configuración con más.
- Otro botón, o la pulsación larga de este, puede hacerlo retroceder, enviar un estado concreto o devolverlo al principio: mira [mover un botón de ciclo](06-commands.md#mover-un-botón-de-ciclo) (firmware 1.51 o posterior).

El botón D del banco 11 de la demo recorre cuatro canales de ampli.

*Firmware 0.38 o posterior; un firmware anterior ignora los comandos `Cycle` y envía todos los estados a la vez.*

<details><summary>Por dentro</summary>

La tabla de etiquetas va al final de la configuración. Como `Wait`, un `Cycle` se marca con el nibble bajo del tipo de comando vacío, 3, y el byte 1 guarda la posición de la etiqueta en la tabla, o 0x7F si no tiene.

</details>

## Botones globales

Un afinador, un panic, un tap tempo: lo que debería estar bajo el mismo pie toda la noche. Sin esto, significa copiar los mismos comandos en los 32 bancos, y cambiar algo supone cambiarlo 32 veces.

En su lugar, reserva un banco para ellos con **Global buttons bank** (`Global_Bank`) en la pestaña Global, escribe allí esos botones una vez y, en cada uno de los demás bancos, marca **Global** (`Global` `Y`) en los botones que deban seguirlo. En la pedalera el ajuste es `GLOBBANK` en el [editor](10-editing-on-the-pedal.md): el número de banco tal como lo muestra el editor, o 0 para ninguno.

- Un botón global lo toma todo del mismo botón de ese banco: sus listas de pulsación corta, larga y doble, su etiqueta en la pantalla, su modo de LED, su grupo exclusivo y si está encendido. Así el afinador se ve encendido en todos los bancos a la vez, y apagarlo en uno lo apaga en todos.
- Lo que haya escrito en el botón en su propio banco se queda como está y no se envía nunca: un botón no puede ser global y a la vez tener algo propio. Las frases de su editor dicen lo que toma: "Global: it is button D of bank 30. Pressed, it taps the tempo."
- Por lo demás, el banco reservado es un banco normal. Puedes estar en él, sus propios botones funcionan como siempre y es donde se editan los botones globales, en la pedalera o en el configurador. Sus propios botones no siguen a nada, así que nada puede quedarse dando vueltas.
- `Global_Bank` en `Off`, que es lo que tienen todas las configuraciones escritas antes de esto, no redirige nada y cada botón vuelve a ser el suyo.
- Como las macros, devuelve espacio de configuración en lugar de gastarlo: lo que ahorra son las copias.

En la demo, el banco 30 está reservado y guarda el tap, y todos los bancos de canciones salvo el primero toman su D de ahí; el primero conserva el suyo, que es el que lleva a su segunda página.

*Firmware 0.57 o posterior; un firmware anterior ignora la marca y envía lo que haya escrito en el propio botón.*

<details><summary>Por dentro</summary>

La marca es el bit 3 del byte de modo de LED del botón, que las configuraciones siempre han dejado a cero, así que el formato no cambia.

</details>

## Toggles enlazados

El delay está en un pulsador distinto en cada canción, o en el mismo pulsador de bancos que por lo demás son distintos. Lo enciendes en un banco, vas a otro, y sin esto su botón allí sigue mostrándolo apagado, y su primera pulsación envía el off que el aparato ya tenía.

Marca **Link toggles** (`Link_Toggles` `Y`) en la pestaña Global y, cada vez que un botón toggle envía un `CC` o una `Note`, todos los demás botones toggle que envían ese mismo CC o nota por el mismo canal, en cualquier banco, toman el estado que dice ese mensaje: su LED, su casilla en la pantalla y lo que enviará su próxima pulsación. En la pedalera el ajuste es `LINKTOGL` en el [editor](10-editing-on-the-pedal.md).

- No hay que marcar nada: los botones se enlazan por lo que envían. Las reglas son las de `LED_Feedback`, como si el aparato devolviera el mensaje: un CC está encendido si su valor está más cerca del `OnValue` del botón que de su `OffValue`, un botón sin `OffValue` solo reacciona a su `OnValue`, y un Note On es encendido y un Note Off apagado. Un `CC` sin `OffValue` no envía nada al apagarse, así que deja a los demás como estaban.
- Sigue a todo lo que envía desde un toggle: una pulsación, una pulsación larga o doble, una escena, un grupo exclusivo apagando a los demás, un comando `Button`, la lista de entrada de un banco.
- Solo cambia el estado; no se envía nada más, así que los botones enlazados no pueden dispararse entre sí, y una pulsación envía exactamente lo mismo que antes.
- Un botón cuya lista tiene un [`Listen`](06-commands.md#escuchar-otro-cc) va por lo que informa el aparato y los demás no lo mueven. Su propia pulsación sí los mueve a ellos.
- Las rampas, los LFO y las secuencias no son toggles y no mueven nada.
- Funciona con `LED_Feedback` activado o no. Con los dos, la pedalera sigue al ordenador y a sí misma.

En la demo, REC y PLAY están en el banco 1 y en todas las canciones, en el CC 1 y el CC 2: una grabación empezada en una canción se ve en todas.

*Firmware 0.77 o posterior; un firmware anterior ignora el ajuste.*

<details><summary>Por dentro</summary>

Los bytes globales están todos ocupados, así que el ajuste es el bit 1 del byte 35, junto a `LED_Feedback` en el bit 0. Las configuraciones solo han escrito 0 o 1 ahí, así que para ellas no cambia nada. El firmware pone en cola cada CC o nota que envía un toggle y, en su siguiente vuelta, lo aplica a todos los bancos como hace con un mensaje del ordenador.

</details>

## En el CSV

### Button_Settings

Una fila por botón, 256 filas en orden de banco y, dentro de cada banco, en el orden `1, 2, 3, 4, A, B, C, D` (fila de arriba de la pedalera y luego la de abajo). Columnas:

- `Bank_Number`, `Button_Identifier`
- `Label`: hasta 4 caracteres que se ven en la pantalla. Vacía, muestra el identificador del botón. Puede llevar [valores en vivo](09-the-display.md#valores-en-vivo), `$V` para el valor del botón o `$N` para el nombre de un preset.
- `On_Label`: opcional, hasta 4 caracteres en lugar de `Label` cuando se activa el origen elegido (mira [Una etiqueta para cuando está encendido](#una-etiqueta-para-cuando-está-encendido)). Vacía, o sin la columna, se queda `Label`. Va en la segunda zona de extensión.
- `On_Label_Source`: `Toggle state` (por defecto si falta o está vacío), `Bank Down held` o `Bank Up held`. Cuándo se ve `On_Label`; mira [Etiquetas para un Shift](#etiquetas-para-un-shift). Dos bits por botón en la segunda zona de extensión.
- `Light_Mode`: Normal / Reverse / AlwaysOn.
- `Group`: vacío, o un grupo exclusivo del 1 al 4 (mira [Grupos exclusivos](#grupos-exclusivos)).
- `Momentary_Hold`: `Y` para un toggle que es momentáneo si lo mantienes (mira [Enclavar o momentáneo](#enclavar-o-momentáneo)); vacío o `N` si no.
- `Tempo_Flash`: `Y` para un botón cuyo LED parpadea con el pulso (mira [LED del tap](07-tempo.md#led-del-tap)); vacío o `N` si no.
- `Global`: `Y` para un botón que lo toma todo del mismo botón de `Global_Bank` (mira [Botones globales](#botones-globales)); vacío o `N` si no.
- `Reset_On_Bank`: `Y` para un botón que vuelve a apagado al salir de su banco (mira [Reiniciar al cambiar de banco](#reiniciar-al-cambiar-de-banco)); vacío o `N` si no.
- `Instant_Press`: `Y` para un botón cuya pulsación corta sale al pisarlo aunque tenga lista de pulsación larga o doble (mira [Pulsación al instante](#pulsación-al-instante)); vacío o `N` si no. Se guarda en el bit 7 del segundo carácter de la etiqueta.
- `Reload_When_Lit`: `Y` para un botón toggle que, pisado mientras está encendido, vuelve a enviar su lista y sigue encendido (mira [Recargar al pisarlo encendido](#recargar-al-pisarlo-encendido)); vacío o `N` si no. Se guarda en el bit 7 del tercer carácter de la etiqueta.
- `Off_After_Hold`: `Y` para un botón cuyos CC normales envían su valor Off solo tras una pulsación mantenida más de `Long_Press_ms` (mira [Off solo tras mantener](#off-solo-tras-mantener)); vacío o `N` si no. Se guarda en el bit 7 del cuarto carácter de la etiqueta.
- Diez casillas de comandos, con los prefijos `A_` a `J_`, cada una con los campos de [Comandos](06-commands.md#campos-de-un-comando).

Las filas son opcionales aquí y en `Bank_Naming`: una configuración que solo define los primeros bancos, incluida una escrita para el firmware de 8 bancos, se flashea tal cual y deja vacíos los demás. El configurador siempre muestra los 32 bancos y los escribe todos al guardar.

### Modos de LED

`Light_Mode` es `Normal`, `Reverse` o `AlwaysOn`, como se explica en [Luz y etiqueta](#luz-y-etiqueta).

### LongPress_Settings

Opcional. `Bank_Number`, `Button_Identifier`, `Long_Label` (la [etiqueta de la pulsación larga](#etiquetas-de-la-pulsación-larga), hasta 4 caracteres, opcional) y las diez casillas de comandos: las columnas de `Button_Settings` sin la etiqueta ni las de luz, grupo y mantener, que son del botón. Pueden faltar filas o venir en cualquier orden; un botón sin fila no tiene comandos de pulsación larga y reacciona al instante al pisarlo.

### DoublePress_Settings

Opcional, y con el mismo formato exacto que `LongPress_Settings`: la tercera lista de comandos de cada botón, la que sale con dos pulsaciones rápidas (mira [Pulsación corta, larga y doble](#pulsación-corta-larga-y-doble)).

### Combo_Settings

Opcional; una fila por combinación, hasta doce, en cualquier orden (mira [Dos pulsadores a la vez](#dos-pulsadores-a-la-vez)).

| Columna | Valores | Significado |
|---|---|---|
| `Switches` | dos de 1–4, A–D, como `3+4` | La pareja. El orden no importa. |
| `Bank` | All / 0–31 | El banco en el que cuenta, o `All` para todos. Una combinación del banco que se ve gana a una `All` para la misma pareja. |
| `Run_Bank`, `Run_Button`, `Run_List` | 0–31, 1–4 o A–D, Short / Long / Double | La lista que ejecuta, la de cualquier botón, nombrada como la nombra un [`Macro`](06-commands.md#macros). |

---

[← Bancos](04-banks.md) · [Índice](README.md) · [Comandos →](06-commands.md)
