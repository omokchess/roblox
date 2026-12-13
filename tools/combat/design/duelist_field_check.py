# -*- coding: utf-8 -*-
"""
duelist_field_check.py — 결투사 필드 모션 점검(2026-12-13). 생성기 duelist_field_gen.py 다음에 돌린다:
  python tools/combat/design/duelist_field_check.py        (안에서 lune export 를 먼저 돌려 motions.json 을 새로 쓴다)

보는 것(실패하면 줄마다 적고 끝 코드 1):
  땅     — 어느 순간에도 발이 땅(y -3) 아래로 안 들어감 / 땅 키(뜀·공중·앉기 빼고)에서 한 발 이상 닿음
  미끄럼 — 걷기·뛰기: 같은 발이 두 키 내리 디디면 그 발바닥 가운데가 기준 속도(Speed)로 뒤로 감(±12%)
  칼     — 칼날 점이 몸 부품 상자 안·땅 아래로 안 들어감(모든 순간)
  한 바퀴 — 되풀이: 끝 → 처음 이음매가 매끈 / 걷기·뛰기는 두 발이 다 한 번씩 딛고 뜸 / 무기 각 180° 넘는 건너뜀 없음(버릇 물리네만 일부러)
  M6     — 키마다 바뀐 관절 묶음 ≥ 4 (Root·몸통·머리·오른팔·왼팔·오른다리·왼다리·칼)
  M1     — 고른 간격 키 셋이 잇달아 없음 / 키 줄마다 [약]·[중]·[강] 주석
  M4     — 콤보 크기 1타 < 2타 < 3타 < 필살(PointBlank, 없으면 사양의 필살 1.0): 윗팔·허벅지 늘이기, Root 앞 이동
  콤보   — Hit < 입력 창 시작 < 창 끝 ≤ 길이, 끊기(Cancel) ≥ 마지막 Hit, 3타는 창 없음
"""
import json
import os
import re
import subprocess
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
COMBAT = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(COMBAT))
sys.path.insert(0, COMBAT)
# preview_motion 의 보간(MotionMath 와 같은 캣멀-롬·이징·무기 slerp)을 블렌더 없이 쓴다 — bpy·mathutils 는 빈 껍데기
sys.modules.setdefault("bpy", types.ModuleType("bpy"))
_mu = types.ModuleType("mathutils")
_mu.Matrix = _mu.Vector = lambda *a, **k: None
sys.modules.setdefault("mathutils", _mu)
import posecalc as pc  # noqa: E402
import preview_motion as pv  # noqa: E402

LUNE = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Lune.Lune_Microsoft.Winget.Source_8wekyb3d8bbwe\lune.exe")
SRC = os.path.join(ROOT, "src", "shared", "Combat", "FieldMotions", "Duelist.luau")
GROUND = -3.0
TOL = 0.06
SIZES = {"Torso": (2, 2, 1), "Head": (1.25, 1.2, 1.2), "RArm": (1, 2, 1), "LArm": (1, 2, 1), "RLeg": (1, 2, 1), "LLeg": (1, 2, 1)}
GROUPS = {"Root": ["Root"], "Torso": ["Torso"], "Head": ["Head"], "R팔": ["RUp", "RArm"], "L팔": ["LUp", "LArm"],
          "R다리": ["RThigh", "RLeg"], "L다리": ["LThigh", "LLeg"], "칼": ["W"]}
POS = {"Root": 3, "W": 3, "RUp": -1, "LUp": -1, "RThigh": -1, "LThigh": -1}  # 앞 3개가 위치(Root·W) / 끝이 길이(숨은 마디)
# 땅 키 점검에서 뺄 것: 앉기·떨어짐 전체, 뛰어오름 첫 키 뒤, 뛰기의 박차기(발끝이 막 떠남)·뜀 키(한 주기 안 번호)
AIRBORNE = {"Sit": "all", "Fall": "all", "Jump": "after0", "Run": {2, 3, 6, 7}}
SPIN_OK = {"Fidgets.1"}  # 물리네(칼이 손목에서 한 바퀴) — 무기 각 건너뜀을 일부러 쓴다
fails = []


def fail(name, msg):
    fails.append("%-10s %s" % (name, msg))


def lowest(w, leg):
    return min(w[leg].pt((x, -1, z))[1] for x in (-0.5, 0.5) for z in (-0.5, 0.5))


def inside(cf, size, p, shrink=0.05):
    q = cf.inv().pt(p)
    return all(abs(q[i]) < size[i] / 2 - shrink for i in range(3))


def changed(a, b, ch):
    pos = POS.get(ch, 0)
    for i in range(max(len(a), len(b))):
        x, y = (a[i] if i < len(a) else 0), (b[i] if i < len(b) else 0)
        is_pos = i < pos or (pos == -1 and i == 3)
        if abs(x - y) > (0.02 if is_pos else 1.0):
            return True
    return False


def groups_changed(a, b):
    return [g for g, chs in GROUPS.items() if any(c in a and c in b and changed(a[c], b[c], c) for c in chs)]


def check_motion(name, m, stance, speed=None):
    comp = pv.compile_motion(m)
    keys, dur, loop = comp
    times = [k[0] for k in keys]
    air = AIRBORNE.get(name)
    # 땅·칼(모든 순간 — 1/120 초 칸)
    n = max(2, int(dur * 120))
    for i in range(n + 1):
        t = dur * i / n
        P = pv.sample(comp, t)
        w = pc.solve(P)
        wcf = pc.weapon_cf(P, "W")
        low = min(lowest(w, "RLeg"), lowest(w, "LLeg"))
        if low < GROUND - TOL:
            fail(name, "t=%.2f 발이 땅 아래 %.2f" % (t, low - GROUND))
        for y in [0.9 + 0.25 * j for j in range(15)]:
            p = wcf.pt((0, y, 0))
            if p[1] < GROUND - 0.02:
                fail(name, "t=%.2f 칼(날 %.2f)이 땅 아래" % (t, y))
                break
            hit = [k for k, s in SIZES.items() if inside(w[k], s, p)]
            if hit:
                fail(name, "t=%.2f 칼(날 %.2f)이 %s 를 뚫음" % (t, y, "·".join(hit)))
                break
    # 땅 키
    for i, (t, _, P) in enumerate(keys):
        if air == "all" or (air == "after0" and i > 0) or (isinstance(air, set) and i in air):
            continue
        w = pc.solve(P)
        if min(lowest(w, "RLeg"), lowest(w, "LLeg")) > GROUND + TOL:
            fail(name, "키 %d(t=%.2f) 두 발 다 떠 있음" % (i, t))
    # 미끄럼(걷기·뛰기)
    if speed:
        ext = keys + [(dur + keys[0][0], None, keys[0][2])]
        for leg in ("RLeg", "LLeg"):
            downs = 0
            for (ta, _, A), (tb, _, B) in zip(ext, ext[1:]):
                wa, wb = pc.solve(A), pc.solve(B)
                if lowest(wa, leg) < GROUND + TOL and lowest(wb, leg) < GROUND + TOL:
                    downs += 1
                    v = (wb[leg].pt((0, -1, 0))[2] - wa[leg].pt((0, -1, 0))[2]) / (tb - ta)
                    if abs(v - speed) > 0.12 * speed:
                        fail(name, "%s 디딘 발이 미끄러짐 t=%.2f→%.2f 뒤로 %.1f/초(기준 %g)" % (leg, ta, tb, v, speed))
            if downs == 0:
                fail(name, "%s 가 한 번도 안 디딤(한 바퀴 = 두 발)" % leg)
            if all(lowest(pc.solve(P), leg) < GROUND + TOL for _, _, P in keys):
                fail(name, "%s 가 한 번도 안 뜸" % leg)
    # 되풀이 이음매
    if loop:
        a, b = pv.sample(comp, dur - 1e-3), pv.sample(comp, 0)
        bad = [c for c in a if changed(a[c], b[c], c) and c != "W"]
        if bad:
            fail(name, "되풀이 이음매가 튐: %s" % bad)
    # 무기 각 건너뜀
    if name not in SPIN_OK:
        seq = keys + ([(dur, None, keys[0][2])] if loop else [])
        for (ta, _, A), (tb, _, B) in zip(seq, seq[1:]):
            if any(abs(B["W"][j] - A["W"][j]) > 180 for j in (3, 4, 5)):
                fail(name, "t=%.2f→%.2f 무기 각이 180° 넘게 건너뜀(오일러 그대로 돌아감)" % (ta, tb))
    # M6 — 키마다 바뀐 관절 묶음 ≥ 4(되풀이는 끝 → 처음 포함, 한 번은 대기 자세에서 출발)
    prev = keys[-1][2] if loop else stance
    for i, (t, _, P) in enumerate(keys):
        g = groups_changed(prev, P)
        if not (i == 0 and not loop and not g) and len(g) < 4:
            fail(name, "키 %d(t=%.2f) 바뀐 관절 %d 개 %s (M6 ≥ 4)" % (i, t, len(g), g))
        prev = P
    # M1 — 고른 간격 셋
    ts = times + ([dur + times[0], dur + times[1]] if loop and len(times) > 1 else [])
    for a, b, c in zip(ts, ts[1:], ts[2:]):
        if b - a > 1e-3 and abs((c - b) - (b - a)) < 0.04 * (b - a):
            fail(name, "키 %.2f·%.2f·%.2f 간격이 고름(M1)" % (a, b, c))
    return comp


def size_of(m):
    keys = m.get("Keys", [])
    arm = max([k[c][3] for k in keys for c in ("RUp", "LUp") if c in k and len(k[c]) > 3] or [0])
    leg = max([k[c][3] for k in keys for c in ("RThigh", "LThigh") if c in k and len(k[c]) > 3] or [0])
    z = max([-k["Root"][2] for k in keys if "Root" in k] or [0])
    return arm, leg, z


def main():
    subprocess.run([LUNE, "run", "tools/combat/export_motions.luau"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    s = json.load(open(os.path.join(COMBAT, "out", "motions.json"), encoding="utf-8"))["Duelist"]
    f = s["Field"]
    stance = pv.compile_motion({"Keys": [f["Stance"]]})[0][0][2]
    rows = []
    for name in ["Idle", "Walk", "Run", "Jump", "Fall", "Land", "Sit"]:
        m = f[name]
        check_motion(name, m, stance, m.get("Speed"))
        rows.append((name, m))
    for i, m in enumerate(f["Combo"]):
        check_motion("Combo.%d" % (i + 1), m, stance)
        rows.append(("Combo.%d" % (i + 1), m))
    for i in range(len(f.get("Fidgets", []))):
        m = pv.pick(f, "Fidgets.%d" % (i + 1))
        check_motion("Fidgets.%d" % (i + 1), m, stance)
        rows.append(("Fidgets.%d" % (i + 1), m))
    # 콤보 사건·창
    for i, m in enumerate(f["Combo"]):
        nm = "Combo.%d" % (i + 1)
        hits = [e["t"] for e in m.get("Events", []) if e.get("k") == "Hit"]
        if len(hits) != 1:
            fail(nm, "Hit 사건이 %d 개(1 개여야)" % len(hits))
            continue
        win = m.get("Window")
        if i < len(f["Combo"]) - 1:
            if not (win and hits[0] < win[0] < win[1] <= m["Duration"] + 1e-6):
                fail(nm, "입력 창 %s 가 Hit %.2f 뒤·길이 %.2f 안이 아님" % (win, hits[0], m["Duration"]))
        elif win:
            fail(nm, "마지막 타에 입력 창이 있음")
        if not (hits[0] <= m.get("Cancel", 0) <= m["Duration"]):
            fail(nm, "끊기 %.2f 가 Hit 와 길이 사이가 아님" % m.get("Cancel", -1))
    # M4 크기 순서
    sizes = [size_of(m) for m in f["Combo"]]
    pb = size_of(s.get("Skills", {}).get("PointBlank", {}))
    pb = (pb[0] or 1.0, pb[1] or 1.0, pb[2])  # 필살이 아직 옛 규칙(늘이기 0)이면 사양의 필살 = 1.0
    for j, label in enumerate(("윗팔 늘이기", "허벅지 늘이기", "Root 앞 이동")):
        seq = [x[j] for x in sizes]
        if not all(a <= b for a, b in zip(seq, seq[1:])):
            fail("M4", "콤보 %s 가 1<2<3 이 아님 %s" % (label, seq))
        if seq[-1] >= pb[j]:
            fail("M4", "3타 %s %.2f 가 필살 PointBlank %.2f 보다 작지 않음" % (label, seq[-1], pb[j]))
    # 박 주석
    text = open(SRC, encoding="utf-8").read()
    for ln, line in enumerate(text.split("\n"), 1):
        if re.match(r"\s*\{ t = ", line) and "k = " not in line and not re.search(r"-- \[(약|중|강)\]", line):
            fail("M1", "%d 줄 키에 [약]/[중]/[강] 주석이 없음" % ln)
    if "\r" in text:
        fail("LF", "줄 끝이 CRLF")
    # 표
    print("%-10s %6s %-5s %s" % ("모션", "길이", "되풀이", "키 시각"))
    for name, m in rows:
        print("%-10s %6.3f %-5s %s" % (name, m["Duration"], "예" if m.get("Loop") else "", " ".join("%.3g" % k.get("t", 0) for k in m["Keys"])))
    print("콤보 크기(윗팔·허벅지·Root 앞) %s / 필살 %s" % (sizes, pb))
    if fails:
        print("\n실패 %d" % len(fails))
        print("\n".join(fails))
        sys.exit(1)
    print("\n점검 통과")


if __name__ == "__main__":
    main()
