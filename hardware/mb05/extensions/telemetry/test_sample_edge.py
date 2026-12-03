"""Inject a fault on the tick a status snapshot is due, and read the actual UART writes."""
import argparse
import json
import struct
import sys
from pathlib import Path

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_MCLASS, UC_MODE_THUMB, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'control'))
from emulate import rc_bytes, stats

PORTB_OUT, PORTB_IN, PORTA_IN, PORTC_IN = 0x40020418, 0x40020410, 0x40020010, 0x40020810
RC_SR, RC_DR, LOG_SR, LOG_DR = 0x40011000, 0x40011004, 0x40004400, 0x40004404


def capture(fault, image_base):
    image = image_base.with_suffix('.bin').read_bytes()
    with image_base.with_suffix('.elf').open('rb') as stream:
        tick = ELFFile(stream).get_section_by_name('.symtab').get_symbol_by_name('ticks')[0]['st_value']
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
    for start, size in ((0x08000000, 0x80000), (0x20000000, 0x20000), (0x40000000, 0x30000), (0xE000E000, 0x1000)):
        cpu.mem_map(start, size)
    cpu.mem_write(0x08000000, image)
    stack, entry = struct.unpack_from('<II', image)
    cpu.reg_write(UC_ARM_REG_SP, stack)
    cpu.reg_write(UC_ARM_REG_PC, entry)

    fifo = bytearray()
    tx = bytearray()
    outputs = 0
    power = gate = False

    def write_reg(address, value):
        cpu.mem_write(address, struct.pack('<I', value))

    def read_rc(dev, kind, address, size, value, ctx):
        if address == RC_SR:
            write_reg(address, int(bool(fifo)) << 5)
        else:
            write_reg(address, fifo.pop(0) if fifo else 0)

    def write_gates(dev, kind, address, size, value, ctx):
        nonlocal outputs, power, gate
        new = (outputs | (value & 0xFFFF)) & ~(value >> 16)
        rising = new & ~outputs
        if not ready or not new & (1 << 10):
            power = False
        elif rising & (1 << 15):
            power = True
        if not (power and rail and new & (1 << 12) and new & (1 << 13)):
            gate = False
        elif rising & (1 << 5):
            gate = True
        outputs = new

    cpu.hook_add(UC_HOOK_MEM_READ, read_rc, begin=RC_SR, end=RC_DR)
    cpu.hook_add(UC_HOOK_MEM_WRITE, write_gates, begin=PORTB_OUT, end=PORTB_OUT)
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda dev, kind, a, s, val, ctx: tx.append(val & 0xFF),
                 begin=LOG_DR, end=LOG_DR)
    write_reg(LOG_SR, 1 << 7)
    for ms in range(260):
        failed = ms >= 200
        pg = not (failed and fault == '5V_PG')
        reset_n = not (failed and fault == 'FLIGHT_READY_N')
        ready = pg and reset_n
        rail = bool(ready and power and outputs & (1 << 12) and not (failed and fault == 'ACT_RAIL_OK'))
        feedback = gate and rail and not (failed and fault == 'ACT_SIG_EN')
        write_reg(PORTB_IN, (int(pg) << 14) | (int(reset_n) << 1))
        write_reg(PORTC_IN, int(rail) << 13)
        write_reg(PORTA_IN, int(feedback) << 12)
        write_reg(tick, ms)
        if ms % 50 == 0:
            fifo.extend(stats(100))
        if ms % 10 == 0:
            fifo.extend(rc_bytes(0, 0, 0, ms >= 20))
        for batch in range(32):
            cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC) | 1, 0, count=400)
            if not fifo and batch >= 4:
                break
        assert not fifo
    return tx.decode('ascii').splitlines()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', type=Path)
    parser.add_argument('--image', type=Path, default=HERE/'mb05-scope-log', help='shared path prefix for ELF and BIN')
    args = parser.parse_args()
    cases = ['healthy', '5V_PG', 'FLIGHT_READY_N', 'ACT_RAIL_OK', 'ACT_SIG_EN']
    results = {case: capture(case, args.image) for case in cases}
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2))
    for cause, samples in results.items():
        assert len(samples) == 2 and samples[0] == 'MB05,seq=0,run=1,rail=1', (cause, samples)
        assert samples[1] == f'MB05,seq=1,run={int(cause == "healthy")},rail={int(cause in ("healthy", "ACT_SIG_EN"))}', (cause, samples)
