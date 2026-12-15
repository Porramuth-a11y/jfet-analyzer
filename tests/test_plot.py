import base64
import tempfile
import unittest
import warnings
from pathlib import Path

from src.params import CircuitInputs
from src.jfet_model import transfer_curve
from src.self_bias import solve_qpoint, rs_sweep, find_rs_boundary
from src.plot import (
    build_circuit_figure,
    build_standalone_transfer_figure,
    build_transfer_figure,
    build_sweep_figure,
    png_data_uri,
    save_figures,
)

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
PNG_MAGIC = b"\x89PNG"


class TestPlot(unittest.TestCase):
    def test_data_uri_is_real_png(self):
        i = CircuitInputs(**BASE)
        r = solve_qpoint(i)
        uri = png_data_uri(build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)))
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertTrue(base64.b64decode(uri.split(",", 1)[1]).startswith(PNG_MAGIC))

    def test_standalone_transfer_figure_is_real_png(self):
        uri = png_data_uri(
            build_standalone_transfer_figure(
                8e-3, -4.0, -2.0, 2e-3, transfer_curve(8e-3, -4.0)
            )
        )
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertTrue(base64.b64decode(uri.split(",", 1)[1]).startswith(PNG_MAGIC))

    def test_all_three_figures_build(self):
        i = CircuitInputs(**BASE)
        r = solve_qpoint(i)
        figs = (
            build_circuit_figure(i, r),
            build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)),
            build_sweep_figure(i, rs_sweep(i), find_rs_boundary(i)),
        )
        for fig in figs:
            self.assertTrue(png_data_uri(fig).startswith("data:image/png;base64,"))

    def test_save_figures_writes_files(self):
        i = CircuitInputs(**BASE)
        r = solve_qpoint(i)
        figs = {
            "circuit": build_circuit_figure(i, r),
            "transfer_curve": build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)),
            "sweep": build_sweep_figure(i, rs_sweep(i), find_rs_boundary(i)),
        }
        with tempfile.TemporaryDirectory() as d:
            paths = save_figures(figs, Path(d))
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(p.exists() and p.stat().st_size > 5000 for p in paths))

    def test_rs_zero_still_plots(self):
        i = CircuitInputs(**{**BASE, "rs": 0.0})
        r = solve_qpoint(i)
        self.assertTrue(
            png_data_uri(build_sweep_figure(i, rs_sweep(i), None)).startswith("data:image")
        )

    def test_no_missing_glyph_warnings(self):
        """ภาพต้องมี glyph ภาษาไทยครบ — ไม่มี warning 'missing from font'"""
        i = CircuitInputs(**BASE)
        r = solve_qpoint(i)
        figs = (
            build_circuit_figure(i, r),
            build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)),
            build_sweep_figure(i, rs_sweep(i), find_rs_boundary(i)),
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for fig in figs:
                png_data_uri(fig)
        missing = [str(w.message) for w in caught if "missing from font" in str(w.message)]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
