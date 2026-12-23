# -*- coding: utf-8 -*-
"""궤도 — 둥근 철길을 돌고 도는 장난감 기관차"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, rot, spline, tube
from props import A, basis, board, brass, cutout, iron, look, marks, pen, red, STAND, wood, room


def build():
    look(el=27, side=0.74, fill=0.92, violet=True)
    ir = iron("Rail", 0.30, hd=True)
    oak = wood("Tie", 0.90, axis=(0.3, 0.3, 1))
    bd = mat("Boiler", 0.34, 0.4, 0.4, axis=(1, 0, 0), sep=0.85)
    cb = red("Cab", hd=False, axis=(0.2, 0.3, 1))
    br = brass("Brass", 0.80, axis=(1, 0, 0))
    dk = iron("Wheel", 0.16, axis=(0, 1, 0))
    R, w = 1.95, 0.23
    for i in range(26):
        a = 2 * np.pi * i / 26
        board("T%d" % i, (0.86, 0.17, 0.08), oak, rot((0, 0, 1), np.degrees(a)), at=(R * np.cos(a), R * np.sin(a), 0.04), seed=i)
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    for s in (-1, 1):
        tube("Rl%d" % s, np.stack([(R + s * w) * np.cos(a), (R + s * w) * np.sin(a), 0 * a + 0.13], -1), 0.045, ir, closed=True, n=8)
    # 기관차: 앞쪽(-y)에서 왼쪽으로 달린다. 국소 x 는 앞
    g = np.radians(-84)
    F = A(np.sin(g), -np.cos(g), 0)
    K = 1.32                                      # 작은 칸에서도 기관차가 먼저 읽히게
    M = np.stack([F, np.cross(A(0, 0, 1), F), A(0, 0, 1)], 1) * K
    O = A(R * np.cos(g), R * np.sin(g), 0.17)
    P = lambda x, y, z: O + M @ A(x, y, z)
    X = basis(F, A(0, 0, 1)) * K
    board("Fr", (1.75, 0.50, 0.13), dk, M, at=P(0, 0, 0.30), grain=0)
    lathe("Bo", [(0.001, -0.50), (0.31, -0.50), (0.31, 0.74), (0.27, 0.82), (0.001, 0.86)], bd, n=70, at=P(0.05, 0, 0.66), R=X)
    for x in (-0.15, 0.30, 0.74):
        lathe("Bd%g" % x, [(0.31, x - 0.03), (0.335, x), (0.31, x + 0.03)], br, n=60, at=P(0.05, 0, 0.66), R=X)
    lathe("Ch", [(0.10, 0.85), (0.10, 1.22), (0.20, 1.36), (0.20, 1.44), (0.13, 1.44), (0.13, 1.3)], bd, n=40, at=P(0.62, 0, 0), R=np.eye(3) * K)
    lathe("Dm", [(0.13, 0.90), (0.13, 1.06), (0.08, 1.15), (0.001, 1.17)], br, n=40, at=P(0.18, 0, 0), R=np.eye(3) * K)
    board("Cab", (0.62, 0.66, 0.92), cb, M, at=P(-0.62, 0, 0.80), grain=0, r=0.03)
    for s in (-1, 1):
        board("Wn%d" % s, (0.32, 0.03, 0.34), black("Wn%d" % s, 0.6), M, at=P(-0.62, s * 0.335, 0.96), grain=0)
    board("Rf", (0.80, 0.84, 0.09), dk, M, at=P(-0.62, 0, 1.30), grain=0)
    for s in (-1, 1):
        Y = basis(M[:, 1] * s, F) * K
        for x, r in ((0.52, 0.20), (0.02, 0.27), (-0.60, 0.27)):
            lathe("Wh%d%g" % (s, x), [(0.001, 0.07), (r * 0.25, 0.08), (r * 0.3, 0.03), (r * 0.74, 0.03), (r * 0.8, 0.07), (r, 0.06), (r, -0.05)], dk, n=44, at=P(x, s * 0.27, r + 0.0), R=Y)
        tube("Rod%d" % s, np.array([P(0.02, s * 0.38, 0.20), P(-0.60, s * 0.38, 0.20)]), 0.032, br, n=8)
    cutout("Cow", [(0, 0), (0.34, 0), (0, 0.30)], 0.24, dk, M @ STAND, at=P(0.84, 0, 0.06), vox=0.012)
    room(P(0.62, 0, 2.0), P(-0.5, 0, 1.9), A(2.65, 0, 0), A(-2.65, 0, 0))

    def draw(B):
        o = P(0.62, 0, 1.55)
        for q, w_ in (([(0, 0), (0.10, 0.20), (0.36, 0.26), (0.42, 0.10), (0.26, 0.06)], 9), ([(0.12, 0.30), (0.40, 0.46), (0.76, 0.42), (0.80, 0.20), (0.62, 0.18)], 8), ([(0.62, 0.55), (0.95, 0.62), (1.22, 0.50)], 6)):
            pen(B, [o + A(x, 0, z) for x, z in q], (2, w_, w_, 1), 50)
    return marks(draw)
