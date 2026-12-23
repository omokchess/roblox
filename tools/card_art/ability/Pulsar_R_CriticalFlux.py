# -*- coding: utf-8 -*-
"""임계 자속 — 쇠고리에 매단 전자석이 커다란 쇳덩이를 들어 올린다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, STAND, board, coil, hoop, iron, look, marks, pen, red, room


def build():
    look(el=8, az=-14, side=0.64, fill=0.95, ground=False, violet=True)
    ir = iron("Core", 0.34, hd=True)
    cu = mat("Wire", 0.80, 0.35, 0.5, hd=True, sep=0.8, line=0.8)
    dk = iron("Flange", 0.22, axis=(0, 0, 1))
    blk = mat("Block", 0.46, 0.6, 0.4, axis=(0.2, 0.3, 1), sep=0.95)
    x0 = 0.72
    tube("Core", spline([(-x0, 0, 1.0), (-x0, 0, 1.9), (-x0, 0, 2.6), (-0.52, 0, 3.05), (0, 0, 3.22), (0.52, 0, 3.05), (x0, 0, 2.6), (x0, 0, 1.9), (x0, 0, 1.0)], 120), 0.30, ir, n=30)
    for s in (-1, 1):
        for z in (1.28, 2.50):
            lathe("Fl%d%g" % (s, z), [(0.30, z - 0.05), (0.60, z - 0.05), (0.60, z + 0.05), (0.30, z + 0.05)], dk, n=70, at=(s * x0, 0, 0))
        tube("Cl%d" % s, coil(np.eye(3), (s * x0, 0, 0), 0.47, 1.40, 2.38, 9, 500), 0.062, cu, n=8)
        lathe("In%d" % s, [(0.44, 1.3), (0.44, 2.46)], cu, n=50, at=(s * x0, 0, 0))
        tube("Ld%d" % s, spline([(s * (x0 + 0.45), -0.12, 2.40), (s * 1.42, -0.2, 2.75), (s * 1.30, -0.1, 3.30), (s * 1.55, 0, 3.80)], 40), 0.050, red("Ld%d" % s), n=10)
    hoop("Eye", A(0, 0, 3.66), STAND, 0.22, 0.075, dk)
    tube("Hk", spline([(0, 0, 4.6), (0, 0, 4.25), (0.20, 0, 4.0), (0.20, 0, 3.72), (0, 0, 3.58), (-0.20, 0, 3.70), (-0.20, 0, 3.86)], 50), 0.070, dk, n=14)
    board("Plate", (2.6, 0.9, 0.26), dk, at=(0, 0, 0.86), grain=0, r=0.04)
    board("Block", (2.2, 1.0, 1.15), blk, at=(0, 0, 0.12), grain=0, r=0.10)
    for x in (-0.8, 0.8):
        ball("Bt%g" % x, A(x, -0.46, 0.86), 0.09, cu, n=14)

    def draw(B):
        for x, z0, z1, w in ((-0.85, -0.68, -1.10, 9), (-0.28, -0.68, -1.25, 10), (0.28, -0.68, -1.25, 10), (0.85, -0.68, -1.10, 9)):
            pen(B, [(x, 0, z0), (x, 0, (z0 + z1) / 2), (x, 0, z1)], (w, w, 1), 16)
    room((0, 0, -1.25))
    return marks(draw)
