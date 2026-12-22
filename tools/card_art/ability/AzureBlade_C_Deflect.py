# -*- coding: utf-8 -*-
"""흘려 넘기기 — 밀려오는 물살을 받아 그 힘으로 도는 물레방아"""
import numpy as np
from lib import lathe, mat, tube
from props import A, STAND, basis, beam, board, look, marks, pen, red, rot, wood, arcs


def build():
    look(el=9, az=24, side=0.70, fill=0.86)
    oak = wood("Oak", 0.58, axis=(0.2, 1, 0.2), sep=0.92)
    dark = wood("Dark", 0.30, axis=(0.2, 0.4, 1), sep=0.85)
    ir = mat("Iron", 0.28, 0.4, 0.7, axis=(0, 1, 0), sep=0.75)
    C, W = A(0, 0, 1.92), 0.42
    Y = basis(A(0, -1, 0), A(1, 0, 0))
    for s in (-1, 1):                              # 두 바퀴 테
        lathe("Rim%d" % s, [(1.18, s * W - 0.05), (1.46, s * W - 0.05), (1.46, s * W + 0.05), (1.18, s * W + 0.05), (1.18, s * W - 0.05)], oak, n=130, at=C, R=Y)
        for k in range(4):
            a = np.radians(k * 45 + 12)
            d = A(np.cos(a), 0, np.sin(a))
            beam("Sp%d%d" % (s, k), C - d * 1.3 + A(0, s * W, 0), C + d * 1.3 + A(0, s * W, 0), (0.13, 0.08), dark, seed=k)
    for k in range(16):                            # 물받이 널
        a = np.radians(k * 22.5 + 5)
        d, t = A(np.cos(a), 0, np.sin(a)), A(-np.sin(a), 0, np.cos(a))
        x = np.cos(0.35) * d + np.sin(0.35) * t
        board("Pd%d" % k, (0.56, 0.84, 0.055), oak, np.stack([x, A(0, 1, 0), np.cross(x, A(0, 1, 0))], 1), at=C + d * 1.50, seed=k, grain=0.008)
    lathe("Axle", [(0.001, -0.95), (0.17, -0.95), (0.17, 0.95), (0.001, 0.95)], dark, n=40, at=C, R=Y)
    lathe("Cap", [(0.19, 0.80), (0.21, 0.84), (0.21, 0.93), (0.19, 0.97)], red("Hub", hd=True), n=40, at=C, R=Y)
    for s in (-1, 1):                              # 굴대를 받친 삼각 다리
        for k in (-1, 1):
            beam("Leg%d%d" % (s, k), A(k * 1.05, s * 0.74, 0), A(k * 0.06, s * 0.74, C[2] - 0.05), (0.19, 0.15), dark, seed=9)
        beam("Tie%d" % s, A(-0.85, s * 0.74, 0.42), A(0.85, s * 0.74, 0.42), (0.14, 0.12), dark, seed=8)

    def draw(B):
        for i, (x0, x1, y, z) in enumerate(((-2.0, 2.0, -1.15, 0.05), (-1.2, 2.2, -0.9, 0.12))):    # 발치의 물살: 이어진 물결 획
            x = np.linspace(x0, x1, 30)
            pen(B, np.stack([x, 0 * x + y, z + 0.055 * np.sin(x * 5 + i)], -1), (1, 9, 7, 9, 1), 90)
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.98, 118, 165, 9), (1.98, 15, 58, 9)])
    return marks(draw)
