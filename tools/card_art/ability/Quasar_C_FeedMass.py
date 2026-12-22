# -*- coding: utf-8 -*-
"""남겨진 별 — 행성 팔이 다 비고 끝에 하나만 남은 태양계 모형(오러리)"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, brass, look, marks, pen, red, shaft, wood, arcs


def build():
    look(el=20, side=0.69, fill=0.78)
    br = brass("Brass", 0.66)
    oak = wood("Base", 0.38, axis=(0, 0, 1))
    st = brass("Arm", 0.60, hd=True, sep=0.75)
    pl = mat("Planet", 0.66, 0.6, axis=(0.3, 0.1, 1), sep=0.92, crease=False)
    shaft("Base", [(0.001, 0), (1.02, 0), (1.08, 0.06), (1.02, 0.20), (0.70, 0.30), (0.40, 0.36), (0.001, 0.36)], oak, n=110, smooth=0)
    shaft("Post", [(0.24, 0.34), (0.16, 0.44), (0.11, 0.62), (0.16, 0.80), (0.10, 0.92), (0.09, 2.2), (0.001, 2.2)], br, smooth=0)
    for i, z in enumerate((1.0, 1.18, 1.36, 1.54)):
        lathe("Col%d" % i, [(0.10, z - 0.06), (0.19, z - 0.05), (0.19, z + 0.05), (0.10, z + 0.06)], br, n=50)
    lathe("Gear", [(0.10, 0.80), (0.52, 0.80), (0.52, 0.90), (0.10, 0.90)], br, n=22, smooth=False)
    ball("Sun", A(0, 0, 2.52), 0.40, br, n=50)
    for i, (g, L, z, up) in enumerate(((158, 0.95, 1.54, 0.52), (62, 1.25, 1.36, 0.55), (212, 1.62, 1.18, 0.62), (-14, 1.95, 1.0, 0.86))):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        e = d * L + A(0, 0, z + up)
        tube("Arm%d" % i, spline([A(0, 0, z), d * L * 0.6 + A(0, 0, z), d * (L - 0.12) + A(0, 0, z + 0.02), d * L + A(0, 0, z + 0.14), e], 50), 0.042, st, n=10)
        if i < 3:                                  # 빈 꽂이
            shaft("Cup%d" % i, [(0.045, -0.02), (0.13, 0.04), (0.17, 0.13), (0.14, 0.14), (0.09, 0.06), (0.001, 0.05)], br, at=e, n=36, smooth=0)
        else:
            ball("Planet", e + A(0, 0, 0.38), 0.42, pl, n=50)
            a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
            tube("Red", e + A(0, 0, 0.38) + np.stack([0.425 * np.cos(a), 0.425 * np.sin(a), 0.10 * np.cos(a)], -1), 0.040, red(), closed=True, n=8)
            last = e

    def draw(B):                                   # 비어 있는 자리의 자취(점선 고리)
        for (g, L, z) in ((158, 0.95, 2.22), (62, 1.25, 2.10), (212, 1.62, 1.98)):
            d = A(np.cos(np.radians(g)) * L, np.sin(np.radians(g)) * L, z + 0.25)
            arcs(B, d, A(1, 0, 0), A(0, 0, 1), [(0.26, k * 60, k * 60 + 34, 6) for k in range(6)])
    return marks(draw)
