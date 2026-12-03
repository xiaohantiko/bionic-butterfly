#!/usr/bin/env python3
"""Unloaded oscilloscope diagnostic. No flashing, port scanning, or servo motion mode."""
import argparse
import json
from pathlib import Path
import sys
import time

PROTOCOL = 'butterfly-scope-v1'


def check_status(status):
    if not isinstance(status, dict) or status.get('protocol') != PROTOCOL:
        raise RuntimeError('Wrong firmware; expected the separate scope-only diagnostic')
    if (status.get('scope_only') is not True or status.get('frame_hz') != 50
            or status.get('pulse_us') != 1000 or status.get('duration_ms') != 3000):
        raise RuntimeError('Unexpected diagnostic constants; output not authorized')
    return status


class ScopeLink:
    def __init__(self, port, log_path=None):
        import serial
        self.log = open(log_path, 'a', encoding='utf-8') if log_path else None
        try:
            self.serial = serial.Serial(port, 115200, timeout=0,
                                        write_timeout=.15, exclusive=True)
        except BaseException:
            if self.log:
                self.log.close()
            raise
        self.buffer = bytearray()
        self.next_id = 0
        self.session = None
        self.respond = False
        self.proven = False
        self.last_status = None

    def record(self, direction, message):
        if self.log:
            self.log.write(json.dumps(dict(kind='PROTOCOL-NOT-MEASUREMENT',
                monotonic_s=time.monotonic(), direction=direction, message=message)) + '\n')

    def send(self, op, **fields):
        self.next_id += 1
        msg = dict(id=self.next_id, op=op, **fields)
        data = (json.dumps(msg, separators=(',', ':')) + '\n').encode('ascii')
        if len(data) > 256:
            raise RuntimeError('Command exceeds diagnostic line limit')
        if self.serial.write(data) != len(data):
            raise RuntimeError('Partial serial write')
        self.record('tx', msg)
        return self.next_id

    def receive(self, deadline):
        while time.monotonic() < deadline:
            if b'\n' in self.buffer:
                line, _, rest = self.buffer.partition(b'\n')
                self.buffer = bytearray(rest)
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)
                except (ValueError, UnicodeError) as exc:
                    raise RuntimeError('Unexpected serial data; check diagnostic run mode') from exc
                if type(msg) is not dict:
                    raise RuntimeError('Invalid protocol message')
                self.record('rx', msg)
                if 'status' in msg:
                    self.last_status = check_status(msg['status'])
                if msg.get('type') == 'challenge' and self.respond:
                    if (msg.get('protocol') != PROTOCOL
                            or msg.get('session') != self.session):
                        raise RuntimeError('Wrong heartbeat protocol or session')
                    self.send('pong', session=self.session, nonce=msg['nonce'])
                if (msg.get('op') == 'pong' and msg.get('ok') is True
                        and msg.get('status', {}).get('session') == self.session):
                    self.proven = True
                if msg.get('ok') is False or msg.get('type') == 'error':
                    raise RuntimeError(msg.get('error', 'Diagnostic rejected command'))
                return msg
            data = self.serial.read(256)
            if data:
                self.buffer.extend(data)
                if len(self.buffer) > 8192:
                    raise RuntimeError('Serial receive backlog')
            else:
                time.sleep(.002)
        return None

    def request(self, op, timeout=1.0, **fields):
        wanted = self.send(op, **fields)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            msg = self.receive(deadline)
            if msg and msg.get('type') == 'ack' and msg.get('id') == wanted:
                return check_status(msg['status'])
        raise RuntimeError('Acknowledgement timeout: ' + op)

    def close(self, send_stop):
        self.respond = False
        try:
            if send_stop:
                self.send('stop')
        except Exception:
            pass  # Best effort only; device timeout and physical disconnection remain necessary.
        finally:
            try:
                self.serial.close()
            finally:
                if self.log:
                    self.log.close()


def physical(args, link_factory=ScopeLink):
    if args.command == 'run' and not (args.scope_only and args.actuator_disconnected):
        raise RuntimeError('run requires --scope-only --actuator-disconnected; unplug ALL actuator wires')
    link = link_factory(args.port, args.log)
    try:
        if args.command == 'stop':
            print(json.dumps(link.request('stop'), ensure_ascii=False, indent=2))
            return
        status = check_status(link.request('status'))
        if args.command == 'status':
            print(json.dumps(status, ensure_ascii=False, indent=2))
            return
        if status['state'] in ('ARMED', 'RUNNING'):
            raise RuntimeError('Diagnostic already active; stop it explicitly')
        if not status.get('estop_stable'):
            raise RuntimeError('NC contact must be closed and stable; wait then check status')
        link.request('reset')
        status = link.request('arm', scope_only=True, actuator_disconnected=True)
        link.session = status['session']
        link.respond = True
        deadline = time.monotonic() + .18
        while not link.proven and time.monotonic() < deadline:
            link.receive(deadline)
        if not link.proven:
            raise RuntimeError('No fresh device heartbeat proof')
        link.request('run', session=link.session)
        print('SCOPE ONLY: requested 50 Hz / 1000 us for 3 s; not measured values or servo settings.')
        deadline = time.monotonic() + 3.5
        next_status = time.monotonic()
        while time.monotonic() < deadline:
            link.receive(min(deadline, time.monotonic() + .03))
            if link.last_status and link.last_status.get('state') == 'FAULT':
                break
            if time.monotonic() >= next_status:
                link.send('status')
                next_status = time.monotonic() + .15
        final = link.request('status')
        print(json.dumps(final, ensure_ascii=False, indent=2))
        if final.get('state') != 'FAULT' or final.get('output_requested'):
            raise RuntimeError('Diagnostic did not report disabled completion; apply physical stop')
        if final.get('reason') != 'run completed; fresh reset/arm required':
            raise RuntimeError('Diagnostic stopped early: ' + final.get('reason', 'unknown'))
    finally:
        link.close(send_stop=args.command != 'status')


def simulate(destination):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware'))
    from scope_core import Controller
    counter = iter(range(10000))
    ctrl = Controller(lambda a, b: a-b, lambda: '%016x' % next(counter))
    ctrl.tick(0, True)
    for msg in [dict(op='reset'), dict(op='arm', scope_only=True, actuator_disconnected=True)]:
        assert ctrl.command(msg, 250, True)['ok']
    challenge = ctrl.next_challenge(250)
    assert ctrl.command(dict(op='pong', session=ctrl.session, nonce=challenge['nonce']), 250, True)['ok']
    assert ctrl.command(dict(op='run', session=ctrl.session), 250, True)['ok']
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as output:
        for now in range(250, 3451, 10):
            pulse = ctrl.tick(now, True)
            challenge = ctrl.next_challenge(now)
            if challenge:
                assert ctrl.command(dict(op='pong', session=ctrl.session, nonce=challenge['nonce']), now, True)['ok']
            output.write(json.dumps(dict(kind='SIMULATION-NO-HARDWARE', elapsed_ms=now-250,
                commanded_pulse_us=pulse, state=ctrl.state,
                measured_pulse_us=None, measured_voltage_v=None)) + '\n')
    print('Offline simulation only; no serial port opened:', path.resolve())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sim = sub.add_parser('simulate')
    sim.add_argument('--out', default='scope-simulation.jsonl')
    for name in ('status', 'stop', 'run'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--port', required=True, help='explicit serial device; no automatic selection')
        cmd.add_argument('--log', help='optional protocol log, not oscilloscope measurements')
        if name == 'run':
            cmd.add_argument('--scope-only', action='store_true')
            cmd.add_argument('--actuator-disconnected', action='store_true',
                             help='operator declaration; software cannot detect physical disconnection')
    args = parser.parse_args(argv)
    try:
        if args.command == 'simulate':
            simulate(args.out)
        else:
            physical(args)
    except KeyboardInterrupt:
        print('Stop requested; press S1. No actuator may be connected.', file=sys.stderr)
        return 130
    except (RuntimeError, OSError, ValueError, KeyError, ImportError) as exc:
        print('Stopped:', exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
