# -*- coding: utf-8 -*-
"""조석력 — 무거운 추에 끌려 길게 늘어난 용수철 저울. 당기는 힘을 재는 기구"""
import numpy as np
from lib import lathe, mat, spline, tube, ball
from props import A, STAND, board, brass, cutout, hoop, iron, look, marks, pen, red, shaft


def build():
    look(el=6, az=-16, side=0.60, fill=0.95, ground=False)
    br = brass("Plate", 0.84, axis=(0.2, 0.2, 1), sep=1.0)
    st = mat("Spring", 0.80, 0.3, 0.6, hd=True, sep=0.75)
    ir = iron("Weight", 0.36, sep=0.9)
    dk = iron("Dark", 0.24)
    hoop("Ring", A(0, 0, 3.35), STAND, 0.24, 0.055, dk)
    board("Plate", (0.95, 1.55, 0.12), br, STAND, at=(0, 0.12, 2.30), grain=0, r=0.05)
    shaft("Neck", [(0.12, 3.02), (0.10, 3.14), (0.001, 3.16)], dk)
    board("Bridge", (0.62, 0.14, 0.24), dk, STAND, at=(0, 0, 2.96), grain=0)
    for i in range(9):                             # 눈금(글자 없음)
        L = 0.22 if i % 4 == 0 else 0.13
        board("Tk%d" % i, (L, 0.030, 0.03), dk, STAND, at=(0.40 - L / 2, 0.05, 1.68 + 0.145 * i), grain=0, r=0.005)
    t = np.linspace(0, 1, 700)                     # 용수철: 위는 촘촘, 아래는 끌려 벌어졌다
    a = 2 * np.pi * 13 * t
    z = 2.90 - 2.55 * t ** 1.25
    tube("Spring", np.stack([0.21 * np.cos(a) - 0.06, 0.21 * np.sin(a) - 0.14, z], -1), 0.044, st, n=8)
    ptr = 1.80
    cutout("Ptr", [(-0.06, 0.05), (0.34, 0.0), (-0.06, -0.05)], 0.02, red("Ptr", hd=False, axis=(1, 0, 0)), STAND, at=(0.08, -0.16, ptr), r=0.005, vox=0.008)
    tube("Hook", spline([(-0.06, -0.14, 0.36), (-0.06, -0.14, 0.12), (0.10, -0.14, 0.0), (0.12, -0.14, -0.16), (-0.02, -0.14, -0.26), (-0.18, -0.14, -0.18)], 50), 0.052, dk, n=12)
    W = A(-0.03, -0.14, -0.16)
    hoop("Eye", W + A(0, 0, -0.20), np.array([(0, 0, 1), (1, 0, 0), (0, 1, 0)], float), 0.15, 0.052, dk)
    shaft("Wt", [(0.001, -0.34), (0.20, -0.34), (0.24, -0.42), (0.20, -0.50), (0.52, -0.62), (0.74, -0.80), (0.82, -1.10), (0.82, -1.72), (0.76, -1.82), (0.001, -1.82)], ir, at=W, n=110, smooth=0)
    lathe("Bd", [(0.825, -1.42), (0.85, -1.38), (0.85, -1.26), (0.825, -1.22)], red("Band"), n=110, at=W)

    def draw(B):
        for x, z0, z1, w in ((-1.18, -0.55, -1.75, 9), (1.10, -0.55, -1.75, 9), (-1.40, -0.85, -1.45, 6), (1.32, -0.85, -1.45, 6)):
            pen(B, [(x, 0, z0), (x, 0, (z0 + z1) / 2), (x, 0, z1)], (1, w, w))
    return marks(draw)
