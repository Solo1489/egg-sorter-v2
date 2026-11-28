---
tags: [egg-sorter, lite, threejs, 3d-model]
created: 2026-11-15
updated: 2026-11-26
type: project
---
[[2026-11-15]]

# Egg — เครื่องคัดแยกไข่อัตโนมัติ Lite

**Lite คือแบบหลักที่ใช้สร้างเครื่องจริง** (ผู้ใช้ 2026-11-26) และเป็นโปรเจ็กต์จบวิศวกรรมคอมพิวเตอร์: ถาดป้อน 2 เลน → ตู้ AI 2 เลน (กล้องตรวจไข่ร้าว) → walking beam 7 สถานี (ชั่งที่สถานี 5) → ถาด เสีย / A / B ผังตัว L ~1,200 ฟอง/ชม. ถาดป้อนเลนละ 10 ฟอง (รวม 20) ร่อง V ถาดออกใบละ 20 ฟอง รางแท่งคู่ (L19–L20) ฐานแผ่นอะคริลิก + ชั้นวางถาดคานเหล็กกล่องบนเสาพิมพ์ (L21) เครื่องกว้าง ~0.65 ม. ลึก ~0.81 ม. ค่าของ ~12,900–18,400 บาท ค่ากลาง ~15,630 (2026-11-29 ดู [specs/lite-bom.xlsx](specs/lite-bom.xlsx))

- แบบที่ล็อกแล้ว: [specs/lite-single-lane.md](specs/lite-single-lane.md) (L1–L18)
- แผนสร้างเครื่องจริง: [Plan/Project-Plan.md](Plan/Project-Plan.md)
- โมเดล 3D: `lite/3d-spec/` (สเปก) + `lite/web3d/` (เว็บดูโมเดล) ใช้ตรวจขนาด ตำแหน่ง และจังหวะกลไกก่อนสร้างของจริง

## โครงสร้าง

| โฟลเดอร์ | เนื้อหา |
| --- | --- |
| `Plan/` | [Project-Plan.md](Plan/Project-Plan.md) แผนและเช็คลิสต์สร้างเครื่องจริง (อ่านก่อนเริ่มงานทุกครั้ง) |
| `lite/3d-spec/` | สเปกโมเดล 3D ของเครื่อง **Lite** (ตู้ AI 2 เลน + walking beam 7 สถานี + ถาด เสีย / A / B ผังตัว L) สร้างจาก [specs/lite-single-lane.md](specs/lite-single-lane.md) แยกจาก v2 (git tag `v2`) ดู [lite/3d-spec/README.md](lite/3d-spec/README.md) |
| `lite/web3d/` | เว็บโมเดล 3D ของ Lite (copy จาก `web3d/` + tween ตาม `motion.speed`, กลุ่มซ้อน `motion.parent` สำหรับคาน walking beam, ตัดคำสั่งซ้ำใน playlist) อ่านสเปกจาก `lite/3d-spec/` |
| `lite/ui/` | `mockup.html` ร่างหน้าจอ UI ของเครื่อง |
| `specs/` | เอกสารออกแบบ: สเปก Lite, BOM [specs/lite-bom.xlsx](specs/lite-bom.xlsx), v3 (พักไว้) และเอกสารของ v2 (ดูรายการด้านล่าง) |
| `dev-notes/` | [Timeline-Current.md](dev-notes/Timeline-Current.md) บันทึกประวัติงานเครื่อง Lite 5 รายการล่าสุด (เขียนเมื่อผู้ใช้สั่ง "บันทึกประวัติ") · รายการที่เก่ากว่าย้ายไป [Timeline-Archive.md](dev-notes/Timeline-Archive.md) |
| `Video/` | คลิปเครื่องคัดไข่ในตลาดที่ใช้อ้างอิง |
| `.venv/` | Python venv ของโปรเจ็กต์ (numpy + matplotlib) สำหรับ `tools/*.py` ไม่เก็บใน git |
| `3d-spec/`, `web3d/` | โมเดลของรุ่น v2 (ดูหัวข้อ "รุ่นก่อนหน้า") |

## วิธีรัน (Lite)

```
cd lite/3d-spec/tools
../../../.venv/Scripts/python gen.py
../../../.venv/Scripts/python anim.py
../../../.venv/Scripts/python check.py
../../../.venv/Scripts/python render.py
cd ../../web3d
npm install
npm run dev      # เปิดเว็บ (เล่น demo_playlist อัตโนมัติ)
npm run verify   # self-check สเปก + เทียบตำแหน่ง mesh และ timeline แอนิเมชันกับสเปก (ไม่ต้องเปิดเบราว์เซอร์)
```

หลังแก้ `lite/3d-spec/tools/gen.py` ให้รัน `gen.py` → `anim.py` → `check.py` → `render.py` ตามลำดับ แล้วรัน `npm run verify`

ตัวเลือกใน URL สำหรับตรวจงาน เช่น `?program=L_A&t=19.1` (หยุดที่เวลานั้น), `?state=beam.lift:UP,beam.shift:FWD`, `?devices=1&ghost=1` ป้ายเลขอุปกรณ์ SV/E, `?device=SV5` ซูมไปที่อุปกรณ์, `?table=750` โต๊ะอ้างอิงลึก 75 ซม. (`750,back` ชิดหลังเครื่อง), `?view=front|side|top|iso`, `?focus=x,y,z&zoom=3`, `?states=1` (ป้ายสถานะกลไก), `?ui=0` (ซ่อนแผงควบคุม) ดูรายการเต็มที่ต้น `lite/web3d/src/main.js` · **โหมดโฟกัส:** ปุ่ม "โฟกัส" มุมขวาบน หรือกด `F` ซ่อนกล่องรายละเอียดมุมซ้ายล่าง + แผงตั้งค่าพร้อมกัน (จำสถานะในเบราว์เซอร์ ; ปุ่มเป็นสีแดงถ้ามีผลตรวจไม่ผ่าน)

## AI Agent Rules

1. `lite/3d-spec/` เป็นแหล่งข้อมูลเดียวของโมเดล Lite และ **อ่านอย่างเดียว** ห้ามแก้จากฝั่ง `lite/web3d/` ถ้าสเปกผิดให้แจ้งผู้ใช้ (`parts.json` / `animation.json` แก้ผ่าน `lite/3d-spec/tools/*.py` เท่านั้น)
2. ห้าม hardcode ขนาดหรือตำแหน่งชิ้นส่วนในโค้ด ทุกค่าต้องมาจาก `lite/3d-spec/*.json`
3. อ่าน `lite/3d-spec/README.md` ก่อนแก้โค้ดที่เกี่ยวกับพิกัด รูปทรง กลุ่มที่ขยับได้ หรือแอนิเมชัน
4. ไปขั้นถัดไปเมื่อ `check.py` และ `npm run verify` ผ่านเท่านั้น ถ้าไม่ผ่านให้หยุดแล้วแจ้งผู้ใช้ (`BUILD_THROUGH_MODULE` ใน `lite/web3d/src/config.js` ตอนนี้เป็น `display` คือสร้างครบทุกโมดูลแล้ว)
5. ห้ามแก้ `3d-spec/` และ `web3d/` ของ v2 (L10)
6. งานสร้างเครื่องจริง (ซื้อของ ทดลอง firmware AI ประกอบ) เดินตาม [Plan/Project-Plan.md](Plan/Project-Plan.md) · ถ้าผลวัดจากของจริงขัดกับสเปก ให้ flag ผู้ใช้ก่อนแก้สเปกหรือโมเดล

## รุ่นอื่นและงานออกแบบที่พักไว้

- [specs/v3-single-track-weighing.md](specs/v3-single-track-weighing.md) — **v3 (พักไว้เป็นรุ่นขยาย):** ตรวจ 2 เลนขนาน → รางชั่งเดี่ยวแบบหยุดเป็นจังหวะ ใช้ load cell 2 ตัว ทางออก เสีย/A/B/C (ล็อก 2026-11-22 D1–D12: walking beam ทีละ 1 ช่อง + ตัว L + ไข่นอกช่วงไป C · ช่วงน้ำหนัก A/B/C ยังไม่กำหนด)

### รุ่นก่อนหน้า: v2 (git tag `v2`)

เว็บโมเดล 3D ของเครื่องคัดแยกไข่ v2 (ถาดป้อน → ตู้ AI → กล่องชั่ง → ถาด เสีย / A / B) สร้างจากสเปกใน `3d-spec/` ส่วนที่ใช้ต่อใน Lite (ถาดป้อน, escapement, ลูกกลิ้ง, ตู้ AI, กล้อง, ไฟ, K0, แท่นชั่ง) copy ไปไว้ใน `lite/` แล้ว (L2, L10)

| โฟลเดอร์ | เนื้อหา |
| --- | --- |
| `3d-spec/` | สเปกของโมเดล v2: `README.md`, `parts.json`, `animation.json`, `preview.png`, `tools/` (สคริปต์ Python ที่สร้างและตรวจไฟล์) |
| `web3d/` | เว็บ Vite + vanilla JS + Three.js ที่อ่านสเปก v2 แล้วสร้างโมเดล |

วิธีรัน v2: `cd web3d && npm install && npm run dev | npm run verify` (URL เช่น `?program=F_good_A&t=6.6&ghost=1`, `?state=insert.A:OUT`) หลังแก้ `3d-spec/tools/gen.py` ให้รัน `gen.py` → `anim.py` → `check.py` → `render.py` แล้ว `npm run verify` · ตอนสร้าง v2 ใช้กฎสร้างทีละโมดูล (base → input → ai → scale → output → display) ผ่าน `BUILD_THROUGH_MODULE` ใน `web3d/src/config.js`

> 📦 Archived: งานออกแบบ 2 รายการด้านล่างเป็นของ v2 ไม่ได้ใช้ใน Lite (Lite ตัดทางลาดไข่เสีย, K2 และแอ่งปลายรางของ v2 ออกตาม L2) — 2026-11-26
> - [specs/reject-ramp-redesign.md](specs/reject-ramp-redesign.md) — บาน F1 ยาวบานพับซ้าย + ทางลาดไข่เสีย + ย้าย load cell / K2 / ราง (ล็อกแบบ 2026-11-16) ต้องอ่านก่อนแก้ `3d-spec/tools/*.py`
> - [specs/curved-guide-wall.md](specs/curved-guide-wall.md) — ผนังโค้งนำไข่แทนครีบเฉียงในแอ่งปลายรางทั้ง 3 ราง (ร่าง 2026-11-17 รอตอบคำถาม Q1–Q4)
