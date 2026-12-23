# -*- coding: utf-8 -*-
"""보험 증액 — 붉은 띠를 감은 코르크 구명환과 밧줄"""
import numpy as np
from lib import fbm3, grid, mat, spline, unit
from props import A, basis, look, red, rope


def build():
    look(el=8, side=0.66, fill=0.93, ground=False)
    ck = mat("Cork", 0.86, 0.8, hd=True, sep=1.0, crease=False)
    rp = mat("Rope", 0.70, 0.8, hd=True, sep=0.7)
    Rt = basis(A(-0.22, -1, 0.16), A(1, 0, 0))
    R0, r0 = 1.45, 0.42
    put = lambda P: P @ Rt.T

    def ring(name, u0, u1, k, m, n=80, flat=0.72):
        u = np.linspace(u0, u1, n)[:, None]
        v = np.linspace(0, 2 * np.pi, 60, endpoint=False)
        r = r0 * k
        P = np.stack([(R0 + r * np.cos(v)) * np.cos(u), (R0 + r * np.cos(v)) * np.sin(u), flat * r * np.sin(v) + 0 * u], -1)
        q = P / 1.0
        P = P + (0.016 * fbm3(q, 2.2, 3, 3))[..., None] * A(0, 0, 1)
        return grid(name, put(P), m, cu=True, hd="u", solid=0.0)
    ring("Body", 0, 2 * np.pi, 1.0, ck, 260)
    B = [np.radians(45 + 90 * i) for i in range(4)]
    for i, b in enumerate(B):
        ring("Bd%d" % i, b - 0.135, b + 0.135, 1.045, red("Bd%d" % i), 24)
    # 둘레의 손잡이 밧줄: 띠에서 띠로 늘어진다
    for i in range(4):
        a, b = B[i], B[i] + np.pi / 2
        t = np.linspace(a, b, 40)
        q = np.linspace(0, 1, 40)
        rr = R0 + r0 + 0.05 + 0.24 * np.sin(np.pi * q)
        P = np.stack([rr * np.cos(t), rr * np.sin(t) - 0.10 * np.sin(np.pi * q) * (np.sin((a + b) / 2) > -2), 0 * t + 0.02], -1)
        rope("Rp%d" % i, put(P), 0.055, rp)
