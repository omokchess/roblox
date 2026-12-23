# -*- coding: utf-8 -*-
"""고정 극 — 나사 죔쇠에 물려 꼼짝 못 하는 막대자석"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, board, iron, look, plate, red


def bar(nm, c, M, L, w, h, dark, light, vi, flip=False):
    """막대자석: 반은 검고 반은 흰 쇠, 가운데 띠"""
    c = np.asarray(c, float)
    for s, m in ((-1, dark), (1, light)):
        s_ = -s if flip else s
        board("%s%d" % (nm, s), (L / 2, w, h), m, M, at=c + M @ A(s_ * L / 4, 0, 0), grain=0, r=0.035)
    board(nm + "b", (0.16, w * 1.05, h * 1.06), vi, M, at=c, grain=0, r=0.02)


def build():
    look(el=10, az=-14, side=0.70, fill=0.95, ground=False, violet=True)
    fe = iron("Clamp", 0.36, axis=(0.2, 1, 0.3), sep=0.85)
    dk = iron("N", 0.10, axis=(1, 0.2, 0.2), sep=0.85)
    lt = mat("S", 0.96, 0.35, 0.4, axis=(1, 0.2, 0.2), sep=1.0)
    st = mat("Screw", 0.86, 0.3, 0.6, axis=(0, 0, 1), sep=0.8)
    # ㄷ자 몸: 위 턱 → 등 → 아래 턱(왼쪽으로 열림)
    plate("Body", [(-0.42, 1.12), (0.30, 1.16), (1.02, 1.08), (1.24, 0.62), (1.26, 0.0), (1.24, -0.62), (1.02, -1.02), (0.30, -1.08), (-0.30, -1.04)], [0.20, 0.20, 0.22, 0.22, 0.22, 0.22, 0.22, 0.20, 0.18], 0.20, fe)
    x = -0.30
    lathe("Nut", [(0.001, 0.86), (0.27, 0.86), (0.27, 1.42), (0.001, 1.42)], fe, n=60, at=(x, 0, 0))
    lathe("An", [(0.001, -0.92), (0.24, -0.92), (0.30, -0.42), (0.30, -0.34), (0.001, -0.34)], fe, n=60, at=(x, 0, 0))
    z = np.linspace(0.45, 2.05, 420)               # 나사산
    lathe("Sc", np.stack([0.135 + 0.028 * np.sin(z * 2 * np.pi / 0.105), z], -1), st, n=60, at=(x, 0, 0))
    lathe("Pad", [(0.001, 0.34), (0.32, 0.34), (0.32, 0.46), (0.16, 0.56), (0.001, 0.56)], fe, n=60, at=(x, 0, 0))
    lathe("Hd", [(0.001, 2.0), (0.19, 2.0), (0.21, 2.10), (0.21, 2.26), (0.16, 2.34), (0.001, 2.36)], fe, n=50, at=(x, 0, 0))
    h = A(0.90, 0, 0.20)
    c = A(x, 0, 2.17)
    tube("Tb", np.array([c - h * 0.8, c, c + h * 0.8]), 0.062, st, n=12)
    for s in (-1, 1):
        ball("Tk%d" % s, c + s * h * 0.8, 0.125, red("Tk%d" % s), n=16)
    bar("Mg", A(-0.62, 0, 0.0), np.eye(3), 2.7, 0.62, 0.64, dk, lt, red("Vi", hd=False, axis=(1, 0.2, 0.2)))
