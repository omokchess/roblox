# -*- coding: utf-8 -*-
"""원샷 — 손잡이 널판에 꽂힌 작은 잔 셋. 모두 가득 차 단숨에 들이켜기를 기다린다"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid
from lib import lathe, mat, tube
from props import A, bow, cutout, look, marks, red, wood


def build():
    look(el=24, az=-14, side=0.71, fill=0.86)
    oak = wood("Oak", 0.50, axis=(0.1, 1, 0.2))
    hole = mat("Hole", 0.02, 1.0, crease=False)
    rim = mat("Rim", 0.97, 0.2, hd=True, sep=1.1)
    top = mat("Top", 0.95, 0.4, axis=(0.1, 1, 0.1), sep=1.1)
    H = 0.16
    cutout("Board", [(-2.1, -0.62), (1.25, -0.62), (1.50, -0.42), (1.78, -0.22), (2.75, -0.20), (2.90, 0), (2.75, 0.20), (1.78, 0.22), (1.50, 0.42), (1.25, 0.62), (-2.1, 0.62), (-2.25, 0.45), (-2.25, -0.45)], H, oak, at=(0, 0, H + 0.02), r=0.05,
           holes=[[(2.62 + 0.09 * np.cos(a), 0.09 * np.sin(a)) for a in np.linspace(0, 6.28, 24, endpoint=False)]])
    P = [(0.02, 0.10), (0.36, 0.10), (0.40, 0.16), (0.44, 0.9), (0.48, 1.62)]
    X = (-1.50, -0.36, 0.78)
    T = (0.12, 0.42, 0.72)
    for i, x in enumerate(X):
        at = A(x, 0, 2 * H)
        glass("G%d" % i, P, clear("C%d" % i), at=at)
        lathe("B%d" % i, [(0.40, 0.0), (0.42, 0.04), (0.41, 0.12), (0.37, 0.20), (0.001, 0.20)], mat("Bt%d" % i, 0.9, 0.2, axis=(0, 0, 1), sep=0.9), n=70, at=at)
        liquid("L%d" % i, P, 2 * H + 1.46, mat("Lq%d" % i, T[i], 0.25, axis=(0, 0, 1), sep=0.9, crease=False), at=at, top=top, inset=0.10)
        lip("Lp%d" % i, 0.485, 1.62, rim, at=at, th=0.028)
    tube("Tie", np.array([A(1.95, 0, 0.18), A(2.14, 0, 0.18)]), 0.265, red("Tie"), n=24)
    bow("Bow", A(2.05, -0.26, 0.38), 0.55, red("Bow"), side=(0, -0.7, 0.7), tails=((-0.35, -0.55), (0.55, -0.50)))

    def over(O):
        for x in X:
            glint(O, P, [(-0.72, 0.3, 1.35, 11), (0.80, 0.5, 1.2, 7)], at=A(x, 0, 2 * H))
    return marks(lambda B: None, over)
