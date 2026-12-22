# -*- coding: utf-8 -*-
"""칼끝 겨누기 — 붉은 실에 매달린 방울 바로 밑에서 딱 멎은 대태도(온 길이, 게임 비율). 방울은 울리지 않는다"""
import numpy as np
from gear import black, px, rays
from lib import ball, lathe, spline, tube
from props import A, brass, iron, look, marks, red, toward, true_odachi, unit


def build():
    look(el=5, lens=100, side=0.74, fill=0.93, ground=False)
    d = unit(A(0.80, 0.0, 0.60))
    true_odachi(toward(d, A(0, 1, 0)), A(0, 0, 0))
    T = d * 5.78 + A(0.06, 0, 0.10)               # 휜 칼끝 자리(위로 뜬 만큼)
    c = T + A(-0.52, 0, 0.78)
    br = brass("Bell", 0.72, sep=0.8)
    lathe("Bell", [(0.001, -0.42), (0.20, -0.38), (0.38, -0.16), (0.42, 0.02), (0.41, 0.06), (0.45, 0.09), (0.41, 0.12), (0.36, 0.26), (0.18, 0.40), (0.001, 0.43)], br, n=80, at=c)
    ink = black("Slit")
    a = np.radians(np.linspace(-150, -30, 20))
    tube("Slit", np.stack([c[0] + 0.40 * np.cos(a), 0 * a - 0.20, c[2] - 0.02 + 0.40 * np.sin(a)], -1), 0.035, ink, n=6)
    ball("HoleA", c + A(-0.30, -0.22, -0.10), 0.065, ink, n=10)
    ball("HoleB", c + A(0.30, -0.22, -0.10), 0.065, ink, n=10)
    rd = red()
    tube("Eye", spline([c + A(-0.08, 0, 0.42), c + A(-0.09, 0, 0.55), c + A(0, 0, 0.62), c + A(0.09, 0, 0.55), c + A(0.08, 0, 0.42)], 24), 0.03, br, n=8)
    tube("Cord", np.linspace(c + A(0, 0, 0.60), c + A(0, 0, 1.05), 12), 0.038, rd, n=8)
    return marks(lambda B: rays(B, px(T)[0], [(75, 0, 70), (35, 0, 60), (-5, 0, 70), (-45, 0, 56)], 26, 8))
