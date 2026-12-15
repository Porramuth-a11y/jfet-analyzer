"""หน้าเว็บ Flask สำหรับวิเคราะห์ DC bias ของ N-channel JFET (self-bias)

ชั้นนี้ทำหน้าที่รับ HTTP, อ่านฟอร์ม, เรียก domain (params/self_bias), สร้างภาพ
แล้วส่งให้ template — ห้ามคำนวณสมการวิศวกรรมเอง
"""

from pathlib import Path

from flask import Flask, render_template, request

from src import jfet_model, params, plot
from src.params import ValidationError
from src.report import build_view, warning_text
from src.self_bias import find_rs_boundary, rs_sweep, solve_qpoint

#: ค่าตั้งต้น = โจทย์ตัวอย่างในใบงาน (VDD=16V, RD=2k, RG=1M, RS=12k, IDSS=10mA, VP=-8V)
DEFAULTS = {
    "vdd": "16",
    "rd": "2",
    "rs": "12",
    "rg": "1",
    "idss": "10",
    "vp": "-8",
    "vgs": "",
    "rd_unit": "kΩ",
    "rs_unit": "kΩ",
    "rg_unit": "MΩ",
    "idss_unit": "mA",
}

OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"


def _build_figures(inp, result, sweep, boundary, test_point=None):
    return {
        "circuit": plot.build_circuit_figure(inp, result),
        "transfer_curve": plot.build_transfer_figure(
            inp,
            result,
            jfet_model.transfer_curve(inp.idss, inp.vp),
            test_point=test_point,
        ),
        "sweep": plot.build_sweep_figure(inp, sweep, boundary),
    }


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            form=DEFAULTS,
            errors=[],
            warnings=[],
            view=None,
            images=None,
        )

    @app.post("/calculate")
    def calculate():
        errors: list[str] = []
        inp = None
        vgs_test = None
        try:
            inp, _ = params.from_form(request.form)
        except ValidationError as exc:
            errors.extend(exc.messages)

        try:
            vgs_test = params.parse_optional_vgs(request.form)
        except ValidationError as exc:
            errors.extend(exc.messages)

        if errors or inp is None:
            return (
                render_template(
                    "index.html",
                    form=request.form,
                    errors=errors,
                    warnings=[],
                    view=None,
                    images=None,
                ),
                400,
            )

        result = solve_qpoint(inp)
        sweep = rs_sweep(inp)
        boundary = find_rs_boundary(inp)
        transfer_id = (
            jfet_model.transfer_current(inp.idss, inp.vp, vgs_test)
            if vgs_test is not None
            else None
        )
        test_point = (
            (vgs_test, transfer_id)
            if vgs_test is not None and transfer_id is not None
            else None
        )
        view = build_view(
            inp,
            result,
            sweep,
            boundary,
            vgs_test=vgs_test,
            transfer_id=transfer_id,
        )
        warnings = [warning_text(code, inp, result) for code in view.warnings]

        images = {
            name: plot.png_data_uri(fig)
            for name, fig in _build_figures(
                inp, result, sweep, boundary, test_point=test_point
            ).items()
        }
        plot.save_figures(
            _build_figures(inp, result, sweep, boundary, test_point=test_point),
            OUTPUT_DIR,
        )

        return render_template(
            "index.html",
            form=request.form,
            errors=[],
            warnings=warnings,
            view=view,
            images=images,
        )

    @app.errorhandler(500)
    def internal_error(error):
        return (
            render_template(
                "index.html",
                form=DEFAULTS,
                errors=["E500: เกิดข้อผิดพลาดภายในระบบ กรุณาตรวจสอบค่าที่กรอกแล้วลองใหม่"],
                warnings=[],
                view=None,
                images=None,
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
