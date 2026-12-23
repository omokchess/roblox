# -*- coding: utf-8 -*-
"""협죽도 — 유리 종 덮개 속의 협죽도 가지. 손대지 말라고 덮어 두었다"""
import numpy as np
from bloom import flower
from gear import px, stroke
from greenery import field, greens, stem, strap
from lib import ball, lathe, mat, spline, unit
from props import A, marks, red, room, wood


def build():
    field(el=12, side=0.64, fill=0.95, ground=True)
    g = greens()
    lathe("Base", [(0.001, 0), (1.42, 0), (1.48, 0.07), (1.44, 0.20), (1.34, 0.26), (1.32, 0.34), (0.001, 0.34)], wood("Base", 0.36, axis=(0, 0, 1)), n=150)
    lathe("Rb", [(1.325, 0.265), (1.375, 0.28), (1.365, 0.345), (1.315, 0.35)], red("Rb"), n=140)
    c = stem("St", [(0.02, 0, 0.34), (-0.05, 0, 1.0), (0.03, 0, 1.75), (0.0, 0, 2.45)], [0.060, 0.045], g.st)
    c2 = stem("S2", [c[36], (0.30, -0.06, 1.55), (0.46, -0.10, 2.05)], [0.040, 0.032], g.st, n=40)
    for i, (k, x, z, y) in enumerate(((16, -0.92, 1.42, -0.15), (16, 0.95, 1.30, -0.15), (20, 0.12, 1.02, -0.62), (34, -0.90, 2.02, -0.12), (34, 0.88, 1.72, 0.18), (38, -0.30, 1.52, -0.55), (54, -0.78, 2.62, 0.05), (54, 0.72, 2.80, 0.12), (12, -0.55, 0.62, -0.45), (12, 0.62, 0.60, -0.42))):   # 좁고 뻣뻣한 잎
        b = c[k]
        t = A(x, y, z)
        strap("Lf%d" % i, [b, b * 0.5 + t * 0.5 + A(0, -0.03, 0.05), t], 0.105, g.lf if i % 2 else g.lt, up=(0, -0.85, 0.5))
    F = ((-0.02, -0.38, 2.62, A(0.0, -1, 0.45), 0.44), (-0.46, -0.25, 2.36, A(-0.55, -1, 0.35), 0.38), (0.46, -0.36, 2.30, A(0.35, -1, 0.35), 0.42), (0.06, -0.50, 2.06, A(0.05, -1, 0.1), 0.36), (0.36, -0.12, 2.76, A(0.45, -0.8, 0.8), 0.34))
    for i, (x, y, z, ax, k) in enumerate(F):
        p, ax = A(x, y, z), unit(ax)
        b = c2[-1] if x > 0.3 else c[-14]
        stem("Fs%d" % i, [b, (b + p) / 2 + A(0, 0.05, 0), p - ax * 0.05], [0.022, 0.030], g.st, n=16)
        flower("F%d_" % i, p, ax, 5, [(0.08, 0.0), (0.42, 0.10), (0.80, 0.10), (1.02, 0.02)], [0.10, 0.32, 0.44, 0.30], g.w, phase=i * 31, jit=0.3, seed=i, k=k, cup=0.18, twist=16, blunt=0.30, vein=8, ridge=0.012, ns=44, nt=25)
        for j in range(5):                         # 가운데 술 모양 덧꽃잎
            a = 2 * np.pi * j / 5
            ball("E%d%d" % (i, j), p + ax * 0.07 * k + 0.12 * k * unit(np.cross(ax, A(np.cos(a), 0.2, np.sin(a)))), 0.075 * k, g.eye, 9)
    for i, (x, z) in enumerate(((-0.24, 2.98), (0.04, 3.08), (-0.62, 2.80))):
        ball("Bd%d" % i, A(x, -0.12, z), 0.085, g.g, 14, sq=(0.8, 0.8, 1.5))
        stem("Bt%d" % i, [c[-1] - A(0, 0, 0.1), (c[-1] + A(x, -0.1, z)) / 2 + A(0, 0, 0.03), A(x, -0.12, z - 0.08)], [0.020, 0.018], g.st, n=16)
    out = spline([(1.20, 0.36, 0), (1.20, 1.9, 0), (1.17, 2.55, 0), (0.88, 3.22, 0), (0.36, 3.56, 0), (0.0, 3.62, 0)], 90)[:, :2]
    ball("Kn", A(0, 0, 3.80), 0.16, mat("Kn", 0.95, 0.15, axis=(0, 0, 1), sep=1.0), 24)
    room(*[(s * r, 0, z) for r, z in out[::9] for s in (-1, 1)])

    def over(O):
        w = 10
        for s in (-1, 1):
            stroke(O, px(np.stack([s * out[:, 0], 0 * out[:, 0], out[:, 1]], -1)), [w, w * 1.25 if s > 0 else w, w, w * 0.8])
        a = np.radians(np.linspace(180, 360, 40))
        stroke(O, px(np.stack([out[0, 0] * np.cos(a), out[0, 0] * np.sin(a), 0 * a + out[0, 1]], -1)), [w * 0.6] * 3)
        for m, z0, z1, k in ((-0.90, 1.5, 3.2, 9), (-0.81, 2.1, 3.05, 6), (0.90, 1.4, 2.4, 7)):
            q = out[(out[:, 1] > z0) & (out[:, 1] < z1)]
            stroke(O, px(np.stack([m * q[:, 0], 0 * q[:, 0], q[:, 1]], -1)), [1, k, k, 1])
    return marks(lambda B: None, over)
