# -*- coding: utf-8 -*-
"""광기 어린 눈 — 용광로를 들여다보는 대장장이의 둥근 보안경. 붉은 머리띠"""
import numpy as np
from gear import px, stroke, black
from lib import ball, lathe, mat, spline, tube
from props import marks, red, look, strip, basis, A, brass, unit


def build():
    look(el=20, side=0.72, fill=0.88)
    lea = mat("Lea", 0.42, 0.6, axis=(0, 1, 0.2), sep=0.85)
    br = brass("Rim", 0.80, axis=(0, 1, 0.1), sep=0.85)
    gl = mat("Glass", 0.10, 0.15, 0.5, axis=(0.5, 0.2, 1), sep=0.9, crease=False)
    rd = red()
    for s in (-1, 1):
        d = unit(A(s * 0.22, -1, 0.30))
        R = basis(d, A(1, 0, 0))
        c = A(s * 0.98, -0.30 + 0.0, 0.98)
        lathe("Cup%d" % s, [(0.98, -0.62), (0.96, -0.40), (0.84, -0.06), (0.80, 0.06)], lea, n=120, at=c, R=R, solid=0.04)
        lathe("Rim%d" % s, [(0.70, 0.04), (0.68, 0.16), (0.74, 0.22), (0.86, 0.20), (0.90, 0.10), (0.88, 0.0), (0.80, -0.04)], br, n=140, at=c, R=R)
        for k in range(16):                        # 톱니진 조임테
            a = 2 * np.pi * k / 16
            ball("Kn%d%d" % (s, k), c + R @ A(0.90 * np.cos(a), 0.90 * np.sin(a), 0.09), 0.055, br, 10)
        lathe("Gl%d" % s, [(0.001, 0.17), (0.40, 0.14), (0.70, 0.06)], gl, n=90, at=c, R=R)
        for k in range(3):                         # 옆 숨구멍
            a = np.radians((160 if s < 0 else -20) + 20 * (k - 0.0))
            ball("Vt%d%d" % (s, k), c + R @ A(0.93 * np.cos(a), 0.93 * np.sin(a), -0.28), 0.05, black("V"), 8)
    tube("Bridge", spline([(-0.30, -0.50, 1.12), (0, -0.62, 1.26), (0.30, -0.50, 1.12)], 24), 0.085, br, n=14)
    strip("Strap", [(1.86, 0.02, 0.98), (2.20, 0.55, 0.92), (1.70, 1.45, 0.72), (0.40, 1.95, 0.55), (-0.90, 1.80, 0.62), (-1.95, 1.20, 0.80), (-2.15, 0.45, 0.94), (-1.86, 0.02, 0.98)], (0, 0, 1), 0.21, rd, n=240, solid=0.05)

    def over(O):                                   # 유리에 비친 빛
        for s in (-1, 1):
            d = unit(A(s * 0.22, -1, 0.30))
            R = basis(d, A(1, 0, 0))
            c = A(s * 0.98, -0.30, 0.98)
    f = marks(lambda B: None, over)
    W = np.zeros_like(f["black"])
    for s in (-1, 1):
        d = unit(A(s * 0.22, -1, 0.30))
        R = basis(d, A(1, 0, 0))
        c = A(s * 0.98, -0.30, 0.98)
        for r, a0, a1, w in ((0.47, 112, 172, 20), (0.30, 125, 160, 9)):
            a = np.radians(np.linspace(a0, a1, 24))
            stroke(W, px(np.array([c + R @ A(r * np.cos(t), -r * np.sin(t) if R[2, 1] < 0 else r * np.sin(t), 0.16) for t in a])), [3, w, w, 3])
    f["white"] = W
    return f
