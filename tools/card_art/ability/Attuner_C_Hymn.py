# -*- coding: utf-8 -*-
"""찬송 — 큰 성가책을 펼쳐 놓은 독경대. 붉은 갈피끈이 늘어졌다"""
import numpy as np
from lib import grid, mat, rot, spline, tube
from props import A, STAND, board, cutout, look, marks, paper, pen, red, shaft, strip, wood
from stars import flat_star


def build():
    look(el=20, az=-14, side=0.68, fill=0.95)
    oak = wood("Oak", 0.42, axis=(0.2, 0.3, 1))
    pg = paper("Page", 1.0, axis=(1, 0.1, 0.1), sep=1.3)
    cv = mat("Cover", 0.20, 0.7, axis=(1, 0.2, 0.3), sep=0.9)
    shaft("Post", [(0.001, 0), (0.95, 0), (1.0, 0.08), (0.92, 0.18), (0.62, 0.24), (0.36, 0.34), (0.17, 0.52), (0.15, 0.95), (0.27, 1.08), (0.27, 1.20), (0.14, 1.32), (0.13, 1.85), (0.30, 2.05), (0.001, 2.1)], oak, n=90, smooth=0)
    M = rot((1, 0, 0), 36)
    C = A(0, 0, 2.42)
    P = lambda x, y, z=0.0: C + M @ A(x, y, z)
    board("Desk", (3.1, 1.85, 0.14), oak, M, at=C, seed=3)
    board("Lip", (3.1, 0.14, 0.30), oak, M, at=P(0, -0.93, 0.12), seed=4)
    flat_star("St", P(0, -1.02, 0.10), 0.13, mat("St", 1.0, 0.5, hatch=False, glow=0.4, line=0.7), M @ rot((1, 0, 0), 90), half=0.02)
    board("Cov", (2.75, 1.62, 0.07), cv, M, at=P(0, 0.0, 0.11), grain=0)
    x = np.linspace(0, 1, 40)
    z = 0.16 + 0.30 * np.sin(np.pi * np.clip(x * 0.92 + 0.10, 0, 1)) ** 0.8 * (1 - 0.35 * x)
    z[0] = 0.18
    for s in (-1, 1):                              # 부풀어 넘어간 책장 두 쪽
        y = np.linspace(-0.76, 0.76, 20)
        X, Y = np.meshgrid(x * 1.30 * s, y)
        Z = np.tile(z, (20, 1))
        grid("Pg%d" % s, np.stack([X, Y, Z], -1)[:, ::s] @ M.T + C, pg, solid=0.02)
        e = np.stack([x * 1.30 * s, 0 * x - 0.765, z * 0.5 + 0.06], -1)
        grid("Ed%d" % s, np.stack([np.stack([x * 1.30 * s, 0 * x - 0.76, 0.12 + (z - 0.12) * t], -1) for t in np.linspace(0, 1, 6)])[:, ::s] @ M.T + C, paper("Edge%d" % s, 0.8, axis=(0, 1, 0), sep=0.6))
    strip("Rib", [P(0.02, 0.76, 0.24), P(0.03, 0.0, 0.24), P(0.05, -0.78, 0.26), P(0.10, -1.08, 0.18), P(0.12, -1.12, 0.0) + A(0, 0, -0.35), P(0.16, -1.12, 0.0) + A(0, 0, -0.85)], (1, 0, 0), 0.085, red(), fork=0.12)

    def over(O):                                   # 줄글 자리(읽히지 않는 획)
        for s in (-1, 1):
            for i in range(7):
                y = 0.56 - 0.17 * i
                a, b = 0.20, 1.12 - (0.3 if i in (3, 6) else 0)
                q = [(x0, float(np.interp(x0, x * 1.30, z)) + 0.02) for x0 in np.linspace(a, b, 8)]
                pen(O, [P(s * x0, y, h) for x0, h in q], (4, 6, 6, 4), 30)
    return marks(lambda B: None, over)
