import unittest

from src.params import CircuitInputs
from src.self_bias import solve_qpoint, rs_sweep, find_rs_boundary
from src.report import build_view, warning_text, REGION_TH

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)


def inp(**kw):
    return CircuitInputs(**{**BASE, **kw})


def view(**kw):
    i = inp(**kw)
    return build_view(i, solve_qpoint(i), rs_sweep(i), find_rs_boundary(i))


class TestReport(unittest.TestCase):
    def test_formatted_values(self):
        v = view()
        self.assertEqual(v.idq, "0.515328 mA")
        self.assertEqual(v.vgsq, "-6.183933 V")
        self.assertEqual(v.vds, "8.785411 V")
        self.assertEqual(v.vds_sat, "1.816067 V")
        self.assertEqual(v.vd, "14.969344 V")
        self.assertEqual(v.vg, "0.000000 V")
        self.assertEqual(v.vs, "6.183933 V")
        self.assertEqual(v.region_raw, "Saturation")
        self.assertEqual(v.region_th, REGION_TH["Saturation"])
        self.assertEqual(v.warnings, ())
        self.assertIn("735", v.boundary or "")

    def test_ohmic_warning_text(self):
        i = inp(rs=500.0)
        msg = warning_text("W01", i, solve_qpoint(i))
        self.assertIn("W01", msg)
        self.assertIn("อิ่มตัว", msg)

    def test_rs_zero_warning_text(self):
        i = inp(rs=0.0)
        msg = warning_text("W03", i, solve_qpoint(i))
        self.assertIn("RS = 0", msg)

    def test_no_boundary_summary(self):
        v = view(rd=1000.0, idss=5e-3)
        self.assertIsNone(v.boundary)
        self.assertIn("W05", " ".join(v.warnings))

    def test_consistency_is_zero(self):
        self.assertEqual(view().consistency, "0.000000 V")

    def test_input_echo_has_units(self):
        v = view()
        self.assertEqual(v.inputs["VDD"], "16.000000 V")
        self.assertEqual(v.inputs["RD"], "2.000 kΩ")
        self.assertEqual(v.inputs["RS"], "12.000 kΩ")
        self.assertEqual(v.inputs["IDSS"], "10.000000 mA")
        self.assertEqual(v.inputs["VP"], "-8.000000 V")
        self.assertIsNone(v.transfer_vgs)

    def test_transfer_vgs_summary(self):
        i = inp()
        v = build_view(
            i,
            solve_qpoint(i),
            rs_sweep(i),
            find_rs_boundary(i),
            vgs_test=-4.0,
            transfer_id=2.5e-3,
        )
        self.assertEqual(v.transfer_vgs, "-4.000000 V")
        self.assertEqual(v.transfer_id, "2.500000 mA")
        self.assertIn("Shockley", v.transfer_status or "")


if __name__ == "__main__":
    unittest.main()
