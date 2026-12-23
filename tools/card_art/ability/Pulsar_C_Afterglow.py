# -*- coding: utf-8 -*-
"""잔광 — 심지를 낮춘 석유등. 작은 불이 오래 남아 등피를 밝힌다"""
import numpy as np
from gear import px, rays
from lib import ball, lathe, mat, spline, tube
from props import A, brass, hoop, look, marks, red, room, shaft, STAND, basis
from stars import flame, glass

G = [(0.40, 1.86), (0.46, 1.98), (0.68, 2.25), (0.66, 2.62), (0.42, 2.98), (0.34, 3.40), (0.37, 3.72)]


def build():
    look(el=9, side=0.58, fill=0.95, violet=True)
    br = brass("Brass", 0.60)
    dk = brass("Dk", 0.36)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.2)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    shaft("Font", [(0.001, 0), (0.80, 0), (0.85, 0.06), (0.78, 0.16), (0.42, 0.28), (0.30, 0.40), (0.42, 0.52), (0.86, 0.74), (1.02, 1.02), (0.88, 1.28), (0.50, 1.42), (0.32, 1.46)], br, n=120, smooth=0)
    lathe("Bd", [(1.005, 0.93), (1.045, 0.96), (1.045, 1.08), (1.005, 1.11)], red(), n=120)
    lathe("Burn", [(0.32, 1.44), (0.36, 1.56), (0.30, 1.62), (0.46, 1.72), (0.50, 1.80), (0.46, 1.86), (0.30, 1.84), (0.12, 1.92), (0.001, 1.92)], dk, n=80)
    for k in range(14):                            # 등피를 무는 톱니
        a = 2 * np.pi * k / 14
        tube("Pr%d" % k, np.array([(0.47 * np.cos(a), 0.47 * np.sin(a), 1.80), (0.49 * np.cos(a), 0.49 * np.sin(a), 1.92), (0.44 * np.cos(a), 0.44 * np.sin(a), 2.02)]), 0.022, dk, n=6)
    tube("Wk", np.array([(0.33, 0, 1.60), (0.62, 0, 1.60)]), 0.035, dk, n=8)
    lathe("Kn", [(0.001, 0.10), (0.15, 0.09), (0.16, 0.0), (0.001, -0.01)], dk, n=24, at=(0.62, 0, 1.60), R=basis(A(1, 0, 0), A(0, 0, 1)))
    flame("Fl", A(0, 0, 1.92), 0.78, 0.19, fl, rf, 0.05)
    tube("Hd", spline([(-0.95, 0, 1.14), (-1.42, 0, 1.18), (-1.52, 0, 0.78), (-1.20, 0, 0.62), (-0.86, 0, 0.74)], 50), 0.065, br, n=12)
    room(*[(s * r, 0, z) for r, z in G for s in (-1, 1)], (-1.5, 0, 2.4), (1.5, 0, 2.4))

    def over(O):
        glass(O, G, w=11, shine=((-0.80, 0.22, 0.52, 8), (0.80, 0.25, 0.42, 6), (-0.70, 0.72, 0.92, 6)))
        a = np.linspace(0, 2 * np.pi, 40)
        from gear import stroke
        stroke(O, px(np.stack([0.37 * np.cos(a), 0.37 * np.sin(a), 0 * a + 3.72], -1)), [7, 9, 7])

    def draw(B):
        c = px(A(0, 0, 2.32))[0]
        r0 = px(A(0.80, 0, 2.32))[0][0] - c[0]
        rays(B, c, [(s + b, 0, L) for s in (0, 180) for b, L in ((0, 85), (20, 55), (-20, 55), (40, 70))], r0, 9)
    return marks(draw, over)
