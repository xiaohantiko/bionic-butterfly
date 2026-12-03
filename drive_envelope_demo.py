"""Synthetic geared oscillator; SI units; no aircraft, airfoil or circuit-board data."""
import argparse
import csv
import math
from pathlib import Path


def simulate(case, frequency, amplitude_deg, ratio, load_factor, spring_factor, samples=240):
    amplitude = math.radians(amplitude_deg)
    cycle_rate = math.tau * frequency
    inertia = .000018
    stiffness = spring_factor * inertia * cycle_rate**2
    ratings = (.07, 11.)
    rows = []
    for index in range(samples):
        phase = math.tau * index / samples
        angle = amplitude * math.sin(phase)
        output_speed = amplitude * cycle_rate * math.cos(phase)
        acceleration = -angle * cycle_rate**2
        hinge_demand = inertia * acceleration + stiffness * angle + load_factor * output_speed * abs(output_speed)
        shaft_demand = hinge_demand * ratio
        shaft_speed = output_speed / ratio
        available = ratings[0] * (max(0., 1 - abs(shaft_speed) / ratings[1])
                                  if shaft_demand * shaft_speed > 0 else 1.)
        rows.append(dict(case=case, phase_deg=index*360/samples, hinge_speed_rad_s=output_speed,
                         hinge_demand_Nm=hinge_demand, shaft_speed_rad_s=shaft_speed,
                         shaft_demand_Nm=shaft_demand, available_Nm=available,
                         margin_Nm=available-abs(shaft_demand),
                         passes=abs(shaft_speed)<=ratings[1] and abs(shaft_demand)<=available))
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("output/drive-envelope"))
    directory=parser.parse_args().out
    directory.mkdir(exist_ok=True,parents=True)
    cases=[("gentle",1.2,28,1,.0004,0),("fast",4.6,32,1,.0004,0),
           ("geared_fast",4.6,32,2,.0004,0),("spring_fast",4.6,32,2,.0004,1.)]
    data=[]
    stats=[]
    for params in cases:
        rows=simulate(*params)
        stats.append(dict(case=params[0],model_pass=all(row["passes"] for row in rows),
                          invalid_samples=sum(not row["passes"] for row in rows),
                          peak_motor_speed_rad_s=max(abs(row["shaft_speed_rad_s"]) for row in rows),
                          minimum_torque_margin_Nm=min(row["margin_Nm"] for row in rows)))
        data.extend(rows)
    for filename,records in (("cycle.csv",data),("results.csv",stats)):
        with (directory/filename).open("w",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=records[0].keys())
            writer.writeheader();writer.writerows(records)


if __name__=="__main__":
    main()
