# -*- coding: utf-8 -*-
"""후렴 — 대롱 넷이 달린 풍경. 바람이 불 때마다 같은 소리가 돌아온다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, tube
from props import pen, marks, red, STAND, look, strip, basis, A, wood, hoop, rot


def build():
    look(el=8, side=0.56, fill=0.95, ground=False)
    pi = mat("Tube", 0.86, 0.28, 0.6, axis=(0, 0.1, 1), sep=0.9)
    oak = wood("Oak", 0.42, axis=(0, 0, 1))
    cd = mat("Cd", 0.22, 0.8, hd=True, sep=0.8, line=0.6)
    rd = red()
    ink = black("In", 0.5)
    Z = 3.2
    lathe("Top", [(0.001, Z + 0.30), (0.30, Z + 0.28), (0.95, Z + 0.10), (1.10, Z + 0.02), (1.10, Z - 0.10), (0.001, Z - 0.10)], oak, n=120)
    hoop("Rg", (0, 0, Z + 1.05), STAND, 0.17, 0.048, pi)
    for k in range(3):
        a = np.radians(210 + 120 * k)
        tube("Hc%d" % k, np.array([(0.85 * np.cos(a), 0.85 * np.sin(a), Z + 0.10), (0, 0, Z + 0.88)]), 0.028, cd, n=8)
    for i, (x, y, L, g) in enumerate(((-0.86, -0.28, 2.45, 5), (-0.30, -0.72, 2.10, 2), (0.34, -0.70, 1.78, -3), (0.88, -0.22, 1.48, -7))):
        d = rot((0, 1, 0), g) @ A(0, 0, -1)
        p = A(x, y, Z - 0.08)
        t = p + d * 0.36
        for s in (-1, 1):
            tube("Tc%d%d" % (i, s), np.array([p, t + A(s * 0.10, 0, -0.10)]), 0.020, cd, n=6)
        R = basis(d, A(0, -1, 0))
        lathe("Tb%d" % i, [(0.10, 0), (0.155, 0), (0.155, L), (0.10, L), (0.10, L - 0.3)], pi, n=50, at=t, R=R)
        ball("Ho%d" % i, t + d * 0.14 + A(0, -0.145, 0), 0.036, ink, 10)
    tube("Cl", np.array([(0, 0, Z - 0.1), (0.05, -0.1, 0.55)]), 0.022, cd, n=6)
    lathe("Ds", [(0.001, 0.09), (0.40, 0.08), (0.44, 0), (0.40, -0.08), (0.001, -0.09)], oak, n=80, at=(0.02, -0.12, 1.72))
    q = A(0.05, -0.1, 0.60)                        # 바람을 받는 붉은 깃
    strip("Sl", [q, q + A(0.10, -0.05, -0.35), q + A(0.34, 0.02, -0.72), q + A(0.46, -0.04, -1.12)], (1, 0, 0.35), [0.07, 0.22, 0.24, 0.20], rd, solid=0.02, fork=0.20)

    def draw(B):
        for z, x0, x1, w in ((2.05, -2.05, -1.35, 9), (1.70, -2.15, -1.25, 9), (1.35, -1.95, -1.30, 7), (1.75, 1.42, 1.95, 8), (1.42, 1.36, 1.80, 7)):
            pen(B, [(x0, 0, z), ((x0 + x1) / 2, 0, z + 0.10), (x1, 0, z - 0.02)], (1, w, w))
    return marks(draw)
