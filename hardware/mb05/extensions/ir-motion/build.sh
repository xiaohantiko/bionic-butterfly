#!/bin/sh
set -eu
cd "$(dirname "$0")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
tools=""
if command -v rustc >/dev/null; then
  tools="$(rustc --print sysroot)/lib/rustlib/$(rustc -vV | awk '/^host:/{print $2}')/bin"
fi
clang --target=arm-none-eabi -mcpu=cortex-m4 -mthumb -std=c11 -Os -ffreestanding -fno-builtin -Wall -Wextra -Werror -c ir_motion.c -o "$work/motion.o"
"${LD_LLD:-$tools/gcc-ld/ld.lld}" -T ../../control/board.ld "$work/motion.o" -o ir-motion-bench.elf
"${LLVM_OBJCOPY:-$tools/rust-objcopy}" -O binary ir-motion-bench.elf ir-motion-bench.bin
