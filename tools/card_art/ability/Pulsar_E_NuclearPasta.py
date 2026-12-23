# -*- coding: utf-8 -*-
"""핵파스타 — 손잡이를 돌려 빽빽한 반죽을 국수 가닥으로 뽑는 국수틀"""
import numpy as np
from lib import ball, lathe, mat, spline, tube, grid
from props import A, STAND, basis, board, cutout, iron, look, marks, red, strip, brass


def build():
    look(el=17, az=-22, side=0.72, fill=0.94, violet=True)
    st = mat("Steel", 0.72, 0.3, 0.7, axis=(1, 0.1, 0.1), sep=0.9)
    dk = iron("Dark", 0.28, axis=(0.2, 0.3, 1))
    ds = mat("Dough", 1.0, 0.9, hd=True, sep=1.15, line=0.8, crease=False)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    side = [(-0.55, 0), (0.62, 0), (0.62, 0.14), (0.42, 0.40), (0.42, 1.75), (0.20, 2.0), (-0.30, 2.0), (-0.48, 1.75), (-0.48, 0.40), (-0.55, 0.14)]
    Y = np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1)
    for s in (-1, 1):
        cutout("Sd%d" % s, side, 0.09, dk, Y, at=(s * 1.05, 0, 0), vox=0.018, r=0.03)
    board("Body", (2.0, 0.72, 0.42), st, at=(0, 0, 0.46), grain=0, r=0.05)
    board("Hood", (2.0, 0.60, 0.30), st, at=(0, 0.08, 1.80), grain=0, r=0.08)
    for z, r in ((1.42, 0.24), (0.96, 0.24)):      # 골이 팬 두 굴림대
        x = np.linspace(-0.95, 0.95, 260)
        lathe("Ro%g" % z, np.stack([r - 0.022 * (np.sin(x * 2 * np.pi * 7) > 0.2), x], -1), st, n=60, at=(0, -0.10, z), R=X)
    # 위로 들어가는 넓은 반죽
    w = np.linspace(-0.82, 0.82, 30)
    c = spline([(0, -0.02, 1.62), (0, 0.02, 2.2), (0, 0.18, 2.75), (0, 0.55, 3.0), (0, 0.98, 2.80)], 50)
    grid("Sheet", c[:, None] + w[None, :, None] * A(1, 0, 0) + A(0, 0, 0.02) * np.sin(w * 6)[None, :, None], ds, hd="u", solid=0.06)
    for i in range(12):                            # 앞으로 늘어지는 국수
        x = -0.80 + 1.6 * i / 11
        e = x * 1.12 + 0.05 * np.sin(i * 2.1)
        L = 0.16 * np.sin(i * 1.7)
        strip("Nd%d" % i, [(x, -0.18, 1.18), (x, -0.52, 1.14), (x * 1.03, -0.80, 0.82), (e, -0.92, 0.36), (e, -1.08, 0.06), (e + 0.05 * np.sin(i), -1.55 - L, 0.05), (e + 0.14 * np.sin(i * 3), -1.95 + L, 0.05)], (1, 0, 0), 0.050, ds, solid=0.05)
    k = A(1.18, -0.10, 1.42)
    tube("Cr", spline([k, k + A(0.35, 0, 0), k + A(0.42, -0.04, 0.10), k + A(0.46, -0.10, 0.85)], 40), 0.065, dk, n=12)
    h = k + A(0.46, -0.10, 0.88)
    lathe("Kn", [(0.001, 0), (0.09, 0.02), (0.14, 0.18), (0.15, 0.40), (0.10, 0.54), (0.001, 0.56)], red("Kn", hd=False, axis=(1, 0, 0)), n=40, at=h, R=X)
    ball("Hub", k + A(0.05, 0, 0), 0.15, dk, n=20)
