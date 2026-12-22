# -*- coding: utf-8 -*-
"""반동 — 한쪽 구슬이 튀어 오른 진자 다섯 알(받은 힘이 그대로 저쪽으로 넘어간다). 줄은 붉은 실"""
import numpy as np
from gear import back, px, shot, stroke
from lib import RH, RW, ball, mat, spline, tube
from props import A, board, look, wood


def build():
    look(el=13, az=-20, side=0.70, fill=0.86)
    oak = wood("Base", 0.40, axis=(0.1, 1, 0.3))
    iron = mat("Frame", 0.34, 0.3, 0.8, hd=True, sep=0.75)
    st = mat("Ball", 0.82, 0.25, 0.7, axis=(0.2, 0.1, 1), sep=0.85)
    red = mat("Line", 0.36, 0.7, hd=True, red=True, sep=0.8, line=0.7)
    W, D, H = 1.65, 0.62, 2.75
    board("Base", (4.0, 1.75, 0.24), oak, at=(0, 0, 0.12), seed=3)
    for y in (-D, D):
        p = [(-W, y, 0.22), (-W, y, 1.4), (-W, y, H - 0.22), (-W + 0.06, y, H - 0.06), (-W + 0.22, y, H), (0, y, H), (W - 0.22, y, H), (W - 0.06, y, H - 0.06), (W, y, H - 0.22), (W, y, 1.4), (W, y, 0.22)]
        tube("Fr%g" % y, spline(p, 200), 0.062, iron, n=14)
    r, L = 0.285, 1.90
    for i in range(5):
        x = (i - 2) * 2 * r * 0.93 - 0.15
        g = np.radians(-46 if i == 0 else 0)
        c = A(x + L * np.sin(g), 0, H - L * np.cos(g))
        ball("B%d" % i, c, r, st, n=36)
        top = c + (A(x, 0, H) - c) / L * r
        ball("Eye%d" % i, top, 0.05, iron, n=10)
        for y in (-D, D):
            tube("L%d%g" % (i, y), np.array([top, (top + A(x, y, H)) / 2, A(x, y, H)]), 0.017, red, n=6)
    f = shot()
    B = np.zeros((RH, RW))
    x0 = -4 * r * 0.93 - 0.15
    for R, a0, a1, w in ((L, 14, 32, 8), (L + 0.24, 16, 38, 6), (L - 0.26, 16, 30, 5)):
        g = -np.radians(np.linspace(a0, a1, 30))
        stroke(B, px(np.stack([x0 + R * np.sin(g), 0 * g, H - R * np.cos(g)], -1)), [1, w, w])
    f["black"] = B * back(f)
    return f
