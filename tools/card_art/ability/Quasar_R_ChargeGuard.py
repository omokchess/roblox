# -*- coding: utf-8 -*-
"""포획 — 놋쇠 새장에 갇힌 작은 떠돌이별. 문은 붉은 끈으로 잠겨 있다"""
import numpy as np
from lib import ball, lathe, mat, noise3, spline, tube
from props import A, bow, brass, hoop, look, red, wood


def build():
    look(el=11, side=0.62, fill=0.95)
    br = brass("Wire", 0.58, hd=True, sep=0.75)
    pl = mat("Planet", 0.72, 0.8, axis=(0.35, 0.1, 1), sep=0.9, crease=False)
    oak = wood("Base", 0.40, axis=(0, 0, 1))
    lathe("Base", [(0.001, 0), (1.22, 0), (1.28, 0.06), (1.26, 0.16), (1.14, 0.22), (1.12, 0.28), (0.001, 0.28)], oak, n=130)
    n = 16
    prof = spline([(1.05, 0.26, 0), (1.05, 1.0, 0), (1.05, 1.9, 0), (0.92, 2.42, 0), (0.55, 2.84, 0), (0.08, 3.02, 0)], 80)[:, :2]
    for k in range(n):
        a = 2 * np.pi * (k + 0.5) / n
        tube("W%d" % k, np.stack([prof[:, 0] * np.cos(a), prof[:, 0] * np.sin(a), prof[:, 1]], -1), 0.030, br, n=8)
    for z, r in ((0.32, 1.05), (1.10, 1.055), (1.92, 1.05), (2.50, 0.88)):
        hoop("H%g" % z, A(0, 0, z), np.eye(3), r, 0.042, br)
    lathe("Top", [(0.16, 2.96), (0.14, 3.06), (0.06, 3.12), (0.05, 3.20)], br, n=40)
    hoop("Ring", A(0, 0, 3.38), np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)], float), 0.19, 0.045, br)
    # 갇힌 별: 줄무늬와 얇은 고리
    C = A(0, 0, 1.45)
    ball("Planet", C, 0.56, pl, n=60)
    from props import rot
    for k, r in enumerate((0.74, 0.86)):
        hoop("Halo%d" % k, C, rot((0, 1, 0), 18) @ rot((1, 0, 0), 16), r, 0.026, mat("Halo%d" % k, 0.25, 0.6, hd=True, sep=0.75))
    bow("Bow", A(0.0, -1.14, 1.10), 0.44, red(), tails=((-0.42, -0.85), (0.46, -0.72)))
