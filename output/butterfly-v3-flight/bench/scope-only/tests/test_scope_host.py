"""Fragmented, fake serial protocol checks. No physical devices are opened."""
import contextlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'firmware'))
sys.path.insert(0, str(ROOT / 'host'))
import scope_cli
from scope_core import Controller


class Clock:
    def __init__(self): self.now = .25
    def monotonic(self): return self.now
    def sleep(self, seconds): self.now += seconds


class FakeSerial:
    def __init__(self, clock):
        self.clock, self.commands, self.output = clock, [], bytearray()
        self.closed, self.n, self.estop = False, 0, True
        def token():
            self.n += 1
            return '%016x' % self.n
        self.ctrl = Controller(lambda a, b: a-b, token)
        self.ctrl.tick(0, True)

    def emit(self, msg): self.output.extend((json.dumps(msg) + '\n').encode())
    def write(self, data):
        msg = json.loads(data)
        self.commands.append(msg)
        self.emit(self.ctrl.command(msg, int(self.clock.now * 1000), self.estop))
        return len(data)
    def read(self, size):
        now = int(self.clock.now * 1000)
        self.ctrl.tick(now, self.estop)
        challenge = self.ctrl.next_challenge(now)
        if challenge: self.emit(challenge)
        result = bytes(self.output[:min(size, 17)])
        del self.output[:len(result)]
        return result
    def close(self): self.closed = True


class HostTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.serial = FakeSerial(self.clock)
        self.opened = []
        def constructor(*args, **kwargs):
            self.opened.append((args, kwargs))
            return self.serial
        patches = [patch.object(scope_cli, 'time', self.clock),
                   patch.dict(sys.modules, {'serial': SimpleNamespace(Serial=constructor)})]
        for item in patches: item.start()
        self.addCleanup(lambda: [item.stop() for item in reversed(patches)])

    def args(self, command='run', **changes):
        values = dict(command=command, port='FAKE-NOT-A-DEVICE', log=None,
                      scope_only=True, actuator_disconnected=True)
        values.update(changes)
        return SimpleNamespace(**values)

    def execute(self, args):
        with contextlib.redirect_stdout(io.StringIO()): scope_cli.physical(args)

    def test_full_burst_with_fragmented_serial_and_stop(self):
        self.execute(self.args())
        ops = [m['op'] for m in self.serial.commands]
        self.assertEqual(ops[:3], ['status', 'reset', 'arm'])
        self.assertIn('pong', ops)
        self.assertEqual(ops.count('run'), 1)
        self.assertNotIn('configure', ops)
        self.assertEqual(ops[-1], 'stop')
        self.assertTrue(self.serial.closed)
        self.assertLess(self.clock.now, 4)

    def test_both_declarations_required_before_open(self):
        for field in ('scope_only', 'actuator_disconnected'):
            with self.assertRaises(RuntimeError): self.execute(self.args(**{field: False}))
        self.assertFalse(self.opened)

    def test_status_is_read_only(self):
        self.execute(self.args('status'))
        self.assertEqual([m['op'] for m in self.serial.commands], ['status'])

    def test_stop_sent_before_bad_input_is_read(self):
        self.serial.output.extend(b'garbled\n')
        with self.assertRaises(RuntimeError): self.execute(self.args('stop'))
        self.assertEqual(self.serial.commands[0]['op'], 'stop')
        self.assertTrue(self.serial.closed)

    def test_wrong_firmware_never_arms(self):
        self.serial.emit(dict(type='hello', status=dict(protocol='butterfly-bench-v1')))
        with self.assertRaisesRegex(RuntimeError, 'Wrong firmware'): self.execute(self.args())
        self.assertNotIn('arm', [m['op'] for m in self.serial.commands])
        self.assertEqual(self.serial.commands[-1]['op'], 'stop')

    def test_no_response_times_out_and_closes(self):
        self.serial.read = lambda size: b''
        with self.assertRaisesRegex(RuntimeError, 'timeout'): self.execute(self.args())
        self.assertEqual(self.serial.commands[-1]['op'], 'stop')
        self.assertTrue(self.serial.closed)

    def test_ctrl_c_after_start_sends_stop(self):
        read = self.serial.read
        def interrupted(size):
            if any(m['op'] == 'run' for m in self.serial.commands): raise KeyboardInterrupt
            return read(size)
        self.serial.read = interrupted
        with self.assertRaises(KeyboardInterrupt): self.execute(self.args())
        self.assertEqual(self.serial.commands[-1]['op'], 'stop')
        self.assertTrue(self.serial.closed)

    def test_estop_fault_is_not_reported_as_success(self):
        read = self.serial.read
        def disconnected(size):
            if self.clock.now > .8: self.serial.estop = False
            return read(size)
        self.serial.read = disconnected
        with self.assertRaisesRegex(RuntimeError, 'stopped early|rejected|estop'):
            self.execute(self.args())
        self.assertTrue(self.serial.closed)


if __name__ == '__main__': unittest.main()
