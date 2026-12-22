# -*- coding: utf-8 -*-
"""압축 — 나사 압착기가 내려와 공을 납작하게 누른다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, board, brass, iron, look, marks, pen, red, shaft


def build():
    look(el=10, az=-14, side=0.66, fill=0.95)
    ir = iron("Frame", 0.36, axis=(0.2, 0.3, 1), sep=0.9)
    st = mat("Screw", 0.86, 0.3, 0.6, axis=(0, 0, 1), sep=0.75)
    clay = mat("Ball", 0.86, 0.8, axis=(0, 0, 1), sep=1.0, crease=False)
    board("Base", (3.0, 1.35, 0.32), ir, at=(0, 0, 0.16), grain=0, r=0.05)
    for s in (-1, 1):
        shaft("Post%d" % s, [(0.20, 0.30), (0.22, 0.38), (0.14, 0.50), (0.12, 1.4), (0.14, 2.4), (0.20, 2.52)], ir, at=(s * 1.12, 0, 0), n=40, smooth=0)
        ball("Pk%d" % s, A(s * 1.12, 0, 3.10), 0.17, brass("Kn%d" % s, 0.8), n=20)
    board("Head", (2.85, 0.72, 0.50), ir, at=(0, 0, 2.74), grain=0, r=0.08)
    lathe("Nut", [(0.36, 2.96), (0.36, 3.10), (0.30, 3.16)], ir, n=6, smooth=False)
    z = np.linspace(1.50, 3.72, 700)
    lathe("Screw", np.stack([0.17 + 0.05 * np.abs(((z * 8) % 1) * 2 - 1), z], -1), st, n=60)
    shaft("Plate", [(0.001, 1.18), (0.82, 1.18), (0.86, 1.22), (0.86, 1.34), (0.80, 1.38), (0.36, 1.42), (0.28, 1.56), (0.001, 1.58)], ir, n=100, smooth=0)
    q = np.linspace(0, np.pi, 60)                  # 눌려 옆으로 부푼 공
    lathe("Ball", np.stack([0.86 * np.sin(q) ** 0.62, 0.75 - 0.435 * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.75], -1), clay, n=120)
    hub = 3.74
    shaft("Hub", [(0.24, hub - 0.08), (0.26, hub), (0.24, hub + 0.12), (0.12, hub + 0.2), (0.001, hub + 0.22)], ir, smooth=0)
    d = A(0.96, -0.28, 0)
    tube("Bar", np.linspace(A(0, 0, hub + 0.02) - d * 1.42, A(0, 0, hub + 0.02) + d * 1.42, 20), 0.062, st, n=12)
    for s in (-1, 1):
        ball("End%d" % s, A(0, 0, hub + 0.02) + s * d * 1.45, 0.17, red("Red%d" % s, hd=False, axis=(0, 0, 1)), n=20)

    def over(O):
        for x, w in ((-0.50, 6), (-0.05, 7), (0.42, 6)):                        # 눌린 주름
            pen(O, [(x, -0.72, 1.06), (x * 1.12, -0.88, 0.76), (x, -0.74, 0.46)], (1, w, 1))
    return marks(lambda B: None, over)
