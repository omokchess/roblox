# -*- coding: utf-8 -*-
"""불량품 대량생산 — 한 번에 접어 오린 종이 인형 넷. 똑같은 것이 줄줄이 나온다"""
from workshop import *


def build():
    look(el=12, az=-8, side=0.71, fill=0.93, light=(-0.25, -0.9, 0.7), gamma=1.5)
    pp, pp2 = paper("P1", 0.97, axis=(0.2, 1, 0.2)), paper("P2", 0.97, axis=(0.2, 1, 0.2))
    rd, dk = red(hd=False, axis=(1, 0, 0.3)), black("Dk")
    W = 0.98                                       # 접힌 한 폭
    dress = [(-0.10, 1.30), (0.10, 1.30), (0.17, 1.12), (0.12, 0.92), (0.40, 0.42), (-0.40, 0.42), (-0.12, 0.92), (-0.17, 1.12)]

    def f(P):
        q = P[:, :2]
        d = np.linalg.norm(q - A(0, 1.58), axis=-1) - 0.255
        d = np.minimum(d, poly2(q, dress) - 0.02)
        S = np.stack([np.abs(q[:, 0]), q[:, 1], 0 * q[:, 0]], -1)
        d = np.minimum(d, cap(S, (0.08, 1.16, 0), (W / 2 + 0.02, 0.98, 0), 0.085, 0.10))
        d = np.minimum(d, cap(S, (0.15, 0.44, 0), (0.17, 0.10, 0), 0.085))
        d = np.minimum(d, cap(S, (0.17, 0.09, 0), (0.25, 0.08, 0), 0.085))
        return np.maximum(np.maximum(d, S[:, 0] - W / 2), np.abs(P[:, 2]) - 0.016)
    q = A(0, 0, 0)
    for i in range(4):
        R = rot((0, 0, 1), 30 if i % 2 else -30)
        step = R @ A(W, 0, 0)
        c = q + step / 2
        M = R @ STAND
        sdf("Dl%d" % i, f, A(-0.55, -0.02, -0.05), A(0.55, 1.90, 0.05), 0.0125, pp2 if i % 2 else pp, R=M, at=c, smooth=False)
        n = M[:, 2]
        cutout("Sh%d" % i, [(-0.145, 0.86), (0.145, 0.86), (0.125, 0.98), (-0.125, 0.98)], 0.012, rd, M, c + n * 0.024, r=0.004)
        for s in (-1, 1):
            ball("Ey%d%d" % (i, s), c + M @ A(s * 0.09, 1.60, 0.018), 0.032, dk, 10, sq=(1, 0.5, 1))
        for z in (0.56, 0.70):
            ball("Bt%d%g" % (i, z), c + M @ A(0, z, 0.018), 0.035, dk, 10, sq=(1, 0.5, 1))
        q = q + step
