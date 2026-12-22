# -*- coding: utf-8 -*-
"""서곡 — 막이 오르기를 기다리는 오페라 글라스"""
import numpy as np
from gear import px, stroke, black
from lib import ball, lathe, mat, spline, tube
from props import marks, red, look, basis, A, brass, wood, unit


def build():
    look(el=17, az=18, side=0.68, fill=0.92)
    br = brass("Br", 0.82, axis=(0, 1, 0), sep=0.88)
    lac = mat("Bod", 0.32, 0.45, 0.1, axis=(0, 1, 0), sep=0.92)
    gl = mat("Gl", 0.94, 0.2, axis=(0.6, 0.2, 1), sep=1.2, crease=False)
    ink = black("In", 0.5)
    rd = red()
    d = unit(A(0, -1, 0.12))                       # 큰 렌즈가 앞을 본다
    R = basis(d, A(1, 0, 0))
    Z = 1.05
    for s in (-1, 1):
        c = A(s * 0.98, 0, Z)
        lathe("Bd%d" % s, [(0.46, -1.35), (0.46, -0.70), (0.52, -0.55), (0.66, 0.15), (0.82, 0.62)], lac, n=120, at=c, R=R)
        lathe("Ob%d" % s, [(0.82, 0.58), (0.92, 0.62), (0.94, 0.72), (0.94, 0.92), (0.86, 0.98), (0.78, 0.94), (0.75, 0.80)], br, n=130, at=c, R=R)
        lathe("Gl%d" % s, [(0.76, 0.80), (0.40, 0.87), (0.001, 0.90)], ink if False else gl, n=90, at=c, R=R)
        lathe("Ey%d" % s, [(0.46, -1.28), (0.58, -1.32), (0.60, -1.50), (0.44, -1.56)], br, n=100, at=c, R=R)
        lathe("Md%d" % s, [(0.505, -0.62), (0.57, -0.60), (0.57, -0.48), (0.53, -0.46)], br, n=100, at=c, R=R)
        for k in range(12):                        # 큰 렌즈 테의 구슬
            a = 2 * np.pi * k / 12
            ball("Kn%d%d" % (s, k), c + R @ A(0.95 * np.cos(a), 0.95 * np.sin(a), 0.82), 0.045, br, 8)
    for z in (-0.62, 0.45):                        # 다리와 초점 바퀴
        tube("Bg%g" % z, spline([A(-0.55, 0, Z) + d * z, A(0, 0, Z + 0.16) + d * z, A(0.55, 0, Z) + d * z], 20), 0.10, br, n=14)
    lathe("Sc", [(0.085, -0.80), (0.085, 0.45)], br, n=30, at=(0, 0, Z + 0.16), R=R)
    lathe("Wh", [(0.001, -0.34), (0.26, -0.33), (0.29, -0.28), (0.29, -0.06), (0.26, -0.01), (0.001, 0)], rd if False else red("Wh", hd=False, axis=(0, 1, 0)), n=60, at=(0, 0, Z + 0.20), R=R)
    # 옆에 달린 손잡이
    p = A(1.62, -0.30, Z - 0.1)
    h = unit(A(0.58, -0.10, 0.80))
    lathe("Hd", [(0.10, 0), (0.15, 0.08), (0.09, 0.20), (0.12, 0.5), (0.15, 1.1), (0.12, 1.75), (0.18, 1.85), (0.17, 1.98), (0.001, 2.04)], wood("Hd", 0.70, axis=h), n=50, at=p, R=basis(h, A(0, 1, 0)), smooth_prof=70)
    f = marks(lambda B: None)
    W = np.zeros_like(f["black"])
    O = f["black"]
    for s in (-1, 1):                              # 렌즈에 비친 빛
        c = A(s * 0.98, 0, Z) + d * 0.90
        for r, a0, a1, w in ((0.52, 118, 172, 14), (0.34, 128, 164, 8)):
            a = np.radians(np.linspace(a0, a1, 24))
            stroke(O, px(np.array([c + A(r * np.cos(t), 0, r * np.sin(t)) for t in a])), [2, w * 0.6, w * 0.6, 2])
    f["black"] = O
    return f
