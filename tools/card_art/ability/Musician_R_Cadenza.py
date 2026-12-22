# -*- coding: utf-8 -*-
"""울림 — 붉은 끈에 매단 트라이앵글. 채는 떠났고 소리는 남았다"""
import numpy as np
from lib import mat, spline, tube
from props import marks, arcs, red, rope, look, A, wood, rot


def build():
    look(el=4, side=0.62, fill=0.94, ground=False)
    st = mat("Tri", 0.78, 0.25, 0.85, hd=True, sep=0.85)
    P = [(0.62, -1.12), (1.34, -1.12), (1.42, -0.98), (0.10, 1.22), (0.0, 1.29), (-0.10, 1.22), (-1.42, -0.98), (-1.34, -1.12), (0.36, -1.12)]
    q = []
    for a, b in zip(P[:-1], P[1:]):
        q += [a + (b - a) * t for a, b in [(np.array(a), np.array(b))] for t in np.linspace(0, 1, 14, endpoint=False)]
    q = np.array(q + [P[-1]])
    k = np.ones(7) / 7                             # 모서리를 둥글린다
    m = np.stack([np.convolve(np.pad(q[:, j], 3, mode="edge"), k, mode="valid") for j in (0, 1)], -1)
    R = rot((0, 0, 1), -16) @ rot((0, 1, 0), 7)
    tube("Tri", np.stack([m[:, 0], 0 * m[:, 0], m[:, 1]], -1) @ R.T, 0.115, st, n=20)
    T = R @ A(0, 0, 1.20)
    rd = red()
    H = A(0.02, 0, 2.55)
    rope("Cd", spline([T + A(0.10, -0.16, -0.12), T + A(0.02, 0.0, -0.20), T + A(-0.10, 0.16, -0.10), T + A(-0.08, 0.14, 0.40), H + A(-0.12, 0, 0), H + A(0, 0, 0.16), H + A(0.12, 0, 0), T + A(0.10, -0.12, 0.40), T + A(0.10, -0.16, -0.12)], 160), 0.050, rd)
    a, b = A(1.95, -0.5, 1.75), A(1.02, -0.5, 0.05)           # 채
    tube("Bt", np.linspace(a, b, 16), 0.060, st, n=12)
    tube("Bh", np.linspace(a, a + (b - a) * 0.34, 12), [0.09] + [0.115] * 10 + [0.09], wood("Hd", 0.36, hd=True), n=16)

    def draw(B):
        arcs(B, A(0, 0, -0.30), A(1, 0, 0), A(0, 0, 1), [(1.70, 150, 200, 9), (1.92, 156, 194, 7), (1.70, -28, 14, 9), (1.92, -24, 8, 7)])
        arcs(B, A(0, 0, -0.30), A(1, 0, 0), A(0, 0, 1), [(0.34, 20, 340, 6), (0.58, 200, 330, 6), (0.58, 30, 160, 6)])
    return marks(draw)
