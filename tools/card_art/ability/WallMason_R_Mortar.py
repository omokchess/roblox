# -*- coding: utf-8 -*-
"""회반죽 — 수북이 담은 회반죽 통과 꽂아 둔 흙손. 벽이 헐린 자리를 메운다"""
from workshop import *


def build():
    look(el=17, az=-10, side=0.64, fill=0.95)
    oak, ir = mat("Oak", 0.62, 0.8, hd=True, sep=0.9), iron("Ir", 0.22)
    mt = mat("Mt", 1.0, 0.95, axis=(0.3, 0.4, 1), sep=1.15)
    n = 16
    a = np.linspace(0, 2 * np.pi, n * 14, endpoint=False)[None]
    z = np.linspace(0, 1.15, 30)[:, None]
    gap = 0.030 * np.exp(-((((a * n / (2 * np.pi)) % 1) - 0.5) / 0.06) ** 2)          # 통널 사이 골
    r = 0.92 + 0.24 * z / 1.15 - gap
    grid("Tb", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1), oak, cu=True, hd="v")
    lathe("Rm", [(1.16, 1.12), (1.17, 1.18), (1.06, 1.19), (1.04, 1.10)], oak, n=120)
    for z0 in (0.22, 0.86):
        rr = 0.92 + 0.24 * z0 / 1.15
        lathe("Hp%g" % z0, [(rr, z0 - 0.07), (rr + 0.035, z0 - 0.07), (rr + 0.045, z0 + 0.07), (rr + 0.01, z0 + 0.07)], ir, n=140)
    # 귀 둘과 밧줄 손잡이
    for s in (-1, 1):
        board("Er%d" % s, (0.26, 0.10, 0.62), oak, at=(s * 1.12, 0, 1.22), grain=0)
    # 수북한 반죽: 흙손으로 뜬 결
    u = np.linspace(0, 2 * np.pi, 200, endpoint=False)[None]
    v = np.linspace(0, 1, 60)[:, None]
    E = np.stack([v * np.cos(u), v * np.sin(u), 0 * u + 0 * v], -1)
    hgt = 0.62 * (1 - v ** 2.0) ** 0.8 * (1 + 0.20 * fbm3(E, 2.2, 4, 3)) + 0.05 * np.sin(v * 13 + 2.0 * np.sin(u * 2)) * (1 - v)
    grid("Mo", np.stack([1.06 * v * np.cos(u), 1.06 * v * np.sin(u), 1.10 + hgt], -1), mt, cu=True)
    # 흙손: 마름모 날이 반죽에 꽂히고 목이 꺾여 자루로
    d = unit(A(0.50, -0.10, 0.86))
    X = unit(A(0.80, -0.36, -0.46) - d * (A(0.80, -0.36, -0.46) @ d))
    R = np.stack([X, d, np.cross(X, d)], 1)
    tip = A(0.02, -0.18, 1.35)
    st = mat("Bl", 0.72, 0.28, 0.7, axis=d, sep=0.95)
    cutout("Bl", [(0, 0), (0.42, 0.62), (0.34, 1.04), (0, 1.16), (-0.34, 1.04), (-0.42, 0.62)], 0.022, st, R, tip, r=0.012)
    e = tip + d * 1.10
    nz = R[:, 2] * (1 if R[1, 2] < 0 else -1)
    tube("Tg", spline([e - d * 0.25 + nz * 0.03, e + nz * 0.10, e + nz * 0.26 + d * 0.06, e + nz * 0.30 + d * 0.22], 30), 0.055, ir, n=12)
    g = e + nz * 0.30 + d * 0.20
    shaft("Hd", [(0.001, 0), (0.09, 0.0), (0.10, 0.06), (0.085, 0.16), (0.125, 0.45), (0.13, 0.62), (0.10, 0.80), (0.001, 0.84)], red(hd=False, axis=d), at=g, R=toward(d), n=30)
    rubble("Dr", ((-0.75, -1.05, 0.05, 0.14), (-0.42, -1.25, 0.04, 0.09), (0.85, -1.05, 0.05, 0.12)), mt, 9)
