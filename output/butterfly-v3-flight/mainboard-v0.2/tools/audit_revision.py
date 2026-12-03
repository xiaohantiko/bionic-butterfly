#!/usr/bin/env python3
"""Read-only arithmetic audit of saved MB0.2 data; not ERC or simulation."""
from pathlib import Path
import json, re, hashlib

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / 'design.json').read_text())
c = {x['ref']: x for x in d['components']}
clock = json.loads((ROOT / 'clock-plan.json').read_text())

def resistance(ref):
    m = re.match(r'([\d.]+)(k|R|mOhm)?', c[ref]['value'])
    assert m, ref
    return float(m[1]) * {'k': 1000, 'R': 1, 'mOhm': .001, None: 1}[m[2]]

upper, lower = resistance('R26'), resistance('R27')
nominal = .6 * (1 + upper / lower) - .4e-9 * upper
lo = .588 * (1 + upper * .999 / (lower * 1.001)) - 10e-9 * upper * 1.001
hi = .612 * (1 + upper * 1.001 / (lower * .999)) + 10e-9 * upper * 1.001
pll = clock['pll']
sysclk = clock['hse_hz_candidate'] / pll['M'] * pll['N'] / pll['P']
apb2 = sysclk / clock['ahb_divisor'] / clock['apb2_divisor']
adc = apb2 / clock['adc_common_prescaler_required']
shorts = [5 / (resistance(ref) * .99) for ref in ['R18', 'R19']]
bat = 8.4 * resistance('R9') / (resistance('R8') + resistance('R9'))
mid = 4.2 * resistance('R11') / (resistance('R10') + resistance('R11'))
assert d['revision'] == clock['design_revision'] == 'V3-MB-0.2'
assert not d['manufacturing_ready'] and not clock['firmware_implemented']
assert sysclk == clock['sysclk_hz'] == 84e6
assert adc == clock['adc_clock_hz'] and adc <= clock['adc_max_hz']
assert clock['voltage_scale'] == 1 and clock['pwr_cr_vos_bits'] == '11'
assert clock['flash_latency_ws'] == 2 and clock['flash_latency_supply_range_v'] == [2.7, 3.6]
assert clock['rcc_cr_hsebyp'] == 0
assert apb2 / clock['usart1_brr'] == clock['usart1_ideal_baud']
assert 3.3 < lo < nominal < hi < 5
assert all(x < .025 for x in shorts)
assert max(bat, mid) < 3.22  # Powered static comparison only, NOT power-off qualification.
print(json.dumps({
    'author': '赵栩晗', 'revision': d['revision'],
    'status': 'SAVED_DATA_ARITHMETIC_CHECKS_PASS',
    'design_sha256': hashlib.sha256((ROOT / 'design.json').read_bytes()).hexdigest(),
    'signal_nominal_v': nominal,
    'signal_conditional_static_envelope_v': [lo, hi],
    'envelope_limits': 'Uses 25 C bias-current bound and initial resistor tolerance. TCR, full-temperature and dynamic peaks remain unqualified.',
    'short_to_ground_current_each_a_at_assumed_5v': shorts,
    'two_shorts_exceed_20ma_regulation_budget': sum(shorts) > .020,
    'powered_battery_adc_v': bat, 'powered_midpoint_adc_v': mid,
    'computed_sysclk_hz': sysclk, 'computed_adc_hz': adc,
    'native_erc_run': False, 'pcb_drc_run': False,
    'electrical_simulation_run': False, 'hardware_tested': False,
    'manufacturing_ready': False,
    'limits': ['Arithmetic from saved component values only.',
               'Power-off injection, exact actuator compatibility, protection and capacitance qualification remain open.']
}, ensure_ascii=False, indent=2))
