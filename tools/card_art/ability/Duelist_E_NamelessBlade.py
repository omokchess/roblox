# -*- coding: utf-8 -*-
"""무명검 — 이름판이 빈 나무 걸개에 비스듬히 걸린 레이피어(온 길이, 게임 비율)"""
import numpy as np
from carve import ink_mat
from lib import ball, lathe, mat, noise3
from props import A, STAND, brass, cutout, look, oval, toward, true_rapier, tube_pegs, unit, wood


def build():
    look(el=4, lens=100, ground=False, side=0.74)
    oak = wood("Oak", 0.50, axis=(0.05, 0.3, 1), sep=1.0)
    rim = wood("Rim", 0.30, axis=(1, 0.2, 0.1), sep=0.9)
    plate = brass("Plate", 0.80, axis=(0.1, 0, 1), crease=False)
    ink = ink_mat()
    # 걸개: 위가 둥근 방패꼴 널 + 도드라진 테
    sh = np.array([(-1.45, 1.30), (-0.75, 1.42), (0, 1.62), (0.75, 1.42), (1.45, 1.30), (1.52, 0.2), (1.35, -0.75), (0.80, -1.45), (0, -1.85), (-0.80, -1.45), (-1.35, -0.75), (-1.52, 0.2)])
    grain = lambda V: 0.014 * (0.5 + 0.5 * np.sin(17 * V[:, 0] + 3 * noise3(V * A(1.5, 0.5, 1), 1, 3))) ** 5
    cutout("Back", sh * 1.09, 0.08, rim, STAND, r=0.05)
    cutout("Board", sh * 0.97, 0.06, oak, STAND, at=(0, -0.09, 0), r=0.03, disp=grain)
    # 이름판: 네 귀에 못, 글자 없이 비었다
    pl = np.array([(-0.66, -0.17), (-0.60, -0.24), (0.60, -0.24), (0.66, -0.17), (0.66, 0.17), (0.60, 0.24), (-0.60, 0.24), (-0.66, 0.17)])
    cutout("Plate", pl, 0.03, plate, STAND, at=(0, -0.20, -0.98), r=0.012)
    for x in (-0.56, 0.56):
        ball("N%g" % x, (x, -0.24, -0.98), 0.036, ink, n=12)
    # 칼: 걸개 앞 대각선, 갈고리 둘이 날과 날밑을 받친다
    g = np.radians(33)
    d = unit(A(np.cos(g), 0, np.sin(g)))
    n = A(-d[2], 0, d[0])
    c = A(0, -0.42, 0.28)
    true_rapier(toward(d, n - A(0, 0.35, 0)), c - d * 1.96)
    for z in (1.02, 3.0):
        tube_pegs("Peg%g" % z, c + d * (z - 1.96) - n * 0.07, n, brass("Peg%g" % z, 0.55))
