#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed comparison of native EasyEDA Pro ENET against reviewed pin-net intent.

Usage: python3 tools/validate_netlist.py exported.enet [--report path.json]
Supports official native components.<id>.pinInfoMap and legacy props/pins.
Does not mistake geometric pin dumps or schematic-design.json for a native netlist.
Source: https://github.com/easyeda/eext-generate-schematic-from-netlist/issues/2
Netlist verification checks actual connectivity; it does not replace ERC/DRC/RF review.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ParseError(ValueError):
    pass

def normalize_net(v):
    if v is None or v == '':
        return None
    if not isinstance(v, (str, int)):
        raise ParseError('Network must be a string, integer, or null, got '+repr(v))
    # Preserve capitalization: differently named nets are not silently merged.
    return str(v).strip() or None

def parse_native(data):
    """Return designator -> {pins, props, source_id}. Reject empty/unrecognized data."""
    for _ in range(3):
        if isinstance(data, str):
            try:data = json.loads(data)
            except json.JSONDecodeError as exc:raise ParseError('Wrapped string is not ENET JSON') from exc
        elif isinstance(data, dict) and 'netlist' in data:
            data=data['netlist']
        else:break
    if not isinstance(data, dict):
        raise ParseError('Expected native ENET JSON object')
    comps=data.get('components')
    format_name='EasyEDA Pro components/pinInfoMap'
    if comps is None:
        comps={k:v for k,v in data.items() if isinstance(v,dict) and ('pinInfoMap' in v or 'pins' in v) and 'props' in v}
        format_name='EasyEDA legacy props/pins'
    if isinstance(comps,list):items=list(enumerate(comps))
    elif isinstance(comps,dict):items=list(comps.items())
    else:raise ParseError('Native components collection is missing or malformed')
    if not items:raise ParseError('No native ENET components found; refusing vacuous pass')
    result={}
    for source_id,c in items:
        if not isinstance(c,dict):raise ParseError('Malformed component '+str(source_id))
        props=c.get('props',{})
        ref=props.get('Designator') or props.get('designator') or c.get('designator') or c.get('ref')
        if not ref:raise ParseError('Component has no designator: '+str(source_id))
        ref=str(ref)
        if ref in result:raise ParseError('Duplicate designator: '+ref)
        raw=c.get('pinInfoMap',c.get('pins'))
        if raw is None:raise ParseError('Component has no pinInfoMap/pins: '+ref)
        if isinstance(raw,dict):pin_items=raw.items()
        elif isinstance(raw,list):pin_items=enumerate(raw)
        else:raise ParseError('Malformed pins for '+ref)
        pins={}
        for key,pin in pin_items:
            if isinstance(pin,dict):
                number=pin.get('number',pin.get('pinNumber',key))
                if 'net' in pin:net=pin['net']
                elif 'netName' in pin:net=pin['netName']
                else:raise ParseError('Pin lacks actual network field: '+ref+'.'+str(number))
            else:
                number=key;net=pin
            number=str(number)
            if number in pins:raise ParseError('Duplicate pin: '+ref+'.'+number)
            pins[number]=normalize_net(net)
        if not pins:raise ParseError('Component has no pins: '+ref)
        result[ref]={'pins':pins,'props':props,'source_id':str(source_id)}
    return result,format_name

def load_expected(path,include_interfaces=False):
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if isinstance(data,list):rows=[p for s in data for p in s['parts']]
    elif isinstance(data,dict) and 'parts' in data:rows=data['parts']
    else:raise ParseError('Expected a schematic-design list of sheets')
    expected={}
    for c in rows:
        ref=c['ref']
        if ref in expected:raise ParseError('Duplicate reference in design intent: '+ref)
        expected[ref]={str(k):normalize_net(v) for k,v in c['nets'].items()}
    if include_interfaces:
        review=json.loads((ROOT/'engineering/pin-net-review.json').read_text())
        for c in review['interfaces']:
            if c['ref'] not in expected:expected[c['ref']]={str(k):v for k,v in c['pins'].items()}
    return expected

def compare(expected,actual,allow_extra=False,aliases=None):
    aliases=aliases or {}
    errors=[];warnings=[]
    missing=sorted(set(expected)-set(actual))
    extra=sorted(set(actual)-set(expected))
    for ref in missing:errors.append({'kind':'missing_component','ref':ref})
    for ref in extra:
        (warnings if allow_extra else errors).append({'kind':'unexpected_component','ref':ref})
    pin_count=0
    for ref in sorted(set(expected)&set(actual)):
        want=expected[ref];have=actual[ref]['pins']
        for pin,wanted in want.items():
            pin_count+=1
            if pin not in have:
                errors.append({'kind':'missing_pin','ref':ref,'pin':pin,'expected_net':wanted});continue
            found=aliases.get(have[pin],have[pin])
            if found!=wanted:
                errors.append({'kind':'nc_connected' if wanted is None else 'pin_net_mismatch','ref':ref,'pin':pin,'expected_net':wanted,'actual_net':found})
        for pin in sorted(set(have)-set(want)):
            errors.append({'kind':'unexpected_pin','ref':ref,'pin':pin,'actual_net':have[pin]})
    actual_nets=collections.defaultdict(list)
    for ref,c in actual.items():
        for pin,n in c['pins'].items():
            n=aliases.get(n,n)
            if n:actual_nets[n].append(ref+'.'+pin)
    expected_nets=collections.defaultdict(list)
    for ref,pins in expected.items():
        for pin,n in pins.items():
            if n:expected_nets[n].append(ref+'.'+pin)
    for name,pins in expected_nets.items():
        if name not in actual_nets:errors.append({'kind':'missing_named_net','net':name,'expected_pins':pins})
    # Each actual node must not join pins whose specified networks differ.
    for name,connections in actual_nets.items():
        intended=set()
        for endpoint in connections:
            ref,pin=endpoint.rsplit('.',1)
            if ref in expected and pin in expected[ref] and expected[ref][pin] is not None:intended.add(expected[ref][pin])
        if len(intended)>1:errors.append({'kind':'unintended_merge','actual_net':name,'expected_networks':sorted(intended),'pins':connections})
    return {'passed':not errors,'scope':'Named pin-net equality only; no ERC/DRC/flight approval',
            'expected_components':len(expected),'actual_components':len(actual),'compared_pins':pin_count,
            'expected_pins':sum(len(x) for x in expected.values()),
            'expected_named_nets':len(expected_nets),'actual_named_nets':len(actual_nets),
            'errors':errors,'warnings':warnings,
            'actual_singleton_nets':{k:v for k,v in actual_nets.items() if len(v)==1}}

def self_test():
    # Parser and validator must reject shorted rails, missing EP, and accidentally wired NC.
    fixture={'version':'2.0.0','components':{
      'a':{'props':{'Designator':'U1'},'pinInfoMap':{'13':{'number':'13','net':'3V3'},'49':{'number':'49','net':'GND'},'47':{'number':'47','net':''}}},
      'b':{'props':{'Designator':'C5'},'pinInfoMap':{'1':{'number':'1','net':'3V3'},'2':{'number':'2','net':'GND'}}}}}
    expected={'U1':{'13':'3V3','49':'GND','47':None},'C5':{'1':'3V3','2':'GND'}}
    a,_=parse_native(fixture);assert compare(expected,a)['passed']
    fixture['components']['a']['pinInfoMap']['49']['net']='3V3'
    a,_=parse_native(fixture);assert any(x['kind']=='unintended_merge' for x in compare(expected,a)['errors'])
    fixture['components']['a']['pinInfoMap']['47']['net']='3V3'
    a,_=parse_native(fixture);assert any(x['kind']=='nc_connected' for x in compare(expected,a)['errors'])
    del fixture['components']['a']['pinInfoMap']['49']
    a,_=parse_native(fixture);assert any(x['kind']=='missing_pin' for x in compare(expected,a)['errors'])
    try:parse_native({'pages':[]})
    except ParseError:pass
    else:raise AssertionError('Empty/unrecognized netlist accepted')
    print('Self-test passed: valid map, rail short, missing EP, wired NC, unrecognized schema.')

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('netlist',nargs='?',type=Path)
    ap.add_argument('--design',type=Path,default=ROOT/'engineering/schematic-design.json')
    ap.add_argument('--report',type=Path,default=ROOT/'engineering/netlist-validation.json')
    ap.add_argument('--include-interfaces',action='store_true',help='Also require J1-J6 and ANT1 with reviewed pin order')
    ap.add_argument('--allow-extra',action='store_true',help='Report extra refs as warnings, still check all reviewed pins')
    ap.add_argument('--aliases',type=Path,help='Explicit JSON mapping actual net names to intended names')
    ap.add_argument('--self-test',action='store_true')
    args=ap.parse_args()
    if args.self_test:self_test();return 0
    if not args.netlist:ap.error('native exported .enet file required')
    try:
        raw=args.netlist.read_text(encoding='utf-8-sig')
        native=json.loads(raw);actual,fmt=parse_native(native)
        expected=load_expected(args.design,args.include_interfaces)
        aliases=json.loads(args.aliases.read_text()) if args.aliases else {}
        result=compare(expected,actual,args.allow_extra,aliases)
        result.update({'netlist_file':str(args.netlist.resolve()),'design_file':str(args.design.resolve()),'format':fmt,'aliases':aliases})
    except (OSError,ValueError,TypeError,KeyError) as exc:
        result={'passed':False,'parse_error':str(exc),'netlist_file':str(args.netlist)}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    if result.get('parse_error'):print('FAIL — '+result['parse_error'])
    else:
        print(('PASS' if result['passed'] else 'FAIL')+f" — {result['actual_components']}/{result['expected_components']} components, {result['compared_pins']} pins, {len(result['errors'])} errors")
        for error in result['errors'][:25]:print(json.dumps(error,ensure_ascii=False))
    print('Report: '+str(args.report))
    return 0 if result['passed'] else 1

if __name__=='__main__':sys.exit(main())
