import unittest

from src.jfet_model import transfer_current, transfer_curve


class TestTransfer(unittest.TestCase):
    def test_vgs_zero_gives_idss(self):
        self.assertAlmostEqual(transfer_current(1e-2, -8.0, 0.0), 1e-2, places=15)

    def test_at_pinch_off(self):
        self.assertEqual(transfer_current(1e-2, -8.0, -8.0), 0.0)

    def test_below_pinch_off_is_cutoff(self):
        self.assertEqual(transfer_current(1e-2, -8.0, -9.0), 0.0)

    def test_midpoint(self):
        self.assertAlmostEqual(transfer_current(1e-2, -8.0, -4.0), 2.5e-3, places=15)

    def test_positive_vgs_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(1e-2, -8.0, 0.5)

    def test_positive_vp_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(1e-2, 8.0, -1.0)

    def test_curve(self):
        pts = transfer_curve(1e-2, -8.0)
        self.assertEqual(len(pts), 201)
        self.assertAlmostEqual(pts[0][0], -8.0)
        self.assertAlmostEqual(pts[-1][0], 0.0)
        self.assertAlmostEqual(pts[-1][1], 1e-2, places=15)


if __name__ == "__main__":
    unittest.main()
