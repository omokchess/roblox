# -*- coding: utf-8 -*-
"""16분 강조 — 잘게 흔들리는 마라카스 한 쌍"""
import numpy as np
from lib import lathe, mat, spline
from props import room, marks, arcs, red, look, basis, A, wood


def build():
    look(el=5, side=0.70, fill=0.92, ground=False)
    hd = wood("Hd", 0.44, hd=True)
    for i, (s, tone) in enumerate(((-1, 0.90), (1, 0.34))):
        g = np.radians(s * 43)
        d = A(np.sin(g), 0, np.cos(g))
        R = basis(d, A(0, -1, 0))
        o = -d * 1.65 + A(0, -0.30 * s, -0.2)
        sh = mat("Sh%d" % i, tone, 0.45, 0.05, axis=d, sep=0.95)
        q = spline([(0.10, 2.02, 0), (0.42, 2.18, 0), (0.70, 2.60, 0), (0.76, 3.05, 0), (0.60, 3.50, 0), (0.28, 3.76, 0), (0.001, 3.80, 0)], 80)[:, :2]
        lathe("G%d" % i, q, sh, n=110, at=o, R=R)
        for z0, z1, m in ((2.78, 2.98, red("Bd%d" % i, hd=False, axis=d)), (3.12, 3.18, mat("L%d" % i, 0.1 if tone > 0.5 else 0.95, 0.6, axis=d, sep=0.8)), (2.60, 2.66, mat("M%d" % i, 0.1 if tone > 0.5 else 0.95, 0.6, axis=d, sep=0.8))):
            z = np.linspace(z0, z1, 10)
            lathe("B%d%g" % (i, z0), np.stack([np.interp(z, q[:, 1], q[:, 0]) + 0.018, z], -1), m, n=110, at=o, R=R)
        lathe("H%d" % i, [(0.001, -0.10), (0.15, -0.06), (0.18, 0.04), (0.12, 0.16), (0.095, 0.5), (0.12, 1.4), (0.10, 1.95), (0.18, 2.0), (0.18, 2.08), (0.10, 2.12)], hd, n=50, at=o, R=R)

    room((-2.45, 0, 1.4), (2.45, 0, 1.4), (0, 0, 2.05))

    def draw(B):
        for s in (-1, 1):
            g = np.radians(s * 43)
            d = A(np.sin(g), 0, np.cos(g))
            c = d * 1.35 + A(0, 0, -0.2)
            n = A(d[2], 0, -d[0])
            arcs(B, c, d, n, [(1.02, s * 87 - 25, s * 87 + 25, 9), (1.24, s * 87 - 16, s * 87 + 16, 7)])
    return marks(draw)
