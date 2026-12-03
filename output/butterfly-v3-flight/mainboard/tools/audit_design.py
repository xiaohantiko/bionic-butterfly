#!/usr/bin/env python3
"""Read-only audit of saved design values. No release, simulation or hardware claim."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def audit():
    design = json.loads((ROOT / 'design.json').read_text())
    clock = json.loads((ROOT / 'clock-plan.json').read_text())
    prior = json.loads((ROOT / 'validation.json').read_text())
    native = json.loads((ROOT / 'eda/Butterfly-V3-Mainboard-native.enet').read_text())
    app = json.loads((ROOT / 'eda/app-import-validation.json').read_text())
    parts = {c['ref']: c for c in design['components']}
    checks = []

    def check(name, condition, detail):
        checks.append({'check': name, 'pass': bool(condition), 'detail': detail})

    def ohms(ref):
        value = parts[ref]['value']
        match = re.match(r'^(\d+(?:\.\d+)?)([mkM]?)(?:Ohm)?(?:\s|$)', value)
        if not match:
            raise ValueError(f'Unsupported resistor value at {ref}: {value}')
        return float(match[1]) * {'': 1, 'm': .001, 'k': 1000, 'M': 1000000}[match[2]]

    check('unique_component_refs', len(parts) == len(design['components']), len(parts))
    check('unique_pin_numbers', all(len(c['pins']) == len({p['number'] for p in c['pins']}) for c in parts.values()), 'Each component checked')
    total_adc = 8.4 * ohms('R9') / (ohms('R8') + ohms('R9'))
    mid_adc = 4.2 * ohms('R11') / (ohms('R10') + ohms('R11'))
    check('saved_total_divider_matches_parts', math.isclose(total_adc, prior['total_battery_adc_at_8v4']), total_adc)
    check('saved_mid_divider_matches_parts', math.isclose(mid_adc, prior['midpoint_adc_at_4v2']), mid_adc)
    check('sense_gain_part_identity', parts['U6']['value'] == 'INA180A2IDBVR', parts['U6']['value'])
    check('saved_sense_scale_matches_parts', math.isclose(ohms('R14') * 50, prior['current_sense_volts_per_amp']), ohms('R14') * 50)
    check('saved_shunt_power_matches_parts', math.isclose(3**2 * ohms('R14'), prior['shunt_watts_at_3a']), 3**2 * ohms('R14'))
    pll = clock['pll']
    sysclk = clock['hse_hz_candidate'] / pll['M'] * pll['N'] / pll['P']
    adc = clock['apb2_hz'] / clock['adc_common_prescaler_required']
    check('planned_sysclk_arithmetic', sysclk == clock['sysclk_hz'], sysclk)
    check('planned_adc_within_datasheet_limit', adc == clock['adc_clock_hz'] and adc <= clock['adc_max_hz'], adc)
    check('saved_adc_plan_matches', adc == prior['adc_planned_clock_hz'], 'Requirement only; no executable firmware')
    check('planned_uart_baud', clock['apb2_hz'] / clock['usart1_brr'] == clock['usart1_ideal_baud'], clock['usart1_ideal_baud'])
    blockers = [
        'Accurate actuator supply, input limits, dynamic current and protection are not frozen.',
        '5V buffer rail tolerance is not qualified for a candidate with 5.0V maximum signal input.',
        'LDO reverse current and power sequencing conditions remain open.',
        'No qualified crystal, inductor, complete manufacturing BOM or pad mapping.',
        'No PCB routing, DRC, production outputs, STM32 test firmware or physical board evidence.',
    ]
    if not native.get('components') or not app.get('pin_level_native_export_verified'):
        blockers.append('Native ENET has no verified component-pin-net membership.')
    if not prior.get('native_erc_run'):
        blockers.append('Native electrical rules check has not been executed.')
    return {
        'author': '赵栩晗', 'date': '2026-09-08', 'design_revision': design['revision'],
        'scope': 'Saved component values, planned clocks and evidence state only; not SPICE/ERC or hardware tests.',
        'checks': checks, 'arithmetic_and_consistency_pass': all(c['pass'] for c in checks),
        'manufacturing_ready': False, 'board_operationally_verified': False,
        'unresolved_blockers': blockers,
        'native_enet_components': len(native.get('components', {})),
        'design_sha256': hashlib.sha256((ROOT / 'design.json').read_bytes()).hexdigest(),
        'hardware_tested': False, 'firmware_implemented': clock['firmware_implemented'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, help='Optional report output; input design is never modified')
    args = parser.parse_args()
    result = audit()
    encoded = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.write_text(encoded)
    print(encoded)
    raise SystemExit(0 if result['arithmetic_and_consistency_pass'] else 1)
