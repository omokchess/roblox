# -*- coding: utf-8 -*-
"""준비성 — 씻은 빈 병을 거꾸로 꽂아 말리는 가지 달린 병 걸이. 빈 병이 늘 준비되어 있다"""
import numpy as np
from glassware import clear, glass, glint, lip
from lib import lathe, mat, spline, tube
from props import A, iron, look, marks, red, toward, unit


def build():
    look(el=10, side=0.66, fill=0.95)
    fe = iron("Frame", 0.22)
    P = [(0.02, 0.0), (0.17, 0.0), (0.205, 0.04), (0.21, 0.50), (0.17, 0.64), (0.085, 0.76), (0.075, 0.98)]
    tube("Post", np.linspace(A(0, 0, 0.1), A(0, 0, 3.6), 30), 0.055, fe, n=14)
    B = []
    k = 0
    for r, z, n, ph in ((1.16, 0.62, 9, 10), (0.86, 1.60, 7, 40), (0.56, 2.55, 5, 18)):
        a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        tube("Rn%g" % z, np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1), 0.045, red("Rn") if z == 1.60 else fe, closed=True, n=12)
        for i in range(3):
            g = np.radians(30 + 120 * i)
            tube("Sp%g%d" % (z, i), np.linspace(A(0, 0, z), A(r * np.cos(g), r * np.sin(g), z), 8), 0.035, fe, n=10)
        for i in range(n):
            g = np.radians(ph + 360 * i / n)
            d = A(np.cos(g), np.sin(g), 0)
            u = unit(d * 0.75 + A(0, 0, 0.72))
            p = d * r + A(0, 0, z)
            tube("Pg%g%d" % (z, i), np.linspace(p, p + u * 0.62, 10), 0.030, fe, n=8)
            if (z, i) not in ((1.60, 3),):         # 한 자리는 비었다
                R = toward(-u, A(0.3, 1, 0))
                B.append((p + u * 1.02, R))
    from lib import mat as M
    rim = mat("Rim", 0.95, 0.3, hd=True, line=0.7)
    for i, (at, R) in enumerate(B):
        glass("B%d" % i, P, clear("C%d" % i, line=0.85), R=R, at=at, n=90)
        lip("L%d" % i, 0.085, 0.95, rim, R=R, at=at, th=0.030)
    for i in range(3):                             # 세 발
        g = np.radians(-90 + 35 + 120 * i)
        d = A(np.cos(g), np.sin(g), 0)
        tube("Lg%d" % i, spline([d * 1.16 + A(0, 0, 0.62), d * 1.24 + A(0, 0, 0.3), d * 1.40 + A(0, 0, 0.04)], 16), 0.05, fe, n=12)
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    tube("Hd", np.stack([0.17 * np.cos(a), 0 * a, 3.78 + 0.17 * np.sin(a)], -1), 0.045, fe, closed=True, n=12)

    def over(O):
        for at, R in B:
            if at[1] < 0.15:
                glint(O, P, [(-0.6, 0.12, 0.52, 7)], R=R, at=at)
    return marks(lambda B_: None, over)
