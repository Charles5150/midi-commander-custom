# Bancos

[English](../en/04-banks.md) · **Español**

La pedalera tiene 32 bancos de ocho botones, numerados del 0 al 31. Un banco suele ser una canción, un patch o un grupo de controles que quieres tener juntos bajo los pies. Este capítulo trata de:

- cómo te mueves entre bancos: Bank Up y Bank Down, un setlist, una vista previa antes de decidirte y botones que saltan;
- qué hace un banco cuando llegas y cuando te vas: los comandos que envía al entrar y al salir;
- las segundas páginas, que doblan los botones de una canción;
- las cuatro configuraciones completas que caben en una pedalera, y cómo cambiar de una a otra.

## Nombres de banco

Cada banco tiene un nombre que la pantalla muestra en mayúsculas grandes, de 4 caracteres (una minúscula sale como su mayúscula), y al lado una línea de información en letra pequeña, de 8 caracteres: `S01` y `song 1`, `FX` y `led mode`. Se ponen en la pestaña **Banks** del configurador.

### `Bank_Naming`

Una fila por banco, `Bank_Number` 0–31: `Bank_Name_Large` (4 caracteres, letra grande) y `Bank_Info_Small` (8 caracteres, letra pequeña), que pueden llevar [valores en vivo](09-the-display.md#valores-en-vivo). Pueden faltar filas: una configuración que solo define los primeros bancos, incluso una escrita para el firmware de 8 bancos, se graba tal cual y deja vacíos los demás.

Una columna opcional `Notes` guarda una nota del banco, que se ve en la [vista Stage](14-in-the-browser.md#stage) del configurador web; la pedalera nunca la recibe. Un salto de línea se escribe `\n` y una barra invertida `\\`. Solo la edita el configurador web, en **Notes for the Stage view** de su pestaña Banks; el configurador de escritorio la conserva, pero no tiene campo para ella.

## Bank Up y Bank Down

Los dos pulsadores de la derecha recorren los bancos. Una pulsación corta en **Bank Up** o **Bank Down** avanza o retrocede un banco, y actúa al soltar. Si lo mantienes más de `Long_Press_ms` (500 ms si no lo cambias), salta varios bancos de golpe en cuanto se cumple ese tiempo; cuántos lo decide **Long press jumps** en la pestaña **Global** del configurador, `Bank_Jump_Step` en el CSV, de 0 a 31, con 8 por defecto. Elige 0 para seguir en el mismo banco o página al mantener el pulsador (firmware 1.46). En `Bank+MIDI` y `Page+MIDI` se ejecuta su lista Long una vez al alcanzar el umbral, incluso con la vista previa activada. Los dos dan la vuelta, del 31 al 0 y del 0 al 31.

Lo que hacen se cambia con **Bank switches** en la pestaña **Global**, `Bank_Switch_Mode`:

| `Bank_Switch_Mode` | Qué hacen Bank Up / Down |
|---|---|
| `Bank` | Cambian de banco y nada más. Es lo predeterminado. |
| `Bank+MIDI` | Cambian de banco y además envían sus propios comandos (ver [Lo que envían los pulsadores de banco](#lo-que-envían-los-pulsadores-de-banco)). |
| `MIDI only` | Envían sus propios comandos y nunca cambian de banco, con lo que la pedalera se convierte en un controlador de diez pulsadores sin más. |
| `Page` | Recorren los números de banco o el setlist activo como páginas. Se conservan las asignaciones de expresión. |
| `Page+MIDI` | Recorren las mismas páginas y también ejecutan la lista de pulsación corta o larga del pulsador. |

`Page` y `Page+MIDI` necesitan firmware 1.46; un firmware anterior los toma como `Bank`. Aportado por owmo-dev.

Si mantienes Bank Down y Bank Up a la vez durante dos segundos, se abre el [editor de la pedalera](10-editing-on-the-pedal.md), salvo que **Lock on-pedal editing** (`Edit_Lock`) en la pestaña **Global** lo desactive; ver [Bloquear el editor](10-editing-on-the-pedal.md#bloquear-el-editor).

## Setlist

En un bolo casi nunca quieres los bancos 12, 13 y 14 en orden de número: quieres las canciones de esta noche, en el orden de esta noche, estén donde estén. Un setlist hace que Bank Up y Bank Down recorran ese orden en lugar de los números de banco.

![Bank Up con y sin setlist](../images/setlist-es.svg)

En el configurador, pon los bancos en orden en la pestaña **Setlist**, un desplegable por puesto, y marca **Follow the setlist** en la pestaña **Global** (en el navegador, también encima de la lista).

Para cambiar el orden, cada puesto tiene cuatro botones: **↑** y **↓** mueven su canción, **+** hace sitio para otra encima, donde eliges después el banco, y **×** la quita y sube las demás. En el navegador también puedes arrastrar una canción por el número de su puesto, con el ratón o con el dedo; Escape la deja donde estaba. Cada movimiento es un paso que se puede deshacer. Una fila vacía entre dos canciones se salta.

- Bank Up / Down, su pulsación larga y los comandos `Bank` relativos siguen la lista, y dan la vuelta por los dos extremos. Una pulsación larga salta `Bank_Jump_Step` puestos de la lista.
- Desde un banco que no está en la lista, Up entra por su primer puesto y Down por el último.
- Un banco puede aparecer más de una vez, para una canción que se repite en los bises: la pedalera sabe en cuál de sus puestos estás y sigue desde ahí. Si llegas a él de otra forma, con un `GoTo`, o después de apagar la pedalera, cuenta como su primer puesto. Antes del firmware 1.68 contaba siempre así, y Bank Up no pasaba nunca del segundo.
- Un `GoTo` y un cambio de banco por MIDI entrante siguen yendo al banco exacto que se pide, salvo que el ordenador [elija una canción por su puesto](#elegir-una-canción-desde-el-ordenador).
- La lista solo cuenta mientras **Follow the setlist** está activado, así que puedes tener una guardada y desactivarla.
- Sin ordenador a mano, el [editor de la pedalera](10-editing-on-the-pedal.md#reordenar-el-setlist) mueve, añade y quita canciones (firmware 1.23).

### Dónde estás en ella

En el escenario, la pantalla puede decirte por dónde vas del repertorio. Marca **… and show the place**, debajo de **Follow the setlist**, y en un banco de la lista la línea de información muestra el puesto de la canción y el nombre de la siguiente: `3/12>INTR` es la tercera canción de doce, y después viene `INTR`. La última muestra `12/12 END`. El nombre del banco sigue en su sitio, a la izquierda.

- Un banco que no está en la lista conserva su propia línea de información.
- En una [segunda página](#segunda-página), el puesto es el del banco al que pertenece la página.
- Un texto del ordenador en la línea de información, el compás y el tiempo de un reloj en marcha (`Beat_Counter`) y las lecturas como el tempo siguen apareciendo encima.

### Varios setlists

El repertorio largo para la sala, el corto para el festival, el acústico: una configuración guarda hasta cuatro setlists, y eliges el de esta noche desde el suelo. En la pestaña **Setlist**, **Setlist 1** a **Setlist 4** eligen el que editas, y **Name** le da un nombre de hasta ocho caracteres para la pantalla.

La pedalera sigue el setlist 1 hasta que un comando `Bank` con la acción **Setlist** elige otro:

- **Setlist** `1` a `4` sigue ese, desde su primera canción: la pedalera va al banco de esa canción, y la pantalla muestra un momento `SETLIST 2` y el nombre.
- **Setlist** `Next` pasa al siguiente setlist que tenga canciones, y del último vuelve al primero.
- Un setlist sin canciones no se toma: la línea de información dice `NO SONGS` y la pedalera se queda donde estaba.

La pedalera recuerda al apagarla el setlist que sigue, diga lo que diga `Remember_State`, igual que recuerda la configuración, y vuelve al setlist 1 cuando cambias a otra configuración. El [editor de la pedalera](10-editing-on-the-pedal.md#reordenar-el-setlist) reordena el que sigue.

En la demo, A y B pulsados a la vez pasan al siguiente setlist: las 10 canciones de `FULL SET`, o las 4 de `ACOUSTIC`.

*Firmware 1.33 o posterior.*

### Importar un setlist

El orden de la noche suele estar ya en otra app: BandHelper, OnSong, AbleSet, una hoja de cálculo, un correo. **Import setlist…**, en la pestaña **Setlist** del configurador de escritorio y del navegador, lo lee en el setlist que se ve y lo sustituye; los otros tres se quedan como están. Lee:

- un CSV, con comas, puntos y coma o tabuladores, o el **Texto Unicode** de Excel, cuya cabecera tiene una columna `Title`, `Song` o `Name`, y quizá una `Tempo` o `BPM`; sin esa cabecera, la canción es la primera columna, o la segunda cuando la primera solo las numera, 1, 2, 3;
- una lista de canciones en HTML, como la que exporta OnSong: las celdas de su columna Title;
- un archivo de texto, una canción por línea. Se quitan un número delante, `1.`, `01 -` o `3)`, y una duración o un tempo al final, `4:05` o `120 BPM`, en cualquier orden; se saltan las líneas que solo dicen `Set 2`, `Encore` o `Break`. Las líneas numeradas `1 Heroes`, `2 Jump` pierden el número solo cuando todas cuentan desde 1, volviendo o no a empezar tras una línea como `Set 2`, así que `99 Luftballons` conserva el suyo.

Cada canción va al banco que lleva su nombre: aquel cuya línea de información, o nombre grande, es el principio del título, comparando solo letras y cifras, sin mayúsculas ni acentos. `Sweet Ch` o `SWEE` llevan *Sweet Child O' Mine*; gana el nombre más largo. Un nombre grande que continúa en su línea de información, `COME` sobre `Come Tog`, es solo de esa canción, así que *Come As You Are* no va ahí. Una canción que ningún banco lleva ocupa el primer banco libre, sin nombre y sin comandos en sus botones ni al entrar, y le pone nombre: el grande, las iniciales de un título de tres palabras o más, o si no sus cuatro primeras letras, y la línea de información, el título cortado a ocho caracteres. Si así se leería como otra canción, se acorta de otra forma: con *Somebody to Love* en `Somebody`, *Somebody Told Me* recibe `SomeTold`, y la próxima vez cada una se encuentra en su banco. Si el archivo trae el tempo, los BPM de la canción pasan a ser el tempo que el banco pone al entrar, un `Tap` `Set`: cambia el que haya o usa el primer comando vacío. El setlist toma el nombre del archivo si no tiene uno.

Antes de sustituir nada, el configurador dice cuántas canciones encontró en un banco, cuáles fueron a bancos nuevos y qué no cupo: no quedan bancos libres, más de 32 canciones, dos canciones en un banco cuyo nombre es el principio de las dos, o **Follow the setlist** sigue desactivado. Los bancos nuevos tienen nombre pero aún nada en los botones; [Load song](#canciones-un-banco-en-un-archivo-propio) llena uno desde un archivo de canción. Si ninguna canción tiene banco y no queda ninguno libre, no se importa nada y el setlist se queda como estaba. `Setlist_Import.py` hace lo mismo desde la línea de comandos; mira [Setlist_Import](13-command-line-tools.md#setlist_import-un-setlist-de-otra-app).

### Elegir una canción desde el ordenador

Un DAW que reproduce las pistas de acompañamiento, o un control de show, puede decirle a la pedalera qué canción viene. Con **Change bank from MIDI** en la pestaña **Global** en `PC` o `CC`, el número que envía es un banco, así que mover una canción en el setlist obliga a cambiar también la sesión. En `Song PC` o `Song CC` es el puesto de la canción en el setlist que sigue la pedalera: 0 es la primera canción, 4 la quinta, estén donde estén esas canciones y se haya reordenado como se haya reordenado la lista, en el ordenador o en la pedalera.

- `Song PC` escucha un Program Change, y `Song CC` el Control Change puesto en **… with CC number**, cuyo valor es el puesto; **… listening on channel** funciona igual que en los otros modos.
- Un puesto más allá de la última canción se ignora: la pedalera se queda donde está.
- Con **Follow the setlist** desactivado, el número es el banco, como con `PC` y `CC`.
- Se entra en la canción como con Bank Up, con sus comandos de entrada y todo.

*Firmware 1.38 o posterior; el firmware anterior ignora estos dos modos.*

### El MIDI de las canciones para BandHelper y OnSong

BandHelper y OnSong pueden enviar MIDI al cargar una canción, así que pasar de página en el iPad también puede llevar la pedalera a la canción. **Song MIDI…** en la pestaña **Setlist**, en el configurador de escritorio y en el navegador, escribe lo que envía cada canción, en hexadecimal, listo para pegar:

- una canción en un banco envía el cambio a ese banco, según diga **Change bank from MIDI** en la pestaña **Global**: `B0 20 0C` es el CC 32 con valor 12 para el banco 12, `C0 03` el Program Change 3 para la cuarta canción con `Song PC`. Con `Song PC` o `Song CC` el número es el puesto de la canción en el setlist que se ve, así que la pedalera tiene que estar siguiendo ese. Detrás va el título de la canción, cuando dice más que el nombre del propio banco: `B0 20 0C F0 7D 48 02 00 ... F7` entra en el banco 12 y escribe el título en toda su línea de arriba hasta que vuelve a cambiar el banco;
- una canción que ningún banco lleva solo envía su título a la pantalla, con el SysEx que envía [`Send_Text`](13-command-line-tools.md#send_text-escribir-en-la-pantalla), hasta que cambia el banco: `F0 7D 48 02 00 48 65 72 6F 65 73 F7` escribe `HEROES`. La pedalera se queda en el banco en que estaba.

Las canciones son las del setlist, con el nombre de sus bancos, o, con **From a setlist file…**, las de un setlist exportado de BandHelper, OnSong o AbleSet, cada una buscada en un banco por su nombre como lo hace [Importar un setlist](#importar-un-setlist); entonces va a la pantalla su título completo, hasta 32 caracteres, que se desplaza una vez si no cabe. La ventana las pone una por línea, `//` y la canción, y luego sus bytes; **Copy**, en el navegador, copia una línea, y **Save…** o **Download** las escribe todas en un archivo de texto.

- **BandHelper**: en **Repertoire > MIDI/OSC Presets**, un preset cuyo campo **Raw MIDI** lleve la línea de la canción, comentario `//` incluido; añádelo a la canción y haz que **Settings > App Control** envíe MIDI en **Song Selection**.
- **OnSong**: en el MIDI de la canción, bajo **Send**, un evento por mensaje, en el orden de la línea: un evento **Program** o **Control** con el canal y los números que da la línea, y luego un evento **SysEx** con los bytes del título, de `F0` a `F7`.

El banco va primero y el título detrás: un título enviado antes del cambio es del banco anterior, y se va con él. *El banco y el título juntos necesitan el firmware 1.64 o posterior; uno anterior cambia de banco y muestra el nombre del propio banco.* `Song_MIDI.py` hace lo mismo desde la línea de comandos; mira [Song_MIDI](13-command-line-tools.md#song_midi-para-bandhelper-y-onsong).

### En el CSV

`Setlist_Mode` `Y` en `Global_Settings` lo activa, y `N` (lo predeterminado) lo desactiva; `Setlist_Display` `Y` muestra el puesto en la lista (firmware 0.94). La sección `Setlist` es opcional: filas de `Position` y `Bank_Number` (0–31). Hasta 32 puestos, ordenados por `Position`, así que las filas pueden ir en cualquier orden y los puestos pueden saltarse números; los números de banco no válidos se descartan.

Con varios setlists, una columna `List` dice cuál, 1–4, y vacía es 1, y una columna `Name` pone nombre al setlist en una cualquiera de sus filas. Las dos se omiten cuando solo se usa el primer setlist, así que un CSV escrito antes de la 1.33 se lee como siempre.

`Bank_Change_Mode` `Song PC` o `Song CC` en `Global_Settings` elige una canción por su puesto.

```
Position,Bank_Number,List,Name
1,0,1,FULL SET
2,12,1,
1,12,2,ACOUSTIC
2,13,2,
```

<details><summary>Por dentro</summary>

El setlist 1 está donde siempre estuvo el único, en el slot. Los setlists 2 a 4 ocupan 32 bytes cada uno en la segunda área de extensión, desde el byte 2464, y después los cuatro nombres, de 8 bytes cada uno, desde el byte 2560; la flash borrada es ninguna canción y ningún nombre, que es todo lo que una configuración escrita antes de la 1.33 tiene ahí. La acción `Setlist` es el nibble bajo 11 del comando `Bank`, con el setlist 0–3 en el byte 1, o `0x7F` para `Next`; un firmware anterior a la 1.33 la toma como `GoTo` al banco 0. El setlist que se sigue se guarda en el byte que va tras la marca de cada entrada del diario donde la pedalera guarda su banco, sus toggles y su configuración.

</details>

## Canciones: un banco en un archivo propio

Una canción preparada una vez vale para cualquier repertorio. **Save song** guarda un banco en un archivo pequeño, y **Load song** pone un archivo de canción en un banco de cualquier configuración, la tuya o la de alguien de la banda. Un repertorio se monta así con una biblioteca de canciones, sin copiar bancos a mano.

El archivo lleva el nombre y la línea de información del banco, sus botones con sus etiquetas, modos de LED y opciones y sus comandos de pulsación corta, larga y doble, los comandos que envía al entrar y al salir, su tempo entre ellos, sus ajustes de los pedales de expresión y las [combinaciones](05-buttons.md#dos-pulsadores-a-la-vez) que solo cuentan en él. Y aquello a lo que apuntan en otros sitios:

- **Listas de otros bancos.** Un [`Macro`](06-commands.md#macros), un [`Button`](06-commands.md#pulsar-otro-botón) o una combinación que ejecuta un botón de otro banco se lleva la lista de ese botón, y lo mismo con las listas que ejecute esa. Al cargar, cada una va al mismo sitio cuando está vacío o tiene lo mismo. Si tiene otra cosa, todo lo que la canción ejecuta en ese banco va a un banco de la configuración que esté vacío y al que nada vaya, el más alto, y los comandos de la canción lo siguen. Si no hay ninguno, la canción no se carga.
- **Cadenas SysEx.** Cada cadena que envía la canción conserva su número si esa cadena está libre o tiene los mismos bytes, y si no toma otra: una con los mismos bytes, una vacía o una que solo enviaba el banco que se reemplaza. Con las 16 en uso, la canción no se carga.
- **Nombres de programa.** Los [nombres](09-the-display.md#nombres-de-preset) de los programas que envía entran donde la configuración no tiene ninguno; un programa que ya tiene otro nombre lo conserva.

Un comando que nombra el banco de la propia canción pasa a nombrar el banco en el que entra. Un comando `Bank` que va a otro banco, o un `If` que pregunta por otro, se queda como está: esos números significan lo que haya en ese banco aquí. El configurador los lista antes de cargar, con todo lo que se haya movido, y pregunta antes de reemplazar el banco. Una canción que dejaría la configuración sin poder escribirse, por demasiadas combinaciones o etiquetas de ciclo, no se carga, y dice por qué. Cargarla no añade el banco al [setlist](#setlist); ponlo tú.

En el configurador, **Save song…** y **Load song…** están en la [pestaña **Buttons**](03-the-configurator.md#buttons), junto a **Copy bank**, y trabajan con el banco que se ve. En el navegador están junto al nombre del banco. Desde la línea de comandos, [Song](13-command-line-tools.md#song-un-banco-como-archivo).

Un archivo de canción es un CSV de configuración con solo las filas del banco y las que ejecuta en otros bancos: se puede leer y cambiar en una hoja de cálculo. Su nombre es el nombre del banco y su línea de información, como `S01_song_1.song.csv`.

## Muchos bancos a la vez

Los bancos de las canciones se parecen mucho, y un cambio corriente, un pedal nuevo en la cadena o un equipo que pasa a otro canal, obligaría a ir banco por banco y saltarse alguno. Dos herramientas lo hacen de una vez, en el configurador y en el navegador, y **Undo** deshace cada una como un solo paso.

**Copy to banks…**, junto al botón que se está editando, deja ese botón igual en un rango de bancos, en el mismo pulsador cada vez: su etiqueta, modo de LED, grupo y casillas, y sus listas de pulsación corta, larga y doble. El botón de los demás bancos se sustituye, el resto de cada banco no se toca, y el banco de origen se salta si está en el rango. Un botón marcado como [Global](05-buttons.md#botones-globales) se salta también el banco reservado, que guarda el botón al que sigue. Con **Count its programs up, one a bank**, cada Program Change que envía sube un programa por banco, contando desde el banco de origen: un botón que envía PC 10 en el banco 3, copiado a los bancos 4 a 8, envía PC 11 en el banco 4 y PC 15 en el 8, un preset por canción. Una copia que llevaría un programa más allá de 127 se rechaza.

**Replace commands…**, en **Edit**, cambia todos los comandos que coinciden, en toda la configuración: lo que envía cada banco y pulsación, los comandos al entrar en un banco, los botones globales, la lista al encender, los pulsadores de banco, los mensajes de salida del mapa MIDI y el canal y el CC de los pedales de expresión donde estén escritos. En **Find** se pone un tipo (o cualquiera), un canal (o cualquiera) y un número (o cualquiera), y en **Change to** un canal nuevo, un número nuevo o los dos:

- CC 64 en el canal 3 a CC 65: tipo CC, canal 3, número 64, número nuevo 65.
- El ampli pasa del canal 2 al 5: cualquier tipo, canal 2, canal nuevo 5.

Un comando sin canal escrito está en el canal 1. Solo se miran los comandos que salen por un canal (PC, CC, Note, PB, Pressure, CCInc y PCInc) y los que nombran uno: un `If` sobre el último programa enviado por él cuenta como un PC, un `Exp` que lleva un pedal a un CC en un canal propio cuenta como un CC, y una lista de `Chan` cambia su canal cuando el comando de debajo es de los buscados. Un `Listen` cambia de número con un CC de su misma lista que tenga ese número. Bank, Macro, SysEx y los demás se quedan como están. Dice cuántos comandos ha cambiado, o que no coincide ninguno.

La [salida por canal](06-commands.md#todo-un-canal-a-una-salida) de un aparato va con él: con el canal 2 del ampli puesto solo en DIN, pasarlo al canal 5 pone el 5 solo en DIN y devuelve el 2 a las dos salidas. Lo hace cuando no queda ningún comando en el canal viejo y el nuevo no tenía ni comandos ni una salida propia. Si no, las salidas se quedan como están, porque cambiarlas se las cambiaría también a otro aparato, y el resultado dice por dónde sale cada canal, para ponerlas a mano.

## Vista previa de banco

En mitad de una canción, un pie que roza Bank Up cambia el patch, y con él la canción. Con la vista previa activada, Bank Up y Bank Down solo *enseñan* el banco al que irían y no envían nada; uno de los ocho botones te lleva allí.

![La vista previa de banco en tres pasos](../images/bank-preview-es.svg)

Actívala con **Preview banks** en la pestaña **Global**, `Bank_Preview` en el CSV: los segundos que una vista previa te espera, de 1 a 60. 0 la desactiva, y es lo predeterminado. En el editor de la pedalera es `PREVIEW`.

- Una pulsación, corta o larga, en Bank Up / Down mueve el banco que se enseña igual que habría movido el propio banco, setlist incluido. La pantalla muestra el nombre de ese banco invertido, en blanco con letras negras, sobre las etiquetas de sus botones.
- Recorrer la vista previa no envía MIDI. Con **Long press jumps** en 0, mantener el pulsador conserva la vista previa y ejecuta su lista Long en `Bank+MIDI` y `Page+MIDI`.
- El primero de los ocho botones que baja lo confirma. La pedalera va allí como lo habrían hecho Bank Up / Down, con los comandos de salida y de entrada, y esa pulsación no hace nada más, ni tampoco al soltarla. Un botón que ya estaba pisado cuando empezó la vista previa termina su pulsación con normalidad.
- Al confirmar tampoco se envían los comandos propios de los pulsadores de banco (`Bank+MIDI` / `Page+MIDI`).
- Volver al banco en el que estás quita la vista previa, y también dejarla sin tocar durante los segundos puestos: la pantalla vuelve al banco en el que estás y no ha cambiado nada.
- Un cambio de banco por MIDI, un cambio de configuración o abrir el editor también la quitan.
- Las lecturas de tempo y los textos del ordenador esperan a que termine la vista previa.
- En **Page** y **Page+MIDI**, confirmar la vista previa abre la página seleccionada. **MIDI only** omite la vista previa.

*Firmware 0.66 o posterior.*

## Botones que cambian de banco

Cualquier botón puede moverte entre bancos con un comando `Bank`, además de lo que envíe. En el configurador elige `Bank` como tipo de comando y una **Action**:

| Action | Qué hace |
|---|---|
| `GoTo` | Salta al banco indicado, 0–31. Un banco lleno de botones `GoTo` hace de índice de tus canciones. |
| `Up`, `Down` | Avanza o retrocede ese número de bancos, 1–31, dando la vuelta, y siguiendo el setlist cuando está activado. |
| `Back` | Vuelve al banco de donde venías, ver más abajo. |
| `Page` | Muestra otro banco como [segunda página](#segunda-página) de este. |
| `PageHold` | La misma página, solo mientras mantienes el pulsador; consulta [Solo mientras lo mantienes](#solo-mientras-lo-mantienes). |
| `Config`, `NextConfig` | Cambia a otra [configuración](#cuatro-configuraciones). |
| `Reveal` | Mientras lo mantienes, cada botón muestra la etiqueta de su pulsación larga; ver [Etiquetas de la pulsación larga](05-buttons.md#etiquetas-de-la-pulsación-larga). |
| `Direct` | Dos pulsaciones eligen cualquier banco: su grupo de ocho y luego el banco; ver [Cualquier banco en dos pulsaciones](#cualquier-banco-en-dos-pulsaciones). |
| `Lock` | Bloquea todos los pulsadores, o los desbloquea; ver [Bloquear los pulsadores](05-buttons.md#bloquear-los-pulsadores). |
| `GigView` | La vista de directo en la pantalla, encendida o apagada; ver [Vista de directo](09-the-display.md#vista-de-directo). |
| `Setlist` | Sigue otro setlist, 1–4 o `Next`, desde su primera canción; ver [Varios setlists](#varios-setlists). |

El cambio se hace después de enviar el resto de comandos del botón, así que un botón puede enviar MIDI y luego llevarte a otro banco. En el CSV es `CommandType` `Bank`, con la acción en `KeyMode` y el banco o el número de bancos en `OnValue`; nada más del comando se usa.

### Volver al banco de donde venías

Un banco de utilidades —un afinador, unos boosts para los solos— es mucho más útil a un botón de distancia y a otro de vuelta, estés donde estés. `Back` vuelve al banco del que salió el último cambio de banco, lo hiciera quien lo hiciera: un botón, un comando `Bank`, el setlist, Bank Up / Down o el ordenador. No lleva valor.

- Volver ya es un cambio de banco, así que guarda el banco del que sales: un botón `Back` en cada uno de dos bancos salta de uno a otro.
- Mostrar una segunda página no es un cambio de banco, así que `Back` en una página vuelve al banco desde el que se llegó al banco de la página, no al banco de la propia página. Salir de un banco desde su página cuenta como salir del banco.
- La pedalera olvida de dónde venías cuando cambia la configuración y al apagarla, así que un `Back` pulsado antes de ningún cambio de banco no hace nada.

En la demo, el botón B del banco 10, PREV, es uno de ellos.

*Firmware 0.49 o posterior.*

<details><summary>Por dentro</summary>

Se guarda como el nibble bajo 6 del comando `Bank`. El firmware anterior a 0.49 lo toma como un `GoTo` al banco 0.

</details>

## Cualquier banco en dos pulsaciones

Si el setlist cambia sobre la marcha o alguien pide una canción desde el público, ir banco a banco es demasiado lento. Un botón `Direct` convierte los ocho botones en un selector de bancos durante dos pulsaciones:

1. Púlsalo y la pantalla muestra `BANK` con los cuatro grupos de ocho bancos en los botones 1–4: `0+`, `8+`, `16+`, `24+`.
2. Pulsa el botón del grupo y los ocho botones muestran los nombres de sus ocho bancos, con el banco en el que estás en negativo.
3. Pulsa el botón bajo el nombre del banco y la pedalera va allí, como lo haría un `GoTo`, con los comandos de salida y de entrada.

El banco 21, por ejemplo, es 3 (`16+`) y luego B, el sexto de ese grupo.

- Mientras eliges no se envía nada, y las dos pulsaciones no hacen nada más, ni al soltarlas. Los botones A–D en el primer paso cierran el selector.
- También lo cierran diez segundos sin pulsar nada, y la pantalla vuelve al banco en el que estás, igual que si eliges ese mismo banco.
- Bank Up / Down, un cambio de banco por MIDI o un cambio de configuración lo cierran y hacen lo de siempre.
- Los bancos sin nombre muestran su número.
- Funciona a través de la [vista previa de banco](#vista-previa-de-banco), esté activada o no, así que los textos del ordenador y los avisos de tempo esperan a que termines.

Donde más a mano queda es en una pulsación larga: en la demo, mantener el 3 en HOME (banco 0) lo abre, y una pulsación corta del 3 sigue yendo al banco 3.

*Firmware 0.92 o posterior.*

<details><summary>Por dentro</summary>

Se guarda como el nibble bajo 8 del comando `Bank`, sin valor. El firmware anterior a 0.92 lo toma como un `GoTo` al banco 0.

</details>

## Segunda página

Ocho botones no siempre bastan para una canción. Un botón `Page` muestra otro banco en lugar del actual, como su segunda página: los ocho botones, etiquetas, nombres, modos de LED y tipos de pulsación de ese banco pasan a los pulsadores, como una tecla de mayúsculas. Pulsar otra vez un botón `Page`, ya en la página, te devuelve.

Se configura con un comando `Bank`, **Action** `Page`, indicando el banco de la página. En la página, pon un botón `Page` en el mismo pulsador que indique el primer banco, para que el mismo pulsador vaya y vuelva; un botón con `Page` se queda encendido mientras se muestra la página.

La página es un banco como cualquier otro y podrías usarla por su cuenta, pero cuando llegas así pertenece al banco del que viene:

- Al volver no se envía de nuevo nada del banco: sus comandos de entrada salieron cuando entraste en él.
- Los comandos de entrada de la página salen cuando se muestra, y los de salida cuando vuelves, así que una página puede encender algo en el equipo y volver a apagarlo. Déjalos vacíos para una página que solo cambia los pulsadores.
- En **Page** y **Page+MIDI**, Bank Up / Down avanzan o retroceden desde la página visible y dan la vuelta por ambos extremos. En **Bank** y **Bank+MIDI**, recorren los bancos desde el banco de origen. Los comandos `Bank` relativos también parten del banco de origen.
- Los pedales de expresión conservan los `BankExpression_Settings` del banco y lo que hayan puesto los comandos `Exp`. Sus botones de punta y talón pulsan el botón de la página que se muestra; el auto-engage espera a que vuelvas al banco.
- El texto que el ordenador escribió hasta el próximo cambio de banco se queda en la pantalla.
- Tras apagar y encender con `Remember_State`, la pedalera vuelve al banco, no a su página. Cada página guarda sus propios estados de toggle, como cualquier banco.
- `GoTo`, un cambio de banco por MIDI entrante o un cambio de configuración también salen de la página, enviando sus comandos de salida y luego los del banco. Si llevan al propio banco, solo vuelven, como el botón `Page`: los comandos del banco no se envían otra vez.

En la demo, la canción 1 (banco 12) tiene PG 2 en D, que muestra el banco 31.

*Firmware 0.47 o posterior.*

### Solo mientras lo mantienes

La **Action** `PageHold` funciona como una tecla de mayúsculas que vuelve sola: la página se muestra mientras mantienes el pulsador, y al soltarlo vuelves al banco. Mientras tanto, con el otro pie, o con el mismo entre dos pulsadores, tocas los botones de la página. Un toque rápido muestra la página y vuelve enseguida, así que no se pulsa nada en ella.

- La página no necesita un botón para volver: lo hace el soltar. Si para entonces otra cosa ya ha salido de la página, un `GoTo` en ella por ejemplo, el soltar no hace nada.
- No le pongas pulsación larga ni doble a ese botón: mantenerlo se convertiría en la pulsación larga, y la página solo se mostraría cuando la pulsación quede decidida.
- Mantener un pulsador mientras pisas otro con el mismo pie es incómodo. Es más fácil en los pulsadores de los extremos, o en uno que alcances con el talón.

En el CSV es `KeyMode` `PageHold`, con el banco de la página en `OnValue`. *Firmware 1.49 o posterior; uno anterior lo toma como `Page`.*

## Comandos al entrar y al salir de un banco

Casi todos los equipos quieren lo mismo cada vez que llegas a una canción: su patch. Cada banco puede enviar hasta diez comandos propios al entrar en él, normalmente un Program Change, así no gastas ningún botón en eso, y otros al salir, para apagar lo que encendió.

Se editan en la pestaña **Bank Enter** del configurador. La lista admite los mismos comandos que un botón.

- Los comandos se envían una vez al entrar en el banco, llegues como llegues: con los pulsadores de banco, un comando `Bank` o un mensaje MIDI entrante. No se envía la parte de soltar.
- Los comandos `Bank` se ignoran aquí, así que entrar en un banco no puede encadenar la entrada en otro.

### La misma lista en muchos bancos

**Copy to banks…**, en la pestaña **Bank Enter** o en **On entering this bank** en el navegador, pone la lista entera del banco, incluida la parte de después de un `Leave`, en todos los bancos de un rango, en lugar de la que tenían. Cada banco puede seguir cargando su propio patch:

- Con **Count its programs up, one a bank**, cada `PC` sube un programa por banco, igual que al [copiar un botón](#muchos-bancos-a-la-vez).
- O cuenta la propia pedalera: un `Value` con **Value** `Bank` y **Do** `Use` encima del `PC` envía el número del banco, así que todas las listas son iguales y siguen valiendo si reordenas los bancos. Mira [El banco como valor](06-commands.md#valores-y-condiciones). *Firmware 1.63 o posterior.*

### Comandos al salir de un banco

Un comando `Leave`, que no lleva campos, parte la lista en dos: los comandos de encima se envían al entrar en el banco y los de debajo al salir. Un banco que enciende un delay al entrar, por ejemplo, lleva `CC 59 127`, `Leave`, `CC 59 0`, y el delay se apaga de nuevo salgas como salgas.

- Los comandos de salida se envían justo antes que los del banco en el que entras, te lleve lo que te lleve, un pulsador de banco, un comando `Bank` o MIDI entrante, y también cuando cambias de configuración, antes de entrar en el primer banco de la nueva.
- Se envían del tirón: un `Wait` entre ellos se salta, así que las dos listas nunca se solapan. Para separarlas, pon un `Wait` al principio de la lista del banco siguiente.
- Las diez casillas se reparten entre las dos partes y el `Leave` ocupa una. Las herramientas rechazan un segundo `Leave`, o uno en cualquier sitio que no sea la lista de un banco.

En la demo, el banco 11 envía CC 59 127 al entrar y CC 59 0 al salir.

*Firmware 0.40 o posterior para `Leave`.*

<details><summary>Por dentro</summary>

Igual que `Wait`, un `Leave` se marca con el nibble bajo del tipo de comando vacío, 4, así que la disposición no cambia. El firmware anterior a 0.40 envía las dos partes al entrar.

</details>

### `BankEnter_Settings`

Opcional; una fila por banco con las mismas diez casillas de comando que un botón, menos las columnas propias de los botones.

## Al encender

Al arrancar, la pedalera no envía nada por sí misma: no envía la lista de entrada del banco en el que empieza, y con `Remember_State` recupera el banco y los toggles sin enviarlos, así que los LEDs pueden decir que el delay está encendido mientras está apagado. Tres ajustes, en **Power** de la pestaña Global del configurador, hacen que prepare el equipo:

- **Power on list**, una lista de comandos propia, que se envía una vez al arrancar: el patch que cargar, un afinador que apagar, lo que el equipo necesite antes de la primera canción. Admite los mismos comandos que un botón.
- **Send again at power on** (`Power_On_Resend`): `Bank` envía la lista de entrada del banco en el que arranca la pedalera, el 0 o, con `Remember_State`, el que tenía al apagarse; `Bank+Toggles` envía además las listas de los toggles que vuelven encendidos, de pulsación corta, larga y doble, para que el equipo coincida con lo que dicen los LEDs. `Off`, el valor por defecto, no envía ninguna de las dos.
- **Power on messages after** (`Power_On_Delay_ms`), de 0 a 25.000 ms en décimas de segundo: cuánto espera la pedalera antes de todo esto, para que el equipo más lento haya terminado de arrancar y el ordenador haya abierto el puerto de la pedalera. Un equipo que arranca a la vez que la pedalera, en la misma regleta, puede tardar varios segundos.

Primero va la lista de encendido, luego la lista de entrada del banco y después los toggles, botón a botón. Un `Wait` solo retiene el resto de la lista en la que está; las demás siguen. Los comandos `Bank` se saltan, como en una lista de entrada, y no se envía nada de esto en [modo seguro](10-editing-on-the-pedal.md#modo-seguro) ni cuando el watchdog [ha reiniciado la pedalera](01-what-it-does.md), porque entonces el equipo no llegó a apagarse. Escribir una configuración reinicia la pedalera, así que también los envía entonces.

*Firmware 1.47 o posterior; el firmware anterior ignora estos ajustes.*

<details><summary>Por dentro</summary>

La espera y la elección son los bytes 12 y 13 de la segunda zona de extensión, donde el firmware anterior no mira, y la lista va allí después de los puntos intermedios de los pedales, rellena hasta 48 bytes. La flash borrada es sin espera, nada reenviado y una lista vacía.

</details>

### `PowerOn_Settings`

Opcional; una fila cuyo `List` es `Power_On`, y después las mismas diez casillas de comando que un botón. Los dos ajustes van en `Global_Settings`.

## Lo que envían los pulsadores de banco

Bank Up y Bank Down pueden enviar su propio MIDI, para un equipo que quiera enterarse —la siguiente pista de un looper, el siguiente marcador de un DAW— o, con el cambio de banco desactivado, para tener dos pulsadores más. Cada pulsador tiene una lista para la pulsación corta y otra para la larga.

Edita las listas de pulsación corta y larga en **Bank Switch**. Se ejecutan en **Bank+MIDI**, **Page+MIDI** y **MIDI only**. Ver [Bank Up y Bank Down](#bank-up-y-bank-down).

- Las listas son las mismas en todos los bancos, porque los pulsadores sirven para moverse y deben comportarse igual estés donde estés.
- Cada lista sale como un toque, pulsar y soltar, así que un comando `Toggle` cambia una vez por pulsación y guarda su propio estado.
- **Momentáneo al mantener.** Con `MIDI only`, marca **Momentary when held** en la pulsación corta de un pulsador (`Momentary_Hold` `Y`) y su lista corta sale al pisarlo y se suelta al levantar el pie, como en los otros ocho pulsadores: un CC que no es toggle envía su valor On mientras lo mantienes pisado y su valor Off al soltarlo, y un toggle cambia al pisar, así que un toque lo deja fijo y una pulsación mantenida más allá del tiempo de pulsación larga lo devuelve al soltar, encendido solo mientras lo pisas. No con una lista de pulsación larga en ese pulsador, que es entonces para lo que sirve mantenerlo; y no cuando los pulsadores cambian de banco (firmware 1.42 o posterior). Si lo sueltas con la lista en un `Wait`, se suelta cuando ha salido el resto, como en un botón (firmware 1.68).
- **Un toggle que se ve.** Con `MIDI only`, un pulsador cuya lista de pulsación corta tiene un toggle es un botón toggle como los demás: su LED se queda encendido mientras el toggle está activado, según su modo **Bank Up LED** o **Bank Down LED**, y lo mismo su casilla en la pantalla, invertida. Con `LED_Feedback` activado, que el ordenador envíe su CC o su nota lo pone en el estado que indica, como a los botones, y con `Link_Toggles` un botón que envía lo mismo lo sigue, y al revés; un comando `Listen` también funciona ahí. Su estado no se guarda al apagar, y vuelve a desactivado cuando cambia la configuración (firmware 1.36 o posterior; antes, el LED se apagaba al soltar y nada de lo que llegaba cambiaba el estado).
- En todos los modos se ignoran los comandos `Bank` de las listas de los pulsadores de banco, incluido `Page`. Para alternar entre una página principal y otra de expresión, incluye solo esos dos bancos en el setlist activo, activa **Follow the setlist** y elige **Page** o **Page+MIDI**. Cada página puede ejecutar sus comandos de entrada y salida.
- **En la pantalla.** Con `MIDI only`, pon una etiqueta a la pulsación corta de cualquiera de los dos pulsadores y la pantalla muestra los diez: cinco casillas por fila, colocadas como en la pedalera, **1 2 3 4** y Bank Up arriba, **A B C D** y Bank Down abajo, con las etiquetas en letra más pequeña para que sigan cabiendo cuatro caracteres. Un pulsador sin etiqueta muestra `UP` o `DN`. Una etiqueta por pulsador, como las listas, la misma en todos los bancos; sin ninguna etiqueta, o con los pulsadores cambiando de banco, la pantalla son las ocho casillas de siempre (firmware 1.08 o posterior).

*Firmware 0.17 o posterior.*

### `BankSwitch_Settings`

Opcional; cuatro filas, una por pulsador y duración de la pulsación: `Switch` `Down` o `Up`, `Press` `Short` o `Long`, `Label`, y después las mismas diez casillas de comando que un botón. Pueden faltar filas o ir en cualquier orden. `Label` tiene hasta 4 caracteres, y solo la llevan las filas `Short`: es la etiqueta del pulsador en la pantalla con `MIDI only`. `Momentary_Hold` `Y`, solo en una fila `Short`, hace ese pulsador [momentáneo al mantener](#lo-que-envían-los-pulsadores-de-banco) con `MIDI only`; vacío o `N` si no (firmware 1.42).

## Cuatro configuraciones

En una pedalera caben cuatro configuraciones completas, una por banda o por sala, por ejemplo, cada una con sus 32 bancos y sus ajustes. El selector **Slot** del configurador elige en qué ranura actúan **Read from the pedal** y **Write to pedal**; escribir una nunca toca las demás.

Para cambiar entre ellas desde la pedalera, dale a un botón un comando `Bank` con **Action** `Config`, indicando la ranura, de 1 a 4, o `NextConfig`, que pasa a la siguiente ranura que tenga una configuración, dando la vuelta.

- El cambio espera a que sueltes todos los pulsadores, y envía cualquier soltado temporizado pendiente, para que nada se quede colgado.
- La nueva configuración empieza en el banco 0 con todos los toggles apagados, y la pantalla muestra su número y su nombre a pantalla completa.
- Si pides una ranura vacía, o la siguiente cuando ninguna otra tiene configuración, sale un aviso breve en su lugar.
- Mientras una herramienta escribe una ranura, y hasta 10 segundos después de su última escritura, el cambio no se hace y la pantalla dice `UPLOAD`: la carga sigue en la ranura en la que empezó (firmware 0.79 o posterior).
- La pedalera vuelve a la ranura activa al apagarla y encenderla, diga lo que diga `Remember_State`; el banco y los toggles solo se recuperan cuando la configuración que arranca lo pide.
- Una ranura tiene configuración cuando su `ConfigName` son dieciséis caracteres imprimibles, cosa que las herramientas escriben siempre.

*Firmware 0.24 o posterior.*

---

[← El configurador](03-the-configurator.md) · [Índice](README.md) · [Botones →](05-buttons.md)
