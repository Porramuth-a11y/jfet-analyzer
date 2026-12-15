"""การแปลงหน่วย: รับค่าจากฟอร์ม (ตัวเลข + หน่วยที่เลือก) แล้วคืนค่า SI

ภายในโปรแกรมใช้ SI ทั้งหมด (V, A, Ω) — การแปลงเกิดที่ชั้นนี้เท่านั้น
"""

import math

UNIT_FACTORS: dict[str, dict[str, float]] = {
    "voltage": {"V": 1.0},
    "current": {"mA": 1e-3, "A": 1.0},
    "resistance": {"Ω": 1.0, "kΩ": 1e3, "MΩ": 1e6},
}


class UnitError(ValueError):
    """ข้อความไทยพร้อมรหัส E01 (ตัวเลขผิด) หรือ E03 (หน่วยไม่รองรับ)"""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


def to_si(text: str, unit: str, kind: str) -> float:
    """แปลงข้อความตัวเลข + หน่วยที่เลือก ให้เป็นค่า SI (V, A, Ω)"""
    raw = (text or "").strip()
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise UnitError(
            f"E01: กรุณากรอกตัวเลขในช่อง {kind} (เลือกหน่วยจาก dropdown แทนการพิมพ์ k/M)"
        ) from None
    if not math.isfinite(value):
        raise UnitError(
            f"E01: กรุณากรอกตัวเลขที่จำกัดในช่อง {kind} (เลือกหน่วยจาก dropdown แทนการพิมพ์ k/M)"
        )
    factors = UNIT_FACTORS.get(kind, {})
    if unit not in factors:
        allowed = ", ".join(factors) or "-"
        raise UnitError(f"E03: หน่วย '{unit}' ไม่รองรับสำหรับ {kind} (รองรับ {allowed})")
    return value * factors[unit]


def format_voltage(volt: float) -> str:
    return f"{volt:.6f} V"


def format_current(ampere: float) -> str:
    return f"{ampere * 1e3:.6f} mA"


def format_resistance(ohm: float) -> str:
    if abs(ohm) >= 1e6:
        return f"{ohm / 1e6:.3f} MΩ"
    if abs(ohm) >= 1000.0:
        return f"{ohm / 1e3:.3f} kΩ"
    return f"{ohm:.1f} Ω"
