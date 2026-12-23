# -*- coding: utf-8 -*-
"""유성우 — 꼬리를 끄는 별 다섯이 저마다 다른 높이에 매달린 모빌"""
import numpy as np
from lib import ball, mat, rot, spline, tube
from props import A, STAND, brass, hoop, look, red, wood
from stars import flat_star


def build():
    look(el=8, side=0.73, fill=0.95, ground=False)
    br = brass("Star", 0.86, axis=(0.3, 0.2, 1), sep=0.9)
    oak = wood("Hoop", 0.40, hd=True)
    tl = mat("Tail", 0.30, 0.6, hd=True, sep=0.8, line=0.8)
    th = mat("Th", 0.05, 0.8, hatch=False, line=0.5)
    hoop("Hoop", A(0, 0, 3.6), np.eye(3), 1.55, 0.085, oak)
    for g in (30, 120):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0) * 1.55
        tube("B%d" % g, np.array([A(0, 0, 3.6) - d, A(0, 0, 3.6) + d]), 0.055, oak, n=10)
    for g in (30, 120, 210, 300):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0) * 1.5
        tube("C%d" % g, np.array([d + A(0, 0, 3.65), A(0, 0, 4.5)]), 0.028, red("Rc%d" % g), n=8)
    hoop("Ring", A(0, 0, 4.66), STAND, 0.17, 0.05, br)
    for i, (x, y, z, k) in enumerate(((-1.40, -0.3, 1.75, 0.46), (-0.62, -0.7, 0.72, 0.56), (0.14, 0.2, 2.10, 0.42), (0.62, -0.7, 1.10, 0.50), (1.36, -0.2, 0.35, 0.44))):
        c = A(x, y, z)
        flat_star("S%d" % i, c, k, br, STAND @ rot((0, 0, 1), 12 * (i % 3) - 10), half=0.07)
        tube("T%d" % i, np.array([c + A(0, 0.02, k * 0.6), A(x, y, 3.6)]), 0.016, th, n=6)
        for j, (dx, dz, w) in enumerate(((0.62, 0.92, 0.055), (0.80, 0.66, 0.045), (0.36, 0.98, 0.040))):   # 뒤로 뻗은 꼬리 살
            q = c + A(0, 0.06, 0)
            tube("L%d%d" % (i, j), spline([q + A(dx, 0, dz) * k * 0.45, q + A(dx * 1.1, 0, dz) * k * 1.1, q + A(dx * 1.45, 0, dz * 1.12) * k * (1.75 - 0.2 * j)], 16), np.linspace(w, 0.006, 16), tl, n=8)
