# -*- coding: utf-8 -*-
"""덩치 — 방 한가운데를 차지한 커다란 천구의. 지평 고리와 네 다리가 겨우 버틴다. 곁의 작은 공이 크기를 말해 준다"""
import numpy as np
from gear import px, stroke
from bloom import fill, star
from lib import ball, lathe, mat, tube
from props import A, brass, hoop, look, marks, pen, red, rot, shaft, wood


def build():
    look(el=13, side=0.70, fill=0.95)
    gl = mat("Globe", 0.78, 0.6, axis=(0.40, 0.05, 1), sep=1.05, crease=False)
    br = brass("Ring", 0.68, axis=(0, 0, 1), sep=0.8)
    oak = wood("Oak", 0.38, axis=(0, 0, 1))
    C, r = A(0, 0, 2.05), 1.50
    ball("Globe", C, r, gl, n=100)
    M = rot((0, 1, 0), 22)                         # 기운 축
    lathe("Hor", [(1.56, -0.05), (1.86, -0.05), (1.88, 0.0), (1.86, 0.06), (1.56, 0.06), (1.56, -0.05)], oak, n=170, at=C)
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    tube("Mer", C + np.stack([1.60 * np.cos(a), 0 * a, 1.60 * np.sin(a)], -1) @ rot((0, 0, 1), 28).T, 0.055, br, closed=True, n=10)
    for k in range(4):
        g = np.radians(45 + 90 * k + 8)
        d = A(np.cos(g), np.sin(g), 0)
        shaft("Leg%d" % k, [(0.001, 0), (0.09, 0.02), (0.13, 0.14), (0.08, 0.26), (0.10, 0.9), (0.15, 1.35), (0.10, 1.55), (0.14, 1.75), (0.13, 2.0)], oak, at=d * 1.70, n=36, smooth=80)
    for i, (p, q) in enumerate(((0, 2), (1, 3))):
        g, h = np.radians(53 + 90 * p), np.radians(53 + 90 * q)
        tube("X%d" % i, np.linspace(A(np.cos(g), np.sin(g), 0) * 1.70 + A(0, 0, 0.42), A(np.cos(h), np.sin(h), 0) * 1.70 + A(0, 0, 0.42), 10), 0.055, oak, n=10)
    e = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    tube("Ecl", C + np.stack([1.512 * np.cos(e), 1.512 * np.sin(e), 0 * e], -1) @ (M @ rot((1, 0, 0), 18)).T, 0.035, red("Ecl"), closed=True, n=8)
    ball("Tiny", A(-1.65, -1.75, 0.20), 0.20, mat("Tiny", 0.4, 0.3, 0.6, axis=(0, 0, 1), sep=0.8), n=24)

    def over(O):
        s = lambda lo, la: C + 1.505 * A(np.sin(np.radians(lo)) * np.cos(np.radians(la)), -np.cos(np.radians(lo)) * np.cos(np.radians(la)), np.sin(np.radians(la)))
        pts = [(-46, 50), (-26, 38), (-8, 46), (14, 34), (30, 48), (-40, -22), (-20, -34), (6, -24), (22, -38)]
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8)):
            pen(O, [s(*pts[i]), s((pts[i][0] + pts[j][0]) / 2, (pts[i][1] + pts[j][1]) / 2), s(*pts[j])], (4, 4, 4), 20)
        np.maximum(O, fill([px(s(*p))[0] + star(5, 21 if n % 3 else 28, 9, 10 * n) for n, p in enumerate(pts)]), out=O)
    return marks(lambda B: None, over)
