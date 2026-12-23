# -*- coding: utf-8 -*-
"""세 번째 줄 — 조종 십자에 줄 셋. 새로 맨 셋째 줄만 붉다. 밑에는 나무 별 하나가 매달려 있다"""
from workshop import *


def build():
    look(el=6, az=-8, side=0.66, fill=0.95, ground=False)
    oak, dk = wood("Oak", 0.62, axis=(1, 0.2, 0.3)), wood("Dk", 0.36, axis=(0.2, 1, 0.3))
    br = brass("Br", 0.8)
    str_, rd = mat("Str", 0.10, 0.8, hd=True, sep=0.7, crease=False, line=0.8), red()
    T = rot((0, 1, 0), 7) @ rot((1, 0, 0), 38)
    o = A(0, 0, 3.1)
    P = lambda *p: o + T @ A(*p)
    board("Mn", (2.9, 0.26, 0.15), oak, R=T, at=o, seed=2, r=0.05)
    board("Cx", (0.26, 1.9, 0.15), dk, R=T, at=P(-0.42, 0, 0.13), seed=4, r=0.05, grain=0)
    for i, p in enumerate(((-1.36, 0, 0), (1.36, 0, 0), (-0.42, -0.86, 0.13))):
        ball("Pg%d" % i, P(*p) + A(0, 0, -0.11), 0.065, br, 12)
    ball("Nl", P(-0.42, 0, 0.24), 0.085, br, 14, sq=(1, 1, 0.6))
    hoop("Hk", P(0.02, 0, 0.32), rot((0, 0, 1), 30) @ STAND, 0.19, 0.042, br, 50)
    # 매달린 나무 별
    c = A(0.0, -0.15, 0.82)
    S = rot((0, 0, 1), -10) @ STAND @ rot((0, 0, 1), 9)
    flat_star("Star", c, 0.88, wood("St", 0.86, axis=(0.3, 1, 0.3)), S, half=0.11, inner=0.46)
    flat_star("Star2", c + S[:, 2] * 0.12, 0.46, mat("S2", 0.22, 0.6, axis=(0.3, 1, 0.3), sep=0.85), S, half=0.02, inner=0.46)
    tip = lambda k: c + S @ (0.80 * A(np.cos(np.radians(90 + 72 * k)), np.sin(np.radians(90 + 72 * k)), 0))
    for i, (a, k, m) in enumerate((((-1.36, 0, -0.12), 1, str_), ((1.36, 0, -0.12), -1, str_), ((-0.42, -0.86, 0.02), 0, rd))):
        e = tip(k)
        tube("Ln%d" % i, spline([P(*a), P(*a) * 0.5 + e * 0.5 + A(0.02, 0, -0.02), e], 40), 0.026 if i < 2 else 0.040, m, n=8)
        hoop("Ey%d" % i, e + A(0, -0.02, 0.0), S, 0.075, 0.026, br, 30)

    def draw(B):
        for s in (-1, 1):
            for r, w in ((1.18, 9), (1.42, 7)):
                a = np.radians(np.linspace(-28, 14, 20)) + (np.pi if s < 0 else 0)
                stroke(B, px(c + np.stack([r * np.cos(a) , 0 * a, r * np.sin(a) * (1 if s > 0 else -1)], -1)), (1, w, 1))
    return marks(draw)
