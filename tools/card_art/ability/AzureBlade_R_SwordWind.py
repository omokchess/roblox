# -*- coding: utf-8 -*-
"""연쇄 발도 — 한 줄에 이어 띄운 방패연 셋. 앞의 것이 바람을 타면 다음 것도 잇달아 오른다"""
import numpy as np
from lib import OPT, mat, rot, tube, spline
from props import A, STAND, cutout, look, marks, oval, paper, pen, red, strip


def build():
    look(el=4, side=0.72, fill=0.92, ground=False)
    pap = paper("Paper", 0.96, axis=(0.1, 0.2, 1), sep=1.2, crease=True)
    rib = mat("Rib", 0.35, 0.7, hd=True, sep=0.75, line=0.7)
    rd = red()
    ink = mat("Band", 0.10, 0.9, axis=(0.1, 0.2, 1), sep=0.8)
    line = mat("Line", 0.4, 0.8, hd=True, sep=0.8, line=0.8)
    pts = []
    for i, (x, z, k, a) in enumerate(((-1.45, -1.30, 0.62, 16), (-0.35, 0.15, 0.80, 8), (1.15, 1.75, 1.0, 18))):
        R = rot((0, 1, 0), a) @ rot((0, 0, 1), 14) @ rot((1, 0, 0), -10) @ STAND
        C = A(x, -0.3 * i, z)
        w, h = 0.78 * k, 1.0 * k
        P = lambda u, v, d=0.0, R=R, C=C: C + R @ A(u, v, d)
        cutout("Kite%d" % i, [(-w, -h), (w, -h), (w, h), (-w, h)], 0.018, pap, R, C, r=0.006, vox=0.011 * k + 0.002, holes=[oval((0, 0), 0.30 * k)])
        cutout("Top%d" % i, [(-w, h * 0.62), (w, h * 0.62), (w, h), (-w, h)], 0.012, ink, R, P(0, 0, 0.022), r=0.004, vox=0.010 * k + 0.002)
        for s in (-1, 1):
            tube("X%d%d" % (i, s), np.linspace(P(-w, -s * h, 0.03), P(w, s * h, 0.03), 12), 0.020 * k, rib, n=8)
        tube("V%d" % i, np.linspace(P(0, -h, 0.03), P(0, h, 0.03), 12), 0.020 * k, rib, n=8)
        for s in (-1, 1):                         # 붉은 꼬리 둘
            q = P(s * w * 0.75, -h)
            strip("T%d%d" % (i, s), [q, q + A(-0.10, -0.05, -0.28) * k, q + A(-0.34, -0.05, -0.50) * k, q + A(-0.44, -0.05, -0.86) * k], (1, 0, -0.3), 0.075 * k, rd, fork=0.05)
        pts.append(P(0, 0, 0.25 * k))
    for i in range(2):
        a, b = pts[i], pts[i + 1]
        tube("Ln%d" % i, spline([a, (a + b) / 2 + A(0.12, 0, -0.14), b], 40), 0.020, line, n=6)
    tube("LnE", spline([pts[0], pts[0] + A(-0.22, 0, -0.95), pts[0] + A(-0.62, 0, -1.55)], 40), 0.020, line, n=6)

    def draw(B):
        for q in ([(-1.9, 0.9), (-1.2, 1.25), (-0.4, 1.35), (0.0, 1.6)], [(-1.6, 1.5), (-0.9, 1.8), (-0.2, 1.95)], [(0.55, -0.55), (1.2, -0.35), (1.75, 0.05)], [(0.35, -1.05), (1.0, -0.95), (1.6, -0.6)]):
            pen(B, [(x, 0, z) for x, z in q], (1, 8, 2))
    return marks(draw)
