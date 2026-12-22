# -*- coding: utf-8 -*-
"""무거운 낙하 — 사슬 끊긴 쇠공이 떨어져 돌바닥에 반쯤 박혔다. 둘레 돌이 들리고 금이 뻗는다"""
import numpy as np
from gear import links
from lib import ball, fbm3, grid, mat, noise3, rock, spline, sstep, tube
from props import A, hoop, iron, look, marks, pen, red, rot, basis


def build():
    look(el=24, side=0.74, fill=0.88)
    ir = mat("Ball", 0.30, 0.35, 0.5, axis=(0.2, 0.1, 1), sep=0.95, crease=False)
    st = mat("Floor", 0.82, 0.95, axis=(0.25, 0.9, 0.3), sep=1.1)
    ink = mat("Crack", 0.0, 1.0, axis=(0, 0, 1), crease=False)
    ch = iron("Chain", 0.36, hd=True)
    ch = mat("Ch", 0.40, 0.35, 0.8, hd=True, sep=0.75)
    # 깨진 바닥: 방사형 금(손으로 준 각)으로 갈라져 조각마다 들렸다
    ang = np.radians([8, 47, 83, 128, 163, 201, 236, 272, 318, 345])
    r = np.linspace(0.92, 2.9, 110)[:, None]
    a = np.linspace(0, 2 * np.pi, 900, endpoint=False)[None]
    da = np.abs((a[..., None] - ang - 0.07 * np.sin(r[..., None] * 6 + np.arange(10)) + np.pi) % (2 * np.pi) - np.pi)
    near = da.min(-1) * r
    crack = near < 0.016 * (3.6 - r)
    pid = (np.sort(da, -1).argmin(-1) * 0 + np.searchsorted(np.sort(ang), (a % (2 * np.pi))[0])[None] % 10) + 0 * r.astype(int)
    lift = np.array([0.22, 0.10, 0.18, 0.08, 0.20, 0.12, 0.24, 0.14, 0.20, 0.08])[pid]
    edge = 1.75 / np.maximum(np.abs(np.cos(a + 0.35)), np.abs(np.sin(a + 0.35))) + 0.10 * noise3(np.stack([np.cos(a) * 3, np.sin(a) * 3, 0 * a], -1), 1, 4)
    z = 0.16 + lift * (1 - sstep(0.92, 1.9, r)) + 0.02 * fbm3(np.stack([r * np.cos(a), r * np.sin(a), 0 * r * a], -1), 2, 3, 3)
    P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    grid("Floor", P, st, cu=True, keep=~crack & (r < edge), solid=0.16)
    from lib import lathe
    lathe("Ink", [(0.001, 0.02), (1.70, 0.02)], ink, n=60)
    C = A(0.05, 0, 0.62)
    ball("Ball", C, 1.12, ir, n=90)
    t = C + A(0.10, -0.10, 1.12)
    hoop("Eye", t + A(0, 0, 0.12), basis(A(0.4, -1, 0), A(0, 0, 1)), 0.20, 0.062, ch)
    links("Ln", spline([t + A(0, 0, 0.32), t + A(0.10, -0.05, 0.62), t + A(0.42, -0.20, 0.80), t + A(0.85, -0.35, 0.55), t + A(1.05, -0.48, 0.05), t + A(1.20, -0.55, -0.45)], 80), ch, L=0.34, W=0.23, r=0.042)
    q = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    M = rot((0, 1, 0), -16)
    tube("Band", C + np.stack([1.125 * np.cos(q), 1.125 * np.sin(q), 0 * q + 0.0], -1) @ M.T, 0.055, red(), closed=True, n=10)
    for i, (x, y, k) in enumerate(((-1.35, -0.75, 0.20), (-1.05, -1.25, 0.12), (1.45, -0.65, 0.16))):
        rock("Rk%d" % i, (x, y, 0.20 + k * 0.5), k, st, 40 + i)

    def draw(B):
        for x, z0, z1, w in ((-1.0, 3.15, 2.1, 9), (-0.62, 3.35, 2.45, 11), (-0.24, 3.25, 2.55, 8)):
            pen(B, [(x, 0, z0), (x, 0, (z0 + z1) / 2), (x, 0, z1)], (1, w, w))
    return marks(draw)
