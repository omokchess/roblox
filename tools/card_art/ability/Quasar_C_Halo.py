# -*- coding: utf-8 -*-
"""광륜 — 놋쇠 받침 위에 뜬 고리 두른 행성 모형. 넓은 고리가 둘레를 막아 선다"""
import numpy as np
from lib import ball, grid, mat, tube
from props import A, brass, look, red, rot, shaft


def build():
    look(el=15, side=0.74, fill=0.90)
    pl = mat("Planet", 0.70, 0.6, axis=(-0.30, 0.10, 1), sep=0.98, crease=False)
    ring = mat("Ring", 0.90, 0.6, hd=True, sep=0.9)
    dk = mat("RingD", 0.34, 0.6, hd=True, sep=0.8)
    br = brass("Stand", 0.62)
    C = A(0, 0, 2.42)
    ball("Planet", C, 1.0, pl, n=80, sq=(1, 1, 0.95))
    M = rot((0, 1, 0), 17) @ rot((1, 0, 0), 6)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)[None]
    for i, (r0, r1, m) in enumerate(((1.26, 1.44, dk), (1.48, 1.86, ring), (1.94, 2.12, ring))):
        r = np.linspace(r0, r1, 10)[:, None]
        for h in (0.02,):
            grid("R%d" % i, np.stack([r * np.cos(a), r * np.sin(a), 0 * r * a + h], -1) @ M.T + C, m, cu=True, hd="u", solid=0.045)
    q = a[0]
    tube("Red", np.stack([2.17 * np.cos(q), 2.17 * np.sin(q), 0 * q], -1) @ M.T + C, 0.040, red(), closed=True, n=8)
    shaft("St", [(0.001, 0), (0.86, 0), (0.90, 0.07), (0.80, 0.17), (0.36, 0.27), (0.18, 0.44), (0.11, 0.70), (0.17, 0.86), (0.10, 1.0), (0.09, 1.30), (0.20, 1.40), (0.24, 1.48), (0.001, 1.50)], br, n=90, smooth=0)
