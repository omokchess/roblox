"""청의 검사 모션 파일(src/shared/Combat/Motions/AzureBlade.luau)을 통째로 만든다(조건부 획득 직업).
2026-12-23 5판(회사/지시/청의검사_모션_4.md): 자세는 azure_poses.py(디딘 발·쥔 손이 먼저, 무릎·팔꿈치는 숨은 마디가 정함), 여기는 박자·사건·키 사이.
만든 뒤 틈·빈틈·몸통 기울기를 사용자 손 모션의 분포(azure_poses.USER)와 견주고, 위로 넘거나 센 박이 사용자 중앙값보다 작으면 실패(종료 코드 1)로 끝난다.
키 줄 = (시각, 곡선, 바탕 자세 이름[, 자세 값][, "[약]/[중]/[강]"]) — 자세 값은 azure_poses 의 함수에 k(무게 실림)·r(힘 빠짐)을 넣은 것.
키 사이(between): 디딘 발은 땅에 못박고(옮기는 발은 들어서), 팔은 방향으로, 칼은 손을, 꽂힌 검집은 칼을 따라 잇는다. 재생(채널 직선 보간)이 그 길에서
벗어나는 곳에만 중간 키를 넣는다. 만든 뒤 칼·검집 겹침 / 몸 파고듦 / 땅 아래를 0.01~0.02초마다 짚어 알린다.
쓰는 법: python tools/combat/design/azure_gen.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import azure_poses as A  # noqa: E402
from azure_poses import add, dist, norm, scale, sub, tr, mm, mv  # noqa: E402
import posecalc  # noqa: E402
from twohand import HIDDEN, angles, f, lift, near, orient, to_angles, to_orient  # noqa: E402

KEYS = ["Root", "Torso", "Head", "RUp", "RArm", "LUp", "LArm", "RThigh", "RLeg", "LThigh", "LLeg", "W", "O"]
BODY = KEYS[:-2]
ROT = [k for k in BODY if k != "Root"]

# 같은 몸 자세를 되풀이해 푼다(칼·검집 점마다) → 마지막에 푼 몇 개를 기억한다
_solve, _memo = posecalc.solve, {}


def _solved(P):
    key = tuple(P.get(k) for k in BODY)
    if key not in _memo:
        if len(_memo) > 64:
            _memo.clear()
        _memo[key] = _solve(P)
    return _memo[key]


posecalc.solve = A.solve = solve = _solved

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "src", "shared", "Combat", "Motions", "AzureBlade.luau")
POSES, NOTES = A.POSES, A.NOTES

# ── STYLE: 사용자 손 모션(Eclipse 저장본)에서 잰 박자 — 회사/모션_리워크/사용자_모션_스타일.md 9절 ──
E = "quadInOut"  # 2절: 손 키 94% 가 베지어 (.42, 0, .58, 1) — quadInOut 과 최대 차 0.012. 멈추지 않고 지나가는 키는 quadIn → linear → quadOut
STRIKE = 0.08  # 5절: 센 박 = 짧은 키 간격(0.05~0.1) — 곡선이 아니라 간격으로 세게
REST = 0.3  # 5절: 예비 안 멈칫(중앙 0.31)
IDLE_LEN = 4.25  # 3절: 대기 숨 하나
HELD_LEN, HELD_LAG = 4.0, 0.4  # 3절: 들림 = 좌우 시계추 2초 간격. 늘어진 팔다리는 LAG 초 늦게
HIT_IN, HIT_PEAK, HIT_LEN = 0.083, 0.33, 0.75  # 4절: 5프레임에 맞고 · 0.33초에 가장 멀리 · 0.75초 끝
DODGE_IN, DODGE_HOLD, DODGE_LEN = 0.1, 0.32, 1.0
DROP_TOUCH, DROP_DEEP, DROP_LEN = 0.1, 0.45, 1.0
# 후딜레이(지시서 3-4): 마지막 타격 뒤 친 자세로 남는 시간. 앞 1/3 = 무게가 실려 가라앉음, 뒤 2/3 = 힘이 빠지며 팔다리가 끌려옴
STAY = {"ScabbardStrike": 0.4, "FocusCut": 0.45, "TrueIaido": 0.5, "IaidoPeak": 0.65, "SpaceCut": 0.6}


def r(t):
    return round(t, 3)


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


# ── 키 사이 ─────────────────────────────────────────


def _rot(Ra, Rb, u):
    """회전 최단 호"""
    qa, qb = _quat(Ra), _quat(Rb)
    d = sum(x * y for x, y in zip(qa, qb))
    if d < 0:
        qb, d = tuple(-x for x in qb), -d
    if d > 0.9995:
        q = tuple(x + (y - x) * u for x, y in zip(qa, qb))
    else:
        th = math.acos(d)
        q = tuple((math.sin((1 - u) * th) * x + math.sin(u * th) * y) / math.sin(th) for x, y in zip(qa, qb))
    n = math.sqrt(sum(x * x for x in q))
    return _mat(tuple(x / n for x in q))


def _lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


FLOOR = -2.96  # 키 사이 길이 이보다 땅에 잠기면 든다(두 끝 자세가 더 낮으면 거기까지)
LOOSE = []  # 쥔 손이 자루에서 0.45 넘게 떨어지는 곳


def _arm_low(p, R):
    return min(add(p, mv(R, (x, h, z)))[1] for x in (-0.5, 0.5) for z in (-0.5, 0.5) for h in (0, 2))


def _sword_low(o, R):
    return min(add(o, mv(R, (0, y, A.sori(y))))[1] for y in (-1.3, A.TIP_Y))


def _hang_arm(Q, side, e, R, room):
    """팔을 어깨에 단다: 위 가운데 = 어깨 + e(몸통 공간), 회전 R. 틈은 room 안으로 묶는다 → 손 자리"""
    limb = side + "Arm"
    T, sh = A.T_of(Q), A.shoulder_pt(Q, side)
    n = math.sqrt(sum(x * x for x in e))
    if n > room:
        e = scale(e, room / n)
    top = add(sh, mv(T.R, e))
    A.hidden(Q, limb, sh, T.R, top, R)
    return add(top, mv(R, (0, -A.FOREARM, 0)))


def between(Pa, Pb, u):
    """두 자세 사이 진행도 u 의 자세. 발은 디딘 자리를, 팔은 어깨에서 본 자리·방향을 잇는다(틈은 두 자세 사이 값)"""
    a, b = Pa["_"], Pb["_"]
    wa, wb = solve(Pa), solve(Pb)
    ra, rb = Pa["Root"], Pb["Root"]
    Q = {"Root": tuple(_lerp(ra, rb, u)), "RThigh": (0, 0, 0, 0), "LThigh": (0, 0, 0, 0), "_": {}}
    y = ra[1] + lift(Pa) + (rb[1] + lift(Pb) - ra[1] - lift(Pa)) * u
    Q["Root"] = (Q["Root"][0], y) + Q["Root"][2:]
    for k in ("Torso", "Head"):
        Q[k] = tuple(to_orient(_rot(orient(*Pa[k]).R, orient(*Pb[k]).R, u)))
    # 다리: 디딘 자리와 종아리 방향을 잇는다. 같은 자리를 딛고 있으면 미끄러지지 않고, 옮기는 발은 간 만큼 든다
    for side in "RL":
        (xa, za, ha, Ra), (xb, zb, hb, Rb) = a[side + "L"], b[side + "L"]
        far = math.hypot(xb - xa, zb - za)
        m, hop = u, 0.0
        if far > 0.12:  # 한 걸음: 먼저 떼고(0.12) → 옮기고 → 딛는다(0.88)
            m = max(0.0, min(1.0, (u - 0.12) / 0.76))
            m = m * m * (3 - 2 * m)
            hop = min(0.4, 0.15 + 0.2 * far) * max(0.0, math.sin(math.pi * u)) ** 0.6
        A.put_leg(Q, side, _lerp((xa, za), (xb, zb), m), ha + (hb - ha) * u + hop, _rot(Ra, Rb, u))
    T = solve(Q)["Torso"]
    drawn = "drawn" in (a["mode"], b["mode"])
    depth = a["depth"] + (b["depth"] - a["depth"]) * u
    led = a["R"] and b["R"] and not drawn  # 두 자세 다 오른손이 꽂힌 칼을 쥐고 있다 → 손이 칼을, 칼이 검집을 이끈다
    Q["O"] = _slerp6(Pa["O"], Pb["O"], u)
    for side in "RL":
        limb = side + "Arm"
        R = _rot(wa[limb].R, wb[limb].R, u)
        ea, eb = (mv(tr(w["Torso"].R), sub(w[limb].pt((0, 1, 0)), A.shoulder_pt(X, side))) for w, X in ((wa, Pa), (wb, Pb)))
        e = _lerp(ea, eb, u)
        room = A.dist(ea, (0, 0, 0)) * (1 - u) + A.dist(eb, (0, 0, 0)) * u + 0.25  # 쥔 자리를 따라가느라 늘어나는 여유
        ga, gb = a[side], b[side]
        goal = None
        if side == "L" and ga and gb and ga[0] == gb[0]:  # 두 자세 다 왼손이 쥐고 있다 → 쥔 자리를 따라간다
            gy = ga[1] + (gb[1] - ga[1]) * u
            goal = A.saya_point(Q, gy) if ga[0] == "O" else A.wpoint(Q, "W", (0, gy, A.sori(gy)))
        p = _hang_arm(Q, side, e, R, room)
        if goal is None and _arm_low(p, R) < FLOOR:  # 손이 땅을 스치면 팔을 그만큼 든다
            goal = (p[0], p[1] + FLOOR - _arm_low(p, R), p[2])
        if goal is not None:
            sh = A.shoulder_pt(Q, side)
            for _ in range(4):
                R = A.turn_to(R, norm(sub(goal, add(sh, mv(T.R, e)))))
                p = _hang_arm(Q, side, e, R, room)
                slip = sum(x * y for x, y in zip(sub(goal, p), mv(R, (0, -1, 0))))
                e = mv(tr(T.R), add(mv(T.R, e), scale(mv(R, (0, -1, 0)), slip)))
                n = math.sqrt(sum(x * x for x in e))
                e = scale(e, min(1, room / n)) if n > 1e-9 else e
            p = _hang_arm(Q, side, e, R, room)
            if side == "L" and ga and gb and dist(p, goal) > 0.45:
                LOOSE.append((CURRENT[0], round(u, 2), round(dist(p, goal), 2)))
        if side == "R":
            if drawn or led:
                gy = (ga[1] if ga else 0) + ((gb[1] if gb else 0) - (ga[1] if ga else 0)) * u
                if led:  # 칼집은 몸통에서 본 방향을 잇는다
                    Rs = mm(T.R, _rot(mm(tr(wa["Torso"].R), A.back_cf(Pa).R), mm(tr(wb["Torso"].R), A.back_cf(Pb).R), u))
                    Rw = mm(Rs, A.sword_in_saya(depth)[0])
                else:
                    Rw = _rot(A.weapon_cf(Pa, "W").R, A.weapon_cf(Pb, "W").R, u)
                o = sub(p, mv(Rw, (0, gy, A.sori(gy))))
                ca, cb = A.weapon_cf(Pa, "W"), A.weapon_cf(Pb, "W")
                up = min(FLOOR + 0.15, _sword_low(ca.p, ca.R), _sword_low(cb.p, cb.R)) - _sword_low(o, Rw)
                if up > 0:  # 칼끝이 땅을 스치면 손목으로 날 끝을 든다(팔은 그대로)
                    d = mv(Rw, (0, 1, 0))
                    v = max(-0.98, min(0.98, d[1] + up / (A.TIP_Y - gy)))
                    side_ = math.hypot(d[0], d[2]) or 1.0
                    q = (d[0] / side_ * math.sqrt(1 - v * v), v, d[2] / side_ * math.sqrt(1 - v * v))
                    Rw = mm(_swing(d, q), Rw)
                    o = sub(p, mv(Rw, (0, gy, A.sori(gy))))
                Q["W"] = A.aim(Q, "W", Rw, o)
                if led:
                    A.saya_of_sword(Q, depth)
            else:
                A.place_sword(Q, depth)
    return Q


def _swing(a, b):
    """방향 a 를 b 로 옮기는 가장 짧은 회전"""
    return mm(A.turn_to(_base(a), b), tr(_base(a)))


def _base(a):
    return A.frame(scale(a, -1), (0, 0, -1) if abs(a[2]) < 0.8 else (0, 1, 0))


def _near3(v, s):
    """같은 회전의 여러 오일러 표기 중 s 에 가장 가까운 것 → (차, 값)"""
    best = None
    for c in ((v[0], v[1], v[2]), (180 - v[0], v[1] + 180, v[2] + 180)):
        c = tuple(x + 360 * round((y - x) / 360) for x, y in zip(c, s))
        d = max(abs(x - y) for x, y in zip(c, s))
        if best is None or d < best[0]:
            best = (d, c)
    return best


def unwrap(P, ref):
    """보이는 자세는 그대로 두고 채널 값만 앞 키(ref)에 가장 가까운 표기로(채널 직선 보간이 짧은 길로 돌게).
    숨은 마디는 보이지 않아 제 축 둘레로 얼마든 돌려도 되므로(아랫마디가 그만큼 되돌린다) 두 마디가 함께 가장 덜 바뀌는 돌림을 고른다"""
    Q = dict(P)
    for k in ("Torso", "Head"):
        Q[k] = _near3(P[k], ref[k])[1]
    for limb, up in HIDDEN.items():
        S, F = orient(*P[up][:3]).R, orient(*P[limb]).R
        best = None
        for roll in range(-180, 180, 10):
            du, u = _near3(to_orient(mm(S, A.ry(roll))), ref[up])
            dl, v = _near3(to_orient(mm(A.ry(-roll), F)), ref[limb])
            cost = max(du, dl) + 0.3 * (du + dl)
            if best is None or cost < best[0]:
                best = (cost, u, v)
        Q[up], Q[limb] = best[1] + (P[up][3],), best[2]
    for k in ("W", "O"):
        Q[k] = near(P[k], ref[k])
    return Q


def _mats(v):
    """fromOrientation(x, y, z)(도) → 회전 행렬. v: (..., 3)"""
    x, y, z = np.radians(np.moveaxis(v, -1, 0))
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    m = np.array([[cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx], [cx * sz, cx * cz, -sx], [-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx]])
    return np.moveaxis(m, (0, 1), (-2, -1))


def _nears(v, s):
    """_near3 을 표로: v (m, 3) 를 s (n, 3) 마다 가장 가까운 표기로 → (n, m, 3)"""
    c = np.stack([v, np.stack([180 - v[:, 0], v[:, 1] + 180, v[:, 2] + 180], -1)])[:, None]
    s = s[None, :, None]
    c = c + 360 * np.round((s - c) / 360)
    d = np.abs(c - s).max(-1)
    return np.where((d[0] <= d[1])[..., None], c[0], c[1])


def smooth_rolls(poses):
    """키 줄 전체에서 숨은 마디의 돌림을 한꺼번에 고른다(동적 계획): 재생(채널 직선 보간)의 가운데가 두 키의 진짜 가운데에서 벗어나는
    양의 제곱합이 가장 작은 길 — 앞만 보고 고르면 오일러 특이점에 갇혀 한순간 튄다(가드·회피의 휘돌림)"""
    poses = [dict(P) for P in poses]
    rolls = range(-180, 180, 10)
    for limb, up in HIDDEN.items():
        reach = 7.0 if limb == "RArm" else 2.0  # 회전이 1 어긋날 때 끝(오른팔은 칼끝)이 벗어나는 거리
        table, back = [], []
        for P in poses:
            S, F = orient(*P[up][:3]).R, orient(*P[limb]).R
            table.append((np.array([to_orient(mm(S, A.ry(a))) for a in rolls]), np.array([to_orient(mm(A.ry(-a), F)) for a in rolls]),
                          np.array(mv(S, (0, -P[up][3], 0))), np.array(mm(S, F)), P[up][3]))
        cost, U, V = np.zeros(len(rolls)), table[0][0], table[0][1]
        for (_, _, ea, Ra, na), (ub, vb, eb, Rb, nb) in zip(table, table[1:]):
            u, v = _nears(ub, U), _nears(vb, V)
            Sm = _mats((u + U[:, None]) / 2)
            e = -Sm[..., 1] * (na + nb) / 2 - (ea + eb) / 2
            half = np.array(_rot(Ra, Rb, 0.5))
            err = np.linalg.norm(e, axis=-1) + reach * np.linalg.norm(Sm @ _mats((v + V[:, None]) / 2) - half, axis=(-2, -1)) / 1.414
            total = cost[:, None] + err ** 2
            k = total.argmin(0)
            back.append((k, U, V))
            cost, U, V = total.min(0), u[k, range(len(rolls))], v[k, range(len(rolls))]
        k = int(cost.argmin())
        for P, step in zip(reversed(poses), [None] + back[::-1]):
            if step:
                k, U, V = int(step[0][k]), step[1], step[2]
            P[up], P[limb] = tuple(U[k].tolist()) + (P[up][3],), tuple(V[k].tolist())
    return poses


def _blend(Pa, Pb, u):
    """재생과 같은 키 사이 자세: 채널 직선, 칼·검집 = 자리 직선 + 회전 최단 호"""
    Q = {k: _lerp(Pa[k], Pb[k], u) for k in BODY}
    Q["W"], Q["O"] = _slerp6(Pa["W"], Pb["W"], u), _slerp6(Pa["O"], Pb["O"], u)
    return Q


def _points(P):
    w = solve(P)
    pts = [w[k].pt((0, h, 0)) for k in ("Torso", "Head", "RArm", "LArm", "RLeg", "LLeg") for h in (-1, 1)]
    return pts + [A.wpoint(P, "W", (0, h, 0)) for h in (0, A.TIP_Y)] + [A.saya_point(P, h) for h in (0, 4.5)]


def _off(P, Q):
    return max(dist(a, b) for a, b in zip(_points(P), _points(Q)))


# ── 칼·검집 겹침 검사(2026-10-30 사용자: "발도, 납도할 때 … 검집을 뚫는다", "스탠딩 모션에서도 가끔씩 검날이 검집을 통과") ──
# 키 사이를 재생과 같게(몸 = 직선, 칼·검집 = 자리 직선 + 회전 최단 호) 0.01초마다 짚어, 날 가운데 선 위 점마다 날 단면(반두께·반너비)이
# 검집 겉 상자에 닿았는데 그 안에 다 들어가 있지 않거나(= 날이 검집 겉으로 비어져 나옴) 검집 축과 6° 넘게 어긋나 있으면 센다.
SAYA_Y = (-0.35 * A.K, 3.81 * A.K)
OUTER = (0.075 * A.K, 0.17 * A.K)  # 검집 겉 반폭(두께 x · 너비 z)
BLADE = (0.0325 * A.K, 0.125 * A.K)  # 날 반두께 · 반너비(밑동 0.135 ~ 끝 0.11 의 가운데)
BLADE_Y = [0.6 + i * 0.12 for i in range(44)]
CLIPS, DIGS, LOWS, FRAMES = [], [], [], {}
WORST = {}  # 모션마다 (잣대, 센 박인가)의 가장 큰 값
HIDE = {"SpaceCut": (2.51, 4.87)}  # 몸이 보이지 않는 사이(Fx Disappear ~ Return)
BLINK = {"IaidoPeak": (1.28, 1.32)}  # Dash 로 몸째 옮겨지는 순간 — 발이 땅에 붙어 있을 수 없다(발 미끄러짐만 뺀다)
DRAWS = {"FocusCut": (1.03,), "TrueIaido": (1.03,)}  # 긴 칼을 마저 뽑느라 팔을 끝까지 뻗는 순간(때리는 순간은 아님)
STRIKES = {}  # 스킬의 진짜 센 박(때리는 순간) — 딸깍·내딛기 같은 작은 [강] 과 가른다. 이때는 사용자 중앙값보다 커야 한다
GOING = []  # 다른 바탕 자세로 옮겨 가는 사이(키 줄마다 새로)
BAD = []  # 사용자 분포를 벗어난 곳
SLIDES = []  # 발이 땅에 닿은 채 미끄러진 곳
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


ONLY = sys.argv[1:] if __name__ == "__main__" else []  # 모션 이름을 주면 그것만 검사하고 파일은 쓰지 않는다


def _limits(P, t, strong, going=False):
    """틈·빈틈·기울기를 사용자 분포와 견준다: 준비·버팀 자세 ≤ 75%(빈틈은 드문 값이라 95%),
    센 박 둘레 0.15초와 한 자세에서 다른 자세로 옮겨 가는 사이(going) ≤ 95%"""
    name = CURRENT[0]
    if HIDE.get(name, (9, 0))[0] < t < HIDE.get(name, (9, 0))[1]:
        return
    user = A.USER["대기" if name in ("Idle", "Fidget", "Held") else "반응" if name in ("Drop", "Hit", "Dodge") or name == "Guard" else "스킬"]
    hot = any(-0.15 <= t - s <= 0.15 for s in strong)
    struck = any(-0.15 <= t - s <= 0.15 for s in (*STRIKES.get(name, ()), *DRAWS.get(name, ())))
    w = WORST.setdefault(name, {})
    for k, v in A.measure(P).items():
        w[k, hot] = max(w.get((k, hot), 0), v)
        top = user[k][2 if hot or going or k.endswith("Air") or k == "Leg" else 1]  # 정강이를 나란히 두면 숨은 허벅지(틈)가 는다 — 붙어 있는지는 LegAir 가 본다
        if k == "ArmAir" and struck:
            top = A.STRIKE_AIR
        if v > top + A.SLACK[k]:
            BAD.append(f"{name:14s} {t:6.3f} {'센 박' if hot else '보통'} {k} {v:.2f} > {top}")


def _strikes(P, t):
    """센 박의 아래쪽 한도: 그 순간의 다리·팔 틈이 사용자 스킬의 중앙값보다 작으면 밋밋한 것"""
    if t in STRIKES.get(CURRENT[0], ()):
        got = A.measure(P)
        for k in ("Leg", "Arm"):
            if got[k] < A.USER["스킬"][k][0]:
                BAD.append(f"{CURRENT[0]:14s} {t:6.3f} 센 박이 밋밋함 {k} {got[k]:.2f} < {A.USER['스킬'][k][0]}")


def _check(out, strong=()):
    """keys() 가 만든 키 줄(중간 키 포함)을 재생처럼 짚어 칼·검집 겹침 / 칼·검집이 몸에 파고듦 / 땅 아래(−3.15)를 적는다"""
    for (t0, _, a, Pa), (t1, e, b, Pb) in zip(out, out[1:]):
        steps = max(2, math.ceil((t1 - t0) / 0.012))
        clip, dig, low, blow, was = 0, {}, 0.0, 0.0, None
        _strikes(Pb, t1)
        for j in range(steps + 1):
            Q = _blend(Pa, Pb, _ease(e, j / steps))
            t = t0 + (t1 - t0) * j / steps
            _limits(Q, t, strong, any(x < t < y for x, y in GOING))
            clip = max(clip, saya_clip(Q))
            n, y = A.hits(Q)
            for k, v in n.items():
                dig[k] = max(dig.get(k, 0), v)
            low, blow = min(low, y), min(blow, A.body_low(Q))
            w = solve(Q)
            feet = [w[k].pt((0, -1, 0)) for k in ("RLeg", "LLeg")]
            if was and not any(d.get(CURRENT[0], (9, 0))[0] < t1 < d.get(CURRENT[0], (9, 0))[1] for d in (HIDE, BLINK)):
                for p, q, k in zip(was, feet, ("RLeg", "LLeg")):
                    d, up = math.hypot(p[0] - q[0], p[2] - q[2]), q[1] + 3 - 0.5 * (abs(w[k].R[1][0]) + abs(w[k].R[1][2]))
                    if d > 0.04 and up < 0.04:
                        SLIDES.append(f"{CURRENT[0]:14s} {t0:6.3f}~{t1:6.3f}  {a} -> {b}  {k} {d:.2f}")
            was = feet
        where = f"{CURRENT[0]:14s} {t0:6.3f}~{t1:6.3f}  {a} -> {b}"
        if clip:
            CLIPS.append(f"{where}  겹친 점 {clip}")
        dig = {k: v for k, v in dig.items() if v > 1}
        if dig:
            DIGS.append(f"{where}  {dig}")
        if min(low, blow) < -3.15:
            LOWS.append(f"{where}  칼·검집 {low:.2f} 몸 {blow:.2f}")


JUMPS = []  # 재생이 길에서 0.3(스터드) 넘게 튀는 곳
TOL = 0.1  # 재생이 between 의 길에서 이만큼(스터드) 넘게 벗어나면 중간 키를 넣는다


def keys(spec, smooth=False):
    if ONLY and CURRENT[0] not in ONLY:
        return ""
    items, beats = [], {}
    for item in spec:
        t, e, name = r(item[0]), item[1], item[2]
        P = next((x for x in item[3:] if isinstance(x, dict)), POSES[name])
        beats[t] = next((x for x in item[3:] if isinstance(x, str)), "[약]")
        items.append((t, e, name, P))
    out, paths = [items[0]], []
    for (t0, _, _, Pa), (t, e, name, Pb) in zip(items, items[1:]):
        ref, e0 = out[-1][3], e
        end = unwrap(Pb, ref)
        mids = []
        if not smooth and e != "step" and (any(saya_clip(_blend(ref, end, x / 12)) for x in range(1, 12)) or max(_off(between(Pa, Pb, _ease(e, x)), _blend(ref, end, _ease(e, x))) for x in (0.2, 0.35, 0.5, 0.65, 0.8)) > TOL / 2):
            n = max(2, math.ceil((t - t0) / 0.05 - 1e-9))
            taus = [t0 + (t - t0) * j / n for j in range(n + 1)]
            at = lambda x: between(Pa, Pb, _ease(e, (x - t0) / (t - t0)))  # noqa: E731
            poses = [ref] + [at(x) for x in taus[1:-1]] + [Pb]
            k = 0
            while k < len(taus) - 1:
                poses[k + 1] = unwrap(poses[k + 1], poses[k])
                m = (taus[k] + taus[k + 1]) / 2
                gap = taus[k + 1] - taus[k]
                bad = any(saya_clip(_blend(poses[k], poses[k + 1], x)) for x in (0.17, 0.33, 0.5, 0.67, 0.83))
                off = _off(at(m), _blend(poses[k], poses[k + 1], 0.5))
                if gap > 0.026 and off > TOL or gap > 0.006 and off > 0.2 or gap > 0.004 and bad:
                    taus.insert(k + 1, m)
                    poses.insert(k + 1, at(m))
                else:
                    k += 1
            mids = [(r(x), "linear", name, Q) for x, Q in zip(taus[1:-1], poses[1:-1])]
            for m in mids:
                beats.setdefault(m[0], beats[t])
            out += mids
            e, end = "linear", unwrap(Pb, out[-1][3])
        out.append((t, e, name, end))
        if not smooth:
            paths += [(t0, t, lambda x, Pa=Pa, Pb=Pb, e0=e0, t0=t0, t=t: between(Pa, Pb, _ease(e0, (x - t0) / (t - t0))))]
    if not smooth:
        path = lambda m: next(p[2] for p in paths if p[0] - 1e-6 <= m <= p[1] + 1e-6)(m)  # noqa: E731
        for again in range(4):
            out = [x[:3] + (P,) for x, P in zip(out, smooth_rolls([x[3] for x in out]))]
            more = []
            for i in range(len(out) - 1, 0, -1):  # 곡선 한 줄로 가는 사이에 칼이 비어져 나오면 길을 여섯으로 쪼갠다
                a, b = out[i - 1], out[i]
                if b[1] not in ("linear", "step") and any(saya_clip(_blend(a[3], b[3], _ease(b[1], x / 12))) for x in range(1, 12)):
                    add = [round(a[0] + (b[0] - a[0]) * j / 6, 4) for j in range(1, 6)]
                    ref, mids = a[3], []
                    for m in add:
                        ref = unwrap(path(m), ref)
                        mids.append((m, "linear", b[2], ref))
                    out[i:i + 1] = mids + [(b[0], "linear", b[2], unwrap(b[3], ref))]
                    beats.update((m, beats[b[0]]) for m in add)
                    more = ["다시"]
            if more:
                continue
            for a, b in zip(out, out[1:]):  # 칼이 아직 검집 겉으로 비어져 나오거나 칼끝이 길에서 벗어나는 사이엔 키를 하나 더
                if again == 3 or b[0] - a[0] <= 0.002 or b[1] != "linear":
                    continue
                m = (a[0] + b[0]) / 2
                if any(saya_clip(_blend(a[3], b[3], x)) for x in (0.17, 0.33, 0.5, 0.67, 0.83)) or b[0] - a[0] > 0.006 and _off(path(m), _blend(a[3], b[3], 0.5)) > 0.2:
                    m = round((a[0] + b[0]) / 2, 4)
                    more.append((m, "linear", b[2], unwrap(path(m), a[3])))
                    beats[m] = beats[b[0]]
            if not more:
                break
            out = sorted(out + more, key=lambda x: x[0])
        for (x, _, _, P), (y, e, name, Q) in zip(out, out[1:]):
            m = (x + y) / 2
            d = _off(path(m), _blend(P, Q, _ease(e, 0.5)))
            if d > 0.3:
                JUMPS.append(f"{CURRENT[0]:14s} {x:6.3f}~{y:6.3f}  {name}  {d:.2f}")
    GOING[:] = [(x[0] + 0.001, y[0] - 0.001) for x, y in zip(items, items[1:]) if x[2] != y[2]]
    _check(out, [x[0] for x in items if beats[x[0]] == "[강]"])
    FRAMES[CURRENT[0]] = [x[0] for x in items]
    lines = []
    for t, e, name, P in out:
        base = POSES[name]
        over = {k: P[k] for k in KEYS if f(P[k]) != f(base[k])}
        es = "nil" if e is None else '"%s"' % e
        beat = "  -- " + beats[t]
        if over:
            body = ", ".join("%s = %s" % (k, f(v)) for k, v in over.items())
            lines.append("\t\t\t\tK(%s, %s, %s, { %s }),%s" % (t, es, name, body, beat))
        else:
            lines.append("\t\t\t\tK(%s, %s, %s),%s" % (t, es, name, beat))
    return "\n".join(lines)


def motion(name, comment, duration, spec, events, extra="", indent=2):
    CURRENT[0] = name
    tab = "\t" * indent
    body = keys(spec, "Smooth" in extra)
    if indent == 1:
        body = "\n".join(line[1:] for line in body.split("\n"))
    ev = "\n".join(tab + "\t\t" + e + "," for e in events)
    if "BlendOut" not in extra and "Loop" not in extra:
        extra += f"{tab}\tBlendOut = 0.3,\n"
    return (
        f"{tab}-- {comment}\n{tab}{name} = {{\n{tab}\tDuration = {duration},\n{extra}{tab}\tKeys = {{\n{body}\n{tab}\t}},\n"
        + (f"{tab}\tEvents = {{\n{ev}\n{tab}\t}},\n" if events else "")
        + f"{tab}}},\n"
    )


head = '''--!strict
--[[
	청의 검사 — 자기 키만 한 대태도를 왼 허리에 차고 다니는 방랑 검사. (2026-10-25, 조건부 획득 직업)

	성격: 말없고 느긋하다. 검집 입에 왼손을 얹고 오른팔은 늘어뜨린 채 선다.
	2026-12-25 사용자: "검을 저렇게 놓고 있으면, 검집 회수는 어떻게 해?" → 등에서 왼 허리로. 뽑을 땐 왼손이 검집을 뒤로 당기고, 꽂을 땐 왼손이 칼끝을 받는다.
	2026-12-23 5판(회사/지시/청의검사_모션_4.md — 사용자: "너무 떨궈놓지 말라 했지 0으로 만들라 한적은 없어 … 내가 만든 모션들 수치를 보면"):
	  · 잣대 = 사용자가 손으로 짠 다섯 직업의 분포(tools/combat/limb_stats.luau). 보통 순간은 그 75% 안, 센 박만 75~95%.
	  · 앞무릎은 몸통 앞에 붙어 서고(종아리 수직) 뒷무릎은 땅으로 눕는다. 팔꿈치는 허리 옆. 디딘 발은 미끄러지지 않고, 옮길 땐 한 발씩 든다.
	  · 준비 = 팔을 접고 무게를 뒤로 → 센 박 = 한 발 크게 내딛으며 칼 든 팔이 튀어나감 → 무게가 앞무릎 위로 쏠림(M6-1) → 되돌아옴.
	  · 박자는 사용자 손 모션 그대로 — quadInOut, 느린 모음 → 멈칫 0.3초 → 센 박(키 간격 0.08초).
	  · 후딜레이: 마지막 타격 뒤 친 자세로 0.4~0.65초 — 앞 1/3 은 무게가 실려 가라앉고, 뒤 2/3 은 힘이 빠지며 팔이 끌려온다. 그 다음에야 납도.
	  · 대기 = 숨 하나(4.25초), 뜬 두 손은 몸보다 0.3초 늦게 오르내린다. 들림 = 좌우 시계추, 늘어진 팔다리가 늦게 따라온다.
	  키 줄 끝 주석의 [강]/[중]/[약]이 그 박이다(중간 키는 다음 키의 박을 따른다).
	연출 흐름(사용자가 정한 것)은 그대로:
	  · 검집 타격 — 검집째 뽑아 아래에서 위로. 집중 베기 — 뽑다 만 칼로 돌진해 지나가며 짧게 벤다.
	  · 진 발도술 — 허리에서 뽑아 세로로 내리베어 검기(1타) → 꽂을 때 선이 2타.
	  · 발도술의 절정 — 반쯤 뽑다 "챙" 멈춤(떨림 한 번) → 줄 끝에 이미 벤 자세(ZAN) → 검로 → 3타 → 천천히 일어서며 허리에 꽂는다.
	  · 공간의 이해(컷신) — 발 확대·내딛기 → 스프린트 출발 → 블링크 17번 → 제자리에 베며 나타나 꽂으면 흑백 → 17연타. 시각은 카메라에 묶여 그대로.
	칼은 오른팔에 붙어 있어, 허리에 꽂힌 자세에서는 키마다 칼을 검집 안에 넣어 둔다. 이펙트는 Fx/AzureBlade, 잔상 자세는 아래 Poses.
	무기 종류: Odachi (WeaponDefinitions.Odachi). 오른손 = 칼(W), 왼 허리 = 검집(O, 몸통 공간).
	수치: tools/combat/design/azure_poses.py · 이 파일은 tools/combat/design/azure_gen.py 가 만든다. 손으로 고치지 말 것.
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

'''

# 이펙트가 쓰는 자세(잔상 — Fx/AzureBlade 의 Ghost)
GHOST_POSES = ["STANCE", "CHEEK", "BARE", "PROWL", "NOTO", "PASS", "SWEEP", "CLEAVE", "KESA", "RISE", "EMERGE", "SKYRISE", "SIDEKESA", "BACKSWEEP"]
lines = []
for name, q in POSES.items():
    lines.append("-- %s\nlocal %s = { %s }" % (NOTES[name], name, ", ".join("%s = %s" % (k, f(q[k])) for k in KEYS)))
text = head + "\n".join(lines) + "\n\nreturn {\n\tStance = STANCE,\n"
text += "\t-- 잔상이 쓰는 자세(Fx/AzureBlade)\n\tPoses = { " + ", ".join("%s = %s" % (n, n) for n in GHOST_POSES) + " },\n\n"


def hold(base, fn, t, s):
    """후딜레이 두 키(친 순간 t, 남는 시간 s): 앞 1/3 = 무게가 실려 더 가라앉음 · 뒤 2/3 = 힘이 빠지며 끌려옴"""
    return [(r(t + s / 3), "quadOut", base, fn(1), "[약]"), (r(t + s), E, base, fn(0.45, 1), "[약]")]


def sheathe(t, slow=1.0, rest=0.12, up=None):
    """뽑은 칼을 허리에 꽂는 꼬리: 일어서며 칼을 왼쪽으로 눕혀 돌려[중] · 검집 입에 칼끝을 맞춰 멈칫[약] · 밀어 넣어 딸깍[강] · 고개를 숙인 채 버팀[약] · 대기로[약].
    up = 일어서는 자세(친 발 하나는 아직 그 자리 — 두 발을 한꺼번에 옮기지 않는다). 돌려주는 것: (키들, 딸깍 시각, 끝 시각)"""
    a, b = r(t + 0.24 * slow), r(t + 0.42 * slow)
    click = r(b + 0.05 + 0.15 * slow)
    end = r(click + rest + 0.4)
    return [(a, "quadIn", "FLIP", up or POSES["FLIP"], "[중]"), (b, "quadOut", "MOUTH", "[약]"), (r(b + 0.05), E, "MOUTH", "[약]"), (click, E, "NOTO", "[강]"),
            (r(click + rest), "quadOut", "NOTO", A.noto(0.5), "[약]"), (end, E, "STANCE", "[약]")], click, end


# 대기: 들숨 1.5초 · 잠깐 멈춤 · 날숨 · 1.1초 가만히(사용자 대기처럼 멈추는 구간이 있다)
def breath(t):
    up, down = min(1, t / 1.5), min(1, max(0, (t - 1.75) / 1.4))
    return (math.cos(math.pi * down) - math.cos(math.pi * up)) / 2


def pendulum(t):
    return -math.cos(2 * math.pi * t / HELD_LEN)


text += motion("Idle", "대기: 검집 입에 왼손을 얹은 채 숨 하나 — 들숨[중] · 날숨과 멈춤[약] (4.25초). 손과 칼은 몸에 붙어 가만히", IDLE_LEN,
               [(t, None if t == 0 else E, "STANCE", A.stance(breath(t)), "[중]" if 0 < t <= 1.5 else "[약]")
                for t in [0, 0.4, 0.75, 1.1, 1.5, 1.75, 2.1, 2.45, 2.8, 3.15, IDLE_LEN]],
               [], "\t\tLoop = true,\n\t\tSmooth = true,\n", 1) + "\n"

CURRENT[0] = "Fidget"
fidget = [(0, None, "STANCE"), (0.35, E, "GRAB", A.grab(0.12), "[약]"), (0.95, E, "GRAB", A.grab(0.6, (20, -26, 6), -0.24), "[중]"),
          (1.25, E, "GRAB", A.grab(0.65, (22, -28, 8), -0.25), "[약]"), (r(1.25 + STRIKE), E, "GRAB", A.grab(0, (12, -16, 4)), "[강]"), (1.5, E, "GRAB", A.grab(0, (8, -8, 0), -0.26), "[약]"),
          (1.95, E, "STANCE", "[약]")]
text += '''	-- 버릇(가끔) 약중약강약: 쥔 손에 힘이 들어가고[약] · 천천히 한 치 뽑으며 고개를 돌려 날빛을 본다[중] · 버팀[약] · 딸깍[강] · 손을 놓는다[약]
	Fidgets = {
		{
			Duration = 1.95,
			BlendIn = 0.2,
			BlendOut = 0.3,
			Keys = {
''' + keys(fidget) + '''
			},
			Events = {
				{ t = 0.95, k = "Fx", n = "Glint" },
				{ t = %s, k = "Fx", n = "Click" },
			},
		},
	},

''' % r(1.25 + STRIKE)

text += motion("Held", "들림: 뒷덜미를 잡힌 듯 축 늘어져 좌우로 천천히 시계추 — 왼[약] · 오른[중]. 두 팔·다리는 몸보다 늦게 흔들린다", HELD_LEN,
               [(t, None if t == 0 else E, "HANG", A.hang(pendulum(t), pendulum(t - HELD_LAG)), "[중]" if t == 2 else "[약]") for t in [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4]],
               [], "\t\tLoop = true,\n\t\tSmooth = true,\n", 1)
text += "\n" + motion("Drop", "내려놓임 강약중: 툭 떨어져 다리가 벌어지고 두 손은 아직 위에[강] · 다리가 모이며 깊이 가라앉아 왼손이 땅을 찾고[약] · 일어서 대기로[중]", DROP_LEN,
                      [(0, None, "HANG"), (DROP_TOUCH, "quadIn", "LAND", "[강]"), (DROP_DEEP, E, "LAND", A.land(1), "[약]"), (DROP_LEN, E, "STANCE", "[중]")],
                      ['{ t = %s, k = "Fx", n = "Touchdown" }' % DROP_TOUCH], "\t\tBlendIn = 0.03,\n", 1)
text += "\n" + motion("Hit", "피격 강약중: 배를 맞아 몸이 먼저 접히고[강] · 두 팔과 앞다리가 뒤늦게 앞으로 튕겼다[중] · 늘어지며 밀리고[약] · 자세를 되잡는다[중]", HIT_LEN,
                      [(0, None, "STANCE"), (HIT_IN, E, "RECOIL", A.recoil(1, 0.1), "[강]"), (r(HIT_IN + 0.09), "quadOut", "RECOIL", A.recoil(1.05, 1.1), "[중]"),
                       (HIT_PEAK, E, "RECOIL", A.recoil(1.1, 0.85), "[약]"), (HIT_LEN, E, "STANCE", "[중]")],
                      [], "\t\tBlendIn = 0.02,\n", 1)


def guard(up, end):
    """방어: 칼자루를 물고[중] 검집째 왼쪽 옆으로 휘돌려 확 막는다[강] → 버팀 up 까지[약] → 옆으로 되돌려[중] 허리에 딸깍[강] → 대기[약]"""
    click = r(up + 0.36)
    return [(0, None, "GRAB", "[중]"), (0.095, "linear", "ASIDE", A.aside(-0.42, 0, (-0.85, 0.5, 0.2), (0.5, 0.85, 0), (0.48, -0.7), (-0.5, 0.85)), "[중]"), (0.14, "quadOut", "BLOCK", "[강]"),
            (0.24, E, "BLOCK", A.block(1), "[약]"), (up, E, "BLOCK", A.block(0.7), "[약]"), (r(up + 0.17), "quadIn", "ASIDE", A.aside(-0.42, 0, (-0.85, 0.5, 0.2), (0.5, 0.85, 0)), "[중]"), (r(up + 0.28), "quadOut", "GRAB", A.grab(0.5), "[중]"),
            (click, E, "GRAB", "[강]"), (end, E, "STANCE", "[약]")], click


spec, click = guard(0.42, 1.15)
text += "\n" + motion("Guard", "방어 중강약중강약: 칼자루를 물어[중] 검집째 휘돌려 막고[강] · 밀리며 버티고[약] · 옆으로 되돌려[중] · 허리에 딸깍[강] · 숨[약]", 1.15, spec,
                      ['{ t = 0.13, k = "Fx", n = "Block" }', '{ t = %s, k = "Fx", n = "Click" }' % click], "\t\tBlendIn = 0.03,\n", 1)
text += "\n" + motion("Dodge", "회피 강약중: 검집 끝을 앞 땅에 찍고 그 축으로 몸이 낮게 뒤로 눕는다(선 자리에 잔상)[강] · 더 흘러 버티다[약] · 검집을 거두며 돌아온다[중]", DODGE_LEN,
                      [(0, None, "GRAB", "[강]"), (DODGE_IN / 2, "linear", "ASIDE", A.aside(-0.6, 0.7, (-0.9, -0.1, -0.3), right=(0.5, -0.4)), "[강]"), (DODGE_IN, "quadOut", "LIMBO", "[강]"),
                       (r(DODGE_IN + DODGE_HOLD), "quadOut", "LIMBO", A.limbo(1), "[약]"), (0.66, "quadIn", "ASIDE", A.aside(-0.5, 0.6, (-0.9, -0.1, -0.3), right=(0.5, -0.4)), "[중]"), (0.84, "quadOut", "GRAB", "[중]"), (DODGE_LEN, E, "STANCE", "[중]")],
                      ['{ t = 0.01, k = "Fx", n = "Afterimage" }'], "\t\tBlendIn = 0.015,\n", 1)

S = []
# 검집 타격(가장 약한 공격 — 작고 빠르게, 리워크 사양 M4)
st = 0.92  # 뒤로 감은 채 멈칫이 끝나 센 박이 시작하는 때(돌진이 여기서 닿는다)
hit = r(st + STRIKE + 0.01)
gone = r(hit + STAY["ScabbardStrike"])
click = r(gone + 0.42)
end = r(click + 0.36)
STRIKES["ScabbardStrike"] = [hit]
S.append(motion("ScabbardStrike", "검집 타격 약중약강약: 칼자루를 물고[약] 검집째 허리에서 끌러[약] 왼 뒤로 길게 감는다[중] · 멈칫하며 다가가[약] 아래에서 위로 올려친다[강] → "
                "가라앉고[약] 힘이 빠지고[약] → 옆으로 되돌려[중] 허리에 딸깍[강] · 숨[약]", end,
                [(0, None, "STANCE"), (0.18, E, "GRAB", "[약]"), (0.38, E, "ASIDE", A.aside(-0.4, 0.35, (-0.75, -0.1, 0.65), right=A.COIL_R), "[약]"), (0.6, "quadOut", "COIL", "[중]"), (st, E, "COIL", A.coil(1), "[약]"),
                 (r(st + 0.05), "quadIn", "SCOOP", "[강]"), (hit, "quadOut", "UPPER", "[강]")] + hold("UPPER", A.upper, hit, STAY["ScabbardStrike"])
                + [(r(gone + 0.2), "quadIn", "ASIDE", A.aside(-0.3, 0, (-0.85, 0.2, -0.2), right=(0.5, -0.5), left=A.COIL_L), "[중]"), (r(gone + 0.33), "quadOut", "GRAB", A.grab(0.5), "[중]"), (click, E, "GRAB", "[강]"), (end, E, "STANCE", "[약]")],
                ['{ t = %s, k = "Dash", to = "Target", gap = 6.5, d = 0.2 }' % r(st - 0.2),
                 '{ t = %s, k = "Hit", i = 1, fx = "SheathHit" }' % hit, '{ t = %s, k = "Stop", d = 0.08 }' % r(hit + 0.01),
                 '{ t = %s, k = "Shake", a = 0.35, d = 0.25 }' % r(hit + 0.02), '{ t = %s, k = "Dash", to = "Home", d = 0.3 }' % gone,
                 '{ t = %s, k = "Fx", n = "Click" }' % click]))

# 집중 베기: 뽑다 만 칼을 쥔 채 대상 앞까지 돌진해 멈춘 뒤 마저 뽑아 두 칸(12) 앞으로 지나가며 벤다(2026-10-30 사용자 흐름)
ching = 0.53
go = r(ching + REST)  # 멈칫이 끝나 돌진
arrive = r(go + 0.12)
cut0 = r(arrive + STRIKE)  # 마저 뽑음 = 두 칸 앞으로 지나감
cut = r(cut0 + STRIKE)  # 벤 끝
gone = r(cut + 0.02 + STAY["FocusCut"])
tail, click, end = sheathe(gone, 0.85, up=A.flip(left=A.PASS_L, z=-0.35))
STRIKES["FocusCut"] = [cut]
OVER = (0.75, 0.6, -0.3)  # 뒤로 흘린 칼이 오른쪽 위를 돌아 앞으로 온다(머리를 지나지 않게)
S.append(motion("FocusCut", "집중 베기([집중력]): 웅크려 허리의 칼자루를 쥐고[약] 조금 뽑다[약] 챙! 멈추고[강] 숨을 고르다[약] 그대로 대상 앞까지 돌진해[중] 마저 뽑아[중] "
                "두 칸 앞으로 지나가며 가로로 벤다[강] → 가라앉고[약] 힘이 빠지고[약] → 왼쪽으로 돌려[중] 검집 입에 맞춰[약] 딸깍[강] → 제자리로[약]", end,
                [(0, None, "STANCE"), (0.25, E, "CHEEK", A.cheek(0), "[약]"), (0.47, E, "CHEEK", A.cheek(0.55), "[약]"), (ching, E, "CHEEK", A.cheek(0.85), "[강]"),
                 (go, E, "CHEEK", A.cheek(0.8, 0.25), "[약]"), (arrive, E, "CHEEK", A.cheek(1.0, 1), "[중]"), (cut0, E, "BARE", "[중]"),
                 (r(cut0 + 0.027), "quadIn", "LEAD", "[강]"), (r(cut0 + 0.053), "linear", "FLANK", "[강]"), (cut, "quadOut", "PASS", "[강]")]
                + hold("PASS", A.cut_pass, r(cut + 0.02), STAY["FocusCut"])
                + [(r(gone + 0.1), "quadIn", "FLIP", A.flip(left=A.PASS_L, z=-0.35, d=OVER, edge=A.edge_from(POSES["PASS"], OVER)), "[중]")] + tail,
                ['{ t = 0.25, k = "Fx", n = "Glint" }', '{ t = %s, k = "Fx", n = "Ching" }' % r(ching - 0.02), '{ t = %s, k = "Fx", n = "Slip", p = "CHEEK" }' % go,
                 '{ t = %s, k = "Dash", to = "Target", gap = 3.2, d = 0.12, e = "quadOut" }' % go, '{ t = %s, k = "Shake", a = 0.15, d = 0.1 }' % arrive,
                 '{ t = %s, k = "Fx", n = "Slip", p = "BARE" }' % cut0, '{ t = %s, k = "Dash", to = "Ahead", dist = 12, d = 0.08, e = "linear" }' % cut0,
                 '{ t = %s, k = "Trail", on = true }' % cut0, '{ t = %s, k = "Trail", on = false }' % r(cut0 + 0.14),
                 '{ t = %s, k = "Fx", n = "Release" }' % r(cut0 + 0.02), '{ t = %s, k = "Fx", n = "SmallCuts" }' % r(cut + 0.01),
                 '{ t = %s, k = "Hit", i = 1, fx = "CutHit" }' % r(cut + 0.02), '{ t = %s, k = "Stop", d = 0.06 }' % r(cut + 0.03),
                 '{ t = %s, k = "Shake", a = 0.3, d = 0.2 }' % r(cut + 0.03),
                 '{ t = %s, k = "Fx", n = "Click" }' % click, '{ t = %s, k = "Fx", n = "Slip", p = "NOTO" }' % r(click + 0.08),
                 '{ t = %s, k = "Dash", to = "Home", d = 0.04, e = "linear" }' % r(click + 0.08)]))

# 진 발도술: 뽑기 → 활처럼 젖힘 → 세로 내리베기로 검기(1타 = 날린 뒤 0.24초) → 꽂을 때 선이 2타(마지막 타격 — 납도 자세로 버틴다)
down = 1.56
wave = r(down - 0.01 + 0.24)
gone = r(wave + 0.35)  # 1타와 납도 사이 버팀
tail, click, _ = sheathe(gone, 0.95, up=A.flip(z=-0.1))
tail = tail[:4]
last = r(click + 0.03)
rest = STAY["TrueIaido"]
end = r(last + rest + 0.35)
STRIKES["TrueIaido"] = [down]
S.append(motion("TrueIaido", "진 발도술: 깊이 주저앉아 허리의 칼자루를 쥐고[약] 천천히 뽑다[약] 멈칫[약] 일어서며 확 빠짐[강] → 활처럼 젖혀 치켜들어[중] 숨을 멈추고[약] → 깊이 내려앉으며 내리벤다[강] "
                "검기를 날린다(선이 따라감) → 가라앉고[약] 검기가 행 전체를 벤 뒤(1타) 힘이 빠지고[약] → 왼쪽으로 돌려[중] 맞추고[약] 딸깍 꽂는 순간 선이 다시 벤다(2타)[강] → 고개 숙인 채 버팀[약] · 대기[약]", end,
                [(0, None, "STANCE"), (0.25, E, "KNEEL", "[약]"), (0.58, E, "KNEEL", A.kneel(1.3), "[약]"), (0.86, E, "KNEEL", A.kneel(1.5, 1), "[약]"),
                 (0.95, E, "KNEEL", A.kneel(2.1, 0.6), "[중]"), (1.03, E, "UNSHEATHE", "[강]"), (1.12, "quadIn", "LIFT", "[중]"), (1.22, E, "ARCH", "[중]"), (r(down - STRIKE), E, "ARCH", A.arch(1), "[약]"),
                 (r(down - 0.045), "quadIn", "CREST", "[강]"), (down, "quadOut", "CLEAVE", "[강]"),
                 (r(down + 0.17), "quadOut", "CLEAVE", A.cleave(1), "[약]"), (gone, E, "CLEAVE", A.cleave(0.45, 1), "[약]")] + tail
                + [(r(last + rest / 3), "quadOut", "NOTO", A.noto(1), "[약]"), (r(last + rest), E, "NOTO", A.noto(0.6), "[약]"), (end, E, "STANCE", "[약]")],
                ['{ t = 0.25, k = "Fx", n = "Glint" }', '{ t = 0.4, k = "Fx", n = "DrawGlint" }', '{ t = 1.01, k = "Fx", n = "Release" }',
                 '{ t = %s, k = "Trail", on = true }' % r(down - STRIKE), '{ t = %s, k = "Fx", n = "WaveLaunch" }' % r(down - 0.01),
                 '{ t = %s, k = "Stop", d = 0.05 }' % r(down + 0.01), '{ t = %s, k = "Shake", a = 0.3, d = 0.2 }' % r(down + 0.01),
                 '{ t = %s, k = "Trail", on = false }' % r(down + 0.12), '{ t = %s, k = "Hit", i = 1, fx = "WaveHit" }' % wave,
                 '{ t = %s, k = "Fx", n = "Click" }' % click, '{ t = %s, k = "Hit", i = 2, fx = "LineStrike" }' % last,
                 '{ t = %s, k = "Stop", d = 0.08 }' % r(click + 0.04), '{ t = %s, k = "Shake", a = 0.45, d = 0.3 }' % r(click + 0.05)]))

# 발도술의 절정: 타격 시각은 사라진 때(Vanish)에서 옛과 같은 간격(+0.28 · +0.45 · +0.7)
ching = 0.96
vanish = r(ching + 0.32)
last = r(vanish + 0.7)
gone = r(last + STAY["IaidoPeak"])
tail, click, end = sheathe(gone, 1.7, 0.2, A.flip(left=(-0.6, 1.35), z=0))
STRIKES["IaidoPeak"] = [r(vanish + 0.03)]
S.append(motion("IaidoPeak", "발도술의 절정: 낮게 웅크려 칼자루를 쥐고[약] 천천히 뽑다[약][중] 챙! 멈춰 날에 빛[강] · 온몸이 한 번 떨리고[약] · 사라져 줄 끝에 이미 벤 자세로(ZAN)[강] · "
                "줄 전체를 가르는 칼날이 반짝일 때마다 타격 · 마지막 타격에 한 번 더 가라앉고[약] 힘이 빠지고[약] → 천천히 일어서며 왼쪽으로 돌려[중] 허리에 딸깍[강] 돌아온다[약]", end,
                [(0, None, "STANCE"), (0.28, E, "PROWL", A.prowl(0), "[약]"), (0.62, E, "PROWL", A.prowl(1.5), "[약]"), (0.9, E, "PROWL", A.prowl(2.4), "[중]"),
                 (ching, E, "PROWL", "[강]"), (1.08, E, "PROWL", A.prowl(2.6, 0.3), "[약]"), (1.12, "linear", "PROWL", A.prowl(2.6, 0.3, 0.09), "[약]"), (1.16, "linear", "PROWL", A.prowl(2.6, 0.4, -0.07), "[약]"),
                 (1.2, "linear", "PROWL", A.prowl(2.6, 0.5), "[약]"), (vanish, E, "PROWL", A.prowl(2.6, 0.8), "[약]"),
                 # 사라졌다 나타나는 한순간(보이지 않는 사이 — 순간이동이라 linear)
                 (r(vanish + 0.012), "linear", "BARE", "[약]"), (r(vanish + 0.03), "linear", "ZAN", "[강]"), (r(vanish + 0.2), "quadOut", "ZAN", A.zan(1), "[약]"), (last, E, "ZAN", A.zan(0.85), "[약]")]
                + hold("ZAN", A.zan, last, STAY["IaidoPeak"]) + tail,
                ['{ t = 0.28, k = "Fx", n = "Glint" }', '{ t = 0.5, k = "Fx", n = "DrawGlint" }', '{ t = %s, k = "Fx", n = "Ching" }' % r(ching - 0.03),
                 '{ t = 1.12, k = "Fx", n = "DrawGlint" }',
                 '{ t = %s, k = "Fx", n = "Vanish" }' % vanish, '{ t = %s, k = "Dash", to = "Far", straight = true, past = 3, d = 0.04, e = "linear" }' % vanish,
                 '{ t = %s, k = "Fx", n = "PeakPath" }' % r(vanish + 0.07),
                 '{ t = %s, k = "Hit", i = 1, fx = "RowFlash" }' % r(vanish + 0.28), '{ t = %s, k = "Hit", i = 2, fx = "RowFlash" }' % r(vanish + 0.45),
                 '{ t = %s, k = "Hit", i = 3, fx = "RowFlash" }' % last,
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
spec = [(0, None, "STANCE"), (r(STEP - STRIKE), E, "FOOTLIFT", "[중]"), (STEP, "quadIn", "FOOTDOWN", "[강]"), (0.8, E, "SET", "[중]"),
        # 카메라가 끌며 멈추는 동안 출발 자세로 숨을 고르며 버틴다(조금 가라앉았다가 · 박차기 직전 더 웅크린다)
        (1.6, E, "SET", A.sprint(0.5), "[약]"), (h(1.05), E, "SET", A.sprint(1.2), "[약]"),
        (r(h(1.05) + STRIKE), "quadIn", "RUNOFF", "[강]"),
        # 박찬 뒤에도 앞으로 달려 나간다 — 둘째 걸음 도중(VANISH)에 사라진다
        (h(1.27), "linear", "RUNOFF", A.run(1, -6.0), "[중]"), (h(1.4), "linear", "RUNOFF", A.run(0, -8.4), "[중]"),
        (h(1.44), "linear", "BARE", "[약]"), (h(1.5), "linear", "EMERGE", A.emerge(0.5), "[약]"),  # 보이지 않는 사이에 벤 끝 자세로
        # 벤 끝으로 나타나 가라앉으며 버티다 · 칼을 왼쪽으로 돌려 검집 입에 천천히 맞춰 밀어 넣는다(딸깍)
        (RETURN, "linear", "EMERGE", "[강]"), (r(RETURN + 0.15), "quadOut", "EMERGE", A.emerge(1), "[약]"), (r(RETURN + 0.42), E, "EMERGE", A.emerge(0.45, 1), "[약]"),
        (r(RETURN + 0.66), "quadIn", "FLIP", A.flip(left=(-0.6, 1.2), z=-0.05), "[중]"), (r(RETURN + 0.85), "quadOut", "MOUTH", "[약]"), (SHEATHED, E, "NOTO", "[강]"),
        # 17연타 동안 고개를 숙인 채 버티고, 마지막 타격(LAST_HIT)에 한 번 가라앉은 뒤 0.6초 버티다 대기로
        (r(SHEATHED + 0.4), "quadOut", "NOTO", A.noto(0.35), "[약]"), (LAST_HIT, E, "NOTO", A.noto(0.45), "[약]"), (r(LAST_HIT + 0.2), "quadOut", "NOTO", A.noto(1), "[약]"),
        (r(LAST_HIT + STAY["SpaceCut"]), E, "NOTO", A.noto(0.7), "[약]"), (r(RETURN + 3.03), E, "STANCE", "[약]")]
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
STRIKES["SpaceCut"] = [RETURN]
S.append(motion("SpaceCut", "공간의 이해([집중력]) 컷신: 앞다리를 천천히 들어[중] 또옥 내딛고(발 확대)[강] 스프린트 출발 자세로 칼자루를 쥐고[중] 버티다[약][약] 박차고[강] 달려 나가다 사라진다[중] → "
                "보이지 않게 블링크 17번(무작위 자리·잔상·검흔, 점점 빨라짐) → 제자리에 오른쪽에서 왼 앞 위로 베며 나타나[강] 가라앉고[약] 천천히 칼을 검집에 맞춰[약] 밀어 넣으면 "
                "딸깍 흑백[강] → 검흔 17개가 하나씩 파바바박 터지는 17연타 → 버팀[약] · 대기[약] (고정 피해)",
                round(RETURN + 3.05, 3), spec, events))

S.append(motion("Provoke", "도발 중강강약강약: 검집을 앞으로 휘돌려[중] 땅에 쿵 짚고[강] · 엄지로 칼을 두 마디 밀어 날을 보인 채[강] 턱짓[강] · 내려다보며 버티고[약] · 딸깍[강] · 허리로 거두고[중] 대기[약]([집중력])", 2.05,
                [(0, None, "STANCE"), (0.16, "quadIn", "ASIDE", A.aside(left=(-0.5, 0.7)), "[중]"), (0.3, "quadOut", "SHOW", A.show(0, 0, 0), "[강]"), (0.44, E, "SHOW", A.show(0), "[약]"), (0.54, E, "SHOW", "[강]"),
                 (0.72, E, "SHOW", A.show(0.6, 0.1), "[약]"), (r(0.72 + STRIKE), E, "SHOW", A.show(0.6, 1), "[강]"), (1.1, E, "SHOW", A.show(0.6, 0.8), "[약]"),
                 (r(1.1 + STRIKE), E, "SHOW", A.show(0, 0.4), "[강]"), (1.38, E, "SHOW", A.show(0, 0, 0), "[약]"), (1.56, "quadIn", "ASIDE", A.aside(left=(-0.5, 0.7)), "[중]"), (1.7, "quadOut", "GRAB", "[중]"), (2.05, E, "STANCE", "[약]")],
                ['{ t = 0.54, k = "Fx", n = "Glint" }', '{ t = %s, k = "Fx", n = "Taunt" }' % r(0.72 + STRIKE), '{ t = %s, k = "Fx", n = "Click" }' % r(1.1 + STRIKE)]))
spec, click = guard(0.75, 1.5)
S.append(motion("Guard", "가드(스킬) 중강약중강약: 칼자루를 물어[중] 검집째 휘돌려 막고[강] · 오래 버티고[약] · 옆으로 되돌려[중] · 허리에 딸깍[강] · 숨[약]", 1.5, spec,
                ['{ t = 0.13, k = "Fx", n = "Block" }', '{ t = %s, k = "Fx", n = "Click" }' % click]))
S.append(motion("Meditate", "호흡 중약중약: 검집을 끌러[중] 무릎 앞에 눕히며 정좌하고[약] 크게 들이쉬고[중] 길게 내쉰 뒤[약] 칼을 들어[중] 대기로[약]", 3.4,
                [(0, None, "STANCE"), (0.22, "quadIn", "ASIDE", "[중]"), (0.4, "linear", "ASIDE", A.aside(-0.7, 0, (-0.85, -0.2, -0.45)), "[중]"), (0.65, "quadOut", "SEIZA", A.seiza(0, False), "[약]"), (0.85, E, "SEIZA", "[약]"),
                 (1.6, E, "SEIZA", A.seiza(1), "[중]"), (2.35, E, "SEIZA", A.seiza(-0.3), "[약]"), (2.55, E, "SEIZA", A.seiza(0, False), "[약]"), (2.75, "quadIn", "ASIDE", A.aside(-0.7, 0, (-0.85, -0.2, -0.45)), "[중]"), (2.9, "linear", "ASIDE", "[중]"),
                 (3.05, "quadOut", "GRAB", "[중]"), (3.4, E, "STANCE", "[약]")],
                ['{ t = 1, k = "Fx", n = "Meditate" }']))
text += "\n\tSkills = {\n" + "\n".join(S) + "\t},\n}\n"
if __name__ == "__main__":
    if not ONLY:
        open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print("썼다" if not ONLY else "검사만", os.path.normpath(OUT), text.count("\t\tK("), "키")
    for what, found in (("칼·검집 겹침", CLIPS), ("튀는 중간 키", JUMPS), ("몸 파고듦", DIGS), ("땅 아래", LOWS), ("왼손 놓침", LOOSE), ("발 미끄러짐", SLIDES), ("사용자 분포 밖", BAD)):
        print(what + ":", "없음" if not found else "\n  " + "\n  ".join(str(x) for x in found[:40]))
    print("모션            (보통/센 박)  다리 틈      팔 틈        다리 빈틈    팔 빈틈      기울기")
    for name, w in WORST.items():
        print(f"{name:14s} " + "  ".join(f"{w.get((k, False), 0):5.2f}/{w.get((k, True), 0):5.2f}" for k in ("Leg", "Arm", "LegAir", "ArmAir", "Lean")))
    sys.exit(1 if BAD else 0)
