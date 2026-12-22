# -*- coding: utf-8 -*-
"""조수 간만 — 달 얼굴판이 도는 추시계. 추는 한쪽 끝에 닿으면 곧바로 되돌아온다"""
import numpy as np
from lib import lathe, mat, rot, tube
from props import A, STAND, arcs, basis, board, brass, cutout, look, marks, red, wood


def build():
    look(el=6, az=-14, side=0.62, fill=0.95, ground=False)
    oak = wood("Case", 0.42, axis=(0.3, 0.3, 1))
    fc = mat("Face", 1.0, 0.9, axis=(0.2, 0.2, 1), sep=1.2, crease=False)
    br = brass("Brass", 0.72, axis=(0, 1, 0), sep=0.85)
    ink = mat("Ink", 0.03, 1.0, axis=(0.2, 0.2, 1), line=0.6, crease=False)
    rod = brass("Rod", 0.55, hd=True)
    C = A(0, 0, 2.2)
    k = [(-1.05, -1.0), (1.05, -1.0), (1.22, -0.75), (1.22, 0.62), (0.72, 1.18), (0.30, 1.36), (0, 1.75), (-0.30, 1.36), (-0.72, 1.18), (-1.22, 0.62), (-1.22, -0.75)]
    cutout("Case", k, 0.42, oak, STAND, at=C, r=0.05, vox=0.022)
    board("Sill", (2.75, 0.98, 0.16), oak, at=C + A(0, 0, -1.05), seed=2)
    R = basis(A(0, -1, 0), A(1, 0, 0))
    lathe("Bez", [(0.88, 0.40), (1.0, 0.42), (1.02, 0.50), (0.94, 0.54), (0.86, 0.48)], br, n=130, at=C, R=R)
    lathe("Face", [(0.001, 0.44), (0.90, 0.44)], fc, n=100, at=C, R=R)
    F = lambda x, z, d=0.47: C + A(x, -d, z)
    for i in range(12):
        a = np.radians(30 * i)
        q = A(np.sin(a), 0, np.cos(a))
        tube("Tk%d" % i, np.array([F(0, 0) + q * 0.72, F(0, 0) + q * 0.83]), 0.026 if i % 3 == 0 else 0.015, ink, n=6)
    # 바늘 대신 글자판 한가운데의 붉은 초승달(물때 시계)
    o, n = np.radians(np.linspace(50, 310, 60)), np.radians(np.linspace(296, 64, 60))
    moon = [(0.50 * np.cos(t), 0.50 * np.sin(t)) for t in o] + [(0.17 + 0.42 * np.cos(t), 0.42 * np.sin(t)) for t in n]
    cutout("Moon", moon, 0.03, red("Moon", hd=False, axis=(0.3, 0.2, 1)), STAND @ rot((0, 0, 1), -20), at=F(0, 0, 0.47), r=0.01, vox=0.009)
    # 흔들려 한쪽으로 간 추
    P = C + A(0, -0.12, -1.05)
    a = np.radians(24)
    d = A(np.sin(a), 0, -np.cos(a))
    tube("Rod", np.linspace(P, P + d * 1.62, 10), 0.040, rod, n=10)
    b = P + d * 1.78
    lathe("Bob", [(0.001, 0.13), (0.24, 0.11), (0.38, 0.05), (0.42, 0), (0.38, -0.05), (0.001, -0.12)], br, n=80, at=b, R=R)

    def draw(B):
        arcs(B, P, A(1, 0, 0), A(0, 0, 1), [(1.78, 243, 278, 9), (2.02, 244, 270, 7), (1.55, 246, 270, 7)])
        for g in (246,):                           # 반대쪽 끝의 옅은 자취
            c = P + 1.78 * A(np.cos(np.radians(g - 6)), 0, np.sin(np.radians(g - 6)))
            arcs(B, c, A(1, 0, 0), A(0, 0, 1), [(0.40, k * 45, k * 45 + 26, 6) for k in range(8)])
    return marks(draw)
