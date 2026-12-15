import base64
import unittest
from pathlib import Path

from app import create_app

FORM = {
    "vdd": "16", "rd": "2", "rs": "12", "rg": "1", "idss": "10", "vp": "-8",
    "rd_unit": "kΩ", "rs_unit": "kΩ", "rg_unit": "MΩ", "idss_unit": "mA",
}


class TestWeb(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.c = self.app.test_client()

    def test_index_ok(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("VDD", r.get_data(as_text=True))

    def test_calculate_ok(self):
        r = self.c.post("/calculate", data=FORM)
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        for token in ["0.515328 mA", "-6.183933 V", "8.785411 V", "อิ่มตัว", "735"]:
            self.assertIn(token, html)
        self.assertEqual(html.count("data:image/png;base64,"), 3)
        self.assertTrue(Path("outputs/circuit.png").exists())

    def test_png_in_page_decodes(self):
        html = self.c.post("/calculate", data=FORM).get_data(as_text=True)
        chunk = html.split("data:image/png;base64,", 1)[1].split('"', 1)[0]
        self.assertTrue(base64.b64decode(chunk).startswith(b"\x89PNG"))

    def test_bad_vp_is_400_with_sticky_form(self):
        r = self.c.post("/calculate", data={**FORM, "vp": "8"})
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 400)
        self.assertIn("VP", html)
        self.assertIn('value="16"', html)
        self.assertIn('value="12"', html)

    def test_unknown_unit_is_400(self):
        r = self.c.post("/calculate", data={**FORM, "rd_unit": "k"})
        self.assertEqual(r.status_code, 400)

    def test_typed_suffix_shows_hint(self):
        r = self.c.post("/calculate", data={**FORM, "rd": "2k"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("dropdown", r.get_data(as_text=True))

    def test_rs_zero_is_200_with_warning(self):
        r = self.c.post("/calculate", data={**FORM, "rs": "0"})
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("W03", html)
        self.assertIn("W01", html)

    def test_rd_zero_no_server_error(self):
        self.assertEqual(self.c.post("/calculate", data={**FORM, "rd": "0"}).status_code, 200)

    def test_no_js_no_cdn(self):
        for url, payload in (("/", None), ("/calculate", FORM)):
            html = (
                self.c.get(url)
                if payload is None
                else self.c.post(url, data=payload)
            ).get_data(as_text=True)
            self.assertNotIn("<script", html.lower())
            self.assertNotIn("http://", html)
            self.assertNotIn("https://", html)

    def test_unit_equivalence(self):
        a = self.c.post("/calculate", data=FORM).get_data(as_text=True)
        b = self.c.post(
            "/calculate", data={**FORM, "rd": "2000", "rd_unit": "Ω"}
        ).get_data(as_text=True)
        self.assertIn("0.515328 mA", b)
        self.assertEqual(a.count("0.515328 mA"), b.count("0.515328 mA"))

    def test_defaults_prefilled(self):
        html = self.c.get("/").get_data(as_text=True)
        for token in ['value="16"', 'value="12"', 'value="10"', 'value="-8"']:
            self.assertIn(token, html)

    def test_stylesheet_has_breakpoints(self):
        css = Path("static/style.css").read_text(encoding="utf-8")
        self.assertIn("@media", css)
        self.assertIn("min-width: 900px", css)

    def test_separate_transfer_form_and_validation(self):
        r = self.c.post(
            "/transfer",
            data={"t_idss": "8", "t_idss_unit": "mA", "t_vp": "-4", "t_vgs": "-2"},
        )
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("-2.000000 V", html)
        self.assertIn("2.000000 mA", html)
        self.assertEqual(html.count("data:image/png;base64,"), 1)

        bad = self.c.post(
            "/transfer",
            data={"t_idss": "8", "t_idss_unit": "mA", "t_vp": "-4", "t_vgs": "1"},
        )
        bad_html = bad.get_data(as_text=True)
        self.assertEqual(bad.status_code, 400)
        self.assertIn("VGS", bad_html)
        self.assertIn('value="1"', bad_html)


if __name__ == "__main__":
    unittest.main()
