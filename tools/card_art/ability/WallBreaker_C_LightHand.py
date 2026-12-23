# -*- coding: utf-8 -*-
"""무뎌진 죄책감 — 고리가 풀려 벗어 놓은 쇠공 족쇄"""
from workshop import *


def build():
    look(el=17, az=-8, side=0.66, fill=0.94)
    ir = mat("Ball", 0.16, 0.25, 0.5, axis=(0.3, 0.3, 1), sep=0.85, crease=False)
    ch, cf = mat("Ch", 0.42, 0.35, 0.7, hd=True, sep=0.75), mat("Cf", 0.60, 0.3, 0.7, axis=(0, 0, 1), sep=0.85)
    c = A(-0.98, 0.10, 0.82)
    ball("Bl", c, 0.82, ir, 60)
    for s in (0,):
        lathe("Cp", [(0.001, 0.86), (0.16, 0.86), (0.20, 0.80), (0.22, 0.74)], ch, n=40, at=c, R=toward(A(0.62, -0.20, 0.55), A(0, 1, 0)))
    d = unit(A(0.62, -0.20, 0.55))
    links("Lk", spline([c + d * 0.95, (0.10, -0.12, 1.12), (0.42, -0.25, 0.55), (0.50, -0.55, 0.10), (0.15, -0.95, 0.08), (0.55, -1.22, 0.08), (1.05, -1.02, 0.08), (1.20, -0.62, 0.12)], 200), ch, L=0.33, W=0.23, r=0.045)
    # 벌어진 고리: 반달 둘과 경첩, 빠진 핀
    o = A(1.42, 0.10, 0.0)
    r = 0.52
    for s, g0, g1, sh in ((0, 95, 262, A(-0.02, 0, 0)), (1, -78, 82, A(0.28, 0.10, 0))):
        a = np.radians(np.linspace(g0, g1, 60))[None]
        t = np.linspace(-1, 1, 12)[:, None]
        for i, k in enumerate((0, 0.09)):
            grid("Cf%d%d" % (s, i), np.stack([(r + k) * np.cos(a) + 0 * t, (r + k) * np.sin(a) + 0 * t, 0.30 + 0.20 * t + 0 * a], -1) + o + sh, cf, hd="u", solid=0.03)
        for z in (0.10, 0.50):
            tube("Cr%d%g" % (s, z), np.stack([(r + 0.045) * np.cos(a[0]), (r + 0.045) * np.sin(a[0]), 0 * a[0] + z], -1) + o + sh, 0.062, cf, n=10)
        for g in (g0, g1):
            e = o + sh + A((r + 0.10) * np.cos(np.radians(g)), (r + 0.10) * np.sin(np.radians(g)), 0.30)
            board("Eb%d%g" % (s, g), (0.20, 0.22, 0.34), cf, rot((0, 0, 1), g), e, grain=0, r=0.03)
    tube("Hg", np.array([o + A(-0.55, -0.02, 0.05) * A(0.25, 1, 1) + A(0.02, -0.52, 0), o + A(-0.12, -0.54, 0.62)]), 0.07, ch, n=12)
    # 빠진 붉은 핀
    p = A(1.02, -1.42, 0.09)
    tube("Pn", np.array([p + A(-0.02, 0.0, 0), p + A(0.62, 0.20, 0)]), 0.055, red("Pn"), n=12)
    ball("Ph", p + A(-0.05, -0.01, 0.02), 0.10, red("Ph", hd=False, axis=(1, 0, 0)), 16)

    def draw(B):
        for g, w in ((30, 8), (58, 9), (86, 8)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            q = o + A(0.12, 0, 0.62)
            pen(B, [q + u * 0.55, q + u * 0.82], (w, 1), 8)
    return marks(draw)
