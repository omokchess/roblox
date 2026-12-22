# -*- coding: utf-8 -*-
"""종막의 메아리 — 막 맞부딪친 심벌즈 한 쌍. 울림이 둥글게 번진다"""
import numpy as np
from gear import black
from lib import lathe, tube
from props import pen, marks, room, red, look, strip, basis, A, brass, unit


def build():
    look(el=8, side=0.70, fill=0.92, ground=False)
    rd = red()
    ln = black("Ln", 0.3)
    for i, s in enumerate((-1, 1)):
        d = unit(A(s * 0.86, -0.50, 0.26))
        br = brass("B%d" % i, (0.80, 0.52)[i], axis=d, sep=0.9)
        R = basis(d, A(0, 0, 1))
        c = A(s * 0.98, 0.1, 0.10)
        lathe("Cy%d" % i, [(0.001, 0.46), (0.22, 0.43), (0.38, 0.30), (0.46, 0.15), (0.64, 0.11), (1.62, -0.03), (1.64, -0.06)], br, n=170, at=c, R=R)
        for r in (0.80, 1.08, 1.36):
            a = np.linspace(0, 2 * np.pi, 140, endpoint=False)
            tube("G%d%g" % (i, r), c + np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0.115 - 0.143 * (r - 0.62) + 0.008], -1) @ R.T, 0.010, ln, closed=True, n=6)
        q = c + d * 0.44                           # 손에 쥐는 붉은 가죽끈 고리
        strip("St%d" % i, [q, q + A(s * 0.42, -0.10, 0.36), q + A(s * 0.88, -0.10, 0.20), q + A(s * 0.98, -0.10, -0.28), q + A(s * 0.62, -0.10, -0.56), q + A(s * 0.18, -0.05, -0.32), q], (0.1, 1, 0.15), [0.08, 0.13, 0.15, 0.16, 0.15, 0.13, 0.08], rd, solid=0.04)
    room((0, 0, 2.35))

    def draw(B):
        o = A(0, 0, -0.35)
        for g, r0, r1, w in ((90, 1.35, 2.45, 12), (80, 1.75, 2.40, 8), (100, 1.75, 2.40, 8), (270, 1.40, 1.75, 11), (252, 1.42, 1.72, 8), (288, 1.42, 1.72, 8)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * r0, o + u * (r0 + r1) / 2, o + u * r1], (w, w, 1))
    return marks(draw)
