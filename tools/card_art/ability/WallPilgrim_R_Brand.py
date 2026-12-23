# -*- coding: utf-8 -*-
"""낙인 — 붉은 동그라미 표가 그려진 두꺼운 나무 문. 이 문은 이미 골라졌다"""
from workshop import *


def build():
    look(el=6, az=-17, side=0.58, fill=0.96)
    st, oak, dk = stone(tone=0.90), mat("Oak", 0.66, 0.85, axis=(1, 0.1, 0.05), sep=0.95), iron("Ir", 0.20)
    rd = red(hd=False, axis=(1, 0, 0.3), tone=0.45)
    zs, hw = 1.72, 0.88
    # 돌 문틀(둥근 머리)
    n = 9
    for i in range(n):
        half = np.radians(90 / n) * 0.955
        t = np.linspace(np.pi / 2 - half, np.pi / 2 + half, 7)
        p = np.vstack([np.stack([(hw + 0.02) * np.cos(t), (hw + 0.02) * np.sin(t)], -1)[::-1], np.stack([1.24 * np.cos(t), 1.24 * np.sin(t)], -1)])
        cutout("V%d" % i, p, 0.24, st, rot((0, 1, 0), 90 - 180 / n * (i + 0.5)) @ STAND, (0, 0, zs), r=0.02, vox=0.013, disp=lambda V, s=i: 0.018 * fbm3(V + s * 3.1, 3, s, 3))
    for s in (-1, 1):
        for j in range(4):
            brick("J%d%d" % (s, j), (s * 1.075, 0, 0.16 + 0.43 * j + 0.06), (0.34 + 0.08 * (j % 2), 0.48, 0.42), st, 20 + j + 5 * s, chip=0.04)
    block("Sp", (0, -0.18, 0.05), (2.9, 1.0, 0.10), st, 7, margin=0.05)
    # 문짝: 널 다섯, 쇠띠 둘, 고리
    q = np.vstack([[(-hw, 0.10), (hw, 0.10)], oval((0, zs), hw, hw, 40, 0, 180)])

    def planks(V):
        g = np.abs(((V[:, 0] / 0.352 + 0.5) % 1) - 0.5) * 0.352
        return 0.030 * (1 - sstep(0.006, 0.026, g)) + 0.014 * np.abs(noise3(V * A(7, 0.7, 1), 1, 4)) ** 0.6
    cutout("Dr", q, 0.07, oak, STAND, (0, -0.02, 0), r=0.01, vox=0.0125, disp=planks)
    for z in (0.55, 2.05):
        cutout("Bn%g" % z, [(-hw + 0.02, -0.075), (0.42, -0.075), (0.60, -0.15), (0.68, 0.0), (0.60, 0.15), (0.42, 0.075), (-hw + 0.02, 0.075)], 0.022, dk, STAND, (0, -0.11, z), r=0.01, vox=0.010)
        for x in (-0.68, -0.30, 0.08):
            ball("Nb%g%g" % (z, x), (x, -0.135, z), 0.045, brass("Nb%g%g" % (z, x)), 8)
    hoop("Rn", (0.60, -0.17, 1.18), STAND, 0.115, 0.030, dk, 30)
    ball("Rk", (0.60, -0.13, 1.30), 0.06, dk, 10)
    # 붉은 표: 붓으로 한 번에 돌린 동그라미(널 위에 납작하게, 끝이 어긋난다)
    t = np.linspace(np.radians(70), np.radians(70 + 372), 140)
    r = 0.50 + 0.035 * np.sin(t * 2 + 1) - 0.02 * (t - t[0]) / 6
    C = np.stack([r * np.cos(t) - 0.10, 0 * t - 0.105, r * np.sin(t) + 1.32], -1)
    w = 0.075 * np.interp(np.linspace(0, 1, 140), [0, 0.05, 0.6, 1], [0.5, 1.15, 0.95, 0.35])
    N = np.stack([np.cos(t), 0 * t, np.sin(t)], -1)
    grid("Mk", C[:, None] + np.linspace(-1, 1, 7)[None, :, None] * w[:, None, None] * N[:, None], rd, solid=0.012)
