# -*- coding: utf-8 -*-
"""적색편이 — 유리 프리즘을 지난 빛이 부챗살로 갈라진다. 맨 윗갈래만 붉다"""
import numpy as np
from gear import px, stroke, back
from lib import lathe, mat, rot
from props import A, STAND, brass, cutout, look, marks, red, room, shaft


def build():
    look(el=12, az=-10, side=0.67, fill=0.83)
    gl = mat("Glass", 0.88, 0.15, 0.1, axis=(0.6, 0.2, 0.6), sep=1.1)
    br = brass("Stand", 0.60)
    Z = 1.55
    k = 1.12
    tri = [(-k, 0), (k, 0), (0, k * 1.732)]
    cutout("Prism", tri, 0.62, gl, rot((0, 0, 1), -6) @ STAND, at=(0, 0, Z), r=0.03, vox=0.016)
    shaft("St", [(0.001, 0), (0.86, 0), (0.90, 0.06), (0.80, 0.16), (0.34, 0.24), (0.16, 0.40), (0.12, 0.80), (0.20, 0.92), (0.12, 1.04), (0.14, 1.30), (0.50, 1.42), (0.62, 1.50), (0.62, 1.55), (0.001, 1.55)], br, n=90, smooth=0)
    room((-2.3, 0, 1.6), (2.3, 0, 3.4), (2.3, 0, 1.0))
    f = marks(lambda B: None)
    keep = back(f)
    B, V = np.zeros(keep.shape), np.zeros(keep.shape)
    P = lambda x, z: px(A(x, -0.62, z))[0]
    i, o = P(-0.52, Z + 0.98), P(0.50, Z + 1.04)
    stroke(B, np.array([P(-2.3, Z + 0.42), (P(-2.3, Z + 0.42) + i) / 2, i]), [16, 16, 16])
    I = np.zeros(keep.shape)
    for s in (-1, 1):                              # 유리 속에서 살짝 벌어지는 두 줄
        stroke(I, np.array([i, (i + o) / 2 + A(0, s * 5), o + A(0, s * 13)]), [6, 5, 5])
    for n, z in enumerate((1.70, 1.38, 1.06, 0.74, 0.42, 0.10)):
        a = o + A(0, -26 + 10.5 * n)
        e = P(2.30, Z + z)
        stroke(V if n == 0 else B, np.array([a, (a + e) / 2, e]), [8, 17 if n == 0 else 12 - n, 24 if n == 0 else 16 - 2 * n])
    f["black"] = np.maximum(np.maximum(B, V) * keep, I)
    f["accent"] = V * keep
    return f
