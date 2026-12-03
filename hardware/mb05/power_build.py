"""Generate MB0.5 from MB0.4; no vendor Mac application or installed CAD required."""
import csv
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'output/butterfly-v3-flight/mainboard-v0.2/tools'))
import build_eda

BASE = ROOT / 'verification/2026-11-18-dynamics/power/board/design.json'
PROJECT = 'Butterfly-MB05-integrated-review'
SOURCES = [
    'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf',
    'https://www.ti.com/lit/ds/symlink/tps61040.pdf',
    'https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf',
    'https://www.onsemi.com/download/data-sheet/pdf/bss138lt1-d.pdf',
    'https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl3012/',
    'https://www.diodes.com/part/view/B130',
]


def generate():
    design = json.loads(BASE.read_text())
    design.update(revision='V3-MB-0.5', title='Butterfly MB0.5 - integrated protected pack interface, charger and dual servo', date='2026-12-03', manufacturing_ready=False)
    design['sources'].extend(url for url in SOURCES if url not in design['sources'])
    next(s for s in design['sheets'] if s['id'] == 'usb')['title'] = '05 USB-C 5V SINK AND INPUT FUSE'
    design['sheets'] += [dict(id='isolate', title='07 PROTECTED PACK AND FLIGHT DISCONNECT'),
                         dict(id='charge', title='08 5V BOOST AND TIMED CC-CV CHARGER')]
    entries = {c['ref']:c for c in design['components'] if c['ref']!='J6'}
    design['components'] = list(entries.values())

    def item(ref, value, sheet, package, note, pins):
        assert ref not in entries
        row = dict(ref=ref, value=value, sheet=sheet, footprint_candidate=package, note=note,
                   pins=[dict(number=str(n), name=label, net=net, type=kind) for n,label,net,kind in pins])
        entries[ref] = row
        design['components'].append(row)

    def passive(ref, value, sheet, start, end, package='0603', note=''):
        item(ref, value, sheet, package, note, [(1,'1',start,'Passive'),(2,'2',end,'Passive')])

    def transistor(ref, value, gate, source, drain, note):
        item(ref, value, 'isolate', 'SOT-23', note,
             [(1,'G',gate,'IN'),(2,'S',source,'Passive'),(3,'D',drain,'Passive')])

    for component in entries.values():
        for terminal in component['pins']:
            net = terminal['net']
            if net == 'ACT_IN':
                terminal['net'] = 'BAT_RAW'
            if net == 'VMID_ADC':
                terminal['net'] = 'VACT_ADC'
            if net == 'BAT_MID' and component['ref'] == 'R10':
                terminal['net'] = 'ACT_V'

    entries['J1'].update(value='Protected 2S pack harness', sheet='isolate',
                         note='1 protected P+, 2 insulated 10k NTC returned to P-, 3 protected P-. No raw cell connection; never use balance plug.')
    for terminal,net,label in zip(entries['J1']['pins'],['PACK_P','PACK_NTC','GND'],['P+','NTC','P-']):
        terminal.update(net=net,name=label)
    entries['TP1']['value'] = 'Switched pack voltage'
    entries['U5']['note'] = 'Supplied by switched BAT_RAW. MB0.4 sticky PWM interlock retained.'
    entries['TP41']['note'] = 'Protected USB supplies boost input and charge-status pullup.'
    entries['R10']['note'] = 'Flight actuator-rail monitor; not a cell-midpoint connection.'
    entries['U1']['note'] += ' MB0.5 VACT_ADC replaces cell midpoint; 68k / 33k divider on actuator output.'
    transistor('Q1','AO3401A','Q1_GATE','PACK_P','BAT_RAW','P-channel pack high side; drain-to-source body diode points from switched rail to pack. Never drive BAT_RAW externally.')
    transistor('Q2','BSS138LT1G','RUN_DRIVE','GND','Q1_GATE','Pulls Q1 gate low only when physical run switch is closed and VBUS absent.')
    transistor('Q3','BSS138LT1G','VBUS_GATE','GND','RUN_DRIVE','Raw socket VBUS overrides the manual switch independent of the MCU and downstream USB eFuse.')
    passive('R59','10k 1%','isolate','PACK_P','Q1_GATE')
    passive('R60','22k 1%','isolate','PACK_P','RUN_FEED')
    passive('JP2','RUN switch harness','isolate','RUN_FEED','RUN_DRIVE','Direct solder pads','External maintained SPST control switch: open OFF, closed FLIGHT. No motor current flows in this switch.')
    passive('R61','100k 1%','isolate','RUN_DRIVE','GND')
    passive('R62','10k 1%','isolate','VBUS_PORT','VBUS_GATE')
    passive('R63','100k 1%','isolate','VBUS_GATE','GND')
    item('U20','TPS61040DBVR','charge','SOT-23-5 DBV','DBV boost converter; EN follows protected USB.',
         [(1,'SW','CHG_SW','BI'),(2,'GND','GND','Passive'),(3,'FB','BOOST_FB','IN'),(4,'EN','USB_PROTECTED','IN'),(5,'VIN','USB_PROTECTED','IN')])
    passive('L2','10uH Coilcraft XFL3012-103MEC','charge','USB_PROTECTED','CHG_SW','Coilcraft XFL3012 3.2x3.2')
    item('D1','B130-13-F','charge','SMA DO-214AC','Cathode stripe/pad 1 at boost output.',
         [(1,'K','BOOST_OUT','Passive'),(2,'A','CHG_SW','Passive')])
    passive('R64','67.3k 0.1%','charge','BOOST_OUT','BOOST_FB')
    passive('R65','10k 0.1%','charge','BOOST_FB','GND')
    passive('C51','4.7uF 16V X7R','charge','USB_PROTECTED','GND','0805')
    passive('C52','10uF 25V X7R TDK C3216X7R1E106K160AB','charge','BOOST_OUT','GND','1206')
    passive('C53','10pF C0G','charge','BOOST_OUT','BOOST_FB')
    item('U21','LTC4079EDD#PBF','charge','DD DFN-10 3x3 P0.5 EP11','Timed CC/CV to protected P+ only; exposed pad is sole ground. No internal cell balancing.',
         [(1,'IN','BOOST_OUT','IN'),(2,'EN','CHG_EN','IN'),(3,'PROG','CHG_PROG','OUT'),
          (4,'NTCBIAS','NTCBIAS','OUT'),(5,'NTC','CHG_NTC','IN'),(6,'TIMER','CHG_TIMER','BI'),
          (7,'CHRG_N','CHRG_N','OUT'),(8,'FBG','CHG_FBG','BI'),(9,'FB','CHG_FB','IN'),
          (10,'BAT','PACK_P','OUT'),(11,'GND_EP','GND','Passive')])
    passive('R66','64.9k 1%','charge','BOOST_OUT','CHG_EN')
    passive('R67','10k 1%','charge','CHG_EN','GND')
    passive('R68','9.09k 1%','charge','CHG_PROG','GND')
    passive('R69','10.0k 0.1%','charge','NTCBIAS','CHG_NTC')
    passive('R70','1.00k 0.1%','charge','CHG_NTC','PACK_NTC', note='Series floor stops a shorted harness from disabling the LTC4079 NTC function.')
    passive('R71','1.50M 0.1%','charge','PACK_P','CHG_FB')
    passive('R72','249k 0.1%','charge','CHG_FB','CHG_FBG')
    passive('R73','100k 1%','charge','USB_PROTECTED','CHRG_N')
    passive('C54','100nF 5% C0G','charge','CHG_TIMER','GND','0805',note='18.2 nF/hour; allow verified low leakage and DC tolerance. Timer mode retains bad-battery timeout.')
    item('TP60','Charge activity probe','charge','Probe pad','Open-drain charge activity, not a full/protected indicator.',[(1,'CHRG_N','CHRG_N','Passive')])
    return design


def main():
    design = generate()
    path = HERE/'design.json'
    path.write_text(json.dumps(design, ensure_ascii=False, indent=2)+'\n')
    build_eda.PROJECT, build_eda.NAMESPACE = PROJECT, 'bf-mb05-20261203:'
    docs = build_eda.build_documents(build_eda.load_design(path))
    text, count = re.subn(r'"updateTime":\d+,"version":"\d+"','"updateTime":1796256000000,"version":"1796256000000"',build_eda.serialize(docs))
    assert count == len(docs)
    dest = HERE/(PROJECT+'.epro2')
    metadata = dict(title=PROJECT,cbb_project=False,editorVersion='3.2.186',introduction=design['title'],tags='["Review"]',description='Connectivity review only; schematic archive contains no manufactured PCB.')
    with zipfile.ZipFile(dest, 'w') as output:
        for name,data in [('project2.json',json.dumps(metadata,indent=2)+'\n'),(PROJECT+'.epru',text)]:
            output.writestr(zipfile.ZipInfo(name,date_time=(2026,12,3,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    readback=build_eda.validate_native(dest,design)
    members=readback['networkMembers']
    for net,pins in {
        'PACK_P':{'J1.1','Q1.2','R59.1','R60.1','R71.1','U21.10'},
        'PACK_NTC':{'J1.2','R70.2'},'CHG_SW':{'L2.2','D1.2','U20.1'},
        'BOOST_OUT':{'D1.1','R64.1','C53.1','C52.1','U21.1','R66.1'},
        'CHG_FB':{'U21.9','R71.2','R72.1'},'Q1_GATE':{'Q1.1','Q2.3','R59.2'},
        'RUN_DRIVE':{'Q2.1','Q3.3','JP2.2','R61.1'},
        'PWM_ARM_CLK':{'U1.41','U19.1','R58.1'},'PWM_CLR_N':{'U18.4','U19.6'}
    }.items():
        assert set(members[net])==pins,(net,members[net],pins)
    assert {'U5.6','Q1.3','C22.1','U3.2','U3.3','R8.1'} <= set(members['BAT_RAW'])
    assert 'ACT_IN' not in members and 'BAT_MID' not in members and 'VMID_ADC' not in members
    assert 'R10.1' in members['ACT_V'] and 'J1.3' in members['GND']
    (HERE/'power-netlist-readback.json').write_text(json.dumps(readback,ensure_ascii=False,indent=2)+'\n')
    with (HERE/'power-bom.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['Ref','Value','Sheet','Footprint_candidate','Engineering_note'])
        for row in design['components']:
            writer.writerow([row[key] for key in ('ref','value','sheet','footprint_candidate','note')])
    print(readback['status'],readback['components'],readback['pins'],readback['namedNets'])


if __name__ == '__main__':
    main()
