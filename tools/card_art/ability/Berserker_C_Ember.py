# -*- coding: utf-8 -*-
"""불씨 — C 자 부시로 부싯돌을 치는 순간, 불똥이 부싯깃으로 튄다"""
import numpy as np
from lib import mat, rock, spline, tube
from props import plate, pen, marks, red, STAND, look, A, rot


def build():
    look(el=12, side=0.66, fill=0.92)
    fs = mat("Flint", 0.34, 0.5, 0.1, axis=(0.6, 0.4, 0.7), sep=0.9)
    st = mat("Steel", 0.78, 0.35, 0.8, axis=(0.3, 0.2, 1), sep=0.9)
    straw = mat("Tinder", 0.80, 0.9, hd=True, sep=0.8, line=0.7)
    rock("Flint", (-0.95, 0, 0.62), 0.98, fs, 21, cuts=15, sq=(1.15, 0.8, 0.90))
    R = rot((0, 1, 0), 24) @ STAND                # 오른쪽이 내려간다
    at = A(0.22, -0.35, 2.12)
    c = spline([(-0.52, 0.42, 0), (-0.78, 0.66, 0), (-1.16, 0.60, 0), (-1.26, 0.22, 0), (-0.98, -0.04, 0), (-0.5, -0.12, 0), (0, -0.14, 0), (0.5, -0.12, 0), (0.98, -0.04, 0), (1.26, 0.22, 0), (1.16, 0.60, 0), (0.78, 0.66, 0), (0.52, 0.42, 0)], 90)[:, :2]
    plate("Steel", c, [0.03, 0.06, 0.08, 0.10, 0.13, 0.19, 0.21, 0.19, 0.13, 0.10, 0.08, 0.06, 0.03], 0.09, st, R, at=at, r=0.025)
    q = np.linspace(0, 2 * np.pi * 3, 100)
    tube("Wrap", np.array([at + R @ A(x, -0.13 + 0.25 * np.sin(a), 0.15 * np.cos(a)) for x, a in zip(np.linspace(-0.17, 0.17, 100), q)]), 0.058, red(), n=10)
    rng = np.random.default_rng(4)                # 부싯깃: 마른 풀 뭉치
    for i in range(60):
        a, b = rng.uniform(0, np.pi), rng.uniform(0.30, 0.70)
        c = A(1.15 + rng.uniform(-0.5, 0.5), -0.45 + rng.uniform(-0.3, 0.3), 0.10 + rng.uniform(0, 0.34))
        u = A(np.cos(a), np.sin(a) * 0.6, rng.uniform(-0.12, 0.35))
        tube("Tn%d" % i, spline([c - u * b, c + A(0, 0, 0.10), c + u * b], 14), [0.010] + [0.026] * 12 + [0.008], straw, n=6)
    o = A(-0.12, -0.6, 1.50)

    def over(O):
        for g, r0, r1, w in ((-12, 0.24, 0.80, 14), (-34, 0.26, 1.05, 15), (-56, 0.24, 0.90, 13), (10, 0.26, 0.60, 10), (-80, 0.24, 0.60, 10), (178, 0.30, 0.72, 11), (158, 0.28, 0.95, 13), (138, 0.30, 0.70, 10)):
            u = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(O, [o + u * r0, o + u * (r0 + r1) / 2, o + u * r1], (3, w, 2))
    return marks(lambda B: None, over)
