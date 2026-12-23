# -*- coding: utf-8 -*-
"""코일 — 두 기둥 사이에 굵게 감긴 구리 코일. 가운데로 힘이 꿰뚫고 지난다"""
import numpy as np
from lib import ball, lathe, mat, tube, spline
from props import A, basis, board, brass, look, marks, pen, red, room, shaft, wood, iron


def build():
    look(el=15, az=-16, side=0.73, fill=0.92, violet=True)
    oak = wood("Oak", 0.40)
    cu = mat("Copper", 0.78, 0.3, 0.6, hd=True, sep=0.8)
    br = brass("Brass", 0.60)
    dk = iron("Dk", 0.24)
    board("Bs", (3.9, 1.7, 0.26), oak, at=(0, 0, 0.13), seed=3)
    z0, r, w = 1.42, 0.72, 1.12
    t = np.linspace(0, 1, 900)
    g = 2 * np.pi * 7 * t - np.pi / 2
    P = np.stack([-w + 2 * w * t, r * np.cos(g), z0 + r * np.sin(g)], -1)
    P = np.vstack([spline([(-1.62, 0, 0.72), (-1.40, -0.02, 0.70), P[0]], 24)[:-1], P, spline([P[-1], (1.40, 0.02, 0.70), (1.62, 0, 0.72)], 24)[1:]])
    tube("Coil", P, 0.105, cu, n=14)
    for s in (-1, 1):
        shaft("Po%d" % s, [(0.001, 0.26), (0.26, 0.26), (0.28, 0.32), (0.18, 0.40), (0.15, 0.62), (0.22, 0.66), (0.22, 0.80), (0.15, 0.84), (0.001, 0.86)], br, at=(s * 1.62, 0, 0), n=40, smooth=0)
        lathe("Nt%d" % s, [(0.001, 1.10), (0.12, 1.08), (0.17, 0.98), (0.12, 0.88), (0.001, 0.86)], red("Nt%d" % s, hd=False, axis=(0, 0, 1)), n=30, at=(s * 1.62, 0, 0))
    room((-2.5, 0, z0), (2.5, 0, z0), (0, 0, z0 + 1.35))

    def draw(B):                                   # 속을 꿰고 나와 밖으로 도는 힘줄
        for s in (-1, 1):
            for dz, L, wd in ((0.0, 1.30, 13), (0.28, 1.15, 9), (-0.28, 1.15, 9)):
                x0 = s * (w + 0.16)
                pen(B, [(x0, 0, z0 + dz * 0.7), (x0 + s * L * 0.5, 0, z0 + dz * 0.95), (x0 + s * L, 0, z0 + dz * 2.0)], (wd, wd, 2) if s > 0 else (wd, wd, 2), 24)
        for h, k in ((1.02, 10), (1.26, 8)):
            pen(B, [(-1.55, 0, z0 + h * 0.72), (-0.8, 0, z0 + h), (0, 0, z0 + h * 1.05), (0.8, 0, z0 + h), (1.55, 0, z0 + h * 0.72)], (1, k, k, 1), 50)
    return marks(draw)
