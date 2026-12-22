# -*- coding: utf-8 -*-
"""절약 — 깍지에 끼워 끝까지 쓰는 몽당연필과 깎은 부스러기"""
import numpy as np
from lib import grid, lathe, mat
from props import look, basis, A, brass, wood, hoop, unit, rot


def build():
    look(el=42, side=0.71, fill=0.90)
    pt = mat("Paint", 0.40, 0.45, 0.05, axis=(1, 0.75, 0), red=True, sep=0.9)
    wd = wood("Wd", 0.92, axis=(1, 0.75, 0), sep=1.0)
    br = brass("Br", 0.72, axis=(1, 0.75, 0), sep=0.85)
    ld = mat("Lead", 0.05, 0.4, 0.2, axis=(1, 0.75, 0), sep=0.8)
    hd = wood("Hd", 0.42, axis=(1, 0.75, 0))
    cu = wood("Curl", 0.86, hd=True)
    d = unit(A(1, 0.62, 0))
    R = basis(d, A(0, 0, 1))
    o = A(-1.95, -1.05, 0.34)
    six = lambda nm, p, m: lathe(nm, p, m, n=6, at=o, R=R @ rot((0, 0, 1), 30), smooth=False)
    lathe("Lead", [(0.001, 0), (0.035, 0.05), (0.085, 0.24)], ld, n=40, at=o, R=R)
    lathe("Cone", [(0.085, 0.24), (0.325, 0.92)], wd, n=60, at=o, R=R)
    six("Pen", [(0.335, 0.90), (0.335, 1.75)], pt)
    lathe("Fer", [(0.36, 1.62), (0.39, 1.64), (0.39, 1.80), (0.36, 1.84), (0.36, 2.35), (0.39, 2.38), (0.39, 2.52), (0.33, 2.58), (0.26, 2.70)], br, n=80, at=o, R=R)
    hoop("Slide", o + d * 2.08, R, 0.385, 0.055, br)
    lathe("Hd", [(0.24, 2.62), (0.27, 2.9), (0.22, 3.7), (0.17, 4.35), (0.21, 4.55), (0.14, 4.70), (0.001, 4.73)], hd, n=60, at=o, R=R, smooth_prof=50)
    for i, (x, y, k, ph) in enumerate(((-0.75, -1.45, 1.0, 0.4), (0.15, -1.55, 0.8, 2.2), (0.95, -1.05, 0.9, 4.0))):       # 돌돌 말린 연필밥
        t = np.linspace(0, 1, 90)
        a = ph + 2 * np.pi * 1.35 * t
        r = k * (0.14 + 0.20 * t)
        c = A(x, y, 0) + np.stack([r * np.cos(a), r * np.sin(a), 0.03 + 0.10 * k * t], -1)
        h = np.linspace(0, 1, 9)[:, None, None]
        out = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
        w = 0.30 * k * (1 + 0.14 * np.sin(a * 5))[None, :, None] * np.sin(np.pi * np.clip(t * 1.05 + 0.06, 0, 1))[None, :, None] ** 0.5
        grid("Cu%d" % i, c[None] + h * w * (A(0, 0, 1) + 0.55 * out[None]), cu, hd="v", solid=0.012)
