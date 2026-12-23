# -*- coding: utf-8 -*-
"""끊어진 실의 값 — 줄이 끊겨 진주가 흩어진 목걸이. 끊어진 자리마다 값이 굴러 나온다"""
from workshop import *


def build():
    look(el=36, az=0, side=0.70, fill=0.93, shadow=1.3)
    pl = mat("Pearl", 0.95, 0.2, 0.05, axis=(0.3, 0.2, 1), sep=0.85, crease=False)
    br, rd = brass("Br", 0.7), red()
    n = 27
    rng = np.random.default_rng(3)
    t = np.linspace(-228, 48, 200)                 # 앞(-90도)이 끊긴 고리
    a = np.radians(t)
    P = np.stack([1.55 * np.cos(a), 1.02 * np.sin(a) + 0.22, 0 * a + 0.15], -1)
    P = P[(t > -400)]
    # 끊긴 자리가 앞에 오게: -62..-118 이 비었다
    a = np.radians(np.linspace(-58, 238, 300))
    P = np.stack([1.60 * np.cos(a) * (1 + 0.04 * np.sin(3 * a)), 1.06 * np.sin(a) + 0.22 + 0.05 * np.sin(2 * a), 0 * a + 0.15], -1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    m = int(L[-1] / 0.41)
    for i in range(m + 1):
        s = L[-1] * i / m
        k = 1 - 0.30 * abs(i / m - 0.5) * 0
        ball("Pl%d" % i, [np.interp(s, L, P[:, q]) for q in range(3)], 0.212, pl if i != m // 2 else br, 22)
    # 풀어진 붉은 실 끝 둘
    z = 0.03
    tube("Ta", spline([P[0], P[0] + A(-0.22, -0.16, -0.05), (0.55, -1.02, z), (0.32, -0.88, z), (0.18, -1.06, z)], 50), 0.030, rd, n=8)
    tube("Tb", spline([P[-1], P[-1] + A(0.20, -0.18, -0.05), (-0.62, -1.10, z), (-0.40, -1.26, z), (-0.22, -1.12, z)], 50), 0.030, rd, n=8)
    roll = ((0.02, -0.55), (0.24, -1.62), (-0.62, -1.62), (0.98, -1.50), (1.66, -1.20), (-1.40, -1.36))
    for i, (x, y) in enumerate(roll):
        ball("Rl%d" % i, (x, y, 0.15), 0.200, pl, 20)

    def draw(B):
        for (x, y), (dx, dy) in (((0.98, -1.50), (-1, 0.55)), ((1.66, -1.20), (-1, 0.32)), ((-1.40, -1.36), (1, 0.42)), ((-0.62, -1.62), (0.45, 1)), ((0.24, -1.62), (-0.15, 1))):
            d = unit(A(dx, dy, 0))
            nn = A(-d[1], d[0], 0)
            for s in (-1, 1):
                pen(B, [A(x, y, 0.1) + d * 0.30 + nn * 0.07 * s, A(x, y, 0.1) + d * 0.54 + nn * 0.07 * s], (8, 2), 8)
    return marks(draw)
