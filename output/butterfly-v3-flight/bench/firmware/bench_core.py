"""Single-wing BENCH signal controller, shared by MicroPython and host tests.

No GPIO access here. Pulse widths are commands, not measured wing angles.
Stopping removes the signal permission; it does NOT remove servo power.
"""
import math

PROTOCOL = "butterfly-bench-v1"
HEARTBEAT_MS = 300
CHALLENGE_MS = 200
CHALLENGE_INTERVAL_MS = 80
ESTOP_STABLE_MS = 200
MAX_RUN_MS = 10000
RAMP_MS = 1000


def number(value, low, high, name, integer=False):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(name + ": finite number required")
    if integer and type(value) is not int:
        raise ValueError(name + ": integer required")
    if not low <= value <= high:
        raise ValueError(name + ": outside limits")
    return value


def validate_profile(p):
    if type(p) is not dict or p.get("confirmed") is not True:
        raise ValueError("servo profile is not confirmed")
    for field in ("servo_model", "evidence"):
        if type(p.get(field)) is not str or not p[field].strip() or len(p[field]) > 160:
            raise ValueError(field + ": required")
    number(p.get("supply_v"), 1, 8.4, "supply_v")
    number(p.get("logic_high_v"), 2.5, 5, "logic_high_v")
    for field in ("pulse_min_us", "pulse_center_us", "pulse_max_us"):
        number(p.get(field), 500, 2500, field, True)
    lo, mid, hi = p["pulse_min_us"], p["pulse_center_us"], p["pulse_max_us"]
    if not lo < mid < hi:
        raise ValueError("pulse_min < center < max is required")
    number(p.get("frame_hz"), 40, 400, "frame_hz", True)
    if hi + 200 >= 1000000 / p["frame_hz"]:
        raise ValueError("pulse leaves too little low time in frame")
    number(p.get("max_amplitude_us"), 1, 200, "max_amplitude_us")
    if p["max_amplitude_us"] > min(mid-lo, hi-mid):
        raise ValueError("amplitude exceeds qualified pulse window")
    number(p.get("max_flap_hz"), 0.1, 2, "max_flap_hz")
    number(p.get("max_pulse_slew_us_s"), 1, 2500, "max_pulse_slew_us_s")
    number(p.get("max_pulse_accel_us_s2"), 1, 40000, "max_pulse_accel_us_s2")
    return dict(p)


class LineBuffer:
    """Bounded ASCII line assembly. Caller must also bound bytes per loop."""
    def __init__(self, limit=256):
        self.limit = limit
        self.data = ""

    def feed(self, char):
        if char == "\r":
            return None
        if char == "\n":
            result, self.data = self.data, ""
            return result
        if len(char) != 1 or ord(char) < 32 or ord(char) > 126:
            self.data = ""
            raise ValueError("non-ASCII protocol byte")
        if len(self.data) >= self.limit:
            self.data = ""
            raise ValueError("protocol line too long")
        self.data += char
        return None


class Controller:
    def __init__(self, profile, diff, session_factory):
        self.diff = diff
        self.session_factory = session_factory
        self.profile = None
        self.profile_error = ""
        try:
            self.profile = validate_profile(profile)
        except (ValueError, TypeError) as exc:
            self.profile_error = str(exc)
        self.state = "FAULT"
        self.reason = self.profile_error or "startup: reset required"
        self.healthy_since = None
        self.session = None
        self.challenge = None
        self.challenge_number = 0
        self.armed_at = None
        self.last_proof = None
        self.last_issue = None
        self.started_at = None
        self.params = None

    def fault(self, reason):
        self.state = "FAULT"
        self.reason = reason
        self.session = None
        self.challenge = None
        self.params = None
        self.started_at = None

    def tick(self, now, estop_ok):
        if not estop_ok:
            self.healthy_since = None
            self.fault("estop open, wire break, or latched edge")
            return None
        if self.healthy_since is None:
            self.healthy_since = now
        if self.state not in ("ARMED", "RUNNING"):
            return None
        proof_time = self.armed_at if self.last_proof is None else self.last_proof
        if self.diff(now, proof_time) >= HEARTBEAT_MS:
            self.fault("host heartbeat timeout")
            return None
        if self.challenge is not None and self.diff(now, self.challenge[1]) >= CHALLENGE_MS:
            self.fault("challenge expired")
            return None
        if self.state != "RUNNING":
            return None
        elapsed = self.diff(now, self.started_at)
        duration = self.params["duration_ms"]
        if elapsed < 0 or elapsed >= duration or elapsed >= MAX_RUN_MS:
            self.fault("run completed; fresh reset/arm required")
            return None
        envelope_time = min(elapsed, duration-elapsed, RAMP_MS) / RAMP_MS
        envelope = 0.5 * (1-math.cos(math.pi*envelope_time))
        phase = 2*math.pi*self.params["flap_hz"]*elapsed/1000
        pulse = self.profile["pulse_center_us"] + self.params["amplitude_us"]*envelope*math.sin(phase)
        return int(round(pulse))

    def next_challenge(self, now):
        if self.state not in ("ARMED", "RUNNING") or self.challenge is not None:
            return None
        if self.last_issue is not None and self.diff(now, self.last_issue) < CHALLENGE_INTERVAL_MS:
            return None
        self.challenge_number += 1
        # On the board this factory uses os.urandom(8), independently per challenge.
        # The sequence number is diagnostic only; predictable counters are not proof.
        self.challenge = (self.session_factory(), now)
        self.last_issue = now
        return {"type":"challenge", "session":self.session, "nonce":self.challenge[0],
                "sequence":self.challenge_number}

    def status(self):
        p = self.profile
        return {"protocol":PROTOCOL, "state":self.state, "reason":self.reason,
                "profile_valid":p is not None, "model":p["servo_model"] if p else "UNCONFIRMED",
                "frame_hz":p["frame_hz"] if p else None,
                "center_us":p["pulse_center_us"] if p else None,
                "params":self.params, "session":self.session,
                "power_removed":False}

    def command(self, msg, now, estop_ok, interlock_latched=False):
        self.tick(now, estop_ok)
        if interlock_latched:
            self.fault("estop latch: reset required")
        request_id = msg.get("id") if type(msg) is dict else None
        op = msg.get("op") if type(msg) is dict else None
        try:
            if type(msg) is not dict or type(op) is not str:
                raise ValueError("command object/op required")
            if request_id is not None:
                number(request_id,0,2147483647,"id",True)
            if interlock_latched and op not in ("status","stop"):
                raise ValueError("hardware latch not released; contact must be stable before reset")
            if op == "status":
                pass
            elif op == "stop":
                self.fault("operator stop")
            elif op == "reset":
                if self.state in ("ARMED", "RUNNING"):
                    raise ValueError("stop before reset")
                if self.profile is None:
                    raise ValueError(self.profile_error)
                if not estop_ok or self.healthy_since is None or self.diff(now,self.healthy_since)<ESTOP_STABLE_MS:
                    raise ValueError("estop must remain closed for 200 ms")
                self.fault("reset")
                self.state, self.reason = "IDLE", ""
            elif op == "configure":
                if self.state != "IDLE":
                    raise ValueError("configure requires IDLE")
                a = number(msg.get("amplitude_us"),0,self.profile["max_amplitude_us"],"amplitude_us")
                f = number(msg.get("flap_hz"),0,self.profile["max_flap_hz"],"flap_hz")
                d = number(msg.get("duration_ms"),3000,MAX_RUN_MS,"duration_ms",True)
                if (a == 0) != (f == 0):
                    raise ValueError("center test requires both amplitude and flap_hz zero")
                if f > self.profile["frame_hz"]/20:
                    raise ValueError("at least 20 command frames per flap cycle required")
                w, dr, ddr = 2*math.pi*f, math.pi/(2*RAMP_MS/1000), math.pi**2/(2*(RAMP_MS/1000)**2)
                if a*(w+dr)>self.profile["max_pulse_slew_us_s"]:
                    raise ValueError("trajectory slew exceeds profile")
                if a*(w*w+2*w*dr+ddr)>self.profile["max_pulse_accel_us_s2"]:
                    raise ValueError("trajectory acceleration exceeds profile")
                self.params={"amplitude_us":a,"flap_hz":f,"duration_ms":d}
            elif op == "arm":
                if self.state != "IDLE" or self.params is None:
                    raise ValueError("reset and configure before arm")
                if not estop_ok:
                    raise ValueError("estop not healthy")
                self.session = self.session_factory()
                self.state, self.reason = "ARMED", ""
                self.armed_at = now
                self.last_proof = self.last_issue = self.challenge = None
            elif op == "pong":
                if self.state not in ("ARMED","RUNNING") or msg.get("session") != self.session:
                    raise ValueError("stale session")
                if self.challenge is None or type(msg.get("nonce")) is not str or msg["nonce"] != self.challenge[0]:
                    raise ValueError("stale or duplicate challenge")
                if self.diff(now,self.challenge[1]) >= CHALLENGE_MS:
                    raise ValueError("late challenge")
                self.challenge = None
                self.last_proof = now
            elif op == "run":
                if self.state != "ARMED" or msg.get("session") != self.session:
                    raise ValueError("run requires fresh armed session")
                if self.last_proof is None or self.diff(now,self.last_proof) >= 150:
                    raise ValueError("fresh host challenge response required")
                self.state = "RUNNING"
                self.started_at = now
            else:
                raise ValueError("unknown operation")
            return {"type":"ack","id":request_id,"op":op,"ok":True,"status":self.status()}
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            self.fault("command rejected: " + str(exc))
            return {"type":"ack","id":request_id,"op":op,"ok":False,"error":str(exc),"status":self.status()}
