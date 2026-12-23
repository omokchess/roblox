# -*- coding: utf-8 -*-
"""수국 — 물뿌리개에 꽂은 수국. 물뿌리개 배에 붉은 띠"""
import numpy as np
from bloom import flower
from greenery import fib, field, florets, greens, leaf, stem
from lib import ball, lathe, mat, spline, tube, unit
from props import A, basis, red


def build():
    field(el=11, side=0.71, fill=0.94, ground=True)
    g = greens()
    tin = mat("Tin", 0.50, 0.35, 0.5, axis=(0, 0, 1), sep=0.9)
    lathe("Can", [(0.001, 0), (0.74, 0), (0.78, 0.04), (0.74, 0.08), (0.66, 1.20), (0.72, 1.24), (0.72, 1.32), (0.64, 1.32), (0.62, 1.15), (0.001, 1.12)], tin, n=120)
    lathe("Cb", [(0.700, 0.62), (0.745, 0.64), (0.725, 0.88), (0.685, 0.90)], red("Cb"), n=110)
    c = spline([(0.60, 0, 0.28), (0.98, 0, 0.48), (1.32, 0, 1.00), (1.62, 0, 1.42)], 60)   # 주둥이
    tube("Sp", c, np.linspace(0.14, 0.075, 60), tin, n=24)
    d = unit(c[-1] - c[-6])
    R = basis(d, A(0, 1, 0))
    lathe("Rs", [(0.08, -0.05), (0.24, 0.16), (0.27, 0.18), (0.26, 0.22), (0.001, 0.25)], tin, n=60, at=c[-1], R=R)
    for i in range(12):
        a, q = i * 2.39996, 0.21 * np.sqrt((i + 0.5) / 12)
        ball("Rh%d" % i, c[-1] + R @ A(q * np.cos(a), q * np.sin(a), 0.245), 0.018, g.eye, 7)
    tube("Br", np.array([A(0.66, 0, 1.10), A(1.0, 0, 1.12), c[42]]), 0.03, tin, n=8)
    tube("Hd", spline([(-0.62, 0, 1.12), (-1.08, 0, 1.28), (-1.30, 0, 0.85), (-1.10, 0, 0.38), (-0.70, 0, 0.26)], 70), 0.062, tin, n=16)
    # 수국 머리: 네 잎 잔꽃을 공처럼
    H = A(0.0, -0.05, 2.35)
    LN = [(0.03, 0.0), (0.14, 0.05), (0.26, 0.05), (0.33, 0.01)]
    florets("H", H, 0.98, fib(74, zmin=-0.62, front=0.30), 4, LN, [0.05, 0.14, 0.17, 0.12], (g.w, g.w, g.g, g.w), k=0.90, eye=g.eye, re=0.045, sq=(1.06, 1, 0.86), blunt=0.25)
    ball("Core", H, 0.94, mat("Core", 0.05, 1.0, axis=(0, 0, 1)), 40, sq=(1.05, 1, 0.84))
    for i, (x, y, z, m) in enumerate(((-1.28, -0.35, 1.52, g.lf), (1.02, -0.50, 1.62, g.lf), (-0.42, -0.98, 1.10, g.lt), (0.50, -0.95, 1.02, g.lf))):
        e = A(x, y, z)
        b = A(x * 0.22, -0.25, 1.32)
        leaf("Lf%d" % i, [b, b * 0.6 + e * 0.4 + A(0, -0.05, 0.16), b * 0.25 + e * 0.75 + A(0, -0.03, 0.12), e], (0.2 * np.sign(x), -0.6, 0.75), [0.06, 0.28, 0.32, 0.20, 0.010], m, g.mid, saw=0.10, nsaw=15)
