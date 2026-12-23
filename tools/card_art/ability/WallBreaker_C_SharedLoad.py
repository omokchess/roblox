# -*- coding: utf-8 -*-
"""광인 — 방울 달린 광대 모자. 크게 날뛰고 크게 맞는다"""
from workshop import *


def build():
    look(el=9, side=0.68, fill=0.95)
    wh = mat("Wh", 0.95, 0.85, hd=True, sep=1.0, crease=False)
    dk, md = mat("Dk", 0.16, 0.8, hd=True, sep=0.85, crease=False), mat("Md", 0.52, 0.8, hd=True, sep=0.9, crease=False)
    br, ink = brass("Br", 0.82), black("In")
    # 뿔 셋: 머리통에서 솟아 끝이 늘어진다
    horn = (((-0.42, 0, 0.85), (-0.72, -0.02, 1.62), (-1.28, -0.05, 1.98), (-1.78, -0.08, 1.60), (-1.88, -0.10, 1.10), dk), ((0.42, 0, 0.85), (0.72, -0.02, 1.62), (1.28, -0.05, 1.98), (1.78, -0.08, 1.60), (1.88, -0.10, 1.10), wh),
            ((0.0, 0.05, 0.95), (0.03, 0.02, 1.75), (0.10, -0.05, 2.38), (0.46, -0.25, 2.62), (0.78, -0.38, 2.38), md))
    for i, h in enumerate(horn):
        *p, m = h
        c = spline(p, 90)
        t = np.linspace(0, 1, 90)
        r = np.interp(t, [0, 0.25, 0.6, 1], [0.60, 0.50, 0.30, 0.07]) * (1 + 0.035 * np.sin(t * 26))
        tube("Hn%d" % i, c, r, m, n=40)
        e = c[-1] + unit(c[-1] - c[-4]) * 0.16
        ball("Bb%d" % i, e, 0.175, br, 26)
        lathe("Br%d" % i, [(0.176, -0.02), (0.195, 0), (0.176, 0.02)], br, n=40, at=e)
        for s in (-1, 1):
            ball("Bh%d%d" % (i, s), e + A(0.055 * s, -0.150, -0.075), 0.034, ink, 10)
        tube("Bs%d" % i, np.array([e + A(-0.055, -0.158, -0.075), e + A(0.055, -0.158, -0.075)]), 0.014, ink, n=6)
    # 머리통과 톱니 깃
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    t = np.linspace(0, 1, 30)[:, None]
    R = np.interp(t, [0, 0.6, 1], [0.86, 0.88, 0.62])
    for s, m in ((0, dk), (1, wh)):
        k = (np.cos(a) >= -0.02) if s else (np.cos(a) <= 0.02)
        b = np.radians(np.linspace(-90, 90, 90)) + (0 if s else np.pi)
        grid("Hd%d" % s, np.stack([R * np.cos(b), 0.92 * R * np.sin(b), 0.32 + 0.85 * t + 0 * b], -1), m, hd="v")
    lathe("Bn", [(0.86, 0.26), (0.92, 0.27), (0.92, 0.44), (0.87, 0.46)], red("Bn"), n=130, R=np.diag([1, 0.92, 1]))
    n = 12
    for i in range(n):
        g0, g1 = 2 * np.pi * i / n, 2 * np.pi * (i + 1) / n
        u, v = np.meshgrid(np.linspace(-1, 1, 18), np.linspace(0, 1, 18))
        g = (g0 + g1) / 2 + u * (g1 - g0) / 2 * (1 - v)
        q = 0.88 + 0.46 * v
        grid("Pt%d" % i, np.stack([q * np.cos(g), 0.92 * q * np.sin(g), 0.30 - 0.20 * v ** 1.4], -1), (wh, dk)[i % 2], hd="v", solid=0.02)
        e = A(1.36 * np.cos((g0 + g1) / 2), 0.92 * 1.36 * np.sin((g0 + g1) / 2), 0.09)
        ball("Pb%d" % i, e, 0.072, br, 14)

    def draw(B):
        for x, z, s in ((-1.98, 0.75, -1), (1.98, 0.75, 1)):
            for q, w in ((0.0, 8), (0.16, 7)):
                pen(B, [(x + s * (0.10 + q), -0.1, z + 0.34), (x + s * (0.20 + q), -0.1, z + 0.10), (x + s * (0.10 + q), -0.1, z - 0.14)], (1, w, 1), 16)
        pen(B, [(1.12, -0.4, 2.50), (1.24, -0.4, 2.28), (1.16, -0.4, 2.06)], (1, 8, 1), 16)
    room((-2.35, 0, 0.8), (2.35, 0, 0.8))
    return marks(draw)
