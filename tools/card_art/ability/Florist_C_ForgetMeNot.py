# -*- coding: utf-8 -*-
"""물망초 — 레이스 종이에 싼 작은 꽃다발과 붉은 리본. 싸움에 나서는 이에게 건네는 다발"""
import numpy as np
from bloom import flower
from greenery import field, fib, greens, leaf, stem
from lib import ball, grid, mat, tube, unit
from props import A, basis, bow, paper, red


def build():
    field(el=8, side=0.66, fill=0.95)
    g = greens()
    ax = unit(A(0.0, -0.80, 0.62))
    R = basis(ax, A(1, 0, 0))
    C = A(0, 0, 0.6)
    # 레이스 종이: 주름진 원뿔, 물결 가장자리에 구멍
    pp = paper("Lace", 0.95, axis=(1, 0.1, 0.1), sep=1.2, hd=True)
    a = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    q = np.linspace(0.12, 1, 90)[:, None]
    n = 18
    r = 1.62 * q * (1 + 0.045 * np.abs(np.cos(a * n / 2)) * (q > 0.8) * (q - 0.8) * 5)
    z = -0.62 + 0.62 * q ** 0.8 + 0.055 * np.sin(a * n) * q
    hole = np.zeros((90, 720), bool)
    am = (a * n / (2 * np.pi)) % 1
    for q0, w, h, sh in ((0.90, 0.24, 0.030, 0.0), (0.80, 0.13, 0.022, 0.5)):
        hole |= ((np.abs((am + sh) % 1 - 0.5) / w) ** 2 + ((q - q0) / h) ** 2) < 1
    grid("Lace", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) @ R.T + C, pp, cu=True, hd="v", keep=~hole, solid=0.015)
    # 꽃: 다섯 잎 잔꽃을 둥글게 쌓았다
    LN = [(0.04, 0.0), (0.14, 0.05), (0.27, 0.06), (0.36, 0.03)]
    k = 0
    for ring, (m, rr, h, s) in enumerate(((1, 0.0, 0.86, 1.0), (6, 0.42, 0.78, 1.0), (12, 0.80, 0.54, 0.98), (15, 1.10, 0.20, 0.92))):
        for i in range(m):
            w = 2 * np.pi * (i + 0.5 * (ring % 2)) / m + 0.12 * np.sin(i * 5 + ring)
            d = A(np.cos(w), np.sin(w), 0)
            p = C + R @ (d * rr + A(0, 0, h - 0.30 + 0.06 * np.sin(i * 2.7)))
            o = unit(R @ (d * rr * 0.9 + A(0, 0, 0.95)))
            flower("F%d_" % k, p, o, 5, LN, [0.05, 0.125, 0.175, 0.15, 0.09], g.g if (k * 5) % 4 == 0 else g.w, phase=k * 31, jit=0.4, seed=k, k=s * 0.86, cup=-0.18, blunt=0.25, ridge=0.010, ns=24, nt=15)
            ball("E%d" % k, p + o * 0.045, 0.062, g.eye, 10)
            ball("D%d" % k, p + o * 0.095, 0.028, g.dot, 8)
            k += 1
    ball("Core", C - ax * 0.42, 0.98, mat("Core", 0.05, 1.0, axis=(0, 0, 1)), 30)
    for i in range(11):                            # 가장자리의 잎
        w = 2 * np.pi * (i + 0.3) / 11
        d = R @ A(np.cos(w), np.sin(w), 0)
        leaf("Lf%d" % i, [C + d * 0.85, C + d * 1.15 + ax * 0.10, C + d * 1.42 + ax * 0.02], ax, [0.08, 0.13, 0.10, 0.006], g.lf, g.mid, ns=30, nt=15)
    # 자루: 줄기 묶음에 붉은 끈을 감고 나비매듭
    D = unit(A(0.0, 0.18, -1))
    for i in range(9):
        o = A(0.09 * np.cos(i * 2.4), 0.06 * np.sin(i * 2.4), 0) * (1 if i else 0)
        tube("Sm%d" % i, np.array([C + o, C + D * 1.0 + o, C + D * (1.98 + 0.07 * (i % 3)) + o * 2.4]), 0.050, g.st, n=10)
    b = C + D * 1.12 + A(0, -0.02, 0)
    tube("Wr", np.linspace(b - D * 0.12, b + D * 0.20, 6), 0.185, red("Wr"), n=24)
    bow("Bow", b + A(0, -0.24, 0), 0.95, red("Bow"), tails=((-0.62, -0.85), (0.70, -0.75)))
