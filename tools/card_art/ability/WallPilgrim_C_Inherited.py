# -*- coding: utf-8 -*-
"""물려받은 못 — 길쭉한 나무함을 열면 천 위에 고이 누운 순례자의 못(게임 비율 그대로)"""
from workshop import *


def build():
    look(el=37, az=-17, side=0.72, fill=0.95)
    oak, dk, br = wood("Oak", 0.50, axis=(0.1, 0.4, 1)), wood("Dk", 0.30, axis=(0.1, 0.4, 1)), brass("Br", 0.85)
    cl = mat("Cl", 0.98, 0.95, axis=(1, 0.4, 0.2), sep=1.3, crease=False)
    W, D, H = 2.05, 0.62, 0.52
    for s in (-1, 1):
        board("F%d" % s, (2 * W, 0.09, H), oak, STAND @ np.diag([1.0, 1.0, 1.0]) @ rot((1, 0, 0), -90), at=(0, s * D, H / 2), seed=4 + s)
        board("S%d" % s, (0.09, 2 * D, H), oak, at=(s * W, 0, H / 2), seed=8 + s)
    board("Bt", (2 * W + 0.14, 2 * D + 0.20, 0.09), dk, at=(0, 0, 0.05), seed=2)
    # 천 속감: 가운데가 우묵하다
    x, y = np.meshgrid(np.linspace(-W + 0.04, W - 0.04, 200), np.linspace(-D + 0.04, D - 0.04, 60))
    z = 0.30 + 0.13 * (np.abs(y) / D) ** 2 + 0.03 * noise3(np.stack([x * 2.2, y * 3, 0 * x], -1), 1.0, 4) + 0.02 * np.sin(x * 9 + y * 4) * (np.abs(y) / D) ** 2
    grid("Cl", np.stack([x, y, z], -1), cl)
    # 젖힌 뚜껑과 안쪽 천
    M = rot((1, 0, 0), 76)
    L = lambda V: np.asarray(V, float) @ M.T + A(0, D + 0.04, H + 0.02)
    board("Ld", (2 * W + 0.09, 2 * D + 0.09, 0.09), oak, M, at=L([(0, D, 0)])[0], seed=9)
    board("Li", (2 * W - 0.22, 2 * D - 0.22, 0.03), cl, M, at=L([(0, D, 0.055)])[0], grain=0)
    for s in (-1, 1):
        for a, b in (((s * (W - 0.02), 0, 0.09), (s * (W - 0.02), 2 * D, 0.09)),):
            beam("Le%d" % s, L([a])[0], L([b])[0], (0.09, 0.14), dk)
    beam("Lf", L([(-W, 2 * D, 0.09)])[0], L([(W, 2 * D, 0.09)])[0], (0.09, 0.14), dk)
    # 놋 모서리와 걸쇠
    for s in (-1, 1):
        for zz in (0.12, H - 0.10):
            ball("Cn%d%g" % (s, zz), (s * (W - 0.16), -D - 0.06, zz), 0.045, br, 8)
        board("Cp%d" % s, (0.30, 0.03, H), br, at=(s * (W - 0.10), -D - 0.055, H / 2), grain=0)
    board("Lk", (0.30, 0.04, 0.26), br, at=(0, -D - 0.06, H - 0.14), grain=0)
    ball("Lh", (0, -D - 0.09, H - 0.15), 0.045, black("Lh"), 10)
    # 못: 함 길이에 꼭 맞게 눕는다
    d = unit(A(1, 0.03, 0))
    R = aim(d, A(0, 0.2, 1))
    true_nail(R, A(-0.05, -0.06, 0.60) - R @ A(0, 0, 1.15))

    def draw(B):
        for q, r in ((A(-2.05, 0.4, 2.35), 30), (A(2.15, 0.4, 2.15), 36)):
            pen_star(B, q, r, 7)
    return marks(draw)
