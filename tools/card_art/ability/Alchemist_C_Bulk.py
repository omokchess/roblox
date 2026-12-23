# -*- coding: utf-8 -*-
"""고중량 고반복 — 두 끝이 약을 채운 둥근 유리병인 아령"""
import numpy as np
from glassware import clear, glass, glint, lip, liquid
from lib import lathe, mat, tube
from props import A, basis, brass, iron, look, marks, red, toward


def build():
    look(el=24, az=-40, side=0.66, fill=0.86)
    fe = iron("Bar", 0.30)
    br = brass("Brass", 0.72, sep=0.8)
    dk = mat("Liq", 0.10, 0.25, axis=(0, 0, 1), sep=0.9, crease=False)
    t = np.radians(np.linspace(-76, 89, 40))       # 목에서 이어지는 둥근 배
    P = [(0.19, 0.0), (0.20, 0.12)] + [(0.94 * np.cos(a), 1.12 + 0.94 * np.sin(a)) for a in t]
    D = 0.42
    ZC = 0.96
    G = []
    for s in (-1, 1):
        R = toward(A(s, 0, 0), A(0, 0, 1))
        at = A(s * D, 0, ZC)
        glass("G%d" % s, P, clear("C%d" % s), R=R, at=at)
        liquid("L%d" % s, P, ZC + 0.22, dk, R=R, at=at, inset=0.06)
        lathe("Cl%d" % s, [(0.12, -0.14), (0.26, -0.12), (0.28, 0.0), (0.26, 0.14), (0.22, 0.20), (0.18, 0.20)], br, n=70, at=at, R=R)
        G.append((R, at))
    tube("Bar", np.linspace(A(-D, 0, ZC), A(D, 0, ZC), 40), np.interp(np.linspace(0, 1, 40), [0, 0.25, 0.5, 0.75, 1], [0.12, 0.14, 0.165, 0.14, 0.12]), fe, n=20)
    x = np.linspace(-0.24, 0.24, 220)
    a = np.linspace(0, 2 * np.pi * 5, 220)
    tube("Wr", np.stack([x, 0.185 * np.cos(a), ZC + 0.185 * np.sin(a)], -1), 0.050, red("Wr"), n=10)

    def over(O):
        for R, at in G:
            glint(O, P, [(-0.62, 0.62, 1.55, 10), (-0.42, 0.85, 1.35, 7)] if R[0, 2] > 0 else [(0.62, 0.62, 1.55, 10), (0.42, 0.85, 1.35, 7)], R=R, at=at)
    return marks(lambda B: None, over)
