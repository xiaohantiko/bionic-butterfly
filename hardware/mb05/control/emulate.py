"""Execute the actual ARM binary; GPIO, tick time, UART and peripheral feedback are fixtures."""
import json
import struct
import sys
from pathlib import Path
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'output/butterfly-v3-flight/first-prototype-r01/control'))
from simulate_r01 import rc_bytes, crc8


def stats(q):
    body=bytes([20,70,70,q,0,0,0,0,0,0,0])
    return bytes([200,12])+body+bytes([crc8(body)])


def trial(fault,image_base=None,log_bytes=None,*,trace=None,rail_valid=None):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    for start,size in [(0x08000000,0x80000),(0x20000000,0x20000),(0x40000000,0x30000),(0xe000e000,0x1000)]: cpu.mem_map(start,size)
    image_base=image_base or HERE/'mb05-scope'
    image=image_base.with_suffix('.bin').read_bytes()
    cpu.mem_write(0x08000000,image);stack,entry=struct.unpack_from('<II',image)
    with image_base.with_suffix('.elf').open('rb') as stream:
        tick=ELFFile(stream).get_section_by_name('.symtab').get_symbol_by_name('ticks')[0]['st_value']
    def put(addr,value): cpu.mem_write(addr,struct.pack('<I',value))
    def read(addr): return struct.unpack('<I',cpu.mem_read(addr,4))[0]
    cpu.reg_write(UC_ARM_REG_SP,stack);cpu.reg_write(UC_ARM_REG_PC,entry)
    latch=0;permit=0;out=0;clock_edges=[];fifo=[];record=[]
    voltage_ok=True
    def write_port(dev,kind,addr,size,value,ctx):
        nonlocal out,latch,permit
        updated=(out|(value&65535))&~(value>>16)
        if not (updated&(1<<10)) or not voltage_ok:latch=0
        elif (updated & ~out)&(1<<15):latch=1;clock_edges.append(['power',time])
        qualified=latch and voltage_ok and (updated&(1<<12)) and (updated&(1<<13)) and read(0x40020810)&(1<<13)
        if not qualified:permit=0
        elif (updated & ~out)&(1<<5):permit=1;clock_edges.append(['pwm',time])
        out=updated
    def read_uart(dev,kind,addr,size,value,ctx):
        if addr==0x40011000: put(addr,(1<<5) if fifo else 0)
        else: put(addr,fifo.pop(0) if fifo else 0)
    cpu.hook_add(UC_HOOK_MEM_WRITE,write_port,begin=0x40020418,end=0x40020418)
    cpu.hook_add(UC_HOOK_MEM_READ,read_uart,begin=0x40011000,end=0x40011004)
    if log_bytes is not None:
        def intercept(dev,kind,addr,size,value,ctx):
            log_bytes.append(value&255)
        put(0x40004400,1<<7)
        cpu.hook_add(UC_HOOK_MEM_WRITE,intercept,begin=0x40004404,end=0x40004404)
    long_hold = fault == 'held-throttle'
    for time in range(3400 if long_hold else 355):
        voltage_ok=not (fault=='usb' and 70<=time<90)
        rail=latch and out&(1<<12) and not(fault=='dip' and 72<=time<75)
        if rail_valid is not None:
            rail=rail and rail_valid(time)
        if not voltage_ok:latch=0
        if not rail or not voltage_ok:permit=0
        put(0x40020410,(1<<14)|((1<<1) if voltage_ok else 0))
        put(0x40020810,(1<<13) if rail else 0);put(0x40020010,(1<<12) if permit else 0)
        if time%50==0: fifo.extend(stats(100))
        if time%10==0 and (fault!='timeout' or time<=70):
            arm=time>=20 and (long_hold or time!=330)
            if fault=='boot-high':arm=time!=330
            if long_hold:
                data=rc_bytes(float(time>=50),0,0,arm)
            else:
                data=rc_bytes(.35 if 50<=time<=70 and arm else 0,.25,0,arm)
            fifo.extend(data if fault!='bad-crc' or time<=70 else data[:-1]+bytes([data[-1]^255]))
        if fault=='lq-batch' and time==75:fifo.extend(stats(0)+stats(100)+rc_bytes(arm=True))
        put(tick,time)
        for _ in range(50):
            cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=400)
            if not fifo:break
        cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=400)
        assert not fifo
        record.append([time,int(bool(out&(1<<12))),permit,read(0x40000834),read(0x40000838)])
    pwm=[r[0] for r in record if r[2]]
    if trace is not None: trace.extend(record)
    if long_hold:
        assert 2990 <= max(pwm)-min(pwm) <= 3010
        assert all(not row[2] and row[3:]==[0,0] for row in record[3050:])
    if fault=='boot-high':assert min(pwm)>330
    else:
        assert 20<min(pwm)<40
        assert all(1470<=v<=1570 for row in record[50:70] for v in row[3:])
        if fault in ['timeout','bad-crc']:assert max(pwm) in (320,321),(fault,max(pwm),clock_edges)
        elif fault in ['usb','dip','lq-batch']:
            stop={'usb':70,'dip':72,'lq-batch':75}[fault]
            assert all(not r[2] for r in record[stop:330]) and max(pwm)>340
    return dict(case=fault,first_gate_on_ms=min(pwm),last_gate_on_ms=max(pwm),gate_edges_ms=[r[0] for prev,r in zip(record,record[1:]) if r[2]!=prev[2]],clock_edges=clock_edges)


if __name__=='__main__':
    results=[trial(fault) for fault in ('normal','boot-high','usb','dip','timeout','bad-crc','lq-batch')]
    (HERE/'arm-replay.json').write_text(json.dumps(results,indent=2)+'\n')
    print([(r['case'],r['gate_edges_ms']) for r in results])
