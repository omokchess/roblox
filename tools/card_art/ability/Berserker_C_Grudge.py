# -*- coding: utf-8 -*-
"""앙심 — 건드린 밀짚 벌통. 맞은 만큼 벌이 몰려나온다"""
import numpy as np
from gear import black
from lib import ball, lathe, mat, spline
from props import pen, marks, red, STAND, look, cutout, oval, board, beam, basis, A, wood, hoop, unit


def build():
    look(el=11, side=0.70, fill=0.93)
    stw = mat("Straw", 0.80, 0.9, axis=(0, 0, 1), sep=0.95)
    oak = wood("Oak", 0.40, axis=(0.2, 1, 0.3))
    ink = black("In", 0.6)
    pale = mat("Bee", 0.92, 0.7, axis=(1, 0, 0), sep=0.8, line=0.8)
    wg = mat("Wing", 1.0, 0.8, hatch=False, line=0.7)
    rd = red()
    z = np.linspace(0, 1, 260)
    prof = spline([(1.20, 0, 0), (1.28, 0.5, 0), (1.16, 1.1, 0), (0.78, 1.66, 0), (0.30, 1.98, 0), (0.05, 2.05, 0)], 260)[:, :2]
    nrm = unit(np.stack([np.gradient(prof[:, 1]), -np.gradient(prof[:, 0])], -1))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    p = prof + nrm * (0.075 * np.abs(np.sin(np.pi * s / 0.215)))[:, None]             # 감아 올린 짚 똬리
    p[:, 0] = np.maximum(p[:, 0], 0.001)
    Z = 0.62
    lathe("Skep", p, stw, n=170, at=(0, 0, Z))
    lathe("Knob", [(0.12, 2.02), (0.15, 2.12), (0.10, 2.24), (0.001, 2.27)], stw, n=40, at=(0, 0, Z))
    cutout("Door", oval((0, 0), 0.30, 0.24, a0=0, a1=360), 0.05, ink, STAND, at=(0, -1.30, Z + 0.24), r=0.01)
    hoop("DoorR", (0, -1.33, Z + 0.24), np.stack([A(1, 0, 0), A(0, 0, 0.82), A(0, -1, 0)], 1), 0.32, 0.055, rd)
    board("Top", (3.2, 2.9, 0.16), oak, at=(0, 0, Z - 0.09), seed=3)
    for x in (-1.25, 1.25):
        for y in (-1.1, 1.1):
            beam("L%g%g" % (x, y), A(x, y, Z - 0.1), A(x * 1.12, y * 1.05, 0), (0.17, 0.17), oak)
    bees = ((-1.05, -1.7, 1.55, 160, 1.25), (0.95, -1.8, 1.20, 20, 1.3), (-1.75, -1.2, 2.35, 130, 1.1), (1.75, -1.2, 2.20, 45, 1.15), (0.15, -1.9, 1.62, 75, 1.15), (-0.85, -0.6, 3.15, 110, 1.0), (0.95, -0.6, 3.10, 60, 1.05))
    for i, (x, y, zz, g, k) in enumerate(bees):
        g = np.radians(g)
        d = unit(A(np.cos(g), -0.15, np.sin(g)))
        R = basis(d, A(0, 0, 1) if abs(d[2]) < 0.8 else A(-1, 0, 0))
        o = A(x, y, zz)
        k *= 0.17
        for j, (t, rr, m) in enumerate(((1.25, 0.62, ink), (0.55, 0.80, pale), (-0.10, 0.86, ink), (-0.72, 0.78, pale), (-1.28, 0.52, ink))):
            ball("B%d%d" % (i, j), o + d * t * k, rr * k, m, 14)
        up = R[:, 0]
        for q in (-1, 1):
            w = unit(up * 1.0 + d * (-0.85 if q > 0 else 0.15))
            lathe("W%d%d" % (i, q), [(0.001, 0), (0.30 * k, 0.5 * k), (0.62 * k, 1.5 * k), (0.60 * k, 2.2 * k), (0.30 * k, 2.75 * k), (0.001, 2.9 * k)], wg, n=30, at=o + d * 0.35 * k + up * 0.5 * k, R=basis(w, A(0, -1, 0.2)) @ np.diag([0.2, 1, 1]), smooth_prof=24)

    def draw(B):                                   # 날아온 자취
        for x, y, zz, g, k in bees:
            g = np.radians(g)
            d = A(np.cos(g), 0, np.sin(g))
            for j in range(3):
                q = A(x, y, zz) - d * (0.42 + 0.17 * j)
                pen(B, [q, q - d * 0.045, q - d * 0.09], (6, 6, 5))
    return marks(draw)
