# -*- coding: utf-8 -*-
"""에델바이스 — 바위틈에 핀 별 모양 솜털꽃 셋"""
import numpy as np
from bloom import flower, frame, sheet
from greenery import field, greens, leaf, stem
from lib import ball, mat, rock, unit
from props import A, bow, red


def build():
    field(el=20, side=0.70, fill=0.94, ground=True)
    g = greens()
    fz = mat("Fuzz", 0.90, 0.9, axis=(0, 1, 0), sep=0.8, crease=False)
    rk = mat("Rock", 0.46, 0.9, axis=(0.4, 0.3, 1), sep=0.95)
    for i, (x, y, r, s) in enumerate(((-1.15, 0.1, 0.92, 3), (1.05, 0.2, 1.0, 5), (0.0, 0.7, 0.9, 8), (0.42, -0.62, 0.50, 11), (-0.52, -0.62, 0.46, 13))):
        rock("Rk%d" % i, (x, y, 0.22 * r), r, rk, s, sq=(1, 0.8, 0.72))
    H = ((0.05, -0.30, 2.35, 1.12, A(0.02, -0.72, 0.70)), (-1.08, -0.35, 1.62, 0.82, A(-0.35, -0.75, 0.62)), (1.16, -0.30, 1.72, 0.86, A(0.35, -0.72, 0.65)))
    B = A(0, -0.12, 0.35)
    for i, (x, y, z, k, ax) in enumerate(H):
        ax = unit(ax)
        p = A(x, y, z)
        c = stem("St%d" % i, [B + A(x * 0.10, 0, 0), B * 0.5 + p * 0.5 + A(x * -0.06, 0.05, 0.05), p - ax * 0.10], [0.065, 0.055], g.st)
        for j, q in enumerate((22, 42, 60)):       # 줄기의 갸름한 솜털 잎
            s = 1 if j % 2 else -1
            sheet("Lf%d%d" % (i, j), [c[q], c[q] + A(s * 0.18, -0.06, 0.16), c[q] + A(s * 0.42, -0.10, 0.20)], (0, -0.8, 0.6), [0.03, 0.065, 0.05, 0.005], g.lt, vein=8, ridge=0.01, cup=0.3, ns=36, nt=15)
        # 별: 긴 포엽 여섯 + 짧은 포엽 여섯(끝이 갸름하고 두껍다)
        flower("Fb%d" % i, p, ax, 6, [(0.08, -0.03), (0.35, 0.02), (0.66, 0.02), (0.86, -0.06)], [0.10, 0.155, 0.12, 0.012], g.g, phase=30, jit=0.7, seed=i, k=k * 0.92, cup=0.25, ridge=0.02, vein=6, ns=40, nt=21, solid=0.05)
        flower("Fa%d" % i, p + ax * 0.05, ax, 7, [(0.08, 0.0), (0.38, 0.07), (0.76, 0.07), (1.05, -0.04)], [0.11, 0.175, 0.14, 0.012], g.w, phase=4, jit=0.7, seed=i + 5, k=k, cup=0.25, ridge=0.022, vein=6, ns=44, nt=21, solid=0.05)
        R = frame(ax)
        for j in range(7):                         # 가운데 작은 머리꽃 일곱
            a = 2 * np.pi * j / 6
            o = A(0, 0, 0.12) if j == 6 else A(0.21 * np.cos(a), 0.21 * np.sin(a), 0.08)
            ball("Hd%d%d" % (i, j), p + R @ o * k, 0.125 * k, fz, 16, noise=0.10, seed=j)
            ball("He%d%d" % (i, j), p + R @ (o + A(0, 0, 0.10)) * k, 0.045 * k, g.eye, 8)
    bow("Bow", A(0.02, -0.52, 0.80), 0.50, red("Bow"), tails=((-0.45, -0.70), (0.55, -0.60)))
