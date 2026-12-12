"""펄서 모션 점검(2026-12-12 리워크 — 회사/모션_리워크/Pulsar.md). 미리보기와 같은 계산(preview_motion)을 쓴다.
키마다: 간격·곡선, 바뀐 관절 수(M6: 2.4° / Root 0.03 넘게), 팔 올림각(M3: 몸통 기준 수평 0 · 머리 위 90),
다리 벌림(아래 수직에서), 발바닥 높이(떠 있는 직업 — 땅 -3 밑이면 ✕), 키 사이 0.01초마다 팔이 몸통·머리·다른 팔을 뚫는지,
고른 간격 키 셋 이상(M1), 센 박(Hit·Fx 사건) 뒤 0.1~0.4초 안에 Root 키가 있는지(M6-1).
쓰는 법(블렌더 파이썬 — mathutils 가 있어야 함):
  lune run tools/combat/export_motions.luau
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P tools/combat/design/pulsar_check.py -- [motions.json 경로]
표시: ✕ 땅·몸 뚫음 · ! 바뀐 관절 3 이하(끝 복귀 키 제외) · ^ 팔 60° 넘게(곧게 머리 위) · < 다리 60° 넘게 벌림 · = 고른 간격 셋째 키."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import preview_motion as pm  # noqa: E402
from mathutils import Vector  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = args[0] if args else os.path.join(HERE, "..", "out", "motions.json")
data = json.load(open(SRC, encoding="utf-8"))
P = data["Pulsar"] if "Pulsar" in data else data
GROUND = -3.0
HALF = {"Torso": (1.0, 1.0, 0.5), "Head": (0.6, 0.6, 0.6), "RArm": (0.5, 1.0, 0.5), "LArm": (0.5, 1.0, 0.5)}
JOINTS = ["Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg"]
AXIS = [0.6 - i * 1.6 / 8 for i in range(9)]  # 팔 축(어깨 밑 0.6 ~ 손끝 -1)


def inside(cf, half, p, shrink=0.1):
    q = cf.R.transposed() @ (p - cf.p)
    return all(abs(q[i]) < half[i] - shrink for i in range(3))


def pierce(world):
    """팔 축이 몸통·머리 속, 또는 두 팔이 서로 속을 지나는지"""
    hits = set()
    for arm, other in (("RArm", "LArm"), ("LArm", "RArm")):
        cf = world[arm]
        for y in AXIS:
            p = cf.R @ Vector((0, y, 0)) + cf.p
            for body in ("Torso", "Head"):
                # 어깨 바로 밑(y 0.6~0.4)은 몸통 옆에 붙어 있어 빼고 본다
                if y < 0.3 and inside(world[body], HALF[body], p):
                    hits.add(f"{arm}→{body}")
            if inside(world[other], HALF[other], p, 0.2):
                hits.add("팔끼리")
    return hits


def feet(world):
    return min((world[leg].R @ Vector((0, -1, 0)) + world[leg].p).y for leg in ("RLeg", "LLeg"))


def elev(world, name):
    cf = world[name]
    d = (cf.R @ Vector((0, -1, 0))).normalized()
    if name.endswith("Arm"):
        # 몸통 기준(몸을 젖혀 손이 높아진 것은 팔 탓이 아니다)
        d = world["Torso"].R.transposed() @ d
        return math.degrees(math.asin(max(-1, min(1, d.y))))
    return math.degrees(math.acos(max(-1, min(1, -d.y))))


def changed(a, b):
    n = 0
    for j in JOINTS:
        va, vb = a.get(j), b.get(j)
        if va is None or vb is None:
            continue
        if j == "Root":
            pos = max(abs(vb[i] - va[i]) for i in range(3)) > 0.03
            rot = max(abs(vb[i] - va[i]) for i in (3, 4, 5)) > 2.4
            n += 1 if (pos or rot) else 0
        else:
            n += 1 if max(abs(vb[i] - va[i]) for i in range(3)) > 2.4 else 0
    return n


def audit(name, m):
    comp = pm.compile_motion(m)
    keys, dur, loop = comp
    print(f"\n== {name} (길이 {dur}{', 되풀이' if loop else ''})")
    print("   t     간격   곡선        바뀐  발y    팔R/L↑    다리R/L  표시")
    bad = 0
    prev = None
    for i, (t, e, pose) in enumerate(keys):
        world = pm.solve(pose)
        low, hit = feet(world), set()
        if i > 0:
            ta = keys[i - 1][0]
            steps = max(2, int((t - ta) / 0.01))
            for s in range(steps + 1):
                w2 = pm.solve(pm.sample(comp, ta + (t - ta) * s / steps))
                low = min(low, feet(w2))
                hit |= pierce(w2)
        else:
            hit = pierce(world)
        ch = changed(prev, pose) if prev is not None else None
        last = i == len(keys) - 1 and not loop
        aR, aL = elev(world, "RArm"), elev(world, "LArm")
        lR, lL = elev(world, "RLeg"), elev(world, "LLeg")
        flag = ""
        if low < GROUND - 0.05:
            flag += f" ✕땅 {low - GROUND:+.2f}"
        if hit:
            flag += " ✕" + ",".join(sorted(hit))
        if ch is not None and ch <= 3 and not last:
            flag += " !"
        if max(aR, aL) > 60:
            flag += " ^"
        if max(lR, lL) > 60:
            flag += " <"
        if i >= 2:
            d1, d2 = t - keys[i - 1][0], keys[i - 1][0] - keys[i - 2][0]
            if abs(d1 - d2) < 0.03:
                flag += " ="
        bad += "✕" in flag
        dt = "" if prev is None else f"{t - keys[i - 1][0]:.2f}"
        print(f"  {t:5.2f}  {dt:>5}  {str(e or '-'):10}  {'' if ch is None else ch:>3}  {low:5.2f}  {aR:4.0f}/{aL:<4.0f}  {lR:4.0f}/{lL:<4.0f} {flag}")
        prev = pose
    # 센 박 뒤 무게중심(Root) 키: Hit·Fx 사건 뒤 0.1~0.4초에 Root 가 바뀌는 키가 있나
    roots = [(keys[i][0], changed({"Root": keys[i - 1][2]["Root"]}, {"Root": keys[i][2]["Root"]})) for i in range(1, len(keys))]
    for ev in m.get("Events", []):
        if ev.get("k") in ("Hit",) or (ev.get("k") == "Fx" and name.startswith("Skills.")):
            t0 = ev["t"]
            ok = any(t0 + 0.1 - 1e-6 <= t <= t0 + 0.4 + 1e-6 and c for t, c in roots)
            print(f"  사건 {ev.get('k')} {ev.get('n') or ev.get('fx') or ''} t={t0}: 뒤 Root 키 {'○' if ok else '✕'}")
    return bad


total = 0
for k, m in P.items():
    if k == "Skills":
        for sk, sm in m.items():
            total += audit("Skills." + sk, sm)
    elif isinstance(m, dict) and "Keys" in m:
        total += audit(k, m)
print(f"\n뚫음·땅 키 {total}개")
