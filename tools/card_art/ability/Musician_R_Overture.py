# -*- coding: utf-8 -*-
"""자장가 — 천천히 흔들리는 요람. 가장 가까운 것부터 잠든다"""
import numpy as np
from carve import ell, sdf
from lib import grid, mat, noise3, tube
from props import plate, marks, arcs, red, look, cutout, board, beam, strip, basis, A, wood, rot


def build():
    look(el=17, az=-28, side=0.72, fill=0.93)
    oak = wood("Oak", 0.50, axis=(0.2, 0.3, 1), sep=0.95)
    dk = wood("Dk", 0.32, axis=(0.2, 0.3, 1))
    cl = mat("Cl", 0.96, 0.9, axis=(0.3, 1, 0.2), sep=1.2, crease=False)
    rd = red()
    tl = rot((1, 0, 0), 0)
    L = 3.0
    z0, z1 = 0.62, 1.55
    w0, w1 = 0.62, 0.88
    t = np.arctan2(w1 - w0, z1 - z0)
    for s in (-1, 1):                              # 벌어진 옆널
        R = np.stack([A(1, 0, 0), A(0, s * np.sin(t), np.cos(t)), A(0, -np.cos(t), s * np.sin(t))], 1)
        board("Sd%d" % s, (L, 0.98, 0.09), oak, R=R, at=A(0, s * (w0 + w1) / 2, (z0 + z1) / 2), seed=s + 3)
        tube("Rl%d" % s, np.array([(-L / 2, s * (w1 + 0.02), z1 + 0.03), (L / 2, s * (w1 + 0.02), z1 + 0.03)]), 0.065, dk, n=12)
    X = basis(A(1, 0, 0), A(0, 1, 0))              # 국소 x=y축, y=z축
    cutout("Foot", [(-w0, z0), (w0, z0), (w1, z1 + 0.05), (0.5, z1 + 0.20), (0, z1 + 0.27), (-0.5, z1 + 0.20), (-w1, z1 + 0.05)], 0.06, oak, X, at=(-L / 2, 0, 0), r=0.02)
    arch = [(-w0, z0), (w0, z0), (w1, z1)] + [(0.92 * np.cos(a), 1.80 + 0.92 * np.sin(a)) for a in np.linspace(0, np.pi, 24)] + [(-w1, z1)]
    cutout("Head", arch, 0.06, oak, X, at=(L / 2, 0, 0), r=0.02)
    a = np.linspace(-0.12, np.pi + 0.12, 60)       # 머리맡 덮개
    u = np.linspace(L / 2 - 1.10, L / 2 + 0.02, 24)
    grid("Hood", np.stack([np.repeat(u[:, None], 60, 1), 0.95 * np.cos(a) * np.ones((24, 1)), 1.80 + 0.95 * np.sin(a) * np.ones((24, 1))], -1), oak, hd="u", solid=0.06)
    tube("HdR", np.stack([0 * a + u[0], 0.96 * np.cos(a), 1.80 + 0.96 * np.sin(a)], -1), 0.055, dk, n=10)
    sdf("Bl", lambda P: ell(P, (-0.25, 0, 1.38), (1.30, 0.80, 0.40)), A(-1.6, -0.85, 1.1), A(1.1, 0.85, 1.85), 0.02, cl, disp=lambda V: 0.03 * noise3(V * A(1, 2, 1), 1.8, 3))
    sdf("Pw", lambda P: ell(P, (1.02, 0, 1.62), (0.40, 0.62, 0.22)), A(0.55, -0.7, 1.35), A(1.48, 0.7, 1.9), 0.018, cl)
    strip("Hem", [(0.42, -0.78, 1.52), (0.40, -0.45, 1.74), (0.40, 0, 1.81), (0.40, 0.45, 1.74), (0.42, 0.78, 1.52)], (1, 0, 0), 0.10, rd, solid=0.02)
    q = []                                         # 발치 널의 별
    for i in range(10):
        b = np.pi / 2 + np.pi * i / 5
        q.append(((0.26, 0.11)[i % 2] * np.cos(b), (0.26, 0.11)[i % 2] * np.sin(b)))
    cutout("Star", q, 0.02, dk, basis(A(-1, 0, 0), A(0, -1, 0)), at=(-L / 2 - 0.07, 0, 1.20), r=0.006)
    for x in (-1.05, 1.05):                        # 흔들 다리
        plate("Rk%g" % x, [(-1.35, 0.42), (-0.75, 0.16), (0, 0.10), (0.75, 0.16), (1.35, 0.42)], [0.07, 0.11, 0.13, 0.11, 0.07], 0.07, dk, X, at=(x, 0, 0), r=0.03)
        for s in (-1, 1):
            beam("Pt%g%d" % (x, s), A(x, s * 0.50, 0.14), A(x, s * 0.60, 0.75), (0.15, 0.12), dk, face=(1, 0, 0))

    def draw(B):
        c = A(-1.05, 0, 2.0)
        arcs(B, c, A(0, -1, 0), A(0, 0, 1), [(2.12, -62, -40, 9), (2.12, 220, 242, 9), (2.34, -58, -44, 7), (2.34, 224, 238, 7)])
    return marks(draw)
