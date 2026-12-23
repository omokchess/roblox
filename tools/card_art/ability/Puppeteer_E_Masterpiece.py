# -*- coding: utf-8 -*-
"""단 하나의 걸작 — 금 그물과 보석을 두른 장식 알, 받침 위에 단 하나"""
from workshop import *


def build():
    look(el=9, side=0.62, fill=0.94)
    en = mat("Enamel", 0.62, 0.35, 0.2, axis=(0.1, 0.2, 1), sep=1.0, crease=False)
    br, dk = brass("Br", 0.82), brass("Dk", 0.42)
    rd = red(hd=False)
    gem = mat("Gem", 1.0, 0.2, hatch=False, glow=0.8, line=0.8)
    E = 1.45                                       # 알 가운데 높이까지의 받침
    prof = [(0.001, 0), (0.38, 0.08), (0.68, 0.36), (0.83, 0.78), (0.82, 1.20), (0.68, 1.64), (0.44, 1.98), (0.20, 2.14), (0.001, 2.18)]
    lathe("Egg", prof, en, n=140, at=(0, 0, 0.92), smooth_prof=90)
    q = spline(np.array([(r, z, 0) for r, z in prof]), 200)
    rad = lambda z: np.interp(z, q[:, 1], q[:, 0])
    for s in (-1, 1):                              # 엇갈린 금 그물
        for k in range(10):
            z = np.linspace(0.14, 2.02, 70)
            a = 2 * np.pi * k / 10 + s * (z - 1.0) * 1.25
            tube("Nt%d%d" % (s, k), np.stack([rad(z) * 1.01 * np.cos(a), rad(z) * 1.01 * np.sin(a), z + 0.92], -1), 0.024, br, n=8)
    for z in (0.62, 1.38):
        for s in (-1, 1):
            hoop("Rg%g%d" % (z, s), (0, 0, 0.92 + z + s * 0.085), FLAT, rad(z + s * 0.085) + 0.015, 0.034, br, 120)
        lathe("Bd%g" % z, [(rad(z - 0.08) + 0.008, z - 0.08), (rad(z) + 0.022, z), (rad(z + 0.08) + 0.008, z + 0.08)], rd if z < 1 else en, n=120, at=(0, 0, 0.92))
        for k in range(12):
            a = 2 * np.pi * (k + 0.5) / 12
            ball("G%g%d" % (z, k), A(np.cos(a), np.sin(a), 0) * (rad(z) + 0.03) + A(0, 0, 0.92 + z), 0.058, gem, 12)
    # 꼭대기 작은 관
    lathe("Cr", [(0.20, 3.02), (0.25, 3.04), (0.25, 3.12), (0.20, 3.14)], br, n=60)
    for k in range(6):
        a = 2 * np.pi * k / 6
        ball("Cb%d" % k, A(0.23 * np.cos(a), 0.23 * np.sin(a), 3.21), 0.065, br, 12)
    ball("Tp", (0, 0, 3.32), 0.13, red("Tp", hd=False, axis=(1, 0, 0)), 18)
    # 휜 다리 셋과 둥근 받침
    lathe("Cup", [(0.22, 0.74), (0.50, 0.90), (0.62, 1.10), (0.66, 1.12), (0.60, 0.98), (0.30, 0.80), (0.22, 0.74)], br, n=90)
    shaft("St", [(0.001, 0), (0.78, 0), (0.80, 0.06), (0.66, 0.16), (0.30, 0.22), (0.16, 0.34), (0.22, 0.44), (0.12, 0.54), (0.16, 0.68), (0.30, 0.80), (0.001, 0.82)], dk, n=90, smooth=0)
    for k in range(3):
        a = np.radians(-90 + 120 * k)
        e = A(np.cos(a), np.sin(a), 0)
        tube("Lg%d" % k, spline([e * 0.60 + A(0, 0, 1.0), e * 0.80 + A(0, 0, 0.72), e * 0.55 + A(0, 0, 0.40), e * 0.82 + A(0, 0, 0.10)], 30), 0.045, br, n=10)

    c = A(0, 0, 2.0)
    room(c + A(-1.75, 0, 0), c + A(1.75, 0, 0))

    def draw(B):
        for g, r0, r1, w in ((20, 1.25, 1.65, 9), (42, 1.30, 1.62, 7), (160, 1.25, 1.65, 9), (138, 1.30, 1.62, 7), (0, 1.12, 1.40, 6), (180, 1.12, 1.40, 6)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [c + u * r0, c + u * (r0 + r1) / 2, c + u * r1], (w, w, 1))
    return marks(draw)
