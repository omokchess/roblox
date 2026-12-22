# -*- coding: utf-8 -*-
"""세 수의 원 — 차례로 맞물려 도는 톱니바퀴 셋. 마지막 하나에 붉은 테"""
import numpy as np
from lib import lathe
from props import cog, marks, arcs, red, iron, STAND, look, cutout, A


def build():
    look(el=6, az=-10, side=0.66, fill=0.92, ground=False)
    ms = [iron("G0", 0.62, axis=(0.2, 1, 0.3)), iron("G1", 0.40, axis=(0.2, 1, 0.3)), iron("G2", 0.86, axis=(0.2, 1, 0.3))]
    pin = iron("Pin", 0.22, axis=(0, 1, 0))
    N, k = (18, 13, 10), 0.158
    r = [n * k / 2 for n in N]
    c0 = A(-0.85, 0)
    t1, t2 = np.radians(38), np.radians(-62)
    c1 = c0 + (r[0] + r[1]) * A(np.cos(t1), np.sin(t1))
    c2 = c1 + (r[1] + r[2]) * A(np.cos(t2), np.sin(t2))
    p1 = t1 + np.pi + np.pi / N[1]
    dl = ((t2 - p1) / (2 * np.pi / N[1])) % 1
    ph = (t1, p1, t2 + np.pi + (dl + 0.5) * 2 * np.pi / N[2])
    for i, (c, n) in enumerate(zip((c0, c1, c2), N)):
        spoke = []
        m = (5, 4, 0)[i]
        for j in range(m):                         # 살 사이 구멍
            a = 2 * np.pi * (j + 0.15) / m
            b0, b1, ri, ro = a + 0.24, a + 2 * np.pi / m - 0.24, r[i] * 0.36, r[i] * 0.74
            s = np.linspace(b0, b1, 10)
            s2 = np.linspace(b0 + 0.18, b1 - 0.18, 6)
            spoke.append(np.vstack([np.stack([ro * np.cos(s), ro * np.sin(s)], -1), np.stack([ri * np.cos(s2), ri * np.sin(s2)], -1)[::-1]]))
        at = A(c[0], 0, c[1])
        cutout("Gear%d" % i, cog(r[i], n, 0.115, ph[i]), 0.14, ms[i], STAND, at=at, r=0.02, holes=spoke, vox=0.0125)
        lathe("Hub%d" % i, [(0.001, 0.30), (0.12, 0.30), (0.14, 0.26), (0.14, 0.18), (0.25, 0.17), (0.27, 0.12)], pin, n=50, at=at, R=STAND)
    lathe("Rd", [(r[2] * 0.52, 0.13), (r[2] * 0.52, 0.18), (r[2] * 0.72, 0.18), (r[2] * 0.72, 0.13)], red(hd=False, axis=(0, 1, 0)), n=80, at=A(c2[0], 0, c2[1]), R=STAND, smooth=False)

    def draw(B):
        arcs(B, A(c0[0], 0, c0[1]), A(1, 0, 0), A(0, 0, 1), [(r[0] + 0.32, 115, 175, 9)])
        arcs(B, A(c1[0], 0, c1[1]), A(1, 0, 0), A(0, 0, 1), [(r[1] + 0.32, 40, 100, 9)])
        arcs(B, A(c2[0], 0, c2[1]), A(1, 0, 0), A(0, 0, 1), [(r[2] + 0.32, -90, -20, 9)])
    return marks(draw)
