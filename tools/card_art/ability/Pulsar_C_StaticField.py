# -*- coding: utf-8 -*-
"""정지장 — 가만히 서서 전기를 모으는 밴더그래프 구. 둘레로 잔불꽃이 뻗는다"""
import numpy as np
from gear import px, stroke
from lib import RH, RW, ball, lathe, mat, tube
from props import A, brass, board, iron, look, marks, red, room, shaft, wood


def build():
    look(el=8, side=0.64, fill=0.95, violet=True)
    st = mat("Dome", 0.80, 0.12, 0.6, axis=(0, 0, 1), sep=0.95)
    gl = mat("Col", 0.96, 0.2, axis=(0, 0, 1), sep=1.1, crease=False)
    dk = iron("Dk", 0.28)
    oak = wood("Oak", 0.42)
    board("Bs", (2.3, 1.5, 0.22), oak, at=(0.1, 0, 0.11), seed=3)
    shaft("Mt", [(0.001, 0.22), (0.62, 0.22), (0.66, 0.28), (0.66, 0.62), (0.50, 0.76), (0.34, 0.80), (0.34, 0.92), (0.001, 0.92)], dk, smooth=0)
    lathe("Col", [(0.26, 0.90), (0.26, 2.2)], gl, n=60)
    for z in (1.10, 1.38, 1.66):
        lathe("Rg%g" % z, [(0.26, z - 0.04), (0.33, z), (0.26, z + 0.04)], dk, n=50)
    board("Belt", (0.24, 0.02, 1.4), mat("Belt", 0.15, 0.8, axis=(0, 0, 1)), at=(0, -0.30, 1.5), grain=0)
    C = A(0, 0, 2.75)
    ball("Dome", C, 0.98, st, n=80, sq=(1, 1, 0.92))
    lathe("Seam", [(0.975, -0.05), (1.01, 0), (0.975, 0.05)], dk, n=120, at=C)
    lathe("Lip", [(0.30, -0.98), (0.40, -0.90), (0.46, -0.80)], dk, n=60, at=C)
    tube("Ck", np.array([(0.62, -0.1, 0.45), (0.98, -0.1, 0.45), (0.98, -0.1, 0.78)]), 0.050, dk, n=10)
    ball("Kn", A(0.98, -0.1, 0.84), 0.10, dk, n=14)
    room(C + A(-1.75, 0, 0), C + A(1.75, 0, 0), C + A(0, 0, 1.55))
    f = marks(lambda B: None)
    V = np.zeros((RH, RW))
    # 불꽃 가지(손 자리: 각도, 길이, 곁가지)
    for g, L, side in ((8, 0.62, 1), (42, 0.66, -1), (78, 0.52, 1), (112, 0.60, -1), (146, 0.68, 1), (178, 0.56, -1)):
        a = np.radians(g)
        d, n = A(np.cos(a), 0, np.sin(a)), A(-np.sin(a), 0, np.cos(a))
        o = C + d * 1.02 * (1 - 0.07 * abs(np.sin(a)))
        k = np.array([(0, 0), (0.28, 0.09), (0.45, -0.07), (0.70, 0.07), (1.0, -0.03)]) * (L, 1)
        stroke(V, px(np.array([o + d * x + n * y * side for x, y in k])), [20, 17, 14, 10, 3])
        p = o + d * k[2, 0] + n * k[2, 1] * side
        stroke(V, px(np.array([p, p + d * 0.13 - n * 0.14 * side, p + d * 0.24 - n * 0.16 * side])), [12, 9, 2])
    f["black"] = np.maximum(f["black"], V * (f["ob"] % 30000 == 0))
    f["accent"] = V
    return f
