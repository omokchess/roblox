# -*- coding: utf-8 -*-
"""정제 — 화덕 위의 구리 증류기. 투구에서 뻗은 긴 부리가 받는 병으로 이어진다"""
import numpy as np
from glassware import clear, glass, glint, liquid
from lib import lathe, mat, spline, tube
from props import A, board, brass, iron, look, marks, pen, red, room, wood
from bloom import tongue


def build():
    look(el=11, side=0.69, fill=0.93)
    cu = brass("Copper", 0.60, sep=0.95)
    dk = iron("Iron", 0.24)
    at = A(-0.95, 0, 0)
    # 화덕: 세 발 쇠고리와 불
    lathe("Ring", [(0.72, 0.98), (0.92, 0.98), (0.92, 1.10), (0.72, 1.10)], dk, n=90, at=at)
    for k in range(3):
        g = np.radians(-90 + 38 + 120 * k)
        d = A(np.cos(g), np.sin(g), 0)
        tube("Lg%d" % k, spline([at + d * 0.84 + A(0, 0, 1.0), at + d * 0.92 + A(0, 0, 0.5), at + d * 1.08 + A(0, 0, 0.04)], 20), 0.062, dk, n=12)
    fl = mat("Flame", 1.0, 0.9, hatch=False, glow=0.6)
    for i, (x, h, b) in enumerate(((-0.34, 0.62, -0.05), (0.0, 0.86, 0.06), (0.33, 0.58, 0.05), (-0.17, 0.50, 0.03), (0.18, 0.48, -0.03))):
        y = -0.12 - 0.05 * i
        tongue("Fl%d" % i, [at + A(x, y, 0.08), at + A(x - b, y, 0.08 + h * 0.4), at + A(x + b, y, 0.08 + h * 0.75), at + A(x + b * 0.4, y, 0.08 + h)], [0.05, 0.15, 0.10, 0.004], fl)
    lg = wood("Log", 0.4, hd=True)
    for i, (p, q) in enumerate(((A(-0.55, -0.30, 0.08), A(0.55, 0.1, 0.10)), (A(0.55, -0.38, 0.09), A(-0.5, 0.15, 0.12)))):
        tube("Lo%d" % i, np.linspace(at + p, at + q, 10), 0.085, lg, n=12)
    # 솥과 투구
    lathe("Pot", spline([(0.001, 1.02, 0), (0.60, 1.05, 0), (0.98, 1.36, 0), (1.04, 1.74, 0), (0.78, 2.12, 0), (0.46, 2.32, 0), (0.40, 2.52, 0)], 90)[:, :2], cu, n=130, at=at)
    lathe("Jn", [(0.40, 2.46), (0.48, 2.48), (0.48, 2.60), (0.40, 2.62)], red("Jn"), n=80, at=at)
    lathe("Head", spline([(0.40, 2.62, 0), (0.46, 2.72, 0), (0.70, 2.98, 0), (0.68, 3.36, 0), (0.42, 3.62, 0), (0.12, 3.70, 0), (0.001, 3.71, 0)], 80)[:, :2], cu, n=120, at=at)
    lathe("Kn", [(0.10, 3.68), (0.07, 3.76), (0.13, 3.86), (0.08, 3.95), (0.001, 3.97)], cu, n=40, at=at)
    X = 1.55
    q = spline([at + A(0.52, 0, 3.24), at + A(1.0, 0, 3.22), at + A(1.55, 0, 2.86), at + A(2.12, 0, 2.30), (X, 0, 1.72), (X, 0, 1.30)], 90)
    tube("Beak", q, np.interp(np.linspace(0, 1, 90), [0, 0.3, 1], [0.24, 0.15, 0.075]), cu, n=24)
    # 받는 병
    P = [(0.02, 0.0), (0.34, 0.0), (0.60, 0.18), (0.68, 0.46), (0.56, 0.80), (0.26, 1.04), (0.17, 1.20), (0.17, 1.52), (0.22, 1.56)]
    b = A(X, 0, 0.12)
    lathe("Rg", [(0.26, 0), (0.50, 0), (0.54, 0.08), (0.46, 0.16), (0.26, 0.12)], wood("Rg", 0.42, axis=(0, 0, 1)), n=70, at=(X, 0, 0))
    glass("Rc", P, clear(), at=b)
    liquid("Rl", P, 0.55, mat("Liq", 0.55, 0.3, axis=(0, 0, 1), sep=0.95, crease=False), at=b, top=mat("LqT", 0.95, 0.3, axis=(0.1, 1, 0.1), sep=1.1))

    def over(O):
        glint(O, P, [(-0.76, 0.5, 0.86, 8), (0.80, 0.5, 0.8, 6)], at=b)
    return marks(lambda B: None, over)
