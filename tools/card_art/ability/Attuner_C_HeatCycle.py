# -*- coding: utf-8 -*-
"""열 순환 — 촛불 열기로 날개가 도는 바람개비 탑. 오른 열이 별들을 돌린다"""
import numpy as np
from lib import ball, lathe, mat, rot, tube
from props import A, STAND, arcs, board, cutout, look, marks, pen, red, room, shaft, wood
from stars import flame, flat_star


def build():
    look(el=15, side=0.68, fill=0.95)
    oak = wood("Oak", 0.44, axis=(0, 0, 1))
    pl = wood("Blade", 0.72, axis=(0.3, 1, 0.3), sep=0.9)
    wax = mat("Wax", 0.96, 0.8, sep=0.95)
    st = wood("Star", 0.66, axis=(0.3, 0.2, 1))
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.0)
    lathe("Base", [(0.001, 0), (1.45, 0), (1.50, 0.06), (1.46, 0.20), (1.30, 0.24), (0.001, 0.24)], oak, n=130)
    lathe("Bd", [(1.475, 0.07), (1.515, 0.09), (1.505, 0.17), (1.465, 0.18)], red(), n=130)
    tube("Ax", np.array([(0, 0, 0.2), (0, 0, 1.8), (0, 0, 3.35)]), 0.055, oak, n=14)
    lathe("Disc", [(0.001, 1.42), (0.78, 1.42), (0.82, 1.47), (0.78, 1.54), (0.001, 1.54)], oak, n=90)
    for i, g in enumerate((195, 270, 345, 60, 130)):   # 판 위에 선 별
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        flat_star("St%d" % i, d * 0.58 + A(0, 0, 1.83), 0.31, st, rot((0, 0, 1), (g - 270) * 0.3) @ STAND, half=0.05)
    for i, g in enumerate((205, 262, 335, 50, 125)):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        c = d * 1.14 + A(0, 0, 0.24)
        lathe("Cp%d" % i, [(0.12, 0), (0.17, 0.02), (0.17, 0.13), (0.12, 0.14)], oak, n=30, at=c)
        lathe("Wx%d" % i, [(0.11, 0.05), (0.11, 0.58), (0.08, 0.61), (0.001, 0.60)], wax, n=30, at=c)
        flame("Fl%d" % i, c + A(0, 0, 0.62), 0.42, 0.10, fl, None, 0.03)
    H = A(0, 0, 3.22)
    shaft("Hub", [(0.001, -0.12), (0.20, -0.12), (0.24, -0.04), (0.24, 0.06), (0.16, 0.14), (0.07, 0.22), (0.09, 0.30), (0.001, 0.36)], oak, at=H, n=50, smooth=0)
    for k in range(10):                            # 비스듬한 날개
        M = rot((0, 0, 1), 36 * k + 9) @ rot((1, 0, 0), 27)
        cutout("Bl%d" % k, [(0.18, -0.05), (0.60, -0.17), (1.50, -0.26), (1.56, 0.0), (1.50, 0.26), (0.60, 0.17), (0.18, 0.05)], 0.025, pl, M, at=H, r=0.01, vox=0.013)
    room(H + A(0, 0, 0.72))

    def draw(B):
        arcs(B, H + A(0, 0, 0.05), A(1, 0, 0), A(0, 0.95, 0.10), [(1.80, 200, 246, 9), (1.80, 294, 340, 9)])
        for x in (-0.42, 0.42):
            pen(B, [(x, 0, 2.28), (x + 0.07, 0, 2.46), (x - 0.06, 0, 2.66), (x + 0.02, 0, 2.84)], (1, 8, 8, 1))
    return marks(draw)
