"""Four-panel R03 gear/kinematics sizing; NumPy only."""
import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
R02 = ROOT / "output/butterfly-v3-flight/first-prototype-r01/four-wing-r02.json"
SOURCE = json.loads(R02.read_text())
AUDIT = json.loads((ROOT / "verification/2026-11-17-r02/wing/r02-wing-verification.json").read_text())
GEOMETRY = AUDIT["four_panel_geometry"]
G, RHO, BODY_AREA, ETA = 9.80665, 1.17, .0012, .86
POLARS = {"conservative": (.80, .12, 1.95), "reference": (1.05, .085, 1.70), "optimistic": (1.35, .055, 1.45)}
SERVO = {4.2: (.11, 1.4), 6.0: (.08, 1.8), 7.4: (.07, 2.1)}


class Kinematics:
    def __init__(self, frequency, amplitude, resolution):
        nstrip, nphase = resolution
        self.frequency, self.amplitude = frequency, amplitude
        radius, area, aft, panel, relative = [], [], [], [], []
        first_moment = 0.
        for label, data in SOURCE["panels"].items():
            outline = np.array(data["outline_outboard_aft_mm"]) * .001
            width = max(outline[:, 0])/nstrip
            for index in range(nstrip):
                station = width*(index+.5)
                hits = sorted(a[1] + (station-a[0])*(b[1]-a[1])/(b[0]-a[0])
                              for a,b in zip(outline,np.roll(outline,-1,axis=0))
                              if min(a[0],b[0])<=station<max(a[0],b[0]))
                assert len(hits)==2
                radius.append(station); area.append(width*(hits[1]-hits[0]))
                aft.append(hits[0]+.25*(hits[1]-hits[0])); panel.append(label=="hind")
                relative.append(station/max(outline[:,0]))
                first_moment += station*area[-1]*1418.*.000012
            for _,diameter,start,end in data["rods_mm"]:
                rod_mass = 1500*math.pi*(diameter*.0005)**2*math.dist(start,end)*.001
                first_moment += rod_mass*(start[0]+end[0])*.0005
        first_moment += (.0032 - GEOMETRY["side_film_and_rods_g"]*.001)*.035
        self.gravity_moment = first_moment*G
        self.radius, self.area, self.aft, self.hind, self.rel = map(np.array,(radius,area,aft,panel,relative))
        phase = (math.tau*np.arange(nphase)/nphase)[:,None]
        self.phase = phase
        self.angle = math.radians(amplitude)*np.sin(phase)
        self.speed = math.radians(amplitude)*math.tau*frequency*np.cos(phase)
        self.accel = -self.angle*(math.tau*frequency)**2
        self.twist = self.rel*np.cos(phase)
        self.project = np.cos(self.angle)
        self.inertia = GEOMETRY["side_inertia_with_hardware_assumption_kg_m2"]

    def loads(self, velocity, vertical, bias, twist, polar, details=False):
        gain, cd0, broad = POLARS[polar]
        transverse = self.radius*self.speed+vertical*self.project
        alpha=np.radians(bias+5.*self.hind+twist*self.twist)-np.arctan2(transverse,velocity)
        cl=gain*np.sin(2*alpha)
        cd=cd0+broad*np.sin(alpha)**2+cl**2/(math.pi*.72*(.6**2/GEOMETRY["total_area_m2"]))
        factor=.5*RHO*self.area*np.hypot(transverse,velocity)
        ft=factor*(cl*velocity-cd*transverse)
        fz=ft*self.project
        fx=factor*(-cl*transverse-cd*velocity)
        force = np.array([2*fx.sum(axis=1).mean()-.5*RHO*BODY_AREA*velocity*abs(velocity),
                          2*fz.sum(axis=1).mean()])
        if not details:
            return force
        torque=(self.inertia*self.accel[:,0] + self.gravity_moment*self.project[:,0]
                - (self.radius*ft).sum(axis=1))
        required_cg=(self.aft*fz + self.radius*np.sin(self.angle)*fx).sum(axis=1).mean()*2/force[1]
        return force, torque, required_cg


def solve(model, speed, mass, polar, guess=(14.,34.)):
    target=np.array([0.,mass*.001*G])
    params=np.array(guess,dtype=float)
    for _ in range(16):
        force=model.loads(speed,0.,*params,polar)
        error=force-target
        if np.linalg.norm(error)<1e-8:
            return params if -5<=params[0]<=35 and 0<=params[1]<=65 else None
        jac=np.column_stack([(model.loads(speed,0.,*(params+delta),polar)-force)/.02
                             for delta in ((.02,0.),(0.,.02))])
        if abs(np.linalg.det(jac))<1e-12:
            break
        update=np.linalg.solve(jac,error)
        params -= update*min(1.,12/max(1e-8,max(abs(update))))
        if not (-10<params[0]<50 and -10<params[1]<90):
            break
    return None


def envelope(model, torque, ratio, voltage, derate=1., specs=SERVO):
    seconds,kgcm=specs[voltage]
    omega=model.speed[:,0]/ratio
    servo_torque=torque*ratio/(1. if ratio==1 else ETA)
    max_speed=math.radians(60)/seconds*derate
    max_torque=kgcm*.0980665*derate
    available=max_torque*np.where(omega*servo_torque>0,np.maximum(0,1-abs(omega)/max_speed),1.)
    utilization=(math.inf if np.any((available==0)&(abs(servo_torque)>1e-12)) else
                 max(abs(servo_torque)/np.maximum(available,1e-12)))
    return (max(abs(omega))/max_speed, float(utilization),
            float(2*np.maximum(0.,omega*servo_torque).mean()), max(abs(servo_torque)))


def save_csv(name,rows):
    with (HERE/name).open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader();writer.writerows(rows)


def main():
    baseline=Kinematics(2.5,40,(80,192)).loads(2.5,0.,10,30,"optimistic")
    np.testing.assert_allclose(baseline,[.00518865735600491,.20666170159655206],atol=1e-10,rtol=0)
    results=[]
    for frequency in (2.5,3.25,4.,4.75):
        for amplitude in (35,45,55):
            model=Kinematics(frequency,amplitude,(20,72))
            for mass in (35,40,45,55):
                for speed in (2.5,3.,3.5,4.):
                    for polar in POLARS:
                        angles=solve(model,speed,mass,polar)
                        if angles is None:
                            results.append(dict(f_Hz=frequency,wing_half_deg=amplitude,mass_g=mass,U_ms=speed,polar=polar,
                                                bias_deg=None,twist_deg=None,CG_aft_mm=None,ratio=None,
                                                speed_use_7v4=None,torque_use_7v4=None,torque_use_6v=None,
                                                positive_servo_shaft_W=None,screen="no_trim_in_bounds"))
                            continue
                        _,torque,cg=model.loads(speed,0.,*angles,polar,True)
                        for ratio in (1.,1.5,2.,2.5):
                            su,tu,power,_=envelope(model,torque,ratio,7.4)
                            su6,tu6,_,_=envelope(model,torque,ratio,6.)
                            status=("both_pass" if max(su,tu,su6,tu6)<=.85 else
                                    "nominal_pass" if max(su,tu)<=.85 else "drive_reject")
                            results.append(dict(f_Hz=frequency,wing_half_deg=amplitude,mass_g=mass,U_ms=speed,polar=polar,
                                                bias_deg=angles[0],twist_deg=angles[1],CG_aft_mm=cg*1000,ratio=ratio,
                                                speed_use_7v4=su,torque_use_7v4=tu,torque_use_6v=tu6,
                                                positive_servo_shaft_W=power,screen=status))
    save_csv("sweep.csv",results)
    print("status",{key:sum(r["screen"]==key for r in results) for key in set(r["screen"] for r in results)})
    ranked=sorted((row for row in results if row["screen"] in ("both_pass","nominal_pass") and row["polar"]=="reference"),
                  key=lambda row:(row["screen"]!="both_pass",abs(row["mass_g"]-40),row["positive_servo_shaft_W"]))
    for row in ranked[:5]:print(row)
    report={"full_aero_grid":576, "distinct_aero_trims":sum(r["ratio"]==1 for r in results),
            "drive_screens":sum(r["ratio"] is not None for r in results),"drive_pass":len([r for r in results if "pass" in r["screen"]]),
            "reference_crosscheck_Fx_Fz_N":baseline.tolist(),"measured_samples":0}
    saving=[r for r in results if r["torque_use_7v4"] is not None]
    for label,filtered in (("best_any",saving),("best_reference",[r for r in saving if r["polar"]=="reference"])):
        report[label]=min(filtered,key=lambda r:max(r["torque_use_7v4"],r["speed_use_7v4"]))
    model=Kinematics(4.75,55,(80,192))
    cruise, mass = 2.5, .040
    angles=solve(model,cruise,mass*1000,"reference")
    force,torque,cg=model.loads(cruise,0.,*angles,"reference",True)
    check=Kinematics(4.75,55,(160,384))
    fine=check.loads(cruise,0.,*angles,"reference",True)
    np.testing.assert_allclose(fine[0],force,atol=.001,rtol=0)
    phase=model.phase[:,0]
    rpm=60*model.frequency
    crank_ratio=40.
    transmission_eta=.75
    crank_t=2*torque*math.radians(55)*np.cos(phase)
    motor_t=crank_t/(crank_ratio*transmission_eta)
    rpm_motor=rpm*crank_ratio
    motor_w=rpm_motor*math.tau/60
    report["candidate"]={"architecture":"central continuous motor, 40:1 reduction, sinusoidal dual follower; not fitted to MB0.5 PWM servo outputs",
        "mass_kg":mass,"f_hz":model.frequency,"wing_half_angle_deg":55,"airspeed_ms":cruise,
        "bias_and_tip_twist_deg":angles.tolist(),"F_N":force.tolist(),"fine_F_N":fine[0].tolist(),"CG_aft_of_drawing_origin_mm":float(cg*1000),
        "peak_hinge_torque_one_side_Nm":float(max(abs(torque))),"motor_rpm":rpm_motor,"reduction_ratio":crank_ratio,
        "assumed_transmission_efficiency":transmission_eta,"motor_peak_positive_torque_Nm":float(max(motor_t)),
        "motor_peak_braking_torque_Nm":float(max(0.,-min(motor_t))),
        "motor_mean_positive_shaft_W":float(np.maximum(0.,motor_t*motor_w).mean()),
        "motor_peak_positive_shaft_W":float(max(motor_t)*motor_w)}
    sizing=[dict(phase_deg=math.degrees(angle),side_root_deg=math.degrees(stroke),side_hinge_torque_Nm=demand_t,
                 crank_total_torque_Nm=crank_need,motor_torque_Nm=motor_need) for angle,stroke,demand_t,crank_need,motor_need
            in zip(phase,model.angle[:,0],torque,crank_t,motor_t)]
    save_csv("crank-duty.csv",sizing)
    bands=[]
    for polar in POLARS:
        for amplitude in (49.5,55):
            varied=Kinematics(4.75,amplitude,(80,192))
            for speed in (2.25,2.5,2.75):
                thrust,lift=varied.loads(speed,0.,*angles,polar)
                bands.append(dict(polar=polar,wing_half_deg=amplitude,U_ms=speed,Fx_N=thrust,Fz_N=lift,
                                  lift_weight_ratio=lift/(mass*G)))
    save_csv("same-hardware-sensitivity.csv",bands)
    def trajectory(initial,step):
        time=0.; state=np.array([0.,2.,*initial])
        records=[]
        def derivative(values):
            loads=model.loads(values[2],values[3],*angles,"reference")
            return np.r_[values[2:],loads/mass-[0.,G]]
        for index in range(round(8/step)+1):
            if index%round(.1/step)==0:
                records.append(dict(t_s=time,x_m=state[0],z_m=state[1],vx_ms=state[2],vz_ms=state[3]))
            change=derivative(state)
            state=state+step*derivative(state+.5*step*change)
            time+=step
        return records
    traces=[]
    for name,initial in (("trim",(cruise,0.)),("speed_minus_10pct",(cruise*.9,0.)),("initial_sink",(cruise,-.20))):
        main_track=trajectory(initial,.025);fine_track=trajectory(initial,.0125)
        assert abs(main_track[-1]["z_m"]-fine_track[-1]["z_m"])<.01
        if name=="trim":
            assert abs(fine_track[-1]["z_m"]-2)<.001
        traces.extend(dict(case=name,**row) for row in fine_track)
    save_csv("prescribed-crank-planar-track.csv",traces)
    report["planar_endpoints"]=[r for r in traces if r["t_s"]>7.99]
    assert report["drive_pass"]==0 and len(results)==1044
    (HERE/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps(report["candidate"]))


if __name__=="__main__":
    main()
