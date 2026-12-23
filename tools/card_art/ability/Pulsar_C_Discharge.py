# -*- coding: utf-8 -*-
"""방출 조율 — 벌어진 두 막대 사이로 불꽃이 기어올라 꼭대기에서 흩어지는 야곱의 사다리"""
import numpy as np
from gear import px, stroke
from lib import RH, RW, ball, lathe, mat, spline, tube
from props import A, board, coil, iron, look, marks, pen, red, room, shaft, wood, brass


def build():
    look(el=9, side=0.62, fill=0.95, violet=True)
    oak = wood("Oak", 0.42)
    pc = mat("China", 0.96, 0.2, axis=(0, 0, 1), sep=0.95)
    rd = brass("Rod", 0.62, hd=True)
    dk = iron("Dk", 0.26)
    board("Box", (2.3, 1.3, 0.62), oak, at=(0, 0, 0.31), seed=4)
    board("Lid", (2.45, 1.45, 0.12), oak, at=(0, 0, 0.66), seed=5)
    lathe("Dl", [(0.24, 0.0), (0.26, 0.08), (0.20, 0.12), (0.001, 0.12)], dk, n=40, at=(0, -0.66, 0.32), R=np.array([(1.0, 0, 0), (0, 0, -1), (0, 1, 0)]))
    tube("Pt", np.array([(0, -0.80, 0.32), (0.10, -0.80, 0.46)]), 0.030, red("Pt"), n=8)
    X = lambda z, s: s * (0.17 + 0.52 * ((z - 1.1) / 2.6) ** 1.5 + 0.02)
    for s in (-1, 1):
        shaft("In%d" % s, [(0.001, 0.70), (0.30, 0.70), (0.31, 0.78), (0.20, 0.84), (0.26, 0.90), (0.26, 0.96), (0.16, 1.02), (0.20, 1.08), (0.12, 1.16), (0.001, 1.18)], pc, at=(s * 0.42, 0, 0), n=50, smooth=0)
        z = np.linspace(1.15, 3.75, 40)
        q = np.stack([X(z, s), 0 * z, z], -1)
        tube("Rd%d" % s, np.vstack([[(s * 0.42, 0, 1.14)], [(s * 0.30, 0, 1.16)], q]), 0.052, rd, n=12)
        ball("Tp%d" % s, q[-1], 0.085, rd, n=16)
    room((-1.1, 0, 4.25), (1.1, 0, 4.25))
    f = marks(lambda B: None)
    V, B = np.zeros((RH, RW)), np.zeros((RH, RW))
    J = [0, 0.13, -0.05, 0.16, 0.02, 0.17, -0.02, 0.10, 0]    # 손으로 찍은 갈지자(위로 볼록)
    for z, w, k in ((1.42, 11, 0.35), (1.95, 13, 0.55), (2.55, 16, 0.8), (3.20, 19, 1.0)):
        x = np.linspace(X(z, -1) + 0.05, X(z, 1) - 0.05, 9)
        h = np.array(J) * k + 0.20 * k * (1 - (np.linspace(-1, 1, 9)) ** 2)
        stroke(V, px(np.stack([x, 0 * x, z + h], -1)), [w * 0.7, w, w, w, w * 0.7])
    for x0, x1, a, b in ((-0.42, -0.62, 3.92, 4.22), (0.0, 0.03, 3.98, 4.30), (0.40, 0.62, 3.92, 4.22)):   # 꼭대기에서 흩어짐
        stroke(V, px(np.array([(x0, 0, a), ((x0 + x1) / 2 + 0.05, 0, (a + b) / 2 - 0.02), ((x0 + x1) / 2 - 0.03, 0, (a + b) / 2 + 0.04), (x1, 0, b)])), [15, 12, 10, 2])
    f["black"] = np.maximum(f["black"], V * (f["ob"] % 30000 == 0))
    f["accent"] = V
    return f
