# -*- coding: utf-8 -*-
"""안정 — 삼각대에 매달려 멈춘 다림추. 추 끝이 표시돌의 한가운데를 가리킨다"""
import numpy as np
from gear import black
from lib import lathe, mat, noise3, spline, tube, unit
from props import A, brass, look, shaft, wood


def build():
    look(el=14, side=0.70, fill=0.94)
    oak = wood("Pole", 0.58, axis=(0.1, 0.3, 1), hd=True, sep=0.9)
    br = brass("Bob", 0.70, sep=0.85)
    iron = mat("Point", 0.36, 0.3, 0.8, axis=(0, 0, 1), sep=0.75)
    stone = mat("Stone", 0.70, 0.95, axis=(0.2, 0.3, 1))
    hemp = mat("Hemp", 0.90, 0.8, hd=True, sep=0.75, line=0.8)
    red = mat("Line", 0.36, 0.7, hd=True, red=True, sep=0.8, line=0.8)
    T = A(0, 0, 3.55)
    for i, (x, y) in enumerate(((-1.55, -0.55), (1.50, -0.65), (0.25, 1.65))):
        foot = A(x, y, 0.0)
        d = unit(T - foot)
        tip = T + d * (0.42 + 0.06 * i) + A(0.09 * np.sign(x), 0, 0)
        s = np.linspace(0, 1, 60)[:, None]
        p = foot + (tip - foot) * s
        p = p + 0.03 * np.stack([noise3(np.column_stack([s[:, 0] * 5, 0 * s[:, 0], 0 * s[:, 0] + i * 3 + k]), 1, 5) for k in range(3)], -1)
        tube("Pole%d" % i, p, np.linspace(0.105, 0.080, 60), oak, n=16)
    # 꼭대기 묶음
    t = np.linspace(0, 1, 300)
    a = 2 * np.pi * 6 * t
    tube("Lash", np.stack([0.24 * np.cos(a), 0.22 * np.sin(a), T[2] - 0.20 + 0.40 * t], -1), 0.048, hemp, n=8)
    # 붉은 줄과 추
    Z = 1.42
    tube("Line", np.array([(0, -0.05, T[2] - 0.18), (0, 0, 2.6), (0, 0, Z + 0.62)]), 0.030, red, n=8)
    shaft("Bob", [(0.001, Z + 0.66), (0.07, Z + 0.62), (0.10, Z + 0.54), (0.08, Z + 0.46), (0.22, Z + 0.40), (0.28, Z + 0.33), (0.28, Z + 0.26), (0.40, Z + 0.20), (0.44, Z + 0.08), (0.42, Z - 0.08), (0.30, Z - 0.34), (0.20, Z - 0.46)], br, n=90, smooth=0)
    shaft("Point", [(0.20, Z - 0.46), (0.17, Z - 0.52), (0.10, Z - 0.70), (0.001, Z - 0.94)], iron, n=50, smooth=0)
    # 표시돌: 낮은 네모 돌, 윗면에 십자
    from carve import brick, stone_mats
    brick("Stone", (0, 0, 0.16), (1.15, 0.95, 0.32), stone, 5, chip=0.08)
    ink = black("Mark")
    for q in ([(-0.40, 0, 0.335), (0, 0, 0.335), (0.40, 0, 0.335)], [(0, -0.34, 0.335), (0, 0, 0.335), (0, 0.34, 0.335)]):
        tube("M%g" % q[0][0], np.array(q), 0.022, ink, n=6)
