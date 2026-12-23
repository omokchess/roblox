# -*- coding: utf-8 -*-
"""아마릴리스 — 굵은 대 하나에 사방으로 벌어진 큰 나팔꽃 넷"""
import numpy as np
from bloom import flower, sheet
from greenery import field, greens, stamens, stem, strap
from lib import ball, mat, tube, unit
from props import A, bow, red


def build():
    field(el=6, side=0.70, fill=0.95)
    g = greens()
    c = stem("St", [(0.05, 0, -2.35), (-0.03, 0, -1.2), (0.02, 0, 0.0), (0.0, 0, 0.92)], [0.17, 0.15, 0.135], g.st, n=80)
    top = c[-1]
    for i, s in enumerate((-1, 1)):                # 꽃대 끝의 마른 싸개
        sheet("Sp%d" % i, [top, top + A(s * 0.16, -0.10, -0.18), top + A(s * 0.34, -0.12, -0.52)], (0, -1, 0.2), [0.06, 0.12, 0.08, 0.004], g.lt, vein=8, ridge=0.01, ns=36, nt=15)
    F = ((A(0.45, 0.85, 0.35), 0.80), (A(-0.45, 0.85, 0.35), 0.80), (A(-0.92, -0.80, 0.10), 1.0), (A(0.90, -0.92, 0.12), 1.0), (A(0.0, -0.80, 0.75), 0.98))
    for i, (d, k) in enumerate(F):
        if i == 0 or i == 1:
            d = A(d[0], 0.55, 0.85)
        d = unit(d)
        p = top + d * 0.32 + A(0, 0, 0.02)
        stem("Pd%d" % i, [top - A(0, 0, 0.05), top + d * 0.18, p], [0.065, 0.075], g.st, n=20)
        ln = [(0.05, 0.0), (0.16, 0.34), (0.42, 0.72), (0.82, 0.94), (1.10, 0.82)]
        W = [0.07, 0.17, 0.33, 0.35, 0.18, 0.012]
        flower("Pa%d" % i, p, d, 3, ln, W, g.w, phase=30, jit=0.3, seed=i, k=k, cup=0.22, wave=0.05, vein=8, ridge=0.030, ns=70, nt=31)
        flower("Pb%d" % i, p + d * 0.02, d, 3, ln, W, g.w, phase=90, jit=0.3, seed=i + 7, k=k * 0.97, cup=0.22, wave=0.05, vein=8, ridge=0.030, ns=70, nt=31)
        ball("Dp%d" % i, p + d * 0.26 * k, 0.13 * k, g.eye, 14)
        stamens("Sm%d_" % i, p + d * 0.26 * k, unit(d - A(0, 0, 0.12)), 6, 0.20 * k, 0.78 * k, g.st, g.eye, th=0.018, tip=0.052, seed=i)
    for i, (x1, h, w, y) in enumerate(((-1.35, -0.55, 0.20, -0.10), (1.38, -0.75, 0.20, -0.10), (0.72, -0.10, 0.18, 0.12))):
        strap("Lf%d" % i, [(0.05, y, -2.30), (x1 * 0.45, y, -1.55), (x1 * 0.95, y - 0.05, h), (x1 * 1.22, y - 0.12, h - 0.25)], w, g.lf if i != 2 else g.lt, tip=0.04)
    bow("Bow", A(0.02, -0.24, -1.25), 0.72, red("Bow"), tails=((-0.50, -0.80), (0.60, -0.70)))
