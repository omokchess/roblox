# -*- coding: utf-8 -*-
"""용광로 별 — 삼발이에 앉은 도가니에 쇳물이 넘칠 듯 차 있고, 별 하나가 그 속에서 녹는다"""
import numpy as np
from lib import lathe, mat, rot, tube, noise3, grid
from props import A, STAND, hoop, iron, look, marks, pen, red
from stars import flame, flat_star


def build():
    look(el=20, side=0.62, fill=0.94)
    clay = mat("Clay", 0.44, 0.85, axis=(0, 0, 1), sep=0.95)
    ir = iron("Iron", 0.26)
    hot = mat("Hot", 1.0, 1.0, hatch=False, glow=2.0, line=0.9)
    st = mat("Star", 0.90, 0.5, axis=(0.3, 0.2, 1), sep=0.95)
    fl = mat("Fl", 1.0, 1.0, hatch=False, glow=2.0, line=1.2)
    rf = mat("Rf", 0.5, 0.8, hd=True, red=True, sep=0.85, crease=False)
    lathe("Pot", [(0.001, 1.10), (0.62, 1.10), (0.78, 1.22), (1.12, 2.0), (1.26, 2.75), (1.40, 2.85), (1.40, 3.0), (1.26, 3.04), (1.16, 2.98), (1.12, 2.7)], clay, n=140)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)[None]
    r = np.linspace(0.01, 1.20, 30)[:, None]
    n = noise3(np.stack([r * np.cos(a), r * np.sin(a), 0 * r * a], -1), 2.2, 4)
    grid("Melt", np.stack([r * np.cos(a), r * np.sin(a), 3.03 + 0.10 * (1 - (r / 1.2) ** 6) + 0.03 * n], -1), hot, cu=True)
    lathe("Band", [(1.165, 2.12), (1.215, 2.14), (1.235, 2.24), (1.19, 2.26)], red(), n=130)
    flat_star("Star", A(0.02, -0.05, 3.52), 0.80, st, STAND @ rot((0, 0, 1), -14), half=0.10)
    hoop("Hp", A(0, 0, 1.42), np.eye(3), 0.96, 0.075, ir)
    for g in (215, 325, 90):
        d = A(np.cos(np.radians(g)), np.sin(np.radians(g)), 0)
        tube("Lg%d" % g, np.array([d * 0.96 + A(0, 0, 1.44), d * 1.12 + A(0, 0, 0.6), d * 1.32 + A(0, 0, 0.06)]), 0.085, ir, n=12)
    for x, y, h, w, b in ((-0.42, -0.2, 0.85, 0.26, -0.1), (0.02, -0.3, 1.02, 0.30, 0.1), (0.46, -0.2, 0.80, 0.25, 0.1)):
        flame("F%g" % x, (x, y, 0.03), h, w, fl, rf, b)

    def draw(B):
        for x, z in ((-1.15, 3.35), (-0.92, 3.75), (0.95, 3.75), (1.18, 3.35)):
            pen(B, [(x, 0, z), (x + 0.10, 0, z + 0.2), (x - 0.06, 0, z + 0.4), (x + 0.04, 0, z + 0.6)], (1, 9, 8, 1))
    return marks(draw)
