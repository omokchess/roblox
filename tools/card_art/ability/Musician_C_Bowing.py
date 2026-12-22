# -*- coding: utf-8 -*-
"""운궁 — 줄 위에 활을 얹은 바이올린(온 길이, 게임 비율). 긋기 직전"""
import numpy as np
from gear import aim
from props import true_violin, true_bow, pen, marks, look, A, unit


def build():
    look(el=4, lens=100, side=0.73, fill=0.95, ground=False)
    g = np.radians(-32)
    z = A(np.sin(g), 0, np.cos(g))                 # 목이 왼쪽 위로
    R = aim(z, A(0.10, -1, 0.05))
    true_violin(R, A(0, 0, 0))
    c = R @ A(0, 0.28, -0.72)                      # 줄받침 바로 위
    s = unit(A(np.cos(g), 0, -np.sin(g)) * -1)     # 활은 줄에 거의 직각
    s = unit(s + 0.10 * z)
    true_bow(aim(-s, A(0, -1, 0.25)), c + A(0, -0.02, 0) + s * 1.35)

    def draw(B):
        for h, k, w in ((0.36, 0.62, 9), (0.56, 0.46, 7)):
            for e in (1, -1):
                p = c - s * (e * 1.25 - 0.25) + z * h * (1 if e > 0 else -1)
                pen(B, [p - s * k / 2, p + z * 0.03, p + s * k / 2], (1, w, w))
    return marks(draw)
