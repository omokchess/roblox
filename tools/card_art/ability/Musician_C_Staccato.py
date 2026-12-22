# -*- coding: utf-8 -*-
"""스타카토 — 구멍이 톡톡 뚫린 자동 피아노 두루마리. 구멍마다 소리가 짧게 끊긴다"""
import numpy as np
from gear import black
from lib import grid, lathe, tube
from props import red, iron, STAND, look, cutout, oval, beam, basis, A, wood, paper


def build():
    look(el=9, az=-18, side=0.60, fill=0.95)
    pp = paper("Pp", 0.97, axis=(0, 1, 0.3), sep=1.3)
    ink = black("Ho", 0.4)
    oak = wood("Oak", 0.44, axis=(0.2, 0.3, 1))
    ir = iron("Ir", 0.30, axis=(1, 0, 0))
    X = basis(A(1, 0, 0), A(0, 0, 1))
    W = 1.12
    for z, r in ((3.35, 0.36), (0.62, 0.27)):      # 위아래 굴대
        lathe("Rl%g" % z, [(0.001, -W), (r, -W), (r, W), (0.001, W)], pp, n=90, at=(0, 0, z), R=X, smooth=False)
        for s in (-1, 1):
            lathe("Fl%g%d" % (z, s), [(0.001, s * W - 0.05), (0.46, s * W - 0.05), (0.46, s * W + 0.05), (0.001, s * W + 0.05)], red("Fl", hd=False, axis=(1, 0, 0)), n=80, at=(0, 0, z), R=X, smooth=False)
        lathe("Ax%g" % z, [(0.001, -1.62), (0.09, -1.62), (0.09, 1.62), (0.001, 1.62)], ir, n=24, at=(0, 0, z), R=X)
    z = np.linspace(3.35, 0.62, 80)
    y = np.interp(z, [0.62, 0.9, 3.0, 3.35], [-0.28, -0.29, -0.36, -0.37])
    grid("Sheet", np.stack([np.repeat(np.array([[-W + 0.07, W - 0.07]]), 80, 0), np.repeat(y[:, None], 2, 1), np.repeat(z[:, None], 2, 1)], -1), pp, solid=0.01)
    holes = ((-0.82, 2.72, 1), (-0.60, 2.50, 1), (-0.38, 2.28, 1), (-0.16, 2.72, 1), (0.06, 2.50, 1), (0.28, 2.72, 1), (0.50, 2.28, 1), (0.72, 2.50, 1), (-0.82, 2.02, 1), (-0.38, 1.80, 1), (-0.60, 1.58, 1), (0.06, 2.02, 1), (-0.16, 1.80, 1), (0.28, 1.58, 1), (0.72, 1.80, 1), (0.50, 1.36, 1),
             (-0.82, 1.14, 1), (-0.38, 1.36, 1), (-0.16, 1.14, 1), (0.06, 1.36, 1), (0.72, 1.14, 1), (0.28, 2.05, 1))
    for i, (x, h, k) in enumerate(holes):
        cutout("H%d" % i, oval((0, 0), 0.066, 0.082, n=20), 0.008, ink, STAND, at=(x, np.interp(h, z[::-1], y[::-1]) - 0.014, h), r=0.002)
    for s in (-1, 1):                              # 틀
        beam("Ps%d" % s, A(s * 1.50, 0.02, 0), A(s * 1.50, 0.02, 3.95), (0.22, 0.24), oak)
        beam("Bs%d" % s, A(s * 1.50, -0.70, 0.09), A(s * 1.50, 0.70, 0.09), (0.28, 0.18), oak, face=(0, 0, 1))
    beam("Tp", A(-1.72, 0.02, 3.98), A(1.72, 0.02, 3.98), (0.20, 0.28), oak)
    k = A(1.66, 0, 0.62)                           # 손잡이
    tube("Ck", np.array([k, k + A(0.16, 0, 0), k + A(0.16, -0.12, 0.42)]), 0.055, ir, n=12)
    tube("Cg", np.array([k + A(0.12, -0.12, 0.42), k + A(0.48, -0.12, 0.42)]), 0.085, oak, n=14)
