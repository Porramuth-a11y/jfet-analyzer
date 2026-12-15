"""แก้จุดทำงาน Self-Bias ของ N-channel JFET (DC)

Q-point คือรากของ  ID = IDSS·(1 + ID·RS/VP)²  ที่อยู่ในช่วง VP ≤ VGS ≤ 0
โดย VGS = −ID·RS และ VG = 0 (IG ≈ 0)
"""

import math
from dataclasses import dataclass

from .jfet_model import transfer_current
from .params import CircuitInputs

#: ยอมรับ ID ที่น้อยกว่านี้ว่าเป็นศูนย์ (A)
CUTOFF_EPS = 1e-12
#: เผื่อคลาดเคลื่อนของเงื่อนไข saturation (V)
SAT_TOL = 1e-9


@dataclass(frozen=True)
class BiasResult:
    id_q: float
    vgs_q: float
    vs: float
    vd: float
    vg: float
    vds: float
    vds_sat: float
    region: str
    rejected_ids: tuple[float, ...]
    warnings: tuple[str, ...]


def saturation_current_limit(inp: CircuitInputs) -> float:
    """ID สูงสุดที่ยังอยู่ในบริเวณอิ่มตัว = (VDD + VP)/RD

    มาจาก VDS ≥ VGS − VP ซึ่ง RS ตัดกันหายไป; RD = 0 → inf (ไม่มีขีดจำกัดจาก RD)
    """
    if inp.rd <= 0:
        return math.inf
    return (inp.vdd + inp.vp) / inp.rd


def _solve_current(inp: CircuitInputs) -> tuple[float, tuple[float, ...], tuple[str, ...]]:
    warnings: list[str] = []
    if inp.rs == 0:
        return inp.idss, (), ("W03",)

    k = inp.rs / abs(inp.vp)
    a = k * k * inp.idss
    b = -(2.0 * k * inp.idss + 1.0)
    c = inp.idss
    disc = b * b - 4.0 * a * c
    if disc < 0:
        raise ValueError("ไม่พบรากจริงของสมการ self-bias")

    root = math.sqrt(disc)
    roots = sorted(((-b - root) / (2.0 * a), (-b + root) / (2.0 * a)))
    valid = [x for x in roots if x >= -1e-15 and -x * inp.rs >= inp.vp - 1e-12]
    if not valid:
        raise ValueError("ไม่พบรากที่อยู่ในช่วง VP ≤ VGS ≤ 0")
    id_q = min(valid)
    rejected = tuple(x for x in roots if x not in valid)
    return id_q, rejected, tuple(warnings)


def solve_qpoint(inp: CircuitInputs) -> BiasResult:
    id_q, rejected, warnings = _solve_current(inp)

    vgs_q = -id_q * inp.rs
    vs = id_q * inp.rs
    vd = inp.vdd - id_q * inp.rd
    vg = 0.0
    vds = vd - vs
    vds_sat = vgs_q - inp.vp

    if id_q <= CUTOFF_EPS:
        region = "Cutoff"
        warnings = (*warnings, "W02")
    elif vds >= vds_sat - SAT_TOL:
        region = "Saturation"
    else:
        region = "Ohmic"
        warnings = (*warnings, "W01")

    # ยืนยันความสอดคล้องกับสมการ Shockley (กันการเลือกสมการผิด)
    transfer_current(inp.idss, inp.vp, vgs_q)

    return BiasResult(
        id_q=id_q,
        vgs_q=vgs_q,
        vs=vs,
        vd=vd,
        vg=vg,
        vds=vds,
        vds_sat=vds_sat,
        region=region,
        rejected_ids=rejected,
        warnings=warnings,
    )
