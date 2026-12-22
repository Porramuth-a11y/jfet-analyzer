# jfet-analyzer

Lab 05 · Individual JFET Project — ENG29 2121 (ภาค 2/2569)

เว็บแอป (Flask) สำหรับวิเคราะห์ **N-channel JFET self-bias** แบบ DC
ด้วยแบบจำลอง Shockley: รับพารามิเตอร์วงจรผ่านฟอร์ม แล้วแสดงจุดทำงาน Q-point,
ช่วงการทำงาน (Saturation / Ohmic / Cutoff), คำเตือนภาษาไทย
และภาพ 3 ภาพ (วงจร, Shockley transfer + Q, ผลของการเปลี่ยน RS)

## เทคโนโลยี

- Python 3.15 + Flask + matplotlib
- ภายในใช้ SI ทั้งหมด (V, A, Ω) — แปลงหน่วยที่ชั้นรับเข้า/แสดงผลเท่านั้น
- **ไม่มี JavaScript และไม่มี CDN/ฟอนต์ภายนอก** → เปิดได้แบบ offline
- Responsive: 1 คอลัมน์บนมือถือ, 2 คอลัมน์เมื่อหน้าจอกว้าง ≥ 900 px

## วิธีติดตั้ง

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## วิธีรัน

```powershell
.venv\Scripts\python app.py
```

แล้วเปิดเบราว์เซอร์ที่ <http://127.0.0.1:5050/>

(ค่าเริ่มต้นใช้พอร์ต 5050 — เปลี่ยนได้ด้วย `$env:PORT=8080` ก่อนรัน)

## วิธีใช้

1. กรอกตัวเลขในแต่ละช่อง แล้วเลือก **หน่วย** จาก dropdown
   (แรงดัน `V`, กระแส `mA | A`, ความต้านทาน `Ω | kΩ | MΩ`)
2. กด **คำนวณ** → เห็นค่าจุดทำงาน, กราฟ และคำเตือนในหน้าเดียว
3. ค่าที่กรอกจะคงอยู่เสมอ แม้กรอกผิด (ฟอร์มไม่ล้างค่าเมื่อเกิด error)

> **หมายเหตุ:** `RG` ไม่มีผลต่อ DC bias เพราะ `IG ≈ 0` ทำให้ `VG = 0 V` เสมอ
> (RG มีผลเฉพาะ input impedance ใน AC)

## ตัวอย่าง Input (ค่าตั้งต้น = โจทย์ตัวอย่าง)

| พารามิเตอร์ | ค่า | หน่วย |
|---|---|---|
| VDD | 16 | V |
| RD | 2 | kΩ |
| RS | 12 | kΩ |
| RG | 1 | MΩ |
| IDSS | 10 | mA |
| VP | −8 | V |

## ตัวอย่าง Output (จากโจทย์ตัวอย่าง)

```text
Operating Region: อิ่มตัว (Saturation)

IDQ        = 0.515328 mA
VGSQ       = -6.183933 V
VDS        =  8.785411 V
VDS(sat)   =  1.816067 V
VD         = 14.969344 V
VG         =  0.000000 V
VS         =  6.183933 V

จุดเปลี่ยน Ohmic → Saturation ที่ RS ≈ 735.09 Ω
```

## การทดสอบ

```powershell
.venv\Scripts\python -m unittest discover -s tests -t . -v
```

ใช้ `stdlib unittest` เท่านั้น (ไม่ใช้ pytest) — test ครอบคลุมถึงสมการ,
validation, HTTP 400 + sticky form, การฝังภาพ PNG และการไม่มี JS/CDN

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── app.py              # Flask routes: GET / และ POST /calculate
├── templates/
│   └── index.html      # ฟอร์ม + ผลลัพธ์ (แสดงผลเท่านั้น)
├── static/
│   └── style.css       # responsive, ไม่มี CDN
├── src/
│   ├── units.py        # แปลงหน่วย dropdown → SI + format
│   ├── params.py       # CircuitInputs + validation ภาษาไทย
│   ├── jfet_model.py   # Shockley transfer
│   ├── self_bias.py    # แก้ Q-point, ตรวจ region, RS sweep
│   ├── report.py       # จัดรูปข้อความ + warning
│   └── plot.py         # วงจร + กราฟ 3 ภาพ (matplotlib Agg)
├── tests/              # unittest ทุกโมดูล + test_web.py
├── docs/
│   ├── ideas.md        # ความคิดก่อนใช้ AI + AI Review
│   ├── design.md       # Requirements, Acceptance Criteria, Data Flow
│   └── validation.md   # ตารางตรวจผลกับสมการอ้างอิง
└── outputs/            # PNG ที่โปรแกรมสร้าง (หลักฐานการส่งงาน)
```

## ข้อจำกัดของแบบจำลอง (Model limits)

- ใช้ได้กับ **N-channel JFET, DC, self-bias** เท่านั้น (ไม่ใช่ P-channel/MOSFET/BJT)
- สมการ Shockley `ID = IDSS(1 − VGS/VP)²` ใช้ได้เมื่อ `VP ≤ VGS ≤ 0` และ `VP < 0`
- โปรแกรม **ไม่แก้สมการบริเวณโอห์มมิก (triode)** — ถ้า Q-point ตกในบริเวณนี้
  จะรายงานเป็น **คำเตือน W01** ว่าคำตอบอยู่นอกขอบเขตของแบบจำลอง
- `RS = 0` เป็นกรณีพิเศษ: ไม่มี self-bias → ใช้ `ID = IDSS`, `VGS = 0`
  (รายงาน W03 และมักได้ W01 ด้วย)
- พิกัด RS sweep: 0–50 kΩ, step 0.5 kΩ (101 จุด) หาขอบเขต region ด้วย bisection
- `VDS(sat) = VGS − VP` และ `ID(max, saturation) = (VDD + VP)/RD`
