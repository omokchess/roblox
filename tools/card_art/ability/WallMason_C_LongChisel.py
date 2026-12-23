# -*- coding: utf-8 -*-
"""긴 정 — 나란히 선 돌 셋을 한 번에 가로지르며 누운 정(게임 비율 그대로)"""
from workshop import *


def build():
    look(el=23, az=-10, side=0.71, fill=0.88)
    m = stone(tone=0.90)
    d = unit(A(0.90, 0.10, 0.10))                  # 날 → 머리: 오른쪽
    k = 2.05
    hs = (0.62, 0.72, 0.82)
    for i, (x, h) in enumerate(zip((-1.12, 0.02, 1.18), hs)):
        def f(P, h=h):
            b = box(P, A(0.46, 0.62, h / 2), 0.02, at=(0, 0, h / 2))
            return b
        block("Bk%d" % i, (x, 0.05, h / 2), (0.88, 1.35, h), m, 12 + i, R=rot((0, 0, 1), (4, -3, 2)[i]), margin=0.08)
    R = aim(d, A(0, -1, 0.25))
    o = A(0.42, -0.02, 1.02)
    true_chisel(R, o, k)
    tip = o + d * (-1.02 * k)
    rubble("Rb", ((tip[0] - 0.05, -0.75, 0.06, 0.12), (tip[0] + 0.30, -0.95, 0.05, 0.09), (-0.55, -1.05, 0.06, 0.10), (0.62, -1.0, 0.05, 0.09), (tip[0] - 0.22, -0.2, 0.06, 0.11)), m, 70)

    def draw(B):
        for a in (140, 165, 190, 215):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [tip + u * 0.12, tip + u * (0.42 if a % 2 else 0.34)], (9, 1), 8)
    room(tip + A(-0.45, 0, 0), tip + A(0, 0, 0.45))
    return marks(draw)
