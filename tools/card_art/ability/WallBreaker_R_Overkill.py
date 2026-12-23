# -*- coding: utf-8 -*-
"""뒤처리 — 남은 부스러기까지 쓸어 담는 빗자루와 쓰레받기"""
from workshop import *


def build():
    look(el=20, az=-12, side=0.71, fill=0.94)
    oak, ir = wood("Oak", 0.60, hd=True), mat("Pan", 0.52, 0.4, 0.6, axis=(1, 0.2, 0.2), sep=0.9)
    st = mat("Straw", 0.72, 0.9, hd=True, sep=0.75, crease=False, line=0.7)
    m, b = stone(tone=0.9), broke()
    # 짚비: 오른쪽에서 비스듬히
    e = A(0.62, -0.25, 0.04)                       # 비 끝 가운데
    d = unit(A(0.50, 0.12, 0.86))
    X = unit(A(0.30, -0.95, 0) - d * (A(0.30, -0.95, 0) @ d))
    N = np.cross(d, X)
    neck = e + d * 1.25
    rng = np.random.default_rng(5)
    for i in range(34):
        u = -1 + 2 * (i + 0.5) / 34
        for j in range(2):
            q = u + rng.uniform(-0.03, 0.03)
            w = N * (0.09 * (j * 2 - 1))
            a = neck + X * 0.14 * q + w * 0.6
            c = e + X * 0.62 * q + w * 1.5 + d * rng.uniform(-0.02, 0.10)
            c[2] = max(c[2], 0.03)
            tube("S%d_%d" % (i, j), spline([a, a * 0.55 + c * 0.45 + X * 0.05 * q, c], 14), np.linspace(0.030, 0.021, 14), st, n=6)
    for k, (t, w) in enumerate(((0.62, 0.42), (0.80, 0.335), (0.98, 0.25))):     # 비를 맨 붉은 끈
        c = e + d * 1.25 * t
        a = np.linspace(0, 2 * np.pi, 50, endpoint=False)
        tube("Bn%d" % k, c + np.cos(a)[:, None] * X * w + np.sin(a)[:, None] * N * 0.19, 0.038, red("Bn%d" % k), closed=True, n=8)
    shaft("Hb", [(0.001, -0.10), (0.16, -0.08), (0.17, 0.10), (0.11, 0.26), (0.072, 0.36), (0.072, 1.28), (0.085, 1.34), (0.001, 1.40)], oak, at=neck, R=toward(d, X), n=30, smooth=0)
    # 쓰레받기: 왼쪽 앞, 입이 오른쪽
    o = A(-0.72, -0.35, 0.02)
    G = rot((0, 0, 1), -14)

    def pan(P):
        x, y, z = P.T
        hy = 0.72 - 0.10 * np.clip(-x / 1.1, 0, 1)
        h = np.interp(x, [-0.72, -0.35, 0.72], [0.52, 0.42, 0.06])
        out = np.maximum(np.maximum(np.abs(x) - 0.74, np.abs(y) - hy), np.maximum(z - h, -z))
        inn = np.maximum(np.maximum(-0.67 - x, np.abs(y) - hy + 0.06), 0.045 - z)
        return np.maximum(out, -inn) * 0.9
    sdf("Pan", pan, A(-0.85, -0.85, -0.05), A(0.85, 0.85, 0.62), 0.013, ir, R=G, at=o)
    P = lambda x, y, z: o + G @ A(x, y, z)
    tube("PH", spline([P(-0.72, 0, 0.36), P(-0.95, 0, 0.48), P(-1.30, 0, 0.58)], 24), np.interp(np.linspace(0, 1, 24), [0, 0.3, 1], [0.06, 0.085, 0.10]), oak, n=16)
    # 담긴 부스러기와 아직 남은 것
    rubble("Rb", [tuple(P(x, y, z)) + (r,) for x, y, z, r in ((-0.35, 0.25, 0.20, 0.23), (-0.30, -0.28, 0.20, 0.24), (0.08, 0.02, 0.18, 0.22), (-0.42, 0.0, 0.40, 0.22), (0.12, -0.40, 0.13, 0.15), (0.20, 0.40, 0.13, 0.17), (-0.10, -0.10, 0.42, 0.18), (0.42, 0.12, 0.10, 0.12))], (m, b, m), 21)
    rubble("Gd", ((-0.02, -0.62, 0.07, 0.12), (0.12, -0.18, 0.08, 0.14), (0.30, -0.75, 0.06, 0.10), (-0.20, -0.95, 0.05, 0.08), (0.05, 0.22, 0.06, 0.10)), (m, b), 44)

    def draw(B):
        for y, x0, w in ((-1.02, 1.30, 9), (-0.80, 1.45, 8)):
            pen(B, [(x0, y, 0), (x0 - 0.35, y - 0.02, 0), (x0 - 0.75, y + 0.02, 0)], (1, w, 2), 16)
    return marks(draw)
