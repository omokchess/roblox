# -*- coding: utf-8 -*-
"""호신용 물약 — 붉은 끈에 꿴 목걸이 약병. 언제나 품에 하나"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid
from lib import ball, lathe, mat, spline, tube
from props import A, brass, look, marks, red, rope, room


def build():
    look(el=6, side=0.60, fill=0.95, ground=False)
    br = brass("Brass", 0.70, sep=0.8)
    P = [(0.02, 0.0)] + [(0.76 * np.cos(t), 0.76 + 0.76 * np.sin(t)) for t in np.radians(np.linspace(-80, 52, 34))] + [(0.31, 1.46), (0.24, 1.58), (0.24, 1.72)]      # 둥근 배와 짧은 목
    glass("G", P, clear())
    liquid("L", P, 0.86, mat("Liq", 0.12, 0.25, axis=(0, 0, 1), sep=0.9, crease=False), top=mat("LT", 0.75, 0.3, axis=(0.1, 1, 0.1), sep=1.0))
    lathe("Cap", [(0.25, 1.62), (0.32, 1.64), (0.32, 1.78), (0.27, 1.82), (0.29, 1.96), (0.20, 2.04), (0.06, 2.08), (0.001, 2.08)], br, n=70)
    a = np.linspace(0, 2 * np.pi, 50, endpoint=False)
    tube("Ey", np.stack([0.15 * np.cos(a), 0 * a, 2.20 + 0.15 * np.sin(a)], -1), 0.042, br, closed=True, n=12)
    tube("Jr", np.stack([0 * a, 0.15 * np.cos(a), 2.42 + 0.15 * np.sin(a)], -1), 0.034, br, closed=True, n=12)
    # 끈: 양쪽으로 올라가 뒤에서 만난다
    q = spline([(0.0, -0.03, 2.54), (-0.26, 0.0, 2.82), (-0.80, 0.05, 3.14), (-1.18, 0.1, 3.58), (-0.88, 0.12, 4.02), (0.0, 0.12, 4.16), (0.88, 0.12, 4.02), (1.18, 0.1, 3.58), (0.80, 0.05, 3.14), (0.26, 0.0, 2.82), (0.0, -0.03, 2.54)], 220)
    rope("Cd", q, 0.062, red("Cd"))
    ball("Bd", A(0, -0.02, 2.66), 0.13, br, 18)
    # 기포 둘
    bb = mat("Bub", 1.0, 0.5, hatch=False, line=0.6)
    for i, (x, z, r) in enumerate(((-0.22, 0.55, 0.075), (0.10, 0.70, 0.055), (0.28, 0.42, 0.06))):
        ball("Bb%d" % i, A(x, -0.62, z), r, bb, 12)

    def over(O):
        glint(O, P, [(-0.74, 0.92, 1.24, 10), (0.80, 0.90, 1.12, 8), (-0.80, 0.42, 0.80, 7)])
    return marks(lambda B: None, over)
