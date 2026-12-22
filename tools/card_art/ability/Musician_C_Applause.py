# -*- coding: utf-8 -*-
"""갈채 — 무대 널 위에 던져진 꽃다발"""
import numpy as np
from bloom import sheet, flower
from lib import ball, grid, mat, tube
from props import red, look, bow, A, paper, unit


def build():
    look(el=34, side=0.72, fill=0.92)
    pe = mat("Pet", 0.97, 0.8, hd=True, sep=1.05, crease=False, line=0.85)
    dk = mat("Pet2", 0.42, 0.8, hd=True, sep=0.9, crease=False, line=0.85)
    lf = mat("Leaf", 0.30, 0.7, hd=True, sep=0.85, crease=False)
    ce = mat("Cen", 0.12, 0.8, sep=0.8)
    pp = paper("Wrap", 0.88, axis=(1, 0.5, 0.2), sep=1.15)
    sm = mat("Stem", 0.36, 0.7, hd=True, sep=0.8)
    rd = red()
    d = unit(A(-1, 0.42, 0.10))                    # 꽃이 왼쪽 위로
    s = unit(np.cross(A(0, 0, 1), d))
    u = np.cross(d, s)
    K = A(0.72, -0.30, 0.42)                       # 묶은 자리
    P = lambda a, b, c: K + d * a + s * b + u * c
    # 감싼 종이: 꽃 쪽으로 벌어진 고깔
    a = np.linspace(np.radians(150), np.radians(390), 90)
    t = np.linspace(0, 1, 40)[:, None]
    rr = 0.16 + 0.95 * t ** 0.9
    L = 1.75 * t + 0.16 * np.sin(a * 3.0) * t
    Q = K + L[..., None] * d + (rr * np.cos(a))[..., None] * s + (0.62 * rr * np.sin(a) + 0.05)[..., None] * u
    Q[..., 2] = np.maximum(Q[..., 2], 0.03)
    grid("Wrap", Q, pp, solid=0.02)
    F = ((1.72, 0.0, 0.62, 0.58, 0), (1.55, -0.62, 0.42, 0.50, 1), (1.55, 0.64, 0.46, 0.50, 1), (2.22, -0.34, 0.42, 0.50, 0), (2.20, 0.40, 0.40, 0.50, 0), (1.18, -0.28, 0.62, 0.42, 0), (1.18, 0.34, 0.62, 0.42, 1), (2.62, 0.04, 0.28, 0.44, 1))
    for i, (x, y, z, k, c) in enumerate(F):
        at = P(x, y, z)
        ax = unit(d * 0.42 + s * y * 0.55 + u * 0.72 + A(0, -0.55, 0.25))
        m = dk if c else pe
        flower("Fa%d" % i, at, ax, 6, [(0.10, 0.0), (0.45, 0.06), (0.80, 0.10), (1.0, 0.0)], [0.12, 0.36, 0.42, 0.12], m, k=k, jit=0.5, seed=i, cup=0.25, ns=50, nt=21)
        flower("Fb%d" % i, at + ax * 0.05 * k, ax, 5, [(0.05, 0.02), (0.28, 0.16), (0.50, 0.32), (0.56, 0.42)], [0.08, 0.26, 0.28, 0.08], m, k=k, phase=30, jit=0.4, seed=20 + i, cup=0.4, ns=40, nt=17)
        ball("Ce%d" % i, at + ax * 0.12 * k, 0.15 * k, ce, 14)
    for i, (x, y, e) in enumerate(((1.35, -0.85, -0.55), (1.35, 0.90, 0.6), (2.35, -0.72, -0.35), (2.40, 0.74, 0.35), (2.95, -0.22, -0.1))):
        p = P(x, y, 0.22)
        w = unit(d + s * e)
        sheet("Lf%d" % i, [p - w * 0.3, p + w * 0.15 + u * 0.12, p + w * 0.62 + u * 0.04], u, [0.03, 0.17, 0.01], lf, vein=36, ridge=0.012, seed=i)
    for i, (y, z) in enumerate(((-0.10, 0.02), (0.0, 0.08), (0.10, 0.0), (0.05, -0.07), (-0.05, -0.06))):
        tube("Sm%d" % i, np.array([P(0.2, y, z), P(-0.4, y * 1.5, z * 1.2 - 0.02), P(-1.25 + 0.12 * (i % 3), y * 3.2, z * 1.6 - 0.12)]), 0.045, sm, n=10)
    tube("Tie", np.array([P(-0.10, 0, 0), P(0.10, 0, 0)]), 0.21, rd, n=20)
    bow("Bw", P(0.0, -0.18, 0.20), 0.92, rd, side=(0, -0.7, 0.7), tails=((0.15, -0.80), (0.95, -0.50)))
