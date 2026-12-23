# -*- coding: utf-8 -*-
"""잔류 — 종이 위의 막대자석과, 자석의 힘을 따라 줄지어 남은 쇳가루"""
import numpy as np
from gear import black, px, stroke
from lib import mat, rot
from props import A, board, iron, look, marks, paper, red
from Pulsar_R_Lock import bar


def build():
    look(el=58, side=0.72, fill=0.93, violet=True)
    dk = iron("N", 0.10, axis=(1, 0.2, 0.2), sep=0.85)
    lt = mat("S", 0.97, 0.35, 0.3, axis=(1, 0.2, 0.2), sep=1.05)
    M = rot((0, 0, 1), 12)
    board("Pp", (4.3, 3.7, 0.07), paper(tone=0.99), M, at=(0, 0, 0.035), grain=0)
    bar("Mg", A(0, 0, 0.26), M, 2.1, 0.56, 0.38, dk, lt, red("Vi", hd=False, axis=(1, 0.2, 0.2)))

    def over(O):
        rng = np.random.default_rng(6)
        g = 0.150
        X, Y = np.meshgrid(np.arange(-1.98, 2.0, g), np.arange(-1.68, 1.7, g))
        for x, y in zip(X.ravel(), Y.ravel()):
            x, y = x + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.05, 0.05)
            if abs(x) < 1.12 and -0.36 < y < 0.60:  # 자석과 그 윗면이 가리는 자리
                continue
            a, b = A(x + 0.92, y), A(x - 0.92, y)   # 두 극
            ra, rb = np.hypot(*a), np.hypot(*b)
            F = a / ra ** 3 - b / rb ** 3
            u = F / np.linalg.norm(F)
            near = min(ra, rb)
            edge = max(abs(x) / 2.0, abs(y) / 1.7)
            if rng.uniform() > np.clip(1.75 - 0.55 * near, 0.45, 1) or edge > 1 - 0.10 * rng.uniform():
                continue
            l, w = 0.085, np.clip(16 - 5.0 * near, 7, 13)
            q = [M @ A(x - u[0] * l, y - u[1] * l, 0.075), M @ A(x, y, 0.075), M @ A(x + u[0] * l, y + u[1] * l, 0.075)]
            stroke(O, px(np.array(q)), [w * 0.5, w, w * 0.5])
    return marks(lambda B: None, over)
