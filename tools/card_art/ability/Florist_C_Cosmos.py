# -*- coding: utf-8 -*-
"""코스모스 — 손거울 앞의 코스모스와 거울 속의 짝"""
import numpy as np
from bloom import flower, frame
from greenery import field, greens, stem
from lib import ball, lathe, mat, tube, unit
from props import A, basis, bow, hoop, red, shaft, wood


def bloom(nm, p, ax, k, m, g, ph):
    flower(nm, p, ax, 8, [(0.10, 0.0), (0.45, 0.08), (0.82, 0.10), (1.06, 0.02)], [0.07, 0.22, 0.33, 0.27], m, phase=ph, jit=0.3, seed=3, k=k, cup=0.18, blunt=0.14, notch=0.09, vein=6, ridge=0.012, ns=50, nt=25)
    R = frame(ax)
    for i in range(24):
        a, q = i * 2.39996, 0.17 * np.sqrt((i + 0.5) / 24)
        ball("%sE%d" % (nm, i), p + R @ A(q * np.cos(a), q * np.sin(a), 0.10) * k, 0.042 * k, g.eye if i % 3 else g.dot, 8)


def build():
    field(el=5, side=0.70, fill=0.96)
    g = greens()
    fr = wood("Frame", 0.32, axis=(0.2, 0.3, 1), sep=0.85)
    # 손거울: 세워서 살짝 왼쪽을 본다
    M, n = A(0.50, 0.55, 0.80), unit(A(-0.22, -1, 0.05))
    R = basis(n, A(1, 0, 0))
    hoop("Fr", M, R, 1.36, 0.115, fr)
    hoop("Fi", M + n * 0.05, R, 1.23, 0.035, mat("Fi", 0.75, 0.4, 0.3, axis=(0, 0, 1), sep=0.9))
    lathe("Gl", [(0.001, 0.0), (1.26, 0.0)], mat("Glass", 0.90, 0.2, axis=(1, 0.1, 0.8), sep=1.9, crease=False), n=90, at=M, R=R)
    dn = unit(A(0.04, 0, -1))
    shaft("Hd", [(0.11, 0.0), (0.17, 0.10), (0.11, 0.24), (0.13, 0.70), (0.17, 1.15), (0.13, 1.42), (0.001, 1.50)], fr, at=M + dn * 1.40, R=basis(dn, A(1, 0, 0)))
    ball("Tp", M - dn * 1.52, 0.13, fr, 16)
    # 거울 속의 짝: 유리에 납작하게 비친 회색 꽃
    bloom("R", M + n * 0.05 + A(0.34, 0, 0.34), unit(n + A(0.18, 0, 0.18)), 0.66, g.g, g, 14)
    stem("Rs", [M + n * 0.04 + A(0.36, 0, 0.30), M + n * 0.04 + A(0.46, 0, -0.35), M + n * 0.04 + A(0.34, 0, -1.10)], [0.026, 0.030], g.st, n=40)
    # 앞의 꽃
    p = A(-0.72, -0.72, 0.62)
    ax = unit(A(-0.10, -1, 0.26))
    c = stem("St", [(-0.10, -0.60, -2.25), (-0.28, -0.60, -1.2), (-0.66, -0.55, -0.2), p - ax * 0.08], [0.048, 0.040], g.st)
    bloom("F", p, ax, 1.04, g.w, g, 0)
    s = stem("Sb", [c[34], (-0.85, -0.62, -1.05), (-1.32, -0.65, -0.72)], [0.030, 0.024], g.st, n=30)
    ball("Bd", s[-1] + A(-0.05, 0, 0.09), 0.15, g.g, 18, sq=(1, 1, 1.1))
    for i, (k_, s_) in enumerate(((20, 1), (30, -1), (44, 1), (54, -1), (12, -1))):     # 실처럼 갈라진 잎
        b = c[k_]
        for j, (x, z) in enumerate(((0.62, 0.42), (0.72, 0.16), (0.42, 0.62), (0.62, -0.05))):
            e = b + A(s_ * x * 0.85, -0.05, z * 0.85)
            tube("Lf%d%d" % (i, j), np.array([b, b + A(s_ * 0.18, 0, 0.12), (b + e) / 2 + A(0, 0, 0.06), e]), np.array([0.018, 0.018, 0.016, 0.005]), g.lf, n=6)
    bow("Bow", M + dn * 1.62 + A(0, -0.20, 0), 0.66, red("Bow"), tails=((-0.40, -0.80), (0.55, -0.72)))
