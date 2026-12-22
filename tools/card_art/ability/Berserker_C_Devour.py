# -*- coding: utf-8 -*-
"""포식 — 사과가 수북하게 쌓인 여물통. 하나는 벌써 베어 물었다"""
import numpy as np
from bloom import sheet
from carve import sdf
from lib import lathe, mat, spline, tube
from props import look, cutout, board, beam, basis, A, wood, rot


def build():
    look(el=17, az=-16, side=0.67, fill=0.90)
    oak = wood("Oak", 0.48, axis=(0.1, 0.3, 1))
    ap = mat("Apple", 0.86, 0.35, 0.05, axis=(0, 0.15, 1), sep=1.0, crease=False)
    ra = mat("RedA", 0.40, 0.4, axis=(0, 0.15, 1), red=True, sep=0.9, crease=False)
    fl = mat("Flesh", 1.0, 0.9, axis=(0.3, 1, 0.2), sep=1.2)
    sk = wood("Stalk", 0.2, hd=True)
    lf = mat("Leaf", 0.45, 0.7, hd=True, sep=0.8, crease=False)
    L = 3.5
    for s in (-1, 1):                              # 비스듬한 옆널
        t = np.radians(24)
        R = np.stack([A(1, 0, 0), A(0, s * np.sin(t), np.cos(t)), A(0, -np.cos(t), s * np.sin(t))], 1)
        for k in range(2):
            board("Sd%d%d" % (s, k), (L, 0.50, 0.09), oak, R=R, at=A(0, s * 0.46, 0.62) + R @ A(0, 0.25 + 0.51 * k, 0), seed=k + 3 * s)
    for x in (-L / 2 + 0.12, L / 2 - 0.12):        # 마구리와 다리
        cutout("En%g" % x, [(-0.44, 0.60), (0.44, 0.60), (0.92, 1.66), (-0.92, 1.66)], 0.05, oak, basis(A(1, 0, 0), A(0, 1, 0)), at=(x, 0, 0), r=0.02)
        for s in (-1, 1):
            beam("Lg%g%d" % (x, s), A(x * 0.93, s * 0.42, 1.0), A(x * 0.93, s * 0.66, 0), (0.18, 0.16), oak, face=(1, 0, 0))
    board("Bt", (L, 0.9, 0.08), oak, at=(0, 0, 0.62), seed=9)

    def apple(nm, c, r, m, R=np.eye(3), leaf=False):
        t = np.linspace(0, np.pi, 40)
        q = (1 + 0.10 * np.sin(t) - 0.42 * np.exp(-(t / 0.34) ** 2) - 0.20 * np.exp(-((np.pi - t) / 0.30) ** 2)) * r
        lathe(nm, np.stack([q * np.sin(t) * (1.04 - 0.08 * (t / np.pi)), q * np.cos(t) * 0.96], -1), m, n=60, at=c, R=R)
        top = np.asarray(c) + R @ A(0, 0, 0.52 * r)
        tube(nm + "K", spline([top, top + R @ A(0.03, 0, 0.36 * r), top + R @ A(0.12 * r, 0, 0.70 * r)], 10), 0.028, sk, n=8)
        if leaf:
            sheet(nm + "L", [top + R @ A(0.02, 0, 0.45 * r), top + R @ A(0.45 * r, -0.05, 0.75 * r), top + R @ A(0.95 * r, -0.05, 0.60 * r)], (0, -0.6, 1), [0.01, 0.11, 0.008], lf, vein=35, ridge=0.01)
    P = ((-1.32, -0.35, 1.60), (-0.72, -0.42, 1.66), (-0.12, -0.40, 1.68), (0.50, -0.42, 1.66), (1.12, -0.38, 1.62), (-1.05, 0.30, 1.72), (-0.42, 0.25, 1.80), (0.20, 0.25, 1.82), (0.82, 0.28, 1.76), (1.35, 0.25, 1.62),
         (-0.78, -0.08, 2.10), (-0.16, -0.12, 2.20), (0.46, -0.10, 2.16), (0.98, 0.0, 2.02), (0.14, 0.02, 2.62))
    for i, c in enumerate(P):
        apple("A%d" % i, c, 0.33 + 0.02 * (i % 3), ra if i in (3, 10) else ap, rot((0, 1, 0), 17 * ((i * 7) % 5 - 2)) @ rot((1, 0, 0), 11 * ((i * 3) % 4)), leaf=i in (14, 5, 9))
    # 바닥의 베어 문 사과
    bc = A(0.85, -1.45, 0.36)
    t = lambda q: q

    def bit(V):
        x, y, z = V.T
        r = np.linalg.norm(V, axis=-1)
        th = np.arccos(np.clip(z / (r + 1e-6), -1, 1))
        q = (1 + 0.10 * np.sin(th) - 0.42 * np.exp(-(th / 0.34) ** 2)) * 0.37
        d = (r - q) * 0.8
        for c, rr in (((-0.30, -0.22, 0.14), 0.17), ((-0.34, -0.16, -0.08), 0.17), ((-0.20, -0.32, -0.02), 0.15)):
            d = np.maximum(d, rr - np.linalg.norm(V - A(*c), axis=-1))
        return d
    sdf("Bit", bit, A(-0.45, -0.45, -0.45), A(0.45, 0.45, 0.45), 0.0105, ap, at=bc, m2=fl, pick=lambda V: np.linalg.norm(V, axis=-1) < 0.335)
    tube("BitK", spline([bc + A(0, 0, 0.20), bc + A(0.03, 0, 0.34), bc + A(0.10, 0, 0.46)], 10), 0.026, sk, n=8)
