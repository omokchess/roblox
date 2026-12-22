# -*- coding: utf-8 -*-
"""고정 — 삼각대에 단단히 물려 하늘 한 곳만 겨누는 놋쇠 망원경"""
import numpy as np
from lib import ball, lathe, mat, spline, tube, unit
from props import A, basis, beam, brass, iron, look, red, shaft, wood


def build():
    look(el=8, side=0.72, fill=0.95)
    br = brass("Tube", 0.70, sep=0.92, hd=True)
    dk = mat("Dark", 0.24, 0.4, 0.6, hd=True, sep=0.8)
    oak = wood("Leg", 0.44, axis=(0.3, 0.3, 1))
    ir = iron("Head", 0.34)
    gl = mat("Lens", 0.95, 0.2, axis=(0.3, 0.2, 1), sep=1.0)
    H = A(0, 0, 2.30)
    d = unit(A(0.80, -0.28, 0.50))
    R = basis(d, A(0, 0, 1))
    C = H + A(0, 0, 0.42)
    k = lambda nm, p, m: lathe(nm, p, m, n=90, at=C, R=R)
    k("Main", [(0.33, -0.75), (0.33, 1.55), (0.36, 1.56)], br)
    k("Hood", [(0.40, 1.50), (0.44, 1.52), (0.44, 2.02), (0.40, 2.05), (0.36, 2.0), (0.36, 1.9)], dk)
    k("Lens", [(0.38, 1.92), (0.22, 1.97), (0.001, 1.99)], gl)
    k("Draw", [(0.24, -1.35), (0.24, -0.70), (0.34, -0.74)], br)
    k("Ring1", [(0.33, -0.78), (0.385, -0.74), (0.385, -0.62), (0.33, -0.58)], dk)
    k("Eye", [(0.001, -1.75), (0.12, -1.75), (0.18, -1.70), (0.15, -1.55), (0.17, -1.40), (0.27, -1.38), (0.27, -1.30), (0.24, -1.28)], dk)
    k("Band", [(0.335, 0.62), (0.375, 0.65), (0.375, 0.80), (0.335, 0.83)], red())
    for z in (-0.18, 0.22):
        k("Cl%g" % z, [(0.33, z - 0.08), (0.40, z - 0.06), (0.40, z + 0.06), (0.33, z + 0.08)], ir)
    shaft("Head", [(0.001, -0.20), (0.30, -0.20), (0.34, -0.14), (0.30, -0.02), (0.14, 0.04), (0.12, 0.14), (0.001, 0.14)], ir, at=H, smooth=0)
    tube("Knob", np.linspace(H + A(0.2, -0.2, -0.08), H + A(0.55, -0.42, -0.10), 8), 0.05, ir, n=10)
    ball("Kn", H + A(0.60, -0.45, -0.10), 0.11, br, n=16)
    for i, g in enumerate((205, 330, 85)):
        e = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        n = A(-e[1], e[0], 0)
        t, f = H + e * 0.22 + A(0, 0, -0.14), e * 1.35 + A(0, 0, 0.14)
        for s in (-1, 1):
            beam("L%d%d" % (i, s), t + n * s * 0.13, t + (f - t) * 0.66 + n * s * 0.07, (0.09, 0.13), oak, face=e)
        beam("F%d" % i, t + (f - t) * 0.50, f, (0.13, 0.13), oak, face=e)
        shaft("Sp%d" % i, [(0.001, -0.14), (0.03, -0.04), (0.10, 0.04), (0.10, 0.12), (0.001, 0.14)], ir, at=f, n=24, smooth=0)
    a = np.linspace(0, 2 * np.pi, 4)
    ends = [A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0) * 0.80 + A(0, 0, 1.10) for g in (205, 330, 85)]
    for i in range(3):
        tube("Ch%d" % i, spline([ends[i], (ends[i] + ends[(i + 1) % 3]) / 2 - A(0, 0, 0.12), ends[(i + 1) % 3]], 20), 0.024, dk, n=6)
