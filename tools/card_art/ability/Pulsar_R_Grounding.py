# -*- coding: utf-8 -*-
"""접지 — 지붕마루의 피뢰침이 번개를 받아 줄을 타고 땅으로 흘려보낸다"""
import numpy as np
from bloom import fill
from gear import px, rays
from lib import ball, lathe, mat, tube, spline
from props import A, board, brass, basis, hoop, iron, look, marks, red, room, rot, shaft, coil


def build():
    look(el=9, az=-24, side=0.70, fill=0.95, ground=False, violet=True)
    sh = mat("Shingle", 0.30, 0.9, axis=(1, 0.1, 0.1), sep=0.95)
    wl = mat("Wall", 0.86, 0.9, axis=(0, 0, 1), sep=1.15)
    br = brass("Rod", 0.55, hd=True)
    dk = iron("Dk", 0.24)
    from carve import sdf
    # 박공 벽 하나와 두 지붕면
    gable = [(-1.15, -0.9), (1.15, -0.9), (1.15, 0.0), (0, 1.05), (-1.15, 0.0)]
    from props import cutout, STAND
    cutout("Wall", gable, 0.9, wl, STAND, at=(0, 0, 0.9), vox=0.028)
    cutout("Win", [(-0.24, -0.24), (0.24, -0.24), (0.24, 0.16), (0, 0.38), (-0.24, 0.16)], 0.04, mat("In", 0.03, 1.0), STAND, at=(0, -0.92, 0.95), vox=0.012)
    ang = np.degrees(np.arctan2(1.05, 1.15))
    for s in (-1, 1):
        M = rot((0, 1, 0), s * ang)
        n = M @ A(0, 0, 1)
        for r in range(6):                         # 겹친 기와 줄
            t = 0.16 + 0.30 * r
            p = A(0, 0, 1.99) + M @ A(s * t, 0, 0)
            for k in range(6):
                board("T%d%d%d" % (s, r, k), (0.40, 0.375, 0.06), sh, M @ rot((0, 1, 0), s * 7), at=p + A(0, -0.96 + 0.384 * k + (0.19 if r % 2 else 0) * (k < 5), 0) + n * 0.05, grain=0, r=0.015)
    tube("Rdg", np.array([(0, -1.12, 2.05), (0, 0, 2.05), (0, 1.12, 2.05)]), 0.10, dk, n=14)
    o = A(0, -0.35, 2.05)
    shaft("Ft", [(0.24, 0), (0.22, 0.08), (0.10, 0.18), (0.001, 0.20)], dk, at=o, n=30, smooth=0)
    tube("Rod", np.array([o, o + A(0, 0, 0.9), o + A(0, 0, 1.75)]), [0.065, 0.055, 0.045], br, n=12)
    ball("Gb", o + A(0, 0, 0.92), 0.17, mat("Gb", 0.95, 0.2, axis=(0, 0, 1), sep=1.0), n=24)
    lathe("Tip", [(0.05, 1.68), (0.09, 1.74), (0.05, 1.82), (0.001, 2.12)], br, n=24, at=o)
    M = rot((0, 1, 0), ang)
    w = [o + A(0.05, 0, 0.14)] + [A(0, -0.35, 2.13) + M @ A(t, -0.18 * 0, 0.10) for t in (0.25, 0.9, 1.65)] + [A(1.36, -0.35, 0.55), A(1.34, -0.35, 0.02)]
    tube("Wire", spline(w, 80), 0.045, red("Wire"), n=10)
    tip = o + A(0, 0, 2.14)
    room(tip + A(0.75, 0, 1.55), tip + A(-0.6, 0, 0))

    def draw(B):
        rays(B, px(tip)[0], [(t, 0, 62) for t in (20, -14, 160, 194, 128)], 40, 10)
    f = marks(draw)
    # 번개: 손으로 찍은 갈지자 다각형(칸 픽셀)
    e, u = px(tip)[0], np.linalg.norm(px(tip + A(0, 0, 1))[0] - px(tip)[0])
    Z = np.array([(0, 0), (0.27, 0.60), (0.10, 0.58), (0.46, 1.40), (0.70, 1.40), (0.44, 0.82), (0.62, 0.84)]) * (u, -u) + e
    V = fill([Z])
    f["black"] = np.maximum(f["black"], V)
    f["accent"] = V
    return f
