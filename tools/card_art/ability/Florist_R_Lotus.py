# -*- coding: utf-8 -*-
"""연꽃 — 붉은 띠를 두른 넓은 수반에서 둥근 잎 사이로 솟은 연꽃"""
import numpy as np
from bloom import flower
from greenery import cup_flower, field, greens, stamens, stem
from lib import ball, fbm3, grid, lathe, mat, spline, tube, unit
from props import A, basis, red


def build():
    field(el=17, side=0.66, fill=0.94, ground=True)
    g = greens()
    bw = mat("Bowl", 0.42, 0.3, 0.1, axis=(0, 0, 1), sep=0.95)
    lathe("Bowl", [(0.001, 0.0), (0.95, 0.0), (1.0, 0.06), (1.42, 0.30), (1.80, 0.72), (1.92, 0.78), (1.92, 0.88), (1.80, 0.88), (1.68, 0.74), (0.001, 0.74)], bw, n=150)
    lathe("Bb", [(1.52, 0.375), (1.585, 0.40), (1.725, 0.575), (1.68, 0.585)], red("Bb"), n=140)
    lathe("Wt", [(1.76, 0.80), (0.001, 0.80)], mat("Water", 0.55, 0.2, axis=(0.1, 1, 0), sep=1.0), n=100)
    # 잎: 가운데가 옴폭한 둥근 잎(맥이 살처럼 뻗는다)
    for i, (x, y, z, r, t, m) in enumerate(((-1.18, 0.15, 1.62, 0.92, (-0.25, -0.45, 0.85), g.lf), (1.28, 0.20, 1.30, 0.80, (-0.05, -0.55, 0.82), g.lt), (0.62, -1.02, 0.86, 0.52, (0.0, -0.06, 1), g.lt), (-0.62, -1.10, 0.86, 0.44, (0, -0.05, 1), g.lf))):
        a = np.linspace(0, 2 * np.pi, 160)
        q = np.linspace(0.02, 1, 36)[:, None]
        rr = r * q * (1 + 0.03 * np.sin(5 * a + i) * q)
        P = np.stack([rr * np.cos(a), rr * np.sin(a), 0.20 * r * q ** 2 * (1 if i < 2 else 0.15) + 0.035 * r * np.abs(np.cos(8 * a)) * q + 0.06 * r * np.sin(3 * a + i) * q ** 2 * (i < 2)], -1)
        R = basis(unit(A(*t)), A(1, 0, 0))
        grid("Lf%d" % i, P @ R.T + A(x, y, z), m, hd="v", solid=0.02)
        if i < 2:
            stem("Ls%d" % i, [A(x * 0.55, 0.1, 0.75), A(x * 0.85, 0.15, 0.75 + (z - 0.75) * 0.6), A(x, y, z)], [0.055, 0.045], g.st)
    # 꽃
    C, ax = A(0.05, -0.15, 2.05), unit(A(0.0, -0.34, 1))
    stem("St", [A(0.0, -0.1, 0.75), A(-0.03, -0.12, 1.4), C], [0.075, 0.065], g.st)
    W = [0.10, 0.30, 0.38, 0.27, 0.012]
    flower("Pa", C, ax, 8, [(0.10, 0.0), (0.62, 0.10), (1.08, 0.38), (1.36, 0.66)], W, g.w, phase=10, jit=0.4, seed=1, cup=0.55, vein=8, ns=70, nt=31)
    cup_flower("Pb", C + A(0, 0, 0.03), ax, 8, [(0.10, 0.0), (0.50, 0.20), (0.82, 0.62), (0.96, 1.06)], W, g.w, phase=33, cup=0.36, vein=8, ns=70, nt=31)
    cup_flower("Pc", C + A(0, 0, 0.05), ax, 6, [(0.10, 0.02), (0.36, 0.28), (0.52, 0.76), (0.48, 1.22)], W, g.w, phase=5, cup=0.40, vein=8, ns=70, nt=31, k=0.96)
    R = basis(ax, A(1, 0, 0))
    lathe("Pod", [(0.10, 0.05), (0.24, 0.42), (0.27, 0.48), (0.25, 0.52), (0.001, 0.53)], g.lt, n=60, at=C, R=R)
    stamens("Sm", C + ax * 0.12, ax, 22, 0.34, 0.42, g.st, g.dot, tip=0.032)
