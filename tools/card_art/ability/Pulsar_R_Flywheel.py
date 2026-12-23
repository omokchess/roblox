# -*- coding: utf-8 -*-
"""플라이휠 — 한 번 돌리면 쉬이 멎지 않는 무거운 바퀴"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, STAND, arcs, basis, beam, board, iron, look, marks, red, wood, room


def build():
    look(el=9, az=-26, side=0.70, fill=0.95, violet=True)
    ir = iron("Rim", 0.36, axis=(0, 1, 0.1), sep=0.9)
    sp = iron("Spoke", 0.30, hd=True)
    oak = wood("Oak", 0.48, axis=(0.3, 0.3, 1))
    st = mat("Ax", 0.80, 0.3, 0.6, axis=(0, 1, 0), sep=0.85)
    C = A(0, 0, 1.92)
    R = 1.55
    lathe("Rim", [(R - 0.36, -0.20), (R - 0.36, 0.20), (R - 0.05, 0.24), (R, 0.20), (R, -0.20), (R - 0.05, -0.24), (R - 0.36, -0.20)], ir, n=170, at=C, R=STAND, smooth=False)
    lathe("Bd", [(R - 0.14, 0.225), (R - 0.14, 0.255), (R - 0.23, 0.250), (R - 0.23, 0.215)], red(), n=150, at=C, R=STAND)
    lathe("Hub", [(0.001, 0.34), (0.20, 0.34), (0.32, 0.24), (0.32, -0.24), (0.20, -0.34), (0.001, -0.34)], ir, n=60, at=C, R=STAND)
    for k in range(6):                             # 휘어진 살
        a = np.radians(60 * k + 12)
        f = lambda r, t: C + A(r * np.cos(a + t), 0, r * np.sin(a + t))
        tube("Sp%d" % k, spline([f(0.25, 0), f(0.62, 0.22), f(0.98, 0.22), f(1.24, 0.02)], 24), np.linspace(0.13, 0.095, 24), sp, n=14)
    tube("Ax", np.array([C + A(0, -0.95, 0), C, C + A(0, 0.95, 0)]), 0.11, st, n=18)
    for s in (-1, 1):                              # 앞뒤 받침틀
        y = s * 0.62
        for e in (-1, 1):
            beam("Lg%d%d" % (s, e), A(e * 0.10, y, 1.95), A(e * 0.92, y, 0.18), (0.19, 0.17), oak, seed=s + e)
        beam("Sl%d" % s, A(-1.35, y, 0.12), A(1.35, y, 0.12), (0.24, 0.24), oak)
        board("Br%d" % s, (0.44, 0.24, 0.40), ir, at=(0, y, 1.96), grain=0, r=0.06)
    for x in (-1.15, 1.15):
        beam("Tx%g" % x, A(x, -0.75, 0.10), A(x, 0.75, 0.10), (0.20, 0.18), oak, face=(0, 0, 1))
    k0 = C + A(0, -0.95, 0)
    tube("Ck", spline([k0, k0 + A(0.05, -0.04, 0.02), k0 + A(0.30, -0.05, -0.14), k0 + A(0.62, -0.05, -0.36)], 24), 0.075, ir, n=12)
    lathe("Kn", [(0.001, 0.42), (0.10, 0.40), (0.13, 0.22), (0.09, 0.02), (0.001, 0.0)], red("Kn", hd=False, axis=(0, 1, 0)), n=30, at=k0 + A(0.62, -0.05, -0.36), R=STAND)

    room(C + A(0, 0, 2.05))

    def draw(B):
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.82, 28, 72, 11), (2.04, 36, 62, 8), (1.82, 118, 162, 11), (2.04, 126, 152, 8)])
    return marks(draw)
