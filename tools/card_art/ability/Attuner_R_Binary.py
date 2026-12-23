# -*- coding: utf-8 -*-
"""쌍성 — 여덟팔자 홈을 따라 서로를 도는 두 구슬. 하나는 희고 하나는 붉다"""
import numpy as np
from lib import ball, mat, tube
from props import A, cutout, look, marks, pen, red, wood


def build():
    look(el=38, side=0.68, fill=0.90)
    oak = wood("Plate", 0.44, axis=(0.1, 1, 0.3))
    ink = mat("Groove", 0.02, 1.0, axis=(0, 0, 1), crease=False)
    wh = mat("White", 0.95, 0.3, axis=(0.3, 0.2, 1), sep=0.95)
    f = lambda t, k=1.0: np.stack([k * 1.95 * np.cos(t), k * 1.75 * np.sin(t) * np.cos(t)], -1)
    a = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    # 판: 두 원이 이어진 땅콩꼴
    r = 1.02 + 1.25 * np.abs(np.cos(a)) ** 1.6
    cutout("Plate", np.stack([r * 1.05 * np.cos(a), 1.28 * r * np.sin(a) ** 1 * (0.62 + 0.55 * np.abs(np.cos(a)))], -1), 0.16, oak, at=(0, 0, 0.42), r=0.07, vox=0.018)
    t = np.linspace(0, 2 * np.pi, 260, endpoint=False)
    p = f(t)
    tube("Groove", np.column_stack([p, 0 * t + 0.565]), 0.115, ink, closed=True, n=8, flat=1.0)
    for x, y in ((-1.7, -0.7), (1.7, -0.7), (-1.7, 0.7), (1.7, 0.7)):
        ball("Ft%g%g" % (x, y), A(x, y, 0.14), 0.20, wood("Ft%g%g" % (x, y), 0.3), n=16)
    for nm, u, k, m in (("W", 3.55, 0.46, wh), ("R", 0.42, 0.36, red("Red", hd=False, axis=(0.3, 0.2, 1)))):
        ball(nm, A(*f(np.array([u]))[0], 0.58 + k * 0.9), k, m, n=40)

    def over(O):
        for u, w in ((3.05, 9), (6.18, 9)):
            for z, k in ((0.75, 1.0), (1.08, 0.94)):
                q = np.linspace(u - 0.42, u - 0.02, 12)
                pen(O, np.column_stack([f(q, 1.0), 0 * q + z]), (1, w * k, 2))
    return marks(over)
