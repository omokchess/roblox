# -*- coding: utf-8 -*-
"""굳은살 — 오래 밟아 닳은 편자. 못이 여럿 박혀 있고 붉은 끈으로 못에 걸렸다"""
import numpy as np
from lib import lathe, mat, noise3, seg_dist, spline, tube
from props import plate, red, iron, rope, STAND, look, board, basis, A, rot


def build():
    look(el=6, side=0.56, fill=0.95, ground=False)
    st = mat("Shoe", 0.52, 0.4, 0.7, axis=(0.2, 0.2, 1), sep=0.92)
    pale = mat("Nail", 0.92, 0.35, 0.5, axis=(0.2, 0.2, 1), sep=0.8)
    dk = iron("Dk", 0.25, axis=(0, 1, 0))
    U = [(-0.72, -1.42), (-1.02, -0.95), (-1.16, -0.30), (-1.10, 0.40), (-0.72, 1.00), (0, 1.24), (0.72, 1.00), (1.10, 0.40), (1.16, -0.30), (1.02, -0.95), (0.72, -1.42)]
    c = spline([(x, y, 0) for x, y in U], 200)[:, :2]

    def groove(V):                                 # 못 자리 홈과 닳은 자국
        d, t = seg_dist(V[:, :2], c)
        out = 0.06 * np.exp(-((d - 0.03) / 0.05) ** 2) * ((np.abs(t - 0.5) > 0.13) & (np.abs(t - 0.5) < 0.42))
        return out + 0.04 * noise3(V, 3.0, 4) * (V[:, 2] > 0) + 0.015 * noise3(V, 9.0, 5)
    R = rot((0, 0, 1), 10) @ rot((0, 1, 0), 7) @ STAND
    plate("Shoe", U, [0.20, 0.27, 0.31, 0.33, 0.35, 0.37, 0.35, 0.33, 0.31, 0.27, 0.20], 0.13, st, R, r=0.05, disp=groove, n=120, vox=0.0135)
    cal = lambda p: R @ A(p[0], p[1], 0.0)
    for s in (0, -1):                              # 발꿈치의 굽
        board("Cl%d" % s, (0.42, 0.26, 0.16), st, R=R, at=R @ A(c[s][0] * 1.0, c[s][1] + 0.06, 0.18), grain=0.0, r=0.04)
    for i, k in enumerate((22, 40, 58, 141, 159, 177)):
        q = R @ A(c[k][0], c[k][1], 0.10)
        n = R @ A(0, 0, 1)
        if i == 4:                                 # 반쯤 빠진 못
            tube("Ns", np.array([q, q + n * 0.42 + R @ A(0.16, 0.10, 0)]), 0.050, pale, n=10)
            q = q + n * 0.42 + R @ A(0.16, 0.10, 0)
        board("Nl%d" % i, (0.17, 0.12, 0.09), pale, R=R @ rot((0, 0, 1), 70 if i < 3 else -70), at=q + n * 0.02, grain=0.0, r=0.02)
    T = R @ A(0, 1.24, 0)
    p = A(0, -0.22, 2.35)                          # 걸린 못과 붉은 끈
    tube("Peg", np.array([p + A(0, 0.4, 0.02), p + A(0, -0.12, 0.02)]), 0.055, dk, n=12)
    lathe("PegH", [(0.001, 0.05), (0.14, 0.03), (0.15, 0)], dk, n=30, at=p + A(0, -0.12, 0.02), R=basis(A(0, -1, 0), A(1, 0, 0)))
    rope("Cd", spline([T + A(-0.05, 0.22, -0.30), T + A(-0.16, 0.02, -0.42), T + A(-0.20, -0.24, -0.20), T + A(-0.14, -0.20, 0.30), p + A(-0.09, 0.02, 0.0), p + A(0, 0.02, 0.10), p + A(0.09, 0.02, 0.0), T + A(0.14, -0.20, 0.30), T + A(0.20, -0.24, -0.20), T + A(0.16, 0.02, -0.42), T + A(0.05, 0.22, -0.30)], 260), 0.052, red())
