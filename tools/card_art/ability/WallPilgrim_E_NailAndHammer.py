# -*- coding: utf-8 -*-
"""못과 망치 — 나무토막에 곧게 선 순례자의 못과 그 옆에 기대 놓은 석공 망치(둘 다 게임 비율 그대로)"""
from workshop import *


def build():
    look(el=8, az=-8, side=0.62, fill=0.96)
    oak, end = wood("Oak", 0.66, axis=(0.1, 0.4, 1)), wood("En", 0.90, axis=(1, 0.3, 0.3))
    board("Bk", (2.7, 1.2, 0.62), oak, at=(0, 0, 0.31), seed=4, grain=0.02)
    for x in (-1.36, 1.36):
        cutout("En%g" % x, [(-0.55, -0.27), (0.55, -0.27), (0.55, 0.27), (-0.55, 0.27)], 0.012, end, np.stack([A(0, 1, 0), A(0, 0, 1), A(1, 0, 0)], 1), (x, 0, 0.31), r=0.01)
    # 못: 머리가 위, 끝은 나무 속
    d = unit(A(-0.05, -0.02, 1))
    R = aim(-d, A(0.2, -1, 0))
    true_nail(R, A(-0.62, -0.10, 0.40) + d * 2.87)
    # 망치: 머리를 나무 위에 대고 자루가 오른쪽 위로 기댄다
    e = unit(A(-0.40, 0.02, -0.90))
    Q = aim(e, A(0.92, -0.10, -0.42))
    true_hammer(Q, A(0.70, -0.12, 1.04) - Q @ A(0, 0, 2.20))
    for i, (x, y, g) in enumerate(((-0.95, -0.92, 30), (0.42, -0.88, -20), (1.32, -0.95, 10))):
        u = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        tube("Sp%d" % i, np.array([A(x, y, 0.03) - u * 0.13, A(x, y, 0.05), A(x, y, 0.03) + u * 0.13]), [0.006, 0.030, 0.006], end, n=5)

    def draw(B):
        p = A(-0.62, -0.10, 0.40) + d * 3.45
        for a in (40, 65, 90, 115, 140):
            u = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [p + u * 0.24, p + u * 0.50], (9, 1), 8)
    room((-0.8, -0.1, 4.4))
    return marks(draw)
