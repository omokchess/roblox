# -*- coding: utf-8 -*-
"""터 다지기 — 손잡이 둘을 단 통나무 다지개, 눌려 다져진 땅"""
from workshop import *


def build():
    look(el=15, az=-14, side=0.62, fill=0.95)
    oak, end, ir, rd = wood("Oak", 0.70, hd=True), wood("End", 0.92, axis=(1, 0.3, 0.4)), iron("Ir", 0.22), red()
    st = stone("Sl", 0.72)
    # 다져진 땅: 가운데가 내려앉고 둘레가 밀려 올랐다
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)[None]
    r = np.linspace(0, 1.75, 90)[:, None]
    E = np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0 * r], -1)
    z = 0.10 + 0.20 * np.exp(-((r - 1.02) / 0.20) ** 2) * (1 + 0.6 * fbm3(E, 3.0, 5, 3)) + 0.03 * fbm3(E, 5, 2, 2)
    z = z * (1 - sstep(1.25, 1.75, r)) + 0.004
    grid("Gd", np.stack([E[..., 0], E[..., 1], z], -1), st, cu=True, hd="u")
    # 통나무 몸
    o = A(0, 0, 0.10)
    t = np.linspace(0, 1, 40)[:, None]
    rr = 0.74 + 0.05 * np.cos(a * 3 + 1) * 0.4 + 0.018 * np.abs(np.sin(a * 13 + 2 * np.sin(t * 3))) - 0.05 * t
    grid("Lg", np.stack([rr * np.cos(a), rr * np.sin(a), 1.35 * t + 0 * a], -1) + o, oak, cu=True, hd="v")
    q = np.linspace(0.001, 1, 40)[:, None]
    grid("Tp", np.stack([rr[-1] * q * np.cos(a), rr[-1] * q * np.sin(a), 1.35 + 0.012 * np.sin(q * 38) + 0 * a], -1) + o, end, cu=True, hd="u")
    for z0 in (0.16, 1.12):
        lathe("Hp%g" % z0, [(0.74, z0 - 0.09), (0.80, z0 - 0.09), (0.80, z0 + 0.09), (0.72, z0 + 0.09)], ir, n=140, at=o)
    # 곧은 자루 둘과 가로 손잡이
    for s in (-1, 1):
        x = s * 0.40
        tube("Pt%d" % s, np.array([(x, 0, 1.40), (x * 1.05, 0, 2.2), (x * 1.12, 0, 3.02)]), [0.085, 0.078, 0.085], wood("Pt%d" % s, 0.50), n=14)
    tube("Cr", np.array([(-1.02, 0, 3.02), (0, 0, 3.02), (1.02, 0, 3.02)]), [0.095, 0.085, 0.095], wood("Cr", 0.50), n=14)
    X = toward(A(1, 0, 0), A(0, 0, 1))
    for s in (-1, 1):
        tube("Gr%d" % s, coil(X, A(0, 0, 3.02), 0.105, s * 0.62, s * 0.96, 6), 0.036, rd, n=8)
    rubble("Rb", ((-1.32, -0.85, 0.08, 0.14), (1.30, -0.80, 0.09, 0.15), (-1.0, -1.15, 0.06, 0.09), (0.55, -1.42, 0.06, 0.10)), stone("Rb"), 33)

    def draw(B):
        for s in (-1, 1):
            for x, z0, z1 in ((1.08, 1.05, 1.70), (1.32, 0.85, 1.35)):
                pen(B, [(s * x, 0, z1), (s * x, 0, z0)], (1, 10, 2), 8)
    return marks(draw)
