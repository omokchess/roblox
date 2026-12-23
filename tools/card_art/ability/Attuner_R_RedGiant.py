# -*- coding: utf-8 -*-
"""적색거성 — 장대에 매단 커다란 둥근 종이등. 부푼 등의 불티가 양옆의 작은 등으로 옮겨 붙는다"""
import numpy as np
from gear import px, rays
from lib import lathe, mat, tube
from props import A, arcs, iron, look, marks, pen, red, room, wood
from stars import flat_star


def build():
    look(el=3, side=0.74, fill=0.95, ground=False)
    pa = mat("Paper", 0.97, 0.7, axis=(0, 0, 1), sep=1.15)
    dk = iron("Cap", 0.16)
    oak = wood("Pole", 0.42, axis=(1, 0.1, 0.1))
    tube("Pole", np.array([(-1.85, 0, 2.62), (0, 0, 2.66), (1.85, 0, 2.62)]), 0.075, oak, n=14)

    def lantern(nm, c, r, n):
        """대나무 살마다 잘록한 둥근 등"""
        t = np.linspace(0.13, 0.87, 24 * n)
        q = r * (1 + 0.022 * np.abs(np.sin(np.pi * n * (t - 0.13) / 0.74)))
        lathe(nm, np.stack([q * np.sin(np.pi * t), -0.92 * q * np.cos(np.pi * t)], -1), pa, n=120, at=c)
        h, w = 0.92 * r * np.cos(np.pi * 0.13), r * np.sin(np.pi * 0.13)
        for s in (-1, 1):
            lathe(nm + "C%d" % s, [(w * 0.7, s * (h - 0.02)), (w * 1.12, s * (h - 0.02)), (w * 1.12, s * (h + 0.13 * r ** 0.5)), (w * 0.7, s * (h + 0.13 * r ** 0.5)), (0.001, s * (h + 0.13 * r ** 0.5))], red(nm + "R%d" % s) if r > 1 else dk, n=70, at=c)
        tube(nm + "H", np.array([c + A(0, 0, h), c * A(1, 1, 0) + A(0, 0, 2.62)]), 0.022, dk, n=8)

    C = A(0, 0, 1.18)
    lantern("Big", C, 1.16, 9)
    flat_star("St", C + A(0, -1.27, 0), 0.56, iron("St", 0.10, axis=(1, 0, 0.3)), half=0.03)
    S = [A(s * 1.62, 0, 1.62) for s in (-1, 1)]
    for i, c in enumerate(S):
        lantern("Sm%d" % i, c, 0.35, 5)
    room(A(-2.14, 0, 1.6), A(2.14, 0, 1.6), A(0, 0, -0.12))

    def draw(B):
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.42, 196, 232, 11), (1.42, 308, 344, 11), (1.62, 204, 226, 8), (1.62, 314, 336, 8)])
        for c in S:                                 # 옮겨 붙은 작은 등의 빛
            rays(B, px(c)[0], [(g, 0, 34) for g in (205, 235, 270, 305, 335)], 96, 9)
    return marks(draw)
