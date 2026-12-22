# -*- coding: utf-8 -*-
"""베어 넘기기 — 받침돌 둘 위에 포개 놓은 기와 여섯 장이 위에서부터 차례로 쪼개진다(도장의 기와 격파)"""
import numpy as np
from carve import brick, sdf
from lib import mat, rock, rot
from props import A, look, marks, pen, red, strip


def build():
    look(el=13, side=0.72, fill=0.90)
    tile = mat("Tile", 0.40, 0.7, axis=(1, 0.15, 0.2), sep=0.92)
    st = mat("Stone", 0.74, 0.95, axis=(0.25, 0.9, 0.55))
    for s in (-1, 1):
        brick("Bl%d" % s, (s * 1.35, 0, 0.42), (0.62, 1.35, 0.84), st, 5 + s, chip=0.10)
    n, th = 6, 0.17
    for i in range(n):                            # i 0 = 맨 아래. 위로 갈수록 깊게 꺾였다
        k = (i + 0.4) / n
        z = 0.88 + i * (th + 0.075)
        for s in (-1, 1):
            g = s * 17 * k
            R = rot((0, 1, 0), g)
            piv = A(s * 1.62, 0, z)
            def f(P, s=s, i=i):
                x, y, zz = P.T
                arch = 0.07 * (1 - (y / 0.62) ** 2)
                d = np.maximum(np.maximum(np.abs(y) - 0.62, np.abs(zz - arch) - th / 2), np.maximum(-s * x - 0.0, s * x - 1.62))
                j = 0.07 * np.sin(y * 13 + i * 2.1) + 0.05 * np.sin(y * 29 + i) + 0.04 * np.sin(zz * 30)
                return np.maximum(d, 0.05 + j - s * x)                         # 들쭉날쭉한 깨진 면
            lo, hi = (A(-1.7, -0.7, -0.15), A(0.1, 0.7, 0.22)) if s < 0 else (A(-0.1, -0.7, -0.15), A(1.7, 0.7, 0.22))
            sdf("T%d%d" % (i, s), f, lo, hi, 0.016, tile, R=R, at=piv - R @ A(s * 1.62, 0, 0))
    ch = mat("Chip", 0.55, 0.8, axis=(0.3, 0.4, 1), sep=0.8)
    for i, (x, y, z, r) in enumerate(((-0.10, -0.75, 0.10, 0.17), (0.32, -0.9, 0.09, 0.13), (-0.42, -0.6, 0.08, 0.12), (0.15, -0.3, 0.12, 0.16), (-0.30, -0.3, 2.95, 0.13), (0.36, -0.3, 3.08, 0.15), (0.05, -0.3, 3.32, 0.10))):
        rock("Ch%d" % i, (x, y, z), r, ch, 20 + i)
    for s in (-1, 1):                              # 받침돌을 두른 붉은 천 띠
        strip("Bd%d" % s, [(s * 1.35 - 0.33, -0.70, 0.42), (s * 1.35, -0.72, 0.40), (s * 1.35 + 0.33, -0.70, 0.42)], (0, 0, 1), 0.10, red("Red%d" % s))

    def draw(B):
        for x, z0, z1, w in ((0.0, 3.55, 4.25, 11), (-0.24, 3.45, 3.95, 7), (0.24, 3.50, 4.0, 7)):
            pen(B, [(x, -0.2, z1), (x, -0.2, (z0 + z1) / 2), (x, -0.2, z0)], (1, w, w))
    from props import room
    room((0, -0.2, 4.2))
    return marks(draw)
