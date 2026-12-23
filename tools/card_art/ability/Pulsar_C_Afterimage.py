# -*- coding: utf-8 -*-
"""잔상 — 주름통을 편 접이식 사진기. 한 번 스친 빛을 붙잡아 둔다"""
import numpy as np
from lib import ball, grid, lathe, mat, tube
from props import A, STAND, basis, beam, board, brass, iron, look, red, wood, rot


def build():
    look(el=13, az=-38, side=0.72, fill=0.94, violet=True)
    oak = wood("Oak", 0.46, axis=(0.2, 0.3, 1))
    lea = mat("Bellows", 0.26, 0.8, axis=(0, 1, 0), sep=0.8)
    br = brass("Brass", 0.76, axis=(0, 1, 0))
    ink = mat("Glass", 0.04, 0.1, 0.3, axis=(0.3, 0.2, 1), crease=False)
    z0 = 1.55
    # 앞판은 -y 쪽, 뒤판은 +y 쪽
    for s in (-1, 1):
        beam("Rl%d" % s, A(s * 0.62, -1.45, 0.42), A(s * 0.62, 1.05, 0.42), (0.16, 0.16), br, face=(0, 0, 1))
    board("Bed", (1.75, 2.75, 0.18), oak, at=(0, -0.15, 0.26), seed=2)
    board("Bk", (2.15, 0.34, 2.25), oak, at=(0, 1.0, z0 + 0.05), seed=3)
    board("Fb", (1.42, 0.16, 1.50), oak, at=(0, -1.15, z0 - 0.10), seed=4)
    for s in (-1, 1):
        beam("St%d" % s, A(s * 0.80, -1.15, 0.36), A(s * 0.80, -1.15, 1.85), (0.10, 0.18), br)
    n, m = 14, 25                                  # 주름통: 네모 단면이 뒤로 갈수록 커진다
    t = np.linspace(0, 1, 2 * n + 1)
    u = np.linspace(0, 1, m)[:-1]
    sq = np.concatenate([np.stack([-1 + 2 * u, 0 * u - 1], -1), np.stack([0 * u + 1, -1 + 2 * u], -1), np.stack([1 - 2 * u, 0 * u + 1], -1), np.stack([0 * u - 1, 1 - 2 * u], -1)])
    P = []
    for i, k in enumerate(t):
        w = np.interp(k, [0, 1], [0.52, 0.90]) - (0.09 if i % 2 else 0.0)
        P.append(np.stack([sq[:, 0] * w, 0 * sq[:, 0] - 1.06 + 1.92 * k, z0 - 0.08 * (1 - k) + sq[:, 1] * w], -1))
    grid("Bel", np.array(P)[:, ::-1], lea, cu=True, smooth=False)
    c = A(0, -1.23, z0 - 0.08)
    lathe("Fl", [(0.50, 0.0), (0.50, 0.06), (0.36, 0.09), (0.36, 0.34), (0.44, 0.38), (0.46, 0.50), (0.38, 0.54), (0.33, 0.46)], br, n=90, at=c, R=STAND)
    lathe("Ln", [(0.001, 0.44), (0.20, 0.42), (0.35, 0.34)], ink, n=60, at=c, R=STAND)
    lathe("Vi", [(0.36, 0.17), (0.395, 0.19), (0.395, 0.28), (0.36, 0.30)], red(), n=80, at=c, R=STAND)
    ball("Gl", c + A(-0.12, -0.44, 0.13), 0.055, mat("Gl", 1.0, 1.0, hatch=False, glow=2.0, line=0.3), n=12)
    board("Fd", (0.34, 0.26, 0.24), oak, at=(0, 1.0, 2.82), grain=0)
    for x in (-0.75, 0.75):
        ball("Kn%g" % x, A(x * 1.22, -0.55, 0.30), 0.11, br, n=16)
    from props import strip
    strip("Hd", [(-0.70, 1.0, 2.70), (-0.42, 1.0, 2.98), (0.42, 1.0, 2.98), (0.70, 1.0, 2.70)], (0, 1, 0), 0.10, red("Hd"), solid=0.04)
