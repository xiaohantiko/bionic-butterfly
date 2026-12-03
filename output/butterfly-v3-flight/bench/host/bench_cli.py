#!/usr/bin/env python3
"""Ground bench CLI. No scanning/flashing. Simulation never opens a serial port."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from bench_core import Controller, PROTOCOL


def synthetic_profile():
    # SOFTWARE FIXTURE ONLY. These values do not qualify any real servo.
    return dict(confirmed=True, servo_model="SIMULATION-NO-HARDWARE",
                evidence="Synthetic software test fixture; never copy to a board",
                supply_v=6, logic_high_v=4.75, pulse_min_us=1000,
                pulse_center_us=1500, pulse_max_us=2000, frame_hz=50,
                max_amplitude_us=100, max_flap_hz=2,
                max_pulse_slew_us_s=2000, max_pulse_accel_us_s2=30000)


def simulate(destination):
    tokens=iter("SIM-TOKEN-%d"%n for n in range(10000))
    ctrl = Controller(synthetic_profile(), lambda a,b:a-b, lambda:next(tokens))
    ctrl.tick(0, True)
    commands = [dict(op="reset"), dict(op="configure", amplitude_us=60,
                flap_hz=1, duration_ms=3000), dict(op="arm")]
    for command in commands:
        assert ctrl.command(command, 250, True)["ok"]
    challenge = ctrl.next_challenge(250)
    assert ctrl.command(dict(op="pong",session=challenge["session"],nonce=challenge["nonce"]),250,True)["ok"]
    assert ctrl.command(dict(op="run",session=ctrl.session),250,True)["ok"]
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as output:
        for now in range(250, 3451, 10):
            pulse = ctrl.tick(now, True)
            challenge = ctrl.next_challenge(now)
            if challenge:
                ctrl.command(dict(op="pong",session=challenge["session"],nonce=challenge["nonce"]),now,True)
            record = dict(kind="SIMULATION",elapsed_ms=now-250,
                          commanded_pulse_us=pulse,state=ctrl.state,
                          measured_angle_deg=None,measured_current_a=None)
            output.write(json.dumps(record)+"\n")
    print("Simulation only; no port opened. Wrote", path.resolve())


class Link:
    def __init__(self, port, log_path=None):
        try:
            import serial
        except ImportError as exc:
            raise RuntimeError("Physical commands require pyserial==3.5; see README") from exc
        # Explicit user port only. Never select a connected device automatically.
        self.serial = serial.Serial(port, 115200, timeout=0, write_timeout=0.15,
                                    exclusive=True)
        self.buffer = bytearray()
        self.next_id = 0
        self.session = None
        self.respond = False
        self.proven = False
        self.last_state = None
        self.log = open(log_path,"a",encoding="utf-8") if log_path else None

    def record(self, direction, value):
        if self.log:
            self.log.write(json.dumps(dict(kind="PROTOCOL-LOG-NOT-MEASUREMENT",
                monotonic_s=time.monotonic(),direction=direction,message=value))+"\n")

    def send(self, op, **fields):
        self.next_id += 1
        msg = dict(id=self.next_id,op=op,**fields)
        data = (json.dumps(msg,separators=(",",":"))+"\n").encode("ascii")
        if len(data)>256:
            raise ValueError("command exceeds board line limit")
        if self.serial.write(data) != len(data):
            raise RuntimeError("partial serial write")
        self.record("tx",msg)
        return self.next_id

    def receive(self, deadline):
        while time.monotonic()<deadline:
            if b"\n" in self.buffer:
                line,_,rest=self.buffer.partition(b"\n")
                self.buffer=bytearray(rest)
                if not line.strip():
                    continue
                try:
                    msg=json.loads(line)
                except (ValueError,UnicodeError) as exc:
                    raise RuntimeError("unexpected serial data; check normal firmware mode") from exc
                if type(msg) is not dict:
                    raise RuntimeError("unexpected protocol object")
                self.record("rx",msg)
                if msg.get("type")=="challenge" and self.respond:
                    if msg.get("session")!=self.session:
                        raise RuntimeError("unexpected heartbeat session")
                    self.send("pong",session=self.session,nonce=msg["nonce"])
                if msg.get("op")=="pong" and msg.get("ok"):
                    self.proven=True
                status=msg.get("status",{})
                if status:
                    if status.get("protocol")!=PROTOCOL:
                        raise RuntimeError("incompatible firmware protocol")
                    self.last_state=status.get("state")
                if msg.get("ok") is False or msg.get("type")=="error":
                    raise RuntimeError(msg.get("error","board rejected command"))
                return msg
            data=self.serial.read(256)
            if data:
                self.buffer.extend(data)
                if len(self.buffer)>8192:
                    raise RuntimeError("serial receive backlog")
            else:
                time.sleep(0.002)
        return None

    def request(self, op, timeout=1.0, **fields):
        wanted=self.send(op,**fields)
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            msg=self.receive(deadline)
            if msg and msg.get("type")=="ack" and msg.get("id")==wanted:
                return msg["status"]
        raise RuntimeError("board acknowledgement timeout: "+op)

    def stop_and_close(self, send_stop=True):
        self.respond=False
        try:
            if send_stop:
                self.send("stop")
        except Exception:
            pass  # This is best effort; board timeout and physical cutoff remain necessary.
        finally:
            self.serial.close()
            if self.log:
                self.log.close()


def physical(args):
    if args.command=="run" and not args.enable_output:
        raise RuntimeError("run requires --enable-output after documented bench checks")
    link=Link(args.port,args.log)
    try:
        if args.command=="stop":
            # STOP is the first transmitted command, even if the device has bad RX data.
            print(json.dumps(link.request("stop"),ensure_ascii=False,indent=2))
            return
        status=link.request("status")
        if args.command=="status":
            print(json.dumps(status,ensure_ascii=False,indent=2))
            return
        if not status.get("profile_valid"):
            raise RuntimeError("Board profile is unconfirmed. Output remains disabled.")
        if status["state"] in ("ARMED","RUNNING"):
            raise RuntimeError("Board already active; stop it explicitly first")
        # Normal contact and firmware stability must be checked on the device, too.
        time.sleep(0.3)
        link.request("reset")
        link.request("configure",amplitude_us=args.amplitude_us,
                     flap_hz=args.flap_hz,duration_ms=args.duration_ms)
        status=link.request("arm")
        link.session=status["session"]
        link.respond=True
        deadline=time.monotonic()+0.18
        while not link.proven and time.monotonic()<deadline:
            link.receive(deadline)
        if not link.proven:
            raise RuntimeError("no fresh device heartbeat proof")
        link.request("run",session=link.session)
        print("RUNNING: commanded PWM only. Ctrl-C requests signal stop; S2 cuts servo power.")
        deadline=time.monotonic()+args.duration_ms/1000+0.5
        next_status=time.monotonic()+0.15
        while time.monotonic()<deadline:
            link.receive(min(deadline,time.monotonic()+0.03))
            if link.last_state=="FAULT":
                break
            if time.monotonic()>=next_status:
                link.send("status")
                next_status=time.monotonic()+0.15
        print(json.dumps(link.request("status"),ensure_ascii=False,indent=2))
    finally:
        # Read-only status intentionally does not send stop or provide a heartbeat.
        link.stop_and_close(send_stop=args.command!="status")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    sim=sub.add_parser("simulate",help="offline software trace; no hardware access")
    sim.add_argument("--out",default="simulation.jsonl")
    for name in ("status","stop","run"):
        p=sub.add_parser(name)
        p.add_argument("--port",required=True,help="explicit device path; no auto-detection")
        p.add_argument("--log",help="optional protocol JSONL; not physical telemetry")
        if name=="run":
            p.add_argument("--enable-output",action="store_true")
            p.add_argument("--amplitude-us",type=float,default=20)
            p.add_argument("--flap-hz",type=float,default=0.5)
            p.add_argument("--duration-ms",type=int,default=3000)
    args=parser.parse_args()
    try:
        if args.command=="simulate":
            simulate(args.out)
        else:
            physical(args)
    except KeyboardInterrupt:
        print("Stop requested. If needed, open S2 to cut servo power.",file=sys.stderr)
        return 130
    except (RuntimeError,OSError,ValueError) as exc:
        print("Stopped:",exc,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
