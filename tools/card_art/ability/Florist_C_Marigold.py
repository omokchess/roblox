# -*- coding: utf-8 -*-
"""메리골드 — 두 못에 늘어뜨린 메리골드 꽃줄. 겹겹이 뭉친 꽃송이를 구슬처럼 꿰었다"""
import numpy as np
from bloom import flower
from greenery import field, greens, leaf
from lib import ball, mat, tube, unit
from props import A, bow, iron, red


def build():
    field(el=3, side=0.73, fill=0.94)
    g = greens()
    fe = iron("Nail", 0.22)
    pw, ps = (mat(n, t, 0.8, hd=True, sep=1.1, crease=False, line=0.62) for n, t in (("MgW", 0.99), ("MgG", 0.80)))
    W, D = 1.50, 1.62                              # 반폭, 처진 깊이
    x = np.linspace(-W, W, 400)
    c = np.stack([x, 0 * x, 1.0 - D * (np.cosh(1.5) - np.cosh(1.5 * x / W)) / (np.cosh(1.5) - 1)], -1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])

    def pom(nm, p, ax, k, m, i):
        """꽃잎이 가운데까지 꽉 찬 공 모양 꽃"""
        for j, (n, r, z, w) in enumerate(((9, 1.0, -0.12, 0.37), (7, 0.74, 0.20, 0.33), (4, 0.42, 0.42, 0.30))):
            flower("%s%d_" % (nm, j), p, ax, n, [(0.05, z * 0.6), (r * 0.6, z + 0.09), (r, z - 0.02)], [w * 0.5, w, w], m, phase=j * 21 + i * 9, jit=0.12, seed=i * 5 + j, k=k, cup=0.30, blunt=0.5, notch=0.0, vein=0, ns=18, nt=11)
        ball(nm + "C", p + unit(ax) * 0.42 * k, 0.15 * k, pw, 12)
    n = 5
    for i in range(n):                             # 흰 꽃과 짙은 꽃을 번갈아
        t = (i + 0.5) / n
        q = c[np.searchsorted(L, L[-1] * t)]
        pom("P%d" % i, q + A(0, -0.12 - 0.05 * (i % 2), 0), A(0.10 * np.sin(i * 2.3), -1, 0.15 * np.cos(i * 1.7)), 0.58, ps if i % 2 else pw, i)
    for i, s in enumerate((-1, 1)):                # 못에서 곧게 늘어진 끝동: 꽃 하나, 잎 둘
        tube("Tl%d" % i, np.array([(s * W, 0, 1.0), (s * 1.60, 0, 0.4), (s * 1.62, 0, -0.55)]), 0.03, g.st, n=8)
        pom("Q%d" % i, A(s * 1.64, -0.10, -0.42), A(0.10 * s, -1, -0.10), 0.46, pw, 20 + i)
        for v in (-1, 1):
            leaf("Lf%d%d" % (i, v), [A(s * 1.64, 0, -0.66), A(s * 1.64 + v * 0.11, -0.05, -0.90), A(s * 1.64 + v * 0.17, -0.02, -1.16)], (0, -1, 0.2), [0.02, 0.11, 0.09, 0.005], g.lf, None, ns=26, nt=13)
        tube("Nl%d" % i, np.array([A(s * W, 0.1, 1.10), A(s * W, -0.50, 1.16)]), 0.05, fe, n=12)
        ball("Nh%d" % i, A(s * W, -0.54, 1.17), 0.12, fe, 16, sq=(1, 0.4, 1))
        bow("Bw%d" % i, A(s * W, -0.46, 0.96), 0.52, red("Bw%d" % i), tails=((-0.40, -0.55), (0.44, -0.50)))
