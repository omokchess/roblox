# -*- coding: utf-8 -*-
"""백일홍 — 꽃잎이 겹겹이 쌓인 큰 꽃 한 송이, 이름표 꽂은 화분"""
import numpy as np
from bloom import flower, frame
from greenery import field, greens, leaf, pot, stem
from lib import ball, mat, unit
from props import A, board, cutout, red, wood


def build():
    field(el=9, side=0.62, fill=0.95, ground=True)
    g = greens()
    pot(A(0, 0, 0), 0.86, 1.15)
    C, ax = A(0.02, -0.25, 3.25), unit(A(0.05, -0.80, 0.62))
    c = stem("St", [(0, 0, 1.0), (-0.05, 0.0, 1.8), (0.03, 0.0, 2.6), C - ax * 0.12], [0.085, 0.075], g.st)
    # 꽃: 아래 겹은 넓고 위로 갈수록 짧다
    for j, (n, r, z, w, m, ph) in enumerate(((17, 1.18, -0.04, 0.215, g.w, 0), (16, 1.02, 0.08, 0.20, g.g, 11), (15, 0.86, 0.18, 0.185, g.w, 3), (13, 0.68, 0.28, 0.165, g.g, 14), (11, 0.50, 0.36, 0.145, g.w, 6), (8, 0.33, 0.42, 0.12, g.g, 20))):
        flower("P%d_" % j, C, ax, n, [(0.08, z), (r * 0.45, z + 0.09), (r * 0.8, z + 0.07), (r, z - 0.01)], [w * 0.45, w * 0.8, w, w * 0.72], m, phase=ph, jit=0.35, seed=j, cup=0.35, blunt=0.22, notch=0.03, vein=6, ridge=0.010, ns=36, nt=17)
    R = frame(ax)
    for i in range(26):                            # 가운데 별꼴 잔꽃
        a, q = i * 2.39996, 0.20 * np.sqrt((i + 0.5) / 26)
        ball("Ey%d" % i, C + R @ A(q * np.cos(a), q * np.sin(a), 0.52 + 0.06 * (1 - q / 0.2)), 0.040, g.eye if i % 3 else g.dot, 8)
    LW = [0.12, 0.27, 0.27, 0.16, 0.01]
    for i, (k, s, L, dz) in enumerate(((28, -1, 1.05, 0.30), (28, 1, 1.05, 0.22), (56, 1, 0.85, 0.18), (56, -1, 0.85, 0.26), (12, 1, 0.8, -0.05), (12, -1, 0.8, 0.0))):
        p = c[k]
        leaf("Lf%d" % i, [p, p + A(s * L * 0.35, -0.12, 0.22), p + A(s * L * 0.72, -0.20, 0.24 + dz * 0.5), p + A(s * L, -0.24, dz)], (0.1 * s, -0.85, 0.55), LW, g.lf if i % 2 else g.lt, g.mid)
    # 이름표(글자는 비워 둔다)
    lb = wood("Label", 0.88, axis=(0.1, 0, 1), sep=1.1)
    cutout("Lb", [(-0.055, -0.65), (0.055, -0.65), (0.075, 0.0), (0.21, 0.06), (0.21, 0.50), (0.0, 0.64), (-0.21, 0.50), (-0.21, 0.06), (-0.075, 0.0)], 0.022, lb, R=np.stack([unit(A(1, 0.1, 0.18)), unit(A(-0.18, 0, 1)), np.cross(unit(A(1, 0.1, 0.18)), unit(A(-0.18, 0, 1)))], 1), at=(0.58, -0.42, 1.42), r=0.01)
