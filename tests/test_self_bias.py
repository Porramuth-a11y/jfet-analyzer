import unittest

from src.params import CircuitInputs
from src.self_bias import (
    solve_qpoint,
    saturation_current_limit,
    rs_sweep,
    find_rs_boundary,
)

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)


def inp(**kw):
    return CircuitInputs(**{**BASE, **kw})


class TestQPoint(unittest.TestCase):
    def test_reference_case(self):
        r = solve_qpoint(inp())
        self.assertAlmostEqual(r.id_q, 5.1532778e-4, delta=1e-10)
        self.assertAlmostEqual(r.vgs_q, -6.1839334, delta=1e-6)
        self.assertAlmostEqual(r.vs, 6.1839334, delta=1e-6)
        self.assertAlmostEqual(r.vd, 14.9693444, delta=1e-6)
        self.assertEqual(r.vg, 0.0)
        self.assertAlmostEqual(r.vds, 8.7854110, delta=1e-6)
        self.assertAlmostEqual(r.vds_sat, 1.8160666, delta=1e-6)
        self.assertEqual(r.region, "Saturation")
        self.assertAlmostEqual(r.rejected_ids[0], 8.6244999e-4, delta=1e-10)
        self.assertEqual(r.warnings, ())

    def test_ohmic_warns(self):
        r = solve_qpoint(inp(rs=500.0))
        self.assertEqual(r.region, "Ohmic")
        self.assertIn("W01", r.warnings)

    def test_rs_zero_no_crash(self):
        r = solve_qpoint(inp(rs=0.0))
        self.assertAlmostEqual(r.id_q, 1e-2, places=12)
        self.assertEqual(r.vgs_q, 0.0)
        self.assertAlmostEqual(r.vds, -4.0, places=9)
        self.assertIn("W03", r.warnings)
        self.assertIn("W01", r.warnings)

    def test_vds_peak_rs_16k(self):
        self.assertAlmostEqual(solve_qpoint(inp(rs=16000.0)).vds, 8.8, places=9)

    def test_rd_zero_does_not_crash(self):
        self.assertEqual(saturation_current_limit(inp(rd=0.0)), float("inf"))
        r = solve_qpoint(inp(rd=0.0))
        self.assertEqual(r.vd, 16.0)

    def test_saturation_limit(self):
        self.assertAlmostEqual(saturation_current_limit(inp()), 4e-3, places=12)

    def test_cutoff_region(self):
        r = solve_qpoint(inp(idss=1e-12, rs=1e9))
        self.assertEqual(r.region, "Cutoff")
        self.assertIn("W02", r.warnings)


if __name__ == "__main__":
    unittest.main()
