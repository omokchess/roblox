# -*- coding: utf-8 -*-
"""도발 연습 — 딱! 하고 마주치는 딱따기(박자목) 한 쌍. 붉은 끈이 둘을 잇는다"""
import numpy as np
from gear import px, rays
from lib import ball, spline, tube
from props import A, basis, board, look, marks, red, room, rope, unit, wood


def build():
    look(el=10, side=0.72, fill=0.88, ground=False)
    oak = wood("Oak", 0.68, axis=(0.3, 0.6, 0.7), sep=0.95)
    end = wood("Dark", 0.42, axis=(0.3, 0.6, 0.7), sep=0.9)
    H = A(0.0, -0.1, 1.05)                        # 부딪친 자리
    rd = red()
    tails = []
    for s, m in ((-1, oak), (1, end)):
        d = unit(A(s * 0.56, 0.10 * s, -0.82))
        n = unit(A(0.25, -1.0, 0.10))
        x = d
        z = unit(n - x * (n @ x))
        R = np.stack([x, np.cross(z, x), z], 1)
        board("Blk%d" % s, (2.7, 0.62, 0.52), m, R, at=H + d * 1.12 + A(s * 0.30, 0, 0.10), seed=s + 3, r=0.06, grain=0.018)
        tails.append(H + d * 2.30 + A(s * 0.30, 0, 0.10))
    a, b = tails
    rope("Cord", spline([a + A(0.05, -0.28, 0.05), a + A(0.10, -0.42, -0.35), a + A(0.65, -0.30, -0.70), (a + b) / 2 + A(0, -0.3, -0.45), b + A(-0.65, -0.30, -0.70), b + A(-0.10, -0.42, -0.35), b + A(-0.05, -0.28, 0.05)], 160), 0.060, rd)
    for i, q in enumerate(tails):
        ball("Kn%d" % i, q + A(0, -0.27, 0.05), 0.12, rd, n=14)
    room(H + A(0, 0, 1.35))
    return marks(lambda B: rays(B, px(H + A(0, 0, 0.42))[0], [(90, 0, 120), (68, 0, 90), (112, 0, 90), (45, 10, 125), (135, 10, 125), (22, 40, 120), (158, 40, 120)], 75, 13))
