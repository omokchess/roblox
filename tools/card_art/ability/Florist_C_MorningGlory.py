# -*- coding: utf-8 -*-
"""나팔꽃 — 받침대를 감고 오른 나팔꽃"""
import numpy as np
from greenery import field, greens, leaf, pot, stem
from lib import ball, grid, lathe, spline, tube, unit
from props import A, basis, red, wood


def trumpet(nm, p, ax, k, g):
    """나팔: 다섯 줄 별무늬와 살짝 모난 가장자리"""
    R = basis(unit(ax), A(1, 0, 0))
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    q = spline([(0.07, -0.80, 0), (0.09, -0.45, 0), (0.17, -0.18, 0), (0.42, 0.06, 0), (0.80, 0.16, 0), (1.0, 0.10, 0)], 60)[:, :2]
    f = np.linspace(0, 1, 60)[:, None] ** 3
    r = q[:, :1] * (1 + f * 0.055 * np.cos(5 * a))
    z = q[:, 1:] + f * 0.05 * np.cos(10 * a)
    grid(nm, np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) * k @ R.T + p, g.w, cu=True, hd="v", solid=0.02)
    for i in range(5):
        t = 2 * np.pi * i / 5
        e = A(np.cos(t), np.sin(t), 0)
        s = np.linspace(0, 1, 12)[:, None]
        o = np.interp(s[:, 0], [0, 0.5, 1], [0.0, 0.10, 0.145])
        P = (e * (0.20 + 0.72 * s) + o[:, None] * A(0, 0, 1) + A(0, 0, 0.0)) * k @ R.T + p
        tube("%sR%d" % (nm, i), P, np.linspace(0.055, 0.010, 12) * k, g.d, n=8)
    ball(nm + "T", p + R @ A(0, 0, -0.10) * k, 0.17 * k, g.eye, 14)
    tube(nm + "S", np.array([p + R @ A(0, 0, -0.1) * k, p + R @ A(0, 0, 0.12) * k]), 0.028 * k, g.dot, n=8)


def build():
    field(el=8, side=0.68, fill=0.95, ground=True)
    g = greens()
    pot(A(0, 0, 0), 0.62, 0.82)
    w = wood("Stake", 0.50, axis=(1, 0, 0.1), sep=0.9)
    S = [np.linspace(A(0.40 * np.cos(t), 0.36 * np.sin(t), 0.7), A(0.05 * np.cos(t), 0.05 * np.sin(t), 4.05), 10) for t in np.radians((-160, -30, 90))]
    for i, s in enumerate(S):                      # 삼각 받침대
        tube("Sk%d" % i, s, 0.045, w, n=10)
    tube("Tie", np.array([A(0, 0, 3.66), A(0, 0, 3.86)]), 0.135, red("Tie"), n=22)
    # 덩굴: 받침대 둘레로 네 바퀴
    t = np.linspace(0, 1, 260)
    a = 2 * np.pi * 3.4 * t - 1.2
    r = 0.48 * (1 - t) + 0.12
    v = np.stack([r * np.cos(a), r * np.sin(a), 0.75 + 3.05 * t], -1)
    tube("Vn", v, np.linspace(0.040, 0.022, 260), g.st, n=10)
    tube("Tp", spline([v[-1], v[-1] + A(0.10, 0, 0.30), v[-1] + A(0.32, 0, 0.42), v[-1] + A(0.30, 0, 0.22), v[-1] + A(0.18, 0, 0.26)], 40), np.linspace(0.022, 0.012, 40), g.st, n=8)
    F = ((0.48, -0.75, 2.05, A(0.35, -1, 0.25), 0.74), (-0.62, -0.72, 2.78, A(-0.40, -1, 0.25), 0.66), (0.44, -0.55, 3.40, A(0.45, -1, 0.40), 0.52), (-0.66, -0.72, 1.38, A(-0.45, -1, 0.10), 0.56))
    for i, (x, y, z, ax, k) in enumerate(F):
        p = A(x, y, z)
        ax = unit(ax)
        b = p - ax * 0.80 * k
        j = np.argmin(np.abs(v[:, 2] - z + 0.2) + 0.5 * np.linalg.norm(v[:, :2] - b[:2], axis=1))
        stem("Fs%d" % i, [v[j], (v[j] + b) / 2 + A(0, 0, -0.05), b], [0.026, 0.032], g.st, n=20)
        trumpet("T%d" % i, p, ax, k, g)
    L = ((-1.02, -0.35, 2.02, 0.80, g.lf), (1.12, -0.35, 2.72, 0.78, g.lf), (1.12, -0.40, 1.34, 0.82, g.lf), (-0.92, -0.25, 3.42, 0.62, g.lt), (0.12, -0.62, 1.12, 0.66, g.lt), (0.05, -0.55, 3.02, 0.50, g.lf))
    for i, (x, y, z, k, m) in enumerate(L):        # 심장 잎
        s = np.sign(x)
        q = A(x * 0.55, y, z + 0.10)
        j = np.argmin(np.linalg.norm(v - q, axis=1))
        stem("Ls%d" % i, [v[j], (v[j] + q) / 2 + A(0, 0, 0.06), q], [0.022, 0.020], g.st, n=16)
        d = unit(A(s * 0.85, -0.1, -0.45))
        leaf("Lf%d" % i, [q - d * 0.05, q + d * 0.25 * k + A(0, -0.05, 0.02), q + d * 0.60 * k + A(0, -0.04, 0), q + d * 1.0 * k], (0.1 * s, -1, 0.35), [0.24, 0.46, 0.36, 0.17, 0.010], m, g.mid, k=k)
    for i, (z, s) in enumerate(((2.40, 1), (3.12, -1))):    # 돌돌 말린 봉오리
        q = A(s * 0.40, -0.35, z)
        lathe("Bd%d" % i, [(0.001, 0), (0.075, 0.03), (0.085, 0.20), (0.05, 0.40), (0.005, 0.56)], g.g, n=30, at=q, R=basis(unit(A(s * 0.5, -0.4, 0.8)), A(1, 0, 0)))
