# -*- coding: utf-8 -*-
"""끝없는 전쟁 — 쳇바퀴를 밟아 돌을 들어 올리는 공성 기중기. 돌고 또 돈다"""
import numpy as np
from carve import brick
from lib import ball, lathe, mat, tube
from props import marks, arcs, red, iron, rope, look, board, beam, basis, A, wood, rot


def build():
    look(el=9, az=-20, side=0.68, fill=0.93)
    oak = wood("Oak", 0.50, axis=(0.3, 0.3, 1))
    dk = wood("Dark", 0.30, axis=(0.3, 0.3, 1))
    st = mat("Stone", 0.88, 0.9, axis=(0.2, 0.3, 1), sep=1.0)
    hemp = mat("Rope", 0.80, 0.8, hd=True, sep=0.75, line=0.8)
    ir = iron()
    C, r = A(-0.95, 0, 1.68), 1.42
    Y = basis(A(0, -1, 0), A(1, 0, 0))
    for s in (-1, 1):                              # 두 테와 살
        o = C + A(0, s * 0.42, 0)
        lathe("Rim%d" % s, [(r - 0.17, -0.06), (r - 0.17, 0.06), (r, 0.06), (r, -0.06), (r - 0.17, -0.06)], oak, n=130, at=o, R=Y, smooth=False)
        for i in range(4):
            a = np.radians(45 * i + 12)
            d = A(np.cos(a), 0, np.sin(a)) * (r - 0.10)
            beam("Sp%d%d" % (s, i), o - d, o + d, (0.13, 0.08), oak)
    for i in range(22):                            # 밟는 널
        a = 2 * np.pi * i / 22
        p = C + (r - 0.05) * A(np.cos(a), 0, np.sin(a))
        board("Tr%d" % i, (0.80, 0.24, 0.05), dk, R=np.stack([A(0, 1, 0), A(-np.sin(a), 0, np.cos(a)), A(np.cos(a), 0, np.sin(a))], 1), at=p, seed=i, vox=None) if False else tube("Tr%d" % i, np.linspace(p - A(0, 0.40, 0), p + A(0, 0.40, 0), 6), 0.055, dk, n=8)
    lathe("Axle", [(0.001, -0.80), (0.13, -0.80), (0.13, 0.80), (0.001, 0.80)], ir, n=30, at=C, R=Y)
    for s in (-1, 1):                              # 굴대를 받는 틀
        y = s * 0.68
        beam("Fa%d" % s, A(-1.75, y, 0.08), C + A(0.05, s * 0.68, 0.10), (0.17, 0.15), oak)
        beam("Fb%d" % s, A(-0.12, y, 0.08), C + A(-0.05, s * 0.68, 0.10), (0.17, 0.15), oak)
        beam("Fl%d" % s, A(-2.2, y, 0.09), A(1.55, y, 0.09), (0.18, 0.18), dk)
    beam("Cr", A(1.40, -0.75, 0.10), A(1.40, 0.75, 0.10), (0.18, 0.18), dk, face=(0, 0, 1))
    T = A(2.05, 0, 3.85)                           # 팔
    beam("Boom", A(0.75, 0, 0.18), T, (0.20, 0.20), oak)
    beam("Stay", A(1.45, 0, 0.18), A(1.42, 0, 2.05), (0.15, 0.15), oak)
    lathe("Pul", [(0.001, -0.10), (0.26, -0.10), (0.20, 0), (0.26, 0.10), (0.001, 0.10)], ir, n=50, at=T, R=Y)
    rope("Ro", np.array([C + A(0.10, -0.1, 0.12), T + A(-0.12, -0.1, 0.24)]), 0.045, hemp)
    e = T + A(0.24, 0, -1.62)
    rope("Rd", np.array([T + A(0.24, 0, 0.0), e]), 0.045, hemp)
    brick("Block", e + A(0, 0, -0.62), (0.98, 0.72, 0.62), st, 4, R=rot((0, 0, 1), 12))
    rd = red()
    for s in (-1, 1):
        tube("Sl%d" % s, np.array([e, e + A(s * 0.40, -0.40, -0.31), e + A(s * 0.40, -0.41, -0.94)]), 0.042, rd, n=8)
    ball("Kn", e, 0.09, rd, 12)
    return marks(lambda B: arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.66, 112, 158, 9), (1.66, 168, 205, 8)]))
