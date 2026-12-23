# -*- coding: utf-8 -*-
"""안개꽃 — 목이 긴 화병에 구름처럼 핀 안개꽃"""
import numpy as np
from bloom import flower
from greenery import field, greens, stem
from lib import ball, lathe, mat, tube, unit
from props import A, red


def build():
    field(el=7, side=0.66, fill=0.95, ground=True)
    g = greens()
    lathe("Vase", [(0.001, 0), (0.36, 0), (0.40, 0.05), (0.58, 0.34), (0.60, 0.60), (0.44, 0.92), (0.22, 1.14), (0.15, 1.40), (0.15, 1.92), (0.24, 2.08), (0.20, 2.10), (0.12, 1.96), (0.001, 1.94)], mat("Vase", 0.36, 0.3, 0.1, axis=(0, 0, 1), sep=0.9), n=110)
    lathe("Vb", [(0.150, 1.30), (0.205, 1.33), (0.195, 1.50), (0.150, 1.53)], red("Vb"), n=60)
    M = A(0, 0, 1.98)
    # 큰 가지 일곱: 끝 자리는 손으로, 끝마다 잔가지 여덟
    T = ((-1.30, -0.15, 2.95), (-0.88, 0.05, 3.62), (-0.25, -0.2, 3.95), (0.42, 0.0, 3.90), (0.98, -0.1, 3.50), (1.34, -0.2, 2.86), (0.08, -0.55, 3.10), (-0.60, -0.45, 2.88), (0.70, -0.45, 2.82))
    k = 0
    for i, t in enumerate(T):
        t = A(*t)
        c = stem("B%d" % i, [M, M * 0.45 + t * 0.55 + A(0, 0, 0.10) - A(t[0] * 0.18, 0, 0), t], [0.018, 0.010], g.lt, n=40)
        for j in range(7):
            a = j * 2.39996 + i
            q = t + A(0.50 * np.cos(a), -0.15 + 0.18 * np.sin(a * 1.7), 0.44 * np.sin(a)) * (0.35 + 0.65 * ((j * 3) % 7) / 6)
            p = c[24 + (j * 5) % 15]
            tube("T%d_%d" % (i, j), np.array([p, (p + q) / 2 + A(0, 0, -0.03), q]), 0.008, g.lt, n=5)
            o = unit(q - t + A(0, -0.75, 0.25))
            s = (0.215, 0.18, 0.235)[k % 3]
            if j == 5:                         # 봉오리
                ball("Bd%d" % k, q, 0.075, g.w, 12)
            else:
                flower("Fa%d_" % k, q, o, 5, [(0.05, 0.0), (0.5, 0.14), (1.0, 0.06)], [0.12, 0.46, 0.44], g.w, phase=k * 40, jit=0.4, seed=k, k=s, cup=0.2, blunt=0.3, ridge=0.0, ns=16, nt=11)
                ball("Fc%d" % k, q + o * s * 0.14, 0.26 * s, g.g, 10)
            k += 1
