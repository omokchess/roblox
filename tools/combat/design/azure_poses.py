"""청의 검사 자세 3판(2026-12-22 — 회사/지시/청의검사_모션_3.md). azure_gen.py 가 이 POSES 로 모션 파일을 쓴다(손으로 고치지 말 것).

사용자(2차를 보고): "청의 검사 모션 변경점이 1도 없는데?" → 옛 자세 표를 버리고 대기부터 전부 새로 잡았다.
철학 3(R6 팔다리 = 팔뚝·종아리): 모든 자세가 숨은 윗팔·허벅지(RUp·LUp·RThigh·LThigh)를 쓴다. 손으로 잡는 값은
  · 몸통 높이·방향·숙임(월드), 고개가 보는 쪽(월드)
  · 종아리: 발 자리(x, z)와 기울기 — 발바닥 모서리가 땅(−3)에 닿게 높이는 계산
  · 팔뚝: 손 자리(어깨에서 얼마, 또는 칼자루 위 한 점)와 팔꿈치 → 손 방향
이고, 숨은 마디의 길이(= 몸에서 떨어진 거리)는 거기서 나온다. 좌표 = 캐릭터 공간: x 오른쪽 · y 위 · z 뒤(적은 −z).

대태도(Odachi, 설계 치수 ×1.3): 칼 W 의 쥔 점 = 무기 y 0(코등이 바로 아래), 손잡이 −1.37~0.39, 날 0.57~5.79.
검집 O 는 등에 붙는다(Hand = Back: O 값 = 몸통 공간 자리·회전). 검집 기준점(입 바로 아래) = 꽂힌 칼의 무기 y 1.03(SHEATH_Y).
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
    전부 월드 기준. 다리·팔은 leg·arm 이 붙인다(leg 가 허벅지 길이만큼 Root 를 되내린다)."""
    # 허리에서만 70° 넘게 접으면 고친 모션(쿼터니언 — 몸 전체 한 관절)과 섞일 때 다리가 돈다(test_motion_import 12°) → 넘는 만큼 골반이 숙인다.
    # 허리 점(가운데에서 1 아래)은 그대로라 겉모습은 같다
    lean = max(0.0, torso[1] - 70)
    up = mv(pelvis(yaw, -lean), (0, 1, 0))
    P = {"Root": (x + up[0], y - 1 + up[1], z + up[2], -lean, yaw, 0), "RThigh": (0, 0, 0, 0), "LThigh": (0, 0, 0, 0)}
    # 쥔 자리·칼 상태(azure_gen 이 키 사이를 이을 때 본다): R·L = 손이 붙은 무기 자리(("W"/"O", y) 또는 없음),
    # mode = in(칼이 검집에) / drawn(뽑아 듦), depth = 뽑힌 길이, carry = 손이 검집째 들고 있다
    P["_"] = dict(R=None, L=None, mode="in", depth=0.0)
    R = mm(mm(rx(-torso[1]), rz(-torso[2])), ry(torso[0]))
    P["Torso"] = rnd(to_orient(mm(tr(pelvis(yaw, -lean)), R)))
    T = T_of(P).R
    P["Head"] = rnd(to_orient(mm(tr(T), Rv(look[1], look[0], look[2]))))
    return P


def rnd(v):
    return tuple(round(a, 2) for a in v)


def box_R(d, front):
    """팔뚝·종아리 상자 회전: -Y = d(팔꿈치 → 손), 앞면(-Z)은 front 쪽"""
    return frame(scale(d, -1), front)


# 숨은 마디는 보이지 않으니 제 축 둘레로 돌려 둬도 같다 — 90° 돌려 두면 앞뒤로 90° 굽는 팔꿈치·무릎이 오일러 특이점(X ±90°)에 걸리지 않아
# 키 사이 보간이 튀지 않는다
ROLL = {"Arm": 90, "Leg": 90}


def hidden(P, limb, joint, base_R, top, R):
    """보이는 파트의 위 가운데 top·회전 R(월드)을 숨은 마디 채널로: 윗마디 = (숙임, 0, 옆, 길이) · 아랫마디 = 상대 회전"""
    v = mv(tr(base_R), sub(top, joint))
    n = math.sqrt(sum(a * a for a in v))
    u = scale(v, 1 / n) if n > 1e-6 else (0, -1, 0)
    z = math.degrees(math.asin(max(-1, min(1, u[0]))))
    x = math.degrees(math.atan2(-u[2], -u[1]))
    S = mm(orient(x, 0, z).R, ry(ROLL[limb[1:]]))
    P[HIDDEN[limb]] = tuple(to_orient(S)) + (n,)
    P[limb] = tuple(to_orient(mm(tr(mm(base_R, S)), R)))


def leg(P, side, foot, tilt, head=0.0, out=0.0, h=0.0):
    """종아리: 발 자리 foot(x, z), 기울기 tilt(0 = 곧추 · + = 무릎이 발보다 앞 · 90 = 뒤로 누움 · − = 발이 앞으로 뻗음),
    head = 무릎이 향하는 쪽(왼쪽 +), out = 발이 바깥으로 벌어짐, h = 땅에서 뜬 높이"""
    limb = side + "Leg"
    s = 1 if side == "R" else -1
    R = mm(ry(head), mm(rz(s * out), rx(-tilt)))
    low = min(mv(R, (a, -1, b))[1] for a in (-0.5, 0.5) for b in (-0.5, 0.5))
    low = min(low, min(mv(R, (a, 1, b))[1] for a in (-0.5, 0.5) for b in (-0.5, 0.5)))
    f = mv(R, (0, -1, 0))
    c = (foot[0] - f[0], -3 + h - low, foot[1] - f[2])
    top = add(c, mv(R, (0, 1, 0)))
    r = P["Root"]
    y = r[1] + lift(P)  # 몸통 가운데 높이(leg 를 몇 번 불러도 그대로)
    rc = CF(pelvis(r[4], r[3]), (r[0], y, r[2]))
    hidden(P, limb, rc.pt(HIP[limb]), rc.R, top, R)
    P["Root"] = (r[0], round(y - lift(P), 3), r[2], r[3], r[4], 0)


def arm(P, side, d, off=None, at=None, front=None):
    """팔뚝: d = 팔꿈치 → 손 방향(월드). 손 = 어깨 + off(월드) 또는 at(월드 한 점)"""
    limb = side + "Arm"
    T = T_of(P)
    sh = shoulder_pt(P, side)
    d = norm(d)
    hd = at if at is not None else add(sh, off)
    hidden(P, limb, sh, T.R, sub(hd, scale(d, FOREARM)), box_R(d, front or ((0, 0, -1) if abs(d[2]) < 0.8 else (0, 1, 0))))


def shoulder_pt(P, side):
    return T_of(P).pt(SHOULDER[side + "Arm"])


# ── 칼·검집 ─────────────────────────────────────────


def saya_back(P, ref_t, dir_w, edge_w=(0, 1, 0), shift=0.0):
    """등 검집: 기준점은 몸통 공간, 입 → 끝 방향·날 쪽은 월드. shift = 끝 쪽으로 끌어내린 길이(뽑고 꽂을 때)"""
    set_back(P, frame(norm(dir_w), edge_w), add(T_of(P).pt(ref_t), scale(norm(dir_w), shift)))


def saya_at(P, ref_w, dir_w, edge_w=(0, 1, 0)):
    set_back(P, frame(norm(dir_w), edge_w), ref_w)


def sheathed(P, depth=0.0):
    """칼이 depth 만큼 뽑혀 검집에 든 자세에서 쥔 점(월드)"""
    oc = back_cf(P)
    return oc.pt(sword_in_saya(depth)[1])


def grip_hilt(P, d, depth=0.0, front=None):
    """오른손을 꽂힌(depth 만큼 뽑힌) 칼자루에 — d = 팔뚝 방향"""
    arm(P, "R", d, at=sheathed(P, depth), front=front)
    place_sword(P, depth)
    P["_"].update(R=("W", 0.0), depth=depth)


def sword(P, dir_w, edge_w, y=0.0):
    """오른손에 쥔 칼을 월드 방향으로. y = 쥔 자리(무기 y — 검집째 들 땐 검집 입 1.3 쯤을 쥔다)"""
    d = norm(dir_w)
    P["W"] = aim(P, "W", frame(d, edge_w), sub(hand(P, "R"), scale(d, y)))
    P["_"].update(R=("W", y), mode="drawn")


def left_on(P, y, d, front=None):
    """왼손을 칼(무기 y)에"""
    arm(P, "L", d, at=wpoint(P, "W", (0, y, sori(y))), front=front)
    P["_"]["L"] = ("W", y)


def left_saya(P, y, d, front=None):
    """왼손을 검집(입에서 끝 쪽으로 y)에"""
    arm(P, "L", d, at=saya_point(P, y), front=front)
    P["_"]["L"] = ("O", y)


def carry(P):
    """검집째 들기: 쥔 칼에 검집을 씌운다"""
    saya_with_sword(P)
    P["_"].update(mode="in", depth=0.0, carry=True)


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


FULL = TIP_Y - SHEATH_Y + 0.62  # 칼끝이 검집 입(기준점 위 0.46)을 막 빠져나온 뽑힘
POSES, NOTES, REPORT = {}, {}, []


def keep(name, note, P):
    POSES[name], NOTES[name] = P, note
    n, low = hits(P)
    REPORT.append("%-11s 떨어짐 팔 %.1f/%.1f 다리 %.1f/%.1f  칼·검집 아래 %5.2f  몸 아래 %5.2f  파고듦 %s" % ((name,) + detach(P) + (low, body_low(P), n or "-")))


# ── 자세 ─────────────────────────────────────────
# 함수의 k: 0 = 그 순간, 1 = 버팀에서 무게가 가장 깊이 실린 순간(후딜레이 앞 1/3). 센 박 자세는 r 도 받는다: 1 = 힘이 빠져 팔이 몸 쪽으로 끌려온 순간(뒤 2/3 끝)


def mix(a, b, r):
    return tuple(x + (y - x) * r for x, y in zip(a, b))


# 대기: 옆으로 튼 넓은 런지. 오른손은 어깨 너머 칼자루 밑에 떠 있고, 왼손은 앞으로 뻗어 거리를 잰다
def stance(k=0.0, h=None):
    """k = 들숨(몸이 0.08 뜨고 가슴이 펴진다), h = 뜬 두 손의 들숨(몸보다 늦게 — azure_gen 의 Idle)"""
    h = k if h is None else h
    P = body(-0.55 + 0.08 * k, 40, (50, 18 - 4 * k, 0), (4, 2 + 2 * k, 0))
    leg(P, "R", (0.6, -1.7), -4, head=12)
    leg(P, "L", (-0.6, 2.8), 62, head=16)
    saya_back(P, (0.75, 1.35, 0.85), (-0.12, -0.34, 0.93))
    arm(P, "R", (0.05, 0.92, -0.32), at=(1.52 + 0.08 * h, -0.06 + 0.12 * h, -1.6 - 0.1 * h))
    arm(P, "L", (0.2, -0.28, -0.94), at=(-0.2, -0.75 + 0.24 * h, -2.75 + 0.12 * h))
    place_sword(P)
    return P


keep("STANCE", "대기 — 옆으로 튼 넓은 런지, 등의 대태도를 뒤로 눕히고 오른손은 칼자루 밑에 떠서 잡을 듯 말 듯, 왼손은 앞으로 뻗어 거리를 잰다", stance())


def grab(depth=0.0, look=(4, 0, 0)):
    P = body(-0.68, 40, (52, 23, 0), look)
    leg(P, "R", (0.6, -1.7), 0, head=12)
    leg(P, "L", (-0.6, 2.8), 65, head=16)
    saya_back(P, (0.75, 1.35, 0.85), (-0.12, -0.34, 0.93))
    grip_hilt(P, (-0.05, 0.9, -0.1), depth)
    arm(P, "L", (0.25, -0.4, -0.88), at=(-0.1, -1.15, -2.5))
    return P


keep("GRAB", "칼자루를 쥔다 — 대기에서 한 뼘 더 가라앉으며 떠 있던 손이 칼자루를 문다", grab())


# ── 검집 타격: 뒤로 감아 끌고 → 옆으로 훑어 → 아래에서 위로
def coil(k=0.0):
    P = body(-0.8 - 0.12 * k, -35 - 4 * k, (-68 - 7 * k, 20 + 4 * k, 0), (-10, 4, -6))
    leg(P, "L", (-0.5, -1.7), 2 + 4 * k, head=-10)
    leg(P, "R", (0.7, 2.4), 60 + 3 * k, head=-20)
    arm(P, "R", (0.2, -0.6, 0.75), off=(0.75, -1.75, 1.9 + 0.35 * k))
    sword(P, (0.12, -0.18, 0.98), (0, -1, 0), y=1.3)
    left_on(P, -0.7, (0.5, -0.6, 0.5))
    carry(P)
    return P


keep("COIL", "검집 타격 준비 — 몸을 뒤로 감아 검집을 뒤로 길게 끌고, 앞발로 버틴다", coil())

P = body(-0.75, -8, (-12, 16, 0), (0, 8, 0))
leg(P, "L", (-0.5, 0.2), 30)
leg(P, "R", (0.8, -0.3), 12, h=0.3)
arm(P, "R", (0.75, -0.35, -0.5), at=(3.4, -0.45, -1.2))
sword(P, (0.93, -0.26, -0.28), (0, 0.2, -1), y=1.3)
arm(P, "L", (0.3, -0.6, -0.7), off=(0.6, -1.4, -1.4))
carry(P)
keep("SCOOP", "검집 타격 사이 — 검집이 오른쪽을 낮게 훑어 돈다(뒤 → 옆 → 앞)", P)


def upper(k=0.0, r=0.0):
    P = body(-0.4 - 0.42 * k + 0.12 * r, 15, (38 + 8 * k - 6 * r, -14 + 20 * k + 2 * r, 0), (4, 16 - 10 * k - 12 * r, 6))
    leg(P, "R", (0.8, -2.1), -8 + 8 * k, head=5)
    leg(P, "L", (-0.6, 2.2), 55 + 5 * k, head=10)
    arm(P, "R", (-0.1, 0.4 - 0.1 * r, -0.9), off=mix((-1.1, 0.95 - 0.35 * k, -3.0 - 0.4 * k), (-1.1, 0.35, -2.65), r))
    sword(P, (0.0, 0.8 - 0.15 * r, -0.6 + 0.1 * k - 0.2 * r), (0, 0.6, 0.8), y=1.3)
    arm(P, "L", (-0.1, -0.55 - 0.3 * r, 0.85), off=mix((-0.2, -1.2 - 0.3 * k, 2.4 + 0.2 * k), (-0.2, -1.7, 1.2), r))
    carry(P)
    return P


keep("UPPER", "검집 타격 — 반 걸음 파고들며 아래에서 위로 턱을 올려친다. 오른팔·앞종아리가 앞으로 튀어나가고 왼팔은 뒤로", upper())


# ── 집중 베기
def cheek(depth=0.0, k=0.0):
    """k = 돌진하는 몸(앞으로 더 숙이고 뒷발이 끌린다)"""
    P = body(-0.95 - 0.1 * k, 48, (62 - 6 * k, 24 + 16 * k, 0), (2, 0 + 4 * k, 10))
    leg(P, "R", (0.6, -1.5 - 0.3 * k), 14 + 8 * k, head=10)
    leg(P, "L", (-0.5, 2.7 + 0.5 * k), 68 + 6 * k, head=20, h=0.2 * k)
    saya_at(P, (1.2, 0.5 - 0.15 * k, -0.9 - 0.4 * k), (-0.1, 0.34, 0.93))
    grip_hilt(P, (-0.2, 0.3, -0.93), depth)
    left_saya(P, 0.6, (0.75, 0.6, -0.1))
    return P


keep("CHEEK", "집중 베기 준비 — 웅크려 칼자루를 뺨 옆에 겨누고 검집 끝은 뒤 위로 치켜든다. 조금 뽑혀 있다", cheek(0.8))

P = body(-1.0, 42, (54, 34, 0), (2, 2, 6))
leg(P, "R", (0.6, -1.4), 24, head=8)
leg(P, "L", (-0.5, 2.6), 70, head=16)
saya_at(P, (1.05, 0.75, 0.6), (-0.1, 0.34, 0.93))
grip_hilt(P, (-0.05, -0.25, -0.96), FULL)
left_saya(P, 0.6, (0.6, 0.6, 0.3))
keep("BARE", "집중 베기 뽑은 순간 — 오른손은 앞으로, 왼손은 검집을 뒤로 잡아채 칼끝이 막 빠진다", P)

P = body(-0.9, 15, (18, 22, 0), (6, 4, 0))
leg(P, "R", (0.6, 0.2), 32)
leg(P, "L", (-0.6, 0.0), 14, h=0.35)
arm(P, "R", (0.15, 0.1, -0.98), at=(1.5, 0.4, -4.3))
sword(P, (0.1, 0.28, -0.95), (0.9, 0.3, 0.2))
saya_at(P, (-1.35, 0.35, -0.3), (-0.45, 0.05, 0.9))
left_saya(P, 0.6, (0.1, 0.5, 0.85))
keep("LEAD", "집중 베기 사이 — 칼이 앞을 겨눈다(베기 시작)", P)

P = body(-0.85, -5, (-22, 18, 0), (10, 4, 0))
leg(P, "R", (0.8, 1.6), 50, head=-10)
leg(P, "L", (-0.6, -1.4), 6, h=0.2)
arm(P, "R", (0.96, 0.05, -0.25), at=(4.3, 0.35, -1.6))
sword(P, (0.97, 0.12, -0.2), (0.2, 0.0, 0.98))
saya_at(P, (-1.4, -0.4, -1.5), (-0.7, -0.1, -0.7))
left_saya(P, 0.6, (-0.4, -0.4, -0.8))
keep("FLANK", "집중 베기 사이 — 칼이 오른쪽을 수평으로 가른다", P)


def cut_pass(k=0.0, r=0.0):
    P = body(-0.85 - 0.32 * k + 0.2 * r, -25, (-52 - 10 * k + 8 * r, 14 + 10 * k, 0), (14, 6 - 14 * k - 12 * r, 0))
    leg(P, "L", (-0.6, -2.4), 6 + 10 * k, head=-5)
    leg(P, "R", (0.9, 2.45 - 0.2 * k), 62, head=-20)
    arm(P, "R", (0.4, 0.3 - 0.3 * k - 0.35 * r, 0.85), off=mix((1.4, 0.8 - 0.55 * k, 3.2 + 0.3 * k), (0.8, -1.2, 2.1), r))
    sword(P, (0.2, 0.72 - 0.4 * k - 0.25 * r, 0.66 + 0.25 * k + 0.1 * r), (0.5, 0.5, -0.7))
    d = norm((-0.05, -0.26 + 0.12 * k + 0.05 * r, -0.95))
    arm(P, "L", (-0.1, -0.45, -0.88), off=mix((-0.3, -1.0, -2.8), (-0.2, -1.3, -2.0), r))
    saya_at(P, add(hand(P, "L"), scale(d, -0.6)), d, (0, 1, 0))
    P["_"]["L"] = ("O", 0.6)
    return P


keep("PASS", "집중 베기 — 지나가며 한 손으로 가로 베어 오른팔이 뒤 바깥으로 길게, 왼손은 검집을 앞으로 당겨 칼·검집이 한 대각선", cut_pass())


# ── 진 발도술
def kneel(depth=0.0, k=0.0):
    P = body(-1.1 - 0.06 * k, 22, (32, 16 + 5 * k, 0), (4, -26 + 26 * min(1, depth), 0))
    leg(P, "R", (0.6, -1.5), 0, head=5)
    leg(P, "L", (-0.55, 1.9), 86, head=8)
    saya_back(P, (0.75, 1.75, 1.0), (-0.14, -0.66, 0.74), shift=-0.1 * depth)
    grip_hilt(P, (-0.1, 0.8, 0.55), depth)
    arm(P, "L", (0.1, -0.75, -0.65), at=(-0.45, -1.75, -2.9))
    return P


keep("KNEEL", "진 발도술 준비 — 뒷무릎을 땅에 대고 고개를 숙여 앉아, 등에서 추켜올린 칼자루를 머리 위에서 쥔다. 왼손은 앞무릎 너머로", kneel())

P = body(-0.55, 12, (14, 2, 0), (0, 10, 0))
leg(P, "R", (0.55, -1.7), -8, head=3)
leg(P, "L", (-0.55, 2.0), 64, head=6)
saya_back(P, (0.7, 1.4, 1.0), (-0.16, -0.56, 0.8), shift=1.05)
grip_hilt(P, (-0.05, 0.75, -0.65), FULL)
left_saya(P, 0.6, (0.55, 0.4, 0.7))
keep("UNSHEATHE", "진 발도술 뽑은 순간 — 일어서며 오른손은 앞 하늘로, 왼손은 검집을 뒤로 끌어내려 칼끝이 빠진다", P)


def arch(k=0.0):
    P = body(0.05 + 0.05 * k, 0, (-8 - 3 * k, -30 - 7 * k, 0), (0, 12, 0))
    leg(P, "R", (0.5, -2.1), -24 - 4 * k, h=0.6 + 0.25 * k)
    leg(P, "L", (-0.5, 1.9), 46)
    saya_back(P, (0.5, 1.0, 0.75), (-0.3, -0.55, 0.78), (-0.7, 0.3, 0))
    arm(P, "R", (-0.25, 0.8, 0.45), off=(-1.2, 2.9, 0.9 + 0.2 * k))
    sword(P, (0.0, 0.25 - 0.1 * k, 0.97), (0, 0.97, -0.25))
    left_on(P, -1.0, (0.3, 0.9, 0.2))
    return P


keep("ARCH", "진 발도술 — 몸이 활처럼 젖혀지며 두 손으로 머리 위로 뽑아 든다. 앞발이 뜬다", arch())

P = body(-0.45, 0, (-7, 14, 0), (0, 4, 0))
leg(P, "R", (0.65, -2.5), -20, h=0.15)
leg(P, "L", (-0.55, 2.8), 60)
saya_back(P, (0.7, 0.9, 0.8), (-0.2, -0.15, 0.95))
arm(P, "R", (-0.25, 0.65, -0.7), off=(-1.25, 2.3, -2.6))
sword(P, (0.0, 0.92, -0.4), (0, 0.4, 0.92))
left_on(P, -1.0, (0.3, 0.7, -0.6))
keep("CREST", "진 발도술 사이 — 칼이 머리 위 꼭대기를 넘는다", P)


def cleave(k=0.0, r=0.0):
    P = body(-1.2 - 0.2 * k + 0.25 * r, 0, (-6, 62 + 10 * k - 16 * r, 0), (0, -4 - 16 * k - 8 * r, 0))
    leg(P, "R", (0.8, -2.5), -14 + 5 * k)
    leg(P, "L", (-0.6, 4.1), 74 + 4 * k)
    saya_back(P, (0.85, 0.8, 0.9), (-0.12, 0.36 + 0.06 * k, 0.92))
    arm(P, "R", (-0.25, -0.3 - 0.05 * r, -0.92), off=mix((-1.3, -0.75, -3.7 - 0.3 * k), (-1.3, -0.95, -2.7), r))
    sword(P, (0.0, -0.12 + 0.03 * r, -0.99), (0, -0.99, 0.12))
    left_on(P, -1.0, (0.3, -0.35, -0.88))
    return P


keep("CLEAVE", "진 발도술 — 온몸이 접히며 내리벤다. 두 팔이 앞으로 뽑혀 나가고 두 종아리가 앞뒤로 갈라지며 등의 검집이 꼬리처럼 솟는다", cleave())


# ── 발도술의 절정
def prowl(depth=0.0, k=0.0, x=0.0):
    """k = 더 깔림, x = 떨림(좌우)"""
    P = body(-1.0 - 0.1 * k, 32, (36, 80 + 3 * k, 0), (6, 4, 0), x=x)
    leg(P, "R", (1.1, -1.2), 26 + 4 * k, head=0)
    leg(P, "L", (-0.6, 4.0), 80, head=10)
    saya_at(P, (0.6 + x, -0.4 - 0.1 * k, 0.5 - 0.4 * (1 - depth / 3)), (-0.16, 0.1, 1.0))
    grip_hilt(P, (-0.2, 0.25, -0.95), depth)
    left_saya(P, 0.4, (0.5, 0.75, 0.4))
    return P


keep("PROWL", "발도술의 절정 준비 — 땅에 붙듯 엎드려 등 위에서 칼을 절반 뽑고 '챙' 멈춘다. 드러난 날이 등 위로 한 줄", prowl(3.0))


def zan(k=0.0, r=0.0):
    P = body(-1.35 - 0.16 * k + 0.3 * r, -6, (-4, 38 + 14 * k - 10 * r, 0), (0, 10 - 14 * k - 14 * r, 0))
    leg(P, "R", (0.65, -2.35), -10 + 5 * k)
    leg(P, "L", (-0.5, 4.3), 80 + 2 * k)
    saya_back(P, (0.85, 0.9, 0.9), (-0.15, -0.05 + 0.12 * k, 0.98))
    arm(P, "R", (-0.05, -0.2, -0.97), at=mix((0.9, -2.15 - 0.14 * k, -4.7 - 0.35 * k), (1.7, -2.1, -3.6), r))
    sword(P, (0.06, 0.03, -1.0), (1.0, -0.15, 0.0))
    arm(P, "L", (-0.2, 0.15 - 0.4 * k - 0.35 * r, 0.97), off=mix((-0.7, -0.8 * k, 3.6), (-0.5, -1.7, 2.0), r))
    return P


keep("ZAN", "베고 지나간 끝(사용자 그림) — 아주 낮게, 앞무릎 깊이·뒷다리 길게, 칼은 땅 가까이 앞으로 수평. 두 팔이 앞뒤로 뽑혀 나간다", zan())

# ── 납도(뽑은 칼을 되돌리는 공통 꼬리)
P = body(-0.25, 25, (34, 0, 0), (6, -4, 0))
leg(P, "R", (0.55, -1.4), 2, head=12)
leg(P, "L", (-0.55, 1.9), 44, head=16)
saya_back(P, (0.7, 1.3, 0.85), (-0.28, -0.5, 0.82))
arm(P, "R", (0.25, 0.75, -0.6), off=(0.8, 1.7, -1.7))
sword(P, (0.5, 0.86, 0.0), (0.0, 0.0, 1.0))
arm(P, "L", (0.5, -0.1, -0.85), off=(0.5, -1.5, -1.4))
keep("FLIP", "납도 사이 — 일어서며 칼을 오른 어깨 위로 세워 넘긴다", P)

P = body(0.0, 30, (46, -4, 0), (22, -14, 0))
leg(P, "R", (0.5, -1.0), -2, head=18)
leg(P, "L", (-0.5, 1.5), 32, head=22)
saya_back(P, (0.7, 1.3, 0.85), (-0.3, -0.62, 0.72), shift=1.0)
grip_hilt(P, (0.05, 0.7, -0.7), FULL)
left_saya(P, 0.7, (0.6, 0.2, 0.75))
keep("MOUTH", "납도 — 왼손이 검집을 끌어내리고 오른손이 앞 하늘에서 칼끝을 검집 입에 맞춘다", P)


def noto(k=0.0):
    P = body(0.05 - 0.2 * k, 30, (50, -8 + 14 * k, 0), (24, -32 - 6 * k, 0))
    leg(P, "R", (0.5, -0.9 - 0.2 * k), -2 + 4 * k, head=20)
    leg(P, "L", (-0.5, 1.4 + 0.4 * k), 28 + 10 * k, head=25)
    saya_back(P, (0.7, 1.3, 0.85), (-0.3, -0.62, 0.72))
    grip_hilt(P, (-0.15, 0.72, 0.68))
    left_saya(P, 0.7, (0.75, 0.45, 0.5))
    return P


keep("NOTO", "납도 끝(딸깍) — 등 뒤로 꽂고 고개를 숙인다. 왼손은 검집을 받친다", noto())

# ── 공간의 이해
P = body(-0.4, 38, (46, 10, 0), (0, -26, 0))
leg(P, "R", (0.55, -1.4), -22, h=0.8)
leg(P, "L", (-0.6, 2.8), 60, head=16)
saya_back(P, (0.75, 1.35, 0.85), (-0.14, -0.4, 0.9))
arm(P, "R", (0.2, 0.95, -0.2), at=(1.75, 0.55, -0.9))
arm(P, "L", (0.1, -0.7, -0.7), at=(-0.6, -1.2, -1.9))
place_sword(P)
keep("FOOTLIFT", "내딛기 전 — 떨어진 앞종아리를 들고 고개를 숙여 발끝을 본다(뒷발은 제자리)", P)

P = body(-0.85, 32, (40, 30, 0), (0, -14, 0), z=-0.6)
leg(P, "R", (0.55, -2.4), 6)
leg(P, "L", (-0.6, 2.8), 68, head=14)
saya_back(P, (0.75, 1.3, 0.85), (-0.12, -0.1, 0.97))
arm(P, "R", (0.2, 0.9, -0.35), at=(1.8, 0.05, -2.0))
arm(P, "L", (0.0, -0.85, -0.5), at=(-0.8, -2.0, -3.0))
place_sword(P)
keep("FOOTDOWN", "또옥 — 든 발을 크게 내디뎌 무게를 싣는다", P)


def sprint(k=0.0):
    P = body(0.0 - 0.18 * k, 10, (12, 104 + 3 * k, 0), (0, 8, 0), z=-1.5 + 0.2 * k)
    leg(P, "R", (0.55, -2.4), 34 - 3 * k)
    leg(P, "L", (-0.55, 1.9), 52)
    saya_back(P, (0.95, 0.5, 0.9 + 0.3 * k), (-0.12, 0.42 - 0.06 * k, 0.9))
    grip_hilt(P, (0.0, -0.72, -0.69))
    arm(P, "L", (0.05, -0.97, -0.2), at=(-0.9, -2.95, -4.1))
    return P


keep("SET", "달리기 준비 — 엉덩이가 어깨보다 높은 스프린트 출발. 왼손은 땅, 오른손은 칼자루, 검집 끝이 뒤 하늘로", sprint())


def run(step, z):
    """step 0 = 앞발(오른발)로 땅을 밀며 왼 무릎을 당김 · 1 = 오른 무릎이 앞으로"""
    P = body(-0.25, 8, (8 - 14 * step, 64, 0), (0, 4, 0), z=z)
    front, back = ("L", "R") if step == 0 else ("R", "L")
    s = {"R": 0.5, "L": -0.5}
    leg(P, back, (s[back], z + 2.0), 68, h=0.25 * step)
    leg(P, front, (s[front], z - 1.1), -6, h=0.8)
    saya_back(P, (0.85, 0.9, 0.9), (-0.12, 0.2, 0.96))
    grip_hilt(P, (-0.1, -0.4, -0.9))
    arm(P, "L", (0.0, -0.3, -0.95) if step else (-0.15, 0.1, 0.98), off=(0.1, -0.6, -2.8) if step else (-0.4, -0.2, 2.9))
    return P


keep("RUNOFF", "박차고 나감 — 앞발로 땅을 밀며 왼 무릎을 당기고 왼팔은 뒤로 뽑힌다", run(0, -4.0))


def emerge(k=0.0, r=0.0):
    P = body(-0.75 - 0.35 * k + 0.15 * r, 30, (62 + 7 * k - 10 * r, 22 + 12 * k - 4 * r, 0), (0, 8 - 10 * k - 12 * r, 0))
    leg(P, "R", (0.6, -2.9), -12 + 7 * k, head=5)
    leg(P, "L", (-0.6, 4.1), 66 + 5 * k, head=12)
    saya_back(P, (0.6, 1.1, 0.85), (-0.1, -0.42 + 0.06 * k, 0.88))
    arm(P, "R", (-0.15, 0.3 - 0.2 * k - 0.1 * r, -0.94), off=mix((-0.4, 1.3 - 0.4 * k, -4.4 - 0.3 * k), (-0.3, 0.3, -3.0), r))
    sword(P, (-0.3, 0.42 - 0.2 * k - 0.1 * r, -0.86), (-0.9, 0, 0.3))
    arm(P, "L", (-0.1, -0.35 - 0.2 * k - 0.3 * r, 0.93), off=mix((-0.2, -1.0 - 0.4 * k, 4.2), (-0.2, -1.8, 2.2), r))
    return P


keep("EMERGE", "공간의 이해 — 뒷발 끝에서 칼끝까지 한 대각선으로 베며 나타난다(가장 크게). 두 팔이 앞뒤로 뽑혀 나간다", emerge())


# 블링크 잔상(Fx.Phantom) — 새 자세 언어의 베기 끝들
def kesa():
    P = body(-0.95, 20, (40, 30, 0), (4, 0, 0))
    leg(P, "R", (0.6, -2.4), -8)
    leg(P, "L", (-0.6, 3.4), 68)
    saya_back(P, (0.7, 1.0, 0.85), (-0.12, -0.1, 0.97))
    arm(P, "R", (-0.7, -0.35, -0.62), off=(-2.4, -0.7, -2.7))
    sword(P, (-0.64, -0.3, -0.67), (-0.4, -0.8, 0.0))
    arm(P, "L", (-0.1, 0.3, 0.95), off=(-0.3, 0.4, 3.0))
    return P


def rise(air=False):
    P = body(1.1 if air else -0.2, -15, (-40, -16, 0), (0, 14, 0))
    leg(P, "L", (-0.6, -1.8), -12, h=1.5 if air else 0)
    leg(P, "R", (0.8, 2.0), 66 if air else 50, h=1.0 if air else 0)
    saya_back(P, (0.6, 1.1, 0.8), (-0.3, -0.6, 0.72))
    arm(P, "R", (0.35, 0.75, -0.55), off=(1.2, 2.7, -1.9))
    sword(P, (0.4, 0.85, -0.35), (0.5, -0.1, 0.85))
    arm(P, "L", (-0.2, -0.75, 0.6), off=(-0.7, -2.0, 1.8))
    return P


def sweep():
    P = body(-1.0, 32, (72, 18, 0), (6, 2, 0))
    leg(P, "R", (0.6, -2.5), -8)
    leg(P, "L", (-0.6, 3.6), 70)
    saya_back(P, (0.6, 1.1, 0.85), (-0.1, -0.3, 0.93))
    arm(P, "R", (-0.75, 0.0, -0.65), off=(-2.8, -0.2, -2.7))
    sword(P, (-0.88, 0.0, -0.47), (-0.45, 0, 0.88))
    arm(P, "L", (0.3, 0.1, 0.95), off=(0.4, -0.4, 3.0))
    return P


keep("KESA", "잔상 — 오른 어깨 위에서 왼 아래로 사선베기", kesa())
keep("RISE", "잔상 — 왼 아래에서 오른 위로 쳐올림", rise())
keep("SWEEP", "잔상 — 오른쪽에서 왼쪽으로 크게 휩쓴다", sweep())
keep("SKYRISE", "잔상 — 뛰어올라 오른 위로 쳐올림", rise(True))
keep("SIDEKESA", "잔상 — 몸을 크게 틀어 사선베기", turn(kesa(), -75))
keep("BACKSWEEP", "잔상 — 뒤돌아 휩쓸기", turn(sweep(), 165))


# ── 검집을 등에서 앞으로 옮기는 길: 오른쪽 옆을 돌린다(몸을 뚫지 않게)
def aside(y=-0.45, z=0.0, d=(0.75, -0.62, 0.18)):
    P = body(y, 22, (24, -2, 0), (4, -4, 0), z=z)
    leg(P, "R", (0.65, -1.5 + z * 0.4), -6, head=8)
    leg(P, "L", (-0.6, 2.4 + z * 0.6), 54, head=14)
    arm(P, "R", (0.55, 0.55, -0.6), at=(2.75, 1.5, -1.0 + z * 0.6))
    sword(P, d, (0, 0.3, -1), y=0.0)
    arm(P, "L", (0.3, -0.3, -0.9), off=(0.4, -0.9, -2.0))
    carry(P)
    return P


keep("ASIDE", "검집을 앞으로 돌리는 사이 — 오른손이 검집째 오른쪽 옆으로 휘돌린다", aside())


# ── 도발·가드·호흡
def show(depth=0.0, k=0.0, hand_free=1.0):
    """k = 턱짓(턱을 들고 고개를 기울인다)"""
    P = body(0.0, 18, (12 - 4 * k, -10 - 5 * k, 0), (4 - 6 * k, 14 + 12 * k, 10 + 8 * k))
    leg(P, "R", (0.6, -0.9), -10, head=0)
    leg(P, "L", (-0.5, 1.4), 28, head=15)
    saya_at(P, (0.35, 2.0, -2.5), (0, -0.985, -0.16), (0, 0, -1))
    left_saya(P, 0.35, (0.35, 0.35, -0.87))
    if hand_free:
        arm(P, "R", (-0.3, -0.75, 0.55), off=(0.1, -1.9, 0.9))
        place_sword(P, depth)
        P["_"]["depth"] = depth
    else:
        grip_hilt(P, (-0.2, 0.5, -0.8), depth)
    return P


keep("SHOW", "도발 — 검집을 앞에 세워 짚고 엄지로 두 마디만 밀어 날을 보인다. 턱을 든다", show(0.6))


def block(k=0.0):
    P = body(-0.5 - 0.1 * k, 22, (16, -14 - 5 * k, 0), (4, -4, 0), z=0.3 * k)
    leg(P, "R", (0.6, -1.5), -14 - 4 * k, head=5)
    leg(P, "L", (-0.6, 2.4), 52, head=15)
    arm(P, "R", (0.0, 0.6, -0.8), at=(1.05, 1.9 - 0.05 * k, -2.3 + 0.35 * k))
    sword(P, (-0.5, -0.74, -0.45), (0, 0.4, -1), y=-0.2)
    left_on(P, 2.5, (-0.1, -0.3, -0.95))
    carry(P)
    return P


keep("BLOCK", "가드 — 검집을 몸 앞에 비스듬히 세우고 두 손이 양 끝을 받친다", block())


def seiza(k=0.0, laid=True):
    """k = 숨(들숨 +). laid=False: 오른손이 칼자루를 쥐고 내려놓는 중"""
    P = body(-1.05 + 0.06 * k, 8, (8, 6 - 5 * k if laid else 30, 0), (6, -20 + 10 * k, 0))
    leg(P, "R", (0.7, 0.9), 88, head=-6)
    leg(P, "L", (-0.7, 0.9), 88, head=14)
    saya_at(P, (1.5, -2.8, -2.2), (-0.8, 0, -0.6), (0.6, 0, -0.8))
    if laid:
        arm(P, "R", (-0.05, -0.6, -0.75), off=(-0.4, -1.7 + 0.05 * k, -1.6))
        place_sword(P)
    else:
        grip_hilt(P, (0.1, -0.97, -0.2))
    arm(P, "L", (0.05, -0.6, -0.75), off=(0.4, (-1.7 if laid else -1.35) + 0.05 * k, -1.6))
    return P


keep("SEIZA", "호흡 — 정좌. 대태도는 무릎 앞에 눕히고 두 손은 허벅지 위", seiza())


# ── 반응
def recoil(k=1.0, limb=1.0):
    """k = 몸이 접힌 몫, limb = 팔다리가 튕겨 나간 몫(몸보다 늦다)"""
    P = body(-0.55 + 0.2 * k, 30, (40, 18 + 34 * k, 0), (18 * k, 2 - 36 * k, 0), z=0.9 * k)
    leg(P, "R", (0.6, -1.7 + 0.2 * limb), -4 - 36 * limb, head=12 - 12 * limb, h=0.5 * limb)
    leg(P, "L", (-0.6, 2.8 - 1.8 * k), 62 - 58 * k, head=10)
    saya_back(P, (0.7, 1.2, 0.95), (-0.18, -0.34 + 0.44 * k, 0.95))
    # 오른팔은 바깥 아래로, 왼팔은 가슴 앞으로 — 얼굴을 가리지 않는다
    arm(P, "R", mix((0.05, 0.92, -0.32), (0.35, -0.6, -0.75), limb), at=mix((1.52, -0.3, -1.4), (2.0, -1.35, -3.2), limb))
    arm(P, "L", mix((0.2, -0.28, -0.94), (-0.35, -0.5, -0.8), limb), at=mix((-0.2, -0.8, -2.4), (-1.6, -1.35, -3.3), limb))
    place_sword(P)
    return P


keep("RECOIL", "피격 — 배를 맞아 앞으로 접히고, 두 팔과 앞종아리가 뒤늦게 앞으로 튕겨 나간다", recoil())


def limbo(k=0.0):
    P = body(-1.0 - 0.1 * k, 10, (20, -38 - 5 * k, 0), (0, 4, 0), z=1.8 + 0.3 * k)
    leg(P, "R", (0.6, -1.1 + 0.2 * k), -58)
    leg(P, "L", (-0.6, 3.6 + 0.2 * k), 74, head=10)
    saya_at(P, (0.6, 1.2, -0.7), (-0.05, -0.78, -0.62), (0, 0.6, -0.8))
    grip_hilt(P, (0.0, 0.6, -0.8))
    arm(P, "L", (-0.35, -0.7, 0.6), off=(-0.8, -1.65 + 0.15 * k, 2.0))
    return P


keep("LIMBO", "회피 — 검집 끝을 땅에 찍고 그 축으로 몸이 낮게 뒤로 누워 흐른다", limbo())


def hang(s=0.0, l=0.0):
    """s = 몸 시계추(−1 왼 ~ 1 오른), l = 늘어진 팔다리의 시계추(몸보다 늦다)"""
    x = 0.6 * s
    P = body(1.0, 26 + 4 * s, (30 + 7 * s, 32, 4 - 14 * s), (16, -36, -6 - 4 * s), x=x)
    leg(P, "R", (1.0 + x + 1.1 * l, 0.3), 14, out=6 + 14 * l, h=0.1 + 0.12 * abs(l))
    leg(P, "L", (-0.7 + x + 1.1 * l, 2.2), 48, out=8 - 14 * l, h=0.55 + 0.12 * abs(l))
    saya_back(P, (0.7, 1.25, 0.85), (-0.25, -0.5, 0.83))
    arm(P, "R", (0.12 + 0.35 * l, -0.98, -0.12), off=(0.5 + 0.9 * l, -2.9, -0.4))
    arm(P, "L", (-0.2 + 0.35 * l, -0.95, 0.2), off=(-0.7 + 0.9 * l, -2.8, 0.2))
    place_sword(P)
    return P


keep("HANG", "들림 — 뒷덜미를 잡힌 듯 두 팔과 두 종아리가 축 늘어져 떨어져 흔들린다", hang())


def land(k=0.0):
    """k 0 = 발이 닿은 순간(종아리가 벌어지고 두 손은 아직 위) · 1 = 가장 깊이(종아리가 모이고 왼손이 땅)"""
    P = body(-0.3 - 0.85 * k, 34, (44, 8 + 28 * k, 0), (8, -10 + 8 * k, 0))
    leg(P, "R", mix((1.5, -1.5), (0.8, -1.7), k), -10 + 14 * k, out=24 - 20 * k, head=8)
    leg(P, "L", mix((-1.6, 1.8), (-0.8, 2.6), k), 26 + 40 * k, out=24 - 20 * k, head=14)
    saya_back(P, (0.75, 1.35, 0.85), mix((-0.2, -0.45, 0.87), (-0.12, -0.05, 0.98), k))
    arm(P, "R", mix((0.5, 0.75, -0.4), (0.2, -0.7, -0.65), k), off=mix((1.3, 1.3, -0.6), (0.5, -1.4, -1.3), k))
    arm(P, "L", mix((-0.5, 0.75, -0.3), (0.1, -0.9, -0.4), k), off=mix((-1.3, 1.3, -0.4), (0.3, -1.6, -1.6), k))
    place_sword(P)
    return P


keep("LAND", "내려놓임 — 닿는 순간 두 종아리가 벌어지고 두 손은 아직 위에 떠 있다", land())


if __name__ == "__main__":
    print("\n".join(REPORT))
