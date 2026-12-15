# validation.md — ตรวจผลโปรแกรมกับสมการอ้างอิง

> ค่าอ้างอิงคำนวณด้วยมือจากสมการ Shockley และสมการ self-bias
> แล้วนำไปเทียบกับผลที่โปรแกรมคำนวณจริง (ทั้งผ่าน `unittest` และหน้าเว็บ)

## ระบบหน่วยที่ใช้ในโปรแกรม

- ภายในโปรแกรมใช้ **SI ทั้งหมด**: โวลต์ (V), แอมแปร์ (A), โอห์ม (Ω)
- ฟอร์มเว็บให้ผู้ใช้เลือกหน่วยผ่าน dropdown (`V`, `mA|A`, `Ω|kΩ|MΩ`)
  แล้วโปรแกรมแปลงเป็น SI ที่ชั้น `src/params.from_form()` จุดเดียว
- การแสดงผลแปลงกลับเป็น mA / V / kΩ ที่ชั้น `src/report.py`

## ตารางตรวจผล

| Case | Input / เงื่อนไข | Expected | Observed | PASS/FAIL | หมายเหตุ |
|---|---|---|---|---|---|
| J1 | IDSS = 8 mA, VP = −4 V, VGS = 0 V | ID = 8.000000 mA | ID = 8.000000 mA | PASS | VGS = 0 → ID = IDSS |
| J2 | IDSS = 8 mA, VP = −4 V, VGS = VP = −4 V | ID = 0.000000 mA | ID = 0.000000 mA | PASS | ที่ pinch-off กระแสเป็นศูนย์ |
| J3 | IDSS = 8 mA, VP = −4 V, VGS = −2 V | ID = 2.000000 mA | ID = 2.000000 mA | PASS | ครึ่งช่วง VGS → ID = IDSS/4 |
| J4 | VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V | IDQ = 2.000000 mA, VGSQ = −2.000000 V, VDS = 9.000000 V, VDS(sat) = 2.000000 V, Saturation | IDQ = 2.000000 mA, VGSQ = −2.000000 V, VDS = 9.000000 V, VDS(sat) = 2.000000 V, Saturation | PASS | VDS ≥ VDS(sat) → อิ่มตัว |
| J5 | เหมือน J4 แต่ VDD = 6 V | IDQ = 2.000000 mA, VDS = 0.000000 V, VDS(sat) = 2.000000 V, Ohmic + W01 | IDQ = 2.000000 mA, VDS = 0.000000 V, VDS(sat) = 2.000000 V, Ohmic + W01 | PASS | VDS < VDS(sat) → โอห์มมิก (นอกแบบจำลอง) |
| J6 | VP = +8 V (หรือ VP = 0) | HTTP 400 + ข้อความ "VP ... ต้องเป็นค่าลบ" | HTTP 400 + "E02: VP ของ N-channel JFET ต้องเป็นค่าลบ เช่น -8 V (คุณกรอก 8)" | PASS | ไม่คำนวณต่อ, ฟอร์มคงค่าเดิม |
| Bonus | โจทย์ตัวอย่าง: VDD=16 V, RD=2 kΩ, RS=12 kΩ, RG=1 MΩ, IDSS=10 mA, VP=−8 V | IDQ = 0.5153278 mA, VGSQ = −6.1839334 V, VDS = 8.7854110 V, VDS(sat) = 1.8160666 V, Saturation | ตรงทุกค่า (test `test_reference_case`) | PASS | ใช้เป็น AC-01 |

## การคำนวณอ้างอิงด้วยมือ · Transfer (J3)

สมการ Shockley:

```text
ID = IDSS · (1 − VGS / VP)²
```

แทนค่า IDSS = 8 mA, VP = −4 V, VGS = −2 V:

```text
ID = 8 mA · (1 − (−2)/(−4))²
   = 8 mA · (1 − 0.5)²
   = 8 mA · (0.5)²
   = 8 mA · 0.25
   = 2.000000 mA
```

## การคำนวณอ้างอิงด้วยมือ · Self-Bias (J4)

ความสัมพันธ์ self-bias (IG ≈ 0 → VG = 0):

```text
VGS = VG − VS = 0 − ID·RS = −ID·RS
```

แทน RS = 1 kΩ = 1000 Ω:

```text
VGS = −1000·ID
```

แทนลงใน Shockley (IDSS = 8 mA, VP = −4 V):

```text
ID = 0.008 · (1 − VGS/(−4))²
   = 0.008 · (1 + VGS/4)²
```

ให้ x = ID (A) และแทน VGS = −1000x:

```text
x = 0.008 · (1 − 250x)²
x = 0.008 · (1 − 500x + 62500x²)
x = 0.008 − 4x + 500x²
500x² − 5x + 0.008 = 0
```

แก้สมการกำลังสอง (a = 500, b = −5, c = 0.008):

```text
x = [5 ± √(25 − 16)] / 1000
  = (5 ± 3) / 1000
```

ได้สองราก: `x₁ = 0.002 A` และ `x₂ = 0.008 A`

**การเลือกรากที่ถูกต้อง:**

- ราก x₂ = 8 mA → VGS = −1000·0.008 = −8 V ซึ่ง **ต่ำกว่า VP = −4 V**
  (เลย pinch-off) → ใช้ไม่ได้
- ราก x₁ = 2 mA → VGS = −1000·0.002 = **−2 V** อยู่ในช่วง `VP ≤ VGS ≤ 0` → ใช้ได้

ดังนั้น **IDQ = 2.000000 mA, VGSQ = −2.000000 V** (โปรแกรมรายงานรากที่ถูกตัดทิ้ง
ไว้ใน `rejected_ids = (8 mA,)` เพื่อความโปร่งใส)

แรงดันที่เหลือ:

```text
VS     = ID·RS       = 0.002 · 1000 = 2.000000 V
VD     = VDD − ID·RD = 15 − 0.002·2000 = 11.000000 V
VDS    = VD − VS     = 11 − 2 = 9.000000 V
VDSsat = VGS − VP    = −2 − (−4) = 2.000000 V
```

เพราะ `VDS = 9 V ≥ VDS(sat) = 2 V` → Q-point อยู่ใน **Saturation** (ถูกต้อง)

## J5 — ทำไมเปลี่ยนแค่ VDD แล้ว region เปลี่ยน

Q-point ใน self-bias **ไม่ขึ้นกับ VDD** (ID ขึ้นกับ RS, IDSS, VP เท่านั้น)
แต่ VDD เปลี่ยน VDS:

```text
VDS = VDD − ID·(RD + RS) = 6 − 0.002·3000 = 6 − 6 = 0.000000 V
```

`VDS = 0 V < VDS(sat) = 2 V` → อยู่ในบริเวณ **Ohmic** ซึ่งแบบจำลอง Shockley
ไม่ครอบคลุม → โปรแกรมรายงานคำเตือน **W01** (ไม่ใช่ error)

## J6 — Validation

`VP` ของ N-channel JFET ต้องเป็นค่าลบเท่านั้น ถ้ากรอก `VP = 8` (หรือ `0`)
โปรแกรมตอบกลับ **HTTP 400** พร้อมข้อความภาษาไทยและคงค่าที่กรอกไว้ (sticky form)
ไม่คำนวณต่อและไม่เกิด traceback

## สรุปผล

- ผ่านทุกเคสที่ทดสอบ (J1, J2, J3, J4, J5, J6 + โจทย์ตัวอย่าง)
- ผลจาก `unittest` ทั้งชุด: **55 tests OK** (รันด้วย
  `.venv\Scripts\python -m unittest discover -s tests -t . -v`)
- ค่าอ้างอิงใน test ใช้ค่าความละเอียดเต็มจากสมการ (ไม่ได้ปัดเศษ)
  โดยมี delta ระดับ `1e-10`–`1e-6` ตามชนิดของค่า
