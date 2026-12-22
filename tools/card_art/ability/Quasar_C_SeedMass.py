# -*- coding: utf-8 -*-
"""씨앗 질량 — 놋쇠 분동 꼭지를 비집고 돋은 떡잎 하나"""
import numpy as np
from bloom import sheet
from lib import lathe, mat, spline, tube
from props import A, brass, look, red, shaft


def build():
    look(el=13, side=0.62, fill=0.94)
    br = brass("Brass", 0.66, sep=0.95)
    grn = mat("Leaf", 0.62, 0.7, hd=True, sep=0.95, crease=False)
    grn2 = mat("Leaf2", 0.36, 0.7, hd=True, sep=0.85, crease=False)
    stem = mat("Stem", 0.70, 0.7, hd=True, sep=0.85, crease=False)
    shaft("Wt", [(0.001, 0), (1.02, 0), (1.08, 0.06), (1.08, 1.28), (1.02, 1.36), (0.70, 1.44), (0.36, 1.52), (0.24, 1.64), (0.22, 1.76), (0.36, 1.88), (0.46, 2.04), (0.42, 2.18), (0.28, 2.26), (0.12, 2.24), (0.001, 2.18)], br, n=140, smooth=0)
    for z in (0.22, 1.12):
        lathe("Ln%g" % z, [(1.08, z - 0.03), (1.115, z), (1.08, z + 0.03)], br, n=130)
    lathe("Bd", [(1.085, 0.56), (1.12, 0.59), (1.12, 0.75), (1.085, 0.78)], red(), n=130)
    c = spline([(0, 0, 2.15), (0.06, -0.02, 2.45), (-0.05, -0.04, 2.80), (0.04, -0.05, 3.12)], 50)
    tube("Stem", c, np.linspace(0.10, 0.075, 50), stem, n=16)
    t = c[-1]
    for i, (s, m) in enumerate(((-1, grn), (1, grn2))):
        sheet("Lf%d" % i, [t, t + A(s * 0.42, -0.06, 0.30), t + A(s * 0.95, -0.10, 0.44), t + A(s * 1.42, -0.06, 0.24)], (0.0, -0.8, 0.6), [0.06, 0.36, 0.42, 0.03], m, vein=38, ridge=0.016, cup=0.30, seed=i, solid=0.03)
    sheet("Bud", [t, t + A(0.02, -0.02, 0.25), t + A(-0.03, -0.02, 0.55)], (0, -1, 0.2), [0.05, 0.10, 0.01], stem, seed=5, solid=0.03)
