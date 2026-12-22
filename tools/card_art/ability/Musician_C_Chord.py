# -*- coding: utf-8 -*-
"""화음 — 여러 관이 한꺼번에 울리는 탁상 파이프 오르간"""
import numpy as np
from gear import black
from lib import ball, lathe, mat
from props import pen, marks, room, red, STAND, look, cutout, board, beam, strip, A, wood


def build():
    look(el=12, az=-16, side=0.60, fill=0.95)
    oak = wood("Oak", 0.46, axis=(0.1, 0.2, 1), sep=0.95)
    dk = wood("Dk", 0.28, axis=(0.1, 0.2, 1), sep=0.85)
    pi = mat("Pipe", 0.90, 0.28, 0.5, axis=(0, 0, 1), sep=0.92)
    wh = mat("Key", 0.99, 0.4, sep=1.2, line=0.7)
    ink = black("In", 0.5)
    board("Bx", (2.75, 1.15, 0.85), oak, at=(0, 0.15, 0.55), grain=0.004, r=0.03)
    board("Bs", (3.0, 1.75, 0.15), dk, at=(0, 0, 0.08), grain=0.0, r=0.03)
    board("Tp", (2.9, 1.25, 0.12), dk, at=(0, 0.15, 1.02), grain=0.0, r=0.03)
    board("Kb", (2.4, 0.62, 0.14), dk, at=(0, -0.62, 0.48), grain=0.0)
    for i in range(12):
        board("W%d" % i, (0.175, 0.56, 0.09), wh, at=(-1.02 + 0.186 * i, -0.68, 0.60), grain=0.0, r=0.012)
    for i in (0, 1, 3, 4, 5, 7, 8, 10):
        board("K%d" % i, (0.095, 0.32, 0.10), ink, at=(-0.927 + 0.186 * i, -0.56, 0.67), grain=0.0, r=0.012)
    H = [2.55, 2.30, 2.06, 1.84, 1.64, 1.46, 1.30, 1.16]
    for i, h in enumerate(H):                      # 관: 큰 것에서 작은 것으로 두 줄
        r = 0.158 - 0.009 * i
        x = -1.12 + 0.32 * i
        for j, (y, k) in enumerate(((-0.10, 1.0), (0.38, 1.12))):
            at = (x + 0.10 * j, y, 1.08)
            lathe("P%d%d" % (i, j), [(0.04, 0), (r, 0.36), (r, h * k), (r - 0.03, h * k), (r - 0.03, h * k - 0.3)], pi, n=44, at=at)
            lathe("Pd%d%d" % (i, j), [(r - 0.03, h * k - 0.12), (0.001, h * k - 0.12)], ink, n=30, at=at)
            if j == 0:
                cutout("M%d" % i, [(-r * 0.62, 0), (r * 0.62, 0), (0, 0.17)], 0.03, ink, STAND, at=(x, y - r + 0.02, 1.08 + 0.42), r=0.004)
    s = np.array([(-1.36, -0.30, 1.08 + 1.38), (1.36, -0.30, 1.08 + 0.72)])
    strip("Band", np.linspace(s[0], s[1], 12), (0, 0, 1), 0.10, red(), solid=0.05)
    for x, h in ((-1.42, 2.35), (1.42, 1.35)):
        beam("Ps%g" % x, A(x, 0.02, 1.0), A(x, 0.02, 1.0 + h * 0.75), (0.13, 0.50), oak)
        ball("Fn%g" % x, (x, 0.02, 1.08 + h * 0.75), 0.12, dk, 18)

    def draw(B):
        for x, z in ((-1.12, 3.86), (-0.48, 3.42), (0.16, 3.0), (0.80, 2.64)):
            pen(B, [(x + 0.10, 0.1, z + 0.12), (x + 0.10, 0.1, z + 0.28), (x + 0.10, 0.1, z + 0.44)], (9, 9, 1))
    room((-1.0, 0.1, 4.42))
    return marks(draw)
