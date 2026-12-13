"""양손 무기 자세 도우미: 몸통 공간으로 무기 자리·방향을 주면 두 팔·W 를 구한다.
자세에 숨은 윗팔(RUp/LUp — MotionMath 머리 주석)이 있으면 그 팔은 2마디(posecalc.ik2)로 쥔다: 팔꿈치 방향 = pole(몸통 공간)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from posecalc import *


def f(v):
    return "{ " + ", ".join(f"{(round(x, 2) if abs(x) < 3 else round(x, 1)):g}" for x in v) + " }"


def wrap(a, ref):
    return a + 360 * round((ref - a) / 360)


def near(w, ref):
    """같은 회전의 두 오일러 표기(CFrame.Angles) 중 ref 에 가까운 것 — 키 사이 보간이 짧은 길로 돌게"""
    a, b, c = w[3], w[4], w[5]
    cands = [(a, b, c), (a + 180, 180 - b, c + 180)]
    best = None
    for x, y, z in cands:
        x, y, z = wrap(x, ref[3]), wrap(y, ref[4]), wrap(z, ref[5])
        d = abs(x - ref[3]) + abs(y - ref[4]) + abs(z - ref[5])
        if best is None or d < best[0]:
            best = (d, (x, y, z))
    return tuple(w[:3]) + tuple(round(v, 1) for v in best[1])


def T_of(P):
    return solve(P)["Torso"]


POLE = {"R": (1, -1, 0.3), "L": (-1, -1, 0.3)}  # 숨은 윗팔 팔꿈치 기본 방향(몸통 공간): 바깥·아래·조금 뒤


def arm_to(P, side, target, hint, pole=None):
    """한 팔의 손을 target(캐릭터 공간)에: 숨은 윗팔이 있으면 ik2(팔꿈치 = pole, 몸통 공간), 없으면 곧은 팔 reach(hint 가까이)"""
    arm = "RArm" if side == "R" else "LArm"
    up = HIDDEN[arm]
    if up in P:
        P[up], P[arm], e = ik2(P, side, target, mv(T_of(P).R, pole or POLE[side]))
        return e
    P[arm], e = reach(P, side, target, hint=hint)
    return e


def one_hand(P, grip_t, dir_t, zhint_t=None, hint=(60, 0, 0), pole=None):
    """오른손 하나: 쥔 점(몸통 공간)·날 방향. 쥔 점에 팔이 닿게 한 뒤 무기를 그 자리·방향에 둔다."""
    T = T_of(P)
    g = T.pt(grip_t)
    e = arm_to(P, "R", g, hint, pole)
    d = mv(T.R, dir_t)
    if zhint_t is None:
        P["W"] = aim_axis(P, "W", d)
    else:
        P["W"] = aim(P, "W", frame(d, mv(T.R, zhint_t)), hand(P, "R"))
    return e


def two_hand(P, grip_t, dir_t, zhint_t, left_y=-0.6, hintR=(70, 20, 0), hintL=(70, -20, 0), search=0.5, right_y=0.0,
             poleR=None, poleL=None):
    """두 손: 오른손 = 무기 y=right_y, 왼손 = y=left_y. 쥔 점을 search 반경 안에서 옮겨 두 팔 어긋남이 가장 작게."""
    T = T_of(P)
    d = norm(mv(T.R, dir_t))
    zh = mv(T.R, zhint_t)
    best = None
    n = 5
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            for k in range(-n, n + 1):
                off = (i * search / n, j * search / n, k * search / n)
                g = T.pt(add(grip_t, off))
                gr = add(g, scale(d, right_y))
                gl = add(g, scale(d, left_y))
                e = max(miss(P, "R", gr), miss(P, "L", gl)) + 0.05 * math.sqrt(sum(o * o for o in off))
                if best is None or e < best[0]:
                    best = (e, g, off)
    _, g, off = best
    eR = arm_to(P, "R", add(g, scale(d, right_y)), hintR, poleR)
    eL = arm_to(P, "L", add(g, scale(d, left_y)), hintL, poleL)
    # 무기 원점 = 쥔 점 g (오른손 자리 기준 y=right_y 만큼 아래)
    P["W"] = aim(P, "W", frame(d, zh), sub(g, (0, 0, 0)))
    return round(eR, 2), round(eL, 2), tuple(round(o, 2) for o in off)


def show(name, P, extra=""):
    keys = [k for k in ("Root", "Torso", "Head", "RUp", "RArm", "LUp", "LArm", "RThigh", "RLeg", "LThigh", "LLeg", "W") if k in P]
    print(f"local {name} = {{ " + ", ".join(f"{k} = {f(P[k])}" for k in keys) + " }" + (" -- " + extra if extra else ""))


def two_fit(P, grip_t, dirxz, pitches, zhint_t, measure=None, want=None, left_y=-0.6, **kw):
    """두 손 자세에서 날 기울기만 바꿔 가며 찾는다. 날 방향 = 몸통 공간 수평 성분 dirxz(dx, dz) + 기울기(도).
    measure(P) 값이 want 에 가장 가깝고 두 팔 어긋남이 작은 기울기를 고른다(칼끝·도끼 머리를 땅 바로 위에 둘 때).
    돌려주는 값: (기울기, 오른팔 어긋남, 왼팔 어긋남, measure 값)"""
    best = None
    for pitch in pitches:
        p = math.radians(pitch)
        d = (dirxz[0] * math.cos(p), math.sin(p), dirxz[1] * math.cos(p))
        Q = dict(P)
        eR, eL, _ = two_hand(Q, grip_t, d, zhint_t, left_y=left_y, **kw)
        m = measure(Q) if measure else 0.0
        score = max(eR, eL) * 4 + (abs(m - want) if want is not None else 0)
        if best is None or score < best[0]:
            best = (score, Q, pitch, eR, eL, m)
    _, Q, pitch, eR, eL, m = best
    P.update(Q)
    return pitch, eR, eL, m
