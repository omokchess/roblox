# -*- coding: utf-8 -*-
"""석공의 맹세 — 돌에 새기던 표식(별)을 눌러 새긴 큼직한 인장 반지"""
from workshop import *


def build():
    look(el=16, az=-16, side=0.60, fill=0.95)
    br, b2 = brass("Br", 0.82, axis=(0, 1, 0.2), crease=False), brass("B2", 0.45, axis=(0, 0, 1))
    n = A(0, -1, 0)
    c = A(0, 0, 1.20)
    # 고리: 위로 갈수록 넓고 두껍다
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)[:, None]
    up = (0.5 + 0.5 * np.sin(a)) ** 2.2
    w = 0.23 + 0.09 * up                           # 반폭(y)
    th = 0.095 + 0.10 * up
    R0 = 1.02
    cs, sn = np.cos(t), np.sin(t)
    P = np.stack([(R0 + th * np.sign(cs) * np.abs(cs) ** 0.7) * np.cos(a), w * np.sign(sn) * np.abs(sn) ** 0.7 + 0 * a, (R0 + th * np.sign(cs) * np.abs(cs) ** 0.7) * np.sin(a)], -1) + c
    grid("Rg", P, br, cu=True, cv=True, hd="v")
    # 도장판: 둥근 네모, 별이 파였다. 보는 쪽으로 기울여 얹었다
    M = np.stack([A(1, 0, 0), unit(A(0, 0.80, 0.60)), unit(A(0, -0.60, 0.80))], 1)
    o = c + A(0, -0.04, 1.42)
    lathe("Nk", [(0.34, -0.42), (0.50, -0.26), (0.74, -0.08), (0.80, 0.0)], br, n=90, at=o, R=M)
    lathe("Pl", [(0.80, -0.02), (0.92, 0.02), (0.94, 0.10), (0.90, 0.18), (0.76, 0.19)], br, n=140, at=o, R=M)
    cutout("Pf", oval((0, 0), 0.80, n=90), 0.04, mat("Pf", 0.96, 0.6, axis=(1, 0.3, 0), sep=1.15, crease=False), M, o + M @ A(0, 0, 0.10), r=0.005, vox=0.014)
    flat_star("St", o + M @ A(0, 0, 0.15), 0.60, red("St", hd=False, axis=(1, 0, 0)), M, half=0.035)
    hoop("Bz", o + M @ A(0, 0, 0.19), M, 0.83, 0.040, b2, 90)
    for i in range(24):
        g = 2 * np.pi * i / 24
        ball("Bd%d" % i, o + M @ A(0.94 * np.cos(g), 0.94 * np.sin(g), 0.08), 0.050, br, 10)
    # 어깨의 새김
    for s in (-1, 1):
        for k in range(3):
            g = np.radians(90 + s * (42 + 12 * k))
            q = c + A((R0 + 0.20 - 0.02 * k) * np.cos(g), -0.20, (R0 + 0.20 - 0.02 * k) * np.sin(g))
            ball("Sh%d%d" % (s, k), q, 0.085 - 0.014 * k, b2, 12)

    def draw(B):
        for q, r in ((A(-1.45, 0, 2.75), 40), (A(1.42, 0, 3.05), 30), (A(1.62, 0, 1.75), 26)):
            pen_star(B, q, r, 7)
    room((-1.6, 0, 2.8), (1.75, 0, 1.8), (1.4, 0, 3.2))
    return marks(draw)
