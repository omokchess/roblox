# -*- coding: utf-8 -*-
"""메트로놈 — 추가 한쪽으로 기운 순간의 메트로놈"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, tube
from props import marks, arcs, red, look, cutout, board, basis, A, wood, unit, rot


def build():
    look(el=8, side=0.58, fill=0.95)
    oak = wood("Oak", 0.42, axis=(0.1, 0.2, 1), sep=0.95)
    face = mat("Face", 0.96, 0.8, axis=(0.3, 1, 0.3), sep=1.3)
    ink = black("In", 0.4)
    st = mat("Rod", 0.72, 0.3, 0.8, hd=True, sep=0.8)
    s2 = 2 ** 0.5
    R = rot((0, 0, 1), 45)
    four = lambda nm, p, m, **k: lathe(nm, [(r * s2, z) for r, z in p], m, n=4, R=R, smooth=False, **k)
    H = 3.3
    w = lambda z: np.interp(z, [0.32, H], [1.12, 0.44])
    four("Ft", [(0.001, 0), (1.30, 0), (1.32, 0.06), (1.32, 0.20), (1.20, 0.30), (0.001, 0.32)], oak)
    four("Bd", [(1.12, 0.32), (0.44, H), (0.001, H)], oak)
    four("Cp", [(0.50, H), (0.54, H + 0.05), (0.54, H + 0.14), (0.14, H + 0.42), (0.001, H + 0.44)], oak)
    n = unit(A(0, -(H - 0.32), -(1.12 - 0.44)) * A(1, 1, -1))
    up = unit(A(0, 1.12 - 0.44, H - 0.32))
    F = np.stack([A(1, 0, 0), up, n], 1)           # 앞면
    o = A(0, -w(0.95), 0.95)
    cutout("Face", [(-0.70, 0), (0.70, 0), (0.26, 2.18), (-0.26, 2.18)], 0.02, face, F, at=o + n * 0.03, r=0.01)
    for i in range(10):                            # 눈금(숫자 없음)
        h = 0.34 + 0.18 * i
        q = np.interp(h, [0, 2.18], [0.58, 0.18])
        for s in (-1, 1):
            tube("Tk%d%d" % (i, s), np.array([o + F @ A(s * q, h, 0.06), o + F @ A(s * (q - (0.24 if i % 3 == 0 else 0.14)), h, 0.06)]), 0.016, ink, n=6)
    board("Sill", (1.62, 0.16, 0.16), oak, R=F, at=o + F @ A(0, -0.06, 0.06), grain=0.0)
    a = np.radians(25)
    d = A(-np.sin(a), np.cos(a), 0)
    p0 = o + F @ (A(0, 0.02, 0.20))
    q = lambda k: o + F @ (A(0, 0.02, 0.20) + d * k)
    tube("Rod", np.array([q(0), q(1.4), q(2.75)]), 0.034, st, n=10)
    ball("Pv", p0, 0.11, st, 18)
    cutout("Wt", [(-0.20, -0.17), (0.20, -0.17), (0.29, 0.17), (-0.29, 0.17)], 0.08, red("Wt", hd=False, axis=(1, 0, 0)), F @ rot((0, 0, 1), np.degrees(a)), at=q(1.78), r=0.025)
    K = A(w(1.2) + 0.02, 0, 1.2)                   # 태엽 손잡이
    tube("Ky", np.array([K, K + A(0.28, 0, 0.0)]), 0.05, st, n=12)
    cutout("KyW", [(-0.09, -0.05), (-0.26, -0.20), (-0.36, 0.0), (-0.26, 0.20), (-0.09, 0.05), (0.09, 0.05), (0.26, 0.20), (0.36, 0), (0.26, -0.20), (0.09, -0.05)], 0.035, st, basis(A(0.35, -1, 0), A(0, 0, 1)), at=K + A(0.36, 0, 0), r=0.02)

    def draw(B):
        pass

    def over(O):
        arcs(O, p0, F[:, 0], F[:, 1], [(2.60, 73, 106, 7), (2.32, 78, 98, 5)])
    return marks(draw, over)
