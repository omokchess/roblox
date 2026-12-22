# -*- coding: utf-8 -*-
"""거짓 틈 — 한 뼘만 열어 둔 장지문. 틈 안은 캄캄하고, 문고리의 붉은 술이 손짓한다"""
import numpy as np
from lib import ball, mat, tube
from props import A, beam, board, look, marks, paper, pen, red, wood
from gear import black


def build():
    look(el=9, az=-13, side=0.67, fill=0.94)
    fr = wood("Frame", 0.34, axis=(0.2, 0.3, 1), sep=0.85)
    lat = wood("Lattice", 0.42, axis=(0.2, 0.3, 1), sep=0.8)
    pap = paper("Paper", 1.0, axis=(0.1, 0.2, 1), sep=1.2)
    H, W = 3.3, 1.42
    beam("Sill", A(-1.95, 0, 0.09), A(1.95, 0, 0.09), (0.18, 0.62), fr)
    beam("Head", A(-1.95, 0, H + 0.30), A(1.95, 0, H + 0.30), (0.26, 0.55), fr)
    for s in (-1, 1):
        beam("Jamb%d" % s, A(s * 1.86, 0, 0), A(s * 1.86, 0, H + 0.2), (0.20, 0.5), fr)
    board("Dark", (3.6, 0.04, H), black("Night"), at=(0, 0.30, H / 2 + 0.1), grain=0)
    for k, (x0, y) in enumerate(((-1.76, -0.06), (0.36, 0.10))):
        z0, z1 = 0.20, H + 0.16
        board("Pap%d" % k, (W - 0.1, 0.03, z1 - z0 - 0.1), pap, at=(x0 + W / 2, y + 0.03, (z0 + z1) / 2), grain=0)
        for x in (x0 + 0.06, x0 + W - 0.06):
            beam("St%d%g" % (k, x), A(x, y, z0), A(x, y, z1), (0.12, 0.13), fr)
        for z in (z0 + 0.06, z1 - 0.06):
            beam("Ra%d%g" % (k, z), A(x0, y, z), A(x0 + W, y, z), (0.12, 0.13), fr)
        board("Skirt%d" % k, (W - 0.2, 0.05, 0.62), fr, at=(x0 + W / 2, y - 0.01, z0 + 0.42), seed=k)
        for i in (1, 2):
            x = x0 + 0.1 + (W - 0.2) * i / 3
            beam("Lv%d%d" % (k, i), A(x, y - 0.02, z0 + 0.7), A(x, y - 0.02, z1 - 0.1), (0.045, 0.06), lat)
        for i in range(1, 6):
            z = z0 + 0.72 + (z1 - z0 - 0.84) * i / 6
            beam("Lh%d%d" % (k, i), A(x0 + 0.1, y - 0.02, z), A(x0 + W - 0.1, y - 0.02, z), (0.045, 0.06), lat)
    rd = red()
    p = A(-0.42, -0.16, 1.62)
    ball("Pull", p, 0.095, rd, n=14)
    tube("Cd", np.array([p, p + A(0.01, -0.03, -0.18), p + A(0, -0.03, -0.32)]), 0.03, rd, n=8)
    for i in range(7):
        x = (i - 3) * 0.03
        tube("Ts%d" % i, np.array([p + A(x * 0.4, -0.03, -0.30), p + A(x * 1.3, -0.05, -0.55), p + A(x * 1.8, -0.03, -0.82)]), 0.022, rd, n=6)
