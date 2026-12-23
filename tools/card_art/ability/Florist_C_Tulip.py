# -*- coding: utf-8 -*-
"""튤립 — 나무 상자에 줄지어 심은 튤립 셋"""
import numpy as np
from greenery import cup_flower, field, greens, stem, strap
from lib import ball, mat, tube, unit
from props import A, STAND, board, iron, red, strip, wood


def build():
    field(el=11, az=-10, side=0.70, fill=0.95, ground=True)
    g = greens()
    w = wood("Box", 0.60, axis=(0.1, 0.1, 1), sep=0.95)
    for i, z in enumerate((0.24, 0.66)):           # 널 두 장씩
        for y in (-0.48, 0.48):
            board("Fb%d%g" % (i, y), (2.90, 0.40, 0.09), w, R=STAND, at=(0, y, z), seed=i)
    for x in (-1.41, 1.41):
        board("Sd%g" % x, (0.09, 0.90, 0.80), w, at=(x, 0, 0.45), seed=4)
    for x in (-1.26, 1.26):
        board("Ps%g" % x, (0.15, 0.07, 0.92), wood("Pst", 0.42, axis=(1, 0, 0.1)), at=(x, -0.56, 0.46), seed=5)
    nl = iron("Nail", 0.2)
    for x in (-1.26, 1.26):
        for z in (0.24, 0.66):
            ball("N%g%g" % (x, z), A(x, -0.61, z), 0.035, nl, 10)
    strip("Rb", [(-1.18, -0.545, 0.45), (0, -0.55, 0.45), (1.18, -0.545, 0.45)], (0, 0, 1), 0.085, red("Rb"))
    so = mat("Soil", 0.10, 1.0, axis=(0.3, 0.2, 1), sep=0.9, crease=False)
    rng = np.random.default_rng(1)
    for i in range(80):
        ball("S%d" % i, A(rng.uniform(-1.3, 1.3), rng.uniform(-0.38, 0.38), 0.82), rng.uniform(0.08, 0.13), so, 8, sq=(1, 1, 0.6))
    for i, (x, h, dx, k, ph) in enumerate(((-0.88, 2.35, -0.14, 0.95, 60), (0.02, 2.85, 0.04, 1.05, 90), (0.90, 2.25, 0.16, 0.92, 75))):
        p = A(x + dx, -0.05, h)
        c = stem("St%d" % i, [(x, 0, 0.8), (x - dx * 0.2, 0, 0.8 + (h - 0.8) * 0.5), p], [0.062, 0.058], g.st)
        ax = unit(c[-1] - c[-10] + A(0, -0.06, 0))
        L = [(0.07, -0.03), (0.40, 0.12), (0.52, 0.50), (0.47, 0.88), (0.38, 1.16)]
        W = [0.08, 0.36, 0.44, 0.30, 0.012]
        cup_flower("Pi%d" % i, p, ax, 3, [(r * 0.76, z * 1.02) for r, z in L], W, g.g, phase=ph + 60, k=k, cup=0.42, vein=6, ridge=0.012, ns=60, nt=31)
        cup_flower("Po%d" % i, p, ax, 3, L, W, g.w, phase=ph, k=k, cup=0.42, vein=6, ridge=0.0, ns=60, nt=31)
        for j, (s, a, b, m) in enumerate(((-1, 0.44, 1.10, g.lf), (1, 0.40, 1.28, g.lt if i % 2 else g.lf))):
            strap("Lf%d%d" % (i, j), [(x + s * 0.05, -0.12 - 0.1 * j, 0.8), (x + s * a * 0.35, -0.18, 0.8 + b * 0.5), (x + s * a, -0.24, 0.8 + b), (x + s * a * 1.35, -0.30, 0.8 + b * 0.92)], 0.16, m, tip=0.012)
