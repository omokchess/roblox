# -*- coding: utf-8 -*-
"""반동 제어 — 튀는 힘을 삼키는 용수철 완충기"""
import numpy as np
from lib import lathe, mat, tube, unit
from props import A, basis, coil, hoop, iron, look, marks, pen, red, room


def build():
    look(el=7, side=0.70, fill=0.95, ground=False, violet=True)
    d = unit(A(0.60, 0, 0.80))
    R = basis(d, A(0, -1, 0))
    O = A(0, 0, 0)
    st = mat("Rod", 0.96, 0.2, 0.6, axis=d, sep=0.95)
    bd = iron("Body", 0.34, axis=d, sep=0.9)
    sp = red("Spring", tone=0.55)
    dk = iron("Dk", 0.22, axis=(0, 1, 0))
    k = lambda nm, p, m, n=90: lathe(nm, p, m, n=n, at=O, R=R)
    k("Cyl", [(0.001, -1.75), (0.34, -1.75), (0.36, -1.70), (0.36, 0.12), (0.30, 0.18), (0.12, 0.20)], bd)
    k("Seat", [(0.36, -1.28), (0.72, -1.26), (0.76, -1.18), (0.72, -1.08), (0.36, -1.06)], dk)
    for z in (-0.95, -0.80):
        k("Tr%g" % z, [(0.36, z - 0.04), (0.40, z), (0.36, z + 0.04)], dk)
    k("Rod", [(0.12, 0.1), (0.12, 1.75), (0.001, 1.75)], st, 40)
    k("Top", [(0.12, 1.40), (0.68, 1.42), (0.74, 1.50), (0.70, 1.60), (0.30, 1.70), (0.001, 1.74)], dk)
    n = 900
    t = np.linspace(0, 1, n)
    g = 2 * np.pi * 7.2 * t
    z = -1.02 + 2.40 * (t + 0.035 * np.sin(2 * np.pi * t))
    tube("Spring", np.stack([0.58 * np.cos(g), 0.58 * np.sin(g), z], -1) @ R.T + O, 0.085, mat("Coil", 0.86, 0.3, 0.5, hd=True, sep=0.8), n=10)
    k("Vi", [(0.70, 1.60), (0.745, 1.56), (0.745, 1.46), (0.70, 1.42)], red())
    k("Vj", [(0.365, -1.55), (0.40, -1.53), (0.40, -1.38), (0.365, -1.36)], red("Vj"))
    M = np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1)
    for s, zz in ((-1, -2.0), (1, 1.98)):          # 양 끝의 고리눈
        lathe("Ey%d" % s, [(0.15, -0.20), (0.32, -0.20), (0.32, 0.20), (0.15, 0.20), (0.15, -0.20)], dk, n=60, at=O + d * zz, R=M, smooth=False)
    m = A(-d[2], 0, d[0])
    top = O + d * 2.42
    room(top + d * 0.55)

    def draw(B):
        for h, L, w in ((-0.36, 0.38, 10), (0.0, 0.52, 12), (0.36, 0.38, 10)):   # 내리눌리는 힘
            pen(B, [top + m * h + d * L, top + m * h + d * L * 0.5, top + m * h], (1, w, w), 14)
        for z0, r in ((0.72, 0.95), (-0.35, 0.95)):
            for s in (-1, 1):
                p = O + d * z0 + m * s * r
                pen(B, [p + d * 0.24, p + m * s * 0.09, p - d * 0.24], (1, 10, 1), 16)
    return marks(draw)
