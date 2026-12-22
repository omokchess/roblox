# -*- coding: utf-8 -*-
"""고밀도 — 널판 위의 조그만 검은 쇠구슬이 커다란 나무공을 번쩍 들어 올린다"""
import numpy as np
from lib import ball, mat
from props import A, board, cutout, look, marks, pen, red, rot, unit, wood, STAND, basis
from lib import lathe


def build():
    look(el=10, side=0.73, fill=0.90)
    oak = wood("Plank", 0.62, axis=(0.1, 1, 0.3))
    dk = wood("Wedge", 0.32, axis=(0.3, 0.3, 1))
    pale = mat("Cork", 0.88, 0.85, axis=(0.3, 0.1, 1), sep=1.05, crease=False)
    blk = mat("Iron", 0.10, 0.22, 0.5, axis=(0, 0, 1), sep=0.8)
    g = -17                                        # 왼쪽(작은 구슬)이 바닥에 닿았다
    R = rot((0, 1, 0), g)
    P = A(0, 0, 0.92)
    board("Plank", (5.0, 0.95, 0.17), oak, R, at=P + R @ A(0, 0, 0.10), seed=3)
    cutout("Wedge", [(-0.62, 0), (0.62, 0), (0.10, 0.92), (-0.10, 0.92)], 0.50, dk, STAND, r=0.04)
    s = P + R @ A(-2.05, 0, 0.19)
    ball("Small", s + R @ A(0, 0, 0.30), 0.32, blk, n=40)
    b = P + R @ A(1.72, 0, 0.19)
    ball("Big", b + R @ A(0, 0, 1.02), 1.05, pale, n=70)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    from lib import tube
    M = rot((0, 1, 0), 24) @ rot((1, 0, 0), 20)
    tube("Belt", b + R @ A(0, 0, 1.02) + np.stack([1.055 * np.cos(a), 1.055 * np.sin(a), 0 * a], -1) @ M.T, 0.055, red(), closed=True, n=10)
    def draw(B):
        for x, z0, z1, w in ((-2.42, 2.25, 1.25, 9), (-1.98, 2.45, 1.30, 11), (-1.54, 2.25, 1.35, 9)):      # 작은 것이 내리누른 획
            pen(B, [(x, 0, z0), (x, 0, (z0 + z1) / 2), (x, 0, z1)], (1, w, w))
    return marks(draw)
