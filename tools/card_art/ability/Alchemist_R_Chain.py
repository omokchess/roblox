# -*- coding: utf-8 -*-
"""연쇄 반응 — 유리관으로 이어진 병 셋. 첫 병에서 인 거품이 다음 병으로 옮아 간다"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid, plug
from lib import ball, lathe, mat, spline, tube
from props import A, look, marks, red


def build():
    look(el=11, side=0.70, fill=0.84)
    dk = mat("Liq", 0.18, 0.3, axis=(0, 0, 1), sep=0.9, crease=False)
    lt = mat("Top", 0.8, 0.3, axis=(0.1, 1, 0.1), sep=1.0)
    ck = mat("Cork", 0.45, 0.9, axis=(0, 0, 1), sep=0.8)
    tb = mat("Pipe", 0.97, 0.2, hd=True, sep=1.3, crease=False)
    bb = mat("Bub", 1.0, 0.5, hatch=False, line=0.7)
    P = [(0.02, 0.0), (0.58, 0.0), (0.66, 0.08), (0.67, 1.35), (0.60, 1.58), (0.36, 1.74), (0.27, 1.84), (0.27, 2.10)]
    X = (-1.62, 0.0, 1.62)
    LV = (0.62, 0.82, 1.02)
    for i, x in enumerate(X):
        at = A(x, 0, 0)
        glass("G%d" % i, P, clear("C%d" % i), at=at)
        liquid("L%d" % i, P, LV[i], dk, at=at, top=lt)
        lip("Lp%d" % i, 0.28, 2.10, mat("Rim%d" % i, 0.95, 0.2, hd=True), at=at, th=0.05)
        plug("Ck%d" % i, 0.25, 1.92, 0.42, red("Rc%d" % i) if i == 1 else ck, at=at)
    for i in (0, 1):                               # 앞 병의 공기를 다음 병 바닥으로
        a, b = X[i] + 0.10, X[i + 1] - 0.10
        q = spline([(a, 0, 1.55), (a, 0, 2.35), (a, 0, 2.75), (a + 0.22, 0, 2.98), ((a + b) / 2, 0, 3.02), (b - 0.22, 0, 2.98), (b, 0, 2.75), (b, 0, 2.3), (b, 0, 1.4), (b, 0, 0.35)], 140)
        tube("Pp%d" % i, q, 0.062, tb, n=14)
    q = spline([(X[2] + 0.10, 0, 1.55), (X[2] + 0.10, 0, 2.7), (X[2] + 0.22, 0, 2.95), (X[2] + 0.48, 0, 3.08)], 50)
    tube("Out", q, 0.062, tb, n=14)
    for i, L in enumerate((((-0.30, 0.20, 0.09), (0.05, 0.40, 0.07), (0.30, 0.25, 0.06), (0.22, 0.50, 0.05)),
                           ((-0.35, 0.30, 0.10), (0.05, 0.22, 0.09), (0.32, 0.45, 0.10), (-0.32, 0.66, 0.07), (0.15, 0.68, 0.08), (0.38, 0.18, 0.06)),
                           ((-0.38, 0.30, 0.13), (0.08, 0.25, 0.12), (0.36, 0.50, 0.14), (-0.36, 0.72, 0.11), (0.10, 0.62, 0.10), (0.30, 0.85, 0.10), (-0.05, 0.90, 0.09), (0.42, 0.20, 0.08), (0.0, 1.16, 0.12), (-0.30, 1.14, 0.10), (0.30, 1.18, 0.13)))):
        for j, (x, z, r) in enumerate(L):
            ball("Bb%d_%d" % (i, j), A(X[i] + x, -0.62 * np.sqrt(max(0, 1 - (x / 0.62) ** 2)), z), r, bb, 14)

    def over(O):
        for x in X:
            glint(O, P, [(-0.80, 1.0, 1.42, 10), (-0.62, 1.1, 1.36, 6), (0.84, 1.05, 1.36, 7)], at=A(x, 0, 0))
    return marks(lambda B: None, over)
