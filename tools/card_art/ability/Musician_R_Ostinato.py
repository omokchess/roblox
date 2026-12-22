# -*- coding: utf-8 -*-
"""오스티나토 — 뚜껑을 연 원통 오르골. 돌기가 같은 가락을 되풀이한다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, tube
from props import red, iron, look, board, basis, A, brass, wood, rot


def build():
    look(el=27, az=-24, side=0.70, fill=0.94)
    oak = wood("Oak", 0.44, axis=(0.2, 0.3, 1), sep=0.95)
    lin = mat("Lin", 0.88, 0.9, axis=(0.2, 1, 0.3), sep=1.15)
    br = brass("Cyl", 0.82, axis=(1, 0, 0), sep=0.95)
    st = mat("Comb", 0.90, 0.3, 0.6, axis=(0.1, 1, 0.1), sep=1.0)
    ink = black("In", 0.4)
    ir = iron("Dk", 0.28, axis=(1, 0, 0))
    W, D, H, t = 3.3, 1.95, 0.95, 0.11
    for s in (-1, 1):
        board("Fb%d" % s, (W, t, H), oak, at=(0, s * (D / 2 - t / 2), H / 2 + 0.08), seed=s + 2)
        board("Lr%d" % s, (t, D - 2 * t, H), oak, at=(s * (W / 2 - t / 2), 0, H / 2 + 0.08), seed=s + 5, grain=0.006)
        for q in (-1, 1):
            ball("Fo%d%d" % (s, q), (s * (W / 2 - 0.2), q * (D / 2 - 0.2), 0.07), 0.13, ir, 14)
    board("Bed", (W - 0.2, D - 0.2, 0.06), lin, at=(0, 0, 0.62), grain=0.0)
    th = 68                                        # 뒤로 열린 뚜껑
    R = rot((1, 0, 0), th)
    c = A(0, D / 2, H + 0.12)
    board("Lid", (W + 0.06, D, 0.10), oak, R=R, at=c + R @ A(0, D / 2, 0), seed=11)
    board("LdI", (W - 0.35, D - 0.38, 0.03), lin, R=R, at=c + R @ A(0, D / 2, -0.06 if R[1, 2] < 0 else 0.06), grain=0.0)
    # 원통: 돌기가 손으로 정한 자리에 되풀이된다
    C = A(0.12, 0.24, 0.98)
    X = basis(A(1, 0, 0), A(0, 0, 1))
    lathe("Cy", [(0.001, -1.18), (0.36, -1.18), (0.36, 1.18), (0.001, 1.18)], br, n=90, at=C, R=X, smooth=False)
    for s in (-1, 1):
        lathe("Ce%d" % s, [(0.43, s * 1.18), (0.43, s * 1.28), (0.12, s * 1.29), (0.10, s * 1.42), (0.001, s * 1.42)] if s > 0 else [(0.001, -1.42), (0.10, -1.42), (0.12, -1.29), (0.43, -1.28), (0.43, -1.18)], ir, n=60, at=C, R=X)
    motif = (0, 2, 1, 3, 2, 4)
    for k in range(6):
        for j, m in enumerate(motif):
            a = 2 * np.pi * (k * 6 + j) / 36
            for u in (-0.98 + 0.13 * m, 0.10 + 0.13 * (m + 1)):
                p = C + X @ A(0.37 * np.cos(a), 0.37 * np.sin(a), u)
                ball("Pn%d%d%g" % (k, j, u), p, 0.036, ink, 8)
    n = 17                                         # 빗
    for i in range(n):
        x = -0.96 + 2.2 * i / (n - 1)
        L = 0.30 + 0.20 * i / (n - 1)
        board("Tn%d" % i, (0.085, L + 0.12, 0.035), st, at=(x, -0.20 - L / 2, 0.98), grain=0.0, r=0.008)
    board("Cb", (2.42, 0.22, 0.12), st, at=(0.14, -0.72, 0.96), grain=0.0)
    for x in (-0.8, 0.14, 1.08):
        ball("Sc%g" % x, (x, -0.72, 1.04), 0.065, ir, 12)
    K = A(W / 2 + 0.02, 0.05, 0.62)                # 옆의 태엽 손잡이
    tube("Ks", np.array([K, K + A(0.30, 0, 0)]), 0.05, ir, n=12)
    tube("Kc", np.array([K + A(0.28, 0, 0), K + A(0.30, -0.10, -0.42)]), 0.05, ir, n=12)
    tube("Kg", np.array([K + A(0.24, -0.10, -0.42), K + A(0.62, -0.10, -0.42)]), 0.085, red("Kg"), n=16)
