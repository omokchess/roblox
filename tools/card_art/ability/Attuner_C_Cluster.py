# -*- coding: utf-8 -*-
"""별무리 — 별 일곱 개를 모아 담은 유리 단지(게임의 일곱 별 1:1, 모두 같은 배율)"""
import numpy as np
from gear import px, rays
from lib import lathe, mat, rot
from props import A, STAND, bow, coil, look, marks, red, room, wood
from lib import tube
from stars import game_star, glass

PROF = [(0.001, 0.02), (1.05, 0.02), (1.28, 0.14), (1.36, 0.60), (1.36, 1.75), (1.22, 2.20), (0.84, 2.48), (0.78, 2.62), (0.86, 2.74)]


def build():
    look(el=11, side=0.60, fill=0.93)
    st = mat("Star", 0.94, 0.35, 0.2, axis=(0.4, 0.2, 1), sep=0.95)
    ck = wood("Cork", 0.46, axis=(0, 0, 1))
    k = 1.42
    for i, (x, y, z, a, b, c) in enumerate(((-0.70, 0.10, 0.50, 8, -14, 10), (0.08, -0.15, 0.46, -20, -22, -8), (0.78, 0.05, 0.55, 30, -10, -14), (-0.42, -0.10, 1.18, -32, -12, 14), (0.44, -0.18, 1.20, 14, -16, -10), (-0.66, 0.05, 1.86, 20, -10, 8), (0.18, 0.0, 1.98, -6, -14, -12))):
        game_star("S%d" % i, A(x, y, z), rot((0, 0, 1), c) @ STAND @ rot((0, 0, 1), a) @ rot((1, 0, 0), b), st, k)
    lathe("Foot", [(0.001, 0.0), (1.12, 0.0), (1.16, 0.04), (0.001, 0.05)], mat("Ft", 0.9, 0.3, sep=1.1), n=100)
    lathe("Cork", [(0.70, 2.62), (0.76, 3.02), (0.70, 3.08), (0.001, 3.08)], ck, n=80)
    rd = red()
    tube("Cd", coil(np.eye(3), (0, 0, 0), 0.86, 2.54, 2.66, 2), 0.05, rd, n=8)
    bow("Bw", A(0, -0.90, 2.56), 0.62, rd)
    room(*[(s * r, 0, z) for r, z in PROF for s in (-1, 1)], (-1.75, 0, 1.4), (1.75, 0, 1.4))

    def over(O):
        glass(O, PROF, w=12, shine=((-0.90, 0.42, 0.72, 10), (0.90, 0.45, 0.62, 8)))
    return marks(lambda B: rays(B, px(A(0, 0, 1.3))[0], [(b, 0, 70) for b in (-6, 12, 30, 150, 168, 186)], px(A(1.5, 0, 1.3))[0][0] - px(A(0, 0, 1.3))[0][0], 9), over)
