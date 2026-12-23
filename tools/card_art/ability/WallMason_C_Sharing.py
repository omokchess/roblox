# -*- coding: utf-8 -*-
"""나눔 — 양 끝 바구니에 똑같이 돌을 나눠 담은 멜대"""
from workshop import *


def build():
    look(el=10, side=0.74, fill=0.86)
    oak, st = wood("Oak", 0.60, hd=True), stone(tone=0.94)
    wk = [mat("Wk%d" % i, t, 0.8, hd=True, sep=0.75, crease=False, line=0.8) for i, t in enumerate((0.66, 0.34))]
    hemp, rd = mat("Hp", 0.80, 0.8, hd=True, line=0.8), red()
    # 가운데 세운 받침 말뚝과 휘청 휜 멜대
    shaft("Ps", [(0.001, 0), (0.42, 0), (0.44, 0.06), (0.40, 0.14), (0.14, 0.20), (0.095, 0.40), (0.085, 1.9), (0.10, 2.42), (0.001, 2.44)], wood("Ps", 0.42, hd=True), n=40, smooth=0)
    for s in (-1, 1):
        tube("Fk%d" % s, spline([(0, 0, 2.36), (s * 0.12, 0, 2.46), (s * 0.17, 0, 2.66)], 14), 0.055, oak, n=10)
    x = np.linspace(-1.62, 1.62, 80)
    P = np.stack([x, 0 * x, 2.56 - 0.16 * (np.abs(x) / 1.62) ** 2.2], -1)
    tube("Yk", P, 0.105 - 0.035 * (np.abs(x) / 1.62) ** 2, oak, n=16, flat=0.8)
    tube("Rd", coil(toward(A(1, 0, 0)), A(0, 0, 2.56), 0.115, -0.20, 0.20, 6), 0.036, rd, n=8)
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    for s in (-1, 1):
        c = A(s * 1.42, 0, 0.42)
        top = A(s * 1.42, 0, 2.43)
        n = 18
        for j in range(7):
            t = j / 6
            r = 0.44 + 0.18 * t + 0.026 * np.cos(a * n / 2 + np.pi * j)
            tube("W%d%d" % (s, j), np.stack([r * np.cos(a), r * np.sin(a), 0 * a + 0.04 + 0.085 * j], -1) + c, 0.050, wk[j in (3,)], closed=True, n=8)
        t = np.linspace(0, 2 * np.pi, 100)
        rope("Rm%d" % s, np.stack([0.645 * np.cos(t), 0.645 * np.sin(t), 0 * t + 0.62], -1) + c, 0.062, wk[0])
        lathe("Bt%d" % s, [(0.001, 0.0), (0.42, 0.0), (0.44, 0.06), (0.001, 0.06)], wk[1], n=50, at=c)
        for i in range(3):
            g = np.radians(-90 + 120 * i + 60)
            e = c + A(0.63 * np.cos(g), 0.63 * np.sin(g), 0.62)
            tube("Ln%d%d" % (s, i), np.array([e, (e + top) / 2, top + A(0, 0, 0.06)]), 0.028, hemp, n=8)
        ball("Kn%d" % s, top + A(0, -0.02, 0.10), 0.10, rd if s < 0 else red("K2"), 12)
        for i, (px_, py, pz, r) in enumerate(((-0.24, -0.16, 0.66, 0.27), (0.24, -0.12, 0.66, 0.26), (0.0, 0.20, 0.70, 0.28), (0.02, -0.06, 0.94, 0.25))):
            rock("St%d%d" % (s, i), c + A(px_, py, pz), r * 1.35, st, 40 + i, cuts=14, sq=(1, 0.95, 0.82))
