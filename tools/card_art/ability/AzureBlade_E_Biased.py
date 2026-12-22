# -*- coding: utf-8 -*-
"""치우쳐진 검 — 칼걸이 한쪽 갈고리에서 미끄러져 기운 대태도(온 길이, 게임 비율). 자루 끝은 바닥에, 빈 갈고리가 위에 남았다"""
from lib import spline, tube
from props import A, board, look, plate, red, toward, true_odachi, unit, wood, STAND, strip


def build():
    look(el=9, lens=95, side=0.74, fill=0.80)
    oak = wood("Oak", 0.40, axis=(0.2, 0.3, 1), sep=0.9)
    d = unit(A(0.915, 0.03, 0.40))
    at = A(-2.75, 0, 0.75)
    true_odachi(toward(d, A(0, 1, 0)), at)
    zl = lambda x: at[2] + (x - at[0]) * d[2] / d[0]                  # 칼이 지나는 높이
    board("Base", (5.0, 1.0, 0.26), oak, at=(0.1, 0.05, 0.13), seed=2)
    H = zl(1.55) - 0.32
    for x, h in ((-1.35, H), (1.55, H)):
        # 위로 말린 갈고리가 달린 기둥(앞으로 나온다)
        plate("Post%g" % x, [(0, 0.2), (0.04, h * 0.5), (0, h + 0.55)], [0.34, 0.17, 0.15, 0.20, 0.13], 0.10, oak, STAND, at=(x, 0.32, 0), r=0.03)
        for k, z in enumerate((h - 0.05,)):
            tube("Hook%g%d" % (x, k), spline([(x, 0.30, z + 0.02), (x, 0.0, z - 0.02), (x, -0.22, z + 0.02), (x, -0.30, z + 0.24)], 30), [0.10] * 26 + [0.09, 0.08, 0.06, 0.03], oak, n=14)
    strip("Tag", [(-1.35, -0.22, H + 0.02), (-1.42, -0.34, H - 0.35), (-1.28, -0.34, H - 0.72), (-1.40, -0.34, H - 1.1)], (1, 0, 0.1), 0.10, red(), fork=0.10)
