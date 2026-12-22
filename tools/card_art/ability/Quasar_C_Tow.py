# -*- coding: utf-8 -*-
"""견인 — 갈고리 밧줄을 감아들이는 손잡이 달린 권양기"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, arcs, basis, beam, brass, iron, look, marks, red, rope, wood, coil


def build():
    look(el=15, az=-24, side=0.69, fill=0.82)
    oak = wood("Frame", 0.44, axis=(0.3, 0.3, 1))
    drum = wood("Drum", 0.60, axis=(0, 1, 0))
    ir = iron("Iron", 0.32)
    st = mat("Hook", 0.36, 0.35, 0.7, hd=True, sep=0.8)
    hemp = mat("Rope", 0.90, 0.8, hd=True, sep=0.8)
    Y = basis(A(0, -1, 0), A(0, 0, 1))
    C = A(-0.55, 0, 1.42)
    for s in (-1, 1):                              # 삼각 옆틀
        y = s * 0.92
        beam("A%d" % s, A(-1.45, y, 0.1), C + A(0.0, s * 0.92, 0.18), (0.20, 0.17), oak)
        beam("B%d" % s, A(0.35, y, 0.1), C + A(0.0, s * 0.92, 0.18), (0.20, 0.17), oak)
        beam("F%d" % s, A(-1.75, y, 0.10), A(0.65, y, 0.10), (0.20, 0.20), oak)
    for x in (-1.45, 0.35):
        beam("C%g" % x, A(x, -0.92, 0.12), A(x, 0.92, 0.12), (0.18, 0.16), oak, face=(0, 0, 1))
    lathe("Drum", [(0.001, -0.74), (0.62, -0.74), (0.62, -0.66), (0.36, -0.64), (0.36, 0.64), (0.62, 0.66), (0.62, 0.74), (0.001, 0.74)], drum, n=100, at=C, R=Y)
    lathe("Axle", [(0.001, -1.15), (0.10, -1.15), (0.10, 1.30), (0.001, 1.30)], ir, n=30, at=C, R=Y)
    rope("Wound", coil(Y, C, 0.45, -0.56, 0.50, 6, 500), 0.085, hemp)
    c0 = C + Y @ A(0.0, 0.0, 0.50)
    s0 = C + A(0.0, -0.50, 0.45)
    line = spline([s0, s0 + A(0.70, -0.02, -0.05), s0 + A(1.55, -0.04, -0.28), s0 + A(2.25, -0.05, -0.72)], 80)
    rope("Line", line, 0.075, hemp)
    e = line[-1]
    tube("Tie", spline([e + A(-0.16, 0, 0.12), e, e + A(0.05, 0, -0.06)], 10), 0.13, red(), n=12)
    tube("Hook", spline([e + A(0.03, 0, -0.04), e + A(0.10, 0, -0.30), e + A(0.30, -0.02, -0.52), e + A(0.26, -0.02, -0.82), e + A(-0.04, -0.02, -0.90), e + A(-0.22, -0.02, -0.68)], 60), np.interp(np.linspace(0, 1, 60), [0, 0.5, 0.85, 1], [0.075, 0.10, 0.075, 0.01]), st, n=14)
    # 손잡이
    h = C + A(0, -1.26, 0)
    u = A(-0.55, 0, 0.83)
    tube("Crank", np.array([h, h + u * 0.4, h + u * 0.80]), 0.070, ir, n=12)
    tube("Grip", np.linspace(h + u * 0.80 + A(0, 0.05, 0), h + u * 0.80 + A(0, -0.48, 0), 10), 0.10, red("Grip"), n=14)
    return marks(lambda B: arcs(B, h, A(1, 0, 0), A(0, 0, 1), [(1.12, 60, 108, 9), (1.12, 142, 185, 9)]), lambda O: None)
