# -*- coding: utf-8 -*-
"""제트 — 끓는 솥 위에서 두 주둥이로 김을 내뿜으며 도는 증기구(헤론의 공)"""
import numpy as np
from lib import ball, lathe, mat, spline, tube
from props import A, basis, brass, iron, look, marks, pen, red, room, wood


def build():
    look(el=11, side=0.62, fill=0.94)
    cop = brass("Copper", 0.62, sep=0.9)
    dk = iron("Dark", 0.26)
    lathe("Pot", [(0.001, 0.72), (0.55, 0.74), (0.95, 0.96), (1.10, 1.28), (1.02, 1.56), (1.10, 1.60), (1.10, 1.68), (0.98, 1.70)], cop, n=140)
    lathe("Lid", [(1.02, 1.70), (0.90, 1.80), (0.50, 1.90), (0.001, 1.93)], cop, n=120)
    for k in range(3):
        g = np.radians(215 + 120 * k)
        d = A(np.cos(g), np.sin(g), 0)
        tube("Leg%d" % k, spline([d * 0.80 + A(0, 0, 0.98), d * 1.05 + A(0, 0, 0.6), d * 1.02 + A(0, 0, 0.25), d * 1.22 + A(0, 0, 0.05)], 30), np.linspace(0.12, 0.07, 30), dk, n=12)
    lg, cut = wood("Log", 0.50, hd=True), mat("LogEnd", 0.95, 0.9, axis=(1, 0, 0), sep=1.0)
    for i, (p, q) in enumerate(((A(-0.95, -0.75, 0.14), A(0.75, 0.2, 0.14)), (A(0.95, -0.80, 0.16), A(-0.75, 0.15, 0.40)), (A(0.05, -1.05, 0.44), A(0.0, 0.4, 0.40)))):
        tube("Log%d" % i, np.linspace(p, q, 14), 0.14, lg, n=16)      # 솥 밑에 엇갈려 쌓은 장작
        lathe("End%d" % i, [(0.001, 0.015), (0.115, 0.012), (0.115, 0)], cut, n=30, at=p, R=basis(p - q, A(0, 0, 1)))
    C = A(0, 0, 3.02)
    for s in (-1, 1):                              # 김을 올리는 두 대롱이 공을 문다
        tube("Pipe%d" % s, spline([(s * 0.86, 0, 1.75), (s * 1.02, 0, 2.2), (s * 1.04, 0, 2.85), (s * 0.98, 0, 3.02), (s * 0.70, 0, 3.02)], 50), 0.075, cop, n=14)
    ball("Ball", C, 0.74, cop, n=60)
    a = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    tube("Belt", C + np.stack([0 * a, 0.75 * np.cos(a), 0.75 * np.sin(a)], -1), 0.05, red(), closed=True, n=10)
    tips = []
    for s in (-1, 1):                              # 위·아래로 꺾인 주둥이
        q = spline([C + A(0.25 * s, -0.25, s * 0.66), C + A(0.27 * s, -0.27, s * 0.98), C + A(0.40 * s, -0.27, s * 1.10), C + A(0.66 * s, -0.27, s * 1.10)], 30)
        tube("Noz%d" % s, q, np.linspace(0.085, 0.055, 30), dk, n=12)
        tips.append((q[-1], s))
    room(C + A(-1.95, 0, 0), C + A(1.95, 0, 0), C + A(0, 0, 1.45))

    def draw(B):
        for p, s in tips:
            for y0, y1, L, w in ((0, 0, 1.10, 10), (0.04, 0.17, 0.95, 8), (-0.04, -0.17, 0.95, 8), (0.09, 0.34, 0.68, 6), (-0.09, -0.34, 0.68, 6)):
                x = np.linspace(0, 1, 24)
                pen(B, np.stack([p[0] + s * (0.08 + L * x), 0 * x + p[1], p[2] + y0 + (y1 - y0) * x + 0.03 * np.sin(x * 9)], -1), (3, w, w * 0.7, 1))
    return marks(draw)
