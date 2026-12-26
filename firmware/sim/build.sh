#!/bin/sh
# Builds the simulator, the firmware's own sources for WebAssembly, into
# web/pedal-sim.wasm (or the path given). Needs clang and wasm-ld, from LLVM:
# on macOS `brew install lld`, on Debian and Ubuntu `apt install clang lld`.
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-"$here/../../web/pedal-sim.wasm"}
CC=${CC:-clang}

# From firmware/, so the list has no path with a space in it
case $out in /*) ;; *) out=$PWD/$out ;; esac
cd "$here/.."
src="
  sim/sim.c
  sim/sim_libc.c
  Core/Src/switch_router.c
  Core/Src/midi_cmds.c
  Core/Src/display.c
  Core/Src/tempo.c
  Core/Src/record.c
  Core/Src/expression.c
  Core/Src/editor.c
  Core/Src/kemper.c
  Core/Src/gt1000.c
  Core/Src/leds.c
  Core/Src/flash_midi_settings.c
  Core/Src/state_store.c
  Core/Src/restart_state.c
  Core/Src/sleep.c
  Core/Src/tiny_printf.c
  Core/Src/banner_store.c
  Core/Src/latency.c
  Core/Src/health.c
  Core/Src/midi_map.c
  USB_DEVICE/App/usbd_midi_if.c
  Middlewares/stm32-ssd1306-master/ssd1306/ssd1306.c
  Middlewares/stm32-ssd1306-master/ssd1306/ssd1306_fonts.c
"

# The stack first, below 0x10000; the flash at 0x10000, 256 kB (FLASH_BASE in
# include/stm32f1xx_hal.h); the module's own data above it, from 0x50000
$CC --target=wasm32 -O2 -std=gnu11 -ffreestanding -nostdlib -fno-builtin \
  -Wall -Wno-unused-function -Wno-unused-variable -Wno-unused-but-set-variable \
  -DSTM32F103xE -DSIM \
  -Isim/include -ICore/Inc -IUSB_DEVICE/App \
  -I"Middlewares/stm32-ssd1306-master/ssd1306" \
  -Wl,--no-entry -Wl,--stack-first -Wl,--global-base=327680 -Wl,-z,stack-size=65536 \
  -Wl,--export=__heap_base -Wl,--export=__data_end -Wl,--export=__stack_pointer -Wl,--export=__global_base \
  -o "$out" $src
echo "$out: $(wc -c < "$out" | tr -d ' ') bytes"
