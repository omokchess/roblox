# -*- coding: utf-8 -*-
"""칼 쉬게 하기 — 방석 위에 눕혀 둔, 칼집에 든 대태도(온 길이, 게임 비율). 네 귀에 술이 달린 도톰한 방석"""
import numpy as np
from lib import ball, mat, noise3, grid, rot, tube
from props import A, look, saya_odachi, toward, unit


def build():
    look(el=27, side=0.74, fill=0.88)
    sat = mat("Satin", 0.70, 0.7, axis=(0.2, 0.25, 1), sep=1.05, crease=False)
    hem = mat("Tassel", 0.34, 0.8, hd=True, sep=0.75)
    W, H = 1.62, 1.55
    Rz = rot((0, 0, 1), -14)
    u, v = np.meshgrid(np.linspace(-1, 1, 160), np.linspace(-1, 1, 160))
    pin = 1 - 0.05 * (1 - np.abs(v) ** 2) * np.abs(u) ** 6                    # 옆선이 안으로 조금 들어간다
    pin2 = 1 - 0.05 * (1 - np.abs(u) ** 2) * np.abs(v) ** 6
    X, Y = u * W * pin, v * H * pin2
    dome = ((1 - np.abs(u) ** 2.6) * (1 - np.abs(v) ** 2.6)).clip(0) ** 0.5
    dip = np.exp(-(np.hypot(X, Y) / 0.20) ** 2)
    fold = 0.04 * noise3(np.stack([X * 1.8, Y * 1.8, 0 * X], -1), 1, 4)
    for s, nm in ((1, "Top"), (-1, "Bot")):
        Z = 0.72 + s * (0.72 * dome + fold * dome) - (0.10 * dip if s > 0 else 0)
        grid("Cu" + nm, np.stack([X, Y, Z], -1) @ Rz.T, sat)
    e = np.concatenate([np.stack([X[0], Y[0]], -1), np.stack([X[:, -1], Y[:, -1]], -1), np.stack([X[-1, ::-1], Y[-1, ::-1]], -1), np.stack([X[::-1, 0], Y[::-1, 0]], -1)])
    tube("Piping", np.column_stack([e, np.full(len(e), 0.72)]) @ Rz.T, 0.030, hem, n=8)
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        c, o = Rz @ A(a * W, b * H, 0.68), Rz @ unit(A(a, b, 0))
        ball("Kn%d" % i, c + o * 0.06, 0.10, hem, n=12)
        for k in range(7):
            q = rot((0, 0, 1), (k - 3) * 7) @ o
            tube("Ts%d%d" % (i, k), np.array([c + o * 0.10, c + q * 0.32 + A(0, 0, -0.12), c + q * 0.58 + A(0, 0, -0.30)]), 0.030, hem, n=6)
    d = unit(A(0.80, 0.60, 0.0))
    saya_odachi(toward(d, A(0, 0, 1)), A(0, 0.0, 1.60) - d * 2.24)
