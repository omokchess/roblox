# -*- coding: utf-8 -*-
"""태우기 위한 별 — 별꼴 쇠테를 두른 횃불. 불길이 별 안에서 타오른다"""
import numpy as np
from bloom import star
from lib import lathe, mat, tube
from props import A, iron, look, marks, pen, red, room, shaft, wood, coil
from stars import flame


def build():
    look(el=7, side=0.60, fill=0.95, ground=False)
    oak = wood("Haft", 0.46, axis=(0, 0, 1))
    ir = iron("Iron", 0.28)
    st = mat("Frame", 0.62, 0.35, 0.7, hd=True, sep=0.8)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.3)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    shaft("Haft", [(0.001, -1.2), (0.20, -1.2), (0.24, -1.1), (0.19, -0.9), (0.20, -0.5), (0.22, 0.4), (0.001, 0.4)], oak, smooth=0)
    tube("Wrap", coil(np.eye(3), (0, 0, 0), 0.22, -0.65, -0.05, 6), 0.055, ir, n=10)
    lathe("Cup", [(0.001, 0.28), (0.26, 0.30), (0.34, 0.42), (0.52, 0.78), (0.60, 0.84), (0.58, 0.94), (0.46, 0.92), (0.30, 0.70)], ir, n=80)
    C = A(0, 0, 1.95)
    p = star(5, 1.42, 0.62)
    P = np.stack([p[:, 0], 0 * p[:, 0] - 0.30, p[:, 1]], -1) + C
    q = np.concatenate([np.linspace(P[i], P[(i + 1) % 10], 12, endpoint=False) for i in range(10)])
    tube("Star", q, 0.075, st, closed=True, n=12)
    for x, y, h, w, b in ((0, 0.15, 2.7, 0.62, 0.25), (-0.36, 0.05, 1.75, 0.42, -0.25), (0.38, 0.05, 1.95, 0.42, 0.2), (-0.10, -0.08, 1.3, 0.30, 0.15)):
        flame("F%g" % x, (x, y, 0.85), h, w, fl, rf, b)

    room((0, 0, 4.35))

    def draw(B):
        for x, z, k in ((-0.75, 3.5, 0.24), (0.85, 3.7, 0.24), (-0.42, 3.95, 0.16), (1.12, 3.15, 0.16), (-1.15, 3.1, 0.16)):
            pen(B, [(x, 0, z), (x + 0.05, 0, z + k / 2), (x, 0, z + k)], (3, 13, 3))
    return marks(draw)
