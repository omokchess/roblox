# -*- coding: utf-8 -*-
"""대신 짊어지기 — 무거운 쇠공을 아래에서 떠받쳐 올리는 나사 잭(기중기)"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, brass, iron, look, marks, pen, red, shaft


def build():
    look(el=11, side=0.62, fill=0.95)
    ir = iron("Body", 0.34, sep=0.9)
    st = mat("Screw", 0.86, 0.3, 0.6, axis=(0, 0, 1), sep=0.75)
    big = mat("Big", 0.42, 0.45, 0.4, axis=(0.3, 0.1, 1), sep=0.98, crease=False)
    shaft("Bell", [(0.001, 0), (0.98, 0), (1.02, 0.05), (1.0, 0.16), (0.82, 0.24), (0.62, 0.60), (0.50, 1.05), (0.46, 1.22), (0.58, 1.26), (0.60, 1.40), (0.50, 1.46), (0.001, 1.46)], ir, n=130, smooth=0)
    z = np.linspace(1.42, 2.12, 240)               # 나사산
    lathe("Screw", np.stack([0.27 + 0.055 * np.abs(((z * 9) % 1) * 2 - 1), z], -1), st, n=70)
    shaft("Head", [(0.34, 2.08), (0.44, 2.12), (0.44, 2.40), (0.36, 2.44), (0.60, 2.54), (0.84, 2.72), (0.80, 2.76), (0.56, 2.64), (0.001, 2.58)], ir, n=100, smooth=0)
    d = A(0.93, -0.36, 0.06)
    tube("Bar", np.linspace(A(0, 0, 2.26) - d * 0.75, A(0, 0, 2.26) + d * 1.72, 20), 0.070, st, n=14)
    ball("K0", A(0, 0, 2.26) - d * 0.78, 0.11, ir, n=16)
    tube("Grip", np.linspace(A(0, 0, 2.26) + d * 1.25, A(0, 0, 2.26) + d * 1.76, 12), 0.105, red(), n=14)
    C = A(0, 0, 3.70)
    ball("Ball", C, 1.18, big, n=90, noise=0.012, seed=3)
    for k in range(9):                             # 적도의 리벳 줄
        a = np.radians(195 + 18.5 * k)
        ball("Rv%d" % k, C + 1.18 * A(np.cos(a), np.sin(a), 0), 0.065, brass("Rv%d" % k, 0.8), n=10)

    def draw(B):
        for s in (-1, 1):                          # 위로 밀어 올리는 표
            for x, z0, z1, w in ((1.42, 2.95, 3.65, 9), (1.62, 3.1, 3.55, 6)):
                pen(B, [(s * x, 0, z0), (s * x, 0, (z0 + z1) / 2), (s * x, 0, z1)], (1, w, w))
    return marks(draw)
