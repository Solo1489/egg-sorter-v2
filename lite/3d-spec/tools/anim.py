"""Egg path keyframes for Lite (AI 2 เลน + คานส่งไข่) -> animation.json
ลำดับ 6 แบบ: เลน L/R × เสีย/A/B ; demo_playlist ป้อนไข่คู่ทุก 6 s คานเลื่อนทุก 3 s (L5 แบบ 1)
คำนวณในกรอบสร้างของ gen.py (u = ทิศไข่ไหลผ่าน AI, v = ไปทางซ้าย) แล้วแปลงเป็นพิกัดสเปกตอนเขียนไฟล์ (ดู frame.py)
"""
import os, sys
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json, math, fnmatch
import frame

t = lambda d: math.tan(math.radians(d))
s = lambda d: math.sin(math.radians(d))
c = lambda d: math.cos(math.radians(d))
PARTS = json.load(open(os.path.join(OUT, "parts.json"), encoding="utf-8"))   # รัน gen.py ก่อน anim.py
META = PARTS["meta"]
LAY = META["layout_build"]
EGG_RADII = tuple(META["egg"]["radii_long_axis_y"])
r = EGG_RADII[0]
R = lambda v: [round(a, 2) for a in v]
PART = {p["id"]: frame.map_part(p, inverse=True) for p in PARTS["parts"]}
GROUP = {g["id"]: dict(g, motion=frame.map_motion(g["motion"], inverse=True)) for g in PARTS["groups"]}
GROUP_SPEC = {g["id"]: g for g in PARTS["groups"]}
LANES = LAY["lanes"]
ST = LAY["stations"]
U_E, Z_E = ST["u"], ST["z"]
ST_V = {int(k): v for k, v in ST["v"].items()}
LANE_ST = LAY["lane_station"]
BEAM = LAY["beam"]
ROCK = LAY["rocker"]
HUMP = LAY["hump"]
PUSHERS = {int(k): v for k, v in LAY["pushers"].items()}
Z_GAP = Z_E - 70.0                              # ช่องกลางแท่นพักไข่ (คานคู่ลอดผ่าน) ไม่มีผิวรับไข่
TRAYS = LAY["trays"]
TRAY_DEG = LAY["tray_slope_deg"]
FEED_DEG = LAY["feed"]["slope_deg"]              # ความชันพื้นถาดป้อน (L19) ; หมุนรอบปลายเลนฝั่งตู้ AI (u 180, z 123.4) เหมือน gen.py
Ztray = lambda x: 123.4 + (180 - x) * t(FEED_DEG)
FEED_LIFT = LAY["feed"]["egg_lift"]              # L20: ไข่ออกแบบในร่อง V นั่งสูงกว่าเส้นพื้นอ้างอิง + r เท่านี้ (ร่องลึกตามไข่เล็กสุด)
G_ACC = 9810.0
V_START = 300.0
V_MIN = 60.0
TWEEN = 0.2
PAD = math.radians(ST["pad_deg"])
P_U, P_Z = r * math.sin(PAD), r * math.cos(PAD)
pad_front_z = lambda u: Z_E - P_Z + ((U_E - P_U) - u) * math.tan(PAD)
pad_back_z = lambda u: Z_E - P_Z + (u - (U_E + P_U)) * math.tan(PAD)
PF, PB = ST["pad_front"], ST["pad_back"]
EGG_SPIN_AXIS = [-v for v in GROUP_SPEC["roller.L"]["motion"]["axis"]]

def tween_s(gid, a, b):
    mo = GROUP[gid]["motion"]; sp = mo.get("speed")
    return max(TWEEN, abs(mo["states"][b] - mo["states"][a]) / sp) if sp else TWEEN

def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ เรขาคณิตไข่ (จาก v2)
def roller_valley_z(L):
    r1, r2 = PART[f"ai.{L}.roller1"], PART[f"ai.{L}.roller2"]
    half = (r2["center"][0] - r1["center"][0]) / 2
    return r1["center"][2] + math.sqrt((r + r1["radius"]) ** 2 - half ** 2)

def gate_rest(L, y):
    pins = [p for p in PART.values() if p["id"].startswith(f"esc.{L}.pinP1")]
    hold = GROUP[f"esc.{L}.p1"]["motion"]
    lift = hold["states"][hold["default"]]
    a, b, cz = EGG_RADII
    ux, uz = (c(FEED_DEG), -s(FEED_DEG)), (s(FEED_DEG), c(FEED_DEG))
    centre = lambda x: (x, y, Ztray(x) + (cz + FEED_LIFT) / c(FEED_DEG))
    samples = []
    for p in pins:
        px, py, pz = p["center"]; top = pz + p["length"] / 2 + lift; bottom = pz - p["length"] / 2 + lift
        for i in range(41):
            zz = bottom + (top - bottom) * i / 40
            for k in range(48):
                th = 2 * math.pi * k / 48
                for rr in (0.0, p["radius"] / 2, p["radius"]):
                    samples.append((px + rr * math.cos(th), py + rr * math.sin(th), zz))
    def touches(x):
        cx, cy, cc = centre(x)
        for qx, qy, qz in samples:
            dx, dy, dz = qx - cx, qy - cy, qz - cc
            if ((dx * ux[0] + dz * ux[1]) / a) ** 2 + (dy / b) ** 2 + ((dx * uz[0] + dz * uz[1]) / cz) ** 2 < 1:
                return True
        return False
    lo = min(p["center"][0] for p in pins) - 60
    hi = min(p["center"][0] for p in pins)
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if touches(mid) else (mid, hi)
    return centre(lo)

def circle_cross(c1, r1, c2, r2):
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]; d = math.hypot(dx, dz)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d); h = math.sqrt(max(r1 * r1 - a * a, 0))
    mx, mz = c1[0] + a * dx / d, c1[1] + a * dz / d
    cands = [(mx + h * dz / d, mz - h * dx / d), (mx - h * dz / d, mz + h * dx / d)]
    return max(cands, key=lambda q: q[1])

def arc(center, rad, th0, th1, n):
    return [(center[0] + rad * c(th0 + (th1 - th0) * k / n), center[1] + rad * s(th0 + (th1 - th0) * k / n)) for k in range(1, n + 1)]

RAMP0, RAMP1 = LAY["ramp"]
RAMP_DEG = math.degrees(math.atan2(RAMP1[1] - RAMP0[1], RAMP1[0] - RAMP0[0]))

def over_roller_onto_ramp(L):
    rl = PART[f"ai.{L}.roller2"]; rc = (rl["center"][0], rl["center"][2]); rr = rl["radius"]
    hx, hz = RAMP0
    p = circle_cross(rc, rr + r, (hx, hz), r)
    th_r = math.degrees(math.atan2(p[1] - rc[1], p[0] - rc[0]))
    th_h = math.degrees(math.atan2(p[1] - hz, p[0] - hx))
    th_n = math.degrees(math.atan2(c(RAMP_DEG), -s(RAMP_DEG)))
    pts = arc(rc, rr + r, 90, th_r, 2)
    if th_h > th_n + 1:
        pts += arc((hx, hz), r, th_h, th_n, max(1, round((th_h - th_n) / 15)))
    return pts

def envelope(prof, s0, s1, step=1.0, tol=0.15):
    """เส้นทางกึ่งกลางไข่ (หน้าตัดวงกลม r) บนผิว polyline prof [(s, z)] จาก s0 ถึง s1 (เปลือกบนของวงกลมรอบผิว) แล้วลดจุด"""
    dense = []
    for (a, za), (b, zb) in zip(prof, prof[1:]):
        n = max(1, int(math.hypot(b - a, zb - za) / 0.25))
        dense += [(a + (b - a) * i / n, za + (zb - za) * i / n) for i in range(n + 1)]
    def zc(sv):
        return max(pz + math.sqrt(r * r - (ps - sv) ** 2) for ps, pz in dense if abs(ps - sv) < r)
    pts, sv = [], s0
    while sv < s1:
        pts.append((sv, zc(sv))); sv += step
    pts.append((s1, zc(s1)))
    def dp(a, b):
        (x0, z0), (x1, z1) = pts[a], pts[b]
        L = math.hypot(x1 - x0, z1 - z0) or 1.0
        far, i_far = 0.0, None
        for i in range(a + 1, b):
            d = abs((x1 - x0) * (z0 - pts[i][1]) - (x0 - pts[i][0]) * (z1 - z0)) / L
            if d > far: far, i_far = d, i
        if far <= tol: return [a, b]
        return dp(a, i_far)[:-1] + dp(i_far, b)
    return [pts[i] for i in dp(0, len(pts) - 1)]

TRACK = LAY["track"]
RR = META["rolling_resistance"]
def crr_of(material):
    for pat, v in RR.items():
        if pat != "note" and fnmatch.fnmatch(material, pat): return v
    return RR["*"]

def timed(path, t0, v0=V_START, crr=lambda sv: 0.0, inertia=lambda sv: TRACK["flat"]["inertia_k"]):
    """เวลาที่ไข่ถึงแต่ละจุด [(s, z)]: กลิ้งไม่ไถล d(v²) = 2g/(1 + k)·(dz − Crr·ds) (k = I / m r_eff² ตามแบบผิว ; ต่ำสุด V_MIN)"""
    ts, tt, v2 = [], t0, v0 ** 2
    for p, q in zip(path, path[1:]):
        ds = math.hypot(q[0] - p[0], q[1] - p[1])
        sv = (p[0] + q[0]) / 2
        v2 += 2 * G_ACC / (1 + inertia(sv)) * ((p[1] - q[1]) - crr(sv) * ds)
        tt += ds / max(math.sqrt(max(v2, 0.0)), V_MIN)
        ts.append(round(tt, 3))
    for i in range(len(ts)):
        ts[i] = max(ts[i], round((ts[i - 1] if i else t0) + 0.001, 3))
    return ts

def plan_point(poly, sv):
    acc = 0.0
    for p, q in zip(poly, poly[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if sv <= acc + L or q is poly[-1]:
            f = 0 if L == 0 else min(max((sv - acc) / L, 0), 1)
            return (p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1]))
        acc += L
    return poly[-1]

def cum(poly):
    out = [0.0]
    for p, q in zip(poly, poly[1:]): out.append(out[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return out

def zf_of(key):
    T = TRAYS[key]
    return lambda x: T["z_back"] + (x - T["x_back"]) * t(TRAY_DEG)

# L20 ถาดร่องตัว Y: ไข่เลือกร่องเองที่จุดแยก (ของจริงสุ่ม / ล้นไปอีกร่องเมื่อร่องหนึ่งเต็ม) ; ในแอนิเมชันกำหนดให้ไข่เลนซ้ายไปร่อง 0 เลนขวาไปร่อง 1
BRANCH = {"L": 0, "R": 1}
SIZES = ("n0", "n1", "n2", "n3")
OUTCOMES = ("reject",) + SIZES
nm_tray = lambda key: "ไข่เสีย" if key == "reject" else f"เบอร์ {key[1]}"
row_of = lambda key, L: BRANCH[L] if TRAYS[key]["n_rows"] == 2 else 0
def tray_slot(key, k_row=0, row=0):
    """ช่องที่ k_row (นับจากหน้าถาด) ของร่อง row → ((u, v, z), zf)"""
    T = TRAYS[key]
    zf = zf_of(key)
    x, v = T["slots"][row][k_row]
    return (x, v, zf(x) + r / c(TRAY_DEG)), zf

# ------------------------------------------------------------------ ช่วงที่ 1: ถาดป้อน → AI → แท่นพักไข่สถานี 1 / 2 (คู่ละ 6 s)
# L20: จังหวะประตูปล่อยไข่คิดจากฟิสิกส์ (เลนชัน 2° ในร่อง V ไข่ออกตัวช้ากว่า v2 ที่ชัน 6° มาก)
# หมุดกั้นหน้าลงสุดก่อน (RELEASE + tween) ไข่จึงเริ่มกลิ้งจากหยุดนิ่ง → ปลายร่อง V → ทางลาดตู้ AI 10° ; หมุดกลับ HOLD เมื่อไข่พ้นหมุดแล้ว
T_RELEASE = 0.05
def release_times(gate_u):
    tv = TRACK["feed"]
    t_start = T_RELEASE + TWEEN
    a1 = G_ACC * (s(FEED_DEG) - crr_of(tv["material"]) * tv["normal_factor"]) / (1 + tv["inertia_k"])
    t1 = math.sqrt(2 * ((LAY["feed"]["v_end_u"] - gate_u) / c(FEED_DEG)) / a1)
    v1 = a1 * t1
    a2 = G_ACC * (s(10) - crr_of("acrylic_clear")) / (1 + TRACK["flat"]["inertia_k"])
    d2 = 195 - LAY["feed"]["v_end_u"]
    t2 = (-v1 + math.sqrt(v1 * v1 + 2 * a2 * d2)) / a2
    return round(t_start, 3), round(t_start + t1, 3), round(t_start + t1 + t2, 3), a1
T_GO, T_VEND, T_RAMP, A_FEED = release_times(gate_rest("L", LANES["L"])[0])
# หมุดกลับ HOLD หลังไข่ฟองนี้พ้นหมุด (ฟองถัดไปถูกหมุดกั้นหลังรอไว้) และต้องไม่ขยับระหว่าง load cell อ่านค่า (L3):
# ช่วงอ่าน = รอบคาน + 2.0–2.3 s ; รอบคานเริ่ม BEAM_T0 ทุก 3 s → เทียบเวลาเริ่มคู่ (ทุก 6 s) ได้ 1.0–1.3 และ 4.0–4.3 s
WEIGH_REL = sorted(((5.0 + 2.0 + 3.0 * kk) % 6.0, (5.0 + 2.3 + 3.0 * kk) % 6.0) for kk in (0, 1))
ESC_HOLD_T = round(T_RAMP + 0.05, 2)
for w0, w1 in WEIGH_REL:
    if ESC_HOLD_T < w1 + 0.05 and ESC_HOLD_T + TWEEN > w0 - 0.05:
        ESC_HOLD_T = round(w1 + 0.05, 2)
T_VALLEY = round(T_RAMP + 0.3, 2)                    # ไข่ลงร่องลูกกลิ้ง เริ่มหมุนตรวจ (คิดจากเวลาที่ไข่ถึงทางลาด ไม่ผูกกับหมุด)
T_K0 = 5.85                                    # = จังหวะคานรอบ T0 + 0.85 (T0 = 5.0 คือรอบที่คานพาไข่คู่ก่อนออกจากสถานี 1–2 ครบ)
BEAM_T0 = 5.0
def common_ai(L):
    y = LANES[L]
    gate = gate_rest(L, y)
    ramp = (195, y, 123.1 - 12 * t(10) + r / c(10))
    v_end = LAY["feed"]["v_end_u"]
    valley = (235, y, roller_valley_z(L))
    k = [
        {"t": 0.0, "egg": {"pos": gate, "long_axis": "y"}, "rest": True, "set": {f"esc.{L}": "HOLD"}, "note": "ไข่ฟองแรกพิงหมุดกั้นหน้า รอปล่อย"},
        {"t": 0.05, "set": {f"esc.{L}": "RELEASE"}, "note": "ประตูปล่อยไข่ ทั้ง 2 เลนปล่อยไข่พร้อมกัน"},
        {"t": T_GO, "egg": {"pos": gate}, "note": "หมุดกั้นหน้าลงสุด ไข่เริ่มกลิ้ง"},
        {"t": T_VEND, "egg": {"pos": (v_end, y, Ztray(v_end) + (r + FEED_LIFT) / c(FEED_DEG))},
         "path": True, "note": "ปลายร่อง V → ทางลาดเรียบหน้าตู้ AI (ไข่ลงขั้นเล็กน้อย ไม่ต้องปีน)"},
        {"t": T_RAMP, "egg": {"pos": ramp}, "event": f"เซนเซอร์นับไข่เข้า เลน {L} นับ +1"},
        {"t": T_VALLEY, "egg": {"pos": valley, "spin_rpm": 56, "spin_axis": EGG_SPIN_AXIS}, "rest": True,
         "set": {f"roller.{L}": "ON", "light.top": "ON"}, "note": "ไข่คู่ลงร่องลูกกลิ้ง หมุนไข่ ถ่ายด้วยไฟบน"},
        {"t": ESC_HOLD_T, "set": {f"esc.{L}": "HOLD"}, "note": "ประตูปล่อยไข่กลับ HOLD (หลังช่วงอ่าน load cell ; L3)"},
        {"t": 2.95, "set": {"light.top": "OFF", "light.candle": "ON"}, "note": "ถ่ายโหมดส่องล่าง (candling)"},
        {"t": 5.35, "set": {f"roller.{L}": "OFF", "light.candle": "OFF"}, "egg": {"spin_rpm": 0}, "note": "YOLO ตัดสินผลทั้ง 2 ฟอง"},
    ]
    rl = PART[f"ai.{L}.roller2"]
    top2 = (rl["center"][0], rl["center"][2] + rl["radius"] + r)
    k += [{"t": T_K0, "set": {f"k0.{L}": "KICK"}, "egg": {"pos": (241, y, valley[2] + 7.9)}, "note": "สถานี 1–2 ว่างแล้ว ตัวยกส่งไข่ทั้งคู่ดันไข่ลงแท่นพัก"},
          {"t": round(T_K0 + 0.15, 2), "egg": {"pos": (top2[0], y, top2[1])}}]
    tt = round(T_K0 + 0.15, 2)
    arcs = over_roller_onto_ramp(L)
    for q in arcs:
        tt = round(tt + 0.05, 2)
        k.append({"t": tt, "egg": {"pos": (q[0], y, q[1])}, "path": True})
    k[-len(arcs)]["set"] = {f"k0.{L}": "REST"}          # ตัวยกส่งไข่ กลับเมื่อขึ้นสุดแล้ว (tween 0.2 s)
    lip = ST["lip_u"]
    surface = [tuple(RAMP0), tuple(RAMP1), (PF[0], pad_front_z(PF[0])), (PF[1], pad_front_z(PF[1])), (PF[1], Z_GAP),
               (PB[0], Z_GAP), (PB[0], pad_back_z(PB[0])), (PB[1], pad_back_z(PB[1])), (lip, pad_back_z(PB[1])), (lip, Z_E + 4)]
    path = envelope(surface, arcs[-1][0], U_E)
    ts = timed(path, tt)
    v_st = ST_V[LANE_ST[L]]
    for (x, z), t1 in zip(path[1:], ts):
        k.append({"t": t1, "egg": {"pos": (x, y, z)}, "path": True})
    k[-1]["egg"]["pos"] = (U_E, v_st, Z_E)
    k[-1].update({"rest": True, "event": f"ไข่ถึงแท่นพักสถานี {LANE_ST[L]}"})
    return k

# ------------------------------------------------------------------ คานส่งไข่: 1 รอบ = UP → FWD → DOWN → BACK
T_UP, T_FWD, T_DOWN, T_BACK = 0.0, 0.25, 0.6, 0.85
def beam_step(k, S, v_from):
    """ไข่ที่สถานี v_from ถูกคานยกไปสถานีถัดไป ; คืน v ใหม่"""
    lift, seat_gap = BEAM["lift"], BEAM["lift"] - BEAM["egg_lifted"]
    up = BEAM["egg_lifted"]
    T_sh = tween_s("beam.shift", "BACK", "FWD")
    pitch = ST["pitch"]
    k.append({"t": round(S + T_UP, 3), "set": {"beam.lift": "UP"}, "egg": {"pos": (U_E, v_from, Z_E)}, "path": True,
              "note": "คานยก → เลื่อนไปทางขวา 1 สถานี → วาง → ถอย"})
    for f in (0.64, 0.8, 1.0):
        k.append({"t": round(S + T_UP + TWEEN * f, 3), "egg": {"pos": (U_E, v_from, Z_E + max(0.0, lift * smooth(f) - seat_gap))}, "path": True})
    k.append({"t": round(S + T_FWD, 3), "set": {"beam.shift": "FWD"}, "egg": {"pos": (U_E, v_from, Z_E + up)}, "path": True})
    # แขนโยก: มุม a จาก −PHI → +PHI ; คานไม่เอียงแต่เดินเป็นโค้ง (สูงขึ้น SAG กลางทาง)
    L, phi = ROCK["length"], math.radians(ROCK["phi"])
    for i in range(1, 13):
        f = i / 12
        ang = -phi + 2 * phi * smooth(f)
        dv = -L * (math.sin(ang) + math.sin(phi))
        dz = L * (math.cos(ang) - math.cos(phi))
        k.append({"t": round(S + T_FWD + T_sh * f, 3), "egg": {"pos": (U_E, round(v_from + dv, 3), round(Z_E + up + dz, 3))}, "path": True})
    v_to = v_from - pitch
    k.append({"t": round(S + T_DOWN, 3), "set": {"beam.lift": "DOWN"}, "egg": {"pos": (U_E, v_to, Z_E + up)}, "path": True})
    for f in (0.2, 0.36):
        k.append({"t": round(S + T_DOWN + TWEEN * f, 3), "egg": {"pos": (U_E, v_to, Z_E + max(0.0, lift * (1 - smooth(f)) - seat_gap))}, "path": True})
    k[-1]["egg"]["pos"] = (U_E, v_to, Z_E)
    k.append({"t": round(S + T_BACK, 3), "set": {"beam.shift": "BACK"}, "egg": {"pos": (U_E, v_to, Z_E)}, "rest": True})
    return v_to

def station_of(v):
    return min(ST_V, key=lambda kk: abs(ST_V[kk] - v))

# ------------------------------------------------------------------ ทางออก
def roll_to_tray(k, key, v_st, s_start, t0, v0, prof_head, crr_head, row=0):
    """ไข่กลิ้งจากแท่นพักไข่ไปทางหน้าเครื่องลงถาด key ตามกึ่งกลางร่อง row (ร่องต้น → จุดแยก → ร่องแยก) ; prof_head = ผิวช่วงแท่นพักไข่ [(s, z)] (s = U_E − u)"""
    T = TRAYS[key]
    slot, zf = tray_slot(key, 0, row)
    poly = [(U_E, v_st)] + [tuple(p) for p in T["paths"][row] if p[0] > slot[0] + 1e-6] + [slot[:2]]
    S = cum(poly)
    prof = prof_head + [(S[i], zf(poly[i][0])) for i in range(1, len(poly))]
    path = envelope(prof, s_start, S[-1])
    # L20: envelope ลดจุดตามความสูงไข่อย่างเดียว ในถาดความสูงเป็นเส้นตรงจึงเหลือไม่กี่จุด → ไข่ตัดโค้งร่องตัว Y เป็นเส้นตรง
    # เติมจุดที่ทุกจุดของเส้นกลางร่อง (ทุก 5 มม.) โดยประมาณความสูงเชิงเส้นจาก envelope
    def z_on(sv):
        for (a, za), (b, zb) in zip(path, path[1:]):
            if a <= sv <= b: return za + (zb - za) * ((sv - a) / (b - a) if b > a else 0)
        return path[-1][1]
    extra = [(sv, z_on(sv)) for sv in S[1:-1] if path[0][0] < sv < path[-1][0]]
    path = sorted({round(sv, 4): (sv, z) for sv, z in path + extra}.values())
    tr = TRACK["trays"]                                # L20: ในถาดไข่วิ่งบนรางแท่งคู่
    crr = lambda sv: crr_head if sv < S[1] else crr_of(tr["material"]) * tr["normal_factor"]
    inertia = lambda sv: TRACK["flat"]["inertia_k"] if sv < S[1] else tr["inertia_k"]
    ts = timed(path, t0, v0, crr, inertia)
    for (sv, z), t1 in zip(path[1:], ts):
        u, v = plan_point(poly, sv)
        k.append({"t": t1, "egg": {"pos": (u, v, z)}, "path": True})
    k[-1].update({"rest": True, "note": f"ถึงถาด{nm_tray(key)}"})
    return k

def cradle_prof():
    """ผิวแท่นพักไข่ตามแนวหน้า (s = U_E − u): แท่นพักไข่หลัง → ช่องกลาง (ไม่มีผิว) → สันแท่นพักไข่หน้า"""
    return [(U_E - PB[1], pad_back_z(PB[1])), (U_E - PB[0], pad_back_z(PB[0])), (U_E - PB[0], Z_GAP),
            (U_E - PF[1], Z_GAP), (U_E - PF[1], pad_front_z(PF[1])), (U_E - PF[0], pad_front_z(PF[0]))]

FLIP = LAY["flipper"]
V_PUSH = 200.0                                   # ความเร็วไข่ตอนแขนปัดไข่ส่งพ้นสันแท่นพักไข่ (ปลายแขนปัดไข่ ~0.19 m/s)
def flip_tip(theta):
    """ปลายแขนปัดไข่ในระนาบ (s, z) เทียบกึ่งกลางไข่ที่พัก ; s = ไปทางหน้าเครื่อง"""
    return (-FLIP["du"] + FLIP["length"] * c(theta), FLIP["dz"] + FLIP["length"] * s(theta))

def exit_push(k, key, S_kick, v_st, row=0):
    """แขนปัดไข่ (เสีย / A / B) หมุนขึ้นดันส่วนล่างด้านหลังของไข่ ไข่พลิกรอบสันแท่นพักไข่หน้าแล้วกลิ้งลงถาด"""
    gid = PUSHERS[station_of(v_st)]
    t_k = round(S_kick, 3)
    name = f"แขนปัด{nm_tray(key)}"
    k.append({"t": t_k, "set": {gid: "KICK"}, "egg": {"pos": (U_E, v_st, Z_E)},
              "note": f"{name} ดันส่วนล่างด้านหลังของไข่ → ถาด{nm_tray(key)}"})
    sh, zh = U_E - HUMP[0], HUMP[1] - Z_E
    d = math.hypot(sh, zh)
    phi = math.degrees(math.atan2(-zh, -sh))           # ไข่พลิกรอบสัน: กึ่งกลาง = H + d (cos φ, sin φ)
    rho = FLIP["thick"] / 2
    t_l = None
    for i in range(1, 21):
        f = i / 20
        th = FLIP["rest"] + (FLIP["kick"] - FLIP["rest"]) * smooth(f)
        T = flip_tip(th)
        while phi > 90 and math.dist(T, (sh + d * c(phi), zh + d * s(phi))) < r + rho:
            phi -= 0.1
        cs, cz = sh + d * c(max(phi, 90)), zh + d * s(max(phi, 90))
        tt = round(t_k + TWEEN * f, 3)
        k.append({"t": tt, "egg": {"pos": (U_E - cs, v_st, Z_E + cz)}, "path": True})
        if phi <= 90:
            t_l = tt; break
    assert t_l is not None, "แขนปัดไข่ดันไข่ไม่ถึงสันแท่นพักไข่"
    k[-1].update({"launch": V_PUSH, "note": "ไข่พ้นสันแท่นพักไข่หน้า"})
    k[-1].pop("path", None)
    n0 = len(k)
    k = roll_to_tray(k, key, v_st, sh, t_l, V_PUSH, cradle_prof(), 0.02, row)
    i_rest = next(i for i in range(n0, len(k)) if k[i]["t"] >= t_k + TWEEN + 0.01)   # แขนปัดไข่กลับเมื่อหมุนถึงท่าแล้ว
    k[i_rest].setdefault("set", {})[gid] = "REST"
    return k

# น้ำหนักไข่สำหรับแสดงผล (ผู้ใช้ 2026-12-19: เว็บโชว์ตัวเลขที่ตาชั่งให้กรรมการเห็น) ไม่ใช่ค่าวัดจริง
# sequence เดี่ยวใช้ค่าแทนของเกรด ; ไข่แต่ละฟองใน demo_playlist มี weight_g ของตัวเอง (ตรงเกรดเสมอ ; check.py ข้อ 8 ตรวจ)
MIN_G = META["grade"]["min_g"]
SEQ_WEIGHT_G = {"n0": 72.4, "n1": 67.5, "n2": 62.8, "n3": 57.4}
PLAYLIST_WEIGHTS_G = {"n0": [72.4, 71.3, 74.0, 70.8], "n1": [67.5, 66.1, 69.0, 68.4, 65.8],
                      "n2": [62.8, 61.2, 63.5, 64.2, 60.7], "n3": [57.4, 58.7, 56.9, 54.6]}

def weigh(k, S, grade):
    w0, w1 = round(S + 2.0, 3), round(S + 2.3, 3)
    k.append({"t": w0, "weigh": [w0, w1], "weight_g": SEQ_WEIGHT_G[grade],
              "event": f"load cell อ่านค่า (servo ทุกตัวนิ่ง) → {SEQ_WEIGHT_G[grade]:g} g → {nm_tray(grade)}"})
    return k

def sequence(L, outcome):
    k = common_ai(L)
    v = ST_V[LANE_ST[L]]
    exit_st = TRAYS[outcome]["station"]
    S = BEAM_T0 + 3.0
    while True:
        v = beam_step(k, S, v)
        if station_of(v) == 5 and outcome in SIZES:
            k = weigh(k, S, outcome)
        if station_of(v) == exit_st:
            break
        S += 3.0
    # แขนปัดไข่ F1 / KB ดันเมื่อคานลงและหยุดสนิท (S + 1.2) ; แขนปัดไข่ K1 ดันหลังอ่านค่า load cell
    k = exit_push(k, outcome, S + (2.35 if outcome == "n0" else 1.2), v, row_of(outcome, L))
    k.sort(key=lambda kf: kf["t"])
    return k

SEQ_BUILD = {(L, o): sequence(L, o) for L in ("L", "R") for o in OUTCOMES}

LONG_AXIS = {"y": "x", "x": "y"}
def to_spec(kfs):
    out = []
    for kf in kfs:
        q = {"t": kf["t"]}
        if "egg" in kf:
            e = dict(kf["egg"])
            if "pos" in e: e["pos"] = R(frame.pt(e["pos"]))
            if "long_axis" in e: e["long_axis"] = LONG_AXIS[e["long_axis"]]
            q["egg"] = e
        q.update({k_: v_ for k_, v_ in kf.items() if k_ not in ("t", "egg")})
        out.append(q)
    return out

seqs = [{"id": f"{L}_{o}", "lane": L, "outcome": o, "keyframes": to_spec(SEQ_BUILD[(L, o)])} for L in ("L", "R") for o in OUTCOMES]
GROUPS = {g["id"]: g for g in PARTS["groups"]}
ACTUATORS = {gid: list(GROUPS[gid]["motion"]["states"])
             for gid in sorted({k for sq in seqs for kf in sq["keyframes"] for k in kf.get("set", {}) if k in GROUPS})}
def led_parts(pattern):
    return [p["id"] for p in PARTS["parts"] if fnmatch.fnmatch(p["id"], pattern) and p["material"] == "led"]
LIGHTS = {"light.top": {"parts": led_parts("ai.led.top.*"), "states": ["OFF", "ON"], "default": "OFF"},
          "light.candle": {"parts": led_parts("ai.*.candle.led"), "states": ["OFF", "ON"], "default": "OFF"}}

# ------------------------------------------------------------------ demo_playlist: ไข่คู่ทุก 6 s (L5 แบบ 1 ~1,200 ฟอง/ชม.)
PAIR_CYCLE = 6.0
# ผู้ใช้ 2026-11-27: จำลองป้อนเต็ม 1 รอบ = 20 ฟอง (เลนละ FEED_N = 10) เริ่มจากเลนป้อนเต็ม ; เกรดกระจายราว A 9 / B 8 / เสีย 3
# ไข่เลนซ้ายไปร่อง 0 เลนขวาไปร่อง 1 ของถาด (BRANCH) → จำนวนต่อร่องต้องไม่เกินช่องในถาด (assert ด้านล่าง)
PAIRS = [("n1", "reject"), ("n2", "n0"), ("n3", "n2"), ("n1", "n1"), ("n2", "n3"),
         ("reject", "n2"), ("n0", "n1"), ("n3", "n0"), ("n1", "reject"), ("n2", "n3")]   # (เลนซ้าย, เลนขวา)
# ถาดแถวเดียว: ไข่เลนขวาอยู่สถานี 2 ถึงทางออกก่อนไข่เลนซ้ายของคู่เดียวกัน → จองช่องก่อน
KR, _used = {}, {}
for _m, _pair in enumerate(PAIRS):
    for _L, _o in (("R", _pair[1]), ("L", _pair[0])):
        _key = (_o, row_of(_o, _L)); KR[(_m, _L)] = _used.get(_key, 0); _used[_key] = KR[(_m, _L)] + 1
QUEUE_SLOTS = LAY["feed"]["n"]                       # แสดงคิวเต็มเลน (เลนละ FEED_N ฟอง)
QUEUE_MOVE_T = round(math.sqrt(2 * EGG_RADII[0] * 2 / A_FEED), 2)   # ไข่ในคิวเลื่อนขึ้น 1 ช่อง (ออกตัวจากหยุดนิ่งในร่อง V)
def queue_slot(L, kq):
    gx, gy, _ = SEQ_BUILD[(L, "n0")][0]["egg"]["pos"]
    x = gx - kq * EGG_RADII[0] * 2 * c(FEED_DEG)
    return R(frame.pt((x, gy, Ztray(x) + (EGG_RADII[2] + FEED_LIFT) / c(FEED_DEG))))
used = {}
PLAYLIST = []
lane_starts = {"L": [], "R": []}
for m, pair in enumerate(PAIRS):
    start = round(m * PAIR_CYCLE, 2)
    for L, outcome in zip(("L", "R"), pair):
        row = row_of(outcome, L)                         # L20: ร่องของเลนนี้ (ดู BRANCH) ; ถาดขนาดมีร่องเดียว
        kr = KR[(m, L)]
        assert kr < len(TRAYS[outcome]["slots"][row]), (outcome, row, "ไข่เกินช่องในร่องของถาด")
        slot, _ = tray_slot(outcome, kr, row)
        before = lane_starts[L]
        i = len(before)
        if i < QUEUE_SLOTS:
            appear, slot_k, pending = 0.0, i, before
        else:
            appear = round(before[i - QUEUE_SLOTS] + ESC_HOLD_T + QUEUE_MOVE_T, 2)
            slot_k, pending = QUEUE_SLOTS - 1, before[i - QUEUE_SLOTS + 1:]
        queue = [{"t": appear, "pos": queue_slot(L, slot_k)}]
        for st in pending:
            queue += [{"t": round(st + ESC_HOLD_T, 2), "pos": queue_slot(L, slot_k)},
                      {"t": round(st + ESC_HOLD_T + QUEUE_MOVE_T, 2), "pos": queue_slot(L, slot_k - 1)}]
            slot_k -= 1
        entry = {"seq": f"{L}_{outcome}", "start": start, "end_pos": R(frame.pt(slot)), "queue": queue}
        if outcome in PLAYLIST_WEIGHTS_G:                # ไข่เสียถูกปัดที่สถานี 3 ก่อนถึงตาชั่ง → ไม่มีน้ำหนัก
            weights = PLAYLIST_WEIGHTS_G[outcome]
            n_graded = sum(1 for p in PLAYLIST if p["seq"].endswith(f"_{outcome}"))
            entry["weight_g"] = weights[n_graded % len(weights)]
        PLAYLIST.append(entry)
        lane_starts[L].append(start)

anim = {
    "meta": {"units": {"length": "mm", "time": "s"}, "egg_radii_long_axis_y": list(EGG_RADII),
             "long_axis": "x = แกนยาวของไข่ขนาน X (เครื่อง Lite ใช้ท่านี้ตลอด: กลิ้งไป ±Y, ถูกคานพาไปตาม X) ; y = แกนยาวขนาน Y",
             "interpolation": "egg.pos เชิงเส้นระหว่าง keyframe ; actuator tween แบบ smoothstep 0.2 s หรือ |Δ| / motion.speed ; กลุ่มที่มี motion.parent ขยับซ้อนบนกลุ่มแม่",
             "rolling": f"มุมกลิ้งของไข่ = ระยะทางตั้งฉากกับแกนยาว / {r:g} rad รอบแกนยาว",
             "pair_cycle_s": PAIR_CYCLE, "beam_cycle_s": 3.0,
             "weigh": "keyframe ที่มี weigh = [t0, t1] คือช่วงที่ load cell อ่านค่า (ห้าม servo ขยับ, L3) ; weight_g = น้ำหนักที่ชั่งได้ (ค่าแสดงผล ; demo_playlist[].weight_g ใช้แทนเมื่อเล่น playlist)",
             "launch": "keyframe ที่มี launch = ความเร็วเริ่ม (มม./s) ของช่วงที่ไข่กลิ้งลงถาด ใช้ใน check.py ข้อ L8",
             "shared": "ไข่หลายฟองใน playlist สั่งคานและไฟด้วยคำสั่งเดียวกันในเวลาเดียวกัน ให้นับเป็นคำสั่งเดียว"},
    "actuators": ACTUATORS,
    "lights": LIGHTS,
    "sequences": seqs,
    "demo_playlist": PLAYLIST,
    "rules": [
        "ประตูปล่อยไข่ ทั้ง 2 เลนปล่อยไข่พร้อมกันทุก 6 s ; ตัวยกส่งไข่ดันไข่คู่ลงสถานี 1–2 ได้เมื่อคานพาไข่คู่ก่อนหน้าออกไปครบ 2 รอบแล้ว",
        "คานส่งไข่ เลื่อน 1 สถานีทุก 3 s: ยก → แขนโยกพาไปขวา (โค้ง) → วาง → โยกกลับ",
        "ไข่ร้าว: แขนปัดไข่เสียที่สถานี 3 ดันไข่ลงถาดเสีย (ไม่ผ่านตาชั่ง)",
        "สถานี 5: อ่าน load cell เมื่อคานลงและถอยแล้ว และ servo ทุกตัวนิ่ง (L3) ; > 70 g → แขนปัดไข่เบอร์ 0",
        "สถานี 6: > 65 g → ถาดเบอร์ 1 ; สถานี 7: > 60 g → ถาดเบอร์ 2 ; สถานี 8: ที่เหลือ / ค่าชั่งเชื่อไม่ได้ → ถาดเบอร์ 3",
        "ESP32 เก็บสถานะไข่รายสถานีเป็น shift register เลื่อนตามคาน",
    ],
}
json.dump(anim, open(os.path.join(OUT, "animation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for sq in seqs:
    kf = sq["keyframes"]
    print(f"{sq['id']:9s} end t = {kf[-1]['t']:6.2f}  final pos {kf[-1]['egg']['pos']}  keyframes {len(kf)}")
print("playlist", [(p["seq"], p["start"], p["end_pos"][:2]) for p in PLAYLIST])
