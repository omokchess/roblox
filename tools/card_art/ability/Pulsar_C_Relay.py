# -*- coding: utf-8 -*-
"""중계 — 줄로 이어진 두 전신주. 앞의 것이 받은 것을 뒤의 것에 넘긴다"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, beam, iron, look, marks, pen, red, wood, room


def build():
    look(el=6, side=0.74, fill=0.95, violet=True, lens=60)
    oak = wood("Pole", 0.40, axis=(0.3, 0.3, 1))
    pc = mat("China", 0.98, 0.2, axis=(0, 0, 1), sep=0.9)
    dk = iron("Dk", 0.22)
    wr = mat("Wire", 0.04, 0.8, hatch=False, line=0.7)

    def pole(nm, o, H, k):
        """돌려주는 값: 애자 넷의 줄 자리"""
        beam(nm + "P", o, o + A(0, 0, H), (0.24 * k, 0.24 * k), oak, seed=2)
        out = []
        for z, w in ((H - 0.32 * k, 1.05 * k), (H - 0.92 * k, 0.80 * k)):
            u = A(np.cos(0.42), -np.sin(0.42), 0)
            beam(nm + "A%g" % z, o + A(0, 0, z) - u * w - A(0, 0.16 * k, 0), o + A(0, 0, z) + u * w - A(0, 0.16 * k, 0), (0.17 * k, 0.15 * k), oak)
            for s in (-1, 1):
                beam(nm + "B%g%d" % (z, s), o + A(0, -0.16 * k, z - 0.42 * k), o + A(0, -0.16 * k, z) + u * s * w * 0.55, (0.06 * k, 0.06 * k), dk)
                p = o + A(0, -0.16 * k, z + 0.07 * k) + u * s * w * 0.84
                lathe(nm + "I%g%d" % (z, s), np.array([(0.06, 0), (0.15, 0.02), (0.15, 0.10), (0.09, 0.15), (0.13, 0.20), (0.13, 0.27), (0.07, 0.34), (0.001, 0.35)]) * k, pc, n=30, at=p)
                out.append(p + A(0, 0, 0.17 * k))
        return out
    a = pole("a", A(-1.05, -0.6, 0), 3.9, 1.15)
    b = pole("b", A(1.35, 1.6, 0), 3.15, 0.80)
    for i, (p, q) in enumerate(zip(a, b)):
        m = (p + q) / 2 - A(0, 0, 0.36)
        w = red("Hot") if i == 1 else wr
        tube("W%d" % i, spline([p, p * 0.75 + q * 0.25 - A(0, 0, 0.26), m, p * 0.25 + q * 0.75 - A(0, 0, 0.26), q], 60), 0.045 if i == 1 else 0.024, w, n=8)
        e = p + (p - q) * A(0.32, 0.30, 0) - A(0, 0, 0.16)
        tube("E%d" % i, spline([p, (p + e) / 2 - A(0, 0, 0.05), e], 20), np.linspace(0.024 if i != 1 else 0.045, 0.008, 20), w if i != 1 else red("Ho2"), n=8)
    ball("Sig", a[1] * 0.52 + b[1] * 0.48 - A(0, 0, 0.36), 0.12, red("Sig", hd=False, axis=(0, 0, 1)), n=20)

    def draw(B):
        c = a[1] * 0.52 + b[1] * 0.48 - A(0, 0, 0.36)
        for g in (60, 90, 120, 240, 270, 300):
            d = A(np.cos(np.radians(g)), 0, np.sin(np.radians(g)))
            pen(B, [c + d * 0.22, c + d * 0.32, c + d * 0.44], (9, 8, 2), 8)
        for x in (-1.45, -1.25, -0.80, 1.12, 1.52, 1.68):
            y = -0.6 if x < 0 else 1.6
            pen(B, [(x, y, 0), (x + 0.03, y, 0.12), (x + 0.10, y, 0.22)], (8, 6, 1), 8)
    return marks(draw)
