# -*- coding: utf-8 -*-
"""들이받기 — 틀에 밧줄로 매단 공성추. 뒤로 당겼다 그대로 들이받는다"""
import numpy as np
from lib import ball, lathe, mat
from props import pen, marks, red, iron, rope, look, beam, basis, A, wood, unit


def build():
    look(el=8, az=-22, side=0.62, fill=0.92)
    oak = wood("Oak", 0.42, axis=(0.3, 0.3, 1))
    log = wood("Log", 0.82, axis=(1, 0.05, 0), sep=1.0)
    ir = iron("Head", 0.26, axis=(1, 0, 0))
    hemp = mat("Rope", 0.85, 0.8, hd=True, sep=0.75)
    rd = red(hd=False, axis=(1, 0, 0))
    for x in (-0.95, 1.45):                        # 삼각 틀 둘
        for s in (-1, 1):
            beam("Lg%g%d" % (x, s), A(x, s * 1.12, 0.05), A(x, -s * 0.10, 3.2), (0.18, 0.16), oak, face=(1, 0, 0))
    for s in (-1, 1):
        beam("Sl%d" % s, A(-1.45, s * 1.10, 0.10), A(1.95, s * 1.10, 0.10), (0.20, 0.20), oak)
    beam("Rg", A(-1.45, 0, 3.12), A(1.95, 0, 3.12), (0.22, 0.22), oak)
    d = unit(A(-1, 0, 0.0))
    c = A(0.05, 0, 1.42)
    X = basis(d, A(0, 0, 1))
    lathe("Log", [(0.001, -2.35), (0.30, -2.33), (0.33, -2.2), (0.34, 0), (0.35, 2.15)], log, n=80, at=c, R=X)
    # 무쇠 머리: 고리 둘, 네모난 턱, 뭉툭한 이마
    lathe("Head", [(0.36, 1.86), (0.43, 1.88), (0.43, 2.00), (0.38, 2.04), (0.40, 2.20), (0.56, 2.30), (0.60, 2.42), (0.60, 2.66), (0.54, 2.76), (0.36, 2.84), (0.001, 2.88)], ir, n=90, at=c, R=X)
    for k in range(6):                             # 머리의 큰 못
        a = 2 * np.pi * k / 6 + 0.3
        ball("Rv%d" % k, c + X @ A(0.60 * np.cos(a), 0.60 * np.sin(a), 2.54), 0.075, iron("Rv", 0.8), 12)
    for z in (-1.95, 0.25):
        lathe("Bd%g" % z, [(0.34, z), (0.385, z + 0.01), (0.385, z + 0.20), (0.34, z + 0.21)], rd, n=70, at=c, R=X)
    for i, z in enumerate((-1.05, 0.80)):          # 매단 밧줄(통나무를 한 바퀴 감는다)
        p = c + d * z
        a = np.linspace(0, 2 * np.pi, 60)
        rope("Lp%d" % i, p + np.stack([0 * a, 0.40 * np.cos(a), 0.40 * np.sin(a)], -1), 0.060, hemp)
        rope("Rp%d" % i, np.array([p + A(0, -0.10, 0.40), A(p[0] + 0.30, -0.10, 3.05)]), 0.060, hemp)

    def draw(B):
        for z, x0, x1, w in ((1.70, 2.55, 3.15, 8), (1.42, 2.60, 3.35, 10), (1.14, 2.55, 3.10, 8)):
            pen(B, [(x0, 0, z), ((x0 + x1) / 2, 0, z), (x1, 0, z)], (w, w, 1))
        o = c + d * 2.95
        for g, r0, r1, w in ((180, 0.12, 0.42, 11), (152, 0.16, 0.44, 9), (208, 0.16, 0.44, 9)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * r0, o + u * (r0 + r1) / 2, o + u * r1], (w, w, 1))
    return marks(draw)
