# -*- coding: utf-8 -*-
"""성광 — 햇살을 두른 현시대. 둥근 유리 안에 별이 모셔져 있다"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, STAND, brass, cutout, look, red, shaft, hoop
from stars import flat_star


def build():
    look(el=7, side=0.62, fill=0.96)
    br = brass("Gold", 0.72, axis=(0, 0, 1), sep=0.9)
    ry = brass("Ray", 0.80, axis=(0.2, 1, 0.2), sep=0.9)
    dk = brass("Dk", 0.42, axis=(0.3, 0.2, 1))
    gl = mat("Glass", 1.0, 0.9, axis=(0.3, 0.2, 1), sep=1.3, crease=False)
    rd = red("Gem", hd=False, axis=(0.3, 0.2, 1))
    shaft("Foot", [(0.001, 0), (0.86, 0), (0.90, 0.06), (0.84, 0.14), (0.52, 0.24), (0.28, 0.40), (0.14, 0.58), (0.12, 0.74), (0.26, 0.84), (0.28, 0.94), (0.14, 1.04), (0.10, 1.34), (0.17, 1.46), (0.10, 1.58), (0.12, 1.98), (0.001, 1.98)], br, n=90, smooth=0)
    C = A(0, 0, 2.62)
    for i in range(24):                            # 길고 짧은 햇살(맨 아래는 자루)
        if i == 12:
            continue
        a = np.radians(90 - 15 * i)
        d, n = A(np.cos(a), np.sin(a)), A(-np.sin(a), np.cos(a))
        L = 1.42 if i % 2 == 0 else 1.12
        cutout("R%d" % i, [d * 0.60 - n * 0.085, d * L, d * 0.60 + n * 0.085], 0.035, ry, STAND, at=C, r=0.006, vox=0.010)
    lathe("Rim", [(0.50, 0.0), (0.52, 0.12), (0.62, 0.16), (0.70, 0.10), (0.70, -0.06), (0.50, -0.06)], dk, n=120, at=C, R=STAND)
    lathe("Gl", [(0.001, 0.05), (0.54, 0.05)], gl, n=80, at=C, R=STAND)
    flat_star("Star", C + STAND @ A(0, 0, 0.09), 0.40, dk, half=0.03)
    for g in (0, 90, 180, 270):
        a = np.radians(g + 45)
        ball("G%d" % g, C + STAND @ A(0.61 * np.cos(a), 0.61 * np.sin(a), 0.16), 0.085, rd, n=16)
    lathe("Bd", [(0.265, 0.84), (0.30, 0.86), (0.30, 0.93), (0.265, 0.95)], rd, n=60)
    ball("Top", C + A(0, 0, 1.46), 0.085, br, n=14)
