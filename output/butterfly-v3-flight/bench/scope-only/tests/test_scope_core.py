"""Offline protocol/interlock tests. No machine or serial module is imported."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "firmware"))
from scope_core import (Controller, LineBuffer, PROTOCOL, PULSE_US,
                        DURATION_MS, CHALLENGE_MS, HEARTBEAT_MS, COMPLETE_REASON)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        tokens = itertools.count(1)
        self.ctrl = Controller(lambda a, b: a-b, lambda: "%016x" % next(tokens))
        self.ctrl.tick(0, True)

    def command(self, op, now=250, **fields):
        return self.ctrl.command(dict(op=op, **fields), now, True)

    def arm(self, now=250):
        self.assertTrue(self.command("reset", now)["ok"])
        self.assertTrue(self.command("arm", now, scope_only=True,
                                     actuator_disconnected=True)["ok"])
        return self.ctrl.session

    def proof(self, now):
        challenge = self.ctrl.next_challenge(now)
        if challenge is not None:
            self.assertTrue(self.command("pong", now, session=challenge["session"],
                                         nonce=challenge["nonce"])["ok"])
        return challenge

    def running(self, now=250):
        session = self.arm(now)
        self.proof(now)
        self.assertTrue(self.command("run", now, session=session)["ok"])
        return session

    def test_stable_contact_required_at_exact_boundary(self):
        self.assertFalse(self.command("reset", 199)["ok"])
        self.assertTrue(self.command("reset", 200)["ok"])
        self.assertEqual(self.ctrl.state, "IDLE")

    def test_low_contact_restarts_stability_period(self):
        self.ctrl.tick(180, False)
        self.ctrl.tick(200, True)
        self.assertFalse(self.command("reset", 399)["ok"])
        self.assertTrue(self.command("reset", 400)["ok"])

    def test_hardware_latch_cannot_be_released_by_core_reset(self):
        ack = self.ctrl.command({"op": "reset"}, 500, True, True)
        self.assertFalse(ack["ok"])
        self.assertEqual(self.ctrl.state, "FAULT")
        self.assertTrue(self.ctrl.status()["interlock_latched"])

    def test_arm_requires_both_exact_true_declarations(self):
        for fields in ({}, {"scope_only": True},
                       {"scope_only": True, "actuator_disconnected": 1},
                       {"scope_only": "true", "actuator_disconnected": True},
                       {"scope_only": False, "actuator_disconnected": True}):
            with self.subTest(fields=fields):
                self.command("reset")
                self.assertFalse(self.command("arm", **fields)["ok"])
                self.assertIsNone(self.ctrl.tick(251, True))

    def test_arm_alone_never_requests_a_pulse(self):
        self.arm()
        self.assertIsNone(self.ctrl.tick(251, True))
        self.assertFalse(self.ctrl.status()["output_requested"])

    def test_run_requires_proof_and_correct_session(self):
        session = self.arm()
        self.assertFalse(self.command("run", session=session)["ok"])
        self.assertEqual(self.ctrl.state, "FAULT")
        self.arm()
        self.proof(250)
        self.assertFalse(self.command("run", session="000000000000ffff")["ok"])

    def test_run_proof_is_strictly_younger_than_150_ms(self):
        session = self.arm()
        self.proof(250)
        self.assertFalse(self.command("run", 400, session=session)["ok"])

    def test_constant_output_ends_at_3000_ms_and_cannot_resume(self):
        old_session = self.running()
        for now in range(250, 3250):
            self.assertEqual(self.ctrl.tick(now, True), PULSE_US)
            self.proof(now)
        self.assertIsNone(self.ctrl.tick(3250, True))
        self.assertIn("completed", self.ctrl.reason)
        self.assertEqual(self.ctrl.state, "FAULT")
        self.assertIsNone(self.ctrl.session)
        self.assertIsNone(self.ctrl.tick(4000, True))
        self.assertFalse(self.command("run", 4000, session=old_session)["ok"])

    def test_repeated_run_faults_instead_of_extending(self):
        session = self.running()
        self.assertFalse(self.command("run", 260, session=session)["ok"])
        self.assertIsNone(self.ctrl.tick(261, True))

    def pending_final_challenge(self):
        self.running(250)
        for issued_at in range(330, 3211, 80):
            self.ctrl.tick(issued_at, True)
            challenge = self.ctrl.next_challenge(issued_at)
            if issued_at < 3210:
                self.assertTrue(self.command("pong", issued_at+40,
                    session=challenge["session"], nonce=challenge["nonce"])["ok"])
        return challenge

    def test_40ms_inflight_pong_at_run_deadline_preserves_completion(self):
        challenge = self.pending_final_challenge()
        ack = self.command("pong", 3250, session=challenge["session"],
                           nonce=challenge["nonce"])
        self.assertTrue(ack["ok"])
        self.assertEqual(self.ctrl.reason, COMPLETE_REASON)
        self.assertEqual(self.ctrl.state, "FAULT")
        self.assertIsNone(self.ctrl.session)
        self.assertIsNone(self.ctrl.last_proof)
        self.assertIsNone(self.ctrl.completed_challenge)
        self.assertFalse(ack["status"]["output_requested"])
        self.assertIsNone(self.ctrl.tick(3251, True))

    def test_inflight_pong_after_apply_completed_is_acknowledged_once(self):
        challenge = self.pending_final_challenge()
        self.assertIsNone(self.ctrl.tick(3250, True))
        self.assertTrue(self.command("pong", 3251, session=challenge["session"],
                                     nonce=challenge["nonce"])["ok"])
        self.assertEqual(self.ctrl.reason, COMPLETE_REASON)
        self.assertFalse(self.command("pong", 3252, session=challenge["session"],
                                      nonce=challenge["nonce"])["ok"])
        self.assertIsNone(self.ctrl.tick(3253, True))

    def test_invalid_or_expired_completion_pong_is_rejected(self):
        for mode in ("wrong_nonce", "wrong_session", "expired", "extra_field"):
            with self.subTest(mode=mode):
                self.setUp()
                challenge = self.pending_final_challenge()
                self.ctrl.tick(3250, True)
                fields = dict(session=challenge["session"], nonce=challenge["nonce"])
                if mode == "wrong_nonce":
                    fields["nonce"] = "f"*16
                if mode == "wrong_session":
                    fields["session"] = "f"*16
                if mode == "extra_field":
                    fields["duration_ms"] = 6000
                now = 3410 if mode == "expired" else 3251
                self.assertFalse(self.command("pong", now, **fields)["ok"])
                self.assertIsNone(self.ctrl.completed_challenge)
                self.assertIsNone(self.ctrl.tick(now+1, True))

    def test_stop_reset_or_estop_cancels_completion_receipt(self):
        for op in ("stop", "reset", "estop"):
            with self.subTest(op=op):
                self.setUp()
                challenge = self.pending_final_challenge()
                self.ctrl.tick(3250, True)
                if op == "estop":
                    self.ctrl.tick(3251, False, True)
                else:
                    self.command(op, 3251)
                self.assertIsNone(self.ctrl.completed_challenge)
                self.assertFalse(self.command("pong", 3252, session=challenge["session"],
                                              nonce=challenge["nonce"])["ok"])
                self.assertIsNone(self.ctrl.tick(3253, True))

    def test_no_configuration_or_duration_override(self):
        for op, fields in (("configure", {}), ("run", {"duration_ms": 6000}),
                           ("arm", {"frame_hz": 100}),
                           ("status", {"pulse_us": 2000})):
            with self.subTest(op=op):
                self.running()
                self.assertFalse(self.command(op, **fields)["ok"])
                self.assertIsNone(self.ctrl.tick(251, True))

    def test_old_session_cannot_control_new_arm(self):
        stale = self.running()
        self.command("stop", 260)
        fresh = self.arm(300)
        self.assertNotEqual(stale, fresh)
        self.proof(300)
        self.assertFalse(self.command("run", 300, session=stale)["ok"])

    def test_pong_replay_and_wrong_nonce_revoke_permission(self):
        self.running()
        challenge = self.proof(330)
        self.assertFalse(self.command("pong", 331, session=challenge["session"],
                                      nonce=challenge["nonce"])["ok"])
        self.running(400)
        challenge = self.ctrl.next_challenge(480)
        self.assertFalse(self.command("pong", 480, session=challenge["session"],
                                      nonce="f"*16)["ok"])

    def test_challenge_expires_at_200_ms(self):
        session = self.arm()
        challenge = self.ctrl.next_challenge(250)
        self.assertFalse(self.command("pong", 250+CHALLENGE_MS,
                                      session=session, nonce=challenge["nonce"])["ok"])
        self.assertIsNone(self.ctrl.tick(451, True))

    def test_no_heartbeat_at_300_ms_faults_even_without_challenges(self):
        self.running()
        self.assertEqual(self.ctrl.tick(250+HEARTBEAT_MS-1, True), PULSE_US)
        self.assertIsNone(self.ctrl.tick(250+HEARTBEAT_MS, True))
        self.assertIn("heartbeat", self.ctrl.reason)

    def test_status_traffic_does_not_refresh_proof(self):
        self.running()
        for now in range(251, 550):
            self.command("status", now)
        self.assertIsNone(self.ctrl.tick(550, True))

    def test_falling_edge_latch_survives_contact_reclosure(self):
        self.running()
        self.assertIsNone(self.ctrl.tick(260, True, True))
        self.assertIsNone(self.ctrl.tick(700, True, True))
        self.assertEqual(self.ctrl.state, "FAULT")
        self.assertFalse(self.ctrl.status()["actuator_disconnected_declared"])

    def test_stop_reset_and_invalid_input_all_revoke_active_output(self):
        for msg in ({"op": "stop"}, {"op": "reset"}, [], None,
                    {"op": "status", "id": True},
                    {"op": "status", "id": -1},
                    {"op": "status", "protocol": "butterfly-bench-v1"}):
            with self.subTest(msg=msg):
                self.running()
                self.ctrl.command(msg, 260, True)
                self.assertIsNone(self.ctrl.tick(261, True))

    def test_nonce_source_is_64_bit_and_fails_closed_on_repetition(self):
        self.arm()
        self.ctrl.session_factory = lambda: self.ctrl.session
        self.assertIsNone(self.ctrl.next_challenge(250))
        self.assertEqual(self.ctrl.state, "FAULT")
        self.assertIn("token", self.ctrl.reason)
        self.ctrl.session_factory = lambda: "predictable-counter"
        self.command("reset")
        self.assertFalse(self.command("arm", scope_only=True,
                                      actuator_disconnected=True)["ok"])

    def test_status_explicitly_is_not_connection_or_power_detection(self):
        self.running()
        status = self.ctrl.status()
        self.assertEqual(status["protocol"], PROTOCOL)
        self.assertEqual(status["duration_ms"], DURATION_MS)
        self.assertTrue(status["actuator_disconnected_declared"])
        self.assertFalse(status["load_detection"])
        self.assertFalse(status["power_removed"])

    def test_ticks_wrap_does_not_extend_run(self):
        period = 1 << 16
        self.ctrl.diff = lambda a, b: ((a-b+period//2) % period)-period//2
        start = period-100
        self.ctrl.healthy_since = start-250
        self.running(start)
        for elapsed in range(DURATION_MS):
            now = (start+elapsed) % period
            self.assertEqual(self.ctrl.tick(now, True), PULSE_US)
            self.proof(now)
        self.assertIsNone(self.ctrl.tick((start+DURATION_MS) % period, True))


class LineBufferTests(unittest.TestCase):
    def test_crlf_and_exact_limit(self):
        buf = LineBuffer(4)
        for char in "abcd\r":
            self.assertIsNone(buf.feed(char))
        self.assertEqual(buf.feed("\n"), "abcd")

    def test_overflow_discards_suffix_until_newline(self):
        buf = LineBuffer(4)
        for char in "abcd":
            buf.feed(char)
        with self.assertRaises(ValueError):
            buf.feed("e")
        for char in '{"op":"reset"}\n':
            self.assertIsNone(buf.feed(char))
        for char in "ok":
            buf.feed(char)
        self.assertEqual(buf.feed("\n"), "ok")

    def test_non_ascii_discards_partial_message(self):
        buf = LineBuffer()
        buf.feed("{")
        with self.assertRaises(ValueError):
            buf.feed("\x00")
        self.assertIsNone(buf.feed("}"))
        self.assertIsNone(buf.feed("\n"))
        self.assertEqual(buf.feed("\n"), "")


if __name__ == "__main__":
    unittest.main()
