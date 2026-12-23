# -*- coding: utf-8 -*-
"""같은 돌 — 한 돌에서 떼어 만든 위짝과 아래짝, 서로 꼭 맞는 맷돌 한 쌍"""
from workshop import *


def build():
    look(el=21, az=-10, side=0.70, fill=0.93)
    m, dk, oak = stone(tone=0.88), stone("Dk", 0.70), wood("Oak", 0.45, axis=(0.1, 0.1, 1))
    def rough_(k):
        return lambda V: scoops(V, 0.16, 0.030, k) + 0.012 * fbm3(V, 4, k, 3)

    def ring(h, r, hole, ecc=None):
        def f(P):
            x, y, z = P.T
            s = np.hypot(x, y)
            d = np.maximum(s - r, np.abs(z - h / 2) - h / 2)
            d = smax(d, -(np.maximum(s - r * 0.80, h - 0.09 - z)), 0.03)
            if hole:
                d = np.maximum(d, 0.17 - np.hypot(x - ecc, y))
            return d
        return f
    # 아래짝과 넓은 전, 주둥이
    def base(P):
        x, y, z = P.T
        s = np.hypot(x, y)
        d = np.maximum(s - 1.62, np.abs(z - 0.20) - 0.20)
        d = np.minimum(d, box(P, A(0.40, 0.26, 0.17), 0.03, at=(1.72, -0.55, 0.20)))
        d = np.maximum(d, -np.maximum(np.abs(s - 1.33) - 0.16, 0.24 - z))
        d = np.maximum(d, -np.maximum(np.maximum(np.abs(y + 0.55) - 0.11, 0.24 - z), 1.25 - x))
        return d
    sdf("Bs", base, A(-1.7, -1.7, 0), A(2.2, 1.7, 0.5), 0.018, dk, disp=rough_(3))
    sdf("Lo", ring(0.44, 1.13, False), A(-1.2, -1.2, -0.05), A(1.2, 1.2, 0.5), 0.016, m, disp=rough_(5), at=(0, 0, 0.36))
    sdf("Up", ring(0.52, 1.13, True, 0.42), A(-1.2, -1.2, -0.05), A(1.2, 1.2, 0.6), 0.016, m, disp=rough_(8), at=(0, 0, 0.82))
    ball("In", (0.42, 0, 1.10), 0.17, black("In"), 14, sq=(1, 1, 0.3))
    # 맷손: 옆구리에 끼운 굽은 나무, 붉은 끈
    p = spline([(-0.98, -0.42, 1.02), (-1.38, -0.60, 1.04), (-1.55, -0.68, 1.22), (-1.56, -0.68, 1.75), (-1.55, -0.68, 2.0)], 60)
    tube("Hd", p, np.interp(np.linspace(0, 1, 60), [0, 0.4, 0.7, 1], [0.085, 0.10, 0.085, 0.11]), oak, n=14)
    tube("Rd", coil(np.eye(3), A(-1.56, -0.68, 0), 0.095, 1.42, 1.66, 5), 0.035, red(), n=8)
    rubble("Gr", ((0.36, -0.10, 1.32, 0.06), (0.50, 0.08, 1.30, 0.06), (0.42, 0.0, 1.38, 0.06)), mat("Gr", 0.98, 0.9), 5)

    def draw(B):
        arcs(B, A(0, 0, 1.55), A(1, 0, 0), A(0, 1, 0), [(1.18, 215, 325, 9), (1.45, 335, 385, 8)])
        a = np.radians(325)
        head(B, A(1.18 * np.cos(a - 0.2), 1.18 * np.sin(a - 0.2), 1.55), A(1.18 * np.cos(a), 1.18 * np.sin(a), 1.55), 24, 9)
    return marks(lambda B: None)
