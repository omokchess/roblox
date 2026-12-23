# -*- coding: utf-8 -*-
"""앙갚음 — 돌을 먹이고 힘껏 당긴 새총. 당겨진 만큼 되돌려 준다"""
from workshop import *


def build():
    look(el=6, az=-16, side=0.68, fill=0.95, ground=False)
    oak = mat("Oak", 0.52, 0.8, hd=True, sep=0.9, crease=False)
    rub, lt = mat("Rub", 0.14, 0.6, hd=True, sep=0.7, crease=False), mat("Lt", 0.34, 0.7, axis=(0, 0, 1), sep=0.85)
    sv = lambda p, n=60: spline(p, n)
    kn = lambda n: 1 + 0.07 * np.sin(np.linspace(0, 17, n)) + 0.05 * np.sin(np.linspace(2, 39, n))
    tube("Hn", sv([(0, 0, -1.75), (0.04, 0, -1.0), (0.0, 0, -0.30), (0, 0, 0.05)]), np.interp(np.linspace(0, 1, 60), [0, 0.1, 1], [0.21, 0.20, 0.24]) * kn(60), oak, n=26)
    for s in (-1, 1):
        tube("Fk%d" % s, sv([(0, 0, -0.18), (s * 0.34, 0, 0.18), (s * 0.70, 0, 0.62), (s * 0.80, 0, 1.18), (s * 0.78, 0, 1.55)]), np.interp(np.linspace(0, 1, 60), [0, 1], [0.215, 0.165]) * kn(60), oak, n=24)
        lathe("Ct%d" % s, [(0.001, 0.012), (0.165, 0.0)], mat("Ct%d" % s, 0.95, 0.8, axis=(1, 0, 0)), n=40, at=(s * 0.78, 0, 1.56))
        for j in range(3):                         # 가지에 동여맨 붉은 끈
            hoop("Bn%d%d" % (s, j), (s * 0.80, 0, 1.18 + 0.075 * j), rot((0, 1, 0), 0), 0.185, 0.042, red("Bn%d%d" % (s, j)), 40)
    # 뒤로(오른쪽 앞으로) 당긴 고무줄과 가죽 주머니
    p = A(1.75, -1.35, 0.72)
    for s in (-1, 1):
        a = A(s * 0.80, -0.16, 1.27)
        e = p + A(-0.14, 0.10, 0.10 * s)
        strip("Rb%d" % s, [a, a * 0.5 + e * 0.5 + A(0, 0, -0.03), e], (0, 0, 1), [0.085, 0.060, 0.075], rub, n=60, solid=0.025)
    d = unit(p - A(0, 0, 1.25))
    R = toward(d, A(0, 0, 1))
    u, v = np.meshgrid(np.linspace(-1.25, 1.25, 40), np.linspace(-1, 1, 16))
    P = np.stack([0.26 * v * (1 - 0.35 * (np.abs(u) / 1.25) ** 2), 0.33 * np.sin(u), 0.33 * np.cos(u) - 0.10], -1)
    grid("Pc", P @ R.T + p, lt, hd="u", solid=-0.035)
    shard("St", p - d * 0.06 + A(-0.02, -0.02, 0.10), 0.27, stone("St", 0.9), 5, sq=(1, 1, 0.95))
    c = p + d * 0.32

    def draw(B):
        for k, (dx, dz, w) in enumerate(((0.10, 0.42, 8), (0.16, 0.12, 9), (0.14, -0.20, 8))):
            pen(B, [c + A(dx, -0.1, dz), c + A(dx + 0.30, -0.25, dz * 1.45 - 0.03)], (w, 1), 8)
        for s in (-1, 1):
            pen(B, [A(-1.15, 0, 1.25 + s * 0.12 + 0.05), A(-1.42, 0, 1.25 + s * 0.24 + 0.05)], (8, 1), 8)
    room(c + A(0.45, -0.3, 0.5), A(-1.4, 0, 1.5))
    return marks(draw)
