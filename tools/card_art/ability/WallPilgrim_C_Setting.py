# -*- coding: utf-8 -*-
"""고착 — 두꺼운 널 둘을 꿰어 꽉 조인 굵은 볼트와 육각 너트"""
from workshop import *


def build():
    look(el=12, az=-30, side=0.66, fill=0.95)
    o1, o2 = wood("O1", 0.80, axis=(0.1, 0.3, 1)), wood("O2", 0.52, axis=(0.1, 0.3, 1))
    ir, st, rd = iron("Ir", 0.28), mat("St", 0.70, 0.3, 0.6, axis=(0, 0, 1), sep=0.8), red(hd=False, axis=(0, 0, 1))
    board("Lo", (3.1, 1.35, 0.52), o2, rot((0, 0, 1), 5), at=(0, 0, 0.72), seed=2, grain=0.03)
    board("Up", (3.1, 1.30, 0.52), o1, rot((0, 0, 1), -3), at=(0.05, 0, 1.25), seed=7, grain=0.03)
    # 받침 토막
    for x in (-1.15, 1.15):
        board("Bl%g" % x, (0.5, 1.2, 0.46), o2, at=(x, 0, 0.23), seed=int(x * 9 + 20))
    # 볼트: 와셔, 너트, 나사산
    c = A(0, -0.05, 0)
    lathe("Ws", [(0.20, 1.50), (0.66, 1.50), (0.66, 1.58), (0.20, 1.59)], rd, n=90, at=c)
    hx = [(0.50 * np.cos(a), 0.50 * np.sin(a)) for a in np.radians(np.arange(0, 360, 60) + 8)]

    def cham(P, d):
        r = np.hypot(P[:, 0], P[:, 1])
        return np.maximum(d, (r + np.abs(P[:, 2]) * 0.9 - 0.70) * 0.74)
    cutout("Nt", hx, 0.24, ir, FLAT, c + A(0, 0, 1.83), r=0.015, vox=0.012, extra=cham)
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)[None]
    z = np.linspace(1.9, 3.0, 220)[:, None]
    r = 0.245 + 0.040 * np.abs(((z / 0.115 - a / (2 * np.pi)) % 1) * 2 - 1) - 0.05 * sstep(2.92, 3.0, z)
    grid("Th", np.stack([r * np.cos(a), r * np.sin(a), z + 0 * a], -1) + c, st, cu=True, hd="u")
    lathe("Te", [(0.21, 3.0), (0.17, 3.03), (0.001, 3.035)], st, n=50, at=c)
    cutout("Hd", [(x * 1.02, y * 1.02) for x, y in hx], 0.16, ir, FLAT, c + A(0, 0, 0.30), r=0.02, vox=0.012)

    def draw(B):
        for s in (-1, 1):
            pen(B, [c + A(s * 0.45, 0, 2.62), c + A(s * 0.45, 0, 2.95)], (9, 1), 8)
    return marks(draw)
