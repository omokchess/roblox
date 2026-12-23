# -*- coding: utf-8 -*-
"""수렴 강화 — 한가운데로 모여 꽂힌 다트 셋과 다트판"""
import numpy as np
from lib import ball, lathe, mat, tube, unit, rot
from props import A, STAND, basis, cutout, hoop, iron, look, marks, red, wood, brass


def build():
    look(el=6, az=-20, side=0.70, fill=0.95, ground=False, violet=True)
    oak = wood("Rim", 0.30, axis=(0, 1, 0))
    lt = mat("Light", 0.98, 0.9, axis=(0.3, 0.2, 1), sep=1.25, crease=False)
    dk = mat("Dark", 0.10, 0.9, axis=(0.3, 0.2, 1), sep=0.95, crease=False)
    wire = mat("Wire", 0.75, 0.3, 0.6, hatch=False, line=0.5)
    R = 1.62
    lathe("Rim", [(1.38, -0.10), (R, -0.14), (R, 0.10), (1.50, 0.14), (1.38, 0.08)], oak, n=170, R=STAND)
    n = 12
    for i in range(n):                             # 엇갈린 부채꼴 칸(글자 없음)
        for r0, r1, k in ((0.30, 0.86, 0), (0.86, 1.02, 1), (1.02, 1.40, 0)):
            a = np.linspace(2 * np.pi * (i - 0.5) / n, 2 * np.pi * (i + 0.5) / n, 12)
            q = [(r1 * np.cos(t), r1 * np.sin(t)) for t in a] + [(r0 * np.cos(t), r0 * np.sin(t)) for t in a[::-1]]
            cutout("Sg%d%g" % (i, r0), q, 0.03, dk if (i + k) % 2 else lt, STAND, at=(0, 0, 0), r=0.004, vox=0.013)
        t = 2 * np.pi * (i + 0.5) / n
        tube("Wr%d" % i, np.array([STAND @ A(np.cos(t) * r, np.sin(t) * r, 0.05) for r in (0.30, 1.38)]), 0.013, wire, n=6)
    lathe("Bo", [(0.001, 0.05), (0.30, 0.05), (0.30, 0.0)], lt, n=60, R=STAND)
    lathe("Bi", [(0.001, 0.07), (0.17, 0.07), (0.17, 0.0)], red("Bi", hd=False, axis=(0.3, 0.2, 1)), n=50, R=STAND)
    for j, (dx, dz, px_, pz) in enumerate(((-0.62, 0.52, -0.05, 0.05), (0.80, 0.30, 0.06, 0.02), (0.10, -0.78, 0.0, -0.06))):
        d = unit(A(dx, -1.0, dz))                  # 꽂힌 자리 → 꼬리
        M = basis(d, A(0.2, 0.1, 1))
        o = A(px_, -0.07, pz)
        tube("Nd%d" % j, np.array([o, o + d * 0.42]), [0.018, 0.030], mat("Nd%d" % j, 0.9, 0.3, 0.6, axis=d), n=10)
        lathe("Br%d" % j, [(0.03, 0.36), (0.085, 0.44), (0.095, 0.80), (0.05, 0.92), (0.001, 0.92)], brass("Br%d" % j, 0.55, axis=d, sep=0.75), n=30, at=o, R=M)
        tube("Sf%d" % j, np.array([o + d * 0.9, o + d * 1.55]), 0.036, iron("Sf%d" % j, 0.25, axis=d), n=10)
        fl = [(1.18, 0.0), (1.32, 0.24), (1.68, 0.26), (1.60, 0.0), (1.68, -0.26), (1.32, -0.24)]
        for e in (0, 90):
            K = M @ rot((0, 0, 1), e)
            cutout("Fl%d%d" % (j, e), fl[::-1], 0.014, red("Fl%d%d" % (j, e), hd=False, axis=d) if j == 0 else mat("Fl%d%d" % (j, e), 0.92 if j == 1 else 0.6, 0.7, axis=d, sep=0.9), np.stack([K[:, 2], K[:, 0], K[:, 1]], 1), at=o, r=0.006, vox=0.010)
