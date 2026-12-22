# -*- coding: utf-8 -*-
"""블랙홀 — 구슬을 삼키는 중력 우물 모형: 눈금 그은 깔때기를 따라 구슬들이 맴돌며 검은 목으로 떨어진다"""
import numpy as np
from lib import ball, grid, lathe, mat, tube
from props import A, arcs, brass, look, marks, pen, red, wood


def build():
    look(el=30, side=0.68, fill=0.84)
    skin = mat("Skin", 0.88, 0.8, hd=True, sep=1.05, crease=False)
    ink = mat("Hole", 0.0, 1.0, axis=(0, 0, 1), crease=False)
    line = mat("Line", 0.08, 1.0, hd=True, line=0.45, crease=False)
    rim = brass("Rim", 0.66, axis=(0, 0, 1))
    oak = wood("Leg", 0.38, hd=True)
    st = mat("Ball", 0.70, 0.25, 0.7, axis=(0.2, 0.1, 1), sep=0.85)
    H = 2.25
    z = lambda r: H - 0.34 / (r + 0.055) + 0.34 / 2.055
    r = np.geomspace(0.17, 2.0, 120)[:, None]
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)[None]
    grid("Funnel", np.stack([r * np.cos(a), r * np.sin(a), z(r) + 0 * a], -1), skin, cu=True, hd="u")
    lathe("Throat", [(0.17, z(0.17)), (0.16, z(0.17) - 0.30), (0.15, 0.25)], skin, n=60)
    lathe("Hole", [(0.001, z(0.17) + 0.05), (0.185, z(0.17) + 0.05)], ink, n=40)
    for q in (0.36, 0.62, 0.98, 1.44):
        g = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        tube("C%g" % q, np.stack([q * np.cos(g), q * np.sin(g), 0 * g + z(q) + 0.01], -1), 0.011, line, closed=True, n=6)
    for k in range(16):
        g = 2 * np.pi * k / 16
        q = np.geomspace(0.19, 1.98, 40)
        tube("R%d" % k, np.stack([q * np.cos(g), q * np.sin(g), z(q) + 0.01], -1), 0.010, line, n=6)
    lathe("Rim", [(1.96, H - 0.03), (2.06, H - 0.05), (2.12, H + 0.03), (2.06, H + 0.10), (1.96, H + 0.07)], rim, n=170)
    for k in range(3):
        g = np.radians(210 + 120 * k)
        d = A(np.cos(g), np.sin(g), 0)
        tube("Leg%d" % k, np.linspace(d * 2.02 + A(0, 0, H), d * 1.35, 20), np.linspace(0.085, 0.065, 20), oak, n=12)
    g = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    tube("Low", np.stack([1.60 * np.cos(g), 1.60 * np.sin(g), 0 * g + 0.85], -1), 0.045, oak, closed=True, n=10)
    # 소용돌이 길을 도는 구슬 다섯(가까울수록 작고 촘촘하다)
    sp = lambda t: (1.72 * (1 - t) ** 1.25 + 0.27, np.radians(-150) + 2 * np.pi * 1.75 * t)
    for i, (t, b) in enumerate(((0.0, 0.215), (0.20, 0.19), (0.40, 0.165), (0.60, 0.135), (0.80, 0.105))):
        q, w = sp(t)
        ball("B%d" % i, A(q * np.cos(w), q * np.sin(w), z(q) + b * 0.95), b, red("Red", hd=False, axis=(0, 0, 1)) if i == 1 else st, n=24)

    def over(O):
        for t0, t1, w in ((0.045, 0.155, 8), (0.245, 0.35, 8), (0.44, 0.55, 7), (0.64, 0.76, 6)):
            t = np.linspace(t0, t1, 12)
            q, g = sp(t)
            pen(O, np.stack([q * np.cos(g), q * np.sin(g), z(q) + 0.09], -1), (1, w, 1))
    return marks(lambda B: None, over)
