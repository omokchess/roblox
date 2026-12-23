# -*- coding: utf-8 -*-
"""가득 찬 가방 — 병이 가득 찬 채 입을 벌린 왕진 가방. 가운데는 게임 플라스크 1:1(무기)"""
import numpy as np
from carve import sdf, smax
from glassware import clear, flask_main, glass, glint, lip, liquid, plug
from gear import stitches, black
from lib import ball, fbm3, lathe, mat, spline, tube
from props import A, brass, look, marks, red, rot, strip


def build():
    look(el=15, az=-10, side=0.68, fill=0.95)
    lea = mat("Leather", 0.30, 0.45, 0.1, axis=(0.15, 0.2, 1), sep=0.95, crease=False)
    ins = mat("Inside", 0.03, 1.0, axis=(1, 0, 0), crease=False)
    br = brass("Brass", 0.80, sep=0.75)
    ck = mat("Cork", 0.5, 0.9, axis=(0, 0, 1), sep=0.8)
    W, H = 1.62, 1.55
    hx = lambda z: np.interp(z, [0, 0.5, 1.1, H], [1.62, 1.66, 1.50, 1.34])
    hy = lambda z: np.interp(z, [0, 0.4, 1.0, H], [0.66, 0.72, 0.62, 0.62])

    def f(P):
        x, y, z = P.T
        e = ((np.abs(x) / hx(z)) ** 6 + (np.abs(y) / hy(z)) ** 4) ** 0.2 - 1
        d = smax(e * 0.62, np.abs(z - H / 2) - H / 2, 0.08)
        return np.maximum(d, -np.maximum(e * 0.62 + 0.07, 0.25 - z))
    sdf("Bag", f, A(-1.8, -0.95, -0.05), A(1.8, 0.95, H + 0.1), 0.018, lea, disp=lambda V: 0.02 * fbm3(V * A(0.8, 1, 1.6), 1.6, 3, 3), m2=ins, pick=lambda V: (V[:, 2] > 0.2) & (((np.abs(V[:, 0]) / hx(V[:, 2])) ** 6 + (np.abs(V[:, 1]) / hy(V[:, 2])) ** 4) ** 0.2 < 0.95))
    # 놋쇠 아가리 테와 앞판의 자물쇠·끈
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    q = np.stack([1.32 * np.sign(c) * np.abs(c) ** 0.45, 0.60 * np.sign(s) * np.abs(s) ** 0.6, 0 * a + H + 0.02], -1)
    tube("Mouth", q, 0.055, br, closed=True, n=12)
    for x in (-0.86, 0.86):
        strip("St%g" % x, [(x, -0.64, H + 0.02), (x, -0.72, 1.0), (x, -0.80, 0.5), (x, -0.74, 0.06)], (1, 0, 0), 0.12, red("St%g" % x), solid=0.05)
        tube("Bk%g" % x, A(x, -0.82, 0.78) + np.array([(-0.17, 0, -0.13), (0.17, 0, -0.13), (0.17, 0, 0.13), (-0.17, 0, 0.13)]), 0.035, br, closed=True, n=8)
    ball("Lock", A(0, -0.68, 1.34), 0.15, br, 20, sq=(1, 0.5, 1.1))
    # 손잡이는 앞으로 늘어졌다
    tube("Hd", spline([(-0.45, -0.70, H - 0.10), (-0.50, -0.95, 1.05), (-0.28, -1.02, 0.72), (0.28, -1.02, 0.72), (0.50, -0.95, 1.05), (0.45, -0.70, H - 0.10)], 70), 0.062, mat("Hd", 0.16, 0.4, hd=True, sep=0.75), n=14)
    # 병들: 가운데 플라스크(무기), 왼쪽 네모 어깨 병, 오른쪽 목 긴 병, 뒤의 가는 병 둘
    flask_main(rot((0, 1, 0), 5) @ rot((0, 0, 1), -20), A(0.02, -0.08, 1.10), 1.0)
    dk = mat("Lq", 0.35, 0.3, axis=(0, 0, 1), sep=0.9, crease=False)
    dq = mat("Ld", 0.12, 0.3, axis=(0, 0, 1), sep=0.9, crease=False)
    V = (([(0.02, 0), (0.33, 0), (0.36, 0.05), (0.36, 1.0), (0.30, 1.14), (0.14, 1.24), (0.13, 1.44)], A(-0.86, -0.05, 0.85), -7, 1.62, dk, 0.13),
         ([(0.02, 0), (0.26, 0), (0.32, 0.15), (0.33, 0.7), (0.22, 1.0), (0.11, 1.2), (0.10, 1.75)], A(0.86, -0.02, 0.88), 8, 1.72, dq, 0.10),
         ([(0.02, 0), (0.18, 0), (0.20, 0.05), (0.20, 1.35), (0.13, 1.45), (0.12, 1.60)], A(-0.44, 0.30, 1.10), -3, 2.05, dq, 0.12),
         ([(0.02, 0), (0.18, 0), (0.20, 0.05), (0.20, 1.2), (0.13, 1.3), (0.12, 1.45)], A(0.52, 0.32, 1.08), 3, 1.92, dk, 0.12))
    rim = mat("Rim", 0.95, 0.3, hd=True, line=0.8)
    G = []
    for i, (P, at, t, lv, m, r) in enumerate(V):
        R = rot((0, 1, 0), t)
        glass("V%d" % i, P, clear("C%d" % i), R=R, at=at, n=120)
        liquid("Q%d" % i, P, lv, m, R=R, at=at)
        lip("Lp%d" % i, r, P[-1][1], rim, R=R, at=at, th=0.035)
        plug("Pl%d" % i, r * 0.9, P[-1][1] - 0.10, 0.28, ck, R=R, at=at)
        G.append((P, R, at))

    def over(O):
        for P, R, at in G[:2]:
            glint(O, P, [(-0.7, P[-1][1] - 0.75, P[-1][1] - 0.35, 7)], R=R, at=at)
    return marks(lambda B: None, over)
