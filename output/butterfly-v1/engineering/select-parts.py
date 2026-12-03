# -*- coding: utf-8 -*-
from pathlib import Path
import json,copy
p=Path(__file__).parent
rows=[]
for name in ['library-results.json','library-extra.json','library-final.json']:
 for q in json.loads((p/name).read_text()):
  for d in q['matches']: rows.append((name,q['query'],d))
byid={d.get('supplierId'):d for _,_,d in rows}
refdata=json.loads((p/'pin-net-review.json').read_text())
required={d['ref']:d for group in ['ics','passives','interfaces'] for d in refdata[group]}; required['Y1']=refdata['crystal']
selected={}
meta_keys=['manufacturer','manufacturerId','supplier','supplierId']
property_meta=['Manufacturer','Manufacturer Part','Supplier','Supplier Part','LCSC Part Name','JLCPCB Part Class','Datasheet','Supplier Footprint']
def put(ref,supplier_id,status='exact_spec_match',value=None,notes='',generic=False,overrides=None):
 source=copy.deepcopy(byid[supplier_id]); device=copy.deepcopy(source); props={}
 req=required[ref]
 if value is None: value=req.get('value',req.get('mpn',req.get('purpose','')))
 if generic:
  for k in meta_keys:device[k]=''
  device['imageUuid']=''
  structural={'Symbol','Footprint','3D Model','3D Model Title','3D Model Transform','Convert to PCB','Add into BOM','Designator'}
  for k in list(device.get('otherProperty',{})):
   if k not in structural:device['otherProperty'][k]='';props[k]=''
  for k in property_meta:device.setdefault('otherProperty',{})[k]='';props[k]=''
  device['name']=value;device['description']='Generic engineering placeholder; no procurement MPN or supplier claim.'
  # UUIDs point to observed reusable library symbol and footprint; instance attributes must be overwritten after creation.
  device['otherProperty']['Value']=value;device['otherProperty']['Name']='={Value}'
  for k in ['Tolerance','Voltage Rating','Temperature Coefficient','Power Rating','Rated Current','Frequency','Load Capacitance']:
   device['otherProperty'][k]='';props[k]=''
  props.update({'Value':value,'Name':'={Value}','Designator':ref})
 else:props.update({'Designator':ref})
 if overrides:props.update(overrides)
 selected[ref]={'status':status,'required':req,'device':device,'sourceDevice':source,'instanceProperties':props,'value':value,'notes':notes,'sourceQueries':[q for _,q,d in rows if d.get('uuid')==source['uuid']]}
def missing(ref,queries,notes):
 req=required[ref]
 selected[ref]={'status':'missing_verified_device','required':req,'device':None,'instanceProperties':{},'queries':queries,'notes':notes}
put('U1','C77540',status='exact_mpn_footprint_review_required',notes='Exact NRF52832-QFAA-R and symbol match. DEFAULT FOOTPRINT EP3.8 conflicts with Nordic nominal exposed-pad 4.6mm (4.5–4.7mm); do not release PCB using this default. Candidate existing EP4.6 footprint from C2654640 recorded below; verify pad numbers and package geometry before override.')
selected['U1']['candidateFootprintOverride']={k:byid['C2654640'][k] for k in ['footprintName','footprintUuid','model3DName','model3DUuid']}
selected['U1']['candidateFootprintOverride']['sourceDeviceUuid']=byid['C2654640']['uuid']
selected['U1']['candidateFootprintOverride']['officialMechanicalSource']='https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/mec_spec.html'
for ref,sid in [('U2','C2655100'),('U3','C89347'),('U4','C527679'),('U5','C192764')]: put(ref,sid,notes='Exact manufacturer part and required package family match. Physical library symbol pins still need comparison with pin-net-review.json after retrieval.')
for ref in ['C1','C5','C6','C13','C14','C18']:put(ref,'C1525',notes='100nF X7R 0402,16V exceeds required10V.')
put('C2','C1546','generic_dnp_footprint_only',value='DNP',generic=True,notes='Reuse only the observed C0402 symbol/footprint. DEC2 capacitor unpopulated. Remove source100pF and procurement metadata.',overrides={'Add into BOM':'no','Value':'DNP'})
put('C3','C1546',notes='100pF C0G50V0402±5% matches reference.')
for ref in ['C4','C11']:put(ref,'C19666','generic_spec_placeholder',value='1uF X7R 25V',generic=True,notes='C0603 symbol/footprint template only; source4.7uF X5R is NOT the selected component. Exact query CL10B105KA8NNNC. Procurement metadata blank.',overrides={'Value':'1uF','Voltage Rating':'25V','Temperature Coefficient':'X7R','Tolerance':'±10%'})
put('C7','C19666',notes='4.7uF X5R16V0603±10%; higher voltage rating than original10V.')
for ref in ['C8','C9']:put(ref,'C1547','value_match_tolerance_review',notes='Actual library part is12pF C0G50V0402±5%; Nordic nominal reference BOM requests±2%. Initial schematic value is correct; final crystal tolerance/pulling must be checked, or query12pF2%0402. Do not relabel this real part as2%.')
put('C10','C1546','generic_spec_placeholder',value='0.8pF C0G 50V',generic=True,notes='C0402 symbol/footprint template only. No matching0.8pF library result was returned. Clear100pF procurement metadata.',overrides={'Value':'0.8pF','Voltage Rating':'50V','Temperature Coefficient':'C0G','Tolerance':'±5%'})
missing('L1',['LQG15HS3N9','3.9nH','LQW15AN3N9'],'No inductor in available query results. Results for0402 3.9nH contain capacitors/resistors only; do not use one as an inductor.')
missing('C12',['0805 4.7uF X7R 10V','CL21B475KPFNNNE','GRM21BR71A475'],'No C0805 footprint device observed. Need4.7uF X7R >=10V retaining>=2.2uF at3.3V including tolerance/DC bias; query strings are candidates to inspect, not verified MPNs.')
for ref in ['C15','C19','C20','C21']:put(ref,'C15195',notes='10nF X7R50V0402; voltage rating meets requirement.')
missing('C16',['0805 10uF X7R 16V','CL21B106KOQNNNE'],'No matching10uF0805/X7R16V device observed. Candidate query only; inspect every returned property.')
missing('C17',['0805 22uF X5R 16V','CL21A226MOCLRNC'],'No matching22uF0805/X5R16V device observed. Candidate query only; verify DC bias and ripple.')
put('R1','C25744','generic_spec_placeholder',value='47k 1%',generic=True,notes='R0402 template only; original source10k is not chosen for47k.',overrides={'Value':'47kΩ','Tolerance':'±1%'})
put('R2','C25744',notes='10kΩ1%0402 correct.')
for ref in ['R3','R7','R12','R13']:put(ref,'C11702',notes='1kΩ1%0402 correct.')
for ref in ['R4','R14','R15']:put(ref,'C25741',notes='100kΩ1%0402 correct.')
put('R5','C21189','generic_spec_placeholder',value='100R 1%',generic=True,notes='R0603 template only. Source0Ω is not selected for100Ω QOD. Need actual100Ω0603 pulse rating.',overrides={'Value':'100Ω','Tolerance':'±1%'})
missing('R6',['0805 R010 1% 0.25W','0805 10mΩ','R010 0805 current sense'],'No0805 shunt/resistor device or10mΩ value found. The0603 10mOhm results are unrelated capacitors and normal resistors. Need real metal-element/current-sense shunt with power/pulse rating.')
for ref,value in [('R8','1MΩ'),('R9','330kΩ'),('R10','680kΩ'),('R11','330kΩ')]:put(ref,'C26083','generic_precision_spec_placeholder',value=value+' 0.1%',generic=True,notes='R0402 template only. Available1M part has±1%, not requested0.1%. Retain blank supplier and manufacturer until precise part exists.',overrides={'Value':value,'Tolerance':'±0.1%'})
for ref in ['JP1','JP2']:put(ref,'C21189','generic_open_link',value='OPEN / DNP',generic=True,notes='Observed R0603 two-pad geometry may serve only as OPEN configuration footprint placeholder. It is not a rated3A0603zero-ohm resistor selection. Final power-jumper pad geometry/current path must be reviewed; both links remain open by default.',overrides={'Value':'OPEN / DNP','Add into BOM':'no'})
put('Y1','C9900024134','generic_crystal_template',value='32MHz CL8pF 2016',generic=True,notes='Observed library name and footprint match32MHz8pF2016, but no manufacturer/ESR/temperature-stability datasheet exists. Keep as generic crystal template and blank procurement fields. Confirm1/3resonator2/4case mapping from symbol and final manufacturer drawing.',overrides={'Value':'32MHz CL8pF','Frequency':'32MHz','Load Capacitance':'8pF','Designator':'Y1'})
for ref in ['J1','J2','J3','J4','J5','J6']:missing(ref,['SolderPad','焊盘','TestPoint SMD 1mm','1P PAD'],'Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.')
missing('ANT1',['Antenna','天线'],'This is a50ohm design interface; no finalized antenna is selected. Can render as a named net/testport at schematic stage without inventing an antenna MPN.')
# Final-round matches override prior unavailable/generic records.
put('U1','C2654640','exact_mpn_package_match',value='NRF52832-QFAA-R7',notes='Confirmed Nordic R7=7-inch reel, R=13-inch reel; same QFAA silicon/pinout. Entire-R7device used to obtain observedEP4.6footprint. Official no-G order codes are NRND; review-G-R7 for later procurement. This record supersedes earlier-Rselection.',overrides={'Designator':'U1'})
selected['U1']['required']=copy.deepcopy(selected['U1']['required']);selected['U1']['required']['mpn']='nRF52832-QFAA-R7'
for ref in ['C4','C11']:put(ref,'C29936',notes='Final exact CL10B105KA8NNNC:1uF25VX7R0603±10%.')
put('C10','C5252410','rf_value_match_tuning_required',notes='Actual0.8pF50VC0G0402 high-Q capacitor,±0.05pF (=6.25%) as library specifies, not falsely relabeled±5%. Final RF tuned BOM/allowed tolerance needs bench validation.')
put('L1','C5452416','rf_value_match_tuning_required',value='3.9nH',notes='Observed genuine MurataLQG15HS3N9B02D0402RF inductor. Exact-series datasheet/tolerance and RF-layout performance must be confirmed; no capacitor or resistor substitute.',overrides={'Designator':'L1','Value':'3.9nH'})
put('C12','C1779','generic_spec_placeholder',value='4.7uF X7R 10V UNQUALIFIED',generic=True,notes='C0805symbol/footprint template only; originalCL21A475KAQNNNE4.7uF25VX5R is NOT being falsely labeledX7R. No supplier or manufacturer claim. Need effective>=2.2uF at3.3V includingDCbias/tolerance.',overrides={'Value':'4.7uF X7R UNQUALIFIED','Voltage Rating':'10V','Temperature Coefficient':'X7R','Tolerance':'±10%','Qualification':'UNQUALIFIED'})
put('C16','C15850','generic_spec_placeholder',value='10uF X7R 16V UNQUALIFIED',generic=True,notes='C0805template only; actual sourceX5R is not falsely sold asX7R. Final part/DCbias/ESR unqualified.',overrides={'Value':'10uF X7R UNQUALIFIED','Voltage Rating':'16V','Temperature Coefficient':'X7R','Tolerance':'±10%','Qualification':'UNQUALIFIED'})
put('C17','C45783',notes='22uF25VX5R0805±20% correctly matches value/dielectric and exceeds original16V rating. Effective capacitance under actuator voltage still requires checking.')
put('R1','C25792',notes='Exact47kΩ1%0402part found.')
put('R5','C22775',notes='Exact100Ω1%0603part found. QODpulse rating still requires checking.')
put('R6','C17513','generic_shunt_placeholder',value='10mΩ >=0.25W UNQUALIFIED',generic=True,notes='R0805symbol/footprint ONLY. Original1kΩ125mWresistor is NOT chosen. Need a true10mΩ1%metal shunt with>=0.25Wandverifiedpulse rating; manufacturer/supplier blank. Do not buy the sourcepart.',overrides={'Value':'10mΩ >=0.25W UNQUALIFIED','Tolerance':'±1%','Power Rating':'>=0.25W','Qualification':'UNQUALIFIED'})
put('Y1','C648960','generic_crystal_template',value='32MHz CL8pF 2016 UNQUALIFIED',generic=True,notes='Observed7D032000F01library record has32MHz,CL8pF,±10ppminitial±20ppmstability,2016footprint. Actual manufacturerdatasheetESR/drive/casepin verification still missing, so blankprocurementmetadata andretaingenerictemplate. Do NOT chooseWurth830108161301:officialpart is1612despitewrong2016libraryfootprint.',overrides={'Value':'32MHz CL8pF UNQUALIFIED','Load Capacitance':'8pF','Frequency':'32MHz','Qualification':'UNQUALIFIED','Designator':'Y1'})
for ref,item in selected.items():
 if item['status'].startswith('generic'):
  item['instanceProperties']['Qualification']='UNQUALIFIED'
  if item.get('device'):
   item['device']['otherProperty']['Qualification']='UNQUALIFIED'
   for key,val in item['instanceProperties'].items():item['device']['otherProperty'][key]=val
assert set(selected)==set(required)
for ref,item in selected.items():
 if item['status'].startswith('generic'):
  assert all(item['device'].get(k)=='' for k in meta_keys)
  assert all(item['device']['otherProperty'].get(k)=='' for k in property_meta)
data={'schema':'butterfly.v1.selected-parts/1','status':'Schematic library selection; footprint/symbol pin and final procurement QA still required','parts':selected,'counts':{s:sum(x['status']==s for x in selected.values()) for s in sorted({x['status'] for x in selected.values()})},'usage':['device UUIDs are observed library records, never invented.','For generic records reuse symbol/footprint only, then apply instanceProperties after creation. A library API that reloads by UUID may restore source procurement metadata: clear it on placed instances.','sourceDevice is immutable evidence of actual library result; device for generic parts is a sanitized derivative.','Missing devices are null; do not silently substitute first fuzzy-search result.','U1 uses complete observed-R7device/EP4.6footprint; exact-Rrecord withEP3.8was rejected.'],'missing_queries':[{'ref':r,'queries':x['queries']} for r,x in selected.items() if x['device'] is None]}
(p/'selected-parts.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
md=['# 实际器件库匹配检查','', '| 位号 | 状态 | 实际料号/模板 | 值/要求 |','|---|---|---|---|']
for ref,it in selected.items():
 d=it.get('device');md.append(f"| {ref} | {it['status']} | {d.get('manufacturerId') or '通用模板' if d else '缺失'} | {it.get('value',it['required'].get('value',''))} |")
md+=['','## 必须处理','', '- U1已整套切换为NRF52832-QFAA-R7器件及EP4.6封装。Nordic官方确认R7仅卷盘包装不同；无-G代码当前为NRND，后续采购评审-G。C77540错误的EP3.8库封装没有被选入。','- 12pF实际库件精度±5%，不是Nordic参考BOM的±2%；本文没有伪改实际料号精度。','- 所有通用模板已清除manufacturer/supplier元数据，保留sourceDevice作为证据。API若按UUID重载元数据，必须在创建后应用instanceProperties清空。','- 电压分压电阻要求0.1%；现有1M库件只有1%，不可当成已匹配。','- TestPoint模糊查询结果均不是所需的平面轻量焊盘。', '', '## 尚缺的查询','']
for ref,it in selected.items():
 if it['device'] is None:md.append(f"- {ref}: "+' / '.join('`'+q+'`' for q in it['queries'])+'。'+it['notes'])
(p/'selected-parts-review.md').write_text('\n'.join(md)+'\n')
print(json.dumps(data['counts'],ensure_ascii=False));print('Wrote selected-parts.json and selected-parts-review.md')
