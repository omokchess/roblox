"""청의 검사 자세 4판(2026-12-23 — 회사/지시/청의검사_모션_3.md). azure_gen.py 가 이 POSES 로 모션 파일을 쓴다(손으로 고치지 말 것).

사용자(3차를 보고): "모션이 너무 과해. 알아보기 힘들 정도야 … 다리와 몸의 거리를 너무 떨어뜨려놓지 마."
→ 팔다리를 몸에 붙인다. 과장은 깊은 런지(두 다리의 벌림)·몸통 비틀기·큰 칼 궤적으로 낸다. 손으로 잡는 값은
  · 몸통 높이·방향·숙임(월드), 고개가 보는 쪽(월드)
  · 다리: 발이 가는 쪽(방위각)만 — 벌어지는 각은 엉덩이 높이에서 발바닥이 땅에 닿게 계산한다(낮출수록 크게 벌어진다)
  · 팔: 어깨 → 손 방향, 또는 손이 닿을 한 점(어깨에서 떨어지는 길이는 ARM_HOLD / ARM_STRONG 안)
  · 칼·검집: 오른손이 칼을 정하고, 꽂힌 검집은 칼을 따라간다(닿을 수 없는 자리에 검집을 두고 팔을 늘이지 않는다)
좌표 = 캐릭터 공간: x 오른쪽 · y 위 · z 뒤(적은 −z). 한도(검사는 azure_gen 의 _check): LIMIT.

칼은 오른팔에 붙어 있다 — 손이 칼자루에서 떨어져도(대기·도발) W 를 되맞춰 칼은 검집 안에 남는다(place_sword).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twohand import *  # noqa: F401,F403,E402

K = 1.3
SHEATH_Y = 0.79 * K
TIP_Y = 4.45 * K
TSUKA_LOW = -1.0  # 왼손이 두 손으로 쥘 때 손잡이 아래쪽(무기 y)


def sori(y):
    s = max(0.0, (y / K - 0.44) / 4.01)
    return K * 0.34 * s * s


def slope(y):
    return math.degrees(math.atan(2 * 0.34 * max(0.0, y / K - 0.44) / (4.01 * 4.01)))


def T_of(P):
    return solve(P)["Torso"]


def back_cf(P):
    v = P["O"]
    return T_of(P) * angles(v[3], v[4], v[5]) * cfp(v[0], v[1], v[2])


def set_back(P, R_world, origin):
    """등 검집을 월드 회전·기준점에 — O 값(몸통 공간, CombatRig: Angles 다음 자기 축으로 밀기)"""
    T = T_of(P)
    a = to_angles(mm(tr(T.R), R_world))
    off = mv(tr(R_world), sub(origin, T.p))
    P["O"] = tuple(round(x, 3) for x in off) + tuple(round(x, 2) for x in a)


def saya_point(P, y):
    """검집 위 점(검집 공간 y, 휨 포함)"""
    return back_cf(P).pt((0, y, sori(y + SHEATH_Y) - sori(SHEATH_Y)))


def on_back(P, ref_t, dir_t, edge_t):
    """검집을 등에: 기준점 ref_t·방향 dir_t(입 → 끝)·날 쪽(-Z) edge_t — 몸통 공간"""
    T = T_of(P)
    R = frame(mv(T.R, norm(dir_t)), mv(T.R, edge_t))
    set_back(P, R, T.pt(ref_t))


def sword_in_saya(depth):
    """depth 만큼 뽑힌 칼의 검집 공간 자리: (회전, 칼 원점). 칼 위 y = SHEATH_Y + depth 인 점이 검집 입(0,0,0)에 오고
    그 점의 날 기울기가 검집 입 기울기와 같게 돌린다(휜 날이 검집 휨을 따라 미끄러진다)."""
    y = SHEATH_Y + depth
    R = rx(-(slope(y) - slope(SHEATH_Y)))
    # 2026-10-30: 전엔 돌린 뒤 생긴 어긋남(y·sinθ)을 빼먹어 많이 뽑을수록 날이 검집 옆으로 비켜났다(DRAW3 에서 0.44 —
    # 사용자: "발도, 납도할 때 검날이 … 검집을 뚫는다") → 돌린 입 자리 점을 그대로 입에 되돌려 놓는다
    return R, scale(mv(R, (0, y, sori(y))), -1)


def place_sword(P, depth=0.0):
    """검집 안에 칼을 넣는다(depth = 손잡이 쪽으로 뽑혀 나온 길이)"""
    oc = back_cf(P)
    R, o = sword_in_saya(depth)
    P["W"] = aim(P, "W", mm(oc.R, R), oc.pt(o))


def saya_with_sword(P):
    """칼(W)에 검집을 씌운다(검집째 들어 쓸 때)"""
    wc = weapon_cf(P, "W")
    set_back(P, wc.R, wc.pt((0, SHEATH_Y, 0)))



def tip(P):
    return wpoint(P, "W", (0, TIP_Y, sori(TIP_Y)))


# ── 몸 잡는 도구 ─────────────────────────────────────────


def Rv(p, y, r=0.0):
    """고개·몸 월드 회전: 돌기 y(왼쪽 +) → 숙임 p(위 +) → 기울기 r"""
    return mm(mm(ry(y), rx(p)), rz(r))


def pelvis(yaw, pitch):
    """골반(Root) 회전 — fromOrientation(pitch, yaw, 0)"""
    return mm(ry(yaw), rx(pitch))


def body(y, yaw, torso, look, x=0.0, z=0.0):
    """몸통 높이 y(가운데, 선 자세 0)·골반 돌기 yaw · torso = (돌기, 앞으로 숙임, 오른쪽으로 기울기) · look = (고개 돌기, 위로, 기울기).
    전부 월드 기준. 다리·팔은 leg·arm 이 붙인다."""
    P = {"Root": (x, y, z, 0, yaw, 0), "RThigh": (0, 0, 0, 0), "LThigh": (0, 0, 0, 0)}
    # 쥔 자리·칼 상태(azure_gen 이 키 사이를 이을 때 본다): R·L = 손이 붙은 무기 자리(("W"/"O", y) 또는 없음),
    # mode = in(칼이 검집에) / drawn(뽑아 듦), depth = 뽑힌 길이, RL·LL = 다리(방위각 - 골반, 벌림, 발 방향 - 골반, 늘임)
    P["_"] = dict(R=None, L=None, mode="in", depth=0.0)
    R = mm(mm(rx(-torso[1]), rz(-torso[2])), ry(torso[0]))
    P["Torso"] = rnd(to_orient(mm(tr(pelvis(yaw, 0)), R)))
    T = T_of(P).R
    P["Head"] = rnd(to_orient(mm(tr(T), Rv(look[1], look[0], look[2]))))
    return P


def rnd(v):
    return tuple(round(a, 2) for a in v)

def box_R(d, front):
    """팔뚝 상자 회전: -Y = d(어깨 → 손), 앞면(-Z)은 front 쪽"""
    return frame(scale(d, -1), front)


# 자세 한도(지시서 1~3): 팔다리 윗면 가운데와 어깨·엉덩이 점의 틈, 몸통이 세로에서 기운 각. (버팀, 센 박)
LIMIT = {"Leg": (0.15, 0.3), "Arm": (0.25, 0.5), "Lean": (45, 60)}
ARM_HOLD, ARM_STRONG = 0.22, 0.46

# 숨은 마디는 보이지 않으니 제 축 둘레로 돌려 둬도 같다 — 90° 돌려 두면 오일러 특이점(X ±90°)에 걸리지 않아 키 사이 보간이 튀지 않는다
ROLL = {"Arm": 90, "Leg": 90}


def hidden(P, limb, joint, base_R, top, R):
    """보이는 파트의 위 가운데 top·회전 R(월드)을 숨은 마디 채널로: 윗마디 = (숙임, 0, 옆, 길이) · 아랫마디 = 상대 회전"""
    v = mv(tr(base_R), sub(top, joint))
    n = math.sqrt(sum(a * a for a in v))
    u = scale(v, 1 / n) if n > 1e-3 else mv(tr(base_R), mv(R, (0, -1, 0)))  # 붙은 팔다리: 숨은 마디가 그 방향을 함께 본다
    z = math.degrees(math.asin(max(-1, min(1, u[0]))))
    x = math.degrees(math.atan2(-u[2], -u[1]))
    S = mm(orient(x, 0, z).R, ry(ROLL[limb[1:]]))
    P[HIDDEN[limb]] = tuple(to_orient(S)) + (n if n > 1e-3 else 0.0,)
    P[limb] = tuple(to_orient(mm(tr(mm(base_R, S)), R)))


def turn_to(R, d):
    """회전 R 을 아래쪽(-Y)이 d 를 보게 가장 짧게 돌린다"""
    a = mv(R, (0, -1, 0))
    x, y, z = cross(a, d)
    c = sum(p * q for p, q in zip(a, d))
    k = 1 / (1 + max(c, -0.999))
    M = ((c + k * x * x, k * x * y - z, k * x * z + y), (k * x * y + z, c + k * y * y, k * y * z - x), (k * x * z - y, k * y * z + x, c + k * z * z))
    return mm(M, R)


def leg_R(az, tilt, face):
    """다리 상자 회전: 방위각 az(0 앞 · + 왼쪽)로 tilt 만큼 벌어짐(0 = 곧추), 발등은 face 쪽"""
    a, t = math.radians(az), math.radians(tilt)
    return turn_to(ry(face), (-math.sin(a) * math.sin(t), -math.cos(t), -math.cos(a) * math.sin(t)))


def leg_low(R):
    """엉덩이 점에서 본 발바닥의 가장 낮은 모서리(아래 +)"""
    return -min(mv(R, (a, -2, b))[1] for a in (-0.5, 0.5) for b in (-0.5, 0.5))


SINK = 0.06  # 발바닥 모서리가 땅에 잠겨도 되는 깊이(R6 다리는 모서리로 디딘다)


def stand(h, az, face, tilt=0.0):
    """엉덩이 높이 h 에서 발이 땅(−3)에 잠기지 않는 가장 작은 벌림(tilt 이상)"""
    deep = lambda t: leg_low(leg_R(az, t, face)) > h + SINK  # noqa: E731
    if not deep(tilt):
        return tilt
    lo = tilt
    while tilt < 100 and deep(tilt):
        lo, tilt = tilt, tilt + 4
    for _ in range(7):
        m = (lo + tilt) / 2
        lo, tilt = (m, tilt) if deep(m) else (lo, m)
    return tilt


def set_leg(P, side, az, tilt, face, g=0.0):
    """다리 하나를 엉덩이에 붙인다. az·face = 골반에서 본 각, g = 늘임(엉덩이에서 다리 방향으로 — 센 박 한순간만)"""
    limb, r = side + "Leg", P["Root"]
    rc = CF(pelvis(r[4], 0), (r[0], r[1] + lift(P), r[2]))
    R = leg_R(az + r[4], tilt, face + r[4])
    joint = rc.pt(HIP[limb])
    hidden(P, limb, joint, rc.R, add(joint, mv(R, (0, -g, 0))), R)
    P["Root"] = (r[0], round(rc.p[1] - lift(P), 3), r[2], 0, r[4], 0)
    P["_"][side + "L"] = (az, tilt, face, g)


def leg(P, side, az, face=None, up=0.0, g=0.0, tilt=0.0):
    """발을 az 쪽(월드: 0 앞 · + 왼쪽 · 180 뒤)으로 딛는다. up = 발이 땅에서 뜬 높이, face = 발등이 보는 쪽(월드), tilt = 적어도 이만큼 벌림"""
    yaw = P["Root"][4]
    h = P["Root"][1] + lift(P) + 2 - up - g * 0.5
    face = (az if abs(az) < 100 else yaw * 0.5) if face is None else face
    rel = az - yaw
    lo = -250 if side == "R" else -110  # 오른발은 오른쪽으로, 왼발은 왼쪽으로 돌아 앞뒤를 오간다(몸 밑을 지나지 않게)
    while rel < lo:
        rel += 360
    while rel > lo + 360:
        rel -= 360
    set_leg(P, side, rel, stand(h, az, face, tilt), face - yaw, g)


def drop(T, d):
    """팔을 들수록 어깨 상자가 몸통 위로 솟지 않게 위 가운데를 조금 내린다(몸통 공간 아래로)"""
    c = sum(a * b for a, b in zip(d, mv(T.R, (0, -1, 0))))
    return 0.18 * min(1.0, 1 - c)


def arm(P, side, d=None, at=None, front=None, g=0.0, s=False):
    """팔: 어깨 → 손 방향 d(월드) 또는 손이 닿을 점 at(월드). g = 뻗음, s = 센 박(ARM_STRONG 까지 늘어난다)"""
    limb = side + "Arm"
    T, sh = T_of(P), shoulder_pt(P, side)
    lim = ARM_STRONG if s else ARM_HOLD
    if at is not None:
        d = norm(sub(at, sh))
    for _ in range(6 if at is not None else 1):
        d = norm(d)
        e = mv(T.R, (0, -drop(T, d), 0))
        if at is not None:
            g = dist(at, add(sh, e)) - FOREARM
        b = sum(x * y for x, y in zip(e, d))
        c = math.sqrt(max(0.0, lim * lim - sum(x * x for x in e) + b * b))
        g = max(-b - c, min(-b + c, g))
        if at is not None:
            d = sub(at, add(sh, e))
    d = norm(d)
    top = add(sh, add(e, scale(d, g)))
    R = box_R(d, front or ((0, 0, -1) if abs(d[2]) < 0.8 else (0, 1, 0)))
    hidden(P, limb, sh, T.R, top, R)
    if at is not None:
        P["_"]["miss" + side] = dist(at, add(top, scale(d, FOREARM)))


def shoulder_pt(P, side):
    return T_of(P).pt(SHOULDER[side + "Arm"])


# ── 칼·검집 ─────────────────────────────────────────
# 등에 멘 자리(몸통 공간): 오른 어깨 너머 위로 칼자루, 검집은 등 뒤로 비스듬히
ON_BACK = dict(d=(0.16, 0.86, -0.42), s=(-0.36, -0.42, 0.83), y=-0.6)


def saya_at(P, ref_w, dir_w, edge_w=(0, 1, 0)):
    """검집을 월드 자리에: 입 ref_w · 입 → 끝 방향 dir_w"""
    set_back(P, frame(norm(dir_w), edge_w), ref_w)


def saya_of_sword(P, depth=0.0):
    """칼(W)이 depth 만큼 뽑혀 든 검집을 칼에 맞춰 둔다"""
    wc = weapon_cf(P, "W")
    Rd, o = sword_in_saya(depth)
    R = mm(wc.R, tr(Rd))
    set_back(P, R, sub(wc.p, mv(R, o)))


def grip(P, d, to, depth=0.0, y=0.0, edge=(0, 1, 0), **kw):
    """오른손으로 꽂힌(depth 만큼 뽑힌) 칼자루를 쥔다: d = 팔 방향, to = 검집 입 → 끝 방향(월드). 검집이 손을 따라간다. y = 쥔 자리(무기 y)"""
    arm(P, "R", d, **kw)
    R = mm(frame(norm(to), edge), sword_in_saya(depth)[0])
    P["W"] = aim(P, "W", R, sub(hand(P, "R"), mv(R, (0, y, sori(y)))))
    saya_of_sword(P, depth)
    P["_"].update(R=("W", y), mode="in", depth=depth)


def on_back(P, held=False, lower=0.0, **kw):
    """대태도를 등에 멘다. held = 오른손이 칼자루를 쥠, 아니면 손은 lower(도)만큼 앞 아래로 떨어져 떠 있다"""
    T = T_of(P).R
    d, s = mv(T, norm(ON_BACK["d"])), mv(T, norm(ON_BACK["s"]))
    grip(P, d, s, 0.0, ON_BACK["y"], mv(T, (0, 0.9, 0.42)), **kw)
    if not held:
        wc = weapon_cf(P, "W")
        arm(P, "R", mv(T, mv(rx(-lower), norm(ON_BACK["d"]))))
        P["W"] = aim(P, "W", wc.R, wc.p)
        P["_"]["R"] = None


def keep_back(P):
    """검집만 등에(칼은 뽑아 든 자세 — sword 보다 먼저 부른다)"""
    Q = dict(P)
    Q["_"] = dict(P["_"])
    on_back(Q, True)
    P["O"] = Q["O"]


def sword(P, dir_w, edge_w, y=0.0):
    """오른손에 쥔 칼을 월드 방향으로. y = 쥔 자리(무기 y — 검집째 들 땐 검집 입 1.3 쯤을 쥔다)"""
    d = norm(dir_w)
    P["W"] = aim(P, "W", frame(d, edge_w), sub(hand(P, "R"), scale(d, y)))
    P["_"].update(R=("W", y), mode="drawn")


def left_on(P, lo=-1.25, hi=-0.45, front=None, s=False):
    """왼손을 칼에 — 무기 y 가 lo~hi 인 자리 중 팔이 가장 잘 닿는 곳(낮은 쪽 먼저)"""
    sh = shoulder_pt(P, "L")
    at = lambda y: wpoint(P, "W", (0, y, sori(y)))  # noqa: E731
    y = min([lo + (hi - lo) * i / 16 for i in range(17)], key=lambda y: (round(max(0.0, abs(dist(at(y), sh) - FOREARM) - 0.1), 3), y))
    arm(P, "L", at=at(y), front=front, s=s)
    P["_"]["L"] = ("W", y)


def left_saya(P, lo=0.3, hi=3.2, front=None, s=False):
    """왼손을 검집에 — 입에서 끝 쪽 lo~hi 중 팔이 닿는 가장 입 가까운 자리"""
    sh = shoulder_pt(P, "L")
    ys = [lo + (hi - lo) * i / 30 for i in range(31)]
    y = min(ys, key=lambda y: (max(0.0, abs(dist(saya_point(P, y), sh) - FOREARM) - (0.3 if s else 0.1)), y))
    arm(P, "L", at=saya_point(P, y), front=front, s=s)
    P["_"]["L"] = ("O", y)


def carry(P):
    """검집째 들기: 쥔 칼에 검집을 씌운다"""
    saya_of_sword(P)
    P["_"].update(mode="in", depth=0.0)



def turn(P, a):
    """온몸을 a도 돌린다(잔상 변주)"""
    Q = dict(P)
    r = P["Root"]
    Q["Root"] = (r[0], r[1], r[2], r[3], r[4] + a, r[5])
    return Q

# ── 검사: 몸 파고듦 · 땅 · 떨어진 거리 ─────────────────────────────────────────
BOXES = {"Torso": (1.0, 1.0, 0.5), "RLeg": (0.5, 1.0, 0.5), "LLeg": (0.5, 1.0, 0.5), "Head": (0.6, 0.5, 0.6)}


def hits(P):
    """칼날·검집 가운데 선이 몸통·머리·종아리 상자에 든 점 수, 칼·검집의 가장 낮은 점"""
    w = solve(P)
    pts = [wpoint(P, "W", (0, y, sori(y))) for y in [-1.3 + i * 0.33 for i in range(22)]]
    pts += [saya_point(P, y) for y in [-0.3 + i * 0.33 for i in range(16)] + [4.95]]
    n = {}
    for name, (hx, hy, hz) in BOXES.items():
        inv = w[name].inv()
        for p in pts:
            q = inv.pt(p)
            if abs(q[0]) < hx and abs(q[1]) < hy and abs(q[2]) < hz:
                n[name] = n.get(name, 0) + 1
    return n, round(min(p[1] for p in pts), 2)


def body_low(P):
    """팔다리·몸통 상자의 가장 낮은 모서리"""
    w = solve(P)
    return round(min(w[k].pt((a * (0.5 if k[1:] in ("Arm", "Leg") else 1), b, c * 0.5))[1]
                     for k in ("Torso", "RArm", "LArm", "RLeg", "LLeg") for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)), 2)


def detach(P):
    return tuple(round(seg_len(P, k), 2) for k in ("RUp", "LUp", "RThigh", "LThigh"))


def lean(P):
    """몸통이 세로에서 기운 각(도)"""
    return math.degrees(math.acos(max(-1, min(1, T_of(P).R[1][1]))))


def head_over(P):
    """머리 가운데가 골반(허리 점)보다 높은 만큼"""
    w = solve(P)
    return w["Head"].p[1] - w["Torso"].pt((0, -1, 0))[1]


FULL = TIP_Y - SHEATH_Y + 0.62  # 칼끝이 검집 입(기준점 위 0.46)을 막 빠져나온 뽑힘
POSES, NOTES, REPORT = {}, {}, []


def keep(name, note, P):
    POSES[name], NOTES[name] = P, note
    n, low = hits(P)
    m = P["_"]
    REPORT.append("%-11s 틈 팔 %.2f/%.2f 다리 %.2f/%.2f  기울기 %2.0f  벌림 %2.0f/%2.0f  칼·검집 아래 %5.2f  몸 아래 %5.2f  손 놓침 %.2f/%.2f  파고듦 %s" % (
        (name,) + detach(P) + (lean(P), m["RL"][1], m["LL"][1], low, body_low(P), m.get("missR", 0), m.get("missL", 0), n or "-")))


# ── 자세 ─────────────────────────────────────────
# 함수의 k: 0 = 그 순간, 1 = 버팀에서 무게가 가장 깊이 실린 순간(후딜레이 앞 1/3). 센 박 자세는 r 도 받는다: 1 = 힘이 빠져 팔이 몸 쪽으로 끌려온 순간(뒤 2/3 끝)
# 스킬마다 큰 자세는 하나(센 박)뿐이고, 준비·버팀은 몸통 45° 안에서 차분하게


def mix(a, b, r):
    return tuple(x + (y - x) * r for x, y in zip(a, b))


# 대기: 옆으로 튼 런지. 오른손은 어깨 너머 칼자루 밑에 떠 있고, 왼손은 앞으로 뻗어 거리를 잰다
def stance(k=0.0, h=None):
    """k = 들숨(몸이 0.06 뜨고 가슴이 펴진다), h = 뜬 두 손의 들숨(몸보다 늦게 — azure_gen 의 Idle)"""
    h = k if h is None else h
    P = body(-0.3 + 0.06 * k, 30, (44, 14 - 4 * k, 0), (4, 2 + 2 * k, 0))
    leg(P, "R", -4)
    leg(P, "L", 176)
    on_back(P, lower=20 - 6 * h)
    arm(P, "L", (0.35, -0.5 + 0.1 * h, -0.8))
    return P


keep("STANCE", "대기 — 옆으로 튼 런지, 등의 대태도를 뒤로 눕히고 오른손은 칼자루 밑에 떠서 잡을 듯 말 듯, 왼손은 앞으로 뻗어 거리를 잰다", stance())


def grab(depth=0.0, look=(4, 0, 0)):
    P = body(-0.42, 32, (48, 20, 0), look)
    leg(P, "R", -4)
    leg(P, "L", 176)
    on_back(P, True)
    if depth:
        T = T_of(P).R
        grip(P, mv(T, norm(mix(ON_BACK["d"], (0.2, 0.75, -0.65), min(1, depth / 1.5)))), mv(T, norm(ON_BACK["s"])), depth, ON_BACK["y"], mv(T, (0, 0.9, 0.42)))
    arm(P, "L", (0.35, -0.6, -0.7))
    return P


keep("GRAB", "칼자루를 쥔다 — 대기에서 한 뼘 더 가라앉으며 떠 있던 손이 칼자루를 문다", grab())


# ── 검집 타격: 뒤로 감아 끌고 → 옆으로 훑어 → 아래에서 위로
def coil(k=0.0):
    P = body(-0.66 - 0.1 * k, -25 - 4 * k, (-58 - 8 * k, 26 + 6 * k, 0), (-6, 4, -4), z=0.5 + 0.2 * k)
    leg(P, "L", 8)
    leg(P, "R", -172)
    arm(P, "R", (0.25, -0.45 - 0.05 * k, 0.86))
    sword(P, (-0.12, -0.08, 0.99), (0, -1, 0), y=1.3)
    arm(P, "L", (0.25, -0.15, -0.95))
    carry(P)
    return P


keep("COIL", "검집 타격 준비 — 몸을 뒤로 감아 검집을 뒤로 길게 끌고, 왼손은 적을 겨눈다", coil())

P = body(-0.6, -8, (-10, 20, 0), (0, 8, 0), z=-0.1)
leg(P, "L", 60)
leg(P, "R", -120)
arm(P, "R", (0.9, -0.4, 0.1))
sword(P, (0.8, -0.38, -0.46), (0, 0.2, -1), y=1.3)
arm(P, "L", (-0.35, -0.6, -0.7))
carry(P)
keep("SCOOP", "검집 타격 사이 — 검집이 오른쪽을 낮게 훑어 돈다(뒤 → 옆 → 앞)", P)


def upper(k=0.0, r=0.0):
    P = body(-0.2 - 0.36 * k + 0.1 * r, 20, (50 + 6 * k - 8 * r, -16 + 24 * k + 2 * r, 0), (4, 16 - 10 * k - 10 * r, 4), z=-0.8 + 0.3 * r)
    leg(P, "R", 0)
    leg(P, "L", 178)
    arm(P, "R", (-0.15, 0.62 - 0.32 * k - 0.35 * r, -0.77), g=0.4 * (1 - k) * (1 - r), s=k + r == 0)
    sword(P, (0.0, 0.86 - 0.14 * k - 0.2 * r, -0.5 - 0.15 * k - 0.15 * r), (0, 0.5, 0.86), y=1.3)
    arm(P, "L", (-0.25, -0.6 - 0.25 * r, 0.75 - 0.3 * r))
    carry(P)
    return P


keep("UPPER", "검집 타격 — 앞발로 파고들며 아래에서 위로 턱을 올려친다. 오른팔과 검집이 앞 하늘로 한 줄, 왼팔은 뒤로", upper())


# ── 집중 베기
def cheek(depth=0.0, k=0.0):
    """k = 돌진하는 몸(앞으로 더 숙인다)"""
    P = body(-0.6 - 0.1 * k, 42, (62 - 4 * k, 34 + 9 * k, 0), (4, 0, 6), z=0.4 - 0.7 * k)
    leg(P, "R", -6)
    leg(P, "L", 174)
    grip(P, (0.12, 0.35 - 0.1 * k, -0.93), (-0.02, 0.12 + 0.06 * k, 0.99), depth, 0.0)
    arm(P, "L", (0.4, -0.75, -0.5))
    return P


keep("CHEEK", "집중 베기 준비 — 웅크려 칼자루를 얼굴 앞에 겨누고 검집은 등 위로 눕혀 끝을 뒤로 치켜든다. 조금 뽑혀 있다", cheek(0.8))

P = body(-0.62, 42, (68, 32, 0), (2, 2, 4), z=-0.3)
leg(P, "R", -4)
leg(P, "L", 174)
grip(P, (0.18, 0.0, -0.98), (0.02, 0.06, 0.99), FULL, 0.3, s=True, g=0.4)
left_saya(P, -0.3, 1.5, s=True)
keep("BARE", "집중 베기 뽑은 순간 — 오른손은 앞으로, 왼손은 검집을 뒤로 잡아채 칼끝이 막 빠진다", P)

P = body(-0.6, 15, (20, 24, 0), (6, 4, 0), z=-0.4)
keep_back(P)
leg(P, "R", -20)
leg(P, "L", 160)
arm(P, "R", (0.2, 0.05, -0.98), g=0.2, s=True)
sword(P, (0.25, 0.1, -0.96), (0.9, 0.2, 0.2))
arm(P, "L", (-0.5, -0.7, 0.3))
keep("LEAD", "집중 베기 사이 — 칼이 앞을 겨눈다(베기 시작)", P)

P = body(-0.6, -5, (-22, 22, 0), (10, 4, 0), z=-0.5)
keep_back(P)
leg(P, "R", -110)
leg(P, "L", 70)
arm(P, "R", (0.97, -0.1, -0.2), g=0.3, s=True)
sword(P, (0.97, 0.02, -0.2), (0.2, 0.0, 0.98))
arm(P, "L", (-0.4, -0.5, -0.75))
keep("FLANK", "집중 베기 사이 — 칼이 오른쪽을 수평으로 가른다", P)


def cut_pass(k=0.0, r=0.0):
    P = body(-0.64 - 0.16 * k + 0.12 * r, -25, (-64 - 8 * k + 14 * r, 28 + 8 * k - 4 * r, 0), (0, 4 - 8 * k - 8 * r, 0), z=-0.6 + 0.3 * r)
    keep_back(P)
    leg(P, "L", 5)
    leg(P, "R", -174)
    arm(P, "R", (0.25, 0.12 - 0.25 * k - 0.4 * r, 0.95), g=0.35 * (1 - k) * (1 - r), s=k + r == 0)
    sword(P, (0.1, 0.3 - 0.2 * k - 0.35 * r, 0.95), (0.6, 0.6, -0.4))
    arm(P, "L", (0.15, -0.3 - 0.25 * r, -0.93))
    return P


keep("PASS", "집중 베기 — 앞무릎으로 파고들어 지나가며 한 손으로 가로 베어 오른팔과 칼이 뒤로 길게 한 줄, 왼손은 앞으로", cut_pass())


# ── 진 발도술
def kneel(depth=0.0, k=0.0):
    P = body(-0.86 - 0.05 * k, 28, (40, 20 + 6 * k, 0), (4, -28 + 28 * min(1, depth), 0))
    leg(P, "R", 0)
    leg(P, "L", 178)
    T = T_of(P).R
    grip(P, mv(T, norm(mix(ON_BACK["d"], (0.2, 0.85, -0.55), min(1, depth / 2)))), mv(T, norm(mix(ON_BACK["s"], (-0.3, -0.5, 0.8), min(1, depth / 2)))), depth, ON_BACK["y"],
         mv(T, (0, 0.9, 0.42)))
    arm(P, "L", (0.3, -0.72, -0.62))
    return P


keep("KNEEL", "진 발도술 준비 — 앞뒤로 깊이 벌려 주저앉아 고개를 숙이고, 어깨 너머 칼자루를 머리 위에서 쥔다. 왼손은 앞무릎 위", kneel())

P = body(-0.4, 38, (64, 8, 0), (0, 10, 0))
leg(P, "R", 0)
leg(P, "L", 176)
grip(P, (0.1, 0.62, -0.78), (0.02, -0.4, 0.92), FULL + 0.15, 0.3, s=True, g=0.4)
left_saya(P, -0.3, 1.5, s=True)
keep("UNSHEATHE", "진 발도술 뽑은 순간 — 일어서며 오른손은 앞 하늘로, 왼손은 검집을 뒤로 끌어내려 칼끝이 빠진다", P)


def arch(k=0.0):
    P = body(-0.08, 10, (14, -23 - 7 * k, 0), (0, 10, 0), z=0.3 + 0.2 * k)
    keep_back(P)
    leg(P, "R", 0, up=0.25 + 0.2 * k, tilt=36 + 4 * k)
    leg(P, "L", 180)
    arm(P, "R", (-0.72, 0.68, 0.02 + 0.1 * k))
    sword(P, (0.0, 0.3 - 0.12 * k, 0.95), (0, 0.95, -0.3))
    left_on(P)
    return P


keep("ARCH", "진 발도술 — 몸이 활처럼 젖혀지며 두 손으로 머리 위로 치켜든다. 앞발이 뜬다", arch())

P = body(-0.4, 8, (10, 18, 0), (0, 4, 0), z=-0.4)
keep_back(P)
leg(P, "R", 0)
leg(P, "L", 180)
arm(P, "R", (-0.68, 0.5, -0.54), s=True, g=0.3)
sword(P, (0.0, 0.92, -0.4), (0, 0.4, 0.92))
left_on(P, s=True)
keep("CREST", "진 발도술 사이 — 칼이 머리 위 꼭대기를 넘는다", P)


def cleave(k=0.0, r=0.0):
    P = body(-0.62 - 0.14 * k + 0.1 * r, 20, (44 - 10 * k - 6 * r, 48 - 10 * k - 2 * r, 0), (0, 4 - 6 * k - 8 * r, 0), z=-0.9 + 0.3 * r)
    keep_back(P)
    leg(P, "R", -22)
    leg(P, "L", 174)
    arm(P, "R", (-0.64 - 0.06 * k, -0.06 - 0.08 * k - 0.1 * r, -0.78 + 0.05 * k), g=0.35 * (1 - k) * (1 - r), s=k + r == 0)
    sword(P, (0.0, -0.36 + 0.04 * k + 0.04 * r, -0.93), (0, -0.93, 0.36))
    left_on(P, s=k + r == 0)
    return P


keep("CLEAVE", "진 발도술 — 앞뒤로 깊이 벌려 내려앉으며 두 손으로 내리벤다. 칼은 앞으로 길게 땅과 나란히", cleave())


# ── 발도술의 절정
def prowl(depth=0.0, k=0.0, x=0.0):
    """k = 더 깔림, x = 떨림(좌우)"""
    P = body(-0.72 - 0.08 * k, 45, (70, 40 + 3 * k, 0), (6, 2, 0), x=x, z=0.4 + 0.2 * k)
    leg(P, "R", -6)
    leg(P, "L", 172)
    d = min(1, depth / 3)
    grip(P, (0.15, 0.25 - 0.1 * d, -0.95), (0.0, 0.2 - 0.05 * d, 0.98), depth, 0.0)
    if depth > 1:
        left_saya(P, 0.0, 3.0)
    else:
        arm(P, "L", (-0.1, -0.35, 0.93))
    return P


keep("PROWL", "발도술의 절정 준비 — 낮게 웅크려 등 위에서 칼을 절반 뽑고 '챙' 멈춘다. 드러난 날이 등 위로 한 줄", prowl(3.0))


def zan(k=0.0, r=0.0):
    P = body(-0.76 - 0.08 * k + 0.14 * r, 24, (54, 52 - 18 * k, 0), (0, 4 - 6 * k - 10 * r, 0), z=-0.6 + 0.3 * r)
    keep_back(P)
    leg(P, "R", 0)
    leg(P, "L", 180)
    arm(P, "R", (-0.1, -0.42 - 0.1 * r, -0.9), g=0.35 * (1 - k) * (1 - r), s=k + r == 0)
    sword(P, (0.0, 0.0, -1.0), (1.0, -0.15, 0.0))
    arm(P, "L", (-0.1, -0.48 - 0.1 * k - 0.3 * r, 0.88))
    return P


keep("ZAN", "베고 지나간 끝(사용자 그림) — 아주 낮게, 앞발 깊이·뒷다리 길게, 칼은 땅 가까이 앞으로 수평. 왼팔은 뒤로", zan())

# ── 납도(뽑은 칼을 되돌리는 공통 꼬리)
P = body(-0.2, 28, (36, 2, 0), (6, -4, 0))
keep_back(P)
leg(P, "R", -4)
leg(P, "L", 176)
arm(P, "R", (0.35, 0.75, -0.55))
sword(P, (0.3, 0.93, 0.2), (0.0, -0.2, 1.0))
arm(P, "L", (-0.1, -0.7, 0.7))
keep("FLIP", "납도 사이 — 일어서며 칼을 오른 어깨 위로 세워 넘긴다", P)

P = body(-0.12, 38, (66, 2, 0), (30, -10, 0))
leg(P, "R", -4)
leg(P, "L", 176)
grip(P, (0.1, 0.5, -0.86), (0.02, -0.32, 0.95), FULL, 0.3)
left_saya(P, -0.35, 2.0)
keep("MOUTH", "납도 — 왼손이 검집을 뒤로 끌어내리고 오른손이 앞 하늘에서 칼끝을 검집 입에 맞춘다", P)


def noto(k=0.0):
    P = body(-0.08 - 0.14 * k, 32, (48, 2 + 10 * k, 0), (14, -26 - 6 * k, 0))
    leg(P, "R", -4)
    leg(P, "L", 176)
    on_back(P, True)
    arm(P, "L", (0.1, -0.95, -0.3))
    return P


keep("NOTO", "납도 끝(딸깍) — 등 뒤로 꽂고 고개를 숙인다", noto())

# ── 공간의 이해
P = body(-0.32, 34, (44, 8, 0), (0, -26, 0))
leg(P, "R", 0, up=0.75, tilt=58)
leg(P, "L", 176)
on_back(P, lower=12)
arm(P, "L", (0.2, -0.85, -0.4))
keep("FOOTLIFT", "내딛기 전 — 앞다리를 들고 고개를 숙여 발끝을 본다(뒷발은 제자리)", P)

P = body(-0.6, 32, (44, 24, 0), (0, -14, 0), z=-0.5)
leg(P, "R", 0)
leg(P, "L", 176)
on_back(P, lower=22)
arm(P, "L", (0.2, -0.9, -0.3))
keep("FOOTDOWN", "또옥 — 든 발을 크게 내디뎌 무게를 싣는다", P)


def sprint(k=0.0):
    P = body(-0.62 - 0.12 * k, 20, (30, 42 + 2 * k, 0), (0, 6, 0), z=-1.0 + 0.15 * k)
    leg(P, "R", 0)
    leg(P, "L", 180)
    T = T_of(P).R
    grip(P, mv(T, norm((0.2, 0.9, -0.3))), mv(T, norm((-0.36, -0.5, 0.78))), 0.0, ON_BACK["y"], mv(T, (0, 0.9, 0.42)))
    arm(P, "L", (0.1, -0.97, -0.15))
    return P


keep("SET", "달리기 준비 — 앞으로 숙인 스프린트 출발. 왼손은 땅 가까이, 오른손은 칼자루", sprint())


def run(step, z):
    """step 0 = 오른발로 땅을 밀며 왼 무릎을 당김 · 1 = 오른다리가 앞으로"""
    P = body(-0.3, 10, (16 - 20 * step, 42, 0), (0, 4, 0), z=z)
    front, back = ("L", "R") if step == 0 else ("R", "L")
    leg(P, back, -178 if back == "R" else 178, up=0.2 * step)
    leg(P, front, 0, up=0.6, tilt=52)
    T = T_of(P).R
    grip(P, mv(T, norm((0.2, 0.9, -0.3))), mv(T, norm((-0.36, -0.5, 0.78))), 0.0, ON_BACK["y"], mv(T, (0, 0.9, 0.42)))
    arm(P, "L", (0.1, -0.3, -0.95) if step else (-0.15, -0.3, 0.95))
    return P


keep("RUNOFF", "박차고 나감 — 앞발로 땅을 밀며 왼다리를 당기고 왼팔은 뒤로", run(0, -4.0))


def emerge(k=0.0, r=0.0):
    P = body(-0.7 - 0.14 * k + 0.12 * r, 34, (66 + 4 * k - 12 * r, 36 + 6 * k - 4 * r, 0), (0, 6 - 8 * k - 10 * r, 0), z=-0.6 + 0.3 * r)
    keep_back(P)
    leg(P, "R", 0)
    leg(P, "L", 176)
    arm(P, "R", (-0.12, 0.36 - 0.28 * k - 0.3 * r, -0.93), g=0.4 * (1 - k) * (1 - r), s=k + r == 0)
    sword(P, (-0.2, 0.4 - 0.22 * k - 0.2 * r, -0.88), (-0.9, 0, 0.3))
    arm(P, "L", (-0.1, -0.52 - 0.1 * k - 0.3 * r, 0.85))
    return P


keep("EMERGE", "공간의 이해 — 뒷발 끝에서 칼끝까지 한 대각선으로 베며 나타난다(가장 크게). 두 팔은 앞뒤로 한 줄", emerge())


# 블링크 잔상(Fx.Phantom) — 새 자세 언어의 베기 끝들
def kesa():
    P = body(-0.62, 26, (46, 34, 0), (4, 0, 0))
    keep_back(P)
    leg(P, "R", 0)
    leg(P, "L", 178)
    arm(P, "R", (-0.6, -0.45, -0.65), g=0.3, s=True)
    sword(P, (-0.55, -0.22, -0.8), (-0.4, -0.8, 0.0))
    arm(P, "L", (-0.15, -0.35, 0.93))
    return P


def rise(air=False):
    P = body(0.9 if air else -0.3, -15, (-42, -14, 0), (0, 14, 0))
    keep_back(P)
    leg(P, "L", 0, up=1.6 if air else 0, tilt=40)
    leg(P, "R", -176, up=1.0 if air else 0, tilt=52 if air else 0)
    arm(P, "R", (0.3, 0.8, -0.5), g=0.35, s=True)
    sword(P, (0.3, 0.82, -0.48), (0.5, -0.1, 0.85))
    arm(P, "L", (-0.25, -0.7, 0.65))
    return P


def sweep():
    P = body(-0.66, 34, (72, 22, 0), (6, 2, 0))
    keep_back(P)
    leg(P, "R", 0)
    leg(P, "L", 176)
    arm(P, "R", (-0.62, -0.1, -0.78), g=0.35, s=True)
    sword(P, (-0.8, 0.04, -0.6), (-0.45, 0, 0.88))
    arm(P, "L", (0.1, -0.4, 0.92))
    return P


keep("KESA", "잔상 — 오른 어깨 위에서 왼 아래로 사선베기", kesa())
keep("RISE", "잔상 — 왼 아래에서 오른 위로 쳐올림", rise())
keep("SWEEP", "잔상 — 오른쪽에서 왼쪽으로 크게 휩쓴다", sweep())
keep("SKYRISE", "잔상 — 뛰어올라 오른 위로 쳐올림", rise(True))
keep("SIDEKESA", "잔상 — 몸을 크게 틀어 사선베기", turn(kesa(), -75))
keep("BACKSWEEP", "잔상 — 뒤돌아 휩쓸기", turn(sweep(), 165))


# ── 검집을 등에서 앞으로 옮기는 길: 오른쪽 옆을 돌린다(몸을 뚫지 않게)
def aside(y=-0.38, z=0.0, d=(0.75, -0.55, 0.3), edge=(0, 0.3, -1)):
    P = body(y, 24, (26, 2, 0), (4, -4, 0), z=z)
    leg(P, "R", -6)
    leg(P, "L", 174)
    arm(P, "R", (0.6, 0.6, -0.5))
    sword(P, d, edge, y=0.0)
    arm(P, "L", (0.2, -0.6, -0.75))
    carry(P)
    return P


keep("ASIDE", "검집을 앞으로 돌리는 사이 — 오른손이 검집째 오른쪽 옆으로 휘돌린다", aside())


# ── 도발·가드·호흡
def show(depth=0.0, k=0.0, hand_free=1.0):
    """k = 턱짓(턱을 들고 고개를 기울인다)"""
    P = body(-0.1, 12, (6 - 4 * k, -8 - 5 * k, 0), (4 - 6 * k, 12 + 12 * k, 8 + 8 * k))
    leg(P, "R", -6)
    leg(P, "L", 172)
    saya_at(P, (-0.25, 1.68, -1.3), (0, -0.88, -0.47), (0, 0.43, -0.9))
    place_sword(P, depth)
    P["_"]["depth"] = depth
    left_saya(P, 0.2, 1.4)
    if hand_free:
        arm(P, "R", (0.25, -0.95, 0.15))
        place_sword(P, depth)
    else:
        arm(P, "R", at=wpoint(P, "W", (0, -0.2, 0)))
        place_sword(P, depth)
        P["_"]["R"] = ("W", -0.2)
    return P


keep("SHOW", "도발 — 검집을 앞에 세워 짚고 엄지로 두 마디만 밀어 날을 보인다. 턱을 든다", show(0.6))


def block(k=0.0):
    P = body(-0.4 - 0.08 * k, 0, (-18, -8 - 5 * k, 0), (-4, -4, 0), z=0.3 * k)
    leg(P, "R", -4)
    leg(P, "L", 176)
    arm(P, "R", (-0.42, -0.3 - 0.05 * k, -0.86))
    sword(P, (-0.18, 0.97, -0.16 + 0.1 * k), (0, 0.16, -0.97), y=-0.2)
    left_on(P, 0.9, 3.0)
    carry(P)
    return P


keep("BLOCK", "가드 — 검집을 몸 앞에 세우고 오른손은 칼자루, 왼손은 검집을 받친다", block())


def seiza(k=0.0, laid=True):
    """k = 숨(들숨 +). laid=False: 오른손이 칼자루를 쥐고 내려놓는 중"""
    P = body(-1.44 + 0.05 * k, 8, (8, 4 - 4 * k if laid else 34, 0), (6, -18 + 10 * k, 0))
    leg(P, "R", -170, face=8)
    leg(P, "L", -174, face=8)
    saya_at(P, (1.1, -2.8, -2.1), (-0.9, 0, -0.43), (0.43, 0, -0.9))
    place_sword(P)
    if laid:
        arm(P, "R", (-0.15, -0.82, -0.55 - 0.03 * k))
    else:
        arm(P, "R", at=wpoint(P, "W", (0, 0, 0)))
        P["_"]["R"] = ("W", 0.0)
    place_sword(P)
    arm(P, "L", (0.15, -0.82, -0.55 - 0.03 * k))
    return P


keep("SEIZA", "호흡 — 정좌. 대태도는 무릎 앞에 눕히고 두 손은 허벅지 위", seiza())


# ── 반응
def recoil(k=1.0, limb=1.0):
    """k = 몸이 접힌 몫, limb = 팔다리가 튕겨 나간 몫(몸보다 늦다)"""
    P = body(-0.42 + 0.1 * k, 28, (40, 16 + 26 * k, 0), (14 * k, 2 - 32 * k, 0), z=0.9 * k)
    leg(P, "R", -2, up=0.45 * limb, tilt=20 + 34 * limb)
    leg(P, "L", 176)
    on_back(P)
    wc = weapon_cf(P, "W")
    T = T_of(P).R
    # 오른팔은 바깥 아래로, 왼팔은 가슴 앞으로 — 얼굴을 가리지 않는다
    arm(P, "R", mix(mv(T, norm((0.15, 0.7, -0.75))), (0.3, -0.35, -0.9), limb))
    P["W"] = aim(P, "W", wc.R, wc.p)
    arm(P, "L", mix((0.3, -0.5, -0.8), (-0.3, -0.4, -0.87), limb))
    return P


keep("RECOIL", "피격 — 배를 맞아 앞으로 접히고, 두 팔과 앞다리가 뒤늦게 앞으로 튕겨 나간다", recoil())


def limbo(k=0.0):
    P = body(-0.8 - 0.06 * k, 14, (24, -36 - 4 * k, 0), (0, 4, 0), z=1.6 + 0.3 * k)
    leg(P, "R", 0)
    leg(P, "L", 178)
    arm(P, "R", (-0.1, 0.35, -0.93))
    sword(P, (-0.05, -0.56 + 0.01 * k, -0.83), (0, 0.8, -0.6), y=0.0)
    carry(P)
    arm(P, "L", (-0.35, -0.75, 0.55))
    return P


keep("LIMBO", "회피 — 검집 끝을 땅에 찍고 그 축으로 몸이 낮게 뒤로 누워 흐른다", limbo())


def hang(s=0.0, l=0.0):
    """s = 몸 시계추(−1 왼 ~ 1 오른), l = 늘어진 팔다리의 시계추(몸보다 늦다)"""
    P = body(0.7, 26 + 4 * s, (30 + 7 * s, 30, 4 - 12 * s), (14, -34, -6 - 4 * s), x=0.5 * s)
    set_leg(P, "R", -40 - 50 * l, 14 + 4 * l, 0)
    set_leg(P, "L", 120 + 40 * l, 20 - 4 * l, 0)
    on_back(P)
    wc = weapon_cf(P, "W")
    arm(P, "R", (0.1 + 0.22 * l, -0.97, -0.15))
    P["W"] = aim(P, "W", wc.R, wc.p)
    arm(P, "L", (-0.1 + 0.22 * l, -0.97, 0.1))
    return P


keep("HANG", "들림 — 뒷덜미를 잡힌 듯 두 팔과 두 다리가 축 늘어져 흔들린다", hang())


def land(k=0.0):
    """k 0 = 발이 닿은 순간(다리가 옆으로 벌어지고 두 손은 아직 위) · 1 = 가장 깊이(앞뒤로 앉고 왼손이 땅 쪽)"""
    P = body(-0.25 - 0.55 * k, 32, (42, 8 + 26 * k, 0), (8, -10 + 8 * k, 0))
    leg(P, "R", -35 + 33 * k)
    leg(P, "L", 145 + 31 * k)
    on_back(P)
    wc = weapon_cf(P, "W")
    arm(P, "R", mix((0.55, 0.75, -0.4), (0.2, -0.75, -0.6), k))
    P["W"] = aim(P, "W", wc.R, wc.p)
    arm(P, "L", mix((-0.55, 0.75, -0.3), (0.15, -0.95, -0.3), k))
    return P


keep("LAND", "내려놓임 — 닿는 순간 두 다리가 벌어지고 두 손은 아직 위에 떠 있다", land())


if __name__ == "__main__":
    print("\n".join(REPORT))
