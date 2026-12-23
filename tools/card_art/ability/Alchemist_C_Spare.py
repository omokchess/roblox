# -*- coding: utf-8 -*-
"""여분 병 — 손잡이 달린 나무 상자에 꽂힌 빈 병 여섯"""
import numpy as np
from glassware import clear, glass, glint, lip
from lib import mat, tube
from props import A, board, cutout, look, marks, red, wood


def build():
    look(el=19, az=-24, side=0.66, fill=0.93)
    oak = wood("Oak", 0.50, axis=(0.1, 0.2, 1))
    hole = [(-0.24, 2.32), (0.24, 2.32), (0.30, 2.40), (0.24, 2.48), (-0.24, 2.48), (-0.30, 2.40)]
    # 가운데 널이 곧 손잡이
    cutout("Mid", [(-1.42, 0.05), (1.42, 0.05), (1.42, 1.0), (0.95, 1.30), (0.55, 2.45), (0.42, 2.62), (-0.42, 2.62), (-0.55, 2.45), (-0.95, 1.30), (-1.42, 1.0)], 0.05, oak, R=np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1), holes=[hole], r=0.02)
    for s in (-1, 1):
        for k in range(2):
            board("Sd%d%d" % (s, k), (2.96, 0.36, 0.07), oak, R=np.stack([A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)], 1), at=(0, s * 0.92, 0.24 + 0.44 * k), seed=k + 5 * s)
        board("En%d" % s, (1.90, 0.84, 0.07), oak, R=np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), at=(s * 1.46, 0, 0.46), seed=9 + s)
    board("Bt", (2.9, 1.8, 0.07), oak, at=(0, 0, 0.06), seed=1)
    tube("Wrap", np.linspace(A(-0.20, 0, 2.55), A(0.20, 0, 2.55), 8), 0.115, red("Wrap"), n=20)
    P = [(0.02, 0.0), (0.33, 0.0), (0.37, 0.06), (0.37, 0.98), (0.30, 1.20), (0.135, 1.42), (0.12, 1.78)]
    rim = mat("Rim", 0.96, 0.3, hd=True, line=0.8)
    B = [A(x, y, 0.10) for y in (0.47, -0.47) for x in (-0.94, 0.0, 0.94)]
    for i, at in enumerate(B):
        glass("G%d" % i, P, clear("C%d" % i), at=at, n=120)
        lip("L%d" % i, 0.135, 1.78, rim, at=at, th=0.042)

    def over(O):
        for at in B[3:]:
            glint(O, P, [(-0.72, 0.98, 1.24, 8), (0.5, 1.5, 1.70, 5)], at=at)
    return marks(lambda B_: None, over)
