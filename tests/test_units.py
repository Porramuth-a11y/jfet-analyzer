import unittest
from src.units import to_si, format_voltage, format_current, format_resistance, UnitError


class TestToSi(unittest.TestCase):
    def test_voltage(self):
        self.assertEqual(to_si("16", "V", "voltage"), 16.0)
        self.assertEqual(to_si("-8", "V", "voltage"), -8.0)

    def test_current(self):
        self.assertAlmostEqual(to_si("10", "mA", "current"), 1e-2, places=15)
        self.assertAlmostEqual(to_si("0.01", "A", "current"), 1e-2, places=15)

    def test_resistance(self):
        self.assertEqual(to_si("2", "Ω", "resistance"), 2.0)
        self.assertEqual(to_si("2", "kΩ", "resistance"), 2000.0)
        self.assertEqual(to_si("1", "MΩ", "resistance"), 1e6)

    def test_unknown_unit_raises_e03(self):
        with self.assertRaises(UnitError) as cm:
            to_si("2", "k", "resistance")
        self.assertIn("E03", cm.exception.message)

    def test_typed_suffix_raises_e01_with_hint(self):
        with self.assertRaises(UnitError) as cm:
            to_si("2k", "Ω", "resistance")
        self.assertIn("E01", cm.exception.message)
        self.assertIn("dropdown", cm.exception.message)

    def test_blank_and_nan_rejected(self):
        for bad in ("", "  ", "abc", "nan", "inf"):
            with self.assertRaises(UnitError):
                to_si(bad, "V", "voltage")


class TestFormat(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_current(5.1532778e-4), "0.515328 mA")
        self.assertEqual(format_voltage(-6.1839334), "-6.183933 V")
        self.assertEqual(format_resistance(12000.0), "12.000 kΩ")
        self.assertEqual(format_resistance(500.0), "500.0 Ω")
        self.assertEqual(format_resistance(1e6), "1.000 MΩ")


if __name__ == "__main__":
    unittest.main()
