"""Couple the nominal MB0.5 CV/timer to a hypothetical 100 mAh 2S pack and electrical load."""
import csv
import math


def simulate(settings, output):
    cc = settings['cc_mA'] / 1000
    cv = settings['cv_V_typ']
    timer_s = settings['timer_h_nominal'] * 3600
    capacity = .100  # Ah
    soc_initial = .20
    r0, rp, tau = .40, .50, 12.0

    def ocv(soc):
        return 6.60 + 1.80 * soc

    def advance(soc, polarization, current, dt):
        return (soc + current * dt / (3600 * capacity),
                polarization + (rp * current - polarization) * -math.expm1(-dt / tau))

    soc, polarization, t, delivered_ah = soc_initial, 0.0, 0.0, 0.0
    cv_at = taper_at = None
    with (output / 'charge.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['time_s', 'SOC', 'pack_V', 'charge_A', 'state'])
        while t < timer_s:
            current = min(cc, max(0., (cv - ocv(soc) - polarization) / r0))
            terminal = ocv(soc) + polarization + r0 * current
            if cv_at is None and current < cc:
                cv_at = t
            if taper_at is None and current <= cc / 10:
                taper_at = t
            if t % 60 == 0 or t in (cv_at, taper_at):
                writer.writerow([t, soc, terminal, current, 'CC' if current >= cc else 'CV'])
            step = min(1., timer_s - t)
            delivered_ah += step * current / 3600
            soc, polarization = advance(soc, polarization, current, step)
            t += step
        writer.writerow([t, soc, ocv(soc) + polarization, 0., 'timer ended'])
    assert cv_at < taper_at < timer_s
    assert abs((soc - soc_initial) * capacity - delivered_ah) < 1e-10
    assert abs(ocv(soc) - cv) < .001
    charge_soc = soc

    def loaded_trial(mean, amplitude, dt, trace):
        t, pol, level, wh = 0., 0., charge_soc, 0.
        stride = round(1.0 / dt)
        for step in range(round(3600 / dt)):
            t = step * dt
            # Positive current convention during charge in advance(); negative on discharge.
            current = mean + amplitude * math.sin(2 * math.pi * 5 * t)
            pack_v = ocv(level) + pol - r0 * current
            actuator_v = pack_v - (current - .08) * .12
            reason = ('pack_floor_6V' if pack_v <= 6.0 else
                      'actuator_below_5V48' if actuator_v < 5.48 else
                      'SOC_30pct' if level <= .30 else '')
            if trace and (step % stride == 0 or reason):
                trace.writerow([mean, t, level, current, pack_v, actuator_v, wh, reason])
            if reason:
                return {'mean_A': mean, 'ripple_peak_A': amplitude, 'time_s': round(t, 4),
                        'stop': reason, 'SOC_at_stop': round(level, 5), 'delivered_Wh': round(wh, 5)}
            level, pol = advance(level, pol, -current, dt)
            wh += pack_v * current * dt / 3600
        raise RuntimeError('Discharge did not reach a model stop')

    results = []
    with (output / 'discharge.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['mean_A','time_s','SOC','instant_pack_A','pack_V','actuator_V','delivered_Wh','stop'])
        for mean, ripple in ((.5, .2), (1., .35), (1.5, .5)):
            case = loaded_trial(mean, ripple, .010, writer)
            refined = loaded_trial(mean, ripple, .005, None)
            assert case['stop'] == refined['stop']
            case['step_halving_delta_s'] = round(abs(case['time_s'] - refined['time_s']), 5)
            assert case['step_halving_delta_s'] < .25
            results.append(case)
    return {'capacity_mAh_assumed': 100, 'start_SOC': soc_initial, 'cc_mA': cc * 1000,
            'cv_V': cv, 'enter_CV_s': cv_at, 'first_below_C_over_10_s': taper_at,
            'timer_end_s_assuming_no_pauses': round(timer_s, 2), 'end_SOC_assumed_model': round(charge_soc, 5),
            'accepted_mAh': round(delivered_ah * 1000,5), 'discharge_from_relaxed_charged_pack': results}
