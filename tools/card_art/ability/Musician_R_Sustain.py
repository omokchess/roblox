# -*- coding: utf-8 -*-
"""지속음 — 피아노의 세 발판. 오른쪽 하나가 눌려 소리가 이어진다"""
import numpy as np
from gear import black
from lib import mat, spline, tube
from props import marks, arcs, red, look, cutout, board, A, brass, rot


def build():
    look(el=20, side=0.66, fill=0.94)
    br = brass("Ped", 0.80, axis=(0.1, 1, 0.3), sep=0.9)
    lac = mat("Lac", 0.24, 0.25, 0.4, axis=(0.1, 0.2, 1), sep=0.9)
    pale = mat("Pl", 0.62, 0.4, 0.5, hd=True, sep=0.85)
    ink = black("In", 0.4)
    board("Box", (3.0, 0.72, 0.62), lac, at=(0, 0.45, 0.46), grain=0.0, r=0.06)
    board("Bs", (3.3, 0.92, 0.14), lac, at=(0, 0.45, 0.08), grain=0.0, r=0.04)
    for i, x in enumerate((-0.92, 0.0, 0.92)):
        board("Sl%d" % i, (0.52, 0.05, 0.34), ink, at=(x, 0.07, 0.44), grain=0.0)
        dn = 16 if i == 2 else 4                   # 눌린 발판은 더 내려간다
        R = rot((1, 0, 0), dn)
        cutout("Pd%d" % i, [(-0.13, 0.30), (-0.14, -0.55), (-0.22, -0.85), (-0.31, -1.15), (-0.30, -1.42), (-0.16, -1.58), (0.16, -1.58), (0.30, -1.42), (0.31, -1.15), (0.22, -0.85), (0.14, -0.55), (0.13, 0.30)], 0.055, br, R, at=(x, 0.10, 0.52), r=0.045)
    for s in (-1, 1):                              # 리라꼴 기둥
        tube("Ly%d" % s, spline([(s * 0.35, 0.45, 0.76), (s * 0.95, 0.45, 1.15), (s * 1.02, 0.45, 1.75), (s * 0.60, 0.45, 2.30), (s * 0.70, 0.45, 2.85)], 60), np.interp(np.linspace(0, 1, 60), [0, 0.5, 1], [0.13, 0.10, 0.12]), lac, n=16)
    for i, x in enumerate((-0.24, 0, 0.24)):       # 위로 가는 놋쇠 막대
        tube("Rd%d" % i, np.array([(x, 0.45, 0.76), (x, 0.45, 2.9)]), 0.032, pale, n=10)
    board("Top", (2.3, 0.8, 0.20), lac, at=(0, 0.45, 2.96), grain=0.0, r=0.05)
    tube("Tie", spline([(-1.0, 0.30, 1.55), (0, 0.26, 1.50), (1.0, 0.30, 1.55)], 20), 0.05, red(), n=10)

    def over(O):
        c = A(0.92, -1.40, 0.10)
        arcs(O, c, A(1, 0, 0), A(0, 1, 0), [(0.62, 195, 345, 8), (0.84, 200, 340, 7), (1.06, 208, 332, 6)])
    return marks(lambda B: over(B))
