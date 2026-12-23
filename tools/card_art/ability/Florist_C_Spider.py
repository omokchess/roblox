# -*- coding: utf-8 -*-
"""꽃무릇 — 잎 없는 대 위에 수술을 길게 뻗은 꽃무릇. 붉은 것은 대에 맨 리본뿐"""
import numpy as np
from bloom import sheet
from greenery import field, greens, stem
from lib import ball, spline, tube, unit
from props import A, bow, red


def build():
    field(el=5, side=0.70, fill=0.95)
    g = greens()
    c = stem("St", [(0.10, 0, -2.75), (-0.02, 0, -1.4), (0.02, 0, 0.0)], [0.095, 0.085], g.st)
    T = c[-1]
    for i, s in enumerate((-1, 1)):
        sheet("Sp%d" % i, [T, T + A(s * 0.14, -0.10, -0.12), T + A(s * 0.26, -0.12, -0.42)], (0, -1, 0.2), [0.05, 0.09, 0.06, 0.004], g.lt, vein=8, ridge=0.01, ns=30, nt=13)
    # 우산꼴로 난 여섯 송이: 각 송이마다 뒤로 말린 가는 꽃잎 여섯, 긴 수술 다섯
    U = ((-1.0, -0.20, 0.42), (-0.62, -0.55, 0.85), (0.0, -0.75, 0.62), (0.62, -0.55, 0.85), (1.0, -0.20, 0.42))
    for i, d in enumerate(U):
        d = unit(A(*d))
        p = T + d * 0.52
        stem("Pd%d" % i, [T, T + d * 0.28, p], [0.042, 0.055], g.st, n=20)
        x = unit(np.cross(d, A(0.1, 1, 0.2)))
        y = np.cross(d, x)
        for j in range(6):
            a = 2 * np.pi * (j + 0.35 * (i % 2)) / 6
            e = x * np.cos(a) + y * np.sin(a)
            m = g.g if j % 3 == 2 else g.w
            sheet("Pt%d%d" % (i, j), [p, p + d * 0.26 + e * 0.12, p + d * 0.44 + e * 0.42, p + d * 0.34 + e * 0.78, p + d * 0.04 + e * 0.84], d, [0.03, 0.050, 0.060, 0.050, 0.008], m, wave=0.25, cup=0.2, vein=5, ridge=0.012, seed=i * 6 + j, ns=60, nt=13)
        for j in range(5):                         # 활처럼 휘어 오르는 수술
            a = np.radians(-60 + 30 * j) + 0.1 * np.sin(i * 3 + j)
            e = unit(d * 1.0 + (x * np.sin(a) + A(0, -0.25, 0)) * 0.95)
            L = 1.02 + 0.10 * np.sin(i * 2 + j * 1.7)
            q = spline([p + d * 0.05, p + e * L * 0.5 - A(0, 0, 0.12), p + e * L + A(0, 0, 0.10), p + e * L * 1.12 + A(0, 0, 0.30)], 30)
            tube("Sm%d%d" % (i, j), q, np.linspace(0.020, 0.013, 30), g.d, n=7)
            ball("Sa%d%d" % (i, j), q[-1], 0.044, g.eye, 9, sq=(1.3, 1, 0.8))
    bow("Bow", c[44] + A(0, -0.16, 0), 0.82, red("Bow"), tails=((-0.42, -0.95), (0.52, -0.86)))
