# -*- coding: utf-8 -*-
"""신기루 — 굴뚝 달린 환등기. 렌즈에서 나온 빛 속에 있지도 않은 별이 맺힌다"""
import numpy as np
from gear import px
from lib import lathe, mat, tube
from props import A, basis, board, brass, iron, look, marks, pen, red, room, shaft, wood
from stars import pen_star


def build():
    look(el=10, az=-10, side=0.74, fill=0.93)
    ir = iron("Body", 0.36, axis=(0, 0, 1), sep=0.9)
    dk = iron("Dark", 0.22)
    br = brass("Brass", 0.72, axis=(1, 0, 0))
    lens = mat("Lens", 1.0, 0.3, hatch=False, glow=1.5, line=0.8)
    board("Base", (2.5, 1.5, 0.18), wood("Base", 0.44, axis=(0.1, 1, 0.3)), at=(0.35, 0, 0.09), seed=3)
    o = A(0.75, 0, 0)
    shaft("Can", [(0.001, 0.24), (0.74, 0.24), (0.76, 0.30), (0.70, 0.36), (0.70, 1.86), (0.76, 1.90), (0.74, 1.98), (0.50, 2.18), (0.30, 2.30), (0.28, 2.40)], ir, at=o, n=110, smooth=0)
    shaft("Chim", [(0.27, 2.36), (0.25, 2.95), (0.40, 3.02), (0.42, 3.08), (0.30, 3.12), (0.28, 3.20), (0.40, 3.24), (0.12, 3.46), (0.001, 3.50)], dk, at=o, n=70, smooth=0)
    lathe("Bd", [(0.70, 1.52), (0.75, 1.54), (0.75, 1.66), (0.70, 1.68)], red(), n=110, at=o)
    for a in (-95, -75, -55):
        g = np.radians(a)
        tube("Vn%d" % a, np.array([o + A(0.71 * np.cos(g), 0.71 * np.sin(g), z) for z in (0.52, 0.66, 0.80)]), 0.045, mat("V%d" % a, 0.01, 1, hatch=False), n=8)
    X = basis(A(-1, 0, 0), A(0, 0, 1))
    c = A(0.1, 0, 1.12)
    lathe("Tube", [(0.46, -0.1), (0.46, 0.30), (0.52, 0.32), (0.52, 0.42), (0.36, 0.44), (0.36, 0.95), (0.44, 0.98), (0.46, 1.12), (0.38, 1.14), (0.34, 1.06)], br, n=90, at=c, R=X)
    lathe("Lens", [(0.36, 1.04), (0.18, 1.10), (0.001, 1.12)], lens, n=50, at=c, R=X)
    board("Slide", (0.10, 1.5, 0.62), wood("Sl", 0.30), at=(-0.27, -0.12, 1.12), seed=2)
    room(A(-3.1, 0, 2.3), A(-3.1, 0, 0.1))

    def draw(B):
        for z0, z1, w in ((1.46, 2.28, 11), (0.78, 0.02, 11)):
            pen(B, [A(-1.12, 0, z0), A(-2.0, 0, (z0 + z1) / 2), A(-2.95, 0, z1)], (w, w, 3))
        for z0, z1 in ((1.30, 1.72), (0.94, 0.52)):
            pen(B, [A(-1.15, 0, z0), A(-1.35, 0, z0 + (z1 - z0) * 0.12), A(-1.6, 0, z0 + (z1 - z0) * 0.27)], (7, 6, 1))
        pen_star(B, A(-2.32, 0, 1.12), 92, 9, 5, 0.42, 6)
    return marks(draw)
