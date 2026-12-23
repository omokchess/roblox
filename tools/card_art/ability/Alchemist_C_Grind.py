# -*- coding: utf-8 -*-
"""통달 — 바퀴를 굴려 약을 가는 배 모양 약연. 같은 약재로 더 많이 뽑아낸다"""
import numpy as np
from bloom import sheet
from carve import box, sdf, smin
from lib import ball, fbm3, lathe, mat, spline, tube
from props import A, basis, iron, look, marks, arcs, red, wood


def build():
    look(el=17, az=-20, side=0.71, fill=0.92)
    fe = iron("Boat", 0.30, axis=(1, 0.1, 0), sep=0.95, crease=False)
    wh = iron("Wheel", 0.44, axis=(0, 1, 0), sep=0.9)
    oak = wood("Grip", 0.60, axis=(0, 1, 0))
    hb = mat("Herb", 0.55, 0.8, axis=(0.3, 0.2, 1), sep=0.8)
    # 배: 양끝이 들린 갸름한 골
    zc = lambda x: 0.34 + 0.62 * (np.abs(x) / 2.0) ** 2.6
    w = lambda x: 0.46 * np.sqrt(np.clip(1 - (np.abs(x) / 2.12) ** 2.6, 0, 1)) + 0.03

    def f(P):
        x, y, z = P.T
        c, ww = zc(x), w(x)
        h = z - c
        o = np.hypot(np.abs(y) / 1.0, np.maximum(-h, 0) * 0.9) - ww * np.clip(1 + h * 0.10, 0.5, 1.2)     # 둥근 밑
        out = np.maximum(np.maximum(o, h - 0.34), np.abs(x) - 2.1)
        inn = np.abs(y) - (ww - 0.10) * np.clip((h + 0.30) / 0.64, 0, 1)                                 # V 골
        d = np.maximum(out, -np.maximum(inn, -h - 0.30))
        ft = np.minimum(box(P, (0.13, 0.42, 0.24), 0.04, (-0.95, 0, 0.22)), box(P, (0.13, 0.42, 0.24), 0.04, (0.95, 0, 0.22)))
        return smin(d * 0.8, np.maximum(ft, h), 0.05)
    sdf("Boat", f, A(-2.2, -0.62, -0.04), A(2.2, 0.62, 1.45), 0.018, fe, disp=lambda V: 0.010 * fbm3(V, 3, 2, 3))
    # 바퀴: 날이 얇은 원반, 굴대 자루
    c = A(0.38, 0, 1.36)
    R = basis(A(0, 1, 0), A(1, 0, 0))
    r = 0.95
    lathe("Wh", [(0.001, -0.10), (0.34, -0.10), (0.40, -0.07), (r * 0.86, -0.055), (r, 0.0), (r * 0.86, 0.055), (0.40, 0.07), (0.34, 0.10), (0.001, 0.10)], wh, n=150, at=c, R=R, smooth=False)
    a = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    tube("Rr", c + np.stack([0.60 * np.cos(a), 0 * a - 0.066, 0.60 * np.sin(a)], -1), 0.030, red("Rr"), closed=True, n=8)
    y = np.linspace(-1.15, 1.15, 50)
    tube("Ax", np.stack([0 * y, y, 0 * y], -1) + c, np.interp(np.abs(y), [0, 0.12, 0.3, 0.9, 1.12, 1.15], [0.15, 0.13, 0.115, 0.135, 0.10, 0.06]), oak, n=20)
    # 골 속의 잘게 간 약초와 잎 둘
    rng = np.random.default_rng(3)
    for i in range(46):
        x = -1.55 + 3.0 * i / 45
        if -0.20 < x < 0.95:
            continue
        ball("H%d" % i, A(x, rng.uniform(-0.18, 0.18), zc(x) + 0.12 + rng.uniform(0, 0.10)), rng.uniform(0.06, 0.10), hb, 10, noise=0.3, seed=i)
    lf = mat("Leaf", 0.5, 0.7, hd=True, sep=0.8, crease=False)
    for i, (x, dx, h) in enumerate(((-1.05, -0.35, 0.62), (-0.75, 0.05, 0.70), (-1.35, -0.55, 0.40))):
        p = A(x, -0.05, zc(x) + 0.15)
        sheet("L%d" % i, [p, p + A(dx * 0.4, -0.04, h * 0.6), p + A(dx, -0.06, h)], (0.1, -1, 0.3), [0.02, 0.13, 0.12, 0.006], lf, vein=36, ridge=0.012, seed=i, ns=40)
    return marks(lambda B: arcs(B, c, A(1, 0, 0), A(0, 0, 1), [(1.12, 35, 80, 9), (1.26, 42, 72, 7), (1.12, 120, 165, 9), (1.26, 128, 158, 7)]))
