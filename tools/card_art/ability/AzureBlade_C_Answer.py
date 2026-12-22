# -*- coding: utf-8 -*-
"""도발 응수 — 날아온 깃털공을 되받아치는 나무 채(하고이타). 공은 막 채를 떠났다"""
import numpy as np
from gear import px, rays
from bloom import sheet
from lib import ball, mat, rot, tube, unit
from props import A, STAND, basis, coil, cutout, look, marks, pen, red, wood


def build():
    look(el=6, side=0.70, fill=0.92, ground=False)
    oak = wood("Oak", 0.76, axis=(0.9, 0.2, 0.3), sep=1.0)
    ink = mat("Paint", 0.16, 0.8, axis=(0.9, 0.2, 0.3), sep=0.85)
    rd = red()
    R = rot((0, 1, 0), -34) @ rot((0, 0, 1), -16) @ STAND
    C = A(-0.55, 0, -0.30)
    P = lambda *q: C + R @ A(*q)
    k = [(-0.13, -2.35), (0.13, -2.35), (0.15, -1.25), (0.42, -0.95), (0.62, 1.20), (0.50, 1.36), (-0.50, 1.36), (-0.62, 1.20), (-0.42, -0.95), (-0.15, -1.25)]
    cutout("Bat", k, 0.10, oak, R, C, r=0.04, vox=0.017)
    # 채 앞면 그림: 위아래 먹띠와 솔잎 부채꼴
    f = lambda w0, w1, z0, z1: [(-w0, z0), (w0, z0), (w1, z1), (-w1, z1)]
    cutout("PA", f(0.56, 0.585, 0.88, 1.16), 0.012, ink, R, P(0, 0, 0.105), r=0.004, vox=0.010)
    cutout("PB", f(0.42, 0.44, -0.86, -0.66), 0.012, ink, R, P(0, 0, 0.105), r=0.004, vox=0.010)
    cutout("PC", [(0.30 * np.cos(a), 0.14 + 0.30 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)], 0.012, red("Sun", hd=False, axis=(0.3, 0.2, 1)), R, P(0, 0, 0.105), r=0.004, vox=0.010)
    t = np.linspace(0, 1, 200)
    a = 2 * np.pi * 8 * t
    tube("Grip", np.stack([0.17 * np.cos(a), -2.15 + 0.62 * t, 0.135 * np.sin(a)], -1) @ R.T + C, 0.042, rd, n=8)
    # 깃털공: 까만 씨에 깃 넷
    b = A(1.45, -0.15, 1.55)
    d = unit(A(-0.62, 0, -0.42))                   # 깃은 뒤(온 쪽)로 끌린다
    ball("Seed", b, 0.21, mat("Seed", 0.12, 0.35, axis=(0, 0, 1), sep=0.8), n=24)
    fe, fd = mat("Fea", 0.94, 0.8, hd=True, sep=0.9, crease=False), mat("FeaD", 0.40, 0.8, hd=True, sep=0.8, crease=False)
    n = unit(np.cross(d, A(0, 1, 0)))
    for i, (g, y) in enumerate(((-30, 0.05), (-10, -0.08), (12, 0.03), (33, -0.06))):
        v = np.cos(np.radians(g)) * d + np.sin(np.radians(g)) * n
        sheet("F%d" % i, [b + v * 0.16, b + v * 0.45 + A(0, y, 0), b + v * 0.80 + A(0, y * 2, 0), b + v * 1.08 + A(0, y * 2, 0)], (0, -1, 0.1), [0.03, 0.11, 0.16, 0.12], fd if i % 2 else fe, vein=35, ridge=0.012, blunt=0.3, seed=i)

    def draw(B):
        hit = px(P(0.40, 0.75, 0.2))[0] + A(60, -20)
        rays(B, hit, [(20, 0, 70), (-20, 0, 60), (62, 0, 60)], 34, 9)
        for q, w in (([(-1.95, 0.35), (-1.85, 0.85), (-1.62, 1.25)], 8), ([(-1.72, 0.05), (-1.68, 0.45), (-1.52, 0.78)], 6)):   # 채가 지나온 길
            pen(B, [(x, 0, z) for x, z in q], (1, w, 1))
    return marks(draw)
