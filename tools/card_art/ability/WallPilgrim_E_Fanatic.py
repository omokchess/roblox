# -*- coding: utf-8 -*-
"""광신도 — 층층이 빽빽하게 켜 놓은 봉헌 촛대. 많이 켤수록 밝고, 많이 켤수록 뜨겁다"""
from workshop import *


def build():
    look(el=9, az=-10, side=0.68, fill=0.95)
    ir, wax = iron("Ir", 0.22), mat("Wx", 0.98, 0.8, axis=(0, 0, 1), sep=1.1, crease=False)
    rw = red("Rw", hd=False, axis=(0, 0, 1), tone=0.55)
    fl = mat("Fl", 1.0, 0.9, hatch=False, glow=0.7)
    wk = black("Wk")
    W = 1.55
    rows = ((0, -0.75, 0.75, 8), (1, -0.25, 1.22, 7), (2, 0.25, 1.70, 6), (3, 0.70, 2.16, 5))
    rng = np.random.default_rng(12)
    for j, y, z, n in rows:                        # 계단처럼 오르는 네 단
        w = W - 0.10 * j
        board("Sh%d" % j, (2 * w, 0.36, 0.05), ir, at=(0, y, z), grain=0)
        tube("Rl%d" % j, np.array([(-w, y - 0.19, z + 0.15), (w, y - 0.19, z + 0.15)]), 0.024, ir, n=8)
        for i in range(n):
            x = -w + 0.18 + (2 * w - 0.36) * i / (n - 1)
            tube("Pt%d%d" % (j, i), np.array([(x, y - 0.19, z), (x, y - 0.19, z + 0.15)]), 0.018, ir, n=6)
            lathe("Cu%d%d" % (j, i), [(0.001, 0.02), (0.13, 0.03), (0.15, 0.10)], ir, n=24, at=(x, y, z))
            h = 0.30 + 0.16 * rng.uniform()
            candle("C%d%d" % (j, i), (x, y, z + 0.06), h, 0.082, rw if (j, i) in ((0, 1), (0, 6), (1, 4), (2, 1), (3, 3)) else wax, fl, k=0.62, wick=wk)
    for s in (-1, 1):                              # 옆틀: 비스듬한 다리와 소용돌이 장식
        tube("Lg%d" % s, np.array([(s * W, -0.80, 0), (s * W, -0.80, 0.75), (s * (W - 0.3), 0.72, 2.16)]), 0.045, ir, n=10)
        tube("Lb%d" % s, np.array([(s * (W - 0.3), 0.75, 0), (s * (W - 0.3), 0.75, 2.2)]), 0.045, ir, n=10)
        t = np.linspace(0, 2.4 * np.pi, 60)
        r = 0.26 * (1 - t / 9.5)
        tube("Sc%d" % s, np.stack([s * (W - 0.32 + r * np.cos(t)), 0 * t - 0.80, 0.42 + r * np.sin(t)], -1), 0.030, ir, n=8)
    tube("Fb", np.array([(-W, -0.80, 0.14), (W, -0.80, 0.14)]), 0.036, ir, n=8)
    t = np.linspace(0, 1, 40)
    tube("Ar", np.stack([(t * 2 - 1) * 0.92, 0 * t - 0.80, 0.14 + 0.44 * np.sin(np.pi * t)], -1), 0.030, ir, n=8)

    def draw(B):
        c = A(0, 0.70, 2.7)
        for a in (30, 50, 70, 90, 110, 130, 150):
            u = A(np.cos(np.radians(a)) * 1.5, 0, np.sin(np.radians(a)) * 0.55)
            pen(B, [c + u * 0.95 + A(0, 0, 0.22), c + u * 1.30 + A(0, 0, 0.30)], (9, 1), 8)
    room((0, 0.7, 3.75))
    return marks(draw)
