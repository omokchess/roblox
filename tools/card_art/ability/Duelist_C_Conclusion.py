# -*- coding: utf-8 -*-
"""결착 — 붉은 리본으로 묶은 월계관(두 가지를 아래에서 엇갈아 묶고 위는 열려 있다)"""
import numpy as np
from bloom import sheet
from lib import ball, mat, spline, tube, unit
from props import A, bow, look, wood


def build():
    look(el=6, side=0.72, fill=0.94, ground=False)
    leaf = mat("Leaf", 0.62, 0.6, hd=True, sep=0.85, crease=False)
    leaf2 = mat("LeafB", 0.34, 0.6, hd=True, sep=0.8, crease=False)
    stem = wood("Stem", 0.40, sep=0.8)
    berry = mat("Berry", 0.20, 0.35, sep=0.7)
    red = mat("Ribbon", 0.36, 0.7, hd=True, red=True, sep=0.75, crease=False)
    for s in (-1, 1):
        g = np.radians(np.linspace(-98, 66, 60))
        r = 1.42 + 0.10 * np.sin((g + 1.7) * 1.1)
        c = np.stack([s * r * np.cos(g), 0 * g + 0.02 * s, r * 1.08 * np.sin(g)], -1)
        tube("Stem%d" % s, np.vstack([c[0] + A(-s * 0.34, -0.03, -0.20), c]), np.linspace(0.060, 0.022, 61), stem, n=10)
        T = unit(np.gradient(c, axis=0))
        for i in range(13):
            k = 5 + i * 4
            t, p = T[k], c[k]
            n = A(-t[2], 0, t[0]) * -s                                     # 바깥쪽
            for j, (q, L, dy) in enumerate(((1, 0.74, -0.10), (-1, 0.60, -0.16), (1, 0.50, 0.12))):
                kk = min(k + j, 59)
                p = c[kk]
                L = L * (1.0 - 0.28 * (i / 12) ** 2) * (1 + 0.08 * np.sin(i * 2.3 + j))
                d = unit(t * 0.85 + n * q * 0.62 + A(0, dy, 0))
                e = unit(t * 1.0 + n * q * 0.25 + A(0, dy * 1.6, 0))
                sheet("L%d_%d_%d" % (s, i, j), [p, p + d * L * 0.35, p + d * L * 0.62 + e * L * 0.08, p + d * L * 0.70 + e * L * 0.38], (0.15 * s, -1, 0.2), [0.02, 0.105, 0.135, 0.10, 0.004], leaf2 if j == 2 else leaf,
                      cup=0.25, vein=40, ridge=0.012, seed=i + 7 * j, nt=21, ns=50, solid=0.012)
            if i in (2, 5, 8, 10):
                ball("B%d_%d" % (s, i), c[k + 2] - n * 0.16 + A(0, -0.15, 0), 0.068, berry, n=14)
        sheet("Tip%d" % s, [c[-1], c[-1] + T[-1] * 0.28 + A(0, -0.03, 0), c[-1] + T[-1] * 0.60 + A(0, -0.02, 0)], (0, -1, 0.1), [0.02, 0.11, 0.10, 0.004], leaf, vein=40, ridge=0.012, seed=3)
    bow("Bow", A(0, -0.22, -1.52), 0.86, red, tails=((-0.62, -0.72), (0.66, -0.66)))
