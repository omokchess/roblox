# -*- coding: utf-8 -*-
"""비브라토 — 줄 하나로 떨림을 재는 모노코드. 가운데가 떤다"""
import numpy as np
from gear import px, stroke, black
from lib import lathe, mat, tube
from props import marks, room, arcs, red, STAND, look, cutout, oval, board, basis, A, wood


def build():
    look(el=18, az=-12, side=0.69, fill=0.88)
    oak = wood("Oak", 0.46, axis=(0.1, 0.3, 1), sep=0.95)
    tp = wood("Top", 0.84, axis=(0.05, 1, 0.2), sep=1.1)
    ink = black("In", 0.5)
    st = mat("St", 0.75, 0.3, 0.7, sep=0.8)
    L, H = 5.0, 0.92
    board("Bx", (L, 1.05, H - 0.12), oak, at=(0, 0, 0.12 + (H - 0.12) / 2), seed=2, r=0.03)
    board("Tp", (L + 0.12, 1.17, 0.08), tp, at=(0, 0, H + 0.02), seed=6)
    for x in (-2.1, 2.1):
        board("Ft%g" % x, (0.30, 1.2, 0.13), oak, at=(x, 0, 0.06), grain=0.0)
    for x in (-1.25, 0, 1.25):                     # 옆 울림구멍
        cutout("Ho%g" % x, oval((0, 0), 0.17), 0.012, ink, STAND, at=(x, -0.535, 0.52), r=0.004)
    X0, X1, Z = -1.72, 1.55, H + 0.46
    for x in (X0, X1):                             # 줄받침 둘
        cutout("Br%g" % x, [(-0.34, 0), (0.34, 0), (0.10, 0.40), (-0.10, 0.40)], 0.07, oak, basis(A(1, 0, 0), A(0, 1, 0)), at=(x, 0, H + 0.06), r=0.015)
    tube("Sa", np.array([(-2.25, 0, H + 0.20), (X0, 0, Z)]), 0.018, ink, n=6)
    tube("Sb", np.array([(X1, 0, Z), (2.25, 0, H + 0.20)]), 0.018, ink, n=6)
    for x in (-2.25, 2.25):
        lathe("Pg%g" % x, [(0.07, 0), (0.07, 0.26), (0.10, 0.30), (0.001, 0.34)], st, n=24, at=(x, 0, H + 0.05))
    tube("Pk", np.array([(2.25, -0.28, H + 0.34), (2.25, 0.28, H + 0.34)]), [0.09, 0.09], red("Pk"), n=14)
    tube("Rb", np.array([(X1, -0.13, H + 0.28), (X1, 0.13, H + 0.28)]), 0.085, red("Rb"), n=12)
    room((0, 0, Z + 0.95))

    def over(O):
        x = np.linspace(X0, X1, 90)
        u = (x - X0) / (X1 - X0)
        for k, w in ((0.44, 8), (0.26, 6), (0.0, 5), (-0.18, 6), (-0.32, 8)):
            stroke(O, px(np.stack([x, 0 * x, Z + k * np.sin(np.pi * u)], -1)), [5, w, w, 5])

    def draw(B):
        arcs(B, A((X0 + X1) / 2, 0, Z - 0.30), A(1, 0, 0), A(0, 0, 1), [(1.02, 66, 114, 8), (1.26, 72, 108, 6)])
    return marks(draw, over)
