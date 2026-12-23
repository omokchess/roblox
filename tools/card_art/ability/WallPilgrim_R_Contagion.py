# -*- coding: utf-8 -*-
"""전염 — 줄지어 꽂힌 성냥. 첫 개비의 불이 옆 개비로 차례차례 옮겨 붙는다"""
from workshop import *


def build():
    look(el=9, az=-6, side=0.70, fill=0.94)
    oak, sk = wood("Oak", 0.48, axis=(0.1, 0.4, 1)), mat("Sk", 0.96, 0.85, axis=(0, 0, 1), sep=1.0, crease=False)
    ch, rd = black("Ch"), red("Hd", hd=False, axis=(0, 0, 1), tone=0.5)
    fl, core = mat("Fl", 1.0, 0.9, hatch=False, glow=0.7), red("Co", hatch=False, glow=0.2)
    board("Bs", (3.5, 0.78, 0.40), oak, at=(0, 0, 0.20), seed=4, grain=0.02)
    xs = np.linspace(-1.40, 1.40, 6)
    fh = (1.05, 0.95, 0.66, 0.0, 0.0, 0.0)
    for i, x in enumerate(xs):
        h = 1.75 - (0.16, 0.05, 0, 0, 0, 0)[i]
        w = 0.062
        lean = (0.10, 0.04, 0.0, 0.0, 0.0, 0.0)[i]
        q = A(x, 0, 0.36)
        top = q + A(lean, 0, h)
        tube("Sk%d" % i, np.array([q, (q + top) / 2 + A(-lean * 0.3, 0, 0), top]), w * 1.25, sk, n=4)
        burnt = (0.62, 0.34, 0.12, 0, 0, 0)[i]
        if burnt:
            tube("Bn%d" % i, np.array([top - A(lean * burnt * 0.8, 0, h * burnt * 0.6), top + A(0, 0, 0.02)]), [w * 1.1, w * 1.28], ch, n=8)
        ball("Hd%d" % i, top + A(0, 0, 0.05), 0.125, ch if burnt else rd, 18, sq=(0.85, 0.85, 1.25))
        if fh[i]:
            flame("Fl%d" % i, top + A(0.02, -0.02, -0.10), fh[i], 0.24 * fh[i] ** 0.6, fl, core, bend=-0.16 if i == 1 else 0.14)

    def draw(B):                                   # 불이 옮겨 가는 쪽
        z = 3.05
        for i in range(2, 5):
            a, b = A(xs[i] + 0.10, 0, z - 0.15 * (i - 2) - 0.32), A(xs[i + 1] - 0.08, 0, z - 0.15 * (i - 1) - 0.42)
            m = (a + b) / 2 + A(0, 0, 0.24)
            pen(B, [a, m, b], (2, 9, 9), 24)
            head(B, m + (b - m) * 0.4 + A(0, 0, 0.05), b, 24, 9)
    room((0, 0, 3.4))
    return marks(draw)
