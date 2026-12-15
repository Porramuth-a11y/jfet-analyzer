# design.md — JFET DC Analyzer (Lab 05)

> สถานะ: **อนุมัติแล้ว (Approved)** · ผู้เขียนร่วม: นักศึกษา (เจ้าของโจทย์) + AI (ผู้ช่วยตรวจ)
> โจทย์/ขอบเขต/เงื่อนไขต้นทางเป็นของนักศึกษา — AI ช่วยจัดโครงสร้างและชี้จุดที่ขัดกัน

## 1. Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าต้องตรวจสอบวงจร **N-channel JFET Self-Bias (DC)** ว่าจุดทำงาน (Q-point)
สอดคล้องกับ Transfer Characteristic ของ Shockley หรือไม่ และวงจรอยู่ในบริเวณ Saturation จริงหรือไม่
โปรแกรมนี้รับพารามิเตอร์วงจรและอุปกรณ์ แล้วแก้สมการหาจุดตัด (Q-point) พร้อมพลอตกราฟ Shockley,
ภาพวงจร, ตารางแรงดันทุกโหนด และผลของการเปลี่ยน `RS` เพื่อให้เห็นขอบเขตการทำงานของวงจรอย่างเป็นรูปธรรม

**โจทย์อ้างอิง (ตัวอย่างที่ต้องได้ผลตรง):** `VDD=16 V, RD=2 kΩ, RG=1 MΩ, RS=12 kΩ, IDSS=10 mA, VP=−8 V`

## 2. ผู้ใช้และเป้าหมาย

- **ผู้ใช้:** นักศึกษา/ผู้สอนที่ต้องการตรวจ bias ของ JFET 1 ตัวแบบ DC
- **เป้าหมาย:** ได้ค่า `IDQ, VGSQ, VDS, VDS(sat), VD, VG, VS, Region` + กราฟ 3 ภาพ จากคำสั่งเดียว
- **วัดความสำเร็จ:** ผลตรงกับ AC ใน §12 ทุกข้อ, ใส่ค่าผิดแล้วได้ข้อความไทย ไม่มี traceback

### 2.1 Functional Requirements (FR)

- **FR-01 (DC Transfer Characteristic):** รับ `IDSS` (`mA | A`) และ `VP < 0` (`V`) เพื่อคำนวณกระแส `ID` ตามสมการ Shockley ในช่วง `VP ≤ VGS ≤ 0` (คืน `0` เมื่อ `VGS ≤ VP`) และสร้างข้อมูลกราฟ Transfer Curve พร้อมหน่วย (`outputs/transfer_curve.png`)
- **FR-02 (DC Self-Bias Q-Point & Region):** รับ `VDD`, `RD`, `RS`, `RG`, `IDSS`, `VP` แก้สมการหาจุดทำงานที่อยู่ในช่วง `VP ≤ VGS ≤ 0` แล้วแสดง `IDQ` (`mA`), `VGSQ`, `VDS`, `VDS(sat)`, `VD`, `VG`, `VS` (`V`), Operating Region (`Saturation` / `Ohmic` / `Cutoff`) และภาพวงจร (`outputs/circuit.png`)
- **FR-03 (RS Sweep & Region Boundary):** สแกนค่า `RS` (`0–50 kΩ`, step `0.5 kΩ`) เพื่อหาจุดเปลี่ยน Region (`RS_crit`) และแสดงผลเป็นกราฟ (`outputs/sweep.png`)
- **FR-04 (Validation & Warning):** ตรวจความถูกต้องของตัวเลข ช่วงค่า และหน่วย หากไม่ถูกต้องให้คืน HTTP 400 พร้อมข้อความภาษาไทยและคงค่าเดิมในฟอร์ม; หากเข้าสู่ `Ohmic`, `Cutoff`, `RS = 0` หรือค่าตัวต้านทานเล็กผิดปกติให้แสดง Warning (`W01–W05`) โดยไม่อ้างผลสำเร็จปกติ

### 2.2 Non-functional Requirements (NFR)

- **NFR-01 (ระบบหน่วยและความสอดคล้อง):** แปลงอินพุตทุกช่องเป็น SI (`V`, `A`, `Ω`) จุดเดียวที่ `params.from_form()` ห้ามนำค่าคนละหน่วยมาคำนวณปนกัน และแสดงหน่วยกำกับทุกค่าผลลัพธ์และแกนกราฟ
- **NFR-02 (Offline, Responsive และความเสถียร):** หน้าเว็บไม่มี JavaScript และไม่มีลิงก์ CDN/ฟอนต์ภายนอก ใช้งานได้แบบ offline, แสดงผล 1 คอลัมน์บนมือถือ / 2 คอลัมน์เมื่อกว้าง `≥ 900 px` และไม่เกิด traceback เมื่อกรอกค่าผิดพลาด

## 3. ขอบเขต / Non-goals

| อยู่ในขอบเขต | ไม่อยู่ในขอบเขต (Non-goals) |
|---|---|
| N-channel JFET 1 ตัว, DC, Shockley model | P-channel, MOSFET, BJT |
| Self-bias (gate ต่อกราวด์ผ่าน RG) | Fixed bias / voltage-divider bias / source feedback หลายตัวต้านทาน |
| Transfer curve + Q-point + RS sweep | AC analysis, gm, gain, input/output impedance |
| Validation + Warning ภาษาไทย | สมการ triode/ohmic (รายงานเป็น Warning เท่านั้น) |
| หน้าเว็บ Flask: ฟอร์มกรอกค่า + ตารางผล + ภาพวงจร/กราฟ PNG | JavaScript, GUI desktop, ฐานข้อมูล, ngspice, CDN/ฟอนต์ภายนอก |

## 4. ทางเลือกที่พิจารณา (Approaches)

| ทาง | สรุป | แลกกับ | สถานะ |
|---|---|---|---|
| **A** CLI + matplotlib (3 panel) | 1 คำสั่ง → PNG เดียว: วงจร + Shockley/Q-point + RS sweep | ต้องพิมพ์ suffix เอง, ไม่มี UI ให้เลือกหน่วย | ไม่เลือก (เจ้าของโปรเจกต์เปลี่ยนเป็นหน้าเว็บ) |
| **B** CLI → รายงาน HTML (static) | ไฟล์ HTML สวย ๆ ต่อการรัน 1 ครั้ง | กรอกค่าใหม่ไม่ได้ถ้าไม่รันใหม่ | ไม่เลือก |
| **C** Flask web app + matplotlib PNG | ฟอร์ม + dropdown หน่วยต่อช่อง, error คืนหน้าเดิม (HTTP 400, ค่าคงค้าง), ภาพ 3 ภาพฝังในหน้า | ต้องมี Flask, งานเพิ่ม ~1–2 ชม., ต้องอธิบายวิธีรันเว็บใน README | **เลือก** |

**เหตุผลที่เลือก C:** ตรง Requirement เรื่องการเปลี่ยนหน่วย (dropdown ตรงกับความต้องการกว่า CLI),
ผู้ใช้เห็นวงจร + กราฟ + ค่าพร้อมกันในหน้าเดียว และใช้แบบแผนที่คุ้นเคยจากโปรเจกต์ BJT
(POST ฟอร์ม → validate → คืนหน้าเดิมพร้อมค่าที่กรอก) ใบงานอนุญาตให้เลือกวิธีนำเสนอเอง (ไม่บังคับ Flask)

## 5. ระบบหน่วย (Units)

- **ภายในโปรแกรม: SI ทั้งหมด** — V, A, Ω (แปลงตอนรับเข้า/แสดงผลเท่านั้น)
- ฟอร์มเว็บ: แต่ละช่องมี **dropdown หน่วย** — แรงดัน `V`, กระแส `mA | A`, ความต้านทาน `Ω | kΩ | MΩ`
- ผู้ใช้กรอกตัวเลขล้วน + เลือกหน่วย → เซิร์ฟเวอร์คูณตัวคูณแล้วเก็บเป็น SI
- แสดงผล: กระแสเป็น **mA**, แรงดันเป็น **V**, ความต้านทานเป็น **Ω / kΩ** พร้อม **echo หน่วยที่ตีความกลับให้เห็น**
- ห้ามผสมหน่วยในสมการเดียว — การแปลงเกิดที่ชั้นรับเข้า (`params.from_form()`) จุดเดียว

## 6. Input Contract

| ช่องในฟอร์ม | หน่วย (dropdown) | กติกา validation | ตัวอย่างค่าผิด → ข้อความ |
|---|---|---|---|
| `vdd` VDD | `V` | จำนวนจริงจำกัด, `VDD > 0` | `0` → "VDD ต้องมากกว่า 0 V" |
| `rd` RD | `Ω / kΩ / MΩ` | `RD ≥ 0` | ติดลบ → "RD ต้องไม่ติดลบ" |
| `rs` RS | `Ω / kΩ / MΩ` | `RS ≥ 0` (รวม 0 = special case) | ติดลบ → "RS ต้องไม่ติดลบ" |
| `rg` RG | `Ω / kΩ / MΩ` | `RG > 0` | `0` → "RG ต้องมากกว่า 0 Ω (gate ต้องมีทางอ้างอิงกราวด์)" |
| `idss` IDSS | `mA / A` | `IDSS > 0` | `0` → "IDSS ต้องมากกว่า 0 mA" |
| `vp` VP | `V` | **`VP < 0` เท่านั้น** (VP = VGS(off)) | `8` → "VP ของ N-channel JFET ต้องเป็นค่าลบ เช่น −8 V (คุณกรอก 8)" |
| `vgs` VGS (ฟอร์ม Transfer แยก `POST /transfer`) | `V` | จำนวนจริงจำกัด, **`VGS ≤ 0`** | `1` → "VGS ของ N-channel JFET ต้องไม่เกิน 0 V" |
| ทุกช่อง | — | ว่าง / ไม่ใช่ตัวเลข / `nan` / `inf` | "กรุณากรอกตัวเลขในช่อง {ชื่อ ช่อง}" |
| ทุก dropdown | — | หน่วยนอกลิสต์ (เช่น แก้ HTML เอง) | "หน่วย '{x}' ไม่รองรับสำหรับ {ชื่อ}" |

**ฟอร์มต้องคงค่าที่ผู้ใช้กรอกและหน่วยที่เลือกไว้เมื่อเกิด error (sticky form)** — ห้ามล้างค่า

**Sanity warning (ไม่บล็อกการคำนวณ):** `RD < 10 Ω` หรือ `RS < 1 Ω` ขณะที่ค่าอื่นเป็น kΩ → เตือนว่า "ค่านี้น้อยผิดปกติหรือไม่ (ต้องการ 2 = 2 kΩ หรือไม่?)"

**หมายเหตุที่ต้องบอกผู้ใช้:** `RG` ไม่มีผลต่อ DC bias เพราะ `IG ≈ 0` → `VG = 0 V` เสมอ (RG มีผลเฉพาะ input impedance)

## 7. Output Contract

| ลำดับ | สิ่งที่แสดง | หน่วย/รูปแบบ |
|---|---|---|
| 1 | สรุปพารามิเตอร์ที่ตีความแล้ว (echo หน่วย) | V, Ω, mA |
| 2 | **IDQ** | mA (6 ตำแหน่ง) |
| 3 | **VGSQ** | V |
| 4 | **VDS**, **VDS(sat) = VGSQ − VP** | V |
| 5 | **VD, VG, VS** | V (VG = 0.000000) |
| 6 | **Region** | `Saturation (อิ่มตัว)` / `Ohmic (ไม่ผ่านเงื่อนไข)` / `Cutoff (ตัด)` |
| 7 | ตรวจความสอดคล้อง `VDS = VD − VS` | แสดงผลต่าง (ต้อง ≈ 0) |
| 8 | **Warning list** (ถ้ามี) | ภาษาไทย ระบุชื่อพารามิเตอร์ |
| 9 | **RS sweep table/กราฟ (0–50 kΩ)** + จุดเปลี่ยน Region | kΩ, mA, V |
| 10 | **ภาพ 3 ภาพ**: ภาพวงจร, Shockley + Q-point, ID–RS sweep | PNG ฝังในหน้าเป็น `data:` URI (ไม่ต้องมี JS) |
| 11 | ปุ่ม/ลิงก์ "คำนวณใหม่" กลับไปฟอร์ม | — |

**HTTP semantics**

| กรณี | Status | เนื้อหา |
|---|---|---|
| `GET /` | 200 | ฟอร์มเปล่า (ค่าตั้งต้น = โจทย์ตัวอย่าง `VDD=16V, RD=2k, RG=1M, RS=12k, IDSS=10mA, VP=−8V`) |
| `POST /calculate` ถูกต้อง | 200 | หน้าเดิม + ผลลัพธ์ครบ 11 รายการ |
| `POST /calculate` ผิดกติกา | **400** | หน้าเดิม + กล่อง error ภาษาไทย + ค่าที่กรอกคงอยู่ (ห้าม traceback) |
| ค่าที่ทำให้ Warning (ไม่ผิดกติกา) | 200 | หน้าเดิม + กล่อง warning (ไม่ใช่ error) |
| ทุกครั้งที่คำนวณสำเร็จ | — | เขียน PNG 3 ภาพลง `outputs/circuit.png`, `outputs/transfer_curve.png`, `outputs/sweep.png` (หลักฐานส่งงาน) |

**ข้อบังคับหน้าจอ:** ไม่มี JavaScript, ไม่มี CDN/ฟอนต์ภายนอก, responsive 1 คอลัมน์บนมือถือ / 2 คอลัมน์เมื่อกว้าง ≥ 900px

## 8. สมการอ้างอิง (Reference equations)

```text
Shockley (VP < 0)      ID = IDSS · (1 − VGS/VP)² ,  ใช้เมื่อ VP ≤ VGS ≤ 0
Cutoff                 VGS ≤ VP  → ID = 0
Self-bias              VG = 0 , VS = ID·RS , VGS = −ID·RS
Node voltages          VD = VDD − ID·RD , VDS = VDD − ID·(RD + RS)
Q-point                แก้  ID = IDSS(1 + ID·RS/VP)²  → รากที่ต้องได้: VP ≤ −ID·RS ≤ 0
Saturation check       VDS ≥ VGS − VP
Boundary (ลดรูป)       VDS ≥ VGS − VP  ⇔  ID ≤ (VDD + VP)/RD   [VP ติดลบ → VDD − |VP|]
RS ที่จุดเปลี่ยน       RS_crit = ค่า RS ที่ ID = (VDD + VP)/RD ; ถ้า IDSS ≤ ค่าขอบ → ohmic ทุก RS
```

## 9. Operating Region logic

| เงื่อนไข | Region | การรายงาน |
|---|---|---|
| `ID ≈ 0` (≤ 1e-12 A) | Cutoff | Warning "อุปกรณ์ตัด (ID ≈ 0)" |
| `VDS ≥ VGS − VP` และ `VP ≤ VGS ≤ 0` | Saturation | ปกติ (ไม่มี warning) |
| `VDS < VGS − VP` | Ohmic | **Warning "แบบจำลอง Shockley ใช้ไม่ได้ (ohmic)"** |
| `VGS > 0` (เกิดไม่ได้ใน self-bias แต่ตรวจไว้) | นอกขอบเขต | Error "VGS > 0 อยู่นอกขอบเขต Lab" |

## 10. Warning / Error catalog (ข้อความภาษาไทย)

| รหัส | เมื่อไร | ข้อความ |
|---|---|---|
| E01 | จำนวนไม่ถูกต้อง/ว่าง | "กรุณากรอกตัวเลขที่ถูกต้องสำหรับ {ชื่อ} เช่น {ตัวอย่าง}" |
| E02 | ผิดช่วง | ตามตาราง §6 |
| E03 | หน่วยไม่รู้จัก | "หน่วย '{x}' ไม่รู้จัก …" |
| W01 | Ohmic | "Q-point อยู่นอกบริเวณอิ่มตัว (VDS = x V < VDS(sat) = y V) — แบบจำลอง Shockley ไม่ครอบคลุมกรณีนี้" |
| W02 | Cutoff | "กระแส IDQ ≈ 0 — อุปกรณ์อยู่ในบริเวณตัด" |
| W03 | RS = 0 | "RS = 0 → ไม่มี self-bias (VGS = 0) โปรแกรมใช้ ID = IDSS โดยตรง" |
| W04 | RD/RS เล็กผิดปกติ | "ค่า {ชื่อ} = x Ω น้อยผิดปกติ … (ต้องการ 2k = 2 kΩ หรือไม่?)" |
| W05 | ไม่มีจุดเปลี่ยน region ในช่วง sweep | "ในช่วง RS 0–50 kΩ วงจรอยู่ใน {region} ตลอด (ขอบเขตที่ RS_crit = x kΩ อยู่นอกช่วง)" |

## 11. Architecture / Data Flow

```mermaid
flowchart LR
    A[POST /calculate<br/>form + dropdown unit] --> B["params.from_form()<br/>unit → SI"]
    B --> C{validate}
    C -- ผิด --> X["HTTP 400 + หน้าเดิม<br/>ข้อความไทย + ค่าคงค้าง"]
    C -- ผ่าน --> D[jfet_model.transfer_current]
    D --> E[transfer_curve<br/>VGS: VP..0]
    E --> F[self_bias.solve_qpoint<br/>valid root + region]
    F --> G[rs_sweep 0-50k<br/>หาขอบ region]
    G --> H[report: ข้อความ + warning]
    G --> I[plot: 3 PNG figures]
    H --> O[templates/index.html]
    I --> O
    I --> P["outputs/circuit.png<br/>outputs/transfer_curve.png<br/>outputs/sweep.png"]
    O --> R[HTTP 200 หน้าเดิม + ผล]
```

| ไฟล์ | หน้าที่ | รับ → คืน |
|---|---|---|
| `src/units.py` | ตัวคูณหน่วย + format | `("kΩ", 2)` → `2000.0` ; `0.000515` → `"0.515328 mA"` |
| `src/params.py` | dataclass + `from_form()` + validation ไทย | `dict[str,str]` ฟอร์ม → `CircuitInputs` / `ValidationError` |
| `src/jfet_model.py` | Shockley transfer อย่างเดียว | `(IDSS, VP, VGS)` → `ID` ; `(IDSS, VP, n)` → curve |
| `src/self_bias.py` | แก้ Q-point, ตรวจ region, sweep | `CircuitInputs` → `BiasResult` |
| `src/report.py` | ข้อความ + warning text | `BiasResult` → `str` / `list[str]` |
| `src/plot.py` | 3 ภาพแยก: วงจร + Shockley/Q-point + RS sweep | `BiasResult, curve, sweep` → `Figure` / `bytes` / `Path` |
| `app.py` | Flask routes `/` และ `/calculate` | `request` → HTML + status |
| `templates/index.html` | ฟอร์ม + ผลลัพธ์ (sticky) | — |
| `static/style.css` | responsive 1/2 คอลัมน์, ไม่มี CDN | — |
| `tests/test_*.py` | unittest ปิด AC ทุกข้อ (ใช้ `app.test_client()`) | — |

**กฎ:** สมการวิศวกรรมอยู่ที่ `jfet_model.py` / `self_bias.py` เท่านั้น — `app.py`, `report.py`, `plot.py` ห้ามคำนวณค่าวิศวกรรมเอง

## 12. Acceptance Criteria

| ID | Input | Expected (±1e-6 สัมพัทธ์) |
|---|---|---|
| AC-01 | `VDD=16V RD=2k RG=1M RS=12k IDSS=10mA VP=-8V` | IDQ=**0.515328** mA, VGSQ=**−6.183933** V, VS=**6.183933** V, VD=**14.969344** V, VG=0 V, VDS=**8.785411** V, VDS(sat)=**1.816067** V, Region=Saturation |
| AC-02 | Transfer `VGS=0` | ID = IDSS = 10.000000 mA |
| AC-03 | Transfer `VGS=VP` | ID = 0 mA |
| AC-04 | Transfer `VGS=−4 V` | ID = 2.500000 mA |
| AC-05 | `RS=500` (0.5 kΩ) | Region=Ohmic + **W01**, VDS=3.8665 < VDS(sat)=5.5733 |
| AC-06 | `RS=0` | ไม่ crash: ID=10 mA, VDS=−4 V, **W03 + W01** |
| AC-07 | `RS=16k` | VDS=8.8000 V (ค่าสูงสุดของช่วง sweep) |
| AC-08 | sweep 0–50 kΩ | ตรวจพบ `RS_crit = 0.73509 kΩ` และรายงาน |
| AC-09 | `VP=8` | HTTP 400 + ข้อความ E02 (ห้ามคำนวณต่อ) |
| AC-10 | `VP=0`, `IDSS=0`, `RG=0`, `VDD=0` | HTTP 400 + ข้อความตาม §6 |
| AC-11 | `IDSS=abc`, `VDD=""`, `RS=2x` | HTTP 400 + E01/E03 ไม่มี traceback |
| AC-12 | คำนวณ AC-01 สำเร็จ | มีไฟล์ `outputs/circuit.png`, `outputs/transfer_curve.png`, `outputs/sweep.png` ครบ 3 ภาพ + แกนมีหน่วย (mA, V) |
| AC-13 | `POST /calculate` ด้วย AC-01 | 200, หน้า HTML มีค่าครบ 11 รายการ + ภาพ 3 ภาพ (`<img src="data:image/png;base64,`) |
| AC-14 | `POST /calculate` ด้วย `VP=8` | 400, `text/html`, มีคำว่า "VP", ฟอร์มยังแสดงค่า `16`, `2`, `12`, `1`, `10` (sticky) |
| AC-15 | หน้า `GET /` และหน้า 400/200 | ไม่มี `<script` และไม่มีลิงก์ภายนอก (`http://`, `https://`, `cdn`) ใน HTML |
| AC-16 | `RD` = `2` หน่วย `kΩ` เทียบกับ `2000` หน่วย `Ω` | ผลลัพธ์เหมือนกันทุกค่า |
| AC-17 | `RS` = `0` หน่วย `Ω` | 200 + W03 + W01 (ไม่ใช่ 400) |
| AC-18 | `static/style.css` | มี `@media` ที่ `min-width: 900px` (2 คอลัมน์) และ `max-width` สำหรับมือถือ |
| AC-19 | `POST /transfer` ด้วย `t_idss=8 mA, t_vp=-4 V, t_vgs=-2 V` (และ `t_vgs=1`) | `t_vgs=-2` คืน 200 + แสดง `ID = 2.000000 mA`; `t_vgs=1` คืน 400 + E02 + sticky |

## 13. Edge cases & Model limits

- **RS = 0:** สมการ degenerates (ไม่มีรากให้แก้) → `ID = IDSS`, `VGS = 0`, แล้วตรวจ region ต่อ
- **RD = 0:** อนุญาต → `VD = VDD` (drain ต่อตรง) ; `VDS = VDD − ID·RS`
- **IDSS ต่ำมาก / RS สูงมาก:** ID → 0 → ตรวจ Cutoff ตาม §9
- **VDD < |VP|:** ขอบ saturation เป็นลบ → วงจร ohmic ทุก RS → W01/W05
- **ตัวเลขใหญ่ผิดปกติ (เช่น VDD=1e12):** ต้องไม่ overflow/ไม่ค้าง → ยอมรับได้แต่แสดงในรูป scientific
- **Model limits ที่ต้องเขียนใน README:** ไม่คิด breakdown, ไม่คิด gate current, ไม่คิดอุณหภูมิ/การกระจายของ IDSS, ไม่แก้สมการ triode

## 14. แผนตรวจสอบ (map ไป `docs/validation.md`)

| validation Case | ตรงกับ AC | ต้องจด |
|---|---|---|
| J1 (VGS=0) | AC-02 | Expected 10 mA ← คำนวณมือ |
| J3 (VGS=−2 V) | AC-04 (ปรับเป็น −2 ได้) | แทนค่า Shockley ทีละขั้น |
| J4 (RS=12k) | AC-01 | แทนค่า self-bias + อธิบายการเลือกราก (ราก 0.86245 ถูกทิ้งเพราะ VGS=−10.3494 < VP) |
| J5 (RS=0.5k) | AC-05 | แสดงว่า VDS < VDS(sat) → Warning |
| J6 (VP=8) | AC-09 | แสดงข้อความ error ที่ได้จริง |

## 15. Approval

- [x] `Design reviewed and approved by me` — เหตุผล: โครงสร้างแยกชั้น Input Validation (`units.py`, `params.py`), แบบจำลองทางวิศวกรรม (`jfet_model.py`, `self_bias.py`), การแสดงผล (`report.py`, `plot.py`) และเว็บ (`app.py`) ชัดเจน ไม่นำสมการไปปนในชั้น UI และครอบคลุม Acceptance Criteria ทั้ง 18 ข้อครบถ้วน
- [x] ยืนยันขอบเขต RS sweep: 0–50 kΩ, step 0.5 kΩ (101 จุด)
- [x] เปลี่ยนการนำเสนอจาก CLI เป็น **หน้าเว็บ Flask** (เจ้าของโปรเจกต์สั่งเมื่อ 2026-12-15)
- [x] ใช้ **dropdown หน่วยต่อช่อง** แทนการพิมพ์ suffix (`V`, `mA/A`, `Ω/kΩ/MΩ`)
- [x] กราฟ/ภาพวงจรเป็น **PNG จาก matplotlib** ฝังในหน้าเป็น `data:` URI
- [x] **ไม่มี JavaScript และไม่มี CDN** — ทำงาน offline ได้
