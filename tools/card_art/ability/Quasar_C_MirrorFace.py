# -*- coding: utf-8 -*-
"""반사면 — 들어온 빛을 그대로 되쏘는 네모 반사경(해를 좇는 거울)"""
import numpy as np
from gear import px, rays, stroke, back
from lib import ball, mat, spline, tube, unit
from props import A, basis, beam, board, brass, iron, look, marks, pen, red, room, shaft


def build():
    look(el=9, side=0.74, fill=0.92)
    gl = mat("Mirror", 0.96, 0.4, 0.1, axis=(0.8, 0.3, 0.6), sep=1.25, crease=False)
    fr = brass("Frame", 0.58, axis=(0.2, 0.3, 1))
    ir = iron("Fork", 0.32)
    n = unit(A(-0.66, -0.66, 0.24))
    R = basis(n, A(0.70, -0.70, 0.0))
    C = A(0.55, 0, 2.05)
    P = lambda *q: C + R @ A(*q)
    w = 1.12
    board("Glass", (2 * w, 2 * w, 0.06), gl, R, at=C, grain=0)
    for s in (-1, 1):
        beam("Fx%d" % s, P(-w - 0.08, s * w, 0), P(w + 0.08, s * w, 0), (0.18, 0.20), fr, face=n)
        beam("Fy%d" % s, P(s * w, -w, 0), P(s * w, w, 0), (0.18, 0.20), fr, face=n)
        ball("Pv%d" % s, P(s * (w + 0.18), 0, 0), 0.14, red("Red%d" % s, hd=False, axis=(0, 0, 1)), n=18)
    # 거울을 양옆에서 문 갈래 받침
    a, b = P(-(w + 0.24), 0, -0.02), P(w + 0.24, 0, -0.02)
    m = (a + b) / 2
    low = A(m[0], m[1], 0.62)
    tube("Fork", spline([a, a + A(0, 0, -0.85), (a * A(1, 1, 0) + low * A(1, 1, 0)) / 2 + A(0, 0, 0.68), low, (b * A(1, 1, 0) + low * A(1, 1, 0)) / 2 + A(0, 0, 0.68), b + A(0, 0, -0.85), b], 120), 0.085, ir, n=14)
    shaft("Post", [(0.001, 0), (0.78, 0), (0.82, 0.07), (0.70, 0.17), (0.26, 0.26), (0.16, 0.42), (0.18, 0.60), (0.001, 0.70)], ir, at=(m[0], m[1], 0), smooth=0)
    hit = P(0.0, 0.05, 0.04)
    room(hit + A(-2.7, -0.6, 1.35), hit + A(-2.7, -0.6, -0.75))

    def over(O):
        f0, f1 = hit + A(-2.65, -0.6, 1.30), hit + A(-2.65, -0.6, -0.70)
        for k in (-0.16, 0.0, 0.16):               # 들어오는 빛 셋, 되쏘는 빛 셋(더 굵다)
            u = A(0, 0, k)
            pen(O, [f0 + u, (f0 + hit) / 2 + u, hit + u * 1.2], (3, 7, 8), 30)
            pen(O, [hit + u * 1.2, (f1 + hit) / 2 + u * 1.6, f1 + u * 2.2], (12, 13, 4), 30)
        rays(O, px(hit)[0], [(60, 0, 60), (100, 0, 60), (20, 0, 60), (-20, 0, 60), (-60, 0, 60)], 26, 8)
    return marks(lambda B: None, over)
