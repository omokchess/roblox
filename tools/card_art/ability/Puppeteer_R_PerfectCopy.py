# -*- coding: utf-8 -*-
"""완벽한 모방 — 크기만 다르고 똑 닮은 나무 겹인형 셋"""
from workshop import *


def build():
    look(el=8, side=0.66, fill=0.94)
    scarf = mat("Scarf", 0.26, 0.4, 0.1, axis=(0, 0, 1), sep=0.85, crease=False)
    coat = mat("Coat", 0.62, 0.45, 0.1, axis=(0, 0, 1), sep=0.95, crease=False)
    face = mat("Face", 0.97, 0.7, axis=(0, 0, 1), sep=1.3, crease=False)
    dk = black("Dk", 0.4)
    prof = [(0.001, 0), (0.52, 0.0), (0.60, 0.06), (0.76, 0.50), (0.78, 0.92), (0.66, 1.36), (0.52, 1.62), (0.50, 1.80), (0.54, 2.02), (0.48, 2.28), (0.30, 2.46), (0.001, 2.54)]
    where = []
    for i, (x, y, k) in enumerate(((-1.12, 0.0, 1.0), (0.42, -0.30, 0.74), (1.50, -0.52, 0.52))):
        at, S = A(x, y, 0), np.eye(3) * k
        zs = np.linspace(0, 1, 160)
        q = spline(np.array([(r, z, 0) for r, z in prof]), 200)
        cut = 1.56
        lo, hi = q[q[:, 1] <= cut], q[q[:, 1] >= cut - 0.02]
        lathe("Lo%d" % i, lo[:, :2] * k, coat, n=110, at=at)
        lathe("Hi%d" % i, hi[:, :2] * k, scarf, n=110, at=at)
        a0 = -90 - np.degrees(np.arctan2(x, 14)) * 0.5
        kw = dict(at=at, a0=a0, R=S)
        patch("Fc%d" % i, prof, 2.03, 0.27, 40, face, lift=1.015, **kw)
        patch("Ap%d" % i, prof, 0.74, 0.60, 38, face, p=2.6, lift=1.015, **kw)
        lathe("Sm%d" % i, np.array([(0.775, 0.90), (0.795, 0.915), (0.775, 0.93)]) * k, dk, n=100, at=at)
        for s, z0 in ((-1, 1.50), (1, 1.50)):      # 머릿수건 매듭 자락
            strip("Kn%d%d" % (i, s), [at + k * A(*p) for p in ((0, -0.60, 1.56), (s * 0.13, -0.70, 1.46), (s * 0.24, -0.76, 1.28))], (1, 0, 0.35 * s), [0.05 * k, 0.09 * k, 0.10 * k], red("Kr%d%d" % (i, s)), solid=0.02 * k)
        ball("Kb%d" % i, at + k * A(0, -0.63, 1.56), 0.075 * k, red("Kc%d" % i, hd=False, axis=(1, 0, 0)), 14)
        th = np.radians(a0)
        for s in (-1, 1):
            t = th + s * np.radians(15)
            ball("Ey%d%d" % (i, s), at + k * A(0.545 * np.cos(t), 0.545 * np.sin(t), 2.06), 0.042 * k, dk, 12)
        where.append((at, k, th))

    def over(O):
        for at, k, th in where:
            f = lambda a, z, r=0.56: at + k * A(r * np.cos(th + np.radians(a)), r * np.sin(th + np.radians(a)), z)
            pen(O, [f(-11, 1.93), f(0, 1.895), f(11, 1.93)], (2, 8 * k ** 0.5, 2), 20)
            for s in (-1, 1):                      # 가르마 머리
                pen(O, [f(0, 2.30), f(s * 16, 2.24), f(s * 31, 2.10)], (7 * k ** 0.5, 9 * k ** 0.5, 3), 24)
            g = lambda a, z: at + k * A(0.80 * np.cos(th + np.radians(a)), 0.80 * np.sin(th + np.radians(a)), z)
            c = [(0.0, 0.74)]
            for j in range(6):                     # 앞치마의 꽃
                t = 2 * np.pi * j / 6 + 0.3
                pen(O, [g(0, 0.62), g(11 * np.cos(t - 0.35), 0.62 + 0.17 * np.sin(t - 0.35)), g(15 * np.cos(t), 0.62 + 0.23 * np.sin(t)), g(11 * np.cos(t + 0.35), 0.62 + 0.17 * np.sin(t + 0.35)), g(0, 0.62)], (3, 6 * k ** 0.5, 6 * k ** 0.5, 3), 40)
    return marks(lambda B: None, over)
