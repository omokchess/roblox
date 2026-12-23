# -*- coding: utf-8 -*-
"""유도 — 코일 속으로 떨어지는 막대자석. 이어진 검류계의 바늘이 튄다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube, rot
from props import A, STAND, arcs, basis, board, brass, coil, cutout, iron, look, marks, pen, red, room, wood
from Pulsar_R_Lock import bar


def build():
    look(el=12, side=0.70, fill=0.94, violet=True)
    oak = wood("Base", 0.42)
    cu = mat("Wire", 0.70, 0.35, 0.5, hd=True, sep=0.8, line=0.85)
    dk = iron("N", 0.12, axis=(0.2, 0.3, 1), sep=0.85)
    lt = mat("S", 0.94, 0.35, 0.4, axis=(0.2, 0.3, 1), sep=0.95)
    fc = mat("Face", 1.0, 0.9, axis=(0.3, 0.2, 1), sep=1.25, crease=False)
    ink = mat("Ink", 0.02, 1.0, hatch=False, line=0.4)
    o = A(-0.75, 0, 0)
    board("Base", (3.7, 1.7, 0.20), oak, at=(0.15, 0, 0.10), seed=4)
    for z in (0.28, 1.72):
        lathe("Fl%g" % z, [(0.42, z - 0.07), (0.86, z - 0.07), (0.86, z + 0.07), (0.42, z + 0.07), (0.42, z - 0.07)], oak, n=90, at=o, smooth=False)
    lathe("In", [(0.40, 0.25), (0.40, 1.76)], mat("Hole", 0.03, 1.0, crease=False), n=60, at=o)
    tube("Coil", coil(np.eye(3), o, 0.62, 0.40, 1.60, 10, 700), 0.066, cu, n=8)
    lathe("Bk", [(0.58, 0.3), (0.58, 1.7)], cu, n=60, at=o)
    M = np.stack([A(0, 0, -1), A(0, 1, 0), A(1, 0, 0)], 1)
    bar("Mg", o + A(0, 0, 2.62), M, 1.70, 0.44, 0.44, dk, lt, red("Vi", hd=False, axis=(0, 0, 1)))
    # 검류계
    g = A(1.10, -0.05, 0)
    P = [(-0.72, 0.0), (0.72, 0.0), (0.72, 0.62)] + [(0.72 * np.cos(t), 0.62 + 0.60 * np.sin(t)) for t in np.linspace(0.1, np.pi - 0.1, 20)] + [(-0.72, 0.62)]
    cutout("Gv", P, 0.24, oak, STAND, at=g + A(0, 0, 0.20), vox=0.016, r=0.03)
    Q = [(-0.54, 0.40)] + [(0.56 * np.cos(t), 0.56 + 0.54 * np.sin(t)) for t in np.linspace(np.pi, 0, 24)] + [(0.54, 0.40)]
    cutout("Fc", Q[::-1], 0.02, fc, STAND, at=g + A(0, -0.25, 0.20), vox=0.012)
    c = g + A(0, -0.29, 0.66)
    for i in range(9):
        a = np.radians(25 + 130 * i / 8)
        d = A(np.cos(a), 0, np.sin(a))
        tube("Tk%d" % i, np.array([c + d * 0.42, c + d * 0.50]), 0.014, ink, n=6)
    a = np.radians(42)
    tube("Nd", np.array([c, c + A(np.cos(a), 0, np.sin(a)) * 0.46]), [0.028, 0.010], red("Nd"), n=8)
    ball("Pv", c, 0.075, dk, n=14)
    for s, z in ((-1, 0.40), (1, 1.60)):
        tube("Ld%d" % s, spline([o + A(0.62, -0.1, z), o + A(1.0, -0.2, z * 0.8), g + A(-0.62, -0.3, 0.42 + 0.1 * s), g + A(-0.50 + 0.0 * s, -0.27, 0.36)], 30), 0.030, ink, n=8)

    def draw(B):
        for x, z, L, w in ((-0.42, 3.0, 0.55, 8), (0.42, 3.0, 0.55, 8), (-0.14, 3.60, 0.45, 9), (0.14, 3.60, 0.45, 9)):
            pen(B, [o + A(x, 0, z), o + A(x, 0, z + L / 2), o + A(x, 0, z + L)], (w, w, 1), 14)
        arcs(B, c, A(1, 0, 0), A(0, 0, 1), [(1.02, 20, 50, 9)])
    room(o + A(0, 0, 4.05))
    return marks(draw)
