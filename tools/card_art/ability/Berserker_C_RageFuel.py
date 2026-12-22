# -*- coding: utf-8 -*-
"""앙금 — 다 태우지 않고 남겨 둔 석탄통과 부삽. 속에 붉은 불기가 앉았다"""
import numpy as np
from lib import grid, lathe, mat, rock, spline, tube
from props import red, iron, look, A, wood, unit


def build():
    look(el=20, az=-16, side=0.70, fill=0.92)
    ir = iron("Sc", 0.46)
    dk = mat("Dk", 0.26, 0.4, 0.7, hd=True, sep=0.8)
    coal = mat("Coal", 0.13, 0.7, 0.1, axis=(0.3, 0.4, 1), sep=0.85)
    em = mat("Ember", 0.42, 0.8, axis=(0.3, 0.4, 1), red=True, sep=0.85)
    oak = wood("Hd", 0.70, hd=True)
    # 석탄통: 앞(-x)이 주둥이처럼 솟고 벌어졌다
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    t = np.linspace(0, 1, 60)[:, None]
    lip = np.clip(-np.cos(a), 0, 1) ** 1.6
    H = 1.32 + 0.42 * lip
    r0, r1 = 0.82, 1.18 + 0.62 * lip
    P = np.stack([(r0 + (r1 - r0) * t ** 1.2) * np.cos(a), (r0 + (np.minimum(r1, 1.18) - r0) * t ** 1.2) * np.sin(a), 0.16 + H * t], -1)
    grid("Sc", P, ir, cu=True, hd=None, solid=0.04)
    tube("Rim", P[-1], 0.050, dk, closed=True, n=10)
    lathe("Ft", [(0.70, 0), (0.86, 0.02), (0.80, 0.18), (0.72, 0.20)], dk, n=100)
    tube("Bd", P[24] * A(1.01, 1.01, 1), 0.035, dk, closed=True, n=8)
    h = spline([(0.10, -1.14, 1.38), (0.16, -1.02, 2.05), (0.22, -0.45, 2.52), (0.24, 0, 2.60), (0.22, 0.45, 2.52), (0.16, 1.02, 2.05), (0.10, 1.14, 1.38)], 90)
    tube("Hn", h, 0.045, dk, n=12)
    tube("Gr", h[36:54], 0.085, oak, n=14)
    rng = np.random.default_rng(3)
    k = 0
    for z, rad, m in ((1.22, 0.85, 13), (1.46, 0.60, 8), (1.66, 0.26, 3)):
        for i in range(m):
            g = 2 * np.pi * i / m + z
            rock("C%d" % k, (rad * np.cos(g) - 0.10, rad * np.sin(g) * 0.92, z), rng.uniform(0.26, 0.34), em if k in (8, 19, 15) else coal, 30 + k)
            k += 1
    # 부삽: 통 앞에 눕고 석탄 몇 덩이를 담았다
    o, d = A(-0.55, -1.75, 0.13), unit(A(1.0, -0.12, 0.10))
    s = np.cross(A(0, 0, 1), d)
    u, v = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(0, 1, 50))
    w = np.interp(v, [0, 0.12, 0.8, 1], [0.30, 0.42, 0.46, 0.34])
    B = o - d * 0.95 * (1 - v)[..., None] * 1.0 + s * (u * w)[..., None] + A(0, 0, 1) * (0.26 * np.abs(u) ** 3 * np.clip(v * 3, 0, 1) + 0.20 * np.clip((v - 0.86) / 0.14, 0, 1) ** 2)[..., None]
    grid("Bl", B, iron("Bl", 0.72, axis=(0.1, 1, 0.2)), solid=0.03)
    tube("Sh", np.linspace(o + A(0, 0, 0.10), o + d * 1.85 + A(0, 0, 0.06), 20), 0.060, oak, n=12)
    tube("ShR", np.linspace(o + d * 1.45 + A(0, 0, 0.07), o + d * 1.90 + A(0, 0, 0.06), 8), 0.090, red(), n=14)
    for i, (x, y, r) in enumerate(((-0.60, 0.06, 0.20), (-0.34, -0.10, 0.18), (-0.36, 0.18, 0.16))):
        rock("S%d" % i, o + d * x + s * y + A(0, 0, 0.14), r, coal, 60 + i)
