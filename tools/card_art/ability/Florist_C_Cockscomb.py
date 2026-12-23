# -*- coding: utf-8 -*-
"""맨드라미 — 부채꼴 볏이 선 맨드라미. 곧은 부채 주름과 물결 윗단만(둥글게 뭉친 주름은 쓰지 않는다)"""
import numpy as np
from greenery import field, greens, leaf, stem
from lib import ball, grid, mat, unit
from props import A, bow, red


def build():
    field(el=6, side=0.66, fill=0.96)
    g = greens()
    B = A(0.0, -0.05, -0.35)
    # 부채: 아래 목에서 위로 갈수록 넓어지며 주름이 깊어진다
    u = np.linspace(-1, 1, 420)
    v = np.linspace(0, 1, 70)[:, None]

    def fan(nm, y, k, n, ph, m, h0):
        th = u * np.radians(66) * (0.35 + 0.65 * v ** 0.6)
        r = (0.18 + v * h0 * (1 - 0.20 * u ** 2 + 0.05 * np.sin(u * 9 + ph))) * k
        w = np.sin(u * np.pi * n + ph)
        r = r + 0.05 * k * v ** 6 * np.cos(u * np.pi * n * 2 + ph)
        P = np.stack([r * np.sin(th) * 1.08, y + 0.15 * w * v ** 1.6 - 0.10 * v ** 3, r * np.cos(th)], -1)
        grid(nm, P + B, m, hd="v", solid=0.03)
    fan("F0", 0.16, 1.0, 10, 0.4, g.g, 1.85)
    fan("F1", -0.06, 0.93, 9, 1.9, g.w, 1.80)
    fan("F2", -0.26, 0.66, 7, 0.2, g.w, 1.70)
    sd = mat("Sd", 0.24, 0.9, sep=0.8, crease=False, line=0.6)
    for i in range(70):                            # 목의 자잘한 씨꽃
        a, t = i * 2.39996, (i + 0.5) / 70
        x = (0.15 + 0.42 * t) * np.sin(a)
        ball("Sd%d" % i, B + A(x, -0.30 - 0.12 * np.cos(a * 1.3) * (1 - t), 0.02 + 0.52 * t), 0.050, sd if i % 3 else g.w, 8, sq=(0.8, 0.8, 1.2))
    c = stem("St", [(0.10, 0, -2.6), (0.02, 0, -1.6), (0.0, -0.05, -0.2)], [0.135, 0.15], g.st)
    W = [0.05, 0.24, 0.26, 0.15, 0.010]
    for i, (k, s, x, z, m) in enumerate(((72, -1, 1.30, 0.15, g.lf), (70, 1, 1.35, 0.05, g.lf), (46, 1, 1.30, -0.35, g.lt), (42, -1, 1.35, -0.45, g.lt), (18, -1, 1.10, -0.35, g.lf), (22, 1, 1.12, -0.28, g.lf))):
        p = c[k]
        leaf("Lf%d" % i, [p, p + A(s * x * 0.30, -0.12, 0.18), p + A(s * x * 0.68, -0.20, 0.16 + z * 0.4), p + A(s * x, -0.22, z)], (0.1 * s, -0.8, 0.6), W, m, g.mid)
    bow("Bow", c[33] + A(0, -0.22, 0), 0.74, red("Bow"), tails=((-0.42, -0.85), (0.52, -0.78)))
