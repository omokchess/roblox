# -*- coding: utf-8 -*-
"""자기 방벽 — 뒤에 버팀대를 괴어 땅에 세워 둔 커다란 방패. 혼자 서는 벽"""
from workshop import *


def build():
    look(el=7, az=-24, side=0.60, fill=0.96)
    wd, ir, br = mat("Wd", 0.86, 0.8, axis=(1, 0.1, 0.05), sep=1.05, crease=False), iron("Ir", 0.26), brass("Br", 0.85)
    oak, rd = wood("Oak", 0.45, hd=True), red(hd=False, axis=(0, 0, 1))
    M = rot((1, 0, 0), -7)
    P = lambda x, y, z: M @ A(x, y, z)

    def bulge(x):
        return -0.20 * np.cos(x * 1.15) - 0.22 * np.exp(-(x / 0.20) ** 2)
    W, H = 1.08, 3.1
    n, k = 200, 160
    u = np.linspace(-1, 1, n)[None]
    v = np.linspace(0, 1, k)[:, None]
    wz = W * (1 - 0.0 * v) * np.where(v > 0.86, np.sqrt(np.clip(1 - ((v - 0.86) / 0.22) ** 2, 0, 1)), 1) * np.where(v < 0.08, 0.90 + 1.25 * v, 1)
    x = u * wz
    z = v * H + 0.02
    groove = 0.018 * np.exp(-((((x / 0.36 + 0.5) % 1) - 0.5) / 0.035) ** 2)
    S = np.stack([x, bulge(x) + groove, z + 0 * x], -1) @ M.T
    grid("Sh", S, wd, hd="v", solid=-0.07)
    # 쇠테: 둘레와 가로띠 둘
    e = np.concatenate([np.stack([x[:, 0], z[:, 0]], -1), np.stack([x[-1], np.full(n, z[-1, 0])], -1), np.stack([x[::-1, -1], z[::-1, 0]], -1), np.stack([x[0, ::-1], np.full(n, z[0, 0])], -1)])
    E = np.stack([e[:, 0], bulge(e[:, 0]) - 0.02, e[:, 1]], -1) @ M.T
    tube("Rm", E[::4], 0.065, ir, n=10, closed=True)
    for z0 in (0.62, 2.35):
        xx = np.linspace(-W, W, 90)
        q = np.stack([xx, bulge(xx) - 0.03, 0 * xx + z0], -1) @ M.T
        strip("Bn%g" % z0, q[::6], (0, 0, 1), 0.085, ir, solid=0.03)
        for t in (-0.9, -0.55, 0.55, 0.9):
            ball("Rv%g%g" % (z0, t), P(t, bulge(t) - 0.07, z0), 0.052, br, 10)
    # 몸을 비스듬히 가로지르는 붉은 띠(겉면을 따라 휜다)와 가운데 쇠 배꼽
    xx = np.linspace(-0.97, 0.97, 120)
    zz = 1.50 + 0.62 * xx
    e = np.linspace(-0.17, 0.17, 7)[:, None]
    grid("Bd", np.stack([xx + 0 * e, bulge(xx) - 0.095 + 0 * e, zz + e], -1) @ M.T, rd, solid=0.02)
    lathe("Bo", [(0.30, -0.10), (0.30, 0.05), (0.22, 0.10), (0.16, 0.20), (0.001, 0.26)], ir, n=60, at=P(0, bulge(0) - 0.02, 1.50), R=M @ STAND)
    # 버팀대
    for s in (-1, 1):
        tube("Pr%d" % s, np.array([P(s * 0.55, 0.05, 2.2), A(s * 0.98, 1.55, 0.03)]), 0.07, oak, n=10)
    for i, (x0, y0) in enumerate(((-0.75, -0.55), (0.85, -0.50), (0.15, -0.70))):
        shard("Rk%d" % i, A(x0, y0, 0.06), 0.13, stone("Rk%d" % i), 4 + i)
