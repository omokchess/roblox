# -*- coding: utf-8 -*-
"""붙잡기 — 사슬에 매달린 세 갈래 쇠집게가 작은 별을 꽉 움켜쥐고 놓지 않는다"""
import numpy as np
from gear import links
from lib import ball, lathe, mat, spline, tube
from props import A, brass, hoop, iron, look, marks, pen, red, shaft, basis


def build():
    look(el=6, side=0.62, fill=0.95, ground=False)
    ir = mat("Claw", 0.40, 0.35, 0.7, hd=True, sep=0.85)
    dk = iron("Head", 0.30)
    br = brass("Pin", 0.80)
    pl = mat("Star", 0.80, 0.8, axis=(0.3, 0.15, 1), sep=1.0, crease=False)
    C = A(0, 0, 0)
    ball("Star", C, 0.98, pl, n=80, noise=0.02, seed=4)
    for i, (lo, la, r) in enumerate(((-28, 22, 0.17), (18, -8, 0.22), (-8, -34, 0.13), (38, 30, 0.12))):       # 분화구 고리
        d = A(np.sin(np.radians(lo)) * np.cos(np.radians(la)), -np.cos(np.radians(lo)) * np.cos(np.radians(la)), np.sin(np.radians(la)))
        hoop("Cr%d" % i, C + d * 0.98, basis(d, A(0, 0, 1)), r, 0.030, pl)
    shaft("Head", [(0.001, 1.38), (0.40, 1.40), (0.50, 1.50), (0.50, 1.72), (0.34, 1.84), (0.20, 1.98), (0.16, 2.12), (0.001, 2.14)], dk, n=80, smooth=0)
    lathe("Bd", [(0.505, 1.54), (0.545, 1.57), (0.545, 1.66), (0.505, 1.69)], red(), n=80)
    for i, g in enumerate((-90 - 62, -90 + 62, 90, -90)):
        a = np.radians(g)
        d = A(np.cos(a), np.sin(a), 0)
        q = spline([d * 0.40 + A(0, 0, 1.56), d * 0.98 + A(0, 0, 1.30), d * 1.34 + A(0, 0, 0.55), d * 1.24 + A(0, 0, -0.30), d * 0.82 + A(0, 0, -0.86), d * 0.40 + A(0, 0, -1.02)], 70)
        tube("Cl%d" % i, q, np.interp(np.linspace(0, 1, 70), [0, 0.3, 0.7, 1], [0.11, 0.155, 0.12, 0.012]), ir, n=14)
        ball("Pn%d" % i, q[12] + d * 0.05, 0.12, br, n=14)
    links("Ch", np.linspace(A(0, 0, 2.26), A(0, 0, 3.25), 20), ir, L=0.42, W=0.28, r=0.052)
