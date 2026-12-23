# -*- coding: utf-8 -*-
"""짧은 기도 — 손잡이 달린 접시 촛대에 얼마 남지 않은 몽당초"""
from workshop import *


def build():
    look(el=17, side=0.66, fill=0.95)
    br, dk = brass("Br", 0.74, crease=False), brass("Dk", 0.36)
    wx, rd = mat("Wx", 0.99, 0.8, axis=(0, 0, 1), sep=1.15, crease=False), red()
    fl = mat("Fl", 1.0, 0.9, hatch=False, glow=0.9)
    lathe("Ds", [(0.001, 0.0), (0.92, 0.0), (1.10, 0.10), (1.34, 0.26), (1.40, 0.30), (1.38, 0.36), (1.28, 0.30), (1.02, 0.13), (0.001, 0.10)], br, n=170)
    lathe("Rm", [(1.36, 0.27), (1.42, 0.29), (1.42, 0.36), (1.36, 0.38)], dk, n=170)
    lathe("Sk", [(0.001, 0.10), (0.58, 0.10), (0.52, 0.20), (0.40, 0.26), (0.38, 0.62), (0.48, 0.66), (0.48, 0.74), (0.38, 0.76), (0.30, 0.74)], dk, n=100)
    # 몽당초: 위가 우묵하고 테두리가 고르지 않다
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)[None]
    v = np.linspace(0, 1, 40)[:, None]
    edge = 1.20 + 0.05 * np.sin(a * 2 + 1) + 0.03 * np.sin(a * 5)
    grid("Wx", np.stack([0.335 * np.cos(a) + 0 * v, 0.335 * np.sin(a) + 0 * v, 0.70 + (edge - 0.70) * v], -1), wx, cu=True, hd="u")
    grid("Wt", np.stack([0.335 * (1 - v) * np.cos(a), 0.335 * (1 - v) * np.sin(a), edge - 0.10 * np.sin(v * np.pi / 2)], -1), wx, cu=True, hd="u")
    tube("Wk", np.array([(0, 0, 1.05), (0.01, 0, 1.22), (0.05, 0, 1.36)]), 0.030, black("Wk"), n=8)
    flame("Fm", (0.03, 0, 1.24), 1.18, 0.27, fl, red("Fc", hatch=False, glow=0.3), bend=0.10)
    # 고리 손잡이와 엄지받침, 붉은 끈
    t = np.linspace(np.radians(-150), np.radians(150), 60)
    hoop("Hd", (1.68, 0, 0.46), STAND, 0.30, 0.068, br, 70)
    board("Th", (0.42, 0.26, 0.05), br, rot((0, 1, 0), -16), at=(1.66, 0, 0.82), grain=0)
    strip("Rb", [(1.96, 0, 0.44), (2.02, -0.12, 0.24), (1.92, -0.30, 0.04), (1.62, -0.62, 0.03), (1.46, -0.92, 0.03)], [(0, 1, 0), (0, 1, 0.3), (0.8, 0.5, 0.3), (0.8, 0.5, 0), (0.8, 0.5, 0)], 0.075, rd, fork=0.10)
    # 초 끄는 고깔이 곁에 누웠다
    Q = toward(unit(A(-0.62, 0.28, 0.20)), A(0, 0, 1))
    c = A(-0.95, -1.18, 0.21)
    lathe("Sn", [(0.23, 0.0), (0.21, 0.10), (0.12, 0.34), (0.05, 0.48), (0.001, 0.50)], dk, n=60, at=c, R=Q)
    hoop("Sr", c, Q, 0.23, 0.030, br, 50)
    lathe("Si", [(0.001, 0.02), (0.20, 0.02)], black("Si"), n=30, at=c, R=Q)

    def draw(B):
        o = A(0.03, 0, 1.78)
        for i, g in enumerate(range(-10, 191, 25)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * 0.86, o + u * (1.22 if i % 2 == 0 else 1.08)], (10, 1), 8)
    room((0, 0, 3.05))
    return marks(draw)
