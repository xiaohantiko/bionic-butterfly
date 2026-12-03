"""Software tests only: no timing, power, actuator or flight qualification."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"firmware"))
sys.path.insert(0,str(ROOT/"host"))
from bench_core import Controller, LineBuffer, validate_profile, number
from bench_cli import synthetic_profile


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.serial=0
        def session():
            self.serial+=1
            return "test-session-%d"%self.serial
        self.c=Controller(synthetic_profile(),lambda a,b:a-b,session)
        self.c.tick(0,True)

    def cmd(self,op,t=250,healthy=True,**kw):
        return self.c.command(dict(op=op,**kw),t,healthy)

    def prepared(self,duration=3000,a=60,f=1,t=250):
        self.assertTrue(self.cmd("reset",t)["ok"])
        self.assertTrue(self.cmd("configure",t,amplitude_us=a,flap_hz=f,duration_ms=duration)["ok"])
        self.assertTrue(self.cmd("arm",t)["ok"])

    def proof(self,t):
        q=self.c.next_challenge(t)
        if q:
            self.assertTrue(self.cmd("pong",t,session=q["session"],nonce=q["nonce"])["ok"])
        return q

    def running(self,**kw):
        self.prepared(**kw)
        self.proof(250)
        self.assertTrue(self.cmd("run",session=self.c.session)["ok"])

    def test_shipped_profile_never_arms(self):
        profile=json.loads((ROOT/"firmware/servo_profile.json").read_text())
        for contact in (False,True):
            c=Controller(profile,lambda a,b:a-b,lambda:"x")
            c.tick(0,contact)
            self.assertFalse(c.command({"op":"reset"},500,contact)["ok"])
            self.assertIsNone(c.tick(501,contact))

    def test_startup_and_contact_stability(self):
        self.assertEqual(self.c.state,"FAULT")
        self.assertFalse(self.cmd("reset",199)["ok"])
        self.assertTrue(self.cmd("reset",200)["ok"])
        self.c.tick(201,False)
        self.assertFalse(self.cmd("reset",400)["ok"])
        self.assertTrue(self.cmd("reset",600)["ok"])

    def test_arm_produces_no_pulse(self):
        self.prepared()
        self.assertIsNone(self.c.tick(251,True))
        self.assertEqual(self.c.state,"ARMED")

    def test_latched_status_preserves_physical_stability(self):
        self.c.command(dict(op="status"),100,True,True)
        self.assertEqual(self.c.healthy_since,0)
        self.assertFalse(self.c.command(dict(op="reset"),210,True,True)["ok"])
        self.assertTrue(self.c.command(dict(op="reset"),211,True,False)["ok"])

    def test_latched_contact_blocks_configure_arm_and_run(self):
        self.running()
        for op in ("configure","arm","run"):
            self.assertFalse(self.c.command(dict(op=op),251,True,True)["ok"])
            self.assertIsNone(self.c.tick(252,True))

    def test_run_requires_arm_and_proof(self):
        self.assertFalse(self.cmd("run",session="unknown")["ok"])
        self.prepared()
        self.assertFalse(self.cmd("run",session=self.c.session)["ok"])

    def test_estop_latches_until_reset_and_reconfigure(self):
        self.running()
        self.assertIsNone(self.c.tick(300,False))
        self.assertIsNone(self.c.tick(301,True))
        self.assertFalse(self.cmd("run",302,session="test-session-1")["ok"])
        self.assertTrue(self.cmd("reset",502)["ok"])
        self.assertFalse(self.cmd("arm",502)["ok"])

    def test_heartbeat_boundary(self):
        self.running()
        self.assertIsNotNone(self.c.tick(549,True))
        self.assertIsNone(self.c.tick(550,True))
        self.assertIn("heartbeat",self.c.reason)

    def test_challenge_expiration(self):
        self.running()
        self.c.next_challenge(330)
        self.assertIsNotNone(self.c.tick(529,True))
        self.assertIsNone(self.c.tick(530,True))
        self.assertIn("challenge",self.c.reason)

    def test_duplicate_challenge_rejected(self):
        self.prepared()
        q=self.proof(250)
        self.assertFalse(self.cmd("pong",251,session=q["session"],nonce=q["nonce"])["ok"])

    def test_old_session_and_bool_nonce_rejected(self):
        self.prepared()
        q=self.c.next_challenge(250)
        self.assertFalse(self.cmd("pong",session="old",nonce=q["nonce"])["ok"])
        self.prepared()
        self.c.next_challenge(250)
        self.assertFalse(self.cmd("pong",session=self.c.session,nonce=True)["ok"])

    def test_status_does_not_keep_alive(self):
        self.running()
        for t in (300,350,400,450,500,550):
            self.cmd("status",t)
        self.assertEqual(self.c.state,"FAULT")

    def test_finite_and_bool_limits(self):
        for value in (True,False,float("nan"),float("inf"),-float("inf"),"1",None):
            with self.subTest(value=value),self.assertRaises(ValueError):
                number(value,0,10,"value")

    def test_profile_limits(self):
        for field,value in (("confirmed",False),("frame_hz",401),("frame_hz",50.0),
                ("pulse_center_us",2100),("max_amplitude_us",201),
                ("max_flap_hz",2.1),("logic_high_v",5.1),("evidence","")):
            p=synthetic_profile();p[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_profile(p)
        p=synthetic_profile();p.update(frame_hz=400,pulse_max_us=2400)
        with self.assertRaises(ValueError):validate_profile(p)

    def test_duration_range_cannot_be_extended(self):
        self.running()
        self.assertFalse(self.cmd("run",251,session=self.c.session)["ok"])
        self.assertIsNone(self.c.tick(252,True))
        for d in (2999,10001,3000.0,True):
            self.cmd("reset",300)
            self.assertFalse(self.cmd("configure",300,amplitude_us=20,flap_hz=.5,duration_ms=d)["ok"])

    def test_ten_second_cap_with_healthy_heartbeats(self):
        self.running(duration=10000)
        for t in range(250,10250,10):
            self.assertIsNotNone(self.c.tick(t,True))
            self.proof(t)
        self.assertIsNone(self.c.tick(10250,True))
        self.assertIn("completed",self.c.reason)

    def test_center_test(self):
        self.running(a=0,f=0)
        for t in range(250,600,10):
            self.proof(t)
            self.assertEqual(self.c.tick(t,True),1500)

    def test_trajectory_range_and_smooth_envelope(self):
        self.running()
        values=[]
        for t in range(250,3250,5):
            values.append(self.c.tick(t,True))
            self.proof(t)
        self.assertEqual(values[0],1500)
        self.assertLessEqual(max(values),1560)
        self.assertGreaterEqual(min(values),1440)
        self.assertLessEqual(abs(values[-1]-1500),1)
        self.assertLessEqual(max(abs(b-a) for a,b in zip(values,values[1:])),3)

    def test_slew_and_acceleration_rejected(self):
        for field in ("max_pulse_slew_us_s","max_pulse_accel_us_s2"):
            p=synthetic_profile();p[field]=1
            c=Controller(p,lambda a,b:a-b,lambda:"x");c.tick(0,True)
            c.command(dict(op="reset"),250,True)
            r=c.command(dict(op="configure",amplitude_us=60,flap_hz=1,duration_ms=3000),250,True)
            self.assertFalse(r["ok"])

    def test_stop_reset_does_not_resume(self):
        self.running()
        self.assertTrue(self.cmd("stop",300)["ok"])
        self.assertTrue(self.cmd("reset",301)["ok"])
        self.assertIsNone(self.c.tick(302,True))
        self.assertIsNone(self.c.params)

    def test_configure_while_running_faults(self):
        self.running()
        self.assertFalse(self.cmd("configure",251,amplitude_us=20,flap_hz=.5,duration_ms=3000)["ok"])

    def test_ticks_wrap(self):
        modulo=65536
        self.c.diff=lambda a,b:((a-b+modulo//2)%modulo)-modulo//2
        self.c.healthy_since=65000
        self.prepared(t=65300)
        self.proof(65300)
        self.assertTrue(self.cmd("run",65300,session=self.c.session)["ok"])
        for raw in range(65300,68300,10):
            t=raw%modulo
            self.assertIsNotNone(self.c.tick(t,True))
            self.proof(t)
        self.assertIsNone(self.c.tick(68300%modulo,True))

    def test_fragmented_lines_and_limits(self):
        b=LineBuffer(8)
        for char in ' {"x":1}':self.assertIsNone(b.feed(char))
        self.assertEqual(b.feed("\n"),' {"x":1}')
        self.assertIsNone(b.feed("\r"))
        for char in "12345678":b.feed(char)
        with self.assertRaises(ValueError):b.feed("9")
        self.assertEqual(b.data,"")
        for char in ("\x00","\x03","中",""):
            with self.assertRaises(ValueError):b.feed(char)

    def test_malformed_command_faults(self):
        for msg in (None,[],"run",{},dict(op="invented")):
            self.assertFalse(self.c.command(msg,250,True)["ok"])
            self.assertIsNone(self.c.tick(251,True))


if __name__=="__main__":
    unittest.main()
