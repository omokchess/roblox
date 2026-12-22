# -*- coding: utf-8 -*-
"""전조 — 기타 목에 물린 카포. 같은 손모양으로 조가 옮겨 간다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, spline, tube
from props import pen, marks, red, STAND, look, cutout, board, A, wood, rot


def build():
    look(el=6, side=0.72, fill=0.94, ground=False)
    nk = wood("Neck", 0.30, axis=(0, 1, 0.2), sep=0.9)
    hdm = wood("Head", 0.58, axis=(1, 0.2, 0.1), sep=0.95)
    st = mat("Fret", 0.92, 0.3, 0.7, hd=True, sep=0.8, line=0.7)
    pg = mat("Peg", 0.80, 0.35, 0.5, axis=(0.2, 0.3, 1), sep=0.85)
    ink = black("Str", 0.3)
    bar = mat("Bar", 0.86, 0.3, 0.6, axis=(1, 0, 0), sep=0.85)
    rd = red()
    R = rot((0, 1, 0), -33) @ rot((1, 0, 0), 24) @ STAND
    P = lambda x, y, z=0.0: R @ A(x, y, z)
    wn = lambda x: 0.46 - 0.035 * (x + 2.4) / 3.6 * 1.6
    cutout("Nk", [(-2.4, -wn(-2.4)), (1.15, -wn(1.15)), (1.15, wn(1.15)), (-2.4, wn(-2.4))], 0.10, nk, R, r=0.03)
    cutout("Hd", [(1.12, -0.40), (1.42, -0.62), (2.55, -0.66), (2.70, -0.36), (2.58, 0.0), (2.70, 0.36), (2.55, 0.66), (1.42, 0.62), (1.12, 0.40)], 0.09, hdm, R @ rot((0, 1, 0), 6), at=P(0.0, 0, 0.12), r=0.04)
    board("Nut", (0.09, 0.84, 0.12), st, R=R, at=P(1.16, 0, 0.12), grain=0.0)
    for i, x in enumerate((0.72, 0.30, -0.10, -0.47, -0.82, -1.15, -1.46, -1.75, -2.02, -2.27)):
        tube("Fr%d" % i, np.array([P(x, -wn(x), 0.115), P(x, wn(x), 0.115)]), 0.026, st, n=8)
    for i, x in enumerate((0.10, -0.645, -1.305)):
        lathe("Dt%d" % i, [(0.001, 0.125), (0.075, 0.12), (0.08, 0.10)], st, n=30, at=(0, 0, 0) + P(x, 0, 0), R=R)
    for i in range(6):                             # 줄 여섯과 줄감개
        y = -0.33 + 0.132 * i
        x1, s = (1.60, 1.98, 2.36)[i if i < 3 else 5 - i], -1 if i < 3 else 1
        e = P(x1, s * 0.34, 0.05)
        tube("S%d" % i, np.array([P(-2.4, y * 1.05, 0.16), P(1.16, y, 0.20), e + R @ A(0, 0, 0.08)]), 0.013 + 0.003 * (5 - i) / 5, ink, n=6)
        lathe("Ps%d" % i, [(0.001, 0.24), (0.06, 0.23), (0.05, 0.0)], pg, n=20, at=e, R=R)
        tube("Pt%d" % i, np.array([P(x1, s * 0.60, 0.0), P(x1, s * 0.86, 0.0)]), 0.035, pg, n=8)
        ball("Pk%d" % i, P(x1, s * 0.98, 0.0), 0.15, pg, 18, sq=(1, 0.8, 0.9))
    # 카포: 줄을 누르는 막대, 목 뒤로 도는 팔, 조임 손잡이
    x = -0.28
    tube("Cb", np.array([P(x, -0.66, 0.33), P(x, 0, 0.33), P(x, 0.70, 0.33)]), 0.135, bar, n=20)
    tube("Cr", np.array([P(x, -0.52, 0.22), P(x, 0, 0.22), P(x, 0.52, 0.22)]), 0.10, rd, n=16)
    tube("Ca", spline([P(x, -0.62, 0.33), P(x, -0.84, 0.16), P(x, -0.80, -0.22), P(x, -0.40, -0.36)], 24), 0.085, bar, n=14)
    tube("Ch", spline([P(x, 0.62, 0.36), P(x - 0.05, 0.92, 0.50), P(x - 0.22, 1.32, 0.60), P(x - 0.42, 1.66, 0.62)], 30), np.linspace(0.11, 0.085, 30), bar, n=14)
    tube("Ct", spline([P(x - 0.22, 1.32, 0.60), P(x - 0.42, 1.66, 0.62)], 10), 0.115, rd, n=14)

    def draw(B):                                   # 위로 옮겨 가는 자취
        for y, w in ((-1.05, 8), (-1.28, 6)):
            pen(B, [P(-1.15, y), P(-0.75, y - 0.05), P(-0.35, y)], (1, w, w))
    return marks(draw)
