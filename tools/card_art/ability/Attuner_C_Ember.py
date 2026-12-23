# -*- coding: utf-8 -*-
"""메그레즈의 불씨 — 부집게가 집어 올린 숯덩이 하나. 꺼지지 않은 불씨가 살아 있다"""
import numpy as np
from lib import ball, lathe, mat, rock, spline, tube
from props import A, basis, iron, look, marks, pen, red, room
from stars import flame


def build():
    look(el=8, side=0.73, fill=0.93, ground=False)
    ir = iron("Tongs", 0.40, hd=True)
    coal = mat("Coal", 0.12, 0.9, axis=(0.3, 0.4, 1), sep=0.9)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.3)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    C = A(-1.25, 0, 1.15)
    rock("Coal", C, 0.98, coal, 12, cuts=18, sq=(1.05, 0.95, 0.85))
    V = A(0.35, -0.1, 0.62)                        # 못(두 다리가 엇갈리는 자리)
    for s, nm in ((1, "a"), (-1, "b")):
        y = -0.10 * s
        tube("T" + nm, spline([C + A(-0.18, y - 0.2, s * 0.70), C + A(0.36, y - 0.1, s * 0.84), C + A(0.95, y, s * 0.45), V + A(0, y, 0), V + A(1.0, y, -0.36 - s * 0.26), V + A(2.05, y, -0.74 - s * 0.36)], 80),
             np.interp(np.linspace(0, 1, 80), [0, 0.1, 0.45, 0.55, 1], [0.10, 0.09, 0.12, 0.12, 0.075]), ir, n=14)
        ball("Kn" + nm, V + A(2.12, y, -0.765 - s * 0.37), 0.13, ir, n=18)
        tube("Gr" + nm, np.array([V + A(1.45, y, -0.525 - s * 0.305), V + A(1.72, y, -0.62 - s * 0.33), V + A(1.98, y, -0.715 - s * 0.355)]), 0.125, red("Gr" + nm), n=16)
    lathe("Rivet", [(0.17, 0.0), (0.17, 0.10), (0.10, 0.16), (0.001, 0.17)], ir, n=30, at=V + A(0, -0.20, 0), R=basis(A(0, -1, 0), A(1, 0, 0)))
    for x, y, h, w, b in ((-0.36, 0.0, 1.05, 0.28, -0.12), (0.05, 0.1, 1.45, 0.34, 0.14), (0.44, 0.0, 0.85, 0.24, 0.10)):
        flame("F%g" % x, C + A(x, y - 0.1, 0.42), h, w, fl, rf, b)
    room(C + A(0, 0, 2.35))

    def draw(B):
        for x, z in ((-0.75, 1.55), (0.72, 1.75), (-0.38, 2.05), (0.38, 2.12), (1.02, 1.30)):
            pen(B, [C + A(x, 0, z), C + A(x + 0.04, 0, z + 0.10), C + A(x, 0, z + 0.2)], (3, 13, 3))
    return marks(draw)
