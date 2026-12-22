# -*- coding: utf-8 -*-
"""물러설 때 — 막 들어 올리는 도개교와 성문. 다리가 닫히면 숨을 고른다"""
import numpy as np
from carve import box, sdf
from gear import links, black
from lib import mat, tube
from props import masonry, red, look, board, beam, strip, A, wood


def build():
    look(el=10, az=-30, side=0.70, fill=0.94)
    st = mat("Stone", 0.86, 0.9, axis=(0.15, 0.2, 1), sep=1.1)
    oak = wood("Deck", 0.46, axis=(0.1, 0.3, 1), sep=0.9)
    ink = black("In", 0.4)
    ch = mat("Ch", 0.35, 0.4, 0.7, hd=True, sep=0.75)
    H = 3.0

    def gate(P):
        x, y, z = P.T
        d = box(P, A(0.92, 0.55, H / 2), 0.02, at=(0, 0, H / 2))
        for s in (-1, 1):                          # 양옆 네모 탑
            d = np.minimum(d, box(P, A(0.42, 0.72, 1.80), 0.02, at=(s * 1.18, 0, 1.80)))
            d = np.minimum(d, box(P, A(0.50, 0.80, 0.12), 0.02, at=(s * 1.18, 0, 3.40)))
        top = np.maximum(z - 0.0, 0)
        for s in (-1, 1):
            for q in (-0.36, 0.0, 0.36):
                d = np.maximum(d, -box(P, A(0.10, 1.2, 0.16), 0, at=(s * 1.18 + (q * 0.62 if q else 9), 0, 3.60)))
                d = np.maximum(d, -box(P, A(1.2, 0.13, 0.16), 0, at=(9 * s if not q else s * 1.18, q, 3.60)))
        for q in (-0.46, 0.0, 0.46):
            d = np.maximum(d, -box(P, A(0.12, 1.0, 0.16), 0, at=(q, 0, H)))
        arch = np.maximum(np.minimum(np.maximum(np.abs(x) - 0.56, z - 1.45), np.hypot(x, z - 1.45) - 0.56), 0.35 - z)
        return np.maximum(d, -np.maximum(arch, y - 0.1))
    m = masonry(0.24, 0.50, 0.028, 0.018)
    sdf("Gate", gate, A(-1.75, -0.9, 0), A(1.75, 0.9, 3.7), 0.0165, st, disp=m)
    sdf("Dk", lambda P: box(P, A(0.60, 0.04, 0.95), 0, at=(0, -0.02, 1.15)), A(-0.7, -0.15, 0.1), A(0.7, 0.15, 2.2), 0.02, ink)
    # 들린 다리: 문지방에서 앞으로, 36도
    g = np.radians(36)
    d, n = A(0, -np.cos(g), np.sin(g)), A(0, np.sin(g), np.cos(g))
    o = A(0, -0.62, 0.38)
    for i in range(6):
        board("Pk%d" % i, (1.20, 0.36, 0.10), oak, R=np.stack([A(1, 0, 0), d, n], 1), at=o + d * (0.22 + 0.385 * i), seed=i)
    for s in (-1, 1):
        beam("Sb%d" % s, o + A(s * 0.46, 0, 0) - n * 0.10, o + A(s * 0.46, 0, 0) - n * 0.10 + d * 2.36, (0.12, 0.12), oak, face=n)
        links("Ch%d" % s, [o + A(s * 0.56, 0, 0) + d * 2.20 + n * 0.08, A(s * 0.64, -0.58, 2.52)], ch, L=0.25, W=0.17, r=0.030)
    tube("Pole", np.linspace(A(-1.18, 0, 3.5), A(-1.18, 0, 4.55), 8), 0.035, oak, n=8)
    strip("Flag", [(-1.18, -0.02, 4.36), (-0.85, -0.10, 4.40), (-0.55, 0.02, 4.30), (-0.20, -0.06, 4.38)], (0, 0, 1), [0.19, 0.18, 0.17, 0.16], red(), solid=0.015, fork=0.18)
