# -*- coding: utf-8 -*-
"""흘리기 — 기울여 받친 우산. 빗줄기가 살을 타고 옆으로 미끄러진다"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, grid, lathe, mat, rot, spline, sstep, tube
from props import A, brass, look, wood


def build():
    look(el=8, side=0.58, fill=0.66, ground=False)
    R = rot((0, 1, 0), -24) @ rot((1, 0, 0), 12)
    silk = mat("Silk", 0.52, 0.7, hd=True, sep=0.95)
    trim = mat("Trim", 0.20, 0.7, hd=True, sep=0.8, crease=False)
    red = mat("Hook", 0.36, 0.6, hd=True, red=True, sep=0.75)
    rib = brass("Rib", 0.85, axis=R[:, 2], sep=0.7, line=0.7)
    oak = wood("Shaft", 0.40, axis=R[:, 2], sep=0.8)
    N = 8
    a = np.linspace(0, 2 * np.pi, 480, endpoint=False)[None]
    u = np.linspace(0.02, 1, 160)[:, None]
    k = ((a + np.pi / N) * N / (2 * np.pi)) % 1 - 0.5                         # 살 사이 자리(-0.5~0.5, 살 = ±0.5 … 여기선 0 이 살)
    mid = np.abs(k) * 2                                                       # 0 살 위, 1 두 살의 가운데
    th = np.radians(74) * u
    rad = 1.75 * np.sin(th) * (1 - 0.10 * mid ** 2 * u ** 2)
    h = 1.32 * np.cos(th) - 0.10 * mid ** 2 * u * (1 - 0.3 * u) + 0.16 * mid ** 2 * sstep(0.7, 1, u)
    C = A(0, 0, 1.2)
    P = np.stack([rad * np.cos(a), rad * np.sin(a), h + 0 * a], -1) @ R.T + C
    grid("Silk", P[:148], silk, cu=True, hd="u", solid=0.012)
    grid("Trim", P[146:], trim, cu=True, hd="u", solid=0.018)
    for i in range(N):
        g = 2 * np.pi * i / N - np.pi / N
        j = int(round((g % (2 * np.pi)) / (2 * np.pi) * 480)) % 480
        q = P[::6, j] + (P[::6, j] - C - R @ A(0, 0, 0.3)) * 0.012
        tube("Rib%d" % i, np.vstack([q, P[-1, j] + (P[-1, j] - P[-6, j]) * 1.6]), 0.026, rib, n=8)
    lathe("Tip", [(0.12, 1.28), (0.10, 1.36), (0.05, 1.42), (0.045, 1.68), (0.001, 1.74)], rib, n=24, at=C, R=R)
    tube("Shaft", np.array([(0, 0, 1.2), (0, 0, 0), (0, 0, -1.55)]) @ R.T + C, 0.050, oak, n=16)
    hook = spline([(0, 0, -1.45), (0, 0, -1.80), (0.06, 0, -2.02), (0.24, 0, -2.14), (0.42, 0, -2.04), (0.48, 0, -1.84)], 60)
    tube("Hook", hook @ R.T + C, 0.085, red, n=18)
    f = shot()
    B = np.zeros((RH, RW))
    o = px(C + R @ A(0, 0, 0.2))[0]
    s = np.linalg.norm(px(C + R @ A(0, 0, 1.32))[0] - o)
    # 비: 왼쪽 위에서 오른쪽 아래로 곧게 내리다가(손 자리), 우산 가까이서는 등을 타고 휜다
    d = unit_ = A(0.36, 0.93)
    for x, y, L, w in ((-1.55, -1.75, 0.55, 7), (-1.15, -2.05, 0.62, 8), (-0.78, -1.90, 0.40, 6), (-0.40, -2.18, 0.60, 8), (0.02, -1.98, 0.42, 6), (0.42, -2.12, 0.60, 8), (0.86, -1.86, 0.50, 7), (1.28, -1.70, 0.60, 8),
                       (-1.92, -1.20, 0.50, 7), (1.62, -1.15, 0.46, 6), (-2.02, -0.45, 0.40, 6)):
        p, L = o + s * A(x, y * 0.90), L * 0.62
        stroke(B, np.array([p, p + d * L * s * 0.5, p + d * L * s]), [1, w * 0.8, w])
    for q, w in (([(-0.62, -1.62), (-1.02, -1.34), (-1.42, -0.90), (-1.66, -0.40), (-1.74, 0.02)], 8), ([(-0.95, -1.62), (-1.38, -1.20), (-1.70, -0.72)], 6),
                 ([(0.10, -1.60), (0.62, -1.42), (1.10, -1.02), (1.44, -0.46), (1.62, 0.20)], 8), ([(0.62, -1.62), (1.12, -1.24), (1.48, -0.74)], 6),
                 ([(-1.76, 0.24), (-1.86, 0.55), (-2.02, 0.86)], 7), ([(1.68, 0.44), (1.82, 0.76), (2.02, 1.02)], 7), ([(1.50, 0.70), (1.60, 0.98)], 5)):
        stroke(B, spline([tuple(o + s * A(*v)) + (0,) for v in q], 60)[:, :2], [1, w, w, 1])
    f["black"] = B * back(f)
    return f
