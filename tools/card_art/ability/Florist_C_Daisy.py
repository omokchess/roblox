# -*- coding: utf-8 -*-
"""데이지 — 모종삽 곁의 데이지 셋, 하나는 아직 봉오리"""
import numpy as np
from bloom import flower, frame, sheet
from greenery import field, greens, stem
from lib import ball, grid, mat, spline, tube, unit
from props import A, basis, iron, red, shaft, wood


def build():
    field(el=12, side=0.69, fill=0.95, ground=True)
    g = greens()
    so = mat("Soil", 0.14, 1.0, axis=(0.3, 0.2, 1), sep=0.9, crease=False)
    rng = np.random.default_rng(2)
    for i in range(120):                           # 흙무더기
        a, q = i * 2.39996, np.sqrt((i + 0.5) / 120)
        ball("So%d" % i, A(1.45 * q * np.cos(a), 0.62 * q * np.sin(a), 0.30 * (1 - q ** 2)), rng.uniform(0.09, 0.16), so, 9, sq=(1, 1, 0.8))
    F = ((-0.55, -0.22, 2.75, A(-0.25, -0.85, 0.55), 0.80), (0.42, -0.30, 2.05, A(0.15, -0.90, 0.45), 0.72))
    for i, (x, y, z, ax, k) in enumerate(F):
        ax = unit(ax)
        p = A(x, y, z)
        stem("St%d" % i, [(-0.32 + 0.22 * i, -0.05, 0.2), (x * 0.6 - 0.15, y * 0.5, z * 0.5), p - ax * 0.08], [0.050, 0.042], g.st)
        flower("Pa%d_" % i, p, ax, 19, [(0.22, 0.0), (0.55, 0.05), (0.86, 0.03), (1.08, -0.05)], [0.07, 0.115, 0.125, 0.09], g.w, phase=i * 7, jit=0.4, seed=i, k=k, cup=0.3, blunt=0.18, notch=0.03, vein=5, ridge=0.012, ns=40, nt=17)
        R = frame(ax)
        for j in range(44):
            a, q = j * 2.39996, 0.29 * np.sqrt((j + 0.5) / 44)
            ball("Ey%d_%d" % (i, j), p + R @ A(q * np.cos(a), q * np.sin(a), 0.13 - 0.9 * q ** 2) * k, 0.042 * k, g.d if j % 3 else g.g, 8)
    # 봉오리
    c = stem("Sb", [(-0.42, -0.02, 0.2), (-0.95, -0.10, 0.85), (-1.22, -0.15, 1.42)], [0.042, 0.036], g.st)
    d = unit(c[-1] - c[-8])
    for j in range(8):
        a = 2 * np.pi * j / 8
        e = frame(d) @ A(np.cos(a), np.sin(a), 0)
        sheet("Bs%d" % j, [c[-1] + e * 0.03, c[-1] + e * 0.17 + d * 0.14, c[-1] + e * 0.09 + d * 0.34], e, [0.04, 0.085, 0.01], g.lt, cup=0.3, ns=24, nt=11)
        sheet("Bp%d" % j, [c[-1] + e * 0.03 + d * 0.10, c[-1] + e * 0.12 + d * 0.30, c[-1] + e * 0.05 + d * 0.50], e, [0.03, 0.065, 0.03], g.w, cup=0.3, ns=24, nt=11)
    for i, (x, z, y, m) in enumerate(((-1.05, 0.62, -0.45, g.lt), (-0.62, 0.42, -0.72, g.lf), (0.02, 0.46, -0.78, g.lt), (0.42, 0.85, -0.20, g.lf), (-0.30, 0.98, 0.10, g.lf), (-1.20, 0.35, -0.30, g.lf))):   # 주걱 모양 밑동 잎
        b = A(-0.28, -0.15, 0.25)
        e = A(x, y, z)
        sheet("Lf%d" % i, [b, b * 0.55 + e * 0.45 + A(0, 0, 0.14), b * 0.2 + e * 0.8 + A(0, 0, 0.10), e], (0.1, -0.7, 0.7), [0.04, 0.08, 0.17, 0.12], m, blunt=0.25, saw=0.10, nsaw=9, vein=30, ridge=0.012, cup=0.2)
    # 모종삽: 흙에 비스듬히 꽂혔다
    D = unit(A(0.34, 0.05, 1))
    B = A(0.98, -0.42, 0.10)
    st = iron("Tr", 0.62, sep=0.9)
    s = np.linspace(0, 1, 50)[:, None]
    t = np.linspace(-1, 1, 41)[None]
    X = unit(np.cross(A(0, -1, 0.1), D))
    N = np.cross(D, X)
    w = np.interp(s, [0, 0.3, 0.7, 0.93, 1], [0.16, 0.27, 0.30, 0.24, 0.10])
    P = B + (s * 0.95)[..., None] * D + (w * t)[..., None] * X + (0.35 * w * t ** 2)[..., None] * N
    grid("Bl", P, st, hd="v", solid=0.03)
    q = B + D * 0.93
    tube("Nk", np.linspace(q - D * 0.10, q + D * 0.42, 12), 0.050, st, n=16)
    shaft("Hn", [(0.001, 0), (0.09, 0), (0.105, 0.06), (0.095, 0.25), (0.125, 0.55), (0.12, 0.80), (0.07, 0.92), (0.001, 0.94)], wood("Hn", 0.40, axis=(1, 0, 0.1)), at=q + D * 0.36, R=basis(D, X))
    tube("Hb", np.linspace(q + D * 0.42, q + D * 0.56, 5), 0.122, red("Hb"), n=24)
