# -*- coding: utf-8 -*-
"""헌신의 별 — 별을 새긴 주화 한 닢이 막 떨어지는 봉헌함"""
import numpy as np
from gear import black
from lib import lathe, mat, rot, tube, ball
from props import A, STAND, board, beam, brass, iron, look, marks, pen, red, wood, cutout, oval
from stars import flat_star


def build():
    look(el=20, az=-24, side=0.62, fill=0.95)
    oak = wood("Oak", 0.50, axis=(0.2, 0.3, 1))
    ir = iron("Iron", 0.26, axis=(0.2, 0.3, 1))
    br = brass("Coin", 0.84, axis=(0.3, 0.2, 1), sep=0.95)
    ink = black("Slot", 0.8)
    board("Box", (2.2, 1.6, 1.65), oak, at=(0, 0, 0.98), seed=2)
    board("Foot", (2.45, 1.85, 0.18), oak, at=(0, 0, 0.09), seed=3)
    board("Lid", (2.45, 1.85, 0.24), oak, at=(0, 0, 1.92), seed=4)
    for x in (-0.78, 0.78):                        # 쇠띠
        board("Bf%g" % x, (0.20, 0.06, 1.66), ir, at=(x, -0.82, 0.98), grain=0)
        board("Bt%g" % x, (0.20, 1.92, 0.06), ir, at=(x, 0, 2.06), grain=0)
        board("Bg%g" % x, (0.20, 0.06, 0.30), ir, at=(x, -0.95, 1.92), grain=0)
        for z in (0.38, 0.98, 1.55):
            ball("Rv%g%g" % (x, z), A(x, -0.86, z), 0.055, br, n=12)
    board("Pl", (0.98, 0.42, 0.06), br, at=(0, 0, 2.06), grain=0)
    board("Slot", (0.70, 0.13, 0.03), ink, at=(0, 0, 2.10), grain=0)
    board("Bs", (2.26, 0.03, 0.15), red("Band", hd=False, axis=(1, 0, 0.1)), at=(0, -0.80, 0.52), grain=0)
    # 자물쇠판
    cutout("Lk", oval((0, 0), 0.24, 0.30), 0.04, ir, STAND, at=(0, -0.84, 1.36), vox=0.010)
    lathe("Kh", [(0.001, 0.06), (0.07, 0.06), (0.07, 0.0)], ink, n=24, at=(0, -0.84, 1.40), R=STAND)
    board("Ks", (0.05, 0.03, 0.18), ink, at=(0, -0.89, 1.30), grain=0)
    M = rot((0, 0, 1), 8) @ STAND @ rot((0, 0, 1), -12)
    c = A(0, 0, 2.98)
    lathe("Coin", [(0.001, -0.05), (0.56, -0.05), (0.60, -0.03), (0.60, 0.04), (0.55, 0.06), (0.50, 0.035), (0.001, 0.035)], br, n=110, at=c, R=M)
    flat_star("St", c + M @ A(0, 0, 0.05), 0.42, mat("St", 0.45, 0.5, 0.4, axis=(0.3, 0.2, 1), sep=0.8), M, half=0.03)

    def draw(B):
        for x, a, b, w in ((-0.42, 3.62, 4.05, 9), (0.0, 3.75, 4.30, 11), (0.42, 3.62, 4.05, 9)):
            pen(B, [(x, 0, a), (x, 0, (a + b) / 2), (x, 0, b)], (w, w, 1))
    from props import room
    room((0, 0, 4.35))
    return marks(draw)
