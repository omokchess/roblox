"""음악가 모션 리워크 자세(2026-12-11, 회사/모션_이펙트_리워크_사양.md M3·M5 — 보고서 회사/모션_리워크/Musician.md).
옛 RAISE(브릴란테 0.25 · 알 포르테 모으기)는 오른팔을 머리 위로 곧게(몸통 기준 올림 71°), 옛 VHIGH 는 왼팔 59° 로 세웠다 —
R6 팔 = 팔뚝으로 보면 '윗팔이 있어야 나오는 각'(Q3). → 팔뚝을 45° 안팎까지만 들고, 높이는 활·바이올린을 세워서 낸다.
  RAISE    브릴란테 — 활을 하늘로: 오른 팔뚝을 오른쪽 앞 위로 41°, 활은 곧게 위(활끝이 머리 위 2 스터드 넘게)
  G_BOW    알 포르테 모으기 — 몸을 뒤로 활처럼 젖힌 채 오른 팔뚝 40° 안팎, 활은 머리 위로 비스듬히 뒤
  G_VIO    알 포르테 모으기 — 왼 팔뚝 40° 안팎, 바이올린 스크롤이 위(두 악기가 머리 양옆에서 V 자)
바이올린 바닥이 목에 닿는 CHIN·활 긋기 BOW 표는 그대로(music_gen.py — 사용자 지정 자세).
쓰는 법: python music_rework.py → Luau 줄(+ 팔 올림각·활과 머리 사이 거리)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from twohand import *  # noqa: F401,F403

OLD_RAISE_W = (0, 0, 0, -70, 0, 11.6)
OLD_VHIGH_O = (0, 0, 0, -45.2, -26.4, 3.9)


def elev(P, side):
    """팔 올림각(몸통 기준, 수평 0 · 머리 위 90)"""
    w = solve(P)
    a = w["RArm" if side == "R" else "LArm"]
    d = norm(sub(a.pt((0, -1, 0)), a.pt((0, 1, 0))))
    return math.degrees(math.asin(mv(tr(w["Torso"].R), d)[1]))


def bow_head_gap(P):
    """활대(무기 y -0.3~2.65) 위 점과 머리 가운데 사이 가장 가까운 거리"""
    h = solve(P)["Head"].p
    return min(dist(wpoint(P, "W", (0, -0.3 + 2.95 * i / 40, 0)), h) for i in range(41))


def arm_to(P, side, direction, hint):
    """어깨 축에서 direction 쪽으로 팔을 쭉 뻗은 손 자리에 팔을 맞춘다(duelist_fbp.arm_to 에 hint 만 더함)"""
    return reach(P, side, add(pivot(P, side), scale(norm(direction), ARM)), hint=hint)


def body(root, torso, head, rleg, lleg):
    return {"Root": root, "Torso": torso, "Head": head, "RLeg": rleg, "LLeg": lleg}


def tor(P, v):
    return mv(solve(P)["Torso"].R, v)


if __name__ == "__main__":
    # 브릴란테 활 들기(몸은 모션 파일의 0.25 키 그대로)
    P = body((0, 0.1, 0, 0, -48, 0), (12, 6, 0), (10, 26, 10), (0, 0, 3), (-26, 0, -6))
    P["RArm"], e = arm_to(P, "R", tor(P, (0.55, 0.45, -0.45)), (135, 14, 16))
    P["W"] = near(aim_axis(P, "W", tor(P, (0.05, 1, 0.1))), OLD_RAISE_W)
    print(f"-- RAISE 오른팔 올림 {elev(P, 'R'):.0f}° (옛 71°) 어긋남 {e:.3f} 활-머리 {bow_head_gap(P):.2f}")
    print(f"local RAISE = {{ RArm = {f(P['RArm'])}, W = {f(P['W'])} }}")

    # 알 포르테 모으기(몸은 0.95~1.05 키: 발끝·뒤로 젖힘)
    G = body((0, 0.4, 0.3, 0, -42, 0), (24, 12, 4), (20, 30, 10), (-10, 0, 2), (-30, 0, -2))
    G["RArm"], e1 = arm_to(G, "R", tor(G, (0.5, 0.38, -0.35)), (135, 14, 16))
    G["W"] = near(aim_axis(G, "W", tor(G, (-0.15, 1, 0.3))), OLD_RAISE_W)
    G["LArm"], e2 = arm_to(G, "L", tor(G, (-0.45, 0.45, -0.45)), (125, 20, -10))
    G["O"] = near(aim(G, "O", frame(tor(G, (0.1, 1, 0.2)), tor(G, (0, 0.3, -1)))), OLD_VHIGH_O)
    print(f"-- G_BOW 오른팔 올림 {elev(G, 'R'):.0f}° (옛 71°) 어긋남 {e1:.3f} 활-머리 {bow_head_gap(G):.2f}")
    print(f"local G_BOW = {{ RArm = {f(G['RArm'])}, W = {f(G['W'])} }}")
    print(f"-- G_VIO 왼팔 올림 {elev(G, 'L'):.0f}° (옛 59°) 어긋남 {e2:.3f}")
    print(f"local G_VIO = {{ LArm = {f(G['LArm'])}, O = {f(G['O'])} }}")
