# -*- coding: utf-8 -*-
"""피 냄새 — 자국을 좇는 사냥개의 징 박은 목걸이와 붉은 목줄"""
import numpy as np
from lib import lathe, mat, spline, tube
from props import red, rope, look, strip, basis, A, hoop, unit


def build():
    look(el=27, side=0.73, fill=0.90)
    lea = mat("Lea", 0.34, 0.6, hd=True, sep=0.85, crease=False)
    st = mat("Stud", 0.92, 0.3, 0.6, axis=(0.2, 0.2, 1), sep=0.8)
    ir = mat("Ring", 0.6, 0.3, 0.8, hd=True, sep=0.75)
    C, r, Z = A(-0.45, 0.2, 0), 1.45, 0.62
    a = np.linspace(0, 2 * np.pi, 200)
    e = lambda t, k=1.0, z=0: C + np.stack([r * k * np.cos(t), 0.86 * r * k * np.sin(t), 0 * t + Z + z], -1)
    strip("Band", e(a), (0, 0, 1), 0.40, lea, n=220, solid=0.09)
    for s in (-1, 1):                              # 가장자리 테
        tube("Edge%d" % s, e(a, 1.01, s * 0.38), 0.035, ir, n=8)
    for i in range(14):                            # 뿔 징
        t = 2 * np.pi * (i + 0.5) / 14
        d = unit(A(np.cos(t), np.sin(t) / 0.86, 0))
        lathe("S%d" % i, [(0.001, 0.44), (0.05, 0.34), (0.15, 0.06), (0.19, 0.04), (0.19, 0)], st, n=30, at=e(np.array([t]), 1.02)[0], R=basis(d, A(0, 0, 1)))
    P = e(np.array([np.radians(-52)]), 1.12)[0] + A(0, -0.02, -0.05)
    hoop("D", P + A(0.10, -0.12, -0.10), basis(A(0.8, -0.3, 0.35), A(0, 0, 1)), 0.26, 0.055, ir)
    q = P + A(0.16, -0.22, -0.32)
    rope("Leash", spline([q, q + A(0.35, -0.25, -0.10), q + A(0.95, -0.30, -0.12), q + A(1.55, 0.05, -0.12), q + A(1.75, 0.75, -0.12), q + A(1.35, 1.25, -0.12), q + A(0.98, 0.85, -0.12), q + A(1.25, 0.30, -0.08), q + A(1.95, -0.15, -0.12)], 260), 0.085, red())
