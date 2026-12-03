"""Drive the compiled STM32 program with individual demodulated NEC transitions."""
import csv
import hashlib
import json
import struct
from pathlib import Path
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

BASE=Path(__file__).resolve().parent
IR,RAIL,LATCH=0x40020010,0x40020810,0x40020418

def frame(start,cmd,address=0x34,bad=False,short=False):
    time=start
    events={time:0}
    for delta in ([9000,2250,560] if short else [9000,4500]):
        time+=delta;events[time]=1-next(reversed(events.values()))
    if short:return events
    for byte in [address,address^255,cmd,cmd^(254 if bad else 255)]:
        for bit in range(8):
            time+=560;events[time]=1
            time+=1690 if (byte>>bit)&1 else 560;events[time]=0
    events[time+560]=1
    return events

def run(case):
    image=(BASE/'ir-motion-bench.bin').read_bytes()
    cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
    for addr,size in [(0x08000000,0x80000),(0x20000000,0x20000),(0x40000000,0x30000),(0xe000e000,0x1000)]:cpu.mem_map(addr,size)
    cpu.mem_write(0x08000000,image)
    stack,pc=struct.unpack_from('<II',image);cpu.reg_write(UC_ARM_REG_SP,stack);cpu.reg_write(UC_ARM_REG_PC,pc)
    with (BASE/'ir-motion-bench.elf').open('rb') as fh:
        tick=ELFFile(fh).get_section_by_name('.symtab').get_symbol_by_name('ticks')[0]['st_value']
    def put(addr,value):cpu.mem_write(addr,struct.pack('<I',value))
    def read(addr):return struct.unpack('<I',cpu.mem_read(addr,4))[0]
    gate=power=gpio=0;ready=1;rail=0;trace=[]
    def update(_cpu,kind,addr,size,value,extra):
        nonlocal gate,power,gpio
        new=(gpio|(value&0xffff))&~(value>>16)
        if not ready or not new&(1<<10):power=0
        elif new&~gpio&(1<<15):power=1
        if not (power and rail and new&(1<<12) and new&(1<<13) and ready):gate=0
        elif new&~gpio&(1<<5):gate=1
        gpio=new
    cpu.hook_add(UC_HOOK_MEM_WRITE,update,begin=LATCH,end=LATCH)
    events={}
    if case!='go-only':events.update(frame(25000,0x10))
    for start in range(200000,1600001,110000):
        if case in ['lease','short-repeat'] and start>200000:
            if case=='short-repeat':events.update(frame(start,0x11,short=True))
        elif case=='stop' and start==420000:events.update(frame(start,0x10))
        elif case=='stop' and start>420000:continue
        else:events.update(frame(start,0x11,address=0x55 if case=='other-address' else 0x34,bad=case=='corrupt'))
    level=1;prev=-1
    for time in sorted(set(events)|set(range(0,1700001,500))):
        if time in events:level=events[time]
        strap=not (case=='no-strap' or (case=='pull-strap' and 435000<=time<555000))
        ready=not(case=='usb' and 435000<=time<450000)
        if not ready:power=gate=0
        rail=bool(power and gpio&(1<<12) and not(case=='rail' and 435000<=time<450000))
        if not rail:gate=0
        put(0x40020410,((1<<14)|(1<<1) if ready else 0)|(0 if strap else 1<<9))
        put(IR,(level<<3)|(gate<<12));put(RAIL,int(rail)<<13)
        put(0x40000024,time);put(tick,time//1000)
        cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=240)
        if time//1000!=prev:
            prev=time//1000
            trace.append([prev,gate,read(0x40000834),read(0x40000838)])
    assert not read(0x4001100c) and not read(0x4000440c)
    actual=[row for row in trace if row[1]]
    if case in ('go-only','no-strap','other-address','corrupt'):assert not actual,case
    else:
        assert 270<=actual[0][0]<=285,(case,actual[:1])
        if case=='hold':
            assert 998<=actual[-1][0]-actual[0][0]<=1005
            assert min(row[2] for row in actual if row[2])==1508 and max(row[2] for row in actual)==1532
        elif case=='stop':assert 485<=actual[-1][0]<=495
        elif case=='lease':assert 430<=actual[-1][0]<=435
        elif case=='short-repeat':assert 315<=actual[-1][0]<=329
        else:assert 433<=actual[-1][0]<=435
    if case=='hold':
        with (BASE/'scope-registers.csv').open('w',newline='') as fh:
            writer=csv.writer(fh);writer.writerow(['sim_ms','model_pwm_permit','TIM4_CCR1_us','TIM4_CCR2_us']);writer.writerows(trace[::5])
    return {'case':case,'active_from_ms':actual[0][0] if actual else None,'last_active_ms':actual[-1][0] if actual else None,
            'min_nonzero_ccr_us':min((r[2] for r in actual if r[2]),default=0),'max_ccr_us':max((r[2] for r in actual),default=0)}

if __name__=='__main__':
    cases=['hold','lease','stop','pull-strap','usb','rail','go-only','no-strap','other-address','corrupt','short-repeat']
    evidence={'source':'simulated NEC edge input, injected tick/timer and gate feedback; no hardware','binary_sha256':hashlib.sha256((BASE/'ir-motion-bench.bin').read_bytes()).hexdigest(),'cases':[run(case) for case in cases]}
    (BASE/'result.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print([(r['case'],r['active_from_ms'],r['last_active_ms']) for r in evidence['cases']])
