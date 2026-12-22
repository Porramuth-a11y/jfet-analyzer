"""หน้าเว็บ Flask สำหรับวิเคราะห์ DC bias ของ N-channel JFET (self-bias)

ชั้นนี้ทำหน้าที่รับ HTTP, อ่านฟอร์ม, เรียก domain (params/self_bias), สร้างภาพ
แล้วส่งให้ template — ห้ามคำนวณสมการวิศวกรรมเอง
"""

from pathlib import Path
import os

from flask import Flask, render_template, request

from src import jfet_model, params, plot
from src.params import ValidationError
from src.report import build_transfer_view, build_view, warning_text
from src.self_bias import find_rs_boundary, rs_sweep, solve_qpoint

#: ค่าตั้งต้น = โจทย์ตัวอย่างในใบงาน (VDD=16V, RD=2k, RG=1M, RS=12k, IDSS=10mA, VP=-8V)
DEFAULTS = {
    "vdd": "16",
    "rd": "2",
    "rs": "12",
    "rg": "1",
    "idss": "10",
    "vp": "-8",
    "rd_unit": "kΩ",
    "rs_unit": "kΩ",
    "rg_unit": "MΩ",
    "idss_unit": "mA",
}

#: ค่าตั้งต้นสำหรับฟอร์ม Transfer Characteristic แยกต่างหาก (J3: IDSS=8mA, VP=-4V, VGS=-2V)
TRANSFER_DEFAULTS = {
    "t_idss": "8",
    "t_idss_unit": "mA",
    "t_vp": "-4",
    "t_vgs": "-2",
}

OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"


def _build_figures(inp, result, sweep, boundary):
    return {
        "circuit": plot.build_circuit_figure(inp, result),
        "transfer_curve": plot.build_transfer_figure(
            inp, result, jfet_model.transfer_curve(inp.idss, inp.vp)
        ),
        "sweep": plot.build_sweep_figure(inp, sweep, boundary),
    }


def _render_page(
    *,
    form=None,
    transfer_form=None,
    errors=None,
    transfer_errors=None,
    warnings=None,
    view=None,
    transfer_view=None,
    images=None,
    transfer_image=None,
):
    return render_template(
        "index.html",
        form=form or DEFAULTS,
        transfer_form=transfer_form or TRANSFER_DEFAULTS,
        errors=errors or [],
        transfer_errors=transfer_errors or [],
        warnings=warnings or [],
        view=view,
        transfer_view=transfer_view,
        images=images,
        transfer_image=transfer_image,
    )


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return _render_page()

    @app.post("/calculate")
    def calculate():
        try:
            inp, _ = params.from_form(request.form)
        except ValidationError as exc:
            return _render_page(form=request.form, errors=exc.messages), 400

        result = solve_qpoint(inp)
        sweep = rs_sweep(inp)
        boundary = find_rs_boundary(inp)
        view = build_view(inp, result, sweep, boundary)
        warnings = [warning_text(code, inp, result) for code in view.warnings]

        images = {
            name: plot.png_data_uri(fig)
            for name, fig in _build_figures(inp, result, sweep, boundary).items()
        }
        plot.save_figures(
            _build_figures(inp, result, sweep, boundary),
            OUTPUT_DIR,
        )

        return _render_page(
            form=request.form,
            warnings=warnings,
            view=view,
            images=images,
        )

    @app.post("/transfer")
    def transfer():
        try:
            inp = params.transfer_from_form(request.form)
        except ValidationError as exc:
            return (
                _render_page(transfer_form=request.form, transfer_errors=exc.messages),
                400,
            )

        id_val = jfet_model.transfer_current(inp.idss, inp.vp, inp.vgs)
        curve = jfet_model.transfer_curve(inp.idss, inp.vp)
        t_view = build_transfer_view(inp, id_val)

        transfer_image = plot.png_data_uri(
            plot.build_standalone_transfer_figure(inp.idss, inp.vp, inp.vgs, id_val, curve)
        )
        plot.save_figures(
            {
                "transfer_curve": plot.build_standalone_transfer_figure(
                    inp.idss, inp.vp, inp.vgs, id_val, curve
                )
            },
            OUTPUT_DIR,
        )

        return _render_page(
            transfer_form=request.form,
            transfer_view=t_view,
            transfer_image=transfer_image,
        )

    @app.errorhandler(500)
    def internal_error(error):
        return (
            _render_page(
                errors=["E500: เกิดข้อผิดพลาดภายในระบบ กรุณาตรวจสอบค่าที่กรอกแล้วลองใหม่"]
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5050")),
        debug=False,
    )
