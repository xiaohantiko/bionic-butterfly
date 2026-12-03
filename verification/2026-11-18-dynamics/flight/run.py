"""R02 ideal-stroke, fixed-attitude planar release; SI, still air, no ground contact model."""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[2] / 'output/butterfly-v3-flight/first-prototype-r01'
sys.path.insert(0, str(DESIGN / 'control'))
from wing_aero_screen import BODY_CDA_M2, BODY_INDUCED_E, G, POLARS, section_areas

source = json.loads((DESIGN / 'four-wing-r02.json').read_text())
case = max((row for row in source['scenarios'] if row['best_with_thrust_and_drive']),
           key=lambda row: row['best_with_thrust_and_drive']['force_z_N'])
best = case['best_with_thrust_and_drive']
radius, area, pitch_bias, tip, lag = [], [], [], [], []
for name in ('fore', 'hind'):
    strips, strip_area, length = section_areas(source['panels'][name]['outline_outboard_aft_mm'], 80)
    bias_deg, twist_deg, lag_deg = best[name + '_bias_tip_twist_lag_deg']
    radius.extend(strips)
    area.extend(2 * strip_area)
    pitch_bias.extend(np.full_like(strips, math.radians(bias_deg)))
    tip.extend(math.radians(twist_deg) * strips / length)
    lag.extend(np.full_like(strips, math.radians(lag_deg)))
radius, area, pitch_bias, tip, lag = map(np.array, (radius, area, pitch_bias, tip, lag))
mass = .035
amp = math.radians(case['single_amplitude_deg'])
rate = math.tau * case['freq_hz']
aspect = .6**2 / source['four_panels_total_area_m2']


def forces(time, vx, vz, phase, polar):
    theta = rate*time + phase
    project = math.cos(amp*math.sin(theta))
    tangent = radius * amp*rate*math.cos(theta) + vz*project
    speed = np.hypot(vx, tangent)
    alpha = pitch_bias + tip*np.cos(theta-lag) - np.arctan2(tangent, vx)
    gain, cd0, broad = POLARS[polar]
    cl = gain*np.sin(2*alpha)
    cd = cd0 + broad*np.sin(alpha)**2 + cl**2/(math.pi*BODY_INDUCED_E*aspect)
    factor = .5*1.17*area*speed
    drag = .5*1.17*BODY_CDA_M2*abs(vx)*vx
    return np.array([np.sum(factor*(-cl*tangent-cd*vx))-drag,
                     np.sum(factor*(cl*vx-cd*tangent))*project])


def release(vx, phase, polar, dt, save=False):
    state = np.array([0., 1., vx, 0.])
    def derivative(time, current):
        force = forces(time, *current[2:], phase, polar)
        return np.r_[current[2:], force/mass-[0., G]]
    rows = []
    for index in range(round(3/dt)+1):
        time = index*dt
        if save and index % max(1, round(.005/dt)) == 0:
            rows.append([time, *state, *forces(time, *state[2:], phase, polar)])
        first = derivative(time, state)
        updated = state + dt*derivative(time+dt/2, state+dt*first/2)
        if updated[1] <= 0:
            fraction = state[1]/(state[1]-updated[1])
            final = state + fraction*(updated-state)
            end = time+fraction*dt
            if save:
                rows.append([end, *final, *forces(end, *final[2:], phase, polar)])
            return end, final[0], rows
        state = updated
    raise ValueError('No crossing in modeled interval')


def write_csv(name, header, rows):
    with (HERE/name).open('w', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    mean = np.mean([forces(index/(192*case['freq_hz']), 2.5, 0., 0., case['polar'])
                    for index in range(192)], axis=0)
    np.testing.assert_allclose(mean, [best['net_force_x_N'], best['force_z_N']], atol=1e-10, rtol=0)
    matrix = []
    for speed in (0., 1., 2.5):
        for phase in (0, 90, 180, 270):
            for polar in POLARS:
                args = (speed, math.radians(phase), polar)
                end, distance, _ = release(*args,.002)
                check, check_dist, _ = release(*args,.001)
                matrix.append([speed, phase, polar, check, check_dist, abs(end-check), abs(distance-check_dist)])
    assert max(row[-2] for row in matrix) < .001
    write_csv('release-cases.csv', ['initial_vx_m_s','phase_deg','polar','to_z0_s','x_at_z0_m','step_delta_s','step_delta_x_m'], matrix)
    end, distance, trace = release(2.5, 0, case['polar'], .001, True)
    write_csv('release-trace.csv',['t_s','x_m','z_m','vx_m_s','vz_m_s','Fx_N','Fz_N'],trace)
    data = dict(assumed_initial_height_m=1, mass_kg=mass, held_mean_Fx_Fz_N=mean.tolist(),
                weight_N=mass*G, cases=len(matrix), baseline_to_z0_s=end, baseline_x_m=distance,
                time_range_s=[min(row[3] for row in matrix),max(row[3] for row in matrix)],
                max_dt_delta_s=max(row[-2] for row in matrix), max_dt_delta_x_m=max(row[-1] for row in matrix),
                design_case=case, status='MODEL_ONLY_FIXED_ATTITUDE_NO_FLIGHT_CLEARANCE')
    (HERE/'summary.json').write_text(json.dumps(data,indent=2)+'\n')


if __name__ == '__main__':
    main()
