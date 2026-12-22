# -*- coding: utf-8 -*-
"""낙하 연습 — 떨어지는 빠르기를 재던 비탈 홈길(갈릴레이의 빗면). 쇠공이 종 달린 문을 차례로 지난다"""
import numpy as np
from lib import ball, lathe, mat, tube, unit
from props import A, beam, board, brass, look, marks, pen, red, rot, wood, basis


def build():
    look(el=17, az=-12, side=0.69, fill=0.79)
    oak = wood("Ramp", 0.60, axis=(0.1, 1, 0.3))
    dk = wood("Leg", 0.32, axis=(0.3, 0.3, 1))
    br = brass("Bell", 0.72)
    st = mat("Ball", 0.42, 0.25, 0.7, axis=(0.2, 0.1, 1), sep=0.9)
    p, q = A(-2.25, 0, 2.35), A(2.25, 0, 0.38)
    d = unit(q - p)
    n = unit(np.cross(d, A(0, 1, 0)))
    n = n if n[2] > 0 else -n
    R = np.stack([d, np.cross(n, d), n], 1)
    L, m = np.linalg.norm(q - p), (p + q) / 2
    board("Bed", (L, 0.72, 0.14), oak, R, at=m, seed=3)
    for s in (-1, 1):
        board("Rail%d" % s, (L, 0.13, 0.20), oak, R, at=m + R @ A(0, s * 0.27, 0.15), seed=6 + s)
    for x, k in ((-1.95, 1), (-0.2, 1), (1.75, 0)):
        z = p[2] + (x - p[0]) * d[2] / d[0] - 0.08
        for s in (-1, 1):
            beam("Lg%g%d" % (x, s), A(x, s * 0.52, 0), A(x, s * 0.26, z), (0.15, 0.15), dk)
        if k:
            beam("Cr%g" % x, A(x, -0.46, z * 0.32), A(x, 0.46, z * 0.32), (0.12, 0.10), dk, face=(0, 0, 1))
    beam("Str", A(-1.95, -0.42, 0.72), A(1.6, -0.42, 0.22), (0.12, 0.08), dk)
    # 문 셋: 사이가 점점 벌어진다(떨어질수록 빨라진다)
    rd = red()
    for i, t in enumerate((0.20, 0.42, 0.78)):
        c = p + d * L * t + n * 0.10
        a = np.linspace(0, np.pi, 30)
        tube("Gate%d" % i, c + np.outer(0.36 * np.cos(a), A(0, 1, 0)) + np.outer(0.78 * np.sin(a) ** 0.7, n), 0.040, rd if i == 2 else br, n=8)
        b = c + n * 0.78
        lathe("Bell%d" % i, [(0.17, -0.30), (0.15, -0.26), (0.10, -0.12), (0.05, -0.05), (0.001, -0.04)], br, n=40, at=b)
    c = p + d * L * 0.58 + n * 0.36
    ball("Ball", c, 0.27, st, n=40)

    def draw(B):
        for y, L0, w in ((0.0, 0.95, 10), (0.16, 0.75, 7), (-0.14, 0.7, 7)):
            e = c + n * y - d * 0.36
            pen(B, [e, e - d * L0 * 0.5, e - d * L0], (w, w, 1), 30)
    return marks(draw, draw)
