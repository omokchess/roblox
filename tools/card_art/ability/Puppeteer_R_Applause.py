# -*- coding: utf-8 -*-
"""인형의 박수 — 막 터진 축포 종이통, 꼬불꼬불한 색테이프와 색종이가 쏟아진다"""
from workshop import *


def build():
    look(el=6, side=0.74, fill=0.94, ground=False)
    pp = mat("Cone", 0.95, 0.8, axis=(0, 0, 1), sep=1.0, crease=False)
    dk, rd = mat("Str", 0.22, 0.6, hd=True, sep=0.8, crease=False), red()
    wh = paper("Wh", 0.96, hd=True)
    d = unit(A(0.62, -0.22, 0.76))
    R = basis(d, A(0, -1, 0.2))
    o = A(-1.55, 0, 0.1)
    # 원뿔 통: 비스듬한 줄무늬
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)[None]
    for k, m in enumerate((dk, pp) * 4):
        t = np.linspace(k / 8, (k + 1) / 8, 8)[:, None] + 0.055 * a / np.pi * 0
        r = 0.05 + 0.62 * t
        grid("Cn%d" % k, np.stack([r * np.cos(a), r * np.sin(a), 1.75 * t + 0.12 * np.cos(a) * (0.2 + t) * 0], -1) @ R.T + o, m if k % 2 == 0 else (rd if k == 7 else pp), cu=True, hd="u")
    lathe("Lip", [(0.67, 1.72), (0.72, 1.74), (0.72, 1.82), (0.66, 1.84), (0.60, 1.78)], pp, n=90, at=o, R=R)
    lathe("In", [(0.66, 1.80), (0.35, 1.45), (0.001, 1.35)], black("In"), n=60, at=o, R=R)
    tube("Pull", spline([o, o + A(-0.12, -0.02, -0.18), o + A(-0.02, -0.04, -0.36), o + A(-0.20, 0, -0.52)], 24), 0.022, dk, n=8)
    hoop("PullR", o + A(-0.26, 0, -0.62), STAND, 0.11, 0.026, dk, 40)
    M = o + d * 1.7
    P = lambda x, y, z: M + R @ A(x, y, z)
    # 꼬불꼬불 풀려 나가는 테이프 넷
    for i, (g, L, m, w, turns, rr) in enumerate(((52, 1.75, wh, 0.075, 4, 0.13), (20, 2.0, rd, 0.075, 4, 0.13), (-22, 1.75, dk, 0.075, 4, 0.13), (88, 1.45, dk, 0.07, 3, 0.12))):
        t = np.linspace(0, 1, 160)
        g0 = np.radians(52)
        g1 = np.radians(g)
        dirv = A(np.cos(g1), -0.10, np.sin(g1))
        n = A(-np.sin(g1), 0, np.cos(g1))
        s0 = M - d * 0.35 + A(0, -0.05, 0)
        c = s0 + np.outer(t, dirv) * L + d * 0.40 * np.sin(np.pi * np.minimum(t * 1.2, 1))[:, None] * 0.6
        aa = 2 * np.pi * turns * t
        amp = rr * np.minimum(t * 4, 1)
        c = c + (amp * np.cos(aa))[:, None] * n + (amp * np.sin(aa))[:, None] * A(0, 1, 0)
        strip("Sp%d" % i, c, dirv, w, m, n=240, solid=0.012)
    rng = np.random.default_rng(4)
    for i, (x, z) in enumerate(((0.55, 1.55), (0.95, 1.95), (1.25, 1.15), (1.65, 1.62), (1.85, 0.95), (0.25, 2.05), (1.45, 0.42), (-0.15, 1.75), (2.0, 1.95), (0.85, 0.62), (1.95, 0.35), (1.35, 2.2))):
        c = A(x - 0.35, -0.1, z + 0.25)
        cutout("Cf%d" % i, [(-0.075, -0.05), (0.075, -0.05), (0.075, 0.05), (-0.075, 0.05)], 0.010, (dk, wh, rd, wh)[i % 4] if i % 4 != 2 else red("Cr%d" % i, hd=False), rot(unit(rng.normal(size=3)), rng.uniform(20, 70)) @ STAND, c, r=0.004)

    def draw(B):
        for g, r0, r1, w in ((118, 0.95, 1.30, 9), (100, 1.55, 1.8, 7), (-12, 0.95, 1.30, 9), (-38, 0.80, 1.05, 7)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [M + u * r0, M + u * (r0 + r1) / 2, M + u * r1], (2, w, 1))
    return marks(draw)
