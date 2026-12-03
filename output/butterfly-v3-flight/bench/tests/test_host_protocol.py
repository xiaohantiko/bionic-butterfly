"""Host/device protocol emulation. Fake serial and clock; no physical USB tests."""
import contextlib
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"firmware"))
sys.path.insert(0,str(ROOT/"host"))
import bench_cli
from bench_core import Controller


class Clock:
    def __init__(self):self.now=0
    def monotonic(self):return self.now
    def sleep(self,seconds):self.now+=seconds


class FakeSerial:
    """Only the portable core is simulated, not main.py GPIO or USB runtime."""
    def __init__(self, clock, profile):
        self.clock=clock
        self.commands=[]
        self.output=bytearray()
        self.closed=False
        self.n=0
        def token():
            self.n+=1
            return "emulated-token-%d"%self.n
        self.ctrl=Controller(profile,lambda a,b:a-b,token)
        self.ctrl.tick(0,True)

    def emit(self,msg):self.output.extend((json.dumps(msg)+"\n").encode())

    def write(self,data):
        msg=json.loads(data)
        self.commands.append(msg)
        self.emit(self.ctrl.command(msg,int(self.clock.now*1000),True))
        return len(data)

    def read(self,size):
        now=int(self.clock.now*1000)
        self.ctrl.tick(now,True)
        q=self.ctrl.next_challenge(now)
        if q:self.emit(q)
        result=bytes(self.output[:min(size,17)]) # fragmented USB delivery
        del self.output[:len(result)]
        return result

    def close(self):self.closed=True


class HostProtocolTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.serial=FakeSerial(self.clock,bench_cli.synthetic_profile())
        self.calls=[]
        def constructor(*args,**kwargs):
            self.calls.append((args,kwargs))
            return self.serial
        self.patches=[patch.object(bench_cli,"time",self.clock),
                      patch.dict(sys.modules,{"serial":SimpleNamespace(Serial=constructor)})]
        for p in self.patches:p.start()
        self.addCleanup(lambda:[p.stop() for p in reversed(self.patches)])

    def args(self,command="run",**changes):
        args=dict(command=command,port="FAKE-NOT-A-DEVICE",log=None,
                  enable_output=True,amplitude_us=20,flap_hz=.5,duration_ms=3000)
        args.update(changes)
        return SimpleNamespace(**args)

    def execute(self,args):
        with contextlib.redirect_stdout(io.StringIO()):bench_cli.physical(args)

    def test_complete_emulated_run_and_close(self):
        self.execute(self.args())
        ops=[m["op"] for m in self.serial.commands]
        self.assertEqual(ops[:4],["status","reset","configure","arm"])
        self.assertIn("pong",ops)
        self.assertIn("run",ops)
        self.assertEqual(ops[-1],"stop")
        self.assertTrue(self.serial.closed)
        self.assertEqual(self.serial.ctrl.state,"FAULT")
        self.assertLess(self.clock.now,4)

    def test_enable_flag_before_connect(self):
        with self.assertRaises(RuntimeError):self.execute(self.args(enable_output=False))
        self.assertEqual(self.calls,[])

    def test_unconfirmed_profile_rejected(self):
        self.serial.ctrl=Controller(None,lambda a,b:a-b,lambda:"x")
        with self.assertRaisesRegex(RuntimeError,"unconfirmed"):
            self.execute(self.args())
        self.assertNotIn("arm",[m["op"] for m in self.serial.commands])
        self.assertTrue(self.serial.closed)

    def test_status_does_not_send_stop_or_heartbeat(self):
        self.execute(self.args("status"))
        self.assertEqual([m["op"] for m in self.serial.commands],["status"])
        self.assertTrue(self.serial.closed)

    def test_stop_is_first_command_despite_bad_received_data(self):
        self.serial.output.extend(b'broken data\n')
        with self.assertRaisesRegex(RuntimeError,"unexpected serial"):
            self.execute(self.args("stop"))
        self.assertEqual(self.serial.commands[0]["op"],"stop")
        self.assertNotIn("status",[m["op"] for m in self.serial.commands])

    def test_configuration_rejection_sends_stop(self):
        with self.assertRaises(RuntimeError):self.execute(self.args(amplitude_us=float("nan")))
        self.assertEqual(self.serial.commands[-1]["op"],"stop")
        self.assertTrue(self.serial.closed)

    def test_keyboard_interrupt_sends_stop(self):
        original=self.serial.read
        def interrupted(size):
            if any(m["op"]=="run" for m in self.serial.commands):raise KeyboardInterrupt
            return original(size)
        self.serial.read=interrupted
        with self.assertRaises(KeyboardInterrupt):self.execute(self.args())
        self.assertEqual(self.serial.commands[-1]["op"],"stop")
        self.assertTrue(self.serial.closed)

    def test_wrong_protocol_stops(self):
        self.serial.output.extend(b'{"type":"hello","status":{"protocol":"wrong"}}\n')
        with self.assertRaisesRegex(RuntimeError,"incompatible"):
            self.execute(self.args())
        self.assertEqual(self.serial.commands[-1]["op"],"stop")

    def test_missing_ack_times_out_and_stops(self):
        self.serial.read=lambda size:b""
        with self.assertRaisesRegex(RuntimeError,"timeout"):
            self.execute(self.args())
        self.assertEqual(self.serial.commands[-1]["op"],"stop")


if __name__=="__main__":unittest.main()
