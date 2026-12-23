# -*- coding: utf-8 -*-
"""라벤더 — 붉은 끈으로 묶은 라벤더 한 단"""
import numpy as np
from bloom import frame, sheet
from greenery import field, greens, stem
from lib import ball, tube, unit
from props import A, bow, red


def build():
    field(el=6, side=0.62, fill=0.96)
    g = greens()
    K = A(0, 0, 0)
    # (끝 x, 끝 z, 앞뒤, 밝기) — 부채처럼 벌어진 열세 줄기
    S = ((-1.42, 1.95, 0.05, 1), (-1.12, 2.40, 0.15, 0), (-0.86, 2.02, -0.18, 1), (-0.62, 2.72, 0.10, 0), (-0.34, 2.28, -0.20, 1), (-0.10, 2.95, 0.12, 0), (0.14, 2.42, -0.22, 0), (0.40, 2.82, 0.08, 1), (0.64, 2.25, -0.20, 0), (0.90, 2.62, 0.12, 1), (1.14, 2.05, -0.12, 0), (1.44, 2.28, 0.08, 1), (0.02, 1.86, -0.34, 1))
    for i, (x, z, y, b) in enumerate(S):
        e = A(x, y, z)
        o = A(0.012 * (i - 6), 0.09 * np.cos(i * 2.4), 0)
        c = stem("St%d" % i, [A(-x * 0.62, -y * 0.6, -2.0 + 0.10 * (i % 4)), K + o, A(x * 0.42, y * 0.5, z * 0.45), e], [0.032, 0.026, 0.020], g.st, n=70)
        T = unit(c[-1] - c[-12])
        R = frame(T)
        L = 0.92 if z > 2.2 else 0.78
        for j in range(9):                         # 층층이 돌려 난 봉오리(아래 한 층은 떨어져 난다)
            h = -L + L * j / 8 + (0 if j else -0.10)
            r = 0.105 * np.sin(np.pi * (0.24 + 0.68 * j / 8)) + 0.02
            for t in range(6):
                a = 2 * np.pi * t / 6 + j * 0.52
                d = R @ A(np.cos(a), np.sin(a), 0)
                p = e + T * h + d * r
                Q = np.stack([d, np.cross(unit(T * 0.8 + d * 0.6), d), unit(T * 0.8 + d * 0.6)], 1)
                ball("Bu%d_%d_%d" % (i, j, t), p, 0.070, g.w if (t + j) % 5 == 0 else (g.g if b else g.d), 10, sq=(0.9, 0.9, 1.25))
        ball("Tp%d" % i, e + T * 0.07, 0.055, g.g, 10, sq=(0.8, 0.8, 1.4))
    for i, (x, z, s) in enumerate(((-0.95, 0.95, -1), (0.98, 0.90, 1), (-0.55, 1.15, -1), (0.62, 1.20, 1), (-0.85, -1.25, -1), (0.90, -1.20, 1))):   # 갸름한 잎
        b = A(x * 0.45, -0.12, z * 0.55)
        sheet("Lf%d" % i, [b, (b + A(x, -0.2, z)) / 2 + A(0, 0, 0.05), A(x, -0.22, z)], (0, -1, 0.2), [0.02, 0.060, 0.05, 0.005], g.lt, vein=6, ridge=0.01, cup=0.3, ns=36, nt=11)
    tube("Tie", np.array([A(0, 0, -0.13), A(0, 0, 0.0), A(0, 0, 0.13)]), 0.22, red("Tie"), n=26)
    bow("Bow", A(0.02, -0.28, 0.0), 0.92, red("Bow"), tails=((-0.58, -0.95), (0.66, -0.85)))
