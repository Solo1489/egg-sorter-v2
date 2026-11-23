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

SRV_BEAM = (40.7, 19.7, 42.9)                          # servo คาน DS3218 20 kg (ตัว 40×20×40.5 ≈ MG996R เดิม ต่างกัน < 1 มม. จึงคงขนาดกล่องเดิม)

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
    "beam":           {"color": "#2fa4d9", "opacity": 0.85, "roughness": 0.4, "note": "คานส่งไข่ (อะคริลิก/อะลูมิเนียม)"},
    "silicone":       {"color": "#8f969e", "opacity": 1.0, "roughness": 0.9, "note": "ลูกกลิ้งหุ้มยาง"},
    "metal":          {"color": "#b8bcc2", "opacity": 1.0, "metalness": 0.8, "roughness": 0.3},
    "load_cell":      {"color": "#c9cdd2", "opacity": 1.0, "metalness": 0.7, "roughness": 0.35},
    "servo":          {"color": "#26282e", "opacity": 1.0, "roughness": 0.5},
    "motor":          {"color": "#c7a76b", "opacity": 1.0, "metalness": 0.6, "roughness": 0.4},
    "pcb_green":      {"color": "#1f6f3a", "opacity": 1.0, "roughness": 0.6},
    "pcb_blue":       {"color": "#1d4fa0", "opacity": 1.0, "roughness": 0.6},
    "pcb_black":      {"color": "#202020", "opacity": 1.0, "roughness": 0.6},
    "psu":            {"color": "#9ea3a8", "opacity": 1.0, "metalness": 0.6, "roughness": 0.4},
    "sensor":         {"color": "#111111", "opacity": 1.0, "roughness": 0.6},
    "led":            {"color": "#ffffff", "opacity": 1.0, "emissive": "#fff6e0", "emissiveIntensity": 1.5},
    "screen_body":    {"color": "#0d0d0f", "opacity": 1.0, "roughness": 0.3},
    "screen_face":    {"color": "#123a6b", "opacity": 1.0, "emissive": "#1e5aa8", "emissiveIntensity": 0.6},
    "button_red":     {"color": "#d32f2f", "opacity": 1.0, "emissive": "#ff3b30", "emissiveIntensity": 0.4},
    "button_green":   {"color": "#2e9d3a", "opacity": 1.0, "emissive": "#2ecc40", "emissiveIntensity": 0.4},
    "cabinet":        {"color": "#eceef1", "opacity": 1.0, "roughness": 0.55, "note": "แผ่นปิดตู้หลัง (อะคริลิกขาวขุ่น/ACP)"},
    "capacitor":      {"color": "#1f3f8a", "opacity": 1.0, "roughness": 0.4, "note": "ตัวเก็บประจุ"},
    "handle":         {"color": "#3a3f47", "opacity": 1.0, "roughness": 0.45, "note": "ที่จับ (กดหรือคลิกในเว็บเพื่อเปิด/ปิดกลุ่มที่ระบุ handles)"},
    "eva_reject":     {"color": "#b8483a", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาดเสีย"},
    "eva_A":          {"color": "#3a7bd5", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาด A"},
    "eva_B":          {"color": "#3aa66b", "opacity": 1.0, "roughness": 0.95, "note": "โฟม EVA ถาด B"},
    "egg":            {"color": "#f1e3cf", "opacity": 1.0, "roughness": 0.7},
}
# L8: แรงต้านการกลิ้งชั่วคราว ตามวัสดุผิวที่ไข่กลิ้ง → แทนด้วยค่าจากการทดลอง slow-mo (สเปกหัวข้อ 8)
ROLLING_RESISTANCE = {"eva_*": 0.05, "acrylic_*": 0.01, "cradle": 0.02, "*": 0.02}

# ------------------------------------------------------------------ module 1: input (ถาดป้อน 2 เลน + ช่องอิเล็กทรอนิกส์) — v2
M = "input"
Ztray = lambda x: 123.4 + (180 - x) * t(6)
box("bay.wall.right", M, "ผนังขวาช่องอิเล็กทรอนิกส์ (ผนังซ้ายของถาดเสียด้วย)", (0, 0, 5), (180, 3, 118), "acrylic_white")
BAY_SPLIT = 46.0                                      # ผนังซ้ายช่องอิเล็กทรอนิกส์: ล่างยึดตาย (ขั้วไฟ AC + บัง PSU) / บนเป็นหน้าลิ้นชัก
box("bay.wall.left", M, "ผนังซ้ายช่องอิเล็กทรอนิกส์ ส่วนล่าง (ยึดตาย มีขั้วไฟ AC)", (0, YB - 3, 5), (180, YB, BAY_SPLIT), "acrylic_white")
box("bay.wall.front", M, "ผนังหน้าช่องอิเล็กทรอนิกส์ (แผงปุ่ม)", (0, 3, 5), (3, YB - 3, 118), "acrylic_white")
def box_with_hole(id, mod, name, mn, mx, hole_v, hole_z, mat, hole_name):
    """ผนังบาง (หนาตาม u) เจาะรูสี่เหลี่ยม hole_v × hole_z → 4 ชิ้น (id เดิม = ส่วนล่างรู)"""
    box(id, mod, f"{name} (ใต้{hole_name})", mn, (mx[0], mx[1], hole_z[0]), mat)
    box(f"{id}.top", mod, f"{name} (เหนือ{hole_name})", (mn[0], mn[1], hole_z[1]), mx, mat)
    box(f"{id}.r", mod, f"{name} (ขวาของ{hole_name})", (mn[0], mn[1], hole_z[0]), (mx[0], hole_v[0], hole_z[1]), mat)   # v น้อย = X มาก = ขวา
    box(f"{id}.l", mod, f"{name} (ซ้ายของ{hole_name})", (mn[0], hole_v[1], hole_z[0]), (mx[0], mx[1], hole_z[1]), mat)

# สายจากช่องอิเล็กทรอนิกส์ออกทางรูเดียวที่ผนังหลังช่อง + ผนังหน้าตู้ AI (ประกบกัน) เหนือ servo K0 เลนซ้าย ใต้กลไกประตูปล่อยไข่ (ผู้ใช้ 2026-11-24)
CABLE_HOLE_X, CABLE_HOLE_Z = (36.0, 52.0), (86.0, 100.0)          # พิกัดสเปก X (ซ้าย → ขวา) ; v = YB − X
CABLE_HOLE_V = (YB - CABLE_HOLE_X[1], YB - CABLE_HOLE_X[0])
box_with_hole("bay.wall.back", M, "ผนังหลังช่องอิเล็กทรอนิกส์", (177, 3, 5), (180, YB - 3, 118), CABLE_HOLE_V, CABLE_HOLE_Z, "acrylic_white",
              "รูสายออก + ยางกันบาด")
prism("tray.floor", M, "พื้นถาดป้อน 2 เลน เอียง 6°", "xz",
      [(5, Ztray(5)), (180, Ztray(180)), (180, Ztray(180) - 5), (5, Ztray(5) - 5)], (5, Y_IN), "acrylic_clear",
      note="เจาะร่อง 8×20 มม. ให้หมุดกั้นของประตูปล่อยไข่ เลนละ 4 ร่อง (กลางเลน ±13 มม.) ที่ X 118.5 และ 168 ของเลน")
prism("tray.wall.right", M, "ผนังขวาถาดป้อน (สูงจากพื้น 18)", "xz",
      [(0, 118), (180, 118), (180, Ztray(180) + 18), (0, Ztray(0) + 18)], (0, 5), "acrylic_clear")
prism("tray.wall.left", M, "ผนังซ้ายถาดป้อน (สูงจากพื้น 45)", "xz",
      [(0, 118), (180, 118), (180, Ztray(180) + 45), (0, Ztray(0) + 45)], (Y_IN, YB), "acrylic_clear")
prism("tray.wall.mid", M, "ผนังกลางถาดป้อน", "xz",
      [(5, Ztray(5)), (180, Ztray(180)), (180, Ztray(180) + 25), (5, Ztray(5) + 25)], Y_DIV, "acrylic_clear")
box("tray.wall.front", M, "ผนังหน้าถาดป้อน", (0, 5, 118), (5, Y_IN, Ztray(0) + 18), "acrylic_clear")

ESC_PIN_DY, ESC_PIN_R, ESC_BAR_W = 13.0, 3.0, 4.5
ESC_X_P1, ESC_X_P2 = 168.0, 118.5
ESC_P2_ADJ = (114.0, 124.0)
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
               (ESC_PIVOT_X - 8, yc + 3.2, 105), (ESC_PIVOT_X + 8, yc + 5.5, 111), "servo_horn")
    rk = [horn, box(f"esc.{L}.rocker", M, f"คานกระดกประตู เลน{LNAME[L]} (คานกลางของชิ้นรูปตัว H)", (xa, yc - 3, 105.5), (xb, yc + 3, 110.5), "acrylic_cut",
              note="ตัว H ทั้งชิ้น (คานกลาง + คานขวาง 2 ข้าง) ตัดจากอะคริลิก 5 มม. แผ่นเดียว"),
          box(f"esc.{L}.rocker.barP2", M, f"คานขวางรับหมุดกั้นหลัง (ร่องปรับ X {ESC_P2_ADJ[0]:g}–{ESC_P2_ADJ[1]:g})", (x0, yc - half, 105.5), (xa, yc + half, 110.5), "acrylic_cut"),
          box(f"esc.{L}.rocker.barP1", M, "คานขวางรับหมุดกั้นหน้า", (xb, yc - half, 105.5), (x1, yc + half, 110.5), "acrylic_cut")]
    group(f"esc.{L}", rk, {"type": "rotate", "pivot": [ESC_PIVOT_X, yc, 108], "axis": [0, -1, 0],
                             "states": {"HOLD": ESC_DEG, "RELEASE": -ESC_DEG}, "default": "HOLD",
                             "note": "บวก = ฝั่งตู้ AI ยกขึ้น ; หมุดกั้นหน้า/หลัง เลื่อนแนวตั้งตาม"}, f"ประตูปล่อยไข่ เลน{LNAME[L]}")
    p2 = [cyl(f"esc.{L}.pinP2{sfx}", M, f"หมุดกั้นหลัง {side}", (ESC_X_P2, yc + dy, (110.5 + tipP2) / 2), ESC_PIN_R, tipP2 - 110.5, "z", "metal")
          for sfx, side, dy in (("a", "ฝั่งขวา", -ESC_PIN_DY), ("b", "ฝั่งซ้าย", ESC_PIN_DY))]
    p1 = [cyl(f"esc.{L}.pinP1{sfx}", M, f"หมุดกั้นหน้า {side}", (ESC_X_P1, yc + dy, (110.5 + tipP1) / 2), ESC_PIN_R, tipP1 - 110.5, "z", "metal")
          for sfx, side, dy in (("a", "ฝั่งขวา", -ESC_PIN_DY), ("b", "ฝั่งซ้าย", ESC_PIN_DY))]
    group(f"esc.{L}.p1", p1, {"type": "translate", "axis": [0, 0, 1], "states": {"HOLD": ESC_TRAVEL, "RELEASE": -ESC_TRAVEL}, "default": "HOLD",
                              "follows": f"esc.{L}", "note": "HOLD: ปลายหมุดสูงกว่าพื้น 15 มม. / RELEASE: ต่ำกว่าพื้น 1 มม."}, "หมุดกั้นหน้า (คู่)")
    group(f"esc.{L}.p2", p2, {"type": "translate", "axis": [0, 0, 1], "states": {"HOLD": -ESC_TRAVEL, "RELEASE": ESC_TRAVEL}, "default": "HOLD",
                              "follows": f"esc.{L}"}, "หมุดกั้นหลัง (คู่)")
    servo(f"esc.{L}.servo", M, f"เซอร์โวประตูปล่อยไข่ เลน{LNAME[L]}", (ESC_PIVOT_X, 0, 108), (yc + 7, yc + 29.7))

for btn, btn_name, btn_y, btn_mat in (("estop", "E-STOP", 30, "button_red"), ("start", "START/PAUSE", 130, "button_green")):
    cyl(f"btn.{btn}.bezel", M, f"{btn_name} ขอบ", (-3, btn_y, 75), 13, 6, "x", "metal")
    cyl(f"btn.{btn}.cap", M, f"{btn_name} ปุ่มมีไฟ", (-9, btn_y, 75), 10, 6, "x", btn_mat)
box("bay.psu.case", M, "ครอบ PSU", (7, YB - 89, 5), (123, YB - 5, 46), "acrylic_clear")
box("bay.psu", M, "PSU 12V 8–10A (110×78×38)", (10, YB - 86, 5), (120, YB - 8, 43), "psu")
# ช่องอิเล็กทรอนิกส์เปิดด้วยประตูบานพับขอบหน้า (ผู้ใช้ 2026-11-24 แทนลิ้นชักเลื่อน + รางกระดูกงู): บอร์ดอยู่กับที่ สายไม่ต้องงอทุกครั้งที่เปิด
# บอร์ดที่ต้องจับบ่อย (ESP32 + LM2596) อยู่ชิดประตู · buck / MOSFET ที่แทบไม่ต้องยุ่งอยู่ด้านใน · USB ของ ESP32 ต่อออกช่องที่ผนังหน้า (แฟลชโดยไม่เปิดประตู)
# HX711 อยู่ที่ตาชั่ง (sc.hx711) และแผงไฟ servo + C อยู่ใกล้ servo (L18) → สายจากช่องน้อยลง ออกทางรูเดียวที่ผนังหลัง
BAY_DOOR_OPEN = 100.0
door = [box("bay.door.panel", M, "ประตูช่องอิเล็กทรอนิกส์ (ผนังซ้ายส่วนบน ; บานพับ 2 ตัวที่ขอบหน้า ปิดด้วยแม่เหล็ก ; เจาะร่องนิ้วจับที่ขอบหลัง ไม่มีมือจับยื่น)",
            (0, YB - 3, BAY_SPLIT), (180, YB, 118), "acrylic_white")]
group("bay.door", door, {"type": "rotate", "pivot": [0.0, YB, (BAY_SPLIT + 118) / 2], "axis": [0, 0, 1],
                         "states": {"CLOSED": 0, "OPEN": BAY_DOOR_OPEN}, "default": "CLOSED", "speed": 90.0, "handles": door,
                         "note": "บานพับที่ขอบหน้า (มุมหน้าซ้ายของเครื่อง) เปิดออกไปทางซ้าย 100° แบบประตูตู้"}, "ประตูช่องอิเล็กทรอนิกส์")
box("bay.shelf", M, "ชั้นวางบอร์ด (วางบนเดือยรับ ยึดสกรูหัวมือหมุน ; ถอดปลั๊กที่รูสายแล้วยกออกทั้งแผ่นได้เมื่อต้องซ่อม PSU ใต้ชั้น)", (5, 5, 47), (175, YB - 5, 50), "acrylic_clear")
box("bay.board.esp32", M, "ESP32 DevKit 38 ขา บนบอร์ดขยาย G/V/S ชิดประตู (servo 9 ตัวด้วย LEDC PWM ; ใช้แค่ขา S+G ไฟ servo มาจากแผงไฟ servo 2 จุด ; ปลาย USB หันหน้าเครื่อง)",
    (15, YB - 36, 50), (70, YB - 8, 63), "pcb_black")
box("bay.board.lm2596", M, "LM2596 ตั้ง 5V ชิดประตู (ไฟ logic: ESP32, HX711, เซนเซอร์นับไข่)", (80, YB - 29, 50), (123, YB - 8, 64), "pcb_blue")
box("bay.board.buck", M, "Buck 12→5V 10A กล่องอะลูมิเนียม 66×58×23 ด้านใน (ไฟ servo → สายคู่ใหญ่ไปแผงไฟ servo 2 จุด)", (80, 12, 50), (146, 70, 73), "psu")
box("bay.board.mosfet", M, "MOSFET ×4 ด้านใน: ไฟบน, ไฟส่องล่าง, N20 (+ ไดโอดกันไฟย้อน), สำรอง 1", (15, YB - 151, 50), (37, YB - 116, 56), "pcb_green")
box("bay.usb", M, "ช่อง USB-C ยึดแผงที่ผนังหน้า (สายต่อสั้นจาก ESP32 ; แฟลชเฟิร์มแวร์/ดู log โดยไม่ต้องเปิดประตู)", (-2, YB - 72, 60), (0, YB - 60, 68), "pcb_black")
# แผงไฟ servo SV1–SV4 (L18: แถว 5V/GND + ตัวเก็บประจุใกล้ servo) ยึดใต้พื้นถาดป้อน
box("bay.bus.servo", M, "แผงไฟ servo SV1–SV4: แถว 5V/GND (ยึดเสารองใต้พื้นถาดป้อน ; ไฟจาก buck สายคู่ใหญ่)", (60, YB - 70, 114), (90, YB - 20, 115.6), "pcb_green")
cyl("bay.bus.servo.cap", M, "ตัวเก็บประจุ 1000 µF 10V (แผงไฟ servo SV1–SV4)", (75, YB - 62, 106), 5.0, 16.0, "z", "capacitor")
box("bay.iec", M, "ขั้วไฟ AC IEC C14 (อยู่ผนังซ้ายส่วนล่างที่ยึดตาย)", (20, YB, 12), (48, YB + 12, 42), "pcb_black")

# ------------------------------------------------------------------ module 2: ตู้ AI 2 เลน (ไข่กลิ้งไปทางหลังเครื่อง) — v2
M = "ai"
blk = "acrylic_black"
box_with_hole("ai.wall.front.low", M, "ผนังหน้าตู้ AI (ล่าง)", (180, 0, 5), (183, YB, 118), CABLE_HOLE_V, CABLE_HOLE_Z, blk, "รูสายจากช่องอิเล็กทรอนิกส์")
box("ai.wall.front.top", M, "ผนังหน้าตู้ AI (บน)", (180, 0, 180), (183, YB, 230), blk)
for nm, (y0, y1) in POSTS.items():
    box(f"ai.wall.front.post.{nm}", M, "เสาผนังหน้าตู้ AI", (180, y0, 118), (183, y1, 180), blk)

# สถานีของ คานส่งไข่ (แถวหลัง): ระยะห่างเท่าระยะห่างเลน AI สถานี 1–2 อยู่หลังเลน L และ R พอดี
PITCH = LANE["L"] - LANE["R"]                       # 79
N_ST = 7
ST_Y = {k: LANE["L"] - PITCH * (k - 1) for k in range(1, N_ST + 1)}   # กรอบสร้าง y ; ค่าลดลง = ไปทางขวา
ST_ROLE = {1: "รับไข่จากตู้ AI เลนซ้าย", 2: "รับไข่จากตู้ AI เลนขวา", 3: "ปัดไข่เสีย", 4: "ว่าง", 5: "ชั่ง + ปัดไข่ A", 6: "ว่าง", 7: "ปัดไข่ B"}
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
# ผนังซ้าย 3 ช่วง: บานล่าง (บานพับขอบหน้า) / แถบรับลูกปืนเพลาลูกกลิ้ง + ฉากยึด N20 (ยึดสกรู ถอดได้เมื่อเปลี่ยนลูกกลิ้ง) / บานบน (บานพับขอบหน้า)
# บานทั้งสองเปิดออกไปทางซ้าย 100° แบบประตูตู้ ปิดด้วยแม่เหล็ก + โฟมขอบกันแสง (ตู้ AI ถ่ายภาพด้วยไฟส่อง)
AI_DOOR_Z = 96.0                                      # ขอบบนบานล่าง: ใต้ฉากยึด N20 (z 98)
AI_STRIP_Z = 121.0                                    # ขอบบนแถบรับลูกปืน: เหนือข้อต่อ N20 (z 118) + เผื่อ 3 ; บานบนเห็นไข่บนลูกกลิ้ง (z 118–166) ตรงๆ
AI_DOOR_OPEN = 100.0
box("ai.wall.left", M, "แถบรับลูกปืนผนังซ้ายตู้ AI (ลูกปืน 604ZZ เพลาลูกกลิ้ง 2 เพลา + ฉากยึด N20 ; ยึดสกรู ถอดได้เมื่อดึงเพลาออกทางซ้าย)",
    (183, YB - 3, AI_DOOR_Z), (315, YB, AI_STRIP_Z), blk)
for did, gname, z0, z1, use in (("ai.door.left", "ประตูล่างตู้ AI", 5.0, AI_DOOR_Z, "ตัวยกส่งไข่ ไฟส่องล่าง เศษไข่ใต้ลูกกลิ้ง"),
                                 ("ai.door.upper", "ประตูบนตู้ AI", AI_STRIP_Z, 230.0, "ไข่ค้างบนลูกกลิ้ง ปรับโฟกัสกล้อง เช็ดไฟบน")):
    dp = [box(did, M, f"{gname} (บานพับ 2 ตัวที่ขอบหน้า ปิดแม่เหล็ก + โฟมกันแสง ; {use} ; เจาะร่องนิ้วจับที่ขอบหลัง)", (183, YB - 3, z0), (315, YB, z1), blk)]
    group(did, dp, {"type": "rotate", "pivot": [183.0, YB, (z0 + z1) / 2], "axis": [0, 0, 1],
                    "states": {"CLOSED": 0, "OPEN": AI_DOOR_OPEN}, "default": "CLOSED", "speed": 90.0, "handles": dp,
                    "note": "บานพับที่ขอบหน้า เปิดออกไปทางซ้ายแบบประตูตู้"}, gname)
box("ai.roof", M, "หลังคาตู้ AI 5 มม.", (180, 0, 230), (318, YB, 235), blk, note="เจาะช่องกล้องและช่องสาย 20×5")
box("ai.divider", M, "ผนังกลางเหนือลูกกลิ้ง", (183, Y_DIV[0], 118), (315, Y_DIV[1], 148), blk)
LY_R, LY_L = LANE["R"] - 4, LANE["L"] + 4
box("ai.led.top.1", M, "LED บน", (195, LY_R - 10, 226), (300, LY_R, 229), "led")
box("ai.led.top.2", M, "LED บน", (195, LY_L, 226), (300, LY_L + 10, 229), "led")
box("ai.led.top.3", M, "LED บน", (195, LY_R, 226), (205, LY_L, 229), "led")
box("ai.led.top.4", M, "LED บน", (290, LY_R, 226), (300, LY_L, 229), "led")
box("ai.camera", M, "กล้อง IMX219 130° เลนส์ M12 ดูทั้ง 2 เลน (ปรับโฟกัสผ่านฝาขวาตู้ AI)", (228, Y_MID - 12.5, 217.6), (252, Y_MID + 12.5, 230), "pcb_green")
cyl("ai.camera.lens", M, "เลนส์กล้อง", (240, Y_MID, 216.6), 4.5, 2, "z", "sensor")
ZR = 108.0
K0_S, K0_R = (213.0, 75.5), 12.0                      # แกน servo ตัวยกส่งไข่ (u, z) / รัศมีหมุด
K0_TH = math.degrees(math.asin(11.0 / K0_R))          # ±66.4° → หมุดขึ้นลง 22 มม.
K0_SLOT = (K0_S[1] - 11.0 - 3.0, K0_S[1] - 11.0 + 3.0) # ร่องแผ่นต่อ (ท่า REST) สูง 6 รอบหมุด Ø3
K0_SLOT_U = (K0_S[0] + K0_R * math.cos(math.radians(K0_TH)) - 2.5, K0_S[0] + K0_R + 2.0)
for L, yc in LANE.items():
    ly0, ly1 = LANE_Y[L]
    th = LNAME[L]
    prism(f"ai.{L}.ramp", M, f"ทางลาดเข้าตู้ AI เลน{th}", "xz", [(183, 123.1), (206, 119.0), (206, 116.0), (183, 120.1)], (ly0, ly1), "acrylic_clear")
    r1 = cyl(f"ai.{L}.roller1", M, "ลูกกลิ้ง 1 (ขับด้วย N20)", (216, yc, ZR), 10, ROLLER_L, "y", "silicone")
    r2 = cyl(f"ai.{L}.roller2", M, "ลูกกลิ้ง 2 (หมุนฟรี)", (254, yc, ZR), 10, ROLLER_L, "y", "silicone")
    group(f"roller.{L}", [r1, r2], {"type": "spin", "axis": [0, 1, 0], "rpm": 120, "drive": "N20 ตัวเดียวผ่านเพลา 1 ยาวทะลุทั้งสองเลน — สั่ง roller.L กับ roller.R พร้อมกันเสมอ",
                                    "pivots": {r1: [216, yc, ZR], r2: [254, yc, ZR]},
                                    "states": {"OFF": 0, "ON": 120}, "default": "OFF",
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
    group(f"k0.{L}", k0, {"type": "translate", "axis": [0, 0, 1], "states": {"REST": 0, "KICK": 22}, "default": "REST",
                           "note": "ดันไข่ให้กลิ้งข้ามลูกกลิ้ง 2 ลงทางลาดไปแท่นพักไข่สถานี 1 (เลนซ้าย) / 2 (เลนขวา)"}, f"ตัวยกส่งไข่ เลน{th}")
    box(f"ai.{L}.k0.guide1", M, "รางนำตัวยกส่งไข่", (222, yc - 24, 5), (240, yc - 21, 97), "acrylic_clear")
    box(f"ai.{L}.k0.guide2", M, "รางนำตัวยกส่งไข่", (222, yc + 21, 5), (240, yc + 24, 97), "acrylic_clear")
    servo(f"ai.{L}.k0.servo", M, "เซอร์โวตัวยกส่งไข่ MG90S (แกนชี้ไปทางผนังซ้ายของเลน ขับ scotch yoke)", (K0_S[0], 0, K0_S[1]), (yc - 10.7, yc + 12.0), length_dir=-1, out=+1)
    k0h = [box(f"ai.{L}.k0.horn", M, f"แขน servo ตัวยกส่งไข่ ยาว {K0_R:g} (ท่าอ้างอิงชี้ไปหลังเครื่อง)", (K0_S[0] - 4, yc + 13.5, K0_S[1] - 3), (K0_S[0] + K0_R + 2, yc + 16, K0_S[1] + 3), "servo_horn"),
           cyl(f"ai.{L}.k0.horn.pin", M, "หมุดปลายแขน servo วิ่งในร่องแผ่นต่อตัวยกส่งไข่", (K0_S[0] + K0_R, yc + 17.25, K0_S[1]), 1.5, 3.5, "y", "metal")]
    group(f"k0.{L}.horn", k0h, {"type": "rotate", "pivot": [K0_S[0], yc, K0_S[1]], "axis": [0, 1, 0],
                                "states": {"REST": round(K0_TH, 2), "KICK": round(-K0_TH, 2)}, "default": "REST", "follows": f"k0.{L}",
                                "note": f"servo ตัวยกส่งไข่ หมุน ±{K0_TH:.1f}° หมุดยกแผ่นต่อตัวยกส่งไข่ ขึ้นลง {2 * K0_R * math.sin(math.radians(K0_TH)):.0f} มม. (scotch yoke)"}, f"แขน servo ตัวยกส่งไข่ เลน{th}")
    box(f"ai.{L}.candle.post", M, "เสาไฟส่องล่าง", (236, yc - 2, 5), (240, yc + 2, 92), "acrylic_clear")
    cyl(f"ai.{L}.candle.led", M, "COB LED ส่องล่าง", (238, yc, 94), 10, 4, "z", "led")
    prism(f"ai.{L}.exit.ramp", M, f"ทางลาดลูกกลิ้ง 2 → แท่นพักไข่สถานี {LANE_ST[L]} ลาด {-RAMP_DEG:.1f}°", "xz",
          [RAMP0, RAMP1, (RAMP1[0], RAMP1[1] - 3 / c(RAMP_DEG)), (RAMP0[0], RAMP0[1] - 3 / c(RAMP_DEG))], (yc - SPAN, yc + SPAN), "acrylic_clear",
          note="ลอดช่องเลนของผนังหลังตู้ AI ไปที่แท่นพักไข่ของ คานส่งไข่")
    if L == "R":
        box("ai.R.s1.tx", M, "เซนเซอร์นับไข่เข้า ตัวส่ง", (193, 3, 138), (197, 7, 144), "sensor")
        box("ai.R.s1.rx", M, "เซนเซอร์นับไข่เข้า ตัวรับ", (193, Y_DIV[0] - 4, 138), (197, Y_DIV[0], 144), "sensor")
    else:
        box("ai.L.s1.tx", M, "เซนเซอร์นับไข่เข้า ตัวส่ง", (193, Y_DIV[1], 138), (197, Y_DIV[1] + 4, 144), "sensor")
        box("ai.L.s1.rx", M, "เซนเซอร์นับไข่เข้า ตัวรับ", (193, Y_IN - 2, 138), (197, Y_IN + 2, 144), "sensor")

# ลูกกลิ้ง: เพลา 2 เส้นยาวทะลุทั้งสองเลน (ผู้ใช้ 2026-11-22: N20 ตัวเดียว ; พิมพ์น้อยที่สุด)
# เพลา 1 (ขับ) ต่อ N20 ฝั่งซ้ายผ่านข้อต่อยืดหยุ่น KR459 3→4 มม. ; เพลา 2 หมุนฟรี ; ลูกกลิ้งทั้ง 4 ลูกติดกาวกับเพลาของตัวเอง
# ลูกปืน 604ZZ อัดในรู Ø12 ของผนังขวา / แผ่นกลาง / ผนังซ้าย (เพลาละ 3 ตลับ) — ไม่มีตัวยึดพิมพ์
CPL_L, CPL_R = 25.0, 9.5                              # ข้อต่อ KR459 ยาว 25 Ø19
N20_L = 25.0
cyl("ai.shaft1", M, "เพลาลูกกลิ้ง 1 (ขับ) สแตนเลส Ø4 ยาวทะลุ 2 เลน", (216, (YB + 10) / 2, ZR), 2, YB + 10, "y", "metal",
    note="ปลายซ้ายเข้าข้อต่อ 10 มม.")
cyl("ai.shaft2", M, "เพลาลูกกลิ้ง 2 (หมุนฟรี) สแตนเลส Ø4 ยาวทะลุ 2 เลน", (254, YB / 2, ZR), 2, YB, "y", "metal")
box("ai.shaft.mid", M, "แผ่นกลางส่วนล่าง (ใต้ผนังกลาง) รับลูกปืนกลางของเพลา 1 และ 2", (206, Y_DIV[0], 96), (264, Y_DIV[1], 118), blk,
    note="เจาะรู Ø12 อัด 604ZZ 2 ตลับ")
cyl("ai.coupler", M, "ข้อต่อยืดหยุ่น KR459 3→4 มม.", (216, YB + CPL_L / 2, ZR), CPL_R, CPL_L, "y", "metal")
box("ai.n20", M, "มอเตอร์ N20 12V 200 rpm ตัวเดียว (ขับเพลา 1 ทั้งสองเลน ผ่าน MOSFET + PWM ~60%)",
    (210, YB + CPL_L, ZR - 6), (222, YB + CPL_L + N20_L, ZR + 6), "motor")
box("ai.n20.mount", M, "ฉากยึด N20 (อะคริลิกตัด)", (205, YB, ZR - 10), (227, YB + CPL_L + N20_L, ZR - 6), "acrylic_cut")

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
SRV_BEAM_H = 36.8                                       # ความสูงตัว DS3218 ตามแนวแกน (ไม่รวมแกนเฟือง)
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
# servo เลื่อน: DS3218 ตัวยาวตาม v นอนหลังแท่นยก แกนชี้ไปหน้าเครื่อง ลอดรูแท่นยก = จุดหมุนล่างแขนโยกคาน 1 (ขับตรง)
sf = U_PLAT[1] + 1.0
srv_shift = [box("beam.servo.shift", M, "เซอร์โวเลื่อนคาน DS3218 (ยึดหลังแท่นยก ; แกน = จุดหมุนล่างแขนโยกคาน 1 ขับตรง)", (sf, V_RB[0] - 10, Z_RP - 9.85), (sf + SRV_BEAM_H, V_RB[0] + 30.7, Z_RP + 9.85), "servo"),
             box("beam.servo.shift.tabs", M, "หูยึดสกรู servo เลื่อน (ยึดหลังแท่นยก)", (sf + 9.5, V_RB[0] - 16.65, Z_RP - 9.85), (sf + 12, V_RB[0] + 37.35, Z_RP + 9.85), "servo"),
             cyl("beam.servo.shift.boss", M, "บ่าแกนเฟือง servo เลื่อน (อยู่ในรูแท่นยก)", ((U_PLAT[0] + 2.5 + sf) / 2, V_RB[0], Z_RP), 5.0, sf - U_PLAT[0] - 2.5, "x", "servo_horn")]
# servo ยก: DS3218 ตั้งหน้าแขนยกแท่น A แกนชี้ไปหลังเครื่อง = จุดหมุนฐานของแขนยกแท่น A (ขับตรง) ; ตัว servo เป็นฐานแทนแผ่นฐาน
VFA, ZF = R1(V_LP[0] + L_LINK * math.cos(math.radians(TH_L))), Z_RP + LIFT / 2
lf_face = U_LINK[0] - 7.0
box("beam.servo.lift", M, "เซอร์โวยกคาน DS3218 (ยึดพื้นตู้หน้าแขนยกแท่น A ; แกน = จุดหมุนฐานแขนยกแท่น A ขับตรง)", (lf_face - SRV_BEAM_H, VFA - 9.85, ZF - 10), (lf_face, VFA + 9.85, ZF + 30.7), "servo")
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
PUSHERS = {3: ("f1", "แขนปัดไข่เสีย"), 5: ("k1", "แขนปัดไข่ A"), 7: ("kB", "แขนปัดไข่ B")}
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
TRAY_DEG = 2.6
SLOT_P = EGG_B + 1.0
BUMPER = 5.0
X_FRONT = 3.0                                         # หน้าถาดอยู่แนวเดียวกับผนังหน้าช่องอิเล็กทรอนิกส์ (ไม่ยื่นออกด้านหน้า)
TRAYS = {}
hi = 0.0                                              # ถาดเสียชิดผนังขวาของช่องอิเล็กทรอนิกส์/ตู้ AI (ใช้เป็นผนังซ้าย)
for k, st in (("reject", 3), ("A", 5), ("B", 7)):
    T = {"y_hi": hi, "y_lo": hi - TRAY_IN, "station": st, "mouth_y": ST_Y[st]}
    T["rows"] = [T["y_hi"] - TRAY_IN / 2 - ROW_P / 2, T["y_hi"] - TRAY_IN / 2 + ROW_P / 2]
    T["x_back"], T["z_back"] = HUMP[0] - 2.0, HUMP[1] - 3.0   # แขนดันส่งไข่ข้ามขอบหน้าแท่นพักไข่ ลงปากถาดที่ต่ำกว่า 3 มม.
    TRAYS[k] = T
    hi = T["y_lo"] - TW
for k, T in TRAYS.items():
    assert T["y_lo"] <= T["mouth_y"] - EGG_L / 2 and T["mouth_y"] + EGG_L / 2 <= T["y_hi"], (k, "ไข่ที่ปากถาดต้องอยู่ในความกว้างถาด")
    T["x_front"] = X_FRONT
    T["zf"] = (lambda T: lambda x: T["z_back"] + (x - T["x_back"]) * t(TRAY_DEG))(T)
    fr = X_FRONT + BUMPER + 0.5 + r
    T["slot_x"] = [fr + i * SLOT_P for i in range(int((T["x_back"] - r - 1 - fr) // SLOT_P) + 1)]
for k, T in TRAYS.items():
    foam = f"eva_{k}"
    nm = "ไข่เสีย" if k == "reject" else k
    zf, xb, xf, ylo, yhi = T["zf"], T["x_back"], T["x_front"], T["y_lo"], T["y_hi"]
    xw = min(xb, U_E - r - 3.0)                       # ผนังถาดจบก่อนเขตที่คานพาไข่ผ่าน (ไข่ที่ถูกยกห้อยต่ำกว่าผนังได้)
    prism(f"out.{k}.floor", M, f"พื้นถาด{nm} บุ EVA ลาด {TRAY_DEG:g}° (2 แถว × {len(T['slot_x'])} = {2 * len(T['slot_x'])} ฟอง)", "xz",
          [(xf, zf(xf)), (xb, zf(xb)), (xb, zf(xb) - 5), (xf, zf(xf) - 5)], (ylo, yhi), foam,
          note="ไข่ตกจากแท่นพักไข่ลงปากถาดแล้วกลิ้งมาทางหน้าเครื่อง กระจายเป็น 2 แถวเมื่อต่อคิวกัน (ยังไม่ได้ทดลอง)")
    prism(f"out.{k}.wall.r", M, f"ผนังขวาถาด{nm} (สูงจากพื้น 25)", "xz",
          [(xf - 3, 5), (xw, 5), (xw, zf(xw) + 25), (xf - 3, zf(xf - 3) + 25)], (ylo - TW, ylo), "acrylic_clear")
    box(f"out.{k}.wall.front", M, f"ผนังหน้าถาด{nm}", (xf - 3, ylo, 5), (xf, yhi, zf(xf) + 25), "acrylic_clear")
    box(f"out.{k}.bumper", M, "กันชนโฟมปลายถาด", (xf, ylo, zf(xf) - 5), (xf + BUMPER, yhi, zf(xf) + 25), foam)
    for i, xx in enumerate((xf + 20, xb - 25)):
        box(f"out.{k}.leg.{i + 1}", M, "ขารองพื้นถาด", (xx, (ylo + yhi) / 2 - 40, 5), (xx + 5, (ylo + yhi) / 2 + 40, zf(xx) - 5), "acrylic_clear")

# ------------------------------------------------------------------ module 5: ตู้หลังทรงลิ่ม (สูงด้านหลัง ลาดลงมาทางหน้า) ปิดเฉพาะเขต servo ไม่คลุมรางไข่
M = "cabinet"
U_BACK = U_E + 125.0                                  # ผนังหลัง (servo เลื่อน DS3218 ยาวตามแกน ~37 มม. หลังแท่นยก + เว้นช่องซ่อม ~5 มม.)
U_SERVO = U_WALL                                      # ผนังหน้าเขต servo (หลังแท่นพักไข่/ขอบกั้น)
V_R = TRAYS["B"]["y_lo"] - TW                         # ผนังขวาแนวเดียวกับผนังขวาถาด B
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
# ฉากอะลูมิเนียม L 15×15 หนา 1.5 ที่ปลายผนังหน้าทั้ง 2 ข้าง (ด้านใน) ยึดลงแผ่นฐาน: ผนังข้างพับไปกับฝาครอบแล้ว ผนังหน้า (รับขารับแท่นพักไข่หลัง) จึงต้องมีที่ยึดปลายของตัวเอง
# ผนังหน้าคงหนา 2 มม.: servo แขนปัดไข่อยู่หลังผนัง 0.5 มม. และขอบกั้นสถานี 1–2 อยู่หน้าผนัง จึงหนาขึ้นไม่ได้ทั้ง 2 ทาง
ANGLE = (15.0, 1.5, 140.0)                           # ขา, ความหนา, ขอบบน (ใต้ฝาบน)
u_in = U_SERVO + CAB_T
for key, v_end, sgn in (("L", YB, -1), ("R", V_R + 3.0, +1)):
    side = "ซ้าย" if key == "L" else "ขวา"
    v_leg = sorted((v_end, v_end + sgn * ANGLE[0]))
    v_web = sorted((v_end, v_end + sgn * ANGLE[1]))
    box(f"cab.post.{key}.a", M, f"ฉากยึดปลายผนังหน้า{side} L 15×15: ขาแนบหลังผนังหน้า (ยึดสกรู + ลงแผ่นฐาน)", (u_in, v_leg[0], 5), (u_in + ANGLE[1], v_leg[1], ANGLE[2]), "metal")
    box(f"cab.post.{key}.b", M, f"ฉากยึดปลายผนังหน้า{side} L 15×15: ขาตั้งฉาก (แนวผนังข้าง ด้านใน)", (u_in + ANGLE[1], v_web[0], 5), (u_in + ANGLE[0], v_web[1], ANGLE[2]), "metal")
# เสากลาง (ฉาก L เดียวกัน) กันแผ่นหน้ายาว 589 โยก: วางพ้นระยะกวาดของขาคาน 2 (+10 มม.) ขึ้นถึงกลางแผ่น ไม่ถึงตัว servo แขนปัดไข่
V_MID_POST = min(V_ARM) - PITCH - 10 - 0.5            # ขอบซ้ายเสา (v) = ขอบขวาช่องกวาดขาคานเดิม
MID_POST_TOP = (STRIP_Z0 + SLOT_Z0) / 2 + 6
box("cab.post.M.a", M, "เสากลางแผ่นหน้า L 15×15: ขาแนบหลังแผ่นหน้า (ยึดสกรู + ลงแผ่นฐาน)", (u_in, V_MID_POST - ANGLE[0], 5), (u_in + ANGLE[1], V_MID_POST, MID_POST_TOP), "metal")
box("cab.post.M.b", M, "เสากลางแผ่นหน้า L 15×15: ขาตั้งฉาก", (u_in + ANGLE[1], V_MID_POST - ANGLE[1], 5), (u_in + ANGLE[0], V_MID_POST, MID_POST_TOP), "metal")
# แผงไฟ servo SV5–SV9 (L18: แถว 5V/GND + C 2200 µF ใกล้ servo ; DS3218 กระชากกระแสมาก) บนพื้นตู้หลังฝั่งขวาที่ว่าง หลังแผ่นหน้า พ้นเสากลาง
box("cab.bus.servo", M, "แผงไฟ servo SV5–SV9: แถว 5V/GND (ยึดเสารองบนพื้นตู้หลัง ; ไฟจาก buck สายคู่ใหญ่)", (425, YB - 500, 10), (455, YB - 440, 11.6), "pcb_green")
cyl("cab.bus.servo.cap", M, "ตัวเก็บประจุ 2200 µF 10V (แผงไฟ servo SV5–SV9)", (440, YB - 490, 24.6), 8.0, 26.0, "z", "capacitor")
# แผงล่างใต้แถวสถานี: ตั้งแต่ข้างตู้ AI ถึงผนังขวา สูงไม่เกินใต้แท่นพักไข่ (ไม่บังการดันไข่)
box("cab.wall.skirt", M, "แผงล่างใต้แถวสถานี (ต่ำกว่าแท่นพักไข่ ไม่ขวางทางไข่ลงถาด)", (TRAYS["A"]["x_back"] + 0.1, V_R + 3.0, 5), (PF[0] - 0.3, 0.0, Z_PB - 1.0), "cabinet")
# แท่นพักไข่ทุกสถานีวางบนเสา/ขารับ ยึดด้วยสกรูหัวมือหมุน → ยกออกไปล้างได้โดยไม่ใช้เครื่องมือ
import re as _re
group("st.pads", [p["id"] for p in parts if _re.match(r"st\d\.(pad\.|lip$)", p["id"])],
      {"type": "translate", "axis": [0, 0, 1], "states": {"CLOSED": 0, "REMOVED": 45}, "default": "CLOSED",
       "note": "ยกแท่นพักไข่ทั้ง 7 สถานีออกไปล้าง (ของจริงยกทีละสถานี)"}, "แท่นพักไข่ (ยกออกล้าง)")

# ------------------------------------------------------------------ module 5: display + Pi บนหลังคาตู้ AI (หันหาคนหน้าเครื่อง)
M = "display"
DXF, DYC = 190.0, YB / 2
TILT = 35.0
rot = {"axis": [0, -1, 0], "deg": TILT, "pivot": [DXF, DYC, 253]}
# จอ LAFVIN 7" IPS DSI 800×480 capacitive (สเปก L6) ; ขนาดประมาณจากจอ DSI 7" ทั่วไป (ตัวจอ 192.96×110.76 พื้นที่แสดงผล 154.21×85.92) รอวัดของจริง
D_W, D_H, D_T = 192.96, 110.76, 8.0
VIS_W, VIS_H = 154.21, 85.92
box("disp.body", M, "จอสัมผัส LAFVIN 7\" IPS DSI 800×480 (~193×111×8 ; ไฟเลี้ยงจากขา GPIO ของ Pi)", (DXF, DYC - D_W / 2, 253 - D_T), (DXF + D_H, DYC + D_W / 2, 253), "screen_body", transform={"rotate": rot})
box("disp.face", M, f"จอภาพ {VIS_W:g}×{VIS_H:g} (800×480)", (DXF + (D_H - VIS_H) / 2, DYC - VIS_W / 2, 252.8), (DXF + (D_H + VIS_H) / 2, DYC + VIS_W / 2, 253.2), "screen_face", transform={"rotate": rot})
box("disp.pi5", M, "Raspberry Pi 5 + Active Cooler (ยึดเสาหลังจอ ต่อสาย DSI 160 มม.)", (DXF + D_H / 2 - 28, DYC - 42.5, 253 - D_T - 6 - 26), (DXF + D_H / 2 + 28, DYC + 42.5, 253 - D_T - 6), "pcb_green", transform={"rotate": rot})
_s, _c, _t = math.sin(math.radians(TILT)), math.cos(math.radians(TILT)), math.tan(math.radians(TILT))
_bx0, _bz0 = D_T * _s, 253 - D_T * _c                 # มุมล่างหลังของจอ (หลังหมุน) = ปลายล่างของขอบเอียงฉาก
_bx1 = D_H * _c + D_T * _s                             # ปลายบนของหลังจอ
for nm, (y0, y1) in {"r": (5, 10), "l": (YB - 10, YB - 5)}.items():
    prism(f"disp.bracket.{nm}", M, "ฉากแท่นจอ 35°", "xz",
          [(DXF + _bx0, 235), (DXF + _bx1, 235), (DXF + _bx1, _bz0 + (_bx1 - _bx0) * _t), (DXF + _bx0, _bz0)], (y0, y1), "acrylic_black")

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

beam_ids = set(carry)                                  # คานไม่นับในขอบแผ่นฐาน (เลื่อนออกนอกได้)
_floor_pts = [q for p in parts if p["module"] != "display" and not p["id"].startswith("btn.") and p["id"] not in beam_ids for q in part_points(p)]
bx0, bx1 = min(q[0] for q in _floor_pts) - 5, max(q[0] for q in _floor_pts) + 5
by0, by1 = min(q[1] for q in _floor_pts) - 5, max(q[1] for q in _floor_pts) + 5
box("base.plate", "base", "แผ่นฐาน", (bx0, by0, 0), (bx1, by1, 5), "base")
parts.insert(0, parts.pop())

labels = [
    {"text": "servo ยกแท่น (แกน = จุดหมุนแขนยกแท่น A)", "pos": [lf_face - 18, VFA, ZF + 45]},
    {"text": "servo โยกคาน (แกน = จุดหมุนล่างแขนโยกคาน 1)", "pos": [sf + 18, V_RB[0] + 10, Z_RP + 30]},
    {"text": "ถาดป้อน 2 เลน + ประตูปล่อยไข่ทีละฟอง", "pos": [90, Y_MID, 200]},
    {"text": "ตู้ AI 2 เลน (กล้อง + ลูกกลิ้ง)", "pos": [249, Y_MID, 345]},
    {"text": "คานส่งไข่ (walking beam) 7 สถานี", "pos": [U_E, (ST_Y[1] + ST_Y[N_ST]) / 2, 215]},
    {"text": "สถานี 1–2: รับไข่จากตู้ AI", "pos": [U_E + FLIP_DU, (ST_Y[1] + ST_Y[2]) / 2, 175]},
    {"text": "สถานี 3: ปัดไข่เสีย", "pos": [U_E + FLIP_DU, ST_Y[3], 175]},
    {"text": "สถานี 4: ว่าง", "pos": [U_E + FLIP_DU, ST_Y[4], 160]},
    {"text": "สถานี 5: ชั่ง + ปัดไข่ A", "pos": [U_E + FLIP_DU, Y5, 175]},
    {"text": "สถานี 6: ว่าง", "pos": [U_E + FLIP_DU, ST_Y[6], 160]},
    {"text": "สถานี 7: ปัดไข่ B", "pos": [U_E + FLIP_DU, ST_Y[7], 175]},
    {"text": "ถาด เสีย / A / B", "pos": [150, (TRAYS["reject"]["y_hi"] + TRAYS["B"]["y_lo"]) / 2, 135]},
    {"text": "แผงปุ่ม E-STOP / START", "pos": [-40, Y_MID, 120]},
]

# เลขอุปกรณ์ (ผู้ใช้ 2026-11-23): SV1–SV9 = servo 9 ตัวเรียงตามทางไข่ไหล · E1–E19 = อุปกรณ์ไฟฟ้า/อิเล็กทรอนิกส์ (E18–E19 แผงไฟ servo เพิ่ม 2026-11-24)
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
    dev("SV5", "servo", "ยกคานส่งไข่", "DS3218MG 20 kg", ["beam.servo.lift"], "beam.lift"),
    dev("SV6", "servo", "เลื่อนคานส่งไข่", "DS3218MG 20 kg", ["beam.servo.shift"], "beam.shift"),
    dev("SV7", "servo", "แขนปัดไข่เสีย (สถานี 3)", "MG90S", ["st3.flipper.servo"], "f1"),
    dev("SV8", "servo", "แขนปัดไข่ A (สถานี 5)", "MG90S", ["st5.flipper.servo"], "k1"),
    dev("SV9", "servo", "แขนปัดไข่ B (สถานี 7)", "MG90S", ["st7.flipper.servo"], "kB"),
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
    dev("E16", "electronics", "ปุ่มหยุดฉุกเฉิน", "E-STOP มีไฟ", ["btn.estop.cap"]),
    dev("E17", "electronics", "ปุ่มเริ่ม/พัก", "START/PAUSE มีไฟ", ["btn.start.cap"]),
    dev("E18", "electronics", "แผงไฟ servo SV5–SV9 (ตู้หลัง)", "แถว 5V/GND + C 2200 µF", ["cab.bus.servo", "cab.bus.servo.cap"]),
    dev("E19", "electronics", "แผงไฟ servo SV1–SV4 (ใต้ถาดป้อน)", "แถว 5V/GND + C 1000 µF", ["bay.bus.servo", "bay.bus.servo.cap"]),
]
_part_ids = {p["id"] for p in parts}
_group_ids = {g["id"] for g in groups}
for d in devices:
    assert all(pid in _part_ids for pid in d["parts"]), f"device {d['id']}: ไม่พบชิ้น {d['parts']}"
    assert d.get("drives") is None or d["drives"] in _group_ids, f"device {d['id']}: ไม่พบกลุ่ม {d['drives']}"

out_parts = [frame.map_part(p) for p in parts]
out_groups = [dict(g, motion=frame.map_motion(g["motion"])) for g in groups]
out_labels = [dict(lb, pos=[R1(v) for v in frame.pt(lb["pos"])]) for lb in labels]
ALL_PTS = [q for p in out_parts for q in part_points(p)]
BBOX_MIN = [R1(min(q[i] for q in ALL_PTS)) for i in range(3)]
BBOX_MAX = [R1(max(q[i] for q in ALL_PTS)) for i in range(3)]
X_SPEC = lambda v: R1(frame.OFF - v)

layout = {
    "note": "ค่าในกรอบสร้าง (u = ทิศไข่ไหลผ่าน AI หน้า → หลัง, v = ไปทางซ้าย ; x = OFF − v, y = u) ใช้ภายใน tools/anim.py และ check.py",
    "OFF": frame.OFF, "lanes": LANE, "lane_station": LANE_ST,
    "ramp": [list(RAMP0), [R1(RAMP1[0]), R1(RAMP1[1])]],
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
    "trays": {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in T.items() if kk != "zf"} for k, T in TRAYS.items()},
}
meta = {
    "name": "Egg sorter Lite — 3D spec (AI 2 เลน + คานส่งไข่)",
    "units": "mm", "up_axis": "Z",
    "axes": {"X": "ซ้าย → ขวา มองจากหน้าเครื่อง (0 = ขอบซ้ายของถาดป้อน/ตู้ AI)", "Y": "หน้า → หลัง (0 = ขอบหน้าถาดป้อน)", "Z": "ขึ้น (0 = ผิวโต๊ะ)"},
    "bounding_box": {"min": BBOX_MIN, "max": BBOX_MAX},
    "source_doc": "../specs/lite-single-lane.md",
    "egg": {"diameter": EGG_B, "length": EGG_L, "radii_long_axis_y": [EGG_B / 2, EGG_L / 2, EGG_B / 2], "material": "egg",
            "note": "ไข่ออกแบบ: ไข่ไก่เบอร์ 0 ถึงราว 80 g + เผื่อ ; ในเครื่อง Lite แกนยาวของไข่ขนาน X ตลอดทาง"},
    "rolling_resistance": {**ROLLING_RESISTANCE, "note": "ค่าชั่วคราวตามวัสดุผิว (L8) → แทนด้วยค่าจากการทดลอง slow-mo"},
    "stations": {str(k): {"x": X_SPEC(ST_Y[k]), "role": ST_ROLE[k]} for k in ST_Y},
    "grade": {"threshold_g": 65, "rule": "น้ำหนัก ≥ เกณฑ์ → A (แขนปัดไข่ A ที่สถานี 5) ; น้อยกว่า / ค่าชั่งเชื่อไม่ได้ / ไม่มีผลชั่ง → B (สถานี 7) ; ไข่ร้าว → เสีย (สถานี 3)"},
    "trays": {k: {"rows": 2, "per_row": len(T["slot_x"]), "capacity": 2 * len(T["slot_x"]), "station": T["station"],
                  "x_range": sorted([X_SPEC(T["y_lo"]), X_SPEC(T["y_hi"])]), "y_front": R1(T["x_front"]), "y_mouth": R1(T["x_back"])}
              for k, T in TRAYS.items()},
    "layout_build": layout,
    "version": "lite-2026-11-22-wb",
}
out = {"meta": meta, "materials": materials, "parts": out_parts, "groups": out_groups, "labels": out_labels, "devices": devices}
json.dump(out, open(os.path.join(OUT, "parts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out_parts), "parts,", len(out_groups), "groups ; bbox", BBOX_MIN, BBOX_MAX)
print("stations x", {k: X_SPEC(v) for k, v in ST_Y.items()}, " Z_E", Z_E, " notch seat", round(NOTCH_SEAT, 2), " hump", [R1(v) for v in HUMP], f" side-g {SIDE_G:.2f}")
for k, T in TRAYS.items():
    print(f"  tray {k:6s} x {X_SPEC(T['y_hi']):.0f}..{X_SPEC(T['y_lo']):.0f}  y {T['x_front']:.1f}..{T['x_back']:.1f}  z_back {T['z_back']:.1f}  slots/row {len(T['slot_x'])}")
