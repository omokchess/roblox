# -*- coding: utf-8 -*-
"""대역 배우 — 본체 대신 겨냥받으라고 띄워 두는 나무 오리(미끼 오리)"""
from workshop import *


def build():
    look(el=9, az=-10, side=0.73, fill=0.93, ground=False)
    bd = wood("Bd", 0.58, axis=(1, 0.1, 0.1), crease=False)
    hdm = mat("Hd", 0.16, 0.3, 0.2, axis=(0.2, 0.2, 1), sep=0.85, crease=False)
    wg = mat("Wg", 0.42, 0.7, axis=(0.9, 0.3, 0.3), sep=0.85, crease=False)
    bl, dk = mat("Bl", 0.90, 0.5, axis=(1, 0, 0.2), sep=0.9), black("Dk")
    y2 = lambda P: P * A(1, 1, 1)

    def body(P):
        d = ell(P, (0.10, 0, 0.62), (1.35, 0.66, 0.56))
        d = smin(d, cap(P, (1.0, 0, 0.78), (1.72, 0, 1.12), 0.30, 0.07), 0.22)             # 꼬리
        return np.maximum(d, 0.22 - P[:, 2])
    b = sdf("Bd", body, A(-1.5, -0.9, 0.1), A(2.0, 0.9, 1.6), 0.020, bd)
    sdf("Hd", lambda P: smin(cap(P, (-0.86, 0, 0.98), (-0.98, 0, 1.52), 0.34, 0.24), ell(P, (-1.06, 0, 1.74), (0.42, 0.33, 0.35)), 0.10), A(-1.7, -0.6, 0.6), A(-0.3, 0.6, 2.3), 0.016, hdm)
    sdf("Bl", lambda P: smin(ell(P, (-1.60, 0, 1.62), (0.36, 0.17, 0.075)), ell(P, (-1.46, 0, 1.68), (0.17, 0.15, 0.13)), 0.05), A(-2.1, -0.3, 1.3), A(-1.2, 0.3, 2.0), 0.012, bl)
    # 목의 붉은 테
    n = unit(A(-0.12, 0, 0.54))
    lathe("Cl", [(0.315, -0.09), (0.375, -0.07), (0.385, 0.0), (0.345, 0.07), (0.29, 0.09)], red(hd=True), n=70, at=A(-0.90, 0, 1.17), R=toward(n, A(1, 0, 0)))
    for s in (-1, 1):
        ball("Ew%d" % s, (-1.15, s * 0.285, 1.82), 0.085, bl, 16, sq=(1, 0.5, 1))
        ball("Ey%d" % s, (-1.16, s * 0.325, 1.82), 0.050, dk, 12, sq=(1, 0.5, 1))
    hit = caster(b)
    # 날개 — 옆구리에 덧붙인 깃 판 셋
    for k, (x0, x1, z0, z1) in enumerate(((-0.55, 0.62, 0.74, 0.62), (-0.20, 0.98, 0.86, 0.80), (0.15, 1.28, 0.99, 0.98))):
        c = np.linspace(0, 1, 26)
        up = np.stack([x0 + (x1 - x0) * c, 0 * c, z0 + (z1 - z0) * c + 0.17 * np.sin(np.pi * c ** 0.7)], -1)
        dn = np.stack([x0 + (x1 - x0) * c, 0 * c, z0 + (z1 - z0) * c - 0.15 * np.sin(np.pi * c ** 0.8)], -1)
        v = np.linspace(0, 1, 9)[:, None, None]
        G = (up[None] * (1 - v) + dn[None] * v).reshape(-1, 3)
        Q = hit(G, (0, 1, 0), 0.035 + 0.02 * k)
        if len(Q) == len(G):
            grid("Wg%d" % k, Q.reshape(9, 26, 3), (wg, bl, wg)[k], hd="u", solid=-0.03)
    # 밑의 추와 매단 닻줄
    board("Ke", (1.5, 0.16, 0.16), wood("Ke", 0.32, axis=(0.2, 0.2, 1)), at=(0.1, 0, 0.16), seed=3)

    def draw(B):
        for x0, x1, z, w in ((-2.05, -0.95, 0.10, 9), (-1.55, 1.55, -0.12, 10), (1.05, 2.15, 0.10, 9), (-0.75, 0.65, -0.34, 8)):
            x = np.linspace(x0, x1, 40)
            stroke(B, px(np.stack([x, 0 * x - 0.6, z + 0.045 * np.sin((x - x0) * 9)], -1)), (1, w, w, 1))
    room((-2.1, -0.6, 0.1), (2.2, -0.6, 0.1), (0, -0.6, -0.42))
    return marks(draw)
