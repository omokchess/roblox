# -*- coding: utf-8 -*-
"""반주자 — 뚜껑을 연 그랜드 피아노. 앞에 서지 않고 곁에서 받친다"""
import numpy as np
from gear import black
from lib import lathe, mat, spline, tube
from props import red, FLAT, look, cutout, board, A, rot


def build():
    look(el=17, az=-30, side=0.72, fill=0.94)
    bk = mat("Lacq", 0.20, 0.2, 0.5, axis=(0.1, 0.1, 1), sep=0.9)
    lid = mat("Lid", 0.34, 0.25, 0.4, axis=(0.3, 1, 0.3), sep=0.9)
    pale = mat("Snd", 0.90, 0.6, axis=(0.3, 1, 0.1), sep=1.1)
    wh = mat("Key", 0.99, 0.4, sep=1.2, line=0.7)
    ink = black("Kb", 0.5)
    leg = mat("Leg", 0.24, 0.3, 0.4, axis=(0, 0, 1), sep=0.8)
    q = spline([(-1.45, -1.05, 0), (-0.75, -1.05, 0), (-0.25, -0.98, 0), (0.12, -0.62, 0), (0.48, -0.20, 0), (1.05, 0.02, 0), (1.55, 0.20, 0), (1.80, 0.55, 0), (1.70, 0.92, 0), (1.35, 1.05, 0)], 60)[:, :2]
    out = np.vstack([q, [(-1.45, 1.05)]])
    Z = 1.55
    cutout("Body", out, 0.26, bk, FLAT, at=(0, 0, Z), r=0.03)
    cutout("Snd", out * 0.90 + [0.02, 0.0], 0.03, pale, FLAT, at=(0.02, 0, Z + 0.25), r=0.01)
    for i in range(9):                             # 줄
        y = -0.80 + 0.19 * i
        x1 = np.interp(y, [-1.0, -0.62, -0.20, 0.05, 0.25, 0.9], [-0.35, 0.05, 0.40, 0.95, 1.45, 1.50])
        tube("Sr%d" % i, np.array([(-1.0, y, Z + 0.30), (x1 * 0.92, y, Z + 0.30)]), 0.010, ink, n=6)
    th = -44
    cutout("Lid", out, 0.035, lid, rot((1, 0, 0), th), at=A(0, 1.05, Z + 0.28) - rot((1, 0, 0), th) @ A(0, 1.05, 0), r=0.02)
    tube("Prop", np.array([A(0.30, -0.35, Z + 0.26), A(0.34, -0.33, Z + 0.28) + A(0.05, 0.18, 1.18)]), 0.032, leg, n=8)
    board("Bed", (0.72, 2.12, 0.16), bk, at=(-1.72, 0, Z - 0.18), grain=0.0, r=0.03)       # 건반
    for y in (-1.0, 1.0):
        board("Arm%g" % y, (0.72, 0.13, 0.36), bk, at=(-1.72, y, Z - 0.02), grain=0.0, r=0.04)
    for j in range(13):
        board("W%d" % j, (0.50, 0.134, 0.08), wh, at=(-1.78, -0.864 + 0.144 * j, Z - 0.06), grain=0.0, r=0.012)
    for j in (0, 1, 3, 4, 5, 7, 8, 10, 11):
        board("K%d" % j, (0.30, 0.075, 0.09), ink, at=(-1.66, -0.792 + 0.144 * j, Z + 0.01), grain=0.0, r=0.012)
    board("Felt", (0.05, 1.86, 0.05), red("Fe", hd=False, axis=(0, 1, 0)), at=(-1.50, 0, Z + 0.02), grain=0.0)
    prof = [(0.17, Z - 0.26), (0.18, Z - 0.42), (0.11, Z - 0.52), (0.15, Z - 0.62), (0.13, 0.75), (0.07, 0.24), (0.10, 0.18), (0.10, 0.06), (0.001, 0.05)]
    for i, (x, y) in enumerate(((-1.20, -0.82), (-1.20, 0.82), (1.32, 0.62))):
        lathe("Lg%d" % i, prof, leg, n=50, at=(x, y, 0))
    for s in (-1, 1):                              # 발판 대
        tube("Ly%d" % s, np.array([(-0.85, s * 0.14, Z - 0.25), (-0.85, s * 0.12, 0.30)]), 0.045, leg, n=10)
    board("Pd", (0.34, 0.5, 0.12), leg, at=(-0.88, 0, 0.24), grain=0.0, r=0.03)
