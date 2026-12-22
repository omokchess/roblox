# -*- coding: utf-8 -*-
"""투티 — 지휘대를 반원으로 둘러선 악보대 다섯. 모두 함께 들어온다"""
import numpy as np
from lib import mat, spline, tube
from props import red, FLAT, look, cutout, board, A, wood, paper, unit, rot


def build():
    look(el=24, side=0.73, fill=0.93)
    ir = mat("Stand", 0.28, 0.4, 0.6, hd=True, sep=0.8)
    pp = paper("Pp", 0.97, axis=(0.2, 1, 0.3), sep=1.25)
    dk = mat("Desk", 0.36, 0.5, 0.4, axis=(0.3, 1, 0.2), sep=0.9)
    oak = wood("Oak", 0.56, axis=(0.2, 1, 0.3))
    rd = red("Rug", hd=False, axis=(0.2, 1, 0.1))
    for i, (g, r) in enumerate(((172, 1.95), (133, 1.92), (90, 1.86), (47, 1.92), (8, 1.95))):
        t = np.radians(g)
        p = A(r * np.cos(t), 0.95 * r * np.sin(t), 0)
        f = unit(A(-np.cos(t), -np.sin(t) - 0.75, 0))          # 지휘대(와 보는 이) 쪽
        s = np.cross(A(0, 0, 1), f)
        H = 1.62
        tube("Pl%d" % i, np.array([p + A(0, 0, 0.22), p + A(0, 0, H)]), 0.042, ir, n=10)
        for k in range(3):
            a = t + 2 * np.pi * k / 3 + 0.5
            e = A(np.cos(a), np.sin(a), 0)
            tube("Lg%d%d" % (i, k), spline([p + A(0, 0, 0.48), p + e * 0.22 + A(0, 0, 0.30), p + e * 0.46 + A(0, 0, 0.03)], 12), 0.034, ir, n=8)
        up = unit(A(0, 0, 1) - 0.42 * f)
        n = unit(np.cross(s, up)) * 1.0
        n = n if n @ f > 0 else -n
        R = np.stack([s, up, np.cross(s, up)], 1)
        sg = 1 if R[:, 2] @ f > 0 else -1
        c = p + A(0, 0, H + 0.26)
        board("Dk%d" % i, (1.02, 0.66, 0.05), dk, R=R, at=c, grain=0.0)
        board("Lp%d" % i, (1.06, 0.06, 0.16), dk, R=R, at=c - up * 0.33 + n * 0.07, grain=0.0)
        for q in (-1, 1):                          # 펼친 악보 두 쪽(비었다)
            cutout("Pp%d%d" % (i, q), [(0, -0.27), (q * 0.40, -0.25), (q * 0.40, 0.31), (0, 0.29)][:: q], 0.012, pp, R @ rot((0, 1, 0), 7 * q * sg), at=c + n * 0.075, r=0.004)
    cutout("Pod", [(-0.62, -0.50), (0.62, -0.50), (0.62, 0.50), (-0.62, 0.50)], 0.13, oak, FLAT, at=(0, -0.55, 0.13), r=0.02)
    cutout("Rug", [(-0.52, -0.40), (0.52, -0.40), (0.52, 0.40), (-0.52, 0.40)], 0.02, rd, FLAT, at=(0, -0.55, 0.28), r=0.01)
    a = np.linspace(200, 340, 60)
