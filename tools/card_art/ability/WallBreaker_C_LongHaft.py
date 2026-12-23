# -*- coding: utf-8 -*-
"""긴 자루 — 끝까지 다 보이는 긴 곡괭이 지팡이(게임 무기 1:1)와 한 칸 앞에서 쪼개진 돌"""
from workshop import *


def build():
    look(el=7, side=0.66, fill=0.95)
    st, b = stone("St", 0.62), broke()
    d = unit(A(0.66, -0.06, 0.75))                 # 자루 끝(왼쪽 아래) → 머리(오른쪽 위)
    R = aim(d, A(0.75, 0.0, -0.66))                # 부리는 오른쪽 아래로
    ax = R[:, 2]
    M = dict(PickWood=mat("Haft", 0.62, 0.7, axis=ax, sep=0.85, crease=False), PickLeather=mat("Wrap", 0.34, 0.75, axis=ax, sep=0.75, red=True), PickRope=mat("Rope", 0.80, 0.8, axis=ax, sep=0.7),
             PickIron=mat("PickIron", 0.22, 0.4, 0.6, axis=unit(R @ A(0, 1, 0.1)), sep=0.8), PickSteel=mat("PickSteel", 0.85, 0.3, 0.6, axis=unit(R @ A(0, 1, 0.1)), sep=0.8), PickAmber=mat("Amber", 0.75, 0.3, 0.2, axis=ax, sep=0.75))
    at = A(-2.0, -0.2, 1.06)
    whole("PickStaff_Main", M, R, at=at)
    tip = at + R @ A(0, 2.27, 3.80)
    # 부리 끝이 닿은 돌: 벌어져 있다
    q = A(tip[0], 0.05, 0)
    h = max(tip[2] - 0.02, 0.5)
    for s in (-1, 1):
        brick("Rk%d" % s, q + A(s * 0.54, 0.0, h / 2 - 0.02), (0.80, 0.8, h), st, 21 + s, R=rot((0, 1, 0), s * 5) @ rot((0, 0, 1), 24), chip=0.16, r=0.03)
    rubble("Rb", [(q[0] + x, y, z, r) for x, y, z, r in ((-0.55, -0.65, 0.09, 0.15), (0.10, -0.75, 0.07, 0.12), (0.75, -0.62, 0.10, 0.16), (-0.95, -0.35, 0.07, 0.11), (1.05, -0.3, 0.07, 0.11))], (st, b), 40)

    def draw(B):
        for g, r0, r1, w in ((150, 0.30, 0.62, 9), (30, 0.42, 0.70, 9), (172, 0.32, 0.55, 7), (8, 0.45, 0.68, 7)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [tip + u * r0, tip + u * r1], (w, 1), 8)
    return marks(draw)
