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
component('U4','LT1962EMS8-3.3#PBF','power',[(1,'OUT','3V3','OUT'),(2,'SENSE','3V3','IN'),(3,'BYP',None,'Passive'),(4,'GND','GND','Passive'),(5,'/SHDN','5V','IN'),(6,'NC',None,'Passive'),(7,'NC',None,'Passive'),(8,'IN','5V','Passive')],'MSOP-8 MS8; replace old five-pin footprint','Reverse-output protected per ADI. SENSE Kelvin to C4 positive. Unused BYP MUST float; optional bypass would connect to OUT, not GND. 100 mA total design budget, not 300 mA board rating. E grade guaranteed 0..125 C.')
port('J1','2S battery + mid sense','power',['BAT_RAW','BAT_MID','GND'],'Pin order is our board definition, not an existing battery connector pinout.')
passive('C1','10uF 25V X7R TDK C3216X7R1E106K160AB','power','BAT_RAW','GND','1206','Exact candidate; effective capacitance at 8.4 V, temperature, tolerance and aging NOT yet closed.')
passive('C2','22uF 25V X5R TDK C3216X5R1E226M160AB','power','5V','GND','1206','Exact candidate; effective C at 5.20 V and TPS62163 stability/transients NOT yet closed.')
passive('L1','2.2uH Coilcraft XGL4020-222MEC','power','BUCK_SW','5V','Coilcraft XGL4020 land pattern; 4x4mm body','DCR max 21.5mOhm; 25 C saturation 2.7/4.4/6.2 A for 10/20/30% L reduction. Dynamic current-limit overshoot and hot operation require validation.')
passive('R1','10k 1%','power','3V3','5V_PG',note='PG is advisory only; it can float high in some unpowered/fault states. Not sole actuator permit.')
passive('C3','10uF 25V X7R TDK C3216X7R1E106K160AB','power','5V','GND','1206','At U4 IN; effective C >=1uF at 5.20 V required, pending DC-bias qualification.')
passive('C4','10uF 25V X7R TDK C3216X7R1E106K160AB','power','3V3','GND','1206','At U4 OUT/SENSE; effective C >=3.3uF, ESR <=3 ohm, no BYP. DC-bias qualification pending.')
passive('R25','3.0k 1%','power','3V3','GND','0603','Minimum-load provision. Included in total 100mA 3V3 output budget; not extra load outside that budget.')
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
component('Y1','ECS-80-12-30-JGN-TR 8MHz CL12pF','core',[(1,'XTAL','HSE_IN','Passive'),(2,'XTAL','HSE_XTAL_OUT','Passive')],'ECS ECX-53 TWO pads; 5.0x3.2mm body','ESR <=100ohm, C0<=5pF, drive <=100uW. Two interchangeable terminals; NO grounded case pads. PCB startup/frequency/drive qualification pending.')
passive('R28','0R','core','HSE_OUT','HSE_XTAL_OUT','0603','Crystal drive-tuning provision. Start with 0R; not proof that drive power is safe. Recheck startup margin after changes.')
passive('C14','18pF C0G Murata GRM1885C1H180JA01D','core','HSE_IN','GND','0603','50V +/-5%; assumes 3pF equivalent stray. Initial tuning value, not measured final load.')
passive('C15','18pF C0G Murata GRM1885C1H180JA01D','core','HSE_XTAL_OUT','GND','0603','Crystal side of R28. Match C14 and tune after PCB layout.')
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
component('U7','TXU0102DCUR','actuator',[(1,'B2Y','PWM_R_BUF','OUT'),(2,'GND','GND','Passive'),(3,'VCCA','3V3','Passive'),(4,'A2','PWM_R_MCU','IN'),(5,'A1','PWM_L_MCU','IN'),(6,'OE','ACT_SIG_EN','IN'),(7,'VCCB','VIO_PWM','Passive'),(8,'B1Y','PWM_L_BUF','OUT')],'VSSOP-8 DCU; NOT DCT','Both channels A to B. Active-high OE with R17 pulldown. Ioff/rail disconnect per TI, not a proof of full-system power sequencing or servo power-off isolation.')
component('U10','LT3008ITS8#TRMPBF','actuator',[(1,'/SHDN','BAT_RAW','IN'),(2,'GND','GND','Passive'),(3,'GND','GND','Passive'),(4,'GND','GND','Passive'),(5,'IN','BAT_RAW','Passive'),(6,'OUT','VIO_PWM','OUT'),(7,'ADJ','VIO_ADJ','IN'),(8,'NC',None,'Passive')],'TSOT-23-8 TS8; NOT DFN pin mapping','Nominal 4.5 V PWM signal supply ONLY, from 2S BAT_RAW. 20mA silicon capacity is not servo power. Reverse-input/output protection applies to this IC, not whole board.')
passive('R26','130k 0.1%','actuator','VIO_PWM','VIO_ADJ','0603','Upper resistor; reference/tolerance/bias bounds in correction report.')
passive('R27','20k 0.1%','actuator','VIO_ADJ','GND','0603','Lower resistor; nominal divider current 30uA; below 619k maximum allowed by LT3008.')
passive('C29','10uF 25V X7R TDK C3216X7R1E106K160AB','actuator','BAT_RAW','GND','1206','At U10 IN; effective C at 8.4 V pending.')
passive('C30','10uF 25V X7R TDK C3216X7R1E106K160AB','actuator','VIO_PWM','GND','1206','At U10 OUT; effective >=2.2uF and ESR<=3ohm per datasheet required; DC bias pending.')
port('TP5','PWM signal rail test','actuator',['VIO_PWM'],'Power measurement only; not actuator supply.')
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
passive('R17','47k','actuator','ACT_SIG_EN','GND')
passive('R18','470R 1%','actuator','PWM_L_BUF','PWM_L','0603','Limits signal short-to-GND current for stated rail range; not external overvoltage protection. Check edge and input current with actual servo.')
passive('R19','470R 1%','actuator','PWM_R_BUF','PWM_R','0603','Same requirements as R18.')
passive('R20','100k','actuator','PWM_L','GND')
passive('R21','100k','actuator','PWM_R','GND')
passive('C26','100nF 10V X7R','actuator','3V3','GND','0402','At U7 VCCA.')
passive('C27','100nF 10V X7R','actuator','VIO_PWM','GND','0402','At U7 VCCB.')
passive('R22','100k','actuator','PWM_L_MCU','GND')
passive('R23','100k','actuator','PWM_R_MCU','GND')

sources=[
 {'title':'Coilcraft XGL4020 datasheet','url':'https://www.coilcraft.com/getmedia/76c9c081-4945-4c85-9129-9356e1ad6734/xgl4020.pdf'},
 {'title':'ECS exact 8MHz crystal','url':'https://ecsxtal.com/products/crystals/surface-mount-crystals/ecs-80-12-30-jgn-tr/'},
 {'title':'TDK 10uF exact candidate','url':'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X7R1E106K160AB'},
 {'title':'TDK 22uF exact candidate','url':'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X5R1E226M160AB'},
 {'title':'ST STM32F411xC/xE datasheet','url':'https://www.st.com/resource/en/datasheet/stm32f411ce.pdf'},
 {'title':'ST STM32F411 reference manual RM0383','url':'https://www.st.com/resource/en/reference_manual/dm00119316-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf'},
 {'title':'ST LSM6DSO datasheet','url':'https://www.st.com/resource/en/datasheet/lsm6dso.pdf'},
 {'title':'TI TPS6216x datasheet','url':'https://www.ti.com/lit/ds/symlink/tps62160.pdf'},
 {'title':'ADI LT1962 datasheet','url':'https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf'},
 {'title':'TI TPS22810 datasheet','url':'https://www.ti.com/lit/ds/symlink/tps22810.pdf'},
 {'title':'TI INA180 datasheet','url':'https://www.ti.com/lit/ds/symlink/ina180.pdf'},
 {'title':'TI TXU0102 datasheet','url':'https://www.ti.com/lit/ds/symlink/txu0102.pdf'},
 {'title':'ADI LT3008 datasheet','url':'https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf'},
 {'title':'ExpressLRS receiver wiring','url':'https://www.expresslrs.org/quick-start/receivers/wiring-up/'},
 {'title':'ExpressLRS flight controller configuration','url':'https://www.expresslrs.org/quick-start/receivers/configuring-fc/'},
 {'title':'Happymodel EP2 TCXO specifications','url':'https://www.happymodel.cn/index.php/2022/11/07/2-4g-elrs-ep1-ep2-ep1dual-tcxo-receiver/'}]
design=dict(author='赵栩晗',title='Butterfly V3 MB0.2 - review draft',revision='V3-MB-0.2',date='2026-09-08',
 sheets=[dict(id='power',title='01 POWER'),dict(id='core',title='02 MCU AND DEBUG'),dict(id='sense',title='03 IMU CRSF AND SENSE'),dict(id='actuator',title='04 POSITION SERVO INTERFACE')],
 components=components,sources=sources,manufacturing_ready=False)
ROOT.mkdir(parents=True,exist_ok=True)
(ROOT/'design.json').write_text(json.dumps(design,ensure_ascii=False,indent=2)+'\n')
md=['# V3-MB-0.2 主板逐元件连接表','','署名：赵栩晗。仅审核草案，不能下单生产。','', '由 `design.json` 生成；NC 是明确不接。封装栏仅候选，未绑定 PCB。电源和执行器待核条件见 README。','']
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
 ldo_worst_static_estimate_at_100ma_w=(5.20-3.22)*0.1+5.20*0.003,
 logic_output_total_budget_ma=100,receiver_5v_budget_ma=400,nominal_5v_budget_ma=503,
 pwm_signal_rail_nominal_v=0.6*(1+130/20),pwm_signal_supply_qualified=False,
 hardware_tested=False,native_erc_run=False,pcb_drc_run=False,flight_tested=False,
 limits=['Arithmetic and pin/net consistency only. Not an electrical simulation or physical measurement.',
 'Actual ADC acquisition settling, VREF accuracy and unpowered injection remain unverified.',
 'No BOM procurement/footprint/PCB/manufacturing qualification.'])
(ROOT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
