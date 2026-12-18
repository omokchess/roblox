"""광전사 자세 표(berserker2_out.txt)를 만든다 — 2026-12-18 다시(사용자: "버서커 대검 날 비율이 너무 작아. 손잡이 부분은 1/4정도만 남게").
피의 참마대검(WeaponDefinitions.Bloodsword): 손잡이 y -0.92~0.30, 코등이 ~0.50, 날 0.50~5.30(앞날 -Z). 원점 = 오른손 쥔 점.
  오른손 y 0, 왼손 y -0.65(둘 다 짧은 손잡이 위). 데인 액스 때의 '두 손을 벌려 위 손을 미끄러뜨리기'는 없앴다 — 날을 잡게 된다.
무게 = 판때기 같은 대검: 골반(Root)이 먼저 돌고 날은 뒤처져 끌려온다 → 센 박 → 날이 땅에 닿아 한 번 튀고 내려앉는다.
두 손 자세는 **정확히 푼다**: 곧은 R6 팔의 손은 어깨 축 둘레 구(반지름 posecalc.ARM) 위에만 가므로, 날 방향을 정하면 두 손이
  다 닿는 쥔 점은 원 하나다 → 그 원에서 바라는 자리에 가장 가까운 점(grip2). 팔 비틀기는 몸통·머리를 덜 파고드는 각.
땅에 닿는 자세는 날 윤곽(OUT_E 앞날·OUT_S 등)의 가장 낮은 점이 땅(y -3) 바로 위(want)가 되게 날 숙임을 찾는다.
방향 표기: yaw = 골반(Root) 기준 오른쪽이 + (0 앞, 90 오른쪽, 180 뒤), pitch = 위가 +.
쓰는 법: python berserker2_gen.py && python berserker_motions.py
점검: lune run tools/combat/export_motions.luau && python tools/combat/design/berserker_check.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twohand import *  # noqa: F401,F403

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ["Root", "Torso", "Head", "RArm", "LArm", "RLeg", "LLeg", "W"]
RY, LY = 0.0, -0.65
GROUND = -3.0
REST = -2.98  # 땅에 닿은 날의 가장 낮은 점(땅 바로 위)
# 날 윤곽(무기 y, z): 앞날 · 등
OUT_E = [(0.5, -0.62), (2.0, -0.72), (3.0, -0.83), (4.1, -0.95), (4.6, -0.905), (5.0, -0.75), (5.3, -0.5)]
OUT_S = [(0.5, 0.53), (3.6, 0.57), (4.4, 0.44), (5.3, -0.5)]
HEAD_PTS = [(0, y, z) for y, z in OUT_E + OUT_S] + [(0, 0.4, -0.88), (0, 0.4, 0.78), (0, -1.15, 0)]  # + 코등이 양 끝·자루끝
BODY = {"Torso": (1, 1, 0.5), "Head": (0.625, 0.6, 0.6), "RArm": (0.5, 1, 0.5), "LArm": (0.5, 1, 0.5), "RLeg": (0.5, 1, 0.5), "LLeg": (0.5, 1, 0.5)}
POSES, NOTES = {}, {}


def _width(y, out):
    for (a, za), (b, zb) in zip(out, out[1:]):
        if a <= y <= b:
            return za + (zb - za) * (y - a) / (b - a)
    return out[-1][1]


BLADE_PTS = [(0, y, z0 + (z1 - z0) * k / 4) for y in [0.6 + 0.235 * i for i in range(21)]
             for z0, z1 in [(_width(y, OUT_E), _width(y, OUT_S))] for k in range(5)]


def lowest(P):
    c = weapon_cf(P, "W")
    return min(c.pt(p)[1] for p in HEAD_PTS)


def body_hits(P, inset=0.06):
    """날(너비까지)이 들어간 몸 상자 → {이름: 점 수}"""
    w = solve(P)
    c = weapon_cf(P, "W")
    hits = {}
    for p in BLADE_PTS:
        q = c.pt(p)
        for n, half in BODY.items():
            v = mv(tr(w[n].R), sub(q, w[n].p))
            if all(abs(v[i]) < half[i] - inset for i in range(3)):
                hits[n] = hits.get(n, 0) + 1
    return hits


def feet(P):
    w = solve(P)
    return tuple(round(w[n].pt((0, -1, 0))[1] - GROUND, 2) for n in ("RLeg", "LLeg"))


def left_miss(P):
    """왼손 끝 ↔ 손잡이 왼손 자리(y LY) 거리, 오른손 끝 ↔ 무기 원점 거리 중 큰 것"""
    return max(dist(hand(P, "L"), wpoint(P, "W", (0, LY, 0))), dist(hand(P, "R"), wpoint(P, "W", (0, RY, 0))))


def root_R(P):
    r = P["Root"]
    return orient(r[3], r[4], r[5]).R


def rot(axis, deg):
    x, y, z = norm(axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return ((c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s),
            (y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s),
            (z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)))


def rslerp(Ra, Rb, t):
    """회전 행렬 Ra → Rb 가장 짧은 호로 t 만큼"""
    Rr = mm(tr(Ra), Rb)
    ang = math.degrees(math.acos(max(-1, min(1, (Rr[0][0] + Rr[1][1] + Rr[2][2] - 1) / 2))))
    ax = (Rr[2][1] - Rr[1][2], Rr[0][2] - Rr[2][0], Rr[1][0] - Rr[0][1])
    return mm(Ra, rot(ax, ang * t)) if ang > 1e-3 and math.sqrt(sum(v * v for v in ax)) > 1e-6 else Ra


# ── 팔: 손이 정확히 target 에 닿는 각도. 남는 자유도(비틀기)는 몸통·머리·다른 팔을 덜 파고들고 ref 에 가까운 쪽
_ARM_PTS = [(x, y, z) for x in (-0.5, 0, 0.5) for y in (-1, -0.6, -0.2, 0.2, 0.6, 1) for z in (-0.5, 0, 0.5)]


def arm_exact(P, side, target, ref):
    arm = "RArm" if side == "R" else "LArm"
    s = 1 if side == "R" else -1
    w = solve(P)
    T = w["Torso"]
    b = norm(sub(T.inv().pt(target), (s, 0.5, 0)))
    a = norm((0.5 * s, -1.5, 0))
    ax = cross(a, b)
    R0 = rot(ax, math.degrees(math.acos(max(-1, min(1, dot(a, b)))))) if math.sqrt(dot(ax, ax)) > 1e-6 else (I3 if dot(a, b) > 0 else rot((0, 0, 1), 180))
    Hd = T.inv() * w["Head"]
    best = None
    for phi in range(0, 360, 4):
        R = mm(rot(b, phi), R0)
        c = sub((s, 0.5, 0), mv(R, (-0.5 * s, 0.5, 0)))  # 팔 가운데(몸통 공간)
        bad = 0
        for p in _ARM_PTS:
            q = add(mv(R, p), c)
            if abs(q[0]) < 0.9 and abs(q[1]) < 0.95 and abs(q[2]) < 0.45:
                bad += 1
            v = mv(tr(Hd.R), sub(q, Hd.p))
            if all(abs(v[i]) < 0.5 for i in range(3)):
                bad += 1
        x, y, z = to_orient(R)
        for e in ((x, y, z), (180 - x, y + 180, z + 180)):
            e = tuple(wrap(e[i], ref[i]) for i in range(3))
            far = sum(abs(e[i] - ref[i]) for i in range(3))
            score = bad * 12 + far
            if best is None or score < best[0]:
                best = (score, e)
    return tuple(round(v, 1) for v in best[1])


def grip2(P, grip_t, R_w, refR=(70, 20, 0), refL=(70, -20, 0)):
    """두 손: 무기 회전 R_w(캐릭터 공간)를 그대로 두고, 두 손이 정확히 닿는 쥔 점 중 grip_t(몸통 공간)에 가장 가까운 곳을 쥔다"""
    T = T_of(P)
    d = tuple(R_w[i][1] for i in range(3))
    pR, pL = T.pt((1, 0.5, 0)), T.pt((-1, 0.5, 0))
    c1, c2 = sub(pR, scale(d, RY)), sub(pL, scale(d, LY))
    m, n = scale(add(c1, c2), 0.5), norm(sub(c2, c1))
    rho = math.sqrt(ARM ** 2 - dist(c1, c2) ** 2 / 4)
    v = sub(T.pt(grip_t), m)
    v = norm(sub(v, scale(n, dot(v, n))))
    g = add(m, scale(v, rho))
    P["RArm"] = arm_exact(P, "R", add(g, scale(d, RY)), refR)
    P["LArm"] = arm_exact(P, "L", add(g, scale(d, LY)), refL)
    P["W"] = aim(P, "W", R_w, g)
    return P


def blade_R(P, yaw, pitch, edge):
    """골반 기준 yaw·세상 기준 pitch 방향의 날, 앞날이 edge(골반 공간) 쪽"""
    y, p = math.radians(yaw), math.radians(pitch)
    R = root_R(P)
    return frame(mv(R, (math.sin(y) * math.cos(p), math.sin(p), -math.cos(y) * math.cos(p))), mv(R, edge))


def plant(P, sole=-3.06):
    """두 발바닥 가운데가 땅(sole)에 오게 다리 앞뒤 벌림(x)만 맞춘다 — 골반 높이(Root y)가 곧 무릎 굽힘"""
    for leg in ("RLeg", "LLeg"):
        x, y, z = P[leg]
        s = 1 if x >= 0 else -1
        def foot(a):  # noqa: E306
            return solve(dict(P, **{leg: (s * a, y, z)}))[leg].pt((0, -1, 0))[1]
        P[leg] = (s * min((a / 2 for a in range(0, 141)), key=lambda a: abs(foot(a) - sole) + abs(a - abs(x)) * 2e-3), y, z)
    return P


def pose(root, torso, head, rleg, lleg, rarm=(60, 0, 0), larm=(4, 0, -12), air=False):
    P = {"Root": root, "Torso": torso, "Head": head, "RArm": rarm, "LArm": larm, "RLeg": rleg, "LLeg": lleg}
    return P if air else plant(P)


def var(base, **over):
    """base 에서 몸만 바꾼 자세(발은 다시 땅에)"""
    return plant(dict(base, **over))


def put(name, P, note):
    two = left_miss(P)
    h = body_hits(P)
    POSES[name] = {k: P[k] for k in KEYS}
    tag = f"두 손 어긋남 {two:.2f}" if two < 0.5 else "한 손"
    NOTES[name] = f"{note} ({tag}, 날 최저 {lowest(P):.2f})"
    print(f"{name:12} {tag} 최저 {lowest(P):6.2f} 발 {feet(P)}", "✕몸 " + str(h) if h else "", flush=True)
    return P


def two(name, note, P, grip, yaw, pitch, edge, want=None, refR=(70, 20, 0), refL=(70, -20, 0)):
    """두 손 자세. want 가 있으면 날 최저점이 want 가 되는 pitch 를 주어진 값 둘레 ±35° 에서 찾는다"""
    if want is not None:
        best = None
        for i in range(-70, 71):
            q = pitch + i / 2
            Q = grip2_fast(P, grip, blade_R(P, yaw, q, edge))
            e = abs(Q - want) + abs(i) * 1e-4
            if best is None or e < best[0]:
                best = (e, q)
        pitch = best[1]
        # 잘게
        pitch = min((pitch + k / 20 for k in range(-10, 11)), key=lambda q: abs(grip2_fast(P, grip, blade_R(P, yaw, q, edge)) - want))
    grip2(P, grip, blade_R(P, yaw, pitch, edge), refR, refL)
    return put(name, P, f"{note} — 숙임 {pitch:.0f}°")


def grip2_fast(P, grip_t, R_w):
    """grip2 와 같은 쥔 점에서 날 최저 높이만(팔은 안 푼다)"""
    T = T_of(P)
    d = tuple(R_w[i][1] for i in range(3))
    c1, c2 = sub(T.pt((1, 0.5, 0)), scale(d, RY)), sub(T.pt((-1, 0.5, 0)), scale(d, LY))
    m, n = scale(add(c1, c2), 0.5), norm(sub(c2, c1))
    v = sub(T.pt(grip_t), m)
    v = norm(sub(v, scale(n, dot(v, n))))
    g = add(m, scale(v, math.sqrt(ARM ** 2 - dist(c1, c2) ** 2 / 4)))
    return min(add(mv(R_w, p), g)[1] for p in HEAD_PTS)


def one(name, note, P, yaw, pitch, edge, want=None):
    """한 손 자세: 오른팔은 준 각 그대로, 손에 쥔 채 날 방향만. want 면 날 최저점이 want 가 되는 pitch"""
    h = hand(P, "R")
    if want is not None:
        low = lambda q: min(add(mv(blade_R(P, yaw, q, edge), p), h)[1] for p in HEAD_PTS)  # noqa: E731
        pitch = min((pitch + k / 10 for k in range(-400, 401)), key=lambda q: abs(low(q) - want) + abs(q - pitch) * 1e-5)
    P["W"] = aim(P, "W", blade_R(P, yaw, pitch, edge), h)
    return put(name, P, f"{note} — 숙임 {pitch:.0f}°")


def mid(name, note, a, b, t):
    """두 손 자세 a → b 사이 t 만큼의 길잡이: 몸은 값대로, 날은 골반 공간에서 가장 짧은 호로 돌리고 두 손을 다시 정확히 쥔다"""
    A, B = POSES[a], POSES[b]
    P = {k: tuple(A[k][i] + (B[k][i] - A[k][i]) * t for i in range(len(A[k]))) for k in KEYS if k != "W"}
    Ra, Rb = mm(tr(root_R(A)), weapon_cf(A, "W").R), mm(tr(root_R(B)), weapon_cf(B, "W").R)
    ga = T_of(A).inv().pt(weapon_cf(A, "W").p)
    gb = T_of(B).inv().pt(weapon_cf(B, "W").p)
    g = tuple(ga[i] + (gb[i] - ga[i]) * t for i in range(3))
    grip2(P, g, mm(root_R(P), rslerp(Ra, Rb, t)), P["RArm"], P["LArm"])
    return put(name, P, note)


def slide(name, note, a, b, t, want):
    """a → b 사이 길잡이(한 손): 몸·팔은 값대로, 날은 골반 공간에서 짧은 호로 돌린 뒤 끝이 땅에 얹히게 숙임만 맞춘다(엔진 길로는 날이 땅을 판다)"""
    A, B = POSES[a], POSES[b]
    P = plant({k: tuple(A[k][i] + (B[k][i] - A[k][i]) * t for i in range(len(A[k]))) for k in KEYS if k != "W"})
    R = rslerp(mm(tr(root_R(A)), weapon_cf(A, "W").R), mm(tr(root_R(B)), weapon_cf(B, "W").R), t)
    d, edge = (R[0][1], R[1][1], R[2][1]), (-R[0][2], -R[1][2], -R[2][2])
    return one(name, note, P, math.degrees(math.atan2(d[0], -d[2])), math.degrees(math.asin(d[1])), edge, want)


def write():
    lines = []
    for name, P in POSES.items():
        lines.append(f"-- {name} {NOTES[name]}")
        lines.append(f"local {name} = {{ " + ", ".join(f"{k} = {f(P[k])}" for k in KEYS) + " }")
    open(os.path.join(HERE, "berserker2_out.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    DOWN, UP, FRONT = (0, -1, 0), (0, 1, 0), (0, 0, -1)
    # ── 대기(차분한 전투광): 꼿꼿이 힘 빼고, 늘어뜨린 오른손에 대검을 쥐고 날 끝을 오른쪽 앞 땅에 얹어 둔다.
    #    앞날을 바깥 아래로 비스듬히 — 옆(게임 카메라)·앞 3/4 어디서 봐도 넓은 날 면이 보인다
    CALM = pose((0, -0.06, 0, 0, -18, 0), (-6, 2, 0), (-6, 16, -3), (4, 0, 7), (-3, 0, -7), rarm=(12, 0, 8), larm=(2, 0, -7))
    SIDE = (0.7, -1, 0)
    one("CALM", "대기: 힘 빼고 서서 대검을 한 손에 늘어뜨려 날 끝을 오른쪽 앞 땅에 얹어 둔다", CALM, 6, -18, SIDE, REST)

    # ── 끌기(돌진·회피): 골반이 먼저 돌며 웅크리고 날은 옆으로 처져 끌려오다(LAG) 등 뒤로 끌린다(DRAG)
    LAG = pose((0, -0.5, 0.1, 0, -34, 0), (-24, -6, 0), (14, 30, 0), (40, 0, 12), (-32, 0, -12), rarm=(14, 0, 22), larm=(14, -10, -10))
    one("LAG", "끌기 1: 골반이 먼저 돌며 웅크림 — 날은 뒤처져 오른쪽 옆 땅을 긁는다", LAG, 75, -18, SIDE, REST)
    DRAG = pose((0, -0.72, 0.2, 0, -20, 0), (-38, -6, 0), (30, 20, 0), (48, 0, 12), (-46, 0, -12), rarm=(14, 0, 20), larm=(30, -22, 0))
    one("DRAG", "끌기 2: 깊게 웅크려 한 손으로 대검을 등 뒤 땅에 끈다", DRAG, 162, -15, SIDE, REST)

    # ── 내려찍기: 왼손을 보태 쥐고(GATHER) → 등 뒤로 넘김(RAISE) → 골반 먼저 앞으로(OVER) → 찍음(CHOP) → 튐 → 내려앉음
    GA = pose((0, -0.2, 0.2, 0, -30, 0), (-14, -14, 0), (12, 34, 0), (30, 0, 12), (-30, 0, -12))
    two("GATHER", "왼손이 자루 끝을 마저 쥐고 날을 오른쪽 뒤에서 퍼 올린다", GA, (0.7, -0.6, -0.9), 100, -13, (0.8, -0.8, 0.3))
    RA = pose((0, -0.15, 0.25, 0, -20, 0), (14, -8, 0), (14, 24, 0), (16, 0, 12), (-18, 0, -12))
    two("RAISE", "머리 위로 넘김(내려찍기 예비): 두 손은 오른쪽 이마 옆, 날은 오른 어깨 너머 등 뒤, 앞날은 위", RA, (0.75, 1.5, -0.5), 152, 36, UP, refR=(150, 20, 0), refL=(150, -30, 0))
    SC = pose((0, -0.2, 0.25, 0, -28, 0), (2, -14, 0), (10, 32, 0), (24, 0, 12), (-26, 0, -12))
    two("SCOOP", "오른쪽에서 어깨 위로 퍼 올리는 중(앞날이 바깥으로 돌아 위로)", SC, (0.8, 0.5, -1.2), 96, 22, (0.4, 1, 0.5), refR=(110, 20, 0), refL=(110, -30, 0))
    OV = pose((0, -0.2, -0.35, 0, -10, 0), (6, 0, 0), (10, 8, 0), (34, 0, 12), (-30, 0, -12))
    two("OVER", "골반이 먼저 앞으로 나가고 날은 뒤처져 머리 위를 넘는 중", OV, (0.3, 1.3, -1.0), 10, 80, FRONT, refR=(140, 20, 0), refL=(140, -20, 0))
    CH = pose((0, -0.75, -0.6, 0, -8, 0), (-36, 0, 0), (28, 6, 0), (52, 0, 12), (-48, 0, -12))
    two("CHOP", "내려찍은 끝: 깊게 숙여 두 손이 배 앞 아래, 앞날이 앞 땅을 찍는다", CH, (0.1, -0.9, -1.2), 4, -8, DOWN, REST)
    two("CHOP_UP", "찍은 반동: 날이 땅에서 한 번 튀고 몸이 들린다", var(CH, Root=(0, -0.6, -0.5, 0, -10, 0), Torso=(-27, 2, 0), Head=(24, 8, 0), RLeg=(46, 0, 12), LLeg=(-44, 0, -12)),
        (0.1, -0.7, -1.2), 4, 0, DOWN, -2.62)
    two("CHOP_SET", "내려앉음: 무게가 앞무릎으로 쏟아지며 날이 다시 땅에 눕는다", var(CH, Root=(0, -0.82, -0.72, 0, -6, 0), Torso=(-41, -2, 0), Head=(26, 8, 0), RLeg=(54, 0, 12), LLeg=(-52, 0, -12)),
        (0.1, -0.9, -1.2), 4, -8, DOWN, REST)
    two("CHOP_PULL", "뽑기: 골반을 뒤로 빼며 날을 땅에서 끌어당긴다", var(CH, Root=(0, -0.5, -0.2, 0, -14, 0), Torso=(-20, 4, 0), Head=(12, 12, 0), RLeg=(40, 0, 10), LLeg=(-38, 0, -10)),
        (0.3, -0.7, -1.1), 8, -15, DOWN, REST)

    # ── 쌍베기: 오른 어깨 위 → 왼 아래(A), 흘러간 날이 왼쪽 뒤를 돌아 왼 어깨 위 → 오른 아래(B). 골반이 늘 날보다 먼저 돈다
    AL = pose((0, -0.35, 0.15, 0, -44, 0), (-10, -18, 0), (6, 50, 0), (34, 0, 12), (-28, 0, -12))
    two("A_LOAD", "쌍베기 감기: 골반이 오른쪽으로 먼저 돌고 왼손이 자루를 마저 쥔다 — 날은 아직 앞 오른쪽에 처져 있음", AL, (0.5, -0.6, -1.0), 55, -12, (0.6, -1, 0), -2.7)
    A0 = pose((0, -0.3, 0.2, 0, -40, 0), (2, -24, 0), (8, 46, 0), (30, 0, 14), (-26, 0, -14))
    two("CUT_A0", "쌍베기 1 예비: 오른 어깨 너머로 걸머짐(앞날은 위 앞)", A0, (0.6, 1.3, -0.6), 150, 38, (0.3, 1, -0.3), refR=(150, 30, 0), refL=(130, -20, 0))
    mid("A_LIFT", "쌍베기 감기: 어깨로 걸머져 올리는 중", "A_LOAD", "CUT_A0", 0.5)
    AM = pose((0, -0.5, -0.25, 0, -8, 0), (-10, -16, 0), (14, 20, 0), (38, 0, 14), (-32, 0, -14))
    two("A_MID", "쌍베기 1: 골반은 벌써 앞을 보고 날은 오른 어깨 위로 뒤처져 온다", AM, (0.4, 1.0, -1.0), 35, 52, (-0.6, 0, -1), refR=(130, 20, 0), refL=(120, -20, 0))
    A1 = pose((0, -0.72, -0.5, 0, 4, 0), (-30, 16, 0), (24, -16, 0), (48, 0, 14), (-46, 0, -14))
    two("CUT_A1", "쌍베기 1 끝: 왼쪽 앞 아래로 베어 내림", A1, (-0.1, -0.5, -1.3), -14, -14, (-0.6, -1, 0), -2.9)
    AF = pose((0, -0.6, -0.5, 0, 22, 0), (-22, 30, 0), (18, -44, 0), (42, 0, 14), (-40, 0, -14))
    two("A_FOLLOW", "쌍베기 1 흘림: 날 무게에 몸이 왼쪽으로 끌려 돈다", AF, (-0.5, -0.4, -1.1), -85, -8, (-0.3, -0.5, 1), -2.3)
    B0 = pose((0, -0.35, -0.3, 0, 26, 0), (0, 26, 0), (8, -44, 0), (30, 0, 14), (-28, 0, -14))
    two("CUT_B0", "쌍베기 2 예비: 흘러간 날이 왼쪽 뒤를 돌아 왼 어깨 위로 넘어온다", B0, (-0.4, 1.2, -0.7), -145, 40, (-0.3, 1, 0), refR=(130, -10, 0), refL=(140, -30, 0))
    BM = pose((0, -0.5, -0.65, 0, -6, 0), (-12, 16, 0), (14, -8, 0), (40, 0, 14), (-36, 0, -14))
    two("B_MID", "쌍베기 2: 골반이 먼저 오른쪽으로 풀리고 날은 왼 어깨 위로 뒤처져 온다", BM, (-0.3, 1.0, -1.0), -35, 52, (0.6, 0, -1), refR=(120, 10, 0), refL=(130, -20, 0))
    B1 = pose((0, -0.75, -0.9, 0, -24, 0), (-34, -18, 0), (26, 30, 0), (52, 0, 14), (-48, 0, -14))
    two("CUT_B1", "쌍베기 2 끝: 오른쪽 앞 아래로 베어 내려 날 끝이 땅을 친다", B1, (0.3, -0.7, -1.2), 22, -12, (0.8, -1, 0), REST)
    BF = pose((0, -0.8, -0.98, 0, -32, 0), (-38, -22, 0), (24, 40, 0), (54, 0, 14), (-52, 0, -14))
    two("B_FOLLOW", "쌍베기 2 흘림: 날이 오른쪽 땅을 긁으며 몸이 따라 돌아 앞무릎으로 무너진다", BF, (0.5, -0.7, -1.1), 26, -12, (0.7, -1, 0), REST)
    BS = pose((0, -0.6, -0.8, 0, -28, 0), (-26, -12, 0), (18, 32, 0), (44, 0, 12), (-42, 0, -12))
    two("B_SET", "쌍베기 2 내려앉음: 몸을 세우며 숨을 고른다, 날은 땅에 얹힌 채", BS, (0.5, -0.7, -1.1), 22, -14, (0.7, -1, 0), REST)

    # ── 회오리(해머던지기): 왼쪽으로 감았다가 골반이 오른쪽으로 먼저 돌고, 날은 팔과 일직선으로 뻗어 뒤처져 끌려온다. 몸은 날 반대로 젖힌다
    WW = pose((0, -0.55, 0.05, 0, 26, 0), (-16, 26, 0), (14, -40, 0), (40, 0, 14), (-36, 0, -14))
    two("WHIRL_WIND", "회오리 감기: 왼쪽으로 감아 날을 왼쪽 뒤 땅 가까이", WW, (-0.5, -0.4, -1.1), -52, -10, (0.5, -1, -0.4), -2.7)
    WL = pose((0, -0.6, 0, 0, -40, 0), (2, 34, 6), (8, -20, 0), (38, 0, 16), (-34, 0, -16))
    two("WHIRL_LEAD", "회오리: 골반이 먼저 오른쪽으로 터지고 날은 왼쪽에 뒤처져 있다", WL, (-0.3, -0.1, -1.4), -62, -6, (0.8, -0.3, -0.6))
    WH = pose((0, -0.5, 0.15, 0, -330, 0), (10, 16, 4), (4, -10, 0), (36, 0, 18), (-30, 0, -18))
    two("WHIRL", "회오리: 두 팔과 대검이 한 줄로 앞으로 뻗고 몸은 뒤로 젖혀 버틴다(앞날이 도는 쪽 = 오른쪽)", WH, (0, 0.1, -1.6), -24, 2, (1, -0.2, 0))
    WT = pose((0, -0.35, 0.2, 0, -728, 0), (6, -16, 0), (6, 24, 0), (30, 0, 14), (-26, 0, -14))
    two("WHIRL_THROW", "회오리 끝: 몸이 멈추고 날이 오른쪽으로 앞질러 나가며 들린다", WT, (0.6, 0.3, -1.1), 72, 22, (0.6, 0.3, 1))

    # ── 막기: 대검을 벽처럼 — 손잡이를 오른쪽 어깨 앞에 들고 넓은 날을 몸 앞에 비스듬히 세워 끝을 땅에 댄다
    BL = pose((0, -0.42, 0.18, 0, -26, 0), (-6, -6, 0), (6, 32, 0), (36, 0, 14), (-32, 0, -14))
    kb = dict(refR=(110, 25, 0), refL=(110, -30, 0))
    WALL = (0.77, -0.62, 0.19)  # 넓은 면이 적과 게임 카메라(오른쪽 옆) 사이를 보게
    two("BLOCK", "막기: 손잡이를 오른쪽 얼굴 앞으로 들어 넓은 날을 벽처럼 몸 앞에 세우고, 끝은 땅에 받쳐 그 뒤에 웅크린다", BL, (0.6, 1.15, -1), -50, -50, WALL, REST, **kb)
    two("BLOCK_PUSH", "막기 밀림: 골반이 뒤로 미끄러지고 몸이 가라앉는다", var(BL, Root=(0, -0.58, 0.42, 0, -20, 0), Torso=(1, -2, 2), Head=(8, 24, 0)), (0.6, 1.15, -1), -54, -50, WALL, REST, **kb)
    two("BLOCK_SET", "막기 되밀기: 앞발로 무게를 되돌려 어깨로 날을 민다", var(BL, Root=(0, -0.48, 0.08, 0, -30, 0), Torso=(-13, -8, 0), Head=(10, 36, 0)), (0.6, 1.05, -1.1), -48, -50, WALL, REST, **kb)
    slide("BLOCK_IN", "막기 들기·내리기: 날 끝은 땅에 둔 채 손잡이만 끌어 올리는 중", "CALM", "BLOCK", 0.4, -2.7)

    # ── 포효(피격)
    FL = pose((0, -0.2, 0.45, 0, -22, 0), (10, 4, 4), (20, 22, 8), (-10, 0, 8), (12, 0, -8), rarm=(22, 0, 14), larm=(-6, 0, -24))
    one("FLINCH", "맞고 움찔: 몸만 뒤로 밀리고 날은 무거워 땅에 남는다", FL, 8, -18, SIDE, REST)
    CO = pose((0, -0.5, 0.3, 0, -30, 0), (-22, -10, 0), (2, 30, 0), (34, 0, 10), (-30, 0, -10), rarm=(30, 0, 16), larm=(20, 0, -20))
    one("COIL", "웅크려 힘을 모음: 골반을 낮추고 날은 아직 땅에", CO, 22, -16, SIDE, REST)
    RO = pose((0, -0.22, 0.1, 0, -18, 0), (18, 0, 0), (34, 12, 0), (20, 0, 14), (-18, 0, -14), rarm=(140, 10, 24), larm=(34, 0, -22))
    one("ROAR", "포효: 한 손으로 대검을 치켜들고 가슴을 펴 고개를 젖힌다, 왼 주먹은 아래로", RO, 60, 72, (0, 0.2, -1))
    R2 = var(RO, Root=(0, -0.28, 0.16, 0, -20, 0), Torso=(23, 0, 0), Head=(40, 12, 0), LArm=(40, 0, -30))
    one("ROAR_PEAK", "포효 끝: 더 젖히고 날 무게가 뒤로 실린다", R2, 80, 66, (0, 0.2, -1))
    LD = pose((0, -0.34, 0.05, 0, -24, 0), (-16, -4, 0), (2, 22, 0), (26, 0, 9), (-22, 0, -9), rarm=(24, 0, 12), larm=(10, 0, -14))
    one("THUD", "날 끝이 땅에 쿵 — 무릎이 무게를 받는다", LD, 10, -18, SIDE, REST)

    # ── 호흡: 날 끝을 앞 땅에 짚고 두 손을 손잡이에 포개 기댄다. 숨 쉬는 동안 날 끝은 땅에 박힌 채
    BR = pose((0, -0.08, 0, 0, -18, 0), (-6, 0, 0), (-4, 16, 0), (6, 0, 8), (-4, 0, -8))
    G = (0.15, 0.5, -1.4)
    kw = dict(refR=(95, 20, 0), refL=(95, -20, 0))
    two("BREATH", "호흡: 날 끝을 앞 땅에 짚고 손잡이에 두 손을 포개 기댄다", BR, G, 4, -45, FRONT, REST, **kw)
    two("BREATH_IN", "들숨: 가슴을 펴고 고개를 든다", var(BR, Root=(0, -0.04, 0.03, 0, -20, 0), Torso=(5, 1, 0), Head=(10, 17, 0), RLeg=(2, 0, 8), LLeg=(-1, 0, -8)), G, 4, -45, FRONT, REST, **kw)
    two("BREATH_OUT", "날숨: 어깨가 처지고 무게를 대검에 싣는다", var(BR, Root=(0, -0.16, -0.06, 0, -16, 0), Torso=(-13, -1, 0), Head=(-12, 15, 0), RLeg=(14, 0, 8), LLeg=(-12, 0, -8)), G, 4, -45, FRONT, REST, **kw)

    slide("PLANT1", "짚으러 들기: 날 끝은 땅에 둔 채 손잡이를 끌어 올리며 앞날을 앞으로 돌린다", "CALM", "BREATH", 0.35, -2.82)
    slide("PLANT2", "짚으러 들기 2: 왼손이 자루 끝을 찾아 쥔다", "CALM", "BREATH", 0.7, -2.8)

    # ── 들림: 축 늘어져 매달리고 대검은 한 손에 늘어져 끝이 앞 아래로(들어 올린 높이 2.2 라 땅은 y -5.2)
    HA = pose((0, 0, 0, 2, -18, 0), (-4, 0, 0), (-12, 20, 0), (6, 0, 4), (-2, 0, -4), rarm=(-4, 0, 8), larm=(0, 0, -6), air=True)
    one("CALM_HANG", "들림: 축 늘어져 매달리고 대검은 한 손에 끝이 앞 아래로 늘어진다", HA, 14, -50, (0.5, -1, -0.5), -4.95)
    one("HANG_SWAY", "들림 흔들림", dict(HA, Root=(0, 0.04, 0, -2, -20, 0), Head=(-8, 24, 3), RLeg=(-2, 0, 4), LLeg=(4, 0, -4), RArm=(-1, 0, 10), LArm=(4, 0, -8)), 6, -50, (0.5, -1, -0.5), -4.85)
    # 내려놓임: 날 끝이 먼저 땅에 닿고 무릎이 받는다
    LN = pose((0, -0.1, 0, 0, -18, 0), (-6, 2, 0), (-8, 18, 0), (12, 0, 8), (-10, 0, -8), rarm=(8, 0, 10), larm=(10, 0, -16))
    one("DROP_TIP", "내려놓임 1: 떨어지며 날 끝이 먼저 땅에 닿는다", LN, 12, -20, SIDE, REST)
    LF = pose((0, -0.5, 0, 0, -20, 0), (-18, 2, 0), (-8, 16, -3), (34, 0, 8), (-30, 0, -8), rarm=(22, 0, 12), larm=(14, 0, -22))
    one("DROP_LAND", "내려놓임 2: 무릎이 무게를 받고 날이 땅에 쿵 눕는다", LF, 8, -16, SIDE, REST)
    LU = var(LF, Root=(0, -0.14, 0, 0, -17, 0), Torso=(-9, 2, 0), Head=(-8, 16, 8), RArm=(14, 0, 9), LArm=(4, 0, -9))
    one("DROP_UP", "내려놓임 3: 숨을 내쉬며 일어선다", LU, 6, -18, SIDE, REST)

    # ── 숨·버릇: 몸이 움직여도 날 끝은 땅에 얹힌 자리 그대로(W 만 다시 구함). Torso·Root 값은 berserker_motions.py 의 Breath·Fidgets 와 같다
    for name, body in {
        "IDLE_IN": dict(Root=(0, -0.04, 0, 0, -18, 0), Torso=(-3.5, 2, 0)), "IDLE_MID": dict(Root=(0, -0.05, 0, 0, -18, 0), Torso=(-4.75, 2, 0)),
        "FID_L": dict(Torso=(-5, 2, 3)), "FID_R": dict(Torso=(-5, 2, -3)),
    }.items():
        one(name, "대기·버릇 속 날(W 만 씀)", dict(CALM, **body), 6, -18, SIDE, REST)

    # ── 회피: 몸이 먼저 낮게 파고들고 날은 옆에 처졌다가 뒤로 끌려온다. 왼 어깨로 들이받는다
    DK = pose((0, -0.85, -0.1, 0, -30, 0), (-46, -6, 0), (34, 28, 0), (54, 0, 12), (-52, 0, -12), rarm=(30, 0, 24), larm=(40, -10, -16))
    one("DUCK", "회피 1: 공격 밑으로 푹 숙임 — 날은 뒤처져 오른쪽 땅에", DK, 70, -14, SIDE, REST)
    CK = pose((0, -0.66, -1.0, 0, -36, 0), (-30, -24, 0), (16, 54, 0), (48, 0, 12), (-46, 0, -12), rarm=(12, 0, 24), larm=(62, 30, 10))
    one("CHECK", "회피 2: 왼 어깨로 들이받고 대검은 뒤 땅에 끌린다", CK, 150, -15, SIDE, REST)
    one("CHECK_SET", "회피 3: 들이받은 무게가 앞발에 실려 멎는다", var(CK, Root=(0, -0.74, -0.92, 0, -32, 0), Torso=(-34, -18, 0), Head=(22, 46, 0), LArm=(54, 24, 4)), 140, -15, SIDE, REST)
    write()
