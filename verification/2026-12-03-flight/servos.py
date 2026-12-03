"""Alternative same-signal servos, elastic assistance and installation mass accounted."""
import math
import json
import numpy as np
from run import Kinematics, HERE, POLARS, SERVO, envelope, solve, save_csv

MOTORS={
    "A06 V6":(7.,SERVO),
    "X08H Plus V6":(9.,{6.:(.15,3.8),7.4:(.12,4.84)}),
    "DS215MG V8":(20.,{6.:(.060,3.1),7.4:(.055,3.7)})}


def main():
    best={}
    rows=[]
    for label,(single_mass,rating) in MOTORS.items():
        for polar in POLARS:
            for voltage in (6.,7.4):
                key=(label,polar,voltage)
                best[key]={"servo":label,"polar":polar,"V":voltage,"min_utilization":float("inf"),"test_count":0}
    for frequency in (2.5,3.25,4.,4.75,5.5):
        for amplitude in (35,45,55):
            model=Kinematics(frequency,amplitude,(20,72))
            for label,(single_mass,rating) in MOTORS.items():
                mass=35.-15.4+2*1.1*single_mass+1.5
                for velocity in (2.5,3.,3.5,4.):
                    for polar in POLARS:
                        angles=solve(model,velocity,mass,polar)
                        if angles is None:continue
                        _,demand,_=model.loads(velocity,0.,*angles,polar,True)
                        for fraction in (0.,.5,1.):
                            stiffness=fraction*model.inertia*(math.tau*frequency)**2
                            torque=demand+stiffness*model.angle[:,0]
                            for ratio in (1.,1.25,1.5,2.,2.5,3.,4.):
                                for voltage in (6.,7.4):
                                    speed,util,power,_=envelope(model,torque,ratio,voltage,specs=rating)
                                    bound=max(speed,util)
                                    key=(label,polar,voltage)
                                    entry=best[key]
                                    entry["test_count"]+=1
                                    if bound<entry["min_utilization"]:
                                        entry.update(min_utilization=bound,freq_Hz=frequency,half_deg=amplitude,U_ms=velocity,
                                            mass_g=mass,ratio=ratio,bias_deg=float(angles[0]),tip_twist_deg=float(angles[1]),
                                            stiffness_Nm_per_rad=stiffness,positive_shaft_W=power)
    rows=list(best.values())
    for row in rows:
        if row["min_utilization"]==float("inf"):row["min_utilization"]=None
    save_csv("alternate-servos.csv",rows)
    print(json.dumps(rows,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
