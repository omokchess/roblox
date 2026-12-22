# -*- coding: utf-8 -*-
"""휘두르기 — 조련사의 긴 채찍이 크게 감아 돈다. 아래는 별무늬 받침대"""
import numpy as np
from lib import lathe, mat, spline, tube
from props import pen, marks, red, rope, look, cutout, basis, A, wood, unit


def build():
    look(el=13, side=0.70, fill=0.94)
    dr = mat("Drum", 0.86, 0.7, axis=(0, 0, 1), sep=1.05)
    top = mat("Top", 0.95, 0.8, axis=(0.2, 1, 0.1), sep=1.1)
    dk = mat("Star", 0.12, 0.7, axis=(0, 1, 0.2), sep=0.8)
    lea = mat("Lash", 0.34, 0.7, hd=True, sep=0.75)
    H = 1.0
    lathe("Dr", [(1.40, 0.10), (1.06, H - 0.10)], dr, n=140)
    lathe("Bt", [(1.40, 0), (1.48, 0.02), (1.48, 0.13), (1.40, 0.15)], mat("Bt", 0.22, 0.6, axis=(0, 0, 1), sep=0.8), n=140)
    lathe("Tp", [(0.001, H + 0.04), (1.12, H + 0.04), (1.18, H), (1.18, H - 0.13), (1.10, H - 0.15)], top, n=140)
    for g in (-153, -111, -69, -27):               # 둘레의 별
        t = np.radians(g)
        n = unit(A(np.cos(t), np.sin(t), 0.36))
        q = []
        for i in range(10):
            b = np.pi / 2 + np.pi * i / 5
            q.append(((0.27, 0.115)[i % 2] * np.cos(b), (0.27, 0.115)[i % 2] * np.sin(b)))
        cutout("Sr%d" % g, q, 0.02, dk, basis(n, A(-np.sin(t), np.cos(t), 0)), at=A(1.245 * np.cos(t), 1.245 * np.sin(t), 0.50), r=0.006)
    a, b = A(0.18, -0.35, H + 0.12), A(0.72, -0.25, H + 1.30)      # 받침대 위에 세워 쥔 듯 선 손잡이
    d = unit(b - a)
    tube("Hd", np.linspace(a, b, 40), np.interp(np.linspace(0, 1, 40), [0, 0.05, 0.12, 0.16, 0.9, 1], [0.12, 0.16, 0.16, 0.10, 0.085, 0.07]), wood("Hd", 0.30, hd=True), n=18)
    for k in (0.32, 0.72):
        tube("Bd%g" % k, np.linspace(a + (b - a) * k, a + (b - a) * (k + 0.13), 6), 0.115, red("Bd"), n=16)
    p = spline([b, b + d * 0.35, (1.35, -0.1, 3.10), (1.95, 0, 3.02), (1.90, 0.1, 2.40), (1.15, 0.1, 2.15), (0.10, 0.0, 2.55), (-0.85, -0.1, 3.20), (-1.65, -0.1, 3.05), (-1.95, -0.1, 2.35), (-1.72, -0.1, 1.80)], 400)
    rope("Ls", p[:300], 0.066, lea)
    tube("Ls2", p[298:], np.linspace(0.060, 0.018, len(p) - 298), lea, n=8)

    def draw(B):
        o = p[-1] + A(0.02, 0, -0.06)
        for g, r0, r1, w in ((190, 0.16, 0.46, 10), (228, 0.18, 0.52, 10), (268, 0.18, 0.50, 10), (310, 0.18, 0.50, 10), (350, 0.16, 0.44, 9)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * r0, o + u * (r0 + r1) / 2, o + u * r1], (3, w, 1))
    return marks(draw)
