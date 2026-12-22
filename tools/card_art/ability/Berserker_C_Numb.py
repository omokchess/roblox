# -*- coding: utf-8 -*-
"""무감각 — 얼음 집게에 물려 매달린 얼음덩이. 아무것도 느끼지 않는다"""
import numpy as np
from carve import box, sdf
from gear import links
from lib import lathe, mat, noise3, spline, tube
from props import pen, marks, room, red, iron, look, basis, A, hoop, unit


def build():
    look(el=13, az=-24, side=0.60, fill=0.95, ground=False)
    ice = mat("Ice", 0.97, 0.15, 0.0, axis=(0.5, 0.35, 0.8), sep=1.35, crease=True)
    ir = mat("Tong", 0.34, 0.35, 0.8, hd=True, sep=0.8)
    dk = iron("Piv", 0.24, axis=(0, 1, 0))
    H = A(1.05, 0.78, 0.82)
    cuts = [(A(1, -1, 1), 2.30), (A(-1, -1, 1), 2.42), (A(1, -0.4, -1), 1.62), (A(-1, 0.3, -1), 1.60), (A(1, 1, 0.2), 1.62), (A(-0.3, -1, -1.0), 1.32)]

    def cube(P):
        d = box(P, H, 0.05)
        for n, k in cuts:
            d = np.maximum(d, P @ unit(n) - k / np.linalg.norm(n) * 1.0)
        return d
    sdf("Ice", cube, -H - 0.06, H + 0.06, 0.0155, ice, disp=lambda V: 0.025 * noise3(V, 1.6, 4), smooth=False)
    C = A(0, 0, 1.95)
    for s in (-1, 1):                              # 엇갈린 두 팔
        y = -0.06 * s
        tube("Arm%d" % s, spline([(-s * 0.42, y, 2.72), (-s * 0.30, y, 2.42), (0, y, 1.95), (s * 0.62, y, 1.52), (s * 1.34, y, 0.92), (s * 1.42, y, 0.36), (s * 1.20, y, 0.10), (s * 0.98, y, 0.04)], 100),
             np.interp(np.linspace(0, 1, 100), [0, 0.3, 0.8, 0.93, 1], [0.070, 0.105, 0.095, 0.075, 0.01]), ir, n=16)
        links("Ln%d" % s, [(-s * 0.42, y, 2.80), (-s * 0.10, 0, 3.12)], ir, L=0.26, W=0.18, r=0.035)
    lathe("Piv", [(0.17, -0.16), (0.17, 0.16), (0.10, 0.21), (0.001, 0.22)], dk, n=40, at=C, R=basis(A(0, -1, 0), A(1, 0, 0)))
    hoop("Rg", (0, 0, 3.30), basis(A(0, -1, 0), A(1, 0, 0)), 0.22, 0.055, red())

    def over(O):                                   # 얼음 속 금과 비친 줄
        y = -0.80
        for q, w in (([(-0.72, 0.50), (-0.42, 0.18)], 8), ([(-0.56, 0.56), (-0.14, 0.10)], 6), ([(0.30, -0.18), (0.62, -0.50)], 7), ([(0.46, -0.12), (0.74, -0.40)], 5), ([(-0.30, -0.40), (-0.12, -0.18), (-0.18, 0.02)], 6), ([(-0.12, -0.18), (0.06, -0.22)], 5)):
            pen(O, [(x, y, z) for x, z in q] if len(q) > 2 else [(q[0][0], y, q[0][1]), ((q[0][0] + q[1][0]) / 2, y, (q[0][1] + q[1][1]) / 2), (q[1][0], y, q[1][1])], (1, w, 1))

    def draw(B):                                   # 서린 김
        for x, z, s in ((-0.70, -1.02, -1), (0.0, -1.06, 1), (0.66, -1.02, -1)):
            pen(B, [(x, 0, z), (x + 0.07 * s, 0, z - 0.14), (x - 0.06 * s, 0, z - 0.30), (x + 0.03 * s, 0, z - 0.44)], (1, 7, 7, 1))
    room((0, 0, -1.55))
    return marks(draw, over)
