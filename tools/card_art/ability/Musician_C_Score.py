# -*- coding: utf-8 -*-
"""음계 — 긴 것부터 짧은 것까지 차례로 놓인 실로폰과 채 둘"""
import numpy as np
from lib import ball, mat, tube
from props import red, look, board, beam, A, wood, unit


def build():
    look(el=36, side=0.67, fill=0.90)
    oak = wood("Fr", 0.40, axis=(0.2, 1, 0.3))
    pin = mat("Pin", 0.92, 0.3, 0.6, sep=0.75)
    st = wood("St", 0.74, hd=True)
    rd = red("Hd", hd=False, axis=(0.2, 0.3, 1))
    n = 8
    for i in range(n):
        x = -1.96 + 0.56 * i
        L = 2.55 - 0.20 * i
        m = wood("Bar%d" % i, 0.90 - 0.07 * (i % 2) - 0.03 * i, axis=(0.1, 1, 0.1), sep=1.05)
        board("B%d" % i, (L, 0.47, 0.17), m, R=np.array([(0, -1.0, 0), (1.0, 0, 0), (0, 0, 1.0)]), at=(x, 0, 0.46), seed=i, r=0.04)
        for s in (-1, 1):
            ball("Pn%d%d" % (i, s), (x, s * L * 0.33, 0.56), 0.070, pin, 12)
    for s in (-1, 1):
        beam("R%d" % s, A(-2.35, s * 2.62 * 0.33, 0.25), A(2.35, s * 1.12 * 0.33, 0.25), (0.20, 0.24), oak, face=(0, 0, 1))
    beam("E0", A(-2.32, -1.12, 0.22), A(-2.32, 1.12, 0.22), (0.18, 0.26), oak, face=(0, 0, 1))
    beam("E1", A(2.32, -0.58, 0.22), A(2.32, 0.58, 0.22), (0.18, 0.26), oak, face=(0, 0, 1))
    for i, (tip, d) in enumerate(((A(-0.85, -0.42, 0.74), A(0.30, -1, 0.34)), (A(1.38, -0.12, 1.05), A(0.18, -1, 0.42)))):
        d = unit(d)
        tube("Sk%d" % i, np.linspace(tip, tip + d * 2.1, 20), 0.048, st, n=12)
        ball("Mh%d" % i, tip, 0.185, rd, 26)
