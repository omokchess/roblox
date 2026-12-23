# -*- coding: utf-8 -*-
"""미모사 — 건드리자 한쪽 잎이 접힌 화분의 미모사. 위급한 아군을 알아채는 잎"""
import numpy as np
from bloom import frame, sheet
from gear import px, stroke
from greenery import field, greens, pot, stem
from lib import ball, spline, tube, unit
from props import A, marks, pen, room


def build():
    field(el=9, side=0.70, fill=0.95, ground=True)
    g = greens()
    pot(A(0, 0, 0), 0.82, 1.15)
    main = stem("St", [(0, 0, 1.0), (0.05, -0.02, 1.6), (-0.06, -0.02, 2.2), (0.02, -0.02, 2.75)], [0.060, 0.042], g.st)

    def pinna(nm, line, up, fold, m, n=9, k=1.0):
        """깃꼴 큰 잎 하나: 작은 잎이 마주난다. fold 0 활짝 ~ 1 접힘"""
        c = stem(nm + "P", line, [0.036, 0.018], g.st, n=60)
        up = np.asarray(up, float)
        for i in range(n):
            j = 16 + int(i * 41 / (n - 1))
            q, T = c[j], unit(c[min(59, j + 2)] - c[j - 2])
            S = unit(np.cross(T, up))
            l = 0.50 * k * (1 - 0.45 * abs(i / (n - 1) - 0.40) * 1.6)
            for s in (-1, 1):
                w = unit(S * s * (1 - 0.80 * fold) + T * (0.22 + 0.75 * fold))
                sheet("%s%d%d" % (nm, i, s), [q, q + w * l * 0.5, q + w * l], unit(up + S * s * fold * 1.2), np.array([0.03, 0.088, 0.085, 0.02]) * k, m, vein=0, ridge=0.006, cup=0.1, ns=14, nt=9, solid=0.012)
    U = (0, -1.0, 0.15)
    pinna("A", [main[60], (-0.45, -0.30, 2.62), (-1.00, -0.35, 2.95), (-1.62, -0.35, 2.98)], U, 0.0, g.w)
    pinna("B", [main[24], (-0.45, -0.45, 1.80), (-1.00, -0.50, 1.86), (-1.60, -0.50, 1.62)], U, 0.0, g.lt)
    pinna("C", [main[70], (0.42, -0.30, 2.80), (0.98, -0.35, 3.04), (1.58, -0.35, 2.94)], U, 0.0, g.lt)
    pinna("D", [main[28], (0.50, -0.50, 1.95), (1.05, -0.55, 1.78), (1.42, -0.55, 1.20), (1.52, -0.55, 0.62)], U, 1.0, g.d, k=0.85)   # 건드린 쪽: 접혀 처졌다
    P = ((0.02, -0.40, 3.62),)
    stem("Fs", [main[89], (0.0, -0.2, 3.2), P[0]], [0.032, 0.026], g.st, n=24)
    ball("Fc", P[0], 0.20, g.w, 20, noise=0.1)
    room(A(0.02, -0.4, 4.05), A(-1.75, -0.4, 1.7), A(1.95, -0.5, 1.4))

    def over(O):                                   # 솜방울 꽃: 사방으로 뻗는 가는 수술
        rng = np.random.default_rng(4)
        c = px(P[0])[0]
        R = np.linalg.norm(px(A(*P[0]) + A(0.44, 0, 0))[0] - c)
        for j in range(44):
            a = 2 * np.pi * (j + rng.uniform(-0.3, 0.3)) / 44
            d, r = A(np.cos(a), np.sin(a)), R * rng.uniform(0.80, 1.05)
            stroke(O, np.array([c + d * R * rng.uniform(0.30, 0.45), c + d * r]), [4, 5])
            stroke(O, np.array([c + d * r - (1.5, 0), c + d * r + (1.5, 0)]), [11, 11])

    def draw(B):                                   # 접힌 잎 곁의 흔들림
        for x, z, h, w in ((1.80, 1.62, 0.52, 11), (1.96, 1.54, 0.36, 8)):
            pen(B, [A(x - 0.03, -0.5, z), A(x + 0.07, -0.5, z - h / 2), A(x + 0.05, -0.5, z - h)], (1, w, 1))
    return marks(draw, over)
