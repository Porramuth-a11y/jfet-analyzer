"""สร้างภาพ 3 ภาพสำหรับหน้าเว็บ: วงจร / Shockley+Q-point / RS sweep

ใช้ backend "Agg" เท่านั้น (ไม่ต้องมีจอ) และมี lock เพราะ Flask dev server
ทำงานหลาย thread — การสร้าง figure พร้อมกันทำให้ pyplot เพี้ยน
"""

import base64
import io
import threading
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

from .params import CircuitInputs  # noqa: E402
from .self_bias import BiasResult, SweepPoint  # noqa: E402

#: ฟอนต์ที่มี glyph ภาษาไทย — เรียงตามลำดับที่ต้องการ ตัวหลังเป็น fallback
#: ต้องตั้งเป็น list ที่ font.family โดยตรงเพื่อให้ matplotlib ทำ glyph fallback ได้
_THAI_FONTS = ["Leelawadee UI", "Tahoma", "TH Sarabun New", "DejaVu Sans"]
plt.rcParams["font.family"] = _THAI_FONTS
plt.rcParams["axes.unicode_minus"] = False  # ใช้ขีดลบ ASCII ที่ทุกฟอนต์มี

_LOCK = threading.Lock()
_DPI = 130
_FIGSIZE = (7.2, 4.8)
_INK = "#17344b"
_TEAL = "#07766e"
_WARM = "#a65a2c"
_GRID = "#cedde7"


def _new_axes(title: str):
    fig, ax = plt.subplots(figsize=_FIGSIZE)
    ax.set_title(title, color=_INK, fontsize=11, pad=10)
    return fig, ax


def build_circuit_figure(inp: CircuitInputs, result: BiasResult):
    """ภาพวงจร N-channel JFET self-bias (วาดด้วย Line2D/Rectangle)"""
    with _LOCK:
        fig, ax = _new_axes("วงจร N-channel JFET Self-Bias (DC)")
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10.6)
        ax.axis("off")

        wire = dict(color=_INK, linewidth=2, solid_capstyle="round")
        drain_x, gate_x = 6.2, 3.4
        rail_y = 9.7
        rd_top, rd_bot = 8.8, 7.6
        drain_y = 7.1
        src_y = 3.2
        rs_top, rs_bot = 2.9, 1.7
        rg_top, rg_bot = 3.0, 1.9
        gate_y = 5.1
        gnd_y = 0.95

        # VDD rail -> RD -> drain
        ax.add_line(Line2D([drain_x, drain_x], [rail_y, rd_top], **wire))
        ax.add_patch(Rectangle((drain_x - 0.35, rd_bot), 0.7, rd_top - rd_bot,
                               facecolor="white", edgecolor=_INK, linewidth=2))
        ax.text(drain_x + 0.55, (rd_top + rd_bot) / 2, "RD",
                color=_INK, fontsize=10, weight="bold", va="center")
        ax.add_line(Line2D([drain_x, drain_x], [rd_bot, drain_y], **wire))

        # channel + JFET body (drain node ลงมาถึง source node)
        ax.add_line(Line2D([drain_x, drain_x], [drain_y, src_y], **wire))
        ax.add_line(Line2D([gate_x, drain_x], [gate_y, gate_y], **wire))
        ax.add_patch(Circle((gate_x, gate_y), 0.12, facecolor=_INK, edgecolor=_INK))
        # gate arrow ชี้เข้าช่องนำ (N-channel)
        ax.annotate("", xy=(drain_x - 0.05, gate_y), xytext=(drain_x - 0.55, gate_y),
                    arrowprops=dict(arrowstyle="-|>", color=_INK, linewidth=2))
        ax.text(drain_x + 0.25, (drain_y + src_y) / 2, "Q1\n(N-JFET)",
                color=_INK, fontsize=9, va="center")
        ax.text(drain_x + 0.25, drain_y, "D", color=_INK, fontsize=9, weight="bold")
        ax.text(drain_x + 0.25, src_y, "S", color=_INK, fontsize=9, weight="bold")
        ax.text(gate_x - 0.45, gate_y + 0.25, "G", color=_INK, fontsize=9, weight="bold")

        # source -> RS -> ground
        ax.add_line(Line2D([drain_x, drain_x], [src_y, rs_top], **wire))
        ax.add_patch(Rectangle((drain_x - 0.35, rs_bot), 0.7, rs_top - rs_bot,
                               facecolor="white", edgecolor=_INK, linewidth=2))
        ax.text(drain_x + 0.55, (rs_top + rs_bot) / 2, "RS",
                color=_INK, fontsize=10, weight="bold", va="center")
        ax.add_line(Line2D([drain_x, drain_x], [rs_bot, gnd_y], **wire))

        # gate -> RG -> ground
        ax.add_line(Line2D([gate_x, gate_x], [gate_y, rg_top], **wire))
        ax.add_patch(Rectangle((gate_x - 0.35, rg_bot), 0.7, rg_top - rg_bot,
                               facecolor="white", edgecolor=_INK, linewidth=2))
        ax.text(gate_x - 0.55, (rg_top + rg_bot) / 2, "RG",
                color=_INK, fontsize=10, weight="bold", ha="right", va="center")
        ax.text(gate_x + 0.55, (rg_top + rg_bot) / 2, f"{inp.rg / 1e6:.3g} MΩ",
                color=_WARM, fontsize=9, ha="left", va="center")
        ax.add_line(Line2D([gate_x, gate_x], [rg_bot, gnd_y], **wire))

        # ground rail + ground symbol
        ax.add_line(Line2D([gate_x, drain_x], [gnd_y, gnd_y], **wire))
        mid = (gate_x + drain_x) / 2
        for width, h in ((0.9, 0.18), (0.55, 0.42), (0.22, 0.66)):
            ax.add_line(Line2D([mid - width / 2, mid + width / 2],
                               [gnd_y - h, gnd_y - h], **wire))

        # labels with live values
        ax.text(drain_x, rail_y + 0.35, f"+VDD = {inp.vdd:g} V",
                color=_INK, fontsize=10.5, weight="bold", ha="center")
        ax.text(drain_x + 0.95, (rd_top + rd_bot) / 2, f"{inp.rd / 1e3:.3g} kΩ",
                color=_WARM, fontsize=9, va="center")
        ax.text(drain_x + 0.95, (rs_top + rs_bot) / 2, f"{inp.rs / 1e3:.3g} kΩ",
                color=_WARM, fontsize=9, va="center")
        ax.text(0.2, 10.1, "Gate current IG ≈ 0 → VG = 0 V",
                color="#486275", fontsize=9)
        ax.text(0.2, 0.15,
                f"IDQ = {result.id_q * 1e3:.4f} mA   VGSQ = {result.vgs_q:.3f} V",
                color=_TEAL, fontsize=9.5, weight="bold")
        fig.tight_layout()
        return fig


def _draw_transfer_base(
    ax, idss: float, vp: float, curve: list[tuple[float, float]], x_min: float
) -> None:
    """วาดเส้นโค้ง Shockley และแกนพื้นฐาน (ใช้ร่วมกันระหว่าง Self-Bias และ Transfer-only)"""
    vgs = [p[0] for p in curve]
    ids = [p[1] * 1e3 for p in curve]
    ax.plot(vgs, ids, color=_TEAL, linewidth=2.5, label="ID = IDSS(1 − VGS/VP)²")
    ax.axhline(idss * 1e3, color=_GRID, linewidth=1, linestyle=":")
    ax.axvline(0.0, color=_GRID, linewidth=1)
    ax.axvline(vp, color=_GRID, linewidth=1, linestyle=":")
    ax.set_xlabel("VGS [V]", color=_INK)
    ax.set_ylabel("ID [mA]", color=_INK)
    ax.set_xlim(x_min, 0.4)
    ax.set_ylim(0, idss * 1e3 * 1.12)
    ax.grid(True, color=_GRID, linewidth=0.6, alpha=0.7)


def build_transfer_figure(
    inp: CircuitInputs,
    result: BiasResult,
    curve: list[tuple[float, float]],
):
    """กราฟ Shockley transfer + เส้น self-bias + จุด Q"""
    with _LOCK:
        fig, ax = _new_axes("Transfer Characteristic (Shockley) และจุดทำงาน Q")
        _draw_transfer_base(ax, inp.idss, inp.vp, curve, inp.vp * 1.08)

        # เส้น self-bias: VGS = -ID·RS (ผ่านจุดกำเนิด)
        rs_kohm = inp.rs / 1e3
        if rs_kohm > 0:
            ax.plot([0.0, inp.vp], [0.0, -inp.vp / rs_kohm], color=_WARM,
                    linewidth=1.8, linestyle="--", label="Self-bias: VGS = -ID·RS")
        else:
            ax.axhline(inp.idss * 1e3, color=_WARM, linewidth=1.5, linestyle=":",
                       label="RS = 0 → ID = IDSS")

        ax.scatter([result.vgs_q], [result.id_q * 1e3], s=70, color=_WARM,
                   edgecolor="white", linewidth=1.5, zorder=5)
        ax.annotate(
            f"Q ({result.vgs_q:.2f} V, {result.id_q * 1e3:.3f} mA)",
            xy=(result.vgs_q, result.id_q * 1e3),
            xytext=(16, -30), textcoords="offset points",
            color=_WARM, fontsize=9, weight="bold",
        )

        ax.legend(fontsize=8, loc="upper right", framealpha=0.9)
        fig.tight_layout()
        return fig


def build_standalone_transfer_figure(
    idss: float,
    vp: float,
    vgs: float,
    id_val: float,
    curve: list[tuple[float, float]],
):
    """กราฟ Shockley Transfer สำหรับโหมดกรอก VGS แยกต่างหาก"""
    with _LOCK:
        fig, ax = _new_axes("Transfer Characteristic (Shockley) ที่ VGS ที่ทดสอบ")
        x_min = min(vp * 1.08, vgs * 1.08)
        _draw_transfer_base(ax, idss, vp, curve, x_min)

        ax.scatter([vgs], [id_val * 1e3], marker="D", s=70, color=_WARM,
                   edgecolor="white", linewidth=1.4, zorder=6, label="จุดทดสอบ VGS")
        ax.annotate(
            f"VGS = {vgs:.2f} V\nID = {id_val * 1e3:.3f} mA",
            xy=(vgs, id_val * 1e3),
            xytext=(14, 14), textcoords="offset points",
            color=_WARM, fontsize=9, weight="bold",
        )
        ax.legend(fontsize=8, loc="upper right", framealpha=0.9)
        fig.tight_layout()
        return fig


def build_sweep_figure(
    inp: CircuitInputs, sweep: list[SweepPoint], boundary: float | None
):
    """กราฟ ID–RS พร้อมแยกสีตาม region และเส้นขอบเขต"""
    with _LOCK:
        fig, ax = _new_axes("ผลของการเปลี่ยน RS (0–50 kΩ) ต่อจุดทำงาน")
        if sweep:
            ax.plot([p.rs / 1e3 for p in sweep], [p.id_q * 1e3 for p in sweep],
                    color=_TEAL, linewidth=2)
            ohmic = [p for p in sweep if p.region == "Ohmic"]
            sat = [p for p in sweep if p.region == "Saturation"]
            cut = [p for p in sweep if p.region == "Cutoff"]
            for group, color, label in (
                (ohmic, _WARM, "Ohmic (แบบจำลองใช้ไม่ได้)"),
                (sat, _TEAL, "Saturation"),
                (cut, "#6b7c8a", "Cutoff"),
            ):
                if group:
                    ax.scatter([p.rs / 1e3 for p in group], [p.id_q * 1e3 for p in group],
                               s=14, color=color, label=label, zorder=4)
        if boundary is not None:
            ax.axvline(boundary / 1e3, color=_WARM, linewidth=1.6, linestyle="--")
            ax.annotate(f"RS_crit ≈ {boundary:.0f} Ω", xy=(boundary / 1e3, 0),
                        xytext=(6, 12), textcoords="offset points",
                        color=_WARM, fontsize=9, weight="bold")
        # ทำเครื่องหมายจุดที่ RS ที่ผู้ใช้กรอก (หาจุดใน sweep ที่ใกล้ที่สุด)
        if sweep:
            near = min(sweep, key=lambda p: abs(p.rs - inp.rs))
            ax.scatter([near.rs / 1e3], [near.id_q * 1e3], marker="v", s=80,
                       color=_INK, zorder=6, label="RS ที่กรอก")
            ax.annotate(
                f"RS = {near.rs / 1e3:g} kΩ\nID = {near.id_q * 1e3:.3f} mA",
                xy=(near.rs / 1e3, near.id_q * 1e3),
                xytext=(10, 20), textcoords="offset points",
                color=_INK, fontsize=8.5, weight="bold",
            )
        ax.set_xlabel("RS [kΩ]", color=_INK)
        ax.set_ylabel("ID [mA]", color=_INK)
        ax.grid(True, color=_GRID, linewidth=0.6, alpha=0.7)
        ax.legend(fontsize=8, loc="upper right", framealpha=0.9)
        fig.tight_layout()
        return fig


def png_data_uri(fig) -> str:
    """แปลง Figure เป็น data URI (ปิด figure ให้ด้วย)"""
    with _LOCK:
        buffer = io.BytesIO()
        try:
            fig.savefig(buffer, format="png", dpi=_DPI, bbox_inches="tight")
        finally:
            plt.close(fig)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def save_figures(figs: dict[str, object], out_dir: Path) -> list[Path]:
    """บันทึก Figure ลงดิสก์เป็น <name>.png แล้วปิด figure"""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    with _LOCK:
        for name, fig in figs.items():
            path = out_dir / f"{name}.png"
            try:
                fig.savefig(path, format="png", dpi=_DPI, bbox_inches="tight")
            finally:
                plt.close(fig)
            paths.append(path)
    return paths
