# -*- coding: utf-8 -*-
"""풀린 매듭 — 끈이 풀려 양옆으로 늘어진 목 긴 구두. 옥죄던 것이 풀렸다"""
from workshop import *


def build():
    look(el=11, az=-42, side=0.66, fill=0.95)
    lt = mat("Lt", 0.42, 0.35, 0.15, axis=(0.15, 0.2, 1), sep=0.9, crease=False)
    dk = mat("Sole", 0.12, 0.6, axis=(0, 0, 1), sep=0.85)
    tg = mat("Tg", 0.80, 0.7, axis=(0.2, 0.1, 1), sep=0.95, crease=False)
    br, ink = brass("Br", 0.85, line=0.7), black("In")
    # 발끝 -x. 목(뒤)과 발등이 이어지는 몸
    top = 2.35

    def solid(P, g=0.0):
        x, y, z = P.T
        # 목: 앞뒤로 긴 타원 통
        cx = np.interp(z, [0.6, 1.2, top], [0.52, 0.50, 0.58])
        rx = np.interp(z, [0.6, 1.0, 1.6, top], [0.50, 0.42, 0.46, 0.56])
        ry = np.interp(z, [0.6, 1.0, 1.6, top], [0.36, 0.32, 0.36, 0.42])
        k = np.hypot((x - cx) / (rx - g), y / (ry - g))
        d = np.maximum((k - 1) * (ry - g), z - top)
        d = np.maximum(d, 0.4 - z)
        Q = np.stack([x, y, z], -1)
        f = chain(Q, [(0.62, 0, 0.56), (0.05, 0, 0.60), (-0.70, 0, 0.44), (-1.15, 0, 0.42)], [0.42 - g, 0.42 - g, 0.34 - g, 0.35 - g])
        d = smin(d, f, 0.22)
        return np.maximum(d, 0.20 - z)

    def f(P):
        x, y, z = P.T
        d = solid(P)
        d = np.maximum(d, -np.maximum(solid(P, 0.055), 1.1 - z))                         # 속이 빈 목
        # 앞트임: 발등 위를 따라 벌어진 틈
        half = np.interp(z, [0.86, 1.2, top], [0.02, 0.10, 0.26])
        d = np.maximum(d, -np.maximum(np.maximum(np.abs(y) - half, x - 0.42), 0.88 - z))
        return d
    b = sdf("Boot", f, A(-1.65, -0.6, 0.15), A(1.3, 0.6, 2.5), 0.017, lt)
    sdf("In", lambda P: np.maximum(solid(P, 0.09), P[:, 2] - 1.9), A(-1.6, -0.6, 0.3), A(1.3, 0.6, 2.2), 0.03, ink)
    # 혀
    u, v = np.meshgrid(np.linspace(-1, 1, 20), np.linspace(0, 1, 40))
    zt = 0.92 + 1.68 * v
    xt = np.interp(zt, [0.9, 1.05, 1.3, 1.6, 2.35, 2.6], [-0.10, 0.02, 0.10, 0.12, 0.08, -0.06])
    grid("Tg", np.stack([xt + 0.10 * u ** 2, u * np.interp(v, [0, 1], [0.12, 0.31]), zt], -1), tg, hd="u", solid=0.04)
    # 밑창과 굽
    sole = np.array([(-1.52, 0.0), (-1.38, 0.28), (-0.90, 0.37), (-0.30, 0.30), (0.30, 0.31), (0.85, 0.36), (1.06, 0.20), (1.10, 0.0)])
    sole = np.vstack([sole, sole[::-1][1:-1] * [1, -1]])
    cutout("Sl", spline(np.c_[sole, 0 * sole[:, 0]], 90, closed=True)[:, :2], 0.055, dk, FLAT, (0, 0, 0.215), r=0.03)
    cutout("Hl", spline(np.c_[[(0.28, 0.27), (0.85, 0.33), (1.04, 0.0), (0.85, -0.33), (0.28, -0.27)], np.zeros(5)], 60, closed=True)[:, :2], 0.09, dk, FLAT, (0, 0, 0.09), r=0.02)
    # 끈구멍과 끈(아래 셋은 엇갈리고, 위 둘은 풀렸다)
    Z = (1.02, 1.26, 1.52, 1.82, 2.12)
    hole = {}
    for s in (-1, 1):
        for j, z in enumerate(Z):
            w = np.interp(z, [0.86, 1.2, top], [0.02, 0.10, 0.26]) + 0.085
            cx = np.interp(z, [0.6, 1.2, top], [0.52, 0.50, 0.58])
            rx = np.interp(z, [0.6, 1.0, 1.6, top], [0.50, 0.42, 0.46, 0.56])
            ry = np.interp(z, [0.6, 1.0, 1.6, top], [0.36, 0.32, 0.36, 0.42])
            x = cx - rx * np.sqrt(max(1 - (w / ry) ** 2, 0.01))
            if z < 1.1:
                x -= 0.12
            hole[s, j] = A(x - 0.03, s * w, z)
            hoop("Ho%d%d" % (s, j), hole[s, j], toward(A(-1, s * 0.6, 0.1), A(0, 0, 1)), 0.045, 0.018, br, 24)
    rd = red()
    for j in range(3):
        for s in (-1, 1):
            a, e = hole[s, j], hole[-s, j + 1]
            m = (a + e) / 2 + A(-0.07 - 0.03 * (s > 0), 0, 0)
            tube("Lc%d%d" % (j, s), spline([a, m, e], 16), 0.028, rd, n=8)
    tube("Lb", spline([hole[-1, 0], (hole[-1, 0] + hole[1, 0]) / 2 + A(-0.07, 0, 0), hole[1, 0]], 12), 0.028, rd, n=8)
    g = 0.035
    tube("E1", spline([hole[-1, 3], hole[-1, 3] + A(-0.28, -0.12, 0.10), (-0.55, -0.42, 1.52), (-0.62, -0.62, 0.80), (-0.75, -0.78, 0.12), (-1.05, -1.00, g), (-1.32, -0.78, g), (-1.62, -0.98, g)], 90), 0.028, rd, n=8)
    tube("E2", spline([hole[1, 3], hole[1, 3] + A(-0.34, 0.02, 0.14), (-0.78, 0.22, 1.58), (-0.98, 0.42, 1.05), (-1.25, 0.55, 0.30), (-1.62, 0.42, g), (-1.98, 0.62, g)], 90), 0.028, rd, n=8)
    for p, d in (((-1.62, -0.98, g), (-0.8, -0.5, 0)), ((-1.98, 0.62, g), (-0.9, 0.4, 0))):
        tube("Ag%g" % p[0], np.array([A(*p), A(*p) + unit(A(*d)) * 0.16]), 0.040, br, n=8)
