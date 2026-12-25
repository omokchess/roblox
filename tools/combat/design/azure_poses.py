"""청의 검사 자세 5판(2026-12-23 — 회사/지시/청의검사_모션_4.md). azure_gen.py 가 이 POSES 로 모션 파일을 쓴다(손으로 고치지 말 것).

사용자(4판을 보고): "너무 떨궈놓지 말라 했지 0으로 만들라 한적은 없어. 또 모션 철학을 어기기도 했고 … 내가 만든 모션들 수치를 보면 대부분 너무 떨어져있거나, 비현실적인 동작은 없어."
→ 잣대는 사용자가 손으로 짠 모션의 분포(USER). 사용자의 팔다리는 무릎·팔꿈치가 크게 옮겨 가되 몸통 상자에 닿아 있다. 그래서
  · 다리: 발이 디딘 자리(월드)를 먼저 정하고, 보이지 않는 허벅지(길이 g = 틈)가 무릎을 정한다 — 앞종아리는 서고 뒷종아리는 눕는다. 디딘 발은 미끄러지지 않는다
  · 팔: 손이 갈 자리를 먼저 정하고, 보이지 않는 윗팔(g)이 팔꿈치를 정한다 — 팔꿈치는 허리 옆, 칼 쥔 손은 자루에 붙는다
  · 칼·검집: 오른손이 칼을 정하고, 꽂힌 검집은 칼을 따라간다
좌표 = 캐릭터 공간: x 오른쪽 · y 위 · z 뒤(적은 −z).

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
    # mode = in(칼이 검집에) / drawn(뽑아 듦), depth = 뽑힌 길이, RL·LL = 다리(발 x, 발 z, 뜬 높이, 종아리 회전)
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


# ── 한도: 사용자 손 모션(Motions/Authored 다섯 직업)의 분포 ─────────────────────────
# tools/combat/limb_stats.luau 의 "== 사용자" 줄(2026-12-23) — (50%, 75%, 95%). 틈 = 팔다리 윗면 가운데 ↔ 몸통의 어깨·골반 자리(스터드),
# 빈틈 = 팔다리 상자와 몸통 상자 사이의 빈 공간, Lean = 몸통이 세로에서 기운 각(도).
# 사용자의 팔다리는 윗면이 어깨·골반에서 크게 옮겨 가도(무릎이 들리고 팔꿈치가 허리로 가도) 몸통 상자에는 거의 늘 닿아 있다.
USER = {
    "대기": {"Leg": (0.15, 0.28, 1.39), "Arm": (0.56, 1.26, 1.81), "LegAir": (0.0, 0.03, 0.18), "ArmAir": (0.0, 0.04, 0.21), "Lean": (5, 17, 51)},
    "반응": {"Leg": (0.48, 0.89, 2.14), "Arm": (1.17, 1.62, 2.15), "LegAir": (0.0, 0.0, 0.22), "ArmAir": (0.0, 0.0, 0.53), "Lean": (17, 48, 57)},
    "스킬": {"Leg": (0.41, 1.02, 2.07), "Arm": (1.17, 1.71, 2.17), "LegAir": (0.0, 0.05, 0.37), "ArmAir": (0.0, 0.0, 0.61), "Lean": (18, 41, 49)},
}
STRIKE_AIR = 1.17  # 사용자가 칼 든 팔을 뻗는 센 박(찔러찔러또찔러·검 끝을 쏘아라)의 팔 빈틈 — 준비 땐 0(접혀 있음)이다가 그 순간만 튀어나간다
SLACK = {"Leg": 0.03, "Arm": 0.03, "LegAir": 0.06, "ArmAir": 0.12, "Lean": 1.5}  # 키 사이 보간이 넘는 만큼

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


def joint2(base, end, a, pole):
    """두 마디의 가운데(팔꿈치·무릎): base 에서 a, end 에서 2(보이는 상자), pole 쪽으로 튀어나온다. → (가운데, 실제 a)"""
    v = sub(end, base)
    d = math.sqrt(sum(x * x for x in v))
    a = max(a, abs(d - FOREARM) + 0.02)  # 안 닿으면(너무 멀거나 가까우면) 숨은 마디가 늘어난다
    n = scale(v, 1 / d)
    x = (a * a - FOREARM * FOREARM + d * d) / (2 * d)
    pp = norm(sub(pole, scale(n, sum(p * q for p, q in zip(pole, n)))))
    return add(base, add(scale(n, x), scale(pp, math.sqrt(max(0.0, a * a - x * x))))), a


# ── 다리: 발이 디딘 자리(월드)가 먼저고, 보이지 않는 허벅지가 무릎을 정한다 ─────────────
SINK = 0.05  # 발바닥 모서리가 땅에 잠겨도 되는 깊이(R6 다리는 모서리로 디딘다)


def hip_pt(P, side):
    """몸통 아래 모서리의 골반 자리(월드) — 눈에 보이는 엉덩이"""
    return T_of(P).pt(HIP[side + "Leg"])


def put_leg(P, side, foot, up, R):
    """종아리 상자를 놓는다: foot = 발바닥 가운데 (x, z), up = 가장 낮은 모서리가 땅에서 뜬 높이, R = 회전"""
    limb, r = side + "Leg", P["Root"]
    f = (foot[0], -3 - SINK + up + 0.5 * (abs(R[1][0]) + abs(R[1][2])), foot[1])
    rc = CF(pelvis(r[4], 0), (r[0], r[1] + lift(P), r[2]))
    hidden(P, limb, rc.pt(HIP[limb]), rc.R, add(f, mv(R, (0, FOREARM, 0))), R)
    P["Root"] = (r[0], round(rc.p[1] - lift(P), 3), r[2], 0, r[4], 0)
    P["_"][side + "L"] = (foot[0], foot[1], up, R)


SHIN = 0.1  # 앞다리 정강이도 이만큼은 뒤로 눕는다(6도)


def leg(P, side, foot, g=0.5, knee=(0, 0.1, -1), up=0.0, face=None, shin=None):
    """발을 foot = (x, z)(월드, 앞 = −z)에 디딘다. g = 허벅지 길이(= 눈에 보이는 틈), knee = 무릎이 나가는 쪽(월드), up = 발이 뜬 높이.
    shin = 종아리가 앞으로 기운 각(도, 0 = 곧추) — 주면 g 대신 이것이 무릎을 정한다(무게를 받치는 앞다리)"""
    hip, R = hip_pt(P, side), ry(P["Root"][4] * 0.4 if face is None else face)
    face0 = R
    if shin is not None:
        a = math.radians(shin)
        put_leg(P, side, foot, up, turn_to(face0, (0, -math.cos(a), math.sin(a))))
        return
    for _ in range(12):
        f = (foot[0], -3 - SINK + up + 0.5 * (abs(R[1][0]) + abs(R[1][2])), foot[1])
        k, _g = joint2(hip, f, g, knee)
        d = norm(sub(f, k))
        # 두 정강이는 같은 쪽으로 기운다(2026-12-25 사용자): 발은 무릎보다 앞으로 나가지 않고 옆으로도 거의 벌어지지 않는다.
        # 넓은 디딤은 보이지 않는 허벅지가 벌어져 만든다. 검사 = tools/combat/shin_stats.luau
        turn = ry(face or 0)  # 도는 몸(난무)은 달려가는 쪽이 앞
        d = mv(tr(turn), d)
        R = turn_to(face0, norm(mv(turn, (max(-0.1, min(0.1, d[0])), d[1], max(SHIN, d[2])))))
    put_leg(P, side, foot, up, R)


def dangle(P, side, d, g=0.15):
    """늘어진 다리: 엉덩이에서 d(월드) 쪽으로 g 떨어져 매달린다"""
    d = norm(d)
    R = turn_to(ry(P["Root"][4] * 0.4), d)
    f = add(hip_pt(P, side), scale(d, g + FOREARM))
    put_leg(P, side, (f[0], f[2]), f[1] + 3 + SINK - 0.5 * (abs(R[1][0]) + abs(R[1][2])), R)


# ── 팔: 손이 갈 자리가 먼저고, 보이지 않는 윗팔이 팔꿈치를 정한다 ─────────────
ELBOW = {"R": (0.3, -1.0, 0.25), "L": (-0.3, -1.0, 0.25)}  # 팔꿈치가 나가는 쪽(몸통 공간): 허리 옆 아래 조금 뒤


def arm(P, side, d=None, reach=1.9, g=0.6, elbow=None, at=None, front=None):
    """손을 어깨에서 d(월드) 쪽으로 reach 떨어진 곳(또는 at)에. g = 윗팔 길이(= 눈에 보이는 틈), elbow = 팔꿈치가 나가는 쪽(몸통 공간)"""
    T, sh = T_of(P), shoulder_pt(P, side)
    want = at or add(sh, scale(norm(d), reach))
    k, _g = joint2(sh, want, g, mv(T.R, elbow or ELBOW[side]))
    d = norm(sub(want, k))
    hidden(P, side + "Arm", sh, T.R, k, box_R(d, front(T, d) if callable(front) else front or ((0, 0, -1) if abs(d[2]) < 0.8 else (0, 1, 0))))


def shoulder_pt(P, side):
    return T_of(P).pt(SHOULDER[side + "Arm"])


# ── 칼·검집 ─────────────────────────────────────────
# 왼 허리에 찬 자리(2026-12-25 사용자: "검을 저렇게 놓고 있으면, 검집 회수는 어떻게 해?" → 등에서 왼 허리로. 날은 위).
# 입은 골반 왼 앞(몸통 공간), 끝은 뒤 아래로 늘어진다 — 방향은 몸통이 숙여도 함께 숙지 않는다(끈에 매달려 있으니 몸통의 돌기만 따른다)
HIP_AT = (-1.24, -0.5, -0.9)
GRAB_AT, GRAB_TO = (-1.0, -0.3, -0.8), (-0.75, -0.3, 0.8)  # 칼자루를 쥘 때: 오른팔이 닿게 검집을 배 앞으로 돌려 낸다(팔 틈 1.17 → 0.46)
REST_AT = (-1.25, -0.85, -0.7)  # 서 있을 때는 한 뼘 낮게(왼팔을 편하게 내려 얹는다)
REST = (-0.12, -0.38, 0.92)  # 늘어뜨린 채
READY = (-0.36, -0.3, 0.88)  # 칼자루를 쥐면 자루가 몸 가운데로 온다
SAYA_LOW = -2.85  # 검집 끝이 내려갈 수 있는 높이(땅 = −3)
HILT = -0.35  # 오른손이 꽂힌 칼자루를 쥐는 자리(무기 y)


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


def pull_line(P, d, depth, y=0.3, edge=(0, 1, 0), through=(-1.2, -0.4, -0.85), **kw):
    """긴 칼이 막 빠지는/들어가는 순간: 오른손은 앞(d)으로 뻗고, 검집은 손과 왼 허리 앞(through, 몸통 공간)을 잇는 한 줄 위에서 뒤로 당겨져 있다"""
    arm(P, "R", d, **kw)
    grip(P, d, sub(T_of(P).pt(through), hand(P, "R")), depth, y, edge, **kw)


def on_hip(P, held=False, depth=0.0, s=None, left=True, pull=0.0, y=HILT, at=HIP_AT, hand=(0.8, (-0.8, -0.4, 0.7)), **kw):
    """대태도를 왼 허리에 찬다. held = 오른손이 칼자루를 쥠, depth = 뽑힌 길이, left = 왼손이 검집 입을 잡음, pull = 검집을 뒤로 당긴 길이.
    s = 입 → 끝 방향(몸통이 돈 만큼만 돈 공간). 끝이 땅에 걸리면 걸린 만큼 든다"""
    T = T_of(P)
    ex = mv(T.R, (1, 0, 0))
    ez = norm(cross(ex, (0, 1, 0)))
    s = s or (READY if held else REST)
    for i in range(30):
        d = norm((s[0], s[1] + 0.03 * i, s[2]))
        w = norm(add(add(scale(ex, d[0]), (0, d[1], 0)), scale(ez, d[2])))
        set_back(P, frame(w, (0, 1, 0)), add(T.pt(at), scale(w, pull)))
        if saya_point(P, 4.95)[1] >= SAYA_LOW:
            break
    place_sword(P, depth)
    if held:
        arm(P, "R", at=wpoint(P, "W", (0, y, 0)), **{"g": 1.0, "elbow": (0.6, -0.8, -0.3), **kw})
        place_sword(P, depth)
    P["_"].update(R=("W", y) if held else None, mode="in", depth=depth)
    if left:
        left_saya(P, 0.2, 1.2, g=hand[0], elbow=hand[1])


def keep_hip(P, s=None, at=HIP_AT):
    """검집만 허리에(칼은 뽑아 든 자세 — sword 보다 먼저 부른다)"""
    Q = dict(P)
    Q["_"] = dict(P["_"])
    on_hip(Q, s=s, left=False, at=at)
    P["O"] = Q["O"]


def sword(P, dir_w, edge_w, y=0.0):
    """오른손에 쥔 칼을 월드 방향으로. y = 쥔 자리(무기 y — 검집째 들 땐 검집 입 1.3 쯤을 쥔다)"""
    d = norm(dir_w)
    P["W"] = aim(P, "W", frame(d, edge_w), sub(hand(P, "R"), scale(d, y)))
    P["_"].update(R=("W", y), mode="drawn")


def edge_from(Q, d):
    """자세 Q 의 칼을 가장 짧게 돌려 d 를 보게 했을 때의 날 방향"""
    return mv(turn_to(weapon_cf(Q, "W").R, scale(norm(d), -1)), (0, 0, -1))


def left_on(P, lo=-1.25, hi=-0.45, g=0.95, elbow=None):
    """왼손을 칼에 — 무기 y 가 lo~hi 인 자리 중 팔이 가장 잘 닿는 곳(낮은 쪽 먼저)"""
    sh = shoulder_pt(P, "L")
    at = lambda y: wpoint(P, "W", (0, y, sori(y)))  # noqa: E731
    y = min([lo + (hi - lo) * i / 16 for i in range(17)], key=lambda y: (round(max(0.0, abs(dist(at(y), sh) - FOREARM) - g), 3), y))
    arm(P, "L", at=at(y), g=g, elbow=elbow)
    P["_"]["L"] = ("W", y)


def left_saya(P, lo=0.3, hi=3.2, g=0.9, elbow=None):
    """왼손을 검집에 — 입에서 끝 쪽 lo~hi 중 팔이 닿는 가장 입 가까운 자리"""
    sh = shoulder_pt(P, "L")
    ys = [lo + (hi - lo) * i / 30 for i in range(31)]
    y = min(ys, key=lambda y: (max(0.0, abs(dist(saya_point(P, y), sh) - FOREARM) - g), y))
    arm(P, "L", at=saya_point(P, y), g=g, elbow=elbow)
    P["_"]["L"] = ("O", y)


def carry(P):
    """검집째 들기: 쥔 칼에 검집을 씌운다"""
    saya_of_sword(P)
    P["_"].update(mode="in", depth=0.0)



def turn(P, a):
    """온몸을 a도 돌린다(잔상 변주)"""
    Q = dict(P)
    r = P["Root"]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    Q["Root"] = (c * r[0] + s * r[2], r[1], c * r[2] - s * r[0], r[3], r[4] + a, r[5])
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


def gaps(P):
    """팔·다리마다 (틈, 빈틈): 틈 = 윗면 가운데 ↔ 몸통의 어깨·골반 자리, 빈틈 = 두 상자 사이(tools/combat/limb_stats.luau 와 같은 잣대)"""
    w = solve(P)
    T, out = w["Torso"], {}
    for limb, j in list(SHOULDER.items()) + list(HIP.items()):
        L = w[limb]
        C = CF(mm(tr(T.R), L.R), mv(tr(T.R), sub(L.p, T.p)))  # 몸통 공간의 팔다리
        Ci = C.inv()
        far = dist(C.pt((0, 1, 0)), j)
        a = (0, 0, 0)
        for _ in range(14):
            q = Ci.pt(a)
            b = C.pt((max(-0.5, min(0.5, q[0])), max(-1, min(1, q[1])), max(-0.5, min(0.5, q[2]))))
            a = (max(-1, min(1, b[0])), max(-1, min(1, b[1])), max(-0.5, min(0.5, b[2])))
        out[limb] = (far, dist(a, b))
    return out


def measure(P):
    """한 순간의 잣대 다섯(USER 와 같은 이름)"""
    g = gaps(P)
    return {"Leg": max(g["RLeg"][0], g["LLeg"][0]), "Arm": max(g["RArm"][0], g["LArm"][0]),
            "LegAir": max(g["RLeg"][1], g["LLeg"][1]), "ArmAir": max(g["RArm"][1], g["LArm"][1]), "Lean": lean(P)}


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
    g = gaps(P)
    REPORT.append("%-11s 틈 팔 %.2f/%.2f 다리 %.2f/%.2f  빈틈 %.2f/%.2f %.2f/%.2f  기울기 %2.0f  칼·검집 아래 %5.2f  몸 아래 %5.2f  파고듦 %s" % (
        (name,) + tuple(g[k][0] for k in ("RArm", "LArm", "RLeg", "LLeg")) + tuple(g[k][1] for k in ("RArm", "LArm", "RLeg", "LLeg")) + (lean(P), low, body_low(P), n or "-")))


# ── 자세 ─────────────────────────────────────────
# 함수의 k: 0 = 그 순간, 1 = 버팀에서 무게가 가장 깊이 실린 순간(후딜레이 앞 1/3). 센 박 자세는 r 도 받는다: 1 = 힘이 빠져 팔이 몸 쪽으로 끌려온 순간(뒤 2/3 끝)
# 사용자 자세의 뼈대: 앞무릎은 몸통 앞에 붙어 서고(종아리 거의 수직), 뒷무릎은 엉덩이 밑에서 뒤로 눕는다. 팔꿈치는 허리 옆, 팔뚝이 몸을 스쳐 앞으로.
NF, NB = (0.48, -0.2), (-0.48, 0.38)  # 대기: 발은 골반 바로 밑(∧ 로 벌리면 슬롭 티 — 2026-12-25 사용자)
RF, LB = (0.5, -0.95), (-0.55, 1.25)  # 디딘 자리: 앞에 선 오른발, 뒤의 왼발 — 제자리 동작은 전부 이 두 자리를 밟는다(발 미끄러짐 없음)
BACKARM = (-0.35, -0.6, -0.8)  # 뒤로 흘린 왼팔의 팔꿈치: 숙인 몸의 갈비뼈 옆(월드 아래)
KNEEL = (0, -0.75, -0.65)  # 뒷무릎이 나가는 쪽: 아래 앞(종아리가 땅으로 눕는다)


def mix(a, b, r):
    return tuple(x + (y - x) * r for x, y in zip(a, b))


# 대기(2026-12-25): 왼 허리에 찬 대태도 — 왼손은 검집 입에 얹고 오른팔은 늘어뜨린다. 오른발이 앞, 왼 어깨가 앞(걷던 채 멈춘 꼬임)이라 뽑으면 몸이 풀리며 돈다
HANGING = ((0.05, -1, 0.04), 1.98, 0.15)


def stance(k=0.0):
    """k = 들숨: 몸통·고개만 숨쉰다"""
    P = body(-0.05 + 0.03 * k, -4, (-9, 3 - 2 * k, 0), (3, 1 + k, 0))
    leg(P, "R", NF, shin=4)
    leg(P, "L", NB, shin=8)
    arm(P, "R", *HANGING)
    on_hip(P, at=REST_AT, hand=(0.35, (-0.35, -1.0, 0.5)))
    return P


keep("STANCE", "대기 — 왼 허리에 찬 대태도의 검집 입에 왼손을 얹고, 오른팔은 늘어뜨린 채 가만히 적을 본다. 검집 끝은 뒤 아래로 늘어진다", stance())


def grab(depth=0.0, look=(4, 0, 0), y=-0.2):
    P = body(y, -2, (4, 11, 0), look)
    leg(P, "R", NF, shin=8)
    leg(P, "L", NB, shin=16)
    on_hip(P, True, depth, s=GRAB_TO, at=GRAB_AT, g=0.45, hand=(0.5, (-0.5, -0.8, 0.5)))
    return P


keep("GRAB", "칼자루를 쥔다 — 한 뼘 가라앉으며 늘어졌던 오른손이 배 앞을 건너 칼자루를 문다", grab())


# ── 검집 타격: 허리에서 검집째 끌러 왼쪽 뒤로 감고 → 왼쪽을 낮게 훑어 → 아래에서 위로. 오른발이 물러났다가 치면서 크게 내딛는다
COIL_L, COIL_R = (-0.5, -0.1), (0.55, 1.45)


def coil(k=0.0):
    P = body(-0.4 - 0.07 * k, 12 + 4 * k, (38 + 10 * k, 20 + 5 * k, 0), (6, 4, 4), z=0.25 + 0.12 * k)
    leg(P, "L", COIL_L, shin=0)
    leg(P, "R", COIL_R, 0.45, KNEEL)
    arm(P, "R", (-0.9, -0.62, -0.05 + 0.15 * k), 2.2, 0.5, (0.3, -0.6, -1))
    sword(P, (-0.4, -0.02, 0.92), (0, 1, 0), y=0.6)
    carry(P)
    left_saya(P, 0.2, 2.4, g=0.5, elbow=(-0.8, -0.4, 0.7))
    return P


keep("COIL", "검집 타격 준비 — 오른발을 물리며 몸을 왼쪽으로 감아, 허리에서 끌러 낸 검집을 두 손으로 왼 뒤에 길게 재운다", coil())

P = body(-0.42, 14, (26, 20, 0), (0, 8, 0), z=-0.15)
leg(P, "L", COIL_L, shin=4)
leg(P, "R", (0.6, 0.45), 0.4, up=0.25)
arm(P, "R", (-0.55, -0.6, -0.6), 2.15, 0.5, (0.3, -0.6, -1))
sword(P, (-0.86, -0.22, -0.46), (0.1, 0.8, -0.5), y=0.6)
carry(P)
arm(P, "L", (-0.45, -0.75, 0.2), 1.95, 0.35)
keep("SCOOP", "검집 타격 사이 — 뒷발이 앞으로 나가며 검집이 왼쪽을 낮게 훑는다(뒤 → 옆 → 앞)", P)


def upper(k=0.0, r=0.0):
    P = body(-0.24 - 0.2 * k + 0.08 * r, 20, (46 + 6 * k - 8 * r, -8 + 18 * k + 2 * r, 0), (4, 12 - 8 * k - 8 * r, 4), z=-0.7 - 0.28 * k - 0.06 * r)
    leg(P, "R", (0.5, -1.55), shin=5)
    leg(P, "L", COIL_L, 0.4, (0, -0.4, -1))
    arm(P, "R", (-0.1, 0.36 - 0.24 * k - 0.12 * r, -0.9), 2.1 - 0.06 * k - 0.05 * r, 0.22)
    sword(P, (0.15, 0.86 - 0.14 * k - 0.2 * r, -0.5 - 0.15 * k - 0.15 * r), (0.6, 0.35, 0.7), y=0.6)
    arm(P, "L", (-0.35, -0.6 - 0.1 * r, 0.7 - 0.3 * r), 1.98, 0.25, (-0.6, -0.2, 0.9))
    carry(P)
    return P


keep("UPPER", "검집 타격 — 오른발로 파고들며 왼 아래에서 위로 턱을 올려친다. 앞무릎이 솟고 오른팔과 검집이 앞 하늘로 한 줄, 왼팔은 뒤로", upper())


# ── 집중 베기
def cheek(depth=0.0, k=0.0):
    """k = 돌진하는 몸(앞으로 더 숙인다)"""
    P = body(-0.5 - 0.06 * k, 8, (4 + 8 * k, 28 + 8 * k, 0), (4, 0, 4), z=0.03 - 0.2 * k)
    leg(P, "R", RF, shin=0)
    leg(P, "L", LB, 0.5, KNEEL)
    on_hip(P, True, depth)
    return P


keep("CHEEK", "집중 베기 준비 — 낮게 웅크려 왼손은 검집 입을, 오른손은 칼자루를 쥔다. 검집은 왼 뒤로 뻗고 칼은 조금 뽑혀 있다", cheek(0.8))

P = body(-0.6, 42, (62, 30, 0), (2, 2, 4), z=-0.45)
leg(P, "R", (0.5, -1.45), shin=0)
leg(P, "L", (-0.55, 1.0), 0.6, KNEEL, up=0.1)
pull_line(P, (0.05, -0.12, -0.98), FULL, edge=(-0.9, 0.4, -0.2), reach=2.5, g=1.4, elbow=(0.3, -1, 0.1))
left_saya(P, -0.3, 1.5, g=1.2)
keep("BARE", "집중 베기 뽑은 순간 — 허리가 돌며 오른손은 앞으로, 왼손은 검집을 뒤로 잡아채 칼끝이 막 빠진다", P)

P = body(-0.62, 15, (20, 26, 0), (6, 4, 0), z=0.1)
keep_hip(P)
leg(P, "R", (0.55, -0.3), 0.95, up=0.2)
leg(P, "L", (-0.55, 0.8), 0.7, (0, 0, -1), up=0.3)
arm(P, "R", (-0.1, -0.1, -0.98), 2.45, 1.3)
sword(P, (-0.55, 0.05, -0.83), (0.83, 0.1, -0.55))
arm(P, "L", (-0.5, -0.7, 0.2), 1.8, 0.85)
keep("LEAD", "집중 베기 사이 — 두 발이 엇갈려 지나가며 칼이 앞을 겨눈다(베기 시작)", P)

P = body(-0.64, -5, (-22, 27, 0), (10, 4, 0), z=0.1)
keep_hip(P)
leg(P, "R", (0.6, 1.1), 0.8, (0, -0.2, -1), up=0.2)
leg(P, "L", (-0.5, -0.5), 1.0, up=0.2)
arm(P, "R", (0.97, -0.25, -0.15), 2.4, 1.3)
sword(P, (0.97, 0.02, -0.2), (0.2, 0.0, 0.98))
arm(P, "L", (-0.2, -0.5, -0.75), 1.7, 0.9)
keep("FLANK", "집중 베기 사이 — 칼이 오른쪽을 수평으로 가른다", P)

PASS_L = (-0.5, -1.25)


def cut_pass(k=0.0, r=0.0):
    P = body(-0.54 - 0.07 * k + 0.1 * r, -25, (-56 - 8 * k + 14 * r, 34 + 6 * k - 6 * r, 0), (0, 4 - 8 * k - 8 * r, 0), z=0.05 - 0.45 * k - 0.12 * r)
    keep_hip(P, (-0.7, -0.05, 0.7), (-1.4, 0.55, -0.5))
    leg(P, "L", PASS_L, shin=4 - 6 * k - 6 * r)
    leg(P, "R", (0.6, 1.75), 0.75, KNEEL)
    arm(P, "R", (0.25, 0.0 - 0.2 * k - 0.35 * r, 0.95), 2.5 - 0.35 * k - 0.3 * r, 1.35 - 0.2 * k - 0.15 * r, (0.6, -1, 0.3))
    sword(P, (0.1, 0.24 - 0.14 * k - 0.28 * r, 0.95), (0.6, 0.6, -0.4))
    arm(P, "L", (0.2, -0.45 - 0.2 * r, -0.9), 1.85 - 0.2 * r, 0.95)
    return P


keep("PASS", "집중 베기 — 왼무릎으로 파고들어 지나가며 한 손으로 가로 베어 오른팔과 칼이 뒤로 길게 한 줄, 왼손은 앞으로", cut_pass())


# ── 진 발도술
def kneel(depth=0.0, k=0.0):
    P = body(-0.7 - 0.06 * k, 6, (2 + 4 * k, 20 + 6 * k, 0), (4, -24 + 24 * min(1, depth), 0), z=-0.08 - 0.08 * k)
    leg(P, "R", RF, shin=0)
    leg(P, "L", LB, 0.55, KNEEL)
    on_hip(P, True, depth)
    return P


keep("KNEEL", "진 발도술 준비 — 뒷무릎을 땅에 대고 주저앉아 고개를 숙이고, 왼손은 검집 입에, 오른손은 허리의 칼자루에", kneel())

P = body(-0.42, 38, (60, 6, 0), (0, 10, 0))
leg(P, "R", RF, shin=0)
leg(P, "L", LB, 0.45, (0, -0.4, -1))
pull_line(P, (0.05, 0.3, -0.95), FULL + 0.15, reach=2.6, g=1.4, elbow=(0.6, -1, -0.2))
left_saya(P, -0.3, 1.5, g=1.2)
keep("UNSHEATHE", "진 발도술 뽑은 순간 — 일어서며 오른손은 앞 위로, 왼손은 검집을 뒤 아래로 끌어 칼끝이 빠진다", P)


def arch(k=0.0):
    P = body(-0.12, 10, (14, -18 - 7 * k, 0), (0, 10, 0), z=0.25 + 0.15 * k)
    keep_hip(P)
    leg(P, "R", (0.5, -0.5 - 0.1 * k), 0.6 + 0.12 * k, up=0.3 + 0.25 * k)
    leg(P, "L", LB, 0.3, (0, -0.2, -1))
    arm(P, "R", (-0.42, 0.85, 0.1 + 0.12 * k), 1.75, 0.85, (0.7, 0.2, -1))
    sword(P, (0.0, 0.3 - 0.12 * k, 0.95), (0, 0.95, -0.3))
    left_on(P, elbow=(-0.7, 0.2, -1))
    return P


keep("ARCH", "진 발도술 — 앞무릎이 들리고 몸이 활처럼 젖혀지며, 팔꿈치를 앞으로 굽힌 두 손이 칼을 머리 뒤로 넘긴다", arch())

P = body(-0.3, 26, (40, -2, 0), (0, 10, 0), z=0.1)
keep_hip(P)
leg(P, "R", (0.5, -0.8), 0.6, up=0.2)
leg(P, "L", LB, 0.4, (0, -0.4, -1))
arm(P, "R", (-0.1, 0.55, -0.85), 2.3, 1.1)
sword(P, (-0.85, 0.5, 0.1), edge_from(POSES["UNSHEATHE"], (-0.85, 0.5, 0.1)))
arm(P, "L", (-0.2, 0.0, -0.9), 1.8, 0.8)
keep("LIFT", "진 발도술 사이 — 빠진 칼이 왼쪽으로 돌며 머리 위로 올라가고 왼손이 자루를 찾아간다", P)

P = body(-0.44, 8, (10, 16, 0), (0, 4, 0), z=-0.4)
keep_hip(P)
leg(P, "R", (0.5, -1.6), 1.0, up=0.2)
leg(P, "L", LB, 0.6, (0, -0.4, -1))
arm(P, "R", (-0.4, 0.62, -0.6), 2.4, 1.0, (0.7, -0.2, -0.8))
sword(P, (0.0, 0.92, -0.4), (0, 0.4, 0.92))
left_on(P, elbow=(-0.7, -0.2, -0.8))
keep("CREST", "진 발도술 사이 — 앞발이 나가며 칼이 머리 위 꼭대기를 넘는다", P)


def cleave(k=0.0, r=0.0):
    P = body(-0.64 - 0.07 * k + 0.1 * r, 20, (36 - 8 * k - 6 * r, 44 - 5 * k - 4 * r, 0), (0, 4 - 6 * k - 8 * r, 0), z=-0.8 - 0.48 * k - 0.1 * r)
    keep_hip(P, (-0.55, -0.2, 0.8))
    leg(P, "R", (0.55, -2.0), shin=5 - 7 * k - 5 * r)
    leg(P, "L", LB, 0.85, KNEEL)
    arm(P, "R", (-0.5, -0.28 - 0.12 * k - 0.12 * r, -0.8), 2.5 - 0.3 * k - 0.3 * r, 1.4 - 0.2 * k - 0.15 * r)
    sword(P, (0.0, -0.3 + 0.02 * k + 0.02 * r, -0.95), (0, -0.95, 0.3))
    left_on(P, g=1.1)
    return P


keep("CLEAVE", "진 발도술 — 오른발을 크게 내딛어 뒷무릎을 끌며 내려앉고 두 손으로 내리벤다. 칼은 앞으로 길게 땅과 나란히", cleave())


# ── 발도술의 절정
def prowl(depth=0.0, k=0.0, x=0.0):
    """k = 더 깔림, x = 떨림(좌우)"""
    d = min(1, depth / 3)
    P = body(-0.58 - 0.06 * k, 10 + 10 * d, (6 + 24 * d, 34 + 3 * k, 0), (6, 2, 0), x=x, z=-0.02 - 0.08 * k)
    leg(P, "R", RF, shin=0)
    leg(P, "L", (-0.6, 1.6), 0.6, KNEEL)
    on_hip(P, True, depth, mix(READY, (-0.6, -0.1, 0.8), d), pull=0.7 * d, g=1.0 + 0.4 * d)
    return P


keep("PROWL", "발도술의 절정 준비 — 낮게 웅크려 허리에서 칼을 절반 뽑고 '챙' 멈춘다. 드러난 날이 배 앞에 한 줄", prowl(2.6))


def zan(k=0.0, r=0.0):
    P = body(-0.63 - 0.08 * k + 0.1 * r, 24, (48, 47 - 9 * k - 2 * r, 0), (0, 4 - 6 * k - 10 * r, 0), z=-0.62 - 0.55 * k - 0.12 * r)
    keep_hip(P)
    leg(P, "R", (0.55, -1.85), shin=6 - 8 * k - 6 * r)
    leg(P, "L", (-0.6, 1.35), 0.9, KNEEL)
    arm(P, "R", (-0.38, -0.42 - 0.1 * r, -0.85), 2.6 - 0.62 * k - 0.2 * r, 1.5 - 0.45 * k - 0.1 * r)
    sword(P, (0.0, 0.02, -1.0), (1.0, -0.15, 0.0))
    arm(P, "L", (-0.25, -0.85 - 0.1 * k - 0.1 * r, 0.6), 1.95 - 0.2 * r, 0.95, BACKARM)
    return P


keep("ZAN", "베고 지나간 끝(사용자 그림) — 아주 낮게, 앞무릎은 가슴에 붙고 뒷다리는 땅을 끌며, 칼은 땅 가까이 앞으로 수평. 왼팔은 뒤로", zan())


# ── 납도(뽑은 칼을 되돌리는 공통 꼬리)
def flip(right=RF, left=LB, z=0.0, d=(-0.8, 0.45, -0.35), edge=(0.35, 0.9, 0.3)):
    """right·left = 이때 디딘 발(친 자세에서 한 발씩 돌아온다)"""
    P = body(-0.24, 24, (30, 4, 0), (12, -8, 0), z=z)
    keep_hip(P)
    leg(P, "R", right, 0.45)
    leg(P, "L", left, 0.4, (0, -0.3, -1))
    arm(P, "R", (0.1, -0.05, -1), 2.2, 1.0)
    sword(P, d, edge)
    left_saya(P, 0.0, 1.2, g=0.9)
    return P


keep("FLIP", "납도 사이 — 일어서며 칼을 왼쪽으로 눕혀 돌리고 왼손은 검집 입을 찾는다", flip())

P = body(-0.22, 38, (60, 6, 0), (30, -14, 0))
leg(P, "R", RF, 0.42)
leg(P, "L", LB, 0.35, (0, -0.3, -1))
pull_line(P, (0.0, -0.05, -0.99), FULL, reach=2.1, g=1.1, elbow=(0.3, -1, 0.1))
left_saya(P, -0.35, 2.0, g=1.0)
keep("MOUTH", "납도 — 왼손이 검집 입을 내밀어 칼끝을 받고, 오른손은 앞으로 뻗어 칼을 검집과 한 줄로 놓는다", P)


def noto(k=0.0):
    P = body(-0.2 - 0.12 * k, 2, (0, 8 + 8 * k, 0), (18, -22 - 6 * k, 0))
    leg(P, "R", RF, 0.4)
    leg(P, "L", LB, 0.35, (0, -0.3, -1))
    on_hip(P, True)
    return P


keep("NOTO", "납도 끝(딸깍) — 왼 허리에 밀어 넣고 고개를 숙인다", noto())

# ── 공간의 이해
SET_R = (0.5, -1.5)
P = body(-0.3, -2, (-10, 8, 0), (0, -26, 0), z=0.1)
leg(P, "R", (0.5, -1.35), up=0.6, shin=-4)
leg(P, "L", LB, 0.35, (0, -0.3, -1))
arm(P, "R", *HANGING)
on_hip(P)
keep("FOOTLIFT", "내딛기 전 — 앞무릎을 들고 고개를 숙여 발끝을 본다(뒷발은 제자리)", P)

P = body(-0.54, -2, (-6, 22, 0), (0, -14, 0), z=-0.45)
leg(P, "R", SET_R, shin=0)
leg(P, "L", LB, 0.6, (0, -0.5, -1))
arm(P, "R", (0.05, -1, -0.1), 1.95, 0.5)
on_hip(P)
keep("FOOTDOWN", "또옥 — 든 발을 크게 내디뎌 무게를 싣는다", P)


def sprint(k=0.0):
    P = body(-0.62 - 0.07 * k, 8, (4, 37 + 2 * k, 0), (0, 6, 0), z=-0.75 - 0.08 * k)
    leg(P, "R", SET_R, shin=0)
    leg(P, "L", LB, 0.7, KNEEL)
    on_hip(P, True)
    return P


keep("SET", "달리기 준비 — 앞으로 숙인 스프린트 출발. 왼손은 검집 입, 오른손은 칼자루", sprint())


def run(step, z):
    """step 0 = 오른발로 땅을 밀며 왼 무릎을 당김 · 1 = 오른다리가 앞으로"""
    P = body(-0.35, 10, (14 - 20 * step, 38, 0), (0, 4, 0), z=z)
    front, back = ("L", "R") if step == 0 else ("R", "L")
    x = 0.5 if front == "R" else -0.5
    leg(P, back, (-x, z + 1.7), 0.7, (0, -0.4, -1), up=0.1)
    leg(P, front, (x, z - 0.9), 1.1, (0, 0.3, -1), up=0.6)
    on_hip(P, True)
    return P


keep("RUNOFF", "박차고 나감 — 앞발로 땅을 밀며 왼무릎을 당긴다. 두 손은 허리의 칼에", run(0, -3.4))


def emerge(k=0.0, r=0.0):
    P = body(-0.6 - 0.05 * k + 0.1 * r, 34, (58 + 4 * k - 12 * r, 38 + 3 * k - 6 * r, 0), (0, 6 - 8 * k - 10 * r, 0), z=-0.68 - 0.6 * k - 0.15 * r)
    keep_hip(P)
    leg(P, "R", (0.55, -2.05), shin=6 - 8 * k - 6 * r)
    leg(P, "L", (-0.6, 1.2), 0.9, KNEEL)
    arm(P, "R", (-0.42, 0.1 - 0.2 * k - 0.35 * r, -0.9), 2.55 - 0.85 * k - 0.15 * r, 1.55 - 0.5 * k - 0.1 * r)
    sword(P, (-0.2, 0.4 - 0.22 * k - 0.2 * r, -0.88), (-0.9, 0, 0.3))
    arm(P, "L", (-0.25, -0.8 - 0.1 * k - 0.15 * r, 0.65), 2.0 - 0.2 * r, 0.95, BACKARM)
    return P


keep("EMERGE", "공간의 이해 — 뒷발 끝에서 칼끝까지 한 대각선으로 베며 나타난다(가장 크게). 두 팔은 앞뒤로 한 줄", emerge())


# 블링크 잔상(Fx.Phantom) — 새 자세 언어의 베기 끝들
def kesa():
    P = body(-0.74, 26, (42, 36, 0), (4, 0, 0), z=-0.4)
    keep_hip(P)
    leg(P, "R", (0.55, -1.65), shin=5)
    leg(P, "L", LB, 0.7, KNEEL)
    arm(P, "R", (-0.5, -0.45, -0.65), 2.5, 1.4)
    sword(P, (-0.55, -0.22, -0.8), (-0.4, -0.8, 0.0))
    arm(P, "L", (-0.2, -0.4, 0.9), 1.95, 0.95, BACKARM)
    return P


def rise(air=False):
    P = body(1.0 if air else -0.35, -15, (-38, -10, 0), (0, 14, 0))
    keep_hip(P)
    leg(P, "L", (-0.5, -1.05), up=1.5 if air else 0, shin=3)
    leg(P, "R", (0.55, 1.4), 0.7, (0, -0.4, -1), up=0.9 if air else 0)
    arm(P, "R", (0.25, 0.6, -0.6), 2.5, 1.35)
    sword(P, (0.3, 0.82, -0.48), (0.5, -0.1, 0.85))
    arm(P, "L", (-0.3, -0.7, 0.55), 1.9, 0.85)
    return P


def sweep():
    P = body(-0.76, 34, (62, 27, 0), (6, 2, 0), z=-0.4)
    keep_hip(P)
    leg(P, "R", (0.55, -1.65), shin=5)
    leg(P, "L", LB, 0.7, KNEEL)
    arm(P, "R", (-0.7, -0.25, -0.65), 2.5, 1.4)
    sword(P, (-0.8, 0.04, -0.6), (-0.45, 0, 0.88))
    arm(P, "L", (0.0, -0.45, 0.9), 1.95, 0.95, BACKARM)
    return P


keep("KESA", "잔상 — 오른 어깨 위에서 왼 아래로 사선베기", kesa())
keep("RISE", "잔상 — 왼 아래에서 오른 위로 쳐올림", rise())
keep("SWEEP", "잔상 — 오른쪽에서 왼쪽으로 크게 휩쓴다", sweep())
keep("SKYRISE", "잔상 — 뛰어올라 오른 위로 쳐올림", rise(True))
keep("SIDEKESA", "잔상 — 몸을 크게 틀어 사선베기", turn(kesa(), -75))
keep("BACKSWEEP", "잔상 — 뒤돌아 휩쓸기", turn(sweep(), 165))


# ── 검집째 허리에서 앞으로 옮기는 길: 왼쪽 옆을 돌린다(몸을 뚫지 않게)
def aside(y=-0.38, z=0.0, d=(-0.9, -0.2, 0.35), edge=(0, 1, 0), right=RF, left=LB, up=0.0):
    P = body(y, 14, (20, 8, 0), (4, -4, 0), z=z)
    leg(P, "R", right, 0.55, up=up)
    leg(P, "L", left, 0.45, (0, -0.3, -1))
    arm(P, "R", (-0.4, -0.2, -0.9), 2.15, 0.45, (0.5, -0.8, -0.3))
    sword(P, d, edge, y=0.0)
    arm(P, "L", (-0.35, -0.75, -0.3), 1.95, 0.35)
    carry(P)
    return P


keep("ASIDE", "검집째 앞으로 돌리는 사이 — 오른손이 허리에서 끌러 왼쪽 옆으로 휘돌린다", aside())


# ── 도발·가드·호흡
def show(depth=0.0, k=0.0, hand_free=1.0):
    """k = 턱짓(턱을 들고 고개를 기울인다)"""
    P = body(-0.1, 12, (6 - 4 * k, -6 - 5 * k, 0), (4 - 6 * k, 12 + 12 * k, 8 + 8 * k), z=0.1 * k)
    leg(P, "R", RF, 0.42)
    leg(P, "L", (-0.55, 0.55), 0.3, (0, -0.2, -1))
    saya_at(P, (-0.25, 1.68, -1.45), (0, -0.9, -0.42), (0, 0.42, -0.9))
    place_sword(P, depth)
    P["_"]["depth"] = depth
    left_saya(P, 0.2, 1.4, g=0.95)
    if hand_free:
        arm(P, "R", (0.3, -0.95, 0.1), 1.8, 0.6)
        place_sword(P, depth)
    else:
        arm(P, "R", at=wpoint(P, "W", (0, -0.2, 0)), g=0.9)
        place_sword(P, depth)
        P["_"]["R"] = ("W", -0.2)
    return P


keep("SHOW", "도발 — 검집을 앞에 세워 짚고 엄지로 두 마디만 밀어 날을 보인다. 턱을 든다", show(0.6))


def block(k=0.0):
    P = body(-0.5 - 0.08 * k, 0, (-18, -6 - 5 * k, 0), (-4, -4, 0), z=-0.05 + 0.2 * k)
    leg(P, "R", (0.5, -0.7), shin=0)
    leg(P, "L", LB, 0.5, (0, -0.5, -1))
    arm(P, "R", (-0.35, -0.18 - 0.05 * k, -0.93), 2.0, 1.15)
    sword(P, (-0.18, 0.97, -0.16 + 0.1 * k), (0, 0.16, -0.97), y=-0.2)
    left_on(P, 0.9, 3.0, g=1.05)
    carry(P)
    return P


keep("BLOCK", "가드 — 검집을 몸 앞에 세우고 오른손은 칼자루, 왼손은 검집을 받친다. 팔꿈치는 허리에 붙인다", block())


def seiza(k=0.0, laid=True):
    """k = 숨(들숨 +). laid=False: 오른손이 칼자루를 쥐고 내려놓는 중"""
    P = body(-1.4 + 0.05 * k, 8, (8, 4 - 4 * k if laid else 32, 0), (6, -18 + 10 * k, 0), z=0.3)
    leg(P, "R", (0.55, 1.6), 0.7, (0, 0.1, -1), up=0.12, face=0)
    leg(P, "L", (-0.55, 1.6), 0.7, (0, 0.1, -1), up=0.12, face=0)
    saya_at(P, (1.1, -2.8 if laid else -2.45, -2.1), (-0.9, 0, -0.43), (0.43, 0, -0.9))
    place_sword(P)
    if laid:
        arm(P, "R", (-0.12, -0.75, -0.5 - 0.03 * k), 1.75, 0.6)
    else:
        arm(P, "R", at=wpoint(P, "W", (0, 0, 0)), g=0.9)
        P["_"]["R"] = ("W", 0.0)
    place_sword(P)
    arm(P, "L", (0.12, -0.75, -0.5 - 0.03 * k), 1.75, 0.6)
    return P


keep("SEIZA", "호흡 — 정좌. 대태도는 무릎 앞에 눕히고 두 손은 허벅지 위", seiza())


# ── 반응
def recoil(k=1.0, limb=1.0):
    """k = 몸이 접힌 몫, limb = 팔다리가 튕겨 나간 몫(몸보다 늦다)"""
    P = body(-0.36 - 0.06 * k, 28, (38, 15 + 25 * k, 0), (14 * k, 2 - 32 * k, 0), z=0.75 * k)
    leg(P, "R", (0.5, -0.1 + 0.5 * k - 0.15 * limb), 0.45, up=0.3 * limb)
    leg(P, "L", (-0.55, 1.25 + 0.55 * k), 0.5, (0, -0.4, -1))
    # 오른팔은 바깥 아래로, 왼팔은 가슴 앞으로 — 얼굴을 가리지 않는다
    arm(P, "R", mix((0.1, -1, -0.1), (0.05, -0.5, -0.88), limb), 1.9, 0.5 + 0.6 * limb, (0.2, -1, 0.2))
    on_hip(P, left=False)
    arm(P, "L", mix((0.3, -0.6, -0.7), (-0.1, -0.5, -0.85), limb), 1.75 + 0.25 * limb, 0.65 + 0.45 * limb)
    return P


keep("RECOIL", "피격 — 배를 맞아 앞으로 접히고, 두 팔과 앞다리가 뒤늦게 앞으로 튕겨 나간다", recoil())


def limbo(k=0.0):
    P = body(-0.7 - 0.05 * k, 14, (22, -30 - 4 * k, 0), (0, 4, 0), z=1.3 + 0.25 * k)
    leg(P, "R", (0.5, 0.3), 0.8)
    leg(P, "L", (-0.55, 2.7 + 0.1 * k), 0.75, KNEEL)
    arm(P, "R", (-0.05, 0.25, -0.95), 2.15, 1.0)
    sword(P, (-0.05, -0.47, -0.86), (0, 0.84, -0.53), y=0.0)
    carry(P)
    arm(P, "L", (-0.35, -0.75, 0.45), 1.9, 0.9)
    return P


keep("LIMBO", "회피 — 검집 끝을 땅에 찍고 그 축으로 몸이 낮게 뒤로 누워 흐른다. 앞무릎은 접혀 몸을 받친다", limbo())


def hang(s=0.0, l=0.0):
    """s = 몸 시계추(−1 왼 ~ 1 오른), l = 늘어진 팔다리의 시계추(몸보다 늦다)"""
    P = body(0.7, 26 + 4 * s, (28 + 6 * s, 14, 3 - 8 * s), (12, -30, -6 - 4 * s), x=0.35 * s)
    dangle(P, "R", (0.06 + 0.13 * l, -0.97, 0.1), 0.2)
    dangle(P, "L", (-0.06 + 0.13 * l, -0.97, 0.22), 0.2)
    arm(P, "R", (0.12 + 0.2 * l, -0.97, -0.2), 2.2, 0.35)
    on_hip(P, s=(-0.1 + 0.1 * l, -0.75, 0.6), left=False)
    arm(P, "L", (-0.12 + 0.2 * l, -0.97, 0.0), 2.2, 0.35)
    return P


keep("HANG", "들림 — 뒷덜미를 잡힌 듯 두 팔과 두 다리가 축 늘어져 흔들린다", hang())


def land(k=0.0):
    """k 0 = 발이 닿은 순간(다리가 옆으로 벌어지고 두 손은 아직 위) · 1 = 가장 깊이(앞무릎을 세우고 왼손이 땅 쪽)"""
    P = body(-0.3 - 0.14 * k, 32, (38, 8 + 22 * k, 0), (8, -10 + 8 * k, 0), z=-0.1 * k)
    leg(P, "R", (0.5, -0.85), 0.45 + 0.4 * k)
    leg(P, "L", LB, 0.4 + 0.2 * k, mix((0, -0.2, -1), KNEEL, k))
    arm(P, "R", mix((0.2, 0.15, -0.9), (0.1, -0.75, -0.6), k), 2.0 - 0.1 * k, 0.75 + 0.2 * k)
    on_hip(P, left=False)
    arm(P, "L", mix((-0.2, 0.15, -0.9), (0.15, -0.95, -0.3), k), 2.0 + 0.3 * k, 0.75 + 0.2 * k)
    return P


keep("LAND", "내려놓임 — 닿는 순간 무릎이 받고 두 손은 아직 위에 떠 있다", land())


if __name__ == "__main__":
    print("\n".join(REPORT))
