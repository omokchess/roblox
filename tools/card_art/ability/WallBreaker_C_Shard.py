# -*- coding: utf-8 -*-
"""파편 — 산산이 깨진 접시, 튀어 오르는 조각들"""
from workshop import *


def build():
    look(el=52, side=0.67, fill=0.94)
    pl, rm = mat("Pl", 0.96, 0.25, axis=(0, 0, 1), sep=1.1, crease=False), mat("Rm", 0.30, 0.3, axis=(0, 0, 1), sep=0.8, crease=False)
    rb = red("Rb")
    r1 = 1.55
    # 갈라진 금을 따라 여섯 조각으로 벌어진다
    cuts = [(-8, 0.14), (48, -0.10), (102, 0.12), (160, -0.14), (212, 0.10), (288, -0.12)]
    prof = [(0.02, 0.10), (0.62, 0.10), (0.74, 0.12), (0.92, 0.25), (1.10, 0.31), (r1 - 0.04, 0.42), (r1, 0.45)]
    q = np.array(prof)
    zz = lambda r: np.interp(r, q[:, 0], q[:, 1])
    for k in range(6):
        g0, w0 = cuts[k]
        g1, w1 = cuts[(k + 1) % 6]
        g1 += 360 if g1 < g0 else 0
        mid = np.radians((g0 + g1) / 2)
        out = A(np.cos(mid), np.sin(mid), 0)
        sh = out * (0.16 + 0.10 * (k % 2))
        R = rot(np.cross(A(0, 0, 1), out), (-7, 5, -12, 4, -6, 9)[k])
        jag = lambda r, w, s: w * np.sin(r * 4.2 + s) + 0.05 * np.sin(r * 13 + s * 2)
        for i, (a, b, m) in enumerate(((0.02, 1.13, pl), (1.13, 1.24, rb), (1.24, 1.36, pl), (1.36, r1, rm))):
            r = np.linspace(a, b, 30 if i == 0 else 8)[:, None]
            u = np.linspace(0, 1, 60)[None]
            t0 = np.radians(g0) + jag(r, w0, k)
            t1 = np.radians(g1) + jag(r, w1, (k + 1) % 6)
            t = t0 * (1 - u) + t1 * u
            P = np.stack([r * np.cos(t), r * np.sin(t), zz(r) + 0 * t], -1)
            c0 = out * 0.7
            grid("P%d_%d" % (k, i), (P - c0) @ R.T + c0 + sh + A(0, 0, 0.06 * (k % 3)), m, hd="u", solid=0.055)
    rubble("Ch", ((0.10, 0.05, 0.42, 0.13), (-0.35, -0.10, 0.40, 0.09), (0.35, -0.25, 0.36, 0.08), (1.9, 0.9, 0.06, 0.12), (-1.95, -0.8, 0.06, 0.13), (1.75, -1.3, 0.05, 0.10), (-1.7, 1.25, 0.05, 0.10)), pl, 7)

    def draw(B):
        for g, r0, r1_, w in ((8, 1.98, 2.30, 8), (76, 2.02, 2.34, 9), (132, 2.0, 2.30, 8), (186, 1.98, 2.28, 9), (318, 2.0, 2.32, 9)):
            u = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
            pen(B, [u * r0, u * r1_], (w, 1), 8)
    return marks(draw)
