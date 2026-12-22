# -*- coding: utf-8 -*-
"""부푼 별 — 그물이 팽팽하도록 부풀어 막 떠오르는 관측 기구"""
import numpy as np
from lib import grid, lathe, mat, noise3, spline, tube
from props import A, look, marks, pen, red, strip, wood, rope


def build():
    look(el=5, side=0.66, fill=0.95, ground=False)
    silk = mat("Silk", 0.84, 0.6, hd=True, sep=1.05, crease=False)
    net = mat("Net", 0.15, 0.8, hd=True, sep=0.8, line=0.45)
    wk = mat("Wicker", 0.50, 0.9, axis=(0, 0, 1), sep=0.8)
    dk = wood("Hoop", 0.32, hd=True)
    C = 1.55
    prof = spline([(0.001, 1.52, 0), (0.62, 1.42, 0), (1.22, 1.0, 0), (1.52, 0.30, 0), (1.42, -0.42, 0), (0.98, -1.12, 0), (0.46, -1.68, 0), (0.24, -1.98, 0)], 140)[:, :2]
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)[None]
    r, z = prof[:, :1], prof[:, 1:]
    n = 12
    puff = 1 + 0.035 * np.abs(np.sin(a * n / 2)) * np.sin(np.pi * np.linspace(0, 1, 140))[:, None]
    grid("Bag", np.stack([r * puff * np.cos(a), r * puff * np.sin(a), z + C + 0 * a], -1), silk, cu=True, hd="u")
    for k in range(n):                             # 그물: 엇갈려 감긴 줄
        for s in (-1, 1):
            t = np.linspace(0.05, 0.84, 90)
            q = np.stack([np.interp(t, np.linspace(0, 1, 140), prof[:, j]) for j in (0, 1)], -1)
            g = 2 * np.pi * k / n + s * t * 2.4
            f = 1.045 * q[:, 0] + 0.01
            tube("Nt%d%d" % (k, s), np.stack([f * np.cos(g), f * np.sin(g), q[:, 1] + C], -1), 0.010, net, n=6)
    zb = -2.55
    for k in range(6):
        g = 2 * np.pi * (k + 0.5) / 6
        tube("Rp%d" % k, np.linspace(A(1.02 * np.cos(g), 1.02 * np.sin(g), C - 1.12), A(0.42 * np.cos(g), 0.42 * np.sin(g), C + zb), 12), 0.020, net, n=6)
        tube("Rq%d" % k, np.linspace(A(0.42 * np.cos(g), 0.42 * np.sin(g), C + zb), A(0.40 * np.cos(g), 0.40 * np.sin(g), C + zb - 0.42), 6), 0.020, net, n=6)
    e = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    tube("Hoop", np.stack([0.43 * np.cos(e), 0.43 * np.sin(e), 0 * e + C + zb], -1), 0.045, dk, closed=True, n=10)
    y = np.linspace(0, 1, 60)
    lathe("Basket", np.concatenate([np.stack([0.36 + 0.07 * y + 0.014 * np.sin(y * 45), C + zb - 1.0 + 0.58 * y], -1), [(0.38, C + zb - 0.42)]]), wk, n=60)
    lathe("Bot", [(0.001, C + zb - 1.0), (0.36, C + zb - 1.0)], wk, n=40)
    lathe("Lip", [(0.42, C + zb - 0.46), (0.48, C + zb - 0.42), (0.42, C + zb - 0.36)], dk, n=60)
    strip("Flag", [(0.44, -0.1, C + zb - 0.02), (0.78, -0.16, C + zb + 0.10), (1.10, -0.10, C + zb - 0.06), (1.48, -0.14, C + zb + 0.06)], (0, 0, 1), 0.13, red(), fork=0.14)

    def draw(B):
        for x, z0, z1, w in ((-1.15, -1.0, -1.85, 9), (-0.88, -1.45, -2.05, 7), (1.22, -1.75, -2.2, 7), (0.95, -1.6, -2.1, 6)):
            pen(B, [(x, 0, z0 + C - 0.4), (x, 0, (z0 + z1) / 2 + C - 0.4), (x, 0, z1 + C - 0.4)], (w, w, 1))
    return marks(draw)
