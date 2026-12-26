# En el navegador

[English](../en/14-in-the-browser.md) · **Español**

El configurador web hace en una página del navegador lo mismo que el configurador de escritorio y las herramientas de línea de comandos: editar una configuración, leer y escribir los slots de la pedalera, hacer copias de seguridad, tocar la pedalera desde la pantalla, mostrar en grande para el escenario la canción en la que estás y actualizar su firmware. Sin instalar nada: ni Python ni `dfu-util`. Y sin pedalera, ejecuta en la página el propio firmware de la pedalera: mira [Sin pedalera](#sin-pedalera).

**https://charles5150.github.io/midi-commander-custom/**

Hace falta un navegador con Web MIDI y WebUSB: **Chrome**, **Edge** u **Opera**, en un ordenador. Safari no tiene ninguno de los dos; en un iPad, mira [En un iPad o un iPhone](#en-un-ipad-o-un-iphone). Firefox tiene Web MIDI, mediante un complemento de permiso del sitio que ofrece la primera vez que la página lo pide, pero no WebUSB, así que la actualización del firmware necesita Chrome, Edge u Opera. La página ejecuta dentro del navegador el mismo código Python de las herramientas, con [Pyodide](https://pyodide.org), así que una configuración se comprueba y se empaqueta exactamente igual que en el configurador, y los ficheros CSV son los mismos: uno guardado en uno se abre en el otro. La primera visita descarga unos 20 MB, Python y pandas, que el navegador guarda; a partir de ahí abre en unos segundos.

<img src="../../images/web_start.png" width="600" alt="La página de inicio del configurador web">

## Conectar

Pulsa **Connect the pedal**. El navegador pregunta una vez si la página puede usar dispositivos MIDI, con SysEx: acéptalo. La cabecera muestra entonces el firmware y el slot que tiene en marcha la pedalera. Cuando la pedalera se reinicia, la página vuelve a encontrarla sola.

Cierra antes el configurador de escritorio y cualquier otro programa que use la pedalera: en Windows un puerto MIDI solo puede estar abierto en un programa a la vez. O dale a la pedalera [tres puertos USB](11-devices.md#tres-puertos-usb): la página usa entonces el tercero, y una DAW puede quedarse con el primero.

## Sin pedalera

**Try without a pedal**, junto a **Connect the pedal**, pone en marcha una pedalera simulada: el propio firmware, el mismo código que ejecuta la pedalera, compilado para el navegador. Todo lo de la página funciona con ella igual que con la de verdad: leer y escribir sus cuatro slots, hacer copias, la vista en directo, pulsar sus interruptores. Sirve para probar una configuración antes de escribirla en la pedalera, o para probar el firmware antes de comprarla.

- La primera vez no tiene nada, así que la página escribe la demo en su slot 1. Lo que escribas en ella después se guarda en el navegador y sigue ahí en la siguiente visita.
- La cabecera dice **Simulated pedal**, con el firmware que ejecuta. **Stop** la apaga; lo escrito en ella se queda.
- Bajo la vista en directo, **What the pedal sends** muestra cada mensaje que manda y por dónde: por USB, por la salida DIN o como tecla del teclado del ordenador (**Keys**). **Expression pedals** mueve sus dos pedales de talón a punta; si no, sus jacks están vacíos.
- La pestaña **Firmware** no tiene nada que actualizar: la pedalera simulada ejecuta el firmware con el que vino la página, que es el más nuevo, a veces más nuevo que la última release.

Lleva el tiempo como la pedalera, milisegundo a milisegundo, pero la ejecuta el navegador: una pestaña en segundo plano la hace ir más lenta. No le llega nada de fuera de la página y nada le contesta: ni un Kemper, ni reloj o respuesta para sus LEDs desde el ordenador, ni otro programa MIDI. Tampoco hay bootloader que actualizar.

## La página

Arriba, el nombre de la configuración, con **Unsaved changes** al lado hasta que se guarda o se escribe, y, después de leer o escribir un slot, **N changes not on the pedal** mientras lo que hay en pantalla no sea lo que tiene ese slot: un clic los lista, como lo haría **Write to pedal**, y ofrece escribirlos. A la derecha están **Connect the pedal**, **Try without a pedal**, el menú **File** y, con una pedalera conectada, **Write to pedal**. Debajo, las pestañas, en cuatro grupos:

- **Edit**, lo que hacen los pulsadores: Banks, Bank switches, Expression, Combos y Setlist;
- **Settings**, cómo se comporta la pedalera: Global, SysEx, MIDI map y Preset names;
- **Play**, la pedalera en pantalla: [Live pedal](#la-pedalera-en-directo) y [Stage](#stage), en oscuro, para leerlas en un pie;
- **Firmware**, [su actualización](#firmware).

Cada grupo vuelve a la pestaña que tenía abierta la última vez.

## Abrir una configuración

El menú **File** abre una, en **Open** y **From the pedal**:

- **Read from the pedal** lee un slot, el que está en marcha u otro.
- **Open a CSV file…** abre un fichero de configuración, del configurador o de las herramientas de línea de comandos.
- **Open the demo** abre la configuración de demostración, que usa todas las funciones.
- **Start from your rig…** abre una de las plantillas que vienen con las herramientas, hechas para un aparato o un programa: una Quad Cortex, un BigSky, Ableton Live y el resto de [las plantillas](11-devices.md). Hasta tres aparatos más, cada uno en su canal, le añaden sus pulsadores o su looper en bancos propios, como explica [Tu equipo](11-devices.md#tu-equipo-varios-aparatos-a-la-vez), y luego una lista dice qué poner en cada aparato. Se abre sin nombre de fichero, así que **Save as CSV** le pone el de la configuración.
- **Start empty** empieza una configuración sin nada en los botones.

Sin nada abierto, la página ofrece los mismos cinco, cada uno con una línea que dice para qué sirve; ninguno se puede pulsar mientras se lee o se escribe la pedalera.

Un cambio hecho mientras se escribe en la pedalera sigue marcado como **Unsaved changes**, y cuenta en **N changes not on the pedal**, porque no está en ella. Salir de la página con cambios sin guardar, o mientras se escribe o se actualiza la pedalera, pregunta antes.

## Editar

Las pestañas siguen las del configurador de escritorio:

- **Banks**: los 32 bancos a la izquierda, o en una fila arriba en un teléfono, con el abierto siempre a la vista; el nombre y la línea de información del banco; sus ocho botones colocados como en la pedalera, 1 a 4 arriba y A a D abajo, cada uno con su etiqueta y su primer comando, **+ held** o **+ twice** cuando tiene también esas listas, y una barra del color de lo que envía ese comando: Control Change, Program Change, Note, SysEx, Bank u otra cosa, como dice la leyenda de debajo. Pulsa un botón para editarlo, en tres partes de arriba abajo, como [en el configurador](03-the-configurator.md#buttons): **When pressed** (al pisar), diez comandos de A a J, o con **Twice** los que envían dos pulsaciones rápidas; **When held** (al mantener), otros diez; y **Light and label** (luz y etiqueta), las etiquetas, el modo del LED, el grupo exclusivo y las opciones del botón. Encima de cada lista, una frase dice qué hace, y lo vuelve a decir según la cambias: "Pressed, it sends 127 on CC 6 (channel 1), then 0 on the next press. Lighting it switches off the others of group 1." Nombra el control de un equipo, un preset o un banco cuando los conoce, y dice cuándo sale un off: en la pulsación siguiente, al soltar o tras mantener pulsado. Cada comando muestra los campos que necesita su tipo, como en el configurador, con una línea que dice qué hace, y una casilla **On** que lo [apaga](06-commands.md#apagar-un-comando) sin borrarlo. En un móvil, o en una ventana estrecha, cada comando está plegado en una línea que dice qué hace, "Sends 127 on CC 6 (channel 1)": tócalo para editarlo, con lo que se pliega el que estuviera abierto, y toca su letra para plegarlo; **Add a command** está al final de la lista. **Device…**, junto al tipo, rellena un comando desde el mapa MIDI de un equipo, y un CC o un Program Change muestra el nombre que le da el equipo, como [en el configurador](03-the-configurator.md#desde-el-mapa-midi-de-un-equipo); su última opción, **More devices…**, busca uno de los 589 equipos de la comunidad por fabricante o modelo, y solo entonces los carga, unos 170 kB. Debajo de los botones, **On entering this bank** y **Expression pedals in this bank**. **Save song** y **Load song**, junto al nombre del banco, guardan el banco como [archivo de canción](04-banks.md#canciones-un-banco-en-un-archivo-propio) y cargan uno en él. **Notes for the Stage view** guarda la nota del banco para [Stage](#stage). **Copy to banks…**, junto al nombre del botón, y **Replace commands…**, en **Edit** dentro del menú **File**, cambian muchos bancos a la vez, como [en el configurador](04-banks.md#muchos-bancos-a-la-vez).
- **Global**: todos los ajustes globales, en los grupos del configurador, con las mismas opciones y rangos.
- **Setlist**: cada posición con el nombre de la canción y su línea de información junto al número de banco, botones para moverla, quitarla o hacer sitio encima, y su puesto para arrastrarla ([Setlist](04-banks.md#setlist)). **Import setlist** lee uno exportado de otra app, como [en el configurador](04-banks.md#importar-un-setlist), y **Song MIDI** da lo que BandHelper u OnSong deberían enviar al cargar cada canción, con un botón **Copy** para cada una ([El MIDI de las canciones](04-banks.md#el-midi-de-las-canciones-para-bandhelper-y-onsong)).
- **Expression**, **Bank switches**, **SysEx**, **Combos**, **MIDI map** y **Preset names**, como en el configurador.

<img src="../../images/web_banks.png" width="600" alt="La pestaña Banks, editando un botón de la demo">

### Calibrar un pedal de expresión

Con la pedalera conectada, la pestaña Expression muestra cada pedal de expresión en directo: una barra con lo que lee el jack, de 0 a 4095, con las lecturas de talón, intermedias y punta marcadas, y el CC que envía con los ajustes de debajo. **Calibrate…** mide el pedal en tres pasos, con la pantalla de la pedalera diciendo dónde ponerlo (firmware 0.46 o posterior):

1. **Barrido.** Diez segundos moviendo el pedal despacio de talón a punta y vuelta. Encuentra los dos extremos y dice, como el [configurador de escritorio](08-expression.md#conectar-y-calibrar), si el cable, la polaridad o el potenciómetro parecen estar mal.
2. **Posiciones fijas.** Talón, un cuarto, la mitad, tres cuartos y punta, cuatro segundos cada una; **Skip** usa solo el barrido.
3. **Resultado.** Las lecturas de talón y punta, con un pequeño margen para que siempre se lleguen a 0 y 127, **Invert** para un pedal que lee más en el talón y, para un pedal que no sube por igual, las **Readings at ¼ ½ ¾** (firmware 1.41 o posterior), con una gráfica de lo que envía cada lectura ahora y calibrado. **Apply** las pone en la configuración abierta; **Write to pedal** las envía.

**Check**, una vez escrito, vuelve a barrer el pedal diez segundos, cuenta los valores que envía y señala cualquier salto de más de 20. El pedal simulado no tiene nada en los jacks que calibrar. La vista en directo, la calibración y la comprobación vienen del fork de geppo1988.

Cada cambio se comprueba al hacerlo. Si la configuración no se puede empaquetar, una línea roja bajo la cabecera dice qué está mal y dónde, y no se puede guardar ni escribir hasta arreglarlo.

Toda la página funciona con el teclado y con un lector de pantalla: cada campo tiene nombre, la pestaña, el banco, el botón y la pulsación que se editan van marcados como los actuales, y tras un clic o un cambio el foco se queda donde estaba. Los mensajes se leen en voz alta al aparecer.

## Deshacer y rehacer

**Undo** y **Redo**, en **Edit** dentro del menú **File**, deshacen el último cambio y lo rehacen, con Cmd+Z y Cmd+Shift+Z (Ctrl+Z y Ctrl+Y en Windows y Linux): un campo, un comando, un combo o una entrada del setlist añadidos o quitados, una canción cargada. Un campo que se está escribiendo cuenta en cuanto los pulsas. Mirar otra pestaña no es un cambio. Lo que cambia una sola acción es un solo paso, y el banco y el botón que se ven se quedan donde estaban. Deshace hasta 100 cambios; abrir otra configuración empieza de nuevo, y guardar no, así que deshacer más allá de un guardado vuelve a mostrar **Unsaved changes**.

## Guardar y escribir

El menú **File** guarda una configuración, en **Keep**, y hace copia de la pedalera; **Write to pedal** está a su lado.

- **Save as CSV** descarga la configuración como fichero CSV.
- **Copy a share link** mete la configuración en un enlace, para mandarlo a alguien del grupo o publicarlo en un foro: quien lo abre tiene la configuración abierta en la página, con las notas de los bancos y los setlists, para verla, cambiarla, guardarla o escribirla en su pedalera. **Copy the link** lo copia; **Share…**, donde el navegador lo tiene, lo manda a una app. Va todo en la parte de la dirección después de `#`, que el navegador nunca manda a un servidor: no se sube nada. Una configuración grande da un enlace largo, el de la demo unos 11 KB, y algunos chats y foros cortan enlaces tan largos; la página dice cuánto mide, y un enlace cortado lo dice al abrirlo, así que entonces manda el fichero CSV. Abrir un enlace con cambios sin guardar en la configuración abierta pregunta antes.
- **Print a cheat sheet** abre la configuración en una pestaña nueva como una página para imprimir, con un botón **Print**: los pulsadores de cada banco como en la pedalera y lo que envían en palabras, el setlist con sus tempos, los pedales y las combinaciones, como la hace [Cheat_Sheet](13-command-line-tools.md#cheat_sheet-una-página-para-imprimir). Si el navegador bloquea la pestaña, descarga la página. **Bank notes**, arriba en la página, añade las notas de la vista Stage.
- **Write to pedal** pregunta en qué slot escribir, lo lee, lo que tarda unos segundos, y lista lo que va a cambiar en él al escribir, como hace [Diff_Config](13-command-line-tools.md#diff_config-qué-cambia): el slot equivocado o un archivo viejo se ven antes de escribir nada. Si eliges otro slot, lee ese. **Write** no espera a la lista. Si el firmware de la pedalera es demasiado antiguo para una parte de la configuración, un recuadro dice qué, el firmware que necesita y dónde, como `Timer needs 1.66: Bank 3 MIX, button A`: **Go to Firmware** abre la pestaña que lo actualiza, y el botón de escribir pasa a decir **Write anyway**. Luego lo escribe y reinicia la pedalera: unos 12 segundos. Como con el configurador, escribir el slot que está en marcha pone la pedalera en pausa hasta el reinicio. Si la pedalera no acepta el slot pedido, no se escribe nada; si una escritura falla después de borrar el slot, la página lo dice, y hay que volver a escribirlo. El firmware anterior a 0.24 tiene una sola configuración, así que la página solo ofrece el slot 1.
- **Back up all slots** lee todos los slots que tienen configuración y luego los lista, un fichero CSV por slot: **Save all** los descarga juntos, o haz clic en uno para descargarlo solo. Puede que el navegador pregunte una vez si la página puede descargar varios ficheros. Si ningún slot tiene configuración, lo dice.
- **Previous versions** deshace una escritura. Cada **Write to pedal** guarda lo que tenía el slot, tal como lo leyó para listar los cambios, en el navegador: los cinco últimos de cada slot, y ninguno si el slot tenía lo mismo que el último guardado. Si se pulsó **Write** antes de que llegara la lista, el slot se lee igualmente antes. La lista los enseña del más reciente al más antiguo, con el slot, el nombre de la configuración y cuándo. **Write back to slot N** abre uno y pasa a **Write to pedal** con ese slot elegido, así que los cambios se ven antes de escribirlo, y esa escritura guarda a su vez lo que sustituye; **Open** lo abre para mirarlo; **Download** lo guarda como un fichero CSV. Al escribir en la pedalera simulada no se guarda ninguno. Se quedan en este navegador de este ordenador, y borrar los datos del sitio los elimina: descarga uno para guardarlo para siempre.

<img src="../../images/web_share.png" width="600" alt="Copy a share link: la configuración en un enlace">

## La pedalera en directo

La pantalla de la pedalera, sus LEDs y sus diez interruptores, como están en la pedalera, varias veces por segundo. Necesita firmware 0.27 o posterior; con uno más antiguo la pestaña lo dice. Pulsa un interruptor en la pantalla, con el ratón o con el dedo, para pulsarlo en la pedalera: queda pisado mientras lo mantienes, así que las pulsaciones largas también funcionan. Con el teclado, llega a un interruptor con Tab y mantén Espacio o Intro.

- Una línea bajo la pantalla dice el banco, el slot en marcha, y **asleep** o **safe mode** cuando la pedalera lo está.
- **Hardware self-test** prueba los interruptores, los LEDs y los jacks de expresión antes de un concierto, sin enviar nada: mira [El autotest del hardware](03-the-configurator.md#el-autotest-del-hardware). Firmware 1.40 o posterior.
- **Expression pedals** tiene un deslizador por pedal, del talón a la punta: al moverlo, el pedal se queda ahí, por encima de lo que haya en su jack, hasta pulsar **Let go**. Firmware 0.70 o posterior.
- **What the pedal sends** lista lo que llega de la pedalera por USB, también MMC y SysEx, pero no sus respuestas a la propia página. **clock** muestra también el clock MIDI, y **Clear** vacía la lista.

<img src="../../images/web_live.png" width="600" alt="Live pedal con la pedalera simulada, los pedales de expresión y lo que envía">

## Stage

La canción en la que estás, legible a unos pasos, para una tablet o un portátil en un pie de micro. **Full screen** la pone a pantalla completa, y la página impide que la pantalla se apague mientras la pestaña está abierta. Sigue a la pedalera varias veces por segundo, desde el firmware 0.27:

<img src="../../images/web_stage.png" width="600" alt="Stage a pantalla completa en una tablet: la canción, su nota y la siguiente">

- el nombre del banco, en grande, y su línea de información;
- su puesto en el setlist, `FULL SET · 3 of 10`, y la canción siguiente, `Next: S04 · song 4`, o `Last song`;
- el tempo, `120 BPM`, mientras la pedalera manda clock MIDI por USB, y el compás y el tiempo, `bar 5 · 3`, mientras el clock corre tras un Start; los tiempos del compás son los de **Bar and beat on the display**, 4 si no se ha puesto;
- el banco que **Bank Up** o **Bank Down** muestran antes de confirmarlo, con `Bank_Preview` activado;
- la nota del banco, de **Notes for the Stage view** en la pestaña Banks: la tonalidad, una cejilla, entradas, la letra;
- los ocho botones como recuadros grandes, 1 a 4 arriba y A a D abajo, con sus etiquetas como las muestra la pedalera y los toggles encendidos en color.

El setlist, la línea de información y las notas salen de la configuración abierta en la página, así que abre la que lleva la pedalera, o léela de la pedalera y abre luego el CSV con las notas. Si el nombre del banco ahí no es el de la pedalera, la vista la toma por otra configuración y muestra solo el banco y los botones de la pedalera. Un banco que está en varios setlists se sitúa en el primero que lo tiene, y sigue en ese mientras los bancos siguientes también estén en él; **Setlist** elige uno a mano.

Las notas se guardan en el CSV, en una columna `Notes` de `Bank_Naming`, y en el archivo de canción guardado desde el banco; la pedalera nunca las tiene, así que escribirlas no cambia nada en ella, y leer una configuración de la pedalera no trae ninguna. El configurador de escritorio las conserva al guardar. En un iPad, Safari no tiene Web MIDI: mira [En un iPad o un iPhone](#en-un-ipad-o-un-iphone).

## En un iPad o un iPhone

Safari no tiene Web MIDI, y en iOS todos los navegadores son Safari por dentro. Algunas apps añaden Web MIDI a las páginas que abren: **Web MIDI Browser**, gratis en el App Store, es una. Activa **SysEx** en sus ajustes, que viene desactivado, y luego abre la página en ella y conecta la pedalera al puerto USB-C del iPad, o mediante el adaptador de Lightning a USB 3 para cámaras de Apple con su cargador enchufado; la pedalera funciona con la corriente de su cable USB.

Conectar, leer y escribir slots, editar, **Live pedal** y **Stage** funcionan como en un ordenador. **Full screen** cubre la página en vez de la pantalla, que estas apps no dan a una página, con **×** en la esquina para salir. **Save as CSV**, un archivo de canción y la chuleta abren el menú de compartir, donde **Guardar en Archivos** los guarda. El firmware no se puede actualizar: ningún navegador de iOS tiene WebUSB, así que usa un ordenador. La primera visita descarga Python y pandas, unos 20 MB; mejor con wifi.

## Firmware

La página lleva el firmware más nuevo, el de la última release. Cuando conectas una pedalera con uno más antiguo, un aviso arriba lo dice, con **Update to** y la versión: púlsalo y empieza la actualización, sin archivo que descargar ni elegir. En la pestaña **Firmware**, **Use** y la versión carga ese mismo archivo.

O elige un fichero `.dfu` de las [releases](https://github.com/Charles5150/midi-commander-custom/releases) y pulsa **Update**. La página comprueba antes el fichero, como `Update_Firmware.py`, y rechaza uno que no sea una imagen para esta pedalera. Después:

1. Pide a la pedalera que se reinicie en su modo de actualización (firmware 0.58 o posterior).
2. La primera vez, el navegador pregunta qué dispositivo puede usar la página: elige el que se llama **STM32 BOOTLOADER** o **DFU in FS Mode**.
3. Borra las páginas del firmware, escribe el fichero, lo vuelve a leer entero para comprobarlo y arranca otra vez la pedalera. Unos 15 segundos.

El bootloader y las configuraciones no se tocan nunca. Una pedalera con firmware más antiguo, o con el de fábrica, se pone en modo de actualización a mano: mantén **Bank Down** y **D** mientras la enchufas, pulsa **Update** y elígela. Así tampoco la primera grabación necesita tener nada instalado.

En Windows el bootloader necesita el controlador WinUSB, igual que para `dfu-util`: instálalo una vez con [Zadig](https://zadig.akeo.ie) para el dispositivo `STM32 BOOTLOADER`. En Linux el navegador necesita la regla de udev de [Primeros pasos](02-getting-started.md#1-flashea-el-firmware) para llegar a él.

## Cuando algo falla

- **No se pudo cargar el Python del configurador.** La página lee, comprueba y empaqueta las configuraciones con el mismo Python de las herramientas, que el navegador descarga de cdn.jsdelivr.net la primera vez. Sin conexión, o con ese sitio bloqueado por una extensión o una red de empresa, la página de inicio lo dice en rojo, con **Reload the page**. La pedalera en directo y el firmware funcionan sin él; abrir, leer y escribir una configuración no, y una pedalera simulada arranca vacía.
- **Un archivo que no es una configuración** se rechaza diciendo lo que le falta, y la configuración abierta sigue abierta.
- **La demo o una plantilla no se descarga**, sin conexión por ejemplo: la página lo dice, y la configuración abierta sigue abierta.
- **Una parte de la configuración se queda fuera.** El firmware anterior a 0.90 no admite el mapa MIDI ni las etiquetas de pulsación larga, y el anterior a 0.26 no admite la doble pulsación: **Write to pedal** escribe el resto, dice qué ha dejado fuera y mantiene la configuración marcada como **Unsaved changes**, porque la pedalera no la tiene entera; **N changes not on the pedal** no dice nada hasta que se vuelve a leer el slot.
- **Una cadena SysEx que la pedalera no enviaría tal cual**, con un byte que no es hexadecimal, uno mayor que `7F` o más de 23 bytes, se señala en la línea roja bajo la cabecera, y la configuración no se puede guardar ni escribir hasta corregirla.
- **El navegador no permitió el MIDI.** Chrome recuerda la negativa. La página dice cómo volver a permitirlo: el icono a la izquierda de la barra de direcciones, la configuración del sitio, **Dispositivos MIDI** («Controlar y reprogramar tus dispositivos MIDI» en Chrome) en Permitir, y recargar.
- **La pedalera no contesta.** Una Midi Commander que aparece pero no responde casi seguro lleva el firmware de MeloAudio: la página lo dice y abre la pestaña Firmware, donde se actualiza poniendo la pedalera en modo de actualización a mano.
- **Writing failed: no answer 65 from the pedal. Nothing was changed.** Se le ha pedido el slot tres veces a la pedalera y no ha confirmado que lo tenga, así que no se ha borrado nada, ni en ese slot ni en otro. Desenchúfala, vuelve a enchufarla y escribe otra vez.
- **Una actualización falló** con la pedalera ya en su modo de actualización: se queda en él, con la pantalla apagada, y la pestaña Firmware lo dice. Pulsa **Update** otra vez con el mismo archivo; no hace falta conectar antes la pedalera.

Un mensaje que hay que leer con calma se queda bajo la cabecera hasta cerrarlo con ×, o hasta que se conecta la pedalera. Un error en la esquina también se queda hasta cerrarlo con ×; los demás mensajes de ahí se van a los pocos segundos.

## Ejecutarlo desde el repositorio

La página es `web/index.html`, y carga los ficheros Python de `python/lib`. La pedalera simulada es `web/pedal-sim.wasm`, compilada a partir de las fuentes del firmware con `firmware/sim/build.sh` (mira [su README](../../../firmware/sim/README.md)). Para probar un cambio, sirve la raíz del repositorio y abre la página allí:

```bash
python3 -m http.server 8000
```

y luego `http://localhost:8000/web/`. Web MIDI y WebUSB funcionan en `localhost` sin HTTPS.

---

[← Herramientas de línea de comandos](13-command-line-tools.md) · [Índice](README.md)
