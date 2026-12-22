# -*- coding: utf-8 -*-
"""끓어오름 — 삼발이에 건 가마솥. 넘치기 직전, 뚜껑이 들썩인다"""
import numpy as np
from bloom import tongue
from gear import links
from lib import ball, lathe, mat, spline, tube
from props import pen, marks, red, iron, rope, look, A, wood, rot


def build():
    look(el=11, side=0.66, fill=0.95)
    ir = iron("Pot", 0.40)
    dk = iron("Dk", 0.24, hd=True)
    pole = wood("Pole", 0.60, hd=True)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.2)
    fr = mat("Fr", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    lg = wood("Log", 0.44, hd=True)
    bub = mat("Bub", 1.0, 0.4, sep=1.0, line=0.8)
    T = A(0, 0, 3.75)
    for i, g in enumerate((205, 335, 90)):
        t = np.radians(g)
        q = A(np.cos(t), np.sin(t), 0)
        tube("P%d" % i, np.linspace(q * 1.62, T - q * 0.16 + A(0, 0, 0.12), 24), 0.072, pole, n=14)
    t = np.linspace(0, 2 * np.pi * 3, 120)
    rope("Lash", np.stack([0.17 * np.cos(t), 0.17 * np.sin(t), T[2] - 0.18 + 0.24 * t / t[-1]], -1), 0.052, red())
    Z = 0.86
    lathe("Pot", [(0.001, Z), (0.45, Z + 0.04), (0.86, Z + 0.32), (1.00, Z + 0.72), (0.92, Z + 1.08), (0.80, Z + 1.22), (0.86, Z + 1.28), (0.88, Z + 1.36), (0.78, Z + 1.37)], ir, n=140)
    lathe("PotIn", [(0.80, Z + 1.30), (0.001, Z + 1.28)], bub, n=80)
    for i, (x, y, r) in enumerate(((-0.52, -0.42, 0.17), (-0.22, -0.62, 0.21), (0.16, -0.66, 0.19), (0.46, -0.48, 0.20), (0.68, -0.18, 0.13), (-0.72, -0.15, 0.13))):       # 부글거리는 거품
        ball("Bb%d" % i, (x, y, Z + 1.36), r, bub, 20)
    R = rot((0, 1, 0), -13) @ rot((1, 0, 0), 6)    # 들린 뚜껑
    lathe("Lid", [(0.88, 0), (0.90, 0.05), (0.80, 0.14), (0.42, 0.27), (0.12, 0.31), (0.07, 0.36), (0.12, 0.44), (0.10, 0.52), (0.001, 0.54)], ir, n=130, at=(0.05, 0, Z + 1.68), R=R)
    lathe("LidIn", [(0.86, 0.0), (0.001, 0.02)], dk, n=90, at=(0.05, 0, Z + 1.67), R=R)
    h = spline([(-0.90, 0, Z + 1.18), (-1.06, 0, Z + 1.62), (-0.66, 0, Z + 2.30), (0, 0, Z + 2.50), (0.66, 0, Z + 2.30), (1.06, 0, Z + 1.62), (0.90, 0, Z + 1.18)], 100)
    tube("Hn", h, 0.045, dk, n=12)
    links("Ch", [(0, 0, Z + 2.55), (0, 0, T[2] - 0.05)], mat("Ch", 0.6, 0.3, 0.7, hd=True, sep=0.7), L=0.22, W=0.15, r=0.028)
    for i, (p, q) in enumerate(((A(-0.95, -0.55, 0.12), A(0.65, 0.25, 0.12)), (A(0.98, -0.55, 0.12), A(-0.65, 0.25, 0.26)))):
        tube("Lg%d" % i, np.linspace(p, q, 12), 0.12, lg, n=14)
    for i, (x, h_, b, w) in enumerate(((-0.62, 0.50, -0.14, 0.15), (-0.26, 0.72, 0.10, 0.19), (0.12, 0.62, -0.08, 0.18), (0.48, 0.66, 0.12, 0.17), (0.78, 0.42, 0.14, 0.12))):
        tongue("Fl%d" % i, [(x, -0.62, 0.14), (x - b * 0.6, -0.66, 0.14 + h_ * 0.45), (x + b * 0.5, -0.66, 0.14 + h_)], [0.06, w, 0.004], fr if i in (1, 3) else fl)

    def draw(B):
        for s, x, z, k in ((-1, -1.18, 2.35, 1.0), (1, 1.22, 2.45, 1.0), (-1, -1.50, 2.45, 0.7), (1, 1.52, 2.55, 0.7)):
            pen(B, [(x, 0, z), (x + s * 0.10, 0, z + 0.22 * k), (x - s * 0.06, 0, z + 0.48 * k), (x + s * 0.08, 0, z + 0.74 * k)], (1, 8, 5, 8, 1))
    return marks(draw)
