"""Run the board entrypoint against in-memory GPIO/USB, never a real port.

These verify software ordering and latch behavior, not physical timing/electrics.
"""
import binascii
import itertools
import json
import runpy
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware"
sys.path.insert(0, str(FIRMWARE))
import scope_core


class BoardHarness:
    def __init__(self, closed=True, until=3800, edge_at=None):
        self.now = 0
        self.until = until
        self.edge_at = edge_at
        self.pins = {}
        self.pin_writes = []
        self.pwm_writes = []
        self.pwms = []
        self.wdts = []
        self.messages = []
        self.input = ""
        self.output = ""
        self.did_run = False
        self.id = 0
        board = self

        class Pin:
            OUT, IN, PULL_DOWN, IRQ_FALLING = 1, 2, 3, 4

            def __init__(self, pin, mode, pull=None, value=None):
                self.pin = pin
                self.mode = mode
                self.level = int(closed) if pin == 5 else (value or 0)
                self.handler = None
                board.pins[pin] = self
                if mode == self.OUT:
                    board.pin_writes.append((board.now, pin, self.level))

            def value(self, value=None):
                if value is None:
                    return self.level
                self.level = value
                board.pin_writes.append((board.now, self.pin, value))

            def init(self, mode, value=0):
                self.mode = mode
                self.value(value)

            def irq(self, trigger, handler, hard):
                assert hard is True and trigger == self.IRQ_FALLING
                self.handler = handler

        class PWM:
            def __init__(self, pin, freq, duty_ns):
                self.pin = pin
                self.freq = freq
                self.duty = duty_ns
                self.deinitialized = False
                board.pwms.append(self)

            def duty_ns(self, value):
                self.duty = value
                board.pwm_writes.append((board.now, value))

            def deinit(self):
                self.deinitialized = True

        class WDT:
            def __init__(self, timeout):
                self.timeout = timeout
                self.feeds = 0
                board.wdts.append(self)

            def feed(self):
                self.feeds += 1

        class Input:
            def read(self, count):
                text, board.input = board.input[:count], board.input[count:]
                return text

        class Output:
            def write(self, text):
                board.output += text
                while "\n" in board.output:
                    line, board.output = board.output.split("\n", 1)
                    message = json.loads(line)
                    board.messages.append(message)
                    if message.get("type") == "challenge":
                        board.send("pong", session=message["session"], nonce=message["nonce"])
                    if (message.get("op") == "pong" and message.get("ok")
                            and not board.did_run):
                        board.did_run = True
                        board.send("run", session=message["status"]["session"])
                return len(text)

        self.stdin, self.stdout = Input(), Output()

        class Poll:
            def register(self, stream, mode):
                self.stream = stream

            def poll(self, timeout):
                if self.stream is board.stdin:
                    return [(self.stream, 1)] if board.input else []
                return [(self.stream, 2)]

        def sleep_ms(amount):
            board.now += amount
            if board.now == 250:
                board.send("reset")
            if board.now == 350:
                board.send("arm", scope_only=True, actuator_disconnected=True)
            if board.edge_at is not None and board.now == board.edge_at:
                # An edge too short to be observed by the next polling tick.
                board.pins[5].level = 0
                board.pins[5].handler(board.pins[5])
                board.pins[5].level = 1
                assert board.pins[4].level == 0
            if board.now >= board.until:
                raise KeyboardInterrupt()

        tokens = itertools.count(1)
        self.modules = {
            "machine": types.SimpleNamespace(Pin=Pin, PWM=PWM, WDT=WDT,
                disable_irq=lambda: 0, enable_irq=lambda state: None),
            "time": types.SimpleNamespace(ticks_ms=lambda: board.now,
                ticks_diff=lambda a, b: a-b, sleep_ms=sleep_ms),
            "sys": types.SimpleNamespace(stdin=self.stdin, stdout=self.stdout),
            "select": types.SimpleNamespace(poll=Poll, POLLIN=1, POLLOUT=2),
            "os": types.SimpleNamespace(urandom=lambda n: next(tokens).to_bytes(n, "big")),
            "binascii": binascii,
            "json": json,
            "micropython": types.SimpleNamespace(alloc_emergency_exception_buf=lambda n: None),
            "scope_core": scope_core,
        }

    def send(self, op, **fields):
        self.id += 1
        self.input += json.dumps(dict(op=op, id=self.id, **fields)) + "\n"

    def run(self):
        with patch.dict(sys.modules, self.modules):
            try:
                runpy.run_path(str(FIRMWARE / "main.py"))
            except KeyboardInterrupt:
                pass


class BootTests(unittest.TestCase):
    def test_low_at_boot_is_maintenance_without_pwm_or_watchdog(self):
        board = BoardHarness(closed=False)
        with patch("builtins.print") as output:
            board.run()
        self.assertIn("MAINTENANCE", output.call_args[0][0])
        self.assertEqual(board.pwms, [])
        self.assertEqual(board.wdts, [])
        self.assertEqual(board.now, 0)
        self.assertEqual([board.pins[n].level for n in (2, 3, 4)], [0, 0, 0])
        board.pins[5].level = 1
        self.assertIsNone(board.pins[5].handler)
        self.assertEqual(board.pwms, [])  # Reclosing alone has no entrypoint.

    def test_normal_boot_fixed_pwm_finishes_and_gp3_never_rises(self):
        board = BoardHarness()
        board.run()
        self.assertTrue(board.did_run)
        self.assertEqual(len(board.wdts), 1)
        self.assertEqual(board.wdts[0].timeout, 1000)
        self.assertGreater(board.wdts[0].feeds, 1000)
        self.assertEqual([(p.pin.pin, p.freq) for p in board.pwms], [(2, 50)])
        self.assertTrue(all(v in (0, 1000000) for _, v in board.pwm_writes))
        highs = [t for t, pin, value in board.pin_writes if pin == 4 and value]
        self.assertTrue(highs)
        self.assertGreaterEqual(min(highs), 350)
        self.assertLessEqual(max(highs)-min(highs), 3000)
        self.assertTrue(all(value == 0 for _, pin, value in board.pin_writes if pin == 3))
        self.assertEqual([board.pins[n].level for n in (2, 3, 4)], [0, 0, 0])
        self.assertTrue(board.pwms[0].deinitialized)

    def test_brief_falling_irq_stays_disabled_after_raw_contact_recovers(self):
        board = BoardHarness(edge_at=600, until=1300)
        board.run()
        highs = [t for t, pin, value in board.pin_writes if pin == 4 and value]
        self.assertTrue(highs)
        self.assertLess(max(highs), 600)
        self.assertEqual(board.pins[5].level, 1)
        self.assertEqual(board.pins[4].level, 0)
        self.assertTrue(all(value == 0 for _, pin, value in board.pin_writes if pin == 3))


if __name__ == "__main__":
    unittest.main()
