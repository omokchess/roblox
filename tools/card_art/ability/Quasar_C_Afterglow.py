# -*- coding: utf-8 -*-
"""여운 — 불길이 잦아든 뒤에도 문틈으로 온기가 비치는 배불뚝이 난로"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from gear import px, rays
from props import A, basis, board, brass, iron, look, marks, oval, pen, red, STAND, cutout


def build():
    look(el=10, side=0.62, fill=0.95)
    ir = iron("Stove", 0.36, sep=0.95)
    dk = iron("Dark", 0.22)
    br = brass("Trim", 0.76)
    ink = mat("In", 0.02, 1.0, axis=(0, 0, 1), crease=False)
    lathe("Foot", [(0.001, 0.42), (0.95, 0.42), (1.02, 0.48), (0.98, 0.58), (0.72, 0.66), (0.66, 0.78)], dk, n=120)
    lathe("Belly", [(0.66, 0.78), (0.98, 1.02), (1.16, 1.42), (1.10, 1.86), (0.84, 2.20), (0.70, 2.32)], ir, n=150, smooth_prof=70)
    lathe("Waist", [(1.14, 1.30), (1.22, 1.35), (1.22, 1.45), (1.14, 1.50)], br, n=140)
    lathe("Top", [(0.68, 2.30), (0.92, 2.36), (0.96, 2.44), (0.90, 2.52), (0.40, 2.58), (0.30, 2.64)], dk, n=110)
    lathe("Pipe", [(0.27, 2.60), (0.27, 3.55), (0.32, 3.58), (0.32, 3.66), (0.27, 3.68), (0.27, 4.05), (0.24, 4.05), (0.24, 3.9)], ir, n=60)
    for i, g in enumerate((222, 318, 90)):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        tube("Leg%d" % i, spline([d * 0.72 + A(0, 0, 0.52), d * 1.05 + A(0, 0, 0.36), d * 0.98 + A(0, 0, 0.16), d * 1.18 + A(0, 0, 0.04)], 30), np.linspace(0.14, 0.08, 30), dk, n=14)
    # 문: 반원 창 셋 뚫린 앞문, 안에 붉은 잉걸
    F = lambda x, z, y: A(x, y, z)
    cutout("Door", [(-0.46, -0.42), (0.46, -0.42), (0.50, 0.10), (0.34, 0.42), (0, 0.54), (-0.34, 0.42), (-0.50, 0.10)], 0.07, dk, STAND, at=(0, -1.16, 1.40), r=0.03, vox=0.012,
           holes=[[(x - 0.09, -0.28), (x + 0.09, -0.28), (x + 0.09, h), (x, h + 0.10), (x - 0.09, h)] for x, h in ((-0.27, 0.14), (0, 0.24), (0.27, 0.14))])
    board("Glow", (0.86, 0.03, 0.80), red("Glow", hd=False, axis=(0.1, 0.2, 1)), at=(0, -1.145, 1.40), grain=0)
    ball("Kn", A(0.60, -1.22, 1.42), 0.09, br, n=14)
    for z in (1.14, 1.66):
        ball("Hg%g" % z, A(-0.55, -1.16, z), 0.075, br, n=12)

    def draw(B):
        for s in (-1, 1):                          # 둘레로 번지는 온기: 물결 획
            for x, z0, z1, w in ((1.45, 1.05, 2.05, 9), (1.70, 1.25, 1.90, 7)):
                z = np.linspace(z0, z1, 24)
                pen(B, np.stack([s * (x + 0.05 * np.sin((z - z0) * 11)), 0 * z, z], -1), (1, w, w, 1))
    return marks(draw)
