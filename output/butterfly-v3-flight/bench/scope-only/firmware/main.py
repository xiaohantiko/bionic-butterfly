"""Pico 2 NO-LOAD SCOPE ONLY; temporarily install with scope_core.py.

Disconnect ALL actuators. GP4 controls signal permission, never actuator power.
Cold boot with GP5 LOW (S1 open/pressed) returns to REPL without PWM or WDT.
Closing S1 after that cannot start this diagnostic: a new hard reset is required.
"""
from machine import Pin

# Set outputs before USB, JSON, or diagnostic-module initialization.
gate = Pin(4, Pin.OUT, value=0)
signal = Pin(2, Pin.OUT, value=0)
spare = Pin(3, Pin.OUT, value=0)
estop = Pin(5, Pin.IN, Pin.PULL_DOWN)  # Existing NC circuit; external 10k required.


def scope_mode():
    from machine import PWM, WDT, disable_irq, enable_irq
    import time
    import sys
    import select
    import os
    import binascii
    import json
    import micropython
    from scope_core import Controller, LineBuffer, PROTOCOL, FRAME_HZ

    micropython.alloc_emergency_exception_buf(100)
    latched = True
    last_open_ms = time.ticks_ms()
    pwm = None

    def estop_irq(_):
        nonlocal latched, last_open_ms
        # Hard IRQ: pre-existing references and small integers only; no JSON,
        # formatting, allocation, PWM construction, or controller calls.
        gate.value(0)
        latched = True
        last_open_ms = time.ticks_ms()

    def disable_signal():
        gate.value(0)
        if pwm is not None:
            pwm.duty_ns(0)
        spare.value(0)

    def session_token():
        return binascii.hexlify(os.urandom(8)).decode()

    estop.irq(trigger=Pin.IRQ_FALLING, handler=estop_irq, hard=True)
    # If USB or the VM stalls, WDT forces the disabled boot path. It cannot be
    # disabled afterwards; enter maintenance by S1 + unplug/replug USB.
    wdt = WDT(timeout=1000)
    try:
        ctrl = Controller(time.ticks_diff, session_token)
        pwm = PWM(signal, freq=FRAME_HZ, duty_ns=0)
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
            nonlocal last_open_ms
            raw_ok = bool(estop.value())
            if not raw_ok:
                last_open_ms = now
            pulse = ctrl.tick(now, raw_ok, latched)
            if pulse is None:
                disable_signal()
                return
            pwm.duty_ns(pulse * 1000)
            irq_state = disable_irq()
            try:
                # A pending falling edge prevents permission from surviving
                # this critical section; also re-read the physical contact.
                if (estop.value() and not latched and ctrl.state == "RUNNING"
                        and ctrl.stable()):
                    gate.value(1)
                    if not estop.value():
                        gate.value(0)
                else:
                    gate.value(0)
            finally:
                enable_irq(irq_state)

        queue({"type": "hello", "protocol": PROTOCOL, "status": ctrl.status()})
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, last_loop) > 50 and ctrl.state in ("ARMED", "RUNNING"):
                disable_signal()
                ctrl.fault("control loop delayed over 50 ms")
            last_loop = now
            apply(now)
            # Bound input work; an endless byte stream cannot extend a run.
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
                        irq_state = disable_irq()
                        try:
                            if (ctrl.state not in ("ARMED", "RUNNING")
                                    and estop.value()
                                    and time.ticks_diff(now, last_open_ms) >= 200):
                                latched = False
                        finally:
                            enable_irq(irq_state)
                    response = ctrl.command(msg, now, bool(estop.value()), latched)
                    apply(time.ticks_ms())  # Disable before any acknowledgement.
                    queue(response)
                except (ValueError, TypeError, KeyError, OverflowError) as exc:
                    disable_signal()
                    ctrl.fault("protocol error: " + str(exc))
                    queue({"type": "error", "protocol": PROTOCOL,
                           "error": "invalid input; output disabled"})
            apply(time.ticks_ms())
            challenge = ctrl.next_challenge(time.ticks_ms())
            if challenge is not None:
                queue(challenge)
            # A token-source failure changes state without a received command.
            apply(time.ticks_ms())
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
    finally:
        disable_signal()
        if pwm is not None:
            pwm.deinit()
        signal.init(Pin.OUT, value=0)
        spare.init(Pin.OUT, value=0)
        # WDT remains active. Never claim Ctrl-C disables an RP2 watchdog.


if not estop.value():
    print("SCOPE MAINTENANCE: GP2/GP3/GP4 LOW; PWM/WDT not started. "
          "Disconnect all actuators. Restore files in REPL; then hard-reset "
          "with GP5 closed/high. Releasing S1 alone does not start output.")
else:
    scope_mode()
