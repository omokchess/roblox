# -*- coding: utf-8 -*-
"""녹는점 — 나무판에 단 온도계. 붉은 기둥이 눈금 위까지 올랐다"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, STAND, board, brass, cutout, hoop, look, marks, pen, red, wood


def build():
    look(el=6, az=-14, side=0.62, fill=0.96, ground=False)
    oak = wood("Board", 0.46, axis=(1, 0.2, 0.1))
    fc = mat("Scale", 1.0, 0.9, axis=(0.3, 0.2, 1), sep=1.25, crease=False)
    br = brass("Brass", 0.72)
    ink = mat("Ink", 0.02, 1.0, hatch=False, line=0.4)
    gl = mat("Glass", 1.0, 0.2, axis=(0, 0, 1), sep=1.2, crease=False)
    rd = red("Red", hd=False, axis=(0, 0, 1))
    P = [(-0.66, -1.9), (0.66, -1.9), (0.78, -1.7), (0.66, -1.5), (0.66, 1.35), (0.42, 1.62), (0.30, 1.95), (0, 2.08), (-0.30, 1.95), (-0.42, 1.62), (-0.66, 1.35), (-0.66, -1.5), (-0.78, -1.7)]
    cutout("Board", P, 0.12, oak, STAND, r=0.04, vox=0.018)
    board("Scale", (0.94, 2.55, 0.05), fc, STAND, at=(0, -0.14, 0.12), grain=0)
    for i in range(17):
        z = -0.92 + 0.145 * i
        L = 0.28 if i % 4 == 0 else 0.16
        for s in (-1,):
            tube("Tk%d%d" % (i, s), np.array([(s * 0.42, -0.18, z), (s * (0.42 - L * 1.1), -0.18, z)]), 0.018 if i % 4 == 0 else 0.011, ink, n=6)
    tube("Tube", np.array([(0, -0.26, -1.1), (0, -0.26, 0), (0, -0.26, 1.42)]), 0.10, gl, n=20)
    tube("Col", np.array([(0, -0.32, -1.3), (0, -0.32, 0), (0, -0.32, 0.92)]), 0.062, rd, n=16)
    ball("Bulb", A(0, -0.30, -1.42), 0.24, rd, n=30)
    for z in (-1.02, 1.28):
        board("Cl%g" % z, (0.34, 0.12, 0.10), br, STAND, at=(0, -0.36, z), grain=0)
    lathe("Bs", [(0.32, 0.0), (0.36, 0.08), (0.30, 0.10)], br, n=60, at=(0, -0.14, -1.42), R=STAND)
    hoop("Ring", A(0, 0, 2.24), STAND, 0.17, 0.045, br)

    def draw(B):
        for x, w in ((-1.12, 9), (1.12, 9), (-1.38, 7), (1.38, 7)):
            k = 0.55 if abs(x) < 1.2 else 0.35
            pen(B, [(x, 0, 0.7 - k), (x + 0.10, 0, 0.7 - k / 3), (x - 0.10, 0, 0.7 + k / 3), (x, 0, 0.7 + k)], (1, w, w, 1))
    return marks(draw)
