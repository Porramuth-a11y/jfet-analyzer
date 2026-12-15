# JFET Web Analyzer Implementation Plan (Flask)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เว็บแอป Flask ที่รับพารามิเตอร์ N-channel JFET self-bias ผ่านฟอร์ม (มี dropdown หน่วย) แล้วแสดง Q-point, operating region, คำเตือนภาษาไทย และภาพ 3 ภาพ (วงจร / Shockley+Q / RS sweep) ในหน้าเดียว

**Architecture:** Domain แยกจาก Presentation ชัดเจน — `units` → `params` (dataclass + validation) → `jfet_model` / `self_bias` (สมการเท่านั้น) → `report` (จัดรูปข้อความ) / `plot` (สร้าง Figure) → `app.py` (Flask routes, HTTP 400 + sticky form) → `templates/` (แสดงผลเท่านั้น)

**Tech Stack:** Python 3.15 (venv), Flask, matplotlib (Agg), stdlib `unittest` + `dataclasses`

**Spec:** `docs/design.md` (แก้ไขเมื่อ 2026-12-15: CLI → Flask)

## Global Constraints

- Python 3.15 (`C:\Users\b6828813\AppData\Local\Programs\Python\Python315\python.exe`), venv ที่ `.venv/`
- Dependency ที่อนุญาต: `flask`, `matplotlib` เท่านั้น — ห้าม pandas/scipy/pytest/router อื่น
- ภายในใช้ **SI ทั้งหมด** (V, A, Ω); แปลงหน่วยเฉพาะ `units.to_si()` (ขาเข้า) และ `units.format_*()` (ขาออก)
- สมการวิศวกรรมอยู่ที่ `src/jfet_model.py` และ `src/self_bias.py` เท่านั้น — `app.py`, `report.py`, `plot.py`, template ห้ามคำนวณค่าวิศวกรรมเอง
- ข้อความที่ผู้ใช้เห็นเป็นภาษาไทย นำด้วยรหัส (`E01`–`E03`, `W01`–`W05`) ตาม design §10
- Validation error → **HTTP 400 + หน้าเดิม + ค่าที่กรอกคงอยู่ (sticky)**; ห้าม 500 และห้าม traceback หลุดถึงผู้ใช้
- กติกาค่า: `VDD > 0`, `RD ≥ 0`, `RS ≥ 0`, `RG > 0`, `IDSS > 0`, `VP < 0`; `RS = 0` ต้องได้ผล (ไม่ใช่ error)
- **ห้าม JavaScript, ห้าม CDN/ฟอนต์ภายนอก** — หน้าเว็บต้องทำงาน offline
- Responsive: 1 คอลัมน์บนมือถือ, 2 คอลัมน์เมื่อ `min-width: 900px`
- ภาพกราฟใช้ `matplotlib.use("Agg")` ก่อน import pyplot; ทุกครั้งที่คำนวณสำเร็จต้องเขียนไฟล์ลง `outputs/`
- คำสั่งเทสต์: `.venv\Scripts\python -m unittest discover -s tests -t . -v`
- รันแอป: `.venv\Scripts\python app.py` → http://127.0.0.1:5000/
- Commit message ภาษาอังกฤษรูปแบบ `type: summary`

## Review Focus

1. **หน่วยจาก dropdown ไม่ตรงตาราง** (แก้ HTML เอง/ส่งค่าแปลก) → ต้องได้ `E03` ภาษาไทย ไม่ใช่ `KeyError`/500 — Task 1 + Task 8
2. **ผู้ใช้พิมพ์ `2k` ในช่องตัวเลข** ที่มี dropdown อยู่แล้ว → ต้องได้ `E01` ที่แนะนำให้ใช้ dropdown ไม่ใช่เงียบ ๆ อ่านเป็น 2 — Task 1 + Task 8
3. **`RS = 0`** → quadratic degenerates (หารด้วย `a = 0`) — Task 4
4. **`VP ≥ 0` หรือ `VP = 0`** → `ZeroDivisionError` หรือช่วงว่าง `VP ≤ VGS ≤ 0` — Task 2
5. **`VDS` ติดลบที่ RS น้อย** รายงานเป็น Q-point ที่ใช้ได้ = false success — Task 4
6. **`RD = 0`** → `saturation_current_limit` หารด้วยศูนย์ → ต้องไม่เกิด 500 — Task 4 + Task 8
7. **ภาพ `data:` URI เสีย** (base64 ผิด/ถูก escape) → ต้อง decode กลับได้เป็น PNG จริง — Task 7 + Task 8

---

### Task 1: Environment + `src/units.py`

**Files:**
- Create: `.venv/` (ไม่ commit), `requirements.txt`, `src/__init__.py`, `tests/__init__.py`
- Create: `src/units.py`, `tests/test_units.py`

**Interfaces:**
- Produces:
  - `UNIT_FACTORS: dict[str, dict[str, float]]` — `{"voltage": {"V": 1.0}, "current": {"mA": 1e-3, "A": 1.0}, "resistance": {"Ω": 1.0, "kΩ": 1e3, "MΩ": 1e6}}`
  - `class UnitError(ValueError)` — `.message: str` (ข้อความไทย พร้อมรหัส E01/E03)
  - `to_si(text: str, unit: str, kind: str) -> float` — คืนค่า SI; `UnitError` เมื่อช่องว่าง/ไม่ใช่ตัวเลข/`nan`/`inf`/หน่วยไม่รู้จัก
  - `format_voltage(v: float) -> str` → `"-6.183933 V"` · `format_current(a: float) -> str` → `"0.515328 mA"` · `format_resistance(ohm: float) -> str` → `"12.000 kΩ"` (`≥1000 Ω` → kΩ 3 ตำแหน่ง, ต่ำกว่า → `"500.0 Ω"`)

- [ ] **Step 1: สร้าง venv + ติดตั้ง**

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install flask matplotlib
.venv\Scripts\python -c "import flask, matplotlib; print(flask.__version__, matplotlib.__version__)"
```

Expected: พิมพ์เลขเวอร์ชันทั้งสอง ถ้าติดตั้งไม่ได้ → หยุดและรายงาน

- [ ] **Step 2: `requirements.txt`** (`flask>=3.0` / `matplotlib>=3.8` บรรทัดละตัว) + ไฟล์ `src/__init__.py`, `tests/__init__.py` ว่าง

- [ ] **Step 3: เขียน test ที่ยังไม่ผ่าน** — `tests/test_units.py`

```python
import unittest
from src.units import to_si, format_voltage, format_current, format_resistance, UnitError

class TestToSi(unittest.TestCase):
    def test_voltage(self):
        self.assertEqual(to_si("16", "V", "voltage"), 16.0)
        self.assertEqual(to_si("-8", "V", "voltage"), -8.0)
    def test_current(self):
        self.assertAlmostEqual(to_si("10", "mA", "current"), 1e-2, places=15)
        self.assertAlmostEqual(to_si("0.01", "A", "current"), 1e-2, places=15)
    def test_resistance(self):
        self.assertEqual(to_si("2", "Ω", "resistance"), 2.0)
        self.assertEqual(to_si("2", "kΩ", "resistance"), 2000.0)
        self.assertEqual(to_si("1", "MΩ", "resistance"), 1e6)
    def test_unknown_unit_raises_e03(self):
        with self.assertRaises(UnitError) as cm:
            to_si("2", "k", "resistance")
        self.assertIn("E03", cm.exception.message)
    def test_typed_suffix_raises_e01_with_hint(self):
        with self.assertRaises(UnitError) as cm:
            to_si("2k", "Ω", "resistance")
        self.assertIn("E01", cm.exception.message)
        self.assertIn("dropdown", cm.exception.message)
    def test_blank_and_nan_rejected(self):
        for bad in ("", "  ", "abc", "nan", "inf"):
            with self.assertRaises(UnitError):
                to_si(bad, "V", "voltage")

class TestFormat(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_current(5.1532778e-4), "0.515328 mA")
        self.assertEqual(format_voltage(-6.1839334), "-6.183933 V")
        self.assertEqual(format_resistance(12000.0), "12.000 kΩ")
        self.assertEqual(format_resistance(500.0), "500.0 Ω")
```

- [ ] **Step 4: รันให้เห็นว่า FAIL** → `.venv\Scripts\python -m unittest discover -s tests -t . -v` → FAIL `No module named 'src.units'`

- [ ] **Step 5: เขียน `src/units.py`**

`to_si`: `float(text.strip())` ใน `try` → ถ้า `ValueError` ให้ `UnitError("E01: กรุณากรอกตัวเลขในช่อง… (เลือกหน่วยจาก dropdown แทนการพิมพ์ k/M)")`; ถ้า `math.isfinite` ไม่ผ่าน → E01 เช่นกัน; ถ้า `unit not in UNIT_FACTORS[kind]` → `UnitError(f"E03: หน่วย '{unit}' ไม่รองรับ …")`; คืน `value * factor`

- [ ] **Step 6: รัน test ให้ผ่าน + commit**

Expected: OK (9 tests) → `git add requirements.txt src/units.py src/__init__.py tests/__init__.py tests/test_units.py && git commit -m "feat: add unit conversion table and formatting"`

---

### Task 2: `src/params.py` — dataclass + validation + `from_form`

**Files:**
- Create: `src/params.py`, `tests/test_params.py`

**Interfaces:**
- Consumes: `units.to_si`, `units.UnitError`
- Produces:
  - `@dataclass(frozen=True) class CircuitInputs: vdd: float; rd: float; rs: float; rg: float; idss: float; vp: float` (SI)
  - `class ValidationError(Exception)` — `.messages: list[str]`
  - `validate(inp: CircuitInputs) -> list[str]` — คืน warning codes (`["W04"]`), raise เมื่อผิดกติกา
  - `from_form(form: dict[str, str]) -> tuple[CircuitInputs, list[str]]` — form keys: `vdd`, `rd`, `rs`, `rg`, `idss`, `vp` (ตัวเลข) และ `rd_unit`, `rs_unit`, `rg_unit`, `idss_unit` (หน่วยจาก dropdown)

- [ ] **Step 1: เขียน test** — `tests/test_params.py`

```python
import unittest
from src.params import CircuitInputs, ValidationError, validate, from_form

GOOD = CircuitInputs(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
FORM = {"vdd": "16", "rd": "2", "rs": "12", "rg": "1", "idss": "10", "vp": "-8",
        "rd_unit": "kΩ", "rs_unit": "kΩ", "rg_unit": "MΩ", "idss_unit": "mA"}

class TestValidate(unittest.TestCase):
    def test_good(self):
        self.assertEqual(validate(GOOD), [])
    def test_vp_must_be_negative(self):
        for vp in (0.0, 8.0):
            with self.assertRaises(ValidationError) as cm:
                validate(CircuitInputs(**{**GOOD.__dict__, "vp": vp}))
            self.assertTrue(any("VP" in m for m in cm.exception.messages))
    def test_range_rules(self):
        for field, bad in {"vdd": 0.0, "rd": -1.0, "rs": -1.0, "rg": 0.0, "idss": 0.0}.items():
            with self.assertRaises(ValidationError):
                validate(CircuitInputs(**{**GOOD.__dict__, field: bad}))
    def test_w04_small_resistor(self):
        self.assertIn("W04", validate(CircuitInputs(**{**GOOD.__dict__, "rd": 2.0})))

class TestFromForm(unittest.TestCase):
    def test_builds_si_values(self):
        inp, warnings = from_form(FORM)
        self.assertEqual(inp, GOOD); self.assertEqual(warnings, [])
    def test_unit_equivalence(self):
        a, _ = from_form(FORM)
        b, _ = from_form({**FORM, "rd": "2000", "rd_unit": "Ω"})
        self.assertEqual(a, b)
    def test_collects_all_errors(self):
        with self.assertRaises(ValidationError) as cm:
            from_form({**FORM, "vdd": "abc", "rd_unit": "k"})
        self.assertGreaterEqual(len(cm.exception.messages), 2)
```

- [ ] **Step 2: รันให้เห็นว่า FAIL** → `No module named 'src.params'`

- [ ] **Step 3: เขียน `src/params.py`**

`from_form` เรียก `to_si` ทุกช่อง ครอบ `UnitError` แล้วสะสม `e.message`; จากนั้นเรียก `validate` (สะสม error ทั้งหมดก่อน raise ครั้งเดียว) ข้อความตาม design §6; warning `W04` เมื่อ `0 < rd < 10` หรือ `0 < rs < 1`

- [ ] **Step 4: รัน test ให้ผ่าน + commit** → `test: add param validation tests` แยกจาก `feat: add input dataclasses and form parsing` (commit code + test พร้อมกันได้ 1 commit)

---

### Task 3: `src/jfet_model.py` — Shockley transfer

**Files:** Create `src/jfet_model.py`, `tests/test_jfet_model.py`

**Interfaces:** `transfer_current(idss: float, vp: float, vgs: float) -> float` (A) · `transfer_curve(idss: float, vp: float, points: int = 201) -> list[tuple[float, float]]` (`[(vgs, id)]` จาก `vp` ถึง `0`)

- [ ] **Step 1: เขียน test**

```python
import unittest
from src.jfet_model import transfer_current, transfer_curve

class TestTransfer(unittest.TestCase):
    def test_vgs_zero_gives_idss(self):
        self.assertAlmostEqual(transfer_current(1e-2, -8.0, 0.0), 1e-2, places=15)   # AC-02
    def test_at_pinch_off(self):
        self.assertEqual(transfer_current(1e-2, -8.0, -8.0), 0.0)                     # AC-03
    def test_below_pinch_off_is_cutoff(self):
        self.assertEqual(transfer_current(1e-2, -8.0, -9.0), 0.0)
    def test_midpoint(self):
        self.assertAlmostEqual(transfer_current(1e-2, -8.0, -4.0), 2.5e-3, places=15) # AC-04
    def test_positive_vgs_rejected(self):
        with self.assertRaises(ValueError):
            transfer_current(1e-2, -8.0, 0.5)
    def test_curve(self):
        pts = transfer_curve(1e-2, -8.0)
        self.assertEqual(len(pts), 201)
        self.assertAlmostEqual(pts[0][0], -8.0); self.assertAlmostEqual(pts[-1][0], 0.0)
        self.assertAlmostEqual(pts[-1][1], 1e-2, places=15)
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เขียน `src/jfet_model.py`** — `vgs <= vp` → `0.0`; `vgs > 0` → `ValueError`; `vp >= 0` → `ValueError`; คืน `idss * (1 - vgs / vp) ** 2`

- [ ] **Step 4: test ผ่าน + commit** → `feat: add Shockley transfer model`

---

### Task 4: `src/self_bias.py` — Q-point + region

**Files:** Create `src/self_bias.py`, `tests/test_self_bias.py`

**Interfaces:**
- `@dataclass(frozen=True) class BiasResult: id_q; vgs_q; vs; vd; vg; vds; vds_sat (float); region: str; rejected_ids: tuple[float, ...]; warnings: tuple[str, ...]` — `region` ∈ `"Saturation" | "Ohmic" | "Cutoff"`, `warnings` เป็น **รหัส**
- `saturation_current_limit(inp: CircuitInputs) -> float` — `(vdd + vp) / rd`; `math.inf` เมื่อ `rd == 0`
- `solve_qpoint(inp: CircuitInputs) -> BiasResult`

- [ ] **Step 1: เขียน test**

```python
import unittest
from src.params import CircuitInputs
from src.self_bias import solve_qpoint, saturation_current_limit

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
def inp(**kw): return CircuitInputs(**{**BASE, **kw})

class TestQPoint(unittest.TestCase):
    def test_reference_case(self):                        # AC-01
        r = solve_qpoint(inp())
        self.assertAlmostEqual(r.id_q, 5.1532778e-4, delta=1e-10)
        self.assertAlmostEqual(r.vgs_q, -6.1839334, delta=1e-6)
        self.assertAlmostEqual(r.vs, 6.1839334, delta=1e-6)
        self.assertAlmostEqual(r.vd, 14.9693444, delta=1e-6)
        self.assertEqual(r.vg, 0.0)
        self.assertAlmostEqual(r.vds, 8.7854110, delta=1e-6)
        self.assertAlmostEqual(r.vds_sat, 1.8160666, delta=1e-6)
        self.assertEqual(r.region, "Saturation")
        self.assertAlmostEqual(r.rejected_ids[0], 8.6244999e-4, delta=1e-10)
        self.assertEqual(r.warnings, ())
    def test_ohmic_warns(self):                           # AC-05
        r = solve_qpoint(inp(rs=500.0))
        self.assertEqual(r.region, "Ohmic"); self.assertIn("W01", r.warnings)
    def test_rs_zero_no_crash(self):                      # AC-06
        r = solve_qpoint(inp(rs=0.0))
        self.assertAlmostEqual(r.id_q, 1e-2, places=12)
        self.assertEqual(r.vgs_q, 0.0)
        self.assertAlmostEqual(r.vds, -4.0, places=9)
        self.assertIn("W03", r.warnings); self.assertIn("W01", r.warnings)
    def test_vds_peak_rs_16k(self):                       # AC-07
        self.assertAlmostEqual(solve_qpoint(inp(rs=16000.0)).vds, 8.8, places=9)
    def test_rd_zero_does_not_crash(self):                # Review Focus 6
        self.assertEqual(saturation_current_limit(inp(rd=0.0)), float("inf"))
        r = solve_qpoint(inp(rd=0.0))
        self.assertEqual(r.vd, 16.0)
    def test_saturation_limit(self):
        self.assertAlmostEqual(saturation_current_limit(inp()), 4e-3, places=12)
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เขียน `src/self_bias.py`** — อัลกอริทึม:

```
vg = 0
if rs == 0: id_q = idss ; warnings += ("W03",)
else: k = rs/|vp| ; a = k²·idss ; b = -(2k·idss + 1) ; c = idss
      roots = รากของ a·x² + b·x + c (มาก→น้อย)
      valid = [x for x in roots if x >= -1e-15 and -x·rs >= vp - 1e-12]
      id_q = min(valid) ; rejected_ids = roots ที่ไม่อยู่ใน valid
      valid ว่าง → ValueError("ไม่พบรากที่อยู่ในช่วง VP ≤ VGS ≤ 0")
vgs_q = -id_q·rs ; vs = id_q·rs ; vd = vdd - id_q·rd ; vds = vd - vs
vds_sat = vgs_q - vp
region = "Cutoff" ถ้า id_q <= 1e-12 ; "Saturation" ถ้า vds >= vds_sat - 1e-9 ; ไม่งั้น "Ohmic"
warnings += ("W01",) เมื่อ region == "Ohmic" ; += ("W02",) เมื่อ region == "Cutoff"
```

- [ ] **Step 4: test ผ่าน + commit** → `feat: add self-bias solver with region check`

---

### Task 5: RS sweep + ขอบเขต region

**Files:** Modify `src/self_bias.py`; Test `tests/test_self_bias.py` (เพิ่ม class)

**Interfaces:**
- `@dataclass(frozen=True) class SweepPoint: rs; id_q; vgs_q; vds (float); region: str`
- `rs_sweep(inp: CircuitInputs, rs_max: float = 50e3, step: float = 0.5e3) -> list[SweepPoint]` — เริ่ม `rs = 0` ถึง `rs_max` รวมปลาย (101 จุด)
- `find_rs_boundary(inp: CircuitInputs, rs_max: float = 50e3) -> float | None` — bisection แม่น ≤ 1 Ω; `None` เมื่อไม่มีจุดเปลี่ยน

- [ ] **Step 1: เขียน test**

```python
class TestSweep(unittest.TestCase):
    def test_sweep_shape_and_monotonic(self):
        pts = rs_sweep(inp(), rs_max=50e3, step=0.5e3)
        self.assertEqual(len(pts), 101)
        self.assertEqual(pts[0].rs, 0.0)
        self.assertTrue(all(a.id_q >= b.id_q for a, b in zip(pts, pts[1:])))
    def test_boundary_735_ohm(self):                      # AC-08
        self.assertAlmostEqual(find_rs_boundary(inp()), 735.09, delta=1.0)
    def test_no_boundary_when_limit_above_idss(self):
        self.assertIsNone(find_rs_boundary(inp(rd=1000.0, idss=5e-3)))
    def test_region_flips(self):
        pts = rs_sweep(inp(), rs_max=50e3, step=0.5e3)
        self.assertEqual(pts[0].region, "Ohmic")
        self.assertEqual([p.region for p in pts if p.rs >= 1000.0][0], "Saturation")
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เพิ่มฟังก์ชันใน `src/self_bias.py`** — `rs_sweep` ใช้ `round(i * step, 9)` กัน floating error; `find_rs_boundary`: `limit = saturation_current_limit(inp)`; ถ้า `limit >= inp.idss` หรือ `limit <= 0` → `None`; ไม่งั้น bisection บน `rs ∈ [0, rs_max]` เทียบ `solve_qpoint(...).id_q` กับ `limit` วน 60 รอบ

- [ ] **Step 4: test ผ่าน + commit** → `feat: add RS sweep and region boundary detection`

---

### Task 6: `src/report.py` — จัดรูปข้อความสำหรับ template

**Files:** Create `src/report.py`, `tests/test_report.py`

**Interfaces:**
- `REGION_TH: dict[str, str]` — `{"Saturation": "อิ่มตัว (Saturation)", "Ohmic": "โอห์มิก — แบบจำลองไม่ครอบคลุม (Ohmic)", "Cutoff": "ตัด (Cutoff)"}`
- `warning_text(code: str, inp: CircuitInputs, result: BiasResult) -> str` — ขึ้นต้นด้วยรหัส + ชื่อพารามิเตอร์ (design §10)
- `@dataclass(frozen=True) class ReportView: idq; vgsq; vds; vds_sat; vd; vg; vs; consistency; region_th; region_raw: str; inputs: dict[str, str]; warnings: tuple[str, ...]; sweep_summary: str; boundary: str | None`
- `build_view(inp: CircuitInputs, result: BiasResult, sweep: list[SweepPoint], boundary: float | None) -> ReportView`

- [ ] **Step 1: เขียน test**

```python
import unittest
from src.params import CircuitInputs
from src.self_bias import solve_qpoint, rs_sweep, find_rs_boundary
from src.report import build_view, warning_text, REGION_TH

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
def inp(**kw): return CircuitInputs(**{**BASE, **kw})
def view(**kw):
    i = inp(**kw); return build_view(i, solve_qpoint(i), rs_sweep(i), find_rs_boundary(i))

class TestReport(unittest.TestCase):
    def test_formatted_values(self):
        v = view()
        self.assertEqual(v.idq, "0.515328 mA")
        self.assertEqual(v.vgsq, "-6.183933 V")
        self.assertEqual(v.vds, "8.785411 V")
        self.assertEqual(v.vds_sat, "1.816067 V")
        self.assertEqual(v.vd, "14.969344 V")
        self.assertEqual(v.vg, "0.000000 V")
        self.assertEqual(v.vs, "6.183933 V")
        self.assertEqual(v.region_raw, "Saturation")
        self.assertEqual(v.region_th, REGION_TH["Saturation"])
        self.assertEqual(v.warnings, ())
        self.assertIn("735", v.boundary or "")
    def test_ohmic_warning_text(self):                    # W01
        msg = warning_text("W01", inp(rs=500.0), solve_qpoint(inp(rs=500.0)))
        self.assertIn("W01", msg); self.assertIn("อิ่มตัว", msg)
    def test_rs_zero_warning_text(self):                  # W03
        msg = warning_text("W03", inp(rs=0.0), solve_qpoint(inp(rs=0.0)))
        self.assertIn("RS = 0", msg)
    def test_no_boundary_summary(self):                   # W05
        v = view(rd=1000.0, idss=5e-3)
        self.assertIsNone(v.boundary)
        self.assertIn("W05", " ".join(v.warnings))
    def test_consistency_is_zero(self):
        self.assertEqual(view().consistency, "0.000000 V")
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เขียน `src/report.py`** — ใช้ `units.format_*` เท่านั้น; `consistency = format_voltage(result.vds - (result.vd - result.vs))`; `inputs` เป็น dict ของข้อความที่ตีความแล้ว (`{"VDD": "16.000000 V", "RD": "2.000 kΩ", ...}`); `sweep_summary` เป็นข้อความสรุป 3–4 บรรทัด (จุดแรก, จุดสุดท้าย, ค่า RS ที่ region เปลี่ยน) **ห้ามคำนวณสมการใหม่**

- [ ] **Step 4: test ผ่าน + commit** → `feat: add report view model and Thai warnings`

---

### Task 7: `src/plot.py` — Figure 3 ภาพ + PNG bytes

**Files:** Create `src/plot.py`, `tests/test_plot.py`

**Interfaces:**
- `build_circuit_figure(inp, result) -> Figure` · `build_transfer_figure(inp, result, curve) -> Figure` · `build_sweep_figure(inp, sweep, boundary) -> Figure`
- `png_data_uri(fig) -> str` — คืน `"data:image/png;base64,…"` และ `plt.close(fig)` ให้ในตัว
- `save_figures(figs: dict[str, Figure], out_dir: Path) -> list[Path]` — เขียน `circuit.png`, `transfer_curve.png`, `sweep.png` แล้วปิด figure
- ต้องมี `_LOCK = threading.Lock()` ครอบการสร้าง/บันทึก figure (Flask dev server ทำงานหลาย thread)

- [ ] **Step 1: เขียน test**

```python
import base64, tempfile, unittest
from pathlib import Path
from src.params import CircuitInputs
from src.jfet_model import transfer_curve
from src.self_bias import solve_qpoint, rs_sweep, find_rs_boundary
from src.plot import build_circuit_figure, build_transfer_figure, build_sweep_figure, png_data_uri, save_figures

BASE = dict(vdd=16.0, rd=2000.0, rs=12000.0, rg=1e6, idss=1e-2, vp=-8.0)
PNG_MAGIC = b"\x89PNG"

class TestPlot(unittest.TestCase):
    def test_data_uri_is_real_png(self):                 # Review Focus 7
        i = CircuitInputs(**BASE); r = solve_qpoint(i)
        uri = png_data_uri(build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)))
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertTrue(base64.b64decode(uri.split(",", 1)[1]).startswith(PNG_MAGIC))
    def test_all_three_figures_build(self):
        i = CircuitInputs(**BASE); r = solve_qpoint(i)
        for fig in (build_circuit_figure(i, r),
                    build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)),
                    build_sweep_figure(i, rs_sweep(i), find_rs_boundary(i))):
            self.assertTrue(png_data_uri(fig).startswith("data:image/png;base64,"))
    def test_save_figures_writes_files(self):
        i = CircuitInputs(**BASE); r = solve_qpoint(i)
        figs = {"circuit": build_circuit_figure(i, r),
                "transfer_curve": build_transfer_figure(i, r, transfer_curve(i.idss, i.vp)),
                "sweep": build_sweep_figure(i, rs_sweep(i), find_rs_boundary(i))}
        with tempfile.TemporaryDirectory() as d:
            paths = save_figures(figs, Path(d))
            self.assertEqual(len(paths), 3)
            self.assertTrue(all(p.exists() and p.stat().st_size > 5000 for p in paths))
    def test_rs_zero_still_plots(self):                  # Review Focus 3
        i = CircuitInputs(**{**BASE, "rs": 0.0}); r = solve_qpoint(i)
        self.assertTrue(png_data_uri(build_sweep_figure(i, rs_sweep(i), None)).startswith("data:image"))
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เขียน `src/plot.py`** — บรรทัดแรก `import matplotlib; matplotlib.use("Agg")`; แต่ละ `build_*` คืน `Figure` ขนาดเหมาะกับหน้าเว็บ (`figsize` วงจร (6.4, 4.4), กราฟ (6.4, 4.4)) เนื้อหา:
  - วงจร: `Line2D`/`Rectangle`/`Polygon` วาด +VDD → RD → drain, channel, gate arrow ชี้เข้า channel (N-channel), RS ลงกราวด์, RG จาก gate ลงกราวด์, ป้ายค่าจริงจาก `result`/`inp`
  - transfer: Shockley curve (mA vs V), เส้น self-bias `VGS = -ID·RS` (2 จุด), จุด Q + annotate, แกน `VGS [V]` / `ID [mA]`
  - sweep: `ID [mA]` vs `RS [kΩ]` แยกสีตาม region, เส้นตั้งที่ boundary + ป้าย, จุดของ RS ที่กรอก

- [ ] **Step 4: test ผ่าน + commit** → `feat: add schematic and curve figures`

---

### Task 8: `app.py` — Flask routes + sticky 400

**Files:** Create `app.py`, `tests/test_web.py` · Modify `src/report.py` (ถ้าจำเป็น)

**Interfaces:**
- Consumes: `params.from_form`, `self_bias.*`, `report.build_view`, `plot.*`
- Produces: `app` (Flask instance, import ได้โดยไม่เปิด server) · `create_app() -> Flask` สำหรับ test
- Route: `GET /` → 200 ฟอร์มพร้อมค่าตั้งต้น (`vdd=16, rd=2 kΩ, rs=12 kΩ, rg=1 MΩ, idss=10 mA, vp=−8`); `POST /calculate` → 200/400

- [ ] **Step 1: เขียน test** — `tests/test_web.py`

```python
import base64, unittest
from pathlib import Path
from app import create_app

FORM = {"vdd": "16", "rd": "2", "rs": "12", "rg": "1", "idss": "10", "vp": "-8",
        "rd_unit": "kΩ", "rs_unit": "kΩ", "rg_unit": "MΩ", "idss_unit": "mA"}

class TestWeb(unittest.TestCase):
    def setUp(self):
        self.app = create_app(); self.c = self.app.test_client()
    def test_index_ok(self):
        r = self.c.get("/"); self.assertEqual(r.status_code, 200)
        self.assertIn("VDD", r.get_data(as_text=True))
    def test_calculate_ok(self):                          # AC-13
        r = self.c.post("/calculate", data=FORM)
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        for token in ["0.515328 mA", "-6.183933 V", "8.785411 V", "อิ่มตัว", "735"]:
            self.assertIn(token, html)
        self.assertEqual(html.count("data:image/png;base64,"), 3)
        self.assertTrue(Path("outputs/circuit.png").exists())
    def test_png_in_page_decodes(self):                   # Review Focus 7
        html = self.c.post("/calculate", data=FORM).get_data(as_text=True)
        chunk = html.split("data:image/png;base64,", 1)[1].split('"', 1)[0]
        self.assertTrue(base64.b64decode(chunk).startswith(b"\x89PNG"))
    def test_bad_vp_is_400_with_sticky_form(self):        # AC-09, AC-14
        r = self.c.post("/calculate", data={**FORM, "vp": "8"})
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 400)
        self.assertIn("VP", html)
        self.assertIn('value="16"', html)
        self.assertIn('value="12"', html)
    def test_unknown_unit_is_400(self):                   # Review Focus 1
        r = self.c.post("/calculate", data={**FORM, "rd_unit": "k"})
        self.assertEqual(r.status_code, 400)
    def test_typed_suffix_shows_hint(self):               # Review Focus 2
        r = self.c.post("/calculate", data={**FORM, "rd": "2k"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("dropdown", r.get_data(as_text=True))
    def test_rs_zero_is_200_with_warning(self):           # AC-17
        r = self.c.post("/calculate", data={**FORM, "rs": "0"})
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("W03", html); self.assertIn("W01", html)
    def test_rd_zero_no_server_error(self):               # Review Focus 6
        self.assertEqual(self.c.post("/calculate", data={**FORM, "rd": "0"}).status_code, 200)
    def test_no_js_no_cdn(self):                          # AC-15
        for url, payload in (("/", None), ("/calculate", FORM)):
            html = (self.c.get(url) if payload is None else
                    self.c.post(url, data=payload)).get_data(as_text=True)
            self.assertNotIn("<script", html.lower())
            self.assertNotIn("http://", html); self.assertNotIn("https://", html)
```

- [ ] **Step 2: รันให้เห็นว่า FAIL** → `ImportError: cannot import name 'create_app' from 'app'`

- [ ] **Step 3: เขียน `app.py`**

`create_app()`: `app = Flask(__name__)`; route `/` render `index.html` ด้วยค่าเริ่มต้น (dict `DEFAULTS`); route `/calculate` (methods `POST`): `params.from_form(request.form)` → `ValidationError` → `render_template("index.html", form=request.form, errors=e.messages, view=None), 400`; สำเร็จ → คำนวณ → `build_view` → 3 figure → `png_data_uri` → `save_figures(..., Path("outputs"))` → `render_template(..., 200)`; ใส่ `@app.errorhandler(500)` ที่คืนหน้าไทย (ไม่โชว์ traceback) ; `if __name__ == "__main__": app.run(debug=False)`

- [ ] **Step 4: test ผ่าน + commit** → `feat: add Flask routes with sticky validation`

---

### Task 9: `templates/index.html` + `static/style.css`

**Files:** Create `templates/index.html`, `static/style.css` · Modify `tests/test_web.py`

**Interfaces:** template รับ `form` (dict ค่าดิบ + `*_unit`), `errors: list[str]`, `view: ReportView | None`, `images: dict[str, str] | None`

- [ ] **Step 1: เขียน test เพิ่ม** — AC-16, AC-18, defaults

```python
    def test_unit_equivalence(self):                      # AC-16
        a = self.c.post("/calculate", data=FORM).get_data(as_text=True)
        b = self.c.post("/calculate", data={**FORM, "rd": "2000", "rd_unit": "Ω"}).get_data(as_text=True)
        self.assertEqual(a.count("0.515328 mA"), b.count("0.515328 mA"))
        self.assertIn("0.515328 mA", b)
    def test_defaults_prefilled(self):
        html = self.c.get("/").get_data(as_text=True)
        for token in ['value="16"', 'value="12"', 'value="10"', 'value="-8"']:
            self.assertIn(token, html)
    def test_stylesheet_has_breakpoints(self):            # AC-18
        css = Path("static/style.css").read_text(encoding="utf-8")
        self.assertIn("min-width: 900px", css); self.assertIn("@media", css)
```

- [ ] **Step 2: รันให้เห็นว่า FAIL**

- [ ] **Step 3: เขียน template + CSS**

`index.html`: `<form method="post" action="/calculate">` — ช่อง `vdd` (input + `<span>V</span>`), `rd/rs/rg` (input + `<select name="rd_unit">` มี `Ω/kΩ/MΩ`, เลือกค่าจาก `form`), `idss` (input + `<select name="idss_unit">` `mA/A`), `vp` (input + `V`); ปุ่ม `คำนวณ`; ถ้ามี `errors` แสดง `<div class="error" role="alert">` ทีละบรรทัด; ถ้ามี `view` แสดงตารางค่าครบ (IDQ, VGSQ, VDS, VDS(sat), VD, VG, VS, Region, consistency), กล่อง warning (ถ้ามี), และ `<img src="{{ images.circuit }}" alt="วงจร...">` 3 ภาพพร้อม `<figcaption>`; ค่าทุกค่าอ้าง `view.*` (ห้าม hardcode) ; `<label for>` ครบทุกช่อง
`style.css`: CSS variable, ไม่มี `@import`/`url(http…)`, `@media (min-width: 900px)` → 2 คอลัมน์ (ฟอร์ม | ผลลัพธ์), ตารางเลื่อนได้, `<img>` `max-width: 100%`

- [ ] **Step 4: test ผ่าน + commit** → `feat: add form template and responsive styles`

---

### Task 10: เอกสาร + รันจริง + หลักฐาน

**Files:** Modify `README.md`, `docs/validation.md` · Create `outputs/*.png`

- [ ] **Step 1: `README.md`** — วิธีติดตั้ง (`.venv` + `pip install -r requirements.txt`), วิธีรันเว็บ + URL, ตัวอย่าง Input/Output (คัดลอกจากผลจริง), Model limits ตาม design §13, หมายเหตุว่าไม่มี JS/CDN และ `RG` ไม่มีผล DC

- [ ] **Step 2: รันเซิร์ฟเวอร์จริง แล้วทดสอบด้วยมือ**

```powershell
.venv\Scripts\python app.py
```
เปิด http://127.0.0.1:5000/ → กด "คำนวณ" ด้วยค่าตั้งต้น → ต้องเห็น IDQ = 0.515328 mA, VGSQ = −6.183933 V, VDS = 8.785411 V, VDS(sat) = 1.816067 V, region อิ่มตัว, ไม่มี warning, ภาพ 3 ภาพขึ้นครบ
จากนั้นลอง: RS = 0 (ควรได้ warning W03+W01), VP = 8 (ควรได้ 400 + ค่าคงค้าง), RS = 0.5 kΩ (ควรได้ Ohmic + W01)

- [ ] **Step 3: เติม `docs/validation.md`** — J1 (VGS=0 → 10 mA), J3 (VGS=−2 V → 5.625 mA), J4 (RS=12k → ค่า Step 2), J5 (RS=0.5k → Ohmic+W01), J6 (VP=8 → 400 + ข้อความ) โดย Observed คัดจากหน้าจอจริง/ผลรันจริง, Expected คำนวณมือ (แสดงการแทนค่าอย่างน้อย 1 กรณี Transfer + 1 กรณี Self-bias + อธิบายการเลือกราก)

- [ ] **Step 4: รันเทสต์ทั้งชุด + ตรวจไฟล์แปลกปลอม**

```powershell
.venv\Scripts\python -m unittest discover -s tests -t . -v
git status --short
```
Expected: OK ทั้งหมด; ไม่มี `__pycache__`/`.venv`/`*.pyc` ใน status

- [ ] **Step 5: commit** → `docs: add README and validation evidence`

---

## Self-Review

- **Spec coverage:** §5 หน่วย → Task 1; §6 input/sticky → Task 2, 8, 9; §7 output 11 รายการ + HTTP semantics → Task 6, 7, 8, 9; §8 สมการ → Task 3, 4; §9 region → Task 4; §10 warning → Task 6; §11 ไฟล์/โมดูล → Task 1–9 ตรงชื่อ; §12 AC-01…AC-18 → Task 2 (AC-10), 3 (AC-02..04), 4 (AC-01/05/06/07), 5 (AC-08), 7 (AC-12), 8 (AC-09/11/13/14/15/17), 9 (AC-16/18); §13 edge cases → Task 2/4/7
- **เปลี่ยนจาก CLI → Flask:** `src/cli.py` ถูกตัดออก, เข้าแทนด้วย `app.py` + `templates/` + `static/`; domain modules (`units/params/jfet_model/self_bias/report/plot`) ไม่เปลี่ยนสัญญา ยกเว้น `units` ที่เปลี่ยนจาก parse suffix → `to_si(unit)` ตาม dropdown
- **Type consistency:** `CircuitInputs` (SI) ใช้ทุก task; `warnings` เป็นรหัสใน `BiasResult` แล้วแปลงเป็นข้อความที่ `report.warning_text`; `region` ใช้ token อังกฤษ 3 ค่าตรงกัน; template รับ `ReportView` เท่านั้น
- **Proportion:** ยาวกว่า spec เพราะมี test assertions ครบทุก AC (ใช้เป็นหลักฐาน Rubric) — ตั้งใจ
