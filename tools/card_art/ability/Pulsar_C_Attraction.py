# -*- coding: utf-8 -*-
"""인력 — 줄 끝의 자석에 끌려 떠오르는 나무 물고기(자석 낚시 놀이)"""
import numpy as np
from bloom import sheet
from gear import black
from lib import ball, lathe, mat, rot, spline, tube
from props import A, STAND, coil, cutout, hoop, iron, look, marks, pen, plate, red, wood, room


def build():
    look(el=8, side=0.73, fill=0.95, ground=False, violet=True)
    oak = wood("Rod", 0.46, hd=True)
    fs = wood("Fish", 0.66, axis=(0.9, 0.2, 0.3), sep=0.95)
    st = mat("Pole", 0.96, 0.3, 0.4, axis=(0.3, 0.2, 1), sep=0.9)
    th = mat("Line", 0.05, 0.8, hatch=False, line=0.6)
    ink = black("Ink", 0.6)
    rod = spline([(-1.95, 0, 0.75), (-1.05, 0, 2.05), (-0.20, 0, 3.05), (0.55, 0, 3.55), (1.05, 0, 3.58)], 100)
    tube("Rod", rod, np.linspace(0.105, 0.035, 100), oak, n=14)
    tube("Gp", rod[0:22], 0.135, iron("Gp", 0.22, hd=True), n=16)
    tube("Ln", np.array([rod[-1], rod[-1] - A(0, 0, 0.6), rod[-1] - A(0, 0, 1.02)]), 0.020, th, n=6)
    # 거꾸로 매달린 말굽자석
    c = A(1.05, 0, 2.12)
    hoop("Eye", c + A(0, 0, 0.46), STAND, 0.09, 0.035, st)
    U = spline([(-0.30, 0, -0.42), (-0.30, 0, 0.0), (-0.22, 0, 0.24), (0, 0, 0.34), (0.22, 0, 0.24), (0.30, 0, 0.0), (0.30, 0, -0.42)], 80) + c
    tube("Mg", U[10:70], 0.135, red("Mg"), n=16)
    for nm, q in (("a", U[:11]), ("b", U[69:])):
        tube("Pl" + nm, q, 0.137, st, n=16)
    # 나무 물고기: 코의 쇠고리가 자석 쪽으로 들린다
    M = STAND @ rot((0, 0, 1), 24)
    O = A(-0.10, 0, 0.42)
    P = lambda x, y, z=0.0: O + M @ A(x, y, z)
    t = np.linspace(0, np.pi, 30)
    body = [(1.15 * np.cos(a), 0.50 * np.sin(a) ** 0.9) for a in t] + [(-1.62, 0.52), (-1.46, 0.0), (-1.62, -0.52)] + [(1.15 * np.cos(a), -0.50 * np.sin(a) ** 0.9) for a in t[::-1]][1:-1]
    cutout("Fish", body[::-1], 0.15, fs, M, at=O, vox=0.017, r=0.05)
    cutout("Fin", [(-0.38, 0.42), (0.35, 0.46), (-0.30, 0.82), (-0.55, 0.78)], 0.06, fs, M, at=O, vox=0.012)
    ball("Ey", P(0.70, 0.12, 0.16), 0.085, ink, n=18)
    for i, x in enumerate((0.28, -0.08, -0.44)):   # 새긴 비늘 줄
        q = [P(x + 0.10 * np.cos(a), 0.30 * np.sin(a), 0.155) for a in np.linspace(-1.35, 1.35, 16)]
        tube("Sc%d" % i, np.array(q), 0.018, ink, n=6)
    hoop("Rg", P(1.28, 0.02, 0), M, 0.14, 0.040, st)
    room((1.6, 0, 0.4))

    def draw(B):
        a, b = P(1.40, 0.14), c + A(0, 0, -0.52)
        for s in (-0.30, 0.0, 0.30):               # 자석에서 고리로 당기는 힘
            pen(B, [b + A(s * 0.9, 0, 0), (a + b) / 2 + A(s * 0.8 + 0.02, 0, 0), a + A(s * 0.35 + 0.02, 0, 0.10)], (9, 8, 4), 14)
        for x, z, L in ((-1.05, -0.75, 0.34), (-0.60, -0.62, 0.34), (-0.15, -0.42, 0.34)):
            pen(B, [O + A(x, 0, z), O + A(x - 0.03, 0, z - L / 2), O + A(x - 0.08, 0, z - L)], (8, 8, 1), 12)
    return marks(draw)
