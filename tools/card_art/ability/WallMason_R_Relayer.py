# -*- coding: utf-8 -*-
"""재적층 — 밑에서 빼낸 토막을 꼭대기에 다시 얹는 나무토막 탑"""
from workshop import *


def build():
    look(el=13, az=-32, side=0.60, fill=0.96)
    w = [wood("W%d" % i, t, axis=(0.2, 0.3, 1), sep=1.0) for i, t in enumerate((0.92, 0.72, 0.84))]
    end = wood("End", 0.40, axis=(0.3, 0.2, 1))
    rb = red("Rb", hd=False, axis=(0.2, 0.3, 1), tone=0.55)
    L, b, h = 1.35, 0.435, 0.27
    rng = np.random.default_rng(4)
    miss = {(2, 0), (4, 2), (6, 1), (3, 1)}
    for j in range(9):
        for i in range(3):
            if (j, i) in miss or (j == 8 and i == 2):
                continue
            o = (i - 1) * (b + 0.012)
            al = j % 2 == 0                        # 짝수 층은 앞뒤로 눕는다
            at = A(o, 0, h * (j + 0.5)) if al else A(0, o, h * (j + 0.5))
            at = at + A(*rng.uniform(-0.025, 0.025, 2), 0)
            R = (rot((0, 0, 1), 90) if al else np.eye(3)) @ rot((0, 0, 1), rng.uniform(-2, 2))
            board("B%d%d" % (j, i), (L, b, h - 0.012), w[(i + j) % 3], R, at=at, seed=j * 3 + i, r=0.025)
    # 빼낸 토막: 꼭대기로 내려앉는 중
    board("Top", (L, b, h - 0.012), rb, rot((0, 0, 1), 78) @ rot((0, 1, 0), 9), at=(0.36, -0.02, h * 9 + 0.42), seed=70, r=0.025)

    def draw(B):
        # 아래 빈자리에서 위로 올라온 길
        c = [A(-0.75, -0.75, h * 2.5), A(-1.42, -0.75, h * 4.0), A(-1.52, -0.6, h * 7.5), A(-1.05, -0.4, h * 10.6), A(-0.52, -0.2, h * 11.1)]
        q = spline(c, 60)
        pen(B, q[4:], (2, 10, 10), 60)
        head(B, q[-8], q[-1], 34, 11)
        for x in (0.15, 0.55, 0.92):
            pen(B, [(x, 0, h * 9 + 0.92), (x, 0, h * 9 + 1.18)], (8, 1), 8)
    room((-1.55, -0.6, 2.0), (0.4, 0, h * 9 + 1.2))
    return marks(draw)
