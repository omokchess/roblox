# -*- coding: utf-8 -*-
"""얕은 상처 — 칼끝이 스쳐 실이 끊겨 떨어진 단추 하나(몸이 아니라 단추만 벤 결투의 첫 점수)"""
import numpy as np
from lib import grid, mat, noise3, rot, spline, sstep, tube
from props import A, look


def build():
    look(el=40, side=0.70, fill=0.86)
    horn = mat("Horn", 0.72, 0.45, 0.1, hd=True, sep=1.0)
    ink = mat("In", 0.0, 1.0, crease=False)
    red = mat("Thread", 0.36, 0.7, hd=True, red=True, sep=0.7)
    R = rot((1, 0, 0), 9) @ rot((0, 1, 0), 12)
    C = A(-0.35, 0.15, 0.50)
    n, nr = 480, 260
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]
    r = np.linspace(0.004, 1, nr)[:, None] * 1.45
    X, Y = r * np.cos(a), r * np.sin(a)
    h = 0.20 - 0.10 * (1 - sstep(0.88, 1.02, r)) + 0.09 * np.exp(-((r - 1.20) / 0.13) ** 2) - 0.20 * sstep(1.36, 1.45, r) ** 2 + 0.015 * np.exp(-((r - 0.80) / 0.03) ** 2)
    h = h + 0.012 * noise3(np.stack([X * 1.2, Y * 5, 0 * X], -1), 1, 3)
    H4 = [(s * 0.27, t * 0.27) for s in (-1, 1) for t in (-1, 1)]
    keep = np.ones(X.shape, bool)
    for x, y in H4:
        d = np.hypot(X - x, Y - y)
        keep &= d > 0.135
        h = h + 0.03 * np.exp(-((d - 0.17) / 0.04) ** 2)
    T = np.stack([X, Y, h], -1)
    grid("Top", T @ R.T + C, horn, cu=True, hd="u", keep=keep)
    k = np.linspace(0, 1, 14)[:, None, None]
    e = T[-1][None]
    side = e * (1 - k) + (e * A(0.96, 0.96, 0) - A(0, 0, 0.16)) * k
    side[..., :2] *= 1 + 0.035 * np.sin(np.pi * k)
    grid("Side", side @ R.T + C, horn, cu=True, hd="u")
    grid("Under", np.stack([X[::9], Y[::9], 0 * X[::9] - 0.06], -1) @ R.T + C, ink, cu=True)
    # 구멍을 건너는 실 두 가닥씩, 하나는 뚝 끊겨 솟았다
    loc = lambda q: np.asarray(q, np.float64) @ R.T + C
    for i, off in enumerate((-0.05, 0.05)):
        tube("X%d" % i, loc(spline([(-0.27 + off, -0.27, -0.05), (-0.24 + off, -0.22, 0.14), (0, off, 0.20), (0.24, 0.22 + off, 0.14), (0.27, 0.27 + off, -0.05)], 50)), 0.042, red, n=10)
    tube("Cut", loc(spline([(-0.27, 0.27, -0.05), (-0.25, 0.25, 0.16), (-0.12, 0.16, 0.42), (0.02, 0.20, 0.62), (0.05, 0.34, 0.78)], 60)), np.r_[np.full(48, 0.042), np.linspace(0.042, 0.015, 12)], red, n=10)
    # 떨어지며 늘어진 긴 실
    base = loc([(0.27, -0.27, -0.05), (0.27, -0.26, 0.15), (0.55, -0.50, 0.22), (1.05, -0.85, 0.30)])
    q = np.vstack([base, [(1.05, -1.10, 0.35), (1.35, -1.35, 0.05), (1.85, -1.10, 0.05), (1.95, -0.60, 0.05), (1.60, -0.50, 0.06), (1.55, -0.90, 0.10), (2.00, -1.30, 0.05), (2.45, -1.20, 0.05)]])
    p = spline(q, 260)
    tube("Tail", p, np.r_[np.full(240, 0.042), np.linspace(0.042, 0.022, 20)], red, n=10)
    d = p[-1] - p[-8]
    for i, (s, t) in enumerate(((0.10, 0.05), (0.0, 0.10), (-0.12, 0.04))):         # 끊긴 끝의 보풀
        tube("Fr%d" % i, spline([p[-1], p[-1] + d * 0.8 + A(0, s * 0.5, t * 0.6), p[-1] + d * 1.8 + A(0, s * 1.6, t)], 16), np.linspace(0.016, 0.006, 16), red, n=6)
