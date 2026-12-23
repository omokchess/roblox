# -*- coding: utf-8 -*-
"""별 순례 — 별을 새긴 화살 널판이 두 갈래 길을 가리키는 이정표. 기둥에 붉은 끈을 매었다"""
import numpy as np
from bloom import star
from gear import black
from lib import mat, rock, rot, tube
from props import A, STAND, bow, cutout, look, red, wood, beam, coil
from stars import flat_star


def build():
    look(el=9, side=0.72, fill=0.95)
    oak = wood("Post", 0.40, axis=(0.3, 0.3, 1))
    pl = wood("Board", 0.70, axis=(0.1, 0.3, 1))
    ink = black("Star", 0.8)
    st = mat("Rock", 0.60, 0.9, axis=(0.3, 0.4, 1), sep=0.95)
    beam("Post", A(0, 0.12, 0), A(0.02, 0.12, 3.75), (0.27, 0.27), oak, seed=2)
    cutout("Cap", [(-0.24, 0), (0.24, 0), (0, 0.30)], 0.22, oak, STAND, at=(0.02, 0.12, 3.72), vox=0.014)
    for i, (z, s, tilt, L) in enumerate(((3.10, 1, 5, 1.75), (2.25, -1, -4, 1.60))):
        M = STAND @ rot((0, 0, 1), tilt)
        P = np.array([(-0.55, -0.32), (L - 0.38, -0.32), (L, 0), (L - 0.38, 0.32), (-0.55, 0.32), (-0.44, 0)]) * (s, 1)
        at = A(0, -0.10, z)
        cutout("Bd%d" % i, P[::s], 0.06, pl, M, at=at, r=0.015, vox=0.013, disp=lambda V: 0.012 * (0.5 + 0.5 * np.sin(V[:, 1] * 38 + np.sin(V[:, 0] * 3))) ** 6)
        flat_star("St%d" % i, at + M @ A(s * (L - 0.78), 0, 0.07), 0.23, ink, M, half=0.012)
        for x in (-0.06, 0.08):
            tube("Nl%d%g" % (i, x), np.array([at + M @ A(x, 0.1 * (1 if x > 0 else -1), 0.05), at + M @ A(x, 0.1 * (1 if x > 0 else -1), 0.09)]), 0.035, mat("Nl%d%g" % (i, x), 0.1), n=10)
    tube("Cd", coil(np.eye(3), (0.01, 0.12, 0), 0.215, 1.34, 1.50, 3), 0.05, red(), n=8)
    bow("Bw", A(0.0, -0.12, 1.42), 0.55, red("Bow"))
    for i, (x, y, k, sd) in enumerate(((-0.42, -0.10, 0.34, 3), (0.36, -0.22, 0.30, 5), (0.02, -0.38, 0.24, 8), (0.66, 0.15, 0.20, 9), (-0.72, 0.12, 0.20, 11))):
        rock("Rk%d" % i, A(x, y, k * 0.45), k, st, sd)
