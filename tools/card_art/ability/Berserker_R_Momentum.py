# -*- coding: utf-8 -*-
"""칼 바꾸는 틈 — 두 칸 무기 걸이. 아래에는 버스터 소드(온 길이, 게임 비율), 위 칸은 방금 빈 자리"""
import numpy as np
from buster import buster
from gear import px, stroke
from lib import spline, tube
from props import marks, red, iron, look, beam, strip, A, wood


def build():
    look(el=5, lens=100, side=0.74, fill=0.93, gamma=1.0)
    oak = wood("Oak", 0.46, axis=(0.2, 0.3, 1), sep=0.95)
    ir = iron("Peg", 0.25)
    X = (-1.75, 1.55)
    for x in X:
        beam("Post%g" % x, A(x, 0.35, 0), A(x, 0.35, 5.0), (0.30, 0.24), oak)
        beam("Foot%g" % x, A(x, -0.70, 0.12), A(x, 1.1, 0.12), (0.34, 0.24), oak, face=(0, 0, 1))
        for z in (1.15, 3.10):
            tube("Pg%g%g" % (x, z), spline([(x, 0.30, z), (x, -0.12, z - 0.02), (x, -0.46, z + 0.0), (x, -0.56, z + 0.12), (x, -0.56, z + 0.34)], 30), 0.085, ir, n=14)
    beam("Top", A(-2.25, 0.35, 4.92), A(2.05, 0.35, 4.92), (0.26, 0.26), oak)
    beam("Low", A(-1.75, 0.38, 0.55), A(1.55, 0.38, 0.55), (0.20, 0.18), oak)
    buster(A(1, 0, 0), A(0, 0, -1), A(-2.45, -0.30, 1.83), tone=0.5, metal=0.35)
    strip("Tag", [(X[0], -0.62, 3.18), (X[0] - 0.06, -0.68, 2.90), (X[0] + 0.05, -0.66, 2.62), (X[0] - 0.04, -0.68, 2.36)], (1, 0, 0.1), 0.11, red(), fork=0.12)

    def draw(B):                                   # 빈 자리: 칼이 있던 윤곽을 끊긴 줄로
        z = 3.80
        P = [(-3.45, z), (-2.40, z + 0.12), (-2.36, z + 0.72), (-2.02, z + 0.72), (-1.95, z + 0.50), (2.1, z + 0.50), (2.80, z - 0.10), (2.55, z - 0.55), (-1.95, z - 0.55), (-2.02, z - 0.78), (-2.36, z - 0.78), (-2.40, z - 0.12), (-3.45, z - 0.12), (-3.45, z)]
        q = np.vstack([np.linspace(a, b, max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))) for a, b in zip(P[:-1], P[1:])])
        n = 16
        for i in range(0, len(q) - n, 27):
            stroke(B, px(np.stack([q[i:i + n, 0], 0 * q[i:i + n, 0] - 0.3, q[i:i + n, 1]], -1)), [4, 7, 4])
    return marks(draw)
