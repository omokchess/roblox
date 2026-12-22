# -*- coding: utf-8 -*-
"""복수 — 던진 자리로 되돌아오는 부메랑. 팔마다 붉은 띠 하나, 돌아오는 길을 둥근 획으로"""
from lib import rot, seg_dist, spline
from props import A, STAND, arcs, look, marks, plate, red, wood

ARM = [(-1.55, -1.05), (-0.95, 0.10), (-0.10, 0.88), (0.80, 0.62), (1.75, -0.42)]


def build():
    look(el=8, side=0.66, fill=0.66, ground=False)
    R = rot((0, 0, 1), -14) @ rot((1, 0, 0), 16) @ rot((0, 1, 0), 14) @ STAND
    oak = wood("Oak", 0.70, axis=(0.8, 0.2, 0.5), sep=0.95)
    band = red("Band", hd=False, axis=(0.5, 0.2, 1))
    c = spline([(x, y, 0) for x, y in ARM], 70)[:, :2]

    def pick(V):
        t = seg_dist(V[:, :2], c)[1]
        return ((t > 0.12) & (t < 0.17)) | ((t > 0.83) & (t < 0.88))
    plate("Boom", ARM, [0.20, 0.34, 0.36, 0.42, 0.40, 0.34, 0.20], 0.10, oak, R, r=0.09, m2=band, pick=pick, vox=0.014,
          extra=lambda P, d: d + 0.035 * (P[:, 2] > 0) * (P[:, 2] * 4))
    u, v = R @ A(1, 0, 0), R @ A(0, 1, 0)
    return marks(lambda B: arcs(B, R @ A(0.05, -0.35, 0), u, v, [(1.72, 48, 118, 9), (1.95, 62, 112, 6), (1.30, 228, 312, 9), (1.52, 240, 300, 6), (0.80, 215, 300, 7)]))
