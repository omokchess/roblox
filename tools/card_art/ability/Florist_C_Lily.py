# -*- coding: utf-8 -*-
"""백합 — 한 줄기에 핀 백합 하나와 봉오리 둘"""
import numpy as np
from bloom import flower, frame, sheet
from greenery import field, greens, stamens, stem, strap
from lib import ball, grid, spline, tube, unit
from props import A, bow, red


def bud(name, p, d, L, r, m):
    """세모진 긴 봉오리"""
    R = frame(d)
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    q = spline([(0.02, 0, 0), (0.55, 0.10, 0), (0.85, 0.40, 0), (1.0, 0.68, 0), (0.62, 0.90, 0), (0.05, 1.0, 0)], 50)[:, :2]
    rr = q[:, :1] * r * (1 + 0.10 * np.cos(3 * a))
    grid(name, np.stack([rr * np.cos(a), rr * np.sin(a), q[:, 1:] * L + 0 * a], -1) @ R.T + p, m, cu=True, hd="v")


def build():
    field(el=6, side=0.68, fill=0.96)
    g = greens()
    c = stem("St", [(0.32, 0, -2.5), (0.16, 0, -1.3), (0.10, 0, -0.2), (0.02, 0.05, 0.72)], [0.085, 0.070], g.st)
    top = c[-1]
    # 핀 꽃
    ax = unit(A(-0.42, -1.0, 0.16))
    p = A(-0.42, -0.25, 0.92)
    stem("P0", [top - A(0, 0, 0.15), (top + p) / 2 + A(0, 0.05, 0.12), p], [0.055, 0.075], g.st, n=24)
    ln = [(0.05, 0.0), (0.20, 0.35), (0.62, 0.66), (1.10, 0.66), (1.42, 0.36)]
    W = [0.07, 0.20, 0.34, 0.30, 0.15, 0.010]
    flower("Pa", p, ax, 3, ln, W, g.w, phase=30, jit=0.2, seed=1, cup=0.22, wave=0.06, vein=8, ridge=0.032, ns=80, nt=31, k=1.02)
    flower("Pb", p + ax * 0.03, ax, 3, ln, np.array(W) * 1.12, g.w, phase=90, jit=0.2, seed=5, cup=0.22, wave=0.08, vein=8, ridge=0.032, ns=80, nt=31, k=1.02)
    stamens("Sm", p + ax * 0.25, ax, 6, 0.36, 0.72, g.st, g.eye, th=0.020, tip=0.01)
    R = frame(ax)
    rng = np.random.default_rng(0)
    for i in range(6):                             # 꽃밥: 가로로 달린 먹색 막대
        a = 2 * np.pi * (i + rng.uniform(-0.2, 0.2)) / 6
        q, z = 0.36 * rng.uniform(0.75, 1.08), 0.72 * rng.uniform(0.85, 1.1)
        e = p + ax * 0.25 + R @ A(q * np.cos(a), q * np.sin(a), z)
        t = R @ A(-np.sin(a), np.cos(a), 0)
        tube("An%d" % i, np.array([e - t * 0.085, e, e + t * 0.085]), 0.036, g.eye, n=10)
    tube("Ps", np.array([p + ax * 0.2, p + ax * 1.05 + A(0, 0, -0.06)]), 0.028, g.st, n=8)
    ball("Pt", p + ax * 1.06 + A(0, 0, -0.06), 0.065, g.lt, 14)
    # 봉오리 둘
    for i, (e, d, L, r) in enumerate(((A(0.72, -0.10, 1.15), A(0.55, -0.15, 0.85), 1.25, 0.24), (A(0.95, -0.05, 0.42), A(0.95, -0.2, 0.28), 0.98, 0.19))):
        stem("P%d" % (i + 1), [top - A(0, 0, 0.12 + 0.25 * i), (top + e) / 2 + A(0.08, 0, -0.10), e], [0.045, 0.050], g.st, n=24)
        bud("Bd%d" % i, e, unit(d), L, r, g.w)
    for i, (k, x, z, y) in enumerate(((66, 1.15, -0.30, -0.15), (52, -1.25, -0.40, -0.15), (40, 1.30, -1.10, -0.18), (28, -1.05, -1.35, -0.18), (14, 1.25, -1.90, -0.15), (74, -0.75, 0.05, 0.1))):
        b = c[k]
        t = A(x, y, z)
        strap("Lf%d" % i, [b, b * 0.55 + t * 0.45 + A(0, 0, 0.22), t], 0.135, g.lf if i % 2 else g.lt, up=(0, -0.85, 0.5))
    bow("Bow", c[33] + A(0, -0.15, 0), 0.60, red("Bow"), tails=((-0.45, -0.85), (0.55, -0.78)))
