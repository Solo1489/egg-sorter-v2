---
tags: [egg-sorter, lite, threejs, 3d-model]
created: 2026-11-15
updated: 2026-12-16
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
| `lite/3d-spec/` | สเปกโมเดล 3D ของเครื่อง **Lite** (ตู้ AI 2 เลน + walking beam 7 สถานี + ถาด เสีย / A / B ผังตัว L) สร้างจาก [specs/lite-single-lane.md](specs/lite-single-lane.md) ดู [lite/3d-spec/README.md](lite/3d-spec/README.md) |
| `lite/web3d/` | เว็บโมเดล 3D ของ Lite (Vite + Three.js, tween ตาม `motion.speed`, กลุ่มซ้อน `motion.parent` สำหรับคาน walking beam, ตัดคำสั่งซ้ำใน playlist) อ่านสเปกจาก `lite/3d-spec/` |
| `lite/ui/` | `mockup.html` ร่างหน้าจอ UI ของเครื่อง |
| `specs/` | เอกสารออกแบบ: สเปก Lite และ BOM [specs/lite-bom.xlsx](specs/lite-bom.xlsx) |
| `dev-notes/` | [Timeline-Current.md](dev-notes/Timeline-Current.md) บันทึกประวัติงานเครื่อง Lite 5 รายการล่าสุด (เขียนเมื่อผู้ใช้สั่ง "บันทึกประวัติ") · รายการที่เก่ากว่าย้ายไป [Timeline-Archive.md](dev-notes/Timeline-Archive.md) |
| `Video/` | คลิปเครื่องคัดไข่ในตลาดที่ใช้อ้างอิง |
| `.venv/` | Python venv ของโปรเจ็กต์ (numpy + matplotlib) สำหรับ `tools/*.py` ไม่เก็บใน git |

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
npm run ui-shot  # ถ่ายภาพ lite/ui/mockup.html (800×480 ธีมสว่าง) เป็นภาพบนจอในโมเดล ; รันใหม่หลังแก้ mockup
```

หลังแก้ `lite/3d-spec/tools/gen.py` ให้รัน `gen.py` → `anim.py` → `check.py` → `render.py` ตามลำดับ แล้วรัน `npm run verify`

ตัวเลือกใน URL สำหรับตรวจงาน เช่น `?program=L_A&t=19.1` (หยุดที่เวลานั้น), `?state=beam.lift:UP,beam.shift:FWD`, `?devices=1&ghost=1` ป้ายเลขอุปกรณ์ SV/E, `?device=SV5` ซูมไปที่อุปกรณ์, `?table=750` โต๊ะอ้างอิงลึก 75 ซม. (`750,back` ชิดหลังเครื่อง), `?view=front|side|top|iso`, `?focus=x,y,z&zoom=3`, `?states=1` (ป้ายสถานะกลไก), `?ui=0` (ซ่อนแผงควบคุม) ดูรายการเต็มที่ต้น `lite/web3d/src/main.js` · **โหมดโฟกัส:** ปุ่ม "โฟกัส" มุมขวาบน หรือกด `F` ซ่อนกล่องรายละเอียดมุมซ้ายล่าง + แผงตั้งค่าพร้อมกัน (จำสถานะในเบราว์เซอร์ ; ปุ่มเป็นสีแดงถ้ามีผลตรวจไม่ผ่าน)

## AI Agent Rules

1. `lite/3d-spec/` เป็นแหล่งข้อมูลเดียวของโมเดล Lite และ **อ่านอย่างเดียว** ห้ามแก้จากฝั่ง `lite/web3d/` ถ้าสเปกผิดให้แจ้งผู้ใช้ (`parts.json` / `animation.json` แก้ผ่าน `lite/3d-spec/tools/*.py` เท่านั้น)
2. ห้าม hardcode ขนาดหรือตำแหน่งชิ้นส่วนในโค้ด ทุกค่าต้องมาจาก `lite/3d-spec/*.json`
3. อ่าน `lite/3d-spec/README.md` ก่อนแก้โค้ดที่เกี่ยวกับพิกัด รูปทรง กลุ่มที่ขยับได้ หรือแอนิเมชัน
4. ไปขั้นถัดไปเมื่อ `check.py` และ `npm run verify` ผ่านเท่านั้น ถ้าไม่ผ่านให้หยุดแล้วแจ้งผู้ใช้ (`BUILD_THROUGH_MODULE` ใน `lite/web3d/src/config.js` ตอนนี้เป็น `display` คือสร้างครบทุกโมดูลแล้ว)
5. โมเดล v2 (`3d-spec/`, `web3d/`) และเอกสาร v2/v3 ถูกลบออกจาก working tree แล้ว (2026-12-16) ถ้าต้องดูให้เปิดจาก git tag `v2` หรือประวัติ git ห้ามนำกลับมาโดยไม่ได้รับคำสั่ง
6. งานสร้างเครื่องจริง (ซื้อของ ทดลอง firmware AI ประกอบ) เดินตาม [Plan/Project-Plan.md](Plan/Project-Plan.md) · ถ้าผลวัดจากของจริงขัดกับสเปก ให้ flag ผู้ใช้ก่อนแก้สเปกหรือโมเดล

## รุ่นอื่น (ลบแล้ว)

> 📦 Archived: ลบโมเดล v2 (`3d-spec/`, `web3d/`), สเปก v3 (`specs/v3-single-track-weighing.md`) และเอกสารออกแบบของ v2 (`specs/reject-ramp-redesign.md`, `specs/curved-guide-wall.md`) ออกจากโปรเจ็กต์ เพราะใช้ Lite เป็นโมเดลเดียว — 2026-12-16
> - v2 ทั้งชุดดูได้จาก git tag `v2` (`git checkout v2 -- 3d-spec web3d`)
> - ไฟล์ที่ลบทั้งหมดยังอยู่ในประวัติ git ก่อน commit ที่ลบ
