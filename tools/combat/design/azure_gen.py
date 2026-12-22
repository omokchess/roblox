"""청의 검사 모션 파일(src/shared/Combat/Motions/AzureBlade.luau)을 통째로 만든다(2026-10-25, 조건부 획득 직업).
자세 값 = azure_poses.py(posecalc — 꽂힌 자세는 키마다 칼을 검집 안에 넣고, 뽑은 자세는 오른손 하나로 쥔 날 방향).
키마다 칼(W)·검집(O) 회전을 앞 키에 가장 가까운 표기로 감아 적어(twohand.near) 키 사이가 늘 최단 호로 돈다.
덮어쓰는 것은 Root·Torso·Head·다리뿐 — 팔을 바꾸면 칼이 검집에서 빠지므로 팔은 늘 자세 표 그대로 쓴다.
2026-12-22 사용자 손 모션 스타일로 전부 다시(회사/지시/청의검사_모션_2.md): 박자 값은 아래 STYLE, 자세 크기는 azure_poses 의 같은 줄.
키 줄 = (시각, 곡선, 자세[, 덮을 것][, "[약]/[중]/[강]"]) — 박은 생성 파일의 키 줄 끝 주석으로 나간다.
쓰는 법: python tools/combat/design/azure_gen.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import azure_poses as A  # noqa: E402
from twohand import angles, f, near, to_angles  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "AzureBlade.luau")
POSES, NOTES = A.POSES, A.NOTES

# ── STYLE: 사용자 손 모션(Eclipse 저장본)에서 잰 박자 — 회사/모션_리워크/사용자_모션_스타일.md 9절 ──
# 자세 크기(대기 들숨 0.06·4° · 피격 접힘 +11 · 회피 0.6·30°·36°)는 azure_poses.py 의 IDLE_*·HIT_*·DODGE_*.
EASE = "quadInOut"  # 2절: 손 키 1,599개 중 94% 가 베지어 (.42, 0, .58, 1) — quadInOut 과 최대 차 0.012. 키마다 이것(달리기·순간이동 키만 linear, 멈추지 않고 지나가는 키는 quadIn → quadOut)
STRIKE = 0.08  # 5절: 센 박 = 짧은 키 간격(0.05~0.1, 중앙 0.08) — 곡선(expoOut)이 아니라 간격으로 세게
AFTER = 0.1  # 5절: 센 박 뒤 버팀(중앙 0.07, 0~0.37)
REST = 0.3  # 5절: 예비 안 멈춤 하나(중앙 0.31) — "모았다 → 멈칫 → 더 모았다"
IDLE_LEN, IDLE_IN = 4.25, 1.9  # 3절: 대기 4.25초(4.0~4.5) 숨 하나 — 들숨 끝 1.9 · 날숨 2.35, 키에서 빠르기 0
HELD_LEN, HELD_ROLL, HELD_SHIFT = 4.0, 6, 0.25  # 3절: 들림 = 좌우 시계추(옆 기울기 폭 10~17 → ±6° · 좌우 ±0.2~0.4), 키 2초 간격
HIT_IN, HIT_PEAK, HIT_LEN = 0.083, 0.33, 0.75  # 4절: 5프레임에 맞고 · 0.33초에 가장 멀리 · 0.75초 끝
DODGE_IN, DODGE_HOLD, DODGE_LEN = 0.1, 0.32, 1.0  # 4절: 0.1초에 비켜서 0.12~0.4 버티고 1.0초에 돌아옴
DROP_TOUCH, DROP_DEEP, DROP_SINK, DROP_LEN = 0.1, 0.45, 0.5, 1.0  # 4절: 0.1 닿음 · 0.45 가장 깊이(0.5 가라앉음) · 1.0 끝
BREATH_LEN, BREATH_GAP = 3.0, 1.0  # 8절: 호흡 2 넷 중앙 3.0초, 키 1초 간격
E = EASE


def r(t):
    return round(t, 3)


KEYS = ["Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg", "W", "O"]
ORDER = ["STANCE", "INHALE", "THUMB", "CROUCH", "DRAW1", "DRAW2", "DRAW3", "OUT", "KESA", "RISE", "DRAWCUT", "CUTDOWN", "SWEEP", "ZAN", "CHIBURI", "NOTO",
         "PEEK", "FLICK", "LIFT", "STRIKE", "BLOCK", "RECOIL", "STEPBACK", "HANG", "LAND", "BOW", "SLASHR", "SKYRISE", "SIDEKESA", "BACKSWEEP", "FOOTLIFT", "FOOTDOWN", "SET", "RUNOFF", "RUNOFF2", "RAISE"]
# 이펙트가 쓰는 자세(잔상 — Fx/AzureBlade 의 Ghost)
GHOST_POSES = ["STANCE", "DRAW1", "DRAW2", "DRAWCUT", "RISE", "CUTDOWN", "KESA", "SWEEP", "OUT", "SLASHR", "NOTO", "ZAN", "SKYRISE", "SIDEKESA", "BACKSWEEP"]
ARMS = {"RArm", "LArm", "W", "O"}


# MotionMath.Ease 와 같은 곡선(중간 키의 진행도를 원래 키의 곡선으로 매긴다)
def _ease(name, x):
    c1 = 1.70158
    table = {
        None: lambda x: -(math.cos(math.pi * x) - 1) / 2,
        "linear": lambda x: x,
        "sineIn": lambda x: 1 - math.cos(x * math.pi / 2),
        "sineOut": lambda x: math.sin(x * math.pi / 2),
        "sineInOut": lambda x: -(math.cos(math.pi * x) - 1) / 2,
        "quadIn": lambda x: x * x,
        "quadOut": lambda x: 1 - (1 - x) ** 2,
        "quadInOut": lambda x: 2 * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 2 / 2,
        "cubicIn": lambda x: x ** 3,
        "cubicOut": lambda x: 1 - (1 - x) ** 3,
        "quartOut": lambda x: 1 - (1 - x) ** 4,
        "cubicInOut": lambda x: 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2,
        "expoOut": lambda x: 1.0 if x >= 1 else 1 - 2 ** (-10 * x),
        "expoIn": lambda x: 0.0 if x <= 0 else 2 ** (10 * x - 10),
        "backOut": lambda x: 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2,
    }
    return table[name](x)


def _quat(R):
    t = R[0][0] + R[1][1] + R[2][2]
    if t > 0:
        s4 = math.sqrt(t + 1) * 2
        return ((R[2][1] - R[1][2]) / s4, (R[0][2] - R[2][0]) / s4, (R[1][0] - R[0][1]) / s4, s4 / 4)
    i = max(range(3), key=lambda k: R[k][k])
    j, k = (i + 1) % 3, (i + 2) % 3
    s4 = math.sqrt(1 + R[i][i] - R[j][j] - R[k][k]) * 2
    q = [0.0, 0.0, 0.0, (R[k][j] - R[j][k]) / s4]
    q[i], q[j], q[k] = s4 / 4, (R[j][i] + R[i][j]) / s4, (R[k][i] + R[i][k]) / s4
    return tuple(q)


def _mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def _slerp6(a, b, u):
    """무기 값 {x,y,z, 숙임,비틀기,기울기}: 자리는 직선, 회전은 최단 호(MotionMath.slerpWeapon 과 같은 뜻)"""
    qa, qb = _quat(angles(*a[3:]).R), _quat(angles(*b[3:]).R)
    d = sum(x * y for x, y in zip(qa, qb))
    if d < 0:
        qb, d = tuple(-x for x in qb), -d
    if d > 0.9995:
        q = tuple(x + (y - x) * u for x, y in zip(qa, qb))
    else:
        th = math.acos(d)
        q = tuple((math.sin((1 - u) * th) * x + math.sin(u * th) * y) / math.sin(th) for x, y in zip(qa, qb))
    n = math.sqrt(sum(x * x for x in q))
    q = tuple(x / n for x in q)
    return tuple(x + (y - x) * u for x, y in zip(a[:3], b[:3])) + tuple(to_angles(_mat(q)))


BODY = ["Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg"]


def _full(name, over):
    P = {k: tuple(v) for k, v in POSES[name].items()}
    P.update({k: tuple(v) for k, v in (over or {}).items()})
    return P


# 칼끝이 검집 입을 막 빠져나온 뽑힘(이만큼 미끄러져야 칼이 검집에서 자유로워진다)
FULL = A.TIP_Y - A.SHEATH_Y + 0.12
# 발도(hilt → drawn)·납도(drawn → hilt)에서 칼이 검집 축을 따라 미끄러지는 몫(진행도) — 나머지 동안 칼이 휘둘러진다
SLIDE = 0.4


def saya_on_sword(P, depth):
    """오른손에 쥔 칼(W)에 검집을 depth 만큼 뽑힌 자리로 씌운다(azure_poses.place_sword 의 거꾸로)"""
    wc = A.weapon_cf(P, "W")
    r, o = A.sword_in_saya(depth)
    R = A.mm(wc.R, A.tr(r))
    A.set_back(P, R, A.sub(wc.p, A.mv(R, o)))


def _tween_mode(a, b):
    ma, mb = A.MODE[a], A.MODE[b]
    # 2026-10-30 사용자: "발도, 납도할 때 검날이 좀 부자연스럽게 들어가(검집을 뚫는다던가)" — 반쯤 뽑힌 자세와 뽑아 든 자세를
    # 곧장 이으면 칼이 검집 벽을 뚫고 휘둘러졌다 → 칼이 검집 축을 따라 끝까지 미끄러져 빠진 뒤(또는 입에 맞춘 뒤) 휘두른다
    if ma == "hilt" and mb == "drawn":
        return "draw"
    if ma == "drawn" and mb == "hilt":
        return "sheathe"
    if ma == "back" and mb == "back":
        return "back"
    if (ma == "carry" or a in A.ON_HILT) and (mb == "carry" or b in A.ON_HILT) and "carry" in (ma, mb):
        return "carry"
    # 뽑는 중(두 손이 칼자루·검집을 쥠) ↔ 뽑는 중 / 칼자루를 잡은 꽂힌 자세
    if "hilt" in (ma, mb) and (ma == "hilt" or a in A.ON_HILT) and (mb == "hilt" or b in A.ON_HILT):
        return "hilt"
    return None


def _between(Pa, Pb, u, mode, da, db, name_a="", name_b=""):
    """두 자세 사이 진행도 u 의 자세 — 몸은 직선으로 잇고 칼·검집은 상태대로 다시 맞춘다"""
    Q = {k: tuple(x + (y - x) * u for x, y in zip(Pa[k], Pb[k])) for k in BODY}
    if mode == "back":
        Q["O"] = tuple(x + (y - x) * u for x, y in zip(Pa["O"], Pb["O"]))
        A.place_sword(Q, da + (db - da) * u)
    elif mode == "hilt":
        # 검집(등 → 두 손 사이)과 뽑힌 길이를 잇고, 오른손은 칼자루에 · 왼손은 (끝 자세가 뽑는 중이면) 검집 입에 다시 맞춘다
        Q["O"] = _slerp6(Pa["O"], Pb["O"], u)
        depth = da + (db - da) * u
        A.place_sword(Q, depth)
        A.grip_hilt(Q, depth)
        if "hilt" in (A.MODE[name_a], A.MODE[name_b]):
            w = u if A.MODE[name_b] == "hilt" else 1 - u
            if w > 0.5:
                Q["LArm"], _ = A.reach(Q, "L", A.saya_point(Q, A.LGRIP_Y), hint=Q["LArm"])
    elif mode in ("draw", "sheathe"):
        # draw: 처음 SLIDE 동안 칼(손 공간 그대로)에서 검집이 축을 따라 FULL 까지 미끄러져 빠지고(왼손이 끌어냄) → 칼이 끝 자세로 휘둘러진다.
        # sheathe: 그 거꾸로 — 칼이 입에 맞춰 오고(검집도 그 자리로) → 마지막 SLIDE 동안 축을 따라 미끄러져 들어간다.
        hilt_p, drawn_p, d0 = (Pa, Pb, da) if mode == "draw" else (Pb, Pa, db)
        w = u if mode == "draw" else 1 - u  # 0 = 뽑는 중 자세 쪽, 1 = 뽑아 든 자세 쪽
        if w <= SLIDE:
            Q["W"] = hilt_p["W"]
            saya_on_sword(Q, d0 + (FULL - d0) * (w / SLIDE))
            Q["LArm"], _ = A.reach(Q, "L", A.saya_point(Q, A.LGRIP_Y), hint=Q["LArm"])
        else:
            # 칼이 빠진 순간(진행도 SLIDE)의 검집·왼팔에서 뽑아 든 자세 쪽으로
            u1 = SLIDE if mode == "draw" else 1 - SLIDE
            Q1 = {k: tuple(x + (y - x) * u1 for x, y in zip(Pa[k], Pb[k])) for k in BODY}
            Q1["W"] = hilt_p["W"]
            saya_on_sword(Q1, FULL)
            Q1["LArm"], _ = A.reach(Q1, "L", A.saya_point(Q1, A.LGRIP_Y), hint=Q1["LArm"])
            v = (w - SLIDE) / (1 - SLIDE)
            Q["W"] = _slerp6(hilt_p["W"], drawn_p["W"], v)
            Q["O"] = _slerp6(Q1["O"], drawn_p["O"], v)
            Q["LArm"] = tuple(x + (y - x) * v for x, y in zip(Q1["LArm"], drawn_p["LArm"]))
    else:
        Q["W"] = _slerp6(Pa["W"], Pb["W"], u)
        A.saya_with_sword(Q)
    return Q


# ── 칼·검집 겹침 검사(2026-10-30 사용자: "발도, 납도할 때 … 검집을 뚫는다", "스탠딩 모션에서도 가끔씩 검날이 검집을 통과") ──
# 키 사이를 재생과 같게(몸 = 직선, 칼·검집 = 자리 직선 + 회전 최단 호) 0.01초마다 짚어, 날 가운데 선 위 점마다 날 단면(반두께·반너비)이
# 검집 겉 상자에 닿았는데 그 안에 다 들어가 있지 않거나(= 날이 검집 겉으로 비어져 나옴) 검집 축과 6° 넘게 어긋나 있으면 센다.
SAYA_Y = (-0.35 * A.K, 3.81 * A.K)
OUTER = (0.075 * A.K, 0.17 * A.K)  # 검집 겉 반폭(두께 x · 너비 z)
BLADE = (0.0325 * A.K, 0.125 * A.K)  # 날 반두께 · 반너비(밑동 0.135 ~ 끝 0.11 의 가운데)
BLADE_Y = [0.6 + i * 0.12 for i in range(44)]
CLIPS = []
CURRENT = [""]


def _dsori(y):
    return 2 * 0.34 * max(0.0, y / A.K - 0.44) / (4.01 * 4.01)


def saya_clip(P):
    inv = A.back_cf(P).inv()
    wc = A.weapon_cf(P, "W")
    n = 0
    for y in BLADE_Y:
        q = inv.pt(wc.pt((0, y, A.sori(y))))
        if not (SAYA_Y[0] < q[1] < SAYA_Y[1]):
            continue
        ax, az = abs(q[0]), abs(q[2] - (A.sori(q[1] + A.SHEATH_Y) - A.sori(A.SHEATH_Y)))
        if ax >= OUTER[0] + BLADE[0] or az >= OUTER[1] + BLADE[1]:
            continue  # 닿지 않음
        d = A.norm(A.mv(inv.R, A.mv(wc.R, (0, 1, _dsori(y)))))
        t = A.norm((0, 1, _dsori(q[1] + A.SHEATH_Y)))
        inside = ax + BLADE[0] <= OUTER[0] and az + BLADE[1] <= OUTER[1]
        if not inside or sum(x * y for x, y in zip(d, t)) < math.cos(math.radians(6)):
            n += 1
    return n


def _blend(Pa, Pb, u):
    """재생과 같은 키 사이 자세: 몸 = 직선, 칼·검집 = 자리 직선 + 회전 최단 호"""
    Q = {k: tuple(x + (y - x) * u for x, y in zip(Pa[k], Pb[k])) for k in BODY}
    Q["W"], Q["O"] = _slerp6(Pa["W"], Pb["W"], u), _slerp6(Pa["O"], Pb["O"], u)
    return Q


def _check(out):
    """keys() 가 만든 키 줄(중간 키 포함)을 0.01초마다 짚어 겹침을 CLIPS 에 적는다"""
    full = [(t, name, _full(name, over)) for t, _, name, over in out]
    for (t0, a, Pa), (t1, b, Pb) in zip(full, full[1:]):
        steps = max(2, math.ceil((t1 - t0) / 0.01))
        worst = 0
        for j in range(steps + 1):
            worst = max(worst, saya_clip(_blend(Pa, Pb, j / steps)))
        if worst:
            CLIPS.append(f"{CURRENT[0]:14s} {t0:5.2f}~{t1:5.2f}  {a} -> {b}  겹친 점 {worst}")


def keys(spec):
    """키 줄들. 칼 상태가 이어지는 두 키 사이(등↔등, 칼자루를 잡은 채 등↔검집째 들기)는 0.05초마다 중간 키를 넣어
    키마다 칼·검집을 정확히 다시 맞춘다(키 사이 보간만으로는 칼이 검집에서 빠져 따로 날아간다)."""
    items, beats = [], {}
    for item in spec:
        t, e, name = r(item[0]), item[1], item[2]
        over = next((dict(x) for x in item[3:] if isinstance(x, dict)), {})
        # 박 주석(2026-12-21 지시: 키 줄마다 [약]/[중]/[강]) — 키 사이에 넣는 중간 키도 그 키의 박을 따른다
        beats[t] = next((x for x in item[3:] if isinstance(x, str)), "[약]")  # 안 적은 키(시작 자세 · 숨은 버팀)는 여린 박
        assert not (ARMS & set(over)), "팔·무기는 덮어쓰지 않는다(칼이 검집에서 빠진다): " + name
        items.append((t, e, name, over))
    out = []
    for i, (t, e, name, over) in enumerate(items):
        if i > 0:
            t0, _, prev_name, prev_over = items[i - 1]
            mode = _tween_mode(prev_name, name)
            Pa, Pb = _full(prev_name, prev_over), _full(name, over)
            da, db = A.DEPTH.get(prev_name, 0.0), A.DEPTH.get(name, 0.0)
            # 등에 꽂힌 채 오른팔·검집이 그대로면(몸통·머리·다리만 움직임) 칼은 몸통과 함께 검집 안에 머문다 — 중간 키가 필요 없다
            if mode == "back" and da == db and all(Pa[k] == Pb[k] for k in ("RArm", "O")):
                mode = None
            if mode:
                n = max(8 if mode in ("draw", "sheathe") else 2, math.ceil((t - t0) / 0.05 - 1e-9))

                def exact(tau, t0=t0, t=t, e=e, Pa=Pa, Pb=Pb, mode=mode, da=da, db=db, a=prev_name, b=name):
                    return _between(Pa, Pb, _ease(e, (tau - t0) / (t - t0)), mode, da, db, a, b)

                # 중간 키: 0.05초 간격 → 이웃 둘을 재생처럼 직선으로 이었을 때 칼이 검집 겉으로 비어져 나오면(saya_clip) 가운데에 키를 더 넣는다.
                # (칼은 오른손에 붙어 있어 손이 크게 움직이는 사이에선 0.05초 간격으로는 등에 꽂힌 칼이 검집 밖으로 흔들렸다 —
                #  2026-10-30 사용자: "스탠딩 모션에서도 가끔씩 검날이 검집을 통과")
                taus = [t0 + (t - t0) * j / n for j in range(n + 1)]
                poses = [Pa] + [exact(x) for x in taus[1:-1]] + [Pb]
                k = 0
                while k < len(taus) - 1:
                    if taus[k + 1] - taus[k] > 0.003 and any(saya_clip(_blend(poses[k], poses[k + 1], f)) for f in (0.17, 0.33, 0.5, 0.67, 0.83)):
                        m = (taus[k] + taus[k + 1]) / 2
                        taus.insert(k + 1, m)
                        poses.insert(k + 1, exact(m))
                    else:
                        k += 1
                for tau, Q in zip(taus[1:-1], poses[1:-1]):
                    out.append((round(tau, 3), "linear", name, Q))
                    beats.setdefault(round(tau, 3), beats[t])
                e = "linear"
        out.append((t, e, name, over))
    _check(out)
    lines, prev = [], {}
    for t, e, name, over in out:
        beat = ("  -- " + beats[t]) if beats.get(t) else ""
        over = dict(over)
        for slot in ("W", "O"):
            v = tuple(over.get(slot, POSES[name][slot]))
            if slot in prev:
                v = near(v, prev[slot])
            prev[slot] = v
            if tuple(round(x, 1) for x in v) != tuple(round(x, 1) for x in POSES[name][slot]):
                over[slot] = v
            else:
                over.pop(slot, None)
        for k in list(over):
            if k not in ("W", "O") and tuple(round(x, 2) for x in over[k]) == tuple(round(x, 2) for x in POSES[name][k]):
                del over[k]
        es = "nil" if e is None else '"%s"' % e
        if over:
            body = ", ".join("%s = %s" % (k, f(v)) for k, v in over.items())
            lines.append("\t\t\t\tK(%s, %s, %s, { %s }),%s" % (t, es, name, body, beat))
        else:
            lines.append("\t\t\t\tK(%s, %s, %s),%s" % (t, es, name, beat))
    return "\n".join(lines)


def keys_named(name, spec):
    CURRENT[0] = name
    return keys(spec)


def motion(name, comment, duration, spec, events, extra="", indent=2):
    CURRENT[0] = name
    tab = "\t" * indent
    body = keys(spec)
    if indent == 1:
        body = "\n".join(line[1:] for line in body.split("\n"))
    ev = "\n".join(tab + "\t\t" + e + "," for e in events)
    return (
        f"{tab}-- {comment}\n{tab}{name} = {{\n{tab}\tDuration = {duration},\n{extra}{tab}\tKeys = {{\n{body}\n{tab}\t}},\n"
        + (f"{tab}\tEvents = {{\n{ev}\n{tab}\t}},\n" if events else "")
        + f"{tab}}},\n"
    )


head = '''--!strict
--[[
	청의 검사 — 자기 키만 한 대태도를 등에 메고 다니는 방랑 검사. (2026-10-25, 조건부 획득 직업)

	성격: 말없고 느긋하다. 대태도를 등에 비스듬히 메고(칼자루가 오른 어깨 위) 무릎을 굽혀 적을 노려보다가 뽑아 벤다.
	2026-12-22 사용자 손 모션(Eclipse 저장본) 스타일로 모든 모션을 다시 짰다(회사/모션_리워크/사용자_모션_스타일.md):
	  · 곡선은 키마다 quadInOut(사용자 키 94% 가 같은 베지어) — 키에서 빠르기가 0 으로 닿았다 떠난다.
	  · 스킬 = 약중강중약: 길고 느린 모음(사이사이 멈칫 0.3초) → 센 박은 곡선이 아니라 짧은 키 간격 0.08초 → 버팀 0.1초 → 빠른 납도.
	  · 반응(피격·방어·회피·내려놓임·버릇) = 강약중강약: 한 번에(0.06~0.1초) 들어가 길게 버티다 돌아온다. 피격은 앞으로 접힌다.
	  · 대기 = 숨 하나(4.25초, 들숨 1.9 · 날숨 2.35), 들림 = 좌우 시계추(2초 간격).
	  키 줄 끝 주석의 [강]/[중]/[약]이 그 박이다(중간 키는 다음 키의 박을 따른다).
	연출 흐름(사용자가 정한 것)은 그대로:
	  · 천천히 뽑기 — 오른손은 칼자루를, 왼손은 검집 입을 쥐고 두 팔을 벌려 검집을 등에서 끌어낸다(DRAW1~3).
	  · 진 발도술(2026-10-30) — 등에서 뽑아 강하게 세로로 내리베어 검기를 날린다(선이 따라감) → 검기가 대상 행 전체를 1타 → 꽂을 때 선이 2타.
	  · 발도술의 절정 — 반쯤 뽑다 "챙" 멈춤(빛) → 줄 끝에 이미 벤 자세로 나타남(사용자 그림, ZAN) → 지나간 자리의 검로 →
	    줄 전체를 가르는 칼날이 반짝일 때마다 타격.
	  · 공간의 이해(2026-10-30, 컷신) — 발 확대·내딛기 → 달리기 준비(칼자루) → 사라져 보이지 않게 블링크 17번(무작위 자리·잔상·검흔,
	    카메라는 오른쪽 위로 올라 적 진영을 점점 빠르게 돈다) → 제자리에 나타나 꽂으면 흑백 → 검흔 17개가 하나씩 터지는 17연타.
	    (시각은 카메라 연출에 묶여 그대로 — 곡선·박만 새 스타일)
	칼은 오른팔에 붙어 있어, 등에 꽂힌 자세에서는 키마다 칼을 검집 안에 넣어 두고(azure_poses.place_sword) 칼자루를 잡을 때는
	오른팔을 칼자루에 정확히 닿게 구한다(grip_hilt). 이펙트는 Fx/AzureBlade, 잔상 자세는 아래 Poses.
	무기 종류: Odachi (WeaponDefinitions.Odachi). 오른손 = 칼(W), 등 = 검집(O, 몸통 공간).
	수치: tools/combat/design/azure_poses.py · 이 파일은 tools/combat/design/azure_gen.py 가 만든다. 손으로 고치지 말 것.
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

'''


def root_of(name, dx=0.0, dy=0.0, dz=0.0, dry=0.0, drz=0.0):
    """자세 name 의 Root 를 조금 옮긴 덮을 것"""
    x, y, z, a, b, c = POSES[name]["Root"]
    return (r(x + dx), r(y + dy), r(z + dz), a, r(b + dry), r(c + drz))


def _drift(name, dy=-0.04, dz=-0.02, dry=-2):
    """센 박 뒤 버티기: 그 자세에서 조금 더 가라앉고 비튼다(무게가 앞으로 쏠린다 — M6-1)"""
    return {"Root": root_of(name, dy=dy, dz=dz, dry=dry)}


def sheathe(t, settle=0.35):
    """뽑은 칼을 털고 등 검집에 꽂는 꼬리. 사용자 풀림은 0.15초(9%)지만 청의 검사는 칼을 꽂아야 대기로 이어진다
    (꽂지 않고 섞어 돌아가면 칼·검집이 따로 논다) → 털기[중] · 날을 앞으로 돌려[중] · 검집 입에 맞춰 멈칫[약] · 딸깍[강] · 버팀[약] · 숨[약].
    (전엔 어깨 위(OUT)를 거쳤다 — 검집 끝이 땅속 1.3 까지 내려갔다 → SWEEP 을 거치면 칼끝·검집 끝이 다 땅 위에 남는다)
    t = 털기 시작. 돌려주는 것: (키들, 딸깍 시각, 끝 시각)"""
    a = r(t + 0.22)
    b = r(a + 0.12)
    c = r(b + 0.1)
    click = r(c + 0.14)
    end = r(click + AFTER + settle)
    return [(a, E, "CHIBURI", "[중]"), (b, "quadIn", "SWEEP", "[중]"), (c, "quadOut", "DRAW3", "[약]"), (click, E, "NOTO", "[강]"),
            (r(click + AFTER), E, "NOTO", "[약]"), (end, E, "STANCE", "[약]")], click, end


lines = []
for name in ORDER:
    q = POSES[name]
    lines.append("-- %s\nlocal %s = { %s }" % (NOTES[name], name, ", ".join("%s = %s" % (k, f(q[k])) for k in KEYS)))
text = head + "\n".join(lines) + "\n\nreturn {\n\tStance = STANCE,\n"
text += "\t-- 잔상이 쓰는 자세(Fx/AzureBlade)\n\tPoses = { " + ", ".join("%s = %s" % (n, n) for n in GHOST_POSES) + " },\n\n"

# 대기: 숨 하나 — 들숨에 가슴이 펴지며 조금 떠오르고 두 팔이 몸에서 벌어진다(INHALE), 날숨에 돌아온다. 키에서 빠르기 0(사용자 대기와 같다)
text += motion("Idle", "대기: 낮고 고요한 숨 하나 — 들숨[중] · 날숨[약] (4.25초, 키에서 멈칫)", IDLE_LEN,
               [(0, None, "STANCE", "[약]"), (IDLE_IN, E, "INHALE", "[중]"), (IDLE_LEN, E, "STANCE", "[약]")],
               [], "\t\tLoop = true,\n", 1) + "\n"

fidget = [(0, None, "STANCE"), (0.12, E, "THUMB", "[강]"), (0.45, E, "THUMB", "[약]"), (0.95, E, "THUMB", {"Head": (4, -30, 0)}, "[중]"),
          (1.25, E, "THUMB", "[약]"), (r(1.25 + STRIKE), E, "NOTO", "[강]"), (1.85, E, "STANCE", "[약]")]
text += '''	-- 버릇(가끔) 강약중강약: 칼자루를 낚아채 한 치 들썩[강] · 멈칫[약] · 천천히 고개를 돌려 날빛을 보고[중] · 되돌려[약] · 딸깍[강] · 숨을 놓는다[약]
	Fidgets = {
		{
			Duration = 1.85,
			BlendIn = 0.2,
			BlendOut = 0.3,
			Keys = {
''' + "\n".join("\t" + line for line in keys_named("Fidget", fidget).split("\n")) + '''
			},
			Events = {
				{ t = 0.12, k = "Fx", n = "Glint" },
				{ t = %s, k = "Fx", n = "Click" },
			},
		},
	},

''' % r(1.25 + STRIKE)

# 들림: 좌우 시계추 — 몸 가운데가 왼쪽으로 가면 위(잡힌 곳)는 그대로라 오른쪽으로 기운다
hang_l = {"Root": root_of("HANG", dx=-HELD_SHIFT, drz=-HELD_ROLL)}
hang_r = {"Root": root_of("HANG", dx=HELD_SHIFT, drz=HELD_ROLL)}
text += motion("Held", "들림: 칼을 꽂은 채 꼿꼿이 매달려 좌우로 천천히 시계추처럼 흔들린다(버둥대지 않음) — 왼[약] · 오른[중]", HELD_LEN,
               [(0, None, "HANG", hang_l, "[약]"), (HELD_LEN / 2, E, "HANG", hang_r, "[중]"), (HELD_LEN, E, "HANG", hang_l, "[약]")],
               [], "\t\tLoop = true,\n", 1)
text += "\n" + motion("Drop", "내려놓임 강약중: 툭 내려서고[강] · 무릎으로 받아 깊이 가라앉았다[약] · 이아이 자세로[중]", DROP_LEN,
                      [(0, None, "HANG"), (DROP_TOUCH, E, "LAND", "[강]"),
                       (DROP_DEEP, E, "LAND", {"Root": root_of("STANCE", dy=-DROP_SINK), "Torso": (-16, 0, 0), "RLeg": (40, 0, -4), "LLeg": (-38, 0, 5)}, "[약]"),
                       (DROP_LEN, E, "STANCE", "[중]")],
                      ['{ t = %s, k = "Fx", n = "Touchdown" }' % DROP_TOUCH], "\t\tBlendIn = 0.03,\n", 1)
text += "\n" + motion("Hit", "피격 강약중: 배를 맞은 듯 확 앞으로 접히고[강] · 더 접히며 밀려나다[약] · 자세를 되잡는다[중]", HIT_LEN,
                      [(0, None, "STANCE"), (HIT_IN, E, "RECOIL", "[강]"),
                       (HIT_PEAK, E, "RECOIL", {"Root": root_of("RECOIL", dy=-0.04, dz=0.06, dry=1), "Torso": (-5 - A.HIT_LEAN - 3, 4, 0), "RLeg": (24, 0, -4), "LLeg": (-18, 0, 5)}, "[약]"),
                       (HIT_LEN, E, "STANCE", "[중]")],
                      [], "\t\tBlendIn = 0.02,\n", 1)
text += "\n" + motion("Guard", "방어 강약중강약: 칼자루를 낚아채[중] 검집째 확 들어 막고[강] · 버티고[약] · 등으로 되돌려[중] · 딸깍[강] · 숨[약]", 1.1,
                      [(0, None, "STANCE"), (0.06, E, "CROUCH", "[중]"), (r(0.06 + STRIKE), E, "BLOCK", "[강]"),
                       (0.42, E, "BLOCK", {"Root": (0, -0.34, 0.3, 0, 0, 0)}, "[약]"),
                       (0.68, E, "CROUCH", "[중]"), (r(0.68 + STRIKE), E, "NOTO", "[강]"), (1.1, E, "STANCE", "[약]")],
                      ['{ t = 0.13, k = "Fx", n = "Block" }', '{ t = %s, k = "Fx", n = "Click" }' % r(0.68 + STRIKE)], "\t\tBlendIn = 0.03,\n", 1)
text += "\n" + motion("Dodge", "회피 강약중: 몸을 틀며 낮게 확 비켜서고(선 자리에 잔상)[강] · 미끄러지며 버티다[약] · 돌아온다[중]", DODGE_LEN,
                      [(0, None, "STANCE"), (DODGE_IN, E, "STEPBACK", "[강]"),
                       (r(DODGE_IN + DODGE_HOLD), E, "STEPBACK", {"Root": root_of("STEPBACK", dx=0.1, dy=-0.04, dz=0.1, dry=-2)}, "[약]"),
                       # 곧은 다리가 낮은 몸 밑을 지나며 땅에 잠기지 않게, 먼저 일어서며 발을 모은다(이어지는 한 동작이라 quadIn → quadOut)
                       (0.68, "quadIn", "STEPBACK", {"Root": (0.6, -0.16, 0.45, 0, 6, -4), "Torso": (-8, 0, -11), "Head": (-2, -4, 8), "RLeg": (-22, 0, 3), "LLeg": (10, 0, 2)}, "[중]"),
                       (DODGE_LEN, "quadOut", "STANCE", "[중]")],
                      ['{ t = 0.01, k = "Fx", n = "Afterimage" }'], "\t\tBlendIn = 0.02,\n", 1)

S = []
# 검집 타격(가장 약한 공격 — 작고 빠르게, 리워크 사양 M4): 모아[약] 멈칫[약] 치켜들고[중] 멈칫하며 다가가[약] 내리친다[강]
st = 0.9  # 치켜든 채 멈칫이 끝나 센 박이 시작하는 때(돌진이 여기서 닿는다)
hit = r(st + STRIKE)
back = r(hit + AFTER)
click = r(back + 0.22 + STRIKE)
S.append(motion("ScabbardStrike", "검집 타격 약중강중약: 칼자루를 쥐며 가라앉고[약] · 멈칫[약] · 검집째 치켜들고[중] · 치켜든 채 미끄러져 다가가[약] · 내리꽂는다[강] → 버팀[약] · 등으로 되돌려[중] · 딸깍[강] · 숨[약]", r(click + 0.32),
                [(0, None, "STANCE"), (0.2, E, "CROUCH", "[약]"), (0.4, E, "CROUCH", _drift("CROUCH", dy=-0.05, dz=0, dry=-2), "[약]"),
                 (0.65, E, "LIFT", "[중]"), (st, E, "LIFT", {"Root": (0, -0.1, 0.22, 0, 14, 0), "Torso": (14, 0, 0)}, "[약]"),
                 (hit, E, "STRIKE", "[강]"), (back, E, "STRIKE", {"Root": (0, -0.44, -0.34, 0, -6, 0)}, "[약]"),
                 (r(back + 0.22), E, "CROUCH", "[중]"), (click, E, "NOTO", "[강]"), (r(click + 0.32), E, "STANCE", "[약]")],
                ['{ t = %s, k = "Dash", to = "Target", gap = 6.5, d = 0.2 }' % r(st - 0.2),
                 '{ t = %s, k = "Hit", i = 1, fx = "SheathHit" }' % hit, '{ t = %s, k = "Stop", d = 0.08 }' % r(hit + 0.01),
                 '{ t = %s, k = "Shake", a = 0.35, d = 0.25 }' % r(hit + 0.02), '{ t = %s, k = "Dash", to = "Home", d = 0.3 }' % back,
                 '{ t = %s, k = "Fx", n = "Click" }' % click]))

# 2026-10-30 사용자: "'집중베기' 스킬 사용하고, 적한테 돌진 먼저 한 후에 베게 해줘 …" → 뽑다 만 칼을 쥔 채 대상 앞까지 돌진해 멈춘 뒤
# 마저 뽑아(DRAW3) 벤다(DRAWCUT). "돌진 후에 베면서 두칸 앞으로 나가야" → 베는 순간 잔상을 남기고 두 칸(12) 앞으로 빠르게 지나가며 베고
# (Dash Ahead 0.08초), 다 지나간 뒤 그 길 위에 검흔이 난다. 2026-12-22: 돌진은 '챙' 뒤 멈칫(REST)이 끝나는 때, 마저 뽑기·베기는 센 박 간격 둘.
ching = 0.53
go = r(ching + REST)  # 멈칫이 끝나 돌진
arrive = r(go + 0.12)
cut0 = r(arrive + STRIKE)  # 마저 뽑기 시작 = 두 칸 앞으로 지나감
cut = r(cut0 + STRIKE)  # 벤 끝
tail, click, end = sheathe(r(cut + AFTER))
S.append(motion("FocusCut", "집중 베기([집중력]) — 발도술 셋과 같은 결로 작게: 칼자루를 쥐고[약] 조금 뽑다[약] 챙! 멈추고[강] 숨을 고르다[약] "
                "잔상을 남기고 뽑다 만 칼을 쥔 채 대상 앞까지 돌진해 멈추고[중] 마저 뽑아[중] 두 칸 앞으로 지나가며 한 번에 베면[강] 지나간 길에 작게 기운 검흔이 반짝이며 벤다 → "
                "버티고[약] 털고[중] 딸깍[강] → 잔상을 남기고 제자리로[약]", end,
                [(0, None, "STANCE"), (0.22, E, "CROUCH", "[약]"), (0.47, E, "DRAW1", "[약]"),
                 (ching, E, "DRAW1", {"Root": (0, -0.34, 0.04, 0, 61, 0), "Torso": (-6, 14, 0)}, "[강]"),
                 (go, E, "DRAW1", {"Root": (0, -0.32, 0.02, 0, 60, 0)}, "[약]"),
                 # 돌진(go → arrive): 몸을 앞으로 숙인 채 미끄러져 가 멈춘다
                 (arrive, E, "DRAW1", {"Root": (0, -0.4, -0.12, 0, 58, 0), "Torso": (-14, 12, 0)}, "[중]"),
                 (cut0, E, "DRAW3", "[중]"), (cut, E, "DRAWCUT", "[강]"), (r(cut + AFTER), E, "DRAWCUT", _drift("DRAWCUT"), "[약]")] + tail,
                ['{ t = 0.22, k = "Fx", n = "Glint" }', '{ t = %s, k = "Fx", n = "Ching" }' % r(ching - 0.02), '{ t = %s, k = "Fx", n = "Slip", p = "DRAW1" }' % go,
                 '{ t = %s, k = "Dash", to = "Target", gap = 3.2, d = 0.12, e = "quadOut" }' % go, '{ t = %s, k = "Shake", a = 0.15, d = 0.1 }' % arrive,
                 '{ t = %s, k = "Fx", n = "Slip", p = "DRAW3" }' % cut0, '{ t = %s, k = "Dash", to = "Ahead", dist = 12, d = 0.08, e = "linear" }' % cut0,
                 '{ t = %s, k = "Trail", on = true }' % cut0, '{ t = %s, k = "Trail", on = false }' % r(cut0 + 0.14),
                 '{ t = %s, k = "Fx", n = "Release" }' % r(cut0 + 0.02), '{ t = %s, k = "Fx", n = "SmallCuts" }' % r(cut + 0.01),
                 '{ t = %s, k = "Hit", i = 1, fx = "CutHit" }' % r(cut + 0.02), '{ t = %s, k = "Stop", d = 0.06 }' % r(cut + 0.03),
                 '{ t = %s, k = "Shake", a = 0.3, d = 0.2 }' % r(cut + 0.03),
                 '{ t = %s, k = "Fx", n = "Click" }' % click, '{ t = %s, k = "Fx", n = "Slip", p = "NOTO" }' % r(click + 0.08),
                 '{ t = %s, k = "Dash", to = "Home", d = 0.04, e = "linear" }' % r(click + 0.08)]))

# 진 발도술(2026-10-30 사용자 흐름 그대로): 뽑기 → 치켜들기 → 세로 내리베기로 검기(1타) → 꽂을 때 선이 2타.
# 검기는 Fx.WaveLaunch 가 WAVE_TIME 0.22초에 행 끝까지 날아간다 → 1타는 날린 뒤 0.24초(옛과 같은 간격)
raise_end = 1.48  # 치켜든 채 멈칫이 끝나 내리베기 시작
down = r(raise_end + STRIKE)
tail, click, end = sheathe(r(down + AFTER))
S.append(motion("TrueIaido", "진 발도술: 칼자루를 쥐고[약] 등에서 천천히 뽑다[약] 멈칫[약] 벌려[중] 빠짐[강] → 머리 위로 치켜들어[중] 숨을 멈추고[약] → 강하게 세로로 내리베어[강] "
                "검기를 날린다(선이 따라감) → 버팀[약] → 검기가 대상 행 전체를 벤다(1타) → 털고[중] 딸깍 꽂는 순간 검기를 따라간 선이 다시 벤다(2타)[강]", end,
                [(0, None, "STANCE"), (0.22, E, "CROUCH", "[약]"), (0.5, E, "DRAW1", "[약]"),
                 (0.78, E, "DRAW1", {"Root": (0, -0.34, 0.03, 0, 62, 0), "Torso": (-6, 15, 0)}, "[약]"), (0.95, E, "DRAW3", "[중]"),
                 (r(0.95 + STRIKE), E, "OUT", "[강]"), (1.2, E, "RAISE", "[중]"), (raise_end, E, "RAISE", {"Root": (0, -0.04, 0.14, 0, 2, 0)}, "[약]"),
                 (down, E, "CUTDOWN", "[강]"), (r(down + AFTER), E, "CUTDOWN", _drift("CUTDOWN"), "[약]")] + tail,
                ['{ t = 0.22, k = "Fx", n = "Glint" }', '{ t = 0.36, k = "Fx", n = "DrawGlint" }', '{ t = %s, k = "Fx", n = "Release" }' % r(0.95 + STRIKE - 0.02),
                 '{ t = %s, k = "Trail", on = true }' % raise_end, '{ t = %s, k = "Fx", n = "WaveLaunch" }' % r(down - 0.01),
                 '{ t = %s, k = "Stop", d = 0.05 }' % r(down + 0.01), '{ t = %s, k = "Shake", a = 0.3, d = 0.2 }' % r(down + 0.01),
                 '{ t = %s, k = "Trail", on = false }' % r(down + 0.12), '{ t = %s, k = "Hit", i = 1, fx = "WaveHit" }' % r(down - 0.01 + 0.24),
                 '{ t = %s, k = "Fx", n = "Click" }' % click, '{ t = %s, k = "Hit", i = 2, fx = "LineStrike" }' % r(click + 0.03),
                 '{ t = %s, k = "Stop", d = 0.08 }' % r(click + 0.04), '{ t = %s, k = "Shake", a = 0.45, d = 0.3 }' % r(click + 0.05)]))

# 발도술의 절정(사용자 흐름 그대로): 천천히 뽑다 챙! 멈춤 → 멈칫(REST) → 사라져 줄 끝에 이미 벤 자세(ZAN) → 칼날이 반짝일 때마다 3타.
# 타격 시각은 사라진 때(Vanish)에서 옛과 같은 간격(+0.28 · +0.45 · +0.7). 걸어 돌아가는 Dash Home(0.45초)이 끝난 뒤 모션이 끝나게 숨을 길게
ching = 0.96
vanish = r(ching + 0.32)
tail, click, end = sheathe(2.08, settle=0.5)
S.append(motion("IaidoPeak", "발도술의 절정: 칼자루를 쥐고[약] 천천히 뽑다[약][중] 챙! 멈춰 날에 빛[강] · 숨을 멈추고[약] · 사라져 줄 끝에 이미 벤 자세로(ZAN)[강] · "
                "줄 전체를 가르는 칼날이 반짝일 때마다 타격하며 가라앉는다[약] → 털고[중] 딸깍[강] 돌아온다[약]", end,
                [(0, None, "STANCE"), (0.25, E, "CROUCH", "[약]"), (0.62, E, "DRAW1", "[약]"), (0.9, E, "DRAW2", "[중]"),
                 (ching, E, "DRAW2", {"Root": (0, -0.34, 0.04, 0, 31, 0), "Torso": (-6, 10, 0)}, "[강]"),
                 (vanish, E, "DRAW2", {"Root": (0, -0.32, 0.02, 0, 30, 0)}, "[약]"),
                 # 사라졌다 나타나는 한순간(보이지 않는 사이 — 순간이동이라 linear)
                 (r(vanish + 0.03), "linear", "ZAN", "[강]"), (r(vanish + 0.03 + AFTER), E, "ZAN", "[약]"),
                 (1.93, E, "ZAN", {"Root": (0, -0.98, -0.22, 0, -6, 0)}, "[약]"), (2.08, E, "ZAN", {"Root": (0, -0.96, -0.2, 0, -6, 0)}, "[중]")] + tail,
                ['{ t = 0.25, k = "Fx", n = "Glint" }', '{ t = 0.5, k = "Fx", n = "DrawGlint" }', '{ t = %s, k = "Fx", n = "Ching" }' % r(ching - 0.03),
                 '{ t = 1.12, k = "Fx", n = "DrawGlint" }',
                 '{ t = %s, k = "Fx", n = "Vanish" }' % vanish, '{ t = %s, k = "Dash", to = "Far", straight = true, past = 3, d = 0.04, e = "linear" }' % vanish,
                 '{ t = %s, k = "Fx", n = "PeakPath" }' % r(vanish + 0.07),
                 '{ t = %s, k = "Hit", i = 1, fx = "RowFlash" }' % r(vanish + 0.28), '{ t = %s, k = "Hit", i = 2, fx = "RowFlash" }' % r(vanish + 0.45),
                 '{ t = %s, k = "Hit", i = 3, fx = "RowFlash" }' % r(vanish + 0.7),
                 '{ t = %s, k = "Stop", d = 0.1 }' % r(vanish + 0.71), '{ t = %s, k = "Shake", a = 0.5, d = 0.4 }' % r(vanish + 0.72),
                 '{ t = %s, k = "Fx", n = "Click" }' % click, '{ t = %s, k = "Dash", to = "Home", d = 0.45 }' % r(click + 0.08)]))

# 공간의 이해(2026-10-30 다시 — 컷신): 발을 내딛고(발 확대) 달리기 준비(오른손 칼자루, 카메라 오른쪽 등 뒤) → 박차는 순간 사라진다 →
# 보이지 않는 채로 블링크 17번(간격이 점점 짧아짐 — 자리·잔상 자세·검흔은 Fx 가 무작위로) — 카메라는 오른쪽 위로 천천히 올라 적 진영을 비추고
# 점점 빠르게 한 바퀴 돌다 시전자가 제자리에 나타나는 순간 멈춘다 → 베며 나타나 꽂으면 흑백 → 검흔 17개가 하나씩 터지는 17연타
# 2026-10-30 사용자: "매 동작은 항상 베는 동작 … 검을 들고서 있는 동작은 없애" → 나타나는 자세도 칼을 치켜든 OUT 이 아니라 가로베기 끝(SLASHR)
# 2026-12-22: 시각은 카메라 연출(Fx CamFoot 0.45 · CamShoulder SETTLE 2 · CamOrbit · CamSettle 3)에 묶여 그대로 두고 곡선·박만 새 스타일 —
# 발은 천천히 들어 센 박 간격으로 내딛고, 박차기도 센 박 간격, 달리는 걸음·순간 나타남만 linear
PHANTOMS = 17
# 2026-10-30 사용자: "끌리는 게 못해도 2초는 돼야" — 어깨 너머 카메라가 2초 동안 끌며 멈추도록(Fx.CamShoulder SETTLE) 준비 자세를 H 초 더 버틴다
# (옛: 1.05 에 박차고 1.21 에 사라짐 → 2.35 · 2.51). 그 뒤 시각은 전부 H 만큼 밀린다.
H = 1.3


def h(t):
    return round(t + H, 3)


VANISH, RETURN = h(1.21), h(3.58)
blink_times = [round(h(1.25) + (RETURN - 0.1 - h(1.25)) * (k / PHANTOMS) ** 0.7, 3) for k in range(1, PHANTOMS + 1)]
SHEATHED = round(RETURN + 1.05, 3)  # 딸깍(칼이 다 들어간 순간) — 흑백 · 그 뒤 검흔이 하나씩 터진다
HITS_FROM, HIT_GAP = round(SHEATHED + 0.1, 3), 0.05
LAST_HIT = round(HITS_FROM + HIT_GAP * (PHANTOMS - 1), 3)
STEP = 0.42  # 내딛는 순간(StepDust · 흔들림)
spec = [(0, None, "STANCE"), (r(STEP - STRIKE), E, "FOOTLIFT", "[중]"), (STEP, E, "FOOTDOWN", "[강]"), (0.75, E, "SET", "[중]"),
        # 카메라가 끌며 멈추는 동안 준비 자세로 숨을 고르며 버틴다(조금 가라앉았다가 · 박차기 직전 더 웅크린다)
        (1.6, E, "SET", _drift("SET", dy=-0.03, dz=-0.01, dry=-1), "[약]"), (h(1.05), E, "SET", _drift("SET", dy=-0.07), "[약]"),
        (r(h(1.05) + STRIKE), E, "RUNOFF", "[강]"),
        # 박찬 뒤에도 앞으로 달려 나간다(뿌리를 앞으로 밀며 둘째 걸음 → 다시 첫 걸음) — 둘째 걸음 도중(VANISH)에 사라진다
        (h(1.27), "linear", "RUNOFF2", "[중]"), (h(1.4), "linear", "RUNOFF", {"Root": (0, -0.45, -7.0, 0, 8, 0)}, "[중]"),
        (RETURN - 0.03, "linear", "RUNOFF", {"Root": (0, -0.45, -7.0, 0, 8, 0)}),
        # 2026-10-30 사용자: "블링크 후 납도를 조금 더 천천히" — 벤 끝을 버티다(0.25) 칼을 검집 입에 천천히 맞춰(0.5) 밀어 넣는다(0.3, 딸깍)
        (RETURN, "linear", "SLASHR", "[강]"), (round(RETURN + 0.25, 3), E, "SLASHR", _drift("SLASHR"), "[약]"), 
        # 가로베기 끝에서 검집 입으로 곧장 가면 칼끝이 땅속으로 돈다 → 날을 앞으로 돌려(SWEEP) 멈추지 않고 지나간다(quadIn → quadOut)
        (round(RETURN + 0.52, 3), "quadIn", "SWEEP", "[중]"), (round(RETURN + 0.75, 3), "quadOut", "DRAW3", "[약]"),
        (SHEATHED, E, "NOTO", "[강]"), (round(RETURN + 2.95, 3), E, "STANCE", "[약]")]
# 흔들림(2026-10-30 사용자: "카메라 셰이크를 추가해줘"): 내딛기 · 박차기 · 사라짐 · 블링크마다 작게 · 베며 나타남 · 딸깍 · (17연타는 감독이
# 타격마다 작게 흔든다) · 마지막 임팩트
events = ['{ t = 0, k = "Fx", n = "CamFoot" }', '{ t = %s, k = "Fx", n = "StepDust" }' % STEP, '{ t = %s, k = "Shake", a = 0.18, d = 0.15 }' % STEP,
          '{ t = %s, k = "Shake", a = 0.25, d = 0.2 }' % r(h(1.05) + STRIKE), '{ t = %s, k = "Shake", a = 0.3, d = 0.25 }' % VANISH,
          '{ t = 0.45, k = "Fx", n = "CamShoulder", d = %s }' % round(VANISH - 0.45, 3),
          '{ t = 0.8, k = "Fx", n = "Glint" }', '{ t = %s, k = "Fx", n = "Disappear" }' % VANISH,
          '{ t = %s, k = "Fx", n = "CamOrbit", d = %s }' % (VANISH, round(RETURN - VANISH, 3))]
events += ['{ t = %s, k = "Fx", n = "Phantom" }' % t for t in blink_times]
events += ['{ t = %s, k = "Shake", a = 0.08, d = 0.06 }' % t for t in blink_times]
# 나타나는 순간부터 3초 동안 카메라가 맺음 자리로 끌리며 멈춘다(2026-10-30 사용자: "납도할 때 카메라도 3초 끌리게")
events += ['{ t = %s, k = "Fx", n = "Return" }' % RETURN, '{ t = %s, k = "Shake", a = 0.4, d = 0.25 }' % RETURN,
           '{ t = %s, k = "Fx", n = "CamSettle", d = 3 }' % RETURN,
           '{ t = %s, k = "Fx", n = "CutClick" }' % SHEATHED, '{ t = %s, k = "Shake", a = 0.2, d = 0.15 }' % SHEATHED]
events += ['{ t = %s, k = "Hit", i = %d, fx = "MarkHit" }' % (round(HITS_FROM + HIT_GAP * (k - 1), 3), k) for k in range(1, PHANTOMS + 1)]
# 카메라는 CamOrbit 의 맺음 자리에 머물다가 모션이 끝나면(감독이 Shot 을 놓으며) 전투 카메라로 돌아간다 — 2026-10-30 사용자 "공격이 완전히 종료된 후에"
events += ['{ t = %s, k = "Fx", n = "FinalBreak" }' % round(LAST_HIT + 0.04, 3), '{ t = %s, k = "Stop", d = 0.1 }' % round(LAST_HIT + 0.05, 3),
           '{ t = %s, k = "Shake", a = 0.7, d = 0.5 }' % round(LAST_HIT + 0.06, 3)]
S.append(motion("SpaceCut", "공간의 이해([집중력]) 컷신: 발을 천천히 들어[중] 내딛고(발 확대)[강] 달리기 준비로 칼자루를 쥐고[중] 버티다[약][약] 박차고[강] 달려 나가는 걸음 도중에 사라진다[중] → "
                "보이지 않게 블링크 17번(무작위 자리·잔상·검흔, 점점 빨라짐) → 제자리를 가로로 베며 나타나[강] 버티다[약] 천천히 칼을 검집에 맞춰[약] 밀어 넣으면 "
                "딸깍 흑백[강] → 검흔 17개가 하나씩 파바바박 터지는 17연타 (고정 피해)",
                round(RETURN + 3.05, 3), spec, events))

S.append(motion("Provoke", "도발 중약강약강약: 엄지로 칼을 한 자 밀어내고[중] · 턱을 들어 내려다보다[약] · 왼손 끝을 까딱[강] · 버티고[약] · 딸깍[강] · 숨[약]([집중력])", 1.6,
                [(0, None, "STANCE"), (0.3, E, "PEEK", "[중]"), (0.62, E, "PEEK", {"Head": (18, -20, 6)}, "[약]"), (r(0.62 + STRIKE), E, "FLICK", "[강]"),
                 (0.95, E, "FLICK", {"Head": (14, -24, 2)}, "[약]"), (r(0.95 + STRIKE), E, "NOTO", "[강]"), (1.6, E, "STANCE", "[약]")],
                ['{ t = 0.3, k = "Fx", n = "Glint" }', '{ t = %s, k = "Fx", n = "Taunt" }' % r(0.62 + STRIKE), '{ t = %s, k = "Fx", n = "Click" }' % r(0.95 + STRIKE)]))
S.append(motion("Guard", "가드(스킬) 강약중강약: 칼자루를 낚아채[중] 검집째 확 들어[강] · 오래 버티고[약] · 등으로 되돌려[중] · 딸깍[강] · 숨[약]", 1.35,
                [(0, None, "STANCE"), (0.06, E, "CROUCH", "[중]"), (r(0.06 + STRIKE), E, "BLOCK", "[강]"), (0.75, E, "BLOCK", {"Root": (0, -0.32, 0.26, 0, 0, 0)}, "[약]"),
                 (0.98, E, "CROUCH", "[중]"), (r(0.98 + STRIKE), E, "NOTO", "[강]"), (1.35, E, "STANCE", "[약]")],
                ['{ t = 0.13, k = "Fx", n = "Block" }', '{ t = %s, k = "Fx", n = "Click" }' % r(0.98 + STRIKE)]))
S.append(motion("Meditate", "호흡 약중약: 칼을 꽂은 채 눈을 감고 고개를 숙여 크게 들이쉬고[약] 길게 내쉰 뒤[중] 고개를 든다[약] (사용자 호흡 3초 · 키 1초 간격)", BREATH_LEN,
                [(0, None, "STANCE"), (BREATH_GAP, E, "BOW", {"Root": (0, -0.24, 0, 0, 24, 0), "Torso": (-4, 0, 0), "Head": (-14, -22, 0)}, "[약]"),
                 (2 * BREATH_GAP, E, "BOW", {"Root": (0, -0.34, 0, 0, 24, 0), "Torso": (-12, 0, 0), "Head": (-24, -22, 0)}, "[중]"),
                 (BREATH_LEN, E, "STANCE", "[약]")],
                ['{ t = %s, k = "Fx", n = "Meditate" }' % BREATH_GAP]))
text += "\n\tSkills = {\n" + "\n".join(S) + "\t},\n}\n"
open(OUT, "w", encoding="utf-8", newline="\n").write(text)
print("썼다", os.path.normpath(OUT))
print("칼·검집 겹침:", "없음" if not CLIPS else "\n  " + "\n  ".join(CLIPS))
