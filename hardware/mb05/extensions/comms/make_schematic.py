"""Generate an editable harness schematic, then check actual encoded pin networks."""
import csv
import json
from pathlib import Path
import re
import sys
import zipfile

HERE=Path(__file__).resolve().parent
MB=HERE.parents[1]
ROOT=MB.parents[1]
sys.path.insert(0,str(ROOT/'output/butterfly-v3-flight/mainboard-v0.2/tools'))
import build_eda

def component(ref,value,package,note,pins):
    return dict(ref=ref,sheet='exp',value=value,footprint_candidate=package,note=note,
                pins=[dict(number=str(num),name=name,net=net,type=kind) for num,name,net,kind in pins])

def pair(ref,value,package,note,left,right):
    return component(ref,value,package,note,[(1,'1',left,'Passive'),(2,'2',right,'Passive')])

def generate():
    name='Butterfly-MB05-COMMS-Bench-Accessory'
    build_eda.PROJECT=name
    build_eda.NAMESPACE='butterfly-comms-detachable-20261203/'
    design=dict(title='MB05 Bench radio and infrared accessory',author='赵栩晗',revision='COMMS0.1',date='2026-12-03',
                sheets=[dict(id='exp',title='WIRING - ESP32-C3 / 38kHz IR / MB05 one-way telemetry')],manufacturing_ready=False)
    design['components']=[
        component('J1','To MB0.5 J3','3 MB pads / 2 insulated wires','Observe board pin numbers. Pin 2 intentionally open; no power connection to MB0.5.',[(1,'MB_LOG_TX','MB_TX','IN'),(2,'MB_LOG_RX',None,'Passive'),(3,'GND','GND','Passive')]),
        component('A1','ESP32-C3-DevKitM-1','Factory development board (PCB antenna)','Breakout only used header contacts shown. Supply via its own Micro-USB. UART1 TX on GPIO7 unconnected. Never join 3V3 or 5V to mainboard.',[('J1.2','3V3','A3V3','OUT'),('J1.1','GND','GND','Passive'),('J1.5','GPIO3','IR_OUT','IN'),('J3.11','GPIO4','UART_RX','IN'),('J3.10','GPIO5','LED_GPIO','OUT'),('J3.8','GPIO7_TX',None,'OUT')]),
        component('U1','SN74LVC1G17DBVR','SOT-23-5 on 0.95mm breakout','Non-inverting Schmitt buffer; Ioff input partial power-down. Powered on the accessory side only.',[(1,'NC',None,'Passive'),(2,'A','UART_A','IN'),(3,'GND','GND','Passive'),(4,'Y','UART_RX','OUT'),(5,'VCC','A3V3','IN')]),
        component('U2','TSOP38438','Vishay Minicast through-hole','Output goes low on a received 38kHz burst. Verify pin 1 against manufacturer drawing.',[(1,'OUT','IR_OUT','OUT'),(2,'GND','GND','Passive'),(3,'VS','IR_SUPPLY','IN')]),
        pair('R1','1k','1/8W or 1/4W axial','Series protection on log input, not a level converter.','MB_TX','UART_A'),
        pair('R2','100k','1/8W or 1/4W axial','Local pulldown on A; prevents floating when mainboard off or cable unplugged. No pullup into unpowered mainboard.','UART_A','GND'),
        pair('C1','100nF','Ceramic >=10V','Local U1 VCC bypass close to pins 5 and 3.','A3V3','GND'),
        pair('R3','100R','1/8W or 1/4W axial','Series filter resistor only for IR receiver.','A3V3','IR_SUPPLY'),
        pair('C2','1uF','Ceramic >=10V','Local supply filter at U2 pins 2 and 3.','IR_SUPPLY','GND'),
        pair('R4','680R','1/8W or 1/4W axial','Limits current of external red indicator; GPIO5 high lights it.','LED_GPIO','LED_A'),
        component('D1','Red LED','3 mm diffused','Use A/K marks, not lead length alone.',[('A','Anode','LED_A','Passive'),('K','Cathode','GND','Passive')])]
    (HERE/'wiring.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
    docs=build_eda.build_documents(build_eda.load_design(HERE/'wiring.json'))
    records,count=re.subn(r'"updateTime":\d+,"version":"\d+"','"updateTime":1796256000000,"version":"1796256000000"',build_eda.serialize(docs))
    assert count==len(docs)
    meta=dict(title=name,cbb_project=False,editorVersion='3.2.186',introduction=design['title'],tags='["Wiring review"]',description='Plug-in harness schematic; no PCB or footprints.')
    dest=HERE/(name+'.epro2')
    with zipfile.ZipFile(dest,'w') as out:
        for filename,data in [('project2.json',json.dumps(meta)+'\n'),(name+'.epru',records)]:
            out.writestr(zipfile.ZipInfo(filename,date_time=(2026,12,3,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    report=build_eda.validate_native(dest,design)
    nets=report['networkMembers']
    assert set(nets['MB_TX'])=={'J1.1','R1.1'}
    assert set(nets['UART_RX'])=={'U1.4','A1.J3.11'}
    assert set(nets['IR_OUT'])=={'U2.1','A1.J1.5'}
    assert not any(pin.startswith('J1.') for name in ('A3V3','IR_SUPPLY','LED_GPIO','UART_RX') for pin in nets[name])
    main=json.loads((MB/'design.json').read_text())
    source=next(comp for comp in main['components'] if comp['ref']=='J3')
    assert [pin['net'] for pin in source['pins']]==['LOG_TX','LOG_RX','GND']
    (HERE/'wire-check.json').write_text(json.dumps({key:report[key] for key in ('components','pins','connectedPins','explicitNC','namedNets','networkMembers','outputSha256','limitation')},ensure_ascii=False,indent=2)+'\n')
    with (HERE/'bom.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['位号','物料','规格','数量'])
        for item in design['components']:
            writer.writerow([item['ref'],item['value'],item['footprint_candidate'],1])
        writer.writerow(['附件','隔离缓冲转接板','SOT-23-5/6 0.95 mm 转 2.54 mm，仅 U1 未预焊时需要',1])
        writer.writerow(['附件','红外手持遥控器','38 kHz，标准 8 位地址 NEC；可先用已有兼容遥控器读键值',1])
        writer.writerow(['附件','USB 数据线','Micro-B 数据线，仅接扩展板',1])
        writer.writerow(['附件','面包板和短跳线','含两根主板信号/地导线，临时台架连接',1])
    print(report['components'],report['pins'],report['namedNets'],dest.name)

if __name__=='__main__':generate()
