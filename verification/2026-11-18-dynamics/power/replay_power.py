"""Host-only MB0.3 versus MB0.4 power/RC fault injection and 2S energy examples."""

import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2] / "output/butterfly-v3-flight"
sys.path[:0] = [str(PROJECT / "mainboard-v0.3"), str(PROJECT / "first-prototype-r01/control")]
from build_review import Interlock
from simulate_r01 import RcInput, control_sample, new_controller, rc_bytes, virtual_pwm


def write_csv(name, rows):
    with (HERE / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


@dataclass
class Pack:
    soc: float
    capacity_ah: float = .100
    resistance_ohm: float = .40
    polar_resistance_ohm: float = .50
    tau_s: float = 12.
    polarization_v: float = 0.

    @property
    def ocv(self):
        return 6.60 + 1.80*self.soc

    def terminal(self, current_a):
        return self.ocv - self.polarization_v - self.resistance_ohm*current_a

    def advance(self, current_a, dt_s):
        self.soc -= current_a*dt_s/(3600*self.capacity_ah)
        self.polarization_v += -math.expm1(-dt_s/self.tau_s) * (
            self.polar_resistance_ohm*current_a-self.polarization_v)


class StickyGate:
    def __init__(self):
        self.value = False
        self.last_clock = False

    def tick(self, permit, clock):
        if not permit:
            self.value = False
        elif clock and not self.last_clock:
            self.value = True
        self.last_clock = clock
        return self.value


class Sequencer:
    def __init__(self):
        self.stop()

    def stop(self):
        self.mixer = new_controller(50., 2.5)
        self.decoder = RcInput()
        self.phase = "locked"
        self.qualification_ms = 0
        self.age_ms = 0

    def tick(self, now_ms, ready, pg, feedback, packet):
        if not ready or (self.phase == "active" and not (pg and feedback)):
            self.stop()
            return
        sample = control_sample(self.decoder, self.mixer, packet, now_ms/1000)
        if virtual_pwm(sample) is None:
            self.phase = "locked"
            self.qualification_ms = self.age_ms = 0
            return
        self.age_ms += 1
        if self.phase == "locked":
            self.phase = "setup"
        elif self.phase == "setup":
            self.phase = "power_edge"
        elif self.phase in ("power_edge", "wait_pg"):
            self.phase = "wait_pg"
            self.qualification_ms = self.qualification_ms+1 if pg else 0
            if self.qualification_ms >= 5:
                self.phase = "signal_setup"
            elif self.age_ms > 35:
                self.stop()
        elif self.phase == "signal_setup":
            if pg:
                self.phase = "signal_edge"
            else:
                self.stop()
        elif self.phase == "signal_edge":
            if feedback and pg:
                self.phase = "active"
            else:
                self.stop()

    def requests(self):
        return (self.phase != "locked", self.phase == "power_edge",
                self.phase in ("signal_setup", "signal_edge", "active"), self.phase == "signal_edge")


def short_run(kind):
    sequence, original, secondary, pack = Sequencer(), Interlock(), StickyGate(), Pack(.78)
    previous_pwm = previous_power = pg = False
    rail_v = 0.
    energy_j = 0.
    rows = []
    for tick in range(561):
        usb_v = 5. if kind == "usb" and 200 <= tick < 240 else 0.
        logic_v = 2.95 if kind == "logic_brownout" and 200 <= tick < 240 else 3.30
        busy = kind == "brief_rail_dip" and 200 <= tick < 210
        current = .08 + (.08 if previous_power else 0.) + (
            .75 + .30*math.cos(2*math.tau*2.5*tick/1000) if previous_pwm else 0.)
        if kind == "pack_overload" and 200 <= tick < 215 and previous_power:
            current += 8.
        pack_v = pack.terminal(current)
        target = max(0., pack_v) if previous_power else 0.
        rail_v += -math.expm1(-.001/.002)*(target-rail_v)
        if kind == "brief_rail_dip" and 202 <= tick < 204:
            rail_v = 4.8
        if kind == "no_act_supply":
            rail_v = 0.
        pg = rail_v >= (5.40 if pg else 5.48)
        usb, logic_ok = usb_v > 3.13, logic_v >= 3.07
        ready = not usb and logic_ok and original.ready_ms >= 28
        send = tick % 10 == 0 and not (kind == "rc_gap" and 150 <= tick < 410)
        arm = kind == "high_at_boot" or (tick >= 60 and not 420 <= tick < 440)
        throttle = .50 if arm and (90 <= tick < 420 or tick >= 470) else 0.
        packet = rc_bytes(throttle=throttle, arm=arm) if send else b""
        if not busy:
            sequence.tick(tick, ready, pg, previous_pwm, packet)
        hold, first_edge, signal_req, second_edge = sequence.requests()
        power, bare_permit = original.tick(usb=usb, rail_ok=logic_ok, arm_hold=hold,
                    clock=first_edge, power=hold, signal=signal_req, act_ok=pg)
        pwm = secondary.tick(bare_permit, second_edge)
        assert not pwm or (power and pg and signal_req and not usb and logic_ok)
        rows.append(dict(case=kind, time_ms=tick, pack_soc=round(pack.soc,8),
                    current_A=round(current,6), terminal_V=round(pack_v,6), act_V=round(rail_v,6),
                    logic_V=logic_v, usb_V=usb_v, valid_frame=int(send), arm_switch=int(arm),
                    throttle=throttle, cpu_tick=int(not busy), rail_good=int(pg), phase=sequence.phase,
                    power_enable=int(power), pwm_MB03_same_requests=int(bare_permit),
                    pwm_arm_clock=int(second_edge), pwm_MB04=int(pwm)))
        pack.advance(current,.001)
        energy_j += current*pack_v*.001
        previous_power, previous_pwm = power, pwm
    return rows, energy_j


def charge_run(cell_soc_offset=0.):
    pack = Pack(.20)
    rows, stages = [], {}
    delivered_ah = 0.
    for second in range(24000):
        current = max(0., min(.0327, (8.40-pack.ocv+pack.polarization_v)/pack.resistance_ohm))
        terminal = pack.terminal(-current)
        phase = "CC" if current >= .0327-1e-12 else "CV"
        high_cell_v = terminal/2 + .90*cell_soc_offset
        low_cell_v = terminal/2 - .90*cell_soc_offset
        if cell_soc_offset and high_cell_v >= 4.2:
            phase = "CELL_STOP_PROXY"
        elif phase == "CV" and current <= .00327:
            phase = "END"
        stages.setdefault(phase, second)
        if second%60 == 0 or stages[phase] == second:
            rows.append(dict(initial_soc_offset_per_cell=cell_soc_offset, time_s=second,
                             phase=phase, mean_soc_fraction=round(pack.soc,7),
                             pack_V=round(terminal,7), high_cell_V=round(high_cell_v,7),
                             low_cell_V=round(low_cell_v,7),
                             charge_mA=round(1000*current,5),
                             usb_input_mA_ex_aux=round(1000*9.5*current/(5*.75),5)))
        if phase in ("END", "CELL_STOP_PROXY"):
            assert abs((pack.soc-.20)*pack.capacity_ah-delivered_ah) < 1e-11
            return rows, dict(cc_to_cv_s=stages.get("CV"), termination_s=second,
                              reason=phase, high_cell_V=round(high_cell_v,7),
                              low_cell_V=round(low_cell_v,7), pack_V=round(terminal,7),
                              delivered_mAh=round(1000*delivered_ah,5), end_soc=pack.soc)
        assert terminal <= 8.400001 and -1e-6 <= pack.soc <= 1.000001
        delivered_ah += current/3600
        pack.advance(-current,1)
    raise AssertionError("charge never terminated")


def discharge_run(mean_a, amplitude_a, dt=.01):
    pack = Pack(1.)
    rows = []
    until = 0
    delivered_wh = 0.
    while pack.soc > .30 and until*dt < 7200:
        elapsed = until*dt
        current = mean_a + amplitude_a*math.cos(math.tau*5*elapsed)
        terminal = pack.terminal(current)
        stop = terminal <= 6.00
        if until % max(1, round(1/dt)) == 0 or elapsed < .4 or stop:
            rows.append(dict(mean_current_A=mean_a, ripple_peak_A=amplitude_a, time_s=round(elapsed,5),
                             soc_fraction=round(pack.soc,7), instantaneous_A=round(current,6),
                             terminal_V=round(terminal,7), delivered_Wh=round(delivered_wh,7)))
        if stop:
            return rows, dict(mean_A=mean_a, time_s=round(elapsed,5), stop="assumed_6V_pack_floor",
                              final_soc=round(pack.soc,7), delivered_Wh=round(delivered_wh,7))
        pack.advance(current,dt)
        delivered_wh += current*terminal*dt/3600
        until += 1
    rows.append(dict(mean_current_A=mean_a, ripple_peak_A=amplitude_a, time_s=round(until*dt,5),
                    soc_fraction=round(pack.soc,7), instantaneous_A="", terminal_V="",
                    delivered_Wh=round(delivered_wh,7)))
    return rows, dict(mean_A=mean_a, time_s=round(until*dt,5), stop="assumed_30pct_soc_reserve",
                      final_soc=round(pack.soc,7), delivered_Wh=round(delivered_wh,7))


def main():
    checks, all_rows, cases = {}, [], {}

    def verify(label, condition):
        assert condition, label
        checks[label] = True

    for case in ("nominal","brief_rail_dip","pack_overload","usb","logic_brownout","rc_gap",
                 "high_at_boot","no_act_supply"):
        rows, energy_j = short_run(case)
        def runs(start, end):
            return [row["time_ms"] for row in rows[start:end] if row["pwm_MB04"]]
        starts = [row["time_ms"] for idx, row in enumerate(rows) if row["pwm_MB04"]
                  and (idx == 0 or not rows[idx-1]["pwm_MB04"])]
        stops = [row["time_ms"] for idx, row in enumerate(rows) if idx and not row["pwm_MB04"]
                 and rows[idx-1]["pwm_MB04"]]
        if case in ("high_at_boot","no_act_supply"):
            verify(case + "_never_enables_pwm", not runs(0,561))
        else:
            verify(case+"_armed_before_fault", len(runs(100,140)) == 40)
            verify(case+"_fresh_switch_sequence_recovers", len(runs(470,561)) == 91)
        if case in ("usb","logic_brownout","brief_rail_dip","pack_overload"):
            verify(case+"_no_stale_restart", not runs(205,440))
        if case == "brief_rail_dip":
            verify("original_restarts_while_cpu_blocked", any(
                row["pwm_MB03_same_requests"] and not row["pwm_MB04"] and not row["cpu_tick"]
                for row in rows[204:210]))
        if case == "rc_gap":
            verify("last_good_frame_140ms_still_enabled_at_390ms", rows[390]["pwm_MB04"])
            verify("at_391ms_disabled_stays_off_after_high_frame", not runs(391,440))
        if case == "nominal":
            verify("normal_continuous_before_commanded_disarm", len(runs(100,420))==320)
        cases[case] = dict(pwm_start_ms=starts, pwm_stop_ms=stops,
                max_current_A=max(row["current_A"] for row in rows),
                min_pack_V=min(row["terminal_V"] for row in rows), synthetic_energy_J=round(energy_j,6))
        all_rows.extend(rows)
    active = next(row for row in all_rows if row["case"]=="brief_rail_dip" and row["cpu_tick"]==0
                  and row["time_ms"]>=204 and row["pwm_MB03_same_requests"] and not row["pwm_MB04"])
    charge, charge_summary = charge_run()
    unbalanced, mismatch = charge_run(.04)
    verify("ideal_balanced_charge_enters_CC_CV_END", {row["phase"] for row in charge}=={"CC","CV","END"})
    verify("emulator_input_headroom_excluding_aux", max(row["usb_input_mA_ex_aux"] for row in charge)<298.347)
    verify("imbalanced_cell_crosses_ceiling_before_pack_reaches_8p4V",
           mismatch["reason"]=="CELL_STOP_PROXY" and mismatch["high_cell_V"]>=4.2 and mismatch["pack_V"]<8.4)
    sweep, discharge = [], []
    for mean_a, ripple_a in ((.5,.20),(1.,.35),(1.5,.50)):
        rows, result = discharge_run(mean_a,ripple_a)
        _, refined = discharge_run(mean_a,ripple_a,.005)
        result["dt_halving_delta_s"] = round(result["time_s"]-refined["time_s"],5)
        verify(f"{mean_a}A_stop_converges_0p1s", abs(result["dt_halving_delta_s"]) <= .1)
        discharge.extend(rows)
        sweep.append(result)
    write_csv("fault-trace-1ms.csv", all_rows)
    write_csv("charge-trace.csv", charge+unbalanced)
    write_csv("discharge-trace.csv", discharge)
    summary = {"scope":"Synthetic electrical drive/load examples; actual_hardware_samples=0.",
               "scenarios":cases, "electrical_trace_rows":len(all_rows),
               "brief_dip_old_auto_restart_ms":active["time_ms"], "charge":charge_summary,
               "imbalanced_charge_proxy":mismatch,
               "discharge":sweep,"checks":checks,"check_count":len(checks)}
    (HERE / "power-result.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
