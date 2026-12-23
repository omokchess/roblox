# -*- coding: utf-8 -*-
"""해바라기 — 고개를 든 큰 해바라기. 대에 붉은 띠를 매었다"""
import numpy as np
from bloom import flower, frame
from greenery import field, greens, leaf, stem
from lib import ball, lathe, mat, unit
from props import A, basis, bow, red


def build():
    field(el=6, side=0.66, fill=0.96)
    g = greens()
    C, ax = A(0.05, -0.2, 1.15), unit(A(-0.10, -1.0, 0.22))
    c = stem("St", [(0.28, 0, -2.45), (0.10, 0, -1.4), (0.12, 0.05, -0.3), C - ax * 0.10], [0.12, 0.10], g.st)
    ln = lambda r, z: [(0.60, z), (0.60 + (r - 0.60) * 0.45, z + 0.08), (0.60 + (r - 0.60) * 0.8, z + 0.05), (r, z - 0.05)]
    flower("Pa", C, ax, 17, ln(1.50, 0.0), [0.10, 0.17, 0.14, 0.010], g.g, phase=8, jit=0.6, seed=1, cup=0.35, vein=6, ridge=0.012, ns=44, nt=19)
    flower("Pb", C + ax * 0.05, ax, 17, ln(1.42, 0.04), [0.11, 0.18, 0.15, 0.010], g.w, phase=19, jit=0.6, seed=2, cup=0.35, vein=6, ridge=0.014, ns=44, nt=19)
    R = basis(ax, A(1, 0, 0))
    lathe("Dk", [(0.001, 0.14), (0.40, 0.15), (0.62, 0.10), (0.68, 0.02), (0.60, -0.05)], mat("Disk", 0.08, 0.9, axis=(0, 0, 1), sep=0.8), n=90, at=C, R=R)
    F = frame(ax)
    sd = [mat("Sd%d" % i, t, 0.9, sep=0.8, crease=False, line=0.7) for i, t in enumerate((0.10, 0.30, 0.62))]
    for i in range(230):                           # 씨: 해바라기 나선 그대로
        a, q = i * 2.39996, 0.655 * np.sqrt((i + 0.5) / 230)
        ball("S%d" % i, C + F @ A(q * np.cos(a), q * np.sin(a), 0.15 - 0.09 * (q / 0.66) ** 3), 0.036, sd[2 if q > 0.54 else (0 if 0.24 < q < 0.54 else 1)], 7)
    W = [0.06, 0.36, 0.40, 0.24, 0.012]
    for i, (k, s, L, z) in enumerate(((40, -1, 1.25, -0.10), (30, 1, 1.25, -0.02), (14, -1, 0.95, -0.20))):
        p = c[k]
        q = p + A(s * 0.26, -0.08, 0.20)
        stem("Lp%d" % i, [p, (p + q) / 2 + A(0, 0, 0.02), q], [0.04, 0.035], g.st, n=20)
        leaf("Lf%d" % i, [q, q + A(s * L * 0.30, -0.10, 0.10), q + A(s * L * 0.68, -0.18, 0.02 + z * 0.4), q + A(s * L, -0.20, z - 0.22)], (0.1 * s, -0.8, 0.6), W, g.lf if i != 1 else g.lt, g.mid, k=L / 1.25, saw=0.10, nsaw=13)
    bow("Bow", c[24] + A(0, -0.16, 0), 0.60, red("Bow"), tails=((-0.40, -0.85), (0.50, -0.78)))
