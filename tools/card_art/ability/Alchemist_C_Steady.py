# -*- coding: utf-8 -*-
"""꾸준한 조제 — 다섯 칸 시험관대. 셋은 차고 둘은 비었다(다섯 턴 안에 섞기 세 번)"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid
from lib import ball, mat, tube
from props import A, board, cutout, look, marks, red, wood


def build():
    look(el=15, az=-14, side=0.67, fill=0.90)
    oak = wood("Oak", 0.48, axis=(0.1, 1, 0.25))
    X = np.array([-1.44, -0.72, 0.0, 0.72, 1.44])
    H = [[(x + 0.245 * np.cos(a), 0.245 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 30, endpoint=False)] for x in X]
    W = 2.02
    rect = [(-W, -0.42), (W, -0.42), (W, 0.42), (-W, 0.42)]
    cutout("Top", rect, 0.075, oak, at=(0, 0, 1.52), holes=H, r=0.02)
    board("Bot", (2 * W, 0.84, 0.16), oak, at=(0, 0, 0.10), seed=2)
    for s in (-1, 1):
        board("Sd%d" % s, (1.72, 0.84, 0.13), oak, R=np.stack([A(0, 0, 1), A(0, 1, 0), A(-1, 0, 0)], 1), at=(s * (W + 0.02), 0, 0.88), seed=4 + s)
    P = [(0.02, 0.0), (0.10, 0.015), (0.18, 0.07), (0.215, 0.18), (0.215, 2.25), (0.25, 2.32)]
    lv = (1.34, 1.34, 1.34, None, None)
    T = (0.10, 0.34, 0.10)
    top = mat("LT", 0.92, 0.3, axis=(0.1, 1, 0.1), sep=1.1)
    rim = mat("Rim", 0.96, 0.3, hd=True, line=0.8)
    for i, x in enumerate(X):
        at = A(x, 0, 0.18)
        glass("G%d" % i, P, clear("C%d" % i), at=at, n=120)
        if lv[i]:
            m = mat("Lq%d" % i, T[i], 0.25, axis=(0, 0, 1), sep=0.9, crease=False)
            liquid("L%d" % i, P, 2.02, m, at=at, top=top, inset=0.045)
            lathe_red = red("Rb%d" % i)
            from lib import lathe
            lathe("Rb%d" % i, [(0.22, 2.06), (0.245, 2.07), (0.245, 2.17), (0.22, 2.18)], lathe_red, n=50, at=at)
        lip("Lp%d" % i, 0.245, 2.32, rim, at=at, th=0.030)

    def over(O):
        for i, x in enumerate(X):
            glint(O, P, [(-0.62, 1.55, 1.98, 7)] if i < 3 else [(-0.62, 0.35, 1.15, 7), (-0.62, 1.55, 2.15, 7), (0.7, 0.5, 1.0, 5)], at=A(x, 0, 0.18))
    return marks(lambda B: None, over)
