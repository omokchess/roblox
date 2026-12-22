# -*- coding: utf-8 -*-
"""전주 — 막이 오르기 전에 부는 긴 나팔. 관에 깃발을 달았다"""
import numpy as np
from lib import ball, grid, lathe, mat, tube
from props import pen, marks, room, red, STAND, look, cutout, strip, basis, A, brass, hoop


def build():
    look(el=5, side=0.68, fill=0.93, ground=False)
    br = brass("Br", 0.80, axis=(1, 0, 0.42), sep=0.92)
    cl = mat("Cl", 0.95, 0.85, hd=True, sep=1.2, crease=False)
    rd = red()
    g = np.radians(23)
    d, n = A(np.cos(g), 0, np.sin(g)), A(-np.sin(g), 0, np.cos(g))
    R = basis(d, A(0, -1, 0))
    o = -d * 2.45
    lathe("Tube", [(0.001, 0), (0.17, 0.01), (0.18, 0.06), (0.10, 0.18), (0.055, 0.30), (0.058, 0.6), (0.062, 3.2), (0.085, 3.7), (0.14, 4.1), (0.24, 4.45), (0.42, 4.75), (0.66, 4.92), (0.70, 4.95), (0.66, 4.95), (0.40, 4.72), (0.20, 4.40)], br, n=110, at=o, R=R)
    for z, r in ((0.62, 0.10), (1.45, 0.11), (2.55, 0.11), (3.42, 0.12)):
        lathe("Rg%g" % z, [(0.055, z - 0.09), (r, z - 0.05), (r + 0.025, z), (r, z + 0.05), (0.055, z + 0.09)], br, n=50, at=o, R=R)
    ball("Bs", o + d * 2.0, 0.17, br, 26)
    # 깃발: 관에서 드리웠다(흰 천에 붉은 단과 별)
    x0, x1 = 1.30, 2.75
    u, v = np.meshgrid(np.linspace(0, 1, 80), np.linspace(0, 1, 90))
    top = o + d * (x0 + (x1 - x0) * u[..., None]) - n * 0.05

    def flag(uu, vv, dy=0.0):
        p = o + d * (x0 + (x1 - x0) * np.asarray(uu)[..., None])
        L = 1.55 + 0.30 * np.abs(np.asarray(uu) - 0.5) * 2 + 0.25 * np.asarray(uu)
        y = 0.13 * np.sin(np.asarray(uu) * 2 * np.pi * 1.6 + 0.8) * np.asarray(vv) + dy
        return p + np.stack([0 * y, y, -0.08 - L * np.asarray(vv)], -1)
    grid("Flag", flag(u, v), cl, hd="v", solid=0.015)
    t = np.linspace(0, 1, 80)
    for nm, uu, vv in (("L", 0 * t + 0.05, t), ("R", 0 * t + 0.95, t), ("B", 0.05 + 0.90 * t, 0 * t + 0.965)):
        q = flag(uu, vv, -0.025)
        sd = d if nm != "B" else A(0, 0, 1)
        strip("Hm" + nm, q, sd, 0.055, rd, solid=0.012)
    for k in range(9):                             # 아랫단 술
        p = flag(np.array([0.06 + 0.11 * k]), np.array([1.0]))[0]
        tube("Fg%d" % k, np.array([p, p + A(0, 0, -0.12), p + A(0.01, 0, -0.24)]), [0.03, 0.042, 0.03], rd, n=8)
    c = flag(np.array([0.5]), np.array([0.46]), -0.05)[0]
    q = []
    for i in range(10):
        b = np.pi / 2 + np.pi * i / 5
        q.append(((0.40, 0.17)[i % 2] * np.cos(b), (0.40, 0.17)[i % 2] * np.sin(b)))
    cutout("Star", q, 0.018, mat("St", 0.18, 0.8, axis=(0, 1, 0.2), sep=0.85), STAND, at=c + A(0, -0.10, 0), r=0.006)
    for s in (0.02, 0.98):
        p = o + d * (x0 + (x1 - x0) * s)
        hoop("Lp%g" % s, p, R, 0.10, 0.032, rd)

    def draw(B):
        e = o + d * 5.10
        for a, r0, r1, w in ((23, 0.10, 0.44, 10), (48, 0.24, 0.52, 9), (-2, 0.24, 0.52, 9)):
            w0 = A(np.cos(np.radians(a)), 0, np.sin(np.radians(a)))
            pen(B, [e + w0 * r0, e + w0 * (r0 + r1) / 2, e + w0 * r1], (w, w, 1))
    room(o + d * 5.55)
    return marks(draw)
