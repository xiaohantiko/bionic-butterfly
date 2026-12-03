"""Pico 2 / MicroPython v1.29.0 BENCH ONLY. See electronics/wiring.md.

GP4 is signal permission, not servo power. An independent power cutoff is required.
The shipped servo_profile.json intentionally prevents arming.
"""
from machine import Pin, PWM, WDT, disable_irq, enable_irq
import time
import sys
import select
import os
import binascii
import json
from bench_core import Controller, LineBuffer

# Establish disabled outputs before reading configuration or touching USB.
gate = Pin(4, Pin.OUT, value=0)
signal = Pin(2, Pin.OUT, value=0)
spare = Pin(3, Pin.OUT, value=0)  # Single-wing phase: GP3 never generates PWM.
estop = Pin(5, Pin.IN, Pin.PULL_DOWN)  # NC contact to 3V3; external 10k also required.
_estop_latched = True
_last_open_ms = time.ticks_ms()


def estop_irq(_):
    global _estop_latched, _last_open_ms
    gate.value(0)
    _estop_latched = True
    _last_open_ms = time.ticks_ms()


estop.irq(trigger=Pin.IRQ_FALLING, handler=estop_irq, hard=True)
wdt = WDT(timeout=1000)
pwm = None


def disable_signal():
    gate.value(0)
    if pwm is not None:
        pwm.duty_ns(0)
    spare.value(0)


def session_token():
    return binascii.hexlify(os.urandom(8)).decode()


def run():
    global pwm, _estop_latched, _last_open_ms
    try:
        with open("servo_profile.json") as file:
            raw = file.read(2049)
        if len(raw) > 2048:
            raise ValueError("profile too large")
        profile = json.loads(raw)
    except Exception:
        profile = None
    ctrl = Controller(profile, time.ticks_diff, session_token)
    if ctrl.profile is not None:
        pwm = PWM(signal, freq=ctrl.profile["frame_hz"], duty_ns=0)
    incoming = LineBuffer()
    rx_poll, tx_poll = select.poll(), select.poll()
    rx_poll.register(sys.stdin, select.POLLIN)
    tx_poll.register(sys.stdout, select.POLLOUT)
    tx = []
    last_loop = time.ticks_ms()

    def queue(message):
        text = json.dumps(message) + "\n"
        if len(tx) >= 8 or len(text) > 1024:
            disable_signal()
            ctrl.fault("USB transmit backlog")
            tx[:] = []
            return
        tx.append(text)

    def apply(now):
        global _last_open_ms
        raw_ok = bool(estop.value())
        if not raw_ok:
            _last_open_ms = now
        pulse = ctrl.tick(now, raw_ok)
        if _estop_latched:
            ctrl.fault("estop latch: reset required")
            pulse = None
        if pulse is None or pwm is None:
            disable_signal()
            return
        pwm.duty_ns(pulse*1000)
        irq_state = disable_irq()
        try:
            if estop.value() and not _estop_latched and ctrl.state == "RUNNING":
                gate.value(1)
                if not estop.value():
                    gate.value(0)
            else:
                gate.value(0)
        finally:
            enable_irq(irq_state)

    queue({"type":"hello","protocol":"butterfly-bench-v1","status":ctrl.status()})
    while True:
        now = time.ticks_ms()
        if time.ticks_diff(now,last_loop)>50 and ctrl.state=="RUNNING":
            disable_signal()
            ctrl.fault("control loop delayed over 50 ms")
        last_loop = now
        apply(now)
        # Bound parsing work so even a continuous input stream cannot monopolise the loop.
        for _ in range(32):
            if not rx_poll.poll(0):
                break
            char = sys.stdin.read(1)
            if not char:
                break
            try:
                line = incoming.feed(char)
                if line is None or not line:
                    continue
                msg = json.loads(line)
                now = time.ticks_ms()
                if type(msg) is dict and msg.get("op") == "reset":
                    disable_signal()
                    # Physical contact stability is independent of the software latch.
                    irq_state = disable_irq()
                    try:
                        if (ctrl.state not in ("ARMED","RUNNING") and estop.value()
                                and time.ticks_diff(now,_last_open_ms)>=200):
                            _estop_latched = False
                    finally:
                        enable_irq(irq_state)
                if _estop_latched:
                    ctrl.fault("estop latch: reset required")
                response = ctrl.command(msg,now,bool(estop.value()),_estop_latched)
                apply(time.ticks_ms())  # Revoke permission before any USB acknowledgement.
                queue(response)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                disable_signal()
                ctrl.fault("protocol error: " + str(exc))
                queue({"type":"error","error":"invalid input; output disabled"})
        apply(time.ticks_ms())
        challenge = ctrl.next_challenge(time.ticks_ms())
        if challenge is not None:
            queue(challenge)
        # USB writes can still stall in the runtime; the hardware WDT is the fallback.
        if tx and tx_poll.poll(0):
            chunk = tx[0][:32]
            count = sys.stdout.write(chunk)
            if count is None:
                count = len(chunk)
            if count:
                tx[0] = tx[0][count:]
                if not tx[0]:
                    tx.pop(0)
        wdt.feed()
        time.sleep_ms(1)


try:
    run()
finally:
    disable_signal()
    if pwm is not None:
        pwm.deinit()
    Pin(2, Pin.OUT, value=0)
    Pin(3, Pin.OUT, value=0)
    # WDT remains enabled and returns the board to the disabled startup path.
