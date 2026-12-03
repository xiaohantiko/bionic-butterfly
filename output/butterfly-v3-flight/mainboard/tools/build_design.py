#!/usr/bin/env python3
"""Build a reviewable circuit definition; no footprints or manufacturing output."""
from pathlib import Path
import json, math, re

ROOT = Path(__file__).resolve().parent.parent
components = []

def component(ref, value, sheet, pins, footprint='', note=''):
    components.append(dict(ref=ref, value=value, sheet=sheet,
        pins=[dict(number=str(n), name=name, net=net, type=typ) for n,name,net,typ in pins],
        footprint_candidate=footprint, note=note))

def passive(ref,value,sheet,a,b,footprint='0402',note=''):
    component(ref,value,sheet,[(1,'1',a,'Passive'),(2,'2',b,'Passive')],footprint,note)

def port(ref,value,sheet,nets,note=''):
    component(ref,value,sheet,[(i+1,str(i+1),n,'Passive') for i,n in enumerate(nets)],
              'Direct solder pads; geometry TBD',note)

# MCU/IMU entries are independently transcribed and reviewed in mcu-pins.json.
core=json.loads((ROOT/'mcu-pins.json').read_text())
for c in core:
    component(c['ref'],c['value'],c['sheet'],[(p['number'],p['name'],p['net'],p['type']) for p in c['pins']],c['footprint_candidate'],c['note'])

component('U3','TPS62163DSGR','power',[(1,'PGND','GND','Passive'),(2,'VIN','BAT_RAW','Passive'),(3,'EN','BAT_RAW','IN'),(4,'AGND','GND','Passive'),(5,'FB','GND','IN'),(6,'VOS','5V','IN'),(7,'SW','BUCK_SW','OUT'),(8,'PG','5V_PG','OUT'),('EP','PAD','GND','Passive')],'WSON-8 DSG 2x2 mm; EP numbering to verify','Fixed 5 V variant: FB tied to GND. VOS senses after inductor.')
component('U4','TLV75533PDBVR','power',[(1,'IN','5V','Passive'),(2,'GND','GND','Passive'),(3,'EN','5V','IN'),(4,'NC',None,'Passive'),(5,'OUT','3V3','OUT')],'SOT-23-5 DBV','3.3 V logic supply, not actuator power.')
port('J1','2S battery + mid sense','power',['BAT_RAW','BAT_MID','GND'],'Pin order is our board definition, not an existing battery connector pinout.')
passive('C1','10uF 16V X7R','power','BAT_RAW','GND','0805','Effective capacitance under DC bias must be checked.')
passive('C2','22uF 10V X7R','power','5V','GND','0805','Effective output C and stability must follow TPS6216x datasheet.')
passive('L1','2.2uH power inductor','power','BUCK_SW','5V','TBD','Saturation rating above worst-case peak current, including current-limit tolerance; vendor part not selected.')
passive('R1','10k 1%','power','3V3','5V_PG')
passive('C3','1uF 10V X7R','power','5V','GND','0603')
passive('C4','4.7uF 10V X7R','power','3V3','GND','0603','LDO output effective capacitance and ESR per datasheet.')
for ref,net in [('TP1','BAT_RAW'),('TP2','5V'),('TP3','3V3'),('TP4','GND')]: port(ref,net+' test','power',[net])

# MCU support circuitry.
for ref in ['C5','C6','C7']:passive(ref,'100nF 10V X7R','core','3V3','GND')
passive('C8','4.7uF 10V X7R','core','3V3','GND','0603')
passive('C9','4.7uF low ESR','core','VCAP1','GND','0603','UFQFPN48 single-VCAP package requirement. Do not feed any load from VCAP1.')
passive('R2','0R','core','3V3','VDDA','0402','Analog feed link; assess supply filtering and placement.')
passive('C10','100nF 10V X7R','core','VDDA','GND')
passive('C11','1uF 10V X7R','core','VDDA','GND','0603')
passive('C12','100nF 10V X7R','core','3V3','GND','0402','VBAT bypass, not battery input.')
passive('R3','10k','core','3V3','NRST')
passive('C13','100nF 10V X7R','core','NRST','GND')
passive('R4','10k','core','BOOT0','GND')
passive('R24','10k','core','BOOT1','GND')
port('JP1','BOOT0 service pads','core',['BOOT0','3V3'],'Open in normal operation; service access only.')
component('Y1','8MHz quartz CL=8pF candidate','core',[(1,'OSC','HSE_IN','Passive'),(2,'CASE','GND','Passive'),(3,'OSC','HSE_OUT','Passive'),(4,'CASE','GND','Passive')],'2016 4-pad candidate; exact part unselected','Pin numbering, ESR, drive level and load caps must match final crystal.')
passive('C14','12pF C0G provisional','core','HSE_IN','GND','0402','For CL=8pF and assumed 2pF parasitic. Not a selected crystal qualification.')
passive('C15','12pF C0G provisional','core','HSE_OUT','GND','0402')
port('J2','SWD + reset','core',['3V3','GND','SWDIO','SWCLK','NRST'],'3V3 is debugger target-voltage reference; do not inject a second supply.')
port('J3','Independent log UART','core',['LOG_TX','LOG_RX','GND'],'3.3 V logic USB-UART only; power pin intentionally absent.')

# SPI sensor, CRSF connector and ADC measurement.
passive('C16','100nF 10V X7R','sense','3V3','GND','0402','At U2 VDDIO.')
passive('C17','100nF 10V X7R','sense','3V3','GND','0402','At U2 VDD.')
passive('R5','10k','sense','IMU_CS','3V3')
port('J4','ELRS receiver - board view','sense',['5V','GND','CRSF_RX','CRSF_TX'],'Board RX connects receiver TX; board TX connects receiver RX. 5 V is supply, UART is 3.3 V logic pending exact receiver revision check.')
passive('R6','100R','sense','CRSF_TX_MCU','CRSF_TX')
passive('R7','100R','sense','CRSF_RX','CRSF_RX_MCU')
passive('C18','4.7uF 10V X7R','sense','5V','GND','0603','At receiver supply pads; validate WiFi/startup transients.')
passive('R8','100k 0.1%','sense','BAT_RAW','VBAT_ADC')
passive('R9','33k 0.1%','sense','VBAT_ADC','GND')
passive('C19','10nF 10V X7R','sense','VBAT_ADC','GND')
passive('R10','68k 0.1%','sense','BAT_MID','VMID_ADC')
passive('R11','33k 0.1%','sense','VMID_ADC','GND')
passive('C20','10nF 10V X7R','sense','VMID_ADC','GND')
port('J5','Future feedback test pads','sense',['FB_SCL','FB_SDA','GND'],'GPIO/I2C resource reservation only: no selected feedback sensor, no pullups, no completed motor-position loop.')

# Candidate actuator power and logic; no link from BAT_RAW to ACT_IN.
component('U5','TPS22810DRVR','actuator',[(1,'VOUT','ACT_SW','OUT'),(2,'QOD','ACT_QOD','Passive'),(3,'CT','ACT_CT','Passive'),(4,'GND','GND','Passive'),(5,'EN/UVLO','ACT_PWR_EN','IN'),(6,'VIN','ACT_IN','Passive'),(7,'EP','GND','Passive')],'WSON-6 DRV 2x2 mm + EP','3 A silicon rating is not a validated board current rating; no active current limiting.')
component('U6','INA180A2IDBVR','actuator',[(1,'OUT','CURRENT_OUT','OUT'),(2,'GND','GND','Passive'),(3,'IN+','ACT_SW','IN'),(4,'IN-','ACT_V','IN'),(5,'VS','3V3','Passive')],'SOT-23-5 DBV pinout A','Gain 50. Measurement only; reverse/regenerative current not quantified by this unidirectional circuit.')
for ref,pwm,out in [('U7','PWM_L_MCU','PWM_L_BUF'),('U8','PWM_R_MCU','PWM_R_BUF')]:
    component(ref,'SN74AHCT1G125DBVR','actuator',[(1,'/OE','PWM_OE_N','IN'),(2,'A',pwm,'IN'),(3,'GND','GND','Passive'),(4,'Y',out,'OUT'),(5,'VCC','5V','Passive')],'SOT-23-5 DBV','No Ioff isolation claim. Selected servo must accept 5 V logic and its power-off behavior must be tested.')
component('U9','SN74LVC1G06DBVR','actuator',[(1,'NC',None,'Passive'),(2,'A','ACT_SIG_EN','IN'),(3,'GND','GND','Passive'),(4,'Y','PWM_OE_N','OUT'),(5,'VCC','3V3','Passive')],'SOT-23-5 DBV','Open-drain inverter powered at 3.3 V; high ACT_SIG_EN pulls 5 V /OE low. Confirm output tolerance from official datasheet.')
port('J6','Matched actuator power input','actuator',['ACT_IN','GND'],'Only a verified voltage source for the selected actuator. No connection to BAT_RAW in this revision.')
port('J7','Left position servo','actuator',['GND','ACT_V','PWM_L'],'Not a bare motor connection; connector pin order must be adapted to real servo.')
port('J8','Right position servo','actuator',['GND','ACT_V','PWM_R'],'Not a bare motor connection.')
passive('R12','47k','actuator','ACT_PWR_EN','GND')
passive('C21','10nF 25V X7R','actuator','ACT_CT','GND','0402','Slew rate starting point for bench validation.')
passive('C22','10uF 16V X7R','actuator','ACT_IN','GND','0805')
passive('C23','22uF 16V X5R','actuator','ACT_V','GND','0805','Capacitance is provisional, not a validated anti-brownout design.')
passive('R13','100R pulse-rated TBD','actuator','ACT_SW','ACT_QOD','0603','Check discharge current and pulse energy against total load capacitance.')
passive('R14','10mOhm 1% >=0.25W','actuator','ACT_SW','ACT_V','0805','Kelvin connections. 3 A gives 90mW nominal shunt dissipation; qualify pulse and thermal limits.')
passive('C24','100nF 10V X7R','actuator','3V3','GND','0402','At INA180.')
passive('R15','1k','actuator','CURRENT_OUT','CURRENT_ADC')
passive('C25','10nF 10V X7R','actuator','CURRENT_ADC','GND')
passive('R16','1k','actuator','5V','PWM_OE_N','0402','Verify /OE rise time against AHCT input transition limit, including layout capacitance.')
passive('R17','47k','actuator','ACT_SIG_EN','GND')
passive('R18','100R','actuator','PWM_L_BUF','PWM_L')
passive('R19','100R','actuator','PWM_R_BUF','PWM_R')
passive('R20','100k','actuator','PWM_L','GND')
passive('R21','100k','actuator','PWM_R','GND')
passive('C26','100nF 10V X7R','actuator','5V','GND','0402','At U7.')
passive('C27','100nF 10V X7R','actuator','5V','GND','0402','At U8.')
passive('R22','100k','actuator','PWM_L_MCU','GND')
passive('R23','100k','actuator','PWM_R_MCU','GND')
passive('C28','100nF 10V X7R','actuator','3V3','GND','0402','At U9.')

sources=[
 {'title':'ST STM32F411xC/xE datasheet','url':'https://www.st.com/resource/en/datasheet/stm32f411ce.pdf'},
 {'title':'ST STM32F411 reference manual RM0383','url':'https://www.st.com/resource/en/reference_manual/dm00119316-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf'},
 {'title':'ST LSM6DSO datasheet','url':'https://www.st.com/resource/en/datasheet/lsm6dso.pdf'},
 {'title':'TI TPS6216x datasheet','url':'https://www.ti.com/lit/ds/symlink/tps62160.pdf'},
 {'title':'TI TLV755P datasheet','url':'https://www.ti.com/lit/ds/symlink/tlv755p.pdf'},
 {'title':'TI TPS22810 datasheet','url':'https://www.ti.com/lit/ds/symlink/tps22810.pdf'},
 {'title':'TI INA180 datasheet','url':'https://www.ti.com/lit/ds/symlink/ina180.pdf'},
 {'title':'TI SN74AHCT1G125 datasheet','url':'https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf'},
 {'title':'TI SN74LVC1G06 datasheet','url':'https://www.ti.com/lit/ds/symlink/sn74lvc1g06.pdf'},
 {'title':'ExpressLRS receiver wiring','url':'https://www.expresslrs.org/quick-start/receivers/wiring-up/'},
 {'title':'ExpressLRS flight controller configuration','url':'https://www.expresslrs.org/quick-start/receivers/configuring-fc/'},
 {'title':'Happymodel EP2 TCXO specifications','url':'https://www.happymodel.cn/index.php/2022/11/07/2-4g-elrs-ep1-ep2-ep1dual-tcxo-receiver/'}]
design=dict(title='Butterfly V3 Mainboard - schematic draft',revision='V3-MB-0.1',date='2026-09-08',
 sheets=[dict(id='power',title='01 POWER'),dict(id='core',title='02 MCU AND DEBUG'),dict(id='sense',title='03 IMU CRSF AND SENSE'),dict(id='actuator',title='04 POSITION SERVO INTERFACE')],
 components=components,sources=sources,manufacturing_ready=False)
ROOT.mkdir(parents=True,exist_ok=True)
(ROOT/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
md=['# V3 主板逐元件连接表','','由 `design.json` 生成；NC 是明确不接。封装栏仅候选，未绑定 PCB。电源和执行器待核条件见 README。','']
for s in design['sheets']:
 md += ['## '+s['title'],'']
 for c in [c for c in components if c['sheet']==s['id']]:
  md += ['### '+c['ref']+' · '+c['value'],'','候选封装：'+c['footprint_candidate'],'',c['note'],'','| 物理脚 | 引脚名 | 网络 |','|---|---|---|']
  md += [f"| {p['number']} | {p['name']} | {p['net'] or 'NC'} |" for p in c['pins']]
  md += ['']
(ROOT/'connections.md').write_text('\n'.join(md)+'\n')
refs=[c['ref'] for c in components]; assert len(refs)==len(set(refs))
for c in components:
 assert len(c['pins'])==len({p['number'] for p in c['pins']}),c['ref']
nets={}
for c in components:
 for p in c['pins']:
  if p['net']: nets.setdefault(p['net'],[]).append(c['ref']+'.'+p['number'])
orphans={k:v for k,v in nets.items() if len(v)<2}
assert not orphans,orphans
vbat=8.4*33/(100+33);vmid=4.2*33/(68+33)
result=dict(component_count=len(components),pin_count=sum(len(c['pins']) for c in components),net_count=len(nets),orphan_nets=orphans,
 total_battery_adc_at_8v4=vbat,midpoint_adc_at_4v2=vmid,adc_input_under_3v3=(max(vbat,vmid)<3.3),
 current_sense_volts_per_amp=0.01*50,shunt_watts_at_3a=3**2*0.01,
 uart_pclk_hz=84000000,uart_brr=200,uart_actual_baud=84000000/200,uart_error_percent=0,
 adc_pclk2_hz=84000000,adc_required_prescaler=4,adc_planned_clock_hz=84000000/4,
 adc_datasheet_max_hz=36000000,adc_planned_clock_within_limit=(84000000/4<=36000000),
 adc_clock_configuration_implemented=False,
 ldo_heat_at_100ma_w=(5-3.3)*0.1,nominal_5v_budget_ma=500,
 hardware_tested=False,native_erc_run=False,pcb_drc_run=False,flight_tested=False,
 limits=['Arithmetic and pin/net consistency only. Not an electrical simulation or physical measurement.',
 'Actual ADC acquisition settling, VREF accuracy and unpowered injection remain unverified.',
 'No BOM procurement/footprint/PCB/manufacturing qualification.'])
(ROOT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
