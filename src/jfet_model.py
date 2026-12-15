"""Shockley transfer characteristic ของ N-channel JFET (DC เท่านั้น)

ID = IDSS · (1 − VGS/VP)²   ใช้ได้เมื่อ VP ≤ VGS ≤ 0 และ VP < 0
"""


def transfer_current(idss: float, vp: float, vgs: float) -> float:
    """กระแส ID (A) ที่ VGS ที่กำหนด — คืน 0 เมื่อ VGS ≤ VP (cutoff)"""
    if vp >= 0:
        raise ValueError("VP ของ N-channel JFET ต้องเป็นค่าลบ")
    if vgs > 0:
        raise ValueError("VGS > 0 อยู่นอกขอบเขตของแบบจำลอง N-channel JFET")
    if vgs <= vp:
        return 0.0
    return idss * (1.0 - vgs / vp) ** 2


def transfer_curve(idss: float, vp: float, points: int = 201) -> list[tuple[float, float]]:
    """ชุดข้อมูล (VGS, ID) จาก VGS = VP ถึง 0"""
    if vp >= 0:
        raise ValueError("VP ของ N-channel JFET ต้องเป็นค่าลบ")
    if points < 2:
        raise ValueError("points ต้องมีอย่างน้อย 2 จุด")
    step = -vp / (points - 1)
    curve: list[tuple[float, float]] = []
    for i in range(points):
        vgs = vp + step * i
        if i == points - 1:
            vgs = 0.0
        curve.append((vgs, transfer_current(idss, vp, vgs)))
    return curve
