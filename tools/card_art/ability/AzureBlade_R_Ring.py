# -*- coding: utf-8 -*-
"""칼집 울림 — 나무틀에 붉은 끈으로 매단 징, 막 친 채가 곁에 기대 있다. 울림이 둥글게 퍼진다"""
import numpy as np
from lib import ball, lathe, mat, tube, unit
from props import A, arcs, basis, beam, brass, look, marks, red, wood


def build():
    look(el=10, az=14, side=0.70, fill=0.92)
    oak = wood("Oak", 0.36, axis=(0.2, 0.3, 1), sep=0.9)
    br = brass("Gong", 0.70, axis=(0, 1, 0), sep=0.95)
    cloth = mat("Head", 0.88, 0.9, axis=(0, 0, 1), sep=0.9)
    pale = wood("Stick", 0.6, hd=True)
    C = A(0, 0, 1.95)
    R = basis(A(0, -1, 0), A(1, 0, 0))
    lathe("Gong", [(0.001, 0.20), (0.16, 0.20), (0.26, 0.17), (0.34, 0.08), (0.42, 0.05), (0.98, 0.07), (1.10, 0.05), (1.18, -0.04), (1.20, -0.24)], br, n=150, at=C, R=R)
    for r in (0.60, 0.86):
        lathe("Ln%g" % r, [(r - 0.02, 0.055), (r, 0.085), (r + 0.02, 0.055)], br, n=130, at=C, R=R)
    for s in (-1, 1):
        beam("Post%d" % s, A(s * 1.58, 0, 0), A(s * 1.58, 0, 3.55), (0.20, 0.22), oak)
        beam("Foot%d" % s, A(s * 1.58, -0.75, 0.10), A(s * 1.58, 0.75, 0.10), (0.24, 0.2), oak, face=(0, 0, 1))
    beam("Top", A(-2.0, 0, 3.42), A(2.0, 0, 3.42), (0.24, 0.26), oak)
    beam("Low", A(-1.58, 0, 0.42), A(1.58, 0, 0.42), (0.18, 0.18), oak)
    rd = red()
    for s in (-1, 1):
        e = C + A(s * 0.58, 0.06, 0.98)
        tube("Cord%d" % s, np.linspace(e, A(s * 0.72, 0, 3.40), 20), 0.048, rd, n=8)
        a = np.linspace(0, 2 * np.pi * 3, 90)
        tube("Kn%d" % s, np.stack([s * 0.72 - 0.10 + 0.2 * a / a[-1], 0.18 * np.cos(a), 3.42 + 0.18 * np.sin(a)], -1), 0.042, rd, n=8)
    m = unit(A(-0.42, 0.30, 0.95))
    q = A(1.05, -1.05, 0.08)
    tube("Stick", np.linspace(q, q + m * 1.55, 20), 0.062, pale, n=12)
    lathe("Mallet", [(0.001, -0.20), (0.18, -0.18), (0.26, 0), (0.18, 0.18), (0.001, 0.20)], cloth, n=50, at=q + m * 1.62, R=basis(m, A(1, 0, 0)), smooth_prof=40)

    def draw(B):
        u, v = A(1, 0, 0), A(0, 0, 1)
        arcs(B, C, u, v, [(1.36, 150, 205, 8), (1.36, -25, 28, 8), (1.36, 62, 118, 7), (1.36, 242, 292, 7)])

    def over(O):
        arcs(O, C + A(0, -0.06, 0), A(1, 0, 0), A(0, 0, 1), [(0.72, 200, 260, 6), (0.50, 20, 80, 5), (1.0, 110, 160, 6)])
    return marks(draw, over)
