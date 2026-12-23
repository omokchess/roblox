# -*- coding: utf-8 -*-
"""완충 — 짚을 가득 채운 나무 상자에 고이 담긴 달걀 하나"""
from workshop import *


def build():
    look(el=24, az=-20, side=0.68, fill=0.94)
    oak, dk = wood("Oak", 0.66, axis=(0.1, 0.4, 1)), wood("Dk", 0.42, axis=(0.4, 0.2, 1))
    eg = mat("Eg", 1.0, 0.5, axis=(0.2, 0.3, 1), sep=1.25, crease=False)
    hay = [mat("Hy%d" % i, t, 0.9, hd=True, line=0.55, sep=0.8, crease=False) for i, t in enumerate((0.95, 0.72, 0.45))]
    W, D, H = 1.42, 1.02, 1.02
    for j in range(3):
        z = 0.18 + 0.33 * j
        for s in (-1, 1):
            board("F%d%d" % (j, s), (2 * W, 0.08, 0.29), oak, at=(0, s * D, z), seed=j + 5 * s)
            board("S%d%d" % (j, s), (2 * D, 0.08, 0.29), oak, rot((0, 0, 1), 90), at=(s * W, 0, z), seed=j + 9 * s)
    for x in (-W + 0.12, W - 0.12):
        board("P%g" % x, (0.99, 0.20, 0.06), dk, STAND @ rot((0, 0, 1), 90), at=(x, -D - 0.06, 0.52), seed=3)
        for z in (0.18, 0.51, 0.84):
            ball("N%g%g" % (x, z), (x, -D - 0.10, z), 0.040, black("N%g%g" % (x, z)), 8)
    board("In", (2 * W - 0.1, 2 * D - 0.1, 0.06), wood("In", 0.3), at=(0, 0, 0.72), grain=0)
    # 짚: 이리저리 굽은 가닥
    rng = np.random.default_rng(8)
    for i in range(260):
        g = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.45, 1.0) ** 0.7
        c = A(W * 0.90 * r * np.cos(g), D * 0.88 * r * np.sin(g), 0)
        c = A(np.clip(c[0] * 1.25, -W + 0.1, W - 0.1), np.clip(c[1] * 1.25, -D + 0.1, D - 0.1), 0)
        c[2] = 0.86 + 0.24 * (1 - (np.abs(np.hypot(c[0] / W, c[1] / D) - 0.55) / 0.6) ** 2) + rng.uniform(-0.08, 0.10)
        t = g + np.pi / 2 + rng.normal(0, 0.55)
        u = A(np.cos(t), np.sin(t), rng.uniform(-0.12, 0.22))
        L = rng.uniform(0.28, 0.52)
        out = A(np.cos(g), np.sin(g), 0)
        p = spline([c - u * L, c + A(0, 0, 0.09), c + u * L + out * rng.uniform(-0.05, 0.12) + A(0, 0, rng.uniform(-0.12, 0.05))], 12)
        tube("H%d" % i, p, 0.026, hay[i % 3 if i % 7 else 2], n=5)
    # 달걀
    v = np.linspace(0, np.pi, 70)[:, None]
    u = np.linspace(0, 2 * np.pi, 140, endpoint=False)[None]
    k = 0.60 * np.sin(v) * (1 - 0.13 * np.cos(v))
    E = np.stack([k * np.cos(u), k * np.sin(u), 0.80 * np.cos(v) + 0 * u], -1) @ (rot((0, 0, 1), -20) @ rot((0, 1, 0), 24)).T
    grid("Egg", E + A(0, -0.05, 1.42), eg, cu=True, hd="u")
    # 붉은 끈: 상자 모서리에 두른 띠
    strip("Rb", [(W * 0.30, -D - 0.055, 1.02), (W * 0.30, -D - 0.055, 0.5), (W * 0.30, -D - 0.055, 0.02)], (1, 0, 0), 0.09, red())
