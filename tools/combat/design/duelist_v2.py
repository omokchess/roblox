# -*- coding: utf-8 -*-
"""
duelist_v2.py — 결투사 전투 모션 v2: 숨은 윗팔·허벅지(철학 M3 확정 2026-12-13) 로 **모든 자세를 다시 계산**해
src/shared/Combat/Motions/Duelist.luau 를 통째로 쓴다. Luau 숫자를 손으로 고치지 말고 여기를 고쳐 다시 뽑는다.

M3(사용자 2026-12-13): "R6 아바타의 각 팔과 다리는 인간의 팔뚝과 종아리다" — 윗팔·허벅지는 있고 안 보인다.
  평소엔 붙어 있다가(길이 0) 공격·뛰기 같은 순간에만 떨어진다(= 과장). 길이는 박을 따른다:
  약 = 0(붙음) · 중 = 조금 · 강 = 크게(스킬 힘 순서 M4 대로 최대가 커지고, 필살만 1.0) · 센 박 뒤 풀림에서 다시 붙음.
  채널·규칙은 src/shared/Combat/MotionMath.luau 머리 주석(RUp·LUp·RThigh·LThigh = {x,y,z,길이}).

자세 짓는 법(pose()):
  - Root x·z·회전, 몸통·머리는 설계 값. Root y 는 **받침 다리가 땅을 딛도록 계산**(몸 올림 = 큰 허벅지 길이까지 넣어서).
  - 다리: foot(발 자리, 무릎 굽힘) — 받침이면 그 굽힘으로 Root y 를 정하고, 아니면 2마디 IK ·
    free(방향, 허벅지각, 종아리각) — 받침이면 그대로 딛게 Root y · reach(방향, 무릎 굽힘) — 그쪽으로 뻗어 딛음.
    무릎은 늘 앞(pole)으로만 굽는다(경첩). 길이 0 이면 무릎이 엉덩이점에 붙어 종아리만 보이고, 숨은 허벅지는 무릎 쪽으로 굽혀 둔다.
  - 팔: hand(손 자리) — 2마디 IK · aim(점, 팔꿈치 굽힘) — 팔 전체가 그 점을 향해 뻗음(길이만큼 더 나감). 팔꿈치는 pole 쪽.
    길이 0 이면 팔뚝이 그 점을 향하고 숨은 윗팔은 팔꿈치 쪽으로 굽혀 둔다.
  - 칼: dir(방향, roll) · at(점, roll) — roll = 손보호 고리(무기 -Z)가 아래(6시)에서 날 축 둘레로 돈 각.
  - 옛 키(duelist_v1_ref.py, 2026-12-11 곧은 팔다리)는 참고만: 몸통·머리·Root 회전·칼 방향·손목 비틀기·손 자리. conv() 가 새 몸으로 옮기고,
    센 박(런지·착지·받기)은 lunge()·직접 값으로 새로 짓는다.
점검(check()): 딛은 발 땅(±0.03)·묻힘 · 딛은 종아리가 무릎 앞으로 넘는 각(무릎 굽으면 20°, 곧으면 30° 까지) ·
  칼날이 몸·땅을 뚫음(키와 키 사이 표본) · 키마다 바뀐 마디 ≥ 4(M6, 끝 복귀 키 빼고) · 센 박 뒤 0.45초 안 Root 키(M6-1) · 스킬별 최대 떨어짐.

쓰는 법(프로젝트 루트): ** 2026-12-13부터 파일은 duelist_v3.py 가 쓴다 — 이 파일을 돌리면 3판으로 넘긴다(2판 그대로는 --v2) **
  python tools/combat/design/duelist_v2.py            → Duelist.luau 쓰기 + 점검표
  python tools/combat/design/duelist_v2.py --check    → 쓰지 않고 점검만
옛 생성기(duelist_gen·fbp·tt·guard·pb.py)는 옛 곧은 팔다리 자세(참고 기록).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from twohand import *  # noqa: F401,F403,E402  (posecalc 전부 + f · near)

ROOT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT_DIR, "src", "shared", "Combat", "Motions", "Duelist.luau")
GROUND = -3.0
UP = (0.0, 1.0, 0.0)
SIDES = {"R": ("RArm", "RUp", "RLeg", "RThigh"), "L": ("LArm", "LUp", "LLeg", "LThigh")}


# ─── 작은 도구 ───────────────────────────────
def hdir(x, z):
    return norm((x, 0.0, z))


def perp(v, axis):
    """v 에서 axis 성분을 뺀 단위 벡터(없으면 None)"""
    p = sub(v, scale(axis, dot(v, axis)))
    return norm(p) if dot(p, p) > 1e-10 else None


def cols(X, Y, Z):
    return tuple(tuple(v[i] for v in (X, Y, Z)) for i in range(3))


def rot_toward(fv, pole, ang):
    """fv 를 pole 쪽으로 ang 도 돌린 단위 벡터"""
    pp = perp(pole, fv)
    if pp is None or abs(ang) < 1e-9:
        return fv
    a = ang * D
    return norm(add(scale(fv, math.cos(a)), scale(pp, math.sin(a))))


def rot_axis(v, axis, ang):
    """v 를 axis 둘레로 ang 도(오른손 법칙)"""
    a = ang * D
    k = norm(axis)
    return add(add(scale(v, math.cos(a)), scale(cross(k, v), math.sin(a))), scale(k, dot(k, v) * (1 - math.cos(a))))


def seg_frame(u, fdir, pole, leg):
    """윗마디 방향 u·아랫마디 방향 fdir(같은 공간) → (윗마디 회전 행렬, 아랫마디 상대 굽힘 X).
    팔은 팔뚝이 앞(-Z)으로 접히고 팔꿈치(+Z)가 pole 쪽, 다리는 종아리가 뒤(+Z)로 접히고 무릎(-Z)이 pole 쪽(posecalc.ik2 와 같은 경첩)."""
    Y = scale(u, -1)
    fz = perp(fdir, u)
    bend = math.acos(max(-1, min(1, dot(u, fdir)))) / D
    if fz is not None and bend > 0.2:
        Z = fz if leg else scale(fz, -1)
    else:
        pp = perp(pole, u) or perp((0, 0, -1), u) or (1, 0, 0)
        Z = scale(pp, -1) if leg else pp
    X = cross(Y, Z)
    return cols(X, Y, Z), (-bend if leg else bend)


def two_bone(s, t, a, b, pole):
    """s 에서 t 로 길이 a·b 두 마디(무릎·팔꿈치가 pole 쪽) → (u, f)"""
    n = norm(sub(t, s))
    d = max(abs(a - b) + 1e-6, min(a + b - 1e-6, dist(t, s)))
    pp = perp(pole, n) or perp((0, 0, -1), n)
    x = (a * a - b * b + d * d) / (2 * d)
    e = add(s, add(scale(n, x), scale(pp, math.sqrt(max(0.0, a * a - x * x)))))
    return norm(sub(e, s)), norm(sub(add(s, scale(n, d)), e))


def reach_len(L, bend):
    """윗마디 L·아랫마디 2 가 bend 도 굽었을 때 끝까지 거리"""
    return math.sqrt(L * L + 4 + 4 * L * math.cos(bend * D))


def rootcf(P):
    r = P["Root"]
    return cfp(r[0], r[1] + lift(P), r[2]) * orient(r[3], r[4], r[5])


def hip_w(P, side):
    return rootcf(P).pt(HIP["RLeg" if side == "R" else "LLeg"])


def corners(cf, size=(1, 2, 1)):
    hx, hy, hz = (s / 2 for s in size)
    return [cf.pt((x, y, z)) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]


def low(P, side):
    return min(c[1] for c in corners(solve(P)[SIDES[side][2]]))


def shin_ahead(P, side):
    """딛은 종아리가 무릎 앞(무릎이 보는 쪽)으로 나간 각(도, + = 발이 무릎 앞)과 무릎 굽힘"""
    _, _, leg, _ = SIDES[side]
    cf = solve(P)[leg]
    fdir = scale(tuple(cf.R[i][1] for i in range(3)), -1)
    front = perp(scale(tuple(cf.R[i][2] for i in range(3)), -1), UP)
    if front is None:
        return 0.0, abs(P[leg][0])
    return math.atan2(dot(fdir, front), -fdir[1]) / D, abs(P[leg][0])


# ─── 다리 ───────────────────────────────
def set_leg_dirs(P, side, u, fdir, pole, L):
    _, _, leg, th = SIDES[side]
    R, bend = seg_frame(u, fdir, pole, True)
    P[th] = tuple(to_orient(mm(tr(rootcf(P).R), R))) + (L,)
    P[leg] = (bend, 0.0, 0.0)


def leg_fk(P, side, h, a, b, L, pole=None):
    """h 쪽(수평)으로 허벅지 a°·종아리 b°(수직에서, + 면 h 쪽 = 발이 무릎 앞). 무릎은 h 쪽을 본다."""
    h3 = hdir(*h)
    u = norm(add(scale(h3, math.sin(a * D)), scale(UP, -math.cos(a * D))))
    fdir = norm(add(scale(h3, math.sin(b * D)), scale(UP, -math.cos(b * D))))
    set_leg_dirs(P, side, u, fdir, pole or h3, L)


def leg_reach(P, side, h, bend, L, pole=None):
    """h 쪽(수평)으로 뻗어 가장 낮은 모서리가 땅을 딛게(무릎 bend° · pole 쪽). 엉덩이→발 줄의 기울기 t 를 찾는다
    (모서리 때문에 t 가 작을 땐 오히려 내려가므로 가장 낮은 t 뒤쪽 갈래에서 이분법). → 남은 뜸(0 이면 딛음)"""
    h3 = hdir(*h)
    pole = pole or h3
    H = hip_w(P, side)
    Dd = reach_len(L, bend) if L > 1e-6 else FOREARM

    def put(t):
        chord = norm(add(scale(h3, math.sin(t * D)), scale(UP, -math.cos(t * D))))
        if L > 1e-6:
            u, fdir = two_bone(H, add(H, scale(chord, Dd)), L, FOREARM, pole)
        else:
            fdir, u = chord, rot_toward(chord, pole, bend)
        set_leg_dirs(P, side, u, fdir, pole, L)
        return low(P, side)

    ts = [i * 1.0 for i in range(0, 89)]
    lows = [put(t) for t in ts]
    i0 = min(range(len(ts)), key=lambda i: lows[i])
    if lows[i0] > GROUND:
        put(ts[i0])
        return lows[i0] - GROUND
    lo, hi = ts[i0], 88.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if put(mid) < GROUND:
            lo = mid
        else:
            hi = mid
    put((lo + hi) / 2)
    return 0.0


def leg_foot(P, side, F, L, pole, bend=20.0, support=False):
    """발(파트 아래 가운데)을 땅 위 (x, z) 에. support 면 **Root y 를 정한다**(무릎 bend° 로 닿는 높이 — 받침 다리),
    아니면 Root y 는 그대로 두고 2마디 IK(길이 0 이면 그 방향으로 reach, 숨은 허벅지 bend°). → 남은 뜸"""
    H = hip_w(P, side)
    if support:
        Dd = reach_len(L, bend) if L > 1e-6 else FOREARM
        dh = sub((F[0], 0, F[1]), (H[0], 0, H[2]))
        r = math.sqrt(dot(dh, dh))
        if r >= Dd:
            raise ValueError("%s 발 (%.2f, %.2f) 이 엉덩이에서 %.2f — 닿는 거리 %.2f 밖" % (side, F[0], F[1], r, Dd))
        for _ in range(5):
            Fc = add(H, add(dh, scale(UP, -math.sqrt(Dd * Dd - r * r))))
            if L > 1e-6:
                u, fdir = two_bone(H, Fc, L, FOREARM, pole)
            else:
                fdir = norm(sub(Fc, H))
                u = rot_toward(fdir, pole, bend)
            set_leg_dirs(P, side, u, fdir, pole, L)
            # 딛은 종아리가 무릎 앞으로 너무 넘으면(옛 발 자리가 멀 때) 발을 엉덩이 쪽으로 당긴다 — 종아리가 못 하는 각 없애기
            ah, bv = shin_ahead(P, side)
            lim = 18.0 if bv > 10 else 28.0
            if ah <= lim or r < 1e-3:
                break
            k = max(0.0, r - 2 * (math.sin(ah * D) - math.sin(lim * D)) - 0.01) / r
            dh, r = scale(dh, k), r * k
        r6 = list(P["Root"])
        r6[1] += GROUND - low(P, side)
        P["Root"] = tuple(r6)
        return 0.0
    if L <= 1e-6:
        return leg_reach(P, side, (F[0] - H[0], F[1] - H[2]), bend, 0.0, pole)
    # 떨어진 다리: 엉덩이→발 거리가 되게 무릎 굽힘을 정하고 그 방향으로 뻗어 딛는다(IK 를 모서리로 되풀면 무릎이 다 접혀 버림)
    d = dist(H, (F[0], GROUND + 0.05, F[1]))
    c = (d * d - L * L - 4) / (4 * L)
    b = max(5.0, min(150.0, math.acos(max(-1.0, min(1.0, c))) / D))
    return leg_reach(P, side, (F[0] - H[0], F[1] - H[2]), b, L, pole)


def plant_root(P, side):
    """side 다리의 가장 낮은 모서리가 땅에 닿게 Root y 를 정한다(몸 올림 포함)"""
    r = list(P["Root"])
    r[1] = 0.0
    P["Root"] = tuple(r)
    r[1] = GROUND - low(P, side)
    P["Root"] = tuple(r)


# ─── 팔 ───────────────────────────────
def set_arm_dirs(P, side, u, fdir, pole, L):
    arm, up, _, _ = SIDES[side]
    T = solve(P)["Torso"]
    R, bend = seg_frame(u, fdir, pole, False)
    P[up] = tuple(to_orient(mm(tr(T.R), R))) + (L,)
    P[arm] = (bend, 0.0, 0.0)


def arm_aim(P, side, target, bend, L, pole):
    """팔 전체가 target 쪽으로 뻗음(팔꿈치 bend° · pole 쪽). 길이 0 이면 팔뚝이 target 을 향하고 숨은 윗팔만 굽힘"""
    S = shoulder(P, side)
    n = norm(sub(target, S))
    if L > 1e-6:
        u, fdir = two_bone(S, add(S, scale(n, reach_len(L, bend))), L, FOREARM, pole)
    else:
        fdir, u = n, rot_toward(n, pole, bend)
    set_arm_dirs(P, side, u, fdir, pole, L)


def arm_hand(P, side, point, L, pole, bend0=25):
    """손(팔 파트 아래 가운데)을 point 에 — 2마디 IK. 길이 0 이면 팔뚝이 point 를 향한다(숨은 윗팔 bend0°)"""
    S = shoulder(P, side)
    if L > 1e-6:  # 가까우면 팔꿈치가 다 접히므로(180°) 그 거리가 되는 굽힘으로 뻗는다(최대 100°)
        d = dist(point, S)
        c = (d * d - L * L - 4) / (4 * L)
        return arm_aim(P, side, point, min(100.0, math.acos(max(-1.0, min(1.0, c))) / D), L, pole)
    else:
        fdir = norm(sub(point, S))
        u = rot_toward(fdir, pole, bend0)
    set_arm_dirs(P, side, u, fdir, pole, L)


# ─── 칼 ───────────────────────────────
def tip(P):
    return wpoint(P, "W", (0, 4.6, 0))


def edge_of(d, roll):
    """칼 방향 d 에서 손보호 고리(무기 -Z) 방향: 아래(6시)에서 날 축 둘레로 roll 도"""
    down = perp((0, -1, 0), d) or perp((0, 0, 1), d)
    return rot_axis(down, d, roll)


def roll_of(P):
    """자세 P 의 칼 roll(edge_of 의 반대) — 옛 자세의 손목 비틀기를 그대로 가져올 때"""
    wc = weapon_cf(P, "W")
    d = tuple(wc.R[i][1] for i in range(3))
    e = tuple(-wc.R[i][2] for i in range(3))
    down = perp((0, -1, 0), d) or perp((0, 0, 1), d)
    return math.atan2(dot(cross(down, e), d), dot(down, e)) / D


# ─── 자세 하나 ───────────────────────────────
def pose(sp):
    """sp(설계 값) → 채널 표. 순서: Root(y 0) → 허벅지 길이 → 받침 다리로 Root y → 다른 다리 → 팔(몸통 공간 pole) → 칼"""
    x, z, rx, ry, rz = sp["root"]
    P = {"Root": (x, 0.0, z, rx, ry, rz), "Torso": tuple(sp["torso"]), "Head": tuple(sp["head"])}
    lens = {"R": sp.get("lr", sp.get("leg", 0.0)), "L": sp.get("ll", sp.get("leg", 0.0))}
    P["RThigh"], P["LThigh"] = (0, 0, 0, lens["R"]), (0, 0, 0, lens["L"])
    sup = sp.get("sup", "R")
    info = {"float": {}, "planted": sp.get("planted", ("R", "L"))}
    for side in (sup, "L" if sup == "R" else "R"):
        lg = sp[side]
        kind = lg[0]
        if kind == "foot":
            _, F, bend, pole = lg
            info["float"][side] = leg_foot(P, side, F, lens[side], hdir(*pole), bend, support=(side == sup))
        elif kind == "free":
            _, h, a, b = lg
            leg_fk(P, side, h, a, b, lens[side])
            if side == sup:
                plant_root(P, side)
        elif kind == "reach":
            _, h, bend, pole = lg
            info["float"][side] = leg_reach(P, side, h, bend, lens[side], hdir(*pole))
        else:
            raise ValueError(kind)
    if sp.get("dy"):  # 받침 없이 든 몸(들림·뛰어내림) — 바닥에서 더 띄움
        r6 = list(P["Root"])
        r6[1] += sp["dy"]
        P["Root"] = tuple(r6)
    T = solve(P)["Torso"]
    for side, key, lkey in (("R", "ra", "ar"), ("L", "la", "al")):
        a = sp[key]
        La = sp.get(lkey, 0.0)
        kind = a[0]
        if kind == "aim":
            arm_aim(P, side, a[1], a[2], La, mv(T.R, a[3]))
        elif kind == "aim_t":
            arm_aim(P, side, T.pt(a[1]), a[2], La, mv(T.R, a[3]))
        elif kind == "hand":
            arm_hand(P, side, a[1], La, mv(T.R, a[2]), a[3] if len(a) > 3 else 25)
        elif kind == "dir":  # 팔뚝을 그 방향으로(옛 팔 방향 그대로 — 받기·튕김), 숨은 윗팔은 팔꿈치 쪽으로 a[2]° 굽혀 둠
            fd = norm(a[1])
            pl = mv(T.R, a[3])
            set_arm_dirs(P, side, rot_toward(fd, pl, a[2]), fd, pl, La)
        elif kind == "hand_t":
            arm_hand(P, side, T.pt(a[1]), La, mv(T.R, a[2]), a[3] if len(a) > 3 else 25)
        else:
            raise ValueError(kind)
    w = sp["w"]
    if w[0] == "line":
        P["W"] = (0, 0, 0, -90, w[1], 0)
    elif w[0] in ("at", "dir"):
        d = norm(sub(w[1], hand(P, "R")) if w[0] == "at" else w[1])
        for _ in range(40):  # 칼끝이 땅에 박히면(몸이 옛것보다 높아도 팔이 떨어져 길어지면) 땅 위로 들 때까지 칼끝을 든다
            P["W"] = aim(P, "W", frame(d, edge_of(d, w[2])))
            if tip(P)[1] >= GROUND + sp.get("tipmin", 0.25):
                break
            d = rot_toward(d, UP, 2.0)
    else:
        raise ValueError(w[0])
    P["_info"] = info
    return P


# ─── 옛 키 → 새 몸(참고) ───────────────────────────────
from duelist_v1_ref import OLD  # noqa: E402

RPOLE = (0.6, -1.0, 0.45)  # 오른 팔꿈치(몸통 공간): 아래·바깥·조금 뒤
LPOLE = (-0.6, -0.7, 0.8)  # 왼 팔꿈치(주머니 손): 뒤·바깥
AIM_EG = (0.0, -1.2, -9.0)  # 대기 팔뚝이 가리키는 점(적 가슴보다 조금 아래 — 칼은 가슴, 칼끝이 팔 선보다 살짝 위)


def old(m, t):
    for tt, P in OLD[m]:
        if abs(tt - t) < 1e-6:
            return {k: tuple(v) for k, v in P.items()}
    raise KeyError((m, t))


def fwd(yaw):
    """몸 돌기 yaw 일 때 몸 앞(수평 x, z)"""
    return (-math.sin(yaw * D), -math.cos(yaw * D))


def feet_of(P):
    w = solve(P)
    return {s: (w[l].pt((0, -1, 0))[0], w[l].pt((0, -1, 0))[2]) for s, l in (("R", "RLeg"), ("L", "LLeg"))}


def blade(P):
    wc = weapon_cf(P, "W")
    return tuple(wc.R[i][1] for i in range(3))


def keep_bend(L, D0=1.95):
    """허벅지 길이 L 일 때 엉덩이→발 거리를 D0 로 두는 무릎 굽힘(떨어져도 몸이 솟지 않게 — 받침 다리)"""
    if L <= 1e-6:
        return 8.0
    c = (D0 * D0 - L * L - 4) / (4 * L)
    return math.acos(max(-1.0, min(1.0, c))) / D


def conv(o, leg=0.0, ar=0.0, al=0.0, sup="R", FR=None, FL=None, bR=None, bL=24.0, rmode="hand", lmode="hand", **over):
    """옛 키 o 를 새 몸으로: Root x·z·회전, 몸통, 머리는 그대로. 발은 옛 발 자리(FR/FL 로 바꿈)를 딛고(받침 = sup),
    손은 옛 손 자리로(hand = 2마디로 닿음 / aim = 그쪽으로 뻗음 — 길이만큼 더 나감), 칼은 옛 방향·손목 비틀기 그대로.
    길이: leg = 두 허벅지, ar·al = 오른·왼 윗팔. over = 설계 값 덮기"""
    r = o["Root"]
    ft = feet_of(o)
    ry = r[4]
    nx, nz = over.pop("nudge", (0.0, 0.0))  # 골반을 조금 옮김(무게 이동 — 다리가 같이 바뀌게)
    sp = dict(root=(r[0] + nx, r[2] + nz, r[3], r[4], r[5]), torso=o["Torso"], head=o["Head"], sup=sup, leg=leg, ar=ar, al=al)
    bsup = keep_bend(leg) if bR is None else bR
    sp["R"] = ("foot", FR or ft["R"], bsup if sup == "R" else 8.0, fwd(ry - 62))
    sp["L"] = ("foot", FL or ft["L"], bsup if sup == "L" else bL, fwd(ry))
    w0 = solve(o)
    arm_dir = {s_: scale(tuple(w0[s_ + "Arm"].R[i][1] for i in range(3)), -1) for s_ in ("R", "L")}
    spec = {
        "hand": lambda s_, L, pl, b0: ("hand", hand(o, s_), pl, b0),
        "aim": lambda s_, L, pl, b0: ("aim", hand(o, s_), 8, pl),
        "dir": lambda s_, L, pl, b0: ("dir", arm_dir[s_], 40 if L > 0 else 15, pl),  # 옛 팔 각도 그대로(받기 자세가 처지지 않게)
    }
    sp["ra"] = spec[rmode]("R", ar, RPOLE, 15)
    sp["la"] = spec[lmode]("L", al, LPOLE, 30)
    sp["w"] = ("dir", blade(o), roll_of(o))
    sp.update(over)
    return sp


def lunge(o, L, ar=None, al=None, a=84.0, b=-6.0, back_bend=5.0, fling=None, sink=None, **over):
    """찌르기 끝(런지): 앞 허벅지가 거의 수평(a°)·종아리는 거의 수직(b°, - 면 무릎이 발끝 위로 조금 넘음)으로 받치고,
    뒷다리는 뒤로 곧게(back_bend°) 뻗어 딛는다. 팔은 옛 칼끝 쪽으로 뻗고(길이만큼 더 나감), 칼끝도 그 점.
    fling = 왼손을 뒤로 던짐(몸통 공간 점). sink = (앞 발 자리, 무릎 굽힘) — 앞발을 그대로 두고 무게만 옮김(무게 후속 키)"""
    sp = conv(o, leg=L, ar=L if ar is None else ar, al=(0.6 * L if al is None else al))
    ry = o["Root"][4]
    t0, h0 = tip(o), hand(o, "R")
    hF = hdir(t0[0] - h0[0], t0[2] - h0[2])
    t0 = (t0[0], max(t0[1], 0.3), t0[2])  # 찌르는 곳 = 적 가슴 높이(어깨가 옛 팔 축보다 높아 옛 칼끝을 겨누면 칼이 배로 처짐)
    hF = (hF[0], hF[2])
    sp["R"] = ("foot", sink[0], sink[1], hF) if sink else ("free", hF, a, b)
    sp["sup"] = "R"
    sp["L"] = ("reach", (-hF[0], -hF[1]), back_bend, fwd(ry))
    sp["ra"] = ("aim", t0, 6, RPOLE)
    sp["w"] = ("at", t0, roll_of(o))
    if fling:
        sp["la"] = ("aim_t", fling, 12, LPOLE)
    sp.update(over)
    return sp


# ─── 결투사 자세 ───────────────────────────────
def rot180(F):
    return (-F[0], -F[1])


FR0 = (0.22, -1.1)  # 대기 앞발(앞 종아리가 무릎 앞으로 ~19° — 곧은 앞다리, 무게는 뒷발)
_EG0 = pose(conv(old("Idle", 0.9), FR=FR0, ra=("aim", AIM_EG, 15, RPOLE)))
FL0 = feet_of(_EG0)["L"]  # 대기 뒷발(뒤로 무릎을 굽혀 디딤)
FRG = (0.2, -0.95)  # 가드 대기 앞발
_GD0 = pose(conv(old("GuardIdle", 0.0), FR=FRG))
FLG = feet_of(_GD0)["L"]


def eg(o, **kw):
    """대기 겨눔 갈래: 발은 대기 자리(FR0·FL0), 팔뚝은 AIM_EG, 칼은 옛 방향(숨 따라 떠돎)·손목 비틀기 그대로"""
    kw.setdefault("FR", FR0)
    kw.setdefault("FL", FL0)
    sp = conv(o, **kw)
    if kw.get("ar", 0) <= 0:
        sp["ra"] = ("aim", AIM_EG, 15, RPOLE)
    return sp


def gd(o, **kw):
    kw.setdefault("FR", FRG)
    kw.setdefault("FL", FLG)
    return conv(o, **kw)


def back(o, **kw):
    """등 뒤를 보는 갈래(앞뒤관통 뒤 반): 대기 발 자리를 반 바퀴 돌린 곳"""
    kw.setdefault("FR", rot180(FR0))
    kw.setdefault("FL", rot180(FL0))
    return conv(o, **kw)


FLING = (-1.5, -1.1, 1.5)  # 센 찌르기에 왼손을 던지는 곳(몸통 공간: 뒤·아래·바깥)
DRAW_POLE = (0.7, 0.5, 0.8)  # 가토츠 겨눔 팔꿈치: 바깥·위·뒤(활시위)


def K_(t, e, sp, beat, base="EG", spin=0):
    """spin = 무기 X(손목) 를 일부러 더 돌린 바퀴(도) — 키 사이를 최단 호 대신 적힌 대로 돌린다(MotionMath.slerpWeapon)"""
    P = pose(sp) if "root" in sp else dict(sp)
    P["_spin"] = spin
    return (t, e, P, beat, base)


def rolled(P, side, phi):
    """팔을 어깨→손 줄 둘레로 phi° 굴린 자세(손 자리·칼의 세상 방향은 그대로). 붙은 팔은 팔뚝이 제 축으로 구르는 것뿐이라 안 보이고,
    떨어진 팔은 팔꿈치 자리가 줄 둘레로 돈다"""
    arm, up, _, _ = SIDES[side]
    w = solve(P)
    c = norm(sub(hand(P, side), shoulder(P, side)))
    upR = mm(w["Torso"].R, orient(*P[up][:3]).R)
    u = scale(tuple(upR[i][1] for i in range(3)), -1)
    fdir = scale(tuple(w[arm].R[i][1] for i in range(3)), -1)
    Q = dict(P)
    set_arm_dirs(Q, side, rot_axis(u, c, phi), rot_axis(fdir, c, phi), (0, -1, 0), P[up][3])
    if side == "R":
        Q["W"] = aim(Q, "W", weapon_cf(P, "W").R)
    return Q


def path_cost(A, B):
    """키 A→B 사이(엔진처럼 섞음) 칼끝이 땅 0.4 위로 못 미친 깊이 + 칼날이 몸을 뚫은 수"""
    c = 0.0
    for s in (0.2, 0.4, 0.6, 0.8):
        Q = lerp_pose(A, B, s)
        c += max(0.0, GROUND + 0.4 - tip(Q)[1])
        c += 0.5 * len(blade_hits(Q) - {"땅"})
    return c


def settle(keys):
    """관절은 키 사이를 오일러 그대로 섞는다(MotionMath lerpArray) — 같은 팔 방향이라도 값이 멀면 팔이 휘돌고 칼끝이 땅을 쓴다.
    가운데 키마다 팔을 제 줄 둘레로 굴려(rolled) 앞 키와 값이 가깝고 앞뒤 키 사이 칼이 땅·몸을 안 지나는 것을 고른다.
    첫·끝 키는 그대로(다른 모션과 섞일 때 대기 자세와 같은 값이어야 함)."""
    prev_c = None
    for i, (_t, _e, P, _b, _base) in enumerate(keys):
        if 0 < i < len(keys) - 1:
            for side in ("L", "R"):
                up = SIDES[side][1]
                lim = 40 if P[up][3] > 1e-6 else 180
                nxt = keys[i + 1][2]
                best = None
                for phi in range(-lim, lim, 10):
                    Q = rolled(P, side, phi)
                    Qc = clean(Q, prev_c)
                    v = near3(Q[up][:3], prev_c[up][:3])
                    cost = 0.1 * sum(abs(x - y) for x, y in zip(v, prev_c[up][:3])) + 0.03 * abs(phi)
                    if side == "R":
                        cost += 50 * (path_cost(prev_c, Qc) + path_cost(Qc, clean(nxt, Qc)))
                    if best is None or cost < best[0]:
                        best = (cost, Q)
                for n in (up, SIDES[side][0], "W"):
                    P[n] = best[1][n]
        prev_c = clean(P, prev_c)


def motions():
    """[(경로, 머리 주석 줄들, 속성 줄들, 키들, 사건 줄들)]. 키 = (t, 곡선, 자세, 박 주석, 바탕 이름)"""
    M = []
    o = lambda m, t: old(m, t)  # noqa: E731

    # 대기
    M.append(("Idle", [
        "대기: 여유 — 느리게 숨 쉰다(2026-10-02 사용자: \"끊기는 느낌이 아니라 부드럽게 숨을 쉬고 있는 느낌\").",
        "Smooth = 키에서 멈추지 않는 곡선(MotionMath.smoothSample). 강약중강약 — 들숨[강]·멈춤[약]·뒷발로 무게[중]·앞발로 되돌아 턱을 내림[강]·가라앉음[약].",
        "v2(M3): 평소라 팔다리 붙음(길이 0). 앞발은 땅에 고정(FR0), 뒷발은 같은 방향으로 0.06 안에서 따라 딛는다(붙은 종아리는 길이가 2로 고정). 칼끝은 ±2° 떠돈다.",
    ], ["Loop = true", "Smooth = true"], [
        K_(0.0, None, eg(o("Idle", 0.0)), "[약] 날숨 끝, 가라앉음"),
        K_(0.9, None, eg(o("Idle", 0.9)), "[강] 들숨 끝: 가슴 펴고 턱을 듦"),
        K_(1.4, None, eg(o("Idle", 1.4)), "[약] 숨 멈춤"),
        K_(2.2, None, eg(o("Idle", 2.2)), "[중] 내쉬며 뒷발로 무게"),
        K_(2.85, None, eg(o("Idle", 2.85)), "[강] 앞발로 되돌아 턱을 내려 적을 봄"),
    ], [], 3.6))

    M.append(("GuardIdle", [
        "방어 태세 대기(가드 대기): 낮게 웅크린 채 칼을 세우고 천천히 숨 쉰다. 태세가 방어일 때 Idle 대신 쓸 것(CombatDirector 연결은 프로그래밍)",
        "v2(M3): 평소라 팔다리 붙음(길이 0). 발은 가드 자리(FRG·FLG)에 고정.",
    ], ["Loop = true", "Smooth = true"], [
        K_(0.0, None, gd(o("GuardIdle", 0.0)), "[약] 날숨 끝", "GD"),
        K_(1.2, None, gd(o("GuardIdle", 1.2)), "[강] 들숨에 한 번 더 웅크림(무릎·머리·주머니 손 같이)", "GD"),
        K_(2.1, None, gd(o("GuardIdle", 2.1)), "[중] 내쉬며 풀림", "GD"),
    ], [], 3.2))

    M.append(("Fidgets", [
        "버릇(가끔, 불규칙한 간격 — CombatDirector): 주머니 손을 빼 목 쪽 깃을 잡고 두 번 살짝 당겨 다듬은 뒤 다시 주머니로.",
        "당길 때 턱을 들고 고개를 살짝 오른쪽으로 기울인다. 숨·다리는 대기 그대로(덮는 마디: 왼팔·머리·몸통·오른팔 — 숨은 윗팔 LUp·RUp 도 같이).",
        "몸통이 왼손 쪽으로 따라 돌고 기울며, 오른팔은 그 몸통에서 다시 겨눠 칼끝이 적에서 안 벗어난다. 첫 당김 [강] 크게, 둘째 [중] 작게.",
        "손 자리 = 몸통 앞 깃을 앞으로 당겨 쥔 곳(평소라 팔 붙음 — 팔뚝이 어깨에서 그 점을 향함).",
    ], ["BlendIn = 0.3", "BlendOut = 0.45"], [
        K_(0.0, None, eg(o("Fidget", 0.0)), "[약]"),
        K_(0.4, "cubicOut", eg(o("Fidget", 0.4)), "[중] 손을 빼 깃을 쥠"),
        K_(0.55, "quadIn", eg(o("Fidget", 0.55)), "[강] 첫 당김"),
        K_(0.8, "sineOut", eg(o("Fidget", 0.8)), "[약] 놓음"),
        K_(0.95, "quadIn", eg(o("Fidget", 0.95)), "[중] 둘째 당김(작게)"),
        K_(1.3, "sineOut", eg(o("Fidget", 1.3)), "[약] 매무새 확인"),
        K_(2.1, "cubicInOut", eg(o("Fidget", 2.1)), "[약] 주머니로"),
    ], [], 2.1))

    M.append(("Held", [
        "들림: 흔들려도 품위를 지킨다 — 두 발을 모으고 칼을 얼굴 앞에 세워 경례, 왼손은 주머니(강약중 흔들림). v2: 팔다리 붙음, 발은 살짝 뜸.",
    ], ["Loop = true"], [
        K_(0, "sineInOut", conv(o("Held", 0), dy=0.06, planted=()), "[강] 한쪽으로 크게"),
        K_(0.7, "sineInOut", conv(o("Held", 0.7), dy=0.06, planted=()), "[약] 반대로"),
        K_(1.15, "sineInOut", conv(o("Held", 1.15), dy=0.06, planted=()), "[중] 다시 바로잡음"),
    ], [], 1.8))

    # 내려놓임
    land = pose(eg(o("Drop", 0.07), leg=0.3, ar=0.1, bR=keep_bend(0.3, 1.8)))
    M.append(("Drop", [
        "내려놓임: 경례 자세로 내려와 앞발로 바닥을 구르고(아펠) 칼을 한 바퀴 돌려(물리네) 겨눔으로",
        "v2(M3): 착지[강]에 무릎이 굽으며 허벅지가 0.3 떨어지고(최대), 아펠[중] 0.1, 물리네[강]는 손목·팔꿈치(팔 0.2) — 겨눔[약]에서 다시 붙음.",
    ], ["BlendIn = 0.03"], [
        K_(0, None, conv(o("Drop", 0), dy=0.42, planted=()), "[약]"),
        K_(0.07, "quadIn", land, "[강] 착지"),
        K_(0.17, "expoOut", eg(o("Drop", 0.17), leg=0.1), "[중] 아펠(앞발 구름)"),
        K_(0.4, "cubicInOut", eg(o("Drop", 0.4), ar=0.2), spin=-360, beat="[강] 물리네 한 바퀴 — 칼이 도는 동안 몸통·고개가 뒤로 젖혀졌다 돌아온다(M6)"),
        K_(0.75, "sineInOut", eg(o("Drop", 0.75)), "[약] 겨눔 — 한 바퀴(-360) 더 돈 값으로 끝낸다(대기로 섞일 때 되감지 않게)"),
    ], [
        '{ t = 0.17, k = "Fx", n = "Appel" }',
        '{ t = 0.2, k = "Trail", on = true }',
        '{ t = 0.45, k = "Trail", on = false }',
    ], 0.75))

    M.append(("Hit", [
        "피격: 가슴을 맞고 젖혀지며 칼이 옆으로 튕기고 주머니 손이 빠져 균형을 잡는다 → 한 발 물러나 앞발을 다시 디디며 겨눈다",
        "v2(M3): 젖혀짐[강]에 두 팔이 바깥으로 튕겨 0.3 떨어지고(최대) 무릎 0.15, 다시 디딤[중] 무릎 0.1, 겨눔[약]에서 붙음.",
    ], ["BlendIn = 0.02"], [
        K_(0, None, eg(o("Hit", 0)), "[약]"),
        K_(0.05, "expoOut", eg(o("Hit", 0.05), leg=0.15, ar=0.3, al=0.3, rmode="dir", lmode="dir", FR=None, FL=None), "[강] 젖혀짐"),
        K_(0.2, "sineOut", eg(o("Hit", 0.2), FR=None, FL=None), "[약] 밀려남"),
        K_(0.38, "cubicOut", eg(o("Hit", 0.38), leg=0.1, FR=None, FL=None), "[중] 다시 디딤 — 앞발을 디디며 무게를 낮추고 칼을 겨눔으로(M6-1)"),
        K_(0.6, "cubicInOut", eg(o("Hit", 0.6)), "[약]"),
    ], [], 0.6))

    M.append(("Guard", [
        "방어(절반 성공): 칼을 수직으로 세워 바깥(식스트)으로 받고 한 발 물러서며 손목으로 버틴 뒤 되밀어 겨눈다",
        "v2(M3): 받음[강]에 팔꿈치가 굽으며 윗팔 0.25(최대)·무릎 0.15 — 충격을 팔꿈치·무릎이 받는다. 되밀기[중] 팔 0.1.",
    ], ["BlendIn = 0.03"], [
        K_(0, None, eg(o("Guard", 0)), "[약]"),
        K_(0.06, "expoOut", eg(o("Guard", 0.06), leg=0.15, ar=0.25, rmode="dir"), "[강] 받음"),
        K_(0.16, "expoOut", eg(o("Guard", 0.16), FL=None), "[약] 밀려 물러섬"),
        K_(0.34, "sineOut", eg(o("Guard", 0.34), ar=0.1, FL=None, rmode="dir"), "[중] 손목으로 되밀기"),
        K_(0.6, "cubicInOut", eg(o("Guard", 0.6)), "[약]"),
    ], ['{ t = 0.1, k = "Fx", n = "BlockSpark" }'], 0.6))

    rip = pose(lunge(o("Dodge", 0.2), 0.4, al=0.2))
    M.append(("Dodge", [
        "회피(성공 = 패링): 칼을 안쪽으로 쳐내고(바트) 감아 누른 뒤 곧장 되찌른다(리포스트)",
        "v2(M3): 바트[강] 팔 0.2, 리포스트[강]는 런지 0.4(앞 허벅지 수평·종아리 수직, 뒷다리 곧게) → 무게 앞으로[중] 0.15 → 붙음.",
    ], ["BlendIn = 0.02"], [
        K_(0, None, eg(o("Dodge", 0)), "[약]"),
        K_(0.04, "expoOut", eg(o("Dodge", 0.04), leg=0.1, ar=0.2, rmode="dir"), "[강] 바트(쳐냄)"),
        K_(0.11, "expoOut", eg(o("Dodge", 0.11)), "[약] 감아 누름"),
        K_(0.2, "expoOut", rip, "[강] 리포스트"),
        K_(0.32, "sineOut", lunge(o("Dodge", 0.32), 0.15, sink=(feet_of(rip)["R"], keep_bend(0.15, 1.85))), "[중] 무게 앞으로 쏠림"),
        K_(0.62, "cubicInOut", eg(o("Dodge", 0.62)), "[약]"),
    ], [
        '{ t = 0.08, k = "Fx", n = "ParrySpark" }',
        '{ t = 0.12, k = "Trail", on = true }',
        '{ t = 0.2, k = "Fx", n = "Riposte" }',
        '{ t = 0.34, k = "Trail", on = false }',
    ], 0.62))

    # ── 스킬 ──
    S = "S."
    fb = lambda t: o(S + "FrontBackPierce", t)  # noqa: E731
    l1 = pose(lunge(fb(0.56), 0.4, fling=FLING, al=0.25))
    l2 = pose(lunge(fb(1.52), 0.55, fling=FLING, al=0.35))
    M.append(("Skills.FrontBackPierce", [
        "앞뒤관통(2026-10-02 사용자 다시 짬): 칼을 오른쪽 아래로 한 번 휘두르고 펜싱 찌르기 준비 → 적을 뚫고 지나가며 쭉 찌른다 →",
        "반 바퀴 돌아 다시 휘두르고(첫 찌르기의 피를 턴다) 더 낮고 깊게 준비 → 등 뒤에서 한 번 더 강하게 찌르며 다시 꿰뚫고 지나간다.",
        "M4: 직업에서 가장 싼 공격(10 기력·6×2) — 화면 흔들림 없음(Q5). v2(M3) 떨어짐: 휘두름[중] 팔 0.15 → 첫 찌르기[강] 0.4 →",
        "미끄러짐[중] 0.15 → 붙음 → 둘째 휘두름[중] 0.2 → 둘째 찌르기[강] 0.55(이 스킬 최대) → 0.2 → 붙음.",
    ], [], [
        K_(0, None, eg(fb(0)), "[약]"),
        K_(0.1, "quadOut", eg(fb(0.1)), "[약] 칼끝을 왼쪽 위로"),
        K_(0.22, "expoOut", eg(fb(0.22), ar=0.15, rmode="aim"), "[중] 오른쪽 아래로 휙"),
        K_(0.42, "cubicInOut", eg(fb(0.42), FL=None), "[약] 뒷발에 무게, 손을 허리로"),
        K_(0.5, "sineInOut", eg(fb(0.5), FL=None, nudge=(0.08, 0.12)), "[약] 찌르기 직전 숨을 고르듯 조금 더 당겨 웅크림(무릎·고개 같이)"),
        K_(0.56, "expoOut", l1, "[강] 첫 찌르기 — 앞 허벅지가 떨어져 무릎이 발끝 위, 팔이 쏘아져 나감"),
        K_(0.7, "linear", lunge(fb(0.7), 0.15, sink=(feet_of(l1)["R"], keep_bend(0.15, 1.85))), "[중] 미끄러지며 무게가 돌아옴"),
        K_(0.92, "cubicInOut", back(fb(0.92)), "[약] 반 바퀴 돌며 일어선다(등 뒤의 적을 본다)"),
        K_(1.02, "quadOut", back(fb(1.02)), "[약]"),
        K_(1.14, "expoOut", back(fb(1.14), ar=0.2, rmode="aim"), "[중] 피를 털듯 휙"),
        K_(1.36, "cubicInOut", back(fb(1.36), FL=None), "[약] 더 낮게 모음"),
        K_(1.46, "sineInOut", back(fb(1.46), FL=None, nudge=(-0.08, -0.12)), "[약] 더 당겨 웅크림"),
        K_(1.52, "expoOut", l2, "[강] 둘째 찌르기(첫째보다 한 단 크게) — 꿰뚫고 미끄러져 나간다"),
        K_(1.75, "linear", lunge(fb(1.75), 0.2, sink=(feet_of(l2)["R"], keep_bend(0.2, 1.85))), "[중] 미끄러짐"),
        K_(2.0, "cubicInOut", back(fb(2.0)), "[약]"),
        K_(2.3, "cubicInOut", eg(fb(2.3)), "[약]"),
    ], [
        '{ t = 0.12, k = "Trail", on = true }',
        "-- 대상을 7스터드 뚫고 지나간다(2026-10-02 사용자: 관통 후 거리를 더 멀게)",
        '{ t = 0.54, k = "Dash", to = "Target", gap = -7, d = 0.12 }',
        '{ t = 0.58, k = "Hit", i = 1, fx = "Pierce" }',
        '{ t = 0.59, k = "Stop", d = 0.05 }',
        '{ t = 0.8, k = "Trail", on = false }',
        '{ t = 1.0, k = "Trail", on = true }',
        '{ t = 1.16, k = "Fx", n = "Chiburi" }',
        '{ t = 1.38, k = "Fx", n = "Glint" }',
        "-- 등 뒤에서 다시 대상을 꿰뚫고 앞(아군 쪽)으로 지나간다(2026-10-02 사용자: 두 번째도 관통하며 대시)",
        '{ t = 1.5, k = "Dash", to = "Target", gap = -5, d = 0.12 }',
        '{ t = 1.53, k = "Hit", i = 2, fx = "PierceBackBig" }',
        '{ t = 1.54, k = "Stop", d = 0.06 }',
        '{ t = 1.85, k = "Trail", on = false }',
        '{ t = 1.95, k = "Dash", to = "Home", d = 0.28 }',
    ], 2.3))

    tt = lambda t: o(S + "TripleThrust", t)  # noqa: E731
    t1 = pose(lunge(tt(0.72), 0.3, al=0.15))
    t2 = pose(lunge(tt(1.67), 0.45, al=0.25))
    t3 = pose(lunge(tt(3.1), 0.75, fling=FLING, al=0.55, b=-8))
    M.append(("Skills.TripleThrust", [
        "찔러찔러또찔러(2026-10-02 사용자 다시 짬): 오른쪽에서 가운데로 한 번, 왼쪽에서 가운데로 한 번(여기까지 2초) →",
        "1초 동안 뒤로 살짝 빠져 숨을 고르며 대기 자세 → 웅크렸다가 대시하며 몸을 다 던져 강하게 찌른다",
        "세 찌르기 약→중→강, 셋째 앞 준비는 COCK(손을 허리로 당김, M5), 화면 흔들림 없음(Q5).",
        "v2(M3) 떨어짐: 첫째 0.3 · 둘째 0.45 · 셋째 0.75(이 스킬 최대 — 검 끝을 쏘아라 다음) · 모음[중] 0.2 · 후속[중]에서 반쯤 붙고 일어서며 붙음.",
    ], [], [
        K_(0, None, eg(tt(0)), "[약]"),
        K_(0.35, "cubicOut", conv(tt(0.35), leg=0.1, ar=0.1), "[중] 오른쪽으로 비켜 손을 뒤로"),
        K_(0.6, "sineInOut", conv(tt(0.6)), "[약] 더 감음"),
        K_(0.72, "expoOut", t1, "[강] 첫 찌르기(셋 중 가장 작게)"),
        K_(0.95, "sineOut", lunge(tt(0.95), 0.1, sink=(feet_of(t1)["R"], keep_bend(0.1, 1.85))), "[중] 무게 앞으로"),
        K_(1.3, "cubicInOut", conv(tt(1.3)), "[약] 왼쪽으로 비켜 몸을 감음"),
        K_(1.55, "sineInOut", conv(tt(1.55), nudge=(0.1, 0.08)), "[약] 무게를 뒤로 조금 더 — 찌르기 직전 웅크림"),
        K_(1.67, "expoOut", t2, "[강] 둘째 찌르기"),
        K_(1.9, "sineOut", lunge(tt(1.9), 0.15, sink=(feet_of(t2)["R"], keep_bend(0.15, 1.85))), "[중]"),
        K_(2.3, "cubicInOut", eg(tt(2.3), FR=None, FL=None), "[약] 뒤로 살짝 빠져 대기 자세, 숨 한 번"),
        K_(2.65, "sineInOut", eg(tt(2.65)), "[중] 들숨"),
        K_(2.92, "sineInOut", eg(tt(2.92), leg=0.2, ar=0.2, FL=None), "[중] 모음 — 뒷발에 무게, 손을 허리로 당기고 칼끝은 적에게(M5)"),
        K_(3.1, "expoOut", t3, "[강] 셋째 — 대시하며 몸을 다 던짐"),
        K_(3.4, "sineOut", lunge(tt(3.4), 0.25, fling=FLING, al=0.2, sink=(feet_of(t3)["R"], keep_bend(0.25, 1.85))), "[중] 무게 후속"),
        K_(3.65, "cubicInOut", eg(tt(3.65), FR=None, FL=None), "[약] 일어서며 칼을 거둠"),
        K_(4.0, "cubicInOut", eg(tt(4.0)), "[약]"),
    ], [
        '{ t = 0.05, k = "Dash", to = "Target", gap = 3.2, d = 0.15 }',
        '{ t = 0.55, k = "Trail", on = true }',
        '{ t = 0.72, k = "Hit", i = 1, fx = "Pierce" }',
        '{ t = 0.73, k = "Stop", d = 0.04 }',
        '{ t = 1.67, k = "Hit", i = 2, fx = "Pierce" }',
        '{ t = 1.68, k = "Stop", d = 0.04 }',
        '{ t = 2.0, k = "Trail", on = false }',
        "-- 뒤로 살짝 빠진다",
        '{ t = 2.05, k = "Dash", to = "Target", gap = 5.2, d = 0.3, e = "sineOut" }',
        '{ t = 2.95, k = "Fx", n = "Glint" }',
        '{ t = 3.0, k = "Trail", on = true }',
        "-- 대시하며 강하게",
        '{ t = 3.02, k = "Dash", to = "Target", gap = 3.4, d = 0.1 }',
        '{ t = 3.1, k = "Hit", i = 3, fx = "PierceBig" }',
        '{ t = 3.11, k = "Stop", d = 0.08 }',
        '{ t = 3.45, k = "Trail", on = false }',
        '{ t = 3.6, k = "Dash", to = "Home", d = 0.26 }',
    ], 4.0))

    db = lambda t: o(S + "DeepBreath", t)  # noqa: E731
    M.append(("Skills.DeepBreath", [
        "깊은 호흡: 칼을 얼굴 앞에 세워 경례하고 숨을 들이쉬었다 내쉰 뒤, 높은 겨눔(칼끝이 적 눈높이)으로 굳힌다(준비 자세 — 피해 없음)",
        "v2(M3): 숨은 평소라 붙음, 굳힘[강]만 팔 0.2·무릎 0.15(이 스킬 최대 — 피해 없는 준비 스킬이라 작게, M4).",
    ], [], [
        K_(0, None, eg(db(0)), "[약]"),
        K_(0.3, "cubicInOut", conv(db(0.3)), "[약] 경례"),
        K_(0.8, "sineInOut", conv(db(0.8)), "[중] 들숨 — 가슴을 펴며 발끝으로 살짝 서고 주머니 손이 따라 올라감"),
        K_(1.1, "sineInOut", conv(db(1.1)), "[약] 날숨"),
        K_(1.3, "expoOut", conv(db(1.3), leg=0.15, ar=0.2, rmode="aim"), "[강] 굳힘 — 손을 이마 높이로 들고 칼끝을 적 눈에, 무릎을 굽혀 무게를 내림"),
        K_(1.7, "cubicInOut", eg(db(1.7)), "[약]"),
    ], [
        '{ t = 0.35, k = "Fx", n = "Salute" }',
        '{ t = 0.8, k = "Fx", n = "Focus" }',
        '{ t = 1.3, k = "Fx", n = "FocusSnap" }',
    ], 1.7))

    pb = lambda t: o(S + "PointBlank", t)  # noqa: E731
    shot = pose(lunge(pb(0.72), 1.0, fling=FLING, al=0.8, a=88, b=-10))

    def draw(t, ar, leg):
        sp = conv(pb(t), leg=leg, ar=ar, al=leg, sup="L", lmode="aim", FR=None)
        sp["ra"] = ("hand", hand(pb(t), "R"), DRAW_POLE, 30)
        return sp

    M.append(("Skills.PointBlank", [
        "검 끝을 쏘아라(가토츠): 활을 당기듯 칼을 머리 옆으로 끌어 수평으로 겨누고 왼손으로 조준(떨림) →",
        "몸을 왼쪽으로 되돌리는 힘으로 한 줄기 빛처럼 꿰뚫고 지나가 피를 턴다(치부리)",
        "직업 필살(연계·25 기력·29) — 가장 깊은 자세(SHOT)·유일한 화면 흔들림(보스보다 짧게 0.45/0.22, Q5). 겨눔은 끝까지 감아 들어간다(M5·M6).",
        "v2(M3) 떨어짐: 겨눔[중] 팔꿈치가 뒤·위로 나오며 0.35 → 조준·떨림[약]에서 다시 붙어 움츠림 → 쏨[강] 1.0(직업 최대: 팔다리가 다 떨어져",
        "몸 전체가 한 줄로 쏘아짐) → 미끄러짐[중] 0.35 → 일어서며 붙음 → 털기[중] 팔 0.3 → 붙음.",
    ], [], [
        K_(0, None, eg(pb(0)), "[약]"),
        K_(0.3, "cubicOut", draw(0.3, 0.35, 0.2), "[중] 활시위 당기듯 겨눔"),
        K_(0.5, "sineInOut", draw(0.5, 0.0, 0.0), "[약] 조준 — 더 감고 낮춤"),
        K_(0.66, "sineInOut", draw(0.66, 0.0, 0.0), "[약] 떨림 — 무게를 뒷발에 다 실음"),
        K_(0.72, "expoOut", shot, "[강] 쏨"),
        K_(1.0, "linear", lunge(pb(1.0), 0.35, fling=FLING, al=0.3, sink=(feet_of(shot)["R"], keep_bend(0.35, 1.85))), "[중] 미끄러짐"),
        K_(1.18, "cubicOut", conv(pb(1.18)), "[약] 일어섬 — 피 털기(치부리): 등을 적에게 둔 채 칼을 옆 아래로"),
        K_(1.26, "expoOut", conv(pb(1.26), leg=0.1, ar=0.3, rmode="aim"), "[중] 휙 털기(몸이 칼을 따라 돎)"),
        K_(1.55, "sineInOut", conv(pb(1.55), tipmin=1.0), "[약] 여운 — 칼끝을 땅에서 조금 띄움(대기로 돌아오며 땅을 쓸지 않게)"),
        K_(2.0, "cubicInOut", eg(pb(2.0)), "[약]"),
    ], [
        '{ t = 0.3, k = "Fx", n = "Glint" }',
        '{ t = 0.66, k = "Trail", on = true }',
        "-- 적 진영 맨 끝 칸 너머까지 꿰뚫고 지나간다(2026-10-02 사용자)",
        '{ t = 0.67, k = "Dash", to = "Far", past = 5, d = 0.1 }',
        '{ t = 0.7, k = "Hit", i = 1, fx = "PointBlank" }',
        '{ t = 0.71, k = "Stop", d = 0.14 }',
        '{ t = 0.72, k = "Shake", a = 0.45, d = 0.22 }',
        '{ t = 0.95, k = "Trail", on = false }',
        '{ t = 1.24, k = "Fx", n = "Chiburi" }',
        '{ t = 1.5, k = "Dash", to = "Home", d = 0.34 }',
    ], 2.0))

    sg = lambda t: o(S + "Guard", t)  # noqa: E731
    M.append(("Skills.Guard", [
        "가드(스킬): 방어 태세 — 칼을 몸 앞에 수직으로 세우고 무게를 뒤로(무릎을 굽혀 받치고 숨 한 번 버팀)",
        "v2(M3): 세움[강] 팔 0.2·무릎 0.15 → 버팀[약]에서 붙음.",
    ], [], [
        K_(0, None, eg(sg(0)), "[약]"),
        K_(0.16, "backOut", eg(sg(0.16), leg=0.15, ar=0.2, FL=None, rmode="dir"), "[강] 세움"),
        K_(0.6, "sineInOut", eg(sg(0.6), FL=None), "[약] 버팀"),
        K_(0.9, "cubicInOut", eg(sg(0.9)), "[약]"),
    ], ['{ t = 0.16, k = "Fx", n = "GuardRing" }'], 0.9))

    dc = lambda t: o(S + "DuelChallenge", t)  # noqa: E731
    M.append(("Skills.DuelChallenge", [
        "결투 신청(방어 태세 스킬 1, 2026-11-07): 칼을 얼굴 앞에 세워 경례하고 고개를 숙였다가, 칼을 오른쪽 아래로 갈라 내려",
        "(경례 풀기) 팔을 쭉 뻗어 칼끝을 대상 눈높이에 겨눈다(도전, 붉은 표식) → 칼을 높이 세우고 왼팔을 활짝 펴 아군에게 보호막을 펼친다.",
        "피해 없음(Hit 사건 없음). 시작·끝 = 가드 대기(GD). v2(M3): 경례·풀기[중] 팔 0.1, 도전[강] 팔 0.3·무릎 0.15(이 스킬 최대), 펼침[중] 양팔 0.15.",
    ], [], [
        K_(0, None, gd(dc(0)), "[약]", "GD"),
        K_(0.28, "cubicInOut", conv(dc(0.28), ar=0.1), "[중] 경례", "GD"),
        K_(0.58, "sineInOut", conv(dc(0.58)), "[약] 고개 숙임", "GD"),
        K_(0.75, "expoOut", conv(dc(0.75), ar=0.1, rmode="aim"), "[중] 경례 풀기(갈라 내림)", "GD"),
        K_(1.0, "expoOut", conv(dc(1.0), leg=0.15, ar=0.3, rmode="aim"), "[강] 도전 — 칼끝을 대상 눈에", "GD"),
        K_(1.42, "sineOut", conv(dc(1.42)), "[약] 무게 앞으로", "GD"),
        K_(1.7, "expoOut", conv(dc(1.7), ar=0.15, al=0.15, rmode="aim", lmode="aim"), "[중] 보호막 펼침", "GD"),
        K_(2.1, "sineOut", conv(dc(2.1)), "[약] 가슴을 엶", "GD"),
        K_(2.6, "cubicInOut", gd(dc(2.6)), "[약]", "GD"),
    ], [
        '{ t = 0.34, k = "Fx", n = "Salute" }',
        '{ t = 0.72, k = "Trail", on = true }',
        '{ t = 1.1, k = "Trail", on = false }',
        '{ t = 1.0, k = "Fx", n = "Challenge" }',
        '{ t = 1.7, k = "Fx", n = "ShieldWave" }',
    ], 2.6))

    fd = lambda t: o(S + "ForcedDuel", t)  # noqa: E731
    rp = pose(lunge(fd(2.3), 0.45, fling=FLING, al=0.3))
    M.append(("Skills.ForcedDuel", [
        "강제 결투 응수(방어 태세 스킬 2): 가드 대기에서 한 번 더 낮추며 도발한다 → 끌려온 적의 공격을 칼로 세 번 쳐낸다",
        "(바깥 중 · 안쪽 약 빠르게 · 머리 위 강 크게 — 강중약 박자) → 밀려난 칼을 당겨 모았다가 한 번 되찌른다(리포스트, Hit 1).",
        "패리 수 3은 모션에 박혀 있다(받아낸 수에 따라 바꿀 수 없음). 시작·끝 = 가드 대기(GD). 패리마다 주머니 손·다리가 같이 받친다(M6).",
        "v2(M3) 떨어짐: 도발[중] 무릎 0.15 · 바깥 받기[중] 팔 0.15 · 머리 위 받기[강] 팔 0.3·무릎 0.2 · 리포스트[강] 런지 0.45(이 스킬 최대) → 0.15 → 붙음.",
    ], [], [
        K_(0, None, gd(fd(0)), "[약]", "GD"),
        K_(0.18, "expoOut", gd(fd(0.18), leg=0.15, FL=None), "[중] 도발 — 낮춤", "GD"),
        K_(0.55, "sineInOut", gd(fd(0.55)), "[약] 기다림", "GD"),
        K_(0.76, "expoOut", gd(fd(0.76), ar=0.15, rmode="dir"), "[중] 바깥 받기", "GD"),
        K_(0.9, "sineOut", gd(fd(0.9)), "[약]", "GD"),
        K_(1.14, "expoOut", gd(fd(1.14), rmode="dir"), "[약] 안쪽 빠르게", "GD"),
        K_(1.34, "sineOut", gd(fd(1.34)), "[약]", "GD"),
        K_(1.6, "quadIn", gd(fd(1.6), leg=0.15, ar=0.1, FL=None, rmode="dir"), "[중] 크게 받으려 낮춤", "GD"),
        K_(1.7, "expoOut", gd(fd(1.7), leg=0.2, ar=0.3, rmode="dir", FL=None), "[강] 머리 위 받기", "GD"),
        K_(1.98, "sineOut", gd(fd(1.98), leg=0.1, ar=0.1, FL=None, rmode="dir"), "[중] 밀려남", "GD"),
        K_(2.18, "cubicInOut", gd(fd(2.18), FR=None, FL=None), "[약] 당겨 모음", "GD"),
        K_(2.3, "expoOut", rp, "[강] 리포스트", "GD"),
        K_(2.55, "sineOut", lunge(fd(2.55), 0.15, fling=FLING, al=0.1, sink=(feet_of(rp)["R"], keep_bend(0.15, 1.85))), "[중] 무게 앞으로", "GD"),
        K_(3.0, "cubicInOut", gd(fd(3.0)), "[약]", "GD"),
    ], [
        '{ t = 0.2, k = "Fx", n = "TauntMark" }',
        '{ t = 0.78, k = "Fx", n = "ParrySpark" }',
        '{ t = 1.16, k = "Fx", n = "ParrySpark" }',
        '{ t = 1.72, k = "Fx", n = "ParryBig" }',
        '{ t = 2.15, k = "Dash", to = "Target", gap = 3.4, d = 0.12 }',
        '{ t = 2.2, k = "Trail", on = true }',
        '{ t = 2.3, k = "Hit", i = 1, fx = "Pierce" }',
        '{ t = 2.31, k = "Stop", d = 0.06 }',
        '{ t = 2.6, k = "Trail", on = false }',
        '{ t = 2.62, k = "Dash", to = "Home", d = 0.24 }',
    ], 3.0))

    md = lambda t: o(S + "Meditate", t)  # noqa: E731
    M.append(("Skills.Meditate", [
        "호흡(2026-10-03 사용자: '명상' → '호흡'): 칼을 얼굴 앞에 세워(경례) 눈을 감고, 크게 들이쉬어 가슴을 펴고 턱을 들었다가 길게 내쉰다",
        "v2(M3): 숨뿐이라 내내 팔다리 붙음(길이 0).",
    ], [], [
        K_(0, None, eg(md(0)), "[약]"),
        K_(0.35, "cubicInOut", conv(md(0.35)), "[약] 경례"),
        K_(0.95, "sineInOut", conv(md(0.95)), "[강] 크게 들이쉼"),
        K_(1.65, "sineInOut", conv(md(1.65)), "[중] 길게 내쉼"),
        K_(2.0, "sineInOut", conv(md(2.0)), "[약]"),
        K_(2.4, "cubicInOut", eg(md(2.4)), "[약]"),
    ], ['{ t = 0.5, k = "Fx", n = "Meditate" }'], 2.4))
    for m in M:
        settle(m[3])
    return M


# ─── Luau 쓰기 ───────────────────────────────
ORDER = ["Root", "Torso", "Head", "RUp", "RArm", "LUp", "LArm", "RThigh", "RLeg", "LThigh", "LLeg", "W"]
FIDGET = ["Torso", "Head", "RUp", "RArm", "LUp", "LArm"]


def rnd(name, v):
    if name in ("Root", "W"):
        return tuple(round(x, 2) for x in v[:3]) + tuple(round(x, 1) for x in v[3:])
    if name in HIDDEN.values():
        return tuple(round(x, 1) for x in v[:3]) + (round(v[3], 2),)
    return tuple(round(x, 1) for x in v)


def _w(a, ref):
    return a + 360 * round((ref - a) / 360)


def near3(v, ref, weapon=False):
    """같은 회전의 다른 표기 중 ref 에 가장 가까운 것(키 사이 선형 보간이 짧은 길로 돌게)"""
    a, b, c = v
    cands = [(a, b, c), (a + 180, 180 - b, c + 180)] if weapon else [(a, b, c), (180 - a, b + 180, c + 180)]
    best = None
    for x, y, z in cands:
        x, y, z = _w(x, ref[0]), _w(y, ref[1]), _w(z, ref[2])
        d = abs(x - ref[0]) + abs(y - ref[1]) + abs(z - ref[2])
        if best is None or d < best[0]:
            best = (d, (x, y, z))
    return best[1]


def clean(P, prev=None):
    """_info 빼고 반올림 + 앞 키에 가까운 표기(관절 3칸·숨은 마디 앞 3칸·무기 회전)"""
    out = {}
    for n in ORDER:
        v = tuple(P[n])
        if prev is not None and n in prev:
            if n == "W":
                v = v[:3] + near3(v[3:], prev[n][3:], True)
                v = v[:3] + (v[3] + P.get("_spin", 0),) + v[4:]
            elif n != "Root":
                v = near3(v[:3], prev[n][:3]) + v[3:]
        out[n] = rnd(n, v)
    return out


def lua_v(v):
    return "{ " + ", ".join("%g" % x for x in v) + " }"


def lua_pose(P, names=ORDER):
    return "{ " + ", ".join("%s = %s" % (n, lua_v(P[n])) for n in names if n in P) + " }"


HEAD = """--!strict
--[[
	결투사 — 레이피어 펜서. (2026-09-28, 자세 다시 2026-09-30, 모션 리워크 2026-12-11, 팔뚝·종아리 v2 2026-12-13)
	** 이 파일은 tools/combat/design/duelist_v2.py 가 만든다 — 손으로 고치지 말 것 **

	성격: 절제·정밀·빠름. 옆으로 선 펜싱 자세(오른 어깨가 적을 봄), 뒷손은 주머니에 꽂은 여유.
	      움직임은 짧고 날카롭게(expoOut), 큰 동작 없이 **선 하나**로 찌른다. 축은 패링.
	참고: 카포 페로(1610) 테르차 — 앞팔을 적에게 뻗어 칼끝을 적 얼굴에, 손보호 고리는 아래.
	      검 끝을 쏘아라 = 가토츠(칼을 머리 옆으로 끌어 수평 겨눔, 앞손이 조준선).
	레퍼런스(M2 — 실제 동작 → 과장):
	      카포 페로 『Gran Simulacro』(1610) 런지(botta lunga) — 앞무릎을 굽혀 무릎이 발끝 위, 뒷다리를 곧게 펴 팔·칼·뒷다리가 한 줄.
	          과장: 찌르기 끝에 숨은 허벅지·윗팔이 떨어져(아래) 실제보다 길게 쏘아지고, 끝 자세를 0.2~0.3초 버팀.
	      고전 펜싱 앙가르드·아펠(앞발 구르기)·물리네(손목으로 칼 한 바퀴)·바트(쳐내기)·리포스트·식스트 패리·경례(salut).
	      가토츠(『바람의 검심』 사이토 하지메) — 활시위를 당기듯 팔꿈치를 뒤·위로 빼고 칼을 수평으로 겨눔.
	      이아이도 치부리(피 털기) — 등을 돌린 채 칼을 옆 아래로 휙.
	M3 팔뚝·종아리(사용자 2026-12-13 확정): R6 팔 = 팔꿈치 아래, 다리 = 무릎 아래. 윗팔·허벅지는 숨은 마디(RUp·LUp·RThigh·LThigh =
	      {x,y,z,길이}, MotionMath 머리 주석)로 늘 있고, 평소엔 붙어 있다가(길이 0) 공격 순간에만 떨어진다 = 과장.
	      떨어짐은 박을 따른다: 약 0 · 중 조금 · 강 크게, 최대는 M4 힘 순서 — 검 끝을 쏘아라 1.0 > 찔러찔러또찔러 0.75 >
	      앞뒤관통 0.55 > 강제 결투 응수 0.45 > 회피 0.4 > 결투 신청·피격·내려놓임 0.3 > 방어 0.25 > 깊은 호흡·가드 0.2 > 대기·호흡 0.
	      무릎은 앞으로만 굽고, 딛은 종아리는 무릎 앞으로 20°(곧은 다리 30°)를 넘지 않는다. 발은 땅(−3)에 딛는다(묻힘 없음).
	리워크 기준: 회사/모션_이펙트_리워크_사양.md(M1~M6-1). 키마다 [약]/[중]/[강] = 그 키로 가는 박의 세기.
	      스킬 = 약→중→강→중→약, 대기·버릇·반응 = 강약중강약. 가장 깊은 런지(SHOT)와 화면 흔들림은 검 끝을 쏘아라 하나만(Q5).
	      진단·고친 것: 회사/모션_리워크_진단.md 결투사 절, 회사/모션_리워크/Duelist_v2.md.
	무기 종류: Thrust1H (WeaponDefinitions.Rapier)
	사건 이름(k): Hit(i = 몇 번째 타격) · Dash(to = Target/Home/Far, gap = 대상 앞 거리, 음수면 뚫고 지나감 · Far = 적 진영 맨 끝 너머 past 스터드)
	              Fx(n = ClassFx.Duelist 의 이름) · Trail(on) · Shake(a, d) · Stop(d = 타격 정지)
]]
local Kit = require(script.Parent.Parent.MotionKit)
local K = Kit.K

-- 기본 자세(사용자 지정 2026-09-30 `스탠딩/직업 베이스 모션.md`, 다시 2026-10-02 "너가 나를 이길 수 있을 것 같아?" 느낌):
--   몸을 62° 옆으로 틀어 오른 어깨를 적에게 두고 오른팔(팔뚝)로 적을 겨눈다 — 칼끝은 적 가슴, 팔뚝은 그보다 조금 아래를 향해
--   칼끝이 팔 선보다 살짝 위. 상체는 뒤로 12° 젖히고 고개는 적 쪽으로 돌려 턱을 든 채 내려다본다. 손보호 고리는 아래,
--   손목은 날 축 둘레로 오른쪽으로 돌림(2026-10-02 사용자). 왼손은 주머니. 앞다리는 곧게 적 쪽으로 내밀고(종아리 ~19°),
--   무게는 무릎을 굽힌 뒷다리에. 평소라 윗팔·허벅지는 붙어 있다(길이 0) — 숨은 윗팔은 팔꿈치를 살짝 굽힌 펜싱 팔 방향.
"""


def write(M, path=OUT):
    named = {"EG": None, "GD": None}
    # 바탕 자세 = 앞뒤관통 첫 키(대기 겨눔) · 가드 대기 첫 키
    for name, _c, _p, keys, _e, _d in M:
        if name == "Skills.FrontBackPierce":
            named["EG"] = clean(keys[0][2])
        if name == "GuardIdle":
            named["GD"] = clean(keys[0][2])
    out = [HEAD]
    out.append("local EG = " + lua_pose(named["EG"]))
    out.append("-- 방어 태세 가드 대기: 무게 중심 낮추고 뒷발에 싣고 칼을 몸 앞에 세운다(방어 태세 대기·두 기술의 시작/끝 자세)")
    out.append("local GD = " + lua_pose(named["GD"]))
    out.append("")
    out.append("return {")
    out.append("\tStance = EG,")
    skills_open = False
    for name, comment, props, keys, events, dur in M:
        skill = name.startswith("Skills.")
        if skill and not skills_open:
            out.append("")
            out.append("\tSkills = {")
            skills_open = True
        ind = "\t\t" if skill else "\t"
        nm = name.split(".")[-1]
        out.append("")
        out += [ind + "-- " + c for c in comment]
        if name == "Fidgets":
            out.append(ind + "Fidgets = {")
            ind2 = ind + "\t"
            out.append(ind2 + "{")
            body = ind2 + "\t"
        else:
            out.append(ind + nm + " = {")
            body = ind + "\t"
        out.append(body + "Duration = %g," % dur)
        for p in props:
            out.append(body + p + ",")
        out.append(body + "Keys = {")
        prev = None
        for t, e, P, beat, base in keys:
            C = clean(P, prev)
            prev = C
            es = "nil" if e is None else '"%s"' % e
            if name == "Fidgets":
                ee = "" if e is None else ', e = "%s"' % e
                out.append(body + "\t{ t = %g%s, %s }, -- %s" % (t, ee, ", ".join("%s = %s" % (n, lua_v(C[n])) for n in FIDGET), beat))
                continue
            B = named[base]
            diff = [n for n in ORDER if C[n] != B[n]]
            if diff:
                out.append(body + "\tK(%g, %s, %s, { %s }), -- %s" % (t, es, base, ", ".join("%s = %s" % (n, lua_v(C[n])) for n in diff), beat))
            else:
                out.append(body + "\tK(%g, %s, %s), -- %s" % (t, es, base, beat))
        out.append(body + "},")
        if events:
            out.append(body + "Events = {")
            for ev in events:
                out.append(body + "\t" + (ev if ev.startswith("--") else ev + ","))
            out.append(body + "},")
        if name == "Fidgets":
            out.append(ind2 + "},")
        out.append(ind + "},")
    if skills_open:
        out.append("\t},")
    out.append("}")
    text = "\n".join(out) + "\n"
    open(path, "w", encoding="utf-8", newline="\n").write(text)
    return named


# ─── 점검 ───────────────────────────────
PARTS = {"Torso": (2, 2, 1), "Head": (1.2, 1.2, 1.2), "LArm": (1, 2, 1), "RLeg": (1, 2, 1), "LLeg": (1, 2, 1)}


def inside(cf, p, size, m=0.06):
    q = cf.inv().pt(p)
    return all(abs(q[i]) < size[i] / 2 - m for i in range(3))


def blade_hits(P):
    """칼날 점(손에서 0.75 ~ 칼끝 4.6)이 몸 부품 안·땅 밑에 들어간 곳"""
    w = solve(P)
    wc = weapon_cf(P, "W")
    bad = set()
    for i in range(27):
        p = wc.pt((0, 0.75 + i * 0.15, 0))
        if p[1] < GROUND - 0.02:
            bad.add("땅")
        for n, s in PARTS.items():
            if inside(w[n], p, s):
                bad.add(n)
    return bad


def arm_in_torso(P):
    w = solve(P)
    bad = []
    for arm in ("RArm", "LArm"):
        for i in range(6):
            p = w[arm].pt((0, 0.6 - i * 0.3, 0))
            if inside(w["Torso"], p, (2, 2, 1), 0.15):
                bad.append(arm)
                break
    return bad


def slerp_w(a, b, s):
    """MotionMath.slerpWeapon 과 같게: 한 값이라도 180° 넘게 바뀌면 오일러 그대로, 아니면 최단 호"""
    if any(abs(y - x) > 180 for x, y in zip(a[3:], b[3:])):
        return tuple(x + (y - x) * s for x, y in zip(a, b))
    Ra, Rb = angles(*a[3:]).R, angles(*b[3:]).R
    Q = mm(tr(Ra), Rb)
    ang = math.acos(max(-1.0, min(1.0, (Q[0][0] + Q[1][1] + Q[2][2] - 1) / 2)))
    if ang < 1e-6:
        Rs = Ra
    else:
        ax = (Q[2][1] - Q[1][2], Q[0][2] - Q[2][0], Q[1][0] - Q[0][1])
        e = [rot_axis(v, ax, s * ang / D) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        Rs = mm(Ra, cols(*e))
    return tuple(x + (y - x) * s for x, y in zip(a[:3], b[:3])) + to_angles(Rs)


def lerp_pose(A, B, a):
    return {n: (slerp_w(A[n], B[n], a) if n == "W" else tuple(x + (y - x) * a for x, y in zip(A[n], B[n]))) for n in A}


def changed(A, B):
    g = {"Root": ["Root"], "Torso": ["Torso"], "Head": ["Head"], "R팔": ["RUp", "RArm"], "L팔": ["LUp", "LArm"],
         "R다리": ["RThigh", "RLeg"], "L다리": ["LThigh", "LLeg"], "칼": ["W"]}
    n = 0
    for _, chans in g.items():
        hit = False
        for c in chans:
            a, b = A[c], B[c]
            for i, (x, y) in enumerate(zip(a, b)):
                pos = (c in ("Root", "W") and i < 3) or (c in HIDDEN.values() and i == 3)
                if abs(x - y) > (0.03 if pos else 2.4):
                    hit = True
        n += hit
    return n


def check(M):
    rows, bad = [], []
    maxL = {}
    for name, _c, props, keys, _e, dur in M:
        loop = any("Loop" in p for p in props)
        prev = None
        cl = []
        for t, e, P, beat, base in keys:
            C = clean(P, prev)
            prev = C
            cl.append((t, C, beat, P["_info"]))
        mL = 0.0
        for i, (t, C, beat, info) in enumerate(cl):
            tag = "%s t=%g" % (name, t)
            mL = max(mL, C["RUp"][3], C["LUp"][3], C["RThigh"][3], C["LThigh"][3])
            for side in ("R", "L"):
                lo = low(C, side)
                if lo < GROUND - 0.03:
                    bad.append("%s %s발 묻힘 %.2f" % (tag, side, lo - GROUND))
                if side in info["planted"]:
                    if lo > GROUND + 0.03:
                        bad.append("%s %s발 뜸 %.2f" % (tag, side, lo - GROUND))
                    ah, bend = shin_ahead(C, side)
                    lim = 20 if bend > 10 else 30
                    if ah > lim:
                        bad.append("%s %s종아리 무릎 앞 %.0f° (굽힘 %.0f°, 한도 %d)" % (tag, side, ah, bend, lim))
            hb = blade_hits(C)
            if hb:
                bad.append("%s 칼날이 %s" % (tag, "·".join(sorted(hb))))
            ai = arm_in_torso(C)
            if ai:
                bad.append("%s %s 몸통 파고듦" % (tag, "·".join(ai)))
            if i > 0:
                A = cl[i - 1][1]
                for n in ORDER:
                    if n in ("Root",):
                        continue
                    k0 = 3 if n == "W" else 0
                    if any(abs(C[n][k0 + j] - A[n][k0 + j]) > 180 for j in range(3)) and not (n == "W" and keys[i][2].get("_spin")):
                        bad.append("%s %s 오일러 한 바퀴(%s → %s)" % (tag, n, A[n], C[n]))
                last = (i == len(cl) - 1) and not loop
                nch = changed(A, C)
                if nch < 4 and not last and name not in ("Fidgets", "Idle", "GuardIdle", "Held"):  # 숨 고리는 1~2° 숨(진단 M6 = 스킬 키)
                    bad.append("%s 바뀐 마디 %d(M6 ≥ 4)" % (tag, nch))
                # 키 사이 칼 표본
                for s in (0.25, 0.5, 0.75):
                    hb = blade_hits(lerp_pose(A, C, s))
                    if hb:
                        bad.append("%s 앞 키 사이 %.2f 칼날이 %s" % (tag, s, "·".join(sorted(hb))))
                        break
            if "[강]" in beat and name not in ("Idle", "GuardIdle", "Held", "Fidgets", "Skills.Meditate"):  # 숨만 쉬는 모션은 센 박 = 들숨
                after = [(tt, CC) for tt, CC, _b, _i in cl if t < tt <= t + 0.45]
                ok = any(max(abs(CC["Root"][j] - C["Root"][j]) for j in range(3)) > 0.03
                         or max(abs(CC["Root"][j] - C["Root"][j]) for j in range(3, 6)) > 2.4 for _tt, CC in after)
                if not ok and t > 0:
                    bad.append("%s [강] 뒤 0.45초 안 Root 키 없음(M6-1)" % tag)
        maxL[name] = mL
    return maxL, bad


if __name__ == "__main__":
    # 2026-12-13 3판부터 Duelist.luau 는 duelist_v3.py 가 쓴다(대기 계열 = 3f73730 글자 그대로). 이 파일을 돌려도 3판으로 넘긴다.
    if "--v2" not in sys.argv:
        import runpy
        runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "duelist_v3.py"), run_name="__main__")
        sys.exit(0)
    M = motions()
    maxL, bad = check(M)
    print("최대 떨어짐(윗팔·허벅지 길이 중 가장 큰 값):")
    for k, v in maxL.items():
        print("  %-28s %.2f" % (k, v))
    print("점검 %d 건" % len(bad))
    for b in bad:
        print("  - " + b)
    if "--check" not in sys.argv:
        write(M)
        print("썼음", OUT)
