#!/bin/sh
set -eu
cd "$(dirname "$0")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
tool_dir=""
if command -v rustc >/dev/null; then
  tool_dir="$(rustc --print sysroot)/lib/rustlib/$(rustc -vV | awk '/^host:/{print $2}')/bin"
fi
output=mb05-scope
case "${1:-}" in
  telemetry) set -- -DMB05_BENCH_TELEMETRY; output=../extensions/telemetry/mb05-scope-log ;;
  '') set -- ;;
  *) exit 2 ;;
esac
clang --target=arm-none-eabi -mcpu=cortex-m4 -mthumb -std=c11 -Os -ffreestanding -fno-builtin -Wall -Wextra -Werror "$@" -c scope.c -o "$work/scope.o"
"${LD_LLD:-$tool_dir/gcc-ld/ld.lld}" -T board.ld "$work/scope.o" -o "$output.elf"
"${LLVM_OBJCOPY:-$tool_dir/rust-objcopy}" -O binary "$output.elf" "$output.bin"
