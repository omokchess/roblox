# -*- coding: utf-8 -*-
"""시간 날 때 해둬야지 — 줄에 거꾸로 매달아 말리는 약초 다발 셋. 틈날 때 미리 말려 둔다"""
import numpy as np
from bloom import flower, sheet
from lib import ball, mat, spline, tube, unit
from props import A, iron, look, red, rope, strip, wood


def build():
    look(el=3, side=0.72, fill=0.90, ground=False)
    lf = mat("Leaf", 0.36, 0.6, hd=True, sep=0.9, crease=False)
    lt = mat("Leaf2", 0.72, 0.6, hd=True, sep=0.95, crease=False)
    st = mat("Stem", 0.55, 0.7, hd=True, sep=0.8)
    pt = mat("Pet", 0.97, 0.8, hd=True, sep=1.0, crease=False)
    ln = mat("Line", 0.62, 0.8, hd=True, sep=0.7)
    nl = iron("Nail", 0.2)
    L = spline([(-2.25, 0, 3.35), (-1.35, 0, 3.02), (0.0, 0, 2.86), (1.35, 0, 3.02), (2.25, 0, 3.35)], 80)
    rope("Ln", L, 0.045, ln)
    for s in (-1, 1):
        tube("Nl%d" % s, np.linspace(A(s * 2.25, 0.25, 3.38), A(s * 2.25, -0.18, 3.42), 6), 0.055, nl, n=12)
        ball("Nh%d" % s, A(s * 2.25, -0.20, 3.42), 0.11, nl, 14, sq=(1, 0.5, 1))
    X = (-1.45, 0.0, 1.45)
    for b, x in enumerate(X):
        z = float(np.interp(x, L[:, 0], L[:, 2]))
        K = A(x, -0.05, z - 0.42)                  # 묶은 자리
        tube("Hk%d" % b, spline([K + A(0, 0, 0.05), K + A(-0.07, 0, 0.25), A(x, -0.07, z + 0.05), K + A(0.07, 0, 0.25), K + A(0, 0, 0.05)], 24), 0.018, ln, n=8)
        for i in range(7):                         # 위로 나온 줄기 끝
            e = (i - 3) * 0.055
            tube("Tp%d%d" % (b, i), np.linspace(K + A(e * 0.6, 0.02 * (i % 3), -0.05), K + A(e * 2.0, 0.02 * (i % 3), 0.32 + 0.05 * ((i * 3) % 4)), 6), 0.026, st, n=8)
        tube("Tie%d" % b, np.linspace(K + A(0, 0, -0.07), K + A(0, 0, 0.07), 6), 0.155, red("Tie%d" % b), n=20)
        N = (9, 8, 9)[b]
        for i in range(N):
            w = (i - (N - 1) / 2) / ((N - 1) / 2)
            Ln = (1.95, 2.15, 1.90)[b] * (1 - 0.10 * w * w) * (1 - 0.07 * (i % 2))
            y = -0.12 * np.cos(w * 1.4) - 0.05 * (i % 2)
            c = spline([K, K + A(w * 0.22, y, -Ln * 0.35), K + A(w * 0.46, y * 1.5, -Ln * 0.72), K + A(w * 0.56, y * 1.5, -Ln)], 50)
            tube("Sm%d_%d" % (b, i), c, 0.022, st, n=7)
            if b == 0:                             # 월계수꼴 넓은 잎
                for j in range(5):
                    p = c[14 + j * 8]
                    for s in (-1, 1):
                        d = A(s * 0.75, -0.15, -0.8)
                        sheet("L%d%d%d%d" % (b, i, j, s), [p, p + unit(d) * 0.19, p + unit(d) * 0.40 + A(0, 0, -0.03)], (0.1 * s, -1, 0.2), [0.01, 0.075, 0.065, 0.004], lf if (i + j) % 2 else lt, vein=34, ridge=0.01, ns=22, nt=11)
            elif b == 1:                           # 이삭: 알알이 달린 꽃대
                for j in range(26):
                    p = c[22 + j]
                    g = j * 2.4
                    ball("S%d_%d" % (i, j), p + A(0.065 * np.cos(g), 0.065 * np.sin(g), 0) * (1 - 0.018 * j), 0.052 * (1 - 0.018 * j), pt if i % 2 else lt, 8, sq=(1, 1, 1.25))
            else:                                  # 마른 들국화
                e = c[-1] - A(0, 0, 0.0)
                if i % 1 == 0:
                    flower("F%d" % i, e + A(0, 0, 0.30 * (i % 3)), unit(A(w * 0.6, -0.75, -0.65)), 11, [(0.05, 0), (0.15, 0.02), (0.27, -0.02)], [0.025, 0.045, 0.045, 0.02], pt, jit=0.5, seed=i, ns=18, nt=9)
                    ball("Fc%d" % i, e + A(0, -0.05, 0.30 * (i % 3) - 0.03), 0.095, lf, 12)
                for j in range(4):
                    p = c[12 + j * 6]
                    s = 1 if (i + j) % 2 else -1
                    sheet("D%d%d" % (i, j), [p, p + A(s * 0.12, -0.05, -0.12), p + A(s * 0.20, -0.05, -0.32)], (0, -1, 0.2), [0.01, 0.045, 0.04, 0.004], lf, vein=30, ridge=0.01, ns=18, nt=9)
