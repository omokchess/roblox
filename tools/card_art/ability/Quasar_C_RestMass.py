# -*- coding: utf-8 -*-
"""정지 질량 — 두 겹 유리 덮개 속에 고이 놓인 질량의 원기(쇠 원기둥)"""
import numpy as np
from gear import px, stroke
from lib import ball, lathe, mat, spline
from props import A, brass, look, marks, red, room, shaft, wood


def build():
    look(el=13, side=0.60, fill=0.94)
    st = mat("Kilo", 0.66, 0.22, 0.75, axis=(0, 0, 1), sep=0.9)
    oak = wood("Base", 0.34, axis=(0, 0, 1))
    pl = brass("Plate", 0.72)
    lathe("Base", [(0.001, 0), (1.48, 0), (1.54, 0.07), (1.50, 0.22), (1.38, 0.30), (1.36, 0.36), (0.001, 0.36)], oak, n=150)
    shaft("Plate", [(0.001, 0.36), (0.96, 0.36), (0.98, 0.44), (0.62, 0.50), (0.60, 0.58), (0.001, 0.58)], pl, n=100, smooth=0)
    lathe("Kilo", [(0.001, 0.58), (0.46, 0.58), (0.50, 0.62), (0.50, 1.54), (0.46, 1.58), (0.001, 1.58)], st, n=100)
    lathe("Rib", [(1.365, 0.30), (1.41, 0.33), (1.365, 0.37)], red(), n=140)
    dome = lambda r, h: spline([(r, 0.40, 0), (r, h * 0.55, 0), (r * 0.98, h * 0.72, 0), (r * 0.72, h * 0.92, 0), (r * 0.28, h, 0), (0.0, h * 1.005, 0)], 90)[:, :2]
    out, inn = dome(1.24, 2.95), dome(0.86, 2.18)
    ball("KnA", A(0, 0, 3.14), 0.17, mat("Kn", 0.95, 0.15, axis=(0, 0, 1), sep=1.0), n=24)
    ball("KnB", A(0, 0, 2.31), 0.115, mat("Kb", 0.95, 0.15, axis=(0, 0, 1), sep=1.0), n=20)
    room(*[(s * r, 0, z) for r, z in out[::9] for s in (-1, 1)])

    def over(O):
        for p, w in ((out, 11), (inn, 7)):
            for s in (-1, 1):
                stroke(O, px(np.stack([s * p[:, 0], 0 * p[:, 0], p[:, 1]], -1)), [w, w * 1.25 if s > 0 else w, w, w * 0.8])
            a = np.radians(np.linspace(180, 360, 40))      # 바닥에 닿은 유리 테
            stroke(O, px(np.stack([p[0, 0] * np.cos(a), p[0, 0] * np.sin(a), 0 * a + p[0, 1]], -1)), [w * 0.6] * 3)
        for m, z0, z1, w in ((-0.88, 1.0, 2.45, 9), (-0.78, 1.5, 2.3, 6), (0.88, 1.1, 1.9, 7)):         # 유리의 번들거림
            q = out[(out[:, 1] > z0) & (out[:, 1] < z1)]
            stroke(O, px(np.stack([m * q[:, 0], 0 * q[:, 0], q[:, 1]], -1)), [1, w, w, 1])
    return marks(lambda B: None, over)
