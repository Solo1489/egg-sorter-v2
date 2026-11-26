"""แปลงพิกัดระหว่าง "กรอบสร้าง" (ใช้เขียนสเปกใน gen.py / anim.py) กับพิกัดของสเปก (parts.json, animation.json)

กรอบสร้าง (u, v, z): u = ทิศที่ไข่ไหลผ่านเลน AI (หน้าเครื่อง → หลังเครื่อง), v = ไปทางซ้ายของคนที่ยืนหน้าเครื่อง
  ใช้กรอบนี้เพื่อนำโค้ดเลนหน้าของ v2 (ไข่ไหลตาม +X) มาใช้ได้ตรงๆ
พิกัดสเปก (x, y, z): x = ซ้าย → ขวา (มองจากหน้าเครื่อง), y = หน้า → หลัง, z = ขึ้น
  x = OFF − v , y = u − U0 (หมุน 90° รอบแกน Z จึงไม่กลับด้าน ทิศการหมุนตามกฎมือขวาคงเดิม)
"""
OFF = 163.0          # = ขอบซ้ายของตัวเครื่องส่วน AI 2 เลน ในกรอบสร้าง (v = 163 เท่า v2) → x = 0
U0 = -320.0         # = ขอบหน้าถาดป้อนที่ยืดให้จุ 10 ฟองต่อเลน (L19) ในกรอบสร้าง → y = 0 ; ชิ้นเดิมของ v2 ยังอยู่ที่ u ≥ 0

R1 = lambda v: round(v, 1)
AXIS_SWAP = {"x": "y", "y": "x", "z": "z"}


def pt(p):
    """จุด (u, v, z) → (x, y, z)"""
    u, v, z = p
    return [OFF - v, u - U0, z]


def vec(a):
    """เวกเตอร์ทิศ (au, av, az) → (ax, ay, az)"""
    return [-a[1], a[0], a[2]]


def unpt(p):
    x, y, z = p
    return [y + U0, OFF - x, z]


def unvec(a):
    return [a[1], -a[0], a[2]]


def _clean(v):
    v = R1(v)
    return 0.0 if v == 0 else v


def map_part(p, inverse=False):
    """แปลงชิ้นส่วน 1 ชิ้น (box / cylinder / prism + transform.rotate)"""
    P, V = (unpt, unvec) if inverse else (pt, vec)
    q = dict(p)
    sh = p["shape"]
    if sh == "box":
        a, b = P(p["min"]), P(p["max"])
        q["min"] = [_clean(min(i, j)) for i, j in zip(a, b)]
        q["max"] = [_clean(max(i, j)) for i, j in zip(a, b)]
    elif sh == "cylinder":
        q["center"] = [_clean(c) for c in P(p["center"])]
        q["axis"] = AXIS_SWAP[p["axis"]]
    elif sh == "prism":
        pl, pts, (e0, e1) = p["plane"], p["points"], p["extrude"]
        if not inverse:
            if pl == "xz":      # (u, z) ดันตาม v → (y, z) ดันตาม x
                q["plane"], q["points"], q["extrude"] = "yz", [[_clean(a - U0), _clean(b)] for a, b in pts], [_clean(OFF - e1), _clean(OFF - e0)]
            elif pl == "yz":    # (v, z) ดันตาม u → (x, z) ดันตาม y
                q["plane"], q["points"], q["extrude"] = "xz", [[_clean(OFF - a), _clean(b)] for a, b in pts], [_clean(e0 - U0), _clean(e1 - U0)]
            else:               # xy: (u, v) → (x, y)
                q["points"] = [[_clean(OFF - b), _clean(a - U0)] for a, b in pts]
        else:
            if pl == "yz":      # (y, z) ดันตาม x → (u, z) ดันตาม v
                q["plane"], q["points"], q["extrude"] = "xz", [[a + U0, b] for a, b in pts], [OFF - e1, OFF - e0]
            elif pl == "xz":    # (x, z) ดันตาม y → (v, z) ดันตาม u
                q["plane"], q["points"], q["extrude"] = "yz", [[OFF - a, b] for a, b in pts], [e0 + U0, e1 + U0]
            else:
                q["points"] = [[b + U0, OFF - a] for a, b in pts]
    tr = p.get("transform", {}).get("rotate")
    if tr:
        q["transform"] = {"rotate": {"axis": V(tr["axis"]), "deg": tr["deg"], "pivot": [_clean(c) for c in P(tr["pivot"])]}}
    return q


def map_motion(m, inverse=False):
    P, V = (unpt, unvec) if inverse else (pt, vec)
    q = dict(m)
    if "axis" in m:
        q["axis"] = V(m["axis"])
    if "pivot" in m:
        q["pivot"] = [_clean(c) for c in P(m["pivot"])]
    if "pivots" in m:
        q["pivots"] = {k: [_clean(c) for c in P(v)] for k, v in m["pivots"].items()}
    return q
