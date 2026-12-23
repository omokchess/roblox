# -*- coding: utf-8 -*-
"""성흔 — 돌테에 끼운 둥근 장미창. 가운데와 꽃잎 끝의 붉은 유리가 새겨진 표시처럼 빛난다"""
from workshop import *


def build():
    look(el=4, az=-12, side=0.68, fill=0.96, ground=False)
    st, ld = stone(tone=0.92), mat("Ld", 0.20, 0.5, 0.4, axis=(0, 0, 1), sep=0.8)
    gl = [mat("Gl%d" % i, t, 0.3, 0.2, axis=ax, sep=0.95, crease=False) for i, (t, ax) in enumerate(((0.95, (1, 0, 0.4)), (0.55, (0.4, 0, 1)), (0.28, (1, 0, -0.6))))]
    rd = red("Rg", hd=False, axis=(1, 0, 0.6), tone=0.55)
    R0 = 1.62
    lathe("Rm", [(R0 - 0.30, -0.10), (R0 - 0.30, 0.14), (R0 - 0.20, 0.20), (R0 - 0.12, 0.20), (R0 - 0.06, 0.28), (R0 + 0.08, 0.28), (R0 + 0.12, 0.20), (R0 + 0.12, -0.10), (R0 - 0.30, -0.10)], st, n=200, R=STAND, smooth=False)
    n = 24
    for i in range(n):                             # 테를 두른 돌 이음
        g = 2 * np.pi * i / n
        u = A(np.cos(g), 0, np.sin(g))
        tube("Jt%d" % i, np.array([u * (R0 - 0.04) + A(0, -0.285, 0), u * (R0 + 0.07) + A(0, -0.285, 0)]), 0.014, black("Jt%d" % i), n=5)
    lathe("Bk", [(0.001, -0.02), (1.36, -0.02)], gl[2], n=120, R=STAND)
    # 꽃잎 여덟: 납테를 두른 유리, 끝에 붉은 동그라미
    for i in range(8):
        g = 45 * i + 22.5
        M = STAND @ rot((0, 0, 1), g - 90)
        p = np.vstack([[(-0.10, 0.34), (0.10, 0.34)], oval((0, 0.84), 0.265, 0.265, 26, -8, 188)])
        cutout("Pt%d" % i, p, 0.025, gl[i % 2], M, A(0, -0.05, 0), r=0.004, vox=0.012)
        q = np.vstack([p, p[:1]])
        tube("Pl%d" % i, np.stack([q[:, 0], q[:, 1], 0 * q[:, 0] + 0.09], -1) @ M.T, 0.045, st, n=8)
        M2 = STAND @ rot((0, 0, 1), g - 67.5)
        c = M2 @ A(0, 1.13, 0.05)
        lathe("Rd%d" % i, [(0.001, 0.02), (0.15, 0.02)], rd, n=40, at=c, R=STAND)
        hoop("Rh%d" % i, c + A(0, -0.03, 0), STAND, 0.155, 0.040, st, 40)
    lathe("Cn", [(0.001, 0.08), (0.30, 0.08)], gl[0], n=60, R=STAND)
    flat_star("Cs", A(0, -0.10, 0), 0.26, rd, half=0.02)
    hoop("Ch", A(0, -0.11, 0), STAND, 0.315, 0.055, st, 70)
