# -*- coding: utf-8 -*-
"""가르기 — 짚단에 꽂은 세 갈래 쇠스랑. 한 번에 세 줄을 가른다"""
from workshop import *


def build():
    look(el=8, az=-8, side=0.64, fill=0.96)
    ir, oak, rd = iron("Ir", 0.24), wood("Oak", 0.60, hd=True), red()
    hy = [mat("Hy%d" % i, t, 0.9, hd=True, sep=0.75, line=0.6, crease=False) for i, t in enumerate((0.96, 0.72, 0.44))]
    # 짚단: 가운데를 묶은 가닥 다발(누운 원통)
    rng = np.random.default_rng(5)
    c = A(0, 0.05, 0.66)
    for i in range(300):
        g = rng.uniform(0, 2 * np.pi)
        r = 0.56 * rng.uniform(0.55, 1) ** 0.5
        y, z = r * np.cos(g), r * np.sin(g)
        L = rng.uniform(1.10, 1.52)
        f = 1.22 + rng.uniform(-0.05, 0.20)
        p = spline([c + A(-L, y * f, max(z * f, -0.62)), c + A(-0.55, y * 1.05, z * 1.05), c + A(0, y * 0.90, z * 0.90), c + A(0.55, y * 1.05, z * 1.05), c + A(L + rng.uniform(-0.1, 0.1), y * f, max(z * f, -0.62))], 18)
        tube("H%d" % i, p, 0.034, hy[i % 2 if i % 5 else 2], n=5)
    sdf("Cr", lambda P: cap(P, A(-1.2, 0, 0), A(1.2, 0, 0), 0.50), A(-1.8, -0.6, -0.6), A(1.8, 0.6, 0.6), 0.05, hy[2], at=c)
    X = toward(A(1, 0, 0), A(0, 0, 1))
    for k in (-0.075, 0.0, 0.075):
        hoop("Bn%g" % k, c + A(k, 0, 0), X, 0.575, 0.048, rd, 70)
    # 쇠스랑: 세 갈래가 위에서 비스듬히 꽂혀 있다
    d = unit(A(0.34, -0.06, 0.94))
    w = unit(A(0.94, 0.0, -0.34))
    o = A(0.02, -0.30, 1.0)
    P = lambda x, y, q=0.0: o + w * x + d * y + A(0, q, 0)
    nk = P(0, 1.30)
    for s in (-1, 0, 1):
        q = spline([P(s * 0.46, -0.30), P(s * 0.48, 0.35), P(s * 0.46, 0.80), P(s * 0.28, 1.06), nk], 60) if s else np.linspace(P(0, -0.35), nk, 40)
        tube("Tn%d" % s, q, np.interp(np.linspace(0, 1, len(q)), [0, 0.25, 1], [0.012, 0.058, 0.072]), ir, n=12)
    lathe("Sk", [(0.075, -0.06), (0.12, 0.0), (0.115, 0.36), (0.085, 0.42)], ir, n=30, at=nk, R=toward(d))
    q = np.linspace(nk + d * 0.30, nk + d * 2.45, 60)
    tube("Hd", q + np.outer(0.03 * np.sin(np.linspace(0, 4, 60)), w), 0.078, oak, n=14, hd="v")
    ball("Kb", nk + d * 2.50, 0.10, oak, 14)
    for i in range(14):                            # 흩어진 짚
        g, x, y = rng.uniform(0, np.pi), rng.uniform(-1.6, 1.6), rng.uniform(-1.25, -0.75)
        u = A(np.cos(g), 0.6 * np.sin(g), 0)
        tube("Fl%d" % i, np.array([A(x, y, 0.02) - u * 0.17, A(x, y, 0.05), A(x, y, 0.02) + u * 0.17]), 0.020, hy[0], n=5)
