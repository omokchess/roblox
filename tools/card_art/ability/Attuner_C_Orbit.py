# -*- coding: utf-8 -*-
"""메라크의 궤도 — 고리를 겹쳐 하늘길을 본뜬 혼천의. 붉은 별 하나가 띠를 따라 돈다"""
import numpy as np
from lib import ball, grid, mat, rot, tube
from props import A, brass, hoop, look, red, shaft, wood, STAND


def build():
    look(el=14, side=0.66, fill=0.95)
    br = brass("Ring", 0.74, axis=(0.3, 0.2, 1), sep=0.85)
    dk = brass("Mer", 0.42, axis=(0.3, 0.2, 1), sep=0.85)
    oak = wood("Base", 0.38, axis=(0, 0, 1))
    C = A(0, 0, 2.35)

    def band(nm, r, w, M, m, h=0.0, t=0.05):
        a = np.linspace(0, 2 * np.pi, 160, endpoint=False)[None]
        z = np.linspace(-w, w, 5)[:, None]
        grid(nm, np.stack([r * np.cos(a) + 0 * z, r * np.sin(a) + 0 * z, h + z + 0 * a], -1) @ np.asarray(M).T + C, m, cu=True, hd=None, solid=t)
    T = rot((0, 1, 0), 24) @ rot((1, 0, 0), 8)      # 기운 축
    band("Eq", 1.22, 0.07, T, br)
    band("T1", 1.09, 0.045, T, br, 0.55)
    band("T2", 1.09, 0.045, T, br, -0.55)
    E = T @ rot((1, 0, 0), 23)
    band("Ec", 1.32, 0.13, E, br)
    hoop("M1", C, T @ STAND, 1.26, 0.045, dk)
    hoop("M2", C, T @ rot((0, 0, 1), 90) @ STAND, 1.26, 0.045, dk)
    band("Hz", 1.62, 0.055, np.eye(3), dk, t=0.16)
    hoop("Out", C, rot((0, 0, 1), 12) @ STAND, 1.46, 0.07, dk)
    ax = T @ A(0, 0, 1)
    tube("Ax", np.array([C - ax * 1.5, C, C + ax * 1.5]), 0.035, dk, n=10)
    ball("Core", C, 0.30, br, n=30)
    ball("Star", C + E @ A(1.34 * np.cos(np.radians(-58)), 1.34 * np.sin(np.radians(-58)), 0), 0.20, red("Red", hd=False, axis=(0.3, 0.2, 1)), n=26)
    shaft("Base", [(0.001, 0), (0.86, 0), (0.90, 0.07), (0.78, 0.18), (0.36, 0.28), (0.17, 0.44), (0.13, 0.62), (0.20, 0.72), (0.001, 0.78)], oak, n=90, smooth=0)
    for g in (45, 135, 225, 315):                  # 지평 고리를 받치는 네 팔
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        from lib import spline
        tube("Ar%d" % g, spline([A(0, 0, 0.66), d * 0.85 + A(0, 0, 0.72), d * 1.50 + A(0, 0, 1.35), d * 1.68 + A(0, 0, 2.28)], 40), 0.055, dk, n=10)
