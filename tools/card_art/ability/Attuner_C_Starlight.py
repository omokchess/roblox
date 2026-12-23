# -*- coding: utf-8 -*-
"""별빛 조준 — 눈금 자를 따라 가로대를 밀며 별을 겨누는 십자 측각기(야곱의 지팡이)"""
import numpy as np
from gear import px
from lib import ball, mat, tube, unit
from props import A, basis, beam, board, brass, look, marks, pen, red, room, wood
from stars import pen_star


def build():
    look(el=10, side=0.72, fill=0.94, ground=False)
    oak = wood("Staff", 0.60, axis=(0.8, 0.1, 0.5))
    dk = wood("Vane", 0.36, axis=(0.3, 0.3, 1))
    br = brass("Clamp", 0.72, axis=(0.8, 0.1, 0.5))
    ink = mat("Ink", 0.02, 1.0, hatch=False, line=0.4)
    d = unit(A(0.82, -0.22, 0.44))
    up = unit(A(0, 0, 1) - d * d[2])
    s = np.cross(d, up)
    P = lambda t, u=0.0, v=0.0: d * t + up * u + s * v
    beam("Staff", P(-1.75), P(1.45), (0.27, 0.27), oak, face=-s if s[1] > 0 else s)
    f = (-s if s[1] > 0 else s) * 0.14
    for i in range(15):
        t = -1.5 + 0.17 * i
        tube("Tk%d" % i, np.array([P(t, 0.12) + f, P(t, -0.12 if i % 4 == 0 else 0.0) + f]), 0.020, ink, n=6)
    for i, (t, h) in enumerate(((-0.62, 0.80), (0.72, 1.32))):
        beam("Vn%d" % i, P(t, -h), P(t, h), (0.27, 0.13), dk, face=f)
        board("Cl%d" % i, (0.46, 0.50, 0.42), br, basis(unit(f), d), at=P(t), grain=0, r=0.05)
        for e in (-1, 1):
            ball("Kb%d%d" % (i, e), P(t, e * (h + 0.05)), 0.15, br, n=16)
    ball("Eye", P(-1.82), 0.21, red("Eye", hd=False, axis=(0.3, 0.2, 1)), n=20)
    S = P(2.42, 0.0)
    room(S + A(0.42, 0, 0.42))

    def draw(B):
        pen_star(B, S, 128, 13)
        for a, b in ((1.58, 1.72), (1.80, 1.94)):
            pen(B, [P(a), P((a + b) / 2), P(b)], (4, 8, 4), 12)
    return marks(draw)
