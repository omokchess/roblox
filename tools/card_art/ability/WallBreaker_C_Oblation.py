# -*- coding: utf-8 -*-
"""제물 — 네 귀에 뿔이 솟은 돌 제단 위에서 타오르는 장작불"""
from workshop import *


def build():
    look(el=11, az=-24, side=0.62, fill=0.95)
    m, m2, ink = stone(tone=0.86), stone("S2", 0.66), black("In")
    log, end = wood("Log", 0.30, hd=True), wood("End", 0.9)
    fl, co = mat("Fire", 1.0, 0.6, hatch=False, glow=2.0, line=0.9), red("Core", hd=False, axis=(1, 0, 0))
    brick("B0", (0, 0, 0.12), (2.6, 2.0, 0.24), m2, 3, chip=0.09)
    brick("B1", (0, 0, 0.34), (2.2, 1.65, 0.22), m, 4, chip=0.08)
    wall("W", ["###", "=##=", "###"], m, L=0.61, H=0.30, D=1.25, at=A(-0.915, 0, 0.45), seed=12)
    brick("T0", (0, 0, 1.45), (2.25, 1.65, 0.22), m2, 6, chip=0.08)
    for sx in (-1, 1):                             # 네 귀의 뿔
        for sy in (-1, 1):
            o = A(sx * 0.93, sy * 0.63, 1.54)
            sdf("Hn%d%d" % (sx, sy), lambda P, sx=sx, sy=sy: smin(box(P, A(0.17, 0.17, 0.10), 0.02, at=(0, 0, 0.08)), chain(P, [(0, 0, 0.1), (0.0, 0, 0.26), (sx * 0.05, sy * 0.05, 0.46)], [0.15, 0.12, 0.035]), 0.06), A(-0.25, -0.25, -0.05), A(0.25, 0.25, 0.55), 0.013, m, at=o)
    # 장작과 불
    z = 1.62
    for i, (a, b) in enumerate((((-0.62, -0.32, 0), (0.55, -0.36, 0.02)), ((-0.55, 0.28, 0), (0.62, 0.22, 0)), ((-0.42, -0.42, 0.17), (-0.30, 0.40, 0.17)), ((0.36, -0.48, 0.17), (0.40, 0.38, 0.17)), ((-0.45, -0.12, 0.33), (0.52, -0.02, 0.33)))):
        a, b = A(*a) + A(0, 0, z), A(*b) + A(0, 0, z)
        tube("Lg%d" % i, np.linspace(a, b, 12), 0.098, log, n=14)
        for p, s in ((a, -1), (b, 1)):
            d = unit(b - a) * s
            lathe("Le%d%d" % (i, s), [(0.001, 0.008), (0.090, 0.0)], end, n=20, at=p + d * 0.004, R=toward(d, A(0, 0, 1) if abs(d[2]) < 0.9 else A(1, 0, 0)))
    for i, (x, y, h, w, k) in enumerate(((-0.02, -0.12, 1.45, 0.33, 1), (-0.38, -0.05, 0.95, 0.22, 0), (0.36, -0.05, 1.05, 0.23, 0), (0.14, 0.15, 1.15, 0.24, 0))):
        flame("Fm%d" % i, A(x, y, z + 0.18), h, w, fl, co if k else None, bend=(0.12, -0.12, 0.14, 0.10)[i])

    def draw(B):
        for x, z0, w in ((-0.62, 3.0, 8), (0.62, 3.05, 8), (0.18, 3.42, 7)):
            t = np.linspace(0, 1, 30)
            stroke(B, px(np.stack([x + 0.06 * np.sin(t * 7), 0 * t, z0 + 0.42 * t], -1)), (1, w, 1))
    room((0, 0, 3.86))
    return marks(draw)
