# -*- coding: utf-8 -*-
"""일당백 — 바둑판 한가운데 홀로 버티는 흰 돌 하나와 그것을 에워싼 검은 돌들"""
import numpy as np
from lib import ball, lathe, mat, rot, tube
from props import A, board, look, red, wood


def build():
    look(el=36, az=0, side=0.68, fill=0.90)
    kaya = wood("Kaya", 0.80, axis=(0.1, 1, 0.3), sep=1.1)
    leg = wood("Leg", 0.36, axis=(0, 0, 1))
    ink = mat("Line", 0.05, 1.0, hd=True, line=0.5, crease=False)
    wh = mat("White", 1.0, 0.3, axis=(0, 0, 1), sep=1.1)
    bk = mat("Black", 0.07, 0.35, axis=(0, 0, 1), sep=0.8)
    R = rot((0, 0, 1), 24)
    Z = 1.12
    board("Board", (3.6, 3.4, 0.62), kaya, R, at=(0, 0, Z - 0.31), seed=4, r=0.03, grain=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lathe("Leg%d%d" % (sx, sy), [(0.30, 0.52), (0.36, 0.40), (0.30, 0.26), (0.20, 0.12), (0.16, 0.0), (0.001, 0.0)], leg, n=40, at=R @ A(sx * 1.32, sy * 1.22, 0), smooth_prof=30)
    g = 0.50
    P = lambda i, j, h=0.0: R @ A(i * g, j * g * 0.96, 0) + A(0, 0, Z + h)
    for k in range(-3, 4):
        tube("Lx%d" % k, np.linspace(P(-3, k, 0.004), P(3, k, 0.004), 6), 0.013, ink, n=6)
        tube("Ly%d" % k, np.linspace(P(k, -3, 0.004), P(k, 3, 0.004), 6), 0.013, ink, n=6)
    ball("W", P(0, 0, 0.11), 0.27, wh, n=30, sq=(1, 1, 0.48))
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    tube("Ring", P(0, 0, 0.02) + np.stack([0.33 * np.cos(a), 0.33 * np.sin(a), 0 * a], -1), 0.026, red(), closed=True, n=8)    # 한가운데 자리의 붉은 고리
    for n, (i, j) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1), (-2, 0), (2, 0), (0, 2), (0, -2), (2, 2), (-2, -2), (-2, 2), (3, -1), (-3, 1), (1, 3), (2, -2), (-1, -3))):
        ball("B%d" % n, P(i, j, 0.105), 0.235, bk, n=24, sq=(1, 1, 0.48))
