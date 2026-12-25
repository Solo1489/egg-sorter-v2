"""Generate 3D spec (parts.json) for the egg sorter Lite: AI 2 lanes + คานส่งไข่ 7 stations + trays reject / A / B.
สเปกการออกแบบ: ../../../specs/lite-single-lane.md (L1–L15 ฉบับแก้ครั้งที่ 3)

เขียนทุกชิ้นใน "กรอบสร้าง" (ดู frame.py): x = ทิศไข่ไหลผ่านเลน AI (หน้า → หลังเครื่อง), y = ไปทางซ้ายของคนหน้าเครื่อง
แล้วแปลงเป็นพิกัดสเปก (x = ซ้าย → ขวา, y = หน้า → หลัง) ตอนเขียนไฟล์ ; ตู้ AI 2 เลนใช้ค่าของ v2 ที่ผ่าน check.py แล้ว
"""
import os, sys
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json, math
import frame

t = lambda d: math.tan(math.radians(d))
s = lambda d: math.sin(math.radians(d))
c = lambda d: math.cos(math.radians(d))
R1 = lambda v: round(v, 1)

EGG_B, EGG_L = 48.0, 65.0                 # ไข่ออกแบบ (เบอร์ 0 ถึงราว 80 g + เผื่อ)
EGG_MIN_B, EGG_MIN_L = 41.0, 53.0         # ไข่เล็กสุดที่ต้องผ่านเครื่อง (ราวเบอร์ 5 ; ค่าประมาณ รอวัดของจริง) ใช้กำหนดความลึกร่อง V (L20)
r = EGG_B / 2
# แกน y (กรอบสร้าง): ผนังขวา y 0–5 | เลน R (ขวา) | ผนังกลาง | เลน L (ซ้าย) | ผนังซ้าย — เท่ากับเลนหน้า/หลังของ v2
LANE_W, DIV_W = 74.0, 5.0
LANE_Y = {"R": (5.0, 5.0 + LANE_W), "L": (5.0 + LANE_W + DIV_W, 5.0 + 2 * LANE_W + DIV_W)}
LANE = {k: (a + b) / 2 for k, (a, b) in LANE_Y.items()}          # R 42, L 121
Y_DIV = (LANE_Y["R"][1], LANE_Y["L"][0])
Y_IN = LANE_Y["L"][1]
YB = Y_IN + 5.0                                                    # 163 = ขอบซ้ายตัวเครื่องส่วน AI
assert abs(YB - frame.OFF) < 1e-9, "frame.OFF ต้องเท่ากับ YB"
Y_MID = (Y_DIV[0] + Y_DIV[1]) / 2
POSTS = {"r": (0, 5), "m": Y_DIV, "l": (Y_IN, YB)}
SPAN = LANE_W / 2 - 3
ROLLER_L = LANE_W - 3
LNAME = {"R": "ขวา", "L": "ซ้าย"}

parts, groups = [], []

def add(p):
    for k in ("min", "max", "center", "pivot"):
        if k in p:
            p[k] = [R1(v) for v in p[k]]
    if "points" in p:
        p["points"] = [[R1(a), R1(b)] for a, b in p["points"]]
    if "extrude" in p:
        p["extrude"] = [R1(v) for v in p["extrude"]]
    parts.append(p)
    return p["id"]

def box(id, mod, name, mn, mx, mat, **kw):
    return add(dict(id=id, module=mod, name=name, shape="box", min=list(mn), max=list(mx), material=mat, **kw))

def cyl(id, mod, name, center, rad, L, axis, mat, **kw):
    return add(dict(id=id, module=mod, name=name, shape="cylinder", center=list(center), radius=rad, length=L, axis=axis, material=mat, **kw))

def prism(id, mod, name, plane, pts, ext, mat, **kw):
    return add(dict(id=id, module=mod, name=name, shape="prism", plane=plane, points=[list(p) for p in pts], extrude=list(ext), material=mat, **kw))

def servo(id, mod, name, shaft, side, length_dir=+1, out=-1):
    """MG90S แกนเพลาตาม y ; side = (y0, y1) ; ตัว 22.8 (x) × 12.2 (z) ; out = −1 แกนโผล่ที่ y0 ชี้ −y / +1 โผล่ที่ y1 ชี้ +y
    สร้างตัว servo + หูยึดสกรู 2 ข้าง (.tabs) + บ่าแกนเฟือง (.boss) ที่แกนจริง"""
    sx, _, sz = shaft
    x0, x1 = (sx - 6, sx + 16.8) if length_dir > 0 else (sx - 16.8, sx + 6)
    bid = box(id, mod, name, (x0, side[0], sz - 6.1), (x1, side[1], sz + 6.1), "servo")
    face = side[0] if out < 0 else side[1]
    ty = (face + 4.0, face + 6.5) if out < 0 else (face - 6.5, face - 4.0)
    box(f"{id}.tabs", mod, "หูยึดสกรู servo (2 ข้าง)", (x0 - 4.85, ty[0], sz - 6.1), (x1 + 4.85, ty[1], sz + 6.1), "servo")
    by = (face - 1.0, face) if out < 0 else (face, face + 1.0)
    cyl(f"{id}.boss", mod, "บ่าแกนเฟือง servo (แกนหมุน)", (sx, sum(by) / 2, sz), 2.4, 1.0, "y", "servo_horn")
    return bid

SRV_BEAM = (40.7, 19.7, 42.9)                          # servo คาน TD-8120MG 20 kg (2026-11-29 แทน DS3218 ; ขนาดยังใช้ของ DS3218 ตัว 40×20×40.5 รอวัดตัวจริง ≈ MG996R เดิม ต่างกัน < 1 มม. จึงคงขนาดกล่องเดิม)

def group(id, part_ids, motion, name):
    groups.append(dict(id=id, name=name, parts=part_ids, motion=motion))

materials = {
    "base":           {"color": "#d9dde2", "opacity": 1.0, "roughness": 0.8},
    "acrylic_clear":  {"color": "#dbe8f2", "opacity": 0.28, "roughness": 0.05, "note": "อะคริลิกใส"},
    "acrylic_black":  {"color": "#1c1d22", "opacity": 0.45, "roughness": 0.2, "note": "อะคริลิกดำทึบ (โปร่งแสงในโมเดลเพื่อให้เห็นข้างใน)"},
    "acrylic_white":  {"color": "#f1f2f4", "opacity": 1.0, "roughness": 0.5},
    "acrylic_cut":    {"color": "#e07b39", "opacity": 1.0, "roughness": 0.4, "note": "ชิ้นกลไกอะคริลิกตัดเลเซอร์ (สีส้มทึบ) — แทนชิ้นพิมพ์ 3D ตามนโยบายพิมพ์น้อยที่สุด"},
    "servo_horn":     {"color": "#f4f4f2", "opacity": 1.0, "roughness": 0.6, "note": "แขน servo ที่แถมมากับ servo"},
    "cradle":         {"color": "#f4f1e6", "opacity": 1.0, "roughness": 0.6, "note": "แท่นพักไข่พิมพ์ 3D (PETG ขาว)"},
    "petg":           {"color": "#4fb3a5", "opacity": 1.0, "roughness": 0.55, "note": "ชิ้นกลไกพิมพ์ 3D PETG (L17 ปรับ 2026-11-27: ผู้ใช้มีเครื่องพิมพ์ SPARKX i7 พิมพ์ตามเหมาะสม)"},
    "beam":           {"color": "#2fa4d9", "opacity": 0.85, "roughness": 0.4, "note": "คานส่งไข่ (อะคริลิก/อะลูมิเนียม)"},
    "silicone":       {"color": "#8f969e", "opacity": 1.0, "roughness": 0.9, "note": "ลูกกลิ้งหุ้มยาง"},
    "metal":          {"color": "#b8bcc2", "opacity": 1.0, "metalness": 0.8, "roughness": 0.3},
    "load_cell":      {"color": "#c9cdd2", "opacity": 1.0, "metalness": 0.7, "roughness": 0.35},
    "servo":          {"color": "#26282e", "opacity": 1.0, "roughness": 0.5},
    "motor":          {"color": "#c7a76b", "opacity": 1.0, "metalness": 0.6, "roughness": 0.4},
    "pcb_green":      {"color": "#1f6f3a", "opacity": 1.0, "roughness": 0.6},
    "pcb_blue":       {"color": "#1d4fa0", "opacity": 1.0, "roughness": 0.6},
    "pcb_black":      {"color": "#202020", "opacity": 1.0, "roughness": 0.6},
    "pcb_red":        {"color": "#b3261e", "opacity": 1.0, "roughness": 0.6, "note": "แผ่นปริ้นหัวเซนเซอร์ IR โมดูล 4 ช่อง (สีแดงตามของจริง)"},
    "pcb_perfboard":  {"color": "#b87333", "opacity": 1.0, "metalness": 0.5, "roughness": 0.45, "note": "แผ่นปริ้นอเนกประสงค์ที่บัดกรีเอง (แผงไฟ servo ; ผู้ใช้ 2026-12-20 สีทองแดง แยกจากโมดูลสำเร็จรูป)"},
    "psu":            {"color": "#9ea3a8", "opacity": 1.0, "metalness": 0.6, "roughness": 0.4},
    "sensor":         {"color": "#111111", "opacity": 1.0, "roughness": 0.6},
    "ir_led":         {"color": "#dfe6ee", "opacity": 0.9, "roughness": 0.15, "note": "หลอด LED IR 5 มม. ใส (ตัวส่ง)"},
    "led":            {"color": "#ffffff", "opacity": 1.0, "emissive": "#fff6e0", "emissiveIntensity": 1.5},
    "screen_body":    {"color": "#0d0d0f", "opacity": 1.0, "roughness": 0.3},
    "screen_face":    {"color": "#123a6b", "opacity": 1.0, "emissive": "#1e5aa8", "emissiveIntensity": 0.6},
    "button_red":     {"color": "#d32f2f", "opacity": 1.0, "emissive": "#ff3b30", "emissiveIntensity": 0.4},
    "estop_red":      {"color": "#c62828", "opacity": 1.0, "roughness": 0.35, "note": "หัวเห็ด E-STOP ไม่มีไฟ (ผู้ใช้ 2026-12-19)"},
    "estop_yellow":   {"color": "#f4b400", "opacity": 1.0, "roughness": 0.45, "note": "ป้าย EMERGENCY STOP วงกลม + คอปุ่ม"},
    "button_green":   {"color": "#2e9d3a", "opacity": 1.0, "emissive": "#2ecc40", "emissiveIntensity": 0.4},
    "cabinet":        {"color": "#eceef1", "opacity": 1.0, "roughness": 0.55, "note": "แผ่นปิดตู้หลัง (อะคริลิกขาวขุ่น/ACP)"},
    "capacitor":      {"color": "#1f3f8a", "opacity": 1.0, "roughness": 0.4, "note": "ตัวเก็บประจุ"},
    "handle":         {"color": "#3a3f47", "opacity": 1.0, "roughness": 0.45, "note": "ที่จับ (กดหรือคลิกในเว็บเพื่อเปิด/ปิดกลุ่มที่ระบุ handles)"},
    "acrylic_reject": {"color": "#b8483a", "opacity": 0.85, "roughness": 0.15, "note": "พื้นถาดเสีย อะคริลิกสี (L20 เลิกบุ EVA: ล้างไข่ร้าวง่าย)"},
    "acrylic_n0":     {"color": "#3a7bd5", "opacity": 0.85, "roughness": 0.15, "note": "พื้นถาดเบอร์ 0 อะคริลิกสี"},
    "acrylic_n1":     {"color": "#3aa66b", "opacity": 0.85, "roughness": 0.15, "note": "พื้นถาดเบอร์ 1 อะคริลิกสี"},
    "acrylic_n2":     {"color": "#d9a521", "opacity": 0.85, "roughness": 0.15, "note": "พื้นถาดเบอร์ 2 อะคริลิกสี"},
    "acrylic_n3":     {"color": "#8a5fc7", "opacity": 0.85, "roughness": 0.15, "note": "พื้นถาดเบอร์ 3 อะคริลิกสี"},
    "aluminium_2020": {"color": "#a9aeb5", "opacity": 1.0, "metalness": 0.7, "roughness": 0.35, "note": "อะลูมิเนียมโปรไฟล์ 2020 (L21 โครงฐาน)"},
    "steel_galv":     {"color": "#b4b9bf", "opacity": 1.0, "metalness": 0.6, "roughness": 0.45, "note": "เหล็กกล่องชุบสังกะสี 20×20 หนา 1.2 (L21 คานชั้นวางถาด 2026-11-29)"},
    "eva_reject":     {"color": "#b8483a", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเสีย"},
    "eva_n0":         {"color": "#3a7bd5", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเบอร์ 0"},
    "eva_n1":         {"color": "#3aa66b", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเบอร์ 1"},
    "eva_n2":         {"color": "#d9a521", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเบอร์ 2"},
    "eva_n3":         {"color": "#8a5fc7", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเบอร์ 3"},
    "egg":            {"color": "#f1e3cf", "opacity": 1.0, "roughness": 0.7},
}
# L8: แรงต้านการกลิ้งชั่วคราว ตามวัสดุผิวที่ไข่กลิ้ง → แทนด้วยค่าจากการทดลอง slow-mo (สเปกหัวข้อ 8)
ROLLING_RESISTANCE = {"eva_*": 0.05, "acrylic_*": 0.01, "cradle": 0.02, "*": 0.02}

# ------------------------------------------------------------------ module 1: input (ถาดป้อน 2 เลน + ช่องอิเล็กทรอนิกส์) — v2
M = "input"
# L19/L20 (ผู้ใช้ 2026-11-26): เลนยาวขึ้น → พื้นเลนเป็นร่อง V อะคริลิก (ไม่บุ EVA: ไข่ร้าวทำโฟมสกปรก) + ลดความชันจาก 6° (v2)
# เป็นค่าชั่วคราว 2.0° ให้ไข่ฟองแรกที่กลิ้งจากหัวเลนว่างไม่เกิน 0.4 m/s (L8) ; ตั้งค่าจริงหลังทดลอง slow-mo
# Ztray = เส้นอ้างอิง "พื้นเรียบเดิม" (กึ่งกลางไข่อยู่เหนือเส้นนี้ r ตั้งฉาก) หมุนรอบปลายเลนฝั่งตู้ AI (u 180, z 123.4) ทางเข้าตู้ AI จึงสูงเท่าเดิม
FEED_SLOPE = 2.0
Z_FEED_PIVOT = 123.4
Ztray = lambda x: Z_FEED_PIVOT + (180 - x) * t(FEED_SLOPE)
# ร่อง V (L20): ผนังร่องเอียง FEED_V_DEG ข้ามเลน ไข่นอนแกนยาวขวางเลน แตะร่อง 2 จุดค่อนไปทางปลายไข่ (รัศมีหมุนเล็กกว่ารัศมีไข่ → กลิ้งช้าลง)
# กึ่งกลางไข่อยู่ระดับเดิม (เส้นทางไข่ / ประตูปล่อยไข่ / ทางเข้าตู้ AI ไม่เปลี่ยน) ก้นร่องจึงต่ำกว่าเส้นอ้างอิง
FEED_V_DEG, FEED_V_T = 30.0, 3.0
_q = (EGG_L / 2) * t(FEED_V_DEG) / r
FEED_V_DV = (EGG_L / 2) * _q / math.sqrt(1 + _q * _q)          # จุดสัมผัสห่างกึ่งกลางเลน
FEED_V_DZ = r / math.sqrt(1 + _q * _q)                         # จุดสัมผัสต่ำกว่ากึ่งกลางไข่ (= รัศมีหมุนของไข่ในร่อง)
# ไข่ทรงรี (แกนยาว a ขวางเลน, รัศมี b) ในร่อง V: กึ่งกลางไข่สูงกว่าก้นร่อง √(b² + a² tan²α)
v_center_h = lambda b, a: math.sqrt(b * b + (a * t(FEED_V_DEG)) ** 2)
# ความลึกร่องกำหนดจากไข่เล็กสุด: ไข่เล็กสุดในร่องสูงเท่าบนทางลาดเรียบหน้าตู้ AI → ไข่ทุกขนาดที่ใหญ่กว่า "ลงขั้น" ตรงรอยต่อ ไม่ต้องปีนขึ้น (ไข่ช้าเพิ่งหลุดจากประตูค้างได้)
FEED_V_APEX = EGG_MIN_B / 2 - v_center_h(EGG_MIN_B / 2, EGG_MIN_L / 2)   # ก้นร่อง เทียบเส้นอ้างอิง (ติดลบ = ต่ำกว่า)
FEED_EGG_LIFT = FEED_V_APEX + v_center_h(r, EGG_L / 2) - r       # ไข่ออกแบบ Ø48 ในเลนป้อนนั่งสูงกว่าเส้นพื้นอ้างอิง + r เท่านี้
FEED_V_BOTTOM = FEED_V_APEX - FEED_V_T / c(FEED_V_DEG)         # ผิวล่างแผ่นที่ก้นร่อง เทียบเส้นอ้างอิง
BAY_TOP = math.floor(Z_FEED_PIVOT + FEED_V_BOTTOM - 1.5)       # ขอบบนช่องอิเล็กทรอนิกส์ ต่ำกว่าแผ่น V ที่ปลายเลน
box("bay.wall.right", M, "ผนังขวาช่องอิเล็กทรอนิกส์ (ผนังซ้ายของถาดเสียด้วย)", (0, 0, 5), (180, 3, BAY_TOP), "acrylic_white")
BAY_SPLIT = 46.0                                      # ผนังซ้ายช่องอิเล็กทรอนิกส์: ล่างยึดตาย (ขั้วไฟ AC + บัง PSU) / บนเป็นหน้าลิ้นชัก
box("bay.wall.left", M, "ผนังซ้ายช่องอิเล็กทรอนิกส์ ส่วนล่าง (ยึดตาย มีขั้วไฟ AC)", (0, YB - 3, 5), (180, YB, BAY_SPLIT), "acrylic_white")
box("bay.wall.front", M, "ผนังหน้าช่องอิเล็กทรอนิกส์ (เจาะรูสายปุ่มจากแผงหน้าใต้ถาดป้อน)", (0, 3, 5), (3, YB - 3, BAY_TOP), "acrylic_white")
def box_with_hole(id, mod, name, mn, mx, hole_v, hole_z, mat, hole_name):
    """ผนังบาง (หนาตาม u) เจาะรูสี่เหลี่ยม hole_v × hole_z → 4 ชิ้น (id เดิม = ส่วนล่างรู)"""
    box(id, mod, f"{name} (ใต้{hole_name})", mn, (mx[0], mx[1], hole_z[0]), mat)
    box(f"{id}.top", mod, f"{name} (เหนือ{hole_name})", (mn[0], mn[1], hole_z[1]), mx, mat)
    box(f"{id}.r", mod, f"{name} (ขวาของ{hole_name})", (mn[0], mn[1], hole_z[0]), (mx[0], hole_v[0], hole_z[1]), mat)   # v น้อย = X มาก = ขวา
    box(f"{id}.l", mod, f"{name} (ซ้ายของ{hole_name})", (mn[0], hole_v[1], hole_z[0]), (mx[0], mx[1], hole_z[1]), mat)

# สายจากช่องอิเล็กทรอนิกส์ออกทางรูเดียวที่ผนังหลังช่อง + ผนังหน้าตู้ AI (ประกบกัน) เหนือ servo K0 เลนซ้าย ใต้กลไกประตูปล่อยไข่ (ผู้ใช้ 2026-11-24)
CABLE_HOLE_X, CABLE_HOLE_Z = (36.0, 52.0), (86.0, 100.0)          # พิกัดสเปก X (ซ้าย → ขวา) ; v = YB − X
CABLE_HOLE_V = (YB - CABLE_HOLE_X[1], YB - CABLE_HOLE_X[0])
box_with_hole("bay.wall.back", M, "ผนังหลังช่องอิเล็กทรอนิกส์", (177, 3, 5), (180, YB - 3, BAY_TOP), CABLE_HOLE_V, CABLE_HOLE_Z, "acrylic_white",
              "รูสายออก + ยางกันบาด")
ESC_PIN_DY, ESC_PIN_R, ESC_BAR_W = 13.0, 3.0, 4.5
ESC_X_P1, ESC_X_P2 = 168.0, 118.5
# L19 (ผู้ใช้ 2026-11-26 ตามความเห็นอาจารย์ที่ปรึกษา): ถาดป้อนจุ 1 แผง = 30 ฟอง → เลนละ FEED_N ฟอง นับจากไข่ออกแบบ Ø48 (เบอร์ 0)
# ยืดเลนตรงไปทางหน้าเครื่อง ไข่ฟองแรกพิงหมุดกั้นหน้า (ท่า HOLD) ฟองต่อไปเรียงชิดกันตามพื้นเอียงจนถึงผนังหน้า
FEED_N = 10                                           # ผู้ใช้ 2026-11-26: ลดจาก 15 → 10 (เครื่องสั้นลง เอื้อมถึงประตูปล่อยไข่จากหน้าเครื่อง ; JANTA ป้อนได้ ~16 ฟองเลนเดียว)
FEED_PITCH = EGG_B * c(FEED_SLOPE)                     # ระยะกึ่งกลางไข่ที่ต่อคิวกัน ตามแนวราบ
U_FEED_IN = math.floor(ESC_X_P1 - ESC_PIN_R - r - (FEED_N - 1) * FEED_PITCH - r)   # ผิวในผนังหน้าถาดป้อน
U_FRONT = U_FEED_IN - 5.0                             # ขอบหน้าเครื่องใหม่ (ผนังหน้าหนา 5)
assert abs(U_FRONT - frame.U0) < 1e-9, f"frame.U0 ต้องเท่ากับ U_FRONT ({U_FRONT})"
# ใต้ส่วนที่ยืดออก (u < 0): ผนังข้างของเลนลงถึงแผ่นฐานเป็นโครงรับพื้นเลน · ผนังขวาเป็นผนังซ้ายของถาดเสียที่ยืดตามด้วย
# แผงหน้าใหม่ (ขาวทึบ) รับปุ่ม E-STOP / START (คนป้อนไข่ยืนหน้าเครื่อง) ; ช่อง USB-C ย้ายไปผนังซ้ายช่องอิเล็กทรอนิกส์ข้างขั้วไฟ AC (ผู้ใช้ 2026-12-19)
# พื้นเลน = แผ่น V 2 แผ่นต่อเลน (อะคริลิก FEED_V_T มม.) วาดเป็นหน้าตัด (v, z) แนวราบ ดันตามเลน แล้วหมุนตามความชันรอบ (u 180, z 123.4)
# ปลายทั้งสองเว้น 1 มม. (ตอนหมุน ขอบแผ่นเอียงตาม ไม่ทับผนังหน้าเลน / ผนังหน้าตู้ AI) ; แผ่นชนผนังข้าง/ผนังกลาง ติดกาวตามขอบ
FEED_V_U = (U_FEED_IN + 1.0, 179.0)
feed_rot = lambda yc: {"rotate": {"axis": [0, 1, 0], "deg": FEED_SLOPE, "pivot": [180.0, yc, Z_FEED_PIVOT]}}
for L, (y0, y1) in LANE_Y.items():
    yc, half = LANE[L], (y1 - y0) / 2
    za = Z_FEED_PIVOT + FEED_V_APEX
    zt = lambda d: za + d * t(FEED_V_DEG)
    th = FEED_V_T / c(FEED_V_DEG)
    for side, sg in (("a", -1), ("b", +1)):
        ve = yc + sg * half
        prism(f"tray.floor.{L}.{side}", M, f"พื้นเลน{LNAME[L]}ร่อง V แผ่น{'ขวา' if sg < 0 else 'ซ้าย'} อะคริลิกใส {FEED_V_T:g} มม. เอียง {FEED_V_DEG:g}° ข้ามเลน "
              f"(เลนลาด {FEED_SLOPE:g}° ; เลนละ {FEED_N} ฟอง)", "yz",
              [(yc, za), (ve, zt(half)), (ve, zt(half) - th), (yc, za - th)], FEED_V_U, "acrylic_clear", transform=feed_rot(yc),
              note="เจาะร่อง 8×20 มม. ให้หมุดกั้นของประตูปล่อยไข่ (กลางเลน ±13 มม.) ที่ X 118.5 และ 168 ของเลน ; รอยต่อก้นร่องยาซีลซิลิโคนเกรดอาหาร (กันของเหลวจากไข่ร้าวหยดลงช่องใต้เลน)")
prism("tray.wall.right", M, "ผนังขวาถาดป้อน (สูงกว่าเส้นพื้นอ้างอิง 18)", "xz",
      [(0, BAY_TOP), (180, BAY_TOP), (180, Ztray(180) + 18), (0, Ztray(0) + 18)], (0, 5), "acrylic_clear")
prism("tray.wall.left", M, "ผนังซ้ายถาดป้อน (สูงกว่าเส้นพื้นอ้างอิง 45)", "xz",
      [(0, BAY_TOP), (180, BAY_TOP), (180, Ztray(180) + 45), (0, Ztray(0) + 45)], (Y_IN, YB), "acrylic_clear")
# ส่วนที่ยืดออก (L19) แยกเป็นแผ่นของตัวเอง ; ผู้ใช้ 2026-11-26: ใต้เลนที่ยื่นออกมาเปิดโล่ง (เช็ดพื้นได้ ไม่มีกล่องปิดเก็บของเหลวจากไข่ร้าว)
# ผนังข้างเหลือเป็นแถบบน (ขอบล่างต่ำกว่าผิวล่างก้นร่อง V 3 มม.) รับขอบแผ่น V พาดจากเสา 2020 ที่มุมหน้าไปถึงช่องอิเล็กทรอนิกส์ (u 0)
# ผนังขวาช่วงข้างถาดเสียต่อลงถึงพื้นถาดเสียในโมดูล output (out.reject.wall.l) เพราะเป็นผนังซ้ายของถาดเสีย
FEED_STRIP_BOT = FEED_V_BOTTOM - 3.0                  # ขอบล่างแถบผนังข้าง เทียบเส้นพื้นอ้างอิง
prism("tray.wall.right.ext", M, "ผนังขวาถาดป้อนส่วนที่ยืด แถบบน (รับขอบแผ่น V ; ใต้เลนเปิดโล่ง)", "xz",
      [(U_FRONT, Ztray(U_FRONT) + FEED_STRIP_BOT), (0, Ztray(0) + FEED_STRIP_BOT), (0, Ztray(0) + 18), (U_FRONT, Ztray(U_FRONT) + 18)], (0, 5), "acrylic_clear")
prism("tray.wall.left.ext", M, "ผนังซ้ายถาดป้อนส่วนที่ยืด แถบบน (รับขอบแผ่น V ; ใต้เลนเปิดโล่ง)", "xz",
      [(U_FRONT, Ztray(U_FRONT) + FEED_STRIP_BOT), (0, Ztray(0) + FEED_STRIP_BOT), (0, Ztray(0) + 45), (U_FRONT, Ztray(U_FRONT) + 45)], (Y_IN, YB), "acrylic_clear")
MID_BOTTOM = BAY_TOP + 1.0 - Ztray(180)                # ผนังกลางลงใต้ขอบแผ่น V (รับขอบแผ่นทั้งสองเลน) แต่พ้นขอบบนช่องอิเล็กทรอนิกส์
prism("tray.wall.mid", M, "ผนังกลางถาดป้อน (รับขอบแผ่น V ทั้งสองเลน)", "xz",
      [(U_FEED_IN, Ztray(U_FEED_IN) + MID_BOTTOM), (180, Ztray(180) + MID_BOTTOM), (180, Ztray(180) + 25), (U_FEED_IN, Ztray(U_FEED_IN) + 25)], Y_DIV, "acrylic_clear")
box("tray.wall.front", M, "ผนังหน้าถาดป้อน (กั้นปลายเลน ; ใต้เลนเปิดโล่ง)", (U_FRONT, 5, Ztray(U_FRONT) + FEED_STRIP_BOT), (U_FEED_IN, Y_IN, Ztray(U_FRONT) + 18), "acrylic_clear")
# เสาอะลูมิเนียม 2020 ที่มุมหน้าซ้าย / ขวา รับปลายหน้าของแถบผนังข้าง (ตั้งบนโครงฐาน 2020 โดยตรง ยึดด้วยฉาก ; ใต้เลนไม่มี deck)
FRAME_TOP_Z = 0.0                                     # L21 (ผู้ใช้ 2026-11-26 ปรับ): ไม่มีโครง 2020 แผงและฉากตั้งบนผิวโต๊ะ (Z 0)
ANG = (25.4, 1.3)                                     # ฉากอะลูมิเนียม L 1″×1″ (25.4) หนา 1.3 — BARCO 100 ซม. (ผู้ใช้ 2026-11-29 แทน L 1″×1″×1.5)
def angle(id, mod, name, cu, cv, du, dv, z0, z1):
    """ฉาก L ที่มุม (cu, cv) ขาหนึ่งตามแนว v อีกขาตามแนว u ; du/dv = ทิศที่ขายื่นออกจากมุม (±1)"""
    ua = sorted((cu, cu + du * ANG[1])); va = sorted((cv, cv + dv * ANG[0]))
    ub = sorted((cu + du * ANG[1], cu + du * ANG[0])); vb = sorted((cv, cv + dv * ANG[1]))
    box(f"{id}.a", mod, f"{name}: ขาตามแนวขวาง", (ua[0], va[0], z0), (ua[1], va[1], z1), "metal")
    box(f"{id}.b", mod, f"{name}: ขาตามแนวลึก", (ub[0], vb[0], z0), (ub[1], vb[1], z1), "metal")
    return z1 - z0
# ฉาก L ซ่อนในมุมหน้าด้านในของช่องใต้เลนป้อน (หลังแผงหน้า/แผงข้าง) รับปลายหน้าของแถบผนังเลน และเป็นที่ขันสกรูแผง
POST_U = (U_FRONT + 3.0, U_FRONT + 3.0 + ANG[0])
post_top = Ztray(POST_U[1]) + FEED_STRIP_BOT
FEED_ANGLES = [angle("tray.post.right", M, "ฉาก L 1″×1″ มุมหน้าขวาในช่องใต้เลนป้อน", POST_U[0], 5.0, +1, +1, FRAME_TOP_Z, post_top),
               angle("tray.post.left", M, "ฉาก L 1″×1″ มุมหน้าซ้ายในช่องใต้เลนป้อน", POST_U[0], Y_IN, +1, -1, FRAME_TOP_Z, post_top)]
# ผู้ใช้ 2026-11-26 (ปรับอีกรอบ): ใต้เลนที่ยื่นออกมาปิดรอบด้วยอะคริลิกขาว เก็บสายสวย และเป็นช่องควบคุมเพิ่มต่อจากช่องอิเล็กทรอนิกส์
# - แผงหน้าถอดได้ (สกรูหัวมือหมุน / แม่เหล็ก) เปิดเช็ดข้างในได้ ; ไม่มีพื้น ของที่หลุดลงตกถึงผิวโต๊ะ
# - รอยต่อก้นร่อง V ยาซีลซิลิโคนเกรดอาหาร ไข่ร้าวที่ไหลในเลนจึงไม่หยดลงในกล่อง (ไหลตามร่องไปทางตู้ AI ที่มีประตูล่างเปิดเช็ด)
# - ปุ่มกลับมาที่แผงหน้า (คนป้อนไข่กดได้ทันที) ต่ำกว่าแนวสะโพก: E-STOP หัวเห็ดบนป้ายเหลือง / START ปุ่มจมเรียบแผง
BTN_Z = 60.0
box("tray.panel.front", M, "แผงหน้าใต้เลนป้อน อะคริลิกขาว เต็มความกว้าง ปิดขอบแผงข้าง ถอดได้ (ปุ่ม E-STOP / START + ช่อง USB-C ; ขันเข้าฉากมุม)",
    (U_FRONT, 0.0, FRAME_TOP_Z), (U_FRONT + 3.0, YB, Ztray(U_FRONT) + FEED_STRIP_BOT), "acrylic_white")
prism("tray.panel.left", M, "แผงข้างซ้ายใต้เลนป้อน อะคริลิกขาว (ใต้แถบผนังซ้าย ลงถึงโต๊ะ)", "xz",
      [(U_FRONT + 3.0, FRAME_TOP_Z), (0, FRAME_TOP_Z), (0, Ztray(0) + FEED_STRIP_BOT), (U_FRONT + 3.0, Ztray(U_FRONT + 3.0) + FEED_STRIP_BOT)], (Y_IN, YB), "acrylic_white")
ESC_P2_ADJ = (114.0, 124.0)
# L20: ก้นร่อง V ต่ำกว่าพื้นเรียบเดิม → ชุดประตูปล่อยไข่ (servo + คานกระดก) ลดลง 8 มม. จาก v2 (Z 108) ให้ปลายคานกระดกตอนเอียงสุดพ้นใต้แผ่น V
# หมุดยาวขึ้นแทน ปลายหมุดยังอยู่ระดับเดิมเทียบเส้นพื้นอ้างอิง
ESC_Z = 100.0
ESC_PIVOT_X = (ESC_X_P2 + ESC_X_P1) / 2
ESC_TRAVEL = 8.0
ESC_DEG = round(math.degrees(math.asin(ESC_TRAVEL / (ESC_X_P1 - ESC_PIVOT_X))), 1)
ESC_END = 3.0
for L, yc in LANE.items():
    tipP2, tipP1 = Ztray(ESC_X_P2) + 7, Ztray(ESC_X_P1) + 7
    half = ESC_PIN_DY + ESC_PIN_R
    x0, x1 = ESC_P2_ADJ[0] - ESC_PIN_R, ESC_X_P1 + ESC_END
    xa, xb = ESC_P2_ADJ[1] + ESC_PIN_R, x1 - ESC_BAR_W
    horn = box(f"esc.{L}.horn", M, "แขน servo ประตูปล่อยไข่ (ยึดคานกระดก ; แกน servo = จุดหมุน)",
               (ESC_PIVOT_X - 8, yc + 3.2, ESC_Z - 3), (ESC_PIVOT_X + 8, yc + 5.5, ESC_Z + 3), "servo_horn")
    rk = [horn, box(f"esc.{L}.rocker", M, f"คานกระดกประตู เลน{LNAME[L]} (คานกลางของชิ้นรูปตัว H)", (xa, yc - 3, ESC_Z - 2.5), (xb, yc + 3, ESC_Z + 2.5), "acrylic_cut",
              note="ตัว H ทั้งชิ้น (คานกลาง + คานขวาง 2 ข้าง) ตัดจากอะคริลิก 5 มม. แผ่นเดียว"),
          box(f"esc.{L}.rocker.barP2", M, f"คานขวางรับหมุดกั้นหลัง (ร่องปรับ X {ESC_P2_ADJ[0]:g}–{ESC_P2_ADJ[1]:g})", (x0, yc - half, ESC_Z - 2.5), (xa, yc + half, ESC_Z + 2.5), "acrylic_cut"),
          box(f"esc.{L}.rocker.barP1", M, "คานขวางรับหมุดกั้นหน้า", (xb, yc - half, ESC_Z - 2.5), (x1, yc + half, ESC_Z + 2.5), "acrylic_cut")]
    group(f"esc.{L}", rk, {"type": "rotate", "pivot": [ESC_PIVOT_X, yc, ESC_Z], "axis": [0, -1, 0],
                             "states": {"HOLD": ESC_DEG, "RELEASE": -ESC_DEG}, "default": "HOLD",
                             "note": "บวก = ฝั่งตู้ AI ยกขึ้น ; หมุดกั้นหน้า/หลัง เลื่อนแนวตั้งตาม"}, f"ประตูปล่อยไข่ เลน{LNAME[L]}")
    p2 = [cyl(f"esc.{L}.pinP2{sfx}", M, f"หมุดกั้นหลัง {side}", (ESC_X_P2, yc + dy, (ESC_Z + 2.5 + tipP2) / 2), ESC_PIN_R, tipP2 - ESC_Z + 2.5, "z", "metal")
          for sfx, side, dy in (("a", "ฝั่งขวา", -ESC_PIN_DY), ("b", "ฝั่งซ้าย", ESC_PIN_DY))]
    p1 = [cyl(f"esc.{L}.pinP1{sfx}", M, f"หมุดกั้นหน้า {side}", (ESC_X_P1, yc + dy, (ESC_Z + 2.5 + tipP1) / 2), ESC_PIN_R, tipP1 - ESC_Z + 2.5, "z", "metal")
          for sfx, side, dy in (("a", "ฝั่งขวา", -ESC_PIN_DY), ("b", "ฝั่งซ้าย", ESC_PIN_DY))]
    group(f"esc.{L}.p1", p1, {"type": "translate", "axis": [0, 0, 1], "states": {"HOLD": ESC_TRAVEL, "RELEASE": -ESC_TRAVEL}, "default": "HOLD",
                              "follows": f"esc.{L}", "note": "HOLD: ปลายหมุดสูงกว่าพื้น 15 มม. / RELEASE: ต่ำกว่าพื้น 1 มม."}, "หมุดกั้นหน้า (คู่)")
    group(f"esc.{L}.p2", p2, {"type": "translate", "axis": [0, 0, 1], "states": {"HOLD": -ESC_TRAVEL, "RELEASE": ESC_TRAVEL}, "default": "HOLD",
                              "follows": f"esc.{L}"}, "หมุดกั้นหลัง (คู่)")
    servo(f"esc.{L}.servo", M, f"เซอร์โวประตูปล่อยไข่ เลน{LNAME[L]}", (ESC_PIVOT_X, 0, ESC_Z), (yc + 7, yc + 29.7))

# START/PAUSE: ปุ่มมีไฟ จมเรียบแผง
BTN_START_V, BTN_ESTOP_V = 126.0, 45.0                # E-STOP 45 (เดิม 40): ตัวปุ่มหลังแผงชนฉาก L มุมหน้าขวา 4.4 มม. (check.py ข้อ 1, 2026-12-20)
cyl("btn.start.bezel", M, "START/PAUSE (ปุ่มจมเรียบแผง) ขอบ", (U_FRONT - 3, BTN_START_V, BTN_Z), 13, 6, "x", "metal")
cyl("btn.start.cap", M, "START/PAUSE (ปุ่มจมเรียบแผง) ปุ่มมีไฟ", (U_FRONT - 9, BTN_START_V, BTN_Z), 10, 6, "x", "button_green")
# E-STOP (ผู้ใช้ 2026-12-19): ปุ่มหัวเห็ดแดง 40 มม. บิดคลาย รูแผง 22 มม. ไม่มีไฟ + ป้ายวงกลมเหลือง EMERGENCY STOP ⌀60
# ไล่จากผิวแผงออกมา: ป้าย 1.5 → คอปุ่มเหลือง 14 → หัวเห็ด 9 → โดม 5 (ยื่นจากแผงรวม ~30 มม.) ; หลังแผง = ตัวปุ่ม + หน้าสัมผัส NC
ESTOP_PLATE_T, ESTOP_COLLAR_L, ESTOP_HEAD_L, ESTOP_DOME_L = 1.5, 14.0, 9.0, 5.0
_eu = U_FRONT - ESTOP_PLATE_T
cyl("btn.estop.plate", M, "ป้าย EMERGENCY STOP วงกลมเหลือง ⌀60 (ใต้แหวนล็อกปุ่ม)", (U_FRONT - ESTOP_PLATE_T / 2, BTN_ESTOP_V, BTN_Z), 30, ESTOP_PLATE_T, "x", "estop_yellow")
cyl("btn.estop.collar", M, "E-STOP คอปุ่ม (แหวนล็อก 22 มม.)", (_eu - ESTOP_COLLAR_L / 2, BTN_ESTOP_V, BTN_Z), 12, ESTOP_COLLAR_L, "x", "estop_yellow")
_eu -= ESTOP_COLLAR_L
cyl("btn.estop.cap", M, "E-STOP หัวเห็ด ⌀40 (กดล็อก บิดคลาย ; ไม่มีไฟ)", (_eu - ESTOP_HEAD_L / 2, BTN_ESTOP_V, BTN_Z), 20, ESTOP_HEAD_L, "x", "estop_red")
_eu -= ESTOP_HEAD_L
cyl("btn.estop.dome", M, "E-STOP โดมหัวเห็ด", (_eu - ESTOP_DOME_L / 2, BTN_ESTOP_V, BTN_Z), 15, ESTOP_DOME_L, "x", "estop_red")
box("btn.estop.body", M, "E-STOP ตัวปุ่ม + หน้าสัมผัส NC หลังแผง (ลึก ~50)", (U_FRONT + 3.0, BTN_ESTOP_V - 14, BTN_Z - 14), (U_FRONT + 53.0, BTN_ESTOP_V + 14, BTN_Z + 14), "pcb_black")
box("bay.psu.case", M, "ครอบ PSU", (7, YB - 89, 5), (123, YB - 5, 46), "acrylic_clear")
box("bay.psu", M, "PSU 12V 8–10A (110×78×38)", (10, YB - 86, 5), (120, YB - 8, 43), "psu")
# ช่องอิเล็กทรอนิกส์เปิดด้วยประตูบานพับขอบหน้า (ผู้ใช้ 2026-11-24 แทนลิ้นชักเลื่อน + รางกระดูกงู): บอร์ดอยู่กับที่ สายไม่ต้องงอทุกครั้งที่เปิด
# บอร์ดที่ต้องจับบ่อย (ESP32 + LM2596) อยู่ชิดประตู · buck / MOSFET ที่แทบไม่ต้องยุ่งอยู่ด้านใน · USB ของ ESP32 ต่อออกช่องที่ผนังหน้า (แฟลชโดยไม่เปิดประตู)
# HX711 อยู่ที่ตาชั่ง (sc.hx711) และแผงไฟ servo + C อยู่ใกล้ servo (L18) → สายจากช่องน้อยลง ออกทางรูเดียวที่ผนังหลัง
BAY_DOOR_OPEN = 100.0
door = [box("bay.door.panel", M, "ประตูช่องอิเล็กทรอนิกส์ (ผนังซ้ายส่วนบน ; บานพับ 2 ตัวที่ขอบหน้า ปิดด้วยแม่เหล็ก ; เจาะร่องนิ้วจับที่ขอบหลัง ไม่มีมือจับยื่น)",
            (0, YB - 3, BAY_SPLIT), (180, YB, BAY_TOP), "acrylic_white")]
group("bay.door", door, {"type": "rotate", "pivot": [0.0, YB, (BAY_SPLIT + BAY_TOP) / 2], "axis": [0, 0, 1],
                         "states": {"CLOSED": 0, "OPEN": BAY_DOOR_OPEN}, "default": "CLOSED", "speed": 90.0, "handles": door,
                         "note": "บานพับที่ขอบหน้า (มุมหน้าซ้ายของเครื่อง) เปิดออกไปทางซ้าย 100° แบบประตูตู้"}, "ประตูช่องอิเล็กทรอนิกส์")
box("bay.shelf", M, "ชั้นวางบอร์ด (วางบนเดือยรับ ยึดสกรูหัวมือหมุน ; ถอดปลั๊กที่รูสายแล้วยกออกทั้งแผ่นได้เมื่อต้องซ่อม PSU ใต้ชั้น)", (5, 5, 47), (175, YB - 5, 50), "acrylic_clear")
box("bay.board.esp32", M, "ESP32 DevKit 38 ขา บนบอร์ดขยาย G/V/S ชิดประตู (servo 9 ตัวด้วย LEDC PWM ; ใช้แค่ขา S+G ไฟ servo มาจากแผงไฟ servo 2 จุด ; ปลาย USB หันหน้าเครื่อง)",
    (15, YB - 36, 50), (70, YB - 8, 63), "pcb_black")
box("bay.board.lm2596", M, "LM2596 ตั้ง 5V ชิดประตู (ไฟ logic: ESP32, HX711, เซนเซอร์นับไข่)", (80, YB - 29, 50), (123, YB - 8, 64), "pcb_blue")
box("bay.board.buck", M, "Buck 12→5V 10A กล่องอะลูมิเนียม 66×58×23 ด้านใน (ไฟ servo → สายคู่ใหญ่ไปแผงไฟ servo 2 จุด)", (80, 12, 50), (146, 70, 73), "psu")
box("bay.board.mosfet", M, "MOSFET ×4 ด้านใน: ไฟบน, ไฟส่องล่าง, N20 (+ ไดโอดกันไฟย้อน), สำรอง 1", (15, YB - 151, 50), (37, YB - 116, 56), "pcb_green")
# ช่อง USB-C ย้ายจากแผงหน้ามาผนังซ้ายส่วนล่าง หลังขั้วไฟ AC (ผู้ใช้ 2026-12-19): ESP32 อยู่หลังผนังนี้ สายสั้นลงจาก ~0.5 ม. เหลือ ~15 ซม.
USB_U, USB_Z = (53.0, 75.0), (30.0, 40.0)
box("bay.usb", M, "ช่อง USB-C ติดแผง (หน้าแปลน 22×10 ยึดสกรู 2 ตัว) ผนังซ้ายส่วนล่างหลังขั้วไฟ AC : สายสั้น ~15 ซม. จาก ESP32 ลงผ่านบากมุมหน้าซ้ายของชั้นวางบอร์ด ; แฟลชเฟิร์มแวร์/ดู log โดยไม่ต้องเปิดประตู",
    (USB_U[0], YB, USB_Z[0]), (USB_U[1], YB + 2.0, USB_Z[1]), "pcb_black")
_uc, _zc = sum(USB_U) / 2, sum(USB_Z) / 2
box("bay.usb.port", M, "ปากช่อง USB-C", (_uc - 4.5, YB + 2.0, _zc - 1.7), (_uc + 4.5, YB + 2.5, _zc + 1.7), "metal")
# แผงไฟ servo SV1–SV4 (L18: แถว 5V/GND + ตัวเก็บประจุใกล้ servo) ยึดใต้พื้นถาดป้อน
CAP_R, CAP_L = 6.5, 25.0                              # ตัวเก็บประจุ 2200 µF 16V ⌀13 × 25 (ของที่สั่ง 2 ตัว ; ผู้ใช้ 2026-12-20 ใช้ค่าเดียวกันทั้ง 2 แผง)
box("bay.bus.servo", M, "แผงไฟ servo SV1–SV4: แถว 5V/GND (ยึดเสารองใต้พื้นถาดป้อน ; ไฟจาก buck สายคู่ใหญ่)", (50, YB - 80, 114), (100, YB - 10, 115.6), "pcb_perfboard")   # แผ่นปริ้นอเนกประสงค์ 5×7 ซม. (ของที่สั่ง 2026-12-20)
cyl("bay.bus.servo.cap", M, "ตัวเก็บประจุ 2200 µF 16V (แผงไฟ servo SV1–SV4 ; ห้อยใต้แผ่น)", (75, YB - 68, 114 - CAP_L / 2), CAP_R, CAP_L, "z", "capacitor")
box("bay.iec", M, "ขั้วไฟ AC IEC C14 (อยู่ผนังซ้ายส่วนล่างที่ยึดตาย)", (20, YB, 12), (48, YB + 12, 42), "pcb_black")

# ------------------------------------------------------------------ module 2: ตู้ AI 2 เลน (ไข่กลิ้งไปทางหลังเครื่อง) — v2
M = "ai"
blk = "acrylic_black"
# ลิ้นชัก AI (ผู้ใช้ 2026-12-04 แบบ 2): ชิ้นภายในตู้ AI (ทางลาดเข้า ลูกกลิ้ง เพลา แผ่นกลาง N20 + KR459 K0 ไฟส่องล่าง S1 ; ไฟบน + กล้องอยู่ชุดบนตั้งแต่ 2026-12-19)
# อยู่บนโครงลิ้นชักพิมพ์ PETG เลื่อนออกทางซ้ายตามรางบนแผ่นฐาน · ตัวตู้เหลือผนังหน้า / หลัง / ขวา + หลังคา (จอ + Pi อยู่บนหลังคา) + ทางลาดออก
# ใช้ชุดเดียวกันเก็บ dataset บนโต๊ะ (ภาพเหมือนในเครื่อง) · สายต่อค้างผ่านรางกระดูกงู 2 ช่องตอนดึงถึงตัวหยุด
# ผู้ใช้ 2026-12-05 (ทาง 1): เดิมดึง 160 = พื้นหลุดรางหมด → ดึงได้ 110 มม. สายยังต่อ (แก้ไข่ค้าง / โฟกัส ; พื้นเหลือในราง 47 มม.)
#   ซ่อม / ล้างใหญ่: ถอดปลั๊กรวมที่ปลายรางกระดูกงูหน้า (อยู่นอกตู้ตอนดึงถึงตัวหยุด)
# แยก 2 ชุด (ผู้ใช้ 2026-12-19 แบบ ก): ชุดบน (กล้อง + ไฟบน + เพดาน) วิ่งรางบนหน้า/หลัง ล็อกค้างในตู้ · ชุดล่าง (ลิ้นชักกลไก) วิ่งรางล่าง ดึงออกได้โดยกล้องอยู่กับที่
#   → สาย FFC กล้องขึ้นช่องหลังคาไป Pi 5 ตรง ไม่มีรางกระดูกงูสายกล้อง / บอร์ดแปลง HDMI · ชิ้นชุดล่างต่ำกว่า SPLIT_Z (ใต้เลนส์) ยกเว้นคานบน (ช่วง u ที่ไม่มีชิ้นชุดบน) + หน้าลิ้นชัก
#   2026-12-20: หน้าลิ้นชักสูงเต็มแผ่นเหมือนเดิม (แยก 2 ชั้นแค่ด้านใน) → ชุดบนถอดได้หลังยกชุดล่างออก (motion.requires) ; หน้าลิ้นชักที่ปิดอยู่ = ตัวกันชุดบนเลื่อน
#   แล้วกดสลักปลดตัวหยุด ดึงต่อจนพ้นราง ยกออกทั้งชุด (ไม่มีแผ่นฐานยื่น / รางต่อนอกเครื่อง ; ตัดแบบ A ทิ้ง)
DRAWER_TRAVEL = 110.0                                 # ดึงถึงตัวหยุด: เลนซ้ายพ้นหลังคาทั้งเลน · เลนขวาพ้นขอบหลังคา ~26 มม. เอื้อมจากข้างได้
DRAWER_REMOVE = 300.0                                 # แอนิเมชันยกออกทั้งชุด (ผู้ใช้ 2026-12-05): เลื่อนต่อตามแนวรางจนพ้นตู้ ; ของจริงพ้นราง (157) แล้วยกวางโต๊ะ
DRAWER_FLOOR = (5.0, 8.0)                             # พื้นลิ้นชัก PETG วางบนแผ่นฐาน
DRAWER = []                                           # ชิ้นในลิ้นชัก (เติมท้ายโมดูล) ; กลุ่มลูกกลิ้ง / K0 ซ้อนบนลิ้นชัก (motion.parent)
group("ai.drawer", DRAWER, {"type": "translate", "axis": [0, 1, 0], "states": {"IN": 0, "OUT": DRAWER_TRAVEL, "REMOVED": DRAWER_REMOVE}, "default": "IN", "speed": 200.0,
                            "handles": ["ai.drawer.front"],
                            "note": f"ลิ้นชัก AI เลื่อนออกทางซ้าย {DRAWER_TRAVEL:g} มม. ถึงตัวหยุด (สายยังต่อ) ; หยุดที่ผนังขวา ; ปิดด้วยแม่เหล็ก ; ดึงตอน K0 อยู่ท่าพักเท่านั้น ; ยกออกทั้งชุด: ถอดปลั๊กรวม แล้วกดสลักปลดตัวหยุด ; กล้อง + ไฟบนเป็นชุดบน (ai.top) อยู่กับตู้"},
      "ลิ้นชัก AI")
box_with_hole("ai.wall.front.low", M, "ผนังหน้าตู้ AI (ล่าง)", (180, 0, 5), (183, YB, 118), CABLE_HOLE_V, CABLE_HOLE_Z, blk, "รูสายจากช่องอิเล็กทรอนิกส์")
box("ai.wall.front.top", M, "ผนังหน้าตู้ AI (บน)", (180, 0, 180), (183, YB, 230), blk)
for nm, (y0, y1) in POSTS.items():
    box(f"ai.wall.front.post.{nm}", M, "เสาผนังหน้าตู้ AI", (180, y0, 118), (183, y1, 180), blk)

# สถานีของ คานส่งไข่ (แถวหลัง): ระยะห่างเท่าระยะห่างเลน AI สถานี 1–2 อยู่หลังเลน L และ R พอดี
PITCH = LANE["L"] - LANE["R"]                       # 79
N_ST = 8                                             # แบบทดลอง 5 ถาด (ผู้ใช้ 2026-12-24): เสีย + เบอร์ 0 / 1 / 2 / 3
ST_Y = {k: LANE["L"] - PITCH * (k - 1) for k in range(1, N_ST + 1)}   # กรอบสร้าง y ; ค่าลดลง = ไปทางขวา
ST_ROLE = {1: "รับไข่จากตู้ AI เลนซ้าย", 2: "รับไข่จากตู้ AI เลนขวา", 3: "ปัดไข่เสีย", 4: "ว่าง", 5: "ชั่ง + ปัดไข่เบอร์ 0", 6: "ปัดไข่เบอร์ 1", 7: "ปัดไข่เบอร์ 2", 8: "ปัดไข่เบอร์ 3 และที่เหลือ"}
LANE_ST = {"L": 1, "R": 2}
U_E = 348.0                                          # กึ่งกลางไข่บนแท่นพัก (ทิศหน้า → หลัง) ; หน้าไข่ห่างผนังหลังตู้ AI (u 318) ~6 มม. คานพาไข่ผ่านเสาผนังได้
Z_E = 128.0                                          # กึ่งกลางไข่บนแท่นพัก (สูง)
PAD_DEG = 45.0                                       # แท่นพักไข่ตัว V 45°: จุดสัมผัสห่างกึ่งกลาง 17 / ต่ำกว่า 17 (อยู่นอกแผ่นคานคู่)
P_U, P_Z = r * s(PAD_DEG), r * c(PAD_DEG)
pad_front_z = lambda u: Z_E - P_Z + ((U_E - P_U) - u) * t(PAD_DEG)       # ผิวบนแผ่นหน้า (สูงขึ้นไปทางหน้าเครื่อง)
pad_back_z = lambda u: Z_E - P_Z + (u - (U_E + P_U)) * t(PAD_DEG)        # ผิวบนแผ่นหลัง
PF = (U_E - 17.5, U_E - 15.0)                        # แผ่นหน้าเป็นสันแคบ (ไข่ถูกดันข้ามขอบได้ง่าย ถาดเข้าใกล้ได้)
PB = (U_E + 15.0, U_E + 24.0)                        # ช่องกลาง ±15 ให้คานคู่ลอดผ่าน
Z_PB = Z_E - 30.0                                    # ผิวล่างแผ่นรอง
PAD_HALF = 25.0                                      # ครึ่งความกว้างแท่นพักไข่ตามแนวแถว (ไข่ยาว 65)

GAP = 1.5
RAMP0 = (268.0, 117.0)                               # ระดับยอดลูกกลิ้ง 2 (บานพับ F1 ของ v2 เดิม)
RAMP1 = (PF[0] - GAP, pad_front_z(PF[0]) + 0.5)     # ปลายทางลาดสูงกว่าขอบแผ่นหน้าของแท่นพักไข่สถานี 1–2 เล็กน้อย
RAMP_DEG = math.degrees(math.atan2(RAMP1[1] - RAMP0[1], RAMP1[0] - RAMP0[0]))
ramp_bottom = lambda x: RAMP0[1] + (x - RAMP0[0]) * t(RAMP_DEG) - 3 / c(RAMP_DEG)
EXIT_SEAM = (314.0, 315.0)                           # รอยต่อทางลาดออก: ปลายท่อนใน (ลิ้นชัก ห่างผนังหลัง 1) / ต้นท่อนนอก (ผิวในผนังหลัง)
EXIT_DROP = 0.5                                      # ขั้นลงที่รอยต่อ (ท่อนนอกต่ำกว่า) ; ตรวจ slow-mo ระยะ 2

def lane_wall(prefix, mod, name, x0, x1, z_cut, z_top, mat, note=None):
    for nm, (y0, y1) in POSTS.items():
        box(f"{prefix}.post.{nm}", mod, f"เสา{name}", (x0, y0, 5), (x1, y1, z_top), mat)
    for L, (y0, y1) in LANE_Y.items():
        box(f"{prefix}.low.{L}", mod, f"{name} (ล่าง เลน{LNAME[L]})", (x0, y0, 5), (x1, y1, z_cut), mat, **({"note": note} if note else {}))

lane_wall("ai.wall.back", M, "ผนังหลังตู้ AI", 315, 318, math.floor(ramp_bottom(318) - 2), 170, blk, "ช่องเลนเหนือแผ่นนี้ติดม่านยาง/แปรงกันแสง (ไม่ได้ขึ้นรูปทรง)")
box("ai.wall.back.top", M, "ผนังหลังตู้ AI (บน)", (315, 0, 170), (318, YB, 230), blk)
box("ai.wall.right.a", M, "ผนังขวาตู้ AI ล่าง (ผนังซ้ายของถาดเสียด้วย)", (183, 0, 5), (315, 3, 150), blk)
# จุดเปิดตู้ AI ย้ายไปผนังซ้ายทั้งหมด (ผู้ใช้ 2026-11-24): ฝาขวาเดิมอยู่หลังถาดเสีย เอื้อมยาก → ผนังขวายึดตาย
box("ai.wall.right.top", M, "ผนังขวาตู้ AI ส่วนบน (ยึดตาย ; จุดเปิดย้ายไปผนังซ้าย)", (183, 0, 150), (315, 3, 230), blk)
# ผนังซ้ายทั้งแผ่น = หน้าลิ้นชัก AI (ผู้ใช้ 2026-12-04 แทนบานล่าง + แถบรับลูกปืน + บานบน ของ 2026-11-24)
# รับลูกปืน 604ZZ เพลาลูกกลิ้ง 2 เพลา + ฉากยึด N20 ด้านนอก ; ร่องนิ้วจับ + แม่เหล็กปิด + โฟมขอบกันแสง (ไม่ได้ขึ้นรูปทรง)
# รางลิ้นชัก (ร่อง): ขอบรับ 2 เส้นติดแผ่นฐานชิดผนังหน้า / หลังด้านใน มีปีกทับขอบพื้นลิ้นชัก (กันยก) ; ระยะเผื่อร่องจริงหาจากชิ้นพิมพ์ทดลอง
# ปลายซ้ายของรางบานออก (ปากบาน ~45° × 3 มม. ไม่ได้ขึ้นรูปทรง): ยกลิ้นชักออกแล้วใส่กลับ พื้นลิ้นชักต้องยกขึ้น 5 มม. (นอกตู้ไม่มีแผ่นฐาน) แล้วสอดเข้าปากราง
RAIL_W, RAIL_LIP, RAIL_Z, GAP_R = 3.0, 3.0, 11.0, 0.5
SPLIT_Z = 213.0                                       # ขอบบนชุดล่าง (ใต้เลนส์กล้อง 0.6) ยกเว้นคานบน (ช่วง u ไม่มีชิ้นชุดบน) + หน้าลิ้นชัก
box("ai.drawer.front", M, "หน้าลิ้นชัก AI = ผนังซ้ายตู้ AI ทั้งแผ่น (PETG พิมพ์ ; ลูกปืน 604ZZ เพลาลูกกลิ้ง 2 เพลา + ฉากยึด N20 ด้านนอก ; ร่องนิ้วจับ ปิดแม่เหล็ก + โฟมกันแสง ; สูงเต็มแผ่นถึงใต้หลังคา ; 2026-12-20 รวมแถบหน้าชุดบนกลับเป็นแผ่นเดียว)",
    (183, YB - 3, 5), (315, YB, 230), "petg")
for nm, u0, sg in (("f", 183.0, +1), ("b", 315.0, -1)):
    side = sorted((u0, u0 + sg * RAIL_W)); lip = sorted((u0 + sg * RAIL_W, u0 + sg * (RAIL_W + RAIL_LIP)))
    box(f"ai.rail.{nm}", M, f"รางลิ้นชัก AI ({'หน้า' if sg > 0 else 'หลัง'}) PETG ยึดแผ่นฐาน ; ปลายซ้ายปากบาน", (side[0], 3, DRAWER_FLOOR[0]), (side[1], YB - 3, RAIL_Z), "petg")
    box(f"ai.rail.{nm}.lip", M, "ปีกราง ทับขอบพื้นลิ้นชัก (กันลิ้นชักยก)", (lip[0], 3, DRAWER_FLOOR[1] + GAP_R), (lip[1], YB - 3, RAIL_Z), "petg")
# รางบน หน้า + หลัง (ผู้ใช้ 2026-12-19): รูปเดียวกับรางล่างกลับหัว ติดผนังหน้า / หลังตู้ด้านในใต้หลังคา = รางของชุดบน (กล้อง + ไฟบน)
#   ขอบเพดานชุดบนวิ่งในร่องระหว่างปีกรางกับหลังคา ; ราง 4 จุด: ล่างหน้า/หลัง = ชุดล่าง · บนหน้า/หลัง = ชุดบน
#   ผนังในลิ้นชัก (แกนกลาง ผนังขวา) เริ่มที่ FRAME_WALL_U0 = หลังปีกราง ; เพดานเริ่มที่ FRAME_U[0] ให้ขอบสอดเหนือปีก
RAIL_TOP_Z = 230.0                                     # ใต้หลังคา
for nm, u0, sg in (("f", 183.0, +1), ("b", 315.0, -1)):
    side = sorted((u0, u0 + sg * RAIL_W)); lip = sorted((u0 + sg * RAIL_W, u0 + sg * (RAIL_W + RAIL_LIP)))
    box(f"ai.rail.top.{nm}", M, f"รางบนชุดกล้อง ({'หน้า' if sg > 0 else 'หลัง'}) PETG ติดผนัง{'หน้า' if sg > 0 else 'หลัง'}ด้านในใต้หลังคา ; ปลายซ้ายปากบาน",
        (side[0], 3, 225.5 - RAIL_LIP), (side[1], YB - 3, RAIL_TOP_Z), "petg")
    box(f"ai.rail.top.{nm}.lip", M, "ปีกรางบน รับใต้ขอบเพดานชุดบน (ชุดบนวางบนปีกนี้ในเครื่อง)", (lip[0], 3, 225.5 - RAIL_LIP), (lip[1], YB - 3, 225.5 - GAP_R), "petg")
# ตัวหยุดที่ระยะดึง DRAWER_TRAVEL (ผู้ใช้ 2026-12-05 ทาง 1): ขอเกี่ยวบนพื้นลิ้นชักข้ามปีกรางหลัง ชนสลักพลิกที่ปลายรางหลังตรงปากตู้
#   สลักอยู่มุมล่างหลังของช่องเปิดซ้าย เอื้อมถึงตอนลิ้นชักดึงถึงตัวหยุด → ถอดปลั๊กรวม แล้วพลิกสลักขึ้น ดึงลิ้นชักออกทั้งชุด
STOP_LIP = (315.0 - RAIL_W - RAIL_LIP, 315.0 - RAIL_W)   # แนวปีกรางหลัง
STOP_Z = (RAIL_Z + GAP_R, RAIL_Z + 3.0)
LATCH_V = (YB - 6.0, YB - 3.0)                           # สลักบนปีกรางหลัง ชิดหน้าลิ้นชักตอนปิด
HOOK_V = (LATCH_V[0] - DRAWER_TRAVEL - 3.0, LATCH_V[0] - DRAWER_TRAVEL)
box("ai.drawer.stop.riser", M, "ตัวหยุดลิ้นชัก: เสาขอเกี่ยวบนพื้นลิ้นชัก (PETG พิมพ์ติดพื้น)", (STOP_LIP[0] - 3.0, HOOK_V[0], DRAWER_FLOOR[1]), (STOP_LIP[0], HOOK_V[1], STOP_Z[1]), "petg")
box("ai.drawer.stop.hook", M, "ตัวหยุดลิ้นชัก: ขอเกี่ยวข้ามปีกรางหลัง ชนสลักตอนดึงถึงตัวหยุด", (STOP_LIP[0], HOOK_V[0], STOP_Z[0]), (STOP_LIP[1], HOOK_V[1], STOP_Z[1]), "petg")
box("ai.rail.b.latch", M, f"สลักพลิกตัวหยุดลิ้นชัก (ปลายรางหลังตรงปากตู้ ; พลิกขึ้นเพื่อยกลิ้นชักออกทั้งชุด ; หยุดที่ {DRAWER_TRAVEL:g} มม.)",
    (STOP_LIP[0], LATCH_V[0], RAIL_Z), (STOP_LIP[1], LATCH_V[1], STOP_Z[1]), "petg")
box("ai.drawer.floor", M, "พื้นลิ้นชัก AI (PETG ; วิ่งในร่องระหว่างราง ; ปลายขวาชนผนังขวา = ตัวหยุด ; รับรางนำ K0 + เสาไฟส่องล่าง)",
    (183 + RAIL_W + GAP_R, 3, DRAWER_FLOOR[0]), (315 - RAIL_W - GAP_R, YB - 3, DRAWER_FLOOR[1]), "petg")
box("ai.roof", M, "หลังคาตู้ AI 5 มม.", (180, 0, 230), (318, YB, 235), blk, note="เจาะช่องสาย FFC กล้องเหนือกล้อง (กล้องอยู่ในชุดบนที่ล็อกค้างในตู้ สายขึ้นไป Pi 5 ตรง) + ช่องสาย 20×5")
# แกนกลางลิ้นชัก (ผู้ใช้ 2026-12-05): แผ่นตั้งกลาง + แผ่นกลางรับลูกปืน + ผนังกลาง + เสากลางหน้า/หลัง = PETG ชิ้นเดียว หนา 5 (เดิมซ้อน 5 ชิ้น ผนังกลาง/แผ่นกลางเป็นอะคริลิกดำ)
#   ~132 × 218 มม. พิมพ์นอนบนฐาน 260 × 260 · ลูกปืนกลางอยู่ชิ้นเดียวกับฐาน ไม่คลาดสะสมจากรอยต่อ · ช่องสวม S1 ตัวกลาง 2 ตัว · รู 604ZZ หาระยะจากชิ้นทดลอง
#   สีตามผลทดสอบผนังในตู้ระยะ 1 (ดำด้าน vs ขาว ; ผนังกลางอยู่ในภาพกล้อง) · โมเดลยังแยกเป็นกล่องตามชื่อเดิม (ไม่ใช่รอยต่อจริง)
# แนวโครงลิ้นชักเดียวกันทุกแผ่น (ผู้ใช้ 2026-12-05 "ให้เท่ากันเป็นแผ่นเดียวกัน ทำง่าย"): แกนกลาง ผนังขวา เพดาน ใช้ขอบเดียวกัน
#   ขอบหน้า u 186.5 (= พื้นลิ้นชัก / เพดาน ; แกนกลาง + ผนังขวา u 189.5 หลบปีกรางบนหน้า 2026-12-19) · ขอบหลัง u 314 (ห่างผนังหลังตู้ 1) · มุมล่างหน้าเว้า u < 208, z < 67 (ยกลิ้นชักออกต้องผ่านรางกระดูกงูหน้า + ปลายยึด)
#   · มุมล่างหลังบาก u > 308.5, z < 14.5 (หลบปีกรางหลัง + สลักตัวหยุดตอนยกออก) · ขอบบนชุดล่าง SPLIT_Z (ชุดบนเลื่อนผ่าน)
FRAME_U = (183 + RAIL_W + GAP_R, EXIT_SEAM[0])
FRAME_WALL_U0 = 183 + RAIL_W + RAIL_LIP + GAP_R       # ขอบหน้าแกนกลาง / ผนังขวา: หลังปีกรางบนหน้า (2026-12-19)
FRAME_NOTCH = (208.0, 67.0)
FRAME_LIP = (315 - RAIL_W - RAIL_LIP - GAP_R, RAIL_Z + 3.5)
SPINE = "แกนกลางลิ้นชัก (PETG ชิ้นเดียว)"
box("ai.divider", M, f"{SPINE}: ผนังกลางเหนือลูกกลิ้ง + ช่องสวม S1 ตัวกลาง 2 ตัว", (FRAME_WALL_U0, Y_DIV[0], 118), (FRAME_U[1], Y_DIV[1], 148), "petg")
# ชุดบน (ผู้ใช้ 2026-12-19 แบบ ก): เพดาน PETG รับไฟบน 4 เส้น + กล้องในช่องกลาง · ขอบหน้า/หลังวิ่งในรางบน
#   2026-12-20 (ผู้ใช้ แบบร่าง "รางประตูเลื่อน"): ไม่มีแถบหน้าแล้ว (หน้าลิ้นชักเต็มแผ่น) · ขาคานชุดบนบาง 2 มม. อยู่ด้านนอก (ชิดผนังหน้า/หลัง)
#   ประกบข้างคานบนของชุดล่างที่อยู่ด้านใน (ไม่ซ้อนบน-ล่าง) · ในเครื่องชุดบนวางบนปีกรางบน ; บนโต๊ะเพดานวางบนหัวคานชุดล่าง (ห่าง GAP_R
#   เท่ากับปีกราง → กล้องสูงเท่าในเครื่อง ภาพ dataset ตรงกัน) · ขาคานชุดบนประกบข้างคาน = ล็อกแนวหน้า-หลัง
#   หน้าลิ้นชักที่ปิดอยู่บังปลายซ้ายชุดบน = ล็อกในตู้ ; ถอดออก: ยกชุดล่างออกก่อน (motion.requires) ถอดสาย FFC ที่ Pi แล้วเลื่อนออก
# ช่องใต้หลังคา 0.5 → 1.5 มม. (ผู้ใช้ 2026-12-05): ลิ้นชักสูง 225 วิ่งรางล่างอย่างเดียว เอียงนิดเดียวก็ขูดหลังคา → เพดาน ไฟบน กล้อง ต่ำลง 1 มม.
#   ตำแหน่งตอนปิด: ดันสุดชนผนังขวาตู้ + รางล่าง (ผู้ใช้ 2026-12-05 ตัดหมุดนำ / ปลอกรับหมุดทิ้ง: ดันสุดก็ตรงแล้ว)
CEIL = (225.5, 228.5)
CAM_U, CAM_V = (228.0, 252.0), (Y_MID - 12.5, Y_MID + 12.5)
TOP_U = (FRAME_U[0], 315 - RAIL_W - GAP_R)             # เพดานชุดบน: ขอบสอดเหนือปีกรางบนหน้า/หลัง
BAR_T, SEAT_T = 2.0, 3.0                              # 2026-12-20 ขอบล่างคานทุกตัว + แผ่นปิดปลาย = SPLIT_Z + GAP_R ระดับเดียวกัน (ผู้ใช้: ดูเนียน) · ขาคานชุดบน (นอก) หนา 2 · คานบนชุดล่าง (ใน) หนา 3 ถึงใต้เพดาน GAP_R
_FB0, _BB1 = FRAME_WALL_U0, 315 - RAIL_W - RAIL_LIP - GAP_R   # แนวขอบหน้า / หลังโครงลิ้นชัก (หลังปีกรางบน)
TOP_BAR_U = {"f": (_FB0, _FB0 + BAR_T), "b": (_BB1 - BAR_T, _BB1)}                                   # นอก
SEAT_U = {"f": (_FB0 + BAR_T + GAP_R, _FB0 + BAR_T + GAP_R + SEAT_T), "b": (_BB1 - BAR_T - GAP_R - SEAT_T, _BB1 - BAR_T - GAP_R)}  # ใน
for nm, a, b in (("f", (TOP_U[0], 3), (CAM_U[0], YB - 3)), ("b", (CAM_U[1], 3), (TOP_U[1], YB - 3)),
                 ("r", (CAM_U[0], 3), (CAM_U[1], CAM_V[0])), ("l", (CAM_U[0], CAM_V[1]), (CAM_U[1], YB - 3))):
    box(f"ai.top.ceil.{nm}", M, "เพดานชุดบน (PETG ; รับไฟบน + กล้อง ; ขอบหน้า/หลังวิ่งรางบน)", (a[0], a[1], CEIL[0]), (b[0], b[1], CEIL[1]), "petg")
for nm, (bu0, bu1) in TOP_BAR_U.items():
    box(f"ai.top.bar.{nm}", M, f"ขาคานชุดบน ({'หน้า' if nm == 'f' else 'หลัง'}) ห้อยจากเพดาน ด้านนอก ประกบข้างคานบนชุดล่าง", (bu0, 3, SPLIT_Z + GAP_R), (bu1, YB - 3, CEIL[0]), "petg")
LY_R, LY_L = LANE["R"] - 4, LANE["L"] + 4
LED_Z = (CEIL[0] - 3, CEIL[0])                        # ไฟบนติดใต้เพดานลิ้นชัก (ต่ำลง 2.5 จากเดิม 226–229)
LED_U0 = SEAT_U["f"][1] + 1.0                         # ไฟบนเริ่มหลังคานบนหน้าชุดล่าง (เดิม 195)
box("ai.led.top.1", M, "LED บน", (LED_U0, LY_R - 10, LED_Z[0]), (300, LY_R, LED_Z[1]), "led")
box("ai.led.top.2", M, "LED บน", (LED_U0, LY_L, LED_Z[0]), (300, LY_L + 10, LED_Z[1]), "led")
box("ai.led.top.3", M, "LED บน", (LED_U0, LY_R, LED_Z[0]), (LED_U0 + 10, LY_L, LED_Z[1]), "led")
box("ai.led.top.4", M, "LED บน", (290, LY_R, LED_Z[0]), (300, LY_L, LED_Z[1]), "led")
# กล้องต่ำลง 1 มม. (ขอบบน 229 ห่างใต้หลังคา 1 มม. ให้ลิ้นชักเลื่อนได้) → เลนส์ถึงกึ่งกลางไข่ Ø48 บนลูกกลิ้ง 78.4 มม. (L9 ~81 เดิม) ; ตั้งค่าจริงก่อนเก็บ dataset
# 2026-12-05: ต่ำลงอีก 1 ตามเพดาน (ขอบบน 228 ห่างใต้หลังคา 2 มม.) → 77.4 มม. ปรับโฟกัสเลนส์ M12 ได้
CAM_Z = (215.6, 228.0)
box("ai.camera", M, "กล้อง IMX219 130° เลนส์ M12 ดูทั้ง 2 เลน (ในช่องกลางเพดานชุดบน ; ปรับโฟกัสตอนเลื่อนชุดบนออก ; สาย FFC ขึ้นช่องหลังคาไป Pi 5)", (CAM_U[0], CAM_V[0], CAM_Z[0]), (CAM_U[1], CAM_V[1], CAM_Z[1]), "pcb_green")
cyl("ai.camera.lens", M, "เลนส์กล้อง", (240, Y_MID, CAM_Z[0] - 1), 4.5, 2, "z", "sensor")
# แกนกลางไม่มีเสากลาง (ผู้ใช้ 2026-12-19): เดิมเสากลางหน้า/หลังยื่นจากผนังกลางขึ้นรับเพดาน เว้นช่องโล่งตรงกลางให้กล้องมองลง → ดูเป็นกรอบแปลก
#   ตัดเสาทิ้ง แกนกลางเป็นแผ่นเรียบขอบบนแนวเดียว z 148 ตลอด (ห้ามสูงกว่านี้: กล้องอยู่ตรงแนวแกนกลาง แผ่นสูงขึ้นจะบังภาพทั้ง 2 เลน)
#   เพดานรับด้วยหน้าลิ้นชัก + ผนังขวาลิ้นชัก + รางบน
ZR = 108.0
K0_S, K0_R = (213.0, 75.5), 12.0                      # แกน servo ตัวยกส่งไข่ (u, z) / รัศมีหมุด
K0_TH = math.degrees(math.asin(11.0 / K0_R))          # ±66.4° → หมุดขึ้นลง 22 มม.
K0_SLOT = (K0_S[1] - 11.0 - 3.0, K0_S[1] - 11.0 + 3.0) # ร่องแผ่นต่อ (ท่า REST) สูง 6 รอบหมุด Ø3
K0_SLOT_U = (K0_S[0] + K0_R * math.cos(math.radians(K0_TH)) - 2.5, K0_S[0] + K0_R + 2.0)
END_V = (3.5, 6.0)                                    # แผ่นรองปลาย: ห่างผนังขวา 0.5 / ห่างปลายลูกกลิ้งเลนขวา 0.5
RAMP_IN_TOP = lambda u: 123.1 - (u - 183.0) * (123.1 - 119.0) / (206.0 - 183.0)   # ผิวบนทางลาดเข้า (u 183 → 206)
# ฐาน servo K0 (ผู้ใช้ 2026-12-05: servo ลอย) PETG เลนละชิ้น: แผ่นตั้งหนา 3 มีช่องสวมตัว servo หูยึดวางบนแผ่น ขันสกรู M2 2 ตัว
# รางกระดูกงูหน้าวิ่งใต้ servo (u 190.5–207.5, z ≤ 66) → ขาลงพื้นได้แค่ด้านหลังช่องราง แล้วกรอบยื่นข้ามช่องรางมารับตัว servo
# ใต้ตัว servo ฝั่งหน้าไม่มีคาน (เลนซ้ายชิดปลายยึดรางกระดูกงู) : servo ยึดด้วยหูสกรู 2 ข้าง + วางบนขา
K0_MOUNT_T = 3.0
K0_MOUNT_COL_U = FRAME_NOTCH[0]                       # แนวเดียวกับมุมเว้าของโครงลิ้นชัก (ห่างปลายยึดรางกระดูกงูหน้า 0.5)
for L, yc in LANE.items():
    ly0, ly1 = LANE_Y[L]
    th = LNAME[L]
    # ทางลาดเข้า (2026-12-05): เดิมยึดได้แค่ขอบผนังกลาง → เลนซ้ายขยายชนหน้าลิ้นชัก / เลนขวาขยายชนผนังขวาลิ้นชัก (ยึดสกรูทั้งคู่)
    RAMP_V = (ly0, YB - 3) if L == "L" else (END_V[1], ly1)
    prism(f"ai.{L}.ramp", M, f"ทางลาดเข้าตู้ AI เลน{th}", "xz", [(183, RAMP_IN_TOP(183)), (206, RAMP_IN_TOP(206)), (206, RAMP_IN_TOP(206) - 3), (183, RAMP_IN_TOP(183) - 3)], RAMP_V, "acrylic_clear",
          note="ขอบผนังกลาง: ร่องในแกนกลางลิ้นชัก · " + ("ขอบซ้าย: สกรูเข้าหน้าลิ้นชัก" if L == "L" else "ขอบขวา: สกรูเข้าผนังขวาลิ้นชัก"))
    r1 = cyl(f"ai.{L}.roller1", M, "ลูกกลิ้ง 1 (ขับด้วย N20)", (216, yc, ZR), 10, ROLLER_L, "y", "silicone")
    r2 = cyl(f"ai.{L}.roller2", M, "ลูกกลิ้ง 2 (หมุนฟรี)", (254, yc, ZR), 10, ROLLER_L, "y", "silicone")
    group(f"roller.{L}", [r1, r2], {"type": "spin", "axis": [0, 1, 0], "rpm": 120, "drive": "N20 ตัวเดียวผ่านเพลา 1 ยาวทะลุทั้งสองเลน — สั่ง roller.L กับ roller.R พร้อมกันเสมอ",
                                    "pivots": {r1: [216, yc, ZR], r2: [254, yc, ZR]},
                                    "states": {"OFF": 0, "ON": 120}, "default": "OFF", "parent": "ai.drawer",
                                    "note": "ลูกกลิ้งทั้งสองหมุนทิศเดียวกัน ไข่หมุนสวน ~56 rpm"}, f"ลูกกลิ้งเลน{th}")
    k0 = [box(f"ai.{L}.k0.bar", M, "ตัวยกส่งไข่: คานล่าง", (228, yc - 20.5, 63), (234, yc + 20.5, 66), "acrylic_cut",
              note="คานล่าง + นิ้วดัน 2 นิ้ว ตัดเป็นแผ่นตัว U ชิ้นเดียวจากอะคริลิก 6 มม."),
          box(f"ai.{L}.k0.prong1", M, "ตัวยกส่งไข่: นิ้วยก", (228, yc - 20.5, 66), (234, yc - 15.5, 96), "acrylic_cut"),
          box(f"ai.{L}.k0.prong2", M, "ตัวยกส่งไข่: นิ้วยก", (228, yc + 15.5, 66), (234, yc + 20.5, 96), "acrylic_cut"),
          # แผ่นต่อตัวยกส่งไข่ (scotch yoke): ร่องแนวนอนให้หมุดบนแขน servo วิ่ง → servo หมุน ±K0_TH แล้ว ตัวยกส่งไข่ ขึ้นลงตรง 22 มม.
          box(f"ai.{L}.k0.yoke.lo", M, "แผ่นต่อตัวยกส่งไข่ ใต้ร่อง (อะคริลิก 2 มม.)", (212, yc + 17, K0_SLOT[0] - 4), (228, yc + 19, K0_SLOT[0]), "acrylic_cut"),
          box(f"ai.{L}.k0.yoke.hi", M, "แผ่นต่อตัวยกส่งไข่ เหนือร่อง", (212, yc + 17, K0_SLOT[1]), (228, yc + 19, K0_SLOT[1] + 4.5), "acrylic_cut"),
          box(f"ai.{L}.k0.yoke.l", M, "แผ่นต่อตัวยกส่งไข่ ปลายร่องหน้า", (212, yc + 17, K0_SLOT[0]), (K0_SLOT_U[0], yc + 19, K0_SLOT[1]), "acrylic_cut"),
          box(f"ai.{L}.k0.yoke.r", M, "แผ่นต่อตัวยกส่งไข่ ปลายร่องหลัง (ยึดคานล่างตัวยกส่งไข่)", (K0_SLOT_U[1], yc + 19 - 2, K0_SLOT[0]), (228, yc + 19, K0_SLOT[1]), "acrylic_cut")]
    group(f"k0.{L}", k0, {"type": "translate", "axis": [0, 0, 1], "states": {"REST": 0, "KICK": 22}, "default": "REST", "parent": "ai.drawer",
                           "note": "ดันไข่ให้กลิ้งข้ามลูกกลิ้ง 2 ลงทางลาดไปแท่นพักไข่สถานี 1 (เลนซ้าย) / 2 (เลนขวา)"}, f"ตัวยกส่งไข่ เลน{th}")
    box(f"ai.{L}.k0.guide1", M, "รางนำตัวยกส่งไข่", (222, yc - 24, DRAWER_FLOOR[1]), (240, yc - 21, 97), "acrylic_clear")
    box(f"ai.{L}.k0.guide2", M, "รางนำตัวยกส่งไข่", (222, yc + 21, DRAWER_FLOOR[1]), (240, yc + 24, 97), "acrylic_clear")
    servo(f"ai.{L}.k0.servo", M, "เซอร์โวตัวยกส่งไข่ MG90S (แกนชี้ไปทางผนังซ้ายของเลน ขับ scotch yoke)", (K0_S[0], 0, K0_S[1]), (yc - 10.7, yc + 12.0), length_dir=-1, out=+1)
    sv, tb = (next(p for p in parts if p["id"] == f"ai.{L}.k0.servo{s}") for s in ("", ".tabs"))
    (su0, _, sz0), (su1, _, sz1) = sv["min"], sv["max"]
    tu0, tu1 = tb["min"][0], tb["max"][0]
    my = (tb["min"][1] - K0_MOUNT_T, tb["min"][1])      # แผ่นอยู่ใต้หูยึด (ฝั่งตัว servo)
    km = f"ฐาน servo K0 เลน{th} (PETG ชิ้นเดียว)"
    box(f"ai.{L}.k0.mount.top", M, f"{km}: คานบนเหนือตัว servo", (tu0, my[0], sz1), (tu1, my[1], sz1 + 3.0), "petg")
    box(f"ai.{L}.k0.mount.side.f", M, f"{km}: ข้างหน้า (รูสกรู M2 หูยึด)", (tu0, my[0], sz0), (su0, my[1], sz1), "petg")
    box(f"ai.{L}.k0.mount.side.b", M, f"{km}: ข้างหลัง (รูสกรู M2 หูยึด)", (su1, my[0], sz0), (tu1, my[1], sz1), "petg")
    box(f"ai.{L}.k0.mount.col", M, f"{km}: ขาลงพื้นลิ้นชัก หลังช่องรางกระดูกงู (ยึดสกรูจากใต้พื้น)", (K0_MOUNT_COL_U, my[0], DRAWER_FLOOR[1]), (tu1, my[1], sz0), "petg")
    k0h = [box(f"ai.{L}.k0.horn", M, f"แขน servo ตัวยกส่งไข่ ยาว {K0_R:g} (ท่าอ้างอิงชี้ไปหลังเครื่อง)", (K0_S[0] - 4, yc + 13.5, K0_S[1] - 3), (K0_S[0] + K0_R + 2, yc + 16, K0_S[1] + 3), "servo_horn"),
           cyl(f"ai.{L}.k0.horn.pin", M, "หมุดปลายแขน servo วิ่งในร่องแผ่นต่อตัวยกส่งไข่", (K0_S[0] + K0_R, yc + 17.25, K0_S[1]), 1.5, 3.5, "y", "metal")]
    group(f"k0.{L}.horn", k0h, {"type": "rotate", "pivot": [K0_S[0], yc, K0_S[1]], "axis": [0, 1, 0],
                                "states": {"REST": round(K0_TH, 2), "KICK": round(-K0_TH, 2)}, "default": "REST", "follows": f"k0.{L}", "parent": "ai.drawer",
                                "note": f"servo ตัวยกส่งไข่ หมุน ±{K0_TH:.1f}° หมุดยกแผ่นต่อตัวยกส่งไข่ ขึ้นลง {2 * K0_R * math.sin(math.radians(K0_TH)):.0f} มม. (scotch yoke)"}, f"แขน servo ตัวยกส่งไข่ เลน{th}")
    box(f"ai.{L}.candle.post", M, "เสาไฟส่องล่าง (ตั้งบนพื้นลิ้นชัก)", (236, yc - 2, DRAWER_FLOOR[1]), (240, yc + 2, 92), "acrylic_clear")
    cyl(f"ai.{L}.candle.led", M, "COB LED ส่องล่าง", (238, yc, 94), 10, 4, "z", "led")
    # ทางลาดออก 2 ท่อน (ผู้ใช้ 2026-12-05): ท่อนในไปกับลิ้นชัก (ถอดล้างได้ ; ยึดผนังขวาลิ้นชัก/แกนกลาง/หน้าลิ้นชัก) · ท่อนนอกยึดตาย ลอดช่องผนังหลังถึงแท่นพักไข่
    #   รอยต่อขนานทิศเลื่อน → ท่อนในเลื่อนผ่านท่อนนอกด้านข้างได้ · ต้นท่อนนอกต่ำกว่าปลายท่อนใน EXIT_DROP (ขั้นลงเท่านั้น) ปลายท่อนนอกคงที่ RAMP1
    ex_v = (END_V[1], Y_DIV[0]) if L == "R" else (Y_DIV[1], YB - 3)
    zin = lambda u: RAMP0[1] + (u - RAMP0[0]) * t(RAMP_DEG)
    th3 = 3 / c(RAMP_DEG)
    prism(f"ai.{L}.exit.ramp", M, f"ทางลาดออก ท่อนใน (ไปกับลิ้นชัก) ลูกกลิ้ง 2 → รอยต่อหน้าผนังหลัง ลาด {-RAMP_DEG:.1f}°", "xz",
          [RAMP0, (EXIT_SEAM[0], zin(EXIT_SEAM[0])), (EXIT_SEAM[0], zin(EXIT_SEAM[0]) - th3), (RAMP0[0], RAMP0[1] - th3)], ex_v, "acrylic_clear",
          note="เต็มความกว้างระหว่างผนังลิ้นชัก / แกนกลาง (ยึดขอบทั้งสองข้าง ; ขอบแกนกลางยึดเดือยใต้ผนังกลาง)")
    z_out0 = zin(EXIT_SEAM[1]) - EXIT_DROP
    prism(f"ai.{L}.exit.ramp.out", M, f"ทางลาดออก ท่อนนอก (ยึดตาย) ลอดช่องผนังหลัง → แท่นพักไข่สถานี {LANE_ST[L]} (ต่ำกว่าท่อนใน {EXIT_DROP:g} มม. ที่รอยต่อ)", "xz",
          [(EXIT_SEAM[1], z_out0), RAMP1, (RAMP1[0], RAMP1[1] - th3), (EXIT_SEAM[1], z_out0 - th3)], (yc - SPAN, yc + SPAN), "acrylic_clear",
          note="ยึดขอบล่างช่องเลนของผนังหลังตู้ AI")

# S2 เซนเซอร์ไข่ออกตู้ AI (L22 ; ผู้ใช้ 2026-12-20): โมดูล IR 4 ช่องรุ่นเดียวกับ S1 (หัวเล็ก 25 × 12 ตามร้าน) หันหน้าเข้าหากันข้ามเลนเป็น break beam
#   แนวแสงอยู่หลังผนังหลังตู้ AI เหนือทางลาดออกท่อนนอก → จับไข่ค้างที่ม่านยาง / รอยต่อทางลาด / ปลายทางลาด ; ชิ้นยึดตาย (ไม่อยู่ในลิ้นชัก สายไม่ต้องวิ่งตามรางกระดูกงู)
#   หลอดของหัวเล็กมาจากร้านถูกดัดนอนชี้ออกปลายแผ่น (ใช้วางราบ) → ดัดกลับตั้งฉากกับแผ่นแบบตอนบัดกรี (ผู้ใช้ 2026-12-20) แผ่นปริ้นตั้งขนานขอบเลน หลอดชี้ข้ามเลน
#   แผ่นตั้ง (สูง 25 ตาม z × กว้าง 12 ตามทิศไข่ไหล) ในซอง PETG ติดผิวหลังผนังหลังตู้ AI ; หลอดที่ใช้อยู่ที่ขอบบนแผ่น ฝั่งชิดผนัง (ห่างไข่ที่พักบนแท่นมากกว่า)
#   หลอดที่ไม่ใช้ (ตัวรับของหัวส่ง / LED ของหัวรับ) ตัดทิ้ง (ผู้ใช้ 2026-12-20) → ไม่มีชิ้นยื่นเข้าเลนเกินจำเป็น
#   แนวแสงต่ำ: กึ่งกลางหลอดสูงกว่าผิวทางลาด BEAM_LIFT (ผู้ใช้ 2026-12-20) → ไข่ที่เบียดขอบเลนไม่ชนหลอด ; ผิวล่างหลอดต่ำกว่าผิวทางลาด → บากขอบทางลาดใต้หลอด (ทะลุ)
#   ตัวกลาง 2 แผ่น (ตัวรับเลนขวา + ตัวส่งเลนซ้าย) หันหลังชนกันมีแผ่นกั้นบางในช่องระหว่างทางลาดสองเลน · ขนาดหลอด / แผ่น / ขาต่อ เป็นค่าประมาณ รอวัดของจริง
BEAM_LIFT = 1.5                                        # กึ่งกลางหลอด S1 / S2 สูงกว่าผิวทางลาดที่แนวแสง
NOTCH_PAD = 0.5                                        # ระยะเผื่อรอยบากทางลาด / รูหลอด รอบหลอด

def clip_u(pts, lo, hi):
    """ตัดรูปหลายเหลี่ยมนูน (u, z) ให้เหลือช่วง lo ≤ u ≤ hi"""
    def half(poly, k, ge):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            ip, iq = (p[0] >= k, q[0] >= k) if ge else (p[0] <= k, q[0] <= k)
            if ip: out.append(tuple(p))
            if ip != iq:
                out.append((k, p[1] + (k - p[0]) / (q[0] - p[0]) * (q[1] - p[1])))
        return out
    poly = half(half(pts, lo, True), hi, False)
    area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2 if len(poly) >= 3 else 0
    return poly if abs(area) > 1e-3 else []

def notch(pid, ur, vr, why):
    """บากทะลุแถบขอบของทางลาด (prism ระนาบ xz) ช่วง u ur × v vr ; ชิ้นหลักคง id (หน้าตัดเดิม แคบลง) แถบขอบรอบรอยบาก = .nN"""
    p = next(q for q in parts if q["id"] == pid)
    e0, e1 = p["extrude"]
    v0, v1 = max(vr[0], e0), min(vr[1], e1)
    if v1 - v0 <= 1e-6: return
    at0, at1 = abs(v0 - e0) < 1e-6, abs(v1 - e1) < 1e-6
    assert at0 or at1, f"{pid}: บากได้เฉพาะแถบขอบ"
    p["extrude"] = [R1(v1), R1(e1)] if at0 else [R1(e0), R1(v0)]
    us = [x for x, _ in p["points"]]
    n = 1
    for lo, hi in ((min(us), ur[0]), (ur[1], max(us))):
        poly = clip_u(p["points"], lo, hi) if hi > lo else []
        if not poly: continue
        while any(q["id"] == f"{pid}.n{n}" for q in parts): n += 1
        prism(f"{pid}.n{n}", p["module"], p["name"].split(" (แถบขอบ")[0] + f" (แถบขอบรอบรอยบาก{why})", "xz", poly, (v0, v1), p["material"])

RAMP_OUT_TOP = lambda u: z_out0 + (u - EXIT_SEAM[1]) * (RAMP1[1] - z_out0) / (RAMP1[0] - EXIT_SEAM[1])   # ผิวบนทางลาดออกท่อนนอก
S2_PCB_U = (319.0, 331.0)                              # แผ่นปริ้นตามทิศไข่ไหล (กว้าง 12) ; หน้า 318–319 = รางซองฝั่งผนัง
S2_PCB_T = 1.6
S2_EL_R, S2_EL_H = 2.5, 8.6                            # หลอด 5 มม. สูงจากผิวแผ่น (ตั้งตรงแบบตอนบัดกรี)
S2_EL_U = 322.0                                        # กึ่งกลางหลอดที่ใช้ (ชิดผนัง = แนวแสง)
S2_Z = RAMP_OUT_TOP(S2_EL_U) + BEAM_LIFT               # แนวแสง
S2_PCB_Z = (S2_Z + S2_EL_R - 25.0, S2_Z + S2_EL_R)     # สูง 25 ; ขอบบนเสมอขอบบนหลอด
S2_BACK = 1.2                                          # แผ่นหลังซอง (ข้าง) ; แผ่นกั้นตัวกลาง S2_RIB
S2_RIB = 1.0
S2_HDR = ((321.2, 328.8), (S2_PCB_Z[0] - 6.0, S2_PCB_Z[0] + 2.5), 2.5)   # ขาต่อ 3 ขาแบบงอ ที่ขอบล่างแผ่นฝั่งหลอด: ช่วง u × ช่วง z × หนา (ขาชี้ลง)
_mid = (Y_DIV[0] + Y_DIV[1]) / 2
S2_PCB_V = {                                           # (เลน, บทบาท) → (ผิวหลังแผ่น, ทิศหลอดชี้เข้าเลน) ; แบบเดียวกับ S1: ตัวส่งเลนขวาข้างขวาสุด ตัวรับเลนซ้ายข้างซ้ายสุด
    ("R", "tx"): (S2_BACK, +1), ("R", "rx"): (_mid - S2_RIB / 2, -1),
    ("L", "tx"): (_mid + S2_RIB / 2, +1), ("L", "rx"): (YB - S2_BACK, -1)}
S2_ROLE = {"tx": ("ตัวส่ง", "LED IR"), "rx": ("ตัวรับ", "ตัวรับ IR")}
_s2_v = {}
for (L, role), (vb, sg) in S2_PCB_V.items():
    vf = vb + sg * S2_PCB_T                            # ผิวหน้าแผ่น (ฝั่งหลอด)
    th, used = S2_ROLE[role]
    pid = f"ai.{L}.s2.{role}"
    edge = LANE_Y[L][0] if sg > 0 else LANE_Y[L][1]
    tip = vf + sg * S2_EL_H
    cyl(pid, M, f"เซนเซอร์ไข่ออกตู้ AI (S2) เลน{LNAME[L]} {th}: {used} ตั้งฉากแผ่นปริ้น ชี้ข้ามเลน (หลอดที่ไม่ใช้ของหัวตัดทิ้ง)", (S2_EL_U, vf + sg * S2_EL_H / 2, S2_Z), S2_EL_R, S2_EL_H, "y",
        "ir_led" if role == "tx" else "sensor", note=f"ยื่นเข้าเลน {abs(tip - edge):.1f} มม. จากขอบช่องเลน ; กึ่งกลางหลอดสูงกว่าผิวทางลาด {BEAM_LIFT:g}")
    notch(f"ai.{L}.exit.ramp.out", (S2_EL_U - S2_EL_R - NOTCH_PAD, S2_EL_U + S2_EL_R + NOTCH_PAD), sorted((vf, tip + sg * NOTCH_PAD)), f"ใต้หลอด S2 {th}")
    pv = sorted((vb, vf))
    box(f"{pid}.pcb", M, f"แผ่นปริ้นหัว S2 เลน{LNAME[L]} {th} (ตั้งขนานขอบเลน ในซอง PETG หลังผนังหลังตู้ AI)", (S2_PCB_U[0], pv[0], S2_PCB_Z[0]), (S2_PCB_U[1], pv[1], S2_PCB_Z[1]), "pcb_red")
    hv = sorted((vf, vf + sg * S2_HDR[2]))
    box(f"{pid}.hdr", M, "ขาต่อ 3 ขาแบบงอ (+ / − / สัญญาณ) ชี้ลง สายไปบอร์ดหลักโมดูล IR", (S2_HDR[0][0], hv[0], S2_HDR[1][0]), (S2_HDR[0][1], hv[1], S2_HDR[1][1]), "pcb_black")
    _s2_v.setdefault("r" if role == "tx" and L == "R" else "l" if role == "rx" and L == "L" else "m", []).extend(pv)
# ซอง PETG (ผู้ใช้ 2026-12-20 "ทำที่ใส่ให้พอดีกับขนาด"): ติดผิวหลังผนังหลังตู้ AI (กาว + สกรู M2 เข้าเสาผนัง) · แผ่นปริ้นสวมลงจากด้านบนตามร่องในราง 2 ข้าง วางบนบ่า
#   ข้าง: แผ่นหลังอยู่นอกขอบเลน (ขวาติดเสาตู้หลัง) · ตัวกลาง: แผ่นกั้นบาง S2_RIB ระหว่าง 2 แผ่น · ร่องรางลึก 0.8 (ไม่ได้ขึ้นรูปทรง)
for nm, vs in _s2_v.items():
    v0, v1 = min(vs), max(vs)
    if nm == "r": bp = (0.0, S2_BACK)
    elif nm == "l": bp = (YB - S2_BACK, YB)
    else: bp = (_mid - S2_RIB / 2, _mid + S2_RIB / 2)
    v0, v1 = min(v0, bp[0]), max(v1, bp[1])
    box(f"ai.wall.back.s2.mount.{nm}", M, "ซอง S2 (PETG): " + ("แผ่นกั้นกลางระหว่าง 2 แผ่นปริ้น" if nm == "m" else "แผ่นหลังซอง"), (S2_PCB_U[0], bp[0], S2_PCB_Z[0]), (S2_PCB_U[1], bp[1], S2_PCB_Z[1]), "petg")
    box(f"ai.wall.back.s2.ledge.{nm}", M, "ซอง S2 (PETG): บ่ารองขอบล่างแผ่นปริ้น", (S2_PCB_U[0], v0, S2_PCB_Z[0] - 2.0), (S2_PCB_U[1], v1, S2_PCB_Z[0]), "petg")
    box(f"ai.wall.back.s2.rail.f.{nm}", M, "ซอง S2 (PETG): รางฝั่งผนัง (ร่องสวมขอบแผ่นปริ้น ; ติดผิวหลังเสาผนังหลัง)", (318.0, v0, S2_PCB_Z[0] - 2.0), (S2_PCB_U[0], v1, S2_PCB_Z[1]), "petg")
    box(f"ai.wall.back.s2.rail.b.{nm}", M, "ซอง S2 (PETG): รางฝั่งแท่นพัก (ร่องสวมขอบแผ่นปริ้น)", (S2_PCB_U[1], v0, S2_PCB_Z[0] - 2.0), (S2_PCB_U[1] + 1.0, v1, S2_PCB_Z[1]), "petg")

# ลูกกลิ้ง: เพลา 2 เส้นยาวทะลุทั้งสองเลน (ผู้ใช้ 2026-11-22: N20 ตัวเดียว ; พิมพ์น้อยที่สุด)
# เพลา 1 (ขับ) ต่อ N20 ฝั่งซ้ายผ่านข้อต่อยืดหยุ่น KR459 3→4 มม. ; เพลา 2 หมุนฟรี ; ลูกกลิ้งทั้ง 4 ลูกติดกาวกับเพลาของตัวเอง
# ลิ้นชัก AI (ผู้ใช้ 2026-12-04): ลูกปืน 604ZZ อัดในรู Ø12 ของหน้าลิ้นชัก (ผนังซ้าย) + แผ่นกลาง ; ปลายขวารับด้วยลูกปืนจิ๋ว MR74ZZ (4 × 7 × 2.5)
# ในแผ่นรองปลายบนพื้นลิ้นชัก (ช่องปลายลูกกลิ้ง–ผนังขวา 3.5 มม. ใส่ 604ZZ หนา 4 ไม่ได้) → เพลาละ 3 ตลับ ; แผ่นรองพิมพ์บาง งอตามแนวเพลาได้ ไม่บีบเพลา
# ชุดลูกกลิ้งอยู่ในลิ้นชักครบ ไม่ต้องสวมปลายเพลาเข้าผนังตอนดันกลับ
CPL_L, CPL_R = 25.0, 9.5                              # ข้อต่อ KR459 ยาว 25 Ø19
N20_L = 25.0
SHAFT_V0 = END_V[0]                                   # ปลายขวาของเพลา = ผิวนอกแผ่นรองปลาย (ทะลุลูกปืน MR74ZZ)
cyl("ai.shaft1", M, "เพลาลูกกลิ้ง 1 (ขับ) สแตนเลส Ø4 ยาวทะลุ 2 เลน", (216, (SHAFT_V0 + YB + 10) / 2, ZR), 2, YB + 10 - SHAFT_V0, "y", "metal",
    note="ปลายซ้ายเข้าข้อต่อ 10 มม. ; ปลายขวาในลูกปืน MR74ZZ ของแผ่นรองปลาย")
cyl("ai.shaft2", M, "เพลาลูกกลิ้ง 2 (หมุนฟรี) สแตนเลส Ø4 ยาวทะลุ 2 เลน", (254, (SHAFT_V0 + YB) / 2, ZR), 2, YB - SHAFT_V0, "y", "metal",
    note="ปลายขวาในลูกปืน MR74ZZ ของแผ่นรองปลาย")
# แกนกลางส่วนล่าง (ผู้ใช้ 2026-12-05): แผ่นเต็มจากพื้นลิ้นชักถึงใต้ผนังกลาง ใต้ลูกกลิ้งถึงใต้ทางลาดออกท่อนใน (รับขอบกลางทางลาดออก 2 เลน) ขอบตามแนวโครง FRAME_*
box("ai.shaft.mid", M, f"{SPINE}: แถบกลาง เหนือมุมเว้า ถึงใต้ผนังกลาง รับลูกปืนกลางเพลา 1 และ 2 + ขอบกลางทางลาดเข้า / ทางลาดออกท่อนใน",
    (FRAME_WALL_U0, Y_DIV[0], FRAME_NOTCH[1]), (FRAME_U[1], Y_DIV[1], 118), "petg", note="รู Ø12 อัด 604ZZ 2 ตลับ (ระยะเผื่อรูหาจากชิ้นทดลองร่องราง)")
box("ai.drawer.web", M, f"{SPINE}: ส่วนล่างหลังมุมเว้า (ยึดสกรูจากใต้พื้น)",
    (FRAME_NOTCH[0], Y_DIV[0], FRAME_LIP[1]), (FRAME_U[1], Y_DIV[1], FRAME_NOTCH[1]), "petg")
box("ai.drawer.web.foot", M, f"{SPINE}: ขอบล่างบนพื้นลิ้นชัก (บากหลบปีกรางหลัง)",
    (FRAME_NOTCH[0], Y_DIV[0], DRAWER_FLOOR[1]), (FRAME_LIP[0], Y_DIV[1], FRAME_LIP[1]), "petg")
# ผนังขวาลิ้นชัก (ผู้ใช้ 2026-12-05: แผ่นรองปลายเพลาขวาทำเต็มแผ่นเหมือนฝั่งซ้าย) PETG หนา 2.5 ชิดผนังขวาของตู้ (ห่าง 0.5) พิมพ์ชิ้นเดียว ขอบตามแนวโครง FRAME_*
#   ลิ้นชักเป็นกรอบปิด 4 ด้าน (พื้น หน้าลิ้นชัก ผนังขวา เพดาน) → เพดานฝั่งขวาไม่ยื่นลอยจากเสากลาง ; แทนแขนห้อยขวา (ตัดทิ้ง)
#   รับ: ลูกปืน MR74ZZ ปลายเพลา 2 ตลับ · ตัวส่ง S1 เลนขวา · ขอบนอกทางลาดเข้า + ทางลาดออกท่อนใน เลนขวา · ขอบบนยึดเพดาน
#   โมเดลแบ่งกล่องเพื่อให้ check.py ตรวจช่องรางกระดูกงูด้วยกรอบสี่เหลี่ยมได้ (ของจริงแผ่นเดียว)
SIDE_R = "ผนังขวาลิ้นชัก (PETG ชิ้นเดียว)"
box("ai.drawer.end", M, f"{SIDE_R}: ช่วงกลางถึงขอบบนชุดล่าง รับลูกปืน MR74ZZ 4×7×2.5 ปลายเพลาลูกกลิ้ง 2 ตลับ + ขอบทางลาดออกท่อนในเลนขวา",
    (FRAME_NOTCH[0], END_V[0], DRAWER_FLOOR[1]), (FRAME_LIP[0], END_V[1], SPLIT_Z), "petg")
box("ai.drawer.end.f", M, f"{SIDE_R}: ช่วงหน้า เหนือมุมเว้า รับตัวส่ง S1 เลนขวา + ขอบนอกทางลาดเข้าเลนขวา",
    (FRAME_WALL_U0, END_V[0], FRAME_NOTCH[1]), (FRAME_NOTCH[0], END_V[1], SPLIT_Z), "petg")
box("ai.drawer.end.t", M, f"{SIDE_R}: ช่วงท้าย (บากล่างหลบปีกรางหลัง)",
    (FRAME_LIP[0], END_V[0], FRAME_LIP[1]), (FRAME_U[1], END_V[1], SPLIT_Z), "petg")
# S1 เซนเซอร์นับไข่เข้า (L18 ; แก้ 2026-12-20 ตามผู้ใช้ แบบเดียวกับ S2 L22): หัวเล็กดัดหลอดกลับตั้งฉากแผ่นแบบตอนบัดกรี · หลอดที่ไม่ใช้ตัดทิ้ง · ไม่ใช้ขาต่อ (บัดกรีสายตรง เดินในโครง)
#   แนวแสงต่ำ: กึ่งกลางหลอดสูงกว่าผิวทางลาดเข้า BEAM_LIFT · บากขอบทางลาดเข้าใต้หลอด · แผ่นปริ้นฝังลึก หลอดยื่นเข้าเลนแค่ ~5 มม. (ไข่ที่เบียดขอบเลนไม่ชนหลอด)
#   ตัวส่งเลนขวา: ยึดกับตู้ (ไม่อยู่ในลิ้นชัก) แผ่นสวมช่องเจาะในผนังขวาอะคริลิก ปิดหลังด้วยแผ่น PETG เสมอผิวนอก · หลอดลอดช่องห่าง 0.5 + รูผนังขวาลิ้นชัก
#     ลิ้นชักเลื่อนตามแนวแกนหลอด → ดึงลิ้นชักออก รูผนังขวาลิ้นชักถอดพ้นปลายหลอดเอง (สายวิ่งในตู้ ไม่ผ่านรางกระดูกงู)
#   ตัวรับเลนขวา + ตัวส่งเลนซ้าย: ฝังในช่องแกนกลาง (หนา 5) วางเหลื่อมกันตามทิศไข่ไหล แผ่นละฝั่ง เหลือแผ่นกั้นกลาง 1.8 ; หลอดลอดรูในแกนกลางไปอีกเลน
#   ตัวรับเลนซ้าย: บ่านูน PETG นอกหน้าลิ้นชัก (แผ่นปริ้นอยู่นอกผนัง) หลอดลอดรูหน้าลิ้นชัก ; แผ่นอยู่หน้าฉากยึด N20 / ข้อต่อ
#   แนวแสงเลนซ้าย u 193 / เลนขวา u 205 (ต่างกันเพราะแผ่นตัวกลางวางเหลื่อม) ; ขนาดหลอด / แผ่น เป็นค่าประมาณ รอวัดของจริง
S1_EL_U = {"L": 193.0, "R": 205.0}                     # แนวแสง (กึ่งกลางหลอดที่ใช้ ห่างขอบแผ่น 3)
S1_Z = {L: RAMP_IN_TOP(u) + BEAM_LIFT for L, u in S1_EL_U.items()}
S1_PCB_Z = {L: (z + S2_EL_R - 25.0, z + S2_EL_R) for L, z in S1_Z.items()}
S1_PCB_U = {"L": (190.0, 202.0), "R": (196.0, 208.0)}  # กว้าง 12 ตามทิศไข่ไหล
S1_FACE = {                                            # (เลน, บทบาท) → (ผิวหน้าแผ่น = ฐานหลอด, ทิศหลอด, ผิวผนังฝั่งเลน)
    ("R", "tx"): (3.0, +1, END_V[1]),                  # แผ่น v 1.4–3.0 ในช่องผนังขวาอะคริลิก (หนา 3) ; ฝาปิด PETG v 0–1.4
    ("R", "rx"): (Y_DIV[1] - S2_PCB_T, -1, Y_DIV[0]),  # แผ่นชิดผิวแกนกลางฝั่งเลนซ้าย หลอดลอดแกนกลางไปเลนขวา
    ("L", "tx"): (Y_DIV[0] + S2_PCB_T, +1, Y_DIV[1]),  # แผ่นชิดผิวแกนกลางฝั่งเลนขวา หลอดลอดแกนกลางไปเลนซ้าย
    ("L", "rx"): (YB, -1, YB - 3)}                     # แผ่นนอกหน้าลิ้นชัก v 163–164.6 ในบ่านูน
S1_POCKET = {("R", "tx"): ["ai.wall.right.a"], ("R", "rx"): ["ai.divider", "ai.shaft.mid"], ("L", "tx"): ["ai.divider", "ai.shaft.mid"], ("L", "rx"): []}
S1_HOLE = {("R", "tx"): ["ai.drawer.end.f"], ("R", "rx"): ["ai.divider", "ai.shaft.mid"], ("L", "tx"): ["ai.divider", "ai.shaft.mid"], ("L", "rx"): ["ai.drawer.front"]}
S1_WHERE = {("R", "tx"): "ช่องผนังขวาตู้ AI (ยึดกับตู้ ไม่อยู่ในลิ้นชัก)", ("R", "rx"): "ช่องแกนกลางลิ้นชัก ฝั่งเลนซ้าย", ("L", "tx"): "ช่องแกนกลางลิ้นชัก ฝั่งเลนขวา", ("L", "rx"): "บ่านูนนอกหน้าลิ้นชัก"}

def carve(prefixes, hmn, hmx, why):
    """เจาะช่องสี่เหลี่ยม (กรอบสร้าง) ออกจากกล่องที่ id ขึ้นต้นด้วย prefixes → แบ่งเป็นกล่องรอบช่อง ; ชิ้นใหญ่สุดคง id เดิม ที่เหลือ .pN"""
    global parts
    out = []
    for q in parts:
        if q["shape"] != "box" or not any(q["id"] == x or q["id"].startswith(x + ".p") for x in prefixes):
            out.append(q); continue
        mn, mx = q["min"], q["max"]
        h0 = [max(mn[i], hmn[i]) for i in range(3)]; h1 = [min(mx[i], hmx[i]) for i in range(3)]
        if any(h1[i] - h0[i] <= 1e-6 for i in range(3)):
            out.append(q); continue
        sl = [((mn[0], mn[1], mn[2]), (h0[0], mx[1], mx[2])), ((h1[0], mn[1], mn[2]), (mx[0], mx[1], mx[2])),
              ((h0[0], mn[1], mn[2]), (h1[0], h0[1], mx[2])), ((h0[0], h1[1], mn[2]), (h1[0], mx[1], mx[2])),
              ((h0[0], h0[1], mn[2]), (h1[0], h1[1], h0[2])), ((h0[0], h0[1], h1[2]), (h1[0], h1[1], mx[2]))]
        sl = [(a, b) for a, b in sl if all(b[i] - a[i] > 1e-6 for i in range(3))]
        sl.sort(key=lambda ab: -((ab[1][0] - ab[0][0]) * (ab[1][1] - ab[0][1]) * (ab[1][2] - ab[0][2])))
        base = next(x for x in prefixes if q["id"] == x or q["id"].startswith(x + ".p"))
        used = {x["id"] for x in parts} | {x["id"] for x in out}
        for k, (a, b) in enumerate(sl):
            nq = dict(q, min=[R1(v) for v in a], max=[R1(v) for v in b])
            if k:
                n = 1
                while f"{base}.p{n}" in used: n += 1
                nq["id"] = f"{base}.p{n}"; used.add(nq["id"])
                nq["name"] = q["name"].split(" (รอบช่อง")[0] + f" (รอบช่อง{why})"
            out.append(nq)
    parts[:] = out

for (L, role), (face, sg, wall) in S1_FACE.items():
    th, used = S2_ROLE[role]
    pid = f"ai.{L}.s1.{role}"
    zb, (pu0, pu1), uc = S1_Z[L], S1_PCB_U[L], S1_EL_U[L]
    pz0, pz1 = S1_PCB_Z[L]
    pv = sorted((face - sg * S2_PCB_T, face))
    tip = face + sg * S2_EL_H
    hr = S2_EL_R + NOTCH_PAD                           # รัศมีรูลอดหลอด (Ø6 ; ขอบรูเสมอขอบช่องแผ่น)
    if S1_POCKET[(L, role)]:
        carve(S1_POCKET[(L, role)], (pu0, pv[0] if role != "tx" or L != "R" else 0.0, pz0), (pu1, pv[1], pz1), f"สวมแผ่น S1 {th}เลน{LNAME[L]}")
    hv = sorted((face, wall))
    carve(S1_HOLE[(L, role)], (uc - hr, hv[0], zb - hr), (uc + hr, hv[1], zb + hr), f"รูลอดหลอด S1 {th}เลน{LNAME[L]}")
    cyl(pid, M, f"เซนเซอร์นับไข่เข้า (S1) เลน{LNAME[L]} {th}: {used} ตั้งฉากแผ่นปริ้น ชี้ข้ามเลน (หลอดที่ไม่ใช้ของหัวตัดทิ้ง)", (uc, face + sg * S2_EL_H / 2, zb), S2_EL_R, S2_EL_H, "y",
        "ir_led" if role == "tx" else "sensor", note=f"ยื่นเข้าเลน {abs(tip - wall):.1f} มม. จากผิวผนัง ; กึ่งกลางหลอดสูงกว่าผิวทางลาด {BEAM_LIFT:g} ; แผ่นปริ้นใน{S1_WHERE[(L, role)]}")
    notch(f"ai.{L}.ramp", (uc - S2_EL_R - NOTCH_PAD, uc + S2_EL_R + NOTCH_PAD), sorted((wall, tip + sg * NOTCH_PAD)), f"ใต้หลอด S1 {th}")
    box(f"{pid}.pcb", M, f"แผ่นปริ้นหัว S1 เลน{LNAME[L]} {th} ({S1_WHERE[(L, role)]} ; บัดกรีสายตรง ไม่มีขาต่อ)", (pu0, pv[0], pz0), (pu1, pv[1], pz1), "pcb_red")
# ฝาปิดหลังช่องตัวส่ง S1 เลนขวา (PETG เสมอผิวนอกผนังขวาอะคริลิก ฝั่งถาดเสีย ; กาวขอบ)
box("ai.wall.right.s1cover", M, "ฝาปิดช่องตัวส่ง S1 เลนขวา (PETG ในช่องผนังขวาอะคริลิก เสมอผิวนอก)", (S1_PCB_U["R"][0], 0.0, S1_PCB_Z["R"][0]), (S1_PCB_U["R"][1], 1.4, S1_PCB_Z["R"][1]), "petg")
# บ่านูนตัวรับ S1 เลนซ้าย นอกหน้าลิ้นชัก (PETG พิมพ์ติดหน้าลิ้นชัก ; แผ่นปริ้นสวมจากด้านบนตามราง 2 ข้าง ฝาหลังกันแสงนอก)
_bu, _bz = S1_PCB_U["L"], S1_PCB_Z["L"]
for nm, mn, mx in (("rail.f", (_bu[0] - 1, YB, _bz[0]), (_bu[0], YB + S2_PCB_T, _bz[1])), ("rail.b", (_bu[1], YB, _bz[0]), (_bu[1] + 1, YB + S2_PCB_T, _bz[1])),
                   ("bot", (_bu[0] - 1, YB, _bz[0] - 1), (_bu[1] + 1, YB + S2_PCB_T, _bz[0])), ("top", (_bu[0] - 1, YB, _bz[1]), (_bu[1] + 1, YB + S2_PCB_T, _bz[1] + 1)),
                   ("cover", (_bu[0] - 1, YB + S2_PCB_T, _bz[0] - 1), (_bu[1] + 1, YB + S2_PCB_T + 1.4, _bz[1] + 1))):
    box(f"ai.drawer.s1boss.{nm}", M, "บ่านูนตัวรับ S1 เลนซ้าย นอกหน้าลิ้นชัก (PETG): " + {"rail.f": "รางหน้า", "rail.b": "รางหลัง", "bot": "ขอบล่าง", "top": "ขอบบน", "cover": "ฝาหลังกันแสง"}[nm], mn, mx, "petg")

# คานบน + ฉากสามเหลี่ยม (ผู้ใช้ 2026-12-19 แบบร่าง): คานบนหน้า/หลังของชุดล่างพาดหน้าลิ้นชัก → ผนังขวา (2026-12-20: อยู่ด้านใน ประกบข้างขาคานชุดบนที่อยู่ด้านนอก แบบรางประตูเลื่อน ; หัวคานรับใต้เพดานชุดบนตอนวางบนโต๊ะ)
#   ฉากสามเหลี่ยมใต้คานที่มุมบน 4 จุด + มุมล่างหลัง 2 จุด + โคนแกนกลาง 2 ข้าง → โครงแข็ง ล็อกระยะกล้อง/ไฟกับลูกกลิ้งคงที่
#   ไม่มีฉากมุมล่างหน้า: เป็นช่องรางกระดูกงูหน้า
GUSSET, GUSSET_SPINE = 20.0, 15.0
seat_z1 = CEIL[0] - GAP_R                              # หัวคาน: ใต้เพดานชุดบน GAP_R (เท่ากับปีกรางบน)
seat_z0 = SPLIT_Z + GAP_R                              # ขอบล่างคาน: ระดับเดียวกับขาคานชุดบน + แผ่นปิดปลาย
for nm, (bu0, bu1) in SEAT_U.items():
    box(f"ai.drawer.seat.{nm}", M, f"คานบนชุดล่าง ({'หน้า' if nm == 'f' else 'หลัง'}) ด้านใน ประกบขาคานชุดบน ; บนโต๊ะรับใต้เพดานชุดบน", (bu0, END_V[0], seat_z0), (bu1, YB - 3, seat_z1), "petg")
    ext = (bu0, bu1)
    prism(f"ai.drawer.gusset.{nm}.top.r", M, "ฉากสามเหลี่ยม มุมบน ผนังขวา–คานบน", "yz",
          [(END_V[1], seat_z0), (END_V[1] + GUSSET, seat_z0), (END_V[1], seat_z0 - GUSSET)], ext, "petg")
    prism(f"ai.drawer.gusset.{nm}.top.l", M, "ฉากสามเหลี่ยม มุมบน หน้าลิ้นชัก–คานบน", "yz",
          [(YB - 3, seat_z0), (YB - 3 - GUSSET, seat_z0), (YB - 3, seat_z0 - GUSSET)], ext, "petg")
# แผ่นปิดปลายชุดบน (ผู้ใช้ 2026-12-20): ผนังขวาชุดล่างสูงเกิน SPLIT_Z ไม่ได้ (ตอนดึงชุดล่างจะกวาดผ่านใต้เลนส์ / ไฟบน)
#   → ส่วนบนของผนังขวาอยู่กับชุดบน แนวเดียวกับผนังขวาชุดล่าง ห่าง GAP_R · เว้นมุมหน้า/หลังให้รางบน + ขาคานชุดบน + คานชุดล่าง
#   บนโต๊ะปลายกล่องปิดครบ แสงเหมือนในเครื่อง (ภาพ dataset ตรงกัน)
box("ai.top.end", M, "แผ่นปิดปลายชุดบน = ผนังขวาลิ้นชักส่วนบน (PETG ห้อยจากเพดาน ; เว้นมุมให้รางบน + คาน)",
    (SEAT_U["f"][1] + GAP_R, END_V[0], SPLIT_Z + GAP_R), (SEAT_U["b"][0] - GAP_R, END_V[1], CEIL[0]), "petg")
bu0, bu1 = SEAT_U["b"]
for nm, pts in (("r", [(END_V[1], DRAWER_FLOOR[1]), (END_V[1] + GUSSET, DRAWER_FLOOR[1]), (END_V[1], DRAWER_FLOOR[1] + GUSSET)]),
                ("l", [(YB - 3, DRAWER_FLOOR[1]), (YB - 3 - GUSSET, DRAWER_FLOOR[1]), (YB - 3, DRAWER_FLOOR[1] + GUSSET)]),
                ("spine.r", [(Y_DIV[0], DRAWER_FLOOR[1]), (Y_DIV[0] - GUSSET_SPINE, DRAWER_FLOOR[1]), (Y_DIV[0], DRAWER_FLOOR[1] + GUSSET_SPINE)]),
                ("spine.l", [(Y_DIV[1], DRAWER_FLOOR[1]), (Y_DIV[1] + GUSSET_SPINE, DRAWER_FLOOR[1]), (Y_DIV[1], DRAWER_FLOOR[1] + GUSSET_SPINE)])):
    prism(f"ai.drawer.gusset.b.bot.{nm}", M, "ฉากสามเหลี่ยม มุมล่างหลัง" + (" โคนแกนกลาง" if "spine" in nm else ""), "yz", pts, (bu0, bu1), "petg")
cyl("ai.coupler", M, "ข้อต่อยืดหยุ่น KR459 3→4 มม.", (216, YB + CPL_L / 2, ZR), CPL_R, CPL_L, "y", "metal")
box("ai.n20", M, "มอเตอร์ N20 12V 200 rpm ตัวเดียว (ขับเพลา 1 ทั้งสองเลน ผ่าน MOSFET + PWM ~60%)",
    (210, YB + CPL_L, ZR - 6), (222, YB + CPL_L + N20_L, ZR + 6), "motor")
box("ai.n20.mount", M, "ฉากยึด N20 (อะคริลิกตัด)", (205, YB, ZR - 10), (227, YB + CPL_L + N20_L, ZR - 6), "acrylic_cut")
# ฝาครอบ N20 + ข้อต่อ + บ่านูนตัวรับ S1 เลนซ้าย (ผู้ใช้ 2026-12-20): PETG พิมพ์ชิ้นเดียว ขันสกรู M3 2 ตัวติดหน้าลิ้นชัก ไปกับลิ้นชัก ; ไม่ใช่ที่จับ
#   กันนิ้ว / ถุงมือ / ผ้าเกี่ยวข้อต่อที่หมุน (สกรูตัวหนอน) · กันเศษเปลือก / น้ำล้างเข้าเฟือง N20 · กันกระแทกตอนดึง / ยกลิ้นชัก · กันแสงนอกเข้าตัวรับ S1
#   ทรงตัว L มองจากบน: ช่วงมอเตอร์ (ยื่น 53 มม.) + ช่วงแคบคลุมบ่านูน S1 (ยื่น 6 มม.) · สาย N20 / S1 เข้าลิ้นชักทางรูหน้าลิ้นชักในฝา (ไม่มีสายนอกฝา)
#   ร่องระบายอากาศที่ฝาบน (N20 กินกระแส ~0.2 A ร้อนน้อย ; ไม่ได้ขึ้นรูปทรง) · ถอดฝา: คลายสกรู 2 ตัว (เปลี่ยนมอเตอร์ / ขันสกรูข้อต่อ)
#   N20 ตามร้าน: 12V 200 rpm (มีโหลด 160) 1 kg·cm 200 mA ยาวรวม 35 (ตัว 25 + เพลา 10 เข้าข้อต่อ) → ตรงกับ N20_L
COV_T, COV_G = 2.0, 1.0                               # หนาผนัง / ระยะเผื่อรอบชิ้นใน
_mi = ((205 - COV_G, 227 + COV_G), (YB, YB + CPL_L + N20_L + COV_G), (ZR - 10 - COV_G, ZR + CPL_R + 1.5))      # ช่องในช่วงมอเตอร์ (u, v, z)
_bu, _bz = S1_PCB_U["L"], S1_PCB_Z["L"]
_si = ((_bu[0] - 1 - COV_G, _mi[0][0]), (YB, YB + S2_PCB_T + 1.4 + COV_G), (_bz[0] - 1 - COV_G, _bz[1] + 1 + COV_G))   # ช่องในช่วงบ่านูน S1
CV = "ฝาครอบ N20 + ข้อต่อ + บ่านูน S1 (PETG ชิ้นเดียว)"
for nm, mn, mx in (
        ("end",    (_mi[0][0] - COV_T, _mi[1][1], _mi[2][0] - COV_T), (_mi[0][1] + COV_T, _mi[1][1] + COV_T, _mi[2][1] + COV_T)),
        ("side.b", (_mi[0][1], YB, _mi[2][0] - COV_T), (_mi[0][1] + COV_T, _mi[1][1], _mi[2][1] + COV_T)),
        ("side.f", (_mi[0][0] - COV_T, _si[1][1] + COV_T, _mi[2][0] - COV_T), (_mi[0][0], _mi[1][1], _mi[2][1] + COV_T)),
        ("top",    (_mi[0][0], YB, _mi[2][1]), (_mi[0][1], _mi[1][1], _mi[2][1] + COV_T)),
        ("bot",    (_mi[0][0], YB, _mi[2][0] - COV_T), (_mi[0][1], _mi[1][1], _mi[2][0])),
        ("s1.out", (_si[0][0] - COV_T, _si[1][1], _si[2][0] - COV_T), (_si[0][1], _si[1][1] + COV_T, _si[2][1] + COV_T)),
        ("s1.end", (_si[0][0] - COV_T, YB, _si[2][0] - COV_T), (_si[0][0], _si[1][1], _si[2][1] + COV_T)),
        ("s1.top", (_si[0][0], YB, _si[2][1]), (_si[0][1], _si[1][1], _si[2][1] + COV_T)),
        ("s1.bot", (_si[0][0], YB, _si[2][0] - COV_T), (_si[0][1], _si[1][1], _si[2][0])),
        ("cap",    (_mi[0][0], YB, _mi[2][1] + COV_T), (_mi[0][0] + COV_T, _si[1][1] + COV_T, _si[2][1] + COV_T))):
    box(f"ai.drawer.n20cover.{nm}", M, f"{CV}: " + {"end": "ผนังปลาย", "side.b": "ผนังข้างหลัง", "side.f": "ผนังข้างหน้า", "top": "ฝาบน (ร่องระบายอากาศ)", "bot": "ฝาล่าง",
        "s1.out": "ผนังนอกช่วงบ่านูน S1", "s1.end": "ผนังปลายช่วงบ่านูน S1", "s1.top": "ฝาบนช่วงบ่านูน S1", "s1.bot": "ฝาล่างช่วงบ่านูน S1", "cap": "ผนังปิดรอยต่อ 2 ช่วง"}[nm], mn, mx, "petg")
# ถอดฝาครอบ (ผู้ใช้ 2026-12-20 "ทำตรงมอเตอร์เปิดได้"): คลายสกรู 2 ตัวแล้วดึงฝาออกตรง ๆ ตามแนวแกนมอเตอร์ (ผนังข้างเลื่อนขนานตัวมอเตอร์ ไม่ชน) · หยุดเครื่องก่อนเปิด (ข้อต่อหมุน)
COVER_OPEN = 70.0                                     # ดึงออกพ้นปลายมอเตอร์ (ช่องใน 51 มม.)
_cov_ids = [p["id"] for p in parts if p["id"].startswith("ai.drawer.n20cover.")]
group("ai.n20cover", _cov_ids, {"type": "translate", "axis": [0, 1, 0], "states": {"CLOSED": 0, "OPEN": COVER_OPEN}, "default": "CLOSED", "speed": 120.0,
                                "handles": _cov_ids, "parent": "ai.drawer",
                                "note": "คลายสกรู M3 2 ตัว ดึงฝาออกตรง ๆ ไปทางซ้าย (เปลี่ยน N20 / ขันสกรูตัวหนอนข้อต่อ / ดูบ่านูน S1) ; หยุดเครื่องก่อน"}, "ฝาครอบมอเตอร์ N20")

# สายลิ้นชัก AI (ผู้ใช้ 2026-12-04: ลิ้นชักเลื่อนออกได้โดยไม่ถอดสาย): รางกระดูกงูวนรูป U แนวตั้ง ช่วงบนยึดกับตู้ ช่วงล่างวิ่งไปกับลิ้นชัก
# 2026-12-19: เหลือช่องเดียว (หน้า) — กล้องย้ายไปชุดบนที่อยู่กับตู้ ไม่ต้องมีรางกระดูกงูสายกล้อง / ถาดรอง / บอร์ดแปลง HDMI
# ปลายยึดอยู่กลางระยะเลื่อน → โค้งเลื่อนครึ่งหนึ่งของลิ้นชัก ; ช่องเหล่านี้ต้องว่าง (check.py ข้อ 14) ; รุ่น/ขนาดรางยังไม่ได้เลือก (ต้องไม่เกินหน้าตัดช่อง)
#  หน้า (ใต้ทางลาดเข้า ใต้ servo K0): สายไฟ/สัญญาณจากรูสายช่องอิเล็กทรอนิกส์ → N20, ไฟบน, ไฟส่องล่าง, servo K0 ×2, S1
#  หลัง (เหนือทางไข่ออก ใต้หลังคา): สายกล้อง FFC → ช่องหลังคา → Pi 5 หลังจอ
CHAINS = {
    "harness": {"u": (190.5, 207.5), "z": (DRAWER_FLOOR[1] + 1, 66.0), "v_bend": 30.0, "v_fixed": 122.0, "v_move": 153.0,
                "name": "สายไฟ/สัญญาณ (N20, ไฟส่องล่าง, servo K0 ×2, S1 ; ไฟบนอยู่ชุดบน เดินสายตรงจากช่องหลังคา)"},
}
box("ai.chain.harness.anchor", M, "ปลายยึดรางกระดูกงูหน้า (ติดผนังหน้าตู้ AI ใต้รูสาย ; ช่วงบนของรางยึดกับตู้)", (183, 119, 54), (207.5, 125, 66), "petg")
box("ai.chain.harness.riser", M, "รางเดินสายจากรูสายลงปลายยึดรางกระดูกงู (ติดผนังหน้าด้านใน)", (183, 119, 66), (186, 125, CABLE_HOLE_Z[0]), "petg")
box("ai.chain.harness.end", M, "ปลายรางกระดูกงูหน้า ฝั่งลิ้นชัก (ยึดพื้นลิ้นชัก) + ปลั๊กรวม 1 ตัว (ถอดตอนยกลิ้นชักออก ; อยู่นอกตู้เมื่อดึงถึงตัวหยุด) → แยกไปแต่ละอุปกรณ์ในลิ้นชัก", (190.5, 150, DRAWER_FLOOR[1]), (207.5, 156, 20), "petg")

# ชิ้นในลิ้นชัก = ชิ้นภายในตู้ AI ที่ยังไม่อยู่ในกลุ่มอื่น (ลูกกลิ้ง / K0 / แขน servo K0 เป็นกลุ่มลูกของลิ้นชัก) ; ทางลาดออกท่อนนอก ราง ปลายยึดรางกระดูกงู อยู่กับตู้
import re as _re0
_DRAWER_PAT = _re0.compile(r"ai\.(drawer\..+|[LR]\.(ramp(\.n\d+)?|exit\.ramp|k0\.guide\d|k0\.servo(\..+)?|k0\.mount\..+|candle\..+|s1\..+)|divider(\.p\d+)?|shaft.*|coupler|n20.*|chain\.[a-z]+\.end)$")
_in_group = {pid for g in groups for pid in g["parts"]}
# ตัวส่ง S1 เลนขวายึดกับตู้ (ช่องผนังขวาอะคริลิก) ไม่ไปกับลิ้นชัก
DRAWER.extend(p["id"] for p in parts if p["module"] == M and p["id"] not in _in_group and _DRAWER_PAT.match(p["id"])
              and not p["id"].startswith("ai.R.s1.tx"))
_TOP_PAT = _re0.compile(r"ai\.(top\..+|led\.top\.\d|camera(\..+)?)$")
# ลำดับคลิก (ผู้ใช้ 2026-12-20): ลิ้นชักออก 1 ขั้น (OUT) ก่อนจึงคลิกชุดบนได้ → คลิกชุดบน: ลิ้นชักออกสุด (REMOVED) แล้วชุดบนออก 1 ขั้น (OUT)
#   → คลิกอีกครั้ง ชุดบนออกสุดซ้อนบนลิ้นชักนอกตู้ (REMOVED) → คลิกชุดบนอีก = ถอยทีละขั้น (handle_steps เดินไป-กลับ) ; คลิกลิ้นชัก = เก็บเข้าทั้ง 2 ชุดทันที
_TOP_IDS = [p["id"] for p in parts if p["module"] == M and _TOP_PAT.match(p["id"])]
group("ai.top", _TOP_IDS,
      {"type": "translate", "axis": [0, 1, 0], "states": {"IN": 0, "OUT": DRAWER_TRAVEL, "REMOVED": DRAWER_REMOVE}, "default": "IN", "speed": 200.0,
       "handles": _TOP_IDS, "handle_steps": ["IN", "OUT", "REMOVED"], "requires": {"ai.drawer": "REMOVED"},
       "note": "ชุดบน (กล้อง + ไฟบน) วิ่งรางบน อยู่ในตู้ตอนใช้งาน (หน้าลิ้นชักที่ปิดอยู่บังปลายซ้าย = ล็อก) ; ถอดออก: ยกชุดล่างออกก่อน (requires ai.drawer REMOVED) ถอดสาย FFC ที่ Pi แล้วเลื่อนออกทางซ้าย"},
      "ชุดกล้อง + ไฟบน (ชุดบน)")

# ------------------------------------------------------------------ module 3: คานส่งไข่ (คานคู่) 7 สถานี + ตาชั่ง + แขนดัน (แถวหลัง)
M = "scale"
LIFT = 24.0                                           # คานยก (มม.) ; ร่องแตะไข่หลังยกไป 18 มม. ไข่จึงลอยจากแท่นพักไข่ 6 มม.
# (ท่าลงต่ำกว่าไข่ 18 มม. เพราะตอนแขนโยกพาคานถอยกลับ คานสูงขึ้นกลางทาง ~8 มม. ฟันคานยังต้องพ้นก้นไข่บนแท่นพัก)
NOTCH_HALF, NOTCH_D = 24.0, 8.0                      # ร่อง V: ครึ่งความกว้าง / ความลึก
PLATE_IN, PLATE_OUT = 7.5, 10.5                      # แผ่นคานคู่ (อะคริลิก 3 มม.) แนบผนังตัวยู 15: ห่างกึ่งกลางไข่ 7.5–10.5 มม. ทั้งหน้าและหลัง
# ไข่แตะขอบในของแผ่น (ห่างกึ่งกลาง PLATE_IN) หน้าตัดไข่ตามแนวแถวที่ระยะนั้นเป็นวงรี a' × b'
_k = math.sqrt(1 - (PLATE_IN / r) ** 2)
_a, _b = EGG_L / 2 * _k, r * _k
_sl = NOTCH_D / NOTCH_HALF
_sx = _sl / math.sqrt((_b / _a) ** 2 + _sl ** 2)
NOTCH_SEAT = _sx * _a * _sl + _b * math.sqrt(1 - _sx ** 2)   # กึ่งกลางไข่สูงกว่าก้นร่อง
EGG_LIFTED = 6.0
SIDE_G = PLATE_IN / math.sqrt(r * r - PLATE_IN ** 2)          # แรงด้านข้าง (เท่าของ g) ที่ทำให้ไข่กลิ้งหลุดจากคาน
Z_NB_UP = Z_E + EGG_LIFTED - NOTCH_SEAT
Z_NB = Z_NB_UP - LIFT
Z_BEAM_BOT = Z_NB - 25.2                             # แผ่นคานสูงจากฐาน U ถึงก้นร่อง 25.2 มม.
SHIFT_TIME = 79.0 / 250.0                            # เวลาโยกไป/กลับ 1 สถานี (s) เท่าเดิม
# แขนโยกสี่เหลี่ยมด้านขนาน (สเปก L15): แขนโยกคาน 2 อันยาวเท่ากันตั้งบนแท่นยก โยก ±PHI รอบจุดหมุนล่าง → คานเดินเป็นโค้งโดยไม่เอียง
L_ROCK = 100.0
PHI = math.degrees(math.asin(PITCH / 2 / L_ROCK))    # ±23.3°
SAG = L_ROCK * (1 - math.cos(math.radians(PHI)))     # คานสูงขึ้นกลางทาง ~8.1 มม.
ROCK_SPEED = 2 * PHI / SHIFT_TIME                    # องศา/วินาที
notch_y = [ST_Y[k] for k in range(1, N_ST)]          # ร่องใต้สถานี 1–6 (พาไข่ไป 2–7)
bm = []
for side, (u0, u1) in (("f", (U_E - PLATE_OUT, U_E - PLATE_IN)), ("b", (U_E + PLATE_IN, U_E + PLATE_OUT))):
    sn = "หน้า" if side == "f" else "หลัง"
    bm.append(box(f"beam.{side}.bar", M, f"คานส่งไข่ แผ่น{sn}", (u0, notch_y[-1] - 40, Z_BEAM_BOT), (u1, notch_y[0] + 40, Z_NB), "beam"))
    teeth = [[(notch_y[0] + 40, Z_NB), (notch_y[0] + 40, Z_NB + NOTCH_D), (notch_y[0] + NOTCH_HALF, Z_NB + NOTCH_D), (notch_y[0], Z_NB)]]
    for ya, yb in zip(notch_y, notch_y[1:]):
        teeth.append([(ya, Z_NB), (ya - NOTCH_HALF, Z_NB + NOTCH_D), (yb + NOTCH_HALF, Z_NB + NOTCH_D), (yb, Z_NB)])
    teeth.append([(notch_y[-1], Z_NB), (notch_y[-1] - NOTCH_HALF, Z_NB + NOTCH_D), (notch_y[-1] - 40, Z_NB + NOTCH_D), (notch_y[-1] - 40, Z_NB)])
    for i, pts in enumerate(teeth):
        bm.append(prism(f"beam.{side}.tooth.{i + 1}", M, f"ฟันคานแผ่น{sn} ระหว่างร่อง V", "yz", pts, (u0, u1), "beam"))
# ฐานคานคู่ (สเปก L15/L17): อะลูมิเนียมตัวยู 15×15 หนา 2 (6063 ซื้อ 50 ซม. ตัดเหลือ 47.5) คว่ำปากลงระหว่างแผ่นคาน ชิดขอบล่าง
# แผ่นคานแนบผนังตัวยูตรงๆ (ไม่มีแผ่นรอง → PLATE_IN = 15 / 2) ยึดด้วยสกรูหัวกลมแบน M3×10 หัวน็อต + แหวนอยู่ในร่อง (สกรูหน้า/หลังวางเหลื่อมกัน)
CH_W, CH_T = 2 * PLATE_IN, 2.0
assert abs(CH_W - 15.0) < 1e-9
CH_Y = (notch_y[-1] - 40, notch_y[0] + 40)                # ยาวเท่าแผ่นคาน 475 (ซื้อ 50 ซม. ตัดออก 2.5 ซม.) ; ยาวกว่านี้ปลายรางทะลุผนังซ้ายตู้หลังตอนคานถอยสุด
CH_Z = (Z_BEAM_BOT, Z_BEAM_BOT + CH_W)
bm.append(box("beam.tie", M, "ฐานคานคู่: อะลูมิเนียมตัวยู 15×15 หนา 2 (คว่ำปากลง) แผ่นบน", (U_E - CH_W / 2, CH_Y[0], CH_Z[1] - CH_T), (U_E + CH_W / 2, CH_Y[1], CH_Z[1]), "metal",
              note="ตัวยู 15×15 หนา 2 ร่องใน 11 มม. ยาว 47.5 ซม. (ซื้อ 50 ตัดออก 2.5) ; หัวน็อต M3 + แหวนอยู่ในร่อง ขันจากใต้คาน"))
for nm, s in (("f", -1), ("b", 1)):
    bm.append(box(f"beam.tie.{nm}", M, f"ฐานคานคู่: ผนังตัวยู{'หน้า' if s < 0 else 'หลัง'} (แผ่นคานแนบผนังนี้)", (U_E - CH_W / 2 if s < 0 else U_E + CH_W / 2 - CH_T, CH_Y[0], CH_Z[0]),
                  (U_E - CH_W / 2 + CH_T if s < 0 else U_E + CH_W / 2, CH_Y[1], CH_Z[1] - CH_T), "metal"))
# ---- กลไกแขนโยกในตู้หลัง (ไม่มีราง ; ชิ้นทั้งหมดตัดเลเซอร์อะคริลิก ; จุดหมุน 8 จุด = สกรู M4×20 + ลูกปืน 604ZZ + หัวน็อตล็อค)
# ชั้นตามความลึก (หน้า → หลัง): โครงรับคาน 4 | แขนโยกคาน 4 | แท่นยก 5 | (ช่อง 3.7 หลบหัวสกรูฐาน) | แขนยกแท่น 4 | ฐานแขนยกแท่น 5 ; servo อยู่หลังแท่นยก
# ระยะทุกชั้นคิดเผื่อฮาร์ดแวร์จริง (หัวสกรู Ø7.6×2.2, แหวน M4×6×0.5 แตะเฉพาะวงในลูกปืน, แหวน M4×8×0.8, หัวน็อตล็อค Ø8×5) และจำลองเป็นชิ้นให้ check.py ตรวจชน
U_WALL = U_E + 28.5                                   # ผนังหน้าเขต servo (ตู้หลัง)
HW_HEAD, HW_HEAD_R, HW_SP_R, HW_W8, HW_NUT, HW_NUT_R, HW_BRG_R = 2.2, 3.8, 3.0, 0.8, 5.0, 4.0, 6.0
FLIP_SRV_BACK = U_E + 37.0 + 16.8 + 4.85              # หูยึดด้านหลังของ servo แขนปัดไข่ (FLIP_DU 37 ; ตรวจด้านล่าง)
F0 = FLIP_SRV_BACK + 3.0 + HW_HEAD + 0.2              # หน้าโครงรับคาน: หัวสกรูห่าง servo แขนปัดไข่ ≥ 3 มม.
U_FRAME = (F0, F0 + 4.0)
U_ROCK = (U_FRAME[1] + 1.0, U_FRAME[1] + 5.0)         # แขนโยกคาน 4 มม. = ความหนาลูกปืน (ลูกปืนเรียบเสมอผิว)
U_PLAT = (U_ROCK[1] + 1.0, U_ROCK[1] + 6.0)
G_PL = 3.7                                            # ช่องแท่นยก ↔ แขนยกแท่น = หัวน็อต M4 ธรรมดา (3.2) + แหวน M4×6×0.5 ; หัวสกรูฐานแขนยกแท่นอยู่ในช่องนี้
U_LINK = (U_PLAT[1] + G_PL, U_PLAT[1] + G_PL + 4.0)
U_BASE = (U_LINK[1] + 1.0, U_LINK[1] + 6.0)
U_SRV = (U_PLAT[1] + 1.0, U_PLAT[1] + 1.0 + SRV_BEAM[1])
Z_RP = 20.0                                           # จุดหมุนล่างแขนโยกคาน (บนแท่นยก) ท่าลง
V_RB = (62.0, -38.0)                                  # จุดหมุนล่างแขนโยกคาน 1 / 2 (กรอบสร้าง v)
V_ARM = (100.0, -70.0)                                # ขาคาน 1 / 2 ท่าถอย (ระยะกวาดไม่เข้าเขตตาชั่งสถานี 5)
Z_ARM = (44.0, 52.0)                                  # ช่วงแนวนอนของขาคาน: ยกสุด + กลางโค้งยังต่ำกว่าขารับแท่นพักไข่หลัง (z 90) ~6 มม.
L_LINK = 40.0
TH_L = math.degrees(math.asin(LIFT / 2 / L_LINK))     # แขนยกแท่นโยก ±TH_L รอบแนวนอน
V_LP = (112.0, -112.0)                                # จุดหมุนแขนยกแท่นบนแท่นยก
SRV_BEAM_H = 36.8                                       # ความสูงตัว TD-8120MG ตามแนวแกน (ไม่รวมแกนเฟือง)
U_RC = sum(U_ROCK) / 2
top_back = lambda vb: (vb + L_ROCK * math.sin(math.radians(PHI)), Z_RP + L_ROCK * math.cos(math.radians(PHI)))

def hw(id, name, u0, u1, v, z, r, mat="metal"):
    return cyl(id, M, name, ((u0 + u1) / 2, v, z), r, u1 - u0, "x", mat)

def bolt_stack(prefix, v, z, items):
    """ฮาร์ดแวร์จุดหมุนตามแนว u: items = [(ชื่อ, u0, u1, r)] ; คืน id"""
    return [hw(f"{prefix}.{nm}", f"{prefix.split('.')[-1]} {nm}", u0, u1, v, z, r) for nm, u0, u1, r in items]

arms = []
for i, va in enumerate(V_ARM, 1):
    arms.append(box(f"beam.arm.{i}.v", M, f"ขาคาน {i} ช่วงตั้ง", (U_E - 3, va - 3, Z_ARM[0]), (U_E + 3, va + 3, CH_Z[0] - 8), "acrylic_cut",
                    note="ขาคานรูปตัว L ตัดจากอะคริลิก 6 มม. ชิ้นเดียว"))
    arms.append(box(f"beam.arm.{i}.head", M, f"หัวขาคาน {i} กว้าง 15 รับใต้ตัวยู (ร่อง T ขังหัวน็อต M3)", (U_E - PLATE_IN, va - 3, CH_Z[0] - 8), (U_E + PLATE_IN, va + 3, CH_Z[0]), "acrylic_cut",
                    note="ข้อต่อร่อง T: สกรูหัวกลมแบน M3×20 จากบนแผ่นบนตัวยู (ระหว่างแผ่นคาน) ลงไปขันหัวน็อต M3 ที่ขังในร่องของหัวแขน"))
    arms.append(box(f"beam.arm.{i}.h", M, f"ขาคาน {i} ช่วงนอน (ลอดใต้ขารับแท่นพักไข่หลังและร่องผนังตู้)", (U_E - 3, va - 3, Z_ARM[0]), (U_FRAME[1], va + 3, Z_ARM[1]), "acrylic_cut"))
tb = [top_back(vb) for vb in V_RB]
frame_v = (min(V_ARM) - 8, max(max(V_ARM), max(t[0] for t in tb)) + 8)
# โครงรับคาน: ตัดเป็นโครงชิ้นเดียว (แถบบนรับจุดหมุนบน 2 จุด + แถบล่างรับขาคาน 2 ข้าง + เสา 2 ต้น + ค้ำทแยง) เบากว่าแผ่นทึบ มองทะลุเห็นกลไกได้
FR_W = 8.0                                            # ครึ่งความกว้างแถบรอบรูจุดหมุน / ความกว้างเสา
zt0, zb0, zb1 = tb[0][1], Z_ARM[0] - 2, Z_ARM[1] + 2
fr = dict(u=U_FRAME, n="โครงรับคาน (อะคริลิก 4 มม. ตัดเป็นโครงชิ้นเดียว)")
frame_ids = [
    box("beam.frame.top", M, f"{fr['n']}: แถบบน รับจุดหมุนบนของแขนโยกคาน 2 อัน", (U_FRAME[0], tb[1][0] - FR_W, zt0 - FR_W), (U_FRAME[1], tb[0][0] + FR_W, zt0 + FR_W), "acrylic_cut"),
    box("beam.frame.bottom", M, f"{fr['n']}: แถบล่าง รับขาคาน 2 ข้าง", (U_FRAME[0], frame_v[0], zb0), (U_FRAME[1], frame_v[1], zb1), "acrylic_cut"),
    box("beam.frame.post1", M, f"{fr['n']}: เสาซ้าย", (U_FRAME[0], tb[0][0] - FR_W, zb1), (U_FRAME[1], tb[0][0] + FR_W, zt0 - FR_W), "acrylic_cut"),
    box("beam.frame.post2", M, f"{fr['n']}: เสาขวา", (U_FRAME[0], tb[1][0] - FR_W, zb1), (U_FRAME[1], tb[1][0] + FR_W, zt0 - FR_W), "acrylic_cut"),
    prism("beam.frame.brace", M, f"{fr['n']}: ค้ำทแยง (กันโครงบิด)", "yz",
          [(frame_v[0] + 2, zb1), (frame_v[0] + 16, zb1), (tb[1][0] - FR_W, zt0 - FR_W - 12), (tb[1][0] - FR_W, zt0 - FR_W)], U_FRAME, "acrylic_cut"),
]
# จุดหมุนบน (แขนโยกคาน ↔ โครงรับคาน): สกรูยึดกับโครงรับคาน ลูกปืนอยู่ในแขนโยกคาน
hw_top = []
for i, (vt, zt) in enumerate(tb, 1):
    hw_top += bolt_stack(f"beam.hw.top{i}", vt, zt, [
        ("head", U_FRAME[0] - HW_HEAD, U_FRAME[0], HW_HEAD_R), ("spacer", U_FRAME[1], U_ROCK[0], HW_SP_R),
        ("washer", U_ROCK[1], U_ROCK[1] + 0.5, HW_SP_R), ("nut", U_ROCK[1] + 0.5, U_ROCK[1] + 0.5 + HW_NUT, HW_NUT_R)])
carry = bm + arms + frame_ids + hw_top

def shift_parts(ids, dv, dz):
    """เลื่อนชิ้นในกรอบสร้าง (ใช้ย้ายชิ้นที่วาดในท่าถอยไปไว้ท่าอ้างอิงของกลุ่ม)"""
    for p in parts:
        if p["id"] not in ids: continue
        if p["shape"] == "box":
            p["min"][1] += dv; p["max"][1] += dv; p["min"][2] += dz; p["max"][2] += dz
        elif p["shape"] == "cylinder":
            p["center"][1] += dv; p["center"][2] += dz
        else:
            iu, iv, iw = {"xz": (0, 2, 1), "yz": (1, 2, 0), "xy": (0, 1, 2)}[p["plane"]]
            d = [0.0, dv, dz]
            p["points"] = [[a + d[iu], b + d[iv]] for a, b in p["points"]]
            p["extrude"] = [e + d[iw] for e in p["extrude"]]
        for k in ("min", "max", "center"):
            if k in p: p[k] = [R1(v) for v in p[k]]
        if "points" in p: p["points"] = [[R1(a), R1(b)] for a, b in p["points"]]
        if "extrude" in p: p["extrude"] = [R1(v) for v in p["extrude"]]
# ท่าอ้างอิงของกลุ่ม beam.carry = แขนโยกคานตั้งตรง (คานอยู่กลางทาง สูงขึ้น SAG) → ย้ายชิ้นที่วาดในท่าถอยไปท่านั้น
shift_parts(set(carry), -L_ROCK * math.sin(math.radians(PHI)), SAG)

# แท่นยก: สูง 31.5 มีรู Ø21 ที่จุดหมุนล่างแขนโยกคาน 1 ให้แขน servo เลื่อนอยู่ในรู (servo ยึดหลังแท่นยก แกน = จุดหมุน)
PZ = (Z_RP - 14.5, Z_RP + 17.0)
HV, HZ = (V_RB[0] - 10.5, V_RB[0] + 10.5), (Z_RP - 10.5, Z_RP + 10.5)
pn = "แท่นยก (อะคริลิก 5 มม. ชิ้นเดียว มีรูแขน servo เลื่อน)"
plat = [box("beam.platform", M, f"{pn}: ฝั่งขวาของรู", (U_PLAT[0], -120.0, PZ[0]), (U_PLAT[1], HV[0], PZ[1]), "acrylic_cut"),
        box("beam.platform.l", M, f"{pn}: ฝั่งซ้ายของรู", (U_PLAT[0], HV[1], PZ[0]), (U_PLAT[1], 118.0, PZ[1]), "acrylic_cut"),
        box("beam.platform.lo", M, f"{pn}: ใต้รู", (U_PLAT[0], HV[0], PZ[0]), (U_PLAT[1], HV[1], HZ[0]), "acrylic_cut"),
        box("beam.platform.hi", M, f"{pn}: เหนือรู", (U_PLAT[0], HV[0], HZ[1]), (U_PLAT[1], HV[1], PZ[1]), "acrylic_cut")]
# servo เลื่อน: TD-8120MG ตัวยาวตาม v นอนหลังแท่นยก แกนชี้ไปหน้าเครื่อง ลอดรูแท่นยก = จุดหมุนล่างแขนโยกคาน 1 (ขับตรง)
sf = U_PLAT[1] + 1.0
srv_shift = [box("beam.servo.shift", M, "เซอร์โวเลื่อนคาน TD-8120MG (ยึดหลังแท่นยก ; แกน = จุดหมุนล่างแขนโยกคาน 1 ขับตรง)", (sf, V_RB[0] - 10, Z_RP - 9.85), (sf + SRV_BEAM_H, V_RB[0] + 30.7, Z_RP + 9.85), "servo"),
             box("beam.servo.shift.tabs", M, "หูยึดสกรู servo เลื่อน (ยึดหลังแท่นยก)", (sf + 9.5, V_RB[0] - 16.65, Z_RP - 9.85), (sf + 12, V_RB[0] + 37.35, Z_RP + 9.85), "servo"),
             cyl("beam.servo.shift.boss", M, "บ่าแกนเฟือง servo เลื่อน (อยู่ในรูแท่นยก)", ((U_PLAT[0] + 2.5 + sf) / 2, V_RB[0], Z_RP), 5.0, sf - U_PLAT[0] - 2.5, "x", "servo_horn")]
# servo ยก: TD-8120MG ตั้งหน้าแขนยกแท่น A แกนชี้ไปหลังเครื่อง = จุดหมุนฐานของแขนยกแท่น A (ขับตรง) ; ตัว servo เป็นฐานแทนแผ่นฐาน
VFA, ZF = R1(V_LP[0] + L_LINK * math.cos(math.radians(TH_L))), Z_RP + LIFT / 2
lf_face = U_LINK[0] - 7.0
box("beam.servo.lift", M, "เซอร์โวยกคาน TD-8120MG (ยึดพื้นตู้หน้าแขนยกแท่น A ; แกน = จุดหมุนฐานแขนยกแท่น A ขับตรง)", (lf_face - SRV_BEAM_H, VFA - 9.85, ZF - 10), (lf_face, VFA + 9.85, ZF + 30.7), "servo")
box("beam.servo.lift.tabs", M, "หูยึดสกรู servo ยก", (lf_face - 12, VFA - 9.85, ZF - 16.65), (lf_face - 9.5, VFA + 9.85, ZF + 37.35), "servo")
box("beam.servo.lift.mount", M, "ขายึด servo ยกกับพื้นตู้ (อะคริลิก)", (lf_face - 30, VFA - 9.85, 5), (lf_face - 12, VFA + 9.85, ZF - 16.65), "acrylic_cut")
cyl("beam.servo.lift.boss", M, "บ่าแกนเฟือง servo ยก", ((lf_face + U_LINK[0] - 3) / 2, VFA, ZF), 3.0, U_LINK[0] - 3 - lf_face, "x", "servo_horn")
# จุดหมุนล่าง (แขนโยกคาน ↔ แท่นยก) + จุดหมุนแขนยกแท่นฝั่งแท่นยก: สกรูยึดกับแท่นยก (ขึ้นลงไปกับกลุ่ม beam.lift)
hw_lift = []
for i, vb in ((2, V_RB[1]),):                         # จุดหมุนล่างแขนโยกคาน 2 (แขนโยกคาน 1 หมุนบนแกน servo เลื่อน)
    hw_lift += bolt_stack(f"beam.hw.bot{i}", vb, Z_RP, [
        ("head", U_ROCK[0] - 0.5 - HW_HEAD, U_ROCK[0] - 0.5, HW_HEAD_R), ("washer", U_ROCK[0] - 0.5, U_ROCK[0], HW_SP_R),
        ("spacer", U_ROCK[1], U_PLAT[0], HW_SP_R), ("washer8", U_PLAT[1], U_PLAT[1] + HW_W8, HW_NUT_R),
        ("nut", U_PLAT[1] + HW_W8, U_PLAT[1] + HW_W8 + HW_NUT, HW_NUT_R)])
for nm, vp in zip("ab", V_LP):
    hw_lift += bolt_stack(f"beam.hw.lp{nm}", vp, Z_RP, [
        ("head", U_PLAT[0] - HW_HEAD, U_PLAT[0], HW_HEAD_R), ("spacer", U_PLAT[1], U_LINK[0], HW_SP_R),
        ("washer", U_LINK[1], U_LINK[1] + 0.5, HW_SP_R), ("nut", U_LINK[1] + 0.5, U_LINK[1] + 0.5 + HW_NUT, HW_NUT_R)])
group("beam.lift", plat + srv_shift + hw_lift, {"type": "translate", "axis": [0, 0, 1], "states": {"DOWN": 0, "UP": LIFT}, "default": "DOWN",
                                                 "note": f"แท่นยกขึ้น {LIFT:g} มม. ด้วยแขนยกแท่น 2 อัน (servo ยก) ; แขนโยกคานและคานซ้อนอยู่บนกลุ่มนี้"}, "คานส่งไข่: ยกขึ้น–ลง")
for nm, vp in zip("ab", V_LP):
    vf, zf = R1(vp + L_LINK * math.cos(math.radians(TH_L))), Z_RP + LIFT / 2
    lk = box(f"beam.link.{nm}", M, f"แขนยกแท่น {nm.upper()} (อะคริลิก 4 มม.) ท่าอ้างอิงแนวนอน", (U_LINK[0], vf - L_LINK - 7, zf - 7), (U_LINK[1], vf + 7, zf + 7), "acrylic_cut")
    brg = [hw(f"beam.hw.lp{nm}.bearing", f"lp{nm} ลูกปืน 604ZZ", U_LINK[0], U_LINK[1], vf - L_LINK, zf, HW_BRG_R)]
    if nm == "a":                                     # แขนยกแท่น A ยึดกับแขน servo ยก (แกน servo = จุดหมุนฐาน)
        brg.append(box("beam.horn.lift", M, "แขน servo ยก (ยึดแขนยกแท่น A)", (U_LINK[0] - 3, vf - 14, zf - 3), (U_LINK[0] - 0.5, vf + 4, zf + 3), "servo_horn"))
    else:
      hw(f"beam.hw.lf{nm}.bearing", f"lf{nm} ลูกปืน 604ZZ (อยู่ที่จุดหมุนพอดี จึงวาดเป็นชิ้นอยู่กับที่)", U_LINK[0], U_LINK[1], vf, zf, HW_BRG_R)
      box(f"beam.link.{nm}.base", M, f"ฐานจุดหมุนแขนยกแท่น {nm.upper()} (ยึดพื้นตู้)", (U_BASE[0], vf - 8, 5), (U_BASE[1], vf + 8, zf + 8), "acrylic_cut")
      # จุดหมุนแขนยกแท่นฝั่งฐาน (อยู่กับที่): หัวสกรูอยู่ในช่อง G_PL หลังแท่นยก
      bolt_stack(f"beam.hw.lf{nm}", vf, zf, [
        ("head", U_LINK[0] - 0.5 - HW_HEAD, U_LINK[0] - 0.5, HW_HEAD_R), ("washer", U_LINK[0] - 0.5, U_LINK[0], HW_SP_R),
        ("spacer", U_LINK[1], U_BASE[0], HW_SP_R), ("washer8", U_BASE[1], U_BASE[1] + HW_W8, HW_NUT_R),
        ("nut", U_BASE[1] + HW_W8, U_BASE[1] + HW_W8 + HW_NUT, HW_NUT_R)])
    group(f"beam.link.{nm}", [lk] + brg, {"type": "rotate", "pivot": [sum(U_LINK) / 2, vf, zf], "axis": [1, 0, 0],
                                          "states": {"DOWN": round(TH_L, 2), "UP": round(-TH_L, 2)}, "default": "DOWN", "follows": "beam.lift",
                                          "note": "แขนยกแท่นเกือบแนวนอน โยก ±{:.1f}° (แท่นยกส่ายข้าง ~1 มม. ไม่ได้จำลอง)".format(TH_L)}, f"แขนยกแท่น {nm.upper()} " + ("(ขับ)" if nm == "a" else "(ตาม)"))
rk = []
for i, vb in enumerate(V_RB, 1):
    rk.append([box(f"beam.rocker.{i}", M, f"แขนโยกคาน {i} (อะคริลิก 4 มม.) ยาว {L_ROCK:g} ระหว่างจุดหมุน", (U_ROCK[0], vb - 7, Z_RP - 7), (U_ROCK[1], vb + 7, Z_RP + L_ROCK + 7), "acrylic_cut"),
               hw(f"beam.hw.top{i}.bearing", f"top{i} ลูกปืน 604ZZ", U_ROCK[0], U_ROCK[1], vb, Z_RP + L_ROCK, HW_BRG_R)]
              + ([box("beam.horn.shift", M, "แขน servo เลื่อน (ยึดแขนโยกคาน 1 ; อยู่ในรูแท่นยก)", (U_PLAT[0], vb - 3, Z_RP - 4), (U_PLAT[0] + 2.5, vb + 3, Z_RP + 9), "servo_horn")] if i == 1 else
                 [hw(f"beam.hw.bot{i}.bearing", f"bot{i} ลูกปืน 604ZZ", U_ROCK[0], U_ROCK[1], vb, Z_RP, HW_BRG_R)]))
rock_mo = lambda vb, extra: dict({"type": "rotate", "pivot": [U_RC, vb, Z_RP], "axis": [1, 0, 0], "states": {"BACK": round(-PHI, 3), "FWD": round(PHI, 3)},
                                  "default": "BACK", "parent": "beam.lift", "speed": round(ROCK_SPEED, 3)}, **extra)
group("beam.shift", rk[0], rock_mo(V_RB[0], {"note": f"แขนโยกคานโยก ±{PHI:.1f}° รอบจุดหมุนล่าง (servo เลื่อน) → คานไปทางขวา {PITCH:g} มม. ; หนึ่งรอบ: UP → FWD → DOWN → BACK"}),
      "คานส่งไข่: เลื่อนไป–ถอย")
group("beam.shift2", rk[1], rock_mo(V_RB[1], {"follows": "beam.shift"}), "แขนโยกคาน 2 (ตาม)")
group("beam.carry", carry, {"type": "rotate", "pivot": [U_RC, V_RB[0], Z_RP + L_ROCK], "axis": [1, 0, 0],
                            "states": {"BACK": round(PHI, 3), "FWD": round(-PHI, 3)}, "default": "BACK", "parent": "beam.shift", "follows": "beam.shift",
                            "speed": round(ROCK_SPEED, 3),
                            "note": "หมุนสวนแขนโยกคานรอบจุดหมุนบน → คาน + ขาคาน + โครงรับคานไม่เอียง (สี่เหลี่ยมด้านขนาน) เดินเป็นโค้ง"},
      "คานส่งไข่: ตัวคาน")

def front_pad(id, name, yc):
    return prism(id, M, name, "xz", [(PF[0], Z_PB), (PF[1], Z_PB), (PF[1], pad_front_z(PF[1])), (PF[0], pad_front_z(PF[0]))], (yc - PAD_HALF, yc + PAD_HALF), "cradle")

def back_pad(id, name, yc):
    return prism(id, M, name, "xz", [(PB[0], Z_PB), (PB[1], Z_PB), (PB[1], pad_back_z(PB[1])), (PB[0], pad_back_z(PB[0]))], (yc - PAD_HALF, yc + PAD_HALF), "cradle")

HUMP = (PF[0], pad_front_z(PF[0]))                    # ขอบหน้า-บนของแท่นพักไข่: ไข่ถูกดันข้ามจุดนี้ลงถาด
POST_F, POST_B = (U_E - 16.5, U_E - 14.0), (U_E + 16.0, U_E + 21.0)
PUSHERS = {3: ("f1", "แขนปัดไข่เสีย"), **{5 + i: (f"kn{i}", f"แขนปัดไข่เบอร์ {i}") for i in range(4)}}
# แขนปัดไข่: หมุนรอบแกนขนานแถว จุดหมุนอยู่หลัง-สูงกว่ากึ่งกลางไข่ ปลายแขนปัดไข่ลอดร่องกลางแท่นพักไข่หลังขึ้นมาดันส่วนล่างด้านหลังของไข่
# (แรงผ่านกึ่งกลางไข่ชี้ไปข้างหน้า-ขึ้น ระยะแขนรอบสันแท่นพักไข่หน้า ≥ 22 มม. ใช้แรงไม่เกิน ~0.73 เท่าน้ำหนักไข่ ; ค่าจากการค้นใน check.py ข้อ 5)
FLIP_DU, FLIP_DZ = 37.0, 4.0                          # จุดหมุนอยู่หลังกึ่งกลางไข่ 37 / สูงกว่า 4
FLIP_L, FLIP_T, FLIP_W = 30.0, 5.0, 8.0               # ความยาว / ความหนา / ความกว้างแขนปัดไข่ (ตามแนวแถว)
FLIP_REST, FLIP_KICK = -56.0, -8.0                    # มุมแขนปัดไข่ (0 = ชี้ไปข้างหน้าแนวนอน, ลบ = ปลายชี้ลง)
SLOT_HALF = 6.0                                       # ร่องกลางแท่นพักไข่หลังให้แขนปัดไข่ลอด (แขนปัดไข่กว้าง 8 เว้นข้างละ 2)
assert abs(FLIP_SRV_BACK - (U_E + FLIP_DU + 16.8 + 4.85)) < 1e-9, "FLIP_SRV_BACK ต้องตรงกับ FLIP_DU"

def flipper(k):
    """แขนปัดไข่ที่สถานี k (ยึดกับโครง ไม่แตะแท่นพักไข่/ตาชั่ง)"""
    gid, gname = PUSHERS[k]
    yc = ST_Y[k]
    piv = (U_E + FLIP_DU, yc, Z_E + FLIP_DZ)
    fin = box(f"st{k}.flipper", M, f"{gname} (ดันส่วนล่างด้านหลังของไข่)", (piv[0] - FLIP_L, yc - FLIP_W / 2, piv[2] - FLIP_T / 2),
              (piv[0], yc + FLIP_W / 2, piv[2] + FLIP_T / 2), "acrylic_cut",
              note="อะคริลิก 5 มม. ตัดเลเซอร์ ขันติดแขน servo")
    hub = cyl(f"st{k}.flipper.hub", M, "แขน servo ที่แถมมา (ยึดแขนปัดไข่)", piv, 4.0, FLIP_W, "y", "servo_horn")
    group(gid, [fin, hub], {"type": "rotate", "pivot": list(piv), "axis": [0, 1, 0], "states": {"REST": FLIP_REST, "KICK": FLIP_KICK}, "default": "REST",
                            "note": "ท่าอ้างอิง: แขนปัดไข่ชี้ไปข้างหน้าแนวนอน ; REST แขนปัดไข่หลบใต้ผิวแท่นพักไข่หลัง ; KICK ปลายแขนปัดไข่กวาดขึ้นไปข้างหน้า ดันไข่ข้ามสันแท่นพักไข่หน้า"
                                    + (" (หลังอ่านค่า load cell)" if k == 5 else "")}, gname)
    servo(f"st{k}.flipper.servo", M, f"เซอร์โว{gname} MG90S (ยึดกับโครงหลังแถวสถานี)", (piv[0], 0, piv[2]), (yc + FLIP_W / 2 + 1, yc + FLIP_W / 2 + 23.7))

def back_pad_slotted(id, name, yc):
    """แท่นพักไข่หลังแบ่ง 2 ซีกให้ร่องกลางกว้าง 2 × SLOT_HALF สำหรับแขนปัดไข่"""
    pts = [(PB[0], Z_PB), (PB[1], Z_PB), (PB[1], pad_back_z(PB[1])), (PB[0], pad_back_z(PB[0]))]
    return [prism(f"{id}.{nm}", M, f"{name} ({'ซีกซ้าย' if nm == 'l' else 'ซีกขวา'} เว้นร่องให้แขนปัดไข่)", "xz", pts, ys, "cradle")
            for nm, ys in (("l", (yc + SLOT_HALF, yc + PAD_HALF)), ("r", (yc - PAD_HALF, yc - SLOT_HALF)))]

def back_posts(prefix, yc, z0):
    """เสาแท่นพักไข่หลัง: สถานีที่มีแขนปัดไข่ใช้เสาคู่ข้างร่อง"""
    return [box(f"{prefix}.{nm}", M, "เสาแท่นพักไข่หลัง", (POST_B[0], y0, z0), (POST_B[1], y1, Z_PB), "acrylic_clear" if z0 == 5 else "cradle")
            for nm, (y0, y1) in (("l", (yc + 9, yc + 14)), ("r", (yc - 14, yc - 9)))]

for k in range(1, N_ST + 1):
    yc = ST_Y[k]
    nm = f"สถานี {k} ({ST_ROLE[k]})"
    if k in PUSHERS:
        flipper(k)
    if k == 5:
        continue
    front_pad(f"st{k}.pad.front", f"{nm} แท่นพักไข่หน้า (สันแคบ)", yc)
    box(f"st{k}.post.front", M, "เสาแท่นพักไข่หน้า", (POST_F[0], yc - 4, 5), (POST_F[1], yc + 4, Z_PB), "acrylic_clear")
    # แท่นพักไข่หลังไม่มีเสาลงพื้น (ให้ขาคานลอดใต้ไปตู้หลังได้) → ขารับยื่นจากผนังหน้าตู้หลัง
    if k in PUSHERS:
        back_pad_slotted(f"st{k}.pad.back", f"{nm} แท่นพักไข่หลัง", yc)
        for bn, (y0, y1) in (("l", (yc + 9, yc + 14)), ("r", (yc - 14, yc - 9))):
            box(f"st{k}.bracket.{bn}", M, "ขารับแท่นพักไข่หลัง ยื่นจากผนังหน้าตู้หลัง (คร่อมร่องแขนปัดไข่)", (PB[0] + 1, y0, Z_PB - 8), (U_WALL, y1, Z_PB), "acrylic_cut")
    else:
        back_pad(f"st{k}.pad.back", f"{nm} แท่นพักไข่หลัง", yc)
        box(f"st{k}.bracket", M, "ขารับแท่นพักไข่หลัง ยื่นจากผนังหน้าตู้หลัง", (PB[0] + 1, yc - 4, Z_PB - 8), (U_WALL, yc + 4, Z_PB), "acrylic_cut")
    if k in (1, 2):
        box(f"st{k}.lip", M, "ขอบกั้นหลังแท่นพักไข่รับไข่จาก AI (บุ EVA)", (PB[1] + 1, yc - 30, Z_PB), (PB[1] + 4, yc + 30, Z_E + 4), "cradle")
# สถานี 5: แท่นพักไข่ทั้งชุดอยู่บน load cell (ไม่มี servo/สายไฟบนตาชั่ง) ; ฐานรองอยู่ใต้คาน
Y5 = ST_Y[5]
Z_CARRIER = Z_BEAM_BOT - 12.0                         # ผิวบนฐานรองบน load cell (ใต้ฐานเชื่อมคานคู่ในท่าลง)
front_pad("st5.pad.front", "สถานี 5 (ชั่ง) แท่นพักไข่หน้า (บน load cell)", Y5)
back_pad_slotted("st5.pad.back", "สถานี 5 (ชั่ง) แท่นพักไข่หลัง (บน load cell)", Y5)
box("st5.post.front", M, "เสาแท่นพักไข่หน้าบนฐานชั่ง", (POST_F[0], Y5 - 4, Z_CARRIER), (POST_F[1], Y5 + 4, Z_PB), "cradle")
back_posts("st5.post.back", Y5, Z_CARRIER)
box("st5.carrier", M, "ฐานรองบน load cell (ใต้คาน)", (PF[0], Y5 - 30, Z_CARRIER - 4), (PB[1], Y5 + 30, Z_CARRIER), "cradle")
Z_LC1 = Z_CARRIER - 4 - 5
Z_DECK = Z_LC1 - 12.7 - 10
box("sc.lc.spacer", M, "เสารอง/แหวนรองโลหะ M4 ใต้ฐานรอง (ปลายอิสระ load cell)", (U_E - 8, Y5 + 2, Z_LC1), (U_E + 8, Y5 + 17, Z_CARRIER - 4), "metal")
box("sc.lc", M, "Load cell 1 kg (ปลายอิสระใต้ฐานรอง)", (U_E - 6.35, Y5 - 62, Z_LC1 - 12.7), (U_E + 6.35, Y5 + 18, Z_LC1), "load_cell")
box("sc.lc.block", M, "เสารองโลหะ M4 ยึดปลายตายของ load cell", (U_E - 8, Y5 - 62, Z_DECK), (U_E + 8, Y5 - 47, Z_LC1 - 12.7), "metal")
box("sc.deck", M, "ฐาน load cell (ยึดผ่านยางกันสั่น)", (U_E - 16, Y5 - 70, Z_DECK - 5), (U_E + 28, Y5 + 25, Z_DECK), "acrylic_clear")
for i, (xx, yy) in enumerate(((U_E - 16, Y5 - 70), (U_E + 23, Y5 - 70), (U_E - 16, Y5 + 20), (U_E + 23, Y5 + 20))):
    box(f"sc.deck.leg.{i + 1}", M, "ขาฐาน load cell", (xx, yy, 5), (xx + 5, yy + 5, Z_DECK - 5), "acrylic_clear")
box("sc.hx711", M, "HX711", (U_E + 4, Y5 - 40, Z_DECK), (U_E + 24, Y5 - 24, Z_DECK + 2.4), "pcb_green")

# ------------------------------------------------------------------ module 4: ถาด เสีย / A / B (2 แถว ใต้สถานีของตัวเอง)
M = "output"
ROW_P, ROWS = 68.0, 2
TRAY_IN = ROW_P * ROWS + 4.0                          # 140
TW = 3.0
TRAY_DEG = 1.2                                        # L20 (2026-11-26): ผิวอะคริลิก ลื่นกว่า EVA → ลดจาก 2.6° ให้ผ่าน L8 (ค่าชั่วคราว ตั้งจริงหลัง slow-mo)
SLOT_P = EGG_B + 1.0
BUMPER = 5.0
# L20 (ผู้ใช้ 2026-11-26): พื้นถาด = แผ่นสี + แผ่นเจาะร่องตัว Y กลับหัว (ตัดเลเซอร์แผ่นเดียว) แทนรางแท่งคู่
#   ร่องต้นเริ่มใต้ปากถาด (ตรงสถานี) โค้งเข้ากลางถาด → จุดแยก → 2 ร่องโค้งออกไปที่กึ่งกลางแถว → ตรงถึงหน้าถาด
#   ไข่นั่งบนขอบร่อง 2 ข้าง (ห่างกึ่งกลาง SLOT_W/2) ; สันระหว่างร่องสูงแค่ SLOT_TOP เหนือระดับที่ไข่จมในร่อง → ไข่เลือกทางเองที่จุดแยก
#   และเมื่อร่องหนึ่งเต็มถึงจุดแยก ไข่ฟองถัดไปชนไข่ที่ค้างอยู่แล้วถูกดันไปอีกร่อง (ต้องทดลองจริง)
#   โค้งเป็นรูป S (cosine) ชันสุดไม่เกิน SLOT_MAX_DEG เพราะไข่นอนขวางร่องและกลิ้งรอบแกนยาว เลี้ยวแรงไม่ได้
# กึ่งกลางไข่อยู่ระดับเดิม (เส้นอ้างอิง zf = พื้นเรียบเดิม ; ปากถาดต่ำกว่าสันแท่นพักไข่ 3 มม. เท่าเดิม)
SLOT_W, SLOT_PLATE_T, TRAY_FLOOR_T = 38.0, 6.0, 3.0
SLOT_MAX_DEG, SLOT_MIN_L, SLOT_STEP = 25.0, 40.0, 4.0
TRAY_SLOT_DZ = r * math.sqrt(1 - (SLOT_W / 2 / (EGG_L / 2)) ** 2)   # จุดสัมผัสต่ำกว่ากึ่งกลางไข่ (= รัศมีหมุนของไข่ในร่อง)
SLOT_TOP = r - TRAY_SLOT_DZ                                         # ผิวบนแผ่นเจาะร่อง เทียบเส้นอ้างอิง = ความสูงสันที่ไข่ต้องข้ามไปอีกร่อง
TRAY_FLOOR_TOP = SLOT_TOP - SLOT_PLATE_T                            # ผิวพื้นถาด (ใต้แผ่นเจาะร่อง) เทียบเส้นอ้างอิง
assert TRAY_FLOOR_TOP < 0, "ไข่ในร่องต้องไม่แตะพื้นล่าง (แผ่นเจาะร่องหนากว่าที่ไข่จม)"
S_FACT = (math.pi / 2) / t(SLOT_MAX_DEG)               # ความยาวโค้ง S ต่อระยะเยื้อง 1 มม. ที่ชันสุด SLOT_MAX_DEG
EGG_SIDE = EGG_L + 1.0                                # ไข่ 2 แถวเคียงกันได้เมื่อกึ่งกลางร่องห่าง ≥ ความยาวไข่

TRAYS = {}
hi = 0.0                                              # ถาดเสียชิดผนังขวาของช่องอิเล็กทรอนิกส์/ตู้ AI (ใช้เป็นผนังซ้าย)
# แบบทดลอง 5 ถาด: ถาดขนาดใบละ 1 แถว กว้างเท่าระยะสถานี (79 = ช่องใน 76 + ผนัง 3) ปากตรงสถานี ร่องตรงไม่แยก
#   ถาดเสียคง 2 แถว ; ถาดขวาสุดกว้างขึ้น LAST_EXTRA ให้ปลายคานตอนเลื่อนสุดพ้นผนังขวาตู้หลัง
LAST_EXTRA = 6.0
SIZE_HALF = (PITCH - TW) / 2
for k, st in (("reject", 3), ("n0", 5), ("n1", 6), ("n2", 7), ("n3", 8)):
    n_rows = 2 if k == "reject" else 1
    y_hi = 0.0 if k == "reject" else ST_Y[st] + SIZE_HALF
    y_lo = ST_Y[5] + SIZE_HALF + TW if k == "reject" else ST_Y[st] - SIZE_HALF - (LAST_EXTRA if k == "n3" else 0.0)
    T = {"y_hi": y_hi, "y_lo": y_lo, "station": st, "mouth_y": ST_Y[st], "n_rows": n_rows}
    vc = (y_hi + y_lo) / 2
    T["rows"] = [vc - ROW_P / 2, vc + ROW_P / 2] if n_rows == 2 else [ST_Y[st]]
    T["x_back"], T["z_back"] = HUMP[0] - 2.0, HUMP[1] - 3.0   # แขนดันส่งไข่ข้ามขอบหน้าแท่นพักไข่ ลงปากถาดที่ต่ำกว่า 3 มม.
    TRAYS[k] = T
SLOT_FN = {}
for k, T in TRAYS.items():
    assert T["y_lo"] <= T["mouth_y"] - EGG_L / 2 and T["mouth_y"] + EGG_L / 2 <= T["y_hi"], (k, "ไข่ที่ปากถาดต้องอยู่ในความกว้างถาด")
    if T["n_rows"] == 1:                              # ร่องตรงแถวเดียว
        SLOT_FN[k] = lambda i, s, v=T["mouth_y"]: v
        T.update({"stem_len": 0.0, "fork_len": 0.0, "s_sep": 1e9, "v_center": T["mouth_y"]})
        continue
    v_st, v_c = T["mouth_y"], (T["y_lo"] + T["y_hi"]) / 2
    Ls = max(SLOT_MIN_L, S_FACT * abs(v_c - v_st))
    Lf = S_FACT * (ROW_P / 2)
    def center(i, s, v_st=v_st, v_c=v_c, Ls=Ls, Lf=Lf, rows=T["rows"]):
        """กึ่งกลางร่องของแถว i ที่ระยะ s จากปากถาด (u = x_back − s)"""
        if s <= Ls: return v_st + (v_c - v_st) * (1 - math.cos(math.pi * s / Ls)) / 2
        f = min(1.0, (s - Ls) / Lf)
        return v_c + (rows[i] - v_c) * (1 - math.cos(math.pi * f)) / 2
    SLOT_FN[k] = center
    f_sep = math.acos(1 - 2 * EGG_SIDE / ROW_P) / math.pi
    T.update({"stem_len": round(Ls, 2), "fork_len": round(Lf, 2), "s_sep": round(Ls + f_sep * Lf, 2), "v_center": v_c})

def tray_capacity(T, x_front):
    """ไข่ 2 แถวในช่วงที่ร่องห่างกันพอ (จากหน้าถาด) + ไข่แถวเดียวในร่องต้น/ช่วงแยก (ถึงปากถาด)"""
    L_tot = T["x_back"] - (x_front + BUMPER)
    s_front = L_tot - 0.5 - r
    n_par = max(0, int((s_front - T["s_sep"]) // SLOT_P) + 1)
    s_tail = s_front - (n_par - 1) * SLOT_P if n_par else s_front + SLOT_P
    n_single = max(0, int((s_tail - SLOT_P - (r + 1)) // SLOT_P) + 1)
    return n_par, n_single, s_front

# L19: เป้าถาดละ 2 × FEED_N ฟอง = ไข่ 1 รอบป้อน → ยืดถาดออก (หน้าถาดเลื่อนมาทางหน้า) จนทุกถาดจุพอ
# แต่ผู้ใช้ 2026-11-26: ยืดได้ไม่เกิน TRAY_EXTEND_MAX จากถาดตรงเดิม ถ้าไม่พอให้ใช้ความจุเท่าที่ได้ ; หน้าถาดไม่ยื่นเลยแนวหน้าถาดป้อน (L12)
TRAY_EXTEND_MAX = 50.0
X_FRONT0 = math.floor((HUMP[0] - 2.0) - r - 1 - (FEED_N - 1) * SLOT_P - (BUMPER + 0.5 + r))   # ถาดตรงเดิม 2 × FEED_N ฟอง
X_FRONT = X_FRONT0
while min(2 * n + m for n, m, _ in (tray_capacity(T, X_FRONT) for T in [TRAYS["reject"]])) < 2 * FEED_N and X_FRONT > X_FRONT0 - TRAY_EXTEND_MAX:
    X_FRONT -= 1
assert X_FRONT >= U_FRONT + 3.0, "ถาดต้องไม่ยื่นเลยแนวหน้าถาดป้อน (L12)"
for k, T in TRAYS.items():
    T["x_front"] = X_FRONT
    T["zf"] = (lambda T: lambda x: T["z_back"] + (x - T["x_back"]) * t(TRAY_DEG))(T)
    n_par, n_single, s_front = tray_capacity(T, X_FRONT)
    T["per_row"], T["single"], T["capacity"] = n_par, n_single, 2 * n_par + n_single
    fn, xb = SLOT_FN[k], T["x_back"]
    T["slots"] = [[(round(xb - (s_front - j * SLOT_P), 2), round(fn(i, s_front - j * SLOT_P), 2)) for j in range(n_par if T["n_rows"] == 2 else n_single)] for i in range(T["n_rows"])]
    L_tot = xb - (X_FRONT + BUMPER)
    ss = [min(i * 5.0, L_tot) for i in range(int(L_tot // 5) + 2)]
    T["paths"] = [[(round(xb - sv, 2), round(fn(i, sv), 3)) for sv in ss] for i in range(T["n_rows"])]
    T["slot_x"] = [u for u, _ in T["slots"][0]]
for k, T in TRAYS.items():
    foam = f"eva_{k}"
    nm = "ไข่เสีย" if k == "reject" else f"เบอร์ {k[1]}"
    zf, xb, xf, ylo, yhi = T["zf"], T["x_back"], T["x_front"], T["y_lo"], T["y_hi"]
    zfl = lambda x: zf(x) + TRAY_FLOOR_TOP / c(TRAY_DEG)          # ผิวพื้นถาดจริง
    xw = min(xb, U_E - r - 3.0)                       # ผนังถาดจบก่อนเขตที่คานพาไข่ผ่าน (ไข่ที่ถูกยกห้อยต่ำกว่าผนังได้)
    prism(f"out.{k}.floor", M, f"พื้นถาด{nm} อะคริลิกสี {TRAY_FLOOR_T:g} มม. ลาด {TRAY_DEG:g}° (ใต้แผ่นเจาะร่อง ; จุ {T['capacity']} ฟอง)", "xz",
          [(xf, zfl(xf)), (xb, zfl(xb)), (xb, zfl(xb) - TRAY_FLOOR_T), (xf, zfl(xf) - TRAY_FLOOR_T)], (ylo, yhi), f"acrylic_{k}")
    # แผ่นเจาะร่องตัว Y: วาดเนื้อแผ่นที่เหลือระหว่างร่อง (ขอบซ้าย / ขอบขวา / สันกลาง) ในระนาบ u–v แนวราบ แล้วหมุนตามความชันถาดรอบปากถาด
    fn = SLOT_FN[k]
    L_tot = xb - (xf + BUMPER)
    ss = [min(i * SLOT_STEP, L_tot) for i in range(int(L_tot // SLOT_STEP) + 2)]
    ss = sorted(set(ss))
    hw = SLOT_W / 2
    up = [max(fn(0, sv), fn(1, sv)) + hw for sv in ss]
    lo = [min(fn(0, sv), fn(1, sv)) - hw for sv in ss]
    uu = [xb - sv for sv in ss]
    rot = {"rotate": {"axis": [0, 1, 0], "deg": -TRAY_DEG, "pivot": [xb, (ylo + yhi) / 2, T["z_back"]]}}
    zp = (T["z_back"] + TRAY_FLOOR_TOP, T["z_back"] + SLOT_TOP)
    note = f"แผ่นเจาะร่องอะคริลิกใส {SLOT_PLATE_T:g} มม. ร่องกว้าง {SLOT_W:g} (ไข่จม {SLOT_TOP:.1f} มม. = สันที่ไข่ต้องข้ามไปอีกร่อง) ตัดเลเซอร์แผ่นเดียว ขอบร่องลบมุม"
    prism(f"out.{k}.slot.left", M, f"แผ่นเจาะร่องถาด{nm} ขอบซ้าย", "xy",
          [(u, yhi) for u in uu] + [(u, v) for u, v in zip(reversed(uu), reversed(up))], zp, "acrylic_clear", transform=rot, note=note)
    prism(f"out.{k}.slot.right", M, f"แผ่นเจาะร่องถาด{nm} ขอบขวา", "xy",
          [(u, v) for u, v in zip(uu, lo)] + [(u, ylo) for u in reversed(uu)], zp, "acrylic_clear", transform=rot, note=note)
    div = [(u, fn(0, sv) + hw, fn(1, sv) - hw) for u, sv in zip(uu, ss) if (fn(1, sv) - fn(0, sv)) - SLOT_W >= 3.0]
    if div: prism(f"out.{k}.slot.divider", M, f"แผ่นเจาะร่องถาด{nm} สันกลางระหว่าง 2 ร่อง (ปลายแหลมที่จุดแยกลบมุมโค้ง)", "xy",
          [(u, a) for u, a, _ in div] + [(u, b) for u, _, b in reversed(div)], zp, "acrylic_clear", transform=rot, note=note)
    # ผู้ใช้ 2026-11-26: ใต้ถาดเปิดโล่ง (เช็ดพื้น deck ได้) → ผนังขวา / ผนังหน้าเหลือแค่ขอบจากใต้พื้นถาดขึ้นไป ถาดตั้งบนขารองถาด
    zbot = lambda x: zfl(x) - TRAY_FLOOR_T
    prism(f"out.{k}.wall.r", M, f"ผนังขวาถาด{nm} (ขอบจากใต้พื้นถาด สูงกว่าเส้นพื้นอ้างอิง 25)", "xz",
          [(xf - 3, zbot(xf - 3)), (xw, zbot(xw)), (xw, zf(xw) + 25), (xf - 3, zf(xf - 3) + 25)], (ylo - TW, ylo), "acrylic_clear")
    box(f"out.{k}.wall.front", M, f"ผนังหน้าถาด{nm} (ขอบจากใต้พื้นถาด)", (xf - 3, ylo, zbot(xf - 3)), (xf, yhi, zf(xf) + 25), "acrylic_clear")
    if k == "reject":
        # ผนังซ้ายถาดเสียช่วงข้างเลนป้อนที่ยืดออก (u < 0): ต่อจากแถบผนังขวาของเลนป้อนลงถึงใต้พื้นถาด (ช่วง u ≥ 0 ใช้ผนังขวาช่องอิเล็กทรอนิกส์)
        # = ผนังขวาของช่องใต้เลนป้อนด้วย จึงลงถึงโครง ; ช่วงหน้าสุดที่เลนยื่นเลยถาดปิดด้วย tray.panel.right
        prism("out.reject.wall.l", M, "ผนังซ้ายถาดเสียช่วงข้างเลนป้อน = ผนังขวาช่องใต้เลนป้อน (ใต้แถบผนังขวาเลนป้อน ลงถึงโต๊ะ)", "xz",
              [(xf - 3, FRAME_TOP_Z), (0, FRAME_TOP_Z), (0, Ztray(0) + FEED_STRIP_BOT), (xf - 3, Ztray(xf - 3) + FEED_STRIP_BOT)], (0, 5), "acrylic_white")
        prism("tray.panel.right", "input", "แผงข้างขวาใต้เลนป้อน ช่วงที่เลนยื่นเลยหน้าถาด อะคริลิกขาว (ลงถึงโต๊ะ)", "xz",
              [(U_FRONT + 3.0, FRAME_TOP_Z), (xf - 3, FRAME_TOP_Z), (xf - 3, Ztray(xf - 3) + FEED_STRIP_BOT), (U_FRONT + 3.0, Ztray(U_FRONT + 3.0) + FEED_STRIP_BOT)], (0, 5), "acrylic_white")
    box(f"out.{k}.bumper", M, "กันชนโฟม EVA ปลายถาด", (xf, ylo, zfl(xf)), (xf + BUMPER, yhi, zf(xf) + 25), foam)
    T["zbot"] = zbot                                  # ผิวล่างพื้นถาด (เสา 2020 รับใต้พื้นถาด สร้างในส่วนฐาน)

# ------------------------------------------------------------------ module 5: ตู้หลังทรงลิ่ม (สูงด้านหลัง ลาดลงมาทางหน้า) ปิดเฉพาะเขต servo ไม่คลุมรางไข่
M = "cabinet"
U_BACK = U_E + 125.0                                  # ผนังหลัง (servo เลื่อน TD-8120MG ยาวตามแกน ~37 มม. หลังแท่นยก + เว้นช่องซ่อม ~5 มม.)
U_SERVO = U_WALL                                      # ผนังหน้าเขต servo (หลังแท่นพักไข่/ขอบกั้น)
V_R = TRAYS["n3"]["y_lo"] - TW                         # ผนังขวาแนวเดียวกับผนังขวาถาด B
U_WR = min(T["x_back"] for T in TRAYS.values()) - 7.5 # ผนังขวาเริ่มที่ปลายผนังถาด B (ปิดมุมขวา)
U_WL = 318.0                                          # ผนังซ้ายเริ่มที่หลังตู้ AI (ปิดมุมซ้าย)
Z_SLOPE = (128.0, 175.0)                              # แนวลาดของขอบบน: ระดับกึ่งกลางไข่ที่ปลายผนังข้าง → สูงสุดที่ผนังหลัง
z_top = lambda u: Z_SLOPE[0] + (u - U_WR) * (Z_SLOPE[1] - Z_SLOPE[0]) / (U_BACK - U_WR)
CAB_T = 2.0
SLOT_Z0 = 110.0                                       # ร่องให้แขนปัดไข่ลอด (แขนปัดไข่ตัดระนาบผนังที่ z ~116–136) เปิดขึ้นไปถึงขอบบน
# ถาดรองหยดใต้แถวสถานี (สเปกหัวข้อการบำรุงรักษา): 2 ใบ ดึงออกทางซ้าย / ขวาของเครื่องผ่านช่องล่างของผนังข้างตู้หลัง
# วิ่งระหว่างขาฐาน load cell สถานี 5 (u U_E−16..−11 และ +23..+28) และลอดใต้ฐาน load cell ; เสาแท่นพักไข่หน้าอยู่หน้าถาด
DRIP_U = (U_E - 10.5, U_E + 22.5)
DRIP_Z = (5.0, 10.5)
assert DRIP_U[0] > POST_F[1] and DRIP_Z[1] < Z_DECK - 5 - 0.5, "ถาดรองหยดต้องพ้นเสาแท่นพักไข่หน้าและฐาน load cell"
DRIP_SPLIT = (V_R + 3.0 + YB) / 2
SLOT_U = (DRIP_U[0] - 0.5, DRIP_U[1] + 0.5)
# ผนังข้างซ้าย/ขวาเป็นแผ่นเดียวตลอดความลึกตู้หลัง (ผู้ใช้ 2026-11-24) พับไปกับฝาครอบ · ขอบล่างบากเป็นช่องให้ฝาปลายถาดรองหยดเสียบ
# ด้านหน้าของรอยบากถอยออก NOTCH_FRONT_GAP: ตอนพับ มุมรอยบากวิ่งเป็นวงรอบบานพับ ต้องพ้นมุมบนของฝาปลายถาดรองหยด ≥ 2 มม.
NOTCH_FRONT_GAP = 2.5
NOTCH = (SLOT_U[0] - NOTCH_FRONT_GAP, SLOT_U[1], DRIP_Z[1] + 0.5)
for nm, (u0, v0, v1) in {"right": (U_WR, V_R, V_R + 3.0), "left": (U_WL, YB, YB + 3.0)}.items():
    side = 'ขวา' if nm == 'right' else 'ซ้าย'
    prism(f"cab.wall.{nm}", M, f"ผนัง{side}ตู้หลัง แผ่นเดียว ขอบบนลาด (ส่วนหนึ่งของฝาครอบ พับไปกับผนังหลัง ; ขอบล่างบากให้ฝาปลายถาดรองหยด)", "xz",
          [(u0, 5), (NOTCH[0], 5), (NOTCH[0], NOTCH[2]), (NOTCH[1], NOTCH[2]), (NOTCH[1], 5), (U_BACK, 5),
           (U_BACK, z_top(U_BACK)), (u0, z_top(u0))], (v0, v1), "cabinet")
uc = (DRIP_U[0] + DRIP_U[1]) / 2
for key, sgn, (vi, vo) in (("L", +1, (DRIP_SPLIT + 0.5, YB)), ("R", -1, (DRIP_SPLIT - 0.5, V_R + 3.0))):
    a, b = sorted((vi, vo))
    side = "ซ้าย" if key == "L" else "ขวา"
    wall = (YB, YB + 3.0) if key == "L" else (V_R, V_R + 3.0)
    ids = [box(f"cab.drip.{key}", M, f"ถาดรองหยดใต้แถวสถานี ใบ{side} (สเตนเลส/อะคริลิก ลึก 5 มม. ปูกระดาษซับได้)", (DRIP_U[0], a, DRIP_Z[0]), (DRIP_U[1], b, DRIP_Z[0] + 1.5), "acrylic_white"),
           box(f"cab.drip.{key}.lip.f", M, "ขอบถาดรองหยด", (DRIP_U[0], a, DRIP_Z[0] + 1.5), (DRIP_U[0] + 1.5, b, DRIP_Z[1]), "acrylic_white"),
           box(f"cab.drip.{key}.lip.b", M, "ขอบถาดรองหยด", (DRIP_U[1] - 1.5, a, DRIP_Z[0] + 1.5), (DRIP_U[1], b, DRIP_Z[1]), "acrylic_white"),
           box(f"cab.drip.{key}.lip.in", M, "ขอบถาดรองหยดปลายใน", (DRIP_U[0] + 1.5, vi if sgn > 0 else vi - 1.5, DRIP_Z[0] + 1.5),
               (DRIP_U[1] - 1.5, vi + 1.5 if sgn > 0 else vi, DRIP_Z[1]), "acrylic_white"),
           box(f"cab.drip.{key}.end", M, "ฝาปลายถาดรองหยด (อยู่ในช่องผนังข้าง เรียบกับผนัง ; เจาะรูนิ้วจับ)", (DRIP_U[0], wall[0], DRIP_Z[0]), (DRIP_U[1], wall[1], DRIP_Z[1]), "acrylic_white")]
    group(f"cab.drip.{key}", ids, {"type": "translate", "axis": [0, sgn, 0], "states": {"CLOSED": 0, "OPEN": 300}, "default": "CLOSED", "speed": 200.0, "handles": [ids[-1]],
                                   "note": f"ดึงออกทาง{side}ของเครื่องแล้วล้าง (ไข่แตกหยดลงถาดนี้แทนพื้นเครื่อง)"}, f"ถาดรองหยด ใบ{side}")
# ฝาครอบตู้หลังชิ้นเดียว (ผู้ใช้ 2026-11-23): ฝาบนลาด (อะคริลิกใส) + ผนังหลัง + ผนังข้างส่วนหลัง (.c) ประกอบเป็นชิ้นเดียว
# บานพับที่ขอบล่างด้านนอกของผนังหลัง → พับไปข้างหลัง 90° จนผนังหลังนอนราบ (ต้องเว้นที่หลังเครื่อง ~17.5 ซม.)
# ผนังหน้าเขต servo ยึดตาย (แขนปัดไข่ + ขาคานสอดผ่านร่องของมัน ยกไปกับฝาไม่ได้) ฝาบนวางทับขอบบนผนังหน้า ยึดด้วยแม่เหล็ก
# จุดหมุนอยู่หลังสุด/ต่ำสุด ทุกส่วนของฝาครอบจึงเคลื่อนออกจากตัวเครื่องตลอดทาง (check.py ข้อ 2 กวาดตรวจ)
HOOD_OPEN_DEG = 90.0
HOOD_SPEED = 60.0                                     # องศา/วินาที → เปิดสุด 1.5 s (แอนิเมชันใน web3d)
back = [box("cab.wall.back", M, "ผนังหลังตู้หลัง (ส่วนหนึ่งของฝาครอบ ; บานพับ 3 ตัวที่ขอบล่าง)", (U_BACK - 3.0, V_R + 3.0, 5), (U_BACK, YB, z_top(U_BACK - 3.0)), "cabinet")]
lid = prism("cab.lid", M, "ฝาบนลาด อะคริลิกใส (ส่วนหนึ่งของฝาครอบ ; ขอบหน้าวางบนผนังหน้าเขต servo ยึดแม่เหล็ก ; ไม่คลุมรางไข่)", "xz",
            [(U_SERVO, z_top(U_SERVO)), (U_BACK, z_top(U_BACK)), (U_BACK, z_top(U_BACK) + 3.0), (U_SERVO, z_top(U_SERVO) + 3.0)], (V_R + 3.0, YB), "acrylic_clear")
# ที่จับ: แถบนูน 2.5 มม. บนฝาบนใกล้ขอบหน้า กึ่งกลางเครื่อง — คนยืนหน้าเครื่องยกขอบหน้าขึ้นแล้วดันฝาครอบพลิกไปข้างหลัง
HANDLE_U = (U_SERVO + 5.0, U_SERVO + 17.0)
HANDLE_W = 90.0
lid_top = lambda u: z_top(u) + 3.0
handle = prism("cab.hood.handle", M, "ที่จับฝาครอบ (แถบจับนูนบนฝาบนใกล้ขอบหน้า ; ยกขึ้นแล้วดันไปข้างหลัง)", "xz",
               [(HANDLE_U[0], lid_top(HANDLE_U[0])), (HANDLE_U[1], lid_top(HANDLE_U[1])),
                (HANDLE_U[1], lid_top(HANDLE_U[1]) + 2.5), (HANDLE_U[0], lid_top(HANDLE_U[0]) + 2.5)],
               (DRIP_SPLIT - HANDLE_W / 2, DRIP_SPLIT + HANDLE_W / 2), "handle")
group("cab.hood", [lid, handle, *back, "cab.wall.left", "cab.wall.right"],
      {"type": "rotate", "pivot": [U_BACK, (V_R + 3.0 + YB) / 2, 5.0], "axis": [0, 1, 0],
       "states": {"CLOSED": 0, "OPEN": HOOD_OPEN_DEG}, "default": "CLOSED", "speed": HOOD_SPEED, "handles": [handle],
       "note": "ฝาครอบชิ้นเดียว (ฝาบนใส + ผนังหลัง + ผนังข้างทั้งแผ่น) บานพับที่ขอบล่างด้านหลัง พับไปข้างหลัง 90° เพื่อดู/ซ่อม servo แขนปัดไข่ servo คาน และกลไกแขนโยก"},
      "ฝาครอบตู้หลัง")
# ผนังหน้าเขต servo เหลือแผ่นใสแผ่นเดียวแค่ช่วงบน (ผู้ใช้ 2026-11-24): บัง servo แขนปัดไข่ รับขารับแท่นพักไข่หลัง (z 90–98) และเป็นขอบให้ฝาบนวาง
# ขอบล่างแผ่น = ขอบบนช่องขาคานเดิม (ระยะกวาด 79 + ยก + โค้ง + 4) → ขาคานลอดใต้แผ่น ไม่ต้องเจาะช่อง ; ใต้แผ่นเปิดโล่ง (แผงล่างใต้แถวสถานี + ตู้ AI บังด้านหน้าอยู่แล้ว)
# ร่องแขนปัดไข่ขยายไปทางซ้าย (+v) ให้หูยึดสกรูด้านหน้าของ servo แขนปัดไข่ลอด (เดิมหูยึดทะลุผนัง 2.5 × 2 × 12 มม.)
fz = z_top(U_SERVO)
STRIP_Z0 = Z_ARM[1] + LIFT + SAG + 4
assert STRIP_Z0 <= Z_PB - 8, "ขอบล่างแผ่นหน้าต้องต่ำกว่าขารับแท่นพักไข่หลัง (แผ่นต้องรับขารับ)"
TAB_REACH = FLIP_W / 2 + 1 + 6.5 + 0.5                 # จากกึ่งกลางแขนปัดไข่ถึงขอบนอกหูยึด servo (ดู servo(): ตัว servo เริ่มที่ FLIP_W/2 + 1, หูยึด +4..+6.5) + เผื่อ 0.5
holes = [((ST_Y[k] - SLOT_HALF, ST_Y[k] + TAB_REACH), (SLOT_Z0, fz)) for k in PUSHERS]
zs = [STRIP_Z0, SLOT_Z0, fz]
n_w = 0
for z0, z1 in zip(zs, zs[1:]):
    cuts = sorted(vr for vr, zr in holes if zr[0] <= z0 and zr[1] >= z1)
    v_edges = [V_R + 3.0] + [e for vr in cuts for e in vr] + [YB]
    for i in range(0, len(v_edges), 2):
        if v_edges[i + 1] - v_edges[i] > 0.5:
            n_w += 1
            box(f"cab.wall.front.{n_w}", M, "แผ่นหน้าเขต servo อะคริลิกใส 2 มม. แผ่นเดียว (ยึดตาย ; บัง servo แขนปัดไข่ + รับขารับแท่นพักไข่หลัง)", (U_SERVO, v_edges[i], z0), (U_SERVO + CAB_T, v_edges[i + 1], z1), "acrylic_clear")
# ฉากอะลูมิเนียม L 1″×1″ หนา 1.3 ที่ปลายผนังหน้าทั้ง 2 ข้าง (ด้านใน) ยึดลงแผ่นฐาน: ผนังข้างพับไปกับฝาครอบแล้ว ผนังหน้า (รับขารับแท่นพักไข่หลัง) จึงต้องมีที่ยึดปลายของตัวเอง
# ผนังหน้าคงหนา 2 มม.: servo แขนปัดไข่อยู่หลังผนัง 0.5 มม. และขอบกั้นสถานี 1–2 อยู่หน้าผนัง จึงหนาขึ้นไม่ได้ทั้ง 2 ทาง
ANGLE = (25.4, 1.3, 140.0)                           # ขา, ความหนา, ขอบบน (ใต้ฝาบน) — ฉาก BARCO 1"×1" หนา 1.3 (2026-11-29 แทน 15×15×1.5)
u_in = U_SERVO + CAB_T
for key, v_end, sgn in (("L", YB, -1), ("R", V_R + 3.0, +1)):
    side = "ซ้าย" if key == "L" else "ขวา"
    v_leg = sorted((v_end, v_end + sgn * ANGLE[0]))
    v_web = sorted((v_end, v_end + sgn * ANGLE[1]))
    box(f"cab.post.{key}.a", M, f"ฉากยึดปลายผนังหน้า{side} L 1″×1″: ขาแนบหลังผนังหน้า (ยึดสกรู + ลงแผ่นฐาน)", (u_in, v_leg[0], 5), (u_in + ANGLE[1], v_leg[1], ANGLE[2]), "metal")
    box(f"cab.post.{key}.b", M, f"ฉากยึดปลายผนังหน้า{side} L 1″×1″: ขาตั้งฉาก (แนวผนังข้าง ด้านใน)", (u_in + ANGLE[1], v_web[0], 5), (u_in + ANGLE[0], v_web[1], ANGLE[2]), "metal")
# เสากลาง (ฉาก L เดียวกัน) กันแผ่นหน้ายาว 589 โยก: วางพ้นระยะกวาดของขาคาน 2 (+10 มม.) ขึ้นถึงกลางแผ่น ไม่ถึงตัว servo แขนปัดไข่
V_MID_POST = min(V_ARM) - PITCH - 10 - 0.5            # ขอบซ้ายเสา (v) = ขอบขวาช่องกวาดขาคานเดิม
MID_POST_TOP = (STRIP_Z0 + SLOT_Z0) / 2 + 6
box("cab.post.M.a", M, "เสากลางแผ่นหน้า L 1″×1″: ขาแนบหลังแผ่นหน้า (ยึดสกรู + ลงแผ่นฐาน)", (u_in, V_MID_POST - ANGLE[0], 5), (u_in + ANGLE[1], V_MID_POST, MID_POST_TOP), "metal")
box("cab.post.M.b", M, "เสากลางแผ่นหน้า L 1″×1″: ขาตั้งฉาก", (u_in + ANGLE[1], V_MID_POST - ANGLE[1], 5), (u_in + ANGLE[0], V_MID_POST, MID_POST_TOP), "metal")
# ตีนยึดเสาตู้หลัง (ผู้ใช้ 2026-11-29): เศษฉาก BARCO 1″×1″ ยาว 24 มม. นั่งในซอกของฉากเสา
#   ขาตั้งแนบขาตั้งฉากของเสา (.b) ยึด M3 + น็อต · ขานอนบนแผ่นฐาน ยึด M3 หัวเรียบขันจากใต้แผ่นฐาน (หัวจม) น็อตอยู่ในตู้
FOOT_L = {"L": 13.5, "R": 24.0, "M": 24.0}          # ซ้ายสั้น: ฐาน servo ยกแท่น (beam.servo.lift.mount) เริ่มที่ u_in + 15
for key, v_end, sgn in (("L", YB, -1), ("R", V_R + 3.0, +1), ("M", V_MID_POST, -1)):
    uu = (u_in + ANGLE[1], u_in + ANGLE[1] + FOOT_L[key])
    vh = sorted((v_end + sgn * ANGLE[1], v_end + sgn * (ANGLE[1] + ANGLE[0])))
    vv = sorted((v_end + sgn * ANGLE[1], v_end + sgn * 2 * ANGLE[1]))
    box(f"cab.post.{key}.foot.h", M, f"ตีนยึดเสา (เศษฉาก BARCO 1″×1″ ยาว {FOOT_L[key]:g}): ขานอนบนแผ่นฐาน ยึด M3 หัวเรียบจากใต้แผ่นฐาน",
        (uu[0], vh[0], 5), (uu[1], vh[1], 5 + ANGLE[1]), "metal")
    box(f"cab.post.{key}.foot.v", M, "ตีนยึดเสา: ขาตั้งแนบขาตั้งฉากของเสา ยึด M3 + น็อต",
        (uu[0], vv[0], 5 + ANGLE[1]), (uu[1], vv[1], 5 + ANGLE[0]), "metal")
# แผงไฟ servo SV5–SV11 (L18: แถว 5V/GND + C 2200 µF ใกล้ servo ; TD-8120MG กระชากกระแสมาก) บนพื้นตู้หลังฝั่งขวาที่ว่าง หลังแผ่นหน้า พ้นเสากลาง
box("cab.bus.servo", M, "แผงไฟ servo SV5–SV11: แถว 5V/GND (ยึดเสารองบนพื้นตู้หลัง ; ไฟจาก buck สายคู่ใหญ่)", (415, YB - 505, 10), (465, YB - 435, 11.6), "pcb_perfboard")   # แผ่นปริ้นอเนกประสงค์ 5×7 ซม.
cyl("cab.bus.servo.cap", M, "ตัวเก็บประจุ 2200 µF 16V (แผงไฟ servo SV5–SV11)", (440, YB - 493, 11.6 + CAP_L / 2), CAP_R, CAP_L, "z", "capacitor")
# แผงล่างใต้แถวสถานี: ตั้งแต่ข้างตู้ AI ถึงผนังขวา สูงไม่เกินใต้แท่นพักไข่ (ไม่บังการดันไข่)
box("cab.wall.skirt", M, "แผงล่างใต้แถวสถานี (ต่ำกว่าแท่นพักไข่ ไม่ขวางทางไข่ลงถาด)", (TRAYS["n0"]["x_back"] + 0.1, V_R + 3.0, 5), (PF[0] - 0.3, 0.0, Z_PB - 1.0), "cabinet")
# แท่นพักไข่ทุกสถานีวางบนเสา/ขารับ ยึดด้วยสกรูหัวมือหมุน → ยกออกไปล้างได้โดยไม่ใช้เครื่องมือ
import re as _re
group("st.pads", [p["id"] for p in parts if _re.match(r"st\d\.(pad\.|lip$)", p["id"])],
      {"type": "translate", "axis": [0, 0, 1], "states": {"CLOSED": 0, "REMOVED": 45}, "default": "CLOSED",
       "note": "ยกแท่นพักไข่ทั้ง 8 สถานีออกไปล้าง (ของจริงยกทีละสถานี)"}, "แท่นพักไข่ (ยกออกล้าง)")

# ------------------------------------------------------------------ module 5: display + Pi บนหลังคาตู้ AI (หันหาคนหน้าเครื่อง)
M = "display"
DXF, DYC = 190.0, YB / 2
TILT = 35.0
rot = {"axis": [0, -1, 0], "deg": TILT, "pivot": [DXF, DYC, 253]}
# จอ LAFVIN 7" IPS DSI 800×480 capacitive (สเปก L6) ; ขนาดประมาณจากจอ DSI 7" 800×480 ทั่วไป (ตัวจอ 164.9×100 ขอบข้าง ~5 บนล่าง ~7 พื้นที่แสดงผล 154.21×85.92) รอวัดของจริง
# ผู้ใช้ 2026-12-20: เดิม 192.96×110.76 เป็นขนาดจอ Pi 7" ตัวทางการ (ขอบหนา) ใหญ่กว่าจอจริง
D_W, D_H, D_T = 164.9, 100.0, 8.0
VIS_W, VIS_H = 154.21, 85.92
box("disp.body", M, "จอสัมผัส LAFVIN 7\" IPS DSI 800×480 (~165×100×8 ; ไฟเลี้ยงจากขา GPIO ของ Pi)", (DXF, DYC - D_W / 2, 253 - D_T), (DXF + D_H, DYC + D_W / 2, 253), "screen_body", transform={"rotate": rot})
box("disp.face", M, f"จอภาพ {VIS_W:g}×{VIS_H:g} (800×480)", (DXF + (D_H - VIS_H) / 2, DYC - VIS_W / 2, 252.8), (DXF + (D_H + VIS_H) / 2, DYC + VIS_W / 2, 253.2), "screen_face", transform={"rotate": rot})
# Pi 5 เลื่อนขึ้นจากกลางจอ PI_UP (ผู้ใช้ 2026-12-20 ลดจอเหลือสูง 100 → มุมล่างของ Pi จมหลังคา ~2 มม. ; ตำแหน่งรูยึด Pi หลังจอรอวัดของจริง)
PI_UP = 10.0
box("disp.pi5", M, "Raspberry Pi 5 + Active Cooler (ยึดเสาหลังจอ ต่อสาย DSI 160 มม.)", (DXF + D_H / 2 + PI_UP - 28, DYC - 42.5, 253 - D_T - 6 - 26), (DXF + D_H / 2 + PI_UP + 28, DYC + 42.5, 253 - D_T - 6), "pcb_green", transform={"rotate": rot})
_s, _c = math.sin(math.radians(TILT)), math.cos(math.radians(TILT))
# โครงแท่นจอตัว L + ครีบมุม (ผู้ใช้ 2026-12-20: แทนฉากสามเหลี่ยมเต็มแผ่น ; ฐานไม่ยื่นออกนอกตู้ ; แขนขึ้นตรงแล้วหักเข้ารูตอนปลาย) ข้างละชิ้น PETG พิมพ์ชิ้นเดียว
#   มองด้านข้างเป็นตัว L: ขานอนวางบนหลังคา (สกรู 2 ตัว) ยื่นไปรับรูน็อตล่างหลังจอ · ขาตั้งด้านหลังขึ้นตรงไปรับรูน็อตบน · จอ = ด้านเฉียงปิดเป็นสามเหลี่ยม
#   ครีบสามเหลี่ยมที่มุมระหว่างขานอนกับขาตั้ง กันขาตั้งโยกเวลากดจอ
#   มองจากหน้าเครื่องแขนตั้งตรงในแนวฐาน (อยู่ในขอบหลังคา) · ที่ปลายแขนมีแผ่นหักออกข้าง แนบหลังจอ ไปถึงรูน็อต (จอกว้างกว่าหลังคาข้างละ ~1 มม. รูน็อตอยู่ใกล้แนวแขน)
#   ตำแหน่งรู (ห่างขอบจอ DH_IN) เป็นค่าประมาณ รอวัดจอจริง ; น็อตผ่านเสาทองแดงหลังจอเข้าแผ่นปลายแขน
DH_IN = 8.0                                            # รูน็อตห่างขอบจอ
D_PAD, D_PAD_T = 10.0, 5.0                             # แผ่นปลายแขน กว้าง 10 ตามแนวจอ หนา 5 (ยาวตาม v จากรูน็อตถึงแนวแขน)
D_LEG_Z = 10.0                                         # ขานอนสูงจากหลังคา
D_GUSSET = 15.0                                        # ครีบมุม (ขาสามเหลี่ยม)
D_ARM_V, D_FOOT_IN = 8.0, 2.0                          # แขนกว้างตาม v / ห่างขอบหลังคา
ROOF_Z = 235.0
_B = (DXF + D_T * _s, 253 - D_T * _c)                  # มุมล่างหลังของจอ (หลังหมุน)
_on = lambda d: (_B[0] + d * _c, _B[1] + d * _s)       # จุดบนผิวหลังจอ ห่างขอบล่าง d
_h = {"lo": DH_IN, "hi": D_H - DH_IN}
_p1, _p2 = _on(_h["lo"] - D_PAD / 2), _on(_h["lo"] + D_PAD / 2)   # หน้าแปะรูล่าง (บนผิวหลังจอ)
_q1, _q2 = _on(_h["hi"] - D_PAD / 2), _on(_h["hi"] + D_PAD / 2)   # หน้าแปะรูบน
_lz = ROOF_Z + D_LEG_Z
_lt = [(_p1[0], ROOF_Z), _p1, _p2, (_p2[0] + (_p2[1] - _lz), _lz),   # ขานอน: หน้าตั้ง → แปะรูล่าง → ลาดลงถึงผิวบนขานอน
       (_q1[0] - D_GUSSET, _lz), (_q1[0], _lz + D_GUSSET),          # ครีบมุม
       _q1, _q2, (_q2[0], ROOF_Z)]                                  # ขาตั้ง → แปะรูบน → หลังขาตั้งลงหลังคา
for nm, sg in (("r", -1), ("l", +1)):
    hv = DYC + sg * (D_W / 2 - DH_IN)                  # แนวรูน็อตจอ (ใกล้ขอบหลังคา)
    fv = (D_FOOT_IN, D_FOOT_IN + D_ARM_V) if sg < 0 else (YB - D_FOOT_IN - D_ARM_V, YB - D_FOOT_IN)
    prism(f"disp.bracket.{nm}", M, "โครงแท่นจอตัว L + ครีบมุม (ขานอนบนหลังคา สกรู 2 ตัว → รูล่าง · ขาตั้ง → รูบน ; อยู่ในขอบหลังคา)", "xz", _lt, fv, "acrylic_black",
          note=f"แนวรูน็อตจอ v {hv:.1f} ; รูห่างขอบจอ {DH_IN:g} (ประมาณ รอวัด)")
    tv = (hv - D_PAD / 2, fv[1]) if sg < 0 else (fv[0], hv + D_PAD / 2)
    for k, h in _h.items():
        box(f"disp.bracket.{nm}.tab.{k}", M, f"แผ่นปลายแขน{'ล่าง' if k == 'lo' else 'บน'} หักออกข้างแนบหลังจอ ถึงรูน็อต{'ล่าง' if k == 'lo' else 'บน'}ของจอ",
            (DXF + h - D_PAD / 2, tv[0], 253 - D_T - D_PAD_T), (DXF + h + D_PAD / 2, tv[1], 253 - D_T), "petg", transform={"rotate": rot})

# ------------------------------------------------------------------ base
def part_points(p):
    if p["shape"] == "box":
        (x0, y0, z0), (x1, y1, z1) = p["min"], p["max"]
        pts = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    elif p["shape"] == "cylinder":
        h = [p["radius"]] * 3; h["xyz".index(p["axis"])] = p["length"] / 2
        pts = [tuple(cc + sg * hh for cc, hh, sg in zip(p["center"], h, sgn))
               for sgn in [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]]
    else:
        iu, iv, iw = {"xz": (0, 2, 1), "yz": (1, 2, 0), "xy": (0, 1, 2)}[p["plane"]]
        pts = []
        for u, v in p["points"]:
            for w in p["extrude"]:
                q = [0.0, 0.0, 0.0]; q[iu], q[iv], q[iw] = u, v, w; pts.append(tuple(q))
    tr = p.get("transform", {}).get("rotate")
    if tr:
        ax = tr["axis"]; th = math.radians(tr["deg"]); ct, st = math.cos(th), math.sin(th); pv = tr["pivot"]
        def rot_pt(q):
            v = [q[i] - pv[i] for i in range(3)]
            cr = [ax[1] * v[2] - ax[2] * v[1], ax[2] * v[0] - ax[0] * v[2], ax[0] * v[1] - ax[1] * v[0]]
            dt = sum(ax[i] * v[i] for i in range(3))
            return tuple(pv[i] + v[i] * ct + cr[i] * st + ax[i] * dt * (1 - ct) for i in range(3))
        pts = [rot_pt(q) for q in pts]
    return pts

# L21 (ผู้ใช้ 2026-11-26 ปรับครั้งที่ 2): เลิกใช้โครง 2020 → ฐานแบบตู้ / ชั้นวางของ
#   แผ่นฐานอะคริลิก 5 มม. รูปตัว L เฉพาะใต้กล่องปิด (ช่องอิเล็กทรอนิกส์ + ตู้ AI + ตู้หลัง ; ผนังกล่องยึดรอบ แผ่นจึงแข็งพอ) วางบนโต๊ะ Z 0–5 ติดยางกันลื่นแบบกาว
#   ช่องใต้เลนป้อน: แผงอะคริลิกลงถึงโต๊ะ + ฉาก L ซ่อนในมุม · ถาดออก: ฉาก L 1″×1″ ใต้แนวผนังถาด 4 แนว × 3 แถว ตั้งบนโต๊ะ ขันเข้าขอบผนังถาด
M = "base"
n0 = len(parts)
DECK_Z = (0.0, 5.0)
U_TF = X_FRONT - 3.0                                  # ขอบหน้าถาดออก (ผิวนอกผนังหน้าถาด)
V_L, V_RR = YB + 3.0, V_R                             # ขอบซ้าย (X −3 = ผิวนอกผนังซ้ายตู้หลัง) / ขอบขวา (X 592)
deck = prism("base.deck", M, "แผ่นฐานอะคริลิก 5 มม. รูปตัว L ใต้กล่องปิด (ช่องอิเล็กทรอนิกส์ + ตู้ AI + ตู้หลัง) วางบนโต๊ะ ติดยางกันลื่น", "xy",
             [(0.0, V_L), (0.0, 0.0), (U_WR, 0.0), (U_WR, V_RR), (U_BACK, V_RR), (U_BACK, V_L)],
             DECK_Z, "acrylic_white")
# ถาดออกแบบชั้นวาง (ผู้ใช้ 2026-11-27): คาน 2020 วางขวางใต้พื้นถาด 3 เส้น (หน้า / กลาง / หลัง) + เสา 2020 3 ต้นที่ขอบขวาถาด B ใต้ปลายคานพอดี
# (ลองฉาก L ก่อน แล้วผู้ใช้เปลี่ยนเป็น 2020 ทั้งชุด: หน้าตัดสี่เหลี่ยมเหมือนกัน ดูเรียบ ต่อด้วยฉากเข้ามุม)
# เสา 2020 ที่ปลายซ้ายของคานด้วย (ผู้ใช้ 2026-11-27): ชั้นวางมีเสา 6 ต้นรับน้ำหนักเอง ไม่ฝากน้ำหนักกับผนังอะคริลิก 3 มม. ที่มี servo สั่น
# ปลายซ้ายยึดฉากเข้าผนังข้างเคียงแค่จัดแนว (แผงขาวช่องใต้เลน / ผนังขวาช่องอิเล็กทรอนิกส์ – ตู้ AI) → ใต้ถาดโล่ง ไม่มีขากลาง
# 2026-11-29 (ผู้ใช้ ลดงบ, L17 / L21): คาน 2020 → เหล็กกล่องชุบสังกะสี 20×20 หนา 1.2 · เสา 2020 + ฉากเข้ามุม → เสาพิมพ์ PETG ชิ้นเดียวต่อต้น:
#   ตัวเสา 24 (ตามคาน) × 26 + ฐาน 44 × 26 หนา 5 ยื่นเข้าใต้ถาดด้านเดียว (ขวาไม่เลย x 592 ; หลังติด skirt ตู้หลัง จึงกว้างเท่าเสา)
#   + ร่องรองใต้ท่อ (ผนังข้าง 3 สูง 12) + ผนังปิดปลาย 3 (บังรอยตัด ; สูงถึงใต้พื้นถาด −1) · เดือยสวมในท่อ ~15 มม. ไม่ได้วาด (ท่อในโมเดลเป็นแท่งตัน)
# 2026-12-19 (ผู้ใช้): เสาเป็นแท่งสี่เหลี่ยมเรียบ ไม่มีฐาน/ร่อง/ผนังยื่น : 26 × 24 จากโต๊ะถึงใต้พื้นถาด −1 + รูสี่เหลี่ยม 20×20 ลึก 21 ให้ปลายท่อสวม
#   (ท่อยาวเท่าเดิม ; รูบังรอยตัดและล็อกท่อแทนเดือย) · ยางกันลื่นติดใต้เสา · ในโมเดลท่อซ้อนในเสา (check.py ยกเว้นคู่ out.beam.* / out.post.*)
PW = 20.0                                             # หน้าตัดคานเหล็กกล่อง 20×20
PT, P_COL = 3.0, 24.0                                 # ผนังปลายรูเสา (ท่อเริ่มที่ PT จากขอบนอกเสา), ความยาวเสาตามคาน
zb = TRAYS["n0"]["zbot"]
TRAY_ROW_U = {"front": U_TF + 3.0, "mid": float(round((U_TF + U_WR) / 2)), "back": U_WR - PT - PW}   # แถวหลัง: ผนังร่องหลังของเสาพิมพ์ชิดผนังตู้หลัง (U_WR) ไม่ชนฝาครอบ
TRAY_POSTS = []
for row, cu in TRAY_ROW_U.items():
    rn = dict(front='หน้า', mid='กลาง', back='หลัง')[row]
    ztop = zb(cu)                                    # ผิวล่างพื้นถาด (ต่ำสุดในช่วงกว้างคาน)
    zbeam = ztop - PW
    beam_len = -V_RR - 2 * PT
    box(f"out.beam.{row}", "output", f"คานเหล็กกล่องชุบสังกะสี 20×20 หนา 1.2 ใต้ถาดแถว{rn} ยาว {beam_len:.0f} มม. (ขวางถาดทั้ง 3 ใบ ; ปลายสองข้างสวมเดือยเสาพิมพ์ ไม่เจาะ ; ทาสีกันสนิมปลายตัด)",
        (cu, V_RR + PT, zbeam), (cu + PW, -PT, ztop), "steel_galv")
    for side, v_end, sgn, sid, sname in ((+1, V_RR, +1, "", "ขอบขวาถาด B"), (-1, 0.0, -1, ".l", "ขอบซ้ายถาดเสีย (ปีกยึดผนังข้างเคียงจัดแนว)")):
        vv = lambda a, b: (min(v_end + sgn * a, v_end + sgn * b), max(v_end + sgn * a, v_end + sgn * b))
        u0, u1 = cu - PT, cu + PW + PT
        pid = f"out.post.{row}{sid}"
        a, b = vv(0, P_COL)
        box(pid, "output", f"เสาพิมพ์ PETG สี่เหลี่ยมเรียบ {sname} แถว{rn} {u1 - u0:.0f}×{P_COL:.0f} สูง {ztop - 1.0:.1f} "
            f"(รูสี่เหลี่ยม {PW:.0f}×{PW:.0f} ลึก {P_COL - PT:.0f} ให้ปลายท่อสวม ; ยางกันลื่นใต้เสา)",
            (u0, a, 0.0), (min(u1, U_WR), b, ztop - 1.0), "petg")
    TRAY_POSTS += [round(beam_len), round(zbeam - FRAME_TOP_Z), round(zbeam - FRAME_TOP_Z)]
FRAME_LEN, FRAME_JOINTS = [], 0
FRAME_POSTS = [round(x) for x in FEED_ANGLES] + TRAY_POSTS   # ฉาก L มุมช่องใต้เลนป้อน 2 + (คานเหล็กกล่อง, เสาพิมพ์ขวา, เสาพิมพ์ซ้าย) × 3 แถว
parts[:] = parts[n0:] + parts[:n0]                    # ฐานอยู่ต้นรายการ (โมดูล base สร้างก่อน)

labels = [
    {"text": "servo ยกแท่น (แกน = จุดหมุนแขนยกแท่น A)", "pos": [lf_face - 18, VFA, ZF + 45]},
    {"text": "servo โยกคาน (แกน = จุดหมุนล่างแขนโยกคาน 1)", "pos": [sf + 18, V_RB[0] + 10, Z_RP + 30]},
    {"text": f"ถาดป้อน 2 เลน × {FEED_N} ฟอง + ประตูปล่อยไข่ทีละฟอง", "pos": [(U_FRONT + 180) / 2, Y_MID, 240]},
    {"text": "ตู้ AI 2 เลน (กล้อง + ลูกกลิ้ง)", "pos": [249, Y_MID, 345]},
    {"text": "คานส่งไข่ (walking beam) 8 สถานี", "pos": [U_E, (ST_Y[1] + ST_Y[N_ST]) / 2, 215]},
    {"text": "สถานี 1–2: รับไข่จากตู้ AI", "pos": [U_E + FLIP_DU, (ST_Y[1] + ST_Y[2]) / 2, 175]},
    {"text": "สถานี 3: ปัดไข่เสีย", "pos": [U_E + FLIP_DU, ST_Y[3], 175]},
    {"text": "สถานี 4: ว่าง", "pos": [U_E + FLIP_DU, ST_Y[4], 160]},
    {"text": "สถานี 5: ชั่ง + ปัดไข่เบอร์ 0", "pos": [U_E + FLIP_DU, Y5, 175]},
    *[{"text": f"สถานี {5 + i}: ปัดไข่เบอร์ {i}", "pos": [U_E + FLIP_DU, ST_Y[5 + i], 175]} for i in (1, 2, 3)],
    {"text": "ถาด เสีย / เบอร์ 0 / 1 / 2 / 3", "pos": [(X_FRONT + TRAYS["n0"]["x_back"]) / 2, (TRAYS["reject"]["y_hi"] + TRAYS["n3"]["y_lo"]) / 2, 135]},
    {"text": "แผงปุ่ม E-STOP / START", "pos": [U_FRONT - 40, Y_MID, 120]},
]

# เลขอุปกรณ์ (ผู้ใช้ 2026-11-23): SV1–SV9 = servo 9 ตัวเรียงตามทางไข่ไหล · E1–E20 = อุปกรณ์ไฟฟ้า/อิเล็กทรอนิกส์ (E18–E19 แผงไฟ servo เพิ่ม 2026-11-24 ; E20 S2 เพิ่ม 2026-12-20)
# เป็นเลขเรียก ไม่ใช่ขา GPIO (สเปกยังไม่กำหนดผังขา) · ไม่ใช้ "S" เพราะ S1 = เซนเซอร์นับไข่เข้า · parts = ชิ้นที่ใช้วางป้าย (ป้ายอยู่กึ่งกลางชิ้นเหล่านี้)
def dev(did, kind, name, model, part_ids, drives=None):
    d = {"id": did, "kind": kind, "name": name, "model": model, "parts": part_ids}
    if drives: d["drives"] = drives
    return d
devices = [
    dev("SV1", "servo", "ประตูปล่อยไข่ เลนซ้าย", "MG90S", ["esc.L.servo"], "esc.L"),
    dev("SV2", "servo", "ประตูปล่อยไข่ เลนขวา", "MG90S", ["esc.R.servo"], "esc.R"),
    dev("SV3", "servo", "ตัวยกส่งไข่ K0 เลนซ้าย", "MG90S", ["ai.L.k0.servo"], "k0.L"),
    dev("SV4", "servo", "ตัวยกส่งไข่ K0 เลนขวา", "MG90S", ["ai.R.k0.servo"], "k0.R"),
    dev("SV5", "servo", "ยกคานส่งไข่", "TD-8120MG 20 kg", ["beam.servo.lift"], "beam.lift"),
    dev("SV6", "servo", "เลื่อนคานส่งไข่", "TD-8120MG 20 kg", ["beam.servo.shift"], "beam.shift"),
    dev("SV7", "servo", "แขนปัดไข่เสีย (สถานี 3)", "MG90S", ["st3.flipper.servo"], "f1"),
    *[dev(f"SV{8 + i}", "servo", f"แขนปัดไข่เบอร์ {i} (สถานี {5 + i})", "MG90S", [f"st{5 + i}.flipper.servo"], f"kn{i}") for i in range(4)],
    dev("E1", "electronics", "PSU 12V", "12V 8–10A", ["bay.psu"]),
    dev("E2", "electronics", "Buck 12→5V ไฟ servo", "Buck 10A กล่องอะลูมิเนียม", ["bay.board.buck"]),
    dev("E3", "electronics", "ไฟ logic 5V", "LM2596", ["bay.board.lm2596"]),
    dev("E4", "electronics", "บอร์ดควบคุม", "ESP32 DevKit 38 ขา + Base G/V/S", ["bay.board.esp32"]),
    dev("E5", "electronics", "ตัวอ่าน load cell (อยู่ที่ตาชั่ง สถานี 5 ; สาย analog สั้น)", "HX711", ["sc.hx711"]),
    dev("E6", "electronics", "MOSFET ×4 (ไฟบน, ไฟส่องล่าง, N20, สำรอง)", "โมดูล MOSFET 4 ช่อง", ["bay.board.mosfet"]),
    dev("E7", "electronics", "ขั้วไฟ AC", "IEC C14", ["bay.iec"]),
    dev("E8", "electronics", "Load cell สถานี 5", "Load cell 1 kg", ["sc.lc"]),
    dev("E9", "electronics", "มอเตอร์ลูกกลิ้ง", "N20 12V 200 rpm", ["ai.n20"]),
    dev("E10", "electronics", "กล้อง", "IMX219 130° M12", ["ai.camera"]),
    dev("E11", "electronics", "ไฟบน ×4", "COB LED 12V", [f"ai.led.top.{i}" for i in range(1, 5)]),
    dev("E12", "electronics", "ไฟส่องล่าง ×2", "ไฟตาแมว 3W 12V", ["ai.L.candle.led", "ai.R.candle.led"]),
    dev("E13", "electronics", "เซนเซอร์นับไข่เข้า S1 ×2 คู่", "IR break beam 4 ช่อง", ["ai.L.s1.tx", "ai.L.s1.rx", "ai.R.s1.tx", "ai.R.s1.rx"]),
    dev("E14", "electronics", "คอมพิวเตอร์ vision/UI", "Raspberry Pi 5 + Active Cooler", ["disp.pi5"]),
    dev("E15", "electronics", "จอสัมผัส", "LAFVIN 7\" IPS DSI", ["disp.body"]),
    dev("E16", "electronics", "ปุ่มหยุดฉุกเฉิน", "E-STOP หัวเห็ด 22 มม. ไม่มีไฟ", ["btn.estop.cap", "btn.estop.dome"]),
    dev("E17", "electronics", "ปุ่มเริ่ม/พัก", "START/PAUSE มีไฟ", ["btn.start.cap"]),
    dev("E18", "electronics", "แผงไฟ servo SV5–SV11 (ตู้หลัง)", "แผ่นปริ้นบัดกรีเอง 5×7 ซม. แถว 5V/GND + C 2200 µF 16V", ["cab.bus.servo", "cab.bus.servo.cap"]),
    dev("E19", "electronics", "แผงไฟ servo SV1–SV4 (ใต้ถาดป้อน)", "แผ่นปริ้นบัดกรีเอง 5×7 ซม. แถว 5V/GND + C 2200 µF 16V", ["bay.bus.servo", "bay.bus.servo.cap"]),
    dev("E20", "electronics", "เซนเซอร์ไข่ออกตู้ AI S2 ×2 คู่ (หลังผนังหลังตู้ AI ; L22)", "IR break beam 4 ช่อง", ["ai.L.s2.tx", "ai.L.s2.rx", "ai.R.s2.tx", "ai.R.s2.rx"]),
]
_part_ids = {p["id"] for p in parts}
_group_ids = {g["id"] for g in groups}
for d in devices:
    assert all(pid in _part_ids for pid in d["parts"]), f"device {d['id']}: ไม่พบชิ้น {d['parts']}"
    assert d.get("drives") is None or d["drives"] in _group_ids, f"device {d['id']}: ไม่พบกลุ่ม {d['drives']}"

# L17 (ผู้ใช้ 2026-11-27 ปรับจาก "พิมพ์น้อยที่สุด" เป็น "พิมพ์ตามเหมาะสม"): ชิ้นรูปทรง 3 มิติที่เล็กพอฐานพิมพ์ 260 × 260 และได้ประโยชน์จากการแก้ซ้ำ
# → พิมพ์ PETG ; คงอะคริลิกตัดเลเซอร์ไว้กับกลไกแขนโยก (แขนคู่ต้องยาวเท่ากันเป๊ะ + ลูกปืนอัดในรู) แผ่นคาน แผ่น V แผ่นเจาะร่องตัว Y และผนังตู้
# รูปทรงในโมเดลยังเป็นแบบเดิม (ออกแบบดุม servo / ปลอกหมุด สำหรับพิมพ์จริงในระยะ 5)
import re as _re2
PRINTED = [(r"ai\.[LR]\.k0\.(bar|prong\d|yoke\..+)$", "ตัวยกส่งไข่ K0 + แผ่นร่อง scotch yoke พิมพ์เป็นชิ้นเดียว"),
           (r"esc\.[LR]\.rocker(\.barP\d)?$", "คานกระดกประตูปล่อยไข่ตัว H พิมพ์ชิ้นเดียว มีปลอกยึดหมุด"),
           (r"st\d\.flipper$", "แขนปัดไข่พิมพ์ มีดุมรับเฟือง servo ในตัว ขอบแตะไข่มน"),
           (r"st\d\.bracket(\.[lr])?$", "ขารับแท่นพักไข่หลังพิมพ์ มีบ่ากำหนดตำแหน่ง"),
           (r"ai\.n20\.mount$", "ฉากยึด N20 พิมพ์ มีตัวรัดมอเตอร์"),
           (r"disp\.bracket\.[lr]$", "โครงแท่นจอตัว L + ครีบมุม พิมพ์ชิ้นเดียว (แผ่นปลายขาหักเข้ารูน็อตหลังจอ)"),
           (r"beam\.horn\.(shift|lift)$", "ดุมพิมพ์ต่อเฟือง servo TD-8120MG เข้าแขนโยก (แทนแขน servo ที่แถม ลดระยะคลอน)")]
for p in parts:
    for pat, why in PRINTED:
        if _re2.match(pat, p["id"]):
            p["material"] = "petg"
            p["note"] = (p.get("note", "") + " ; " if p.get("note") else "") + f"พิมพ์ PETG (L17): {why}"
            break
out_parts = [frame.map_part(p) for p in parts]
out_groups = [dict(g, motion=frame.map_motion(g["motion"])) for g in groups]
out_labels = [dict(lb, pos=[R1(v) for v in frame.pt(lb["pos"])]) for lb in labels]
ALL_PTS = [q for p in out_parts for q in part_points(p)]
BBOX_MIN = [R1(min(q[i] for q in ALL_PTS)) for i in range(3)]
BBOX_MAX = [R1(max(q[i] for q in ALL_PTS)) for i in range(3)]
X_SPEC = lambda v: R1(frame.OFF - v)

layout = {
    "note": "ค่าในกรอบสร้าง (u = ทิศไข่ไหลผ่าน AI หน้า → หลัง, v = ไปทางซ้าย ; x = OFF − v, y = u − U0) ใช้ภายใน tools/anim.py และ check.py",
    "OFF": frame.OFF, "U0": frame.U0, "lanes": LANE, "lane_station": LANE_ST,
    "feed": {"n": FEED_N, "slope_deg": FEED_SLOPE, "pitch": round(FEED_PITCH, 3), "u_in": U_FEED_IN, "u_p1": ESC_X_P1, "pin_r": ESC_PIN_R,
             "floor_material": "acrylic_clear", "egg_lift": round(FEED_EGG_LIFT, 3), "v_apex": round(FEED_V_APEX, 3), "v_deg": FEED_V_DEG,
             "v_end_u": FEED_V_U[1], "ai_ramp": [183.0, 123.1], "ramp_rel": round(123.1 - Ztray(183.0), 3)},
    # L20: ไข่กลิ้งบน 2 จุดสัมผัส (ร่อง V / รางแท่งคู่) — r_eff = ระยะจากแกนยาวของไข่ถึงจุดสัมผัส ; inertia_k = I / (m r_eff²) = 0.4 (r / r_eff)²
    # (ไข่ทรงรีหมุนรอบแกนยาว I = 0.4 m r²) ; normal_factor = แรงกดรวมที่จุดสัมผัส / น้ำหนัก (คูณแรงต้านการกลิ้งของวัสดุ)
    "track": {
        "feed": {"type": "V", "deg": FEED_V_DEG, "contact_dv": round(FEED_V_DV, 3), "r_eff": round(FEED_V_DZ, 3),
                 "inertia_k": round(0.4 * (r / FEED_V_DZ) ** 2, 4), "normal_factor": round(1 / c(FEED_V_DEG), 4), "material": "acrylic_clear"},
        "trays": {"type": "slot", "slot_w": SLOT_W, "plate_t": SLOT_PLATE_T, "barrier": round(SLOT_TOP, 3), "max_deg": SLOT_MAX_DEG,
                  "r_eff": round(TRAY_SLOT_DZ, 3), "inertia_k": round(0.4 * (r / TRAY_SLOT_DZ) ** 2, 4),
                  "normal_factor": round(math.hypot(SLOT_W / 2 / (EGG_L / 2) ** 2, TRAY_SLOT_DZ / r ** 2) / (TRAY_SLOT_DZ / r ** 2), 4),
                  "material": "acrylic_n0"},
        "flat": {"inertia_k": 0.4, "normal_factor": 1.0},
    },
    "frame": {"profile": "ไม่มีโครง 2020 (L21 ปรับ) ; ฉาก L 1″×1″", "members_mm": FRAME_LEN, "total_mm": sum(FRAME_LEN), "joints": FRAME_JOINTS,
              "posts_mm": FRAME_POSTS, "posts_total_mm": sum(FRAME_POSTS),
              "z": [FRAME_TOP_Z, FRAME_TOP_Z], "deck_z": list(DECK_Z)},
    "ramp": [list(RAMP0), [R1(RAMP1[0]), R1(RAMP1[1])]],
    "ai_drawer": {"group": "ai.drawer", "travel": DRAWER_TRAVEL, "floor_z": list(DRAWER_FLOOR),
                  "chains": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in ch.items()} for k, ch in CHAINS.items()},
                  "chain_parts": {k: [f"ai.chain.{k}.anchor", f"ai.chain.{k}.end"] + ([f"ai.chain.{k}.riser"] if k == "harness" else []) for k in CHAINS},
                  "note": "ช่องรางกระดูกงู: u/z = หน้าตัดช่อง ; v_bend = โค้งตอนลิ้นชักปิด ; v_fixed = ปลายยึดกับตู้ ; v_move = ปลายฝั่งลิ้นชักตอนปิด (กรอบสร้าง)"},
    "stations": {"u": U_E, "z": Z_E, "pitch": PITCH, "v": ST_Y, "role": ST_ROLE, "pad_deg": PAD_DEG,
                 "pad_front": list(PF), "pad_back": list(PB), "pad_bottom": Z_PB, "lip_u": PB[1] + 1},
    "beam": {"lift": LIFT, "egg_lifted": EGG_LIFTED, "notch_seat": round(NOTCH_SEAT, 3), "notch_v": notch_y, "z_notch_down": round(Z_NB, 3),
             "shift_time": SHIFT_TIME, "plate_in": PLATE_IN, "plate_out": PLATE_OUT, "side_g": round(SIDE_G, 3)},
    "rocker": {"length": L_ROCK, "phi": round(PHI, 4), "sag": round(SAG, 3), "pivot_u": U_RC, "pivot_z": Z_RP, "pivots_v": list(V_RB),
               "arms_v": list(V_ARM), "lift_link": L_LINK, "lift_link_deg": round(TH_L, 3)},
    "hump": [round(v, 3) for v in HUMP],
    "pushers": {str(k): v[0] for k, v in PUSHERS.items()},
    "flipper": {"du": FLIP_DU, "dz": FLIP_DZ, "length": FLIP_L, "thick": FLIP_T, "rest": FLIP_REST, "kick": FLIP_KICK, "slot_half": SLOT_HALF},
    "tray_slope_deg": TRAY_DEG,
    "trays": {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in T.items() if kk not in ("zf", "zbot")} for k, T in TRAYS.items()},
}
meta = {
    "name": "Egg sorter Lite — 3D spec (AI 2 เลน + คานส่งไข่)",
    "units": "mm", "up_axis": "Z",
    "axes": {"X": "ซ้าย → ขวา มองจากหน้าเครื่อง (0 = ขอบซ้ายของถาดป้อน/ตู้ AI)", "Y": "หน้า → หลัง (0 = ขอบหน้าถาดป้อน)", "Z": "ขึ้น (0 = ผิวโต๊ะ ; แผ่นฐานใต้กล่องปิด Z 0–5 ; L21)"},
    "bounding_box": {"min": BBOX_MIN, "max": BBOX_MAX},
    "source_doc": "../specs/lite-single-lane.md",
    "egg": {"diameter": EGG_B, "length": EGG_L, "radii_long_axis_y": [EGG_B / 2, EGG_L / 2, EGG_B / 2], "material": "egg",
            "min_diameter": EGG_MIN_B, "min_length": EGG_MIN_L,
            "note": "ไข่ออกแบบ: ไข่ไก่เบอร์ 0 ถึงราว 80 g + เผื่อ ; ในเครื่อง Lite แกนยาวของไข่ขนาน X ตลอดทาง"},
    "rolling_resistance": {**ROLLING_RESISTANCE, "note": "ค่าชั่วคราวตามวัสดุผิว (L8) → แทนด้วยค่าจากการทดลอง slow-mo"},
    "stations": {str(k): {"x": X_SPEC(ST_Y[k]), "role": ST_ROLE[k]} for k in ST_Y},
    "grade": {"threshold_g": 65, "min_g": {"n0": 70, "n1": 65, "n2": 60, "n3": None},
              "rule": "มากกว่า 70 g → เบอร์ 0 (สถานี 5) ; มากกว่า 65 → เบอร์ 1 (สถานี 6) ; มากกว่า 60 → เบอร์ 2 (สถานี 7) ; ที่เหลือ / ค่าชั่งเชื่อไม่ได้ → เบอร์ 3 (สถานี 8)"},
    "trays": {k: {"rows": T["n_rows"], "per_row": T["per_row"], "single": T["single"], "capacity": T["capacity"], "station": T["station"],
                  "x_range": sorted([X_SPEC(T["y_lo"]), X_SPEC(T["y_hi"])]), "y_front": R1(T["x_front"] - frame.U0), "y_mouth": R1(T["x_back"] - frame.U0)}
              for k, T in TRAYS.items()},
    "feed": {"lanes": 2, "per_lane": FEED_N, "capacity": 2 * FEED_N, "egg_diameter": EGG_B, "slope_deg": FEED_SLOPE,
             "y_inner_front": R1(U_FEED_IN - frame.U0), "note": "L19: ถาดป้อนจุ 1 แผง (30 ฟอง) นับจากไข่ Ø48 ; ฟองแรกพิงหมุดกั้นหน้าของประตูปล่อยไข่"},
    "layout_build": layout,
    "version": "lite-2026-12-04-ai-drawer",
}
out = {"meta": meta, "materials": materials, "parts": out_parts, "groups": out_groups, "labels": out_labels, "devices": devices}
json.dump(out, open(os.path.join(OUT, "parts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out_parts), "parts,", len(out_groups), "groups ; bbox", BBOX_MIN, BBOX_MAX)
print("stations x", {k: X_SPEC(v) for k, v in ST_Y.items()}, " Z_E", Z_E, " notch seat", round(NOTCH_SEAT, 2), " hump", [R1(v) for v in HUMP], f" side-g {SIDE_G:.2f}")
for k, T in TRAYS.items():
    print(f"  tray {k:6s} x {X_SPEC(T['y_hi']):.0f}..{X_SPEC(T['y_lo']):.0f}  y {T['x_front'] - frame.U0:.1f}..{T['x_back'] - frame.U0:.1f}  z_back {T['z_back']:.1f}  2 แถว × {T['per_row']} + แถวเดียว {T['single']} = {T['capacity']} ฟอง  ร่องต้น {T['stem_len']:.0f} แยก {T['fork_len']:.0f}")
print(f"  feed {FEED_N}/lane  inner front y {U_FEED_IN - frame.U0:.1f}  front z {Ztray(U_FRONT) + 18:.1f}  bay top {BAY_TOP}"
      f"  V contact ±{FEED_V_DV:.1f} r_eff {FEED_V_DZ:.2f} apex {FEED_V_APEX:.2f} lift {FEED_EGG_LIFT:.2f}  slot r_eff {TRAY_SLOT_DZ:.2f} สัน {SLOT_TOP:.2f} floor {TRAY_FLOOR_TOP:.2f}")
print(f"  ฉาก L มุมช่องใต้เลน {[round(x) for x in FEED_ANGLES]} · ถาดออก (คานเหล็กกล่อง/เสาพิมพ์ขวา/ซ้าย) {TRAY_POSTS}")
