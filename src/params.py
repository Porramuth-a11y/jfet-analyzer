"""พารามิเตอร์วงจร + validation (ข้อความภาษาไทย)

ค่าทั้งหมดเก็บเป็น SI: V, A, Ω
"""

import math
from dataclasses import dataclass

from .units import UnitError, to_si

#: ชื่อช่องในฟอร์ม → ชนิดของหน่วยที่ใช้แปลง
KINDS = {
    "vdd": "voltage",
    "rd": "resistance",
    "rs": "resistance",
    "rg": "resistance",
    "idss": "current",
    "vp": "voltage",
}

#: ช่องที่มี dropdown หน่วย → ชื่อ key ของหน่วยในฟอร์ม + ค่าเริ่มต้น
UNIT_KEYS = {"rd": "rd_unit", "rs": "rs_unit", "rg": "rg_unit", "idss": "idss_unit"}
DEFAULT_UNITS = {"rd": "Ω", "rs": "Ω", "rg": "Ω", "idss": "mA"}

FIELD_TH = {
    "vdd": "VDD",
    "rd": "RD",
    "rs": "RS",
    "rg": "RG",
    "idss": "IDSS",
    "vp": "VP",
}


@dataclass(frozen=True)
class CircuitInputs:
    vdd: float
    rd: float
    rs: float
    rg: float
    idss: float
    vp: float


class ValidationError(Exception):
    def __init__(self, messages: list[str]) -> None:
        self.messages = list(messages)
        super().__init__("; ".join(self.messages))


def validate(inp: CircuitInputs) -> list[str]:
    """ตรวจกติกาตาม design §6 — คืน warning codes หรือ raise ValidationError"""
    errors: list[str] = []

    for field, value in inp.__dict__.items():
        if not math.isfinite(value):
            errors.append(f"E01: {FIELD_TH[field]} ต้องเป็นจำนวนที่จำกัด")

    if inp.vdd <= 0:
        errors.append(f"E02: VDD ต้องมากกว่า 0 V (ค่าที่กรอก {inp.vdd:g})")
    if inp.rd < 0:
        errors.append(f"E02: RD ต้องไม่ติดลบ (ค่าที่กรอก {inp.rd:g} Ω)")
    if inp.rs < 0:
        errors.append(f"E02: RS ต้องไม่ติดลบ (ค่าที่กรอก {inp.rs:g} Ω)")
    if inp.rg <= 0:
        errors.append("E02: RG ต้องมากกว่า 0 Ω (gate ต้องมีทางอ้างอิงกราวด์)")
    if inp.idss <= 0:
        errors.append(f"E02: IDSS ต้องมากกว่า 0 mA (ค่าที่กรอก {inp.idss * 1e3:g} mA)")
    if inp.vp >= 0:
        errors.append(
            f"E02: VP ของ N-channel JFET ต้องเป็นค่าลบ เช่น -8 V (คุณกรอก {inp.vp:g})"
        )

    if errors:
        raise ValidationError(errors)

    warnings: list[str] = []
    if 0 < inp.rd < 10 or 0 < inp.rs < 1:
        warnings.append("W04")
    return warnings


def from_form(form) -> tuple[CircuitInputs, list[str]]:
    """แปลงค่าจากฟอร์ม (dict-like) เป็น CircuitInputs + warning codes"""
    values: dict[str, float] = {}
    errors: list[str] = []

    for field, kind in KINDS.items():
        unit = form.get(UNIT_KEYS[field], DEFAULT_UNITS[field]) if field in UNIT_KEYS else "V"
        try:
            values[field] = to_si(form.get(field, ""), unit, kind)
        except UnitError as exc:
            errors.append(exc.message)

    if errors:
        raise ValidationError(errors)

    inp = CircuitInputs(**values)
    warnings = validate(inp)
    return inp, warnings


@dataclass(frozen=True)
class TransferInputs:
    idss: float
    vp: float
    vgs: float


def transfer_from_form(form) -> TransferInputs:
    """แปลงและตรวจอินพุตสำหรับฟอร์ม Transfer Characteristic แยกต่างหาก"""
    errors: list[str] = []
    values: dict[str, float] = {}

    idss_unit = form.get("t_idss_unit", "mA")
    try:
        values["idss"] = to_si(form.get("t_idss", ""), idss_unit, "current")
    except UnitError as exc:
        errors.append(exc.message.replace("current", "IDSS"))

    for key, label in (("t_vp", "VP"), ("t_vgs", "VGS")):
        try:
            values[key] = to_si(form.get(key, ""), "V", "voltage")
        except UnitError as exc:
            errors.append(exc.message.replace("voltage", label))

    if errors:
        raise ValidationError(errors)

    idss = values["idss"]
    vp = values["t_vp"]
    vgs = values["t_vgs"]

    if idss <= 0:
        errors.append(f"E02: IDSS ต้องมากกว่า 0 mA (ค่าที่กรอก {idss * 1e3:g} mA)")
    if vp >= 0:
        errors.append(f"E02: VP ของ N-channel JFET ต้องเป็นค่าลบ เช่น -4 V (คุณกรอก {vp:g})")
    if vgs > 0:
        errors.append(
            f"E02: VGS ของ N-channel JFET ต้องไม่เกิน 0 V (ช่วงที่แบบจำลองรองรับคือ VP ≤ VGS ≤ 0, คุณกรอก {vgs:g})"
        )

    if errors:
        raise ValidationError(errors)

    return TransferInputs(idss=idss, vp=vp, vgs=vgs)
