# -*- coding: utf-8 -*-
"""아첼레란도 — 손잡이를 돌릴수록 빨라지는 거리 오르간"""
import numpy as np
from gear import black
from lib import lathe, mat, tube
from props import cartwheel, marks, arcs, red, iron, STAND, look, cutout, board, beam, basis, A, wood


def build():
    look(el=12, az=-24, side=0.70, fill=0.94)
    oak = wood("Oak", 0.48, axis=(0.1, 0.2, 1), sep=0.95)
    dk = wood("Dk", 0.28, axis=(0.1, 0.2, 1), sep=0.85)
    pi = mat("Pipe", 0.88, 0.3, 0.5, axis=(0, 0, 1), sep=0.9)
    ink = black("In", 0.5)
    ir = iron("Tyre", 0.26)
    Z0, W, D, H = 1.15, 2.5, 1.35, 1.75
    board("Box", (W, D, H), oak, at=(0, 0, Z0 + H / 2), grain=0.0, r=0.03)
    for z, k in ((Z0 + 0.02, 0.14), (Z0 + H, 0.16)):
        board("Mo%g" % z, (W + k, D + k, 0.13), dk, at=(0, 0, z), grain=0.0, r=0.03)
    board("Top", (W - 0.5, D - 0.35, 0.14), dk, at=(0, 0, Z0 + H + 0.12), grain=0.0, r=0.03)
    y = -D / 2 - 0.01
    arch = [(-0.98, 0.30), (0.98, 0.30), (0.98, 0.98)] + [(0.98 * np.cos(a), 0.98 + 0.50 * np.sin(a)) for a in np.linspace(0, np.pi, 24)[1:-1]] + [(-0.98, 0.98)]
    cutout("Win", arch, 0.015, ink, STAND, at=(0, y, Z0), r=0.004)
    tube("WinR", np.array([(q[0], y - 0.02, Z0 + q[1]) for q in arch]), 0.050, red("WinR"), closed=True, n=10)
    for i in range(9):                             # 앞창의 관들
        x = -0.80 + 0.20 * i
        h = 1.02 + 0.32 * (1 - (abs(i - 4) / 4) ** 1.6)
        lathe("Pp%d" % i, [(0.03, 0.34), (0.085, 0.52), (0.085, h), (0.06, h)], pi, n=30, at=(x, y - 0.08, Z0))
        board("Mt%d" % i, (0.09, 0.03, 0.06), ink, at=(x, y - 0.165, Z0 + 0.60), grain=0.0)
    for s in (-1, 1):                              # 바퀴와 손수레
        cartwheel("W%d" % s, A(0.25, s * (D / 2 + 0.24), 0.80), basis(A(0, -1, 0), A(1, 0, 0)), 0.80, oak, ir, n=8, w=0.075)
        beam("Sh%d" % s, A(-1.25, s * 0.55, 1.02), A(2.35, s * 0.55, 1.18), (0.13, 0.13), dk)
    tube("Ax", np.array([(0.25, -D / 2 - 0.3, 0.80), (0.25, D / 2 + 0.3, 0.80)]), 0.07, ir, n=12)
    beam("Pr", A(-1.05, 0, 1.05), A(-1.10, 0, 0), (0.15, 0.15), dk)
    k = A(-W / 2 - 0.02, -0.10, Z0 + 0.92)         # 옆 손잡이
    tube("Ck", np.array([k, k + A(-0.22, 0, 0)]), 0.065, ir, n=12)
    tube("Ca", np.array([k + A(-0.20, 0, 0), k + A(-0.22, -0.30, 0.42)]), 0.060, ir, n=12)
    tube("Cg", np.array([k + A(-0.16, -0.30, 0.42), k + A(-0.60, -0.30, 0.42)]), 0.095, red("Cg"), n=16)

    def draw(B):
        c = k + A(-0.25, 0, 0)
        arcs(B, c, A(0, -1, 0), A(0, 0, 1), [(0.86, 70, 160, 9), (0.86, 175, 260, 8), (1.08, 80, 140, 7)])
    return marks(draw)
