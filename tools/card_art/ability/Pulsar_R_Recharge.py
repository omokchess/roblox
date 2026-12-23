# -*- coding: utf-8 -*-
"""재충전 — 두 가지 쇠판과 천을 켜켜이 쌓은 볼타 전지. 줄 끝에서 불꽃이 튄다"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, spline, tube
from props import A, brass, look, marks, red, room, shaft, wood


def build():
    look(el=12, side=0.64, fill=0.95, violet=True)
    oak = wood("Oak", 0.44, axis=(0, 0, 1))
    zn = mat("Zinc", 0.94, 0.4, 0.4, axis=(0, 0, 1), sep=0.9)
    cu = mat("Copper", 0.30, 0.4, 0.6, axis=(0, 0, 1), sep=0.8)
    gl = mat("Rod", 0.98, 0.2, axis=(0, 0, 1), sep=1.1, crease=False)
    br = brass("Brass", 0.62)
    shaft("Base", [(0.001, 0), (1.12, 0), (1.18, 0.07), (1.12, 0.22), (0.95, 0.28), (0.001, 0.28)], oak, n=110, smooth=0)
    z = 0.28
    for i in range(7):
        for m, h, r in ((cu, 0.150, 0.66), (red("Cl%d" % i, tone=0.4), 0.055, 0.61), (zn, 0.135, 0.66)):
            lathe("D%d%s" % (i, m.name), [(0.001, z), (r - 0.02, z), (r, z + 0.02), (r, z + h - 0.02), (r - 0.02, z + h), (0.001, z + h)], m, n=100)
            z += h + 0.012
    shaft("Top", [(0.001, z), (1.0, z), (1.05, z + 0.06), (1.0, z + 0.18), (0.60, z + 0.26), (0.001, z + 0.28)], oak, n=100, smooth=0)
    ball("Kn", A(0, 0, z + 0.40), 0.16, br, n=24)
    for g in (215, 325, 90):                       # 유리 기둥 셋
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0) * 0.86
        tube("Gr%d" % g, np.array([d + A(0, 0, 0.26), d + A(0, 0, z / 2), d + A(0, 0, z + 0.03)]), 0.070, gl, n=16)
    a, b = A(1.62, -0.35, 1.72), A(1.62, -0.35, 1.30)
    tube("W1", spline([A(0.10, 0, z + 0.40), A(0.85, -0.1, z + 0.62), A(1.62, -0.3, z - 0.1), A(1.66, -0.35, 2.4), a], 60), 0.040, cu, n=8)
    tube("W2", spline([A(0.60, -0.25, 0.36), A(1.15, -0.5, 0.42), A(1.60, -0.42, 0.70), b], 50), 0.040, cu, n=8)
    ball("Ta", a, 0.085, br, n=14)
    ball("Tb", b, 0.085, br, n=14)
    room(a + A(0.42, 0, 0))

    def draw(B):
        c = px((a + b) / 2)[0]
        rays(B, c, [(t, 0, 48) for t in (0, 32, -32, 180, 148, 212)], 20, 10)
    f = marks(draw)
    V = np.zeros_like(f["black"])
    from gear import stroke
    p, q = px(a)[0], px(b)[0]
    stroke(V, np.array([p, p + (q - p) * 0.35 + (16, 0), p + (q - p) * 0.55 - (14, 0), q]), [9, 13, 13, 9])
    f["black"] = np.maximum(f["black"], V * (f["ob"] % 30000 == 0))
    f["accent"] = V
    return f
