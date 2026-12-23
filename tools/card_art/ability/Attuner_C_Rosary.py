# -*- coding: utf-8 -*-
"""묵주 — 둥글게 놓인 구슬 묵주, 꼬리 끝에 별 하나. 큰 구슬은 붉다"""
import numpy as np
from lib import ball, mat, spline, tube
from props import A, FLAT, brass, look, red, rot
from stars import flat_star


def build():
    look(el=56, side=0.70, fill=0.93)
    bd = mat("Bead", 0.30, 0.3, 0.1, axis=(0.3, 0.2, 1), sep=0.8)
    br = brass("Star", 0.84, axis=(0.3, 1, 0.2), sep=0.95)
    th = mat("Th", 0.05, 0.9, hatch=False, line=0.6)
    K = A(0.25, -0.95, 0.13)
    loop = spline([K, (-0.62, -1.00, 0.13), (-1.55, -0.45, 0.13), (-1.62, 0.55, 0.13), (-0.80, 1.28, 0.13), (0.45, 1.32, 0.13), (1.42, 0.80, 0.13), (1.55, -0.05, 0.13), (0.98, -0.72, 0.13), K], 500)
    tail = spline([K, (0.42, -1.30, 0.13), (0.30, -1.62, 0.13), (0.42, -1.95, 0.13)], 120)
    for nm, p in (("L", loop), ("T", tail)):
        tube(nm, p, 0.028, th, n=6)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))])
    n = 40
    for i in range(1, n):
        c = np.array([np.interp(s[-1] * i / n, s, loop[:, k]) for k in range(3)])
        big = i % 8 == 0
        ball("B%d" % i, c + A(0, 0, 0.05 if big else 0), 0.185 if big else 0.122, red("R%d" % i, hd=False, axis=(0.3, 0.2, 1)) if big else bd, n=20)
    ball("Med", K, 0.17, br, n=20, sq=(1, 1, 0.7))
    for j in (45, 72, 98):
        ball("Tb%d" % j, tail[j], 0.115, bd, n=18)
    flat_star("Star", tail[-1] + A(0.10, -0.42, 0.0), 0.56, br, rot((0, 0, 1), 12), half=0.08)
