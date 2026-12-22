# -*- coding: utf-8 -*-
"""앙코르 — 바늘을 처음으로 돌려놓은 나팔 축음기"""
import numpy as np
from gear import black
from lib import ball, grid, lathe, mat, spline, tube
from props import marks, room, arcs, red, look, board, basis, A, brass, wood, unit


def build():
    look(el=15, az=-20, side=0.68, fill=0.95)
    oak = wood("Oak", 0.44, axis=(0.1, 0.2, 1), sep=0.95)
    br = brass("Br", 0.82, axis=(0.7, 0.5, -0.55), sep=0.95)
    ir = mat("Arm", 0.50, 0.3, 0.8, hd=True, sep=0.8)
    vy = mat("Rec", 0.14, 0.25, 0.3, axis=(0, 0, 1), sep=0.9)
    ink = black("In", 0.5)
    for z, w, h in ((0.10, 2.35, 0.18), (0.62, 2.05, 0.90), (1.10, 2.25, 0.14)):
        board("Bx%g" % z, (w, w, h), oak, at=(0, 0, z), grain=0.004, r=0.04)
    lathe("Plt", [(0.001, 1.22), (0.94, 1.22), (0.96, 1.26), (0.94, 1.30), (0.001, 1.30)], ir, n=110)
    lathe("Rec", [(0.001, 1.325), (0.30, 1.325), (0.34, 1.34), (0.92, 1.34), (0.93, 1.31)], vy, n=130)
    lathe("Lab", [(0.001, 1.35), (0.30, 1.35), (0.31, 1.33)], red("Lab", hd=False, axis=(0, 0, 1)), n=70)
    ball("Sp", (0, 0, 1.38), 0.05, ir, 12)
    # 나팔: 뒤 기둥에서 솟아 왼쪽 앞으로 벌어진다
    p = A(0.72, 0.86, 1.15)
    tube("El", spline([p, p + A(0.02, 0.05, 0.55), p + A(0.0, 0.02, 1.0), p + A(-0.22, -0.12, 1.30)], 40), np.linspace(0.11, 0.13, 40), ir, n=18)
    d = unit(A(-0.72, -0.52, 0.46))
    o = p + A(-0.16, -0.08, 1.24)
    n = 9                                          # 나팔꽃처럼 물결진 테
    a = np.linspace(0, 2 * np.pi, 270, endpoint=False)
    t = np.linspace(0, 1, 90)[:, None]
    R = basis(d, A(0, 0, 1))
    rr = 0.13 + 0.28 * t + 1.00 * t ** 3.4
    rr = rr * (1 + 0.055 * t ** 3 * np.abs(np.sin(a * n / 2)) - 0.03 * t * np.exp(-(((a * n / (2 * np.pi)) % 1 - 0.5) / 0.05) ** 2) * 0)
    P = np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a + 2.0 * t - 0.12 * t ** 8], -1)
    grid("Horn", P @ R.T + o, br, cu=True, hd="u", solid=0.03)
    tube("HrR", P[-1] @ R.T + o, 0.045, br, closed=True, n=10)
    for k in range(n):                             # 꽃잎 사이 이음매
        j = int(270 * k / n)
        tube("Sm%d" % k, (P[8:, j] @ R.T + o), 0.014, ink, n=6)
    lathe("Th", [(0.16, 0.10), (0.001, 0.10)], ink, n=40, at=o, R=R)
    # 소리통과 바늘대
    q = A(0.18, -0.40, 1.52)
    tube("Ar", spline([p + A(0.0, 0.0, 0.62), p + A(-0.06, -0.38, 0.72), q + A(0.25, 0.42, 0.26), q + A(0.02, 0.04, 0.06)], 40), 0.060, ir, n=14)
    lathe("Bx", [(0.001, -0.07), (0.20, -0.07), (0.22, 0), (0.20, 0.07), (0.001, 0.07)], ir, n=50, at=q, R=basis(A(-0.5, -0.8, 0.1), A(0, 0, 1)))
    tube("Nd", np.array([q + A(0, -0.05, -0.16), q + A(-0.03, -0.09, -0.20)]), 0.025, ink, n=8)
    k = A(1.04, -0.35, 0.62)                       # 태엽 손잡이
    tube("Ck", spline([k, k + A(0.26, 0, 0), k + A(0.32, 0, -0.08), k + A(0.34, -0.05, -0.38)], 24), 0.050, ir, n=12)
    tube("Cg", np.array([k + A(0.28, -0.05, -0.40), k + A(0.64, -0.05, -0.40)]), 0.080, oak, n=14)

    def draw(B):
        c = o + d * 1.9
        e = A(-1, 0, 0.38)
        arcs(B, c, unit(e), unit(A(0.38, 0, 1)), [(0.78, -34, 34, 9), (1.02, -28, 28, 7)])
    room(o + d * 1.9 + A(-1.1, 0, 0.42))
    return marks(draw)
