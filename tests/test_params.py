import unittest

from src.params import CircuitInputs, TransferInputs, ValidationError, validate, from_form, transfer_from_form

GOOD = CircuitInputs(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
FORM = {
    "vdd": "16", "rd": "2", "rs": "12", "rg": "1", "idss": "10", "vp": "-8",
    "rd_unit": "kΩ", "rs_unit": "kΩ", "rg_unit": "MΩ", "idss_unit": "mA",
}


class TestValidate(unittest.TestCase):
    def test_good(self):
        self.assertEqual(validate(GOOD), [])

    def test_vp_must_be_negative(self):
        for vp in (0.0, 8.0):
            with self.assertRaises(ValidationError) as cm:
                validate(CircuitInputs(**{**GOOD.__dict__, "vp": vp}))
            self.assertTrue(any("VP" in m for m in cm.exception.messages))

    def test_range_rules(self):
        cases = {"vdd": 0.0, "rd": -1.0, "rs": -1.0, "rg": 0.0, "idss": 0.0}
        for field, bad in cases.items():
            with self.assertRaises(ValidationError):
                validate(CircuitInputs(**{**GOOD.__dict__, field: bad}))

    def test_w04_small_resistor(self):
        self.assertIn("W04", validate(CircuitInputs(**{**GOOD.__dict__, "rd": 2.0})))


class TestFromForm(unittest.TestCase):
    def test_builds_si_values(self):
        inp, warnings = from_form(FORM)
        self.assertEqual(inp, GOOD)
        self.assertEqual(warnings, [])

    def test_unit_equivalence(self):
        a, _ = from_form(FORM)
        b, _ = from_form({**FORM, "rd": "2000", "rd_unit": "Ω"})
        self.assertEqual(a, b)

    def test_collects_all_errors(self):
        with self.assertRaises(ValidationError) as cm:
            from_form({**FORM, "vdd": "abc", "rd_unit": "k"})
        self.assertGreaterEqual(len(cm.exception.messages), 2)

    def test_transfer_from_form(self):
        t = transfer_from_form({"t_idss": "8", "t_idss_unit": "mA", "t_vp": "-4", "t_vgs": "-2"})
        self.assertEqual(t, TransferInputs(idss=8e-3, vp=-4.0, vgs=-2.0))
        with self.assertRaises(ValidationError):
            transfer_from_form({"t_idss": "8", "t_idss_unit": "mA", "t_vp": "-4", "t_vgs": "1"})
        with self.assertRaises(ValidationError):
            transfer_from_form({"t_idss": "8", "t_idss_unit": "mA", "t_vp": "4", "t_vgs": "-2"})
        with self.assertRaises(ValidationError):
            transfer_from_form({"t_idss": "8", "t_idss_unit": "mA", "t_vp": "-4", "t_vgs": "abc"})


if __name__ == "__main__":
    unittest.main()
