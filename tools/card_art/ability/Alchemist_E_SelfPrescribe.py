# -*- coding: utf-8 -*-
"""과다복용 — 부리를 서로의 배에 물린 쌍둥이 증류병. 한 병의 약이 다른 병으로 돌아 두 번 걸러진다"""
import numpy as np
from gear import px, stroke
from glassware import clear, glass, glint, lip, liquid
from lib import lathe, mat, spline, tube
from props import A, look, marks, red, wood


def build():
    look(el=9, side=0.69, fill=0.90)
    gl = clear()
    dk = mat("Liq", 0.14, 0.3, axis=(0, 0, 1), sep=0.9, crease=False)
    lt = mat("LiqTop", 0.75, 0.3, axis=(0.1, 1, 0.1), sep=1.0)
    oak = wood("Ring", 0.40, axis=(0, 0, 1))
    P = [(0.02, 0.12), (0.45, 0.12), (0.80, 0.35), (0.98, 0.75), (1.0, 1.10), (0.86, 1.50), (0.58, 1.80), (0.36, 2.02), (0.29, 2.30), (0.28, 2.62), (0.36, 2.85), (0.42, 3.05), (0.36, 3.28), (0.18, 3.42), (0.02, 3.46)]
    X = 1.28
    for s in (-1, 1):
        at = A(s * X, 0, 0)
        lathe("Rg%d" % s, [(0.40, 0), (0.86, 0), (0.90, 0.10), (0.80, 0.22), (0.62, 0.20), (0.40, 0.10)], oak, n=100, at=at)
        glass("G%d" % s, P, gl, at=at)
        liquid("L%d" % s, P, 1.02 if s < 0 else 0.86, dk, at=at, top=lt)
        lathe("Rd%d" % s, [(0.30, 2.34), (0.345, 2.40), (0.345, 2.52), (0.30, 2.58)], red("Rd%d" % s), n=60, at=at)
        q = spline([at + A(-s * 0.36, 0, 3.12), at + A(-s * 0.75, -0.45 * s, 3.02), at + A(-s * 1.25, -0.62 * s, 2.45), at + A(-s * 1.55, -0.50 * s, 1.95), at + A(-s * 1.78, -0.25 * s, 1.62)], 60)
        tube("Bk%d" % s, q, np.interp(np.linspace(0, 1, 60), [0, 0.4, 1], [0.20, 0.135, 0.085]), mat("Beak%d" % s, 0.97, 0.3, axis=(0.3, 0, 1), sep=1.2, crease=False), n=20)

    def over(O):
        for s in (-1, 1):
            glint(O, P, [(-0.80, 1.15, 1.75, 10), (-0.62, 1.20, 1.50, 7), (0.84, 1.10, 1.50, 7)], at=A(s * X, 0, 0))
    return marks(lambda B: None, over)
