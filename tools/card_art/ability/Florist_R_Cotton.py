# -*- coding: utf-8 -*-
"""목화 — 솜이 터진 목화 가지. 솜은 한곳에 몰아 준다"""
import numpy as np
from bloom import flower, frame, sheet
from greenery import field, greens, leaf, stem
from lib import ball, mat, unit
from props import A, bow, red


def build():
    field(el=6, side=0.68, fill=0.95, gamma=1.1)
    g = greens()
    co = mat("Cotton", 0.99, 0.95, axis=(0.2, 0.4, 1), sep=1.35, crease=False)
    br = mat("Bract", 0.24, 0.8, hd=True, sep=0.8, crease=False)
    c = stem("St", [(0.55, 0, -2.6), (0.28, 0, -1.5), (0.0, 0, -0.4), (0.05, 0, 0.6), (-0.05, 0, 1.35)], [0.10, 0.085, 0.06], g.st)
    s1 = stem("S1", [c[38], (0.62, -0.05, -0.55), (1.12, -0.10, 0.08)], [0.055, 0.045], g.st)
    s2 = stem("S2", [c[52], (-0.55, -0.05, 0.05), (-1.10, -0.10, 0.42)], [0.055, 0.045], g.st)
    s3 = stem("S3", [c[22], (-0.25, -0.05, -1.35), (-0.85, -0.10, -1.05)], [0.050, 0.040], g.st)
    for i, (p, ax, k) in enumerate(((c[-1], A(-0.05, -0.35, 1), 1.0), (s1[-1], A(0.5, -0.45, 0.8), 0.92), (s2[-1], A(-0.5, -0.45, 0.75), 0.95), (s3[-1], A(-0.6, -0.5, 0.6), 0.66))):
        ax = unit(ax)
        R = frame(ax)
        # 말라 벌어진 꼬투리 다섯 갈래
        flower("Br%d" % i, p, ax, 5, [(0.04, 0.0), (0.34, 0.12), (0.62, 0.46), (0.84, 0.62)], [0.06, 0.24, 0.20, 0.006], br, phase=18, jit=0.3, seed=i, k=k, cup=0.4, vein=14, ns=44, nt=19, solid=0.03)
        for j in range(5):                         # 솜 네댓 뭉치
            a = 2 * np.pi * (j + 0.5) / 5
            q = p + R @ A(0.34 * np.cos(a), 0.34 * np.sin(a), 0.46) * k
            ball("Cb%d%d" % (i, j), q, 0.34 * k, co, 34, noise=0.22, seed=i * 7 + j)
        ball("Cc%d" % i, p + R @ A(0, 0, 0.70) * k, 0.36 * k, co, 34, noise=0.22, seed=i * 7 + 6)
    L = [0.03, 0.30, 0.36, 0.22, 0.012]
    for i, (p, d, up) in enumerate(((c[30], A(1, -0.1, 0.05), (0, -0.9, 0.5)), (c[12], A(-1, -0.1, 0.0), (0, -0.9, 0.5)))):      # 세 갈래 잎
        d = unit(d)
        n = unit(A(*up))
        s = np.cross(n, d)
        b = p + d * 0.32
        stem("Lp%d" % i, [p, p + d * 0.16 + A(0, 0, 0.05), b], [0.03, 0.026], g.st)
        for j, (e, k) in enumerate(((0.0, 1.0), (0.85, 0.78), (-0.85, 0.78))):
            w = unit(d + s * e)
            leaf("Lf%d%d" % (i, j), [b, b + w * 0.35 * k + n * 0.05, b + w * 0.72 * k + n * 0.04, b + w * 1.05 * k - A(0, 0, 0.05)], up, L, g.lf if j else g.lt, g.mid, k=0.72 * k)
    bow("Bow", c[8] + A(0, -0.16, 0), 0.55, red("Bow"), tails=((-0.55, -0.70), (0.60, -0.55)))
