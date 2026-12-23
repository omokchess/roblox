# -*- coding: utf-8 -*-
"""약점 파괴 — 아치의 쐐기돌 하나가 빠져나온다. 그 돌만 치면 전부 무너진다"""
from workshop import *


def build():
    look(el=7, az=-12, side=0.68, fill=0.95)
    m, rb, b = stone(tone=0.88), red("Key", hd=False, axis=(0.3, 1, 0.3), tone=0.5), broke()
    c, r0, r1, D = A(0, 0, 1.18), 0.88, 1.52, 0.33
    n = 9
    w = 180 / n
    for i in range(n):
        g = w * (i + 0.5)
        half = np.radians(w / 2) * 0.955
        key = i == n // 2
        a0, a1 = np.pi / 2 - half, np.pi / 2 + half
        ro = r1 + (0.16 if key else 0)
        t = np.linspace(a0, a1, 8)
        poly = np.vstack([np.stack([r0 * np.cos(t), r0 * np.sin(t)], -1)[::-1], np.stack([ro * np.cos(t), ro * np.sin(t)], -1)])
        M = rot((0, 1, 0), 90 - g) @ STAND
        at = c + A(0, 0, 0)
        if key:
            at = at + A(0.02, -0.10, 0.46)
            M = rot((0, 1, 0), 7) @ STAND
        elif abs(i - n // 2) == 1:
            M = rot((0, 1, 0), (i - n // 2) * 1.5) @ M
        cutout("V%d" % i, poly, D + (0.05 if key else 0), rb if key else m, M, at, r=0.03, vox=0.0155, disp=lambda V, s=i: 0.022 * fbm3(V + s * 3.1, 2.4, s, 3))
    for s in (-1, 1):                              # 받치는 기둥 돌
        for j, (z, h, k) in enumerate(((0.92, 0.50, 0), (0.45, 0.42, 1), (0.12, 0.24, 2))):
            brick("P%d%d" % (s, j), (s * (r0 + r1) / 2, 0, z), ((0.64, 0.70, 0.94)[k], (0.66, 0.70, 0.86)[k], h - 0.015), m, 40 + j + s, chip=0.08)
    rubble("Rb", ((0.12, -0.35, 1.62, 0.12), (-0.14, -0.30, 1.38, 0.09), (0.16, -0.30, 1.05, 0.10), (-0.05, -0.35, 0.72, 0.07), (0.10, -0.55, 0.07, 0.13), (-0.30, -0.62, 0.06, 0.11), (0.42, -0.70, 0.05, 0.09)), (m, b), 60)

    def draw(B):
        for s in (-1, 1):
            for x, z, dx, dz, w_ in ((0.42, 3.10, 0.14, 0.22, 9), (0.55, 2.86, 0.26, 0.10, 8)):
                pen(B, [(s * x, 0, z), (s * (x + dx), 0, z + dz)], (w_, 1), 8)
        pen(B, [(0.0, -0.3, 3.46), (0.0, -0.3, 3.70)], (9, 1), 8)
    room((0, -0.3, 3.7))
    return marks(draw)
