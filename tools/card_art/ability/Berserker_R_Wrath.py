# -*- coding: utf-8 -*-
"""여세 몰아 — 비탈을 굴러 내리는 쇠테 수레바퀴. 구를수록 빨라진다"""
import numpy as np
from lib import mat, noise3, rock
from props import room, cartwheel, pen, marks, red, iron, STAND, look, cutout, basis, A, wood


def build():
    look(el=8, az=-24, side=0.72, fill=0.93, ground=False)
    oak = wood("Oak", 0.62, hd=True)
    ir = iron("Tyre", 0.26)
    ston = mat("Slope", 0.86, 0.9, axis=(0.35, 1, 0.8), sep=1.1)
    g = np.radians(-20)
    d, n = A(np.cos(g), 0, np.sin(g)), A(-np.sin(g), 0, np.cos(g))
    r = 1.45
    c = A(0.35, 0, 0) + n * r
    cartwheel("W", c, basis(A(0.10, -1, 0.06), A(1, 0, 0)), r, oak, ir, n=10, w=0.17, hub=red("Hub", hd=False))
    a, b = -d * 2.2, d * 2.15
    cutout("Hill", [(a[0], a[2]), (b[0], b[2]), (b[0], b[2] - 0.30), (0.4, -0.85), (a[0], -0.45)], 0.62, ston, STAND, r=0.05, disp=lambda V: 0.05 * noise3(V, 2.2, 3) + 0.03 * noise3(V, 6.0, 5))
    for i, (s, h, q) in enumerate(((-0.75, 0.12, 0.13), (-1.25, 0.40, 0.10), (-1.0, 0.72, 0.07))):
        rock("P%d" % i, d * s + n * h + A(0, -0.4, 0), q, ston, 3 + i)

    room((0, 0, 3.45))

    def draw(B):
        for h, s0, s1, w in ((0.75, -2.6, -1.35, 8), (1.45, -2.75, -1.45, 11), (2.15, -2.45, -1.15, 9)):
            pen(B, [A(0.35, 0, 0) + d * s0 + n * h, A(0.35, 0, 0) + d * (s0 + s1) / 2 + n * h, A(0.35, 0, 0) + d * s1 + n * h], (1, w, w))
    return marks(draw)
