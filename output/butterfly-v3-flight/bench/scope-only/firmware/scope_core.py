"""Fixed NO-LOAD oscilloscope diagnostic; portable MicroPython/CPython logic.

No servo profiles, motion configuration, GPIO, or connection detection. The
operator declarations are not evidence that an actuator is physically absent.
"""

PROTOCOL = "butterfly-scope-v1"
FRAME_HZ = 50
PULSE_US = 1000
DURATION_MS = 3000
HEARTBEAT_MS = 300
CHALLENGE_MS = 200
CHALLENGE_INTERVAL_MS = 80
ESTOP_STABLE_MS = 200
RUN_PROOF_MS = 150
COMPLETE_REASON = "run completed; fresh reset/arm required"


class LineBuffer:
    """Bounded ASCII lines; discard a damaged line through its next newline."""
    def __init__(self, limit=256):
        self.limit = limit
        self.data = ""
        self.discarding = False

    def feed(self, char):
        if self.discarding:
            if char == "\n":
                self.discarding = False
            return None
        if char == "\r":
            return None
        if char == "\n":
            result, self.data = self.data, ""
            return result
        if len(char) != 1 or ord(char) < 32 or ord(char) > 126:
            self.data = ""
            self.discarding = True
            raise ValueError("non-ASCII protocol byte")
        if len(self.data) >= self.limit:
            self.data = ""
            self.discarding = True
            raise ValueError("protocol line too long")
        self.data += char
        return None


class Controller:
    def __init__(self, diff, session_factory):
        self.diff = diff
        self.session_factory = session_factory
        self.state = "FAULT"
        self.reason = "startup: stable contact and reset required"
        self.healthy_since = None
        self.estop_closed = False
        self.interlock_latched = True
        self.now = None
        self.session = None
        self.challenge = None
        self.challenge_number = 0
        self.last_token = None
        self.last_issue = None
        self.last_proof = None
        self.armed_at = None
        self.started_at = None
        self.completed_challenge = None
        self.actuator_disconnected_declared = False

    def fault(self, reason):
        self.state = "FAULT"
        self.reason = reason
        self.session = None
        self.challenge = None
        self.last_issue = None
        self.last_proof = None
        self.armed_at = None
        self.started_at = None
        self.completed_challenge = None
        self.actuator_disconnected_declared = False

    def stable(self):
        return (self.estop_closed and self.healthy_since is not None
                and self.now is not None
                and self.diff(self.now, self.healthy_since) >= ESTOP_STABLE_MS)

    def tick(self, now, estop_ok, interlock_latched=False):
        self.now = now
        self.estop_closed = bool(estop_ok)
        self.interlock_latched = bool(interlock_latched)
        if not self.estop_closed:
            self.healthy_since = None
            self.fault("estop open or wire break")
            return None
        if self.healthy_since is None:
            self.healthy_since = now
        if self.interlock_latched:
            self.fault("estop latch: stable contact and fresh reset required")
            return None
        if self.completed_challenge is not None:
            age = self.diff(now, self.completed_challenge[2])
            if age < 0 or age >= CHALLENGE_MS:
                self.completed_challenge = None
        if self.state not in ("ARMED", "RUNNING"):
            return None
        if not self.stable():
            self.fault("contact not stable")
            return None
        proof_time = self.armed_at if self.last_proof is None else self.last_proof
        age = self.diff(now, proof_time)
        if age < 0 or age >= HEARTBEAT_MS:
            self.fault("host heartbeat timeout")
            return None
        if self.challenge is not None:
            age = self.diff(now, self.challenge[1])
            if age < 0 or age >= CHALLENGE_MS:
                self.fault("challenge expired")
                return None
        if self.state != "RUNNING":
            return None
        elapsed = self.diff(now, self.started_at)
        if elapsed < 0:
            self.fault("run clock moved backwards")
            return None
        if elapsed >= DURATION_MS:
            session, challenge = self.session, self.challenge
            self.fault(COMPLETE_REASON)
            # An already-issued proof can still be in flight at the deadline.
            # This one-use receipt never keeps an active session or permission.
            if challenge is not None:
                self.completed_challenge = (session, challenge[0], challenge[1])
            return None
        return PULSE_US

    def new_token(self):
        # Board factory draws eight new bytes with os.urandom on every call.
        token = self.session_factory()
        if (type(token) is not str or len(token) != 16
                or any(c not in "0123456789abcdef" for c in token)
                or token == self.last_token or token == self.session):
            raise ValueError("fresh 64-bit random token unavailable")
        self.last_token = token
        return token

    def next_challenge(self, now):
        if self.state not in ("ARMED", "RUNNING") or self.challenge is not None:
            return None
        if self.last_issue is not None and self.diff(now, self.last_issue) < CHALLENGE_INTERVAL_MS:
            return None
        try:
            nonce = self.new_token()
        except Exception:
            self.fault("random token source failure")
            return None
        self.challenge_number += 1
        self.challenge = (nonce, now)
        self.last_issue = now
        return {"type": "challenge", "protocol": PROTOCOL,
                "session": self.session, "nonce": nonce,
                "sequence": self.challenge_number}

    def status(self):
        return {"protocol": PROTOCOL, "state": self.state,
                "reason": self.reason, "session": self.session,
                "scope_only": True,
                "actuator_disconnected_declared": self.actuator_disconnected_declared,
                "load_detection": False, "frame_hz": FRAME_HZ,
                "pulse_us": PULSE_US, "duration_ms": DURATION_MS,
                "output_requested": self.state == "RUNNING",
                "estop_closed": self.estop_closed, "estop_stable": self.stable(),
                "interlock_latched": self.interlock_latched,
                "power_removed": False}

    def command(self, msg, now, estop_ok, interlock_latched=False):
        self.tick(now, estop_ok, interlock_latched)
        request_id = msg.get("id") if type(msg) is dict else None
        op = msg.get("op") if type(msg) is dict else None
        try:
            if type(msg) is not dict or type(op) is not str:
                raise ValueError("command object/op required")
            if request_id is not None and (type(request_id) is not int
                    or not 0 <= request_id <= 2147483647):
                raise ValueError("id must be an integer from 0 to 2147483647")
            fields = {"status": (), "stop": (), "reset": (),
                      "arm": ("scope_only", "actuator_disconnected"),
                      "run": ("session",), "pong": ("session", "nonce")}
            if op not in fields:
                raise ValueError("unknown operation; configuration is not supported")
            if "protocol" in msg and msg["protocol"] != PROTOCOL:
                raise ValueError("incompatible protocol")
            for key in msg:
                if key not in ("id", "op", "protocol") and key not in fields[op]:
                    raise ValueError("unexpected field: " + str(key))
            if interlock_latched and op not in ("status", "stop"):
                raise ValueError("hardware latch not released; stable contact required")
            if op == "status":
                pass
            elif op == "stop":
                self.fault("operator stop")
            elif op == "reset":
                if self.state in ("ARMED", "RUNNING"):
                    raise ValueError("stop before reset")
                if not self.stable():
                    raise ValueError("estop must remain closed for 200 ms")
                self.fault("reset")
                self.state, self.reason = "IDLE", ""
            elif op == "arm":
                if self.state != "IDLE" or not self.stable():
                    raise ValueError("stable contact and fresh reset required")
                if (msg.get("scope_only") is not True
                        or msg.get("actuator_disconnected") is not True):
                    raise ValueError("both no-load operator declarations must be true")
                self.session = self.new_token()
                self.actuator_disconnected_declared = True
                self.state, self.reason = "ARMED", ""
                self.armed_at = now
                self.last_proof = self.last_issue = self.challenge = None
            elif op == "pong":
                completed = self.completed_challenge
                if (self.state == "FAULT" and self.reason == COMPLETE_REASON
                        and completed is not None
                        and msg.get("session") == completed[0]
                        and type(msg.get("nonce")) is str and msg["nonce"] == completed[1]
                        and 0 <= self.diff(now, completed[2]) < CHALLENGE_MS):
                    self.completed_challenge = None  # Acknowledge once, stay off.
                else:
                    if self.state not in ("ARMED", "RUNNING") or msg.get("session") != self.session:
                        raise ValueError("stale session")
                    if (self.challenge is None or type(msg.get("nonce")) is not str
                            or msg["nonce"] != self.challenge[0]):
                        raise ValueError("stale or duplicate challenge")
                    age = self.diff(now, self.challenge[1])
                    if age < 0 or age >= CHALLENGE_MS:
                        raise ValueError("late challenge")
                    self.challenge = None
                    self.last_proof = now
            elif op == "run":
                if self.state != "ARMED" or msg.get("session") != self.session:
                    raise ValueError("run requires fresh armed session")
                if (self.last_proof is None
                        or not 0 <= self.diff(now, self.last_proof) < RUN_PROOF_MS):
                    raise ValueError("fresh host challenge response required")
                if not self.actuator_disconnected_declared or not self.stable():
                    raise ValueError("stable no-load permission required")
                self.state = "RUNNING"
                self.started_at = now
            return {"type": "ack", "id": request_id, "op": op,
                    "ok": True, "status": self.status()}
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            self.fault("command rejected: " + str(exc))
            return {"type": "ack", "id": request_id, "op": op,
                    "ok": False, "error": str(exc), "status": self.status()}
