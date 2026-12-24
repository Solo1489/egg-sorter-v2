"""Verify Lite (AI 2 เลน + คานส่งไข่) parts.json + animation.json:
overlaps, motion sweeps (รวมกลุ่มซ้อน parent), egg poses/paths, joints, L8 speed, L3/L5 timing, ไข่ไม่ชนกัน, ไข่ไปถูกถาด."""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

import json, math, itertools, fnmatch
import numpy as np

P = json.load(open(os.path.join(OUT, "parts.json"), encoding="utf-8"))
A = json.load(open(os.path.join(OUT, "animation.json"), encoding="utf-8"))
parts = {p["id"]: p for p in P["parts"]}
groups = {g["id"]: g for g in P["groups"]}
part_group = {pid: g["id"] for g in P["groups"] for pid in g["parts"]}
EGG = P["meta"]["egg"]["radii_long_axis_y"]
LAY = P["meta"]["layout_build"]
OFF = LAY["OFF"]
U0 = LAY["U0"]                                       # พิกัดสเปก y = u − U0 (L19: ถาดป้อนยืดไปทางหน้า)
RR = P["meta"]["rolling_resistance"]
TRK = LAY["track"]                                   # L20: แบบผิวที่ไข่กลิ้ง (ร่อง V / รางแท่งคู่ / พื้นเรียบ)
G_MM = 9810.0
TWEEN = 0.2
AX = {"x": 0, "y": 1, "z": 2}
PLANE = {"xz": (0, 2, 1), "yz": (1, 2, 0), "xy": (0, 1, 2)}
summary = []
def verdict(name, ok, detail=""):
    summary.append((name, ok, detail))
    return "OK" if ok else "FAIL"

def rotm(axis, deg):
    a = np.array(axis, float); a /= np.linalg.norm(a)
    th = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K

def part_rot(p):
    tr = p.get("transform", {}).get("rotate")
    if not tr: return None
    return rotm(tr["axis"], tr["deg"]), np.array(tr["pivot"], float)

def pip(u, v, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > v) != (y2 > v):
            xi = x1 + (v - y1) * (x2 - x1) / (y2 - y1)
            if u < xi: inside = not inside
    return inside

def edge_dist(u, v, poly):
    d = 1e9
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        tt = 0 if L2 == 0 else max(0, min(1, ((u - x1) * dx + (v - y1) * dy) / L2))
        d = min(d, math.hypot(u - (x1 + tt * dx), v - (y1 + tt * dy)))
    return d

def inside(p, pt, tol):
    pt = np.array(pt, float)
    rr = part_rot(p)
    if rr is not None:
        Rm, pv = rr
        pt = Rm.T @ (pt - pv) + pv
    sh = p["shape"]
    if sh == "box":
        mn, mx = np.array(p["min"]), np.array(p["max"])
        return bool(np.all(pt > mn + tol) and np.all(pt < mx - tol))
    if sh == "cylinder":
        a = AX[p["axis"]]; cc = np.array(p["center"])
        if abs(pt[a] - cc[a]) > p["length"] / 2 - tol: return False
        return np.linalg.norm(np.delete(pt - cc, a)) < p["radius"] - tol
    if sh == "prism":
        iu, iv, iw = PLANE[p["plane"]]
        e0, e1 = p["extrude"]
        if not (e0 + tol < pt[iw] < e1 - tol): return False
        poly = p["points"]
        return pip(pt[iu], pt[iv], poly) and edge_dist(pt[iu], pt[iv], poly) > tol
    raise ValueError(sh)

def samples(p, n=5):
    sh = p["shape"]; pts = []
    if sh == "box":
        mn, mx = np.array(p["min"]), np.array(p["max"])
        for f in itertools.product(np.linspace(0, 1, n), repeat=3):
            pts.append(mn + (mx - mn) * np.array(f))
    elif sh == "cylinder":
        a = AX[p["axis"]]; cc = np.array(p["center"]); o = [i for i in range(3) if i != a]
        for w in np.linspace(-p["length"] / 2, p["length"] / 2, n):
            for rf in (0, 0.5, 1.0):
                for k in range(8):
                    q = cc.copy(); q[a] += w
                    q[o[0]] += rf * p["radius"] * math.cos(k * math.pi / 4)
                    q[o[1]] += rf * p["radius"] * math.sin(k * math.pi / 4)
                    pts.append(q)
    elif sh == "prism":
        iu, iv, iw = PLANE[p["plane"]]; poly = p["points"]; e0, e1 = p["extrude"]
        uv = []
        for i in range(len(poly)):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
            for f in np.linspace(0, 1, 6)[:-1]:
                uv.append((x1 + f * (x2 - x1), y1 + f * (y2 - y1)))
        cu = sum(a for a, _ in poly) / len(poly); cv = sum(b for _, b in poly) / len(poly)
        uv += [(cu, cv)] + [((a + cu) / 2, (b + cv) / 2) for a, b in uv]
        for w in np.linspace(e0, e1, n):
            for a, b in uv:
                q = np.zeros(3); q[iu], q[iv], q[iw] = a, b, w; pts.append(q)
    rr = part_rot(p)
    if rr is not None:
        Rm, pv = rr
        pts = [Rm @ (q - pv) + pv for q in pts]
    return np.array(pts)

SAMP = {pid: samples(p) for pid, p in parts.items()}
BB = {pid: (SAMP[pid].min(0), SAMP[pid].max(0)) for pid in parts}

def overlap_bb(a, b, tol=0.5):
    return np.all(a[0] < b[1] - tol) and np.all(b[0] < a[1] - tol)

# คู่ที่ตั้งใจให้สอด/ซ้อนกัน
WHITE = [("esc.*.pin*", "tray.floor*"), ("ai.shaft?", "ai.*.roller*"), ("ai.shaft?", "ai.drawer.front"), ("ai.shaft?", "ai.drawer.end"),
         ("ai.shaft?", "ai.shaft.mid"), ("ai.shaft1", "ai.coupler"), ("ai.coupler", "ai.n20*"), ("ai.n20", "ai.n20.mount"),
         ("disp.*", "disp.*"), ("ai.camera.lens", "ai.camera"), ("btn.*", "btn.*"), ("bay.psu", "bay.psu.case"),
         ("ai.*.candle.led", "ai.*.candle.post"), ("esc.*.pin*", "esc.*.rocker*"),
         ("ai.drawer.stop.*", "ai.rail.b.latch"),   # ยกลิ้นชักออก (REMOVED): พลิกสลักขึ้นก่อน ขอเกี่ยวจึงผ่านได้
         ("st*.pad.*", "st*.post.*"), ("st5.*", "st5.*"), ("st*.lip", "st*.pad.back"), ("sc.lc*", "sc.lc*"), ("sc.lc.spacer", "st5.carrier"),
         ("out.*.bumper", "out.*.floor"), ("out.*.slot.*", "out.*.slot.*"),
         ("out.beam.*", "out.post.*"),   # ปลายท่อเหล็กกล่องสวมในรูสี่เหลี่ยมของเสาพิมพ์ (2026-12-19)
         # คานคู่ + กลไกแขนโยก: คู่ที่ยึดติด/ร้อยจุดหมุนเดียวกัน (คู่อื่นในกลไกยังตรวจชนตามปกติ)
         ("beam.[fb].*", "beam.[fb].*"), ("beam.[fb].*", "beam.tie*"), ("beam.arm.*", "beam.tie*"), ("beam.tie*", "beam.tie*"), ("beam.spacer.*", "beam.tie*"), ("beam.spacer.*", "beam.[fb].*"), ("beam.arm.*", "beam.spacer.*"), ("beam.arm.*", "beam.arm.*"),
         ("beam.arm.*", "beam.frame*"), ("beam.frame*", "beam.frame*"), ("beam.rocker.*", "beam.frame*"), ("beam.rocker.*", "beam.platform*"),
         ("beam.link.?", "beam.platform*"), ("beam.link.?", "beam.link.?.base"), ("beam.servo.shift*", "beam.platform*"),
         # ฮาร์ดแวร์จุดหมุน: แตะ/ร้อยผ่านเฉพาะ 2 แผ่นของจุดหมุนนั้น (หัวสกรูชนชิ้นอื่นยังตรวจตามปกติ)
         ("beam.hw.*", "beam.hw.*"), ("beam.hw.top*", "beam.frame*"), ("beam.hw.top*", "beam.rocker.*"), ("beam.hw.bot*", "beam.rocker.*"),
         ("beam.hw.bot*", "beam.platform*"), ("beam.hw.lp*", "beam.platform*"), ("beam.hw.lp*", "beam.link.?"), ("beam.hw.lf*", "beam.link.?"),
         ("beam.hw.lf*", "beam.link.?.base"),
         # servo: ตัว + หูยึด + บ่าแกน ; แขน servo แตะชิ้นที่ขับและบ่าแกน
         ("*.servo*", "*.servo*"), ("beam.platform*", "beam.platform*"), ("beam.horn.*", "beam.servo.*"), ("beam.horn.shift", "beam.rocker.1"),
         ("beam.horn.lift", "beam.link.a"), ("beam.servo.shift*", "beam.platform*"), ("esc.*.horn", "esc.*.rocker*"), ("esc.*.horn", "esc.*.servo*"),
         ("ai.*.k0.horn*", "ai.*.k0.servo*"), ("ai.*.k0.horn*", "ai.*.k0.yoke*"), ("ai.*.k0.yoke*", "ai.*.k0.bar"), ("ai.*.k0.yoke*", "ai.*.k0.yoke*"),
         ("st*.flipper.hub", "st*.flipper.servo*"),
         ("cab.bus.servo*", "cab.bus.servo*"), ("bay.bus.servo*", "bay.bus.servo*")]

def white(a, b):
    for x, y in WHITE:
        if (fnmatch.fnmatch(a, x) and fnmatch.fnmatch(b, y)) or (fnmatch.fnmatch(b, x) and fnmatch.fnmatch(a, y)):
            return True
    return False

def collide(ptsA, idsB, tol, skip=lambda b: False):
    hits = {}
    for b in idsB:
        if skip(b): continue
        lo, hi = BB[b]
        m = np.all((ptsA > lo - 1) & (ptsA < hi + 1), axis=1)
        if not m.any(): continue
        cnt = sum(1 for q in ptsA[m] if inside(parts[b], q, tol))
        if cnt: hits[b] = cnt
    return hits

# ---------------- motion helpers (กลุ่มซ้อน: ท่าของลูก = ขยับของตัวเอง แล้วขยับตามแม่)
def chain(gid):
    out = []
    while gid:
        out.append(gid); gid = groups[gid]["motion"].get("parent")
    return out

def apply(pts, motion, v, inverse=False):
    v = -v if inverse else v
    if motion["type"] == "rotate":
        Rm = rotm(motion["axis"], v); pv = np.array(motion["pivot"], float)
        return (Rm @ (pts - pv).T).T + pv
    if motion["type"] == "translate":
        return pts + np.array(motion["axis"], float) * v
    return pts

def to_world(pts, gid, vals):
    for g in chain(gid): pts = apply(pts, groups[g]["motion"], vals[g])
    return pts

def to_ref(pts, gid, vals):
    for g in reversed(chain(gid)): pts = apply(pts, groups[g]["motion"], vals[g], inverse=True)
    return pts

# กลุ่ม spin ที่ซ้อนบนกลุ่มแม่ (ลูกกลิ้งในลิ้นชัก AI) ขยับตามแม่ → นับเป็นกลุ่มที่ขยับ (ท่าของ spin เองไม่เปลี่ยนรูปทรง)
MOVING = [gid for gid, g in groups.items() if g["motion"]["type"] != "spin" or g["motion"].get("parent")]

def follow_value(gid, lead_val):
    """ค่าของกลุ่มที่ follows จากค่าของกลุ่มหลัก (เทียบสถานะชื่อเดียวกันแบบเส้นตรง)"""
    mo = groups[gid]["motion"]; lmo = groups[mo["follows"]]["motion"]
    names = list(lmo["states"]); a, b = names[0], names[-1]
    la, lb = lmo["states"][a], lmo["states"][b]
    f = 0.0 if lb == la else (lead_val - la) / (lb - la)
    return mo["states"][a] + f * (mo["states"][b] - mo["states"][a])

def couple(vals):
    """ตั้งค่ากลุ่มที่ follows ให้ตรงกับกลุ่มหลัก (กลไกต่อกันจริง เช่น แขนโยกคาน 2 อัน / คานหมุนสวนแขนโยกคาน)"""
    for gid in MOVING:
        if groups[gid]["motion"].get("follows"):
            vals[gid] = follow_value(gid, vals[groups[gid]["motion"]["follows"]])
    return vals
DEFAULTS = {gid: groups[gid]["motion"]["states"][groups[gid]["motion"]["default"]] for gid in MOVING}

# ---------------- 1. static overlaps
static_ids = [pid for pid in parts if pid not in part_group]
# ลิ้นชัก AI ปิดอยู่ (IN = ท่าอ้างอิง) → ชิ้นในลิ้นชักตรวจชนกันเองและกับตัวตู้เหมือนชิ้นอยู่กับที่ (ทางเลื่อนตรวจในข้อ 2)
DRAWER_G = LAY["ai_drawer"]["group"]
item1_ids = static_ids + list(groups[DRAWER_G]["parts"])
print("== 1. static overlaps (รวมชิ้นในลิ้นชัก AI ตอนปิด) ==")
bad = 0
for a, b in itertools.combinations(item1_ids, 2):
    if white(a, b) or not overlap_bb(BB[a], BB[b]): continue
    n1 = sum(1 for q in SAMP[a] if inside(parts[b], q, 0.5))
    n2 = sum(1 for q in SAMP[b] if inside(parts[a], q, 0.5))
    if n1 + n2:
        bad += 1; print(f"  {a}  x  {b}  ({n1}+{n2})")
# 1 (ต่อ) กล่องกับกล่องเทียบกรอบจริง: การสุ่มจุด 5 ช่องต่อแกนข้ามชิ้นบางที่ทะลุกันได้ (เช่น หูยึด servo ทะลุผนังหน้า 2 มม.)
static_boxes = [pid for pid in item1_ids if parts[pid]["shape"] == "box" and not parts[pid].get("transform")]
for a, b in itertools.combinations(static_boxes, 2):
    if white(a, b): continue
    pa, pb = parts[a], parts[b]
    ov = [min(pa["max"][i], pb["max"][i]) - max(pa["min"][i], pb["min"][i]) for i in range(3)]
    if min(ov) > 0.3:
        bad += 1; print(f"  {a}  x  {b}  (กล่องซ้อน {ov[0]:.1f} × {ov[1]:.1f} × {ov[2]:.1f} มม.)")
print("  total", bad, verdict("1 static overlaps", bad == 0, f"{bad} คู่"))

# ---------------- 2. moving groups through their states (กลุ่มลูกกวาดทุกค่าของแม่ด้วย = คานเดินครบสี่เหลี่ยม)
print("== 2. moving groups (all states, swept 10 steps) ==")
bad2 = 0
spin_parts = [pid for g in groups.values() if g["motion"]["type"] == "spin" and not g["motion"].get("parent") for pid in g["parts"]]
for gid in MOVING:
    g = groups[gid]; mo = g["motion"]
    if not g["parts"]: continue
    lead = mo.get("follows")
    # ตัวแปรอิสระ = กลุ่มหลัก (ถ้า follows) หรือกลุ่มนี้เอง + กลุ่มแม่ทุกชั้นที่ไม่ใช่กลุ่มที่ตามกัน ; กลุ่มที่ follows คำนวณจากกลุ่มหลัก
    free = [lead or gid] + [a for a in chain(gid)[1:] if a != lead and not groups[a]["motion"].get("follows")]
    free = list(dict.fromkeys(free))
    ranges = []
    for fg in free:
        sv = list(groups[fg]["motion"]["states"].values())
        ranges.append(np.linspace(min(sv + [0]) if fg == gid else min(sv), max(sv + [0]) if fg == gid else max(sv), 11 if fg == (lead or gid) else 6))
    others = [g2 for g2 in MOVING if g2 not in chain(gid) and groups[g2]["parts"]
              and groups[g2]["motion"].get("follows") != gid and mo.get("follows") != g2
              and not (lead and groups[g2]["motion"].get("follows") == lead)]
    issues = {}
    for combo in itertools.product(*ranges):
        vals = dict(DEFAULTS)
        # motion.requires: กลุ่มนี้ขยับได้เมื่อกลุ่มอื่นอยู่ท่าที่กำหนด (เช่น ชุดบน AI ถอดได้หลังยกชุดล่างออก)
        for rg, rs in mo.get("requires", {}).items(): vals[rg] = groups[rg]["motion"]["states"][rs]
        for fg, v in zip(free, combo): vals[fg] = float(v)
        couple(vals)
        v = vals[gid]
        for pid in g["parts"]:
            pts = to_world(SAMP[pid], gid, vals)
            for b in collide(pts, static_ids + spin_parts, 0.5, skip=lambda b: white(pid, b)):
                issues.setdefault(b, set()).add(round(float(v), 1))
            # ตรวจกลับด้าน: จุดของชิ้นที่อยู่กับที่ตกในชิ้นที่ขยับไหม (จับกรณีชิ้นยาวทะลุแผ่นบาง ที่จุดสุ่มของชิ้นยาวข้ามแผ่นไป)
            lo, hi = pts.min(0), pts.max(0)
            for b in static_ids + spin_parts:
                if white(pid, b) or not overlap_bb(BB[b], (lo, hi)): continue
                if any(inside(parts[pid], q, 0.5) for q in to_ref(SAMP[b], gid, vals)):
                    issues.setdefault(b, set()).add(round(float(v), 1))
            # กลุ่มแม่ (เช่น ลิ้นชัก AI ของ K0): ชิ้นของแม่ขยับไปด้วยกัน ตรวจในกรอบของแม่
            for a in chain(gid)[1:]:
                back = to_ref(pts, a, vals)
                for oid in groups[a]["parts"]:
                    if not white(pid, oid) and any(inside(parts[oid], q, 0.5) for q in back):
                        issues.setdefault(oid, set()).add(round(float(v), 1))
            for g2 in others:
                back = to_ref(pts, g2, vals)
                for oid in groups[g2]["parts"]:
                    if not white(pid, oid) and any(inside(parts[oid], q, 0.5) for q in back):
                        issues.setdefault(oid, set()).add(round(float(v), 1))
    bad2 += bool(issues)
    print(f"  {gid:10s} {'OK' if not issues else issues}")
verdict("2 moving groups sweep", bad2 == 0, f"{bad2} กลุ่มชน")

# ---------------- egg helpers
def egg_pts(pos, long_axis):
    rx, ry, rz = (EGG[0], EGG[1], EGG[2]) if long_axis == "y" else (EGG[1], EGG[0], EGG[2])
    pts = []
    for th in np.linspace(0, math.pi, 9):
        for ph in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            pts.append([pos[0] + rx * math.sin(th) * math.cos(ph), pos[1] + ry * math.sin(th) * math.sin(ph), pos[2] + rz * math.cos(th)])
    return np.array(pts)

PUSHERS = tuple(f"st{k}.flipper{x}" for k in (3, 5, 6, 7, 8) for x in ("", ".hub"))   # แขนปัดไข่แตะไข่โดยตั้งใจ
def egg_hits(pos, la, vals, tol=1.0):
    pts = egg_pts(pos, la)
    hits = collide(pts, static_ids + spin_parts, tol)
    for gid in MOVING:
        if not groups[gid]["parts"]: continue
        back = to_ref(pts, gid, vals)
        for pid in groups[gid]["parts"]:
            n = sum(1 for q in back if inside(parts[pid], q, tol))
            if n: hits[pid] = n
    return hits

def smooth(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def tween_d(mo, a, b):
    sp = mo.get("speed")
    return max(TWEEN, abs(b - a) / sp) if sp else TWEEN

def timeline(entries):
    """ค่าของทุกกลุ่มตามเวลา จาก [(start, sequence)] ; คำสั่งซ้ำ (เวลา/สถานะเดียวกัน) นับครั้งเดียว ; กลุ่ม follows ใช้เหตุการณ์ของกลุ่มหลัก"""
    raw = {gid: [] for gid in MOVING}
    for st, sq in entries:
        for kf in sq["keyframes"]:
            for k, v in kf.get("set", {}).items():
                if k not in groups or groups[k]["motion"]["type"] == "spin": continue
                for gid in [k] + [g2 for g2 in MOVING if groups[g2]["motion"].get("follows") == k]:
                    raw[gid].append((round(st + kf["t"], 6), v))
    ev = {}
    for gid, lst in raw.items():
        lst = sorted(set(lst))
        mo = groups[gid]["motion"]; cur = mo["default"]; out = []
        for tt, v in lst:
            a, b = mo["states"][cur], mo["states"][v]
            out.append((tt, a, b, tween_d(mo, a, b), v)); cur = v
        ev[gid] = out
    def values(tt):
        vals = {}
        for gid in MOVING:
            mo = groups[gid]["motion"]; val = mo["states"][mo["default"]]
            for ts, a, b, d, _ in ev[gid]:
                if tt >= ts - 1e-9: val = a + (b - a) * smooth((tt - ts) / d)
            vals[gid] = val
        return vals
    return values, ev

def walk(sq):
    la, prev, prev_t = "x", None, 0.0
    for kf in sq["keyframes"]:
        e = kf.get("egg", {})
        prev_la = la
        la = e.get("long_axis", la)
        yield kf, prev_la, la, prev, prev_t
        if "pos" in e: prev, prev_t = e["pos"], kf["t"]

# ---------------- 3. egg rest poses
print("== 3. egg rest poses ==")
bad3 = 0
for sq in A["sequences"]:
    vals_at, _ = timeline([(0.0, sq)])
    for kf, _, la, prev, _ in walk(sq):
        if not kf.get("rest") or "pos" not in kf.get("egg", {}): continue
        hits = egg_hits(kf["egg"]["pos"], la, vals_at(kf["t"] + 1.5))
        if not hits: continue
        bad3 += 1
        print(f"  {sq['id']:9s} t={kf['t']:6.3f}: {hits}")
print(f"  {verdict('3 egg rest poses', bad3 == 0, f'{bad3} ท่า')}")

# ---------------- 4. egg along path segments (path: true) ทุก ~2 มม. (ค่ากลไกตามเวลา รวม tween)
print("== 4. egg along path segments (tol 1.0) ==")
bad4 = 0
for sq in A["sequences"]:
    vals_at, _ = timeline([(0.0, sq)])
    bad = []; n_pts = 0
    for kf, pla, la, prev, prev_t in walk(sq):
        if not kf.get("path") or prev is None: continue
        p0, p1 = np.array(prev, float), np.array(kf["egg"]["pos"], float)
        steps = max(2, int(np.linalg.norm(p1 - p0) / 2) + 1)
        for f in np.linspace(0, 1, steps)[1:]:
            q = p0 + (p1 - p0) * f
            n_pts += 1
            h = egg_hits(q, la, vals_at(prev_t + (kf["t"] - prev_t) * f))
            for pid in PUSHERS: h.pop(pid, None)
            if h: bad.append((kf["t"], [round(float(v), 1) for v in q], h))
    bad4 += bool(bad)
    print(f"  {sq['id']:9s} {n_pts:4d} pts: {'OK' if not bad else bad[:4]}")
verdict("4 egg along paths", bad4 == 0, f"{bad4} ลำดับ")

# ---------------- 4b. ไข่บนแถวสถานีต้องห่างตู้ AI / ตู้หลังอย่างน้อย 3 มม. (ทั้งตอนพักและตลอดทางที่คานพาไป ; ไม่มีค่ายอมทับ)
print("== 4b. egg clearance to AI box / rear cabinet along the station row (≥ 3 mm) ==")
RK0 = LAY["rocker"]; ST0 = LAY["stations"]; BM0 = LAY["beam"]
near_ids = [pid for pid in static_ids if (pid.startswith("ai.") and not fnmatch.fnmatch(pid, "ai.*.exit.ramp*")) or pid.startswith("cab.")]
near_ids += [pid for g in groups.values() if g["id"] in ("cab.hood", DRAWER_G) for pid in g["parts"]]
near_ids = [pid for pid in near_ids if not fnmatch.fnmatch(pid, "ai.*.exit.ramp*")]   # ทางลาดออก 2 ท่อน (ท่อนในอยู่ในลิ้นชัก) ไม่นับเป็นผนังตู้
def box_sd(p, q):
    """ระยะมีเครื่องหมายจากจุดถึงกล่อง (ลบ = อยู่ข้างใน) ; ชิ้นที่ไม่ใช่กล่องใช้กรอบสี่เหลี่ยมของตัวอย่างจุด"""
    mn, mx = (np.array(p["min"], float), np.array(p["max"], float)) if p["shape"] == "box" else BB[p["id"]]
    d = np.maximum(np.maximum(mn - q, q - mx), 0)
    out = np.linalg.norm(d, axis=1)
    ins = np.all((q > mn) & (q < mx), axis=1)
    out[ins] = -np.min(np.minimum(q[ins] - mn, mx - q[ins]), axis=1)
    return out
th, ph = np.meshgrid(np.linspace(0, math.pi, 37), np.linspace(0, 2 * math.pi, 72, endpoint=False))
unit = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1).reshape(-1, 3)
egg_surf = unit * np.array([EGG[1], EGG[0], EGG[2]])        # แกนยาวขนาน X (พิกัดสเปก)
Lr, phr = RK0["length"], math.radians(RK0["phi"])
worst4b = (1e9, None, None)
for k, v_st in {int(k): v for k, v in ST0["v"].items()}.items():
    poses = [("พัก", 0.0, 0.0)]
    if k < 7:
        for f in np.linspace(0, 1, 25):
            a = -phr + 2 * phr * f
            poses.append((f"พาไป {f:.2f}", -Lr * (math.sin(a) + math.sin(phr)), BM0["egg_lifted"] + Lr * (math.cos(a) - math.cos(phr))))
    for nm, dv, dz in poses:
        q = egg_surf + np.array([OFF - (v_st + dv), ST0["u"] - U0, ST0["z"] + dz])
        for pid in near_ids:
            lo, hi = BB[pid]
            if np.any(q.max(0) < lo - 5) or np.any(q.min(0) > hi + 5): continue
            g = float(box_sd(parts[pid], q).min())
            if g < worst4b[0]: worst4b = (g, pid, f"สถานี {k} {nm}")
ok4b = worst4b[0] >= 3.0
print(f"  ระยะใกล้สุด {worst4b[0]:.1f} มม. ที่ {worst4b[1]} ({worst4b[2]}) {'OK' if ok4b else 'FAIL'}")
verdict("4b egg clearance to AI box / rear cabinet ≥ 3 mm", ok4b, f"{worst4b[0]:.1f} มม.")

# ---------------- 5. รูปทรงสำคัญของ คานส่งไข่ และช่องต่อ
print("== 5. คานส่งไข่ geometry / joints ==")
ok5 = True
ST = LAY["stations"]; BEAM = LAY["beam"]
st_v = {int(k): v for k, v in ST["v"].items()}
lanes = LAY["lanes"]
ok = abs(ST["pitch"] - (lanes["L"] - lanes["R"])) < 1e-6 and abs(st_v[1] - lanes["L"]) < 1e-6 and abs(st_v[2] - lanes["R"]) < 1e-6
ok5 &= ok
print(f"  สถานี 1–2 อยู่หลังเลน AI ซ้าย/ขวาพอดี ระยะห่างสถานี {ST['pitch']:g} = ระยะห่างเลน: {'OK' if ok else 'FAIL'}")
nv = BEAM["notch_v"]
ok = all(abs(nv[i] - st_v[i + 1]) < 1e-6 and abs(nv[i] - ST["pitch"] - st_v[i + 2]) < 1e-6 for i in range(len(nv)))
ok5 &= ok
print(f"  ร่อง V ตรงสถานี 1–6 ตอนถอย และตรงสถานี 2–7 ตอนเลื่อน: {'OK' if ok else 'FAIL'}")
seat_down = BEAM["z_notch_down"] + BEAM["notch_seat"]
clear_down = ST["z"] - seat_down
ok = clear_down >= 3
ok5 &= ok
print(f"  คานลง: ก้นร่องต่ำกว่าที่ต้องรับไข่ {clear_down:.1f} มม. (ไข่วางบนแท่นพักไข่โดยไม่แตะคาน) {'OK' if ok else 'FAIL'}")
print(f"  คานยก: ไข่ลอยจากแท่นพักไข่ {BEAM['egg_lifted']:g} มม. ระหว่างเลื่อน (ข้อ 4 ตรวจตลอดทางแล้ว)")
trays = LAY["trays"]
hu, hz = LAY["hump"]
for key, T in trays.items():
    drop, gap = hz - T["z_back"], hu - T["x_back"]
    ok = 0 < drop <= 5.0 and 0 < gap <= 2.0
    ok5 &= ok
    print(f"  สันแท่นพักไข่หน้าสถานี {T['station']} → ปากถาด {key}: ห่าง {gap:.1f} มม. ต่ำกว่า {drop:.1f} มม. {'OK (≤ 5)' if ok else 'FAIL'}")
# ไข่ทรงตัวบนคานคู่: ไข่กลิ้งหน้า–หลังหลุดเมื่อแรงด้านข้างเกิน (ระยะขอบในของแผ่นคานจากกึ่งกลาง) / (ความสูงกึ่งกลางเหนือจุดรับ)
# กลไกแขนโยก: ระยะเลื่อนจริง = ระยะห่างสถานี · คานไม่เอียงทุกท่า · ตอนโยกกลับ (คานลง) คานพ้นไข่บนแท่นพักทุกสถานี ≥ 3 มม.
RK = LAY["rocker"]
gsh, gca = groups["beam.shift"]["motion"], groups["beam.carry"]["motion"]
def beam_pt(lift_v, sh_v, pt):
    vals = dict(DEFAULTS); vals["beam.lift"] = lift_v; vals["beam.shift"] = sh_v; couple(vals)
    return to_world(np.array([pt], float), "beam.carry", vals)[0]
ref = SAMP["beam.tie"].mean(0)
p_back = beam_pt(0.0, gsh["states"]["BACK"], ref); p_fwd = beam_pt(0.0, gsh["states"]["FWD"], ref)
travel = p_fwd[0] - p_back[0]                      # พิกัดสเปก: ไข่ไหลไป +X
ok = abs(travel - ST["pitch"]) < 0.05 and abs(p_back[2] - p_fwd[2]) < 0.05 and abs(p_back[1] - p_fwd[1]) < 0.05
ok5 &= ok
print(f"  แขนโยก ±{RK['phi']:.1f}° ยาว {RK['length']:g}: คานเลื่อน {travel:.2f} มม. (= ระยะห่างสถานี {ST['pitch']:g}) ปลายทางระดับเดียวกัน: {'OK' if ok else 'FAIL'}")
tilt = 0.0
for sh in np.linspace(gsh["states"]["BACK"], gsh["states"]["FWD"], 9):
    vals = dict(DEFAULTS); vals["beam.shift"] = float(sh); couple(vals)
    tilt = max(tilt, abs(vals["beam.shift"] + vals["beam.carry"]))
ok = tilt < 1e-6
ok5 &= ok
print(f"  คานไม่เอียงระหว่างโยก (มุมแขนโยกคาน + มุมคาน = {tilt:.1e}°): {'OK' if ok else 'FAIL'}")
egg_r = np.array([EGG[1], EGG[0], EGG[2]])          # ไข่ในแถวหลัง: แกนยาวขนาน X (พิกัดสเปก)
beam_ids = [pid for pid in groups["beam.carry"]["parts"] if pid.startswith("beam.") and not pid.startswith(("beam.arm", "beam.frame", "beam.hw"))]
beam_pts = np.vstack([SAMP[pid] for pid in beam_ids])
min_gap = 1e9
for sh in np.linspace(gsh["states"]["FWD"], gsh["states"]["BACK"], 41):
    vals = dict(DEFAULTS); vals["beam.lift"] = 0.0; vals["beam.shift"] = float(sh); couple(vals)
    w = to_world(beam_pts, "beam.carry", vals)
    for v_st in st_v.values():
        d = (w - np.array([OFF - v_st, LAY["stations"]["u"] - U0, ST["z"]])) / egg_r
        rr = np.sqrt((d ** 2).sum(1))
        # ระยะห่างจากผิวไข่โดยประมาณ (มม.) ตามแนวแกนสั้น
        min_gap = min(min_gap, float((rr.min() - 1) * EGG[0]))
ok = min_gap >= 3.0
ok5 &= ok
print(f"  โยกกลับขณะคานลง: คานห่างผิวไข่บนแท่นพักอย่างน้อย ~{min_gap:.1f} มม. (≥ 3, กลางทางคานสูงขึ้น {RK['sag']:.1f}): {'OK' if ok else 'FAIL'}")
side_g = BEAM["side_g"]
ok = side_g >= 0.3
ok5 &= ok
single = 3.0 / math.sqrt(EGG[0] ** 2 - 9.0)
print(f"  ไข่บนคานคู่ (แผ่นห่างกึ่งกลาง ±{BEAM['plate_in']:g}–{BEAM['plate_out']:g} มม.) ทนแรงด้านข้างได้ {side_g:.2f} g "
      f"(คานแผ่นเดียวหนา 6 ได้แค่ {single:.2f} g) {'OK (≥ 0.3 g)' if ok else 'FAIL'}")
# แขนปัดไข่: แรงจากปลายแขนปัดไข่ผ่านกึ่งกลางไข่ ระยะแขนรอบสันแท่นพักไข่หน้าต้องพอ (ไม่กดไข่ลง) ตลอดช่วงที่ไข่พลิกถึงจุดสูงสุด
FL = LAY["flipper"]
sh, zh = ST["u"] - hu, hz - ST["z"]
dd = math.hypot(sh, zh); phi0 = math.degrees(math.atan2(-zh, -sh))
rho = FL["thick"] / 2
tip = lambda th: (-FL["du"] + FL["length"] * math.cos(math.radians(th)), FL["dz"] + FL["length"] * math.sin(math.radians(th)))
th, worst_fw, worst_arm, reached = FL["rest"], 0.0, 1e9, False
for i in range(201):
    phi = phi0 - (phi0 - 90) * i / 200
    C = (sh + dd * math.cos(math.radians(phi)), zh + dd * math.sin(math.radians(phi)))
    while th <= FL["kick"] and math.dist(tip(th), C) > EGG[0] + rho: th += 0.05
    if th > FL["kick"]: break
    T = tip(th); dx, dz = C[0] - T[0], C[1] - T[1]; L = math.hypot(dx, dz)
    arm = abs((sh - T[0]) * dz - (zh - T[1]) * dx) / L
    worst_arm = min(worst_arm, arm); worst_fw = max(worst_fw, abs(C[0] - sh) / arm)
    reached = i == 200
ok = reached and worst_arm >= 15 and worst_fw <= 1.0
ok5 &= ok
print(f"  แขนปัดไข่: ไข่ถึงจุดสูงสุดเหนือสันก่อนแขนปัดไข่ถึงท่า KICK {'ได้' if reached else 'ไม่ได้'} · ระยะแขนต่ำสุด {worst_arm:.1f} มม. (≥ 15) · "
      f"แรงสูงสุด {worst_fw:.2f} เท่าน้ำหนักไข่ (≤ 1.0) {'OK' if ok else 'FAIL'}")
pz = ST["z"] - EGG[0] * math.cos(math.radians(ST["pad_deg"]))
print(f"  ไข่บนแท่นพัก V {ST['pad_deg']:g}° (จุดรับห่างกึ่งกลาง ±{EGG[0] * math.sin(math.radians(ST['pad_deg'])):.1f}) ทนแรงด้านข้างได้ "
      f"{math.tan(math.radians(ST['pad_deg'])):.2f} g")
verdict("5 คานส่งไข่ geometry / joints", ok5)

# ---------------- 6. L8 ความเร็วไข่ที่ปลายถาด
def crr_of(material):
    for pat, v in RR.items():
        if pat != "note" and fnmatch.fnmatch(material, pat): return v
    return RR["*"]

def surface_material(q, vals):
    probe = np.array([q[0], q[1], q[2] - EGG[0] - 1.5])
    for pid in static_ids:
        lo, hi = BB[pid]
        if np.all(probe > lo - 1) and np.all(probe < hi + 1) and inside(parts[pid], probe, 0.0):
            return parts[pid]["material"]
    for gid in MOVING:
        if not groups[gid]["parts"]: continue
        bk = to_ref(probe[None, :], gid, vals)[0]
        for pid in groups[gid]["parts"]:
            if inside(parts[pid], bk, 0.0): return parts[pid]["material"]
    return None

V_LIMIT = 400.0
print(f"== 6. L8 egg speed at tray end (≤ {V_LIMIT / 1000:g} m/s ; provisional rolling resistance {', '.join(f'{k} {v}' for k, v in RR.items() if k != 'note')}) ==")
ok6 = True
for sq in A["sequences"]:
    vals_at, _ = timeline([(0.0, sq)])
    seg, v0 = [], None
    for kf, _, la, prev, _ in walk(sq):
        if "launch" in kf: v0, seg = kf["launch"], []
        if v0 is not None and "pos" in kf.get("egg", {}): seg.append((np.array(kf["egg"]["pos"], float), kf["t"]))
    # L20: ในถาด (Y ≤ ปากถาด) ไข่วิ่งบนขอบร่อง 2 ข้าง → แรงต้านของวัสดุราง × normal_factor และ d(v²) = 2g/(1+k)(dz − Crr·ds) ด้วย k ของราง
    y_mouth = P["meta"]["trays"][sq["outcome"]]["y_mouth"]
    z_top = seg[0][0][2]; mats = {}; stopped = False; v2l = v0 ** 2; v2n = v0 ** 2
    for (p, tp), (q, tq) in zip(seg, seg[1:]):
        ds = float(np.linalg.norm(q - p))
        if (p[1] + q[1]) / 2 <= y_mouth:
            mat, nf, kk = f"{TRK['trays']['type']}/{TRK['trays']['material']}", TRK["trays"]["normal_factor"], TRK["trays"]["inertia_k"]
            crr = crr_of(TRK["trays"]["material"]) * nf
        else:
            mat = surface_material((p + q) / 2, vals_at(tq)) or "?"
            kk, crr = TRK["flat"]["inertia_k"], crr_of(mat)
        mats[mat] = mats.get(mat, 0) + ds
        v2l += 2 * G_MM / (1 + kk) * ((p[2] - q[2]) - crr * ds)
        v2n += 2 * G_MM / (1 + kk) * (p[2] - q[2])
        if v2l < 0: stopped = True
    vl, vn = math.sqrt(max(v2l, 0)), math.sqrt(max(v2n, 0))
    ok = vl <= V_LIMIT and not stopped
    ok6 &= ok
    print(f"  {sq['id']:9s} คิดแรงต้าน {vl / 1000:.2f} m/s {'OK' if ok else ('FAIL: ไข่หยุดก่อนถึงปลายถาด' if stopped else 'FAIL')}"
          f" | ไม่คิดแรงต้าน {vn / 1000:.2f} m/s | ลดระดับ {z_top - seg[-1][0][2]:.1f} มม. | ผิว {', '.join(f'{m} {d:.0f}' for m, d in mats.items())} มม.")
verdict("6 L8 speed at tray end (with provisional resistance)", ok6)

# ---------------- 7. ไข่จากทางลาดลงแท่นพักไข่สถานี 1–2 (ข้อมูลประกอบ)
print("== 7. egg arriving at station 1–2 cradle (ข้อมูลประกอบ) ==")
for sid in ("L_n0", "R_n0"):
    kfs = [kf for kf in next(s for s in A["sequences"] if s["id"] == sid)["keyframes"] if "pos" in kf.get("egg", {})]
    i_rest = next(i for i, kf in enumerate(kfs) if "ไข่ถึงแท่นพัก" in (kf.get("event") or ""))
    i_top = max((i for i in range(i_rest) if kfs[i]["t"] >= 5.9), key=lambda i: kfs[i]["egg"]["pos"][2])
    dz = max(kfs[i]["egg"]["pos"][2] for i in range(i_top, i_rest)) - min(kfs[i]["egg"]["pos"][2] for i in range(i_top, i_rest + 1))
    vn = math.sqrt(300 ** 2 + 10 / 7 * G_MM * dz)
    print(f"  {sid}: ไข่ลดระดับสูงสุด {dz:.1f} มม. → ≤ {vn / 1000:.2f} m/s ตอนลงร่อง V (แท่นพักไข่หลังและขอบกั้นบุ EVA)")

# ---------------- 8. playlist: L5 / L3 / ไข่ไม่ชนกัน / ไข่ไปถูกถาด
print("== 8. playlist timing ==")
ok8 = True
seq_by = {sq["id"]: sq for sq in A["sequences"]}
entries = [(e["start"], seq_by[e["seq"]]) for e in A["demo_playlist"]]
vals_at, EV = timeline(entries)
starts = sorted({e["start"] for e in A["demo_playlist"]})
per_start = len(A["demo_playlist"]) / len(starts)
cyc = min(b - a for a, b in zip(starts, starts[1:]))
rate = 3600 / cyc * per_start
ok = rate >= 1000
ok8 &= ok
print(f"  L5 ป้อนไข่ {per_start:.0f} ฟองทุก {cyc:.1f} s → {rate:.0f} ฟอง/ชม. {'OK (≥ 1,000)' if ok else 'FAIL'}")
servo_events = [(ts, ts + d, gid, v) for gid, lst in EV.items() for ts, a, b, d, v in lst if a != b]
windows = [(st + kf["weigh"][0], st + kf["weigh"][1], sq["id"]) for st, sq in entries for kf in sq["keyframes"] if "weigh" in kf]
for w0, w1, sid in windows:
    moving = sorted({gid for a, b, gid, _ in servo_events if a < w1 and b > w0})
    ok = not moving
    ok8 &= ok
    print(f"  L3 {sid:9s} อ่าน load cell {w0:5.2f}–{w1:5.2f} s: {'servo นิ่งทุกตัว OK' if ok else 'FAIL servo ขยับ ' + str(moving)}")
real = {gid: [e for e in lst if e[1] != e[2]] for gid, lst in EV.items()}      # เฉพาะคำสั่งที่เปลี่ยนท่าจริง
over = [(gid, round(a[0], 2), round(b[0], 2)) for gid, lst in real.items() for a, b in zip(lst, lst[1:]) if b[0] < a[0] + a[3] - 1e-6]
ok8 &= not over
print(f"  ทุกกลไกได้รับคำสั่งใหม่หลังขยับเสร็จ: {'OK' if not over else 'FAIL ' + str(over[:6])}")
# N20 ตัวเดียวขับลูกกลิ้งทั้งสองเลน: คำสั่ง roller.L กับ roller.R ต้องตรงกันทุกจังหวะ
spin_ev = {g: sorted({(round(st + kf["t"], 6), kf["set"][g]) for st, sq in entries for kf in sq["keyframes"] if g in kf.get("set", {})})
           for g in ("roller.L", "roller.R")}
ok = spin_ev["roller.L"] == spin_ev["roller.R"]
ok8 &= ok
print(f"  ลูกกลิ้งสองเลนเปิด/ปิดพร้อมกันทุกจังหวะ (N20 ตัวเดียว, {len(spin_ev['roller.L'])} คำสั่ง): {'OK' if ok else 'FAIL ' + str(sorted(set(spin_ev['roller.L']) ^ set(spin_ev['roller.R']))[:6])}")
# ตำแหน่งไข่ทุกฟองตามเวลา (คิว + keyframe + end_pos)
def track(e):
    sq = seq_by[e["seq"]]; st = e["start"]
    pts = [(q["t"], q["pos"]) for q in e.get("queue", [])]
    kp = [(st + kf["t"], kf["egg"]["pos"]) for kf in sq["keyframes"] if "pos" in kf.get("egg", {})]
    kp[-1] = (kp[-1][0], e["end_pos"])
    pts = sorted(pts + kp, key=lambda p: p[0])
    return pts
def pos_at(tr, tt):
    if tt < tr[0][0]: return None
    for (t0, p0), (t1, p1) in zip(tr, tr[1:]):
        if t0 <= tt <= t1:
            f = 0 if t1 == t0 else (tt - t0) / (t1 - t0)
            return [a + (b - a) * f for a, b in zip(p0, p1)]
    return tr[-1][1]
tracks = [track(e) for e in A["demo_playlist"]]
t_end = max(tr[-1][0] for tr in tracks) + 0.5
min_d, where = 1e9, None
for tt in np.arange(0, t_end, 0.02):
    ps = [pos_at(tr, tt) for tr in tracks]
    for i, j in itertools.combinations(range(len(ps)), 2):
        if ps[i] is None or ps[j] is None: continue
        d = math.dist(ps[i], ps[j])
        if d < min_d: min_d, where = d, (round(float(tt), 2), i, j)
ok = min_d >= EGG[0] * 2 - 1
ok8 &= ok
print(f"  ไข่ไม่ชนกัน: ระยะกึ่งกลางใกล้สุด {min_d:.1f} มม. (≥ {EGG[0] * 2 - 1:g}) ที่ t, ฟอง = {where} {'OK' if ok else 'FAIL'}")
bad_tray = []
for e in A["demo_playlist"]:
    key = seq_by[e["seq"]]["outcome"]
    x0, x1 = P["meta"]["trays"][key]["x_range"]
    if not (x0 + EGG[1] - 1 <= e["end_pos"][0] <= x1 - EGG[1] + 1): bad_tray.append((e["seq"], e["end_pos"]))
ok8 &= not bad_tray
print(f"  ไข่ทุกฟองไปถูกถาด (เสีย / A / B): {'OK' if not bad_tray else 'FAIL ' + str(bad_tray)}")
# น้ำหนักที่แสดงที่ตาชั่ง (2026-12-19): ไข่ A ≥ เกณฑ์ ไข่ B < เกณฑ์ ไข่เสียไม่มีผลชั่ง (ทั้ง playlist และ keyframe weigh ของแต่ละ sequence)
TH_G = P["meta"]["grade"]["threshold_g"]
MIN_G = P["meta"]["grade"]["min_g"]
def size_of(w):
    return next(k for k in ("n0", "n1", "n2", "n3") if MIN_G[k] is None or w > MIN_G[k])
def weight_ok(outcome, w):
    return w is None if outcome == "reject" else (w is not None and size_of(w) == outcome)
bad_w = [(e["seq"], e["start"], e.get("weight_g")) for e in A["demo_playlist"] if not weight_ok(seq_by[e["seq"]]["outcome"], e.get("weight_g"))]
bad_w += [(s["id"], k["t"], k.get("weight_g")) for s in A["sequences"] for k in s["keyframes"]
          if "weigh" in k and not weight_ok(s["outcome"], k.get("weight_g"))]
ok8 &= not bad_w
print(f"  น้ำหนักที่ตาชั่งตรงเกรด (เบอร์ 0–3 ตาม min_g, เสียไม่ชั่ง): {'OK' if not bad_w else 'FAIL ' + str(bad_w)}")
verdict("8 playlist timing L5 / L3 / no egg collision / correct tray / rollers in sync / weight matches grade", ok8)

# ---------------- 9. ขนาดเครื่อง
bb = P["meta"]["bounding_box"]
dims = [bb["max"][i] - bb["min"][i] for i in range(3)]
front = min(T["y_front"] for T in P["meta"]["trays"].values())
ok9 = front >= -0.5
print(f"== 9. machine size: กว้าง (X) {dims[0]:.0f} × ลึก (Y) {dims[1]:.0f} × สูง (Z) {dims[2]:.0f} มม. ; หน้าถาดที่ Y {front:g} ==")
for k, T in P["meta"]["trays"].items():
    print(f"  ถาด {k:6s} X {T['x_range'][0]:.0f}–{T['x_range'][1]:.0f}  {T['rows']} แถว = {T['capacity']} ฟอง (สถานี {T['station']})")
verdict("9 trays do not protrude past the feed tray front", ok9, f"หน้าถาด Y {front:g}")

# ---------------- 10. เลขอุปกรณ์ (devices): เลขไม่ซ้ำ ชิ้น/กลุ่มที่อ้างมีจริง servo ครบ 9 ตัวตาม L7 และทุกชิ้น servo มีเลข
DEV = P.get("devices", [])
dev_ids = [d["id"] for d in DEV]
bad_dev = [d["id"] for d in DEV if not d["parts"] or any(pid not in parts for pid in d["parts"]) or (d.get("drives") and d["drives"] not in groups)]
servo_dev = [d for d in DEV if d["kind"] == "servo"]
servo_bodies = {pid for pid, p in parts.items() if p["material"] == "servo" and not pid.endswith(".tabs")}
unnumbered = sorted(servo_bodies - {pid for d in servo_dev for pid in d["parts"]})
ok10 = len(set(dev_ids)) == len(dev_ids) and not bad_dev and len(servo_dev) == 11 and not unnumbered
print(f"== 10. devices: {len(DEV)} รายการ (servo {len(servo_dev)} / อื่น {len(DEV) - len(servo_dev)}) ==")
for d in DEV:
    print(f"  {d['id']:4s} {d['model']:32s} {d['name']}")
if bad_dev: print(f"  FAIL อ้างชิ้น/กลุ่มที่ไม่มี: {bad_dev}")
if unnumbered: print(f"  FAIL ตัว servo ที่ยังไม่มีเลข: {unnumbered}")
verdict("10 device numbers: unique, parts exist, 11 servos all numbered", ok10, f"{len(DEV)} รายการ")

# ---------------- 11. L19 ถาดป้อน: ความจุเลนละ ≥ FEED_N ฟอง (ไข่ Ø48) + ไข่ฟองแรกที่กลิ้งจากหัวเลนว่างถึงประตูปล่อยไข่ ≤ 0.4 m/s (L8)
FD = LAY["feed"]
print(f"== 11. L19 feed tray: capacity per lane ≥ {FD['n']} (egg Ø{2 * EGG[0]:g}) + first egg into an empty lane ≤ {V_LIMIT / 1000:g} m/s ==")
th6 = math.radians(FD["slope_deg"])
# ไข่ฟองแรกพิงหมุดกั้นหน้า (ท่า HOLD) ; ไข่ต่อคิวชิดกันตามพื้นเอียง ; ฟองสุดท้ายต้องไม่ล้นผิวในผนังหน้า
u_first = next(sq for sq in A["sequences"] if sq["id"] == "L_n0")["keyframes"][0]["egg"]["pos"][1] + U0   # กรอบสร้าง u ของไข่ที่ประตู (จาก anim.py)
u_last_min = FD["u_in"] + EGG[0] * math.cos(th6)
cap = int((u_first - u_last_min) // FD["pitch"]) + 1
ok11 = cap >= FD["n"]
print(f"  ไข่ฟองแรกที่ประตู u {u_first:.1f} · ผิวในผนังหน้า u {FD['u_in']:g} → จุได้ {cap} ฟองต่อเลน ({2 * cap} ฟองรวม) {'OK' if ok11 else 'FAIL'}")
# ไข่วางที่หัวเลน (พิงผนังหน้า) แล้วกลิ้งในร่อง V (L20) จนชนหมุดกั้นหน้า: v² = 2g/(1+k)·(Δz − crr·nf·s) (ไข่กลิ้งไม่ไถล แตะร่อง 2 จุด)
TV = TRK["feed"]
s_roll = (u_first - u_last_min) / math.cos(th6)
dz_roll = s_roll * math.sin(th6)
crr_f = crr_of(TV["material"]) * TV["normal_factor"]
v2f = 2 * G_MM / (1 + TV["inertia_k"]) * (dz_roll - crr_f * s_roll)
vf, vfn = math.sqrt(max(v2f, 0)), math.sqrt(2 * G_MM / (1 + TV["inertia_k"]) * dz_roll)
v_flat = math.sqrt(max(10 / 7 * G_MM * (dz_roll - crr_of(TV["material"]) * s_roll), 0))
ok = 0 < v2f and vf <= V_LIMIT
ok11 &= ok
print(f"  ไข่ฟองแรกกลิ้งจากหัวเลนว่าง {s_roll:.0f} มม. (ลดระดับ {dz_roll:.1f}) ในร่อง V {TV['deg']:g}° {TV['material']} "
      f"(แตะ ±{TV['contact_dv']:g} มม. r_eff {TV['r_eff']:g} k {TV['inertia_k']:g} แรงต้าน {crr_f:.4f}): "
      f"คิดแรงต้าน {vf / 1000:.2f} m/s {'OK' if ok else ('FAIL: ไข่ไม่กลิ้ง' if v2f <= 0 else 'FAIL')} | ไม่คิดแรงต้าน {vfn / 1000:.2f} m/s"
      f" | ถ้าเป็นพื้นเรียบผิวเดียวกัน {v_flat / 1000:.2f} m/s")
# ถาดออกแต่ละใบต้องจุไข่ได้ทั้งรอบป้อน (กรณีแย่สุดไข่ทั้งรอบเป็นเกรดเดียว) คนป้อนจะได้ไม่ต้องเก็บไข่ระหว่างรอบ
# L20: รอยต่อปลายร่อง V → ทางลาดเรียบหน้าตู้ AI: ไข่ทุกขนาด (เล็กสุด → ไข่ออกแบบ) ต้องไม่ปีนขั้นขึ้น (ไข่เพิ่งหลุดจากประตูกลิ้งช้า ~0.1 m/s ค้างได้)
EG = P["meta"]["egg"]
tv = math.tan(math.radians(FD["v_deg"]))
steps = []
for i in range(6):
    f = i / 5
    b = (EG["min_diameter"] + (EG["diameter"] - EG["min_diameter"]) * f) / 2
    a = (EG["min_length"] + (EG["length"] - EG["min_length"]) * f) / 2
    on_v = FD["v_apex"] + math.sqrt(b * b + (a * tv) ** 2)          # กึ่งกลางไข่เหนือเส้นพื้นอ้างอิง ในร่อง V
    on_flat = FD["ramp_rel"] + b                                     # บนทางลาดเรียบ (ต้นทางลาดตู้ AI)
    steps.append((2 * b, on_flat - on_v))
worst_step = max(sv for _, sv in steps)
ok = worst_step <= 0.05
ok11 &= ok
print(f"  รอยต่อร่อง V → ทางลาดตู้ AI: ไข่ Ø{steps[0][0]:g}–{steps[-1][0]:g} ขั้นที่ต้องปีน (บวก = ขึ้น) "
      f"{', '.join(f'Ø{d:.1f} {sv:+.2f}' for d, sv in steps)} มม. {'OK (ไม่มีไข่ต้องปีนขึ้น)' if ok else 'FAIL'}")
# (ข้อมูลประกอบ ไม่นับผ่าน/ไม่ผ่าน: ผู้ใช้ 2026-11-26 ให้ถาดยาวขึ้นได้ไม่เกิน 5 ซม. ถาดจึงอาจจุน้อยกว่า 1 รอบป้อนเล็กน้อย)
feed_total = 2 * cap
tray_min = min(T["capacity"] for T in P["meta"]["trays"].values())
print(f"  (ข้อมูลประกอบ) ถาดออกจุน้อยสุด {tray_min} ฟอง เทียบไข่ 1 รอบป้อน {feed_total} ฟอง"
      f"{'' if tray_min >= feed_total else f' → ขาด {feed_total - tray_min} ฟอง คนต้องเก็บไข่ก่อนครบรอบ ถ้าไข่ทั้งรอบเป็นเกรดเดียว'}")
verdict("11 L19 feed tray capacity + first-egg speed (L8)", ok11, f"{cap} ฟอง/เลน · {vf / 1000:.2f} m/s · ถาด {tray_min}/{feed_total} ฟอง")

# ---------------- 12. L21 ฐาน: ทุกชิ้นที่ตั้งบนพื้น (ขอบล่าง Z 5) อยู่บนพื้น deck · ทุกมุมของ deck มีโครง 2020 รองรับ
FRM = LAY["frame"]
deck = parts["base.deck"]
deck_poly = deck["points"]
def on_deck(x, y):
    return pip(x, y, deck_poly) or edge_dist(x, y, deck_poly) < 0.6
floor_ids = [pid for pid in static_ids if not pid.startswith("base.") and abs(BB[pid][0][2] - FRM["deck_z"][1]) < 0.5
             and not fnmatch.fnmatch(pid, "out.post.*")]   # เสาพิมพ์ชั้นวางถาดตั้งบนฐานพิมพ์ของตัวเอง (หนา 5 = บังเอิญเท่าแผ่นฐาน) ไม่ได้ตั้งบน deck
off_deck = []
for pid in floor_ids:
    (x0, y0, _), (x1, y1, _) = BB[pid]
    if not all(on_deck(x, y) for x in (x0 + 0.5, x1 - 0.5) for y in (y0 + 0.5, y1 - 0.5)): off_deck.append(pid)
# L21 (ปรับ): ไม่มีโครง 2020 → ชิ้นที่ตั้งบนโต๊ะ (ขอบล่าง Z 0: แผงช่องใต้เลนป้อน ฉาก L) ต้องไม่ทับแผ่นฐาน และไม่มีชิ้นไหนต่ำกว่าผิวโต๊ะ
unsupported = []
frame_ids = [pid for pid in static_ids if not pid.startswith("base.") and abs(BB[pid][0][2] - FRM["z"][1]) < 0.5]
off_frame = [pid for pid in frame_ids if any(pip(x, y, deck_poly) and edge_dist(x, y, deck_poly) > 0.6
                                              for x in (BB[pid][0][0] + 0.5, BB[pid][1][0] - 0.5) for y in (BB[pid][0][1] + 0.5, BB[pid][1][1] - 0.5))]
below = [pid for pid in parts if BB[pid][0][2] < FRM["z"][1] - 0.5]
print(f"  ชิ้นที่ตั้งบนโต๊ะ ({len(frame_ids)} ชิ้น: แผง / ฉาก) ไม่ทับแผ่นฐาน: {'OK' if not off_frame else 'FAIL ' + str(off_frame)} · ต่ำกว่าผิวโต๊ะ: {'ไม่มี OK' if not below else 'FAIL ' + str(below)}")
off_frame += below
ok12 = not off_deck and not unsupported and not off_frame
print(f"== 12. L21 base: {len(floor_ids)} ชิ้นตั้งบนพื้น · deck {len(deck_poly)} มุม · ไม่มีโครง 2020 (L21) · ชิ้นตั้งบนโต๊ะ {len(frame_ids)} ชิ้น ==")
print(f"  ชิ้นที่ตั้งบนพื้นอยู่บน deck ทั้งหมด: {'OK' if not off_deck else 'FAIL ' + str(off_deck)}")
print(f"  มุมของแผ่นฐานรองรับ (ไม่มีโครง 2020 แล้ว ข้าม): {'OK' if not unsupported else 'FAIL ' + str(unsupported)}")
verdict("12 L21 base: floor parts on deck, posts on 2020 members, deck corners on frame", ok12,
        f"{len(floor_ids)} ชิ้นบน deck · {len(frame_ids)} ชิ้นบนโครง · โครง {FRM['total_mm']} + เสา {FRM.get('posts_total_mm', 0)} มม.")

# ---------------- 13. L20 ถาดร่องตัว Y: โค้งชันไม่เกินที่กำหนด · ร่องอยู่ในถาด · ช่วง 2 แถวร่องห่างพอให้ไข่เคียงกัน · ความสูงสันกั้น
TS = TRK["trays"]
print(f"== 13. L20 Y-slot trays: ร่องกว้าง {TS['slot_w']:g} · สันกั้น {TS['barrier']:.1f} มม. · โค้งชันสุด ≤ {TS['max_deg']:g}° ==")
ok13 = True
for key, T in LAY["trays"].items():
    worst = 0.0
    for path in T["paths"]:
        for (u0, v0), (u1, v1) in zip(path, path[1:]):
            if abs(u1 - u0) > 1e-6: worst = max(worst, math.degrees(math.atan2(abs(v1 - v0), abs(u1 - u0))))
    inside_ok = all(T["y_lo"] + 1 <= v - TS["slot_w"] / 2 and v + TS["slot_w"] / 2 <= T["y_hi"] - 1 for path in T["paths"] for _, v in path)
    sep_end = abs(T["paths"][1][-1][1] - T["paths"][0][-1][1]) if T["n_rows"] == 2 else math.inf   # ถาดแถวเดียวไม่มีแถวเคียง
    ok = worst <= TS["max_deg"] + 0.5 and inside_ok and sep_end >= 2 * EGG[1] + 1
    ok13 &= ok
    print(f"  ถาด {key:6s} โค้งชันสุด {worst:.1f}° · ร่องอยู่ในถาด {'ใช่' if inside_ok else 'ไม่'} · ปลายร่องห่าง {sep_end:.0f} มม. (≥ {2 * EGG[1] + 1:g}) · "
          f"ร่องต้น {T['stem_len']:.0f} + แยก {T['fork_len']:.0f} มม. · จุ 2 × {T['per_row']} + {T['single']} = {T['capacity']} ฟอง {'OK' if ok else 'FAIL'}")
verdict("13 L20 Y-slot trays geometry", ok13, f"สันกั้น {TS['barrier']:.1f} มม.")

# ---------------- 14. ลิ้นชัก AI: ช่องรางกระดูกงูว่างตลอดระยะเลื่อน (สายต่อค้าง ไม่ต้องถอดตอนดึงลิ้นชัก)
DR = LAY["ai_drawer"]
print(f"== 14. ลิ้นชัก AI: ช่องรางกระดูกงู {len(DR['chains'])} ช่องว่างตลอดระยะเลื่อน {DR['travel']:g} มม. ==")
ok14 = True
dr_parts = set(groups[DRAWER_G]["parts"]) | {pid for g in groups.values() if DRAWER_G in chain(g["id"])[1:] for pid in g["parts"]}
def spec_box(u, v, z):
    xs = sorted((OFF - v[0], OFF - v[1])); ys = (u[0] - U0, u[1] - U0)
    return np.array([xs[0], ys[0], z[0]]), np.array([xs[1], ys[1], z[1]])
for key, ch in DR["chains"].items():
    own = set(DR["chain_parts"][key])
    # ตัวตู้ (ชิ้นอยู่กับที่): ช่วงที่รางอยู่ได้ทั้งหมด (โค้งตอนปิด → ปลายฝั่งลิ้นชักตอนดึงสุด)
    # ชิ้นในลิ้นชัก (กรอบลิ้นชักตอนปิด): ช่วงล่างของรางวิ่งบนลิ้นชักจากโค้ง (ซึ่งถอยไปทางขวาของลิ้นชักครึ่งระยะเลื่อน) ถึงปลายฝั่งลิ้นชัก
    v_lo = ch["v_bend"] - 5.0
    zones = {"ตัวตู้": (spec_box(ch["u"], (v_lo, max(ch["v_fixed"], ch["v_move"] + DR["travel"])), ch["z"]), [pid for pid in parts if pid not in dr_parts]),
             "ลิ้นชัก": (spec_box(ch["u"], (v_lo - DR["travel"], ch["v_move"]), ch["z"]), sorted(dr_parts))}
    hits = []
    for nm, ((lo, hi), ids) in zones.items():
        for pid in ids:
            if pid in own: continue
            a, b = BB[pid]
            if np.all(a < hi - 0.3) and np.all(b > lo + 0.3): hits.append(f"{nm}:{pid}")
    ok = not hits; ok14 &= ok
    print(f"  {key:8s} {ch['name']}: หน้าตัด {ch['u'][1] - ch['u'][0]:.1f} × {ch['z'][1] - ch['z'][0]:.1f} มม. · "
          f"ช่วงยึดกับตู้ {ch['v_fixed'] - ch['v_bend']:.0f} → {ch['v_fixed'] - ch['v_bend'] - DR['travel'] / 2:.0f} มม. · {'OK' if ok else 'FAIL ' + str(hits[:8])}")
verdict("14 AI drawer cable-chain channels clear over full travel", ok14, f"{len(DR['chains'])} ช่อง · ดึงได้ {DR['travel']:g} มม.")

# ---------------- 15. break beam S1 (ทางเข้าตู้ AI ; L18) / S2 (ทางออกตู้ AI ; L22): ไข่ Ø41 / Ø48 ที่กลิ้งผ่านบังแสงจริง · ไข่ที่พัก / คานพาไป ไม่บังแสง
EM = P["meta"]["egg"]
SIZES = {f"Ø{EM['diameter']:g}": (EM["length"] / 2, EM["diameter"] / 2), f"Ø{EM['min_diameter']:g}": (EM["min_length"] / 2, EM["min_diameter"] / 2)}
BEAM_R = 2.5                                         # รัศมีหลอด 5 มม. (แสงกว้างราวหน้าหลอด)
MIN_CHORD = 10.0                                     # ไข่ต้องบังแนวแสงยาวอย่างน้อยเท่านี้ (2 เท่าหน้าหลอด) จึงนับว่าบังชัด
AXIS_LIFT = 1.0                                      # แกนแสงต้องสูงกว่าผิวทางลาดอย่างน้อยเท่านี้ (ผิวล่างหลอดลงในรอยบากขอบทางลาดได้ ; ผู้ใช้ 2026-12-20)
SIDE_MIN = 1.0                                       # ไข่กลิ้งเบียดผนังฝั่งหลอดสุด ต้องห่างหลอดอย่างน้อยเท่านี้ (ไม่ติด)
RAMP_OF = {"s1": "ai.{L}.ramp", "s2": "ai.{L}.exit.ramp.out"}
print(f"== 15. break beam S1 / S2: ไข่ {' / '.join(SIZES)} ที่กลิ้งผ่านบัง ≥ {MIN_CHORD:g} มม. · แกนแสงเหนือทางลาด ≥ {AXIS_LIFT:g} · ไข่เบียดขอบเลนห่างหลอด ≥ {SIDE_MIN:g} · ไข่พัก / คานพา ห่างแนวแสง ≥ {BEAM_R:g} มม. ==")
def beam_of(sn, L):
    tx, rx = parts[f"ai.{L}.{sn}.tx"], parts[f"ai.{L}.{sn}.rx"]
    assert tx["shape"] == rx["shape"] == "cylinder" and tx["axis"] == rx["axis"] == "x", f"{sn} {L}: หลอดต้องเป็นทรงกระบอกแกน X"
    (ct, cr) = tx["center"], rx["center"]
    assert abs(ct[1] - cr[1]) < 0.05 and abs(ct[2] - cr[2]) < 0.05, f"{sn} {L}: ตัวส่ง/ตัวรับไม่อยู่แนวเดียวกัน"
    s = 1 if ct[0] < cr[0] else -1
    x0, x1 = ct[0] + s * tx["length"] / 2, cr[0] - s * rx["length"] / 2
    return min(x0, x1), max(x0, x1), ct[1], ct[2]
def ramp_top(pid, y):
    p = parts[pid]; assert p["shape"] == "prism" and p["plane"] == "yz"
    (y0, z0), (y1, z1) = p["points"][0], p["points"][1]
    assert min(y0, y1) - 1e-6 <= y <= max(y0, y1) + 1e-6, f"{pid}: แนวแสง Y {y} อยู่นอกทางลาด"
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
def lane_x(sn, L):
    """ขอบเลนตาม X ที่ไข่เบียดได้: S1 = ทางลาดเข้า (รวมแถบขอบรอบรอยบาก .nN) · S2 = ช่องเลนของผนังหลังตู้ AI"""
    if sn == "s1":
        ex = [parts[pid]["extrude"] for pid in parts if pid == f"ai.{L}.ramp" or fnmatch.fnmatch(pid, f"ai.{L}.ramp.n*")]
        return min(e[0] for e in ex), max(e[1] for e in ex)
    p = parts[f"ai.wall.back.low.{L}"]
    return p["min"][0], p["max"][0]
def side_gap(sn, L, pid, a_, b_):
    """ไข่ (ทรงรี a_ ตามแกน X, b_) กลิ้งตามทางลาดโดยปลายไข่ชิดขอบเลนฝั่งหลอด pid : ระยะผิวไข่–ผิวหลอดที่ใกล้สุดตลอดทางกลิ้ง
    หน้าตัดที่ X ใด ๆ เป็นวงกลมรัศมี rho(X) เลื่อนตามเส้นขนานผิวทางลาด (สูง b_ ตามแนวตั้งฉาก) → ใกล้สุดที่ปลายหลอด"""
    c = parts[pid]; cx, cy, cz = c["center"]; h = c["length"] / 2
    e0, e1 = lane_x(sn, L)
    xc = e0 + a_ if cx < (e0 + e1) / 2 else e1 - a_
    tip = cx + h if xc > cx else cx - h
    rp = parts[RAMP_OF[sn].format(L=L)]; (y0, z0), (y1, z1) = rp["points"][0], rp["points"][1]
    cos_t = abs(y1 - y0) / math.hypot(y1 - y0, z1 - z0)
    d_perp = b_ - (cz - ramp_top(RAMP_OF[sn].format(L=L), cy)) * cos_t   # แกนหลอด → เส้นกึ่งกลางไข่ที่กลิ้ง
    rho = b_ * math.sqrt(max(0.0, 1 - ((tip - xc) / a_) ** 2))
    return d_perp - rho - c["radius"], abs(tip - (e0 if cx < (e0 + e1) / 2 else e1))
th15, ph15 = np.meshgrid(np.linspace(0, math.pi, 49), np.linspace(0, 2 * math.pi, 96, endpoint=False))
unit15 = np.stack([np.sin(th15) * np.cos(ph15), np.sin(th15) * np.sin(ph15), np.cos(th15)], -1).reshape(-1, 3)
def beam_gap(q, bm):
    """ระยะใกล้สุดจากผิวไข่ (จุด q) ถึงแกนแสง ในช่วงระหว่างปลายหลอด (ลบ = แกนแสงทะลุเนื้อไข่)"""
    x0, x1, yb, zb = bm
    m = (q[:, 0] >= x0) & (q[:, 0] <= x1)
    if not np.any(m): return 1e9
    return float(np.min(np.hypot(q[m, 1] - yb, q[m, 2] - zb)))
rest_pos = []                                        # ไข่ที่พักนิ่งทุกจุดใน animation (หมุดกั้น ร่องลูกกลิ้ง แท่นพัก ถาด ...)
for sq in A["sequences"]:
    for kf in sq["keyframes"]:
        if kf.get("rest") and "pos" in kf.get("egg", {}): rest_pos.append((sq["id"], kf["t"], tuple(kf["egg"]["pos"])))
carry = []                                           # ไข่ที่คานพาไปตามแถวสถานี (ท่าเดียวกับข้อ 4b)
for k, v_st in {int(k): v for k, v in ST0["v"].items()}.items():
    if k >= 7: continue
    for f in np.linspace(0, 1, 25):
        a = -phr + 2 * phr * f
        carry.append((k, f, (OFF - (v_st - Lr * (math.sin(a) + math.sin(phr))), ST0["u"] - U0, ST0["z"] + BM0["egg_lifted"] + Lr * (math.cos(a) - math.cos(phr)))))
ok15 = True
for sn in ("s1", "s2"):
    for L in ("L", "R"):
        bm = beam_of(sn, L); x0, x1, yb, zb = bm
        rz = ramp_top(RAMP_OF[sn].format(L=L), yb)
        lift = zb - rz
        xc = (x0 + x1) / 2
        txt = []; ok = lift >= AXIS_LIFT
        for nm, (a_, b_) in SIZES.items():
            dz = zb - (rz + b_)                      # ไข่วางบนผิวทางลาด กึ่งกลางเลน
            chord = 2 * a_ * math.sqrt(max(0.0, 1 - (dz / b_) ** 2))
            chord = min(chord, x1 - x0)
            ok &= chord >= MIN_CHORD; txt.append(f"{nm} บัง {chord:.0f}")
        sides = []
        for role in ("tx", "rx"):
            gs = [side_gap(sn, L, f"ai.{L}.{sn}.{role}", a_, b_) for a_, b_ in SIZES.values()]
            g = min(x[0] for x in gs); ok &= g >= SIDE_MIN
            sides.append(f"{role} ยื่น {gs[0][1]:.1f} ห่าง {g:.1f}")
        big = np.array([EGG[1], EGG[0], EGG[2]])
        g_rest = min(((beam_gap(unit15 * big + np.array(pos), bm), f"{sid}@{t:g}") for sid, t, pos in rest_pos), key=lambda x: x[0])
        g_carry = min(((beam_gap(unit15 * big + np.array(pos), bm), f"สถานี {k} พาไป {f:.2f}") for k, f, pos in carry), key=lambda x: x[0])
        ok &= g_rest[0] >= BEAM_R and g_carry[0] >= BEAM_R
        ok15 &= ok
        print(f"  {sn.upper()} เลน{'ซ้าย' if L == 'L' else 'ขวา'}: แนวแสง Y {yb:.1f} Z {zb:.1f} ยาว {x1 - x0:.1f} · แกนแสงเหนือทางลาด {lift:.1f} · {' · '.join(txt)} · ไข่เบียดขอบ {' / '.join(sides)} มม. · "
              f"ไข่พักใกล้สุด {g_rest[0]:.1f} ({g_rest[1]}) · คานพาใกล้สุด {g_carry[0]:.1f} ({g_carry[1]}) {'OK' if ok else 'FAIL'}")
verdict("15 break beam S1 / S2 blocked by rolling eggs, clear of edge-hugging / resting / carried eggs", ok15)

print("\n== สรุป ==")
for name, ok, detail in summary:
    print(f"  {'✅' if ok else '❌'} {name}{'  — ' + detail if detail else ''}")
print("done")
