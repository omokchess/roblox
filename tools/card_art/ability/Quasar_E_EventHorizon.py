# -*- coding: utf-8 -*-
"""사건의 지평선 — 안을 비워 맞물린 쇠 반구 둘(마그데부르크의 반구). 양쪽에서 밧줄이 당겨도 벌어지지 않는다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, basis, hoop, iron, look, marks, pen, red, rope, brass, arcs


def build():
    look(el=12, az=16, side=0.74, fill=0.80)
    ir = iron("Iron", 0.46, axis=(1, 0, 0), sep=0.92)
    fl = iron("Flange", 0.30, axis=(1, 0, 0))
    br = brass("Valve", 0.78)
    hemp = mat("Rope", 0.86, 0.8, hd=True, sep=0.75)
    C = A(0, 0, 1.32)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    t = np.linspace(0.03, np.pi / 2, 50)
    for s in (-1, 1):
        lathe("Half%d" % s, np.stack([1.18 * np.sin(t), s * (0.05 + 1.14 * np.cos(t))], -1), ir, n=150, at=C, R=X)
        lathe("Fl%d" % s, [(1.10, s * 0.02), (1.34, s * 0.02), (1.36, s * 0.07), (1.34, s * 0.13), (1.16, s * 0.16)], fl, n=150, at=C, R=X)
        for k in range(12):
            a = 2 * np.pi * (k + 0.5) / 12
            ball("Bt%d%d" % (s, k), C + A(s * 0.14, 1.25 * np.cos(a), 1.25 * np.sin(a)), 0.055, br, n=10)
        lathe("Boss%d" % s, [(0.30, s * 1.10), (0.28, s * 1.22), (0.14, s * 1.28), (0.12, s * 1.40)], fl, n=50, at=C, R=X)
        e = C + A(s * 1.60, 0, 0)
        hoop("Ring%d" % s, e, basis(A(0, 1, 0), A(0, 0, 1)), 0.24, 0.062, fl)
        q = [e + A(s * 0.22, -0.02, 0), e + A(s * 0.62, -0.03, 0.03), e + A(s * 1.15, -0.05, 0.10)]
        rope("Rp%d" % s, spline(q, 60), 0.085, hemp)
        a = np.linspace(0, 2 * np.pi * 3, 100)
        tube("Tie%d" % s, np.stack([e[0] + s * (0.36 + 0.14 * a / a[-1]), 0.13 * np.cos(a) - 0.02, C[2] + 0.02 + 0.13 * np.sin(a)], -1), 0.040, red("Red%d" % s), n=8)
    # 공기 꼭지
    lathe("Cock", [(0.10, 1.14), (0.09, 1.34), (0.14, 1.36), (0.14, 1.44), (0.06, 1.46), (0.001, 1.47)], br, n=30, at=C + A(0.42, -0.1, -0.08))
    tube("Key", np.linspace(C + A(0.22, -0.1, 1.40), C + A(0.62, -0.1, 1.40), 6), 0.045, br, n=10)
    lathe("Cradle", [(0.62, 0.0), (0.66, 0.05), (0.52, 0.16), (0.60, 0.30)], fl, n=80)
    return marks(lambda B: [pen(B, [C + A(s * x, 0, z), C + A(s * (x + 0.32), 0, z * 1.02), C + A(s * (x + 0.66), 0, z * 1.05)], (8, 7, 1)) for s in (-1, 1) for x, z in ((1.75, 0.55), (1.92, 0.36), (1.75, -0.50), (1.92, -0.32))])
