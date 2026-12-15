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


@dataclass(frozen=True)
class SweepPoint:
    rs: float
    id_q: float
    vgs_q: float
    vds: float
    region: str


def _with_rs(inp: CircuitInputs, rs: float) -> CircuitInputs:
    return CircuitInputs(**{**inp.__dict__, "rs": rs})


def rs_sweep(
    inp: CircuitInputs, rs_max: float = 50e3, step: float = 0.5e3
) -> list[SweepPoint]:
    """สแกน RS จาก 0 ถึง rs_max แล้วคืนจุดทำงานของแต่ละค่า"""
    if step <= 0:
        raise ValueError("step ต้องมากกว่า 0")
    if rs_max < 0:
        raise ValueError("rs_max ต้องไม่ติดลบ")

    points: list[SweepPoint] = []
    count = int(round(rs_max / step))
    for i in range(count + 1):
        rs = round(i * step, 9)
        result = solve_qpoint(_with_rs(inp, rs))
        points.append(
            SweepPoint(
                rs=rs,
                id_q=result.id_q,
                vgs_q=result.vgs_q,
                vds=result.vds,
                region=result.region,
            )
        )
    return points


def find_rs_boundary(inp: CircuitInputs, rs_max: float = 50e3) -> float | None:
    """หา RS (Ω) ที่จุดทำงานเปลี่ยนจาก Ohmic เป็น Saturation — None ถ้าไม่มีใน ช่วง"""
    limit = saturation_current_limit(inp)
    if not math.isfinite(limit) or limit <= 0 or limit >= inp.idss:
        return None
    if solve_qpoint(_with_rs(inp, rs_max)).id_q > limit:
        return None

    lo, hi = 0.0, rs_max
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if solve_qpoint(_with_rs(inp, mid)).id_q > limit:
            lo = mid
        else:
            hi = mid
    return hi
