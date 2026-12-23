# -*- coding: utf-8 -*-
"""여광 — 뚜껑을 연 회중시계. 불이 꺼진 뒤에도 바늘만은 한동안 빛난다"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, rot, spline, tube
from props import A, STAND, brass, cutout, hoop, look, marks, red, room
from gear import links


def build():
    look(el=6, az=-6, side=0.74, fill=0.95, ground=False, violet=True)
    br = brass("Case", 0.70, axis=(0.3, 0.2, 1), sep=0.9)
    fc = mat("Face", 0.12, 0.9, axis=(0.3, 0.2, 1), sep=1.0, crease=False)
    lt = mat("Lum", 1.0, 0.8, hatch=False, glow=1.0, line=0.7)
    dk = brass("Dk", 0.38, axis=(0.3, 0.2, 1), hd=False)
    C = A(0.45, 0, 0)
    P = lambda x, y, z: C + STAND @ A(x, y, z)
    lathe("Case", [(0.001, -0.26), (0.90, -0.22), (1.24, -0.08), (1.30, 0.02), (1.28, 0.12), (1.18, 0.17), (1.08, 0.13), (1.05, 0.06)], br, n=160, at=C, R=STAND)
    lathe("Face", [(0.001, 0.06), (1.07, 0.06)], fc, n=120, at=C, R=STAND)
    for i in range(12):                            # 숫자 대신 야광 점
        a = np.radians(30 * i)
        x, y = 0.86 * np.sin(a), 0.86 * np.cos(a)
        if i % 3 == 0:
            cutout("Mk%d" % i, [(-0.05, -0.12), (0.05, -0.12), (0.05, 0.12), (-0.05, 0.12)], 0.02, lt, STAND @ rot((0, 0, 1), -30 * i), at=P(x, y, 0.08), vox=0.009, r=0.005)
        else:
            lathe("Mk%d" % i, [(0.001, 0.02), (0.055, 0.02), (0.055, 0.0)], lt, n=20, at=P(x, y, 0.07), R=STAND)
    vi = red("Hand", hd=False, axis=(0.3, 0.2, 1))
    for nm, g, L, w in (("H", 312, 0.50, 0.10), ("M", 52, 0.76, 0.075)):
        cutout("Hd" + nm, [(-w * 0.4, -0.14), (w * 0.4, -0.14), (w, L * 0.55), (0, L), (-w, L * 0.55)], 0.018, lt if nm == "M" else lt, STAND @ rot((0, 0, 1), -g), at=P(0, 0, 0.11 if nm == "H" else 0.14), vox=0.009, r=0.006)
    lathe("Pin", [(0.10, 0.10), (0.10, 0.19), (0.001, 0.21)], vi, n=30, at=C, R=STAND)
    lathe("Bz", [(1.10, 0.14), (1.13, 0.18), (1.17, 0.18), (1.19, 0.16)], red("Bz"), n=150, at=C, R=STAND)
    lathe("St", [(0.13, 1.24), (0.13, 1.42), (0.22, 1.46), (0.23, 1.62), (0.14, 1.68), (0.001, 1.69)], dk, n=40, at=C)
    hoop("Bow", P(0, 1.72, 0), STAND, 0.27, 0.055, br)
    # 왼쪽으로 젖힌 뚜껑
    M = rot((0, 0, 1), -52) @ STAND
    h = P(-1.28, 0, 0.05)
    c = h + M @ A(-1.24, 0, 0)
    lathe("Lid", [(0.001, -0.10), (0.80, -0.06), (1.16, 0.06), (1.24, 0.14), (1.20, 0.18), (1.10, 0.10), (0.75, -0.01), (0.001, -0.05)], br, n=140, at=c, R=M)
    tube("Hg", np.array([h - A(0, 0, 0.22), h, h + A(0, 0, 0.22)]), 0.075, dk, n=12)
    links("Ch", spline([P(0.12, 1.95, 0), P(0.52, 2.18, 0), P(1.05, 2.05, 0), P(1.42, 1.55, 0), P(1.62, 1.05, 0)], 60), dk, L=0.26, W=0.17, r=0.030)

    def over(O):
        o = px(P(0, 0, 0.2))[0]
    return marks(lambda B: None, over)
