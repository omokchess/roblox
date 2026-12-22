# -*- coding: utf-8 -*-
"""검집 막기 — 손을 지키는 쇠 코등이(츠바) 한 닢. 국화 잎처럼 둥글게 뚫어 새겼고 붉은 끈이 꿰여 있다"""
import numpy as np
from lib import ball, lathe, rot, spline, tube
from props import A, STAND, brass, cutout, hoop, iron, look, poly2, red


def build():
    look(el=10, side=0.66, fill=0.92, ground=False)
    ir = iron("Iron", 0.40, axis=(0.5, 0.3, 0.8), sep=0.95)
    gd = brass("Gold", 0.85, sep=0.75)
    R = rot((0, 0, 1), 20) @ rot((1, 0, 0), 8) @ STAND
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    k = 1.76 * (1 - 0.075 * np.abs(np.cos(2 * a)) ** 6)                      # 네 귀가 살짝 들어간 모과꼴
    out = np.stack([k * np.cos(a), k * np.sin(a)], -1)
    hole = [(-0.13, -0.42), (0, -0.52), (0.13, -0.42), (0.18, 0.40), (0.0, 0.50), (-0.18, 0.40)]              # 칼이 지나는 구멍
    pet = []
    for i in range(12):                            # 둥글게 뚫은 꽃잎 열둘
        g = 2 * np.pi * (i + 0.5) / 12
        u, v = A(np.cos(g), np.sin(g)), A(-np.sin(g), np.cos(g))
        pet.append([u * r + v * w for r, w in ((0.80, -0.055), (1.18, -0.17), (1.32, -0.13), (1.38, 0), (1.32, 0.13), (1.18, 0.17), (0.80, 0.055))])
    def rim(P, d):
        k = np.hypot(P[:, 0], P[:, 1]) / 1.70
        d = np.where(k < 0.88, np.maximum(d, np.abs(P[:, 2]) - 0.085), d)      # 가장자리만 도톰한 테
        return np.minimum(d, np.maximum(np.maximum(np.hypot(P[:, 0], P[:, 1]) - 0.64, np.abs(P[:, 2]) - 0.125), -poly2(P[:, :2], hole)))
    cutout("Tsuba", out, 0.14, ir, R, r=0.05, vox=0.016, holes=[hole] + pet, extra=rim)
    hoop("Inlay", R @ A(0, 0, 0.125), R, 0.58, 0.030, gd)
    m = R @ A(1.15, -0.31, 0)
    f = R @ A(0, 0, 1)
    rd = red()
    K = m + f * 0.30 + A(0.10, 0, -0.78)
    for i, w in enumerate((-0.11, 0.11)):          # 고리로 꿰어 매듭 하나로 묶고 술을 늘어뜨린다
        tube("Cord%d" % i, spline([m + f * -0.2 + A(0.05, 0, 0.1), m + f * 0.22 + A(w * 0.4, 0, -0.10), (m + K) / 2 + f * 0.16 + A(w, 0, -0.05), K], 60), 0.058, rd, n=10)
    ball("Knot", K, 0.125, rd, n=20)
    lathe("Tassel", [(0.05, 0), (0.12, -0.06), (0.13, -0.16), (0.10, -0.20), (0.15, -0.36), (0.20, -0.70), (0.001, -0.72)], red("RedT", hd=True), n=48, at=K + A(0, 0, -0.08))
