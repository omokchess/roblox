# -*- coding: utf-8 -*-
"""알코르 — 이젤에 세운 별자리 판. 국자의 일곱 별 곁, 손잡이 가운데 별 옆에 붉은 여덟째 별이 있다"""
import numpy as np
from lib import mat, rot, tube
from props import A, STAND, beam, board, look, red, wood
from stars import flat_star

SEVEN = [(-1.22, 0.10), (-0.72, 0.44), (-0.22, 0.34), (0.22, 0.12), (0.34, -0.50), (1.10, -0.56), (1.22, 0.16)]


def build():
    look(el=8, az=-8, side=0.72, fill=0.95)
    oak = wood("Oak", 0.50, axis=(0.2, 0.3, 1))
    dk = mat("Slate", 0.13, 0.8, axis=(0.3, 0.2, 1), sep=1.0, crease=False)
    st = mat("Star", 1.0, 0.6, hatch=False, glow=0.6, line=0.8)
    M = rot((1, 0, 0), -12)
    R = M @ STAND
    C = A(0, 0, 2.15)
    P = lambda x, y, z=0.0: C + R @ A(x, y, z)
    board("Slate", (3.2, 2.2, 0.10), dk, R, at=C, grain=0)
    for s in (-1, 1):
        beam("Fh%d" % s, P(-1.72, s * 1.12), P(1.72, s * 1.12), (0.20, 0.22), oak, face=R[:, 2])
        beam("Fv%d" % s, P(s * 1.62, -1.12), P(s * 1.62, 1.12), (0.20, 0.22), oak, face=R[:, 2])
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)):
        tube("L%d%d" % (i, j), np.array([P(*SEVEN[i], 0.07), P(*SEVEN[j], 0.07)]), 0.020, st, n=6)
    for i, (x, y) in enumerate(SEVEN):
        flat_star("S%d" % i, P(x, y, 0.09), 0.22, st, R, turn=(i * 13) % 20 - 10)
    flat_star("Alcor", P(-0.62, 0.84, 0.09), 0.20, red("Alcor", hd=False, axis=(0.3, 0.2, 1)), R, turn=8)
    for s in (-1, 1):                              # 이젤 다리
        beam("Lg%d" % s, A(s * 0.35, 0.42, 3.95), A(s * 1.62, 0.02, 0.0), (0.15, 0.15), oak)
    beam("Lb", A(0, 0.55, 3.9), A(0.1, 1.9, 0.0), (0.15, 0.15), oak)
    beam("Top", A(-0.52, 0.40, 3.80), A(0.52, 0.40, 3.80), (0.20, 0.22), oak)
    beam("Ledge", P(-1.85, -1.30, 0.16), P(1.85, -1.30, 0.16), (0.16, 0.40), oak, face=R[:, 2])
