# -*- coding: utf-8 -*-
"""흡수 — 쏟아지는 빛을 오목한 접시로 모아 한 점에 거두는 집광 접시"""
import numpy as np
from gear import px
from lib import ball, grid, lathe, mat, tube, unit
from props import A, basis, beam, brass, iron, look, marks, pen, red, room, rot, shaft


def build():
    look(el=10, side=0.72, fill=0.92)
    dish = mat("Dish", 0.92, 0.35, 0.2, hd=True, sep=1.0, crease=False)
    rim = brass("Rim", 0.62, axis=(0.4, 0.2, 1))
    ir = iron("Iron", 0.32, axis=(0.2, 0.3, 1))
    st = mat("Strut", 0.40, 0.4, 0.6, hd=True, sep=0.75)
    ax = unit(A(-0.52, -0.66, 0.54))
    R = basis(ax, A(0, 0, 1))
    C = A(0.35, 0.1, 1.95)
    r = np.linspace(0.02, 1.45, 60)[:, None]
    a = np.linspace(0, 2 * np.pi, 180, endpoint=False)[None]
    h = 0.34 * r ** 2 + 0 * a
    seam = 0.012 * (np.abs(np.sin(a * 8)) < 0.05)
    grid("Dish", np.stack([r * np.cos(a), r * np.sin(a), h - seam], -1) @ R.T + C, dish, cu=True, hd="v", solid=0.05)
    q = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    H = 0.34 * 1.45 ** 2
    tube("Rim", np.stack([1.46 * np.cos(q), 1.46 * np.sin(q), 0 * q + H], -1) @ R.T + C, 0.055, rim, closed=True, n=10)
    F = C + ax * 1.02
    for k in range(3):
        g = np.radians(30 + 120 * k)
        tube("St%d" % k, np.linspace(C + R @ A(1.43 * np.cos(g), 1.43 * np.sin(g), H), F, 12), 0.030, st, n=8)
    ball("Focus", F, 0.17, red("Red", hd=False, axis=(0, 0, 1)), n=24)
    beam("Arm", C + ax * -0.05, C - ax * 0.55, (0.26, 0.26), ir)
    b = C - ax * 0.55
    shaft("Post", [(0.001, 0), (0.80, 0), (0.84, 0.07), (0.70, 0.18), (0.24, 0.30), (0.15, 0.55), (0.13, b[2] - 0.25), (0.22, b[2] - 0.12), (0.22, b[2] + 0.12), (0.001, b[2] + 0.2)], ir, at=(b[0], b[1], 0), smooth=0)

    G = [(1.05 * np.cos(g), 1.05 * np.sin(g)) for g in np.radians([90, 210, 330])]      # 살대 사이로 드는 빛 셋
    hits = [C + R @ A(u, v, 0.34 * (u * u + v * v) + 0.03) for u, v in G]
    room(*[p + ax * 1.9 for p in hits])

    def over(O):
        # 밖에서 와 접시에 닿고 초점으로 모이는 빛
        for p in hits:
            far = p + ax * 1.8
            pen(O, [far, (far + p) / 2, p], (3, 9, 9), 30)
            pen(O, [p, (p + F) / 2, F + (p - F) * 0.14], (8, 7, 5), 30)
    return marks(lambda B: None, over)
