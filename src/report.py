"""จัดรูปผลลัพธ์เป็นข้อความ/ค่าที่พร้อมแสดงบนหน้าเว็บ

โมดูลนี้ห้ามคำนวณสมการวิศวกรรมใหม่ — ใช้ค่าจาก BiasResult และเรียก units.format_* เท่านั้น
"""

from dataclasses import dataclass

from .params import CircuitInputs, TransferInputs
from .self_bias import BiasResult, SweepPoint
from .units import format_current, format_resistance, format_voltage

REGION_TH = {
    "Saturation": "อิ่มตัว (Saturation)",
    "Ohmic": "โอห์มมิก — แบบจำลองไม่ครอบคลุม (Ohmic)",
    "Cutoff": "ตัด (Cutoff)",
}

#: ผลต่างที่ถือว่าเท่ากับศูนย์ (V) — กัน "-0.000000 V"
ZERO_TOL = 1e-9


@dataclass(frozen=True)
class ReportView:
    idq: str
    vgsq: str
    vds: str
    vds_sat: str
    vd: str
    vg: str
    vs: str
    consistency: str
    region_th: str
    region_raw: str
    inputs: dict[str, str]
    warnings: tuple[str, ...]
    sweep_summary: str
    boundary: str | None


@dataclass(frozen=True)
class TransferView:
    vgs: str
    id_ma: str
    idss: str
    vp: str
    status_th: str
    inputs: dict[str, str]


def _clean_zero(value: float) -> float:
    return 0.0 if abs(value) < ZERO_TOL else value


def warning_text(code: str, inp: CircuitInputs, result: BiasResult) -> str:
    """ข้อความเตือนภาษาไทย นำด้วยรหัส W01–W05"""
    if code == "W01":
        return (
            f"W01: Q-point อยู่นอกบริเวณอิ่มตัว (VDS = {format_voltage(result.vds)} "
            f"< VDS(sat) = {format_voltage(result.vds_sat)}) — "
            "แบบจำลอง Shockley ไม่ครอบคลุมบริเวณโอห์มมิก"
        )
    if code == "W02":
        return "W02: กระแส IDQ ≈ 0 — อุปกรณ์อยู่ในบริเวณตัด (Cutoff)"
    if code == "W03":
        return (
            "W03: RS = 0 → ไม่มี self-bias (VGS = 0) "
            "โปรแกรมใช้ ID = IDSS โดยตรง"
        )
    if code == "W04":
        small = []
        if 0 < inp.rd < 10:
            small.append(f"RD = {format_resistance(inp.rd)}")
        if 0 < inp.rs < 1:
            small.append(f"RS = {format_resistance(inp.rs)}")
        detail = " และ ".join(small) if small else "ค่าความต้านทาน"
        return (
            f"W04: {detail} น้อยผิดปกติเมื่อเทียบกับค่าอื่น — "
            "ต้องการ 2 = 2 kΩ หรือไม่? (เลือกหน่วย kΩ จาก dropdown)"
        )
    if code == "W05":
        return (
            "W05: ในช่วง RS 0–50 kΩ วงจรอยู่ในบริเวณ "
            f"{REGION_TH.get(result.region, result.region)} ตลอด — "
            "ไม่มีจุดเปลี่ยน region ในช่วงที่สแกน"
        )
    return f"{code}: คำเตือน"


def _sweep_summary(
    sweep: list[SweepPoint], boundary: float | None
) -> str:
    if not sweep:
        return "ไม่มีข้อมูล sweep"
    first, last = sweep[0], sweep[-1]
    lines = [
        f"RS = {format_resistance(first.rs)} → ID = {format_current(first.id_q)} "
        f"({REGION_TH.get(first.region, first.region)})",
        f"RS = {format_resistance(last.rs)} → ID = {format_current(last.id_q)} "
        f"({REGION_TH.get(last.region, last.region)})",
    ]
    if boundary is not None:
        lines.append(
            f"จุดเปลี่ยน Ohmic → Saturation ที่ RS ≈ {format_resistance(boundary)}"
        )
    return " · ".join(lines)


def build_view(
    inp: CircuitInputs,
    result: BiasResult,
    sweep: list[SweepPoint],
    boundary: float | None,
) -> ReportView:
    warnings = list(result.warnings)
    if boundary is None and "W05" not in warnings:
        warnings.append("W05")

    inputs = {
        "VDD": format_voltage(inp.vdd),
        "RD": format_resistance(inp.rd),
        "RS": format_resistance(inp.rs),
        "RG": format_resistance(inp.rg),
        "IDSS": format_current(inp.idss),
        "VP": format_voltage(inp.vp),
    }

    return ReportView(
        idq=format_current(result.id_q),
        vgsq=format_voltage(result.vgs_q),
        vds=format_voltage(result.vds),
        vds_sat=format_voltage(result.vds_sat),
        vd=format_voltage(result.vd),
        vg=format_voltage(result.vg),
        vs=format_voltage(result.vs),
        consistency=format_voltage(_clean_zero(result.vds - (result.vd - result.vs))),
        region_th=REGION_TH.get(result.region, result.region),
        region_raw=result.region,
        inputs=inputs,
        warnings=tuple(warnings),
        sweep_summary=_sweep_summary(sweep, boundary),
        boundary=format_resistance(boundary) if boundary is not None else None,
    )


def build_transfer_view(inp: TransferInputs, id_val: float) -> TransferView:
    """จัดรูปผลลัพธ์สำหรับการคำนวณ Transfer Characteristic แยกต่างหาก"""
    status_th = (
        "ตัด (Cutoff: VGS ≤ VP → ID = 0)"
        if inp.vgs <= inp.vp
        else "ใช้งานได้ตามสมการ Shockley (VP ≤ VGS ≤ 0)"
    )
    return TransferView(
        vgs=format_voltage(inp.vgs),
        id_ma=format_current(id_val),
        idss=format_current(inp.idss),
        vp=format_voltage(inp.vp),
        status_th=status_th,
        inputs={
            "IDSS": format_current(inp.idss),
            "VP": format_voltage(inp.vp),
            "VGS": format_voltage(inp.vgs),
        },
    )
