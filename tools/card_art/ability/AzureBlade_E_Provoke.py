# -*- coding: utf-8 -*-
"""도발 — 나무 받침에 올린 도장의 큰북. 막 울려 가죽 둘레로 소리가 퍼진다. 몸통을 두른 붉은 밧줄, 앞에 놓인 북채 둘"""
import numpy as np
from lib import ball, lathe, mat, tube, unit
from props import A, arcs, basis, beam, look, marks, red, rope, wood


def build():
    look(el=12, side=0.70, fill=0.92)
    oak = wood("Barrel", 0.42, hd=True, axis=(0, 0, 1))
    skin = mat("Skin", 0.98, 0.8, axis=(0.3, 0.2, 1), sep=1.1, crease=False)
    dark = wood("Dark", 0.26, axis=(0.2, 1, 0.3), sep=0.85)
    nail = mat("Nail", 0.22, 0.3, 0.8, axis=(0, 0, 1), sep=0.7)
    pale = wood("Stick", 0.82, hd=True)
    d = unit(A(0.42, -0.90, 0.10))
    R, C = basis(d, A(0, 0, 1)), A(0, 0, 1.95)
    P = lambda *q: C + R @ A(*q)
    lathe("Body", [(1.12, -1.0), (1.30, -0.6), (1.40, 0.0), (1.30, 0.62), (1.14, 1.0)], oak, n=130, at=C, R=R, smooth_prof=60)
    lathe("Lap", [(1.19, 0.80), (1.165, 0.98), (1.13, 1.05), (1.08, 1.06), (0.001, 1.06)], skin, n=130, at=C, R=R)
    for i in range(30):
        a = 2 * np.pi * i / 30
        ball("N%d" % i, P(1.21 * np.cos(a), 1.21 * np.sin(a), 0.86), 0.055, nail, n=10)
    a = np.linspace(0, 2 * np.pi, 160)
    rope("Rope", np.stack([1.44 * np.cos(a), 1.44 * np.sin(a), 0 * a + 0.05], -1) @ R.T + C, 0.085, red("Rope"))
    # 받침: 앞뒤 두 틀이 북통을 품는다(가운데가 파인 가로대)
    s = basis(A(0, 0, 1), d)                      # 받침의 앞 = 북 앞
    Q = lambda x, y, z: s @ A(x, y, 0) + A(0, 0, z)
    for x in (-0.55, 0.62):
        for y in (-1, 1):
            beam("Leg%g%d" % (x, y), Q(x, y * 1.32, 0), Q(x, y * 1.02, 1.15), (0.24, 0.20), dark, face=d)
        beam("Bar%g" % x, Q(x, -1.32, 0.52), Q(x, 1.32, 0.52), (0.24, 0.20), dark, face=d)
    for y in (-1, 1):
        beam("Side%d" % y, Q(-0.75, y * 1.24, 0.22), Q(0.85, y * 1.24, 0.22), (0.2, 0.16), dark, face=(0, 0, 1))
    for i, (p, q) in enumerate(((A(-0.95, -2.05, 0.09), A(0.45, -2.35, 0.09)), (A(-0.75, -2.45, 0.09), A(0.70, -1.98, 0.24)))):
        tube("Bachi%d" % i, np.linspace(p, q, 20), np.interp(np.linspace(0, 1, 20), [0, 1], [0.075, 0.095]), pale, n=14)

    def draw(B):
        arcs(B, P(0, 0, 1.0), R @ A(0, 1, 0), R @ A(1, 0, 0), [(1.62, -38, 38, 8), (1.62, 142, 218, 8), (1.86, -28, 28, 6), (1.86, 152, 208, 6)])

    def over(O):
        arcs(O, P(0, 0, 1.065), R @ A(0, 1, 0), R @ A(1, 0, 0), [(0.34, 20, 330, 6), (0.62, 50, 200, 5), (0.62, 240, 380, 5)])
    return marks(draw, over)
