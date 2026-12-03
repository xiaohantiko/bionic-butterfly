"""Rebuild the three STM32 images and ESP target, then replay the controller and radio interface tests."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path, help='repository root of a disposable checkout')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pio', default='pio', help='PlatformIO Core executable')
    args = parser.parse_args()
    root = args.checkout.resolve()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    mb = root/'hardware/mb05'
    comms, telemetry, ir = [mb/'extensions'/n for n in ('comms', 'telemetry', 'ir-motion')]
    logs = []

    def run(cwd, *cmd, lines=None):
        proc = subprocess.run([str(s) for s in cmd], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        if lines is None:
            lines = proc.stdout.strip().splitlines()
        elif isinstance(lines, str):
            lines = [line.strip() for line in proc.stdout.splitlines() if re.search(lines, line)]
        logs.extend(lines)
        return proc.stdout

    py = sys.executable
    for directory, extra in ((mb/'control', []), (mb/'control', ['telemetry']), (ir, [])):
        run(directory, 'sh', 'build.sh', *extra)
    run(mb/'control', py, '-B', 'emulate.py')
    run(telemetry, py, '-B', 'check.py')
    run(telemetry, py, '-B', 'check_bridge.py')
    run(telemetry, py, '-B', 'test_sample_edge.py', '--json', out/'sample-edge-after.json', lines=[])
    run(ir, py, '-B', 'test_arm.py')
    run(comms, py, '-B', 'make_schematic.py')
    with TemporaryDirectory() as temp:
        executable = Path(temp)/'protocol'
        run(comms, os.environ.get('CXX','c++'), '-std=c++11','-Wall','-Wextra','-Werror',
            'tests/protocol.cpp','-o',executable)
        run(comms, executable)
    run(comms, py, '-B','tests/status_flow.py')
    pio_log = run(comms, args.pio, 'run', lines=r'^RAM:|^Flash:|\[SUCCESS\]')
    ram, flash = (list(map(int,re.search(label+r':.*?used (\d+) bytes from (\d+) bytes',pio_log).groups()))
                  for label in ('RAM','Flash'))
    embedded = comms/'.pio/build/esp32-c3-devkitm-1/firmware.bin'
    archive = comms/'Butterfly-MB05-COMMS-Bench-Accessory.epro2'
    circuit = read(comms/'wire-check.json')
    assert circuit['outputSha256'] == sha(archive)
    design = {c['ref']: {pin['name']:pin['net'] for pin in c['pins']} for c in read(mb/'design.json')['components']}
    sign = {'U1':{'PA2':'LOG_TX','PA3':'LOG_RX','PA10':'CRSF_RX_MCU','PB6':'PWM_L_MCU','PB7':'PWM_R_MCU',
                  'PB1':'FLIGHT_READY_N','PB14':'5V_PG','PA12':'ACT_SIG_EN','PC13':'ACT_RAIL_OK','PB9':'FB_SDA'},
            'J3':{'1':'LOG_TX','2':'LOG_RX','3':'GND'},'J4':{'1':'5V','2':'GND','3':'CRSF_RX','4':'CRSF_TX'},
            'J5':{'2':'FB_SDA','3':'GND'},'J7':{'2':'ACT_V','3':'PWM_L'},'J8':{'2':'ACT_V','3':'PWM_R'}}
    for ref, pins in sign.items():
        for name, net in pins.items():
            assert design[ref][name] == net
    def rel(path): return str(path.relative_to(root))
    bins = [mb/'control/mb05-scope.bin', telemetry/'mb05-scope-log.bin', ir/'ir-motion-bench.bin']
    result = {
        'hardware_samples':0,
        'scope':'software, model and build only; no radio signal, GPIO measurement or physical actuation',
        'arm_images':{rel(p):{'bytes':p.stat().st_size, 'sha256':sha(p)} for p in bins},
        'raw_crsf_replay': read(mb/'control/arm-replay.json'), 'telemetry_frames':sum(len(r['uart_lines']) for r in read(telemetry/'results.json')),
        'arm_to_host_esp_parser':'all 21 frames matched all fields', 'ir_motion_replay':read(ir/'result.json'),
        'simultaneous_status_sample':read(out/'sample-edge-after.json'),
        'extension_nets':{k:circuit[k] for k in ('components','pins','namedNets','outputSha256')},
        'checked_mainboard_connections':sign,
        'esp_native_application_flow':'Host execution of actual setup, loop, HTTP GET handlers, BLE status, LED, LF framing, 1000 ms freshness and 32-bit wrap regression; I/O mocks.',
        'esp_image':{'application_bytes':flash[0],'partition_bytes':flash[1],
                     'static_ram_bytes':ram[0],'available_ram_bytes':ram[1],
                     'image_bytes':embedded.stat().st_size,'sha256':sha(embedded)},
    }
    (out/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    (out/'run-log.txt').write_text('\n'.join(logs)+'\n')

if __name__ == '__main__':
    main()
