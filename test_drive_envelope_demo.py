import unittest
from drive_envelope_demo import simulate


class EnvelopeTests(unittest.TestCase):
    def test_ideal_gearing_preserves_instantaneous_power(self):
        for row in simulate("gear",2.1,31.,2.2,.0001,0.):
            self.assertAlmostEqual(row["hinge_demand_Nm"]*row["hinge_speed_rad_s"],
                                   row["shaft_demand_Nm"]*row["shaft_speed_rad_s"])

    def test_resonant_spring_cancels_only_inertia(self):
        for coefficient in (0.,.0003):
            for row in simulate("spring",3.2,30.,1.5,coefficient,1.):
                speed=row["hinge_speed_rad_s"]
                self.assertAlmostEqual(row["hinge_demand_Nm"],coefficient*speed*abs(speed))

    def test_unloaded_overspeed_is_rejected(self):
        rows=simulate("overspeed",8.,35.,1.,0.,1.)
        self.assertTrue(any(not row["passes"] and abs(row["shaft_demand_Nm"])<1e-10 for row in rows))
