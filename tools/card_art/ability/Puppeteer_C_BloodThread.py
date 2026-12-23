# -*- coding: utf-8 -*-
"""피 묻은 실 — 줄무늬 목도리를 뜨다 만 대바늘 둘과 붉은 털실 뭉치"""
from workshop import *


def build():
    look(el=13, side=0.66, fill=0.94)
    nd = wood("Nd", 0.72, axis=(1, 0.1, 0.4), sep=0.8)
    kn = [mat("K%d" % i, t, 0.9, hd=True, sep=0.75, crease=False, line=0.6) for i, t in enumerate((0.95, 0.25))]
    rd = red("Kr", line=0.7)
    # 짜던 목도리: 코 하나하나가 V 자 — 줄마다 실 두 가닥을 엮는다
    n, m = 13, 15
    X = lambda u, v: A(-1.45 + 1.72 * u + 0.10 * np.sin(v * 5) * v, -0.18 - 0.16 * np.sin(v * 3.0) , 2.12 - 0.16 * u - 1.86 * v + 0.02 * np.sin(u * 7))
    for j in range(m):
        mt = kn[1] if j in (3, 4, 10, 11) else (rd if j in (6, 7) else kn[0])
        P = []
        for i in range(n):
            for du, dv, dy in ((0.05, -0.30, 0.02), (0.28, 0.10, -0.03), (0.50, 0.48, -0.045), (0.72, 0.10, -0.03), (0.95, -0.30, 0.02)):
                P.append(X((i + du) / n, max((j + 0.5 + dv) / m, 0.0)) + A(0, dy, 0))
        tube("Kt%d" % j, spline(P, n * 22), 0.053, mt, n=8)
    u, v = np.meshgrid(np.linspace(0.01, 0.99, 30), np.linspace(0.02, 0.98, 30))
    B = np.array([[X(a, b) + A(0, 0.07, 0) for a, b in zip(ra, rb)] for ra, rb in zip(u, v)])
    grid("Bk", B, mat("Bk", 0.30, 0.9, axis=(0, 0, 1), sep=0.9, crease=False), hd="u")
    # 대바늘 둘: 하나는 코를 꿰고, 하나는 비껴 들어간다
    a, b = A(-1.95, -0.16, 2.24), A(1.10, -0.16, 1.92)
    tube("N1", np.linspace(a, b, 30), np.interp(np.linspace(0, 1, 30), [0, 0.92, 1], [0.062, 0.062, 0.012]), nd, n=12)
    ball("H1", a, 0.14, mat("H1", 0.15, 0.4, axis=(0, 0, 1)), 18)
    a2, b2 = A(1.55, -0.42, 2.95), A(-0.20, -0.32, 1.80)
    tube("N2", np.linspace(a2, b2, 30), np.interp(np.linspace(0, 1, 30), [0, 0.92, 1], [0.062, 0.062, 0.012]), nd, n=12)
    ball("H2", a2, 0.14, mat("H2", 0.15, 0.4, axis=(0, 0, 1)), 18)
    for i in range(n):                             # 바늘에 걸린 코
        p = a + (b - a) * (0.17 + 0.56 * (i + 0.5) / n)
        hoop("Lp%d" % i, p + A(0, 0, -0.02), toward(A(1, 0, -0.1), A(0, 0, 1)), 0.092, 0.034, kn[0], 24)
    # 털실 뭉치
    c, r = A(1.22, -0.10, 0.52), 0.52
    ball("Cr", c, r - 0.05, mat("Cr", 0.05, 1.0), 24)
    t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    rng = np.random.default_rng(6)
    for j, (ax, k, wid, up) in enumerate((((0.1, -0.35, 1.0), 9, 0.95, 0.0), ((0.95, -0.5, 0.45), 7, 0.60, 0.03), ((-0.8, -0.4, 0.62), 6, 0.45, 0.06))):
        R = toward(A(*ax), A(0, 1, 0.3))
        for i in range(k):
            h = wid * (2 * (i + 0.5) / k - 1)
            q = np.sqrt(max(1 - h * h, 0.02))
            tube("Bl%d_%d" % (j, i), c + np.stack([q * np.cos(t), q * np.sin(t), 0 * t + h], -1) @ R.T * (r + up), 0.055, kn[0], closed=True, n=8)
    tube("Tl", spline([c + A(-0.30, -0.42, -0.10), (0.62, -0.75, 0.05), (0.25, -0.70, 0.05), (0.42, -0.45, 0.5), (0.52, -0.30, 1.30), (0.38, -0.24, 1.92)], 80), 0.045, kn[0], n=8)
