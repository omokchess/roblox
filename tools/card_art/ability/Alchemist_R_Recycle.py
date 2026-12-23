# -*- coding: utf-8 -*-
"""방탄유리병 — 철망을 씌운 탄산수 병. 떨어뜨려도 깨지지 않는다"""
import numpy as np
from glassware import clear, glass, glint, liquid
from lib import ball, lathe, mat, spline, tube
from props import A, brass, iron, look, marks, red, room


def build():
    look(el=9, side=0.50, fill=0.95)
    br = brass("Brass", 0.72, sep=0.85)
    wr = mat("Wire", 0.12, 0.5, 0.4, hatch=False, crease=False, line=0.55)
    P = [(0.02, 0.10), (0.70, 0.10), (0.86, 0.22), (0.90, 0.60), (0.90, 1.75), (0.80, 2.15), (0.52, 2.55), (0.34, 2.80), (0.32, 3.05)]
    from glassware import dense
    q = dense(P)
    glass("G", P, clear())
    liquid("L", P, 1.72, mat("Liq", 0.62, 0.3, axis=(0, 0, 1), sep=1.05, crease=False), top=mat("LT", 0.95, 0.3, axis=(0.1, 1, 0.1), sep=1.1), inset=0.10)
    tube("Dip", np.linspace(A(0, -0.02, 0.3), A(0, -0.02, 3.0), 20), 0.045, mat("Dip", 0.95, 0.3, axis=(0, 0, 1), sep=1.2), n=12)
    # 철망: 양쪽으로 감기는 나선(뒤쪽은 뺀다)
    zz = np.linspace(0.30, 2.62, 160)
    rr = np.interp(zz, q[60:, 1], q[60:, 0]) + 0.03
    t = np.cumsum(np.gradient(zz) / rr) * 1.0
    n = 11
    for s in (-1, 1):
        for i in range(n):
            a = 2 * np.pi * i / n + s * t * 1.15
            p = np.stack([rr * np.cos(a), rr * np.sin(a), zz], -1)
            on = p[:, 1] < 0.05
            k = np.nonzero(np.diff(np.r_[0, on.astype(int), 0]))[0]
            for j in range(0, len(k), 2):
                if k[j + 1] - k[j] > 4:
                    tube("W%d_%d_%d" % (s, i, j), p[k[j]:k[j + 1]], 0.021, wr, n=6)
    lathe("Foot", [(0.60, 0), (0.94, 0), (0.98, 0.06), (0.96, 0.26), (0.90, 0.30), (0.60, 0.12)], br, n=120)
    lathe("Shl", [(0.56, 2.54), (0.60, 2.56), (0.42, 2.84), (0.38, 2.84)], br, n=90)
    lathe("Col", [(0.38, 2.86), (0.43, 2.88), (0.43, 3.02), (0.38, 3.04)], red("Col"), n=80)
    lathe("Head", [(0.34, 3.02), (0.40, 3.06), (0.40, 3.16), (0.26, 3.24), (0.24, 3.52), (0.28, 3.56), (0.26, 3.72), (0.001, 3.78)], br, n=70)
    tube("Sp", spline([(0.18, 0, 3.40), (0.62, 0, 3.46), (0.98, 0, 3.36), (1.14, 0, 3.06), (1.16, 0, 2.86)], 50), np.linspace(0.12, 0.075, 50), br, n=18)
    tube("Lv", spline([(0.10, 0, 3.72), (-0.20, 0, 3.92), (-0.68, 0, 3.90), (-1.05, 0, 3.62)], 40), np.interp(np.linspace(0, 1, 40), [0, 0.6, 1], [0.07, 0.075, 0.12]), br, n=16, flat=0.8)

    def over(O):
        glint(O, P, [(-0.80, 0.5, 1.95, 10), (0.86, 0.7, 1.7, 7)])
    return marks(lambda B: None, over)
