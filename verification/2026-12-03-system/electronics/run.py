"""Re-run the published board archives and power models in a disposable local clone."""
import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

from battery import simulate as battery_replay

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def run(arguments, cwd=None):
    outcome = subprocess.run(arguments, cwd=cwd, text=True, capture_output=True)
    if outcome.returncode:
        raise RuntimeError(f"Command {arguments[0]} stopped with {outcome.returncode}\n{outcome.stdout}\n{outcome.stderr}")
    return outcome.stdout


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_zip(mb, cli, scratch, output, suffix, expected):
    base = 'Butterfly-MB05'
    name = base + suffix
    layout = 'bench' if suffix else 'compact'
    path = mb / 'kicad' / (name + '-KiCad.zip')
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        archive.extractall(scratch)
    work = scratch / name
    sch, pcb = work / (base + '.kicad_sch'), work / (base + '.kicad_pcb')
    xml = work / 'native-export.xml'
    run([cli,'sch','export','netlist','--format','kicadxml','-o',xml,sch])
    tree = ET.parse(xml)
    nodes = {(n.attrib['ref'],n.attrib['pin']): net.attrib['name']
             for net in tree.findall('nets/net') for n in net.findall('node')}
    assert nodes.keys() == expected.keys()
    for key,net in expected.items():
        assert nodes[key]==net if net else nodes[key].startswith('unconnected-'), key
    erc = output / (layout + '-erc.json')
    run([cli,'sch','erc','--severity-all','--format','json','-o',erc,sch])
    records = read(erc)
    electrical = sum(len(sheet['violations']) for sheet in records['sheets'])
    assert electrical == 0
    result = dict(archive_sha256=digest(path), symbol_pin_memberships=len(nodes), erc=electrical,
                  erc_ignored_rules=[r['key'] for r in records['ignored_checks']])
    for label, flags in [('archived_copper', []), ('refilled_copper', ['--refill-zones'])]:
        drc = output / f'{layout}-{label}.json'
        run([cli,'pcb','drc','--schematic-parity','--severity-all',*flags,'--format','json','-o',drc,pcb])
        data = read(drc)
        counts = dict(Counter(r['type'] for r in data['violations']))
        result[label] = dict(violations=counts, opens=len(data['unconnected_items']),
                             parity=len(data['schematic_parity']), ignored=[r['key'] for r in data['ignored_checks']])
        assert result[label]['parity'] == 0
        if layout == 'bench':
            assert not counts and not data['unconnected_items']
    return result


def override_test(mb, scratch, output, parts):
    # Check that the circuit identifiers and DC topology in this slice match the full design.
    topology = {
        'Q1': ('Q1_GATE','PACK_P','BAT_RAW'), 'Q2': ('RUN_DRIVE','GND','Q1_GATE'),
        'Q3': ('VBUS_GATE','GND','RUN_DRIVE'), 'JP2': ('RUN_FEED','RUN_DRIVE'),
        'R59': ('PACK_P','Q1_GATE'), 'R60': ('PACK_P','RUN_FEED'), 'R61': ('RUN_DRIVE','GND'),
        'R62': ('VBUS_PORT','VBUS_GATE'), 'R63': ('VBUS_GATE','GND')}
    for ref, nets in topology.items():
        assert tuple(p['net'] for p in parts[ref]['pins']) == nets
    for ref, value in {'R59':'10k','R60':'22k','R61':'100k','R62':'10k','R63':'100k'}.items():
        assert parts[ref]['value'].split()[0] == value
    spec = importlib.util.spec_from_file_location('ng_case',mb/'analog/run.py')
    circuit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(circuit)
    path = scratch/'case.cir'
    shutil.copy(HERE/'usb-override.cir',path)
    circuit.simulate(path)
    rows = [[float(c) for c in line.split()] for line in (scratch/'trace.dat').read_text().splitlines()[1:]]
    with (output/'usb-override.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['time_s','USB_V','JP2_command','Q1_gate_V','BAT_RAW_V'])
        writer.writerows(rows[::5])
    results = []
    for at,usb,switch,powered in [(1,0,0,False),(8,0,1,True),(27,5,1,False),(38,0,1,True),
                                  (53,0,0,False),(69,5,0,False)]:
        row = min(rows, key=lambda v: abs(v[0] * 1000-at))
        assert abs(row[1]-usb)<.01 and abs(row[2]-switch)<.01
        assert row[4]>7.0 if powered else row[4]<.05
        results.append({'sample_ms':at,'USB_V':usb,'JP2_closed':bool(switch),'BAT_RAW_V':round(row[4],6)})
    return results


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--repo',default='.')
    parser.add_argument('--output',required=True)
    parser.add_argument('--kicad-cli',default='kicad-cli')
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    output = Path(args.output).resolve()
    output.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder)
        clone = scratch/'project'
        run(['git','clone','-q','--no-local',str(repo),str(clone)])
        revision = run(['git','rev-parse','HEAD'],repo).strip()
        run(['git','checkout','-q','--detach',revision],clone)
        mb = clone/'hardware/mb05'
        parts = {p['ref']: p for p in read(mb/'design.json')['components']}
        expected = {(ref,p['number']):p['net'] for ref,c in parts.items() for p in c['pins']}
        result = {'tested_commit':revision,'kicad':run([args.kicad_cli,'version']).strip(),
                  'physical_samples':0, 'component_count':len(parts), 'logical_pins':len(expected),
                  'no_connect':sum(net is None for net in expected.values())}
        for suffix in ('-Bench',''):
            label = 'bench' if suffix else 'compact'
            result[label] = test_zip(mb,args.kicad_cli,scratch,output,suffix,expected)
        py = [sys.executable,'-B']
        run([*py,mb/'power_build.py'])
        run([*py,mb/'power_checks.py'])
        run([*py,mb/'analog/run.py'])
        result['lceda_saved_tel_compared_to_design'] = json.loads(run([*py,mb/'review/check_app_netlist.py']))
        result['lceda_gui_rerun_this_session'] = False
        native = {}
        for suffix in ('-Bench',''):
            name = 'Butterfly-MB05-PCB' + suffix
            run([*py,mb/'native/build_native.py',*(['--bench'] if suffix else [])])
            native[name] = read(mb/'native'/(name+'-readback.json'))
        result['lceda_file_rebuild'] = native
        result['charge_corners'] = read(mb/'power-checks.json')
        result['actuator_ngspice'] = read(mb/'analog/results.json')
        result['usb_override_ngspice'] = override_test(mb,scratch,output,parts)
        old = clone/'verification/2026-11-18-dynamics/power'
        run([*py,old/'replay_power.py'])
        old_result = read(old/'power-result.json')
        assert old_result['check_count'] == sum(old_result['checks'].values())
        result['historical_MB04'] = {k:old_result[k] for k in ('check_count','electrical_trace_rows','discharge','scenarios')}
        result['MB05_nominal_battery_model'] = battery_replay(result['charge_corners'],output)
        changed = run(['git','diff','--name-only'],clone).splitlines()
        result['regenerated_files_differing_from_archive'] = changed
        (output/'results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
        print(json.dumps({'kicad':result['kicad'],'hardware_samples':0,
                          'archive_differences':changed,'battery':result['MB05_nominal_battery_model']},indent=2))


if __name__ == '__main__':
    main()
