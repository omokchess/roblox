# -*- coding: utf-8 -*-
"""검집 견제 — 다가오지 못하게 길에 뿌린 마름쇠 셋. 어느 쪽으로 굴러도 한 가시가 위로 선다"""
import numpy as np
from lib import ball, mat, rot, spline, tube, unit
from props import A, iron, look, red


def build():
    look(el=17, side=0.72, fill=0.88)
    ir = mat("Iron", 0.46, 0.35, 0.7, hd=True, sep=0.85)
    hub = iron("Hub", 0.32)
    tet = [unit(A(np.sqrt(8 / 9) * np.cos(a), np.sqrt(8 / 9) * np.sin(a), -1 / 3)) for a in np.radians((0, 120, 240))] + [A(0, 0, 1.0)]
    rd = red()
    for i, (x, y, k, g) in enumerate(((-0.85, -0.35, 1.45, 24), (1.10, -0.65, 1.05, 78), (0.75, 1.1, 1.25, -10))):
        C = A(x, y, k * (1 / 3) + 0.02)
        for j, d in enumerate(tet):
            v = rot((0, 0, 1), g) @ d
            b = unit(np.cross(v, A(0.2, 0.3, 1)))
            q = spline([C, C + v * k * 0.35 + b * 0.02 * k, C + v * k * 0.72 + b * 0.035 * k, C + v * k * 1.02], 40)
            tube("Sp%d%d" % (i, j), q, np.interp(np.linspace(0, 1, 40), [0, 0.25, 0.7, 1], [0.20, 0.155, 0.10, 0.004]) * k, ir, n=5, smooth=False)
        ball("Hub%d" % i, C, 0.20 * k, hub, n=16, noise=0.08, seed=i)
        if i == 0:                                 # 큰 것에 맨 붉은 끈
            t = np.linspace(0, 1, 120)
            a = 2 * np.pi * 3 * t
            tube("Tie", np.stack([C[0] + 0.23 * k * np.cos(a), C[1] + 0.23 * k * np.sin(a), C[2] + k * (0.24 + 0.12 * t)], -1), 0.045, rd, n=8)
            e = C + A(0.10, -0.32, 0.42)
            tube("T1", spline([e, e + A(0.22, -0.18, 0.05), e + A(0.42, -0.20, -0.30), e + A(0.70, -0.22, -0.42)], 40), 0.045, rd, n=8)
            tube("T2", spline([e, e + A(-0.12, -0.20, -0.16), e + A(-0.02, -0.26, -0.45), e + A(-0.22, -0.28, -0.72)], 40), 0.045, rd, n=8)
