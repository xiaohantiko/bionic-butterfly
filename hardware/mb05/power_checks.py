"""Independent bounds and non-vendor switch-level R-L-C stress replay for MB0.5."""
import csv
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def extremes(values):
    return [min(values),max(values)]


def ntc_temp(fraction, pull, series):
    resistance = fraction*pull/(1-fraction)-series
    return 1/(1/298.15+math.log(resistance/10000)/3950)-273.15


def boost(vin, limit, load, dt=2e-8, save=False, *, inductance=10e-6, copper=.31,
          trip_delay=0., measure_current=False, soft_start=False, off_time=.55e-6,
          switch_resistance=1.0):
    cap, forward = 6e-6,.4
    high, low, feedforward = 67300.,10000.,10e-12
    ratio = low/(high+low)
    decay = math.exp(-dt/((high*low/(high+low))*feedforward))
    out = vin-forward
    feedback = ratio*out
    current = 0.
    on = False
    timer = 0.
    above_limit = 0.
    peak_current = 0.
    cycles = 0
    threshold = limit
    samples = []
    tail_voltage, tail_input = [],[]
    for idx in range(round(.0015/dt)):
        instant = idx*dt
        if on and ((current>=threshold and above_limit>=trip_delay) or timer>=4e-6):
            on,timer = False,0.
        elif not on and timer>=off_time and feedback<1.233:
            on,timer = True,0.
            if soft_start:
                threshold = limit*(.25 if cycles<256 else .5 if cycles<512 else 1.)
                cycles += 1
        above_limit = above_limit+dt if on and current>=threshold else 0.
        if on:
            new_current = max(0.,current+dt*(vin-current*(copper+switch_resistance))/inductance)
            diode_current = 0.
        else:
            new_current = max(0.,current+dt*(vin-forward-out-current*copper)/inductance)
            diode_current = .5*(current+new_current)
        delta = dt*(diode_current-load-out/(high+low))/cap
        tau = (high*low/(high+low))*feedforward
        feedback = ratio*(out+delta)+(feedback-ratio*out)*decay+(1-ratio)*delta*tau/dt*(1-decay)
        current,out,timer = new_current,out+delta,timer+dt
        if measure_current:
            peak_current = max(peak_current,current)
        if instant>=.001:
            tail_voltage.append(out)
            tail_input.append(current)
        if save and idx % round(2e-6/dt)==0:
            samples.append([instant,vin,out,current,int(on),feedback])
    result = dict(vin_V=vin, assumed_peak_limit_A=limit, fixed_load_A=load, dt_s=dt,
                steady_Vmin=min(tail_voltage),steady_Vmax=max(tail_voltage),
                mean_input_A=sum(tail_input)/len(tail_input))
    if measure_current:
        result.update(startup_and_steady_peak_A=peak_current,
                      steady_rms_A=math.sqrt(sum(i*i for i in tail_input)/len(tail_input)))
    return result,samples


def main():
    design = json.loads((HERE/'design.json').read_text())
    refs={c['ref']:c for c in design['components']}
    expected={'R64':'67.3k','R65':'10k','R66':'64.9k','R67':'10k','R68':'9.09k','R69':'10.0k','R70':'1.00k','R71':'1.50M','R72':'249k','R73':'100k','C54':'100nF','L2':'10uH','R10':'68k','R11':'33k'}
    for ref,value in expected.items():
        assert refs[ref]['value'].split()[0]==value
    cv = [ref*(1+1.5e6*(1+ratio_a)/(249e3*(1+ratio_b)+switch))+leak*1.5e6*(1+ratio_a)
          for ref,ratio_a,ratio_b,switch,leak in itertools.product((1.156,1.184),(-.001,.001),(-.001,.001),(0,320),(-20e-9,20e-9))]
    boost_dc = [ref*(1+67300*(1+ratio_a)/(10000*(1+ratio_b)))+leak*67300*(1+ratio_a)
                for ref,ratio_a,ratio_b,leak in itertools.product((1.208,1.258),(-.001,.001),(-.001,.001),(-1e-6,1e-6))]
    cold = [ntc_temp(ratio,10000*pull,1000*series) for ratio,pull,series in itertools.product((.723,.753),(.999,1.001),(.999,1.001))]
    hot = [ntc_temp(ratio,10000*pull,1000*series) for ratio,pull,series in itertools.product((.356,.376),(.999,1.001),(.999,1.001))]
    cases=[]
    trace=[]
    for vin,peak,load in itertools.product((4.65,5.25),(.35,.45),(.010,.038)):
        row,samples = boost(vin,peak,load,save=(vin,peak,load)==(4.65,.35,.038))
        cases.append(row)
        trace.extend(samples)
    double,_=boost(4.65,.35,.038,dt=1e-8)
    baseline=next(r for r in cases if (r['vin_V'],r['assumed_peak_limit_A'],r['fixed_load_A'])==(4.65,.35,.038))
    assert abs(double['steady_Vmin']-baseline['steady_Vmin'])<.10
    assert max(cv)<8.4 and min(boost_dc)>max(cv)+.20
    assert min(r['steady_Vmin'] for r in cases)>max(cv)+.20
    assert max(r['mean_input_A'] for r in cases)<.298
    ntc_low=3*999/(10010+999)
    assert ntc_low>.1 and 1001/(9990+1001)<.356
    assert min(cold)>0 and max(hot)<45
    with (HERE/'power-switch-cases.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(cases[0]));writer.writeheader();writer.writerows(cases)
    with (HERE/'power-switch-trace.csv').open('w',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['time_s','input_V','boost_V','inductor_A','switch_on','FB_V']);writer.writerows(trace)
    summary=dict(scope='Hypotheses and numerical checks; 0 physical samples. Regulator time-domain replay starts after input precharge. No vendor macro-model.',
                 cc_mA=250*1.19/9090*1000, assumed_design_current_envelope_mA=[27,38],
                 cv_V_typ=1.170*(1+1.5e6/(249000+160)),cv_engineering_corners_V=extremes(cv),
                 boost_dc_setpoint_V_nominal=1.233*(1+67300/10000),boost_dc_engineering_corners_V=extremes(boost_dc),
                 charger_input_regulation_V_typ=1.190*(1+64900/10000),
                 timer_h_nominal=100/18.2,timer_h_range_excluding_pauses=[100*.95/18.2*.9,100*1.05/18.2*1.1],
                 ntc_cold_degC_est=extremes(cold),ntc_hot_degC_est=extremes(hot),harness_short_at_3V_NTCBIAS_pin_V_min=ntc_low,
                 ideal_charge_input_current_upper_A=max(boost_dc)*.038/(4.65*.65)+.002,
                 linear_charger_loss_ceiling_example_W=(max(boost_dc)-6)*.038,
                 flight_switch_gate_min_V=6*(.99*100000)/(.99*100000+1.01*22000),
                 usb_override_gate_min_V=4.65*(.99*100000)/(.99*100000+1.01*10000),
                 pwm_rail_ADC_at_8p4V_typ=8.4*33000/(68000+33000),
                 conversion_model_cases=len(cases),numerical_trace_rows=len(trace),boost_refined=double)
    (HERE/'power-checks.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
