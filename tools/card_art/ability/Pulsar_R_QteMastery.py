# -*- coding: utf-8 -*-
"""정밀 조율 — 눈금판의 바늘을 맞추는 둥근 머리 나무 라디오"""
import numpy as np
from lib import ball, lathe, mat, tube
from props import A, STAND, arcs, board, brass, cutout, look, marks, red, room, wood
from gear import black


def build():
    look(el=8, az=-14, side=0.64, fill=0.95, violet=True)
    oak = wood("Case", 0.44, axis=(0.1, 0.4, 1))
    lt = wood("Front", 0.66, axis=(0.1, 0.4, 1))
    cl = mat("Cloth", 0.62, 1.0, axis=(0.6, 0.2, 0.6), sep=0.85, crease=False)
    fc = mat("Dial", 1.0, 0.9, axis=(0.3, 0.2, 1), sep=1.25, crease=False)
    br = brass("Brass", 0.70)
    ink = black("Ink", 0.5)
    arch = lambda w, h, k=1.0, n=40: [(-w, 0), (w, 0)] + [(w * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.8, h + k * w * np.sin(t)) for t in np.linspace(0.03, np.pi - 0.03, n)]
    cutout("Case", arch(1.32, 1.72, 1.05), 0.55, oak, STAND, at=(0, 0, 0.14), vox=0.024, r=0.06)
    cutout("Front", arch(1.16, 1.66, 1.05), 0.03, lt, STAND, at=(0, -0.56, 0.20), vox=0.016)
    board("Foot", (2.9, 1.3, 0.16), oak, at=(0, 0, 0.08), seed=3)
    c = A(0, -0.62, 2.02)
    cutout("Cloth", [(0.80 * np.cos(t), 0.80 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 60, endpoint=False)], 0.02, cl, STAND, at=c, vox=0.014)
    for x in (-0.48, -0.16, 0.16, 0.48):           # 소리 구멍의 살
        h = 0.80 * np.sqrt(1 - (x / 0.80) ** 2)
        tube("Fr%g" % x, np.array([c + A(x, -0.04, -h), c + A(x, -0.05, 0), c + A(x, -0.04, h)]), 0.060, oak, n=10)
    a = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    tube("Rg", c + np.stack([0.82 * np.cos(a), 0 * a - 0.03, 0.82 * np.sin(a)], -1), 0.065, oak, closed=True, n=10)
    d = A(0, -0.62, 0.92)
    half = [(0.56 * np.cos(t), 0.56 * np.sin(t) * 0.85) for t in np.linspace(0, np.pi, 30)]
    cutout("Dial", half, 0.02, fc, STAND, at=d - A(0, 0, 0.18), vox=0.010)
    q = np.array([(x, 0, z) for x, z in half + [half[0]]])
    tube("Dr", d - A(0, 0.02, 0.18) + q, 0.035, br, n=8)
    o = d - A(0, 0.03, 0.14)
    for i in range(9):
        t = np.radians(18 + 18 * i)
        u = A(np.cos(t), 0, np.sin(t) * 0.85)
        tube("Tk%d" % i, np.array([o + u * 0.38, o + u * 0.47]), 0.013, ink, n=6)
    t = np.radians(66)
    tube("Nd", np.array([o - A(0, 0.02, 0), o + A(np.cos(t), -0.03, np.sin(t) * 0.85) * 0.46]), [0.034, 0.014], red("Nd"), n=8)
    for x, k, m in ((-0.72, 0.17, ink), (0.0, 0.21, red("Kn", hd=False, axis=(0.3, 0.2, 1))), (0.72, 0.17, ink)):
        lathe("Kb%g" % x, [(k, 0.0), (k, 0.14), (k * 0.86, 0.20), (0.001, 0.21)], m if x == 0 else mat("Kb%g" % x, 0.2, 0.4, axis=(0.3, 0.2, 1), sep=0.8), n=30, at=(x, -0.60, 0.44), R=STAND)
    room((0, 0, 3.55), (1.75, 0, 2.6), (-1.75, 0, 2.6))

    def draw(B):
        C = A(0, 0, 2.0)
        arcs(B, C, A(1, 0, 0), A(0, 0, 1), [(1.60, 22, 50, 10), (1.80, 27, 45, 8), (1.60, 130, 158, 10), (1.80, 135, 153, 8)])
    return marks(draw)
