# -*- coding: utf-8 -*-
"""만가 — 화환을 걸고 등불을 놓은 이름 없는 묘비"""
from workshop import *


def build():
    look(el=9, az=-14, side=0.62, fill=0.95)
    st, st2 = stone("St", 0.80, axis=(0.2, 0.3, 1)), stone("S2", 0.60)
    lf, dk = mat("Lf", 0.34, 0.6, hd=True, sep=0.8, crease=False), iron("Dk", 0.22)
    fl, wx = mat("Fire", 1.0, 0.6, hatch=False, glow=2.0, line=0.8), mat("Wx", 0.95, 0.7)
    poly = np.vstack([[(-0.88, 0), (0.88, 0), (0.88, 1.72)], oval((0, 1.72), 0.88, 0.80, 40, 0, 180)[1:-1], [(-0.88, 1.72)]])
    inner = np.vstack([[(-0.70, 0.16), (0.70, 0.16), (0.70, 1.70)], oval((0, 1.70), 0.70, 0.63, 36, 0, 180)[1:-1], [(-0.70, 1.70)]])
    P2 = lambda P: P[:, :2]
    def carve_(P, d):
        i = poly2(P2(P), inner)
        return np.maximum(d, -np.maximum(np.abs(i) - 0.022, 0.13 - P[:, 2]))                # 안쪽 홈줄
    cutout("Hs", poly, 0.17, st, STAND, (0, 0, 0.30), r=0.05, vox=0.015, extra=carve_, disp=lambda V: 0.012 * fbm3(V, 3.0, 4, 3))
    brick("Bs", (0, 0, 0.17), (2.25, 0.86, 0.34), st2, 8, chip=0.08, r=0.03)
    # 화환: 잎을 엮은 고리와 붉은 리본
    c = A(0, -0.28, 1.62)
    rng = np.random.default_rng(3)
    n = 34
    for i in range(n):
        a = 2 * np.pi * i / n
        e, t = A(np.cos(a), 0, np.sin(a)), A(-np.sin(a), 0, np.cos(a))
        for q in (-1, 0, 1):
            p = c + e * (0.46 + 0.02 * q)
            v = unit(t * 1.0 + e * q * 0.95 + A(0, -0.35 if q == 0 else -0.05, 0))
            strip("L%d_%d" % (i, q), [p, p + v * 0.14 + A(0, -0.04, 0), p + v * 0.28], np.cross(v, A(0.1, -1, 0)), [0.02, 0.066, 0.004], lf, n=12, solid=0.010)
    bow("Bw", c + A(0, -0.12, -0.46), 0.50, red(), tails=((-0.40, -0.90), (0.42, -0.86)))
    # 놓인 등불
    q = A(1.02, -0.62, 0)
    lathe("Lb", [(0.001, 0), (0.26, 0), (0.27, 0.06), (0.20, 0.10), (0.001, 0.11)], dk, n=40, at=q)
    lathe("Lt", [(0.24, 0.66), (0.26, 0.69), (0.12, 0.84), (0.06, 0.88), (0.001, 0.90)], dk, n=40, at=q)
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2 + 0.2
        tube("Lp%d" % k, np.array([q + A(0.20 * np.cos(a), 0.20 * np.sin(a), 0.08), q + A(0.21 * np.cos(a), 0.21 * np.sin(a), 0.68)]), 0.022, dk, n=8)
    hoop("Lh", q + A(0, 0, 0.98), STAND, 0.10, 0.022, dk, 30)
    lathe("Cd", [(0.001, 0.10), (0.085, 0.10), (0.085, 0.30), (0.001, 0.30)], wx, n=24, at=q)
    flame("Fm", q + A(0, 0, 0.32), 0.27, 0.065, fl)
    tuft = lambda x, y, s: [tube("G%g%d" % (x, k), spline([(x, y, 0), (x + 0.04 * k, y, 0.13 * s), (x + 0.10 * k, y, 0.24 * s - 0.02 * abs(k))], 10), np.linspace(0.022, 0.004, 10), lf, n=6) for k in (-2, -1, 0, 1, 2)]
    tuft(-1.18, -0.50, 1.2)
    tuft(-0.72, -0.62, 0.9)

    def draw(B):
        o = q + A(0, 0, 0.42)
        for g, w in ((8, 8), (38, 7), (-20, 7)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [o + u * 0.36, o + u * 0.58], (w, 1), 8)
    return marks(draw)
