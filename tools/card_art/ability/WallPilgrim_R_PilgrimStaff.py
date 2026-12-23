# -*- coding: utf-8 -*-
"""순례 지팡이 — 길동무 셋: 갈고리 달린 긴 지팡이, 허리 잘록한 물 호리병, 붉은 끈의 조가비"""
from workshop import *


def build():
    look(el=3, side=0.62, fill=0.96, ground=False)
    oak, ir = wood("Oak", 0.52, hd=True), iron("Ir", 0.20)
    gd, sh, rd = mat("Gd", 0.62, 0.45, 0.1, axis=(0, 0, 1), sep=0.95, crease=False), mat("Sh", 0.98, 0.7, hd=True, sep=1.1, crease=False), red()
    d = unit(A(0.42, 0, 0.91))
    o = A(-0.78, 0, -1.75)
    n = 220
    t = np.linspace(0, 1, n)
    L = 3.75
    p = o + np.outer(t * L, d) + np.outer(0.03 * np.sin(t * 9), A(0.91, 0, -0.42))
    kn = sum(0.022 * np.exp(-((t - k) / 0.012) ** 2) for k in (0.18, 0.37, 0.55, 0.74))
    tube("Sf", p, 0.092 + kn + 0.008 * np.sin(t * 40), oak, n=16, hd="v")
    tube("Tp", np.array([o - d * 0.34, o - d * 0.10, o + d * 0.22]), [0.012, 0.075, 0.10], ir, n=14)
    lathe("Fr", [(0.10, 0.18), (0.125, 0.19), (0.125, 0.28), (0.10, 0.29)], ir, n=30, at=o, R=toward(d))
    e = o + d * L
    ball("Kb", e + d * 0.12, 0.19, oak, 20)
    lathe("Kc", [(0.09, -0.12), (0.14, -0.08), (0.14, -0.02), (0.09, 0.02)], ir, n=30, at=e, R=toward(d))
    k1 = o + d * L * 0.80
    ball("K2", k1, 0.145, oak, 18, sq=(1, 1, 0.8))
    # 갈고리
    q = k1 + d * 0.16
    r = A(0.91, 0, -0.42)
    tube("Hk", spline([q, q + r * 0.22 + d * 0.02, q + r * 0.36 - d * 0.10, q + r * 0.32 - d * 0.26, q + r * 0.20 - d * 0.28], 30), 0.035, ir, n=10)
    # 호리병: 갈고리에 붉은 끈으로 걸려 곧게 늘어졌다
    h = q + r * 0.30 - d * 0.26
    top = h + A(0.0, -0.05, -0.34)
    prof = [(0.001, 0.02), (0.075, 0.0), (0.08, -0.10), (0.10, -0.16), (0.26, -0.34), (0.30, -0.52), (0.20, -0.74), (0.17, -0.80), (0.32, -0.98), (0.47, -1.28), (0.42, -1.58), (0.22, -1.74), (0.001, -1.77)]
    lathe("Gd", spline(np.array([(a, b, 0) for a, b in prof]), 140)[:, :2], gd, n=120, at=top)
    lathe("Ck", [(0.001, 0.13), (0.06, 0.12), (0.07, 0.0), (0.001, -0.02)], oak, n=24, at=top)
    for z in (-0.755, -0.80):
        hoop("Gr%g" % z, top + A(0, 0, z), FLAT, 0.195, 0.034, rd, 50)
    tube("Gs", spline([h + A(0, -0.02, 0.02), h + A(-0.16, -0.12, -0.34), top + A(-0.24, -0.16, -0.52), top + A(-0.16, -0.12, -0.76)], 40), 0.026, rd, n=8)
    tube("Gt", spline([h + A(0, -0.02, 0.02), h + A(0.16, -0.12, -0.34), top + A(0.24, -0.16, -0.52), top + A(0.16, -0.12, -0.76)], 40), 0.026, rd, n=8)
    # 조가비: 지팡이 가운데에 맨 부채꼴 껍데기
    c = o + d * L * 0.40 + A(-0.46, -0.20, -0.16)
    m = o + d * L * 0.46
    a = np.linspace(-1, 1, 260)[None]
    v = np.linspace(0.02, 1, 70)[:, None]
    g = a * np.radians(68)
    rr = 0.92 * v * (1 - 0.10 * np.abs(a) ** 3) * (1 + 0.035 * np.cos(a * 9 * np.pi) * v ** 3)
    y = -0.24 * np.sin(np.pi * np.clip(v * 0.80 + 0.10, 0, 1)) * (1 - 0.55 * a ** 2) - 0.050 * np.cos(a * 9 * np.pi) * v
    S = np.stack([rr * np.sin(g), y, 0.42 - rr * np.cos(g)], -1)
    grid("Sh", S + c, sh, hd="v", solid=-0.03)
    for s in (-1, 1):
        cutout("Er%d" % s, [(0, 0.06), (s * 0.30, 0.04), (s * 0.24, -0.16), (0, -0.14)], 0.03, sh, STAND, c + A(0, -0.04, 0.42), r=0.01, vox=0.01)
    tube("Sr", spline([m + A(0, -0.1, 0), m + A(-0.20, -0.16, -0.06), c + A(0, -0.10, 0.44)], 20), 0.030, red("Sr"), n=8)
    for k in (-0.05, 0.02, 0.09):
        hoop("Sw%g" % k, m + d * k, toward(d), 0.105, 0.032, red("Sw%g" % k), 40)
