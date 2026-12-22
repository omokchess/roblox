# -*- coding: utf-8 -*-
"""페인트 — 야바위 컵 셋. 가운데 컵이 들려 밑의 붉은 구슬이 드러났다"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, ball, lathe, mat, rot
from props import A, brass, look

# 엎은 컵: 넓은 입이 아래
CUP = [(0.60, 0.02), (0.66, 0.0), (0.70, 0.05), (0.66, 0.11), (0.62, 0.14), (0.585, 0.42), (0.60, 0.46), (0.60, 0.54), (0.575, 0.58), (0.53, 0.98), (0.545, 1.02), (0.545, 1.09), (0.52, 1.13), (0.49, 1.34), (0.43, 1.42), (0.30, 1.43), (0.27, 1.39), (0.001, 1.38)]


def build():
    look(el=20, side=0.68, fill=0.80)
    tin = brass("Tin", 0.62, sep=0.85)
    tin2 = brass("TinB", 0.44, sep=0.85)
    dark = mat("In", 0.10, 0.9, sep=0.7)
    red = mat("Ball", 0.45, 0.4, red=True, axis=(0.3, 0.2, 1), sep=0.7)

    def cup(nm, at, R, m):
        lathe(nm, CUP, m, n=130, at=at, R=R)
        lathe(nm + "I", [(0.59, 0.03), (0.50, 1.0), (0.42, 1.32), (0.001, 1.33)], dark, n=80, at=at, R=R)
    cup("L", A(-1.55, 0.25, 0), rot((0, 0, 1), 20), tin2)
    cup("R", A(1.55, 0.25, 0), rot((0, 0, 1), 20), tin2)
    cup("M", A(0.22, -0.35, 1.02), rot((0, 1, 0), 24) @ rot((1, 0, 0), -10), tin)
    ball("Ball", (-0.02, -0.55, 0.30), 0.30, red, n=40)
    f = shot()
    B = np.zeros((RH, RW))
    for x, z0, z1, w in ((-0.62, 0.55, 1.35, 7), (-0.80, 0.70, 1.15, 5), (1.12, 0.62, 1.10, 6)):       # 휙 들린 자취
        stroke(B, px(np.array([(x, -0.5, z0), (x - 0.03, -0.5, (z0 + z1) / 2), (x, -0.5, z1)])), [1, w, 1])
    f["black"] = B * back(f)
    return f
