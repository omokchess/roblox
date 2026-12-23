# -*- coding: utf-8 -*-
"""출혈 못 — 둥글게 박은 못에 붉은 실을 걸어 짠 별 그림판"""
from workshop import *


def build():
    look(el=6, az=-16, side=0.62, fill=0.96, ground=False)
    oak, fr, nl = wood("Oak", 0.92, axis=(0.1, 0.2, 1), sep=1.15), wood("Fr", 0.34, axis=(0.3, 0.2, 1)), iron("Nl", 0.18)
    rd = red("Th", tone=0.5)
    W = 1.62
    board("Bd", (2 * W, 2 * W, 0.12), oak, STAND, (0, 0.06, 0), seed=6, grain=0.02)
    for s in (-1, 1):
        beam("Fv%d" % s, A(s * W, 0, -W - 0.09), A(s * W, 0, W + 0.09), (0.20, 0.26), fr, seed=s + 2)
        beam("Fh%d" % s, A(-W - 0.09, -0.01, s * W), A(W + 0.09, -0.01, s * W), (0.20, 0.27), fr, seed=s + 7)
    n = 16
    g = np.radians(90 + 360 * np.arange(n) / n)
    P = np.stack([1.26 * np.cos(g), 0 * g, 1.26 * np.sin(g)], -1)
    for i in range(n):                             # 못
        small_nail("N%d" % i, P[i] + A(0, 0.05, 0), A(P[i][0] * 0.06, -1, P[i][2] * 0.06), 0.36, nl, r=0.036, head_=2.2)
    # 실: 여섯 칸 건너 잇기를 되풀이하면 별이 짜인다
    for i in range(n):
        a, b = P[i], P[(i + 6) % n]
        y = -0.13 - 0.010 * (i % 4)
        tube("T%d" % i, np.array([a + A(0, y, 0), (a + b) / 2 + A(0, y, 0), b + A(0, y, 0)]), 0.019, rd, n=6)
    # 끝을 묶고 늘어뜨린 실
    e = P[10]
    tube("Tl", spline([e + A(0, -0.16, 0), e + A(0.10, -0.24, -0.20), e + A(-0.02, -0.26, -0.42), e + A(0.10, -0.24, -0.62)], 40), 0.022, red("Tl"), n=6)
    hoop("Hk", (0, 0.05, W + 0.28), STAND, 0.12, 0.035, nl, 30)
