# -*- coding: utf-8 -*-
"""발끝 전환 — 한 끝으로 서서 도는 팽이. 바닥에 닿은 곳은 뾰족한 쇠촉 하나뿐"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, lathe, mat, rot
from props import A, look, wood


def build():
    look(el=16, side=0.62, fill=0.82)
    R = rot((0, 1, 0), 11) @ rot((1, 0, 0), 4)
    ax = R @ A(0, 0, 1)
    oak = wood("Oak", 0.62, axis=ax, sep=0.95)
    dark = wood("Dark", 0.24, axis=ax, sep=0.85)
    red = mat("Red", 0.35, 0.6, axis=ax, red=True, sep=0.8)
    iron = mat("Iron", 0.55, 0.3, 0.8, axis=ax, sep=0.7)
    L = lambda nm, p, m: lathe(nm, p, m, n=140, R=R)
    L("Tip", [(0.004, 0.0), (0.03, 0.05), (0.075, 0.24), (0.10, 0.36), (0.16, 0.40), (0.16, 0.46)], iron)
    L("Low", [(0.15, 0.45), (0.30, 0.56), (0.66, 0.88), (0.98, 1.24), (1.10, 1.44)], oak)
    L("BandA", [(1.10, 1.44), (1.17, 1.50), (1.19, 1.62), (1.17, 1.72), (1.12, 1.76)], red)
    L("Mid", [(1.12, 1.76), (1.14, 1.84), (1.08, 1.94), (0.98, 2.00)], dark)
    L("Up", [(0.98, 2.00), (0.80, 2.07), (0.62, 2.10), (0.56, 2.16), (0.40, 2.22), (0.26, 2.26)], oak)
    L("Stem", [(0.26, 2.26), (0.15, 2.34), (0.105, 2.50), (0.10, 2.80), (0.13, 2.92), (0.17, 2.98), (0.16, 3.06), (0.08, 3.11), (0.001, 3.12)], dark)
    f = shot()
    B = np.zeros((RH, RW))
    # 도는 자취: 몸통 둘레를 감싸 뒤로 사라지는 활 모양 획
    e1, e2 = R @ A(1, 0, 0), R @ A(0, 1, 0)
    for z, r, a0, a1, w in ((1.62, 1.42, -72, 22, 9), (1.62, 1.42, 158, 252, 9), (1.40, 1.56, -58, 2, 7), (1.40, 1.56, 178, 238, 7), (1.86, 1.50, -44, 14, 6), (1.86, 1.50, 166, 224, 6)):
        a = np.radians(np.linspace(a0, a1, 40))
        stroke(B, px(ax * z + r * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)), [1, w, w, 1])
    for r, a0, a1 in ((0.34, 200, 330), (0.52, 215, 300), (0.34, 20, 110)):      # 촉 밑 바닥에 그은 동그라미
        a = np.radians(np.linspace(a0, a1, 30))
        stroke(B, px(np.stack([r * np.cos(a), r * np.sin(a), 0 * a], -1)), [1, 6, 1])
    f["black"] = B * back(f)
    return f
