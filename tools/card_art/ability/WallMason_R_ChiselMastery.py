# -*- coding: utf-8 -*-
"""정 다듬기 숙련 — 정을 크기대로 꽂아 둔 가죽 연장 말이. 정은 게임 모델을 통째로 키우고 줄인 것"""
from workshop import *


def build():
    look(el=52, az=-7, side=0.70, fill=0.94)
    lt = mat("Lt", 0.40, 0.8, hd=True, sep=0.9, crease=False)
    lp = mat("Lp", 0.60, 0.8, axis=(1, 0.1, 0.2), sep=1.0, crease=False)
    th = mat("Th", 0.98, 0.9, hatch=False, line=0.6)
    W, H = 3.5, 2.6
    # 펼친 가죽: 오른쪽 끝이 말려 있다
    s = np.linspace(0, 1, 160)
    x, z = [], []
    for u in s * (W + 1.9):
        if u < W:
            x.append(-W / 2 + u); z.append(0.05)
        else:
            g = (u - W) / 0.24
            r = 0.24 - 0.012 * g
            x.append(W / 2 + r * np.sin(g)); z.append(0.05 + 0.24 - r * np.cos(g))
    v = np.linspace(-H / 2, H / 2, 40)[:, None]
    X = np.tile(x, (40, 1)) + 0.02 * np.sin(v * 5)
    grid("Sh", np.stack([X, v + 0 * X, np.tile(z, (40, 1))], -1), lt, hd="v", solid=0.05)
    # 주머니 다섯과 정 다섯
    ks = (0.86, 0.98, 1.10, 1.22, 1.34)
    xs = (-1.42, -0.80, -0.14, 0.56, 1.30)
    Q = aim(A(0, 1, 0), A(0.3, 0, 1))
    u = np.linspace(0, 1, 200)
    xx = -W / 2 + 0.04 + u * (W - 0.02)
    b = np.zeros_like(xx)
    for k, c in zip(ks, xs):
        w = 0.20 * k + 0.03
        b = np.maximum(b, 0.30 * k * np.sqrt(np.clip(1 - ((xx - c) / w) ** 2, 0, 1)))
        true_chisel(Q, A(c, -1.18 + 1.02 * k, 0.05 + 0.155 * k), k, tag="C%g_" % k)
    y = np.linspace(-1.24, 0.02, 30)[:, None]
    grid("Pk", np.stack([np.tile(xx, (30, 1)), y + 0.05 * np.tile(np.abs(np.sin(u * 9)), (30, 1)) * (y > -0.1), 0.085 + np.tile(b, (30, 1)) * np.clip((y + 1.24) * 5, 0, 1) ** 0.5], -1), lp, solid=0.03)
    for i in range(6):                             # 칸을 나눈 땀
        cx = (-1.70, -1.12, -0.48, 0.20, 0.92, 1.70)[i]
        stitches("Th%d" % i, np.array([(cx, -1.18, 0.105), (cx, 0.0, 0.105)]), th, r=0.022, on=0.10, off=0.07)
    # 묶는 붉은 끈
    q = A(W / 2 + 0.28, -0.05, 0.36)
    strip("Rb", [q + A(-0.2, 0, 0.16), q + A(0.10, 0.02, 0.0), q + A(0.18, -0.25, -0.30), q + A(0.05, -0.85, -0.33), q + A(-0.35, -1.28, -0.33), q + A(-0.50, -1.72, -0.33)], [(0, 1, 0), (0, 1, 0), (0.6, 0.6, 0), (1, 0.2, 0), (1, 0.4, 0), (1, 0.1, 0)], 0.10, red(), fork=0.12)
